"""The other public projects that recreate HNCS, ready to be scored by calibration/benchmark.py.

Each profile is downloaded from its author's page, at a fixed version, into data/others/. None of them is part
of this project. They get the same spots of the same photos as ours, and the same freedom to match exposure,
white balance and lens shading.

A profile for a Hasselblad is scored as it is, on the cameras it loads on. A profile for another camera is scored by
its colour table and tone curve alone, on top of Adobe's calibration of the Hasselblad.

fishvivfish's look is made to follow Adobe Standard, with Adobe's own table and tone curve. It exists for two Sony
cameras and in a version for daylight that fits every camera. We score that one. Its documents leave open where the tone
curve goes and whether to add their film curve. We tried the possible readings on training photos, and use the one that
is best for them: Adobe's table, their table, Adobe's tone curve.
"""

import html
import os
import re
import struct
import urllib.request
import zlib
from base64 import b64decode
from dataclasses import replace
from functools import cache
from urllib.parse import unquote

import numpy as np
import torch
from scipy.interpolate import CubicSpline

from calibration import fit
from calibration.prepare import BODIES, DATA
from openhncs.camera import load_calibration
from openhncs.color import calibrate, srgb_decode, srgb_encode
from openhncs.dcp import read_dcp

FOLDER = os.path.join(DATA, "others")
_THOMAS = ("https://raw.githubusercontent.com/ThomasHMD/hncs-lightroom-profile/"
           "f3e9f7fea33dd13d0e64c447198a63215a451465/release/HNCS-Hasselblad-")
_BAORAVEN = ("https://raw.githubusercontent.com/baoraven/LUT_EXPLORE_A7C2/"
             "9b24f4c68f971130f03dc13202e0d752bedf6b54/output/Sony_A7C2_Port/Lightroom_ACR_DCP/")
_FISHVIVFISH = ("https://raw.githubusercontent.com/fishvivfish/HNCS-Lightroom/"
                "38fbbfc9c593e3ba65ced3a7c08e1d3e84f91ca0/profiles/HNCS%20Daylight%20Color.xmp")
PROFILES = {  # for each camera, the profile its owner would use. Adobe calls the CFV 100C an X2D 100C.
    "ThomasHMD": {"x2d": _THOMAS + "X2D-II.dcp", "x2d100c": _THOMAS + "X2D-100C.dcp", "cfv100c": _THOMAS + "X2D-100C.dcp"},
    "baoraven": dict.fromkeys(BODIES, _BAORAVEN + "Sony_A7C2_Hasselblad_Standard_HNCS.dcp"),
    "fishvivfish": dict.fromkeys(BODIES, _FISHVIVFISH),
}
# Adobe Standard has no tone curve of its own. Lightroom then uses this one, from Adobe's DNG SDK.
_SDK = "https://android.googlesource.com/platform/external/dng_sdk/+/refs/heads/main/source/dng_render.cpp"
_DIGITS = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ.-:+=^!/*?`'|()[]{}@%$#"


def _local(url):
    return os.path.join(FOLDER, unquote(os.path.basename(url)))


def fetch():
    os.makedirs(FOLDER, exist_ok=True)
    for url in {url for urls in PROFILES.values() for url in urls.values()}:
        if not os.path.exists(_local(url)):
            urllib.request.urlretrieve(url, _local(url))
    if not os.path.exists(_local(_SDK)):
        with urllib.request.urlopen(_SDK + "?format=TEXT") as page, open(_local(_SDK), "wb") as file:
            file.write(b64decode(page.read()))


def read_xmp(path):
    """The colour table of a Lightroom look, under the names that read_dcp() uses.

    Adobe writes it as text, with five digits for every four bytes and the smallest digit first. Inside is a zlib stream.
    The DNG SDK describes it in dng_big_table.cpp."""
    with open(path, encoding="utf-8") as file:
        text = html.unescape(re.search(r'crs:Table_\w+="([^"]+)"', file.read())[1])
    words = (text[i:i + 5] for i in range(0, len(text), 5))
    packed = b"".join(sum(_DIGITS.index(digit) * 85 ** i for i, digit in enumerate(word)).to_bytes(len(word) - 1, "little")
                      for word in words)
    data = zlib.decompress(packed[4:])
    kind, version, hues, saturations, values = struct.unpack("<5I", data[:20])
    if (kind, version) != (0, 1):
        raise ValueError(f"{path} holds another kind of table")
    return {"LookTableDims": (hues, saturations, values), "LookTableData": np.frombuffer(data[20:-4], "<f4"),
            "LookTableEncoding": struct.unpack("<I", data[-4:])}


@cache
def _read(path):
    return read_xmp(path) if path.endswith(".xmp") else read_dcp(path)


@cache
def adobe_standard(body):
    """Adobe's own profile for a Hasselblad, with the tone curve that Lightroom adds."""
    with open(_local(_SDK), encoding="utf-8") as file:
        numbers = re.search(r"acr3_default::Evaluate.*?\{.*?\{(.*?)\}", file.read(), re.S)[1]
    curve = [float(number) for number in re.findall(r"\d\.\d+", numbers)]
    return {**load_calibration(BODIES[body][0]), "ToneCurve": np.stack([np.linspace(0, 1, len(curve)), curve], 1).ravel()}


def _table(profile):
    kind, data = ("LookTable", "LookTableData") if "LookTableData" in profile else ("HueSatMap", "HueSatMapData1")
    hues, saturations, values = profile[kind + "Dims"]
    table = np.reshape(profile[data], (values, hues, saturations, 3)).transpose(1, 2, 0, 3)
    return torch.tensor(np.asarray(table, np.float32)), profile.get(kind + "Encoding", [0])[0] == 1


def look(profile, base=None):
    """The colour table and tone curve of a profile, as a method for evaluate.score(). The table of `base` goes first."""
    table, encoded = _table(profile)
    points = np.reshape(profile["ToneCurve"], (-1, 2)).astype(float)
    curve = CubicSpline(*points.T, bc_type="natural")(srgb_decode(np.linspace(0, 1, 1024)))
    curve = torch.tensor(np.asarray(srgb_encode(curve.clip(0, 1)), np.float32))
    if not base:
        return lambda prophoto: fit.render(table, curve, prophoto, encoded)
    first, first_encoded = _table(base)
    return lambda prophoto: fit.render(table, curve, fit.apply_table(first, prophoto, first_encoded), encoded)


def prepare(name, scene):
    """The project's look, and the photo the way its profile calibrates it. None if it is not made for this camera."""
    url = PROFILES[name].get(scene.body)
    if not url:
        return None
    profile = _read(_local(url))
    if "ToneCurve" not in profile:
        base = adobe_standard(scene.body)
        return look({**profile, "ToneCurve": base["ToneCurve"]}, base), scene
    if "ForwardMatrix1" in profile and profile["UniqueCameraModel"] == BODIES[scene.body][0]:
        scene = replace(scene, source=torch.tensor(calibrate(scene.native, scene.white_balance, profile)))
    return look(profile), scene
