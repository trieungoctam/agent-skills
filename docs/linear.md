# Linear

> Run the whole production line from Linear. Each growth bet is a **project**, every station is a
> **document** anyone can read and comment on, every gate and monitoring look is a **project update**, and
> build work is **issues** that move by themselves as pull requests open and merge.

Skill: [`skills/linear`](../skills/linear/SKILL.md) · Setup: [`references/setup.md`](../skills/linear/references/setup.md) ·
Mapping: [`references/mapping.md`](../skills/linear/references/mapping.md)

## What you see in Linear

```mermaid
flowchart TB
    I["Initiative<br/><sub>growth objective (optional)</sub>"] --> P
    subgraph P["Project · GROW-42 Checkout total cost"]
        direction LR
        T["Ticket<br/><sub>station · gate log · links</sub>"]
        D["Documents<br/><sub>01 Objective … 08 Readout · Learning</sub>"]
        U["Project updates<br/><sub>gates and D1/D3/D7/D14 looks, with health</sub>"]
        X["Issues<br/><sub>build work, one per PR</sub>"]
    end
    X -- "PR opened / merged" --> G[["GitHub integration<br/>moves the status"]]
```

| You want to | In Linear |
|---|---|
| See where a bet stands | open the project: the **Ticket** document has the station and the gate log; the latest update has the health |
| Read the evidence | the station documents, written by agents with every number from a script you can re-run |
| Decide a gate | reply to the gate update, or write your decision row in **Ticket** |
| Approve a build plan | move the issue to **Ready** |
| Ask for rework | move the issue back to **Todo** with a comment "Rework: …" |
| Follow the experiment | each monitor look is an update: on track, at risk or off track |

Engineers can keep a copy of every document in the repo; Linear stays the place people read and decide.

## How agents reach Linear

| Harness | Way | Set up |
|---|---|---|
| Claude, Claude Code, Codex, Cursor | Linear MCP server | one command or a settings toggle; see [setup](../skills/linear/references/setup.md#a-linear-mcp-claude-code-codex-cursor-claude-desktop) |
| Any other harness, scheduled jobs, CI | `linear.py` with an API key | create a key with Read (and Write) for the agents' teams |

The script is standard-library Python. It has **no delete command**, never prints the key, resolves every
status, label and project by exact name (or stops and lists the options), and edits only its own workpad
comment.

```bash
L="python3 skills/linear/scripts/linear.py"
$L whoami
$L issue list --team ENG --state Ready
$L doc upsert --project "GROW-42 Checkout total cost" --title "03 Segments" --body-file 03-segments.md
$L update post --project "GROW-42 Checkout total cost" --health at-risk --body-file 07-monitor-d7.md
$L pick --team ENG --state Ready --repo acme/app
```

<details>
<summary>All commands</summary>

| Command | Does |
|---|---|
| `whoami` | the key's user and workspace |
| `teams` · `states --team` · `labels [--team]` | look up keys, statuses (in workflow order) and labels |
| `issue get KEY` · `issue list --team … [--state] [--label] [--project]` | read issues |
| `issue create --team … --title … [--project] [--label …] [--state] [--parent] [--priority]` | create an issue |
| `issue update KEY [--state] [--add-label …] [--remove-label …] [--title] [--body-file]` | change an issue |
| `comment add KEY` · `comment upsert KEY --marker TEXT` | comment; upsert edits only your own marked comment |
| `link KEY --url … --title …` | attach a PR, readout or dashboard link |
| `project get NAME` · `project create --team … --name …` | read or create a project |
| `doc get` · `doc upsert --project … --title …` | read or write a project document by title |
| `update post --project … --health on-track\|at-risk\|off-track` | post a project update |
| `pick --team … [--state Ready] [--repo owner/repo]` | the next issue: highest priority, then oldest |

Exit codes: 0 ok, 1 API error, 2 usage, 3 not found or ambiguous, 4 no or bad key, 5 rate limited.

</details>

## Statuses that move by themselves

Connect Linear's GitHub integration and turn on its workflow automations. The software factory names branches
`<agent>/<key>-<slug>` and writes `Fixes <KEY>` in every PR, so Linear moves the issue on its own:

| Pull request | Issue moves to |
|---|---|
| draft or opened | In Progress |
| review requested | In Review |
| merged | Done |

Agents only move what GitHub cannot see: Todo → Ready after a small plan is approved, Ready → In Progress at
dispatch.

## Linear's own agent

Linear Agent can also write code in the cloud. The two work together: delegate routine issues to Linear Agent,
and use this pack where you want a different model to review, human gates, statistics, or agents running on
your own machine. A native "delegate to this pack" agent inside Linear would need an OAuth app and an
always-on webhook server, which this free, serverless pack does not ship.
