"""Score the finished X2D II look on 170 photos that were never used to make it.

    python -m calibration.second_test    # rewrites calibration/second_test.json

The photos are by Thomas Hammoudi, taken with an X2D II. They published colour measurements of each raw
and of its Phocus export (CC BY 4.0), so no raw files are needed. For the first 33 photos they also
measured the camera's own JPEG. That shows how much Hasselblad differs from Hasselblad.

Keep it a test: never fit a look on these photos. ThomasHMD's profile was, so do not compare it here.
"""

import json
import os
import urllib.request
import zlib
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import torch

from calibration import evaluate, fit
from calibration.prepare import BODIES, DATA
from hncs import LOOKS
from hncs.camera import load_calibration
from hncs.color import SRGB_TO_XYZ, calibrate, srgb_decode

URL = ("https://raw.githubusercontent.com/ThomasHMD/hncs-lightroom-profile/"
       "f3e9f7fea33dd13d0e64c447198a63215a451465/data/")
FILES = ("samples-pass1.npz", "samples-pass2.npz")
RESULTS = os.path.join(os.path.dirname(__file__), "second_test.json")
BLOCK = 16  # the size of a measured spot, in pixels
FEWEST_SPOTS = 300


def _local(file):
    return os.path.join(DATA, "second_test", file)


def photos():
    """Every photo with enough spots, one dictionary each."""
    found = []
    for file in FILES:
        with np.load(_local(file)) as data:
            data = {key: data[key] for key in data.files}
        for i, name in enumerate(data["noms"]):
            here = data["image"] == i
            if here.sum() < FEWEST_SPOTS:
                continue
            size = np.array([data["image_height"][i], data["image_width"][i]])
            spots = (np.stack([data["by"][here], data["bx"][here]], 1) + 0.5) * BLOCK
            photo = {"name": str(name), "native": data["cam_rgb"][here], "phocus": data["phocus_xyz"][here],
                     "white_balance": data["wb_as_shot"][i][:3].astype(float),
                     "edge": (((spots - size / 2) ** 2).sum(1) / ((size / 2) ** 2).sum()).astype(np.float32)}
            if "jpeg_xyz" in data:
                photo["jpeg"] = data["jpeg_xyz"][here]
            found.append(photo)
    return found


def score(photo):
    """How far our look, and the camera's own JPEG, are from Phocus."""
    torch.set_num_threads(1)
    renderings = {key: photo[key] @ np.linalg.inv(SRGB_TO_XYZ).T for key in ("phocus", "jpeg") if key in photo}
    gain = photo["white_balance"] / photo["white_balance"].min()
    usable = (photo["native"] * gain).max(1) < 0.97  # leave out what is blown out, or outside sRGB
    for rgb in renderings.values():
        usable &= (rgb.min(1) > -0.002) & (rgb.max(1) < srgb_decode(np.array(252 / 255)))
    spots = np.flatnonzero(usable)
    spots = np.random.default_rng(zlib.crc32(photo["name"].encode())).choice(spots, min(1000, len(spots)), replace=False)

    def scene(source):
        target = torch.tensor(renderings["phocus"][spots].clip(0, 1).astype(np.float32))
        source = torch.tensor(np.asarray(source, np.float32))
        return fit.Scene(photo["name"], "x2d", "x2d", photo["name"], False, source, target, torch.tensor(photo["edge"][spots]))

    look = LOOKS["x2d"]
    table, curve = torch.tensor(look.table), torch.tensor(look.curve)
    prophoto = calibrate(photo["native"][spots], photo["white_balance"], load_calibration(BODIES["x2d"][0]))
    result = {"HNCS": evaluate.score(lambda x: fit.render(table, curve, x), scene(prophoto))}
    if "jpeg" in renderings:
        result["camera JPEG"] = evaluate.score(lambda x: x.clamp(0, 1), scene(renderings["jpeg"][spots]))
    return {method: {kind: round(value, 4) for kind, value in row.items()} for method, row in result.items()}


def main():
    os.makedirs(os.path.dirname(_local("")), exist_ok=True)
    for file in FILES:
        if not os.path.exists(_local(file)):
            urllib.request.urlretrieve(URL + file, _local(file))
    found = photos()
    with ProcessPoolExecutor(evaluate.WORKERS) as pool:
        results = dict(zip((photo["name"] for photo in found), pool.map(score, found, chunksize=4)))
    evaluate.save(results, RESULTS)
    both = [row for row in results.values() if "camera JPEG" in row]
    for label, rows, method in ((f"HNCS, {len(results)} photos", results.values(), "HNCS"),
                                (f"HNCS, the {len(both)} photos with a JPEG", both, "HNCS"),
                                ("Hasselblad's own JPEG, the same photos", both, "camera JPEG")):
        print(label, *(f"{kind} {np.mean([row[method][kind] for row in rows]):.2f}" for kind in evaluate.KINDS))


if __name__ == "__main__":
    main()
