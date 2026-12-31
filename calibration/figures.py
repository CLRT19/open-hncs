"""Draw the figures of the technical page from the data behind them.

    python -m calibration.figures    # rewrites docs/images/science-*.svg

The A7R III's sensitivities were measured by Weta Digital, and are part of rawtoaces-data (Apache-2.0).
They are downloaded once, into data/spectra/.
"""

import json
import os
import urllib.request

import colour
import numpy as np

from calibration.chart import FONT, IMAGES
from calibration.prepare import DATA
from hncs import LOOKS
from hncs.color import SRGB_TO_XYZ, apply_look, hsv_to_rgb, srgb_encode

SENSOR = ("https://raw.githubusercontent.com/AcademySoftwareFoundation/rawtoaces-data/"
          "e9b8503cf8a0641f40e5345d9757bde60c15f423/data/camera/Sony_ILCE-7RM3_380_780_5.json")
WAVELENGTHS = np.arange(380, 781, 5)
INK, TEXT, QUIET, LINE, ACCENT = "#ffffff", "#cccccc", "#a6a6a6", "#333333", "#ff7a1a"
RED, GREEN, BLUE = "#ff6b5e", "#4fc36b", "#6d9bff"
D50 = (0.3457, 0.3585)


def sensitivities():
    """What the A7R III's red, green and blue pixels respond to, at every wavelength."""
    path = os.path.join(DATA, "spectra", os.path.basename(SENSOR))
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        urllib.request.urlretrieve(SENSOR, path)
    with open(path, encoding="utf-8") as file:
        data = json.load(file)["spectral_data"]["data"]["main"]
    return np.array([data[str(wavelength)] for wavelength in WAVELENGTHS])


def eye():
    """The CIE 1931 standard observer."""
    shape = colour.SpectralShape(380, 780, 5)
    return colour.MSDS_CMFS["CIE 1931 2 Degree Standard Observer"].copy().align(shape).values


def closest_to_the_eye(sensor):
    """The mix of the three sensor curves that comes closest to the eye's. More than that no matrix can do."""
    mix = np.linalg.lstsq(sensor, eye(), rcond=None)[0]
    return sensor @ mix


def vora_value(sensor):
    """1 if the sensor tells apart exactly the colours that the eye tells apart, 0 if it tells apart none of them."""
    seen, wanted = (curves @ np.linalg.pinv(curves) for curves in (sensor, eye()))
    return float(np.trace(seen @ wanted) / 3)


def svg(width, height, label, parts):
    return "\n".join([f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" font-family="{FONT}" '
                      f'role="img" aria-label="{label}">', f'<rect width="{width}" height="{height}" fill="#000"/>',
                      *parts, "</svg>", ""])


def text(x, y, words, size=14, fill=TEXT, anchor="start", weight=400):
    return f'<text x="{x:.0f}" y="{y:.0f}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" font-weight="{weight}">{words}</text>'


def line(points, stroke, width=2, dash=""):
    path = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in points)
    dashes = f' stroke-dasharray="{dash}"' if dash else ""
    return f'<path d="{path}" fill="none" stroke="{stroke}" stroke-width="{width}" stroke-linejoin="round"{dashes}/>'


def spectra_figure():
    sensor = sensitivities()
    parts = []
    panels = (("What the sensor sees", sensor / sensor.max(), None),
              ("What the eye sees, and the closest the sensor can get", eye(), closest_to_the_eye(sensor)))
    for i, (title, curves, dashed) in enumerate(panels):
        left, top, width, height = 30 + i * 430, 60, 390, 230
        top_value = 1.05 if i == 0 else 1.9
        parts += [text(left, 34, title, 16, INK), line([(left, top + height), (left + width, top + height)], LINE, 1)]
        for wavelength in (400, 500, 600, 700):
            parts.append(text(left + (wavelength - 380) / 400 * width, top + height + 22, f"{wavelength} nm" if wavelength == 400 else wavelength, 13, QUIET, "middle"))
        for channel, stroke in enumerate((RED, GREEN, BLUE)):
            for values, dash in ((curves, ""), (dashed, "5 4")):
                if values is not None:
                    points = [(left + k / 80 * width, top + height * (1 - value / top_value)) for k, value in enumerate(values[:, channel])]
                    parts.append(line(points, stroke, 2, dash))
    parts += [line([(460, 332), (490, 332)], TEXT), text(498, 337, "the eye", 13),
              line([(570, 332), (600, 332)], TEXT, 2, "5 4"), text(608, 337, "the best mix of the sensor’s curves", 13)]
    label = ("Two charts of sensitivity against wavelength. Left: the red, green and blue pixels of the Sony A7R III. "
             "Right: the three curves of the human eye, and the best mix of the sensor’s curves, which misses them in places.")
    return svg(860, 352, label, parts)


