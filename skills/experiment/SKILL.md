---
name: experiment
description: Run an A/B test end to end with real statistics, in 3 stations - setup with sample size, power and a pre-registered plan (PRD draft 3), monitoring reports at D1/D3/D7/D14 with sample-ratio and guardrail checks, and the readout with an Accept/Reject/Root-cause decision and the lesson learned. Agents compute and recommend; the human decides at gates G3 (launch), G4 (each look) and G5 (decision). Use when asked to size or plan an A/B test, compute MDE or false positive risk, check a sample ratio mismatch, read a running experiment's snapshot, decide whether to keep running, ship or kill, or write an experiment readout. Not for choosing what to build (skill discover) or writing code (skill build).
---

# Experiment

Prove or disprove a growth bet. This skill runs stations 6–8 of a ticket (stations 1–5 belong to skill
`discover`) and also works alone for any A/B test question. Write outputs in the user's language; keep
metric names and code identifiers as they are.

## Stations

| # | Station | Output (file in the ticket folder) | Reference |
|---|---|---|---|
| 6 | Setup | `06-experiment.md` = PRD draft 3, the pre-registered plan | `references/s6-experiment.md` |
| 7 | Monitor | `07-monitor-dN.md` per look (D1, D3, D7, D14) | `references/s7-monitor.md` |
| 8 | Decision | `08-readout.md`, then `learning.md` | `references/s8-decision.md` |

Gates, cases and loops: `references/gates.md`. Statistics rules and traps: `references/stats.md`.

## Ticket folder

Inside a ticket (`product/<KEY>-<slug>/`), read `ticket.md` and every earlier station file first; `ticket.md`
holds the station and the gate log and is the only status record. For a one-off question with no ticket
(for example "size this test"), answer directly with the script and offer to open a ticket.

## With Linear (skill `linear`)
If the ticket is a Linear project (`references/mapping.md` of skill `linear`):
- Station files are project documents: **06 Experiment plan**, **07 Monitor D7**, **08 Readout**, **Learning**.
- Every monitor look is also a project update: case 1 = on track, case 2 = at risk, case 3 or 4 = off track.
- G3 and G5 recommendations are project updates; the person decides in Linear; copy the decision to **Ticket**.
- Link the readout and dashboard on the build issue with `link`.

## How to run a station

1. Read only the reference for the current station.
2. **Collect inputs, do not invent them.** Baselines, traffic, snapshots and assignment counts come from the
   user's data. Missing → ask, or write the exact query or export needed and stop.
3. **Numbers come from the script**, never from your head; paste the command and its output:
   `python3 <skill-dir>/scripts/expstats.py <size|mde|fpr|srm|monitor|readout> ...`
4. Fill the station template (`templates/`). Every claim cites its source.
5. Run the station's exit checklist. Unmet items stay listed as open.
6. At a gate: write the recommendation with evidence and stop. Record the human's choice in the gate log.

## Gates (the human decides)

| Gate | After | Question | Options |
|---|---|---|---|
| G3 Launch | station 6 | Enough to launch? | launch · back to 6 (fix plan) |
| G4 Monitor | each look | Which case? | 1 continue · 2 fix and continue · 3 pause, rerun · 4 kill |
| G5 Decision | station 8 | Accept, Reject or Root cause? | 1.1 · 1.2 · 2.1 · 2.2 · 3 |

Before G3 and G5 a fresh critic reviews read-only: a subagent, or another model through skill `handoff`
(`agent-run auto read <ticket-dir> --writer <you>`). It gets only the station files and `references/stats.md`,
never your reasoning. Fix or answer each finding before showing the gate.

## Monitor command (station 7)

```bash
python3 scripts/expstats.py monitor snapshot.csv --assigned control=N,variant=N \
  --planned-n N --planned-days D --limits refund_rate=0.10 --day 7
```
Exit code 0 = case 1, 12/13/14 = case 2/3/4 (2 and 64 = bad arguments or input), so a scheduled job can
alert. The primary metric stays hidden until the planned horizon; `--show-primary` exists only for a
pre-registered interim look.

## Learning loop

After G5 write `learning.md` (`templates/learning.md`): what we believed, what happened, what changes.
Route it in `ticket.md`: Case 1 and 2 → station 1 or 2 of the next ticket (skill `discover`); Case 3 →
station 1 with a new root-cause hypothesis. A lesson about this process itself → propose an edit to this
skill, shown to the human; never edit silently.

## Gotchas
- Size the test on the **triggered** users who reach the change, not all traffic, and trigger the same way in
  every arm, before the treatment can act.
- MDE above 5% relative is almost never real (Kohavi); the script warns. Under-powered tests exaggerate wins.
- One primary metric. More decision metrics need Holm, and the script refuses two primaries.
- Do not peek or extend a test to reach significance. SRM fails → result invalid, find the cause.
- "No significant difference" is reported as "no effect larger than X was detectable".
- Any lift that looks great is checked first (Twyman's law), not celebrated.
- Launch needs the build merged behind a feature flag with tracking verified (skill `build`).
