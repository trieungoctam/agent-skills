#!/usr/bin/env python3
"""Routing eval: does the agent load the right skill for a prompt, and only then?

Every line of skills/<name>/evals/triggers.jsonl is a prompt with the route it should take:
  {"prompt": "...", "class": "explicit|implicit|lookalike|unrelated", "expect": "<skill>|none"}
    explicit   asks for the skill's job in its own words          expect = the skill
    implicit   describes the job without the skill's keywords      expect = the skill
    lookalike  sounds close but belongs to another skill or none   expect = that skill, or none
    unrelated  ordinary coding or chat                              expect = none

Each prompt runs through `claude -p` in a throwaway git repo that holds only this pack's skills (no user
settings, no MCP servers, plan mode). A run's route is the first skill of this pack loaded during the turn,
or none. Per skill it reports, as k/n with a Wilson 95% interval:
  recall, explicit   share of explicit asks that loaded the skill        pass >= 90%
  recall, implicit   share of implicit asks that loaded the skill        pass >= 60%
  false triggers     share of prompts meant for elsewhere that loaded it pass <= 5%
  precision          share of the skill's loads that were right (shown, not gated)

  python3 tools/trigger_eval.py                      # every prompt, 3 runs each
  python3 tools/trigger_eval.py --runs 1 --skill handoff
  python3 tools/trigger_eval.py --write              # save evals/latest.md and evals/latest.json

Standard library only. Uses your Claude Code login; every run costs a little plan quota.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
CLASSES = ("explicit", "implicit", "lookalike", "unrelated")
GATES = {"explicit": 0.90, "implicit": 0.60, "false": 0.05}


def skills() -> List[str]:
    return sorted(p.name for p in (ROOT / "skills").iterdir() if (p / "SKILL.md").is_file())


def load_cases(only: List[str]) -> List[dict]:
    cases = []
    for name in skills():
        f = ROOT / "skills" / name / "evals" / "triggers.jsonl"
        if only and name not in only:
            continue
        for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), start=1):
            if line.strip():
                c = json.loads(line)
                if c.get("class") not in CLASSES:
                    raise SystemExit(f"{f}:{n}: class must be one of {', '.join(CLASSES)}")
                cases.append({**c, "file": name, "id": f"{name}:{n}"})
    return cases


def sandbox() -> Path:
    d = Path(tempfile.mkdtemp(prefix="trigger-eval-"))
    subprocess.run(["git", "init", "-q", str(d)], check=True)
    (d / ".claude" / "skills").mkdir(parents=True)
    for name in skills():
        (d / ".claude" / "skills" / name).symlink_to(ROOT / "skills" / name)
    return d


def route(prompt: str, cwd: Path, model: str, timeout: int, pack: List[str]) -> Tuple[str, List[str], str]:
    """Run one turn. Return (route, tools used in order, model id)."""
    cmd = ["claude", "-p", "--setting-sources", "project", "--strict-mcp-config", "--no-session-persistence",
           "--permission-mode", "plan", "--output-format", "stream-json", "--verbose"]
    if model:
        cmd += ["--model", model]
    proc = subprocess.Popen(cmd, cwd=str(cwd), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL, text=True, start_new_session=True)
    proc.stdin.write(prompt)
    proc.stdin.close()
    deadline, used_model, tools, first = time.time() + timeout, "", [], None
    try:
        for line in proc.stdout:
            if time.time() > deadline:
                tools.append("timeout")
                break
            try:
                ev = json.loads(line)
            except json.JSONDecodeError:
                continue
            if ev.get("type") == "system" and ev.get("subtype") == "init":
                used_model = ev.get("model", "")
            elif ev.get("type") == "assistant":
                for c in ev.get("message", {}).get("content", []):
                    if c.get("type") != "tool_use":
                        continue
                    name = c.get("name", "")
                    if name == "Skill":
                        skill = str(c.get("input", {}).get("skill", "")).split(":")[-1]
                        tools.append(f"skill:{skill}")
                        if first is None and skill in pack:
                            first = skill
                            break  # the route is decided; no need to pay for the rest of the turn
                    else:
                        tools.append(name)
                if first:
                    break
            elif ev.get("type") == "result":
                break
    finally:
        try:
            os.killpg(proc.pid, 15)
        except ProcessLookupError:
            pass
        proc.wait()
    return first or "none", tools, used_model


def wilson(k: int, n: int, z: float = 1.96) -> Tuple[float, float]:
    if n == 0:
        return 0.0, 0.0
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def cell(k: int, n: int) -> str:
    if n == 0:
        return "–"
    lo, hi = wilson(k, n)
    return f"{k}/{n} · {k / n:.0%} <sub>({lo:.0%}–{hi:.0%})</sub>"


def report(cases: List[dict], runs: Dict[str, List[Tuple[str, List[str]]]], meta: dict) -> Tuple[str, dict, bool]:
    pack = skills()
    rows, summary, ok_all = [], {}, True
    for s in pack:
        exp = [r for c in cases if c["expect"] == s and c["class"] == "explicit" for r, _ in runs[c["id"]]]
        imp = [r for c in cases if c["expect"] == s and c["class"] == "implicit" for r, _ in runs[c["id"]]]
        other = [r for c in cases if c["expect"] != s for r, _ in runs[c["id"]]]
        loads = [(r, c["expect"]) for c in cases for r, _ in runs[c["id"]] if r == s]
        k_exp, k_imp = exp.count(s), imp.count(s)
        k_false = other.count(s)
        k_right = sum(1 for _, e in loads if e == s)
        passed = ((not exp or k_exp / len(exp) >= GATES["explicit"])
                  and (not imp or k_imp / len(imp) >= GATES["implicit"])
                  and (not other or k_false / len(other) <= GATES["false"]))
        ok_all &= passed
        summary[s] = {"explicit": [k_exp, len(exp)], "implicit": [k_imp, len(imp)],
                      "false_triggers": [k_false, len(other)], "precision": [k_right, len(loads)], "pass": passed}
        rows.append(f"| `{s}` | {cell(k_exp, len(exp))} | {cell(k_imp, len(imp))} | {cell(k_false, len(other))} "
                    f"| {cell(k_right, len(loads))} | {'✅ pass' if passed else '❌ fail'} |")

    out = [f"**{meta['date']}** · {meta['model']} · {meta['claude']} · {meta['runs']} run(s) per prompt · "
           f"{meta['prompts']} prompts · {meta['total']} runs", "",
           "| Skill | Recall, explicit asks<br><sub>pass ≥ 90%</sub> | Recall, implicit asks<br><sub>pass ≥ 60%</sub> "
           "| False triggers<br><sub>pass ≤ 5%</sub> | Precision | Result |",
           "|---|---|---|---|---|---|", *rows, "",
           "<sub>k/n · rate (Wilson 95% interval). A run counts as a load when the skill is loaded at any point "
           "in the turn.</sub>", ""]

    cols = pack + ["none"]
    matrix = defaultdict(Counter)
    for c in cases:
        for r, _ in runs[c["id"]]:
            matrix[c["expect"]][r] += 1
    out += ["<details><summary>Confusion matrix (rows: expected route, columns: actual)</summary>", "",
            "| Expected ↓ / actual → | " + " | ".join(f"`{c}`" for c in cols) + " |",
            "|---|" + "---|" * len(cols)]
    for e in cols:
        if sum(matrix[e].values()):
            out.append(f"| `{e}` | " + " | ".join(
                (f"**{matrix[e][a]}**" if a == e else str(matrix[e][a] or "·")) for a in cols) + " |")
    out += ["", "</details>", ""]

    misses = []
    for c in cases:
        wrong = [(r, t) for r, t in runs[c["id"]] if r != c["expect"]]
        if wrong:
            got = ", ".join(sorted({r if r != "none" else ("none: " + (t[0] if t else "answered directly"))
                                    for r, t in wrong}))
            misses.append(f"| {c['class']} | {c['prompt'][:80]} | `{c['expect']}` | {len(wrong)}/{len(runs[c['id']])} → {got} |")
    if misses:
        out += ["<details><summary>Misrouted prompts</summary>", "",
                "| Class | Prompt | Expected | Wrong runs → route |", "|---|---|---|---|", *misses, "", "</details>"]
    return "\n".join(out) + "\n", summary, ok_all


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--skill", action="append", default=[], help="only prompts from this skill's file (repeatable)")
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--model", default="")
    ap.add_argument("--parallel", type=int, default=6)
    ap.add_argument("--timeout", type=int, default=240)
    ap.add_argument("--write", action="store_true", help="save evals/latest.md and evals/latest.json")
    a = ap.parse_args()

    cases = load_cases(a.skill)
    if not cases:
        raise SystemExit("no prompts found")
    pack, box = skills(), sandbox()
    jobs = [c for c in cases for _ in range(a.runs)]
    print(f"{len(jobs)} runs ({len(cases)} prompts x {a.runs}) in {box}", file=sys.stderr)

    def one(c):
        r, tools, model = route(c["prompt"], box, a.model, a.timeout, pack)
        print(".", end="", file=sys.stderr, flush=True)
        return c["id"], r, tools, model

    try:
        with ThreadPoolExecutor(max_workers=a.parallel) as pool:
            results = list(pool.map(one, jobs))
    finally:
        shutil.rmtree(box, ignore_errors=True)  # the sandbox repo is throwaway
    print(file=sys.stderr)

    runs: Dict[str, List[Tuple[str, List[str]]]] = defaultdict(list)
    models = set()
    for cid, r, tools, model in results:
        runs[cid].append((r, tools))
        if model:
            models.add(model)
    meta = {"date": time.strftime("%Y-%m-%d"), "model": ", ".join(sorted(models)) or "unknown",
            "claude": subprocess.run(["claude", "--version"], capture_output=True, text=True).stdout.strip(),
            "runs": a.runs, "prompts": len(cases), "total": len(jobs)}
    md, summary, ok = report(cases, runs, meta)
    print(md)
    if a.write:
        d = ROOT / "evals"
        d.mkdir(exist_ok=True)
        (d / "latest.md").write_text(md, encoding="utf-8")
        detail = [{"prompt": c["prompt"], "class": c["class"], "expect": c["expect"],
                   "routes": [r for r, _ in runs[c["id"]]], "tools": [t for _, t in runs[c["id"]]]} for c in cases]
        (d / "latest.json").write_text(json.dumps({**meta, "summary": summary, "prompts": detail}, indent=2,
                                                  ensure_ascii=False) + "\n", encoding="utf-8")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
