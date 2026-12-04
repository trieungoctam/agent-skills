# Documentation

product-factory is three agent skills that chain from a product question to a merged, measured change.
Each one also works on its own.

```mermaid
flowchart LR
    PF["<b>product-factory</b><br/>why · what · test · decide"]
    F["<b>factory</b><br/>issue → draft PR"]
    H["<b>handoff</b><br/>any other agent"]
    PF -- "build issue" --> F
    F -- "writer and reviewer" --> H
    PF -- "critic" --> H
```

## Start here

| Page | Read it when you want to |
|---|---|
| [Getting started](getting-started.md) | install the pack and run a first task in five minutes |
| [Supported harnesses](harnesses.md) | know which agent CLIs work, how that was checked, and how to fix a failing one |

## Guides

| Page | What it covers |
|---|---|
| [Product factory](product-factory.md) | the 8 stations, the 5 human gates, the ticket folder and the learning loop |
| [Experiment statistics](statistics.md) | `expstats.py`: sample size, MDE, SRM, monitoring, readout, segments, opportunity scores |
| [Software factory](factory.md) | issue states, foreman and worker, the four scripts, what makes a repo factory-ready |
| [Handoff and agent-run](handoff.md) | modes, agent selection, cross-model review, sandbox rules, configuration, exit codes |

## Quality

| Page | What it covers |
|---|---|
| [Routing evals](evals.md) | how we measure that each skill loads when it should and only then, and the latest results |
| [Contributing](../CONTRIBUTING.md) | ground rules, checks to run, how to add a skill or an agent |
| [Security](../SECURITY.md) | what counts as a security bug and how to report it privately |
