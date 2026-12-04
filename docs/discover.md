# Discover

> Find the right problem before anyone pays to build. `discover` runs the first five stations of a growth bet
> and ends with one build issue. **You decide at gates G1 and G2.**

Skill: [`skills/discover`](../skills/discover/SKILL.md) · Script: [`discovery.py`](statistics.md#discoverypy) ·
Next: [`build`](build.md), then [`experiment`](experiment.md)

## Stations

```mermaid
flowchart LR
    S1["1 · Objective"] --> S2["2 · Lever"] --> G1{{"G1<br/>lever?"}}
    G1 -- go --> S3["3 · Segments"] --> S4["4 · Outcomes"] --> G2{{"G2<br/>problem?"}}
    G2 -- go --> S5["5 · Solution"] --> OUT[["build issue → build"]]
    G1 -. rework .-> S1
    G2 -. back .-> S3
    classDef gate fill:#fef3c7,stroke:#f59e0b,color:#78350f;
    class G1,G2 gate;
```

| # | Station | What the agent produces | File |
|---|---|---|---|
| 1 | **Growth objective** | the business goal, the metric it shows up in, PRD draft 1 | `01-objective.md` |
| 2 | **Growth lever** | metric tree, scorecard, the one input metric to move | `02-lever.md` |
| 3 | **Segmentation** | segments, abnormal signals, a cause hypothesis (not a conclusion) | `03-segments.md` |
| 4 | **Outcomes** | jobs to be done, job map, desired outcomes, opportunity scores | `04-outcomes.md` |
| 5 | **Solution** | PRD draft 2, prototype, usability result, the build issue | `05-solution.md` |

Each station has a reference in [`references/`](../skills/discover/references) with the inputs it needs,
the template to fill and an exit checklist.

## Gates

| Gate | After | Question | Options |
|---|---|---|---|
| **G1** Lever | station 2 | Is this the lever and the metric to move? | go · rework 1–2 · drop |
| **G2** Problem | station 4 | Is this the underserved outcome worth solving? | go · back to 3 · drop |

The agent writes a recommendation with evidence and stops:

```markdown
### Gate G1 · 2026-12-04
Recommendation: go — checkout completion is the input metric with the largest gap and a clear owner
Evidence: 02-lever.md §Metric tree, §Scorecard
Risks if wrong: the drop is seasonal; check the same weeks last year
Human decision: go  (by: Lan, date: 2026-12-04, reason: agreed in weekly review)
```

> [!IMPORTANT]
> A skipped gate is a defect. If someone says "just do it", the agent records
> `Human decision: skip gate` with their name instead of deciding for them.

## How a station runs

1. **Read** `ticket.md`, every earlier station file, and only the reference for this station.
2. **Collect inputs; never invent them.** Missing data means the agent asks, or writes the exact query or
   export needed, and stops. Assumptions are allowed only when labelled `ASSUMPTION`.
3. **Compute with the script.** Segment scans and opportunity scores come from `discovery.py`; the command and
   its output go into the station file.
4. **Cite** a source for every claim, **check** the exit list, **stop** at the gate.

## The ticket folder

```text
product/
└── GROW-42-checkout-total-cost/
    ├── ticket.md          station, gate log, links: the only status record
    ├── 01-objective.md
    ├── 02-lever.md
    ├── 03-segments.md
    ├── 04-outcomes.md
    └── 05-solution.md     ends with the build issue
```

`ticket.md` is how the three skills hand over without talking to each other: `discover` sets it to
"station 6, owner: skill experiment" after station 5, `build` links the PR, and `experiment` continues from
there. With an issue tracker, the station is mirrored as a label `station/N`; the folder stays the source.

## Traps it guards against

| Trap | Guard |
|---|---|
| Treating a dashboard dip as a lever | Station 2 runs before any idea: a lever is an input metric you can move. |
| Reading correlation as cause | Station 3 ends with a hypothesis, not a conclusion. |
| Guessing what users need | Opportunity scores need real survey data; otherwise the table is labelled `ASSUMPTION`. |
| Two bets in one ticket | A second idea becomes its own ticket. |
