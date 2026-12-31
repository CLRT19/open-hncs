"""Draw the figures of "How we made it".

    python -m calibration.story    # rewrites docs/images/story-*.svg

The colours of story-colours are read from the training photos, so that figure needs data/pairs (see prepare.py).
story-blue compares the look with the one of version 1.5.0, which is read from the project's history.
"""

import io
import json
import os
import subprocess

import numpy as np

from calibration.chart import FOLDER, IMAGES
from calibration.figures import ACCENT, INK, LINE, QUIET, line, svg, text, turn
from openhncs import LOOKS
from openhncs.color import PROPHOTO_TO_SRGB, SRGB_TO_XYZ, apply_look, hsv_to_rgb, rgb_to_hsv, srgb_decode, srgb_encode

BEFORE = "benchmark-frozen:hncs/looks.npz"  # the look of version 1.5.0
FAINT = "#4d4d4d"


def dots(y, colours, step=29):
    return [f'<circle cx="{16 + i % 15 * step}" cy="{y + i // 15 * step}" r="9" fill="{shade}"/>' for i, shade in enumerate(colours)]


def key(x, y, shade, words):
    return [f'<circle cx="{x + 6}" cy="{y - 5}" r="6" fill="{shade}"/>', text(x + 20, y, words)]


def samples_figure():
    """The software tags inside the 13 official sample pictures."""
    parts = dots(20, [ACCENT] * 9 + [INK] * 4) + key(8, 72, ACCENT, "9 saved by Photoshop or Lightroom") + key(8, 98, INK, "4 without a trace of them")
    return svg(110, "13 dots. 9 are orange: saved by Photoshop or Lightroom. 4 are white: without a trace of them.", parts)


def test_figure():
    """The first test had 29 shoots with newer cameras. Today's has 20."""
    with open(os.path.join(FOLDER, "benchmark.json"), encoding="utf-8") as file:
        now = [row for row in json.load(file)["shoots"].values() if row["body"] != "x1d"]
    theirs = sum("Hammoudi" in row["photographer"] for row in now)
    parts = [text(7, 18, "Our first test", 16, INK), *dots(42, [ACCENT] * 16 + [INK] * 13),
             *key(8, 112, ACCENT, "16 shoots by one photographer"), *key(8, 138, INK, "13 shoots by others"),
             text(7, 190, "The test today", 16, INK), *dots(214, [INK] * (len(now) - theirs) + [FAINT] * theirs),
             *key(8, 284, INK, f"{len(now) - theirs} shoots by people the look has never seen"),
             *key(8, 310, FAINT, f"{theirs} shoots that ThomasHMD set aside, scored separately")]
    return svg(322, f"Dots for the shoots in each test. In the first, 16 of 29 are by one photographer. Today, {len(now) - theirs} are by people "
                    f"the look has never seen, and {theirs} more are scored separately.", parts)


def colours_figure(columns=8, rows=4):
    """Real spots of the training photos: on the left as the raw file has them, on the right as Hasselblad shows them."""
    from calibration.fit import load_scenes
    scenes = load_scenes(4000)
    raw = np.concatenate([scene.source.numpy() @ PROPHOTO_TO_SRGB.T for scene in scenes])
    shown = np.concatenate([scene.target.numpy() for scene in scenes])
    good = (raw.min(1) > 0) & (shown.min(1) > 0.002) & (raw.max(1) < 1) & (shown.max(1) < 0.98)
    raw, shown = raw[good], shown[good]
    hue, saturation, _ = rgb_to_hsv(shown.astype(np.float32))
    light = srgb_encode(shown @ SRGB_TO_XYZ[1])
    pairs = np.concatenate([srgb_encode(raw), srgb_encode(shown)], 1)
    parts, wide, high, gap = [], 48, 48, 6.8
    for i in range(columns * rows):
        row, column = divmod(i, columns)
        distance = np.hypot(np.abs((hue - i * 6 / (columns * rows) + 3) % 6 - 3) * 4,
                            (saturation - (0.55, 0.8)[(row + column) % 2]) * 4) + np.abs(light - 0.55)
        near = np.argsort(distance)[:300]  # the most typical one of 300 similar spots
        spot = near[np.abs(pairs[near] - np.median(pairs[near], 0)).sum(1).argmin()]
        x, y = 4 + column * (wide + gap), 4 + row * (high + gap)
        parts += [f'<rect x="{x:.1f}" y="{y:.1f}" width="{wide / 2 + 0.5}" height="{high}" fill="{turn(raw[spot])}"/>',
                  f'<rect x="{x + wide / 2:.1f}" y="{y:.1f}" width="{wide / 2}" height="{high}" fill="{turn(shown[spot])}"/>']
    return svg(round(4 + rows * (high + gap)), f"{columns * rows} squares of every hue. The left half of each is a colour as the raw file has it, "
               "the right half the same spot in Hasselblad’s picture. Most are brighter and stronger there.", parts)


def blue_figure(hue=250, saturation=0.89):
    """How bright a strong blue looks on the screen while its light is turned up. This is the blue that was worst in 1.5.0."""
    old = np.load(io.BytesIO(subprocess.run(["git", "show", BEFORE], capture_output=True, check=True, cwd=FOLDER).stdout))
    light = np.linspace(0.3, 1, 106)
    blue = hsv_to_rgb(np.full(len(light), hue / 60), np.full(len(light), saturation), srgb_decode(light)).astype(np.float32)
    left, top, width, height = 8, 66, 424, 190
    parts = [line([(left, top + height), (left + width, top + height)], LINE, 1),
             line([(left, 16), (left + 28, 16)], ACCENT, 2.5), text(left + 38, 21, "now"),
             line([(left, 42), (left + 28, 42)], QUIET, 2.5, "5 4"), text(left + 38, 47, "version 1.5.0")]
    for table, curve, stroke, dash in ((old["x2d_table"], old["x2d_curve"], QUIET, "5 4"),
                                       (LOOKS["x2d"].table, LOOKS["x2d"].curve, ACCENT, "")):
        shown = apply_look(blue, table, curve)
        bright = 255 * srgb_encode(shown @ SRGB_TO_XYZ[1])
        parts.append(line([(left + (x - 0.3) / 0.7 * width, top + height * (1 - (y - 10) / 90)) for x, y in zip(light, bright)], stroke, 2.5, dash))
    parts += [text(left, top + height + 22, "less light", 14, QUIET), text(left + width, top + height + 22, "more light", 14, QUIET, "end")]
    return svg(286, "Brightness on the screen against the light of a blue lamp. In version 1.5.0 the line falls near the end. Now it keeps rising.", parts)


FIGURES = {"story-samples": samples_figure, "story-test": test_figure, "story-colours": colours_figure,
           "story-blue": blue_figure}


def main():
    for name, draw in FIGURES.items():
        with open(os.path.join(IMAGES, name + ".svg"), "w", encoding="utf-8") as file:
            file.write(draw())


if __name__ == "__main__":
    main()
