<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/banner-dark.svg">
    <img alt="product-factory: from a growth bet to a merged, measured change" src="docs/assets/banner-light.svg" width="100%">
  </picture>
</p>

<p align="center">
  <a href="https://github.com/trieungoctam/product-factory/actions/workflows/ci.yml"><img alt="ci" src="https://github.com/trieungoctam/product-factory/actions/workflows/ci.yml/badge.svg"></a>
  <a href="LICENSE"><img alt="license: MIT" src="https://img.shields.io/badge/license-MIT-blue.svg"></a>
  <img alt="python 3.9+" src="https://img.shields.io/badge/python-3.9%2B-3776ab.svg">
  <img alt="harnesses: 11" src="https://img.shields.io/badge/harnesses-11-10b981.svg">
  <img alt="dependencies: none" src="https://img.shields.io/badge/dependencies-none-6366f1.svg">
</p>

<p align="center">
  <a href="docs/getting-started.md">Getting started</a> ·
  <a href="docs/README.md">Documentation</a> ·
  <a href="docs/harnesses.md">Harnesses</a> ·
  <a href="docs/evals.md">Evals</a> ·
  <a href="CONTRIBUTING.md">Contributing</a>
</p>

**product-factory** is a production line for growth bets, built as agent skills. Agents find what is worth
building, build it, and test whether it worked, using whichever coding agents you already have. People decide
at every gate, and every number comes from a script anyone can re-run.

```mermaid
flowchart LR
    D["<b>discover</b><br/>what is worth building?"] -- "build issue" --> B["<b>build</b><br/>issue → reviewed PR"]
    B -- "merged behind a flag" --> E["<b>experiment</b><br/>did it work?"]
    E -- "learning" --> D
    H(["<b>handoff</b><br/>ask another agent"]) -.- B
    L(["<b>linear</b><br/>status, docs, decisions"]) -.- D & B & E
```

## Skills

| Skill | Question it answers | You decide |
|---|---|---|
| [**discover**](docs/discover.md) | **What is worth building?** Objective, the one metric to move, segments, user needs, a solution and one build issue. | G1 the lever · G2 the problem |
| [**build**](docs/build.md) | **How do we ship it safely?** Issue → worker in its own worktree → verified draft PR → review by a different model. | the plan (M/L) · the merge |
| [**experiment**](docs/experiment.md) | **Did it work?** A pre-registered A/B test, safety monitoring, readout and decision. | G3 launch · G4 each look · G5 ship or kill |
| [**handoff**](docs/handoff.md) | **Who else should look?** One question, review or edit to any installed agent, with a different model for reviews. | what to do with the answer |
| [**linear**](docs/linear.md) | **Where does everyone follow along?** Bets as Linear projects, stations as documents, gates as updates. | everything, from Linear |

Each skill works on its own. The stages hand over through one `Ticket` document, in Linear or in the repo.

## Install

<table>
<tr><td><b>Claude Code</b></td><td>

```
/plugin install product-factory --marketplace trieungoctam/product-factory
```

</td></tr>
<tr><td><b>Codex</b></td><td>

```bash
codex plugin marketplace add trieungoctam/product-factory
codex plugin add product-factory@product-factory
```

</td></tr>
<tr><td><b>Everything else</b><br/><sub>Droid · pi · omp · Gemini · Cursor · OpenCode · Amp · Antigravity · Kimi</sub></td><td>

```bash
git clone https://github.com/trieungoctam/product-factory.git && cd product-factory
./install.sh --dry-run && ./install.sh
```

</td></tr>
</table>

`install.sh` links the skills into the folder each installed harness reads, never replaces a skill you already
have, and `--uninstall` removes only its own links. Details: [Supported harnesses](docs/harnesses.md).
Connect Linear in ten minutes without code: [Linear setup](skills/linear/references/setup.md).

## Try it

Ask in plain language; the right skill loads by itself.

```text
Retention dropped last month. Which metric should we actually try to move?
Size an A/B test: baseline 4% conversion, detect a 5% relative lift, 6k eligible users a day.
Assignment counts are 100083 vs 92443 on a 50/50 split, anything wrong?
Run the factory on ENG-123
@codex review this diff
Post this D7 monitor report as an update on the checkout project.
```

The numbers come from scripts, not from the model:

```console
$ python3 skills/experiment/scripts/expstats.py srm --counts control=100083,variant=92443
chi2 303.18, p 6.69e-68 → MISMATCH: do not read results; find the cause
```

## Built to be trusted

| | |
|---|---|
| **People decide** | Five gates (G1–G5) and the merge belong to a person. Agents recommend with evidence, then stop. |
| **Real statistics** | Sample size, MDE, sample-ratio checks, sequential monitoring, Holm correction, false positive risk; tested against published numbers. |
| **Cross-model review** | The reviewer is always a different model family from the writer. |
| **Safe by default** | Agents that run shell commands without a sandbox are refused until you opt in. Agents never merge, never push to the default branch, never delete in Linear. |
| **Measured** | Each skill's routing is evaluated: it should load when asked for its job and stay quiet otherwise. [Results](docs/evals.md). |
| **Free and light** | Standard-library Python and shell. No API keys beyond your own logins, no servers, no packages. |

## Checks

```bash
python3 tools/check_skills.py                       # structure, links, privacy
for t in skills/*/scripts/tests tests; do python3 -m unittest discover -s "$t"; done
python3 tools/trigger_eval.py                       # routing evals (uses your Claude Code quota)
```

CI runs everything except the routing evals on Linux (Python 3.12, 3.13) and macOS's own `python3`, plus
shellcheck.

## Contributing

Ideas, agent adapters and new skills are welcome: read [CONTRIBUTING.md](CONTRIBUTING.md). Questions go to
[Discussions](https://github.com/trieungoctam/product-factory/discussions); security reports to
[SECURITY.md](SECURITY.md).

## License

[MIT](LICENSE)
