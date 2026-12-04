# product-factory

**A product builder factory for coding agents.** Frame a growth bet, test it with real statistics, build
it with whichever coding agent you have installed, and review it with a different model. Agents do the
work; you decide at every gate.

[![ci](https://github.com/trieungoctam/agent-skills/actions/workflows/ci.yml/badge.svg)](https://github.com/trieungoctam/agent-skills/actions/workflows/ci.yml)
[![license: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

```
product-factory  →  factory  →  handoff
 (why / what /       (build:      (any other agent:
  test / decide)      issue → PR)  review, opinion)
```

| Skill | What it does | Needs |
|---|---|---|
| [`product-factory`](skills/product-factory/SKILL.md) | Runs a growth bet through 8 stations: objective, lever, segments, outcomes (JTBD), solution, experiment setup, monitoring, decision. Agents prepare evidence; the human decides at gates G1–G5. Statistics come from a tested stdlib script. | `python3` (3.9+) |
| [`factory`](skills/factory/SKILL.md) | Software factory for tracker issues: plan, worker in its own git worktree, verify, draft PR, cross-model review, hand to the human. Agents never merge. | `git`, `gh`, `jq`, `python3`; any agent CLI |
| [`handoff`](skills/handoff/SKILL.md) | Hands one question, review or edit to any installed coding agent (Factory Droid, Claude Code, Codex, pi, oh-my-pi, Gemini, Cursor, OpenCode, Antigravity, Kimi, Amp, or one you add) and brings the answer back. Picks a healthy agent and falls back when one fails. | `python3`, at least one agent CLI |

Each skill also works on its own. Everything is free: standard-library Python and shell, your own agent
logins, no API keys and no services.

## Install

**Claude Code** (plugin):

```
/plugin install product-factory --marketplace trieungoctam/agent-skills
```

**Codex, or any agent that reads skill folders**:

```bash
git clone https://github.com/trieungoctam/agent-skills.git
for s in agent-skills/skills/*/; do
  ln -s "$PWD/$s" ~/.agents/skills/   # Codex
  # ln -s "$PWD/$s" ~/.claude/skills/ # Claude Code without the plugin
done
```

## Try it

```text
> Size an A/B test: baseline 4% conversion, detect a 5% relative lift, 6k eligible users a day.
> Assignment counts are 100083 vs 92443 on a 50/50 split, anything wrong?
> Run the product factory on this ticket: activation dropped 8% after onboarding v3.
> @codex review this diff
> Ask a different model whether this migration is safe.
```

The statistics are a plain script you can run without any agent:

```bash
python3 skills/product-factory/scripts/expstats.py size --baseline 0.04 --mde-rel 0.05 --daily-eligible 6000
skills/handoff/scripts/agent-run --list     # installed agents, modes, model family, health
```

## Do the skills trigger when they should?

Each skill has `evals/triggers.jsonl`: prompts that should trigger it (`direct`, `indirect`) and prompts
that should not (`near_miss`, `control`). `tools/trigger_eval.py` runs them through `claude -p` in a
throwaway repo that holds only these skills, and scores the first tool call.

Latest run: 2026-12-04, Claude Opus 5.5, Claude Code 2.1.336, one run per prompt (quick mode).

| Skill | direct (≥ 75%) | indirect (≥ 50%) | near miss (≤ 5%) | control (0%) |
|---|---|---|---|---|
| product-factory | 100% | 50% | 0% | 0% |
| factory | 100% | 67% | 0% | 0% |
| handoff | 100% | 75% | 0% | 0% |

Indirect prompts are the weak spot: the model sometimes answers a stats question with Bash before it
loads `product-factory`. Per-prompt results are in each skill's `evals/baseline.json`.

## Safety defaults

- `agent-run` uses an agent for `read` only if it has a real read-only mode.
- Agents that run shell commands with your full user rights (see `agent-run --list`) are refused for
  `edit`/`work` until you opt in with `AGENT_RUN_ALLOW_UNSANDBOXED=<agent>`. Do that only on a machine or
  container without production credentials.
- Reviews come from a different model family than the writer (`--writer`).
- Agents never merge. `factory-ship` opens draft PRs and refuses `.env` files and the default branch.

See [SECURITY.md](SECURITY.md) for what counts as a security bug.

## Checks

```bash
python3 tools/check_skills.py                                        # structure, links, privacy
python3 -m unittest discover -s skills/product-factory/scripts/tests # statistics
python3 -m unittest discover -s skills/handoff/scripts/tests         # agent-run, fake agents
python3 -m unittest discover -s skills/factory/scripts/tests         # ship/done, fake gh
python3 tools/trigger_eval.py                                        # trigger evals (uses quota)
```

CI runs everything except the trigger evals on Linux (Python 3.12, 3.13) and on macOS's own `python3`,
plus shellcheck.

## Contributing

Ideas, new agent adapters and new skills are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md) first;
questions go to [Discussions](https://github.com/trieungoctam/agent-skills/discussions).

## License

[MIT](LICENSE)
