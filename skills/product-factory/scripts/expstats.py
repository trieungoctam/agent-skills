#!/usr/bin/env python3
"""Experiment statistics for the product factory.

Standard library only (Python 3.9+). Every function is deterministic, so the
agent runs this instead of doing statistics in its head.

Subcommands:
  size         users per arm, total, and run length for a planned experiment
  mde          smallest detectable relative lift for the traffic you have
  fpr          false positive risk of a significant result, given a prior win rate
  srm          sample ratio mismatch check on assignment counts
  monitor      safety report for a running experiment (station 7, D1/D3/D7/D14);
               exit 0 = case 1, 12/13/14 = case 2/3/4, 64 = bad input, 2 = bad arguments
  readout      decision readout for a finished experiment (station 8)
  segments     abnormal-signal scan across segments (station 3)
  opportunity  Ulwick opportunity scores for desired outcomes (station 4)

Snapshot CSV (monitor, readout), one row per metric and arm, cumulative:
  metric,role,kind,arm,n,sum,sum_sq,direction
  role      primary | secondary | guardrail
  kind      proportion (sum = successes) | mean (sum and sum_sq of the values)
  direction increase | decrease: the direction that is good for this metric
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from dataclasses import asdict, dataclass, field
from statistics import NormalDist
from typing import Dict, List, Optional, Sequence, Tuple

STD_NORMAL = NormalDist()

# Thresholds with their sources, kept in one place so the references can cite them.
SRM_P_THRESHOLD = 0.0005  # Microsoft ExP convention (Fabijan et al.)
DEFAULT_PRIOR_WIN_RATE = 0.10  # Kohavi: assume 10% when your own win rate is unknown
TWYMAN_REL_LIFT = 0.05  # Kohavi: real effects above 5% are rare; verify before trusting
GUARDRAIL_ALPHA = 0.01  # one-sided, checked at every look, so stricter than the decision alpha
MIN_EVENTS = 10  # successes and failures per arm before trusting the two-proportion z-test
MIN_N_MEAN = 30  # units per arm before trusting the normal approximation for a mean


# ---------------------------------------------------------------- core maths

def z_critical(alpha: float, two_sided: bool = True) -> float:
    """Critical z value for a significance level."""
    return STD_NORMAL.inv_cdf(1 - alpha / 2) if two_sided else STD_NORMAL.inv_cdf(1 - alpha)


def sample_size_proportion(p1: float, p2: float, alpha: float = 0.05, power: float = 0.80) -> int:
    """Users per arm for a two-sided two-proportion z-test (classic formula)."""
    if not (0 < p1 < 1 and 0 < p2 < 1) or p1 == p2:
        raise ValueError("rates must be in (0, 1) and differ")
    z_a, z_b = z_critical(alpha), STD_NORMAL.inv_cdf(power)
    p_bar = (p1 + p2) / 2
    num = (z_a * math.sqrt(2 * p_bar * (1 - p_bar)) + z_b * math.sqrt(p1 * (1 - p1) + p2 * (1 - p2))) ** 2
    return math.ceil(num / (p2 - p1) ** 2)


def sample_size_mean(sd: float, delta: float, alpha: float = 0.05, power: float = 0.80) -> int:
    """Users per arm to detect an absolute difference `delta` in a mean with standard deviation `sd`."""
    if sd <= 0 or delta == 0:
        raise ValueError("sd must be positive and delta non-zero")
    z_a, z_b = z_critical(alpha), STD_NORMAL.inv_cdf(power)
    return math.ceil(2 * (z_a + z_b) ** 2 * sd ** 2 / delta ** 2)


def mde_proportion(baseline: float, n_per_arm: int, alpha: float = 0.05, power: float = 0.80,
                   direction: str = "increase") -> float:
    """Smallest relative change on `baseline` detectable with `n_per_arm` users, in the good direction.

    Returns a positive magnitude (0.05 = 5% up for `increase`, 5% down for `decrease`); inf when no change in
    that direction is detectable; nan when the baseline is 0 or 1 and the question has no answer.
    """
    if not 0 < baseline < 1 or n_per_arm <= 0:
        return float("nan")
    sign = 1 if direction == "increase" else -1
    lo = 1e-6
    hi = ((1 - baseline) / baseline if sign > 0 else 1.0) - 1e-9

    def need(rel: float) -> int:
        return sample_size_proportion(baseline, baseline * (1 + sign * rel), alpha, power)

    if need(hi) > n_per_arm:
        return float("inf")
    for _ in range(200):
        mid = (lo + hi) / 2
        if need(mid) > n_per_arm:
            lo = mid
        else:
            hi = mid
    return hi


def mde_mean(sd: float, n_per_arm: int, alpha: float = 0.05, power: float = 0.80) -> float:
    """Smallest absolute difference in a mean detectable with `n_per_arm` users."""
    z_a, z_b = z_critical(alpha), STD_NORMAL.inv_cdf(power)
    return (z_a + z_b) * sd * math.sqrt(2 / n_per_arm)


def decision_alpha(alpha: float, arms: int) -> float:
    """Per-comparison alpha used for sizing: Bonferroni over treatment-vs-control comparisons.

    Conservative for the Holm correction the readout applies, so the plan is never under-sized.
    """
    return alpha / max(1, arms - 1)


def run_days(n_per_arm: int, arms: int, daily_eligible: float, exposure: float = 1.0,
             split: Optional[Sequence[float]] = None) -> Tuple[int, int]:
    """Days until the smallest arm reaches `n_per_arm`, and the same rounded up to whole weeks."""
    if daily_eligible <= 0 or not 0 < exposure <= 1:
        raise ValueError("daily_eligible must be positive and exposure in (0, 1]")
    split = list(split) if split else [1.0] * arms
    if len(split) != arms or min(split) <= 0:
        raise ValueError("split needs one positive weight per arm")
    smallest_share = min(split) / sum(split)
    days = math.ceil(n_per_arm / (daily_eligible * exposure * smallest_share))
    return days, math.ceil(days / 7) * 7


def prior_from_win_rate(win_rate: float, alpha: float = 0.05, power: float = 0.80) -> float:
    """Share of ideas that truly work, backed out of an observed win rate.

    Observed wins = true wins found (power × prior) + false wins (alpha/2 × (1 − prior)).
    """
    prior = (win_rate - alpha / 2) / (power - alpha / 2)
    return min(1.0, max(0.001, prior))


def false_positive_risk(alpha: float = 0.05, power: float = 0.80, prior: float = DEFAULT_PRIOR_WIN_RATE) -> float:
    """Chance that a significant win is false, given the prior share of ideas that truly win (Kohavi et al.).

    Uses alpha/2 because only a significant result in the good direction counts as a win.
    """
    false_wins = (alpha / 2) * (1 - prior)
    true_wins = power * prior
    return false_wins / (false_wins + true_wins)


def _upper_gamma_regularized(a: float, x: float) -> float:
    """Q(a, x) = Gamma(a, x) / Gamma(a), by series or continued fraction (Numerical Recipes 6.2)."""
    if x < 0 or a <= 0:
        raise ValueError("invalid arguments")
    if x == 0:
        return 1.0
    log_prefix = -x + a * math.log(x) - math.lgamma(a)
    if x < a + 1:  # series for P(a, x), then Q = 1 - P
        term = total = 1.0 / a
        ap = a
        for _ in range(10_000):
            ap += 1
            term *= x / ap
            total += term
            if abs(term) < abs(total) * 1e-15:
                break
        return max(0.0, 1.0 - total * math.exp(log_prefix))
    # Lentz continued fraction for Q(a, x)
    tiny = 1e-300
    b = x + 1 - a
    c = 1 / tiny
    d = 1 / b
    h = d
    for i in range(1, 10_000):
        an = -i * (i - a)
        b += 2
        d = an * d + b
        d = tiny if abs(d) < tiny else d
        c = b + an / c
        c = tiny if abs(c) < tiny else c
        d = 1 / d
        delta = d * c
        h *= delta
        if abs(delta - 1) < 1e-15:
            break
    return math.exp(log_prefix) * h


def chi_square_sf(stat: float, df: int) -> float:
    """Survival function of the chi-square distribution."""
    return _upper_gamma_regularized(df / 2, stat / 2)


def srm_check(counts: Sequence[int], weights: Optional[Sequence[float]] = None) -> Tuple[float, float, bool]:
    """Pearson chi-square goodness of fit of assignment counts against the intended split.

    Returns (chi2, p, assessable). Not assessable when any expected count is below 5: the chi-square
    approximation fails there, so the check reports nothing rather than a false alarm.
    """
    if len(counts) < 2:
        raise ValueError("need at least two arms")
    weights = list(weights) if weights else [1.0] * len(counts)
    if len(weights) != len(counts) or min(weights) <= 0:
        raise ValueError("need one positive weight per arm")
    if min(counts) < 0 or sum(counts) <= 0:
        raise ValueError("assignment counts must be non-negative with a positive total")
    total, wsum = sum(counts), sum(weights)
    expected = [total * w / wsum for w in weights]
    chi2 = sum((o - e) ** 2 / e for o, e in zip(counts, expected))
    return chi2, chi_square_sf(chi2, len(counts) - 1), min(expected) >= 5


@dataclass
class ArmStat:
    """Cumulative totals for one metric in one arm."""
    n: int
    total: float
    total_sq: float = 0.0

    @property
    def mean(self) -> float:
        return self.total / self.n

    def variance(self, kind: str) -> float:
        if kind == "proportion":
            p = self.mean
            return p * (1 - p)
        if self.n < 2:
            return float("nan")
        return max(0.0, (self.total_sq - self.total ** 2 / self.n) / (self.n - 1))


@dataclass
class Comparison:
    """Treatment versus control for one metric."""
    metric: str
    arm: str
    control_mean: float
    arm_mean: float
    diff: float
    rel_lift: float
    ci_low: float
    ci_high: float
    z: float
    p_two_sided: float
    p_harm: float  # one-sided p-value for movement in the bad direction
    valid: bool  # normal approximation trustworthy; False means do not decide on this comparison
    note: str


def compare(metric: str, kind: str, direction: str, control: ArmStat, arm_name: str, arm: ArmStat,
            alpha: float = 0.05) -> Comparison:
    """Two-proportion z-test (pooled) or Welch z-test (large samples) with an unpooled CI."""
    m_c, m_t = control.mean, arm.mean
    diff = m_t - m_c
    if kind == "proportion":
        pooled = (control.total + arm.total) / (control.n + arm.n)
        se_test = math.sqrt(pooled * (1 - pooled) * (1 / control.n + 1 / arm.n))
    else:
        se_test = math.sqrt(control.variance(kind) / control.n + arm.variance(kind) / arm.n)
    se_ci = math.sqrt(control.variance(kind) / control.n + arm.variance(kind) / arm.n)
    notes = []
    if kind == "proportion":
        small = min(control.total, control.n - control.total, arm.total, arm.n - arm.total)
        if small < MIN_EVENTS:
            notes.append(f"fewer than {MIN_EVENTS} successes or failures in an arm: z-test unreliable, use an exact test")
    elif min(control.n, arm.n) < MIN_N_MEAN:
        notes.append(f"fewer than {MIN_N_MEAN} units in an arm: normal approximation unreliable")
    if se_test > 0:
        z = diff / se_test
    else:
        z = 0.0 if diff == 0 else math.copysign(float("inf"), diff)
        notes.append("zero variance: no statistical test possible, read the raw difference")
    p_two = 2 * (1 - STD_NORMAL.cdf(abs(z)))
    z_bad = -z if direction == "increase" else z  # harm means moving against the good direction
    p_harm = 1 - STD_NORMAL.cdf(z_bad)
    half = z_critical(alpha) * se_ci
    rel = diff / m_c if m_c else float("nan")
    return Comparison(metric, arm_name, m_c, m_t, diff, rel, diff - half, diff + half, z, p_two, p_harm,
                      not notes, "; ".join(notes))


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


# ---------------------------------------------------------------- snapshot input

@dataclass
class MetricRows:
    name: str
    role: str
    kind: str
    direction: str
    arms: Dict[str, ArmStat] = field(default_factory=dict)


def load_snapshot(path: str) -> List[MetricRows]:
    """Read the cumulative snapshot CSV described in the module docstring."""
    metrics: Dict[str, MetricRows] = {}
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        required = {"metric", "role", "kind", "arm", "n", "sum"}
        missing = required - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"{path}: missing columns {sorted(missing)}")
        for line, row in enumerate(reader, start=2):
            role, kind = row["role"].strip(), row["kind"].strip()
            if role not in {"primary", "secondary", "guardrail"}:
                raise ValueError(f"{path}:{line}: role must be primary, secondary or guardrail")
            if kind not in {"proportion", "mean"}:
                raise ValueError(f"{path}:{line}: kind must be proportion or mean")
            direction = (row.get("direction") or "increase").strip() or "increase"
            if direction not in {"increase", "decrease"}:
                raise ValueError(f"{path}:{line}: direction must be increase or decrease")
            n_raw = float(row["n"])
            total = float(row["sum"])
            total_sq = float(row.get("sum_sq") or 0)
            if not all(math.isfinite(v) for v in (n_raw, total, total_sq)):
                raise ValueError(f"{path}:{line}: numbers must be finite")
            if n_raw <= 0 or n_raw != int(n_raw):
                raise ValueError(f"{path}:{line}: n must be a positive whole count of randomization units")
            n = int(n_raw)
            if kind == "proportion" and (not 0 <= total <= n or total != int(total)):
                raise ValueError(f"{path}:{line}: successes must be a whole number between 0 and n")
            if kind == "mean" and total_sq < total ** 2 / n - 1e-6 * max(1.0, total_sq):
                raise ValueError(f"{path}:{line}: sum_sq is smaller than sum^2/n, so the moments are inconsistent")
            if kind == "mean" and not row.get("sum_sq"):
                raise ValueError(f"{path}:{line}: mean metrics need sum_sq")
            name = row["metric"].strip()
            entry = metrics.setdefault(name, MetricRows(name, role, kind, direction))
            if (entry.role, entry.kind, entry.direction) != (role, kind, direction):
                raise ValueError(f"{path}:{line}: metric {name} has inconsistent role, kind or direction")
            arm = row["arm"].strip()
            if arm in entry.arms:
                raise ValueError(f"{path}:{line}: duplicate row for metric {name}, arm {arm}")
            entry.arms[arm] = ArmStat(n, total, total_sq)
    if not any(m.role == "primary" for m in metrics.values()):
        raise ValueError(f"{path}: needs exactly one primary metric")
    if sum(m.role == "primary" for m in metrics.values()) > 1:
        raise ValueError(f"{path}: more than one primary metric; pick one before launch")
    return list(metrics.values())


def parse_pairs(text: str) -> Dict[str, float]:
    """Parse `control=100,variant=98` into a dict."""
    out: Dict[str, float] = {}
    for part in text.split(","):
        key, _, value = part.partition("=")
        if not key or not value:
            raise ValueError(f"expected name=value pairs, got {text!r}")
        out[key.strip()] = float(value)
    return out


# ---------------------------------------------------------------- station 7 and 8 analyses

def _srm_section(assigned: Dict[str, float], weights: Optional[Dict[str, float]]) -> dict:
    arms = list(assigned)
    if weights is not None and set(weights) != set(arms):
        raise ValueError(f"--weights arms {sorted(weights)} do not match --assigned arms {sorted(arms)}")
    counts = []
    for a in arms:
        if assigned[a] != int(assigned[a]):
            raise ValueError(f"assigned count for {a} must be a whole number")
        counts.append(int(assigned[a]))
    chi2, p, ok = srm_check(counts, [weights[a] for a in arms] if weights else None)
    return {"arms": arms, "counts": counts, "chi2": chi2, "p": p, "assessable": ok,
            "mismatch": ok and p < SRM_P_THRESHOLD}


def missing_cells(metrics: List[MetricRows], arms: Sequence[str]) -> List[str]:
    """Every metric must have a row for every assigned arm; a missing row silently changes the test family."""
    return [f"{m.name}/{a}" for m in metrics for a in arms if a not in m.arms]


def _guardrail(m: MetricRows, c: Comparison, p_threshold: float, limits: Dict[str, float]) -> dict:
    """Harmed if the bad-direction move is significant, or if it passes the plan's practical stop limit."""
    bad_rel = -c.rel_lift if m.direction == "increase" else c.rel_lift
    limit = limits.get(m.name)
    over_limit = limit is not None and not math.isnan(bad_rel) and bad_rel >= limit
    significant = c.p_harm < p_threshold
    return {**asdict(c), "limit": limit, "over_limit": over_limit, "significant_harm": significant,
            "harmed": significant or over_limit}


