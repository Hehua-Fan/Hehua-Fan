#!/usr/bin/env python3
"""Two snakes on one year. Even weeks are the black snake's, odd weeks the white snake's."""

import json
import math
import os
import sys
import urllib.request
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CELL, GAP, PAD = 11, 3, 18
STEP = CELL + GAP
ROWS = 7
DUR = "28s"
PAPER = "#f4efe4"
QUIET = "#e6ddd0"
INK = {1: "#8d867c", 2: "#5c564e", 3: "#332e28", 4: "#1a1714"}
LEVEL = {
    "NONE": 0,
    "FIRST_QUARTILE": 1,
    "SECOND_QUARTILE": 2,
    "THIRD_QUARTILE": 3,
    "FOURTH_QUARTILE": 4,
}

QUERY = """query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{weeks{contributionDays{contributionLevel date}}}}}}"""


def load_weeks():
    if len(sys.argv) > 1:
        payload = json.loads(Path(sys.argv[1]).read_text())
    else:
        owner = os.environ.get("GITHUB_REPOSITORY_OWNER", "Hehua-Fan")
        body = json.dumps({"query": QUERY, "variables": {"login": owner}}).encode()
        req = urllib.request.Request(
            "https://api.github.com/graphql",
            data=body,
            headers={
                "User-Agent": "taiji-snakes",
                "Content-Type": "application/json",
                "Authorization": f"Bearer {os.environ.get('GITHUB_TOKEN', '')}",
            },
        )
        with urllib.request.urlopen(req) as res:
            payload = json.loads(res.read().decode())
    return payload["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]


def build_grid(weeks):
    cols = [[0] * ROWS for _ in range(len(weeks))]
    for i, week in enumerate(weeks):
        for day in week["contributionDays"]:
            dt = datetime.strptime(day["date"], "%Y-%m-%d")
            row = (dt.weekday() + 1) % 7
            cols[i][row] = LEVEL[day["contributionLevel"]]
    return cols


def center(week, row):
    return PAD + week * STEP + CELL / 2, PAD + row * STEP + CELL / 2


def route(weeks, forward):
    order = list(weeks) if forward else list(reversed(weeks))
    points = []
    downward = True
    for week in order:
        rows = range(ROWS) if downward else range(ROWS - 1, -1, -1)
        points.extend((week, row) for row in rows)
        downward = not downward
    return points


def path_data(points):
    parts = []
    for i, (week, row) in enumerate(points):
        x, y = center(week, row)
        parts.append(("M" if i == 0 else "L") + f"{x:.1f},{y:.1f}")
    return " ".join(parts)


def arrival(points):
    lengths = [0.0]
    for i in range(1, len(points)):
        x1, y1 = center(*points[i - 1])
        x2, y2 = center(*points[i])
        lengths.append(lengths[-1] + math.hypot(x2 - x1, y2 - y1))
    total = lengths[-1] or 1
    return {pt: lengths[i] / total for i, pt in enumerate(points)}


def snake(path, fill, stroke, radius, delay):
    stroke_attr = f' stroke="{stroke}" stroke-width="1.3"' if stroke else ""
    begin = f' begin="{delay}"' if delay else ""
    return (
        f'<circle class="move" r="{radius}" fill="{fill}"{stroke_attr}>'
        f'<animateMotion dur="{DUR}" repeatCount="indefinite" calcMode="linear"{begin} '
        f'path="{path}"/>'
        f"</circle>"
    )


def main():
    weeks = load_weeks()
    cols = build_grid(weeks)
    n = len(cols)
    width = PAD * 2 + n * STEP - GAP
    height = PAD * 2 + ROWS * STEP - GAP
    black_pts = route(range(0, n, 2), True)
    white_pts = route(range(1, n, 2), False)
    black_at = arrival(black_pts)
    white_at = arrival(white_pts)
    black_path = path_data(black_pts)
    white_path = path_data(white_pts)

    cells = []
    food = 0
    for week, col in enumerate(cols):
        owned = black_at if week % 2 == 0 else white_at
        for row, level in enumerate(col):
            x, y = PAD + week * STEP, PAD + row * STEP
            if level == 0:
                cells.append(
                    f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="2.5" fill="{QUIET}"/>'
                )
                continue
            food += 1
            p = owned[(week, row)] * 100
            fade = max(0, p - 1.2)
            name = f"e{week}{row}"
            cells.append(
                f'<rect class="food" x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="2.5" '
                f'fill="{INK[level]}" style="animation:{name} {DUR} linear infinite"/>'
            )
            cells.append(
                f"@keyframes {name}{{0%,{fade:.2f}%{{opacity:1}}{p:.2f}%,96%{{opacity:0}}100%{{opacity:1}}}}"
            )

    styles = [item for item in cells if item.startswith("@")]
    rects = [item for item in cells if item.startswith("<")]
    heads = []
    for delay, radius in (("", 5.2), ("-0.45s", 4.2), ("-0.9s", 3.5), ("-1.35s", 2.8)):
        heads.append(snake(black_path, "#1a1714", None, radius, delay))
    for delay, radius in (("", 5.2), ("-0.45s", 4.2), ("-0.9s", 3.5), ("-1.35s", 2.8)):
        heads.append(snake(white_path, "#f7f3ea", "#1a1714", radius, delay))

    style = "".join(styles) + (
        "@media (prefers-reduced-motion: reduce){"
        ".move{display:none}"
        ".food{animation:none !important;opacity:1 !important}}"
    )
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="100%" height="100%">'
        f"<style>{style}</style>"
        f'<rect width="100%" height="100%" fill="{PAPER}"/>'
        + "".join(rects)
        + "".join(heads)
        + "</svg>\n"
    )
    out = ROOT / "assets" / "taiji-snakes.svg"
    out.write_text(svg)
    print(f"weeks {n} food {food} bytes {out.stat().st_size}")


if __name__ == "__main__":
    main()
