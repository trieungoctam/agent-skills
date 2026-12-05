# Build

> Turn one tracker issue into a verified, reviewed draft pull request. One issue, one worktree, one branch,
> one PR, one writing agent. **A different model reviews, and a person merges.** Agents never merge.

Skill: [`skills/build`](../skills/build/SKILL.md) · Before: [`discover`](discover.md) · After: [`experiment`](experiment.md) ·
Uses: [`handoff`](handoff.md) for agents, [`linear`](linear.md) for the tracker

## The flow

```mermaid
sequenceDiagram
    autonumber
    actor P as Person
    participant F as Foreman (your agent)
    participant W as Worker (any agent CLI)
    participant R as Reviewer (different model)
    P->>F: issue in Todo with Acceptance + Validation
    F->>F: plan in one "Agent Workpad" comment
    alt size M or L
        F-->>P: please approve the plan
        P->>F: moves the issue to Ready
    end
    F->>W: factory-start → worktree + branch, prompt via agent-run
    W-->>F: report (changes left uncommitted)
    F->>F: re-run every Validation command, read the diff
    F->>F: factory-ship → commit, push, draft PR "Fixes KEY"
    F->>R: agent-run auto read --writer <writer>
    R-->>F: PASS or BLOCK (max 2 rounds)
    F-->>P: PR ready, proof of work, 3-line summary
    P->>P: review and merge (one PR at a time)
    F->>F: factory-sync, factory-done
```

## Issue states

| State | Meaning | Moved by |
|---|---|---|
| Backlog | not enough information | person |
| Todo | has Acceptance and Validation; waiting for a plan | person |
| Ready | plan approved (S: foreman approves; M/L: a person approves) | foreman (S) / person (M/L) |
| In Progress | worker busy in its own worktree | foreman |
| Review | draft PR open; cross-review and Validation rerun | foreman |
| In Review | evidence complete; waiting for a person to review and merge | foreman or GitHub integration |
| Done | PR merged | person or GitHub integration |

Map these to your tracker once and write the mapping in the repo's `AGENTS.md`. **Rework**: a person moves
the issue back to Todo with a comment "Rework: …"; the foreman plans again on a fresh branch.

## Scripts

All deterministic steps are scripts, so the model never improvises git. They need `git`, `gh`, `jq`.

| Script | Does |
|---|---|
| `factory-start <repo> <KEY> <agent> <slug>` | fetch, create worktree `<repo>.wt/<key>` on branch `<agent>/<key>-<slug>` from the default branch, run worktree setup |
| `factory-ship <wt> "<title>" <body.md>` | commit everything, refuse `.env` files and tool output, push, open or update a **draft** PR |
| `factory-sync <repo>` | default-branch health, update agent PRs that are behind, summarise checks; exit 1 when red |
| `factory-done <wt>` | after merge or close: remove the worktree and local branch; refuses while the PR is open or changes remain |
| `factory-pickup <repo> --team KEY` | for a schedule: pick the next Ready Linear issue; dry run unless `FACTORY_FOREMAN` is set |
| `factory-tick <repo> [pickup options]` | hourly job: `factory-sync` always, pickup only when `pickup.enabled` exists |
| `factory-chore <repo> <chore>` | chore lane: one machine-verified change per run, cross-model review, PR |
| `factory-stats <repo> [days]` | PRs per agent, hours to merge, rework, queue sizes |
| `agent-run …` | run any installed agent CLI (from [`handoff`](handoff.md)) |

## Who writes, who reviews

- **Writer**: the agent the issue names (label `agent/<name>` or a comment), else the first healthy agent that
  can run in `work` mode. By default only agents that run shell commands inside a sandbox or guard (Codex,
  Claude Code) can write; others need `AGENT_RUN_ALLOW_UNSANDBOXED=<agent>`, set by a person for that machine.
- **Reviewer**: always a different model family, read-only:
  `agent-run auto read <wt> --effort high --writer <writer>`. It gets the issue and the diff, never the
  writer's self-assessment.

## Limits

| Limit | Value |
|---|---|
| Issues in In Progress + Review at once | 3 |
| In Review waiting for people | 5, then dispatching stops |
| Cross-review rounds | 2, then a person decides |
| CI fix rounds | 2, then a person decides |

## With Linear

With skill [`linear`](linear.md) installed and connected, the foreman reads the issue, keeps the workpad as
one upserted comment, sets `agent/<writer>`, moves Todo → Ready (size S) and Ready → In Progress, and links the
PR. Everything a PR changes (In Review, Done) is left to **Linear's GitHub integration**: branch names carry
the issue key and PR bodies say `Fixes <KEY>`.

### Chore lane

A chore is a small bash contract that a schedule can run again and again, one safe step at a time:

```bash
CHORE_SLUG=no-explicit-any
chore_target()  { …; }   # "<target> <count>" for the next piece of work, nothing when done
chore_prompt()  { …; }   # the worker prompt
chore_verify()  { …; }   # deterministic check; non-zero = do not ship; must fail before any change
chore_title()   { …; }   # Conventional Commit title
```

`factory-chore <repo> <name>` creates a worktree, lets the writer (`FACTORY_CHORE_WRITER`, default codex) do
one step, runs `chore_verify`, asks a reviewer from a different model family, ships a draft PR, and marks it
ready only when the review passes and CI is green. Before the writer starts, `chore_verify` runs on the untouched
target: if it already passes, the check measures nothing, so the run stops and names the chore to fix. The
review goes into the PR body in `FACTORY_REVIEW_LANGUAGE` (default English). With `FACTORY_LINEAR_TEAM` set it also files a Linear issue.
The example [`no-explicit-any`](../skills/build/chores/no-explicit-any.sh) removes explicit `any` from one
package per run and locks the rule for that package, so the count only goes down.

### Gates shared by every scheduled run

| Gate | Default | Switch |
|---|---|---|
| kill switch | off | `<lane>.disabled` in `~/.local/state/product-factory/` |
| agent PRs waiting for a person | 5 | `FACTORY_MAX_REVIEW` |
| agent PRs in flight (drafts) | 3 | `FACTORY_MAX_INFLIGHT` |
| Codex usage window | 90% | `FACTORY_MAX_QUOTA` |
| agent out of usage | skip, retry next tick | – |

`factory-stats` shows whether the lanes help: merged PRs per agent, hours to merge, and rework.

### Scheduled pickup

`factory-pickup` lets a schedule (cron, launchd, CI) start work without any server:

```bash
# every hour; prints the issue it would take
skills/build/scripts/factory-pickup ~/code/app --team ENG
# to actually start a foreman, opt in explicitly:
FACTORY_FOREMAN='claude -p "Use skill build as foreman on {key}; stop at every human gate."' \
  skills/build/scripts/factory-pickup ~/code/app --team ENG
```

It skips when `pickup.disabled` exists in `~/.local/state/product-factory/`, when the default branch is red,
when the team already has `--max-wip` issues in progress or review, or when no Ready issue has
`Repo: <owner/repo>` for this repo. Gates stay human: M/L issues only get a plan.

## A repo is factory-ready when

1. `AGENTS.md` (or `CLAUDE.md`) is short, maps tracker states and names the commands.
2. One command checks everything in under about five minutes.
3. Agents cannot push to the default branch (GitHub ruleset, or a git hook where rulesets are unavailable).
4. CI runs on pull requests; `.env.example` exists and agents never need production secrets.
5. A worktree runs on its own: `scripts/setup-worktree`, a `setup:worktree` package script, or
   `FACTORY_SETUP="<cmd>"` installs dependencies and git hooks.