def monitor(metrics: List[MetricRows], assigned: Dict[str, float], control: str, day: int,
            planned_n_per_arm: Optional[int], weights: Optional[Dict[str, float]] = None,
            guardrail_alpha: float = GUARDRAIL_ALPHA, show_primary: bool = False,
            planned_days: Optional[int] = None, limits: Optional[Dict[str, float]] = None) -> dict:
    """Safety report for a running experiment. The primary metric stays blind unless asked."""
    srm = _srm_section(assigned, weights)
    limits = limits or {}
    treatments = [a for a in assigned if a != control]
    quality: List[str] = [f"no data for {cell}" for cell in missing_cells(metrics, list(assigned))]
    if not srm["assessable"]:
        quality.append("too few assigned units to check the sample ratio yet")
    guardrails: List[dict] = []
    primary: List[dict] = []
    for m in metrics:
        for arm, st in m.arms.items():
            if arm not in assigned:
                quality.append(f"{m.name}: arm {arm} is not in --assigned")
            elif st.n > assigned[arm]:
                quality.append(f"{m.name}: arm {arm} has more units ({st.n}) than assigned ({int(assigned[arm])})")
        if control not in m.arms:
            continue
        for arm in treatments:
            if arm not in m.arms:
                continue
            c = compare(m.name, m.kind, m.direction, m.arms[control], arm, m.arms[arm])
            if m.role == "guardrail":
                guardrails.append(_guardrail(m, c, guardrail_alpha, limits))
            elif m.role == "primary" and show_primary:
                primary.append(asdict(c))
    prim = next(m for m in metrics if m.role == "primary")
    min_n = min((prim.arms[a].n for a in assigned if a in prim.arms), default=0)
    progress = (min_n / planned_n_per_arm) if planned_n_per_arm else None

    harmed = [g for g in guardrails if g["harmed"]]
    if harmed:
        case, reason = 4, "guardrail harmed: " + ", ".join(
            f"{g['metric']} ({g['arm']}, {'over plan limit' if g['over_limit'] else 'significant'})" for g in harmed)
    elif srm["mismatch"]:
        case, reason = 3, f"sample ratio mismatch (p = {srm['p']:.2e}); results cannot be read until the cause is fixed"
    elif quality:
        case, reason = 2, "data quality issue: " + "; ".join(quality)
    else:
        case, reason = 1, "no safety issue"
    sample_done = progress is not None and progress >= 1
    time_done = planned_days is None or day >= planned_days
    return {"day": day, "srm": srm, "guardrails": guardrails, "quality": quality, "primary": primary,
            "progress": progress, "planned_days": planned_days, "recommended_case": case, "reason": reason,
            "ready_for_decision": case == 1 and sample_done and time_done}


