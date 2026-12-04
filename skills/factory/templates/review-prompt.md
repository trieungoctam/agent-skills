Review this change as an independent reviewer; you did not write it. Read-only: do not edit files.
Reply in <language>.

Issue <KEY>: <title>
Worktree: <path> · Diff: `git diff origin/<default>...HEAD`

## Acceptance
<from the issue>

## Validation the writer claims
<commands + results>

Check, in order: (1) every Acceptance item is actually met by the code; (2) correctness and edge cases;
(3) tests prove the behaviour and were not weakened; (4) scope: nothing outside the write scope;
(5) security and secrets; (6) fit with AGENTS.md invariants.
Output: verdict `BLOCK` or `PASS` on the first line, then findings as `file:line — problem — fix`,
blocking findings first. BLOCK only for real defects, not style.
