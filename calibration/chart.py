"""Draw the README's accuracy chart from the recorded scores.

    python -m calibration.chart    # rewrites docs/images/accuracy-light.svg and accuracy-dark.svg
"""

import json
import os

FOLDER = os.path.dirname(__file__)
IMAGES = os.path.join(FOLDER, "..", "docs", "images")
OTHERS = {  # name in baselines.json: (name in the chart, who made it)
    "ThomasHMD": ("Lightroom profile", "ThomasHMD"),
    "baoraven": ("Sony A7C II profile", "baoraven"),
    "Original repo": ("Original HNCS repo", "songjiun10-collab"),
}
FONT = "-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif"
THEMES = {  # text, quiet text, our bar, the other bars
    "light": ("#191919", "#666666", "#f47230", "#c9c9c9"),
    "dark": ("#efefef", "#9c9c9c", "#e76624", "#4a4a4a"),
}
LEFT, SCALE, ROW, BAR = 210, 112, 56, 24


def rows():
    """[(name, maker, average difference)], ours first, for the X2D II look."""
    def average(scores):
        return sum(scores[shoot]["matched"] for shoot in shoots) / len(shoots)

    with open(os.path.join(FOLDER, "scores.json"), encoding="utf-8") as file:
        ours = json.load(file)["fixed tone"]
    with open(os.path.join(FOLDER, "baselines.json"), encoding="utf-8") as file:
        others = json.load(file)
    shoots = [shoot for shoot, row in ours.items() if row["body"] != "x1d"]
    return [("HNCS", "this project", average(ours)),
            *((name, maker, average(others[key])) for key, (name, maker) in OTHERS.items())]


def draw(theme):
    ink, quiet, accent, grey = THEMES[theme]
    data = rows()
    label = ", ".join(f"{name} by {maker} {value:.1f}" if i else f"{name}, {maker}, {value:.1f}"
                      for i, (name, maker, value) in enumerate(data))
    lines = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 860 {40 + ROW * len(data)}" font-family="{FONT}" '
             f'role="img" aria-label="Average colour difference from Hasselblad, lower is closer: {label}">',
             f'<text y="18" font-size="15" fill="{quiet}">'
             "Average colour difference from Hasselblad’s own rendering. Shorter is closer.</text>"]
    for i, (name, maker, value) in enumerate(data):
        top, width = 48 + i * ROW, value * SCALE
        weight, fill = (600, accent) if i == 0 else (400, grey)
        lines += [
            f'<text y="{top + 10}" font-size="17" font-weight="{weight}" fill="{ink}">{name}</text>',
            f'<text y="{top + 28}" font-size="13" fill="{quiet}">{maker if i == 0 else "by " + maker}</text>',
            f'<path d="M{LEFT} {top}h{width - 4:.1f}a4 4 0 0 1 4 4v{BAR - 8}a4 4 0 0 1-4 4h-{width - 4:.1f}z" fill="{fill}"/>',
            f'<text x="{LEFT + width + 12:.1f}" y="{top + 18}" font-size="17" font-weight="{weight}" fill="{ink}">'
            f"{value:.1f}</text>",
        ]
    return "\n".join([*lines, "</svg>", ""])


def main():
    for theme in THEMES:
        with open(os.path.join(IMAGES, f"accuracy-{theme}.svg"), "w", encoding="utf-8") as file:
            file.write(draw(theme))


if __name__ == "__main__":
    main()
