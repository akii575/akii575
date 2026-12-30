"""Draws the last 13 weeks of contributions as a 3D skyline.

In GitHub Actions it reads the numbers from the GitHub API.
Locally: python scripts/skyline.py data.json  (a list of [date, count] pairs)
"""
import datetime as dt
import json
import os
import sys
import urllib.request
from pathlib import Path

USER, WEEKS = "akii575", 13
ROOT = Path(__file__).resolve().parent.parent
LEVELS = [  # top, left, right
    ("#2b1f63", "#20174f", "#191140"),
    ("#6a4be0", "#4d33b4", "#3d2796"),
    ("#b05cf0", "#8a3fca", "#6f2fab"),
    ("#ff7fb5", "#d9558f", "#b53f78"),
    ("#ffd36e", "#eda03f", "#cf7f2b"),
]


def fetch():
    query = "query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}"
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": query, "variables": {"u": USER}}).encode(),
        {"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "User-Agent": USER},
    )
    with urllib.request.urlopen(req, timeout=30) as res:
        weeks = json.load(res)["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return [(d["date"], d["contributionCount"]) for w in weeks for d in w["contributionDays"]]


def level(n):
    return 0 if n == 0 else 1 if n < 6 else 2 if n < 16 else 3 if n < 35 else 4


def draw(name, days, W, H, ox, oy, a, title, note):
    ux, uy = a * 0.9, a * 0.42
    first = dt.date.fromisoformat(days[0][0])
    top = max(n for _, n in days) or 1
    bars = []
    for i, (date, n) in enumerate(days):
        week, day = divmod((dt.date.fromisoformat(date) - first).days, 7)
        bars.append((week + day, week, day, n, i))
    out = ""
    for depth, week, day, n, i in sorted(bars):
        g = 0.14  # gap between bars
        h = 3 + (n / top) ** 0.7 * a * 4.6 if n else 3
        P = lambda x, y, z=0: f"{ox + (x - y) * ux:.1f} {oy + (x + y) * uy - z:.1f}"
        x0, x1, y0, y1 = week + g, week + 1 - g, day + g, day + 1 - g
        t, l, r = LEVELS[level(n)]
        faces = (
            f'<path fill="{l}" d="M{P(x0, y1)}L{P(x1, y1)}L{P(x1, y1, h)}L{P(x0, y1, h)}Z"/>'
            f'<path fill="{r}" d="M{P(x1, y0)}L{P(x1, y1)}L{P(x1, y1, h)}L{P(x1, y0, h)}Z"/>'
            f'<path fill="{t}" d="M{P(x0, y0, h)}L{P(x1, y0, h)}L{P(x1, y1, h)}L{P(x0, y1, h)}Z"/>'
        )
        if n:
            base = P(week + 0.5, day + 1).split()[1]
            faces = f'<g class="b" style="transform-origin:0 {base}px;animation-delay:{depth * 0.05:.2f}s">{faces}</g>'
        out += faces
    total = sum(n for _, n in days)
    best_date, best = max(days, key=lambda d: d[1])
    best_label = dt.date.fromisoformat(best_date).strftime("%B %-d")
    tx, ty, big = title
    nx, ny = note
    font = (ROOT / "scripts" / "font.css").read_text()
    alt = f"{total} contributions in the last 13 weeks. Best day: {best_label}, {best}."
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{alt}">'
        f"<style>{font}text{{font-family:O;font-weight:500}}.u{{font-family:U;font-weight:600}}"
        "@keyframes g{0%{transform:scaleY(.02)}70%{transform:scaleY(1.06)}100%{transform:none}}"
        ".b{animation:g .9s cubic-bezier(.3,.7,.3,1) backwards}"
        "@media(prefers-reduced-motion:reduce){.b{animation:none}}</style>"
        '<defs><radialGradient id="bg" cx=".62" cy=".6" r=".8"><stop stop-color="#2f1c70"/><stop offset=".55" stop-color="#160e42"/><stop offset="1" stop-color="#0a0824"/></radialGradient></defs>'
        f'<rect width="{W}" height="{H}" rx="14" fill="url(#bg)"/>{out}'
        f'<text class="u" x="{tx}" y="{ty}" font-size="{big}" fill="#fff">{total}</text>'
        f'<text x="{tx + 2}" y="{ty + 30}" font-size="18" fill="#fff">contributions</text>'
        f'<text x="{tx + 2}" y="{ty + 54}" font-size="18" fill="#fff">in the last 13 weeks</text>'
        f'<text x="{nx}" y="{ny}" font-size="14.5" fill="#c9bdf5">Best day: {best_label}, {best} contributions</text></svg>'
    )
    (ROOT / "assets" / name).write_text(svg)


if __name__ == "__main__":
    data = json.loads(Path(sys.argv[1]).read_text()) if len(sys.argv) > 1 else fetch()
    data.sort()
    last = dt.date.fromisoformat(data[-1][0])
    start = last - dt.timedelta(days=(last.weekday() + 1) % 7 + 7 * (WEEKS - 1))
    data = [(d, n) for d, n in data if dt.date.fromisoformat(d) >= start]
    draw("skyline.svg", data, 880, 370, 500, 118, 29, (44, 92, 56), (46, 332))
    draw("skyline-phone.svg", data, 440, 460, 178, 226, 21, (30, 82, 54), (32, 434))
