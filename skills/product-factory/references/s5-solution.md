# Station 5: Growth Tool (PRD Draft 2, prototype, usability)

Goal: a solution for the chosen outcome, checked with users before any production build.

## Steps
1. **Options**: 3 or more solution ideas for the outcome, including one that is cheap (copy, default,
   reorder). Compare on expected lever impact, effort, risk.
2. **PRD Draft 2**: add Solution, User flow, Scope (in/out), Success metric = lever, Guardrails, Tracking
   (events and properties) to `templates/prd.md`.
3. **Prototype**: lowest fidelity that answers the risk. Clickable mock or a vibe-coded throwaway is fine;
   it is not the production build. Note what it fakes.
4. **Usability test**: 5 users from the target segment per round. Tasks tied to the job map.
   UX metrics: task success rate, time on task, error count, SEQ (1-7 ease) per task. Record findings
   with severity (blocker / major / minor). Fix blockers and retest before station 6.
5. **Build handoff**: write one issue from `templates/build-issue.md` for skill `factory` (Acceptance,
   Validation, Write scope). Acceptance always includes: behind a feature flag defaulting off,
   events from the tracking plan fire with properties, control path unchanged.

## Frequentist or Bayesian
Decide here, before data, and write it in PRD Draft 2. Default **frequentist fixed-horizon** with the
script. Bayesian only if the team platform supports it and the human asks; it does not fix low power.

## Exit checklist
- [ ] Options compared; choice justified.
- [ ] Usability round done, no open blockers.
- [ ] Tracking plan: event names, properties, which metric each feeds.
- [ ] Build issue created and linked in `ticket.md`.
