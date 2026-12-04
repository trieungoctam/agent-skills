# Documentation

product-factory is a production line for growth bets: five agent skills that take a product question to a
merged, measured change. Agents do the work at every step; **people decide at every gate**.

```mermaid
flowchart LR
    D["<b>discover</b><br/>what is worth building?<br/><sub>stations 1–5 · G1 G2</sub>"]
    B["<b>build</b><br/>issue → reviewed PR<br/><sub>plan · merge by a person</sub>"]
    E["<b>experiment</b><br/>did it work?<br/><sub>stations 6–8 · G3 G4 G5</sub>"]
    H(["<b>handoff</b><br/>ask another agent"])
    L(["<b>linear</b><br/>status, docs, decisions"])
    D -- "build issue" --> B
    B -- "merged behind a flag" --> E
    E -- "learning.md" --> D
    D -. critic .-> H
    B -. writer, reviewer .-> H
    E -. critic .-> H
    L -.- D & B & E
```

| Skill | Question it answers | You get | You decide |
|---|---|---|---|
| [**discover**](discover.md) | What is worth building? | objective, lever, segments, user needs, a solution and one build issue | G1 the lever · G2 the problem |
| [**build**](build.md) | How do we ship it safely? | a draft PR, verified and reviewed by a different model | the plan (M/L issues) · the merge |
| [**experiment**](experiment.md) | Did it work? | a pre-registered test, safety reports, a readout and the lesson | G3 launch · G4 each look · G5 the decision |
| [**handoff**](handoff.md) | Who else should look? | an answer, review or edit from another installed agent | what to do with it |
| [**linear**](linear.md) | Where does everyone follow along? | bets as Linear projects, stations as documents, gates as updates | everything, from Linear |

Each skill works on its own. The three stages hand over through one `Ticket` document, in Linear or in the
repo's ticket folder, so no skill needs another to be installed.

## Start here

| Page | Read it when you want to |
|---|---|
| [Getting started](getting-started.md) | install the pack and run a first task in five minutes |
| [Supported harnesses](harnesses.md) | know which agent CLIs work and how that was checked |

## Guides

| Page | What it covers |
|---|---|
| [Discover](discover.md) | stations 1–5, gates G1 and G2, the ticket folder |
| [Build](build.md) | issue states, foreman and worker, the four scripts, a factory-ready repo |
| [Experiment](experiment.md) | stations 6–8, gates G3–G5, decision cases, the learning loop |
| [Handoff and agent-run](handoff.md) | modes, agent choice, cross-model review, sandbox rules, configuration |
| [Linear](linear.md) | what people see in Linear, how agents reach it, statuses that move by themselves |
| [Statistics reference](statistics.md) | `expstats.py` and `discovery.py`, with real output |

## Quality

| Page | What it covers |
|---|---|
| [Routing evals](evals.md) | how we check that each skill loads when it should and only then |
| [Contributing](../CONTRIBUTING.md) | ground rules, checks to run, adding a skill or an agent |
| [Security](../SECURITY.md) | what counts as a security bug and how to report it privately |
