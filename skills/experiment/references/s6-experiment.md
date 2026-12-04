# Station 6: Setup Experiment (PRD Draft 3)

Goal: a written, dated plan before any user is bucketed. Fill `templates/experiment-plan.md`.

## Fields (all required)
- **Hypothesis**: because <cause from 3-4>, <change> will <direction> <primary metric> for <population>.
- **Baseline**: primary metric value for the eligible population, last 2-4 weeks, with source.
- **Target audience → eligible user → exposure**: who could see it; who qualifies (trigger condition);
  what % of eligible users enter the test. The trigger must be decided **before** the treatment can act and
  be logged the same way in every arm (control logs "would have seen it"). If the change alters navigation
  before the trigger point, analyse everyone assigned instead. Check SRM on the triggered set too.
- **Randomization unit = analysis unit**: user (default), account (B2B, shared state), session (only for
  stateless UI). Snapshot `n` counts these units; with account randomization, aggregate metrics per account.
- **Bucket**: arms, split, salt; exclude users in overlapping experiments on the same surface.
- **Flag on/off**: flag name, default off, who can switch it, kill switch tested.
- **Metrics**: one primary (the only one that decides), secondaries (inform), guardrails with direction and a
  practical stop limit (relative bad change, e.g. refunds +10%) passed to the script as `--limits`.
- **Events and properties**: from the tracking plan; verified firing in staging.
- **Alpha, power, MDE**: alpha by cost of a wrong call (0.05 default; 0.01 for hard-to-reverse changes),
  power 0.8, MDE ≤ 5% relative unless justified.
- **Sample and duration**:
  ```bash
  python3 scripts/expstats.py size --baseline 0.05 --mde-rel 0.05 --arms 2 --split 50,50 \
    --daily-eligible 8000 --exposure 0.5
  ```
  Run whole weeks; minimum 1 week, at least 2 for retention-sensitive metrics.
- **Analysis plan**: fixed horizon (default) or pre-set interim looks with their z boundaries
  (`--z-boundary`). Several treatment arms: the script splits alpha for sizing and applies Holm at readout.
  If several arms may win, write the rule that picks one (cost, simplicity) now, not after the data.
- **Non-inferiority margin**: needed only if "keep the variant when not worse" (2.2) is an option.
- **Decision rule**: write in advance what result leads to Accept / Reject / Root cause.
- **Monitor plan**: looks at D1, D3, D7, D14 (safety only), who receives the report, stop rules for
  guardrails.

## Pre-launch checks
- A/A test or a recent A/A on the same assignment system passed (no SRM, p-values look uniform).
- Too slow to reach sample? Options: CUPED (pre-period metric), a closer proxy metric, larger MDE with the
  human's consent, longer run. Write the trade-off.

## Exit checklist
- [ ] Every field above filled and dated.
- [ ] Script command and output pasted.
- [ ] Critic review done (fresh context), findings closed.

**Gate G3**: "enough to launch?" Launch → station 7. Not enough → stay in 6 and fix the listed gaps.
