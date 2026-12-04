"""Tests for agent-run with fake agents (no real CLI, no quota). Run: python3 -m unittest discover -s scripts/tests"""
import contextlib
import importlib.machinery
import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = HERE.parent / "agent-run"
FAKE = HERE / "fake_agent.py"
loader = importlib.machinery.SourceFileLoader("agent_run", str(SCRIPT))
spec = importlib.util.spec_from_loader("agent_run", loader)
ar = importlib.util.module_from_spec(spec)
loader.exec_module(ar)


def fake(behaviour, family="unknown", modes=("read", "edit", "work"), unsandboxed=(), prompt="stdin"):
    tail = ["{prompt}"] if prompt == "arg" else []
    return {"bin": sys.executable, "prompt": prompt, "cwd": True, "family": family,
            "base": [sys.executable, str(FAKE), behaviour], "tail": tail,
            "modes": {m: [] for m in modes}, "unsandboxed": list(unsandboxed)}


def git(d, *args):
    subprocess.run(["git", "-C", str(d), "-c", "user.name=t", "-c", "user.email=t@invalid", *args],
                   check=True, capture_output=True)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        t = Path(self.tmp.name)
        self.env = {"XDG_CONFIG_HOME": str(t / "cfg"), "XDG_STATE_HOME": str(t / "state"),
                    "AGENT_RUN_LOGS": str(t / "logs"), "AGENT_RUN_HEALTH": str(t / "health.json"),
                    "AGENT_RUN_ALLOW_UNSANDBOXED": "", "AGENT_RUN_TIMEOUT": "60",
                    # hide real agent CLIs: only the fake agents (absolute paths) can be found
                    "PATH": "/usr/bin:/bin"}
        self.old = {k: os.environ.get(k) for k in list(self.env) + ["AGENT_RUN_ORDER", "FAKE_PIDFILE"]}
        os.environ.update(self.env)
        (t / "cfg" / "agent-run").mkdir(parents=True)
        self.repo = t / "repo"
        self.repo.mkdir()
        git(self.repo, "init", "-q", "-b", "main")
        git(self.repo, "commit", "-q", "--allow-empty", "-m", "init")
        git(self.repo, "switch", "-q", "-c", "feature")

    def tearDown(self):
        for k, v in self.old.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        self.tmp.cleanup()

    def agents(self, mapping, order):
        cfg = Path(self.env["XDG_CONFIG_HOME"]) / "agent-run" / "agents.json"
        cfg.write_text(json.dumps(mapping))
        os.environ["AGENT_RUN_ORDER"] = ",".join(order)

    def run_cli(self, *argv, stdin="hello"):
        out, err = io.StringIO(), io.StringIO()
        old_stdin = sys.stdin
        sys.stdin = io.StringIO(stdin)
        try:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = ar.main(list(argv))
        finally:
            sys.stdin = old_stdin
        return code, out.getvalue(), err.getvalue()


class Selection(Base):
    def test_auto_uses_order_and_not(self):
        self.agents({"a1": fake("ok"), "a2": fake("ok")}, ["a1", "a2"])
        self.assertEqual(self.run_cli("--pick", "read")[1].strip(), "a1")
        self.assertEqual(self.run_cli("--pick", "read", "--not", "a1")[1].strip(), "a2")

    def test_reviewer_skips_writer_family(self):
        self.agents({"w": fake("ok", "anthropic"), "same": fake("ok", "anthropic"), "unk": fake("ok"),
                     "other": fake("ok", "openai")}, ["w", "same", "unk", "other"])
        self.assertEqual(self.run_cli("--pick", "read", "--writer", "w")[1].strip(), "other")

    def test_writer_model_sets_family(self):
        self.agents({"w": fake("ok", "unknown"), "claudeish": fake("ok", "anthropic"), "gptish": fake("ok", "openai")},
                    ["w", "claudeish", "gptish"])
        self.assertEqual(self.run_cli("--pick", "read", "--writer", "w:claude-opus-4-8")[1].strip(), "gptish")

    def test_unknown_family_used_last_with_warning(self):
        self.agents({"w": fake("ok", "anthropic"), "unk": fake("ok")}, ["w", "unk"])
        code, out, _ = self.run_cli("auto", "read", str(self.repo), "--writer", "w")
        self.assertEqual(code, 0)
        self.assertIn("cross-model not guaranteed", out)

    def test_missing_login_program_is_not_logged_in(self):
        spec = fake("ok")
        spec["login"] = ["definitely-not-installed-login-check", "status"]
        self.agents({"lg": spec}, ["lg"])
        code, _, err = self.run_cli("lg", "read", str(self.repo))
        self.assertEqual(code, 4)
        self.assertIn("not logged in", err)

    def test_read_needs_read_mode(self):
        self.agents({"wr": fake("ok", modes=("edit", "work"))}, ["wr"])
        code, _, err = self.run_cli("wr", "read", str(self.repo))
        self.assertEqual(code, 2)
        self.assertIn("no safe read mode", err)


