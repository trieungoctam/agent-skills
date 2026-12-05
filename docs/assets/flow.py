#!/usr/bin/env python3
"""Draw docs/assets/flow-light.svg and flow-dark.svg: the whole growth loop, station by station.

    python3 docs/assets/flow.py

Standard library only. Edit the layout here, never the SVG files by hand.
"""
from __future__ import annotations

from pathlib import Path
from typing import List, Optional, Sequence, Tuple
from xml.sax.saxutils import escape

W = 1720
D = 559                # how far the experiment block sits below its original place
H = 1640 + D
FONT = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"

THEMES = {
    "light": {
        "bg": "#f8fafc", "frame": "#cbd5e1", "card": "#ffffff", "ink": "#0f172a", "muted": "#475569",
        "faint": "#94a3b8", "line": "#64748b", "gate": "#2563eb", "gate_bg": "#eff6ff",
        "warn": "#b45309", "warn_bg": "#fef3c7", "learn": "#d97706", "chip": "#0f172a", "chip_ink": "#f8fafc",
        "discover": "#6366f1", "build": "#10b981", "experiment": "#0ea5e9",
        "band_discover": "#eef2ff", "band_build": "#ecfdf5", "band_experiment": "#f0f9ff",
    },
    "dark": {
        "bg": "#0b1120", "frame": "#334155", "card": "#111827", "ink": "#f1f5f9", "muted": "#94a3b8",
        "faint": "#64748b", "line": "#94a3b8", "gate": "#60a5fa", "gate_bg": "#0f1e3d",
        "warn": "#fbbf24", "warn_bg": "#2a1f08", "learn": "#f59e0b", "chip": "#f1f5f9", "chip_ink": "#0b1120",
        "discover": "#818cf8", "build": "#34d399", "experiment": "#38bdf8",
        "band_discover": "#131a33", "band_build": "#0d211c", "band_experiment": "#0c1d2b",
    },
}

CHAR = 6.6  # rough width of one 12 px character, to catch text that would overflow a box


