"""Draws the last year of GitHub contributions as a pulse chart (assets/pulse.svg).

Run by .github/workflows/pulse.yml every day. Uses only the standard library.
Pass a JSON file of {"YYYY-MM-DD": count} to draw from saved data instead.
"""
import datetime as dt
import json
import os
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GLYPHS = json.loads((ROOT / "scripts/glyphs.json").read_text())
USER = os.environ.get("GITHUB_REPOSITORY_OWNER", "varunearle")
BLACK, RED, WHITE = "#050505", "#FF1530", "#FFFFFF"


def fetch():
    query = """query($u:String!){user(login:$u){contributionsCollection{
      contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}"""
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": query, "variables": {"u": USER}}).encode(),
        {"Authorization": "bearer " + os.environ["GITHUB_TOKEN"], "User-Agent": USER},
    )
    data = json.load(urllib.request.urlopen(req, timeout=30))
    if data.get("errors"):
        raise SystemExit(data["errors"])
    weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return {d["date"]: d["contributionCount"] for w in weeks for d in w["contributionDays"]}


def text(x, y, size, value, fill, style="text"):
    """Letters as shapes, so the chart never depends on a font loading."""
    out, scale = "", size / 1000
    for ch in value:
        width, path = GLYPHS[style][ch]
        out += f'<path transform="translate({x:.1f},{y}) scale({scale})" d="{path}" fill="{fill}"/>'
        x += width * scale
    return out


def draw(days):
    dates = sorted(days)
    weeks = [dates[i:i + 7] for i in range(0, len(dates), 7)]
    sums = [sum(days[d] for d in w) for w in weeks]
    total, top = sum(sums), max(max(sums), 1)
    w, base, height = 1200, 440, 250
    left, step = 40, (w - 90) / len(sums)
    peak = sums.index(max(sums))
    bars = ""
    for i, s in enumerate(sums):
        # Square root scale, so one busy week does not flatten the rest.
        h = 6 + height * (s / top) ** 0.5 if s else 6
        x, lean = left + i * step, h * 0.19
        bars += (f'<path d="M{x:.1f},{base}l{lean:.1f},{-h:.1f}h{step - 5:.1f}l{-lean:.1f},{h:.1f}z" '
                 f'fill="{WHITE if i == peak else RED}"/>')
    months, seen, last_x = "", dt.date.fromisoformat(dates[0]).month, -99
    for i, wk in enumerate(weeks):
        d = dt.date.fromisoformat(wk[0])
        if d.month != seen and i * step - last_x > 70 and i * step < 1080:
            last_x = i * step
            months += text(left + last_x, 486, 28, f"{d:%b}", WHITE)
        seen = d.month
    label = f"{total:,} contributions in the last year"
    (ROOT / "assets/pulse.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} 510" width="{w}" height="510" role="img" aria-label="{label}">'
        f'<title>{label}</title><rect width="{w}" height="510" fill="{BLACK}"/>{bars}{months}'
        f'<g transform="translate(68,0) skewX(-11)">{text(0, 122, 112, f"{total:,}", WHITE, "big")}</g>'
        f'{text(44, 172, 38, "contributions in the last year", RED)}{text(44, 218, 38, f"Best week: {top}", WHITE)}</svg>')


if __name__ == "__main__":
    draw(json.loads(Path(sys.argv[1]).read_text()) if len(sys.argv) > 1 else fetch())
