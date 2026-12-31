"""Draw the README's accuracy chart from the results of the test.

    python -m calibration.chart    # rewrites docs/images/accuracy-light.svg and accuracy-dark.svg
"""

import json
import os

FOLDER = os.path.dirname(__file__)
IMAGES = os.path.join(FOLDER, "..", "docs", "images")
PROJECTS = {  # name in benchmark.json: (name in the chart, what it is)
    "OpenHNCS": ("OpenHNCS", "this project"),
    "ThomasHMD": ("Lightroom profile", "by ThomasHMD, for the X2D II"),
    "baoraven": ("Sony A7C II profile", "by baoraven, from a phone"),
    "fishvivfish": ("Lightroom look", "by fishvivfish, the version for daylight"),
}
YARDSTICKS = {  # the same, in details.json
    "Curve only": ("OpenHNCS without its colour table", "only its tone curve"),
    "Adobe Standard": ("Adobe Standard", "Adobe’s plain profile, rendered by us"),
    "No look": ("No look at all", "neutral colour, no contrast"),
}
BEFORE = "Original repo"  # it needs raw files, so it is compared only on the shoots where it could be tested
FONT = "-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif"
THEMES = {  # text, quiet text, our bar, the other projects, the yardsticks
    "light": ("#191919", "#666666", "#f47230", "#a8a8a8", "#dedede"),
    "dark": ("#efefef", "#9c9c9c", "#e76624", "#6a6a6a", "#454545"),
}
LEFT, SCALE, ROW, BAR, GAP = 330, 100, 52, 24, 22
HEADING = 34


def average(shoots, name):
    return sum(row[name]["matched"] for row in shoots) / len(shoots)


def groups():
    """[(heading, [(name, what it is, average difference, which colour)])].

    OpenHNCS and ThomasHMD both learned from other photos by Thomas Hammoudi, so the ones kept aside stand apart from
    the photos by people nobody learned from.
    """
    with open(os.path.join(FOLDER, "benchmark.json"), encoding="utf-8") as file:
        shoots = list(json.load(file)["shoots"].values())
    with open(os.path.join(FOLDER, "details.json"), encoding="utf-8") as file:
        yardsticks = json.load(file)["x2d without Thomas Hammoudi"]
    newer = [row for row in shoots if row["body"] != "x1d"]
    theirs = [row for row in newer if "Hammoudi" in row["photographer"]]
    fresh = [row for row in newer if row not in theirs]
    both = [row for row in shoots if BEFORE in row]

    def size(part):
        return f"{sum(row['photos'] for row in part)} photos from {len(part)} shoots"

    def projects(part):
        return [(*words, average(part, key), int(key != "OpenHNCS")) for key, words in PROJECTS.items()]
    return [
        (f"By photographers none of the projects learned from: {size(fresh)}",
         projects(fresh) + [(*words, yardsticks[key]["score"]["matched"], 2) for key, words in YARDSTICKS.items()]),
        (f"Photos that ThomasHMD kept aside for testing: {size(theirs)}", projects(theirs)),
        (f"Photos on which the original repo could be tested: {size(both)}, old and new cameras",
         [("OpenHNCS", "this project", average(both, "OpenHNCS"), 0),
          (BEFORE, "by songjiun10-collab, where this project began", average(both, BEFORE), 1)]),
    ]


def describe():
    """The chart in words."""
    return ". ".join(f"{heading}: " + "; ".join(f"{name}, {what}, {value:.1f}" for name, what, value, _ in rows)
                     for heading, rows in groups())


def draw(theme):
    ink, quiet, accent, *greys = THEMES[theme]
    lines, top = [], 44
    for heading, rows in groups():
        lines.append(f'<text y="{top + 4}" font-size="15" font-weight="600" fill="{quiet}">{heading}</text>')
        top += HEADING
        for i, (name, what, value, shade) in enumerate(rows):
            if i and shade > rows[i - 1][3] > 0:
                top += GAP // 2  # the yardsticks stand a little apart
            weight, width = 400 if shade else 600, value * SCALE
            lines += [
                f'<text y="{top + 10}" font-size="17" font-weight="{weight}" fill="{ink}">{name}</text>',
                f'<text y="{top + 28}" font-size="13" fill="{quiet}">{what}</text>',
                f'<path d="M{LEFT} {top}h{width - 4:.1f}a4 4 0 0 1 4 4v{BAR - 8}a4 4 0 0 1-4 4h-{width - 4:.1f}z" '
                f'fill="{(accent, *greys)[shade]}"/>',
                f'<text x="{LEFT + width + 12:.1f}" y="{top + 18}" font-size="17" font-weight="{weight}" fill="{ink}">'
                f"{value:.1f}</text>",
            ]
            top += ROW
        top += GAP
    return "\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 860 {top - 2 * GAP}" font-family="{FONT}" role="img" '
        f'aria-label="Average colour difference from Hasselblad on Hasselblad raw files, lower is closer. {describe()}">',
        f'<text y="16" font-size="15" fill="{quiet}">'
        "On Hasselblad raw files: average colour difference from Hasselblad’s own version. Shorter is closer.</text>",
        *lines, "</svg>", ""])


def main():
    for theme in THEMES:
        with open(os.path.join(IMAGES, f"accuracy-{theme}.svg"), "w", encoding="utf-8") as file:
            file.write(draw(theme))


if __name__ == "__main__":
    main()
