# Changelog

All notable changes are listed here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)
and versions follow [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.1.0]

### Added
- `product-factory`: 8-station growth loop with human gates G1–G5 and `expstats.py` (sample size, MDE,
  SRM, sequential monitoring, readout with Holm correction, false positive risk, opportunity scores).
- `factory`: software factory for tracker issues: worktree per issue, draft PR, cross-model review;
  agents never merge.
- `handoff`: `agent-run` hands work to any installed coding agent (Droid, Claude Code, Codex, pi, omp,
  Gemini, Cursor, OpenCode, Antigravity, Kimi, Amp, or one added in config), with health checks,
  fallback, a sandbox gate for agents that run shell unsandboxed, and reviewer choice by model family.
- Claude Code plugin and marketplace manifests; Codex installs the same plugin.
- `install.sh` links the skills for every installed harness (Claude Code, Codex, Droid, pi, omp,
  Gemini, Cursor, OpenCode, Amp, Antigravity, Kimi), or for one project.
- Trigger evals (`tools/trigger_eval.py`) and skill lint (`tools/check_skills.py`).
- CI on Linux (Python 3.12, 3.13) and macOS system Python, with shellcheck.
