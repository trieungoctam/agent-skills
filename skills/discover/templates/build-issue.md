## Goal
<Build the variant for experiment <name> (product ticket <KEY>): one or two sentences.>

## Acceptance
- [ ] Variant behind flag `<flag>`, default off; control path unchanged when off.
- [ ] Events fire with properties per tracking plan: <event list>.
- [ ] <behaviour of the variant, from PRD Draft 2>
- [ ] Kill switch turns the variant off without deploy.

## Validation
- `<test command>` passes.
- `<script or manual step>` shows each event in the staging analytics with its properties.

## Write scope
- Allowed: `<paths>`
- Out of scope: experiment analysis, rollout, metric definitions.

Repo: <owner/repo> · Size: S | M | L · Product ticket: <path to ticket folder>
