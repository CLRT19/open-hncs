"""Step 1: pair every Hasselblad raw with Hasselblad's own rendering of it.

    python -m calibration.prepare --fetch    # download the official samples first, about 1.5 GB
    python -m calibration.prepare

Put raws in data/x1d/ and data/x2d/. The target is the preview embedded in each raw, because
that is what the camera or Phocus rendered. The JPEGs published next to the official samples
are not used: 9 of 13 were made in Photoshop or Lightroom and show Adobe's colour instead.
"""

import argparse
import csv
import glob
import io
import os
import plistlib
import re
import subprocess
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

import cv2
import numpy as np
import rawpy
from PIL import Image

from hncs.camera import load_calibration
from hncs.color import PROPHOTO_TO_XYZ, calibrate, srgb_decode

DATA = "data"
PAIRS = os.path.join(DATA, "pairs")
SAMPLES = os.path.join(os.path.dirname(__file__), "samples.csv")
# Adobe's name for the sensor and filter generation of each body.
BODIES = {"x1d": "Hasselblad X1D-50", "x2d": "Hasselblad 100-22-Coated6"}
LONG_SIDE, BLOCK = 1080, 6  # register at 1080 pixels, then average 6 x 6 blocks
Image.MAX_IMAGE_PIXELS = None


def fetch():
    """Download the samples that Hasselblad publishes. Links in samples.csv marked manual need a browser."""
    def download(row):
        path = os.path.join(DATA, row["body"], row["file"])
        if not os.path.exists(path):
            subprocess.run(["curl", "-sfL", "--retry", "3", "-o", path + ".part", row["url"]], check=True)
            os.replace(path + ".part", path)

    for body in BODIES:
        os.makedirs(os.path.join(DATA, body), exist_ok=True)
    with open(SAMPLES, encoding="utf-8", newline="") as file:
        rows = [row for row in csv.DictReader(file) if row["download"] == "direct"]
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(download, rows))


# Phocus sliders that change colour or tone, with their neutral values. Exposure is left out on
# purpose: the fit gives every scene its own exposure.
PHOCUS_NEUTRAL = {"Contrast": 0, "Saturation": 0, "Vibrancy": 0, "Brightness": 0, "Clarity": 0,
                  "HighlightRecovery": 0, "ShadowFill": 0, "AutoHighlight": 0, "AutoShadow": 0,
                  "RemoveCastHighlight": 0, "RemoveCastShadow": 0}


def phocus_edited(path):
    """True if the settings a .fff was last saved with include a creative Phocus adjustment."""
    with open(path, "rb") as f:
        data = f.read()
    for match in re.finditer(rb"<\?xml.{0,300}?<plist", data, re.S):
        end = data.find(b"</plist>", match.start()) + 8
        try:
            plist = plistlib.loads(data[match.start():end])
        except Exception:  # truncated or unrelated XML
            continue
        history = plist.get("ImageSettings", [])
        if not history:
            continue
        current = plist.get("CurrentIx", len(history) - 1)
        settings = history[min(current, len(history) - 1)].get("ImageCorrection", {})
        if any(float(settings.get(key, neutral)) != neutral for key, neutral in PHOCUS_NEUTRAL.items()):
            return True
        # A gradation with more than its two end points is a hand-drawn curve.
        return any(len(curve.get("Points", [])) > 2 for curve in settings.get("Gradations", []))
    return False


def find_raws():
    """Every raw that shows an unedited Hasselblad rendering, as (path, scene name, body)."""
    raws = []
    for body in BODIES:
        for path in sorted(glob.glob(os.path.join(DATA, body, "*"))):
            if not path.lower().endswith((".3fr", ".fff")) or phocus_edited(path):
                continue
            name = os.path.basename(path).split(".")[0]
            raws.append((path, name if body == "x1d" else "X2DII_" + name, body))
    return raws


def _log_blur(x):
    g = np.log(cv2.GaussianBlur(x.astype(np.float32), (0, 0), 2) + 0.01)
    return ((g - g.mean()) / g.std()).astype(np.float32)


