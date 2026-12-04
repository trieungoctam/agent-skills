# agent-skills

Small, independent, measured agent skills for Claude Code and Codex.

## Product builder factory

Three skills that chain from a product question to a merged change. Each one also works on its own.

```
product-factory  →  factory  →  handoff
 (why / what /       (build:      (any other agent:
  test / decide)      issue → PR)  review, opinion)
```

| Skill | What it does | Needs |
|---|---|---|
| [`product-factory`](skills/product-factory/SKILL.md) | Runs a growth bet through 8 stations: objective, lever, segments, outcomes (JTBD), solution, experiment setup, monitoring, decision. Agents prepare evidence; the human decides at gates G1–G5. Statistics come from a tested stdlib script. | `python3` (3.9+) |
| [`factory`](skills/factory/SKILL.md) | Software factory for tracker issues: plan, worker in its own git worktree, verify, draft PR, cross-model review, hand to the human. Agents never merge. | `git`, `gh`, `jq`, `python3`; any agent CLI |
| [`handoff`](skills/handoff/SKILL.md) | Hands one question, review or edit to any installed coding agent (Factory Droid, Claude Code, Codex, pi, oh-my-pi, Gemini, Cursor, OpenCode, Antigravity, Kimi, Amp, or one you add) and brings the answer back. `agent-run` picks a healthy agent and falls back when one fails. | `python3`, at least one agent CLI |

## Install

Link the skill folders where your agent looks for skills:

```bash
git clone https://github.com/trieungoctam/agent-skills.git
for s in agent-skills/skills/*/; do
  ln -s "$PWD/$s" ~/.claude/skills/   # Claude Code
  ln -s "$PWD/$s" ~/.agents/skills/   # Codex
done
```

## Checks

```bash
python3 -m unittest discover -s skills/product-factory/scripts/tests   # statistics
python3 -m unittest discover -s skills/handoff/scripts/tests           # agent-run, fake agents
python3 -m unittest discover -s skills/factory/scripts/tests           # ship/done, fake gh
bash -n skills/factory/scripts/factory-*
skills/handoff/scripts/agent-run --list      # installed agents, modes, health
skills/handoff/scripts/agent-run --doctor    # live check with a tiny prompt (uses a little quota)
```

CI runs all of these on Python 3.9 and 3.12, plus shellcheck. Each skill has `evals/triggers.jsonl`:
prompts that should and should not trigger it.

## Safety defaults

- `agent-run` never uses an agent for `read` unless it has a real read-only mode.
- Agents that run shell commands with your full user rights (see `agent-run --list`) are refused for
  `edit`/`work` until you opt in with `AGENT_RUN_ALLOW_UNSANDBOXED=<agent>`. Do that only on a machine or
  container without production credentials.
- Reviews pick a different model family from the writer (`--writer`).
- Agents never merge; `factory-ship` opens draft PRs and refuses `.env` files and the default branch.

## License

MIT