class Svg:
    def __init__(self, t: dict):
        self.t, self.out = t, []

    def add(self, s: str) -> None:
        self.out.append(s)

    def text(self, x: float, y: float, s: str, size: int = 12, color: str = "ink", weight: int = 400,
             anchor: str = "middle", mono: bool = False, italic: bool = False) -> None:
        fam = MONO if mono else FONT
        style = ' font-style="italic"' if italic else ""
        self.add(f'<text x="{x:.0f}" y="{y:.0f}" font-family="{fam}" font-size="{size}" font-weight="{weight}" '
                 f'fill="{self.t[color]}" text-anchor="{anchor}"{style}>{escape(s)}</text>')

    def box(self, x: float, y: float, w: float, h: float, title: str, lines: Sequence[str] = (),
            foot: str = "", kind: str = "card", tag: str = "", tag_color: str = "") -> None:
        fill, stroke = {"card": ("card", "frame"), "gate": ("gate_bg", "gate"),
                        "warn": ("warn_bg", "warn"), "plain": ("card", "faint")}[kind]
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{self.t[fill]}" '
                 f'stroke="{self.t[stroke]}" stroke-width="{1.6 if kind != "plain" else 1.2}"/>')
        if tag:
            self.add(f'<rect x="{x}" y="{y}" width="{w}" height="5" rx="2" fill="{self.t[tag_color]}"/>')
        cx = x + w / 2
        for s in [title, *lines]:
            need = len(s) * CHAR + 20
            assert need <= w + 6, f"text too wide for its box ({need:.0f} > {w}): {s!r}"
        self.text(cx, y + 25, title, 14, "warn" if kind == "warn" else "ink", 650)
        for i, s in enumerate(lines):
            self.text(cx, y + 45 + 16 * i, s, 12, "muted")
        if foot:
            self.text(cx, y + h - 11, foot, 11, "faint", mono=True)

    def diamond(self, cx: float, cy: float, w: float, h: float, lines: Sequence[str], label: str = "") -> None:
        pts = f"{cx},{cy - h / 2} {cx + w / 2},{cy} {cx},{cy + h / 2} {cx - w / 2},{cy}"
        self.add(f'<polygon points="{pts}" fill="{self.t["gate_bg"]}" stroke="{self.t["gate"]}" stroke-width="1.6"/>')
        for i, line in enumerate(lines):
            room = w * (1 - abs(cy - 8 * (len(lines) - 1) + 16 * i - cy) / (h / 2)) - 8
            assert len(line) * CHAR <= room or not line, f"text too wide for its diamond: {line!r}"
        top = cy - 8 * (len(lines) - 1) + 4
        for i, s in enumerate(lines):
            self.text(cx, top + 16 * i, s, 12 if i else 13, "gate", 650 if i == 0 else 500)
        if label:
            self.text(cx, cy - h / 2 - 8, label, 11, "gate", 650)

    def path(self, pts: Sequence[Tuple[float, float]], color: str = "line", dashed: bool = False,
             arrow: bool = True, label: str = "", at: Optional[Tuple[float, float]] = None,
             anchor: str = "middle", label_color: str = "", width: float = 1.6) -> None:
        d = " ".join(f"{'M' if i == 0 else 'L'}{x:.0f},{y:.0f}" for i, (x, y) in enumerate(pts))
        dash = ' stroke-dasharray="7 5"' if dashed else ""
        mark = f' marker-end="url(#a-{color})"' if arrow else ""
        self.add(f'<path d="{d}" fill="none" stroke="{self.t[color]}" stroke-width="{width}" '
                 f'stroke-linejoin="round"{dash}{mark}/>')
        if label and at:
            self.text(at[0], at[1], label, 11, label_color or color, 600, anchor, mono=True)

    def chip(self, cx: float, cy: float, s: str) -> None:
        w = len(s) * 7 + 22
        self.add(f'<rect x="{cx - w / 2:.0f}" y="{cy - 11:.0f}" width="{w:.0f}" height="22" rx="11" '
                 f'fill="{self.t["chip"]}"/>')
        self.text(cx, cy + 4, s, 11, "chip_ink", 600, mono=True)

    def pill(self, cx: float, cy: float, s: str, color: str = "build") -> None:
        w = len(s) * 6.8 + 18
        self.add(f'<rect x="{cx - w / 2:.0f}" y="{cy - 10:.0f}" width="{w:.0f}" height="20" rx="10" '
                 f'fill="{self.t["card"]}" stroke="{self.t[color]}" stroke-width="1.4"/>')
        self.text(cx, cy + 4, s, 11, color, 650, mono=True)

    def card(self, x: float, y: float, w: float, h: float, title: str, lines: Sequence[str],
             mono: bool = False) -> None:
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{self.t["card"]}" '
                 f'stroke="{self.t["frame"]}" stroke-width="1.2"/>')
        self.add(f'<rect x="{x}" y="{y}" width="5" height="{h}" rx="2" fill="{self.t["build"]}"/>')
        self.text(x + 18, y + 24, title, 13, "ink", 650, "start")
        for i, line in enumerate(lines):
            assert len(line) * (7.2 if mono else CHAR) + 30 <= w, f"text too wide for its card: {line!r}"
            self.text(x + 18, y + 46 + 17 * i, line, 11 if mono else 12, "muted", 400, "start", mono=mono)

    def lane(self, y: float, h: float, name: str, sub: Sequence[str], last: bool = False) -> None:
        if not last:
            self.add(f'<line x1="44" y1="{y + h}" x2="{W - 44}" y2="{y + h}" stroke="{self.t["frame"]}" '
                     f'stroke-dasharray="4 4"/>')
        self.text(56, y + h / 2 - 8, name, 13, "ink", 700, "start")
        for i, line in enumerate(sub):
            assert len(line) * 6.8 + 56 <= 210, f"lane label too wide: {line!r}"
            self.text(56, y + h / 2 + 10 + 15 * i, line, 11, "muted", 400, "start", mono=True)

    def band(self, y: float, h: float, name: str, title: str, sub: str) -> None:
        self.add(f'<rect x="24" y="{y}" width="{W - 48}" height="{h}" rx="16" fill="{self.t["band_" + name]}"/>')
        self.add(f'<rect x="24" y="{y}" width="6" height="{h}" rx="3" fill="{self.t[name]}"/>')
        self.text(56, y + 22, title, 13, name, 700, "start", mono=True)
        self.text(56 + len(title) * 8 + 14, y + 22, sub, 12, "muted", 400, "start")