class Sandbox(Base):
    def setUp(self):
        super().setUp()
        self.wt = Path(self.tmp.name) / "wt"
        git(self.repo, "worktree", "add", "-q", "-b", "work-branch", str(self.wt))

    def test_unsandboxed_refused_by_default(self):
        self.agents({"yolo": fake("ok", unsandboxed=("work",))}, ["yolo"])
        code, _, err = self.run_cli("yolo", "work", str(self.wt))
        self.assertEqual(code, 2)
        self.assertIn("without a sandbox", err)

    def test_auto_skips_unsandboxed_then_allows_with_flag(self):
        self.agents({"yolo": fake("ok", unsandboxed=("work",)), "safe": fake("ok")}, ["yolo", "safe"])
        self.assertEqual(self.run_cli("--pick", "work")[1].strip(), "safe")
        self.assertEqual(self.run_cli("--pick", "work", "--allow-unsandboxed")[1].strip(), "yolo")
        os.environ["AGENT_RUN_ALLOW_UNSANDBOXED"] = "yolo"
        self.assertEqual(self.run_cli("--pick", "work")[1].strip(), "yolo")

    def test_new_agent_from_config_is_unsandboxed_by_default(self):
        cfg = Path(self.env["XDG_CONFIG_HOME"]) / "agent-run" / "agents.json"
        cfg.write_text(json.dumps({"newbie": {"bin": sys.executable, "base": [sys.executable, str(FAKE), "ok"],
                                              "prompt": "stdin", "modes": {"work": []}}}))
        os.environ["AGENT_RUN_ORDER"] = "newbie"
        self.assertEqual(self.run_cli("newbie", "work", str(self.wt))[0], 2)

    def test_work_needs_linked_worktree(self):
        self.agents({"safe": fake("ok")}, ["safe"])
        code, _, err = self.run_cli("safe", "work", str(self.repo))
        self.assertEqual(code, 2)
        self.assertIn("linked worktree", err)
        self.assertEqual(self.run_cli("safe", "work", str(self.wt))[0], 0)

    def test_refuses_real_default_branch(self):
        self.agents({"safe": fake("ok")}, ["safe"])
        origin = Path(self.tmp.name) / "origin.git"
        subprocess.run(["git", "init", "-q", "--bare", str(origin)], check=True)
        git(self.repo, "switch", "-q", "-c", "develop")
        git(self.repo, "remote", "add", "origin", str(origin))
        git(self.repo, "push", "-q", "origin", "develop")
        git(self.repo, "remote", "set-head", "origin", "develop")
        code, _, err = self.run_cli("safe", "edit", str(self.repo))
        self.assertEqual(code, 2)
        self.assertIn("develop", err)


