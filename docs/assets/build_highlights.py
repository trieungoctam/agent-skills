#!/usr/bin/env python3
"""Draw docs/assets/build-light.svg and build-dark.svg: what makes skill build safe to leave running.

    python3 docs/assets/build_highlights.py

Standard library only; shares the palette and drawing helpers of flow.py. Every claim on a card names the
script, flag or rule that enforces it, so the picture cannot promise more than the code does.
"""
from __future__ import annotations

from pathlib import Path
from xml.sax.saxutils import escape

from flow import FONT, THEMES, Svg

W, H = 1720, 1090
CHAR13 = 7.2   # rough width of one 13 px character
MONO11 = 6.9   # rough width of one 11 px monospace character

STATS = [
    ("11", "coding agents behind one command"),
    ("1 : 1", "issue, worktree, branch and PR"),
    ("2", "model families on every change"),
    ("0", "merges by an agent, ever"),
]

# (category, title, description lines, proof: the script, flag or rule behind the claim)
CARDS = [
    ("agents", "Any agent you already have", ["Droid, Claude Code, Codex, pi, omp, Gemini and", "more write or review through one runner."],
     "agent-run --list · --pick work · --doctor"),
    ("isolation", "One issue, one worktree", ["Each worker gets its own checkout and branch.", "Your main checkout is never touched."],
     "factory-start → <repo>.wt/<key>"),
    ("quality", "Proof, not promises", ["The foreman reruns every Validation command;", "the worker's report is not evidence."],
     "git diff · Validation · factory-ship"),
    ("quality", "Cross-model review", ["Another model family reviews the diff alone,", "never the writer's own assessment."],
     "agent-run auto read --writer droid"),
    ("people", "People merge", ["Agents never merge, push to the default", "branch, force push or skip hooks."],
     "ruleset · no --no-verify · no force"),
    ("people", "Bounded rework", ["Gaps, BLOCK and red CI go back to the coder,", "two rounds each, then a person decides."],
     "max 2 review rounds · max 2 CI rounds"),
    ("safety", "Safe by default", ["Agents that run shell without an OS sandbox", "are refused until you opt in per machine."],
     "AGENT_RUN_ALLOW_UNSANDBOXED=droid"),
    ("safety", "Nothing secret ships", ["Shipping refuses .env files and tool output,", "and agents never need production secrets."],
     "factory-ship: no .env, no tool output"),
    ("automation", "Runs on a schedule", ["Hourly sync, a nightly chore lane, and pickup", "of Ready issues once you switch it on."],
     "factory-tick · factory-chore · pickup"),
    ("automation", "Never piles work on you", ["Lanes pause when your review queue is full,", "drafts pile up or quota runs low."],
     "≤ 5 waiting · ≤ 3 drafts · quota < 90%"),
    ("visibility", "Linear stays in sync", ["One workpad comment per issue; the PR says", "Fixes KEY, so statuses move on their own."],
     "label agent/<writer> · PR linked"),
    ("visibility", "Measured, not assumed", ["PRs per agent, hours to merge and rework,", "so you know when to trust more automation."],
     "factory-stats <repo> [days]"),
]

# The tools build runs on, grouped by what they do.
TOOLS = [
    ("Coding agents", ["Droid", "Claude Code", "Codex", "pi", "omp", "Gemini CLI", "Cursor", "OpenCode",
                       "Antigravity", "Kimi", "Amp"]),
    ("Repo and review", ["git worktrees", "GitHub CLI (gh)", "pull requests", "GitHub Actions CI", "rulesets",
                         "jq"]),
    ("Tracker", ["Linear MCP", "linear.py (standard library)", "Linear GitHub integration"]),
    ("Runtime and schedule", ["bash", "Python 3.9+ standard library", "launchd", "cron", "CI schedule",
                              "shellcheck"]),
]

CATEGORY = {"agents": "discover", "isolation": "build", "quality": "experiment", "people": "gate",
            "safety": "warn", "automation": "build", "visibility": "discover"}


