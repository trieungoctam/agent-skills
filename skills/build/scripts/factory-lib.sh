# shellcheck shell=bash
# Sourced by factory-* scripts. Not executable on its own.
die() { echo "$(basename "$0"): $*" >&2; exit 2; }

# Branch prefixes that mark agent work, as an extended regex alternation.
# Default: every agent agent-run knows. Override to narrow or extend.
FACTORY_AGENTS=${FACTORY_AGENTS:-droid|claude|codex|pi|omp|gemini|cursor-agent|opencode|agy|kimi|amp}

# owner/repo of `origin` in the git repo at $1. gh always gets -R: with an `upstream`
# remote, gh would otherwise pick the upstream repository.
# FACTORY_REPO=owner/repo overrides it, for remotes behind an SSH host alias or a local mirror.
origin_repo() {
  if [ -n "${FACTORY_REPO:-}" ]; then printf '%s' "$FACTORY_REPO"; return; fi
  local url
  url=$(git -C "$1" remote get-url origin 2>/dev/null) || die "no origin remote in $1"
  url=$(printf '%s' "$url" | sed -E 's#^(git@|ssh://git@|https://)github\.com[:/]##; s#\.git$##')
  [[ $url == */* ]] || die "origin is not a GitHub repo: $url"
  printf '%s' "$url"
}

default_branch() { gh repo view "$1" --json defaultBranchRef -q .defaultBranchRef.name; }

# Main checkout of the repo that contains $1 (works from a linked worktree too).
main_checkout() {
  local common
  common=$(cd "$1" && cd "$(git rev-parse --git-common-dir)" && pwd -P) || die "$1 is not a git repo"
  dirname "$common"
}

# ---------------------------------------------------------------- scheduled lanes (tick, pickup, chore, stats)

# Where scheduled runs keep switches, reports and logs.
FACTORY_STATE_DIR=${FACTORY_STATE_DIR:-${XDG_STATE_HOME:-$HOME/.local/state}/product-factory}
# Queue limits from skill build: agent PRs ready for a person (review queue) and drafts in flight.
FACTORY_MAX_REVIEW=${FACTORY_MAX_REVIEW:-5}
FACTORY_MAX_INFLIGHT=${FACTORY_MAX_INFLIGHT:-3}
# Skip unattended runs when the agent's usage window is this full (percent; Codex reports it locally).
FACTORY_MAX_QUOTA=${FACTORY_MAX_QUOTA:-90}

# macOS has no coreutils `timeout`; perl's alarm stops the command after $1 seconds.
tmo() { local s=$1; shift; perl -e 'alarm shift @ARGV; exec @ARGV or die "exec: $!"' "$s" "$@"; }

# queue_counts <owner/repo> -> "<ready> <draft>": open agent PRs waiting for a person, and in flight.
queue_counts() {
  gh pr list -R "$1" --state open --limit 100 --json headRefName,isDraft |
    jq -r --arg re "^($FACTORY_AGENTS)/" \
      '[.[] | select(.headRefName | test($re))] | "\(map(select(.isDraft|not))|length) \(map(select(.isDraft))|length)"'
}

# codex_quota -> percent of the current Codex usage window, or nothing when unknown.
codex_quota() {
  local f
  f=$(find "${CODEX_HOME:-$HOME/.codex}/sessions" -name 'rollout-*.jsonl' -mtime -2 -print0 2>/dev/null |
      xargs -0 ls -t 2>/dev/null | head -1)
  [ -n "$f" ] || return 0
  jq -r 'select(.payload.type=="token_count" and .payload.rate_limits) | .payload.rate_limits.primary.used_percent' \
    "$f" 2>/dev/null | tail -1
}

# lane_gates <owner/repo> <switch-name>: print a reason and return 1 when a scheduled run must skip.
lane_gates() {
  local repo=$1 name=$2 counts ready draft used
  if [ -e "$FACTORY_STATE_DIR/$name.disabled" ]; then echo "switched off: $FACTORY_STATE_DIR/$name.disabled"; return 1; fi
  counts=$(queue_counts "$repo") || { echo "gh failed"; return 1; }
  read -r ready draft <<<"$counts"
  if [ "$ready" -ge "$FACTORY_MAX_REVIEW" ]; then echo "review queue full: $ready agent PRs wait for a person (max $FACTORY_MAX_REVIEW)"; return 1; fi
  if [ "$draft" -ge "$FACTORY_MAX_INFLIGHT" ]; then echo "$draft agent PRs already in flight (max $FACTORY_MAX_INFLIGHT)"; return 1; fi
  used=$(codex_quota)
  if [ -n "$used" ] && [ "${used%.*}" -ge "$FACTORY_MAX_QUOTA" ]; then echo "Codex usage at $used% (max $FACTORY_MAX_QUOTA%)"; return 1; fi
  return 0
}

# usage_limited <text>: true when an agent's output says it ran out of its usage window.
usage_limited() { grep -qiE "hit your [^ ]* ?limit|usage limit|rate limit reached|quota exceeded" <<<"$1"; }
