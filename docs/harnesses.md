# Supported harnesses

The skills are plain Agent Skills folders (`SKILL.md` + scripts), so any harness that reads skill folders can
use them. Claude Code and Codex can also install the pack as a plugin.

## Install per harness

| Harness | Install | Skill folder `install.sh` uses |
|---|---|---|
| Claude Code | `/plugin install product-factory --marketplace trieungoctam/product-factory` | `~/.claude/skills` |
| Codex | `codex plugin marketplace add trieungoctam/product-factory` then `codex plugin add product-factory@product-factory` | `~/.agents/skills` |
| Factory Droid | `./install.sh --only droid` | `~/.factory/skills` |
| pi | `./install.sh --only pi` | `~/.agents/skills` |
| oh-my-pi (omp) | `./install.sh --only omp` | `~/.agents/skills` |
| Gemini CLI | `./install.sh --only gemini` | `~/.agents/skills` |
| Cursor CLI | `./install.sh --only cursor-agent` | `~/.cursor/skills` |
| OpenCode | `./install.sh --only opencode` | `~/.config/opencode/skills` |
| Amp | `./install.sh --only amp` | `~/.agents/skills` |
| Antigravity (agy) | `./install.sh --only agy` | `~/.agents/skills` |
| Kimi | `./install.sh --only kimi` | the first that exists of `~/.config/agents/skills`, `~/.agents/skills`, `~/.kimi/skills`, `~/.claude/skills`, `~/.codex/skills` |

`./install.sh` with no options links the skills for every harness it finds on your `PATH`. It only creates
symlinks, never replaces a skill you already have (it reports it and exits 3), and `--uninstall` removes only
its own links. `--project <dir>` installs into one repository instead of your home folder.

## How support was checked

Skill folders come from each harness's own source code or binary. Live checks ran on 2026-12-05, after the
split into five skills, in a fresh repository after `install.sh --project`: each harness was asked to check a
sample ratio mismatch with skill `experiment`, and passed if it replied with the exact line the statistics
script prints. Harnesses whose read mode has no shell were asked a question only the skill's references answer.

| Harness | Live result |
|---|---|
| Claude Code | ran the skill's script ✓ |
| Codex | plugin installs; ran the skill's script ✓ |
| Factory Droid | ran the skill's script ✓ |
| oh-my-pi | found and read the skill ✓ (its read mode has no shell) |
| Antigravity | found and read the skill ✓; `edit` mode changed a file as asked |
| pi, Gemini CLI, Cursor CLI, OpenCode, Amp, Kimi | not run live: login, account balance or an outdated CLI on the test machine |

Found a harness that does not see the skills? Open an issue with the harness version and where it reads
skills from; the [bug form](https://github.com/trieungoctam/product-factory/issues/new/choose) asks for it.

## Notes per harness

- **Codex** copies plugins into its cache. The pack avoids symlinks inside skills for that reason.
- **Kimi** reads only the first skill folder that exists, so `install.sh` follows the same rule.
- **Antigravity** in headless mode denies every tool without an allow rule; `agent-run` grants only
  `read_file(*)` in its read and edit modes.
- **Several folders**: harnesses that read more than one folder (for example `~/.agents/skills` and
  `~/.claude/skills`) may list a skill twice when you install for both. Use `--only` to choose.
