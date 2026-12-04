# Mapping the pack onto Linear

Designed so a product manager, designer or founder can follow and steer a bet entirely inside Linear, while
agents keep every number reproducible.

## Objects

| Pack | Linear | Name or content |
|---|---|---|
| Growth objective | Initiative (optional) | the business goal; several bets can roll up to it |
| Ticket (one growth bet) | Project | `<KEY> <bet in a few words>`, e.g. `GROW-42 Checkout total cost`; lead = the human owner |
| `ticket.md` | Project document **Ticket** | current station, owner skill, gate log table, links |
| Station 1–5 files | Project documents **01 Objective**, **02 Lever**, **03 Segments**, **04 Outcomes**, **05 Solution** | written by skill `discover` |
| Station 6–8 files | **06 Experiment plan**, **07 Monitor D1** / **D3** / **D7** / **D14**, **08 Readout**, **Learning** | written by skill `experiment` |
| Gate recommendation | Project update | health + recommendation + evidence links; the person replies or edits the gate log |
| Build issue | Issue in the project | from `templates/build-issue.md` of skill `discover`; must contain `Repo: owner/repo` |
| Writer agent | Issue label `agent/<name>` | best as a single-select label group `agent` with one label per agent (`codex`, `claude`, …); scripts accept `agent/codex` for a grouped label. Branch prefix is the same name |
| Worker plan and evidence | One comment `## Agent Workpad` on the issue | upserted, never duplicated |
| PR, dashboard, readout | Issue link (attachment) | `link <KEY> --url … --title …` |
| Customer evidence | Customer requests on the project or issues | read in stations 3–4 as data |

Document titles are fixed so agents can find them again with `doc get` and `doc upsert`.

## Health for project updates

| Moment | Health |
|---|---|
| Gate recommends go / launch, or monitor case 1 | on track |
| Gate recommends rework, or monitor case 2 (fix and continue) | at risk |
| Gate recommends drop, monitor case 3 (pause, rerun) or case 4 (kill) | off track |
| G5 decision 1.1 / 1.2 | on track · 2.1 / 2.2 at risk · 3 off track |

## Issue statuses (software factory)

Map your team's statuses once and write the mapping in the repo's `AGENTS.md`. A setup that works well:

| Status (type) | Meaning | Who moves it |
|---|---|---|
| Backlog (backlog) | not enough information | person |
| Todo (unstarted) | has Acceptance and Validation; waiting for a plan | person |
| Ready (unstarted or started) | plan approved | agent for size S, person for M/L |
| In Progress (started) | worker busy in its own worktree | agent at dispatch, or GitHub on draft PR |
| In Review (started) | evidence complete; waiting for a person to review and merge | GitHub on review request, or agent |
| Done (completed) | PR merged | GitHub on merge |

Teams with fewer statuses can skip Ready (plan approval then lives in the workpad) and use the default
In Review. Teams with an extra review stage (for example `Review / Test`) list it in `FACTORY_WIP_STATES`
so the scheduled pickup counts it: `FACTORY_WIP_STATES="In Progress,Review / Test"`.

## What the person does in Linear

- Reads the project documents; comments where something is wrong.
- Decides each gate: replies to the update or writes the decision row in **Ticket**.
- Moves an issue to **Ready** when its plan is approved (M/L), or back to **Todo** with "Rework: …".
- Merges the PR (in GitHub or Linear Diffs). Agents never merge.
