"""Step 4: compare OpenHNCS with other projects on the test photos.

    python -m calibration.benchmark    # writes calibration/benchmark.json

Every number we publish comes from here. The rules, fixed before the run:

- samples.csv names the test photos. As far as we know, no look in this comparison was trained on them.
- Most of them were in the test of version 1.5.0 too. They are new to the look, but not to the people who made it.
- "Photos by people nobody learned from" decide who is closer. OpenHNCS never saw any other photo by these people either.
- Thomas Hammoudi's 42 photos are a group of their own. OpenHNCS and ThomasHMD both learned from the same other 128 photos
  of theirs, and 39 of the 42 are from the same shoots as those. So they are easy for both, and say little about new
  photographers. 12 of the 42 also helped to choose between versions of ThomasHMD's profile, and 16 were validation
  photos of OpenHNCS until 1.5.0.
- The look that is scored is the one people download. This program and a unit test compare fingerprints.
- Every test photo counts, also those for which the camera chose a tone curve of its own. Left out are only the
  photos that were edited in Phocus, because they do not show Hasselblad's own colour.
- One shoot counts once, however many photos it has. Intervals treat photographers as the independent units.
- Every project gets the same spots, and the same freedom to match exposure, white balance and lens shading.
- If the interval of a difference contains zero, this test can't tell which of the two is closer.
- The chart shows both groups, whoever wins them.

Version 1.5.0 was tested on all of Hammoudi's test photos, 111, though most of them had taught ThomasHMD's profile.
On those, OpenHNCS was at 1.03 and ThomasHMD at 0.82. 85 of them teach OpenHNCS now, so this can't be repeated.
Hammoudi's photos are compared with Phocus, all others with the picture the camera or Phocus stored in the raw. For a
few of them there is also the camera's own JPEG. As a second opinion, every method is compared with that too.
The original repo needs raw files and its code does not run from here. Its recorded scores, from an earlier version
of this test, are in original_repo.json. They are compared only on shoots where both have the same photos.

Run this to publish a result, never to choose between two versions of a look. That is what evaluate.py is for.
It refuses a second run unless you add --again.
"""

import argparse
import json
import os
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

import numpy as np
import torch

from calibration import others
from calibration.evaluate import KINDS, WORKERS, average, compare, compare_people, margin, score
from calibration.fit import TRAINED_ON, fingerprint, load_scenes, render
from calibration.prepare import pair_name, samples
from openhncs import LOOKS

FOLDER = os.path.dirname(__file__)
RESULTS = os.path.join(FOLDER, "benchmark.json")
ORIGINAL = os.path.join(FOLDER, "original_repo.json")
METHODS = ("OpenHNCS", *others.PROFILES, "Original repo")
PHOCUS, CAMERA = "Phocus", "the camera's JPEG"


def problems(scenes):
    """Everything that would make the test unfair."""
    with open(TRAINED_ON, encoding="utf-8") as file:
        trained = json.load(file)
    rows = {pair_name(row): row for row in samples()}
    if trained["looks"] != fingerprint():
        yield "calibration/trained_on.json does not describe openhncs/looks.npz. Run calibration.fit"
    measured = {name for name, row in rows.items() if row["split"] == "train" and row["download"] == "measured"}
    for name in sorted(measured - set(trained["photos"])):
        yield f"the look did not learn from {name}, but ThomasHMD's profile did"
    teachers = {rows[name]["source"] for name in trained["photos"]}
    aside = {name for name, row in rows.items() if row["split"] == "test" and row["download"] == "measured"}
    for name in trained["photos"]:
        if rows[name]["split"] != "train":
            yield f"the look learned from {name}, which is not a training photo"
    for scene in scenes:
        if scene.photographer in teachers and scene.name not in aside:
            yield f"the look learned from the photographer of {scene.name}"
    expected = {name for name, row in rows.items() if row["split"] == "test" and not row["note"]}
    for name in sorted(expected ^ {scene.name for scene in scenes}):
        yield f"{name} is missing or should not be here"


def score_methods(scene):
    """Every method on one photo."""
    look = LOOKS[scene.look]
    table, curve = torch.tensor(look.table), torch.tensor(look.curve)
    results = {"OpenHNCS": score(lambda prophoto: render(table, curve, prophoto), scene)}
    for name in others.PROFILES:
        prepared = others.prepare(name, scene)
        if prepared:
            results[name] = score(*prepared)
    return results


def score_all(scene):
    """The scores of one photo, and if there are two Hasselblad renderings of it, those against each."""
    torch.set_num_threads(1)
    results = score_methods(scene)
    if scene.jpeg is None:
        return results, None
    itself = score(lambda jpeg: jpeg.clamp(0, 1), replace(scene, source=scene.jpeg))
    return results, {PHOCUS: {CAMERA: itself, **results}, CAMERA: score_methods(replace(scene, target=scene.jpeg))}


