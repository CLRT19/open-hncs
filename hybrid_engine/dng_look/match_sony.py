"""Re-derive the A7R III exposure constants in tools/cli/hncs_sony.py from your own photos.

    python3 -m hybrid_engine.dng_look.match_sony "photos/*.ARW"

For each photo this compares the JPEG the camera embedded in the raw with (1) Adobe's "Camera
Standard" profile run through dng.py - a check that dng.py matches the real DNG pipeline on
this camera, and the source of ADOBE_BASELINE_EV - and (2) our looks, whose mid-tone brightness
should match the camera's (EV). Photos are only read; nothing about them is saved.
"""
import argparse
import glob
import io
import os
from concurrent.futures import ProcessPoolExecutor

import cv2
import numpy as np
import rawpy
from PIL import Image

from hybrid_engine.dng_look import dng, evaluate, prepare
from tools.cli import hncs_sony


def measure(path):
    cv2.setNumThreads(1)
    with rawpy.imread(path) as raw:
        native = raw.postprocess(half_size=True, user_wb=[1, 1, 1, 1], no_auto_bright=True, output_bps=16,
                                 output_color=rawpy.ColorSpace.raw, gamma=(1, 1), user_flip=0)
        wb = np.array(raw.camera_whitebalance[:3])
        jpeg = Image.open(io.BytesIO(raw.extract_thumb().data)).convert("RGB")
    size = (180, round(180 * native.shape[0] / native.shape[1]))
    native = cv2.resize(native.astype(np.float32) / 65535, size, interpolation=cv2.INTER_AREA)
    target = cv2.resize(dng.srgb_decode(np.array(jpeg) / 255).astype(np.float32), size, interpolation=cv2.INTER_AREA)
    lum = np.log(target.mean(-1) + 1e-3)
    flat = np.hypot(cv2.Sobel(lum, cv2.CV_32F, 1, 0), cv2.Sobel(lum, cv2.CV_32F, 0, 1)) < 0.8
    ok = flat & (target.max(-1) < 0.97) & (native.max(-1) < 0.97)
    ok[:size[1] // 6], ok[-(size[1] // 6):], ok[:, :30], ok[:, -30:] = False, False, False, False
    if ok.sum() < 200:
        return None
    native, target = native[ok], evaluate._lab(target[ok])

    base = hncs_sony.find_base_profile()
    camera = dng.read_dcp(os.path.join(os.path.dirname(os.path.dirname(prepare.ADOBE)), "Camera",
                                       hncs_sony.CAMERA, f"{hncs_sony.CAMERA} Camera Standard.dcp"))
    pp_camera, _ = dng.calibrate(native, wb, camera)
    nh, ns, nv = (int(d) for d in camera["LookTableDims"])
    table = camera["LookTableData"].reshape(nv, nh, ns, 3).transpose(1, 2, 0, 3)
    points, grid = camera["ToneCurve"].reshape(-1, 2), np.linspace(0, 1, 1024)
    curve = dng.srgb_encode(np.interp(dng.srgb_decode(grid), points[:, 0], points[:, 1]))
    pp, _ = dng.calibrate(native, wb, base)
    evs = np.arange(-1.5, 2.6, 0.1)
    errors = [evaluate._score(dng.apply_look(pp_camera, table, curve, ev), target) for ev in evs]
    row = [evs[int(np.argmin(errors))], min(errors)]
    for look in ("x2d", "x1d"):
        t, c = hncs_sony.load_look(look)
        gap = [abs(np.median(evaluate._lab(dng.apply_look(pp, t, c, ev))[:, 0] - target[:, 0])) for ev in evs]
        row.append(evs[int(np.argmin(gap))])
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("raws", help="quoted glob of A7R III .ARW files")
    parser.add_argument("--limit", type=int, default=30)
    args = parser.parse_args()
    files = sorted(glob.glob(args.raws))
    files = files[::max(1, -(-len(files) // args.limit))]
    with ProcessPoolExecutor(6) as pool:
        rows = np.array([r for r in pool.map(measure, files) if r])
    mid = np.median(rows, 0)
    print(f"{len(rows)} photos. Adobe Camera Standard via dng.py vs the camera's JPEG: dE00 {mid[1]:.2f} at {mid[0]:+.2f} EV")
    print(f"ADOBE_BASELINE_EV = {mid[0] + 0.15:+.2f}   EV x2d = {mid[2]:+.2f}   EV x1d = {mid[3]:+.2f}")


if __name__ == "__main__":
    main()