def readout(metrics: List[MetricRows], assigned: Dict[str, float], control: str, alpha: float,
            power: float, prior: float, planned_n_per_arm: int,
            weights: Optional[Dict[str, float]] = None, limits: Optional[Dict[str, float]] = None,
            z_boundary: Optional[float] = None) -> dict:
    """Decision readout. Only the primary metric decides; guardrails veto per arm; secondaries inform.

    Refuses incomplete snapshots. Before the planned sample a decision needs a pre-registered z boundary.
    """
    if control not in assigned:
        raise ValueError(f"control arm {control!r} is not in --assigned")
    gaps = missing_cells(metrics, list(assigned))
    if gaps:
        raise ValueError("snapshot is missing rows, so the test family would change: " + ", ".join(gaps))
    srm = _srm_section(assigned, weights)
    limits = limits or {}
    treatments = [a for a in assigned if a != control]
    primary_m = next(m for m in metrics if m.role == "primary")
    good = 1 if primary_m.direction == "increase" else -1

    n_min = min(primary_m.arms[a].n for a in assigned)
    interim = n_min < planned_n_per_arm

    prim = [compare(primary_m.name, primary_m.kind, primary_m.direction, primary_m.arms[control], a,
                    primary_m.arms[a], alpha) for a in treatments]
    rej, adj = holm([c.p_two_sided for c in prim], alpha)
    primary = []
    for c, r, p_adj in zip(prim, rej, adj):
        crosses = z_boundary is None or abs(c.z) >= z_boundary
        sig = r and c.valid and (not interim or (z_boundary is not None and crosses))
        primary.append({**asdict(c), "p_holm": p_adj, "significant": sig,
                        "winner": sig and c.diff * good > 0, "loser": sig and c.diff * good < 0,
                        "twyman_flag": c.diff * good > 0 and abs(c.rel_lift) > TWYMAN_REL_LIFT})

    sec_cmp = [compare(m.name, m.kind, m.direction, m.arms[control], a, m.arms[a], alpha)
               for m in metrics if m.role == "secondary" for a in treatments]
    sec_rej, sec_adj = holm([c.p_two_sided for c in sec_cmp], alpha) if sec_cmp else ([], [])
    secondary = [{**asdict(c), "p_holm": p, "significant": r} for c, r, p in zip(sec_cmp, sec_rej, sec_adj)]

    guardrails = [_guardrail(m, compare(m.name, m.kind, m.direction, m.arms[control], a, m.arms[a], alpha),
                             alpha / 2, limits)
                  for m in metrics if m.role == "guardrail" for a in treatments]
    harmed_arms = {g["arm"] for g in guardrails if g["harmed"]}

    if primary_m.kind == "proportion":
        achieved_mde = mde_proportion(primary_m.arms[control].mean, n_min, alpha, power, primary_m.direction)
    else:
        sd = math.sqrt(primary_m.arms[control].variance("mean"))
        achieved_mde = mde_mean(sd, n_min, alpha, power) if sd > 0 else float("nan")

    winners = [p for p in primary if p["winner"]]
    clean = [p for p in winners if p["arm"] not in harmed_arms]
    losers = [p for p in primary if p["loser"]]
    unreliable = [p for p in primary if not p["valid"]]
    if srm["mismatch"]:
        case, label = "invalid", "SRM: do not read the result; find the cause and rerun (back to station 6)"
    elif unreliable:
        case, label = "insufficient", ("too little data for this test in " + ", ".join(p["arm"] for p in unreliable)
                                       + ": " + unreliable[0]["note"])
    elif interim and not winners and not losers:
        case, label = "continue", "planned sample not reached; keep running to plan (station 7)"
    elif len(clean) == 1:
        case, label = "1.1", f"{clean[0]['arm']} is the one significant winner with no guardrail harm: lock it and roll out"
    elif len(clean) > 1:
        case, label = "1.2", ("several arms win (" + ", ".join(p["arm"] for p in clean) + "): pick by a "
                              "pre-registered rule, or run a follow-up comparing only these arms")
    elif winners:
        case, label = "2", ("primary won but a guardrail is harmed in " + ", ".join(sorted(harmed_arms & {p['arm'] for p in winners}))
                            + ": do not ship as is (Reject, or Root cause if the harm is unexpected)")
    elif losers:
        case, label = "2", ("variant significantly worse on the primary metric in " + ", ".join(p["arm"] for p in losers)
                            + ": keep control (2.2); Root cause (3) if the hypothesis predicted a win")
    else:
        case, label = "2", "inconclusive: no significant difference (2.2 by default; 2.1 only as a new pre-registered run)"
    if interim and (winners or losers) and case in ("1.1", "1.2", "2"):
        label += "; decided at a pre-registered interim look"

    return {"srm": srm, "primary_metric": primary_m.name, "direction": primary_m.direction, "alpha": alpha,
            "primary": primary, "secondary": secondary, "guardrails": guardrails, "n_min_per_arm": n_min,
            "planned_n_per_arm": planned_n_per_arm, "interim": interim, "z_boundary": z_boundary,
            "achieved_mde": achieved_mde, "primary_kind": primary_m.kind,
            "false_positive_risk": false_positive_risk(alpha, power, prior) if winners else None,
            "prior": prior, "recommended_case": case, "recommendation": label}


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
            c = compare(dim, "proportion", "increase", ArmStat(rest_u, rest_s), name, ArmStat(u, s), alpha)
            tests.append((name, u, s, c))
        rej, adj = holm([t[3].p_two_sided for t in tests], alpha)
        for (name, u, s, c), r, p in zip(tests, rej, adj):
            out.append({"dimension": dim, "segment": name, "users": u, "share": u / tot_u, "rate": s / u,
                        "rest_rate": c.control_mean, "rel_diff": c.rel_lift, "p_holm": p, "abnormal": r})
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


