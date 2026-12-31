"""Build matched samples: Hasselblad raw (calibrated, linear) vs the Hasselblad render of the same frame.

    python3 -m hybrid_engine.dng_look.prepare --fetch    # official raws from cdn.hasselblad.com, ~1.5 GB
    python3 -m hybrid_engine.dng_look.prepare            # uses raws already on disk

The target is the preview embedded in each raw, not the JPEG published next to it: 9 of the
13 published JPEGs were re-rendered in Photoshop/Lightroom, so they show Adobe's colour.
(LibRaw stamps "dcraw v9.26" on previews it extracts; that tag is not evidence of an edit.)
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

from hybrid_engine.dng_look import dng

RAW_DIR = "raw_calib_cache"
PAIR_DIR = os.path.join(RAW_DIR, "dng_look_pairs")
ADOBE = ("/Applications/Adobe Lightroom.app/Contents/Resources/CameraProfiles/Adobe Standard/"
         "Hasselblad {} Adobe Standard.dcp")
WORK, BLOCK = 1080, 6
Image.MAX_IMAGE_PIXELS = None


def fetch():
    urls = set()
    for name in ("hasselblad_raw_jpeg_pairs.csv", "hasselblad_sample_images.csv"):
        with open(f"datasets/hasselblad/{name}", encoding="utf-8-sig", newline="") as f:
            urls |= {r["raw_url"].replace("http://", "https://") for r in csv.DictReader(f)
                     if r["raw_url"].lower().endswith((".3fr", ".fff"))}

    def get(url):
        out = os.path.join(RAW_DIR, os.path.basename(url))
        stem, ext = os.path.splitext(out)
        if os.path.exists(out) or os.path.exists(f"{stem}.jpg{ext}"):  # second form: tools.fit.calibrate
            return
        subprocess.run(["curl", "-sfL", "--retry", "3", "-o", out + ".part", url], check=True)
        os.replace(out + ".part", out)
    os.makedirs(RAW_DIR, exist_ok=True)
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(get, sorted(urls)))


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
    """[(path, scene name, generation, Adobe profile name, sidecar jpeg or None)], unedited only."""
    found = []
    for path in sorted(glob.glob(f"{RAW_DIR}/*.3FR") + glob.glob(f"{RAW_DIR}/*.fff")):
        if not (path.endswith(".fff") and phocus_edited(path)):
            found.append((path, os.path.basename(path).split(".")[0], "x1d", "X1D-50", None))
    for path in sorted(glob.glob("datasets/hasselblad/contributed/*/raw/**/*.3FR", recursive=True)):
        side = path.replace("/raw/", "/jpeg/").replace(".3FR", ".JPG")
        name = "X2DII_" + os.path.basename(path).split(".")[0]
        found.append((path, name, "x2d", "100-22-Coated6", side if os.path.exists(side) else None))
    return found


def _log_blur(x):
    g = np.log(cv2.GaussianBlur(x.astype(np.float32), (0, 0), 2) + 0.01)
    return ((g - g.mean()) / g.std()).astype(np.float32)


def register(job):
    path, name, generation, profile, side = job
    cv2.setNumThreads(1)
    with rawpy.imread(path) as raw:
        native = raw.postprocess(half_size=True, user_wb=[1, 1, 1, 1], no_auto_bright=True, output_bps=16,
                                 output_color=rawpy.ColorSpace.raw, gamma=(1, 1), user_flip=0)
        wb = np.array(raw.camera_whitebalance[:3])
        thumb = raw.extract_thumb()
    if side:
        target = np.array(Image.open(side).convert("RGB"))
    elif thumb.format == rawpy.ThumbFormat.JPEG:
        target = np.array(Image.open(io.BytesIO(thumb.data)).convert("RGB"))
    else:
        target = thumb.data
    scale = WORK / max(native.shape)
    size = (round(native.shape[1] * scale), round(native.shape[0] * scale))
    native = cv2.resize(native.astype(np.float32) / 65535, size, interpolation=cv2.INTER_AREA)
    pp, cct = dng.calibrate(native, wb, dng.read_dcp(ADOBE.format(profile)))
    lum = pp @ dng.PROPHOTO_TO_XYZ[1].astype(np.float32)

    best = None
    for turns in range(4):
        t = np.rot90(target, turns)
        if (t.shape[0] > t.shape[1]) != (size[1] > size[0]):
            continue
        t = dng.srgb_decode(cv2.resize(t, size, interpolation=cv2.INTER_AREA) / 255).astype(np.float32)
        score = float((_log_blur(lum) * _log_blur(t[..., 1])).mean())
        if best is None or score > best[0]:
            best = (score, t)
    lin = best[1]
    corr, warp = cv2.findTransformECC(_log_blur(lum), _log_blur(lin[..., 1]), np.eye(3, dtype=np.float32),
                                      cv2.MOTION_HOMOGRAPHY, (3, 200, 1e-6), None, 5)
    lin = cv2.warpPerspective(lin, warp, size, flags=cv2.INTER_AREA | cv2.WARP_INVERSE_MAP,
                              borderValue=(-9, -9, -9))
    bad = (lin.min(-1) < 0) | (lin.max(-1) >= dng.srgb_decode(np.array(252 / 255))) | (native.max(-1) > 0.97)

    h, w = size[1] // BLOCK, size[0] // BLOCK

    def blocks(z):
        return z[:h * BLOCK, :w * BLOCK].reshape(h, BLOCK, w, BLOCK, -1)
    flat = blocks(np.log(lum + 1e-3)).std((1, 3))[..., 0] < 0.18  # skip edges: registration is not perfect
    yy, xx = np.mgrid[0:h, 0:w]
    radius = 2 * np.hypot((yy + 0.5) * BLOCK - size[1] / 2, (xx + 0.5) * BLOCK - size[0] / 2) / np.hypot(*size)
    ok = ~blocks(bad)[..., 0].any((1, 3)) & flat & (radius < 0.85)  # skip corners: vignetting differs
    np.savez_compressed(os.path.join(PAIR_DIR, name + ".npz"), x=blocks(pp).mean((1, 3)),
                        y=np.maximum(blocks(lin).mean((1, 3)), 0), ok=ok, generation=generation, path=path)
    return f"{name:30s} {generation} corr {corr:.3f} cct {cct:5.0f} usable {ok.mean():.2f}"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--fetch", action="store_true", help="download the official raws first")
    if parser.parse_args().fetch:
        fetch()
    os.makedirs(PAIR_DIR, exist_ok=True)
    for stale in glob.glob(os.path.join(PAIR_DIR, "*.npz")):
        os.remove(stale)
    with ProcessPoolExecutor(6) as pool:
        for line in pool.map(register, find_raws()):
            print(line, flush=True)


if __name__ == "__main__":
    main()
