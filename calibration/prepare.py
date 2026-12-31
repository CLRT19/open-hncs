"""Step 1: pair every Hasselblad raw with Hasselblad's own rendering of it.

    python -m calibration.prepare --fetch    # first download the samples that are free to fetch
    python -m calibration.prepare

Put raws in data/x1d/, data/x2d/ (X2D II), data/x2d100c/ or data/cfv100c/. The target is the preview
embedded in each raw, because that is what the camera or Phocus rendered. The JPEGs published next to the
official samples are not used: 9 of 13 were made in Photoshop or Lightroom and show Adobe's
colour instead.
"""

import argparse
import csv
import glob
import io
import os
import plistlib
import re
import struct
import subprocess
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

import cv2
import numpy as np
import rawpy
from PIL import Image

from hncs.camera import load_calibration
from hncs.color import PROPHOTO_TO_XYZ, calibrate, srgb_decode
from hncs.dcp import read_tags
from hncs.raw import decode

DATA = "data"
PAIRS = os.path.join(DATA, "pairs")
SAMPLES = os.path.join(os.path.dirname(__file__), "samples.csv")
# For each folder: Adobe's name for that sensor and filter generation, and the look it teaches.
BODIES = {
    "x1d": ("Hasselblad X1D-50", "x1d"),
    "x2d": ("Hasselblad 100-22-Coated6", "x2d"),
    "x2d100c": ("Hasselblad 100-20-Coated6", "x2d"),
    "cfv100c": ("Hasselblad 100-20-Coated6", "x2d"),
}
LONG_SIDE, BLOCK = 1080, 6  # register at 1080 pixels, then average 6 x 6 blocks
Image.MAX_IMAGE_PIXELS = None


def samples():
    """Every known sample file. Photos of one day or one subject, by one photographer, share a group."""
    with open(SAMPLES, encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def fetch():
    """Download the samples marked direct. The others need a browser, as Hasselblad's terms ask for its own."""
    def download(row):
        path = os.path.join(DATA, row["body"], row["file"])
        if not os.path.exists(path):
            subprocess.run(["curl", "-sfL", "--retry", "3", "-o", path + ".part", row["url"]], check=True)
            os.replace(path + ".part", path)

    for body in BODIES:
        os.makedirs(os.path.join(DATA, body), exist_ok=True)
    rows = [row for row in samples() if row["download"] == "direct"]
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


_EXIF, _MAKER_NOTE, _TONE_VALUES = 0x8769, 0x927C, 0x7A


def has_adaptive_tone(path):
    """True if the camera chose a tone curve for this one photo, as the X2D II often does.

    The X2D II then stores the values it chose in its maker note, and zeros otherwise. No fixed
    look can follow such a photo, so these are scored on their own and never used for fitting."""
    with open(path, "rb") as file:
        data = file.read(1 << 22)
    exif = read_tags(data, int(read_tags(data)[1][_EXIF][0]))[1]
    if _MAKER_NOTE not in exif:
        return False
    try:
        maker_note = read_tags(data, data.index(exif[_MAKER_NOTE].tobytes()[:256]))[1]
    except (struct.error, ValueError):  # some Phocus files keep the note in another form
        return False
    return bool(np.any(maker_note.get(_TONE_VALUES, 0)))


def find_raws():
    """Every raw that shows an unedited Hasselblad rendering, as (path, body, scene name, group)."""
    groups = {(row["body"], row["file"].lower()): row["group"] for row in samples()}
    raws = []
    for body in BODIES:
        for path in sorted(glob.glob(os.path.join(DATA, body, "*"))):
            if not path.lower().endswith((".3fr", ".fff")) or phocus_edited(path):
                continue
            file = os.path.basename(path)
            key = (body, file.lower())
            if key not in groups:
                print(f"{path} is not in samples.csv, so it counts as a shoot of its own")
            name = f"{body}-{file.split('.')[0]}"
            raws.append((path, body, name, groups.get(key) or name))
    return raws


def _log_blur(x):
    g = np.log(cv2.GaussianBlur(x.astype(np.float32), (0, 0), 2) + 0.01)
    return ((g - g.mean()) / g.std()).astype(np.float32)


def register(job):
    """Align the two images, then keep blocks that are flat, unclipped and away from the corners."""
    path, body, name, group = job
    camera, look = BODIES[body]
    cv2.setNumThreads(1)
    with rawpy.imread(path) as raw:
        preview = raw.extract_thumb()
    is_jpeg = preview.format == rawpy.ThumbFormat.JPEG
    target = np.array(Image.open(io.BytesIO(preview.data)).convert("RGB")) if is_jpeg else preview.data
    native, wb = decode(path, half_size=True, upright=False)
    scale = LONG_SIDE / max(native.shape)
    size = (round(native.shape[1] * scale), round(native.shape[0] * scale))
    native = cv2.resize(native, size, interpolation=cv2.INTER_AREA)
    pp = calibrate(native, wb, load_calibration(camera))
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
                        y=np.maximum(blocks(lin).mean((1, 3)), 0), ok=ok, body=body, look=look, group=group,
                        native=blocks(native).mean((1, 3)), white_balance=wb,
                        adaptive=has_adaptive_tone(path))
    return f"{name:32s} aligned {corr:.3f}, {ok.mean():.0%} usable"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--fetch", action="store_true", help="first download the samples marked direct")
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
