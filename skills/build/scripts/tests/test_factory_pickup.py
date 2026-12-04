"""factory-pickup with a fake gh and a fake Linear API. No network.
Run: python3 -m unittest discover -s scripts/tests"""
import json
import os
import stat
import subprocess
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent
GH = r'''#!/usr/bin/env python3
import os, sys
a = sys.argv[1:]
if a[:2] == ["repo", "view"]: print("main")
elif a[:2] == ["run", "list"]: print("[]")
elif a[:2] == ["pr", "list"]: print(os.environ.get("FAKE_PRS", "[]"))
'''


def issue(key, state, prio, desc):
    return {"id": key, "identifier": key, "title": f"title {key}", "url": f"https://linear.app/x/{key}",
            "branchName": key.lower(), "priority": prio, "description": desc, "createdAt": "2026-01-01",
            "state": {"id": state, "name": state, "type": "unstarted"}, "team": {"id": "t1", "key": "ENG"},
            "project": None, "labels": {"nodes": []}, "delegate": None, "assignee": None}


class Linear(BaseHTTPRequestHandler):
    issues = []

    def do_POST(self):
        req = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        op, v = req["operationName"], req["variables"]
        if op == "Team":
            data = {"teams": {"nodes": [{"id": "t1", "key": "ENG", "name": "Eng"}]}}
        else:  # Issues
            want = v["filter"]["state"]["name"]["eqIgnoreCase"].lower()
            data = {"issues": {"nodes": [i for i in self.issues if i["state"]["name"].lower() == want]}}
        body = json.dumps({"data": data}).encode()
        self.send_response(200)
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


class Pickup(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = HTTPServer(("127.0.0.1", 0), Linear)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        t = Path(self.tmp.name)
        (t / "bin").mkdir()
        gh = t / "bin" / "gh"
        gh.write_text(GH)
        gh.chmod(gh.stat().st_mode | stat.S_IEXEC)
        self.repo = t / "app"
        self.repo.mkdir()
        for args in (["init", "-q", "-b", "main"], ["remote", "add", "origin", "https://github.com/acme/app.git"]):
            subprocess.run(["git", "-C", str(self.repo), *args], check=True)
        self.state = t / "state"
        self.env = {**os.environ, "PATH": f"{t / 'bin'}:{os.environ['PATH']}", "LINEAR_API_KEY": "lin_api_x",
                    "LINEAR_API_URL": f"http://127.0.0.1:{self.server.server_port}/graphql",
                    "FACTORY_STATE_DIR": str(self.state)}
        self.env.pop("FACTORY_FOREMAN", None)
        Linear.issues = [issue("ENG-1", "Ready", 3, "Repo: acme/app"), issue("ENG-2", "Ready", 1, "Repo: other/x"),
                         issue("ENG-3", "Ready", 2, "Repo: acme/app")]

    def tearDown(self):
        self.tmp.cleanup()

    def pickup(self, *extra, env=None):
        return subprocess.run([str(SCRIPTS / "factory-pickup"), str(self.repo), "--team", "ENG", *extra],
                              env=env or self.env, capture_output=True, text=True, timeout=60)

    def test_dry_run_picks_highest_priority_for_this_repo(self):
        r = self.pickup()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("KEY=ENG-3", r.stdout)  # ENG-2 is more urgent but for another repo
        self.assertIn("dry run", r.stdout)

    def test_kill_switch(self):
        self.state.mkdir(parents=True)
        (self.state / "pickup.disabled").touch()
        r = self.pickup()
        self.assertEqual(r.returncode, 0)
        self.assertIn("skip: ", r.stdout)
        self.assertNotIn("KEY=", r.stdout)

    def test_wip_limit(self):
        Linear.issues += [issue("ENG-8", "In Progress", 3, ""), issue("ENG-9", "In Review", 3, "")]
        r = self.pickup("--max-wip", "2")
        self.assertIn("skip: 2 issues already", r.stdout)

    def test_nothing_ready(self):
        Linear.issues = []
        r = self.pickup()
        self.assertEqual(r.returncode, 0)
        self.assertIn("skip: no issue in Ready", r.stdout)

    def test_foreman_runs_with_key_and_logs(self):
        env = {**self.env, "FACTORY_FOREMAN": "echo foreman-started-on {key} > picked.txt"}
        r = self.pickup(env=env)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual((self.repo / "picked.txt").read_text().strip(), "foreman-started-on ENG-3")
        report = next((self.state / "pickup").glob("*.md")).read_text()
        self.assertIn("KEY=ENG-3", report)
        self.assertIn("## Foreman (exit 0)", report)

    def test_review_queue_full_skips(self):
        prs = [{"headRefName": f"codex/eng-{i}-x", "isDraft": False} for i in range(5)]
        r = self.pickup(env={**self.env, "FAKE_PRS": json.dumps(prs)})
        self.assertEqual(r.returncode, 0)
        self.assertIn("review queue full", r.stdout)
        self.assertNotIn("KEY=", r.stdout)

    def test_foreman_usage_limit_is_a_skip(self):
        env = {**self.env, "FACTORY_FOREMAN": "echo 'You have hit your 5-hour limit · resets 4am'"}
        r = self.pickup(env=env)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("skip: the foreman hit its usage limit", r.stdout)


if __name__ == "__main__":
    unittest.main()
