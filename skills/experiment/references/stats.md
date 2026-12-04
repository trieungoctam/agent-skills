# Statistics rules and traps

Sources: Kohavi, Tang, Xu, *Trustworthy Online Controlled Experiments*; Kohavi and Sonnet webinar (GrowthBook,
Jul 2026); "A/B testing statistics in Python" (dev.to, Nov 2026); Vardis, "A/B tests that hold up" (Nov 2026).
All numbers below come from `scripts/expstats.py`, pinned by its tests.

## Before launch
- Power: alpha 0.05 (stricter for costly wrong calls), power 0.8. 5% → 5.5% needs 31,234 per arm.
- MDE: real effects are small (Bing average rarely above 0.3%). Keep MDE ≤ 5% relative. If traffic only
  allows a larger MDE, say so: a null result will mean "no effect larger than X".
- Halving the MDE needs 4× the users. Levers: more time, closer metric, CUPED (variance × (1 − ρ²)).
- Size on triggered users only.
- One primary metric. With k decision metrics use Holm.
- Write the plan, dated, before data.

## While running
- Peeking: daily looks over 4 weeks → about 26-30% false positives instead of 5%. Interim looks only if
  planned. Classic O'Brien-Fleming, 4 equal looks, alpha 0.05: |z| ≥ 4.05, 2.86, 2.34, 2.02
  (Lan-DeMets spending versions differ slightly, e.g. 3.92, 2.78, 2.30, 2.05; use your platform's).
- Guardrails can be checked each look; that is why the monitor hides the primary metric.

## After
- SRM first: chi-square on assignment counts, flag at p < 0.0005. About 6% of experiments have one.
  Do not adjust; find the cause (bots, redirects, logging, triggering) and rerun.
- False positive risk: at a 10% prior win rate, alpha 0.05, power 0.8 → about 22% of significant wins are
  false. Use the team's real win rate as `--prior`.
- Twyman's law: lift > 5% relative → check data and instrumentation before believing it.
- Winner's curse: significant results from under-powered tests overstate the effect. Expect less at rollout;
  long-running holdouts measure the gap.
- Novelty/primacy: plot the daily effect; a trend means the average is not the long-run effect.
- Ratio metrics (per-session when randomized per user) need the delta method; the script does not do it.
  Use the platform's analysis or convert to per-user metrics.
- Report CIs, not only p-values. Unplanned segment wins are hypotheses, not results.
