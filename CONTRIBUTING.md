# Contributing

Thanks for helping. This pack stays small on purpose: a few skills that each do one job well, use only
free tools, and can prove they work.

## Ground rules

- **One skill, one folder** under `skills/<name>/`: `SKILL.md` (under 500 lines), optional `references/`,
  `templates/`, `scripts/`, and a required `evals/triggers.jsonl`.
- **Standard library only** for scripts (Python 3.9+, POSIX shell). No API keys, no paid services, no
  network calls in tests.
- **Skills stay independent.** A skill may hand off to another by name, but must still work alone.
- **Humans decide.** Skills prepare evidence; they never merge, deploy, pay or delete without a person.
- **Nothing private**: no home paths, e-mail addresses, company names or tracker keys. `tools/check_skills.py`
  blocks the common cases.

## Before you open a pull request

```bash
python3 tools/check_skills.py                                        # structure, links, privacy
python3 -m unittest discover -s skills/discover/scripts/tests
python3 -m unittest discover -s skills/experiment/scripts/tests
python3 -m unittest discover -s skills/handoff/scripts/tests
python3 -m unittest discover -s skills/build/scripts/tests
python3 -m unittest discover -s tests                                 # install.sh
```

CI runs the same on Linux and on macOS's own `python3`.

**Changed a `description` or added a skill?** Run the trigger eval and paste the table in the PR. It uses
your own Claude Code login and costs a little quota:

```bash
python3 tools/trigger_eval.py --skill <name>          # quick: one run per prompt
python3 tools/trigger_eval.py --skill <name> --runs 3 # before a release
```

`evals/triggers.jsonl` needs all four classes: `explicit` (names the job), `implicit` (describes it without
the keywords), `lookalike` (sounds close but belongs elsewhere) and `unrelated`. See [docs/evals](docs/evals.md).

**Adding an agent to `agent-run`?** Take flags from the CLI's own `--help`, mark `unsandboxed` honestly
for every mode that can run shell commands outside a sandbox, set its model `family`, and add a fake-agent
test. Show `agent-run --doctor <agent>` output in the PR.

## Commits and pull requests

- Conventional Commits (`feat:`, `fix:`, `docs:`, `test:`, `refactor:`, `chore:`, `ci:`), imperative,
  under 72 characters.
- One change per pull request. `main` only changes through pull requests with green CI.
- Say what you ran and what it printed. "Not run" is fine if you say so.
