---
name: product-factory
description: Product-builder factory that runs a growth bet from objective to experiment decision through 8 stations (Kaizen growth loop) - objective and PRD draft 1, metric tree and lever, segmentation and abnormal signals, JTBD and opportunity scores, solution with PRD draft 2 and prototype, experiment setup with power and PRD draft 3, monitoring reports D1/D3/D7/D14, readout and Accept/Reject/Root-cause decision. Agents do the work at each station; the human decides at the gates. Use when asked to frame a product problem, pick a growth lever, size or set up an A/B test, monitor or read out an experiment, decide ship or kill, or "run the product factory" on a ticket. Hands code work to skill factory. Not for writing code or for generic PM templates with no data.
---

# Product factory

One **ticket** = one growth bet. It moves through 8 stations. Agents prepare evidence and a recommendation;
the **human decides** at every gate. Code is built by the software `factory` skill, never here.
Write skill outputs in the user's language; keep metric names and code identifiers as they are.

## Stations

| # | Station | Output (file in the ticket folder) | Reference |
|---|---|---|---|
| 1 | Growth Objective | `01-objective.md` = PRD Draft 1 | `references/s1-objective.md` |
| 2 | Growth Lever | `02-lever.md`: metric tree, scorecard, chosen lever | `references/s2-lever.md` |
| 3 | Growth Segmentation | `03-segments.md`: segments, abnormal signals, correlation vs cause | `references/s3-segments.md` |
| 4 | Growth Outcome | `04-outcomes.md`: JTBD, job map, desired outcomes, opportunity scores | `references/s4-outcomes.md` |
| 5 | Growth Tool | `05-solution.md` = PRD Draft 2, prototype, usability result, build issue | `references/s5-solution.md` |
| 6 | Setup Experiment | `06-experiment.md` = PRD Draft 3, the pre-registered plan | `references/s6-experiment.md` |
| 7 | Monitor Experiment | `07-monitor-dN.md` per look (D1, D3, D7, D14) | `references/s7-monitor.md` |
| 8 | Experiment Decision | `08-readout.md`, then `learning.md` | `references/s8-decision.md` |

Gates, cases and loops back: `references/gates.md`. Statistics rules and traps: `references/stats.md`.

## Ticket folder

`<repo or notes dir>/product/<KEY>-<slug>/` with `ticket.md` (from `templates/ticket.md`) plus one file per
station. `ticket.md` holds the station, gate log and links; it is the only status record. If the team tracks
work in an issue tracker (Linear, GitHub Issues), mirror the station as a label `station/N` and link the folder; the folder stays the source.
Ask where tickets live the first time; do not invent a location.

## How to run a station

1. Read `ticket.md` and every earlier station file. Read only the reference for the current station.
2. **Collect inputs, do not invent them.** Each reference lists required inputs. Missing data → ask, or write
   the exact query/export needed and stop. Never fill a metric, baseline, sample or survey result with a guess.
   Assumptions are allowed only when labelled `ASSUMPTION` with how to check it.
3. **Do numbers with the script, never in your head:**
   `python3 <skill-dir>/scripts/expstats.py <size|mde|fpr|srm|monitor|readout|segments|opportunity> ...`
   Paste the command and its output into the station file.
4. Fill the station template. Every claim cites its source: query, dashboard, file, interview id.
5. Run the station's exit checklist. Unmet items stay listed as open, not silently dropped.
6. At a gate: write the recommendation with evidence and stop. Record the human's choice in the gate log.
   Never take the decision yourself, even when it looks obvious.

## Gates (human decides)

| Gate | After | Question | Options |
|---|---|---|---|
| G1 Lever | 2 | Is this the lever and the metric to move? | go / rework 1-2 / drop |
| G2 Problem | 4 | Is this the underserved outcome worth solving? | go / back to 3 / drop |
| G3 Launch | 6 | Enough to launch? | launch / back to 6 (fix plan) |
| G4 Monitor | each look | Which case? | 1 continue / 2 fix and continue / 3 pause, rerun / 4 kill |
| G5 Decision | 8 | Accept, Reject or Root cause? | 1.1 / 1.2 / 2.1 / 2.2 / 3 |

G3, G4, G5 come from the Kaizen loop; G1 and G2 stop a weak bet before build cost. Details: `references/gates.md`.

## Roles

- **Foreman (this agent):** runs a station, uses the script, writes the files, recommends at gates.
- **Critic (fresh context, read-only):** before G3 and G5, a fresh subagent, or another agent via
  skill `handoff` (`agent-run auto read <dir> --not <you>`), gets only the station files and `references/stats.md`, and lists problems with file references.
  It does not see your reasoning. Fix or answer each finding before showing the gate.
- **Builder:** station 5 build work becomes one software-factory issue (`templates/build-issue.md`);
  skill `factory` takes it from there. Feature flag and event tracking are part of its Acceptance.
- **Human:** owns gates, data access, launch, rollout and kill switches.

## Monitor command (station 7 only)

```bash
python3 scripts/expstats.py monitor snapshot.csv --assigned control=N,variant=N \
  --planned-n N --planned-days D --limits refund_rate=0.10 --day 7
```
Exit code 0 = case 1, 12/13/14 = case 2/3/4 (2 and 64 = bad arguments or input), so a scheduled job can alert. The primary metric stays
hidden until the planned horizon; `--show-primary` exists only for a pre-registered interim look.

## Learning loop

After G5 write `learning.md` (`templates/learning.md`): what we believed, what happened, what changes.
Route it: Case 1 and 2 → feed station 1 or 2 of the next ticket; Case 3 → station 1 with a new root-cause
hypothesis. A lesson about this process itself → propose an edit to this skill (reference or template),
shown to the human; never edit silently.

## Gotchas

- A dashboard dip is not a lever. Do station 2 before ideas: a lever is an input metric you can move.
- Segments that differ are correlations. Station 3 ends with a cause hypothesis, not a conclusion.
- Opportunity scores need survey data from real users; without it, label the table `ASSUMPTION` and ask G2 to
  decide with that risk visible.
- Size the test on the **triggered** users who reach the change, not all traffic, and trigger the same way in
  every arm, before the treatment can act.
- MDE above 5% relative is almost never real (Kohavi); the script warns. Under-powered tests exaggerate wins.
- One primary metric. More decision metrics need Holm, and the script refuses two primaries.
- Do not peek or extend a test to reach significance. SRM fails → result invalid, find the cause.
- "No significant difference" is reported as "no effect larger than X was detectable".
- Any lift that looks great is checked first (Twyman's law), not celebrated.