def turn(rgb):
    """A colour for the page, from linear sRGB."""
    return "#" + "".join(f"{round(float(value) * 255):02x}" for value in srgb_encode(np.asarray(rgb)))


def look_figure(hues=24, longer=3):
    """What the table does: from every colour without it, a line to the same colour with it, in the a*b* plane of CIELAB.
    And what the curve does."""
    look, parts = LOOKS["x2d"], []
    unchanged = np.zeros_like(look.table)
    unchanged[..., 1:] = 1
    x0, y0, scale = 215, 235, 3.4
    parts += [text(30, 34, "What the table does to colours", 16, INK)]
    parts += [f'<circle cx="{x0}" cy="{y0}" r="{radius * scale:.0f}" fill="none" stroke="{LINE}"/>' for radius in (15, 30, 45)]
    for saturation in (0.25, 0.5, 0.75):
        hue = np.arange(hues) * 6 / hues
        rgb = hsv_to_rgb(hue, np.full(hues, saturation), np.full(hues, 0.14)).astype(np.float32)
        before, after = (apply_look(rgb, table, look.curve) for table in (unchanged, look.table))
        start, end = (colour.XYZ_to_Lab(linear @ SRGB_TO_XYZ.T, D50)[:, 1:] for linear in (before, after))
        for shade, from_, to in zip(before, start, end):
            (x, y), (dx, dy) = (x0 + from_[0] * scale, y0 - from_[1] * scale), (to - from_) * scale * longer
            parts += [line([(x, y), (x + dx, y - dy)], INK, 1.5),
                      f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="{turn(np.clip(shade * 1.6, 0, 1))}"/>']
    parts.append(text(x0, 436, f"Each line shows where a colour moves, drawn {longer} times longer than it is.", 13, QUIET, "middle"))

    left, top, size = 500, 65, 330
    parts += [text(left, 34, "What the curve does to brightness", 16, INK),
              line([(left, top + size), (left + size, top)], LINE, 1), line([(left, top), (left, top + size), (left + size, top + size)], LINE, 1)]
    for name, stroke, dash in (("x1d", QUIET, "5 4"), ("x2d", ACCENT, "")):
        curve = LOOKS[name].curve
        steps = np.linspace(0, 1, len(curve))
        parts.append(line([(left + x * size, top + size * (1 - y)) for x, y in zip(steps, curve)], stroke, 2.5, dash))
    parts += [text(left + 6, top + size + 22, "darker", 13, QUIET), text(left + size, top + size + 22, "brighter in the raw", 13, QUIET, "end"),
              line([(left + 20, top + 22), (left + 48, top + 22)], ACCENT, 2.5), text(left + 56, top + 27, "HNCS X2D II", 13),
              line([(left + 20, top + 46), (left + 48, top + 46)], QUIET, 2.5, "5 4"), text(left + 56, top + 51, "HNCS X1D", 13)]
    return svg(860, 452, "Left: a colour wheel on which most colours barely move, and greens and blues move a little. "
                         "Right: the tone curves of the two looks, both above the straight line, almost alike.", parts)


def main():
    figures = {"science-spectra": spectra_figure(), "science-look": look_figure()}
    for name, drawing in figures.items():
        with open(os.path.join(IMAGES, name + ".svg"), "w", encoding="utf-8") as file:
            file.write(drawing)
    print(f"The sensor's Vora value: {vora_value(sensitivities()):.2f}")


if __name__ == "__main__":
    main()
