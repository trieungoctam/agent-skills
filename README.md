# product-factory

**A product builder factory for coding agents.** Frame a growth bet, test it with real statistics, build
it with whichever coding agent you have installed, and review it with a different model. Agents do the
work; you decide at every gate.

[![ci](https://github.com/trieungoctam/product-factory/actions/workflows/ci.yml/badge.svg)](https://github.com/trieungoctam/product-factory/actions/workflows/ci.yml)
[![license: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

```
discover  ──build issue──▶  build  ──merged behind a flag──▶  experiment
    ▲                                                            │
    └──────────────────────── learning.md ───────────────────────┘
          handoff: ask another agent, at any stage
```

| Skill | Question it answers | Needs |
|---|---|---|
| [`discover`](skills/discover/SKILL.md) | **What is worth building?** Stations 1–5: objective, lever, segments, user needs, solution and one build issue. You decide at G1 and G2. | `python3` (3.9+) |
| [`build`](skills/build/SKILL.md) | **How do we ship it safely?** Tracker issue → worker in its own worktree → verified draft PR → review by a different model. Agents never merge. | `git`, `gh`, `jq`, `python3`; any agent CLI |
| [`experiment`](skills/experiment/SKILL.md) | **Did it work?** Stations 6–8: pre-registered A/B test, safety monitoring, readout and decision. You decide at G3, G4 and G5. | `python3` (3.9+) |
| [`handoff`](skills/handoff/SKILL.md) | **Who else should look?** Hands one question, review or edit to any installed coding agent and brings the answer back. | `python3`, at least one agent CLI |

Each skill also works on its own. Everything is free: standard-library Python and shell, your own agent
logins, no API keys and no services.

## Install

**Claude Code** (plugin):

```
/plugin install product-factory --marketplace trieungoctam/product-factory
```

**Codex** (plugin, same manifest):

```bash
codex plugin marketplace add trieungoctam/product-factory
codex plugin add product-factory@product-factory
```

**Every other harness, or without plugins**: clone once and let `install.sh` link the skills into the
folder each installed harness reads. It only creates symlinks and never replaces a skill you already have.

```bash
git clone https://github.com/trieungoctam/product-factory.git
cd product-factory
./install.sh --dry-run     # see what it would do
./install.sh               # every harness on your PATH
./install.sh --only codex,droid
./install.sh --project ~/code/my-app   # one project instead of your home
./install.sh --uninstall
```

| Harness | Skill folder `install.sh` uses | Checked on 2026-12-04 |
|---|---|---|
| Claude Code | `~/.claude/skills` (or the plugin) | ran the skill's script |
| Codex | `~/.agents/skills` (or the plugin) | plugin installs; ran the skill's script |
| Factory Droid | `~/.factory/skills` | ran the skill's script |
| oh-my-pi (omp) | `~/.agents/skills` | found and read the skill |
| Antigravity (agy) | `~/.agents/skills` | found and read the skill; `edit` works |
| pi | `~/.agents/skills` | folder from pi's source; live run blocked by login |
| Gemini CLI | `~/.agents/skills` | folder from Gemini's source; live run blocked by login |
| Kimi | first existing of `~/.config/agents/skills`, `~/.agents/skills`, `~/.kimi/skills`, `~/.claude/skills`, `~/.codex/skills` | folder rule from Kimi's source; live run blocked by config |
| Cursor CLI | `~/.cursor/skills` | folder from the binary; live run blocked by login |
| OpenCode | `~/.config/opencode/skills` | folder from the binary; live run blocked by account balance |
| Amp | `~/.agents/skills` | folder from the binary; live run blocked by an outdated CLI |

"Ran the skill's script" means: in a fresh repo, the harness was asked to check a sample ratio mismatch
with the skill and replied with the exact line `expstats.py` prints.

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
python3 skills/experiment/scripts/expstats.py size --baseline 0.04 --mde-rel 0.05 --daily-eligible 6000
skills/handoff/scripts/agent-run --list     # installed agents, modes, model family, health
```

## Do the skills trigger when they should?

Each skill has `evals/triggers.jsonl`: prompts that should trigger it (`direct`, `indirect`) and prompts
that should not (`near_miss`, `control`). `tools/trigger_eval.py` runs them through `claude -p` in a
throwaway repo that holds only these skills, and scores the first tool call.

Results are being re-measured after the split into four skills; see [docs/evals.md](docs/evals.md).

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
python3 -m unittest discover -s skills/discover/scripts/tests        # discovery statistics
python3 -m unittest discover -s skills/experiment/scripts/tests      # experiment statistics
python3 -m unittest discover -s skills/handoff/scripts/tests         # agent-run, fake agents
python3 -m unittest discover -s skills/build/scripts/tests           # ship/done, fake gh
python3 -m unittest discover -s tests                                # install.sh, fake harnesses
python3 tools/trigger_eval.py                                        # trigger evals (uses quota)
```

CI runs everything except the trigger evals on Linux (Python 3.12, 3.13) and on macOS's own `python3`,
plus shellcheck.

## Contributing

Ideas, new agent adapters and new skills are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md) first;
questions go to [Discussions](https://github.com/trieungoctam/product-factory/discussions).

## License

[MIT](LICENSE)
