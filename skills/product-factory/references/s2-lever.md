# Station 2: Growth Lever (metric tree, scorecard)

Goal: break the objective into input metrics and pick the one lever this ticket will move.

## Required inputs
- PRD Draft 1. Metric definitions and recent values (8-12 weeks) for the candidate inputs.

## Metric tree
Decompose the objective into a product of drivers until the leaves are things a team can change.
Example: `Revenue = Active users × Conversion to paid × ARPPU`; `Active users = New + Retained + Resurrected`.
Each node: definition, current value, trend, source. Mark nodes where the math does not add up (data issue).

## Scorecard (layered)
Three layers, top to bottom:
1. **Objective** (one): the station 1 metric.
2. **Levers** (3-6): input metrics from the tree that move the objective.
3. **Guardrails**: metrics that must not get worse (revenue, refunds, latency, errors, unsubscribe, support tickets).

ASSUMPTION: the Kaizen diagram says "Pyramid Scorecard". If your team defines it differently, replace this
section and tell the skill owner, so this reference matches.

## Choosing the lever
Score each candidate lever 1-5 on: **impact** (elasticity: how much the objective moves per 1% of lever,
from the tree math), **reach** (share of users touched), **confidence** (evidence quality), **ease**
(time to test). Show the table; recommend one with the reason. Ties go to the lever with faster feedback.

## Exit checklist
- [ ] Tree adds up to the objective within data noise; gaps listed.
- [ ] Each lever has a definition, baseline, owner and source.
- [ ] Guardrails named with their current values.
- [ ] One lever recommended; others parked with reason.

**Gate G1**: human confirms lever and metric, asks for rework (back to 1 or 2), or drops the ticket.

## Anti-patterns
- Picking the lever before drawing the tree.
- Levers that are outputs (revenue) instead of inputs (checkout completion).
- Guardrails added only after the test shows harm.