# ---------------------------------------------------------------- formatting

def _pct(x: Optional[float], digits: int = 2) -> str:
    return "n/a" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x * 100:.{digits}f}%"


def _num(x: float) -> str:
    return f"{x:,.4g}" if abs(x) < 1000 else f"{x:,.0f}"


CASE_TEXT = {1: "Case 1: normal, keep running to plan", 2: "Case 2: abnormal, fix during the run and continue (station 7)",
             3: "Case 3: pause, update and rerun (station 6)", 4: "Case 4: stop now, negative impact (4.1 fix, or 4.2 new ticket)"}


def format_monitor(r: dict) -> str:
    s = r["srm"]
    lines = [f"## Monitor report, day {r['day']}", "",
             f"**Recommendation: {CASE_TEXT[r['recommended_case']]}.** {r['reason'].capitalize()}.",
             "", "| Check | Result |", "| --- | --- |",
             f"| Sample ratio | {' / '.join(f'{a} {c:,}' for a, c in zip(s['arms'], s['counts']))}; "
             f"chi2 {s['chi2']:.2f}, p {s['p']:.2e} → {_srm_word(s)} |",
             f"| Progress to planned sample | {_pct(r['progress'], 0) if r['progress'] is not None else 'no plan given'} |",
             f"| Day / planned days | {r['day']} / {r['planned_days'] if r['planned_days'] else 'not given'} |",
             f"| Data quality | {'; '.join(r['quality']) if r['quality'] else 'ok'} |"]
    if r["guardrails"]:
        lines += ["", "| Guardrail | Arm | Control | Arm | Change | p (harm) | Limit | Status |",
                  "| --- | --- | --- | --- | --- | --- | --- | --- |"]
        lines += [_guardrail_row(g, with_means=True) for g in r["guardrails"]]
    if r["primary"]:
        lines += ["", "Primary metric (shown on request; do not stop or decide on it before the planned horizon):", "",
                  "| Arm | Change | p |", "| --- | --- | --- |"]
        lines += [f"| {p['arm']} | {_pct(p['rel_lift'])} | {p['p_two_sided']:.4f} |" for p in r["primary"]]
    else:
        lines += ["", "Primary metric is blind until the planned horizon, so nobody stops the test on a lucky day."]
    if r["ready_for_decision"]:
        lines += ["", "Planned sample and date reached with no safety issue: move to station 8 (readout)."]
    return "\n".join(lines)


