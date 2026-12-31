"""Step 3: score the looks on scenes they have never seen.

    python -m calibration.evaluate    # rewrites calibration/scores.json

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
from scipy.stats import t as student

from calibration.fit import CONDITIONS, apply_conditions, delta_e_94, fit, lab, load_scenes, render

FOLDER = os.path.dirname(__file__)
SCORES = os.path.join(FOLDER, "scores.json")
BASELINES = os.path.join(FOLDER, "baselines.json")
KINDS = ("matched", "exposure")
RAWS_PER_SHOOT = 3  # enough for a stable average
WORKERS = min(14, max(1, (os.cpu_count() or 2) - 4))
_scenes = None


def _load():
    global _scenes
    if _scenes is None:  # once per worker process
        torch.set_num_threads(1)
        _scenes = load_scenes(samples=1000)
    return _scenes


def scenes_of(shoot):
    group, adaptive = shoot
    return [scene for scene in _load() if (scene.group, scene.adaptive) == (group, adaptive)][:RAWS_PER_SHOOT]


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
    return {kind: round(float(np.mean([result[kind] for result in scores])), 4) for kind in KINDS}


def score_held_out(shoot):
    """Fit without this shoot, then score the look on it."""
    test = scenes_of(shoot)
    table, curve = fit([scene for scene in _load() if scene.group != shoot[0]])[test[0].look]
    table, curve = torch.tensor(table), torch.tensor(curve)
    return average([score(lambda prophoto: render(table, curve, prophoto), scene) for scene in test])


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
    """Print how close every method gets, per camera and overall. Methods are compared on the shoots they share."""
    for body in [*dict.fromkeys(row["body"] for row in ours.values()), None]:
        shoots = [name for name, row in ours.items() if body in (None, row["body"])]
        for kind in KINDS:
            values = np.array([ours[name][kind] for name in shoots])
            margin = student.ppf(0.975, len(values) - 1) * values.std(ddof=1) / len(values) ** 0.5
            print(f"\n{body or 'all'}, {kind}: {values.mean():.2f} +- {margin:.2f} over {len(shoots)} shoots")
            for name, scores in others.items():
                shared = [shoot for shoot in shoots if shoot in scores]
                if not shared:
                    continue
                mine, other = ([rows[shoot][kind] for shoot in shared] for rows in (ours, scores))
                result = compare(mine, other)
                print(f"  {name:14s} {np.mean(other):.2f}, ours {np.mean(mine):.2f}: closer by {result['difference']:.2f} "
                      f"[{result['low']:.2f}, {result['high']:.2f}], {result['wins']}/{len(shared)}")


def save(scores, path):
    with open(path, "w", encoding="utf-8") as file:
        json.dump(scores, file, indent=1)
        file.write("\n")


def main():
    argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()
    bodies = {(scene.group, scene.adaptive): scene.body for scene in _load()}
    shoots = sorted(bodies)
    results = {"fixed tone": {}, "adaptive tone": {}}
    with ProcessPoolExecutor(WORKERS) as pool:
        for shoot, scores in zip(shoots, pool.map(score_held_out, shoots)):
            group, adaptive = shoot
            results["adaptive tone" if adaptive else "fixed tone"][group] = {"body": bodies[shoot], **scores}
    save(results, SCORES)
    with open(BASELINES, encoding="utf-8") as file:
        baselines = json.load(file)
    for part, others in (("fixed tone", baselines), ("adaptive tone", {})):
        print(f"\n=== {part} ===")
        summarise(results[part], others)


if __name__ == "__main__":
    main()
