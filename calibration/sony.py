"""Step 6: what changes when the raw comes from a Sony A7R III?

    python -m calibration.sony    # writes calibration/sony.json

The test in calibration/benchmark.py starts from Hasselblad raws. Nobody has photographed one scene with both
cameras for us yet, so this is a simulation of it, on the one thing both cameras can be shown: a ColorChecker, a chart
of 24 paints whose colours are published. The Hasselblad half is real: an X2D II raw of the chart with Hasselblad's
own picture in it. The Sony half is calculated, from the measured sensitivity of the A7R III's sensor:

    red, green or blue = sum over all wavelengths of light x paint x sensitivity

Both then take the same way through OpenHNCS. The rules, fixed before the first run:

- The chart was photographed four times with the same settings. That is one test, not four.
- Its light is a lamp we do not know, of about 4200 K. We try several, each tinted to the measured colour. The main one
  is the lamp that best explains the Hasselblad raw. No Sony number and no finished picture has a say in that.
- The paints are the average of many charts measured by BabelColor, adjusted to the maker's values for charts made since
  November 2014. We also try them unadjusted, and a second set of measurements.
- The white balance of the Sony is set so that the grey patches get the same tint as on the Hasselblad. So the greys
  are not scored, only the 18 colours. We also try the tint that each camera would choose for the same setting.
- Brightness is matched for every patch, so that only colour is compared. We also try one exposure for the whole chart.
- We publish the main result and the range over all variants.

These four raws also helped to teach the look. That is fine for the question asked here, which is what a change of
camera costs, but the distance to Hasselblad's own picture is not a test of the look. Paint is not skin or leaves: two
cameras that agree on paint can still differ on those.
"""

import json
import os
from itertools import product

import colour
import cv2
import numpy as np
from colour.difference import delta_E_CIE2000
from scipy.optimize import least_squares

from calibration.figures import WAVELENGTHS, sensitivities
from calibration.fit import fingerprint
from calibration.prepare import BODIES, DATA
from calibration.same_scene import align, develop, hasselblad_picture
from openhncs import LOOKS
from openhncs.camera import load_calibration
from openhncs.color import PROPHOTO_TO_XYZ, SRGB_TO_XYZ, WARM_K, apply_look, calibrate, warm_weight
from openhncs.raw import decode

RESULTS = os.path.join(os.path.dirname(__file__), "sony.json")
PHOTOS = [os.path.join(DATA, "x2d", f"B_3132{n}.3FR") for n in (5, 6, 7, 8)]
CORNERS = np.float32([[107, 108], [535, 116], [531, 369], [100, 362]]) / 620  # the outer patches, in picture widths
HALF = 0.032  # half of what we read of a patch, in picture widths
COLOURS, GREYS = slice(0, 18), slice(19, 22)  # the greys used for white balance and exposure: neutral 8, 6.5 and 5
SONY, HASSELBLAD = "Sony ILCE-7RM3", BODIES["x2d"][0]
LAMPS = ("Blackbody", "Daylight", "LED-B2", "LED-B3", "LED-BH1", "LED-V2", "FL2", "FL11")
PAINTS = ("BabelColor, adjusted", "BabelColor", "Ohta, adjusted")
TINTS, EXPOSURES = ("same greys", "same setting"), ("every patch", "whole chart")
SHAPE = colour.SpectralShape(380, 780, 5)
D50 = np.array([0.3457, 0.3585])


def lab(xyz):
    return colour.XYZ_to_Lab(xyz, D50)


def seen(spectra, light):
    """XYZ of paints under a light, where a perfect white has Y = 1."""
    observer = colour.MSDS_CMFS["CIE 1931 2 Degree Standard Observer"].copy().align(SHAPE).values
    return (spectra * light) @ observer / (light @ observer[:, 1])


# --- The Hasselblad half: real photos ---------------------------------------------------------------

def patches(image):
    """The average of the middle of every patch, row by row."""
    width = image.shape[1]
    place = cv2.getPerspectiveTransform(np.float32([[0, 0], [5, 0], [5, 3], [0, 3]]), CORNERS * width)
    grid = np.float32([[column, row] for row in range(4) for column in range(6)])[None]
    half = HALF * width
    return np.array([image[round(y - half):round(y + half), round(x - half):round(x + half)].mean((0, 1))
                     for x, y in cv2.perspectiveTransform(grid, place)[0]])


