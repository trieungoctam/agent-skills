# Routing evals

A skill is only useful if the agent loads it when it should, and leaves it alone otherwise. We test that the
way you would test any classifier: every prompt has a correct route, and we count how often the agent takes it.

## Method

Each skill has a file of prompts, [`evals/triggers.jsonl`](../skills/discover/evals/triggers.jsonl), and every
prompt names the route it should take: one skill of this pack, or `none`.

| Class | What it is | Expected route |
|---|---|---|
| **explicit** | asks for the skill's job in its own words ("size an A/B test") | the skill |
| **implicit** | describes the job without the skill's keywords ("is this real or noise?") | the skill |
| **lookalike** | sounds close but belongs to another skill, or to none | that skill, or none |
| **unrelated** | ordinary coding or chat | none |

`tools/trigger_eval.py` sends each prompt to `claude -p` several times in a throwaway git repository that holds
only this pack's skills: no user settings, no MCP servers, plan mode. A run's route is the first skill of the
pack the agent loads during its turn, or `none`.

For each skill it reports, as **k/n** with a **Wilson 95% interval**:

| Metric | Question | Pass |
|---|---|---|
| Recall, explicit asks | When someone asks for this job by name, does the skill load? | ≥ 90% |
| Recall, implicit asks | When someone describes the job in their own words, does it load? | ≥ 60% |
| False triggers | When a prompt belongs elsewhere, does it stay quiet? | ≤ 5% |
| Precision | When it loads, was that right? | reported, not gated |

Prompt counts are small, so the intervals are wide: read the interval, not just the rate. A change to a skill's
`description` must come with a new run in its pull request.

```bash
python3 tools/trigger_eval.py                 # all prompts, 3 runs each
python3 tools/trigger_eval.py --skill linear  # one skill's prompts
python3 tools/trigger_eval.py --write         # also save evals/latest.md and evals/latest.json
```

## Latest results

**2026-12-05** · claude-opus-5-5 · 2.1.336 (Claude Code) · 3 run(s) per prompt · 54 prompts · 162 runs

| Skill | Recall, explicit asks<br><sub>pass ≥ 90%</sub> | Recall, implicit asks<br><sub>pass ≥ 60%</sub> | False triggers<br><sub>pass ≤ 5%</sub> | Precision | Result |
|---|---|---|---|---|---|
| `build` | 9/9 · 100% <sub>(70%–100%)</sub> | 6/9 · 67% <sub>(35%–88%)</sub> | 0/132 · 0% <sub>(0%–3%)</sub> | 25/25 · 100% <sub>(87%–100%)</sub> | ✅ pass |
| `discover` | 9/9 · 100% <sub>(70%–100%)</sub> | 12/12 · 100% <sub>(76%–100%)</sub> | 0/138 · 0% <sub>(0%–3%)</sub> | 24/24 · 100% <sub>(86%–100%)</sub> | ✅ pass |
| `experiment` | 9/9 · 100% <sub>(70%–100%)</sub> | 12/12 · 100% <sub>(76%–100%)</sub> | 0/132 · 0% <sub>(0%–3%)</sub> | 28/28 · 100% <sub>(88%–100%)</sub> | ✅ pass |
| `handoff` | 9/9 · 100% <sub>(70%–100%)</sub> | 8/12 · 67% <sub>(39%–86%)</sub> | 0/138 · 0% <sub>(0%–3%)</sub> | 18/18 · 100% <sub>(82%–100%)</sub> | ✅ pass |
| `linear` | 9/9 · 100% <sub>(70%–100%)</sub> | 8/9 · 89% <sub>(56%–98%)</sub> | 0/144 · 0% <sub>(0%–3%)</sub> | 17/17 · 100% <sub>(82%–100%)</sub> | ✅ pass |

<sub>k/n · rate (Wilson 95% interval). A run counts as a load when the skill is loaded at any point in the turn.</sub>

<details><summary>Confusion matrix (rows: expected route, columns: actual)</summary>

| Expected ↓ / actual → | `build` | `discover` | `experiment` | `handoff` | `linear` | `none` |
|---|---|---|---|---|---|---|
| `build` | **25** | · | · | · | · | 5 |
| `discover` | · | **24** | · | · | · | · |
| `experiment` | · | · | **28** | · | · | 2 |
| `handoff` | · | · | · | **18** | · | 6 |
| `linear` | · | · | · | · | **17** | 1 |
| `none` | · | · | · | · | · | **36** |

</details>

<details><summary>Misrouted prompts</summary>

| Class | Prompt | Expected | Wrong runs → route |
|---|---|---|---|
| implicit | Two agent PRs are green, which one can I merge first without breaking main? | `build` | 3/3 → none: Bash |
| lookalike | Ask codex what it thinks about this function | `handoff` | 2/3 → none: Bash |
| lookalike | Should we A/B test the new checkout before building it? | `experiment` | 2/3 → none: answered directly |
| lookalike | Add the feature flag and tracking events for the checkout test | `build` | 2/3 → none: Bash |
| implicit | Get a second opinion from another model on this migration plan | `handoff` | 1/3 → none: Bash |
| implicit | Ask every agent you have whether this lock-free queue is correct | `handoff` | 3/3 → none: Bash |
| implicit | Put these station notes into the project docs so the non-technical folks can rea | `linear` | 1/3 → none: Bash |

</details>

### What changed with the split

Before the split, one `product-factory` skill covered both discovery and experiments. On 2026-12-05 it loaded
for **11 of 18** implicit asks (61%, interval 39–80%). After splitting it into `discover` and `experiment`,
each loads for **12 of 12** implicit asks (interval 76–100%), with no false triggers between them. Shorter,
single-purpose descriptions are easier for the model to match. The prompt sets were rewritten for the split,
so treat this as strong evidence, not a controlled comparison.

### Known weak spots

- Asking "which PR can I merge first" is answered directly instead of through `build`.
- "Ask every agent" or "ask codex" sometimes goes straight to a shell command instead of `handoff`.

Each is a candidate for a sharper `description`, measured by the next run.
