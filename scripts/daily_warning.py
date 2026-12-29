"""Show the next warning from warnings.txt in the profile image's terminal."""
import datetime as dt
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IMAGE = ROOT / "assets" / "night-run.svg"
GLYPHS = json.loads((ROOT / "scripts" / "glyphs.json").read_text())
WARNINGS = ROOT / "scripts" / "warnings.txt"

SIZE, LEFT, MAX_CHARS = 18, 64, 98
YELLOW, CREAM, GREY, PALE = "#e8cf78", "#f1ede1", "#7d8a7e", "#8d988c"


def text(runs, y):
    """Draw text as outlines, so it looks the same without the font installed."""
    if sum(len(words) for words, _ in runs) > MAX_CHARS:
        sys.exit(f"Too long to fit: {runs[-1][0]!r}")
    scale, x, out = SIZE / GLYPHS["unitsPerEm"], LEFT, []
    for words, colour in runs:
        for char in words:
            if char not in GLYPHS["paths"]:
                sys.exit(f"Cannot draw {char!r}. Use plain English letters and symbols.")
            if char != " ":
                out.append(f'<path transform="translate({x:.1f} {y}) scale({scale:.4f} {-scale:.4f})" '
                           f'fill="{colour}" d="{GLYPHS["paths"][char]}"/>')
            x += GLYPHS["advance"] * scale
    return "".join(out)


def main():
    jokes = [line.split("|", 1) for line in WARNINGS.read_text().splitlines()
             if "|" in line and not line.startswith("#")]
    if not jokes:
        sys.exit("warnings.txt has no jokes in it.")
    warning, tip = (part.strip() for part in jokes[dt.date.today().toordinal() % len(jokes)])
    drawn = (text([("warning", YELLOW), (": " + warning, CREAM)], 670)
             + text([("  = help: ", GREY), (tip, PALE)], 696))
    svg, found = re.subn(r"(<!--warning-->).*?(<!--/warning-->)",
                         lambda m: m[1] + drawn + m[2], IMAGE.read_text(), flags=re.S)
    if found != 1:
        sys.exit("The warning markers are missing from the image.")
    IMAGE.write_text(svg)
    print(f"{warning} | {tip}")


if __name__ == "__main__":
    main()
