"""install.sh against a fake HOME and fake harness CLIs. Run: python3 -m unittest discover -s tests"""
import os
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path

PACK = Path(__file__).resolve().parent.parent
SKILLS = sorted(p.name for p in (PACK / "skills").iterdir() if (p / "SKILL.md").is_file())


class Install(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name) / "home"
        self.bin = Path(self.tmp.name) / "bin"
        self.home.mkdir()
        self.bin.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def harness(self, *names):
        for n in names:
            f = self.bin / n
            f.write_text("#!/bin/sh\nexit 0\n")
            f.chmod(f.stat().st_mode | stat.S_IEXEC)

    def run_install(self, *args):
        env = {"HOME": str(self.home), "PATH": f"{self.bin}:/usr/bin:/bin"}
        return subprocess.run(["bash", str(PACK / "install.sh"), *args], env=env, capture_output=True, text=True)

    def linked(self, rel):
        d = self.home / rel
        return sorted(p.name for p in d.iterdir() if p.is_symlink()) if d.is_dir() else []

    def test_links_only_detected_harnesses(self):
        self.harness("claude", "codex", "droid")
        r = self.run_install()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.linked(".claude/skills"), SKILLS)
        self.assertEqual(self.linked(".agents/skills"), SKILLS)
        self.assertEqual(self.linked(".factory/skills"), SKILLS)
        self.assertFalse((self.home / ".cursor").exists())
        for s in SKILLS:
            self.assertEqual(os.readlink(self.home / ".agents/skills" / s), str(PACK / "skills" / s))

    def test_shared_folder_listed_once(self):
        self.harness("codex", "pi", "gemini")
        r = self.run_install()
        self.assertEqual(r.stdout.count(str(self.home / ".agents/skills")), 1)
        self.assertIn("codex,pi,gemini", r.stdout)

    def test_kimi_follows_first_existing_folder(self):
        self.harness("kimi")
        (self.home / ".config/agents/skills").mkdir(parents=True)
        self.assertEqual(self.run_install().returncode, 0)
        self.assertEqual(self.linked(".config/agents/skills"), SKILLS)
        self.assertEqual(self.linked(".agents/skills"), [])

    def test_existing_skill_is_never_replaced(self):
        self.harness("codex")
        mine = self.home / ".agents/skills/handoff"
        mine.mkdir(parents=True)
        (mine / "SKILL.md").write_text("mine\n")
        r = self.run_install()
        self.assertEqual(r.returncode, 3)
        self.assertIn("skipped handoff", r.stdout)
        self.assertEqual((mine / "SKILL.md").read_text(), "mine\n")
        self.assertFalse(mine.is_symlink())

    def test_rerun_is_idempotent_and_uninstall_removes_only_ours(self):
        self.harness("codex")
        other = self.home / ".agents/skills/other"
        other.parent.mkdir(parents=True)
        other.symlink_to(self.tmp.name)
        self.run_install()
        r = self.run_install()
        self.assertEqual(r.returncode, 0)
        self.assertNotIn("linked", r.stdout)
        self.run_install("--uninstall")
        self.assertEqual(self.linked(".agents/skills"), ["other"])

    def test_dry_run_changes_nothing(self):
        self.harness("claude", "codex")
        r = self.run_install("--dry-run")
        self.assertEqual(r.returncode, 0)
        self.assertIn("would: ln -s", r.stdout)
        self.assertEqual(list(self.home.iterdir()), [])

    def test_project_scope(self):
        proj = Path(self.tmp.name) / "proj"
        proj.mkdir()
        r = self.run_install("--project", str(proj), "--only", "claude,codex,droid,cursor-agent,opencode")
        self.assertEqual(r.returncode, 0, r.stderr)
        for d in (".claude/skills", ".agents/skills", ".factory/skills", ".cursor/skills", ".opencode/skills"):
            self.assertEqual(sorted(p.name for p in (proj / d).iterdir()), SKILLS, d)
        self.assertEqual(list(self.home.iterdir()), [])

    def test_no_harness_found(self):
        r = self.run_install()
        self.assertEqual(r.returncode, 1)
        self.assertIn("no supported harness", r.stderr)


if __name__ == "__main__":
    unittest.main()
