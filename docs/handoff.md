# Handoff and agent-run

> Ask another coding agent on your machine: a question, a review, a second opinion from a **different model**,
> or a piece of editing on a branch. The agent you talk to keeps the context and decides what to do with the
> answer.

Skill: [`skills/handoff`](../skills/handoff/SKILL.md) · Script: `skills/handoff/scripts/agent-run`

## In a conversation

```text
@codex review this diff
@gemini what do you think of this schema?
Get a second opinion from another model on this migration plan.
Ask both of you: is this regex safe?
Let another agent rewrite the parser module on this branch.
```

## agent-run

```bash
printf '%s' "$PROMPT" | agent-run <agent|auto> <read|edit|work> <dir> [options]
agent-run --list                 # installed agents, modes, model family, sandbox, health
agent-run --pick <mode>          # the agent auto would choose
agent-run --doctor [agent ...]   # try each agent with a tiny prompt; record health
```

It prints the agent's final answer, then `AGENT:`, `FAMILY:`, `LOG:` (and `THREAD:`, `QUOTA:` for Codex).

### Modes

| Mode | For | Guarantee |
|---|---|---|
| `read` | questions, reviews, second opinions | only agents with a real read-only mode or tool allowlist are used |
| `edit` | edit files on a non-default branch; you review and commit | refuses `main`, `master` and the repo's default branch |
| `work` | edit and run commands (tests, installs): a factory worker | needs a linked git worktree |

### Which agent

`auto` takes the first installed, healthy, allowed agent in this order (override with `AGENT_RUN_ORDER`):

**droid → claude → codex → pi → omp → gemini → cursor-agent → opencode → agy → kimi → amp**

| Option | Effect |
|---|---|
| `--writer AGENT[:MODEL]` | pick a reviewer: skip the writer **and every agent on the same model family**; `FAMILY:` says who answered |
| `--not a,b` | never use these agents |
| `--effort low\|medium\|high\|xhigh` | reasoning effort where the CLI supports it (default medium) |
| `--model M` | model for this run (also used to work out the family) |
| `--thread ID` | continue a Codex thread |
| `--allow-unsandboxed` | allow modes that run shell commands without a sandbox (see below) |

A failed run falls back to the next agent only when it left the directory and `HEAD` unchanged. An agent that
fails without answering is marked unhealthy for `AGENT_RUN_HEALTH_TTL` seconds (default 6 hours).

### Safety rules

- Agents whose `edit` or `work` mode runs shell commands with your full user rights (marked in `--list`) are
  **refused** unless you pass `--allow-unsandboxed` or set `AGENT_RUN_ALLOW_UNSANDBOXED=<agent>` (or `1` for
  all). Do that only in a disposable worktree on a machine without production credentials.
- The agent runs in its own process group; the whole group is stopped at exit or timeout, so no background
  process outlives the run.
- Prompts go through stdin or a file; argument prompts are capped at 100 KB.

### Supported agents

| Agent | read | edit | work | Model family | Shell without sandbox in |
|---|---|---|---|---|---|
| Factory Droid | ✓ | ✓ | ✓ | anthropic (default model) | work |
| Claude Code | ✓ | ✓ | ✓ | anthropic | – |
| Codex | ✓ | ✓ | ✓ | openai | – |
| pi | ✓ | ✓ | ✓ | depends on model | work |
| oh-my-pi (omp) | ✓ | ✓ | ✓ | depends on model | work |
| Gemini CLI | ✓ | ✓ | ✓ | google | work |
| Cursor CLI | ✓ | ✓ | ✓ | depends on model | edit, work |
| OpenCode | ✓ | ✓ | ✓ | depends on model | edit, work |
| Antigravity (agy) | ✓ | ✓ | ✓ | depends on model | work |
| Kimi | – | ✓ | ✓ | moonshot | edit, work |
| Amp | – | ✓ | ✓ | depends on model | edit, work |

Flags were taken from each CLI's own `--help`; run `agent-run --doctor` after a CLI updates.

### Add or change an agent

Write `~/.config/agent-run/agents.json`. Built-in agents can be overridden field by field; new agents are
treated as unsandboxed in every mode unless you say otherwise.

```json
{
  "myagent": {"bin": "myagent", "prompt": "arg", "family": "openai", "unsandboxed": ["work"],
              "modes": {"read": ["--plan"], "work": ["--yolo"]}, "base": ["myagent"], "tail": ["{prompt}"]},
  "droid": {"family": "openai"}
}
```

Placeholders: `{prompt}` `{prompt_file}` `{dir}` `{last}` `{model}` `{effort}`; `"prompt"` is `stdin`, `arg` or `file`.

### Environment

| Variable | Default | Meaning |
|---|---|---|
| `AGENT_RUN_ORDER` | the order above | priority for `auto` |
| `AGENT_RUN_ALLOW_UNSANDBOXED` | unset | `1`, or a comma list of agents allowed to run shell unsandboxed |
| `AGENT_RUN_TIMEOUT` | `1800` | seconds before the run is stopped |
| `AGENT_RUN_HEALTH_TTL` | `21600` | seconds an unhealthy agent is skipped |
| `AGENT_RUN_LOG_DAYS` | `14` | days run logs are kept |
| `AGENT_RUN_LOGS`, `AGENT_RUN_HEALTH` | under `$XDG_STATE_HOME/agent-run` | where logs and health live |

### Exit codes

`0` ok (or the agent's own code) · `2` usage or safety refusal · `3` no agent available · `4` not installed or
not logged in · `124` timeout.