def draw(theme: str) -> str:
    t = THEMES[theme]
    s = Svg(t)
    s.add(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
          'aria-label="Why skill build is different: any coding agent through one runner, one worktree per issue, '
          'proof by rerunning validation, review by another model family, people merge, bounded rework, safe by '
          'default, no secrets shipped, scheduled lanes with queue limits, Linear in sync, and factory numbers.">')
    s.add(f'<rect width="{W}" height="{H}" rx="24" fill="{t["bg"]}"/>')
    s.text(W / 2, 52, "Why build is different", 26, "ink", 700)
    s.text(W / 2, 80, "Every safety property below is enforced by a script, a flag or a rule, not by trusting "
           "the agent.", 14, "muted")

    # ---------------------------------------------------------------- stats
    sw, sy = (W - 80 - 3 * 20) / 4, 110
    for i, (big, small) in enumerate(STATS):
        x = 40 + i * (sw + 20)
        s.add(f'<rect x="{x:.0f}" y="{sy}" width="{sw:.0f}" height="110" rx="14" fill="{t["card"]}" '
              f'stroke="{t["frame"]}"/>')
        s.text(x + sw / 2, sy + 58, big, 40, "build", 750)
        s.text(x + sw / 2, sy + 88, small, 14, "muted")

    # ---------------------------------------------------------------- cards
    cw, ch, gy = (W - 80 - 3 * 20) / 4, 176, 250
    for i, (cat, title, lines, proof) in enumerate(CARDS):
        x, y = 40 + (i % 4) * (cw + 20), gy + (i // 4) * (ch + 20)
        color = CATEGORY[cat]
        s.add(f'<rect x="{x:.0f}" y="{y}" width="{cw:.0f}" height="{ch}" rx="14" fill="{t["card"]}" '
              f'stroke="{t["frame"]}"/>')
        s.add(f'<rect x="{x:.0f}" y="{y}" width="6" height="{ch}" rx="3" fill="{t[color]}"/>')
        chip_w = len(cat) * 7 + 20
        s.add(f'<rect x="{x + 22:.0f}" y="{y + 18}" width="{chip_w}" height="20" rx="10" fill="none" '
              f'stroke="{t[color]}" stroke-width="1.3"/>')
        s.text(x + 22 + chip_w / 2, y + 32, cat, 11, color, 650, mono=True)
        s.text(x + 22, y + 66, title, 17, "ink", 700, "start")
        for j, line in enumerate(lines):
            assert len(line) * CHAR13 + 40 <= cw, f"card text too wide: {line!r}"
            s.add(f'<text x="{x + 22:.0f}" y="{y + 92 + 19 * j}" font-family="{FONT}" font-size="13" '
                  f'fill="{t["muted"]}">{escape(line)}</text>')
        assert len(proof) * MONO11 + 56 <= cw, f"proof too wide: {proof!r}"
        s.add(f'<rect x="{x + 16:.0f}" y="{y + ch - 40}" width="{cw - 32:.0f}" height="26" rx="7" '
              f'fill="{t["bg"]}" stroke="{t["frame"]}"/>')
        s.text(x + 28, y + ch - 23, proof, 11, "ink", 500, "start", mono=True)

    # ---------------------------------------------------------------- tools
    ty = gy + 3 * (ch + 20) + 4
    s.add(f'<rect x="40" y="{ty}" width="{W - 80}" height="200" rx="14" fill="{t["card"]}" stroke="{t["frame"]}"/>')
    s.text(62, ty + 30, "Tools it runs on", 17, "ink", 700, "start")
    s.text(232, ty + 30, "nothing to install beyond the CLIs you already use", 13, "muted", 400, "start")
    for r, (group, names) in enumerate(TOOLS):
        yy = ty + 66 + r * 36
        s.text(62, yy + 4, group, 13, "muted", 650, "start")
        x = 262
        for name in names:
            w = len(name) * 7 + 26
            s.add(f'<rect x="{x:.0f}" y="{yy - 13}" width="{w:.0f}" height="26" rx="13" fill="{t["bg"]}" '
                  f'stroke="{t["frame"]}"/>')
            s.text(x + w / 2, yy + 5, name, 12, "ink", 550)
            x += w + 10
        assert x <= W - 50, f"tool row too wide: {group}"

    s.text(W / 2, H - 22, "skill build · scripts in skills/build/scripts · agents through skill handoff (agent-run)",
           12, "faint", 400, mono=True)
    s.add("</svg>")
    return "\n".join(s.out) + "\n"


def main() -> None:
    here = Path(__file__).resolve().parent
    for theme in THEMES:
        (here / f"build-{theme}.svg").write_text(draw(theme), encoding="utf-8")
        print(f"wrote {here / f'build-{theme}.svg'}")


if __name__ == "__main__":
    main()
