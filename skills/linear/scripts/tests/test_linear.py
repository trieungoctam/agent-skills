"""linear.py against a local fake GraphQL server. No network, no real workspace.
Run: python3 -m unittest discover -s scripts/tests"""
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "linear.py"
KEY = "lin_api_TESTSECRET123"

TEAM = {"id": "t1", "key": "ENG", "name": "Engineering"}
STATES = [{"id": "s1", "name": "Todo", "type": "unstarted", "position": 1},
          {"id": "s2", "name": "Ready", "type": "unstarted", "position": 2},
          {"id": "s3", "name": "In Progress", "type": "started", "position": 3}]
LABELS = [{"id": "g1", "name": "agent", "isGroup": True, "parent": None, "team": {"key": "ENG"}},
          {"id": "l1", "name": "codex", "isGroup": False, "parent": {"name": "agent"}, "team": {"key": "ENG"}},
          {"id": "l4", "name": "codex", "isGroup": False, "parent": {"name": "tool"}, "team": {"key": "ENG"}},
          {"id": "l5", "name": "claude", "isGroup": False, "parent": {"name": "agent"}, "team": {"key": "ENG"}},
          {"id": "l2", "name": "bug", "isGroup": False, "parent": None, "team": None},
          {"id": "l3", "name": "Bug", "isGroup": False, "parent": None, "team": {"key": "ENG"}}]


def make_issue(key, prio, created, desc=""):
    return {"id": f"id-{key}", "identifier": key, "title": f"title {key}", "url": f"https://linear.app/x/issue/{key}",
            "branchName": f"eng/{key.lower()}", "priority": prio, "description": desc,
            "state": {"id": "s2", "name": "Ready", "type": "unstarted"}, "team": {"id": "t1", "key": "ENG"},
            "project": None, "labels": {"nodes": []}, "delegate": None, "assignee": None, "createdAt": created}


class Fake:
    def __init__(self):
        self.calls = []
        self.issues = [make_issue("ENG-1", 0, "2026-01-01", "Repo: acme/app"),
                       make_issue("ENG-2", 3, "2026-01-03", "Repo: acme/app"),
                       make_issue("ENG-3", 1, "2026-01-05", "Repo: other/thing"),
                       make_issue("ENG-4", 3, "2026-01-02", "Repo: acme/app")]
        self.comments = [{"id": "c-other", "body": "## Agent Workpad\nby a human", "url": "u1", "user": {"isMe": False}}]
        self.docs = [{"id": "d1", "title": "01 Objective", "url": "du1", "updatedAt": "x"}]
        self.rate_limited = False

    def answer(self, op, v):
        if self.rate_limited:
            return {"errors": [{"message": "slow down", "extensions": {"code": "RATELIMITED"}}]}
        if op == "Me":
            return {"data": {"viewer": {"name": "Ana", "email": "ana@example.com"},
                             "organization": {"name": "Acme", "urlKey": "acme"}}}
        if op == "Team":
            return {"data": {"teams": {"nodes": [TEAM] if v["key"].lower() == "eng" else []}}}
        if op == "States":
            return {"data": {"workflowStates": {"nodes": list(reversed(STATES))}}}
        if op == "Labels":
            return {"data": {"issueLabels": {"nodes": LABELS}}}
        if op == "Issue":
            found = [i for i in self.issues if i["identifier"] == v["id"]]
            return {"data": {"issue": found[0]}} if found else {"errors": [{"message": "Entity not found: Issue"}]}
        if op == "Issues":
            return {"data": {"issues": {"nodes": self.issues}}}
        if op == "IssueUpdate":
            return {"data": {"issueUpdate": {"success": True, "issue": {"identifier": "ENG-2", "state": {"name": "In Progress"},
                                                                         "labels": {"nodes": []}, "url": "u"}}}}
        if op == "Comments":
            return {"data": {"issue": {"comments": {"nodes": self.comments}}}}
        if op == "CommentUpdate":
            return {"data": {"commentUpdate": {"success": True, "comment": {"id": v["id"], "url": "cu"}}}}
        if op == "CommentCreate":
            self.comments.append({"id": "c-new", "body": v["input"]["body"], "url": "cn", "user": {"isMe": True}})
            return {"data": {"commentCreate": {"success": True, "comment": {"id": "c-new", "url": "cn"}}}}
        if op == "Project":
            return {"data": {"projects": {"nodes": [{"id": "p1", "name": "GROW-42 checkout", "url": "pu",
                                                     "teams": {"nodes": [TEAM]}, "documents": {"nodes": self.docs}}]
                                          if v["name"].lower() == "grow-42 checkout" else []}}}
        if op == "DocUpdate":
            return {"data": {"documentUpdate": {"success": True, "document": {"id": v["id"], "title": "t", "url": "du"}}}}
        if op == "DocCreate":
            return {"data": {"documentCreate": {"success": True, "document": {"id": "d2", "title": v["input"]["title"],
                                                                                "url": "dn"}}}}
        if op == "UpdatePost":
            return {"data": {"projectUpdateCreate": {"success": True, "projectUpdate": {
                "id": "u1", "url": "uu", "health": v["input"]["health"]}}}}
        return {"errors": [{"message": f"fake does not know {op}"}]}