def photographed():
    """The 24 patches as the X2D II recorded them, its white balance, and the patches in Hasselblad's picture."""
    raws, pictures = [], []
    for path in PHOTOS:
        developed, native = develop(path)
        picture = hasselblad_picture(path)
        size = picture.shape[1], picture.shape[0]
        matrix = align(developed @ PROPHOTO_TO_XYZ[1].astype(np.float32), picture @ SRGB_TO_XYZ[1].astype(np.float32))
        raws.append(patches(cv2.warpPerspective(native, matrix, size, flags=cv2.INTER_AREA | cv2.WARP_INVERSE_MAP)))
        pictures.append(patches(picture))
    return np.mean(raws, 0), np.asarray(decode(PHOTOS[0], half_size=True)[1][:3], dtype=float), np.mean(pictures, 0)


# --- The Sony half: calculated ------------------------------------------------------------------------

def paints(name):
    """How much of every wavelength each of the 24 paints reflects."""
    source = {"BabelColor": "BabelColor Average", "Ohta": "ColorChecker N Ohta"}[name.split(",")[0]]
    spectra = np.array([sd.copy().align(SHAPE).values for sd in colour.SDS_COLOURCHECKERS[source].values()])
    if "adjusted" not in name:
        return spectra
    chart = colour.CCS_COLOURCHECKERS["ColorChecker24 - After November 2014"]
    wanted = np.array([colour.xyY_to_XYZ(xyY) for xyY in chart.data.values()])
    light = colour.SDS_ILLUMINANTS["D50"].copy().align(SHAPE).values
    x = np.linspace(-1, 1, len(WAVELENGTHS))
    bends = np.stack([np.ones_like(x), x, x * x])  # a gentle change, so that the paint keeps its character

    def bend(paint, target):
        return paint * np.exp(least_squares(lambda c: lab(seen(paint * np.exp(c @ bends), light)) - lab(target), np.zeros(3)).x @ bends)
    return np.array([bend(paint, target) for paint, target in zip(spectra, wanted)])


def lamp(name, xy):
    """The spectrum of a lamp, tinted so that it has the measured colour."""
    if name in ("Blackbody", "Daylight"):
        kelvin = colour.temperature.xy_to_CCT_McCamy1992(xy)
        spectrum = (colour.sd_blackbody(kelvin, SHAPE) if name == "Blackbody" else
                    colour.sd_CIE_illuminant_D_series(colour.temperature.CCT_to_xy_CIE_D(kelvin), shape=SHAPE))
    else:
        spectrum = colour.SDS_ILLUMINANTS[name]
    light = spectrum.copy().align(SHAPE).values
    x = np.linspace(-1, 1, len(WAVELENGTHS))
    tint = np.stack([x, x * x])

    def miss(c):
        return colour.XYZ_to_xy(seen(np.ones((1, len(x))), light * np.exp(c @ tint))[0]) - xy
    light = light * np.exp(least_squares(miss, np.zeros(2)).x @ tint)
    return light / light.max()


def colour_of_light(neutral, profile):
    """Where a camera's response to white lies in the xy diagram, according to its profile."""
    neutral = np.asarray(neutral) / np.max(neutral)
    weight = warm_weight(profile, neutral)
    matrix = weight * profile["ColorMatrix1"] + (1 - weight) * profile["ColorMatrix2"]
    return colour.XYZ_to_xy(np.linalg.solve(matrix.reshape(3, 3), neutral))


def explains(light, spectra, native, profile):
    """How badly a lamp explains the Hasselblad raw: the spread of (calculated / recorded), brightness aside."""
    neutral = native[GREYS].mean(0)
    weight = warm_weight(profile, neutral / neutral.max())
    matrix = (weight * profile["ColorMatrix1"] + (1 - weight) * profile["ColorMatrix2"]).reshape(3, 3)
    ratio = np.log(np.maximum(seen(spectra, light) @ matrix.T, 1e-4) / native)
    return float((ratio - ratio.mean(1, keepdims=True))[COLOURS].std())


def gains_for(native, wanted, profile):
    """The white balance that gives the grey patches the tint they have in `wanted`, in calibrated colours."""
    def ratios(calibrated):
        grey = calibrated[GREYS].mean(0)
        return np.log(grey[[0, 2]] / grey[1])
    start = np.log(native[GREYS].mean(0)[1] / native[GREYS].mean(0)[[0, 2]])

    def miss(gains):
        return ratios(calibrate(native, np.exp([gains[0], 0, gains[1]]), profile)) - ratios(wanted)
    found = least_squares(miss, start).x
    return np.exp([found[0], 0, found[1]])


def same_setting(white_balance, profile):
    """The gains of a Sony that is set to the same light as the Hasselblad was."""
    response = lamp("Daylight", colour_of_light(1 / white_balance, profile)) @ sensitivities()
    return response[1] / response


# --- The comparison -------------------------------------------------------------------------------------

def difference(ours, theirs):
    """Per patch, for the 18 colours, between two sets of linear sRGB or XYZ values."""
    return delta_E_CIE2000(lab(ours), lab(theirs))[COLOURS]


