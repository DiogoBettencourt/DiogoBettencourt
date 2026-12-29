"""Repaint the contribution graph inside the profile image.

Reads the public contribution calendar from GitHub and replaces the part of
the SVG between the graph markers. Private work is only counted, and only if
"Private contributions" is switched on in the profile's contribution settings.
"""
import datetime as dt
import json
import os
import random
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IMAGE = ROOT / "assets" / "night-terminal.svg"
GLYPHS = json.loads((ROOT / "scripts" / "glyphs.json").read_text())

GOLD, CREAM, GREY = "#d8bd5c", "#f1ede1", "#8d988c"
LEVELS = {
    "NONE": ["#1a3527", "#1d3b2b", "#17302a"],
    "FIRST_QUARTILE": ["#7a7430", "#857a30"],
    "SECOND_QUARTILE": ["#a98a30", "#b08d2a"],
    "THIRD_QUARTILE": ["#d8bd5c", "#e0c25a"],
    "FOURTH_QUARTILE": ["#f6e7b0", "#fff3c4"],
}
QUERY = """query($login: String!) { user(login: $login) { contributionsCollection {
  restrictedContributionsCount
  contributionCalendar { totalContributions weeks { contributionDays {
    date weekday contributionCount contributionLevel } } } } } }"""


def fetch(login, token):
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        answer = json.load(response)
    if answer.get("errors"):
        sys.exit(f"GitHub returned an error: {answer['errors']}")
    return answer["data"]["user"]["contributionsCollection"]


def text(runs, x, y, size):
    """Draw text as outlines, so it looks the same without the font installed."""
    scale, out = size / GLYPHS["unitsPerEm"], []
    for words, colour in runs:
        for char in words:
            if char != " ":
                out.append(f'<path transform="translate({x:.1f} {y}) scale({scale:.4f} {-scale:.4f})" '
                           f'fill="{colour}" d="{GLYPHS["paths"][char]}"/>')
            x += GLYPHS["advance"] * scale
    return "".join(out)


def longest_streak(days):
    best = run = 0
    for day in days:
        run = run + 1 if day["contributionCount"] else 0
        best = max(best, run)
    return best


def paint(calendar):
    weeks, out, last_label = calendar["weeks"], [], -9
    cell = 1072 / len(weeks)
    for w, week in enumerate(weeks):
        for day in week["contributionDays"]:
            brush = random.Random(day["date"])
            tilt, bend = brush.uniform(-3, .5), brush.uniform(-2.5, -.5)
            x, y = 67 + w * cell, 638 + day["weekday"] * 17 - tilt / 2
            out.append(f'<path d="M{x:.1f} {y:.1f}q5.8 {bend:.1f} 11.5 {tilt:.1f}" fill="none" '
                       f'stroke="{brush.choice(LEVELS[day["contributionLevel"]])}" '
                       f'stroke-width="{brush.uniform(6.5, 8.5):.1f}"/>')
            if day["date"].endswith("-01") and w - last_label > 2 and w < len(weeks) - 1:
                month = dt.date.fromisoformat(day["date"]).strftime("%b").lower()
                out.append(text([(month, GREY)], 66 + w * cell, 624, 13))
                last_label = w
    days = [d for week in weeks for d in week["contributionDays"]]
    top = max(days, key=lambda d: d["contributionCount"])
    when = dt.date.fromisoformat(top["date"])
    out.append(text([
        (f'{calendar["totalContributions"]:,}', GOLD), (" contributions   ", CREAM),
        (str(longest_streak(days)), GOLD), (" day streak   ", CREAM),
        ("busiest: ", GREY), (f'{when.day} {when.strftime("%b").lower()} ', CREAM),
        (f'({top["contributionCount"]})', GOLD)], 64, 786, 18))
    return "".join(out)


def main():
    if len(sys.argv) > 1:
        data = json.loads(Path(sys.argv[1]).read_text())
    else:
        data = fetch(os.environ["PROFILE_LOGIN"], os.environ["GITHUB_TOKEN"])
    calendar = data["contributionCalendar"]
    print(f'{calendar["totalContributions"]} contributions, '
          f'{data["restrictedContributionsCount"]} of them private')
    svg = IMAGE.read_text()
    svg, found = re.subn(r"(<!--graph-->).*?(<!--/graph-->)",
                         lambda m: m[1] + paint(calendar) + m[2], svg, flags=re.S)
    if found != 1:
        sys.exit("The graph markers are missing from the image.")
    IMAGE.write_text(svg)


if __name__ == "__main__":
    main()
