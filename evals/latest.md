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
