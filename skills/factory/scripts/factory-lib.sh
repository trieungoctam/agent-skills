# shellcheck shell=bash
# Sourced by factory-* scripts. Not executable on its own.
die() { echo "$(basename "$0"): $*" >&2; exit 2; }

# Branch prefixes that mark agent work, as an extended regex alternation.
# Default: every agent agent-run knows. Override to narrow or extend.
FACTORY_AGENTS=${FACTORY_AGENTS:-droid|claude|codex|pi|omp|gemini|cursor-agent|opencode|agy|kimi|amp}

# owner/repo of `origin` in the git repo at $1. gh always gets -R: with an `upstream`
# remote, gh would otherwise pick the upstream repository.
origin_repo() {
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
