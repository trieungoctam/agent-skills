# Station 3: Growth Segmentation

Goal: find where the lever is weak or strong, and turn the gap into a cause hypothesis.

## Required inputs
- Lever metric split by dimensions: platform, country, acquisition channel, plan, tenure, device, new vs
  returning, and any behavioural segment the team uses. CSV `dimension,segment,users,successes`.

## Basic and advanced segments
- **Basic**: one dimension at a time (who, where, when, from which channel).
- **Advanced**: behavioural or crossed segments (power users, users who did X in week 1, platform × country).
  Cross only when a basic split already shows a gap; crossing everything finds noise.

## Abnormal signals
```bash
python3 scripts/discovery.py segments segments.csv
```
Each segment is tested against the rest of its dimension, Holm-corrected within the dimension. Each
dimension must be a partition (every user in exactly one segment); overlapping behavioural groups need
their own true complement as a separate dimension. Scanning many dimensions is exploration: `ABNORMAL`
is a lead, not a finding.
`ABNORMAL` = statistically different and worth explaining. Also check: sudden changes over time
(release, tracking change, outage, campaign), segments too small to matter (< 5% share).

## Correlation vs. causality
For every abnormal signal write:
- **Observation** (the number).
- **Alternative explanations**: mix shift, selection (who chooses the segment), tracking bug, seasonality,
  reverse causation.
- **Cause hypothesis**: "Because <mechanism>, <segment> <does/doesn't> <behaviour>".
- **How to test it**: qualitative (interviews, session recordings) in station 4, or an experiment in 6.
A segment difference is never stated as a cause in this station.

## Exit checklist
- [ ] Script output pasted with command.
- [ ] Top 1-3 abnormal segments explained with alternatives.
- [ ] Target segment chosen with its size (users per day reaching the lever).
- [ ] Tracking bugs ruled out or listed.
