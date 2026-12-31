"""Score the other public projects that recreate HNCS, the same way as ours.

    python -m calibration.others    # rewrites their scores in calibration/baselines.json

Each profile is downloaded from its author's page, at a fixed version, into data/others/. None of them is
part of this project. They get the same spots of the same photos as ours, and the same freedom to match
exposure, white balance and lens shading. A profile is only scored on the cameras it is made for.

The scores of the original repo stay as recorded, because its code does not run from here.
"""

import json
import os
import urllib.request
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

import numpy as np
import torch
from scipy.interpolate import CubicSpline

from calibration import evaluate, fit
from calibration.prepare import BODIES, DATA
from hncs.color import calibrate, srgb_decode, srgb_encode
from hncs.dcp import read_dcp

FOLDER = os.path.join(DATA, "others")
_THOMAS = ("https://raw.githubusercontent.com/ThomasHMD/hncs-lightroom-profile/"
           "f3e9f7fea33dd13d0e64c447198a63215a451465/release/HNCS-Hasselblad-")
_BAORAVEN = ("https://raw.githubusercontent.com/baoraven/LUT_EXPLORE_A7C2/"
             "9b24f4c68f971130f03dc13202e0d752bedf6b54/output/Sony_A7C2_Port/Lightroom_ACR_DCP/")
PROFILES = {  # for each camera, the profile its owner would use
    "ThomasHMD": {"x2d": _THOMAS + "X2D-II.dcp", "x2d100c": _THOMAS + "X2D-100C.dcp", "cfv100c": _THOMAS + "X2D-100C.dcp"},
    "baoraven": dict.fromkeys(BODIES, _BAORAVEN + "Sony_A7C2_Hasselblad_Standard_HNCS.dcp"),
}


def _local(url):
    return os.path.join(FOLDER, os.path.basename(url))


def fetch():
    os.makedirs(FOLDER, exist_ok=True)
    for url in {url for urls in PROFILES.values() for url in urls.values()}:
        if not os.path.exists(_local(url)):
            urllib.request.urlretrieve(url, _local(url))


def look(profile):
    """The colour table and tone curve of a camera profile, as a method for evaluate.score()."""
    kind, data = ("LookTable", "LookTableData") if "LookTableData" in profile else ("HueSatMap", "HueSatMapData1")
    hues, saturations, values = profile[kind + "Dims"]
    table = np.reshape(profile[data], (values, hues, saturations, 3)).transpose(1, 2, 0, 3)
    points = np.reshape(profile["ToneCurve"], (-1, 2)).astype(float)
    curve = CubicSpline(*points.T, bc_type="natural")(srgb_decode(np.linspace(0, 1, 1024)))
    table, curve = (torch.tensor(np.asarray(part, np.float32)) for part in (table, srgb_encode(curve.clip(0, 1))))
    encoded = profile.get(kind + "Encoding", [0])[0] == 1
    return lambda prophoto: fit.render(table, curve, prophoto, encoded)


def score(shoot, name):
    """None if the project has no profile for this camera."""
    scenes = evaluate.scenes_of(shoot)
    url = PROFILES[name].get(scenes[0].body)
    if not url:
        return None
    profile = read_dcp(_local(url))
    if "ForwardMatrix1" in profile and profile["UniqueCameraModel"] == BODIES[scenes[0].body][0]:
        scenes = [replace(scene, source=torch.tensor(calibrate(scene.native, scene.white_balance, profile)))
                  for scene in scenes]  # it brings its own calibration for this camera
    return {"body": scenes[0].body, **evaluate.average([evaluate.score(look(profile), scene) for scene in scenes])}


def main():
    fetch()
    with open(evaluate.SCORES, encoding="utf-8") as file:
        ours = json.load(file)["fixed tone"]
    with open(evaluate.BASELINES, encoding="utf-8") as file:
        baselines = json.load(file)
    shoots = [(group, False) for group in ours]
    with ProcessPoolExecutor(evaluate.WORKERS) as pool:
        found = {name: pool.map(score, shoots, [name] * len(shoots)) for name in PROFILES}
        for name, scores in found.items():
            baselines[name] = {group: row for group, row in zip(ours, scores) if row}
    evaluate.save(baselines, evaluate.BASELINES)
    evaluate.summarise(ours, baselines)


if __name__ == "__main__":
    main()
