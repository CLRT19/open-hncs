"""Step 3: score the looks on scenes they have never seen.

    python -m calibration.evaluate                    # rewrites calibration/scores.json
    python -m calibration.evaluate --cube other.cube  # compare with a LUT, without saving

For every shoot, the look is fitted again without it, then used to render it. The score is the
mean CIEDE2000 between that render and Hasselblad's own. One shoot counts once, however many
raws it has. Photos with a tone curve of their own (see prepare.py) are reported separately.

"matched" is the score that counts: exposure, white balance and lens shading are first set to
suit the method best on that scene, because they belong to the sample file and not to the look.
"exposure" matches exposure only. Every method gets exactly the same freedom.
"""

import argparse
import json
import math
import os
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import torch
from colour.difference import delta_E_CIE2000

from calibration.fit import CONDITIONS, apply_conditions, apply_tone, decode, delta_e_94, encode, fit, lab, load_scenes, render

FOLDER = os.path.dirname(__file__)
SCORES = os.path.join(FOLDER, "scores.json")
BASELINES = os.path.join(FOLDER, "baselines.json")
KINDS = ("matched", "exposure")
RAWS_PER_SHOOT = 3  # enough for a stable average
_scenes = None


def _load():
    global _scenes
    if _scenes is None:  # once per worker process
        torch.set_num_threads(1)
        _scenes = load_scenes(samples=1000)
    return _scenes


def _shoot(shoot):
    group, adaptive = shoot
    return [scene for scene in _load() if (scene.group, scene.adaptive) == (group, adaptive)][:RAWS_PER_SHOOT]


def to_lab(linear_srgb):
    return lab(torch.tensor(np.asarray(linear_srgb, dtype=np.float32))).numpy()


def delta_e(linear_srgb, target_lab):
    return float(delta_E_CIE2000(to_lab(linear_srgb), target_lab).mean())


def score(method, scene):
    """Score a differentiable method, from linear ProPhoto to linear sRGB, on one scene."""
    target = lab(scene.target)

    def attempt(conditions):
        return lab(method(apply_conditions(scene.source, scene.edge, conditions)))

    def error(conditions):
        with torch.no_grad():
            return float(delta_E_CIE2000(attempt(conditions).numpy(), target.numpy()).mean())

    exposures = torch.zeros(48, CONDITIONS)
    exposures[:, 0] = torch.arange(-3, 3, 0.125)
    start = min(exposures, key=error)
    conditions = start.clone().requires_grad_(True)
    optimizer = torch.optim.Adam([conditions], lr=0.02)
    for _ in range(150):
        optimizer.zero_grad()
        delta_e_94(attempt(conditions), target).mean().backward()
        optimizer.step()
    return {"matched": min(error(conditions.detach()), error(start)), "exposure": error(start)}


def average(scores):
    return {kind: float(np.mean([result[kind] for result in scores])) for kind in KINDS}


def score_held_out(shoot):
    """Fit without this shoot, then score the look on it."""
    test = _shoot(shoot)
    table, curve = fit([scene for scene in _load() if scene.group != shoot[0]])[test[0].look]
    table, curve = torch.tensor(table), torch.tensor(curve)
    return average([score(lambda prophoto: render(table, curve, prophoto), scene) for scene in test])


def read_cube(path):
    """Return the LUT as a tensor indexed [blue, green, red]."""
    with open(path, encoding="utf-8") as file:
        entries = np.array([line.split() for line in file if line[:1] in "-0123456789"], dtype=np.float32)
    size = round(len(entries) ** (1 / 3))
    return torch.tensor(entries.reshape(size, size, size, 3))


def score_cube(shoot, path):
    """A LUT expects a finished photo, so also let it choose between a flat and a contrasty input."""
    cube = read_cube(path)
    flat = torch.linspace(0, 1, 64)
    contrasty = torch.sigmoid(6.5 * (flat - 0.42))
    contrasty = (contrasty - contrasty[0]) / (contrasty[-1] - contrasty[0])

    def method(curve):
        return lambda prophoto: decode(_look_up(cube, encode(apply_tone(prophoto.clamp(0, 1), curve))))

    best = []
    for scene in _shoot(shoot):
        scores = [score(method(curve), scene) for curve in (flat, contrasty)]
        best.append({kind: min(result[kind] for result in scores) for kind in KINDS})
    return average(best)


