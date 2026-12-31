"""Draws the last year of GitHub contributions as a activity chart (assets/activity.svg).

Run by .github/workflows/activity.yml every day. Uses only the standard library.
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
PAPER, BLUE, INK, PALE = "#F1F3F6", "#1747FF", "#0E1116", "#B9C6F2"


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
    w, base, height = 1200, 300, 150
    left, step = 56, (w - 112) / len(sums)
    bars = ""
    for i, s in enumerate(sums):
        # Square root scale, so one busy week does not flatten the rest.
        h = 6 + height * (s / top) ** 0.5 if s else 6
        bars += (f'<rect x="{left + i * step:.1f}" y="{base - h:.1f}" width="{step - 6:.1f}" height="{h:.1f}" rx="3" '
                 f'fill="{BLUE if s else PALE}"/>')
    months, seen, last_x = "", dt.date.fromisoformat(dates[0]).month, -99
    for i, wk in enumerate(weeks):
        d = dt.date.fromisoformat(wk[0])
        if d.month != seen and i * step - last_x > 70 and i * step < 1080:
            last_x = i * step
            months += text(left + last_x, 344, 26, f"{d:%b}", INK)
        seen = d.month
    label = f"{total:,} contributions in the last year"
    (ROOT / "assets/activity.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} 380" width="{w}" height="380" role="img" aria-label="{label}">'
        f'<title>{label}</title><rect width="{w}" height="380" rx="14" fill="{PAPER}"/>{bars}{months}'
        f'{text(56, 92, 60, f"{total:,}", INK, "big")}{text(56, 132, 30, "contributions in the last year", INK)}</svg>')


if __name__ == "__main__":
    draw(json.loads(Path(sys.argv[1]).read_text()) if len(sys.argv) > 1 else fetch())