class Handler(BaseHTTPRequestHandler):
    fake: Fake = None

    def do_POST(self):
        req = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.fake.calls.append({"op": req["operationName"], "vars": req["variables"], "query": req["query"],
                                "auth": self.headers.get("Authorization")})
        out = json.dumps(self.fake.answer(req["operationName"], req["variables"])).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(out)

    def log_message(self, *args):
        pass


class LinearCLI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = HTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()

    def setUp(self):
        self.fake = Fake()
        Handler.fake = self.fake
        self.env = {**os.environ, "LINEAR_API_URL": f"http://127.0.0.1:{self.server.server_port}/graphql",
                    "LINEAR_API_KEY": KEY}
        self.env.pop("LINEAR_API_KEY_FILE", None)

    def run_cli(self, *args, stdin=None, env=None):
        r = subprocess.run([sys.executable, str(SCRIPT), *args], input=stdin, capture_output=True, text=True,
                           env=env or self.env, timeout=30)
        self.assertNotIn(KEY, r.stdout + r.stderr, "the API key must never be printed")
        return r

    def ops(self):
        return [c["op"] for c in self.fake.calls]

    def test_missing_key_exits_4(self):
        env = {k: v for k, v in self.env.items() if k != "LINEAR_API_KEY"}
        r = self.run_cli("whoami", env=env)
        self.assertEqual(r.returncode, 4)
        self.assertIn("LINEAR_API_KEY", r.stderr)
        self.assertEqual(self.fake.calls, [])

    def test_key_from_file_and_raw_header(self):
        with tempfile.NamedTemporaryFile("w", delete=False) as fh:
            fh.write(KEY + "\n")
        env = {k: v for k, v in self.env.items() if k != "LINEAR_API_KEY"}
        env["LINEAR_API_KEY_FILE"] = fh.name
        r = self.run_cli("--json", "whoami", env=env)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout)["organization"]["urlKey"], "acme")
        self.assertEqual(self.fake.calls[0]["auth"], KEY)
        os.unlink(fh.name)

    def test_states_in_workflow_order(self):
        r = self.run_cli("--json", "states", "--team", "eng")
        self.assertEqual([s["name"] for s in json.loads(r.stdout)], ["Todo", "Ready", "In Progress"])

    def test_unknown_team_lists_nothing_and_exits_3(self):
        r = self.run_cli("states", "--team", "NOPE")
        self.assertEqual(r.returncode, 3)

    def test_update_resolves_state_name_to_id(self):
        r = self.run_cli("issue", "update", "ENG-2", "--state", "in progress", "--add-label", "agent/codex")
        self.assertEqual(r.returncode, 0, r.stderr)
        upd = [c for c in self.fake.calls if c["op"] == "IssueUpdate"][0]["vars"]
        self.assertEqual(upd["id"], "id-ENG-2")
        self.assertEqual(upd["input"], {"stateId": "s3", "addedLabelIds": ["l1"]})

    def test_group_label_by_path_and_by_unique_name(self):
        r = self.run_cli("issue", "update", "ENG-2", "--add-label", "Agent/Codex", "--add-label", "claude")
        self.assertEqual(r.returncode, 0, r.stderr)
        upd = [c for c in self.fake.calls if c["op"] == "IssueUpdate"][0]["vars"]
        self.assertEqual(upd["input"]["addedLabelIds"], ["l1", "l5"])

    def test_same_name_in_two_groups_asks_for_the_path(self):
        r = self.run_cli("issue", "update", "ENG-2", "--add-label", "codex")
        self.assertEqual(r.returncode, 3)
        self.assertIn("agent/codex", r.stderr)
        self.assertIn("tool/codex", r.stderr)

    def test_a_group_itself_cannot_be_applied(self):
        r = self.run_cli("issue", "update", "ENG-2", "--add-label", "agent")
        self.assertEqual(r.returncode, 3)
        self.assertNotIn("IssueUpdate", self.ops())

    def test_ambiguous_label_is_refused(self):
        r = self.run_cli("issue", "update", "ENG-2", "--add-label", "bug")
        self.assertEqual(r.returncode, 3)
        self.assertIn("2 labels are named 'bug'", r.stderr)
        self.assertNotIn("IssueUpdate", self.ops())

    def test_unknown_state_lists_options(self):
        r = self.run_cli("issue", "update", "ENG-2", "--state", "Shipped")
        self.assertEqual(r.returncode, 3)
        self.assertIn("In Progress", r.stderr)

    def test_missing_issue_exits_3(self):
        r = self.run_cli("issue", "get", "ENG-999")
        self.assertEqual(r.returncode, 3)

    def test_upsert_never_edits_someone_elses_comment(self):
        r = self.run_cli("--json", "comment", "upsert", "ENG-2", "--marker", "## Agent Workpad", "--body-file", "-",
                         stdin="plan v1")
        self.assertEqual(json.loads(r.stdout)["action"], "created")
        self.assertNotIn("CommentUpdate", self.ops())
        created = [c for c in self.fake.calls if c["op"] == "CommentCreate"][0]["vars"]["input"]["body"]
        self.assertTrue(created.startswith("## Agent Workpad"))
        r = self.run_cli("--json", "comment", "upsert", "ENG-2", "--marker", "## Agent Workpad", "--body-file", "-",
                         stdin="## Agent Workpad\nplan v2")
        self.assertEqual(json.loads(r.stdout)["action"], "updated")
        upd = [c for c in self.fake.calls if c["op"] == "CommentUpdate"][0]["vars"]
        self.assertEqual(upd["id"], "c-new")

    def test_doc_upsert_updates_by_title_or_creates(self):
        r = self.run_cli("--json", "doc", "upsert", "--project", "GROW-42 checkout", "--title", "01 objective",
                         "--body-file", "-", stdin="# Objective")
        self.assertEqual(json.loads(r.stdout)["action"], "updated")
        r = self.run_cli("--json", "doc", "upsert", "--project", "GROW-42 checkout", "--title", "02 Lever",
                         "--body-file", "-", stdin="# Lever")
        self.assertEqual(json.loads(r.stdout)["action"], "created")
        created = [c for c in self.fake.calls if c["op"] == "DocCreate"][0]["vars"]["input"]
        self.assertEqual(created, {"projectId": "p1", "title": "02 Lever", "content": "# Lever"})

    def test_update_post_maps_health(self):
        r = self.run_cli("--json", "update", "post", "--project", "GROW-42 checkout", "--health", "at-risk",
                         "--body-file", "-", stdin="D7: guardrail drifting")
        self.assertEqual(json.loads(r.stdout)["health"], "atRisk")

    def test_pick_orders_by_priority_then_age_and_filters_repo(self):
        r = self.run_cli("--json", "pick", "--team", "ENG")
        self.assertEqual(json.loads(r.stdout)["key"], "ENG-3")  # urgent first
        r = self.run_cli("--json", "pick", "--team", "ENG", "--repo", "acme/app")
        self.assertEqual(json.loads(r.stdout)["key"], "ENG-4")  # medium, older than ENG-2; no-priority last
        flt = [c for c in self.fake.calls if c["op"] == "Issues"][0]["vars"]["filter"]
        self.assertEqual(flt["state"], {"name": {"eqIgnoreCase": "Ready"}})

    def test_pick_nothing_exits_3(self):
        r = self.run_cli("pick", "--team", "ENG", "--repo", "nobody/none")
        self.assertEqual(r.returncode, 3)

    def test_rate_limit_exits_5(self):
        self.fake.rate_limited = True
        r = self.run_cli("teams")
        self.assertEqual(r.returncode, 5)

    def test_no_delete_command_exists(self):
        r = self.run_cli("--help")
        self.assertNotIn("delete", r.stdout.split("There is no delete")[0].lower())


if __name__ == "__main__":
    unittest.main()