def register(job):
    """Align the two images, then keep blocks that are flat, unclipped and away from the corners."""
    path, name, body = job
    cv2.setNumThreads(1)
    with rawpy.imread(path) as raw:
        native = raw.postprocess(half_size=True, user_wb=[1, 1, 1, 1], no_auto_bright=True, output_bps=16,
                                 output_color=rawpy.ColorSpace.raw, gamma=(1, 1), user_flip=0)
        wb = np.array(raw.camera_whitebalance[:3])
        thumb = raw.extract_thumb()
    camera_jpeg = os.path.splitext(path)[0] + ".JPG"
    if os.path.exists(camera_jpeg):
        target = np.array(Image.open(camera_jpeg).convert("RGB"))
    elif thumb.format == rawpy.ThumbFormat.JPEG:
        target = np.array(Image.open(io.BytesIO(thumb.data)).convert("RGB"))
    else:
        target = thumb.data
    scale = LONG_SIDE / max(native.shape)
    size = (round(native.shape[1] * scale), round(native.shape[0] * scale))
    native = cv2.resize(native.astype(np.float32) / 65535, size, interpolation=cv2.INTER_AREA)
    pp = calibrate(native, wb, load_calibration(BODIES[body]))
    lum = pp @ PROPHOTO_TO_XYZ[1].astype(np.float32)

    best = None
    for turns in range(4):
        t = np.rot90(target, turns)
        if (t.shape[0] > t.shape[1]) != (size[1] > size[0]):
            continue
        t = srgb_decode(cv2.resize(t, size, interpolation=cv2.INTER_AREA) / 255).astype(np.float32)
        score = float((_log_blur(lum) * _log_blur(t[..., 1])).mean())
        if best is None or score > best[0]:
            best = (score, t)
    lin = best[1]
    corr, warp = cv2.findTransformECC(_log_blur(lum), _log_blur(lin[..., 1]), np.eye(3, dtype=np.float32),
                                      cv2.MOTION_HOMOGRAPHY, (3, 200, 1e-6), None, 5)
    lin = cv2.warpPerspective(lin, warp, size, flags=cv2.INTER_AREA | cv2.WARP_INVERSE_MAP,
                              borderValue=(-9, -9, -9))
    bad = (lin.min(-1) < 0) | (lin.max(-1) >= srgb_decode(np.array(252 / 255))) | (native.max(-1) > 0.97)

    h, w = size[1] // BLOCK, size[0] // BLOCK

    def blocks(z):
        return z[:h * BLOCK, :w * BLOCK].reshape(h, BLOCK, w, BLOCK, -1)
    flat = blocks(np.log(lum + 1e-3)).std((1, 3))[..., 0] < 0.18  # skip edges: registration is not perfect
    yy, xx = np.mgrid[0:h, 0:w]
    radius = 2 * np.hypot((yy + 0.5) * BLOCK - size[1] / 2, (xx + 0.5) * BLOCK - size[0] / 2) / np.hypot(*size)
    ok = ~blocks(bad)[..., 0].any((1, 3)) & flat & (radius < 0.85)  # skip corners: vignetting differs
    np.savez_compressed(os.path.join(PAIRS, name + ".npz"), x=blocks(pp).mean((1, 3)),
                        y=np.maximum(blocks(lin).mean((1, 3)), 0), ok=ok, body=body, path=path)
    return f"{name:30s} {body} corr {corr:.3f} usable {ok.mean():.2f}"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--fetch", action="store_true", help="download the official samples first")
    if parser.parse_args().fetch:
        fetch()
    os.makedirs(PAIRS, exist_ok=True)
    for stale in glob.glob(os.path.join(PAIRS, "*.npz")):
        os.remove(stale)
    with ProcessPoolExecutor(6) as pool:
        for line in pool.map(register, find_raws()):
            print(line, flush=True)


if __name__ == "__main__":
    main()
