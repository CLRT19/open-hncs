"""Step 5: look at the result of the test more closely.

    python -m calibration.details    # writes calibration/details.json

The photos, the look and the other projects are exactly those of calibration/benchmark.py, whose numbers come out
again as a check. Three questions are new. They were written down before the first run, and every answer is
published, also where HNCS does badly.

1. How far off is a photo without HNCS? Three yardsticks, with the same freedom to match each photo:
   "Adobe Standard" is what Lightroom makes of the raw by itself. "Curve only" is HNCS without its colour table.
   "No look" is Adobe's calibration alone.
2. How far off are the worst spots? The score is an average that counts rare colours more than their area. Here every
   usable spot counts the same, and we also give the 95th percentile and the share of spots that are off by more than 2.
3. Which colours are off, and in which direction? The families are defined below, by Hasselblad's colour and not by ours.
"""

import json
import os
import re
import urllib.request
from base64 import b64decode
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import torch

from calibration import benchmark, others
from calibration.evaluate import KINDS, WORKERS, average, differences, match
from calibration.fit import apply_conditions, fingerprint, lab, load_scenes, render
from calibration.prepare import BODIES
from hncs import LOOKS
from hncs.camera import load_calibration

RESULTS = os.path.join(os.path.dirname(__file__), "details.json")
YARDSTICKS = ("Adobe Standard", "Curve only", "No look")
VISIBLE = 2  # a difference that is easy to see
FEWEST_SPOTS, FEWEST_SHOOTS = 20, 3  # below these, a colour family is not reported

# Lightness, chroma and hue angle in CIELAB, D50. The hues surround the skin, foliage and blue sky patches of the
# ColorChecker (46 and 42, 119, 260) by 25 degrees, and skin reaches to 75 to include the people measured by
# Xiao et al. 2017 (Skin Research and Technology 23). The other limits are our own. Sand and wood look like skin here.
FAMILIES = {
    "skin": ((25, 85), (10, 40), (25, 75)),
    "foliage": ((15, 75), (10, 200), (94, 144)),
    "sky": ((40, 100), (10, 200), (235, 285)),
    "grey": ((0, 100), (0, 5), (0, 360)),
    "saturated": ((0, 100), (50, 200), (0, 360)),
    "highlights": ((80, 100), (0, 200), (0, 360)),
    "shadows": ((0, 20), (0, 200), (0, 360)),
}
# Adobe Standard has no tone curve of its own. Lightroom then uses this one, from Adobe's DNG SDK.
DEFAULT_CURVE = ("https://android.googlesource.com/platform/external/dng_sdk/+/refs/heads/main/source/dng_render.cpp"
                 "?format=TEXT")


def default_curve():
    path = os.path.join(others.FOLDER, "dng_render.cpp")
    if not os.path.exists(path):
        os.makedirs(others.FOLDER, exist_ok=True)
        with urllib.request.urlopen(DEFAULT_CURVE) as page, open(path, "wb") as file:
            file.write(b64decode(page.read()))
    with open(path, encoding="utf-8") as file:
        table = re.search(r"acr3_default::Evaluate.*?\{.*?\{(.*?)\}", file.read(), re.S)[1]
    values = [float(value) for value in re.findall(r"\d\.\d+", table)]
    return np.stack([np.linspace(0, 1, len(values)), values], 1).ravel()


def yardstick(name, scene):
    look = LOOKS[scene.look]
    table, curve = torch.tensor(look.table), torch.tensor(look.curve)
    if name == "Adobe Standard":
        return others.look({**load_calibration(BODIES[scene.body][0]), "ToneCurve": default_curve()})
    unchanged = torch.zeros_like(table)
    unchanged[..., 1:] = 1
    return lambda prophoto: render(unchanged, curve if name == "Curve only" else torch.linspace(0, 1, 2), prophoto)


def methods(scene):
    """{name: (method, photo)} for everything that is compared on this photo."""
    look = LOOKS[scene.look]
    table, curve = torch.tensor(look.table), torch.tensor(look.curve)
    found = {"HNCS": (lambda prophoto: render(table, curve, prophoto), scene)}
    found.update({name: others.prepare(name, scene) for name in others.PROFILES})
    found.update({name: (yardstick(name, scene), scene) for name in YARDSTICKS})
    return {name: pair for name, pair in found.items() if pair}


def polar(colours):
    """Lightness, chroma and hue angle."""
    return np.stack([colours[:, 0], np.hypot(colours[:, 1], colours[:, 2]),
                     np.degrees(np.arctan2(colours[:, 2], colours[:, 1])) % 360], 1)


