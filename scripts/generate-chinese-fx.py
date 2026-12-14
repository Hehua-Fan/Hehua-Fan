#!/usr/bin/env python3
"""Draw three readings of one contribution year: brush, two washes, stone light."""

import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CAL = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/tmp/hehua-cal.json")
WEEKS = json.loads(CAL.read_text())["data"]["user"]["contributionsCollection"][
    "contributionCalendar"
]["weeks"]

LEVEL = {
    "NONE": 0,
    "FIRST_QUARTILE": 1,
    "SECOND_QUARTILE": 2,
    "THIRD_QUARTILE": 3,
    "FOURTH_QUARTILE": 4,
}
INK = {1: "#8d867c", 2: "#5c564e", 3: "#332e28", 4: "#1a1714"}
PAPER = "#f4efe4"
QUIET = "#e6ddd0"
STONE = ["#cbb892", "#bfa97e", "#b59a70", "#d4c4a2", "#a89068"]
HOLE = {1: 0.34, 2: 0.48, 3: 0.62, 4: 0.8}

CELL, GAP, PAD = 11, 3, 18
STEP = CELL + GAP
N = len(WEEKS)
ROWS = 7
WIDTH = PAD * 2 + N * STEP - GAP
HEIGHT = PAD * 2 + ROWS * STEP - GAP
DUR = 20


def grid():
    cols = [[0] * ROWS for _ in range(N)]
    for i, week in enumerate(WEEKS):
        for day in week["contributionDays"]:
            dt = datetime.strptime(day["date"], "%Y-%m-%d")
            row = (dt.weekday() + 1) % 7
            cols[i][row] = LEVEL[day["contributionLevel"]]
    return cols


def xy(week, row):
    return PAD + week * STEP, PAD + row * STEP


def svg(body, style):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" '
        f'width="100%" height="100%">'
        f"<style>{style}"
        "@media (prefers-reduced-motion: reduce){"
        ".move{animation:none !important;opacity:0 !important}"
        ".mark{animation:none !important;opacity:1 !important;transform:none !important}"
        "}</style>"
        f"{body}</svg>\n"
    )


def qishi(cols):
    style = []
    marks = []
    for week, col in enumerate(cols):
        a = 6 + (week / (N - 1)) * 68
        b = a + 4.5
        name = f"q{week}"
        style.append(
            f"@keyframes {name}{{"
            f"0%,{a:.2f}%{{opacity:0;transform:scale(.2)}}"
            f"{b:.2f}%,88%{{opacity:1;transform:scale(1)}}"
            f"100%{{opacity:0;transform:scale(.2)}}}}"
        )
        for row, level in enumerate(col):
            if level == 0:
                continue
            x, y = xy(week, row)
            marks.append(
                f'<rect class="mark" x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="2.5" '
                f'fill="{INK[level]}" style="transform-box:fill-box;transform-origin:center;'
                f'animation:{name} {DUR}s linear infinite"/>'
            )
    travel = (N - 1) * STEP
    style.append(
        "@keyframes brush{"
        "0%{transform:translateX(0);opacity:0}"
        "5%{opacity:.85}"
        f"74%{{transform:translateX({travel}px);opacity:.85}}"
        "84%,100%{opacity:0}}"
    )
    bx, by = xy(0, 0)
    paper = []
    for week in range(N):
        for row in range(ROWS):
            x, y = xy(week, row)
            paper.append(
                f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="2.5" fill="{QUIET}"/>'
            )
    body = (
        f'<rect width="100%" height="100%" fill="{PAPER}"/>'
        + "".join(paper)
        + "".join(marks)
        + f'<rect class="move" x="{bx + CELL / 2 - 1.2}" y="{by - 2}" width="2.4" height="{ROWS * STEP}" '
        f'rx="1.2" fill="#1a1714" style="animation:brush {DUR}s linear infinite"/>'
    )
    return svg(body, "".join(style))


def mix_stop(week, p, level):
    dark = p * (N - 1)
    light = (1 - p) * (N - 1)
    dd, dl = abs(week - dark), abs(week - light)
    if level == 0:
        if dd < 3.2 and dd <= dl:
            return "#ddd4c6"
        if dl < 3.2:
            return "#fbf8f2"
        return QUIET
    if dd < 3.4 and dd <= dl:
        return "#1a1714"
    if dl < 3.4:
        return "#f7f3ea"
    return "#6a635a"


