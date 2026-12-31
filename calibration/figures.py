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
from openhncs import LOOKS
from openhncs.color import SRGB_TO_XYZ, apply_look, hsv_to_rgb, srgb_encode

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


def svg(height, label, parts):
    """440 units wide and shown a little larger, so that the words stay readable on a phone."""
    return "\n".join([f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 440 {height}" width="600" height="{height * 600 / 440:.0f}" '
                      f'font-family="{FONT}" role="img" aria-label="{label}">', f'<rect width="440" height="{height}" fill="#000"/>',
                      *parts, "</svg>", ""])


def text(x, y, words, size=14, fill=TEXT, anchor="start", weight=400):
    return f'<text x="{x:.0f}" y="{y:.0f}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" font-weight="{weight}">{words}</text>'


def line(points, stroke, width=2, dash=""):
    path = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in points)
    dashes = f' stroke-dasharray="{dash}"' if dash else ""
    return f'<path d="{path}" fill="none" stroke="{stroke}" stroke-width="{width}" stroke-linejoin="round"{dashes}/>'


def spectrum(curves, dashed, most, label, parts=()):
    """Three curves against wavelength, and three more as dashed lines."""
    left, top, width, height = 20, 20, 400, 250
    parts = [line([(left, top + height), (left + width, top + height)], LINE, 1), *parts]
    for wavelength in (400, 500, 600, 700):
        words = f"{wavelength} nm" if wavelength == 400 else wavelength
        parts.append(text(left + (wavelength - 380) / 400 * width, top + height + 22, words, 14, QUIET, "middle"))
    for values, dash in ((curves, ""), (dashed, "5 4")):
        for channel, stroke in enumerate((RED, GREEN, BLUE)):
            if values is not None:
                points = [(left + k / 80 * width, top + height * (1 - value / most)) for k, value in enumerate(values[:, channel])]
                parts.append(line(points, stroke, 2, dash))
    return svg(300, label, parts)


def sensor_figure():
    sensor = sensitivities()
    return spectrum(sensor / sensor.max(), None, 1.05, "Sensitivity against wavelength for the blue, green and red pixels of the Sony A7R III.")


def eye_figure():
    key = [line([(270, 34), (300, 34)], TEXT), text(308, 39, "the eye"),
           line([(270, 58), (300, 58)], TEXT, 2, "5 4"), text(308, 63, "the sensor’s best")]
    return spectrum(eye(), closest_to_the_eye(sensitivities()), 1.9, "The three curves of the human eye, and the best mix of the "
                    "sensor’s curves. The two are close, but do not match everywhere.", key)


def turn(rgb):
    """A colour for the page, from linear sRGB."""
    return "#" + "".join(f"{round(float(value) * 255):02x}" for value in srgb_encode(np.asarray(rgb)))


def table_figure(hues=24, longer=3):
    """From every colour without the table, a line to the same colour with it, in the a*b* plane of CIELAB."""
    look = LOOKS["x2d"]
    unchanged = np.zeros_like(look.table)
    unchanged[..., 1:] = 1
    x0, y0, scale = 215, 210, 3.5
    parts = [f'<circle cx="{x0}" cy="{y0}" r="{radius * scale:.0f}" fill="none" stroke="{LINE}"/>' for radius in (15, 30, 45)]
    for saturation in (0.25, 0.5, 0.75):
        hue = np.arange(hues) * 6 / hues
        rgb = hsv_to_rgb(hue, np.full(hues, saturation), np.full(hues, 0.14)).astype(np.float32)
        before, after = (apply_look(rgb, table, look.curve) for table in (unchanged, look.table))
        start, end = (colour.XYZ_to_Lab(linear @ SRGB_TO_XYZ.T, D50)[:, 1:] for linear in (before, after))
        for shade, from_, to in zip(before, start, end):
            (x, y), (dx, dy) = (x0 + from_[0] * scale, y0 - from_[1] * scale), (to - from_) * scale * longer
            parts += [line([(x, y), (x + dx, y - dy)], INK, 1.5),
                      f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="{turn(np.clip(shade * 1.6, 0, 1))}"/>']
    parts.append(text(220, 424, f"Each line is drawn {longer} times longer than the move.", 14, QUIET, "middle"))
    return svg(440, "A colour wheel. A line from each colour shows where the table moves it. Most move only a little.", parts)


def curve_figure():
    left, top, size = 50, 20, 340
    parts = [line([(left, top + size), (left + size, top)], LINE, 1),
             line([(left, top), (left, top + size), (left + size, top + size)], LINE, 1)]
    for name, stroke, dash in (("x1d", QUIET, "5 4"), ("x2d", ACCENT, "")):
        curve = LOOKS[name].curve
        steps = np.linspace(0, 1, len(curve))
        parts.append(line([(left + x * size, top + size * (1 - y)) for x, y in zip(steps, curve)], stroke, 2.5, dash))
    parts += [text(left, top + size + 24, "dark in the raw", 14, QUIET), text(left + size, top + size + 24, "bright", 14, QUIET, "end"),
              line([(left + 20, top + 22), (left + 48, top + 22)], ACCENT, 2.5), text(left + 56, top + 27, "OpenHNCS X2D II"),
              line([(left + 20, top + 48), (left + 48, top + 48)], QUIET, 2.5, "5 4"), text(left + 56, top + 53, "OpenHNCS X1D")]
    return svg(400, "The tone curves of the two looks, almost alike. They darken the shadows a little and lift the rest.", parts)


FIGURES = {"science-sensor": sensor_figure, "science-eye": eye_figure, "science-table": table_figure, "science-curve": curve_figure}


def main():
    for name, draw in FIGURES.items():
        with open(os.path.join(IMAGES, name + ".svg"), "w", encoding="utf-8") as file:
            file.write(draw())
    print(f"The sensor's Vora value: {vora_value(sensitivities()):.2f}")


if __name__ == "__main__":
    main()
