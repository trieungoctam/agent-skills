# Station 7: Monitor Experiment (D1, D3, D7, D14)

Goal: protect users and data quality while the test runs. Not a place to read the winner.

## Each look
1. Export a cumulative snapshot CSV `metric,role,kind,arm,n,sum,sum_sq,direction`
   and assigned users per arm.
2. Run:
   ```bash
   python3 scripts/expstats.py monitor snapshot.csv --assigned control=N,variant=N \
     --planned-n <plan> --planned-days <plan> --limits <guardrail=limit,...> --day <1|3|7|14> \
     > 07-monitor-r<run>-d<N>.md
   ```
   `r<run>` is the run number (1, then 2 after a Case 3 rerun), so a rerun never overwrites evidence.
   ```
   ```
3. Add context the script cannot see: incidents, releases, campaigns, tracking changes, bot spikes.
4. Recommend a case; **Gate G4**: human picks.

## Cases
| Case | Signal | Action | Next |
|---|---|---|---|
| 1 | No safety issue | Keep running to the planned sample and date | stay in 7 |
| 2 | Abnormal but fixable live (missing events, bot spike) and the lost data is recoverable (backfill, reconciled) or does not touch the primary metric and guardrails | Fix during the run, note the window affected | stay in 7 |
| 3 | SRM, or a bug that taints decision metrics and cannot be recovered, no user harm | Turn off, fix, rerun from scratch | back to 6 |
| 4 | Guardrail harmed (negative impact) | Kill now | 4.1 fixable → 6; 4.2 not fixable → new ticket at 2 or 3 |

Script logic: guardrail harmed (one-sided p < 0.01 per look, or past its `--limits` stop limit) → 4; SRM (p < 0.0005) → 3; data quality
issue → 2; else 1. A human may overrule with a written reason.

## Rules
- Do not stop for a good-looking primary metric. It is hidden on purpose.
- Do not extend the run because the result "is almost significant".
- Data from before a Case 2 fix stays in only when it was backfilled or never touched decision metrics;
  otherwise the case is 3. Note the window in the readout.
- A harmed guardrail in one arm of a multi-arm test: the human may stop only that arm.

## Scheduled bot
The monitor command is the only automated step. A daily job can run it and alert on exit 12, 13, 14
(case 2, 3, 4); exit 2 or 64 means the job itself is broken. It reports; the human decides.