def _look_up(cube, rgb):
    """Trilinear interpolation, which is how LUTs are applied."""
    position = rgb.clamp(0, 1) * (len(cube) - 1)
    low = position.floor().long().clamp(max=len(cube) - 2)
    fraction = position - low
    out = 0
    for corner in range(8):
        step = torch.tensor([corner & 1, corner >> 1 & 1, corner >> 2 & 1])
        weight = torch.where(step.bool(), fraction, 1 - fraction).prod(1)
        r, g, b = (low + step).T
        out = out + weight[:, None] * cube[b, g, r]
    return out


def compare(ours, other, resamples=20000):
    """Paired comparison per scene. A positive difference means ours is closer to Hasselblad."""
    difference = np.asarray(other, dtype=np.float64) - np.asarray(ours, dtype=np.float64)
    count, wins, losses = len(difference), int((difference > 0).sum()), int((difference < 0).sum())
    picks = np.random.default_rng(0).integers(0, count, (resamples, count))
    low, high = np.percentile(difference[picks].mean(1), [2.5, 97.5])
    tail = sum(math.comb(wins + losses, i) for i in range(min(wins, losses) + 1)) / 2 ** (wins + losses)
    return {"difference": float(difference.mean()), "low": float(low), "high": float(high),
            "wins": wins, "sign_test": min(1.0, 2 * tail)}


def summarise(ours, others):
    """Print how close every method gets, per camera and overall."""
    for body in [*dict.fromkeys(row["body"] for row in ours.values()), None]:
        shoots = [name for name, row in ours.items() if body in (None, row["body"])]
        for kind in KINDS:
            values = np.array([ours[name][kind] for name in shoots])
            margin = 1.96 * values.std(ddof=1) / len(values) ** 0.5 if len(values) > 1 else float("nan")
            print(f"\n{body or 'all'}, {kind}: {values.mean():.2f} +- {margin:.2f} over {len(shoots)} shoots")
            for name, scores in others.items():
                other = [scores[shoot][kind] for shoot in shoots]
                result = compare(values, other)
                print(f"  {name:34s} {np.mean(other):.2f}   ours closer by {result['difference']:.2f} "
                      f"[{result['low']:.2f}, {result['high']:.2f}], {result['wins']}/{len(shoots)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--cube", action="append", default=[], help="score this .cube file too, and save nothing")
    cubes = parser.parse_args().cube
    bodies = {(scene.group, scene.adaptive): scene.body for scene in _load()}
    shoots = sorted(bodies)

    with ProcessPoolExecutor(min(14, max(1, (os.cpu_count() or 2) - 4))) as pool:
        held_out = pool.map(score_held_out, shoots)
        luts = {os.path.basename(path): pool.map(score_cube, shoots, [path] * len(shoots)) for path in cubes}
        ours = dict(zip(shoots, held_out))
        luts = {name: dict(zip(shoots, scores)) for name, scores in luts.items()}

    def split(scores, adaptive):
        return {group: {"body": bodies[group, kind], **{k: round(v, 4) for k, v in row.items()}}
                for (group, kind), row in scores.items() if kind == adaptive}

    results = {"fixed tone": split(ours, False), "adaptive tone": split(ours, True)}
    with open(BASELINES, encoding="utf-8") as file:
        baselines = json.load(file)
    for part, rows in results.items():
        others = {name: scores for name, scores in baselines.get(part, {}).items() if scores.keys() == rows.keys()}
        others.update({name: split(scores, part == "adaptive tone") for name, scores in luts.items()})
        print(f"\n=== {part} ===")
        summarise(rows, others)
    if not cubes:
        with open(SCORES, "w", encoding="utf-8") as file:
            json.dump(results, file, indent=1)
            file.write("\n")


if __name__ == "__main__":
    main()