def shuangyu(cols):
    style = []
    marks = []
    steps = 20
    for week, col in enumerate(cols):
        for row, level in enumerate(col):
            frames = []
            for s in range(steps + 1):
                p = s / steps
                frames.append(f"{p * 100:.2f}%{{fill:{mix_stop(week, p, level)}}}")
            kf = f"fy{week}{row}"
            style.append(f"@keyframes {kf}{{{''.join(frames)}}}")
            x, y = xy(week, row)
            rest = "#1a1714" if level and week < N / 2 else ("#f7f3ea" if level else QUIET)
            stroke = ' stroke="#1a1714" stroke-width="1"' if level else ""
            marks.append(
                f'<rect class="mark" x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="2.5" '
                f'fill="{rest}"{stroke} style="animation:{kf} {DUR}s linear infinite"/>'
            )
    travel = (N - 1) * STEP
    style.append(
        "@keyframes darkfish{0%{transform:translateX(0);opacity:0}"
        "6%{opacity:1}"
        f"94%{{transform:translateX({travel}px);opacity:1}}"
        "100%{opacity:0}}"
        "@keyframes lightfish{0%{transform:translateX(0);opacity:0}"
        "6%{opacity:1}"
        f"94%{{transform:translateX(-{travel}px);opacity:1}}"
        "100%{opacity:0}}"
    )
    cy = PAD + (ROWS * STEP - GAP) / 2
    x0, _ = xy(0, 0)
    x1, _ = xy(N - 1, 0)
    body = (
        f'<rect width="100%" height="100%" fill="{PAPER}"/>'
        + "".join(marks)
        + f'<circle class="move" cx="{x0 + CELL / 2}" cy="{cy}" r="5.5" fill="#1a1714" '
        f'style="animation:darkfish {DUR}s linear infinite"/>'
        + f'<circle class="move" cx="{x1 + CELL / 2}" cy="{cy}" r="5.5" fill="#f7f3ea" '
        f'stroke="#1a1714" stroke-width="1.4" style="animation:lightfish {DUR}s linear infinite"/>'
    )
    return svg(body, "".join(s for s in style if s.startswith("@")))


def lou(cols):
    style = []
    stone = []
    holes = []
    steps = 20

    def lamp_week(p):
        if p < 0.08 or p > 0.82:
            return None
        return ((p - 0.08) / 0.70) * (N - 1)

    for week, col in enumerate(cols):
        for row, level in enumerate(col):
            x, y = xy(week, row)
            tone = STONE[(week * 17 + row * 13) % len(STONE)]
            frames = []
            for s in range(steps + 1):
                p = s / steps
                lw = lamp_week(p)
                near = lw is not None and abs(week - lw) < 2.4
                if level == 0:
                    fill = "#efe4cf" if near else tone
                else:
                    fill = "#f7f1e4" if near else "#241f1a"
                frames.append(f"{p * 100:.2f}%{{fill:{fill}}}")
            kf = f"h{week}{row}"
            style.append(f"@keyframes {kf}{{{''.join(frames)}}}")
            if level == 0:
                stone.append(
                    f'<rect class="mark" x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="2" '
                    f'fill="{tone}" style="animation:{kf} {DUR}s linear infinite"/>'
                )
            else:
                frac = HOLE[level]
                rx, ry = CELL * frac / 2, CELL * frac / 2
                holes.append(
                    f'<ellipse class="mark" cx="{x + CELL / 2}" cy="{y + CELL / 2}" rx="{rx:.2f}" ry="{ry:.2f}" '
                    f'fill="#241f1a" style="animation:{kf} {DUR}s linear infinite"/>'
                )
    travel = WIDTH + 40
    style.append(
        "@keyframes lamp{0%{transform:translateX(-70px);opacity:0}"
        "8%{opacity:.55}"
        f"78%{{transform:translateX({WIDTH - 20}px);opacity:.55}}"
        "90%,100%{opacity:0}}"
    )
    body = (
        '<rect width="100%" height="100%" fill="#c4b18f"/>'
        '<defs><linearGradient id="g" x1="0" x2="1"><stop offset="0" stop-color="#fff6e4" stop-opacity="0"/>'
        '<stop offset=".5" stop-color="#fff6e4" stop-opacity="1"/>'
        '<stop offset="1" stop-color="#fff6e4" stop-opacity="0"/></linearGradient></defs>'
        f'<rect class="move" x="0" y="0" width="76" height="{HEIGHT}" fill="url(#g)" '
        f'style="animation:lamp {DUR}s linear infinite"/>'
        + "".join(stone)
        + "".join(holes)
    )
    return svg(body, "".join(style))


def main():
    cols = grid()
    out = ROOT / "assets"
    (out / "qishi.svg").write_text(qishi(cols))
    (out / "shuangyu.svg").write_text(shuangyu(cols))
    (out / "lou.svg").write_text(lou(cols))
    print("wrote three svgs")


if __name__ == "__main__":
    main()
