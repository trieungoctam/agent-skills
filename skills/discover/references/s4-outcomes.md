# Station 4: Growth Outcome (JTBD, Job Map, Opportunity)

Goal: understand the job the target segment is trying to get done and find the underserved outcome.

## Required inputs
- Target segment from station 3. Interview notes, support tickets, reviews, recordings. For scores: a survey
  of the segment rating importance and satisfaction per desired outcome.

## Job statement
`When <situation>, I want to <job>, so I can <outcome>.` Job is solution-free (no product names).

## Job map (Ulwick, 8 steps)
Define → Locate → Prepare → Confirm → Execute → Monitor → Modify → Conclude. Per step: what the user does,
where it breaks today (with evidence id).

## Desired outcomes
Write 10-30 outcome statements: `Minimize the <time/likelihood/effort> of <object> when <context>`.
One variable each, measurable, solution-free.

## Opportunity score
Survey: importance and satisfaction per outcome (0-10 average, or % rating 4-5 on a 5-point scale).
```bash
python3 scripts/discovery.py opportunity outcomes.csv            # 0-10 averages
python3 scripts/discovery.py opportunity outcomes.csv --scale pct # top-2-box %
```
`Opportunity = Importance + max(Importance − Satisfaction, 0)`. Above 15 extreme, 12-15 high, 10-12 solid,
below 10 served, satisfaction above importance = overserved (room to simplify or cut cost).
Report n per segment; under 30 respondents, label scores as directional.

## Underserved needs
Pick 1-3 outcomes: high opportunity, in the target segment, and linked to the lever from station 2
(say how moving this outcome moves the lever).

## Exit checklist
- [ ] Job statement and job map with evidence ids.
- [ ] Outcome statements follow the format.
- [ ] Scores from real responses with n, or marked `ASSUMPTION`.
- [ ] Chosen outcome linked to the lever.

**Gate G2**: human confirms the underserved outcome, sends back to station 3, or drops.
