"""End-to-end tests for factory-ship and factory-done against a local bare origin and a fake `gh`.

No network, no GitHub: origin's fetch URL looks like GitHub (the scripts read owner/repo from it) while
its push URL is a local bare repo. Run: python3 -m unittest discover -s scripts/tests
"""
import json
import os
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent
FAKE_GH = r'''#!/usr/bin/env python3
import json, os, sys
state_file = os.environ["FAKE_GH_STATE"]
state = json.load(open(state_file)) if os.path.exists(state_file) else {"calls": [], "prs": {}}
args = sys.argv[1:]
state["calls"].append(args)
out, code = "", 0
if args[:2] == ["repo", "view"]:
    out = "main"
elif args[:2] == ["pr", "view"]:
    pr = state["prs"].get(args[2])
    if not pr:
        code = 1
    elif "url,state" in args:
        out = pr["url"] if pr["state"] == "OPEN" else ""
    else:
        out = pr["state"]
elif args[:2] == ["pr", "create"]:
    head = args[args.index("--head") + 1]
    state["prs"][head] = {"url": "https://github.com/acme/app/pull/1", "state": "OPEN",
                          "draft": "--draft" in args, "base": args[args.index("--base") + 1]}
    out = state["prs"][head]["url"]
elif args[:2] == ["pr", "edit"]:
    pass
json.dump(state, open(state_file, "w"))
if out:
    print(out)
sys.exit(code)
'''


def sh(*cmd, cwd=None, env=None, check=True):
    return subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, check=check)


class FactoryScripts(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        t = Path(self.tmp.name)
        bindir = t / "bin"
        bindir.mkdir()
        gh = bindir / "gh"
        gh.write_text(FAKE_GH)
        gh.chmod(gh.stat().st_mode | stat.S_IEXEC)
        self.state = t / "gh.json"
        self.env = {**os.environ, "PATH": f"{bindir}:{os.environ['PATH']}", "FAKE_GH_STATE": str(self.state),
                    "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@invalid",
                    "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@invalid"}
        self.main = t / "app"
        self.main.mkdir()
        g = lambda *a: sh("git", "-C", str(self.main), *a, env=self.env)
        g("init", "-q", "-b", "main")
        # Ignore the developer's global excludes so the guards in factory-ship are what is tested.
        g("config", "core.excludesFile", os.devnull)
        (self.main / "README.md").write_text("app\n")
        g("add", "-A")
        g("commit", "-q", "-m", "init")
        # The origin gets main by cloning, never by pushing to main (guards may block that, rightly).
        self.bare = t / "origin.git"
        sh("git", "clone", "-q", "--bare", str(self.main), str(self.bare), env=self.env)
        g("remote", "add", "origin", "https://github.com/acme/app.git")
        g("remote", "set-url", "--push", "origin", str(self.bare))
        g("update-ref", "refs/remotes/origin/main", "HEAD")
        self.wt = t / "app.wt" / "eng-1"
        g("worktree", "add", "-q", "-b", "claude/eng-1-fix", str(self.wt), "origin/main")
        self.body = t / "body.md"
        self.body.write_text("## What\n- fix\n")

    def tearDown(self):
        self.tmp.cleanup()

    def ship(self, title="fix(app): handle empty input (ENG-1)", check=False):
        return sh(str(SCRIPTS / "factory-ship"), str(self.wt), title, str(self.body), env=self.env, check=check)

    def gh_state(self):
        return json.loads(self.state.read_text())

    def test_ship_commits_pushes_and_opens_draft_pr(self):
        (self.wt / "fix.py").write_text("print('ok')\n")
        r = self.ship()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("PR: https://github.com/acme/app/pull/1", r.stdout)
        pushed = sh("git", "--git-dir", str(self.bare), "log", "--format=%s", "claude/eng-1-fix").stdout
        self.assertIn("fix(app): handle empty input (ENG-1)", pushed)
        pr = self.gh_state()["prs"]["claude/eng-1-fix"]
        self.assertTrue(pr["draft"])
        self.assertEqual(pr["base"], "main")
        self.assertTrue(all("-R" in c and "acme/app" in c for c in self.gh_state()["calls"] if c[0] == "pr"))

    def test_second_ship_updates_body_instead_of_new_pr(self):
        (self.wt / "fix.py").write_text("print('ok')\n")
        self.assertEqual(self.ship().returncode, 0)
        (self.wt / "fix.py").write_text("print('better')\n")
        r = self.ship("fix(app): tighten check (ENG-1)")
        self.assertEqual(r.returncode, 0, r.stderr)
        calls = [c[:2] for c in self.gh_state()["calls"]]
        self.assertEqual(calls.count(["pr", "create"]), 1)
        self.assertIn(["pr", "edit"], calls)

    def test_ship_refuses_env_file(self):
        (self.wt / ".env").write_text("SECRET=1\n")
        r = self.ship()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("env files", r.stderr)
        self.assertEqual(sh("git", "-C", str(self.wt), "diff", "--cached", "--name-only").stdout, "")

    def test_ship_allows_env_example(self):
        (self.wt / ".env.example").write_text("SECRET=\n")
        self.assertEqual(self.ship().returncode, 0)

    def test_ship_refuses_tool_output(self):
        (self.wt / "node_modules").mkdir()
        (self.wt / "node_modules" / "x.js").write_text("x\n")
        r = self.ship()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("tool output", r.stderr)

    def test_ship_refuses_default_branch(self):
        sh("git", "-C", str(self.wt), "switch", "-q", "-c", "main-copy", env=self.env)
        sh("git", "-C", str(self.wt), "branch", "-q", "-D", "claude/eng-1-fix", env=self.env)
        sh("git", "-C", str(self.main), "switch", "-q", "--detach", env=self.env)
        sh("git", "-C", str(self.wt), "switch", "-q", "main", env=self.env)
        (self.wt / "fix.py").write_text("x\n")
        r = self.ship()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("refusing to ship from main", r.stderr)

    def test_ship_refuses_empty_change(self):
        r = self.ship()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("no commits", r.stderr)

    def test_done_refuses_open_pr_then_cleans_after_merge(self):
        (self.wt / "fix.py").write_text("print('ok')\n")
        self.assertEqual(self.ship().returncode, 0)
        done = lambda: sh(str(SCRIPTS / "factory-done"), str(self.wt), env=self.env, check=False)
        r = done()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("OPEN", r.stderr)
        state = self.gh_state()
        state["prs"]["claude/eng-1-fix"]["state"] = "MERGED"
        self.state.write_text(json.dumps(state))
        r = done()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertFalse(self.wt.exists())
        branches = sh("git", "-C", str(self.main), "branch", "--list", "claude/eng-1-fix").stdout
        self.assertEqual(branches.strip(), "")

    def test_done_refuses_uncommitted_changes(self):
        (self.wt / "fix.py").write_text("print('ok')\n")
        self.assertEqual(self.ship().returncode, 0)
        state = self.gh_state()
        state["prs"]["claude/eng-1-fix"]["state"] = "MERGED"
        self.state.write_text(json.dumps(state))
        (self.wt / "wip.txt").write_text("unsaved\n")
        r = sh(str(SCRIPTS / "factory-done"), str(self.wt), env=self.env, check=False)
        self.assertNotEqual(r.returncode, 0)
        self.assertTrue(self.wt.exists())


if __name__ == "__main__":
    unittest.main()