def members(target):
    """{family: which spots belong to it}, from Hasselblad's own colours."""
    places = polar(target)
    return {name: np.all([(places[:, i] >= low) & (places[:, i] < high) for i, (low, high) in enumerate(limits)], 0)
            for name, limits in FAMILIES.items()}


def closer_look(method, scene, conditions, families):
    """All spots of one photo: how far off they are, and for every family also in which direction."""
    off = differences(method, scene, conditions)
    with torch.no_grad():
        ours = lab(method(apply_conditions(scene.source, scene.edge, conditions))).numpy()
    theirs = lab(scene.target).numpy()
    lighter, richer, _ = (polar(ours) - polar(theirs)).T
    # The hue difference as a distance, positive when the angle grows.
    hue = (theirs[:, 1] * ours[:, 2] - theirs[:, 2] * ours[:, 1]) / np.sqrt(
        np.maximum(np.hypot(*theirs[:, 1:].T) * np.hypot(*ours[:, 1:].T), 1e-6))
    result = {"mean": off.mean(), "95th percentile": np.percentile(off, 95), "visible": (off > VISIBLE).mean()}
    for name, chosen in families.items():
        if chosen.sum() >= FEWEST_SPOTS:
            result[name] = {"mean": off[chosen].mean(), "lighter": lighter[chosen].mean(),
                            "richer": richer[chosen].mean(), "hue": hue[chosen].mean()}
    return result


def examine(photo):
    """One photo, given twice: the spots of the test, and all of its spots."""
    torch.set_num_threads(1)
    scene, whole = photo
    families = members(lab(whole.target).numpy())
    wholes = methods(whole)
    result = {}
    for name, (method, prepared) in methods(scene).items():
        found = match(method, prepared)
        result[name] = {"score": {kind: float(differences(method, prepared, found[kind]).mean()) for kind in KINDS}}
        result[name].update({kind: closer_look(*wholes[name], found[kind], families) for kind in KINDS})
    return result


def mean_of(rows):
    """The average of nested results. A colour family that a photo does not have is left out for that photo."""
    result = {}
    for key in dict.fromkeys(key for row in rows for key in row):
        values = [row[key] for row in rows if key in row]
        result[key] = mean_of(values) if isinstance(values[0], dict) else float(np.mean(values))
    return result


def rounded(tree):
    return {key: rounded(value) if isinstance(value, dict) else round(value, 4) for key, value in tree.items()}


def summary(shoots, photographers):
    """Averages over shoots, and for every colour family the number of shoots and photographers behind them."""
    total = mean_of(list(shoots.values()))
    for kind in KINDS:
        for family in FAMILIES:
            having = [group for group, row in shoots.items() if family in row["HNCS"][kind]]
            for name in total:
                if len(having) < FEWEST_SHOOTS:
                    total[name][kind].pop(family, None)
                elif family in total[name][kind]:
                    total[name][kind][family] |= {"shoots": len(having), "people": len({photographers[g] for g in having})}
    return total


def look_closer(split):
    """{shoot: results}, and {shoot: photographer}."""
    scenes, wholes = (load_scenes(samples=count, split=split) for count in (1000, 10 ** 9))
    others.fetch()
    default_curve()
    with ProcessPoolExecutor(WORKERS) as pool:
        results = pool.map(examine, zip(scenes, wholes), chunksize=2)
        shoots = {}
        for scene, result in zip(scenes, results):
            shoots.setdefault(scene.group, []).append(result)
    return shoots, {scene.group: scene.photographer for scene in scenes}, scenes


def main():
    shoots, photographers, scenes = look_closer("test")
    with open(benchmark.RESULTS, encoding="utf-8") as file:
        recorded = json.load(file)["shoots"]
    found = list(benchmark.problems(scenes))
    for group, rows in shoots.items():
        for name in ("HNCS", *others.PROFILES):
            if name in rows[0] and average([row[name]["score"] for row in rows]) != recorded[group][name]:
                found.append(f"{name} on {group} differs from benchmark.json")
    if found:
        raise SystemExit("\n".join(["This is not the same test any more:", *found]))
    shoots = {group: mean_of(rows) for group, rows in sorted(shoots.items())}
    newer = [group for group in shoots if recorded[group]["body"] != "x1d"]
    parts = {"x2d": newer, "x1d": [group for group in shoots if group not in newer],
             "x2d without Thomas Hammoudi": [group for group in newer if "Hammoudi" not in photographers[group]]}
    with open(RESULTS, "w", encoding="utf-8") as file:
        json.dump({"looks": fingerprint(), **{part: rounded(summary({group: shoots[group] for group in groups}, photographers))
                                              for part, groups in parts.items()}, "shoots": rounded(shoots)}, file, indent=1)
        file.write("\n")


if __name__ == "__main__":
    main()
