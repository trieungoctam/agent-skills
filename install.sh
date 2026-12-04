#!/usr/bin/env bash
# Link this pack's skills into every coding-agent harness found on this machine.
#
#   ./install.sh              link for each installed harness
#   ./install.sh --dry-run    show what would change
#   ./install.sh --only codex,pi
#   ./install.sh --project DIR   link into DIR's project skill folders instead of your home
#   ./install.sh --uninstall  remove only the links this script made
#
# It only creates symlinks. An existing skill of the same name that is not ours is left alone and
# reported. Claude Code and Codex can also install the pack as a plugin (see README).
set -euo pipefail

PACK=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)
SKILLS=()
for d in "$PACK"/skills/*/; do [ -f "$d/SKILL.md" ] && SKILLS+=("$(basename "$d")"); done

DRY=0 UNINSTALL=0 ONLY="" PROJECT=""
while [ $# -gt 0 ]; do
  case "$1" in
    --dry-run) DRY=1 ;;
    --uninstall) UNINSTALL=1 ;;
    --only) ONLY=${2:?--only needs a list}; shift ;;
    --project) PROJECT=${2:?--project needs a directory}; shift ;;
    -h|--help) sed -n '2,13p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "install.sh: unknown option $1" >&2; exit 2 ;;
  esac
  shift
done

# kimi reads only the FIRST of these that exists, so follow the same rule.
kimi_dir() {
  local d
  for d in "$HOME/.config/agents/skills" "$HOME/.agents/skills" "$HOME/.kimi/skills" \
           "$HOME/.claude/skills" "$HOME/.codex/skills"; do
    [ -d "$d" ] && { echo "$d"; return; }
  done
  echo "$HOME/.agents/skills"
}

# harness -> user-level skill folder it reads (checked against each CLI's source or binary).
user_dir() {
  case "$1" in
    claude) echo "$HOME/.claude/skills" ;;
    codex|pi|omp|gemini|amp|agy) echo "$HOME/.agents/skills" ;;
    droid) echo "$HOME/.factory/skills" ;;
    cursor-agent) echo "$HOME/.cursor/skills" ;;
    opencode) echo "${XDG_CONFIG_HOME:-$HOME/.config}/opencode/skills" ;;
    kimi) kimi_dir ;;
  esac
}

# harness -> project-level skill folder.
project_dir() {
  case "$1" in
    claude) echo "$PROJECT/.claude/skills" ;;
    droid) echo "$PROJECT/.factory/skills" ;;
    cursor-agent) echo "$PROJECT/.cursor/skills" ;;
    opencode) echo "$PROJECT/.opencode/skills" ;;
    *) echo "$PROJECT/.agents/skills" ;;
  esac
}

HARNESSES=(claude codex droid pi omp gemini cursor-agent opencode amp agy kimi)
if [ -n "$ONLY" ]; then IFS=, read -r -a HARNESSES <<<"$ONLY"; fi
if [ -n "$PROJECT" ]; then PROJECT=$(cd "$PROJECT" && pwd -P); fi

declare -a TARGETS=()
for h in "${HARNESSES[@]}"; do
  if [ -z "$ONLY" ] && ! command -v "$h" >/dev/null 2>&1; then continue; fi
  if [ -n "$PROJECT" ]; then t=$(project_dir "$h"); else t=$(user_dir "$h"); fi
  [ -n "$t" ] || { echo "install.sh: unknown harness $h" >&2; exit 2; }
  seen=0
  for i in "${!TARGETS[@]}"; do
    if [ "${TARGETS[$i]%%|*}" = "$t" ]; then TARGETS[i]="${TARGETS[$i]},$h"; seen=1; fi
  done
  [ $seen = 1 ] || TARGETS+=("$t|$h")
done
[ ${#TARGETS[@]} -gt 0 ] || { echo "install.sh: no supported harness found on PATH" >&2; exit 1; }

run() { if [ $DRY = 1 ]; then echo "  would: $*"; else "$@"; fi; }
conflicts=0
for entry in "${TARGETS[@]}"; do
  dir=${entry%%|*} who=${entry#*|}
  echo "$dir  ($who)"
  for s in "${SKILLS[@]}"; do
    link="$dir/$s" src="$PACK/skills/$s"
    if [ $UNINSTALL = 1 ]; then
      if [ -L "$link" ] && [ "$(readlink "$link")" = "$src" ]; then run rm "$link"; echo "  removed $s"; fi
      continue
    fi
    if [ -L "$link" ] && [ "$(readlink "$link")" = "$src" ]; then
      echo "  ok      $s"
    elif [ -e "$link" ] || [ -L "$link" ]; then
      echo "  skipped $s: $link already exists and is not this pack's; move it away to use this one"
      conflicts=$((conflicts + 1))
    else
      run mkdir -p "$dir"
      run ln -s "$src" "$link"
      [ $DRY = 1 ] || echo "  linked  $s"
    fi
  done
done
if [ $conflicts -gt 0 ]; then
  echo "$conflicts skill(s) skipped because another skill of the same name is installed." >&2
  exit 3
fi
