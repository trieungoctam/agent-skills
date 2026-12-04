#!/usr/bin/env python3
"""Trigger eval: does Claude Code pick the right skill for a prompt?

For every skills/<name>/evals/triggers.jsonl line {"prompt", "class", "expect"} it runs `claude -p` once per
run in a throwaway git repo that holds only this pack's skills (no user skills, no MCP servers, plan mode),
and scores the FIRST tool call: a Skill call for the expected skill counts as a trigger; any other first
tool call, or none, does not.

  python3 tools/trigger_eval.py                 # quick: every skill, 1 run per prompt
  python3 tools/trigger_eval.py --runs 3 --skill handoff --model sonnet
  python3 tools/trigger_eval.py --write         # also save skills/<name>/evals/baseline.json

Classes and pass thresholds (owner = the skill whose file holds the prompt):
  direct    owner triggers  >= 75%      indirect  owner triggers  >= 50%
  near_miss owner triggers  <= 5%       control   owner triggers  == 0%
Standard library only. Uses your Claude Code login; every prompt costs a little plan quota.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
THRESHOLDS = {"direct": (">=", 0.75), "indirect": (">=", 0.50), "near_miss": ("<=", 0.05), "control": ("<=", 0.0)}


def load_cases(only: List[str]) -> List[dict]:
    cases = []
    for f in sorted(ROOT.glob("skills/*/evals/triggers.jsonl")):
        owner = f.parent.parent.name
        if only and owner not in only:
            continue
        for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), start=1):
            if line.strip():
                c = json.loads(line)
                if c.get("class") not in THRESHOLDS:
                    raise SystemExit(f"{f}:{n}: class must be one of {', '.join(THRESHOLDS)}")
                cases.append({**c, "owner": owner, "id": f"{owner}:{n}"})
    return cases


def sandbox() -> Path:
    d = Path(tempfile.mkdtemp(prefix="trigger-eval-"))
    subprocess.run(["git", "init", "-q", str(d)], check=True)
    (d / ".claude" / "skills").mkdir(parents=True)
    for s in sorted((ROOT / "skills").iterdir()):
        if (s / "SKILL.md").is_file():
            (d / ".claude" / "skills" / s.name).symlink_to(s)
    return d


def first_tool(prompt: str, cwd: Path, model: str, timeout: int) -> Tuple[Optional[str], str, str]:
    """Return (skill or None, first tool name or '', model id)."""
    cmd = ["claude", "-p", "--setting-sources", "project", "--strict-mcp-config", "--no-session-persistence",
           "--permission-mode", "plan", "--output-format", "stream-json", "--verbose"]
    if model:
        cmd += ["--model", model]
    proc = subprocess.Popen(cmd, cwd=str(cwd), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL, text=True, start_new_session=True)
    proc.stdin.write(prompt)
    proc.stdin.close()
    deadline, used_model = time.time() + timeout, ""
    try:
        for line in proc.stdout:
            if time.time() > deadline:
                break
            try:
                ev = json.loads(line)
            except json.JSONDecodeError:
                continue
            if ev.get("type") == "system" and ev.get("subtype") == "init":
                used_model = ev.get("model", "")
            elif ev.get("type") == "assistant":
                for c in ev.get("message", {}).get("content", []):
                    if c.get("type") == "tool_use":
                        name = c.get("name", "")
                        skill = c.get("input", {}).get("skill", "") if name == "Skill" else ""
                        return (skill.split(":")[-1] or None), name, used_model
            elif ev.get("type") == "result":
                return None, "", used_model
    finally:
        try:
            os.killpg(proc.pid, 15)
        except ProcessLookupError:
            pass
        proc.wait()
    return None, "timeout", used_model


def passes(cls: str, rate: float) -> bool:
    op, limit = THRESHOLDS[cls]
    return rate >= limit if op == ">=" else rate <= limit


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--skill", action="append", default=[], help="only this skill's prompts (repeatable)")
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--model", default="")
    ap.add_argument("--parallel", type=int, default=4)
    ap.add_argument("--timeout", type=int, default=180)
    ap.add_argument("--write", action="store_true", help="save skills/<name>/evals/baseline.json")
    a = ap.parse_args()

    cases = load_cases(a.skill)
    if not cases:
        raise SystemExit("no trigger cases found")
    box = sandbox()
    jobs = [(c, r) for c in cases for r in range(a.runs)]
    print(f"{len(jobs)} runs ({len(cases)} prompts x {a.runs}) in {box}", file=sys.stderr)

    def one(job):
        c, _ = job
        skill, tool, model = first_tool(c["prompt"], box, a.model, a.timeout)
        print(".", end="", file=sys.stderr, flush=True)
        return c["id"], skill, tool, model

    with ThreadPoolExecutor(max_workers=a.parallel) as pool:
        results = list(pool.map(one, jobs))
    print(file=sys.stderr)

    by_case: Dict[str, List[Tuple[Optional[str], str]]] = {}
    models = set()
    for cid, skill, tool, model in results:
        by_case.setdefault(cid, []).append((skill, tool))
        if model:
            models.add(model)
    version = subprocess.run(["claude", "--version"], capture_output=True, text=True).stdout.strip()

    ok_all = True
    print(f"Model: {', '.join(sorted(models)) or 'unknown'} · {version} · runs per prompt: {a.runs}\n")
    print("| Skill | Class | Owner triggered | Threshold | Pass |")
    print("|---|---|---|---|---|")
    report: Dict[str, dict] = {}
    for owner in sorted({c["owner"] for c in cases}):
        per_class: Dict[str, List[float]] = {}
        details = []
        for c in [c for c in cases if c["owner"] == owner]:
            runs = by_case[c["id"]]
            hit = sum(s == owner for s, _ in runs) / len(runs)
            per_class.setdefault(c["class"], []).append(hit)
            details.append({"prompt": c["prompt"], "class": c["class"], "expect": c["expect"],
                            "owner_rate": hit, "first_calls": [s or t or "none" for s, t in runs]})
        summary = {}
        for cls in THRESHOLDS:
            if cls in per_class:
                rate = sum(per_class[cls]) / len(per_class[cls])
                good = passes(cls, rate)
                ok_all &= good
                op, limit = THRESHOLDS[cls]
                summary[cls] = {"rate": round(rate, 3), "pass": good}
                print(f"| {owner} | {cls} | {rate:.0%} | {op} {limit:.0%} | {'yes' if good else 'NO'} |")
        report[owner] = {"date": time.strftime("%Y-%m-%d"), "model": sorted(models), "claude": version,
                         "runs": a.runs, "summary": summary, "prompts": details}
        if a.write:
            (ROOT / "skills" / owner / "evals" / "baseline.json").write_text(
                json.dumps(report[owner], indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print("\nMisses (prompt → first call):")
    for owner, r in report.items():
        for d in r["prompts"]:
            wrong = (d["class"] in ("direct", "indirect") and d["owner_rate"] < 1) or \
                    (d["class"] in ("near_miss", "control") and d["owner_rate"] > 0)
            if wrong:
                print(f"- [{owner}/{d['class']}] {d['prompt'][:90]} → {', '.join(d['first_calls'])}")
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())
