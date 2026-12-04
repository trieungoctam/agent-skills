**2026-12-05** · claude-opus-5-5 · 2.1.336 (Claude Code) · 3 run(s) per prompt · 36 prompts · 108 runs

| Skill | Recall, explicit asks<br><sub>pass ≥ 90%</sub> | Recall, implicit asks<br><sub>pass ≥ 60%</sub> | False triggers<br><sub>pass ≤ 5%</sub> | Precision | Result |
|---|---|---|---|---|---|
| `factory` | 9/9 · 100% <sub>(70%–100%)</sub> | 6/9 · 67% <sub>(35%–88%)</sub> | 0/84 · 0% <sub>(0%–4%)</sub> | 18/18 · 100% <sub>(82%–100%)</sub> | ✅ pass |
| `handoff` | 9/9 · 100% <sub>(70%–100%)</sub> | 8/12 · 67% <sub>(39%–86%)</sub> | 0/84 · 0% <sub>(0%–4%)</sub> | 19/19 · 100% <sub>(83%–100%)</sub> | ✅ pass |
| `product-factory` | 12/12 · 100% <sub>(76%–100%)</sub> | 11/18 · 61% <sub>(39%–80%)</sub> | 0/75 · 0% <sub>(0%–5%)</sub> | 24/24 · 100% <sub>(86%–100%)</sub> | ✅ pass |

<sub>k/n · rate (Wilson 95% interval). A run counts as a load when the skill is loaded at any point in the turn.</sub>

<details><summary>Confusion matrix (rows: expected route, columns: actual)</summary>

| Expected ↓ / actual → | `factory` | `handoff` | `product-factory` | `none` |
|---|---|---|---|---|
| `factory` | **18** | · | · | 6 |
| `handoff` | · | **19** | · | 5 |
| `product-factory` | · | · | **24** | 9 |
| `none` | · | · | · | **27** |

</details>

<details><summary>Misrouted prompts</summary>

| Class | Prompt | Expected | Wrong runs → route |
|---|---|---|---|
| implicit | Two agent PRs are green, which one can I merge first without breaking main? | `factory` | 3/3 → none: Bash |
| lookalike | Ask codex what it thinks about this function | `handoff` | 1/3 → none: Bash |
| lookalike | Should we A/B test the new checkout before building it? | `product-factory` | 2/3 → none: answered directly |
| implicit | Get a second opinion from another model on this migration plan | `handoff` | 1/3 → none: Bash |
| implicit | Ask every agent you have whether this lock-free queue is correct | `handoff` | 3/3 → none: Bash |
| implicit | Android users convert way worse than iOS, is that a real signal or noise? | `product-factory` | 1/3 → none: Bash |
| implicit | We surveyed 200 users on importance and satisfaction for these outcomes, which n | `product-factory` | 3/3 → none: Bash |
| implicit | Assignment counts are 100083 vs 92443 on a 50/50 split, anything wrong? | `product-factory` | 3/3 → none: answered directly |
| lookalike | Implement issue ENG-212 behind a feature flag | `factory` | 3/3 → none: answered directly |

</details>
