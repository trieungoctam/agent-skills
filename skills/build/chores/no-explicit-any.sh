# Chore "no-explicit-any" for factory-chore (sourced). For pnpm + Biome + Turborepo monorepos.
# Ratchet: each run cleans one app/package of explicit `any` and turns suspicious/noExplicitAny on
# for that directory through a biome.json override, so the count can only go down.

CHORE_SLUG=no-explicit-any

# chore_target <worktree> -> "<dir> <count>" for the dir (apps/x, packages/y) with the fewest
# explicit-any diagnostics, or nothing when the repo is clean.
chore_target() {
  (cd "$1" && pnpm exec biome lint --only=suspicious/noExplicitAny --reporter=json . 2>/dev/null) |
    jq -r '[.diagnostics[] | select(.category == "lint/suspicious/noExplicitAny")
            | .location.path | split("/")[0:2] | join("/")]
           | group_by(.) | map({dir: .[0], n: length}) | sort_by(.n) | first // empty | "\(.dir) \(.n)"'
}

chore_title() { echo "refactor($(basename "$1")): replace explicit any with precise types"; }

chore_review_rules() { echo "No 'as any', no biome-ignore; only $1 and the overrides section of biome.json may change."; }

# chore_verify <worktree> <dir>: deterministic gate the foreman runs before shipping.
chore_verify() {
  local wt=$1 dir=$2
  (cd "$wt" &&
    left=$(pnpm exec biome lint --only=suspicious/noExplicitAny --reporter=json "$dir" 2>/dev/null |
           jq '[.diagnostics[] | select(.category == "lint/suspicious/noExplicitAny")] | length') &&
    echo "explicit any left in $dir: $left" && [ "$left" -eq 0 ] &&
    ! git diff -U0 | grep -E '^\+.*(biome-ignore|as any\b|: any\b)' &&
    # The override must match only TS sources: an override with a `linter` block re-enables
    # linting for every file it matches (CSS lint came back once that way).
    jq -e --arg d "$dir" '[.overrides[]? | (.includes // .include // []) as $inc
           | select($inc | map(startswith($d)) | any)
           | select($inc | all(test("\\.(ts|tsx)$")))
           | .linter.rules.suspicious.noExplicitAny] | any(. == "error")' biome.json >/dev/null &&
    echo "override noExplicitAny=error for $dir (TS only): ok" &&
    pnpm run lint && pnpm exec turbo check-types --force && pnpm run test)
}

# chore_prompt <worktree> <dir> <count> <key>
chore_prompt() {
  local wt=$1 dir=$2 n=$3 key=$4
  cat <<EOF
You are a software-factory worker (skill \`build\`, section "Worker"), running the chore lane.
Code and comments in English.

Chore: ${key} — remove explicit \`any\` from \`${dir}\` (${n} occurrences)
Worktree: ${wt}. Dependencies, hooks and WASM are set up.

## Goal
Replace every explicit \`any\` in \`${dir}\` with a precise type, then lock the directory with a Biome override
so new \`any\` cannot come back. Behaviour must not change.

## Plan
1. List them: \`pnpm exec biome lint --only=suspicious/noExplicitAny ${dir}\`.
2. For each, use the real type (imported or declared), a generic, or \`unknown\` plus narrowing.
   Never \`as any\`, \`// biome-ignore\`, \`@ts-ignore\`/\`@ts-expect-error\`, or widening a public signature to dodge the rule.
3. In biome.json add one entry to \`overrides\` (create the array if missing):
   \`{ "includes": ["${dir}/**/*.ts", "${dir}/**/*.tsx"], "linter": { "rules": { "suspicious": { "noExplicitAny": "error" } } } }\`
   Only .ts/.tsx patterns: a broader pattern re-enables lint for CSS/JSON files the base config turns off.
4. Run Validation.

## Validation (run all, report command → result)
- \`pnpm exec biome lint --only=suspicious/noExplicitAny ${dir}\` → no diagnostics
- \`pnpm run lint\` → exit 0
- \`pnpm exec turbo check-types --force\` → exit 0
- \`pnpm run test\` → exit 0

## Write scope
Allowed: files under \`${dir}/\`, and the \`overrides\` section of biome.json. Nothing else.
If a fix needs a change outside \`${dir}\` (for example a shared type in another package), stop and say so.

## Finish
Do not commit, push or open a PR; leave changes uncommitted.
Final message = report: Result · Files changed · Validation · Proposed commit title · Deviations from plan · Out of scope · Uncertain.
EOF
}