class Running(Base):
    def test_prompt_by_stdin_and_arg(self):
        self.agents({"s": fake("ok"), "a": fake("ok", prompt="arg")}, ["s", "a"])
        self.assertIn("pong:hi there", self.run_cli("s", "read", str(self.repo), stdin="hi there")[1])
        self.assertIn("pong:hi there", self.run_cli("a", "read", str(self.repo), stdin="hi there")[1])

    def test_arg_prompt_size_limit(self):
        self.agents({"a": fake("ok", prompt="arg")}, ["a"])
        self.assertEqual(self.run_cli("a", "read", str(self.repo), stdin="x" * 200_000)[0], 2)

    def test_fallback_when_nothing_changed(self):
        self.agents({"bad": fake("fail"), "good": fake("ok")}, ["bad", "good"])
        code, out, err = self.run_cli("auto", "edit", str(self.repo))
        self.assertEqual(code, 0)
        self.assertIn("falling back to good", err)
        self.assertIn("pong:hello", out)
        self.assertEqual(self.run_cli("--pick", "edit")[1].strip(), "good")  # bad is now unhealthy

    def test_no_fallback_after_partial_work(self):
        self.agents({"messy": fake("write-fail"), "good": fake("ok")}, ["messy", "good"])
        code, out, err = self.run_cli("auto", "edit", str(self.repo))
        self.assertNotEqual(code, 0)
        self.assertNotIn("falling back", err)
        self.assertTrue((self.repo / "dirty.txt").exists())

    def test_empty_answer_marks_unhealthy(self):
        self.agents({"mute": fake("empty")}, ["mute"])
        code, _, _ = self.run_cli("mute", "read", str(self.repo))
        self.assertEqual(code, 1)
        self.assertFalse(json.loads(Path(self.env["AGENT_RUN_HEALTH"]).read_text())["mute"]["ok"])

    def _assert_dead(self, pidfile):
        pid = int(pidfile.read_text())
        for _ in range(50):
            try:
                os.kill(pid, 0)
            except ProcessLookupError:
                return
            time.sleep(0.1)
        os.kill(pid, 9)
        self.fail("child process survived")

    def test_timeout_kills_process_group(self):
        pidfile = Path(self.tmp.name) / "pid"
        os.environ["FAKE_PIDFILE"] = str(pidfile)
        os.environ["AGENT_RUN_TIMEOUT"] = "2"
        self.agents({"slow": fake("hang")}, ["slow"])
        code, _, _ = self.run_cli("slow", "read", str(self.repo))
        self.assertEqual(code, 124)
        self._assert_dead(pidfile)

    def test_leftover_children_are_stopped(self):
        pidfile = Path(self.tmp.name) / "pid"
        os.environ["FAKE_PIDFILE"] = str(pidfile)
        self.agents({"leaky": fake("leak")}, ["leaky"])
        self.assertEqual(self.run_cli("leaky", "read", str(self.repo))[0], 0)
        self._assert_dead(pidfile)


class Families(unittest.TestCase):
    def test_family_from_model(self):
        a = ar.ADAPTERS
        self.assertEqual(ar.family_of(a, "droid"), "anthropic")
        self.assertEqual(ar.family_of(a, "droid", "gpt-5.5"), "openai")
        self.assertEqual(ar.family_of(a, "pi", "google/gemini-3.1-pro"), "google")
        self.assertEqual(ar.family_of(a, "pi"), "unknown")


if __name__ == "__main__":
    unittest.main()


class BuiltinAdapters(unittest.TestCase):
    """Guards on built-in adapter flags that were checked against the real CLIs."""

    def test_read_modes_never_skip_permissions(self):
        for name, spec in ar.ADAPTERS.items():
            flags = " ".join(spec["modes"].get("read", []))
            for bad in ("dangerously", "yolo", "bypass", "--force", "allow-all"):
                self.assertNotIn(bad, flags, f"{name} read mode")

    def test_agy_read_allows_file_reads_only(self):
        read = ar.ADAPTERS["agy"]["modes"]["read"]
        settings = json.loads(read[read.index("--settings") + 1])
        self.assertEqual(settings["permissions"]["allow"], ["read_file(*)"])
        self.assertIn("plan", read)
