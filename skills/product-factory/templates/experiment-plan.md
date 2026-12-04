# Experiment plan: <name>

Pre-registered: <date> · Author: <agent/human> · Approved at G3: <date, by>

| Field | Value |
|---|---|
| Hypothesis | Because <cause>, <change> will <direction> <primary> for <population> |
| Target audience | |
| Eligible user (trigger) | |
| Exposure | % of eligible |
| Randomization unit | user / account / session |
| Arms and split | control 50 / variant 50 |
| Bucket and overlap | salt, excluded experiments |
| Flag | name, default off, owner, kill switch tested on <date> |
| Primary metric | name, definition, window, direction |
| Secondary metrics | (Holm-corrected) |
| Guardrails | name, direction, stop threshold |
| Events and properties | verified in staging on <date> |
| Baseline | value, period, source |
| Alpha / power / MDE | 0.05 / 0.8 / <rel> |
| Sample per arm | from script |
| Duration | <days>, whole weeks, start → end |
| Analysis | fixed horizon / interim looks at ... |
| Decision rule | Accept if ... · Reject if ... · Root cause if ... |
| Monitor | D1, D3, D7, D14 to <who> |
| A/A status | |

## Sizing
```
<command and output of expstats.py size>
```

## Critic findings
| Finding | Resolution |
|---|---|
