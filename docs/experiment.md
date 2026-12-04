# Experiment

> Prove or disprove a growth bet with real statistics. `experiment` runs stations 6–8: plan the test,
> watch it safely, decide. It also answers any one-off A/B test question. **You decide at gates G3, G4 and G5.**

Skill: [`skills/experiment`](../skills/experiment/SKILL.md) · Script: [`expstats.py`](statistics.md#expstatspy) ·
Gate rules: [`references/gates.md`](../skills/experiment/references/gates.md) · Before: [`discover`](discover.md), [`build`](build.md)

## Stations

```mermaid
flowchart LR
    S6["6 · Setup"] --> G3{{"G3<br/>launch?"}}
    G3 -- launch --> S7["7 · Monitor"] --> G4{{"G4<br/>each look"}}
    G4 -- continue --> S7
    G4 -- horizon reached --> S8["8 · Decision"] --> G5{{"G5<br/>decide"}}
    G5 --> L["learning.md"] -. next ticket .-> D[["discover"]]
    G3 -. fix plan .-> S6
    G4 -. pause, rerun .-> S6
    classDef gate fill:#fef3c7,stroke:#f59e0b,color:#78350f;
    class G3,G4,G5 gate;
```

| # | Station | What the agent produces | File |
|---|---|---|---|
| 6 | **Setup** | pre-registered plan: one primary metric, guardrails, sample size, run length; PRD draft 3 | `06-experiment.md` |
| 7 | **Monitor** | a safety report per look: D1, D3, D7, D14 | `07-monitor-dN.md` |
| 8 | **Decision** | readout and recommendation, then the lesson | `08-readout.md`, `learning.md` |

Launch waits for the [`build`](build.md) PR to be merged behind a feature flag with tracking verified.

## Gates

A gate is a hard stop. The agent writes a recommendation with evidence and waits for a person.

| Gate | After | Question | Options |
|---|---|---|---|
| **G3** Launch | station 6 | Is the plan good enough to launch? | launch · back to 6 |
| **G4** Monitor | every look | Which case is this? | 1 continue · 2 fix and continue · 3 pause, rerun · 4 kill |
| **G5** Decision | station 8 | Accept, reject or find the root cause? | 1.1 · 1.2 · 2.1 · 2.2 · 3 |

G3, G4 and G5 come from the Kaizen growth loop. G1 and G2 belong to [`discover`](discover.md).

<details>
<summary>What the G5 cases mean</summary>

| Case | When | Next |
|---|---|---|
| **1 Accept** · 1.1 | one clear winner | lock the variant; staged rollout 10% → 50% → 100% with guardrails watched |
| **1 Accept** · 1.2 | more than two variants, winners not clearly different | follow-up test of the winners only, then roll out; never pick a winner from noise |
| **2 Reject** · 2.1 | no significant win, worth another try | a **new** pre-registered run with a new sample size; never extend the old one |
| **2 Reject** · 2.2 | no significant win, or a win that harms a guardrail | keep control; keep the variant only inside a pre-set non-inferiority margin |
| **3 Root cause** | result contradicts the hypothesis, or a guardrail moved unexpectedly | re-analyse; if it persists, new ticket with a root-cause hypothesis |

</details>

Every gate entry is recorded in `ticket.md`:

```markdown
### Gate G3 · 2026-12-04
Recommendation: launch — power 80% for a 5% lift in 56 days; guardrails set
Evidence: 06-experiment.md §Power, §Guardrails
Risks if wrong: refund rate rises before D7 look
Human decision: launch  (by: Lan, date: 2026-12-04, reason: plan approved in review)
```

> [!IMPORTANT]
> A skipped gate is a defect. If someone says "just do it", the agent records
> `Human decision: skip gate` with their name instead of deciding for them.

## How a station runs

1. **Read** `ticket.md`, every earlier station file, and only the reference for this station. A one-off
   question with no ticket ("size this test") is answered directly with the script.
2. **Collect inputs; never invent them.** Missing data means the agent asks, or writes the exact query or
   export needed, and stops. Assumptions are allowed only when labelled `ASSUMPTION` with how to check them.
3. **Compute with the script.** Every number comes from `expstats.py`; the command and its output are pasted
   into the station file.
4. **Cite** a source for every claim: query, dashboard, file or interview id.
5. **Check** the station's exit list. Unmet items stay listed as open.
6. **Stop at the gate** with a recommendation.

## Roles

| Role | Who | Does |
|---|---|---|
| Foreman | the agent you talk to | runs stations, uses the script, writes files, recommends at gates |
| Critic | a fresh agent, read-only | before G3 and G5, reviews only the station files and the statistics rules; never sees the foreman's reasoning |
| Human | you | owns every gate, data access, launch, rollout and kill switches |

The critic can be another model through [handoff](handoff.md):
`agent-run auto read <ticket-dir> --writer <you>`.

## The learning loop

After G5 the agent writes `learning.md`: what we believed, what happened, what changes. Wins and flat
results (cases 1 and 2) feed station 1 or 2 of the next ticket in [`discover`](discover.md); an unexplained result (case 3) starts a new
ticket at station 1 with a root-cause hypothesis. A lesson about the process itself becomes a proposed edit
to the skill, shown to you, never applied silently.

## Traps the skill guards against

| Trap | Guard |
|---|---|
| Sizing on all traffic | Size on **triggered** users who reach the change, triggered the same way in every arm. |
| Wishful MDE | Above 5% relative lift the script warns: such effects are rare. |
| Peeking | The primary metric stays hidden in monitoring reports until the planned horizon. |
| Broken randomisation | Sample ratio mismatch makes a result invalid; the script checks it first. |
| Too-good-to-be-true wins | Lifts over 5% are flagged for verification (Twyman's law). |
| "No significant difference" | Reported as "no effect larger than X was detectable". |
