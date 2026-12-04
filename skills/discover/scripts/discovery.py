#!/usr/bin/env python3
"""Discovery statistics for skill discover.

Standard library only (Python 3.9+). Deterministic, so the agent runs this instead of doing numbers in its head.

Subcommands:
  segments     abnormal-signal scan: each segment against the rest of its dimension (station 3)
               input CSV: dimension,segment,users,successes
  opportunity  Ulwick opportunity scores for desired outcomes (station 4)
               input CSV: outcome,importance,satisfaction[,segment]

Exit code: 0 ok, 64 bad input file, 2 bad arguments.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from statistics import NormalDist
from typing import Dict, List, Optional, Sequence, Tuple

STD_NORMAL = NormalDist()


def two_proportion_p(n_a: int, s_a: int, n_b: int, s_b: int) -> float:
    """Two-sided p-value of the pooled two-proportion z-test."""
    pooled = (s_a + s_b) / (n_a + n_b)
    se = math.sqrt(pooled * (1 - pooled) * (1 / n_a + 1 / n_b))
    diff = s_b / n_b - s_a / n_a
    if se == 0:
        return 1.0 if diff == 0 else 0.0
    return 2 * (1 - STD_NORMAL.cdf(abs(diff / se)))


def holm(pvalues: Sequence[float], alpha: float = 0.05) -> Tuple[List[bool], List[float]]:
    """Holm step-down correction. Returns (rejected, adjusted p-values) in the input order."""
    k = len(pvalues)
    order = sorted(range(k), key=lambda i: pvalues[i])
    adjusted = [0.0] * k
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (k - rank) * pvalues[i]))
        adjusted[i] = running
    return [adjusted[i] <= alpha for i in range(k)], adjusted


def opportunity_score(importance: float, satisfaction: float) -> float:
    """Ulwick: Opportunity = Importance + max(Importance - Satisfaction, 0), both on 0-10."""
    return importance + max(importance - satisfaction, 0.0)


def opportunity_band(importance: float, satisfaction: float, score: float) -> str:
    if score >= 15:
        return "extreme opportunity"
    if score >= 12:
        return "high opportunity"
    if score >= 10:
        return "solid opportunity"
    if satisfaction > importance:
        return "overserved"
    return "appropriately served"


def segment_scan(path: str, alpha: float = 0.05) -> List[dict]:
    """Rate per segment versus the rest of its dimension, with Holm inside each dimension."""
    rows: Dict[str, List[Tuple[str, int, int]]] = {}
    with open(path, newline="", encoding="utf-8") as fh:
        for line, r in enumerate(csv.DictReader(fh), start=2):
            users, successes = int(float(r["users"])), int(float(r["successes"]))
            if users <= 0 or not 0 <= successes <= users:
                raise ValueError(f"{path}:{line}: need 0 <= successes <= users and users > 0")
            rows.setdefault(r["dimension"].strip(), []).append((r["segment"].strip(), users, successes))
    out: List[dict] = []
    for dim, segs in rows.items():
        tot_u = sum(u for _, u, _ in segs)
        tot_s = sum(s for _, _, s in segs)
        tests = []
        for name, u, s in segs:
            rest_u, rest_s = tot_u - u, tot_s - s
            if rest_u <= 0:
                continue
            rest_rate = rest_s / rest_u
            rel = (s / u - rest_rate) / rest_rate if rest_rate else float("nan")
            tests.append((name, u, s, rest_rate, rel, two_proportion_p(rest_u, rest_s, u, s)))
        rej, adj = holm([t[5] for t in tests], alpha)
        for (name, u, s, rest_rate, rel, _), r, p in zip(tests, rej, adj):
            out.append({"dimension": dim, "segment": name, "users": u, "share": u / tot_u, "rate": s / u,
                        "rest_rate": rest_rate, "rel_diff": rel, "p_holm": p, "abnormal": r})
    return sorted(out, key=lambda d: (d["dimension"], -abs(d["rel_diff"]) if d["abnormal"] else 1))


def opportunity_table(path: str, scale: str) -> List[dict]:
    """Opportunity scores from `outcome,importance,satisfaction` (0-10 values or 0-100 top-2-box %)."""
    out = []
    with open(path, newline="", encoding="utf-8") as fh:
        for line, r in enumerate(csv.DictReader(fh), start=2):
            imp, sat = float(r["importance"]), float(r["satisfaction"])
            if scale == "pct":
                imp, sat = imp / 10, sat / 10
            if not (0 <= imp <= 10 and 0 <= sat <= 10):
                raise ValueError(f"{path}:{line}: values out of range for scale {scale}")
            score = opportunity_score(imp, sat)
            out.append({"outcome": r["outcome"].strip(), "segment": (r.get("segment") or "").strip(),
                        "importance": imp, "satisfaction": sat, "score": score,
                        "band": opportunity_band(imp, sat, score)})
    return sorted(out, key=lambda d: -d["score"])


def _pct(x: Optional[float], digits: int = 2) -> str:
    return "n/a" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x * 100:.{digits}f}%"


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("segments", help="abnormal-signal scan across segments")
    p.add_argument("csv", help="dimension,segment,users,successes")
    p.add_argument("--alpha", type=float, default=0.05)
    p = sub.add_parser("opportunity", help="Ulwick opportunity scores")
    p.add_argument("csv", help="outcome,importance,satisfaction[,segment]")
    p.add_argument("--scale", choices=["10", "pct"], default="10", help="0-10 averages or 0-100 top-2-box %%")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "segments":
            res = segment_scan(a.csv, a.alpha)
            if a.json:
                print(json.dumps(res, indent=2, default=float))
                return 0
            print("| Dimension | Segment | Users | Share | Rate | Rest | Rel diff | p (Holm) | Signal |")
            print("| --- | --- | --- | --- | --- | --- | --- | --- | --- |")
            for d in res:
                print(f"| {d['dimension']} | {d['segment']} | {d['users']:,} | {_pct(d['share'], 1)} | {_pct(d['rate'])} | "
                      f"{_pct(d['rest_rate'])} | {_pct(d['rel_diff'], 1)} | {d['p_holm']:.4f} | "
                      f"{'ABNORMAL' if d['abnormal'] else ''} |")
            print("\nAbnormal means different from the rest of its dimension: a correlation to explain, not a cause.")
        else:
            res = opportunity_table(a.csv, a.scale)
            if a.json:
                print(json.dumps(res, indent=2, default=float))
                return 0
            print("| Desired outcome | Segment | Importance | Satisfaction | Opportunity | Band |")
            print("| --- | --- | --- | --- | --- | --- |")
            for d in res:
                print(f"| {d['outcome']} | {d['segment']} | {d['importance']:.1f} | {d['satisfaction']:.1f} | "
                      f"{d['score']:.1f} | {d['band']} |")
    except (ValueError, KeyError, OSError, ZeroDivisionError) as exc:
        print(f"discovery: {exc}", file=sys.stderr)
        return 64
    return 0


if __name__ == "__main__":
    sys.exit(main())
