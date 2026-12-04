# Station 8: Experiment Decision (readout)

Goal: a readout the human can decide from, then a learning record.

## Steps
1. Only at the planned sample/date (or a pre-registered interim look).
2. Run:
   ```bash
   python3 scripts/expstats.py readout final.csv --assigned control=N,variant=N \
     --planned-n <plan> --alpha <plan> --power <plan> --limits <plan> \
     [--win-rate <team win rate> | --prior 0.10] [--z-boundary <plan, interim only>] > 08-readout.md
   ```
   Every flag comes from the plan. The script refuses a snapshot missing any metric/arm row.
   ```
   ```
3. Write the readout in this order (`templates/readout.md`): decision recommendation and confidence;
   design (unit, split, dates, sample); primary estimate with CI; detectable effect; guardrails;
   secondaries (Holm); data quality; segment cuts that were **pre-registered** (others = new hypotheses).
4. Critic review (fresh context) of plan + readout. Close findings.
5. **Gate G5**: human chooses a case.

## Cases
- **1 Accept**
  - 1.1 One clear winner → lock final variant, roll out (staged: 10% → 50% → 100% with guardrails watched).
  - 1.2 More than two variants, winners not clearly different → follow-up test of the winners only → roll out.
- **2 Reject** (no significant win, or a win that harms a guardrail)
  - 2.1 Run more, only as a **new pre-registered run** with a new sample size (never extend the old one).
    - 2.1.1 No change → as 2.2.  2.1.2 Changes → go to Case 1.
  - 2.2 Keep control (default). Keep the variant only if the plan set a non-inferiority margin and the whole
    CI stays inside it; "not significant" alone never justifies keeping it.
- **3 Root cause**: result contradicts the hypothesis or a guardrail moved unexpectedly. Re-analyse data;
  if the root cause persists, open a new ticket with the new root-cause hypothesis → new experiment.

Script mapping: `invalid` (SRM) → back to 6; `insufficient` (too few events, zero variance) → exact test
by an analyst, or run longer under a new plan; `continue` → stay in 7; `1.1`, `1.2`, `2` as above.
`1.2` never picks a winner from the data: use the plan's rule or a follow-up test. Root cause (3) is
always a human call.
The false positive risk is a sensitivity estimate; `--win-rate` converts an observed win rate to a prior.

## Learning (after G5)
Fill `templates/learning.md` and route: Case 1, 2 → station 1 or 2 of the next ticket; Case 3 → station 1.
Track the team win rate (wins / finished tests); it becomes `--prior` for the next readout.
