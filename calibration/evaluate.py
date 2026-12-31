"""Step 3: score the looks on scenes they have never seen.

    python -m calibration.evaluate                    # rewrites calibration/scores.json
    python -m calibration.evaluate --cube other.cube  # also score a LUT, without saving

For every scene, the look is fitted again without it, then used to render it. The score is the
mean CIEDE2000 between that render and Hasselblad's own. Each method may choose the exposure
that suits it best on each scene, so the scores compare colour and contrast, not brightness.
"""

import argparse
import json
import math
import os
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import torch
from colour.difference import delta_E_CIE2000

from calibration.fit import fit, lab, load_scenes
from hncs.color import PROPHOTO_TO_SRGB, apply_look, apply_tone_curve, srgb_decode, srgb_encode

FOLDER = os.path.dirname(__file__)
SCORES = os.path.join(FOLDER, "scores.json")
BASELINES = os.path.join(FOLDER, "baselines.json")
_scenes = None


def _load():
    global _scenes
    if _scenes is None:  # once per worker process
        torch.set_num_threads(1)
        _scenes = load_scenes(samples=1000)
    return _scenes


def to_lab(linear_srgb):
    return lab(torch.tensor(np.asarray(linear_srgb, dtype=np.float32))).numpy()


def delta_e(linear_srgb, target_lab):
    return float(delta_E_CIE2000(to_lab(linear_srgb), target_lab).mean())


def score_held_out(group):
    """Fit without one group of scenes, then score the look on its first scene."""
    scenes = _load()
    test = next(scene for scene in scenes if scene.group == group)
    table, curve = fit([scene for scene in scenes if scene.group != group])[test.body]
    source, target = test.source.numpy(), to_lab(test.target)

    def error(ev):
        return delta_e(apply_look(source, table, curve, ev), target)

    coarse = min(np.arange(-2.5, 3, 0.25), key=error)
    return min(error(ev) for ev in np.arange(coarse - 0.25, coarse + 0.26, 0.05))


def read_cube(path):
    """Return the LUT as an array indexed [blue, green, red]."""
    with open(path, encoding="utf-8") as file:
        entries = np.array([line.split() for line in file if line[:1] in "-0123456789"], dtype=np.float64)
    size = round(len(entries) ** (1 / 3))
    return entries.reshape(size, size, size, 3)


def score_cube(group, path):
    """A LUT expects a finished photo, so also let it choose between a flat and a contrasty input."""
    from scipy.interpolate import RegularGridInterpolator

    scene = next(scene for scene in _load() if scene.group == group)
    source, target = scene.source.numpy(), to_lab(scene.target)
    cube = read_cube(path)
    lookup = RegularGridInterpolator((np.linspace(0, 1, len(cube)),) * 3, cube)
    flat = np.linspace(0, 1, 64)
    contrasty = 1 / (1 + np.exp(-6.5 * (flat - 0.42)))
    contrasty = (contrasty - contrasty[0]) / (contrasty[-1] - contrasty[0])

    def error(ev, curve):
        toned = apply_tone_curve(np.clip(source * 2.0 ** ev, 0, 1), curve)
        photo = srgb_encode(np.clip(toned @ PROPHOTO_TO_SRGB.T, 0, 1))
        return delta_e(srgb_decode(lookup(photo[:, ::-1])), target)

    return min(error(ev, curve) for ev in np.arange(-2.5, 3.1, 0.2) for curve in (flat, contrasty))


def compare(ours, other, resamples=20000):
    """Paired comparison per scene. A positive difference means ours is closer to Hasselblad."""
    difference = np.asarray(other, dtype=np.float64) - np.asarray(ours, dtype=np.float64)
    count, wins, losses = len(difference), int((difference > 0).sum()), int((difference < 0).sum())
    picks = np.random.default_rng(0).integers(0, count, (resamples, count))
    low, high = np.percentile(difference[picks].mean(1), [2.5, 97.5])
    tail = sum(math.comb(wins + losses, i) for i in range(min(wins, losses) + 1)) / 2 ** (wins + losses)
    return {"difference": float(difference.mean()), "low": float(low), "high": float(high),
            "wins": wins, "sign_test": min(1.0, 2 * tail)}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--cube", action="append", default=[], help="also score this .cube file")
    cubes = parser.parse_args().cube
    groups = sorted({scene.group for scene in _load()})

    with ProcessPoolExecutor(min(14, max(1, (os.cpu_count() or 2) - 4))) as pool:
        held_out = pool.map(score_held_out, groups)
        extra = {path: pool.map(score_cube, groups, [path] * len(groups)) for path in cubes}
        ours = dict(zip(groups, held_out))
        others = {os.path.basename(path): dict(zip(groups, scores)) for path, scores in extra.items()}

    with open(SCORES, "w", encoding="utf-8") as file:
        json.dump({group: round(score, 4) for group, score in ours.items()}, file, indent=1)
        file.write("\n")
    with open(BASELINES, encoding="utf-8") as file:
        baselines = json.load(file)["scores"]
    if baselines.keys() == ours.keys():
        for name in next(iter(baselines.values())):
            others[name] = {group: baselines[group][name] for group in groups}
    else:
        print("The scenes have changed since baselines.json was measured, so it is left out.")

    values = [ours[group] for group in groups]
    print(f"{len(groups)} scenes. This look: mean {np.mean(values):.2f}, median {np.median(values):.2f}")
    for name, scores in others.items():
        other = [scores[group] for group in groups]
        result = compare(values, other)
        print(f"{name:54s} mean {np.mean(other):.2f}   ours closer by {result['difference']:.2f} "
              f"[{result['low']:.2f}, {result['high']:.2f}], {result['wins']}/{len(groups)} scenes")


if __name__ == "__main__":
    main()
