"""Step 3: check a change to the look on photos it was not trained on.

    python -m calibration.evaluate

For every photographer, the look is fitted again without any of their photos, then used to render them. That is what
happens to the people who download it: the look has never seen their photos. Use these scores to choose between ideas,
as often as you like. The numbers we publish come from calibration/benchmark.py and other photos.

The score is the mean CIEDE2000 between a render and Hasselblad's own. One shoot counts once, however many
photos it has.

"matched" is the main score: exposure, white balance and lens shading are first set to suit the method best on
that photo, because they belong to the sample file and not to the look. "exposure" matches exposure only.
Every method gets exactly the same freedom.
"""

import argparse
import itertools
import os
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import torch
from colour.difference import delta_E_CIE2000
from scipy.stats import t as student

from calibration.fit import CONDITIONS, apply_conditions, delta_e_94, fit, lab, load_scenes, render

KINDS = ("matched", "exposure")
PHOTOS_PER_SHOOT = 5  # enough for a stable average
WORKERS = min(14, max(1, (os.cpu_count() or 2) - 4))
_scenes = None


def _load():
    global _scenes
    if _scenes is None:  # once per worker process
        torch.set_num_threads(1)
        _scenes = [scene for scene in load_scenes(samples=1000) if not scene.adaptive]
    return _scenes


def differences(method, scene, conditions):
    """CIEDE2000 at every spot of one photo."""
    with torch.no_grad():
        attempt = lab(method(apply_conditions(scene.source, scene.edge, conditions)))
    return delta_E_CIE2000(attempt.numpy(), lab(scene.target).numpy())


def match(method, scene):
    """The conditions that suit a differentiable method best on one photo: {"matched": ..., "exposure": ...}.

    A method turns linear ProPhoto into linear sRGB."""
    target = lab(scene.target)

    def error(conditions):
        return float(differences(method, scene, conditions).mean())

    def best(exposures):
        choices = torch.zeros(len(exposures), CONDITIONS)
        choices[:, 0] = exposures
        return min(choices, key=error)

    start = best(torch.arange(-3, 3, 0.125))
    start = best(start[0] + torch.linspace(-0.12, 0.12, 25))
    conditions = start.clone().requires_grad_(True)
    optimizer = torch.optim.Adam([conditions], lr=0.02)
    for _ in range(150):
        optimizer.zero_grad()
        attempt = lab(method(apply_conditions(scene.source, scene.edge, conditions)))
        delta_e_94(attempt, target).mean().backward()
        optimizer.step()
    return {"matched": min((conditions.detach(), start), key=error), "exposure": start}


def score(method, scene):
    """The average difference on one photo, both ways of matching."""
    return {kind: float(differences(method, scene, conditions).mean())
            for kind, conditions in match(method, scene).items()}


def average(scores):
    return {kind: round(float(np.mean([result[kind] for result in scores])), 4) for kind in KINDS}


def score_held_out(person):
    """Fit without this photographer, then score the look on their shoots: {shoot: scores}."""
    looks = fit([scene for scene in _load() if scene.photographer != person])
    shoots = {}
    for scene in _load():
        if scene.photographer == person:
            shoots.setdefault(scene.group, []).append(scene)
    results = {}
    for shoot, scenes in shoots.items():
        table, curve = (torch.tensor(part) for part in looks[scenes[0].look])
        results[shoot] = average([score(lambda prophoto: render(table, curve, prophoto), scene)
                                  for scene in scenes[:PHOTOS_PER_SHOOT]])
    return results


def margin(values, photographers):
    """Half the width of the 95% interval of an average over shoots.

    Shoots by one person are alike, so the number of photographers decides how sure we can be."""
    values, photographers = np.asarray(values, dtype=np.float64), np.asarray(photographers)
    people = np.unique(photographers)
    if len(people) < 2:
        return float("inf")
    leaning = [(values - values.mean())[photographers == person].sum() for person in people]
    error = np.sqrt(len(people) / (len(people) - 1) * np.square(leaning).sum()) / len(values)
    return float(student.ppf(0.975, len(people) - 1) * error)


def compare(ours, other, photographers):
    """Paired comparison per shoot. A positive difference means ours is closer to Hasselblad.
    If the interval from low to high contains zero, the two are level."""
    difference = np.asarray(other, dtype=np.float64) - np.asarray(ours, dtype=np.float64)
    middle, half = float(difference.mean()), margin(difference, photographers)
    return {"difference": middle, "low": middle - half, "high": middle + half, "wins": int((difference > 0).sum())}


def per_person(values, photographers):
    """One average for every photographer, so that nobody counts more for having shared more photos."""
    values, photographers = np.asarray(values, dtype=np.float64), np.asarray(photographers)
    return np.array([values[photographers == person].mean() for person in dict.fromkeys(photographers.tolist())])


def compare_people(ours, other, photographers):
    """Like compare(), but every photographer counts once.

    "chance" is how often a difference at least this large would come up if the two were equally close. It is an
    exact count: with no real difference, each photographer could just as well have come out the other way around.
    With five people it cannot be lower than 0.06, however clear the result looks."""
    difference = per_person(np.asarray(other, dtype=np.float64) - np.asarray(ours, dtype=np.float64), photographers)
    people = len(difference)
    middle, half = float(difference.mean()), margin(difference, range(people))
    flips = np.array(list(itertools.product((1, -1), repeat=people))) @ difference
    return {"difference": middle, "low": middle - half, "high": middle + half,
            "wins": int((difference > 0).sum()), "people": people,
            "chance": float((np.abs(flips) >= abs(difference.sum()) - 1e-9).mean())}


def main():
    argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()
    people = list(dict.fromkeys(scene.photographer for scene in _load()))
    looks = {scene.group: scene.look for scene in _load()}
    with ProcessPoolExecutor(WORKERS) as pool:
        results = dict(zip(people, pool.map(score_held_out, people)))
    for look in dict.fromkeys(looks.values()):
        found = {person: [row for shoot, row in shoots.items() if looks[shoot] == look] for person, shoots in results.items()}
        for person, rows in [*found.items(), ("all", sum(found.values(), []))]:
            if rows:
                scores = ", ".join(f"{kind} {np.mean([row[kind] for row in rows]):.3f}" for kind in KINDS)
                print(f"{look:4s} {person[:36]:36s} {len(rows):3d} shoots: {scores}")


if __name__ == "__main__":
    main()
