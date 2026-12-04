# Readout: <experiment>

Date: <date> · Plan: 06-experiment.md · Analyst: <agent> · Critic: <done/findings>

## Recommendation
Case <1.1 | 1.2 | 2.1 | 2.2 | 3>: <one line>. Confidence: <high/medium/low> because <...>.

## Design
Unit, split, dates, sample per arm (planned vs actual), primary metric and window.

## Results
<paste expstats.py readout output: primary with CI, detectable effect, SRM, FPR, guardrails, secondaries>

## Data quality and context
<Case 2 fixes during run, incidents, bots, novelty trend>

## Pre-registered segments
<only those in the plan; anything else → "new hypotheses">

## Gate G5
Human decision: ____ (by, date, reason)
