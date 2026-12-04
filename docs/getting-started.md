# Getting started

> [!NOTE]
> You need `python3` (3.9 or later, the one macOS ships is fine), `git`, and at least one coding-agent CLI
> you are logged in to. The software factory also needs `gh` and `jq`. Nothing else: no API keys, no
> services, no packages to install.

## 1. Install

Pick the line for the harness you use. You can use more than one.

<table>
<tr><th>Harness</th><th>Install</th></tr>
<tr><td>Claude Code</td><td>

```
/plugin install product-factory --marketplace trieungoctam/product-factory
```

</td></tr>
<tr><td>Codex</td><td>

```bash
codex plugin marketplace add trieungoctam/product-factory
codex plugin add product-factory@product-factory
```

</td></tr>
<tr><td>Any other harness<br/><sub>Droid, pi, omp, Gemini, Cursor, OpenCode, Amp, Antigravity, Kimi</sub></td><td>

```bash
git clone https://github.com/trieungoctam/product-factory.git
cd product-factory
./install.sh --dry-run   # shows what it would link
./install.sh             # links the skills for every harness on your PATH
```

</td></tr>
</table>

`install.sh` only creates symlinks, so `git pull` updates every harness at once. It never replaces a
skill you already have with the same name: it reports it and exits with code 3. Use `--only codex,droid`
to pick harnesses, `--project <dir>` to install into one repository, and `--uninstall` to remove exactly
the links it made. Where each harness reads skills from is in [Supported harnesses](harnesses.md).

## 2. Check what is available

```bash
skills/handoff/scripts/agent-run --list
```

Example output:

```text
| agent  | installed | modes            | family    | runs shell without sandbox in | health |
|--------|-----------|------------------|-----------|-------------------------------|--------|
| droid  | yes       | read, edit, work | anthropic | work                          | ok     |
| claude | yes       | read, edit, work | anthropic | -                             | ok     |
| codex  | yes       | read, edit, work | openai    | -                             | ok     |
| …      |           |                  |           |                               |        |
```

`--doctor` sends each agent a tiny prompt and records whether it answered. Run it after installing or
logging in to a new CLI.

## 3. Try a first task

Ask your agent in plain language; the right skill loads by itself.

**Size an experiment** (experiment):

```text
Size an A/B test: baseline 4% conversion, detect a 5% relative lift, 6k eligible users a day.
```

The agent runs the statistics script instead of doing arithmetic in its head, and pastes its output:

```text
Users per arm (smallest arm): 154,304 · total: 308,608 (alpha 0.05, 0.05 per comparison, power 80%, 2 arms, split equal)
Run length: 52 days → plan 56 days (whole weeks)
```

**Catch a broken experiment** (experiment):

```text
Assignment counts are 100083 vs 92443 on a 50/50 split, anything wrong?
```

```text
chi2 303.18, p 6.69e-68 → MISMATCH: do not read results; find the cause
```

**Get a second opinion from a different model** (handoff):

```text
@codex review this diff
Ask a different model whether this migration is safe.
```

**Find what to work on** (discover):

```text
Retention dropped last month. Which metric should we actually try to move?
```

**Run an issue through the software factory** (build):

```text
Run the factory on ENG-123
```

## 4. Where to go next

- Running a whole growth bet: [Discover](discover.md), then [Experiment](experiment.md).
- Wiring agents into your issue tracker: [Build](build.md).
- Adding your own agent CLI or changing priorities: [Handoff and agent-run](handoff.md).

## Troubleshooting

| Symptom | Fix |
|---|---|
| `install.sh` says `skipped <skill>` | Another skill with that name is installed. Move it away, or install with `--project` into one repo. |
| `agent-run` says `no agent available` (exit 3) | Run `agent-run --doctor`; log in to at least one CLI it lists as failing. |
| `edit`/`work` refused with "runs shell commands without a sandbox" | Expected. See [sandbox rules](handoff.md#safety-rules); opt in only on a machine without production credentials. |
| A harness does not see the skills | Check the folder in [Supported harnesses](harnesses.md); restart the harness after installing. |