def two_targets(both):
    """Averages per photo, not per shoot: nearly all of these photos are from one series."""
    return {"photos": len(both), **{f"compared with {target}": {
        name: average([result[target][name] for result in both]) for name in both[0][target]} for target in both[0]}}


def by_shoot(scenes, results):
    """{shoot: camera, photographer, number of photos, and the average of every method}"""
    with open(ORIGINAL, encoding="utf-8") as file:
        original = json.load(file)["shoots"]
    shoots = {}
    for scene, result in zip(scenes, results):
        shoots.setdefault(scene.group, []).append((scene, result))
    table = {}
    for group, photos in sorted(shoots.items()):
        first, methods = photos[0]
        row = {"body": first.body, "photographer": first.photographer, "photos": len(photos),
               "adaptive": sum(scene.adaptive for scene, _ in photos)}
        row.update({name: average([result[name] for _, result in photos]) for name in methods})
        if original.get(group, {}).get("photos") == len(photos):
            row["Original repo"] = {kind: original[group][kind] for kind in KINDS}
        table[group] = row
    return table


def comparison(shoots, name, kind):
    """(our average, theirs, compare()) on the shoots that both were scored on."""
    shared = [row for row in shoots.values() if name in row]
    ours, theirs = ([row[method][kind] for row in shared] for method in ("OpenHNCS", name))
    return np.mean(ours), np.mean(theirs), compare(ours, theirs, [row["photographer"] for row in shared])


def once_per_person(shoots, name, kind):
    """The same comparison if every photographer counts once, however many shoots they shared."""
    shared = [row for row in shoots.values() if name in row]
    ours, theirs = ([row[method][kind] for row in shared] for method in ("OpenHNCS", name))
    result = compare_people(ours, theirs, [row["photographer"] for row in shared])
    return f"{result['difference']:+.2f}, {result['wins']}/{result['people']} photographers"


def show(title, shoots):
    people = [row["photographer"] for row in shoots.values()]
    print(f"\n{title}: {len(shoots)} shoots, {sum(row['photos'] for row in shoots.values())} photos, "
          f"{len(set(people))} photographers")
    for name in METHODS:
        shared = sum(name in row for row in shoots.values())
        if not shared:
            continue
        line = f"  {name:14s}"
        for kind in KINDS:
            ours, theirs, result = comparison(shoots, name, kind)
            line += f" | {kind} {theirs:.2f}"
            if name == "OpenHNCS":
                line += f" +- {margin([row[name][kind] for row in shoots.values()], people):.2f}"
            else:
                line += (f", ours {ours:.2f}, closer by {result['difference']:+.2f} [{result['low']:+.2f}, "
                         f"{result['high']:+.2f}], {result['wins']}/{shared}")
        print(line)
        if name in others.PROFILES and len(set(people)) > 1:
            print(" " * 17 + "if every photographer counts once: " + " | ".join(
                f"{kind} {once_per_person(shoots, name, kind)}" for kind in KINDS))


def report(shoots):
    newer = {group: row for group, row in shoots.items() if row["body"] != "x1d"}
    show("Today's cameras, by people nobody learned from. This decides",
         {group: row for group, row in newer.items() if "Hammoudi" not in row["photographer"]})
    show("Today's cameras, by Thomas Hammoudi, who taught OpenHNCS and ThomasHMD with other photos",
         {group: row for group, row in newer.items() if "Hammoudi" in row["photographer"]})
    show("Both together", newer)
    for key in ("photographer", "body"):
        for value in sorted({row[key] for row in shoots.values()}):
            show(value, {group: row for group, row in shoots.items() if row[key] == value})
    show("the camera chose its own tone curve", {group: row for group, row in shoots.items() if row["adaptive"]})


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--again", action="store_true", help="replace the recorded result")
    again = parser.parse_args().again
    if os.path.exists(RESULTS) and not again:
        raise SystemExit("The test has been run. Use calibration.evaluate to try ideas, or add --again.")
    scenes = load_scenes(samples=1000, split="test")
    found = list(problems(scenes))
    if found:
        raise SystemExit("\n".join(["The test would not be fair:", *found]))
    others.fetch()
    with ProcessPoolExecutor(WORKERS) as pool:
        results, both = zip(*pool.map(score_all, scenes, chunksize=2))
    shoots = by_shoot(scenes, results)
    itself = two_targets([row for row in both if row])
    with open(RESULTS, "w", encoding="utf-8") as file:
        json.dump({"looks": fingerprint(), "shoots": shoots, "two Hasselblad renderings": itself}, file, indent=1)
        file.write("\n")
    report(shoots)
    print("\nPhotos with two Hasselblad renderings:", json.dumps(itself, indent=1))


if __name__ == "__main__":
    main()