def draw(theme: str) -> str:
    t = THEMES[theme]
    s = Svg(t)
    s.add(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
          'aria-label="The product-factory loop: discover (stations 1 to 5, gates G1 and G2), build (swimlanes: Linear and GitHub, you, the foreman, Droid as coder, Codex as reviewer; '
          'issue to a reviewed PR that a person merges), experiment (stations 6 to 8, gates G3 to G5, cases 1 to 4), and learning '
          'feedback back to the objective and the lever.">')
    s.add("<defs>")
    for c in ("line", "gate", "warn", "learn", "build"):
        s.add(f'<marker id="a-{c}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
              f'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{t[c]}"/></marker>')
    s.add("</defs>")
    s.add(f'<rect width="{W}" height="{H}" rx="24" fill="{t["bg"]}"/>')

    # ---------------------------------------------------------------- title
    s.text(W / 2, 44, "One loop, eight stations: people decide, agents prepare, scripts compute", 22, "ink", 700)
    s.text(W / 2, 68, "Every arrow below is a real hand-off in the pack. Diamonds are human gates; "
           "nothing passes them without a person.", 13, "muted")

    # ---------------------------------------------------------------- bands
    s.band(92, 196, "discover", "discover", "stations 1–5")
    s.band(330, 686, "build", "build", "")
    s.text(320, 352, "swimlanes: who hands what to whom, from the build issue to a person's merge", 12, "muted", 400, "start")

    # ---------------------------------------------------------------- row A: discover
    ay, ah = 128, 130
    s.box(110, ay, 220, ah, "1 · Growth objective", ["Business goal → one metric", "PRD draft 1", "Agent drafts, you edit"],
          "01-objective.md", tag="x", tag_color="discover")
    s.box(360, ay, 220, ah, "2 · Growth lever", ["Metric tree", "Pyramid scorecard", "One lever to move"],
          "02-lever.md", tag="x", tag_color="discover")
    s.diamond(665, ay + ah / 2, 150, 96, ["G1 · Lever", "the lever", "to move?"])
    s.box(750, ay, 220, ah, "3 · Segmentation", ["Basic & advanced segments", "Abnormal signals",
          "Correlation → causality"], "03-segments.md", tag="x", tag_color="discover")
    s.box(1000, ay, 220, ah, "4 · Outcomes", ["JTBD, job map", "Desired outcomes", "Opportunity score"],
          "04-outcomes.md", tag="x", tag_color="discover")
    s.diamond(1305, ay + ah / 2, 150, 96, ["G2 · Problem", "worth", "solving?"])
    s.box(1390, ay, 290, ah, "5 · Solution (growth tool)", ["PRD draft 2 · UI prototype", "Usability test, UX metrics",
          "Frequentist / Bayesian read"], "05-solution.md + build issue", tag="x", tag_color="discover")
    mid = ay + ah / 2
    s.path([(330, mid), (358, mid)])
    s.path([(580, mid), (589, mid)])
    s.path([(740, mid), (748, mid)], label="go", at=(744, mid - 16))
    s.path([(970, mid), (998, mid)])
    s.path([(1220, mid), (1229, mid)])
    s.path([(1380, mid), (1388, mid)], label="go", at=(1384, mid - 16))
    s.text(665, ay + ah + 20, "rework ↺ 1–2 · drop", 11, "gate", 600, mono=True)
    s.text(1305, ay + ah + 20, "back to 3 · drop", 11, "gate", 600, mono=True)

    # ---------------------------------------------------------------- build: swimlanes
    lanes = [("Linear · GitHub", ["issue state, PR, CI"]), ("You", ["plan M/L, merge"]),
             ("Foreman", ["Claude Code", "skill build"]), ("Coder · Droid", ["agent-run droid", "work, worktree"]),
             ("Reviewer · Codex", ["agent-run auto read", "--writer droid"])]
    top, lh = 370, 100
    m = [top + lh * i + lh / 2 for i in range(5)]          # lane middles
    for i, (name, sub) in enumerate(lanes):
        s.lane(top + lh * i, lh, name, sub, last=i == 4)
    col = [288 + 146.4 * i for i in range(10)]              # step columns
    bw, bh2 = 140, 82

    def step(c: int, ln: int, title: str, lines: Sequence[str], kind: str = "card") -> None:
        s.box(col[c] - bw / 2, m[ln] - bh2 / 2, bw, bh2, title, lines, kind=kind, tag="x" if kind == "card" else "",
              tag_color="build")

    # entry: the Ticket from station 5
    s.path([(1560, ay + ah), (1560, 320), (col[0], 320), (col[0], m[0] - bh2 / 2 - 2)], color="build")
    s.text(900, 334, "Ticket + build issue from station 5", 11, "build", 600, mono=True)

    step(0, 0, "Build issue", ["Acceptance", "Validation · Repo"])
    s.pill(col[0] + 40, m[0] - bh2 / 2, "Todo")
    step(1, 2, "Plan", ["one Agent Workpad", "files, steps, risks"])
    s.diamond(col[2], m[1], 136, 92, ["Plan OK?", "M/L: you", "S: foreman"])
    s.pill(col[2], m[0], "Ready")
    step(3, 2, "Dispatch", ["factory-start", "worktree + branch"])
    s.pill(col[3], m[0], "In Progress")
    step(4, 3, "Implement", ["reproduce first", "write scope only", "no commit or push"])
    step(5, 2, "Check · ship", ["reruns Validation", "factory-ship"])
    step(5, 0, "Draft PR", ["Fixes KEY", "CI starts"])
    s.pill(col[5] + 40, m[0] - bh2 / 2, "Review")
    s.diamond(col[6], m[4], 136, 92, ["Review", "PASS?", "other family"])
    s.diamond(col[7], m[0], 136, 92, ["CI", "green?"])
    step(8, 2, "Hand over", ["gh pr ready", "proof + summary"])
    s.pill(col[8], m[0] - 28, "In Review")
    s.diamond(col[9], m[1], 136, 92, ["Merge?", "a person", "one by one"])
    step(9, 0, "Merged", ["issue → Done", "factory-done"])
    s.pill(col[9] + 40, m[0] - bh2 / 2, "Done")

    L, R = -bw / 2, bw / 2
    dx = 68                                                 # half width of a diamond
    s.path([(col[0], m[0] + bh2 / 2), (col[0], m[2]), (col[1] + L - 2, m[2])], color="build")
    s.path([(col[1], m[2] - bh2 / 2), (col[1], m[1]), (col[2] - dx - 2, m[1])], color="build")
    s.path([(col[2] + dx, m[1]), (col[3], m[1]), (col[3], m[2] - bh2 / 2 - 2)], color="build",
           label="approved", at=(col[2] + 92, m[1] - 8), label_color="build")
    s.path([(col[3] + R, m[2]), (col[4], m[2]), (col[4], m[3] - bh2 / 2 - 2)], color="build",
           label="prompt", at=(col[3] + 104, m[2] - 8), label_color="build")
    s.path([(col[4] + R, m[3]), (col[5] - 35, m[3]), (col[5] - 35, m[2] + bh2 / 2 + 2)], color="build",
           label="report", at=(col[5] - 29, m[3] + 14), anchor="start", label_color="build")
    s.path([(col[5], m[2] - bh2 / 2), (col[5], m[0] + bh2 / 2 + 2)], color="build",
           label="push", at=(col[5] + 6, m[1] + 4), anchor="start", label_color="build")
    s.path([(col[5] + R, m[2]), (col[6], m[2]), (col[6], m[4] - 48)], color="build",
           label="diff only", at=(col[6] - 6, m[3] - 20), anchor="end", label_color="build")
    s.path([(col[6] + dx, m[4]), (col[7], m[4]), (col[7], m[0] + 47)], color="build",
           label="PASS", at=(col[6] + 74, m[4] - 8), label_color="build")
    s.path([(col[7] + dx, m[0]), (col[8], m[0]), (col[8], m[2] - bh2 / 2 - 2)], color="build",
           label="green", at=(col[7] + 76, m[0] - 8), label_color="build")
    s.path([(col[8] + R, m[2]), (col[8] + 86, m[2]), (col[8] + 86, m[1]), (col[9] - dx - 2, m[1])], color="build")
    s.path([(col[9], m[1] - 46), (col[9], m[0] + bh2 / 2 + 2)], color="build")

    # rework: everything that fails goes back to the coder, at most two rounds each
    rb = m[3] + 30
    s.path([(col[7] - dx, m[0]), (col[7] - 96, m[0]), (col[7] - 96, rb)], color="warn", arrow=False,
           label="red", at=(col[7] - 76, m[0] - 8), label_color="warn")
    s.path([(col[6] - dx, m[4]), (col[5] + 55, m[4]), (col[5] + 55, rb)], color="warn", arrow=False,
           label="BLOCK", at=(col[6] - dx - 6, m[4] + 16), anchor="end", label_color="warn")
    s.path([(col[5] + 30, m[2] + bh2 / 2), (col[5] + 30, rb)], color="warn", arrow=False,
           label="gaps", at=(col[5] + 36, m[3] - 8), anchor="start", label_color="warn")
    s.path([(col[7] - 96, rb), (col[4] + R + 2, rb)], color="warn")
    s.text(col[4] - bw / 2 - 12, m[3] + 4, "fixes come back here: gaps, BLOCK, CI red (≤ 2 rounds each)", 11,
           "warn", 600, "end", mono=True)

    # exit: merged and deployed behind a flag that is still off, into station 6
    s.path([(col[9], m[1] + 46), (col[9], 1031), (275, 1031), (275, 520 + D - 2)], color="build")
    s.text(960, 1027, "merged · deployed behind a flag (off) → station 6", 11, "build", 600, mono=True)

    # how this machine is set up, and what keeps the lanes safe
    cy = 885
    s.card(50, cy, 720, 118, "Setup used here: Droid codes, Codex reviews", [
        "AGENT_RUN_ORDER=droid,codex",
        "AGENT_RUN_ALLOW_UNSANDBOXED=droid   # Droid runs shell outside an OS sandbox",
        "agent-run droid work <wt>  < worker-prompt.md          → the coder",
        "agent-run auto read <wt> --writer droid  < review.md   → Codex: openai ≠ anthropic"], mono=True)
    s.card(790, cy, 440, 118, "Lanes and shared gates", [
        "factory-tick, hourly: sync PRs, opt-in pickup",
        "factory-chore, nightly · factory-stats, weekly",
        "kill switch · ≤ 5 PRs waiting · ≤ 3 drafts",
        "Codex usage < 90% · a usage limit is a skip"])
    s.card(1250, cy, 320, 118, "With Linear", [
        "label agent/droid on dispatch",
        "workpad comment, PR linked back",
        "Fixes KEY → In Review, Done"])

    s.add(f'<g transform="translate(0,{D})">')
    s.band(486, 940, "experiment", "experiment", "stations 6–8")

    # ---------------------------------------------------------------- row C: experiment main line
    cy0 = 520
    s.box(110, cy0, 300, 190, "6 · Setup experiment", ["Baseline, target audience", "Eligible users, exposure",
          "Sample size, MDE, significance", "Buckets without overlap", "Flag on / off · events",
          "Primary · secondary · guardrail"], "06-experiment.md = PRD draft 3", tag="x", tag_color="experiment")
    g3 = (510, cy0 + 95)
    s.diamond(*g3, 140, 100, ["G3 · Launch", "enough to", "launch?"])
    s.path([(410, g3[1]), (439, g3[1])])
    s.path([(g3[0], g3[1] - 50), (g3[0], cy0 - 14), (360, cy0 - 14), (360, cy0 - 2)], color="gate",
           label="not yet → back to 6", at=(440, cy0 - 20), label_color="gate")
    s.box(620, cy0 + 40, 220, 110, "7 · Monitor", ["Reports D1 · D3 · D7 · D14", "SRM and guardrail checks"],
          "07-monitor-dN.md", tag="x", tag_color="experiment")
    s.chip(730, cy0 + 22, "expstats.py monitor")
    s.path([(580, g3[1]), (618, g3[1])], label="launch", at=(598, g3[1] - 8), label_color="gate")
    g4 = (935, cy0 + 95)
    s.diamond(*g4, 130, 100, ["G4 · Each look", "which case?"])
    s.path([(840, g4[1]), (868, g4[1])])
    s.box(1040, cy0 + 55, 190, 80, "Case 1 · normal", ["run to full sample", "and significance"], kind="gate")
    s.path([(1000, g4[1]), (1038, g4[1])], color="gate")
    s.box(1262, cy0 + 40, 210, 110, "8 · Decision", ["Readout + agent's advice", "Accept · Reject · Root cause"],
          "08-readout.md", tag="x", tag_color="experiment")
    s.path([(1230, g4[1]), (1260, g4[1])])
    g5 = (1580, cy0 + 95)
    s.diamond(*g5, 150, 104, ["G5 · Decision", "you choose", "the case"])
    s.path([(1472, g5[1]), (1503, g5[1])])

    # ---------------------------------------------------------------- row D: G4 cases
    bus = 760
    s.path([(g4[0], g4[1] + 50), (g4[0], bus)], color="gate", arrow=False)
    s.path([(255, bus), (1130, bus)], color="gate", arrow=False)
    dy = 790
    s.path([(255, bus), (255, dy - 2)], color="gate")
    s.box(140, dy, 230, 104, "Case 3 · pause, update", ["turn off, update, rerun", "(no negative impact)"],
          "↺ back to 6", kind="gate")
    s.path([(140, dy + 52), (92, dy + 52), (92, cy0 + 150), (108, cy0 + 150)], color="gate")
    s.path([(680, bus), (680, dy - 2)], color="gate")
    s.box(600, dy, 230, 104, "Case 2 · abnormal", ["stop, fix while running", "the test keeps its data"],
          "↺ continue at 7", kind="gate")
    s.path([(790, dy), (790, cy0 + 152)], color="gate")
    s.path([(1130, bus), (1130, dy - 2)], color="gate")
    s.box(1015, dy, 230, 104, "Case 4 · kill", ["stop for good", "(negative impact)"], kind="warn")
    s.path([(1130, dy + 104), (1130, 920), (1000, 920), (1000, 938)], color="warn")
    s.path([(1130, 920), (1255, 920), (1255, 938)], color="warn")
    s.box(890, 940, 220, 104, "4.1 · fixable", ["fix it, then the launch", "review again"], "↺ back to 6", kind="gate")
    s.box(1140, 940, 230, 104, "4.2 · not fixable", ["new ticket at the lever", "or the segments"], kind="warn")
    s.path([(890, 992), (70, 992), (70, cy0 + 120), (108, cy0 + 120)], color="gate")
    s.path([(1370, 992), (1696, 992), (1696, 304 - D), (870, 304 - D), (870, ay + ah + 2 - D)], color="warn")
    s.path([(870, 304 - D), (470, 304 - D), (470, ay + ah + 2 - D)], color="warn")
    s.text(1150, 298 - D, "case 4.2 → new ticket at station 2 or 3", 11, "warn", 600, "middle", mono=True)

    # ---------------------------------------------------------------- row E: G5 cases
    ebus = 1080
    s.path([(g5[0], g5[1] + 52), (g5[0], ebus)], color="gate", arrow=False)
    s.path([(520, ebus), (g5[0], ebus)], color="gate", arrow=False)
    ey = 1110
    s.path([(520, ebus), (520, ey - 2)], color="gate")
    s.box(410, ey, 220, 86, "Case 1 · accept", ["control and variant", "differ significantly"], kind="gate")
    s.path([(1000, ebus), (1000, ey - 2)], color="gate")
    s.box(890, ey, 220, 86, "Case 2 · reject", ["no significant", "difference"], kind="plain")
    s.path([(1500, ebus), (1500, ey - 2)], color="warn")
    s.box(1390, ey, 230, 86, "Case 3 · root cause", ["the drop-off is still there,", "variants did not differ"],
          kind="warn")

    fy = 1236
    s.path([(470, ey + 86), (470, 1216), (400, 1216), (400, fy - 2)], color="gate")
    s.path([(570, ey + 86), (570, 1216), (640, 1216), (640, fy - 2)], color="gate")
    s.box(300, fy, 200, 92, "1.1 · final variant", ["one clear winner", "→ roll out"], kind="gate")
    s.box(540, fy, 200, 92, "1.2 · hard to pick", ["2+ variants close", "to each other"], kind="gate")
    s.path([(640, fy + 92), (640, 1350)], color="gate")
    s.box(530, 1352, 220, 64, "Follow-up experiment", ["keep the winner → roll out"], kind="gate")

    s.path([(950, ey + 86), (950, 1216), (880, 1216), (880, fy - 2)], color="line")
    s.path([(1050, ey + 86), (1050, 1216), (1130, 1216), (1130, fy - 2)], color="line")
    s.box(780, fy, 200, 92, "2.1 · run longer", ["still worth a look?"], kind="plain")
    s.box(1020, fy, 220, 92, "2.2 · stop here", ["reject; keep control", "or the variant"], kind="plain")
    s.path([(830, fy + 92), (830, 1350)], color="line")
    s.path([(930, fy + 92), (930, 1330), (1010, 1330), (1010, 1350)], color="line")
    s.box(770, 1352, 120, 64, "2.1.2 · changed", ["↺ to case 1"], kind="plain")
    s.box(905, 1352, 210, 64, "2.1.1 · no change", ["reject, as in 2.2"], kind="plain")
    s.path([(1115, 1384), (1130, 1384), (1130, fy + 94)], color="line")
    s.path([(770, 1384), (757, 1384), (757, 1170), (632, 1170)], color="gate")

    s.path([(1505, ey + 86), (1505, fy - 2)], color="warn")
    s.box(1400, fy, 210, 92, "Reanalyze the data", ["the root cause was not", "the one tested"], kind="warn")
    s.path([(1505, fy + 92), (1505, 1350)], color="warn")
    s.box(1400, 1352, 210, 64, "New ticket", ["new root-cause hypothesis"], kind="warn")

    # ---------------------------------------------------------------- learning feedback (dashed)
    s.path([(1610, 1384), (1708, 1384), (1708, 84 - D), (290, 84 - D), (290, ay - 2 - D)], color="learn", dashed=True)
    s.text(1700, 98 - D, "↻ case 3: learning → growth objective (1)", 11, "learn", 600, "end", mono=True)
    s.path([(400, fy + 92), (400, 1440), (40, 1440), (40, 280 - D), (220, 280 - D), (220, ay + ah + 2 - D)],
           color="learn", dashed=True)
    s.path([(980, 1416), (980, 1440), (400, 1440)], color="learn", dashed=True, arrow=False)
    s.path([(1200, fy + 92), (1200, 1440), (980, 1440)], color="learn", dashed=True, arrow=False)
    s.path([(640, 1416), (640, 1440)], color="learn", dashed=True, arrow=False)
    s.path([(220, 280 - D), (420, 280 - D), (420, ay + ah + 2 - D)], color="learn", dashed=True)
    s.text(56, 1458, "↻ cases 1 and 2: learning.md feeds the objective (1) and the lever (2)", 11, "learn", 600,
           "start", mono=True)

    # ---------------------------------------------------------------- legend and footer
    ly = 1490
    s.add(f'<rect x="24" y="{ly}" width="{W - 48}" height="126" rx="16" fill="{t["card"]}" stroke="{t["frame"]}"/>')
    s.text(48, ly + 28, "Legend", 13, "ink", 700, "start")
    s.diamond(66, ly + 58, 34, 24, [""])
    s.text(92, ly + 62, "human gate: a person decides", 12, "muted", 400, "start")
    s.add(f'<rect x="50" y="{ly + 80}" width="32" height="20" rx="5" fill="{t["warn_bg"]}" stroke="{t["warn"]}"/>')
    s.text(92, ly + 95, "problem, negative impact", 12, "muted", 400, "start")
    s.path([(310, ly + 58), (350, ly + 58)], color="learn", dashed=True)
    s.text(360, ly + 62, "learning feedback", 12, "muted", 400, "start")
    s.path([(310, ly + 90), (350, ly + 90)], color="gate")
    s.text(360, ly + 94, "decision path, ↺ back to a step", 12, "muted", 400, "start")
    s.chip(625, ly + 58, "script")
    s.text(660, ly + 62, "numbers from a script, not the model", 12, "muted", 400, "start")
    for i, (name, what) in enumerate((("discover", "skill discover"), ("build", "skill build"),
                                      ("experiment", "skill experiment"))):
        s.add(f'<rect x="{592 + i * 140}" y="{ly + 84}" width="26" height="8" rx="2" fill="{t[name]}"/>')
        s.text(624 + i * 140, ly + 93, what, 12, "muted", 400, "start")

    s.text(1260, ly + 34, "Skills guide all eight stations.", 13, "ink", 650)
    s.text(1260, ly + 56, "Scripts compute: discovery.py (3–4), expstats.py (6–8),", 12, "muted")
    s.text(1260, ly + 74, "factory-* lanes run build on a schedule.", 12, "muted")
    s.text(1260, ly + 98, "Skill-context fit ↻ signals from every step improve the skills;", 12, "learn", 600)
    s.text(1260, ly + 116, "with Linear: bet = project, station = document, gate = update", 12, "muted")
    s.add("</g>")
    s.add("</svg>")
    return "\n".join(s.out) + "\n"


def main() -> None:
    here = Path(__file__).resolve().parent
    for theme in THEMES:
        (here / f"flow-{theme}.svg").write_text(draw(theme), encoding="utf-8")
        print(f"wrote {here / f'flow-{theme}.svg'}")


if __name__ == "__main__":
    main()
