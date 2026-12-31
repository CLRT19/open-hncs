"""Match brightness to the camera, using your own photos.

    python -m calibration.exposure "photos/*.ARW"

Compares each raw with the JPEG the camera stored inside it. Reports the exposure of each look, used
in openhncs/look.py, and checks the hidden exposure that openhncs/camera.py reads from Adobe's profiles.
It also runs Adobe's "Camera Standard" profile through openhncs.color: the closer that gets to the
camera's JPEG, the more our maths behaves like Lightroom's.
Your photos are only read. Nothing about them is saved.
"""

import argparse
import glob
import io
import math
import os
from concurrent.futures import ProcessPoolExecutor

import cv2
import numpy as np
import rawpy
import torch
from colour.difference import delta_E_CIE2000
from PIL import Image

from calibration.fit import lab
from openhncs.camera import PROFILE_FOLDERS, camera_name, load_calibration
from openhncs.color import apply_look, calibrate, srgb_decode, srgb_encode
from openhncs.dcp import read_dcp
from openhncs.look import LOOKS
from openhncs.raw import decode

STEPS = np.arange(-1.5, 2.6, 0.1)
WIDTH = 180


def _lab(linear_srgb):
    return lab(torch.tensor(np.asarray(linear_srgb, np.float32))).numpy()


def _camera_standard(camera):
    for folder in PROFILE_FOLDERS:
        path = os.path.join(folder, "Camera", camera, f"{camera} Camera Standard.dcp")
        if os.path.exists(path):
            return read_dcp(path)
    raise SystemExit(f'Adobe has no "Camera Standard" profile for the {camera}.')


def _profile_look(profile):
    """The table and curve inside a profile, in the layout apply_look() expects."""
    hues, saturations, values = (int(n) for n in profile["LookTableDims"])
    table = profile["LookTableData"].reshape(values, hues, saturations, 3).transpose(1, 2, 0, 3)
    points, steps = profile["ToneCurve"].reshape(-1, 2), np.linspace(0, 1, 1024)
    return table, srgb_encode(np.interp(srgb_decode(steps), points[:, 0], points[:, 1]))


def _matching_spots(path):
    """Small, aligned samples of the raw and its JPEG, away from edges, corners and clipping."""
    with rawpy.imread(path) as raw:
        jpeg = Image.open(io.BytesIO(raw.extract_thumb().data)).convert("RGB")
    native, white_balance = decode(path, half_size=True, upright=False)
    size = (WIDTH, round(WIDTH * native.shape[0] / native.shape[1]))
    native = cv2.resize(native, size, interpolation=cv2.INTER_AREA)
    target = srgb_decode(np.array(jpeg) / 255).astype(np.float32)
    target = cv2.resize(target, size, interpolation=cv2.INTER_AREA)
    detail = np.log(target.mean(-1) + 1e-3)
    flat = np.hypot(cv2.Sobel(detail, cv2.CV_32F, 1, 0), cv2.Sobel(detail, cv2.CV_32F, 0, 1)) < 0.8
    usable = flat & (target.max(-1) < 0.97) & (native.max(-1) < 0.97)
    inside = np.zeros_like(usable)
    inside[size[1] // 6:-(size[1] // 6), WIDTH // 6:-(WIDTH // 6)] = True
    return native[usable & inside], white_balance, _lab(target[usable & inside])


def measure(path):
    """[best EV for Camera Standard, its colour error, best EV for each look], or None."""
    cv2.setNumThreads(1)
    native, white_balance, target = _matching_spots(path)
    if len(native) < 200:
        return None
    calibration = load_calibration(camera_name(path))
    standard = _camera_standard(calibration["UniqueCameraModel"])
    prophoto, look = calibrate(native, white_balance, standard), _profile_look(standard)
    errors = [delta_E_CIE2000(_lab(apply_look(prophoto, *look, ev)), target).mean() for ev in STEPS]
    row = [STEPS[np.argmin(errors)], min(errors)]
    prophoto = calibrate(native, white_balance, calibration)
    for look in LOOKS.values():
        table, curve = look.table, look.curve
        gaps = [abs(np.median(_lab(apply_look(prophoto, table, curve, ev))[:, 0] - target[:, 0])) for ev in STEPS]
        row.append(STEPS[np.argmin(gaps)])
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("raws", help='your raw files, in quotes: "photos/*.ARW"')
    parser.add_argument("--limit", type=int, default=30, help="use at most this many (default: 30)")
    args = parser.parse_args()
    files = sorted(glob.glob(args.raws))
    if not files:
        raise SystemExit("No files found.")
    files = files[::math.ceil(len(files) / args.limit)]
    standard = _camera_standard(load_calibration(camera_name(files[0]))["UniqueCameraModel"])
    offset = float(standard.get("BaselineExposureOffset", [0.0])[0])

    with ProcessPoolExecutor(6) as pool:
        rows = np.array([row for row in pool.map(measure, files) if row])
    middle = np.median(rows, 0)
    baseline = middle[0] - offset
    print(f"{len(rows)} photos. Camera Standard matches the camera's JPEG to {middle[1]:.2f} CIEDE2000.")
    print(f"Hidden exposure: {baseline:+.2f} measured, {-offset:+.2f} according to Adobe's profiles")
    for look, ev in zip(LOOKS.values(), middle[2:]):
        print(f"{look.name}: exposure {ev - baseline:+.2f}")


if __name__ == "__main__":
    main()