def describe(values):
    return {"mean": round(float(values.mean()), 3), "median": round(float(np.median(values)), 3), "worst": round(float(values.max()), 3)}


def brightness(xyz):
    return xyz[:, 1:2]


def develop_patches(calibrated, exposure, look):
    return apply_look(calibrated.astype(np.float32), look.table, look.curve, exposure) @ SRGB_TO_XYZ.T


def compare(native, white_balance, picture, light, spectra, tint, exposure):
    """Everything for one choice of lamp, paints, tint and exposure."""
    look, hasselblad, sony = LOOKS["x2d"], load_calibration(HASSELBLAD), load_calibration(SONY)
    picture = picture @ SRGB_TO_XYZ.T
    real = calibrate(native, white_balance, hasselblad)
    recorded = (spectra * light) @ sensitivities()
    recorded /= recorded.max() / 0.5
    gains = gains_for(recorded, real, sony) if tint == "same greys" else same_setting(white_balance, hasselblad)

    def match(calibrated, wanted):
        """Set the brightness."""
        ratio = brightness(wanted @ PROPHOTO_TO_XYZ.T) / brightness(calibrated @ PROPHOTO_TO_XYZ.T)
        return calibrated * (ratio if exposure == "every patch" else ratio[GREYS].mean())
    simulated = match(calibrate(recorded, gains, sony), real)

    # One exposure of the look, chosen on the greys of the Hasselblad raw, for both cameras.
    steps = np.arange(-2, 3, 0.01)
    ev = steps[np.argmin([np.abs(brightness(develop_patches(real, step, look)) - brightness(picture))[GREYS].sum() for step in steps])]
    from_hasselblad, from_sony = (develop_patches(calibrated, ev, look) for calibrated in (real, simulated))
    return {"before the look": difference(simulated @ PROPHOTO_TO_XYZ.T, real @ PROPHOTO_TO_XYZ.T),
            "after the look": difference(from_sony, from_hasselblad),
            "Sony to Hasselblad's picture": difference(from_sony, picture),
            "Hasselblad to Hasselblad's picture": difference(from_hasselblad, picture),
            "patches": {"Hasselblad's picture": picture, "from the Sony": from_sony, "from the Hasselblad": from_hasselblad}}


def main():
    native, white_balance, picture = photographed()
    profile = load_calibration(HASSELBLAD)
    xy = colour_of_light(native[GREYS].mean(0), profile)
    spectra = {name: paints(name) for name in PAINTS}
    lights = {name: lamp(name, xy) for name in LAMPS}
    fits = {name: explains(light, spectra[PAINTS[0]], native, profile) for name, light in lights.items()}
    order = sorted(fits, key=fits.get)
    kinds = ("before the look", "after the look", "Sony to Hasselblad's picture", "Hasselblad to Hasselblad's picture")
    results = {choice: compare(native, white_balance, picture, lights[choice[0]], spectra[choice[1]], *choice[2:])
               for choice in product(LAMPS, PAINTS, TINTS, EXPOSURES)}
    main_choice = (order[0], PAINTS[0], TINTS[0], EXPOSURES[0])
    best = results[main_choice]
    names = list(colour.SDS_COLOURCHECKERS["BabelColor Average"])
    report = {
        "looks": fingerprint(),
        "light": {"xy": np.round(xy, 4).tolist(), "kelvin": round(float(colour.temperature.xy_to_CCT_McCamy1992(xy))),
                  "how badly each lamp explains the Hasselblad raw": {name: round(fits[name], 4) for name in order},
                  "identified": fits[order[1]] > 1.1 * fits[order[0]]},
        "main": {"choice": main_choice, **{kind: describe(best[kind]) for kind in kinds}},
        "range of the mean over all choices": {kind: [round(float(f([row[kind].mean() for row in results.values()])), 3)
                                                      for f in (np.min, np.median, np.max)] for kind in kinds},
        "every choice": [{"choice": choice, **{kind: round(float(row[kind].mean()), 3) for kind in kinds}}
                         for choice, row in results.items()],
        "patches": [{"name": name, "at the limit of sRGB": bool(picture[i].min() <= 0.001 or picture[i].max() >= 0.97), **{kind: round(float(best[kind][i]), 3) for kind in kinds[:3] if i < 18},
                     **{what: np.round(lab(values[i]), 2).tolist() for what, values in best["patches"].items()}}
                    for i, name in enumerate(names)],
    }
    with open(RESULTS, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=1)
        file.write("\n")
    print(json.dumps({key: report[key] for key in ("light", "main", "range of the mean over all choices")}, indent=1))


if __name__ == "__main__":
    main()