def _srm_word(s: dict) -> str:
    if not s["assessable"]:
        return "not assessable yet (expected count below 5)"
    return "MISMATCH" if s["mismatch"] else "ok"


def _guardrail_row(g: dict, with_means: bool) -> str:
    status = "HARMED (over limit)" if g["over_limit"] else "HARMED" if g["harmed"] else "ok"
    if g["note"]:
        status += f" · {g['note']}"
    limit = _pct(g["limit"], 0) if g["limit"] is not None else "-"
    means = f"{_num(g['control_mean'])} | {_num(g['arm_mean'])} | " if with_means else ""
    return f"| {g['metric']} | {g['arm']} | {means}{_pct(g['rel_lift'])} | {g['p_harm']:.4f} | {limit} | {status} |"


def format_readout(r: dict) -> str:
    s = r["srm"]
    level = f"{1 - r['alpha']:.0%}"
    lines = [f"## Readout: {r['primary_metric']} (good = {r['direction']})", "",
             f"**Recommendation: Case {r['recommended_case']}.** {r['recommendation'][0].upper()}{r['recommendation'][1:]}.", "",
             f"| Arm | Control | Arm | Change (rel) | Diff, {level} CI per comparison | p (Holm) | Result |",
             "| --- | --- | --- | --- | --- | --- | --- |"]
    for p in r["primary"]:
        verdict = "WIN" if p["winner"] else "LOSS" if p["loser"] else "not significant"
        if p["twyman_flag"]:
            verdict += " · above 5%: verify (Twyman)"
        if p["note"]:
            verdict += f" · {p['note']}"
        lines.append(f"| {p['arm']} | {_num(p['control_mean'])} | {_num(p['arm_mean'])} | {_pct(p['rel_lift'])} | "
                     f"{_num(p['diff'])} [{_num(p['ci_low'])}, {_num(p['ci_high'])}] | {p['p_holm']:.4f} | {verdict} |")
    mde = r["achieved_mde"]
    if r["primary_kind"] == "proportion":
        mde_txt = "undefined (baseline 0 or 1)" if math.isnan(mde) else "none reachable" if math.isinf(mde) else _pct(mde) + " relative"
    else:
        mde_txt = "undefined (zero variance)" if math.isnan(mde) else _num(mde) + " absolute"
    stage = "interim look" if r["interim"] else "planned horizon"
    if r["interim"]:
        stage += f", z boundary {r['z_boundary']}" if r["z_boundary"] else ", no boundary given: no decision allowed"
    lines += ["", "| Check | Result |", "| --- | --- |",
              f"| Sample ratio | p {s['p']:.2e} → {_srm_word(s)} |",
              f"| Sample per arm | {r['n_min_per_arm']:,} of {r['planned_n_per_arm']:,} planned ({stage}) |",
              f"| Smallest effect this sample could detect (80% power) | {mde_txt} |"]
    if r["false_positive_risk"] is not None:
        lines.append(f"| False positive risk of a win | {_pct(r['false_positive_risk'], 0)} if {_pct(r['prior'], 0)} "
                     "of ideas truly work (a sensitivity estimate, not a fact) |")
    if r["guardrails"]:
        lines += ["", "| Guardrail | Arm | Change | p (harm) | Limit | Status |", "| --- | --- | --- | --- | --- | --- |"]
        lines += [_guardrail_row(g, with_means=False) for g in r["guardrails"]]
    if r["secondary"]:
        lines += ["", "Secondary metrics inform; they do not decide.", "",
                  "| Secondary | Arm | Change | p (Holm) | Significant |", "| --- | --- | --- | --- | --- |"]
        lines += [f"| {x['metric']} | {x['arm']} | {_pct(x['rel_lift'])} | {x['p_holm']:.4f} | {'yes' if x['significant'] else 'no'} |"
                  for x in r["secondary"]]
    if r["primary_kind"] == "proportion" and not math.isnan(mde) and any(
            p["winner"] and abs(p["rel_lift"]) < mde for p in r["primary"]):
        lines += ["", "The observed lift is smaller than the effect this sample could reliably detect: the true effect "
                      "is probably smaller still (winner's curse). Expect less at rollout."]
    if r["recommendation"].startswith("inconclusive"):
        ranges = "; ".join(f"{p['arm']}: [{_num(p['ci_low'])}, {_num(p['ci_high'])}]" for p in r["primary"])
        lines += ["", f"Report it as inconclusive, not as 'no effect'. Differences still compatible with the data: {ranges}. "
                      "Keeping a variant (2.2) needs a non-inferiority margin from the plan that these intervals clear."]
    return "\n".join(lines)


