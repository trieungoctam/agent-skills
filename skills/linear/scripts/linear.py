#!/usr/bin/env python3
"""linear.py: read and write Linear from any harness, with the standard library only (Python 3.9+).

Auth: a personal API key in LINEAR_API_KEY (or a file named by LINEAR_API_KEY_FILE). The key is never printed.
Create one in Linear: Settings > Account > Security & access > API keys (Read for read-only use, Write to change).

Usage: linear.py [--json] <command> ...
  whoami                                         who the key belongs to, and the workspace
  teams                                          teams with their keys
  states  --team KEY                             workflow statuses in order, with their type
  labels  [--team KEY]                           issue labels
  issue get KEY                                  one issue: status, labels, project, branch, description
  issue list --team KEY [--state S] [--label L] [--project P] [--limit N]
  issue create --team KEY --title T [--body-file F] [--project P] [--label L ...] [--state S]
               [--parent KEY] [--priority 0-4]
  issue update KEY [--state S] [--add-label L ...] [--remove-label L ...] [--title T] [--body-file F]
  comment add KEY --body-file F                  new comment
  comment upsert KEY --marker TEXT --body-file F edit your own comment that starts with TEXT, or add it
  link KEY --url URL --title T                   attach a link (PR, readout, dashboard) to an issue
  project get NAME                               project with its documents
  project create --team KEY --name N [--summary S] [--body-file F]
  doc get --project P --title T                  print a project document
  doc upsert --project P --title T --body-file F create or replace a project document by title
  update post --project P --health on-track|at-risk|off-track --body-file F
  pick --team KEY [--state Ready] [--label L] [--repo OWNER/REPO]
                                                 the next issue to work on: highest priority, then oldest

--body-file - reads from stdin. Names (status, label, project) match case-insensitively and must be unique;
a label inside a label group can be named `group/label`, e.g. agent/codex.
There is no delete command on purpose.

Exit code: 0 ok, 1 API error, 2 usage, 3 not found or ambiguous, 4 no or bad API key, 5 rate limited.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional

API_URL = os.environ.get("LINEAR_API_URL", "https://api.linear.app/graphql")
PRIORITY = {0: "No priority", 1: "Urgent", 2: "High", 3: "Medium", 4: "Low"}
HEALTH = {"on-track": "onTrack", "at-risk": "atRisk", "off-track": "offTrack"}


class LinearError(Exception):
    def __init__(self, message: str, code: int = 1):
        super().__init__(message)
        self.code = code


# ---------------------------------------------------------------- transport

def api_key() -> str:
    key = os.environ.get("LINEAR_API_KEY", "").strip()
    path = os.environ.get("LINEAR_API_KEY_FILE", "")
    if not key and path:
        try:
            with open(os.path.expanduser(path), encoding="utf-8") as fh:
                key = fh.read().strip()
        except OSError as exc:
            raise LinearError(f"cannot read LINEAR_API_KEY_FILE: {exc.strerror}", 4)
    if not key:
        raise LinearError("set LINEAR_API_KEY (Settings > Account > Security & access > API keys)", 4)
    return key


def gql(operation: str, query: str, variables: Optional[dict] = None) -> dict:
    body = json.dumps({"operationName": operation, "query": query, "variables": variables or {}}).encode()
    key = api_key()
    req = urllib.request.Request(API_URL, data=body, method="POST", headers={
        "Content-Type": "application/json",
        # Personal API keys go in the header as is; OAuth access tokens need the Bearer prefix.
        "Authorization": f"Bearer {key}" if key.startswith("lin_oauth") else key,
        "User-Agent": "product-factory-linear/1",
    })
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        try:
            payload = json.loads(exc.read().decode("utf-8"))
        except (ValueError, OSError):
            raise LinearError(f"HTTP {exc.code} from Linear", 4 if exc.code in (401, 403) else 1)
        if exc.code in (401, 403) and not payload.get("errors"):
            raise LinearError("Linear rejected the API key", 4)
    except urllib.error.URLError as exc:
        raise LinearError(f"cannot reach Linear: {exc.reason}")
    errors = payload.get("errors") or []
    if errors:
        codes = {str((e.get("extensions") or {}).get("code", "")).upper() for e in errors}
        message = "; ".join(e.get("message", "error") for e in errors)
        if "RATELIMITED" in codes:
            raise LinearError(f"rate limited by Linear: {message}", 5)
        if codes & {"AUTHENTICATION_ERROR", "FORBIDDEN"}:
            raise LinearError(f"Linear refused the API key: {message}", 4)
        raise LinearError(message)
    return payload.get("data") or {}


def body_from(path: Optional[str]) -> Optional[str]:
    if path is None:
        return None
    if path == "-":
        return sys.stdin.read()
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def one(items: List[dict], what: str, name: str, key: str = "name") -> dict:
    exact = [i for i in items if str(i.get(key, "")).lower() == name.lower()]
    if len(exact) == 1:
        return exact[0]
    if not exact:
        options = ", ".join(sorted({str(i.get(key)) for i in items})[:20]) or "none"
        raise LinearError(f"no {what} named '{name}' (have: {options})", 3)
    raise LinearError(f"{len(exact)} {what}s are named '{name}'; use a more specific name or the ID", 3)


# ---------------------------------------------------------------- lookups

def team(key: str) -> dict:
    data = gql("Team", "query Team($key: String!) { teams(filter: {key: {eqIgnoreCase: $key}}) "
                       "{ nodes { id key name } } }", {"key": key})
    return one(data["teams"]["nodes"], "team", key, "key")


def states(team_id: str) -> List[dict]:
    data = gql("States", "query States($team: ID!) { workflowStates(first: 100, filter: {team: {id: {eq: $team}}}) "
                         "{ nodes { id name type position } } }", {"team": team_id})
    return sorted(data["workflowStates"]["nodes"], key=lambda s: s["position"])


def labels(team_id: Optional[str]) -> List[dict]:
    if team_id:
        flt = "{or: [{team: {id: {eq: $team}}}, {team: {null: true}}]}"
        data = gql("Labels", "query Labels($team: ID) { issueLabels(first: 250, filter: " + flt + ") "
                             "{ nodes { id name isGroup parent { name } team { key } } } }", {"team": team_id})
    else:
        data = gql("Labels", "query Labels { issueLabels(first: 250) { nodes { id name isGroup parent { name } team { key } } } }")
    return data["issueLabels"]["nodes"]


def project(name: str) -> dict:
    data = gql("Project", "query Project($name: String!) { projects(first: 20, filter: {name: {eqIgnoreCase: $name}}) "
                          "{ nodes { id name url teams { nodes { id key } } "
                          "documents(first: 100) { nodes { id title url updatedAt } } } } }", {"name": name})
    return one(data["projects"]["nodes"], "project", name)


ISSUE_FIELDS = ("id identifier title url branchName priority description "
                "state { id name type } team { id key } project { id name } "
                "labels { nodes { id name } } delegate { name } assignee { name } createdAt")


def issue(key: str) -> dict:
    try:
        return gql("Issue", f"query Issue($id: String!) {{ issue(id: $id) {{ {ISSUE_FIELDS} }} }}", {"id": key})["issue"]
    except LinearError as exc:
        if "not found" in str(exc).lower() or "entity" in str(exc).lower():
            raise LinearError(f"no issue {key}", 3)
        raise


# ---------------------------------------------------------------- commands

def cmd_whoami(_a) -> Any:
    return gql("Me", "query Me { viewer { name email } organization { name urlKey } }")


def cmd_teams(_a) -> Any:
    return gql("Teams", "query Teams { teams(first: 100) { nodes { key name } } }")["teams"]["nodes"]


def cmd_states(a) -> Any:
    return [{"name": s["name"], "type": s["type"]} for s in states(team(a.team)["id"])]


def cmd_labels(a) -> Any:
    tid = team(a.team)["id"] if a.team else None
    return [{"name": label_path(l), "team": (l.get("team") or {}).get("key")} for l in labels(tid)
            if not l.get("isGroup")]


def cmd_issue_get(a) -> Any:
    return issue(a.key)


def issue_filter(team_id: str, state: Optional[str], label: Optional[str], project_name: Optional[str]) -> dict:
    flt: Dict[str, Any] = {"team": {"id": {"eq": team_id}}}
    if state:
        flt["state"] = {"name": {"eqIgnoreCase": state}}
    if label:
        flt["labels"] = {"some": {"name": {"eqIgnoreCase": label}}}
    if project_name:
        flt["project"] = {"name": {"eqIgnoreCase": project_name}}
    return flt


def list_issues(flt: dict, limit: int) -> List[dict]:
    data = gql("Issues", f"query Issues($filter: IssueFilter, $first: Int) {{ issues(filter: $filter, first: $first) "
                         f"{{ nodes {{ {ISSUE_FIELDS} }} }} }}", {"filter": flt, "first": limit})
    return data["issues"]["nodes"]


def cmd_issue_list(a) -> Any:
    rows = list_issues(issue_filter(team(a.team)["id"], a.state, a.label, a.project), a.limit)
    return [{"key": i["identifier"], "title": i["title"], "state": i["state"]["name"],
             "priority": PRIORITY.get(i["priority"], i["priority"]), "url": i["url"]} for i in rows]


def label_path(label: dict) -> str:
    parent = (label.get("parent") or {}).get("name")
    return f"{parent}/{label['name']}" if parent else label["name"]


def find_label(have: List[dict], name: str) -> dict:
    """A label by its name, or by `group/name` for a label inside a label group (Linear shows it that way)."""
    usable = [l for l in have if not l.get("isGroup")]
    if "/" in name:
        exact = [l for l in usable if label_path(l).lower() == name.lower()]
        if len(exact) == 1:
            return exact[0]
    by_name = [l for l in usable if l["name"].lower() == name.lower()]
    if len(by_name) == 1:
        return by_name[0]
    if len(by_name) > 1:
        raise LinearError(f"{len(by_name)} labels are named '{name}': use group/name, one of "
                          f"{', '.join(sorted(label_path(l) for l in by_name))}", 3)
    options = ", ".join(sorted({label_path(l) for l in usable})[:30]) or "none"
    raise LinearError(f"no label named '{name}' (have: {options})", 3)


def label_ids(names: List[str], team_id: str) -> List[str]:
    if not names:
        return []
    have = labels(team_id)
    return [find_label(have, n)["id"] for n in names]


def cmd_issue_create(a) -> Any:
    t = team(a.team)
    inp: Dict[str, Any] = {"teamId": t["id"], "title": a.title}
    body = body_from(a.body_file)
    if body is not None:
        inp["description"] = body
    if a.project:
        inp["projectId"] = project(a.project)["id"]
    if a.label:
        inp["labelIds"] = label_ids(a.label, t["id"])
    if a.state:
        inp["stateId"] = one(states(t["id"]), "status", a.state)["id"]
    if a.parent:
        inp["parentId"] = issue(a.parent)["id"]
    if a.priority is not None:
        inp["priority"] = a.priority
    data = gql("IssueCreate", "mutation IssueCreate($input: IssueCreateInput!) { issueCreate(input: $input) "
                              "{ success issue { identifier title url state { name } } } }", {"input": inp})
    return data["issueCreate"]["issue"]


def cmd_issue_update(a) -> Any:
    cur = issue(a.key)
    tid = cur["team"]["id"]
    inp: Dict[str, Any] = {}
    if a.state:
        inp["stateId"] = one(states(tid), "status", a.state)["id"]
    if a.add_label:
        inp["addedLabelIds"] = label_ids(a.add_label, tid)
    if a.remove_label:
        inp["removedLabelIds"] = label_ids(a.remove_label, tid)
    if a.title:
        inp["title"] = a.title
    body = body_from(a.body_file)
    if body is not None:
        inp["description"] = body
    if not inp:
        raise LinearError("nothing to update: pass --state, --add-label, --remove-label, --title or --body-file", 2)
    data = gql("IssueUpdate", "mutation IssueUpdate($id: String!, $input: IssueUpdateInput!) { issueUpdate(id: $id, "
                              "input: $input) { success issue { identifier state { name } labels { nodes { name } } "
                              "url } } }", {"id": cur["id"], "input": inp})
    return data["issueUpdate"]["issue"]


def cmd_comment_add(a) -> Any:
    cur = issue(a.key)
    data = gql("CommentCreate", "mutation CommentCreate($input: CommentCreateInput!) { commentCreate(input: $input) "
                                "{ success comment { id url } } }", {"input": {"issueId": cur["id"],
                                                                               "body": body_from(a.body_file)}})
    return data["commentCreate"]["comment"]


def cmd_comment_upsert(a) -> Any:
    cur = issue(a.key)
    body = body_from(a.body_file) or ""
    if not body.lstrip().startswith(a.marker):
        body = f"{a.marker}\n\n{body}"
    data = gql("Comments", "query Comments($id: String!) { issue(id: $id) { comments(first: 100) "
                           "{ nodes { id body url user { isMe } } } } }", {"id": cur["id"]})
    mine = [c for c in data["issue"]["comments"]["nodes"]
            if (c.get("user") or {}).get("isMe") and c["body"].lstrip().startswith(a.marker)]
    if mine:
        data = gql("CommentUpdate", "mutation CommentUpdate($id: String!, $input: CommentUpdateInput!) { "
                                    "commentUpdate(id: $id, input: $input) { success comment { id url } } }",
                   {"id": mine[0]["id"], "input": {"body": body}})
        return {"action": "updated", **data["commentUpdate"]["comment"]}
    data = gql("CommentCreate", "mutation CommentCreate($input: CommentCreateInput!) { commentCreate(input: $input) "
                                "{ success comment { id url } } }", {"input": {"issueId": cur["id"], "body": body}})
    return {"action": "created", **data["commentCreate"]["comment"]}


def cmd_link(a) -> Any:
    cur = issue(a.key)
    data = gql("Link", "mutation Link($issue: String!, $url: String!, $title: String) { attachmentLinkURL("
                       "issueId: $issue, url: $url, title: $title) { success attachment { id url title } } }",
               {"issue": cur["id"], "url": a.url, "title": a.title})
    return data["attachmentLinkURL"]["attachment"]


def cmd_project_get(a) -> Any:
    return project(a.name)


def cmd_project_create(a) -> Any:
    inp: Dict[str, Any] = {"name": a.name, "teamIds": [team(a.team)["id"]]}
    if a.summary:
        inp["description"] = a.summary[:255]
    body = body_from(a.body_file)
    if body is not None:
        inp["content"] = body
    data = gql("ProjectCreate", "mutation ProjectCreate($input: ProjectCreateInput!) { projectCreate(input: $input) "
                                "{ success project { id name url } } }", {"input": inp})
    return data["projectCreate"]["project"]


def find_doc(p: dict, title: str) -> Optional[dict]:
    matches = [d for d in p["documents"]["nodes"] if d["title"].strip().lower() == title.strip().lower()]
    if len(matches) > 1:
        raise LinearError(f"{len(matches)} documents in '{p['name']}' are titled '{title}'", 3)
    return matches[0] if matches else None


def cmd_doc_get(a) -> Any:
    d = find_doc(project(a.project), a.title)
    if not d:
        raise LinearError(f"no document '{a.title}' in project '{a.project}'", 3)
    return gql("Doc", "query Doc($id: String!) { document(id: $id) { title url content updatedAt } }",
               {"id": d["id"]})["document"]


def cmd_doc_upsert(a) -> Any:
    p = project(a.project)
    content = body_from(a.body_file)
    d = find_doc(p, a.title)
    if d:
        data = gql("DocUpdate", "mutation DocUpdate($id: String!, $input: DocumentUpdateInput!) { documentUpdate("
                                "id: $id, input: $input) { success document { id title url } } }",
                   {"id": d["id"], "input": {"content": content}})
        return {"action": "updated", **data["documentUpdate"]["document"]}
    data = gql("DocCreate", "mutation DocCreate($input: DocumentCreateInput!) { documentCreate(input: $input) "
                            "{ success document { id title url } } }",
               {"input": {"projectId": p["id"], "title": a.title, "content": content}})
    return {"action": "created", **data["documentCreate"]["document"]}


def cmd_update_post(a) -> Any:
    p = project(a.project)
    data = gql("UpdatePost", "mutation UpdatePost($input: ProjectUpdateCreateInput!) { projectUpdateCreate("
                             "input: $input) { success projectUpdate { id url health } } }",
               {"input": {"projectId": p["id"], "health": HEALTH[a.health], "body": body_from(a.body_file)}})
    return data["projectUpdateCreate"]["projectUpdate"]


def cmd_pick(a) -> Any:
    rows = list_issues(issue_filter(team(a.team)["id"], a.state, a.label, None), 100)
    if a.repo:
        needle = f"repo: {a.repo}".lower()
        rows = [i for i in rows if needle in (i.get("description") or "").lower()]
    if not rows:
        raise LinearError(f"no issue in '{a.state}'" + (f" for {a.repo}" if a.repo else ""), 3)
    rows.sort(key=lambda i: (i["priority"] or 5, i["createdAt"]))  # 1 urgent … 4 low, 0 none last
    i = rows[0]
    return {"key": i["identifier"], "title": i["title"], "priority": PRIORITY.get(i["priority"]), "url": i["url"],
            "branch": i["branchName"]}


# ---------------------------------------------------------------- CLI

def show(result: Any, as_json: bool) -> None:
    if as_json or not isinstance(result, (dict, list)):
        print(json.dumps(result, indent=2, ensure_ascii=False) if not isinstance(result, str) else result)
        return
    rows = result if isinstance(result, list) else [result]
    for r in rows:
        if isinstance(r, dict) and "content" in r and "title" in r:  # a document: print it as markdown
            print(r["content"] or "")
            continue
        flat = {k: (v.get("name") if isinstance(v, dict) and "name" in v else v) for k, v in r.items()
                if not isinstance(v, (dict, list)) or (isinstance(v, dict) and "name" in v)}
        print(" · ".join(f"{k}: {v}" for k, v in flat.items() if v not in (None, "")))


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="linear.py", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--json", action="store_true", help="print JSON")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("whoami").set_defaults(fn=cmd_whoami)
    sub.add_parser("teams").set_defaults(fn=cmd_teams)
    p = sub.add_parser("states"); p.add_argument("--team", required=True); p.set_defaults(fn=cmd_states)
    p = sub.add_parser("labels"); p.add_argument("--team"); p.set_defaults(fn=cmd_labels)

    iss = sub.add_parser("issue").add_subparsers(dest="sub", required=True)
    p = iss.add_parser("get"); p.add_argument("key"); p.set_defaults(fn=cmd_issue_get)
    p = iss.add_parser("list"); p.add_argument("--team", required=True); p.add_argument("--state")
    p.add_argument("--label"); p.add_argument("--project"); p.add_argument("--limit", type=int, default=50)
    p.set_defaults(fn=cmd_issue_list)
    p = iss.add_parser("create"); p.add_argument("--team", required=True); p.add_argument("--title", required=True)
    p.add_argument("--body-file"); p.add_argument("--project"); p.add_argument("--label", action="append", default=[])
    p.add_argument("--state"); p.add_argument("--parent"); p.add_argument("--priority", type=int, choices=range(5))
    p.set_defaults(fn=cmd_issue_create)
    p = iss.add_parser("update"); p.add_argument("key"); p.add_argument("--state")
    p.add_argument("--add-label", action="append", default=[]); p.add_argument("--remove-label", action="append", default=[])
    p.add_argument("--title"); p.add_argument("--body-file"); p.set_defaults(fn=cmd_issue_update)

    com = sub.add_parser("comment").add_subparsers(dest="sub", required=True)
    p = com.add_parser("add"); p.add_argument("key"); p.add_argument("--body-file", required=True)
    p.set_defaults(fn=cmd_comment_add)
    p = com.add_parser("upsert"); p.add_argument("key"); p.add_argument("--marker", required=True)
    p.add_argument("--body-file", required=True); p.set_defaults(fn=cmd_comment_upsert)

    p = sub.add_parser("link"); p.add_argument("key"); p.add_argument("--url", required=True)
    p.add_argument("--title", required=True); p.set_defaults(fn=cmd_link)

    prj = sub.add_parser("project").add_subparsers(dest="sub", required=True)
    p = prj.add_parser("get"); p.add_argument("name"); p.set_defaults(fn=cmd_project_get)
    p = prj.add_parser("create"); p.add_argument("--team", required=True); p.add_argument("--name", required=True)
    p.add_argument("--summary"); p.add_argument("--body-file"); p.set_defaults(fn=cmd_project_create)

    doc = sub.add_parser("doc").add_subparsers(dest="sub", required=True)
    p = doc.add_parser("get"); p.add_argument("--project", required=True); p.add_argument("--title", required=True)
    p.set_defaults(fn=cmd_doc_get)
    p = doc.add_parser("upsert"); p.add_argument("--project", required=True); p.add_argument("--title", required=True)
    p.add_argument("--body-file", required=True); p.set_defaults(fn=cmd_doc_upsert)

    upd = sub.add_parser("update").add_subparsers(dest="sub", required=True)
    p = upd.add_parser("post"); p.add_argument("--project", required=True)
    p.add_argument("--health", required=True, choices=sorted(HEALTH)); p.add_argument("--body-file", required=True)
    p.set_defaults(fn=cmd_update_post)

    p = sub.add_parser("pick"); p.add_argument("--team", required=True); p.add_argument("--state", default="Ready")
    p.add_argument("--label"); p.add_argument("--repo"); p.set_defaults(fn=cmd_pick)
    return ap


def main(argv: Optional[List[str]] = None) -> int:
    a = build_parser().parse_args(argv)
    try:
        show(a.fn(a), a.json)
    except LinearError as exc:
        print(f"linear: {exc}", file=sys.stderr)
        return exc.code
    except OSError as exc:
        print(f"linear: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
