# Gates, cases and loops

Gates are hard stops. The agent writes a recommendation block and waits:

```markdown
### Gate G<n> · <date>
Recommendation: <option> — <one-line reason>
Evidence: <files/sections>
Risks if wrong: <...>
Human decision: ____  (by: ____, date: ____, reason: ____)
```
Then copy the decision into the gate log of `ticket.md`.

## Flow
Stations 1–5 and G1, G2 run in skill `discover`; stations 6–8 and G3–G5 here.
```
1 Objective → 2 Lever ─G1→ 3 Segments → 4 Outcomes ─G2→ 5 Solution (build via skill build) → 6 Setup ─G3→ 7 Monitor ⟲G4 → 8 Decision ─G5
G1 rework → 1 or 2        G2 back → 3        G3 not enough → 6
G4: 1, 2 → stay 7 · 3 → 6 · 4.1 → 6 · 4.2 → new ticket at 2 or 3
G5: 1.1 roll out · 1.2 follow-up test → roll out · 2.1 new run → 1 or 2.2 · 2.2 keep control/variant · 3 new ticket (root cause)
Learning: Case 1, 2 → station 1 or 2 · Case 3 → station 1
```

## Rules
- A gate skipped is a defect. If the human says "just do it", record "Human decision: skip gate" with name.
- Loops back keep earlier files; add a dated section, do not overwrite history.
- Max two rework loops through the same gate (G1-G3, or G4 Case 3 reruns) before the agent recommends
  dropping or splitting the ticket. Regular monitor looks at G4 do not count.
- Each gate entry names the files and run number it decided on.