# ---------------------------------------------------------------- CLI

def _emit(result, as_json: bool, formatter=None) -> None:
    if as_json:
        print(json.dumps(result, indent=2, default=float))
    elif formatter:
        print(formatter(result))
    else:
        print(result)


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("size", help="sample size and run length")
    p.add_argument("--baseline", type=float, help="baseline rate of a proportion metric, e.g. 0.05")
    p.add_argument("--mde-rel", type=float, help="relative lift to detect, e.g. 0.05 for +5%%")
    p.add_argument("--sd", type=float, help="standard deviation of a mean metric")
    p.add_argument("--mde-abs", type=float, help="absolute difference to detect for a mean metric")
    p.add_argument("--alpha", type=float, default=0.05)
    p.add_argument("--power", type=float, default=0.80)
    p.add_argument("--arms", type=int, default=2, help="arms including control; alpha is split over the comparisons")
    p.add_argument("--split", help="traffic weights per arm, e.g. 50,50 or 90,10 (default equal)")
    p.add_argument("--daily-eligible", type=float, help="eligible (triggered) users per day")
    p.add_argument("--exposure", type=float, default=1.0, help="share of eligible users in the experiment")

    p = sub.add_parser("mde", help="detectable effect for the traffic you have")
    p.add_argument("--n-per-arm", type=int, required=True)
    p.add_argument("--baseline", type=float)
    p.add_argument("--direction", choices=["increase", "decrease"], default="increase", help="good direction")
    p.add_argument("--sd", type=float)
    p.add_argument("--alpha", type=float, default=0.05)
    p.add_argument("--power", type=float, default=0.80)

    p = sub.add_parser("fpr", help="false positive risk of a significant win")
    p.add_argument("--alpha", type=float, default=0.05)
    p.add_argument("--power", type=float, default=0.80)
    p.add_argument("--prior", type=float, default=DEFAULT_PRIOR_WIN_RATE, help="share of ideas that truly work")
    p.add_argument("--win-rate", type=float, help="observed share of past tests that won; converted to a prior")

    p = sub.add_parser("srm", help="sample ratio mismatch")
    p.add_argument("--counts", required=True, help="control=100083,variant=92443")
    p.add_argument("--weights", help="intended split, e.g. control=1,variant=1 (default equal)")

    for name in ("monitor", "readout"):
        p = sub.add_parser(name, help="station 7 safety report" if name == "monitor" else "station 8 readout")
        p.add_argument("snapshot", help="cumulative snapshot CSV")
        p.add_argument("--assigned", required=True, help="assigned users per arm, control=..,variant=..")
        p.add_argument("--weights", help="intended split (default equal)")
        p.add_argument("--control", default="control")
        p.add_argument("--planned-n", type=int, required=(name == "readout"),
                       help="planned units per arm, copied from the experiment plan")
        p.add_argument("--limits", help="guardrail stop limits as relative bad change, e.g. refund_rate=0.10")
        if name == "monitor":
            p.add_argument("--day", type=int, required=True)
            p.add_argument("--planned-days", type=int, help="planned run length from the plan")
            p.add_argument("--show-primary", action="store_true", help="also print the primary metric (peeking risk)")
        else:
            p.add_argument("--alpha", type=float, default=0.05, help="copy from the plan")
            p.add_argument("--power", type=float, default=0.80, help="copy from the plan")
            p.add_argument("--prior", type=float, default=DEFAULT_PRIOR_WIN_RATE, help="share of ideas that truly work")
            p.add_argument("--win-rate", type=float, help="observed team win rate; converted to a prior")
            p.add_argument("--z-boundary", type=float, help="pre-registered |z| boundary for an interim look")

    p = sub.add_parser("segments", help="abnormal-signal scan across segments")
    p.add_argument("csv", help="dimension,segment,users,successes")
    p.add_argument("--alpha", type=float, default=0.05)

    p = sub.add_parser("opportunity", help="Ulwick opportunity scores")
    p.add_argument("csv", help="outcome,importance,satisfaction[,segment]")
    p.add_argument("--scale", choices=["10", "pct"], default="10", help="0-10 averages or 0-100 top-2-box %%")

    a = ap.parse_args(argv)
    try:
        if a.cmd == "size":
            if a.arms < 2:
                ap.error("--arms must be at least 2")
            alpha_c = decision_alpha(a.alpha, a.arms)
            if a.baseline is not None and a.mde_rel is not None:
                n = sample_size_proportion(a.baseline, a.baseline * (1 + a.mde_rel), alpha_c, a.power)
            elif a.sd is not None and a.mde_abs is not None:
                n = sample_size_mean(a.sd, a.mde_abs, alpha_c, a.power)
            else:
                ap.error("size needs --baseline and --mde-rel, or --sd and --mde-abs")
            split = [float(x) for x in a.split.split(",")] if a.split else [1.0] * a.arms
            if len(split) != a.arms or min(split) <= 0:
                ap.error("--split needs one positive weight per arm")
            total = math.ceil(n * sum(split) / min(split))
            res = {"n_per_arm": n, "total": total, "alpha": a.alpha, "alpha_per_comparison": alpha_c,
                   "power": a.power, "arms": a.arms, "split": split}
            if a.daily_eligible:
                res["days"], res["days_whole_weeks"] = run_days(n, a.arms, a.daily_eligible, a.exposure, split)
            if a.mde_rel is not None and a.mde_rel > TWYMAN_REL_LIFT:
                res["warning"] = "MDE above 5% relative: real effects that large are rare; expect a null result"
            if a.json:
                _emit(res, True)
            else:
                print(f"Users per arm (smallest arm): {n:,} · total: {total:,} (alpha {a.alpha}, "
                      f"{alpha_c:.4g} per comparison, power {a.power:.0%}, {a.arms} arms, split {a.split or 'equal'})")
                if "days" in res:
                    print(f"Run length: {res['days']} days → plan {res['days_whole_weeks']} days (whole weeks)")
                if "warning" in res:
                    print("Warning: " + res["warning"])
        elif a.cmd == "mde":
            if a.baseline is not None:
                m = mde_proportion(a.baseline, a.n_per_arm, a.alpha, a.power, a.direction)
                _emit({"mde_rel": m}, a.json) if a.json else print(
                    f"Smallest detectable relative change ({a.direction}): {_pct(m)}")
            elif a.sd is not None:
                m = mde_mean(a.sd, a.n_per_arm, a.alpha, a.power)
                _emit({"mde_abs": m}, a.json) if a.json else print(f"Smallest detectable absolute difference: {_num(m)}")
            else:
                ap.error("mde needs --baseline or --sd")
        elif a.cmd == "fpr":
            prior = prior_from_win_rate(a.win_rate, a.alpha, a.power) if a.win_rate is not None else a.prior
            f = false_positive_risk(a.alpha, a.power, prior)
            _emit({"prior": prior, "false_positive_risk": f}, a.json) if a.json else print(
                f"False positive risk of a significant win: {_pct(f, 1)} (alpha {a.alpha}, power {a.power:.0%}, "
                f"{_pct(prior, 1)} of ideas truly work)")
        elif a.cmd == "srm":
            counts = parse_pairs(a.counts)
            weights = parse_pairs(a.weights) if a.weights else None
            res = _srm_section(counts, weights)
            _emit(res, a.json) if a.json else print(
                f"chi2 {res['chi2']:.2f}, p {res['p']:.2e} → "
                + ("MISMATCH: do not read results; find the cause" if res["mismatch"] else _srm_word(res)))
            return 1 if res["mismatch"] else 0
        elif a.cmd in ("monitor", "readout"):
            metrics = load_snapshot(a.snapshot)
            assigned = parse_pairs(a.assigned)
            if a.control not in assigned:
                ap.error(f"--assigned must include the control arm {a.control!r}")
            weights = parse_pairs(a.weights) if a.weights else None
            limits = parse_pairs(a.limits) if a.limits else None
            if a.cmd == "monitor":
                res = monitor(metrics, assigned, a.control, a.day, a.planned_n, weights, show_primary=a.show_primary,
                              planned_days=a.planned_days, limits=limits)
                _emit(res, a.json, format_monitor)
                return {1: 0, 2: 12, 3: 13, 4: 14}[res["recommended_case"]]
            prior = prior_from_win_rate(a.win_rate, a.alpha, a.power) if a.win_rate is not None else a.prior
            res = readout(metrics, assigned, a.control, a.alpha, a.power, prior, a.planned_n, weights, limits,
                          a.z_boundary)
            _emit(res, a.json, format_readout)
        elif a.cmd == "segments":
            res = segment_scan(a.csv, a.alpha)
            if a.json:
                _emit(res, True)
            else:
                print("| Dimension | Segment | Users | Share | Rate | Rest | Rel diff | p (Holm) | Signal |")
                print("| --- | --- | --- | --- | --- | --- | --- | --- | --- |")
                for d in res:
                    print(f"| {d['dimension']} | {d['segment']} | {d['users']:,} | {_pct(d['share'], 1)} | {_pct(d['rate'])} | "
                          f"{_pct(d['rest_rate'])} | {_pct(d['rel_diff'], 1)} | {d['p_holm']:.4f} | "
                          f"{'ABNORMAL' if d['abnormal'] else ''} |")
                print("\nAbnormal means different from the rest of its dimension: a correlation to explain, not a cause.")
        elif a.cmd == "opportunity":
            res = opportunity_table(a.csv, a.scale)
            if a.json:
                _emit(res, True)
            else:
                print("| Desired outcome | Segment | Importance | Satisfaction | Opportunity | Band |")
                print("| --- | --- | --- | --- | --- | --- |")
                for d in res:
                    print(f"| {d['outcome']} | {d['segment']} | {d['importance']:.1f} | {d['satisfaction']:.1f} | "
                          f"{d['score']:.1f} | {d['band']} |")
    except (ValueError, KeyError, StopIteration, OSError, ZeroDivisionError) as exc:
        print(f"expstats: {exc}", file=sys.stderr)
        return 64
    return 0


if __name__ == "__main__":
    sys.exit(main())
