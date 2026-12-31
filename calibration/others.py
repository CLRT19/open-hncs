"""The other public projects that recreate HNCS, ready to be scored by calibration/benchmark.py.

Each profile is downloaded from its author's page, at a fixed version, into data/others/. None of them is part
of this project. They get the same spots of the same photos as ours, and the same freedom to match exposure,
white balance and lens shading.

A profile for a Hasselblad is scored as it is, on the cameras it loads on. A profile for another camera is scored by
its colour table and tone curve alone, on top of Adobe's calibration of the Hasselblad.
"""

import os
import urllib.request
from dataclasses import replace
from functools import cache

import numpy as np
import torch
from scipy.interpolate import CubicSpline

from calibration import fit
from calibration.prepare import BODIES, DATA
from hncs.color import calibrate, srgb_decode, srgb_encode
from hncs.dcp import read_dcp

FOLDER = os.path.join(DATA, "others")
_THOMAS = ("https://raw.githubusercontent.com/ThomasHMD/hncs-lightroom-profile/"
           "f3e9f7fea33dd13d0e64c447198a63215a451465/release/HNCS-Hasselblad-")
_BAORAVEN = ("https://raw.githubusercontent.com/baoraven/LUT_EXPLORE_A7C2/"
             "9b24f4c68f971130f03dc13202e0d752bedf6b54/output/Sony_A7C2_Port/Lightroom_ACR_DCP/")
PROFILES = {  # for each camera, the profile its owner would use. Adobe calls the CFV 100C an X2D 100C.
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


_read = cache(read_dcp)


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


def prepare(name, scene):
    """The project's look, and the photo the way its profile calibrates it. None if it is not made for this camera."""
    url = PROFILES[name].get(scene.body)
    if not url:
        return None
    profile = _read(_local(url))
    if "ForwardMatrix1" in profile and profile["UniqueCameraModel"] == BODIES[scene.body][0]:
        scene = replace(scene, source=torch.tensor(calibrate(scene.native, scene.white_balance, profile)))
    return look(profile), scene
