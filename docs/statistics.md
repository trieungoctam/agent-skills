# Statistics reference

Every number in this pack comes from one of two standard-library Python scripts (3.9+). Agents run them
instead of doing statistics in their heads, and paste the command with its output into the station file, so a
person can re-run every figure.

| Script | Skill | Commands |
|---|---|---|
| [`expstats.py`](#expstatspy) | [experiment](experiment.md) | `size` · `mde` · `fpr` · `srm` · `monitor` · `readout` |
| [`discovery.py`](#discoverypy) | [discover](discover.md) | `segments` · `opportunity` |

Both accept `--json` before the command for machine-readable output. All examples below are real output from
the files in each skill's `examples/` folder.

## expstats.py

```bash
python3 skills/experiment/scripts/expstats.py <command> [options]
```

| Command | Station | Answers |
|---|---|---|
| [`size`](#size) | 6 | How many users per arm, and how many days? |
| [`mde`](#mde) | 6 | With the traffic we have, what is the smallest lift we could detect? |
| [`fpr`](#fpr) | 6, 8 | If this comes out significant, how likely is it a false positive? |
| [`srm`](#srm) | 7, 8 | Did randomisation split users the way we planned? |
| [`monitor`](#monitor) | 7 | Is the running test safe, and which G4 case is it? |
| [`readout`](#readout) | 8 | What is the decision, with what confidence? |

---

### size

Users per arm and run length for a planned test. Size on **triggered** users: the ones who reach the
change, not all traffic.

```console
$ expstats.py size --baseline 0.04 --mde-rel 0.05 --daily-eligible 6000
Users per arm (smallest arm): 154,304 · total: 308,608 (alpha 0.05, 0.05 per comparison, power 80%, 2 arms, split equal)
Run length: 52 days → plan 56 days (whole weeks)
```

| Option | Meaning |
|---|---|
| `--baseline` / `--mde-rel` | proportion metric: baseline rate and relative lift to detect |
| `--sd` / `--mde-abs` | mean metric: standard deviation and absolute difference to detect |
| `--alpha`, `--power` | defaults 0.05 and 0.80 |
| `--arms`, `--split` | more than two arms split alpha across comparisons; `--split 90,10` for unequal traffic |
| `--daily-eligible`, `--exposure` | turns the sample into days, rounded up to whole weeks |

### mde

The inverse of `size`: the smallest relative change this sample can detect.

```console
$ expstats.py mde --n-per-arm 31234 --baseline 0.05
Smallest detectable relative change (increase): 10.00%
```

### fpr

False positive risk: the chance that a significant result is not real, given how often ideas truly work.
`--win-rate` converts your team's observed win rate into that prior.

```console
$ expstats.py fpr --win-rate 0.2
False positive risk of a significant win: 9.7% (alpha 0.05, power 80%, 22.6% of ideas truly work)
```

### srm

Sample ratio mismatch: a chi-square test on assignment counts, flagged at p < 0.0005. A mismatch means the
result is invalid, whatever it says.

```console
$ expstats.py srm --counts control=100083,variant=92443
chi2 303.18, p 6.69e-68 → MISMATCH: do not read results; find the cause
```

`--weights control=9,variant=1` checks an intended unequal split.

### monitor

A safety report for a running test, one per look (D1, D3, D7, D14). It checks sample ratio, progress,
data quality and guardrails, and recommends a G4 case. **The primary metric stays hidden** until the planned
horizon, so nobody stops the test on a lucky day.

```console
$ expstats.py monitor examples/snapshot.csv --assigned control=31234,variant=31234 \
    --planned-n 154304 --planned-days 56 --day 7 --limits refund_rate=0.10
```

```markdown
## Monitor report, day 7

**Recommendation: Case 1: normal, keep running to plan.** No safety issue.

| Check | Result |
| --- | --- |
| Sample ratio | control 31,234 / variant 31,234; chi2 0.00, p 1.00e+00 → ok |
| Progress to planned sample | 20% |
| Day / planned days | 7 / 56 |
| Data quality | ok |

| Guardrail | Arm | Control | Arm | Change | p (harm) | Limit | Status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| refund_rate | variant | 0.009605 | 0.009925 | 3.33% | 0.3420 | 10% | ok |
| page_load_ms | variant | 1,200 | 1,204 | 0.33% | 0.0472 | - | ok |
```

The exit code is the case, so a scheduled job can alert on it:

| Exit | Case | Meaning |
|---|---|---|
| `0` | 1 | normal, keep running |
| `12` | 2 | fixable issue (data quality); fix and continue |
| `13` | 3 | sample ratio mismatch; pause and rerun |
| `14` | 4 | a guardrail is harmed (one-sided p < 0.01, or past its `--limits` stop limit); kill |
| `64` / `2` | – | bad input file / bad arguments |

`--show-primary` exists only for an interim look that was pre-registered in the plan.

### readout

The decision table for station 8: lift with confidence interval, Holm-corrected p-values, sample ratio,
achieved power, false positive risk and guardrails, ending in a recommended G5 case.

```console
$ expstats.py readout examples/snapshot.csv --assigned control=31234,variant=31234 --planned-n 31000 --win-rate 0.2
```

```markdown
## Readout: checkout_conversion (good = increase)

**Recommendation: Case 1.1.** Variant is the one significant winner with no guardrail harm: lock it and roll out.

| Arm | Control | Arm | Change (rel) | Diff, 95% CI per comparison | p (Holm) | Result |
| --- | --- | --- | --- | --- | --- | --- |
| variant | 0.04985 | 0.05372 | 7.77% | 0.003874 [0.0003987, 0.007349] | 0.0289 | WIN · above 5%: verify (Twyman) |

| Check | Result |
| --- | --- |
| Sample ratio | p 1.00e+00 → ok |
| Sample per arm | 31,234 of 31,000 planned (planned horizon) |
| Smallest effect this sample could detect (80% power) | 10.02% relative |
| False positive risk of a win | 10% if 23% of ideas truly work (a sensitivity estimate, not a fact) |

The observed lift is smaller than the effect this sample could reliably detect: the true effect is
probably smaller still (winner's curse). Expect less at rollout.
```

Before the planned sample is reached, `readout` refuses to recommend a decision unless the plan
pre-registered an interim boundary (`--z-boundary`).

#### Snapshot format

`monitor` and `readout` read one CSV row per metric and arm, cumulative:

```csv
metric,role,kind,arm,n,sum,sum_sq,direction
checkout_conversion,primary,proportion,control,31234,1557,,increase
checkout_conversion,primary,proportion,variant,31234,1678,,increase
refund_rate,guardrail,proportion,control,31234,300,,decrease
page_load_ms,guardrail,mean,control,31234,37480800,47790000000,decrease
```

| Column | Values |
|---|---|
| `role` | `primary` (exactly one), `secondary`, `guardrail` |
| `kind` | `proportion` (`sum` = successes) or `mean` (`sum` and `sum_sq` of the values) |
| `direction` | `increase` or `decrease`: the direction that is good for this metric |

---

## discovery.py

```bash
python3 skills/discover/scripts/discovery.py <segments|opportunity> <csv> [options]
```

### segments

Station 3: compares each segment with the rest of its dimension, Holm-corrected. Abnormal means
**different, not caused by**: it is a correlation to explain.

```console
$ discovery.py segments examples/segments.csv
```

| Dimension | Segment | Users | Share | Rate | Rest | Rel diff | p (Holm) | Signal |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| channel | organic | 60,000 | 54.1% | 5.10% | 4.09% | 24.7% | 0.0000 | ABNORMAL |
| channel | paid | 38,000 | 34.2% | 4.00% | 4.97% | -19.4% | 0.0000 | ABNORMAL |
| channel | referral | 13,000 | 11.7% | 4.35% | 4.67% | -7.0% | 0.0953 |  |
| platform | ios | 42,000 | 37.8% | 5.50% | 4.11% | 33.9% | 0.0000 | ABNORMAL |
| platform | android | 51,000 | 45.9% | 3.90% | 5.26% | -25.9% | 0.0000 | ABNORMAL |
| platform | web | 18,000 | 16.2% | 4.70% | 4.62% | 1.7% | 0.6511 |  |

Input: `dimension,segment,users,successes`.

### opportunity

Station 4: Ulwick's opportunity score, importance + max(importance − satisfaction, 0), from real survey
data. Without survey data the station labels its table `ASSUMPTION`.

```console
$ discovery.py opportunity examples/outcomes.csv
```

| Desired outcome | Segment | Importance | Satisfaction | Opportunity | Band |
| --- | --- | --- | --- | --- | --- |
| Know the total cost before paying |  | 8.9 | 4.1 | 13.7 | high opportunity |
| Pay without re-entering card details |  | 8.1 | 6.5 | 9.7 | appropriately served |
| Get the order confirmed instantly |  | 7.4 | 7.9 | 7.4 | overserved |
| Split a payment across two cards |  | 4.2 | 3.0 | 5.4 | appropriately served |

Input: `outcome,importance,satisfaction[,segment]`; `--scale pct` for 0–100 top-2-box percentages.

---

## Methods

| Topic | Method |
|---|---|
| Two proportions | pooled z-test; unpooled confidence interval |
| Means | Welch-style z-test from `n`, `sum`, `sum_sq` |
| Several arms or metrics | Holm correction; exactly one primary metric |
| Sample ratio | chi-square goodness of fit, flagged at p < 0.0005; "not assessable" when an expected count is below 5 |
| Interim looks | only with a pre-registered O'Brien–Fleming style boundary |
| False positive risk | (α/2)(1−prior) / ((α/2)(1−prior) + power·prior) |
| Surprising lifts | over 5% relative is flagged for verification (Twyman's law) |

Tested by unit tests in [`experiment/scripts/tests`](../skills/experiment/scripts/tests) and
[`discover/scripts/tests`](../skills/discover/scripts/tests), run in CI on Linux and macOS.
