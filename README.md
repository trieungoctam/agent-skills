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

<h3 align="center">Find what is worth building. Build it safely. Prove it worked.</h3>

<p align="center">
  A production line for growth bets, built as agent skills.<br/>
  Your coding agents do the legwork, scripts compute the numbers, and <b>you decide at every gate</b>.
</p>

<table>
<tr>
<td width="33%" valign="top">

### 🔍 Find it
**`discover`** turns a business goal into the one metric to move, finds the segment that behaves differently,
scores the underserved need, and ends with a prototype and one build issue.

</td>
<td width="33%" valign="top">

### 🛠 Build it
**`build`** hands the issue to any coding agent you have, in its own worktree. It ships a verified draft PR,
reviewed by a model from another family. A person merges.

</td>
<td width="33%" valign="top">

### 📈 Prove it
**`experiment`** sizes a pre-registered A/B test, monitors it at D1, D3, D7 and D14, and writes the readout:
accept, reject or root cause, plus the lesson.

</td>
</tr>
</table>

## The loop

Eight stations, five human gates, and every way back. A bet that fails still teaches: its learning goes back to
the objective and the lever.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/flow-dark.svg">
    <img alt="The product-factory loop: discover (stations 1 to 5, gates G1 and G2), build (swimlanes for Linear and GitHub, you, the foreman, Droid as coder and Codex as reviewer, from issue to a person's merge), experiment (stations 6 to 8, gates G3 to G5, monitor cases 1 to 4, decision cases 1 to 3), and learning feedback to the objective and the lever." src="docs/assets/flow-light.svg" width="100%">
  </picture>
</p>

<details>
<summary><b>How to read it</b></summary>

- **Top row, `discover`.** Stations 1–5 run left to right. At **G1** you confirm the lever to move, and at
  **G2** the problem worth solving. Station 5 ends with a build issue and its `Ticket`.
- **Middle, `build`, in swimlanes.** Each lane is one actor: Linear and GitHub (the issue state), you, the
  foreman, the coder and the reviewer. The setup shown is Droid as coder and Codex as reviewer.
  1. The foreman plans the issue in one workpad comment. You approve plans of size M or L.
  2. The foreman dispatches: `factory-start` makes a worktree and a branch, and Droid gets the prompt.
  3. Droid reproduces first, edits only the write scope, and never commits.
  4. The foreman reruns every Validation command and opens a draft PR with `factory-ship`.
  5. Codex reviews the diff alone, from another model family.
  6. CI must be green, then the PR goes to In Review.
  Gaps, BLOCK and red CI all go back to the coder, at most two rounds each. **A person merges**, one PR at a
  time. The change ships behind a flag that is still off.
- **Station 6–7.** **G3** asks whether the plan is good enough to launch. At each monitor look (**G4**) you
  pick one of four cases:
  - case 1, normal: run to full sample;
  - case 2, abnormal: fix while running;
  - case 3, pause and rerun: back to 6;
  - case 4, kill because of negative impact: 4.1 fix and review the launch again, or 4.2 open a new ticket at
    the lever or the segments.
- **Station 8.** **G5** closes the bet:
  - case 1, accept: roll out the final variant, or run a follow-up to pick it;
  - case 2, reject: run longer, or stop and keep control;
  - case 3, root cause: the drop-off is still there, so reanalyze the data and write a new hypothesis.
- **Dashed lines** are learning. Cases 1 and 2 feed the objective and the lever. Case 3 feeds the objective.

The diagram is drawn by [`docs/assets/flow.py`](docs/assets/flow.py), so it changes with the code.
</details>

## Who does what

| Station | Agents prepare | You decide | Skill |
|---|---|---|---|
| 1 Objective | PRD draft 1 from the business goal | the goal and its metric | `discover` |
| 2 Lever | metric tree, scorecard, candidate levers | **G1**: the lever to move | `discover` |
| 3 Segments | segments, abnormal signals, a cause hypothesis (`discovery.py`) | which signal to chase | `discover` |
| 4 Outcomes | jobs to be done, opportunity scores (`discovery.py`) | **G2**: the problem worth solving | `discover` |
| 5 Solution | PRD draft 2, prototype, usability result, build issue | which solution to build | `discover` |
| Build | worktree, code, proof of work, draft PR, cross-model review | **the merge** | `build` |
| 6 Setup | sample size, MDE, buckets, metrics, PRD draft 3 (`expstats.py`) | **G3**: launch | `experiment` |
| 7 Monitor | D1/D3/D7/D14 reports, sample-ratio and guardrail checks | **G4**: case 1–4 at each look | `experiment` |
| 8 Decision | readout, recommendation, `learning.md` | **G5**: accept, reject or root cause | `experiment` |

`handoff` brings in a second opinion from any installed agent at any station. `linear` mirrors the whole bet in
Linear: the bet is a project, each station a document, each gate a project update. People who do not read code
follow along there.

## Why `build` is different

Leave it running and it still will not surprise you. Every property below is enforced by a script, a flag or
a rule, and the tools are the ones you already have.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/build-dark.svg">
    <img alt="Why build is different: 11 coding agents behind one command; one issue, one worktree, one branch, one PR; two model families on every change; zero merges by an agent. Cards: any agent you already have, one issue one worktree, proof not promises, cross-model review, people merge, bounded rework, safe by default, nothing secret ships, runs on a schedule, never piles work on you, Linear stays in sync, measured not assumed. Tools: coding agent CLIs, git worktrees, GitHub CLI, pull requests, GitHub Actions, rulesets, jq, Linear MCP, linear.py, bash, Python standard library, launchd, cron, shellcheck." src="docs/assets/build-light.svg" width="100%">
  </picture>
</p>

More in [docs/build.md](docs/build.md). The picture is drawn by
[`docs/assets/build_highlights.py`](docs/assets/build_highlights.py).

## Five skills

| Skill | Question it answers | You decide |
|---|---|---|
| [**discover**](docs/discover.md) | **What is worth building?** Objective, the one metric to move, segments, user needs, a solution and one build issue. | G1 the lever · G2 the problem |
| [**build**](docs/build.md) | **How do we ship it safely?** Issue → worker in its own worktree → verified draft PR → review by a different model. | the plan (M/L) · the merge |
| [**experiment**](docs/experiment.md) | **Did it work?** A pre-registered A/B test, safety monitoring, readout and decision. | G3 launch · G4 each look · G5 ship or kill |
| [**handoff**](docs/handoff.md) | **Who else should look?** One question, review or edit to any installed agent, with a different model for reviews. | what to do with the answer |
| [**linear**](docs/linear.md) | **Where does everyone follow along?** Bets as Linear projects, stations as documents, gates as updates. | everything, from Linear |

Each skill works on its own. The stages hand over through one `Ticket` document, in Linear or in the repo.

## Quick start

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
