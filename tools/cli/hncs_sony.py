"""Hasselblad colour for Sony A7R III raw files.

    python3 -m tools.cli.hncs_sony render DSC0001.ARW out.jpg            # one photo
    python3 -m tools.cli.hncs_sony render "photos/*.ARW" out_dir --look x1d
    python3 -m tools.cli.hncs_sony dcp out_dir                           # Lightroom profiles

Two looks: x2d (X2D II generation, default) and x1d (X1D / X1D II generation).
How they were measured: hybrid_engine/dng_look/README.md.

The A7R III's own calibration comes from the Adobe Standard profile that ships inside
Lightroom / Camera Raw. It is read from the local install when you run this; Adobe's data
is not in this repository, so don't commit the .dcp files this writes.
"""
import argparse
import glob
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import rawpy
from PIL import Image, ImageCms

from hybrid_engine.dng_look import dng

LOOKS_PATH = os.path.join(os.path.dirname(dng.__file__), "looks.npz")
CAMERA = "Sony ILCE-7RM3"
# Exposure that puts mid-tones where the A7R III's own JPEG puts them (median of 26 photos).
EV = {"x2d": 0.30, "x1d": 0.50}
# Lightroom adds its own hidden baseline for this body: rendering Adobe's "Camera Standard"
# (offset -0.15) matched the camera JPEG at -0.05, so the baseline is about +0.10.
ADOBE_BASELINE_EV = 0.10
LABELS = {"x2d": "HNCS X2D II", "x1d": "HNCS X1D"}
_PROFILE_DIRS = [
    "/Applications/Adobe Lightroom.app/Contents/Resources/CameraProfiles",
    "/Applications/Adobe Lightroom Classic/Adobe Lightroom Classic.app/Contents/Resources/CameraProfiles",
    "/Library/Application Support/Adobe/CameraRaw/CameraProfiles",
    os.path.join(os.environ.get("PROGRAMDATA", r"C:\ProgramData"), "Adobe", "CameraRaw", "CameraProfiles"),
]


def load_look(name):
    with np.load(LOOKS_PATH) as data:
        return data[f"{name}_table"], data[f"{name}_curve"]


def find_base_profile(explicit=None):
    paths = [explicit] if explicit else [
        os.path.join(d, "Adobe Standard", f"{CAMERA} Adobe Standard.dcp") for d in _PROFILE_DIRS]
    for path in paths:
        if os.path.exists(path):
            return dng.read_dcp(path)
    raise SystemExit(f"'{CAMERA} Adobe Standard.dcp' not found. Install Lightroom or the free "
                     "Adobe DNG Converter, or pass --base <file.dcp>.")


def decode(path, half_size=False):
    """Raw file -> (upright linear camera RGB float32, as-shot white-balance multipliers)."""
    with rawpy.imread(path) as raw:
        rgb = raw.postprocess(half_size=half_size, user_wb=[1, 1, 1, 1], no_auto_bright=True,
                              output_bps=16, output_color=rawpy.ColorSpace.raw, gamma=(1, 1))
        return rgb.astype(np.float32) / 65535, np.array(raw.camera_whitebalance[:3])


def render(native, wb, profile, look, ev=0.0, rows=128):
    """Camera RGB -> sRGB-encoded float image, in parallel row strips to bound memory."""
    table, curve = load_look(look)

    def strip(y):
        pp, _ = dng.calibrate(native[y:y + rows], wb, profile)
        return dng.srgb_encode(dng.apply_look(pp, table, curve, EV[look] + ev)).astype(np.float32)
    with ThreadPoolExecutor(min(8, os.cpu_count() or 1)) as pool:
        return np.concatenate(list(pool.map(strip, range(0, len(native), rows))))


def build_dcp(base, look):
    """Base calibration + our look, as a dict ready for dng.write_dcp()."""
    table, curve = load_look(look)
    keep = ("ColorMatrix1", "ColorMatrix2", "CalibrationIlluminant1", "CalibrationIlluminant2",
            "ForwardMatrix1", "ForwardMatrix2", "HueSatMapDims", "HueSatMapData1", "HueSatMapData2")
    x = np.linspace(0, 1, 256)
    y = np.interp(x, np.linspace(0, 1, len(curve)), curve)
    return {
        **{k: base[k] for k in keep if k in base},
        "UniqueCameraModel": base["UniqueCameraModel"],
        "ProfileName": LABELS[look],
        "Copyright": "Look: HNCS project (MIT). Calibration: from the locally installed Adobe Standard profile.",
        "EmbedPolicy": 0,
        "LookTableDims": table.shape[:3],
        "LookTableData": table.transpose(2, 0, 1, 3),  # file order: value, hue, saturation
        "LookTableEncoding": 1,  # value axis is sRGB-encoded
        "ToneCurve": np.stack([dng.srgb_decode(x), dng.srgb_decode(y)], 1),
        "BaselineExposureOffset": EV[look] - ADOBE_BASELINE_EV,
        "DefaultBlackRender": 1,  # none: the black point is already in the curve
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--base", help="Adobe Standard .dcp for the A7R III (found automatically)")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("render", help="develop raw files to .jpg or 16-bit .tif")
    p.add_argument("input", help="raw file, or a quoted glob")
    p.add_argument("output", help="output file, or a folder when the input matches several files")
    p.add_argument("--look", choices=sorted(EV), default="x2d")
    p.add_argument("--ev", type=float, default=0.0, help="extra exposure in stops")
    p.add_argument("--half", action="store_true", help="half resolution, much faster")
    p = sub.add_parser("dcp", help="write camera profiles for Lightroom / Camera Raw")
    p.add_argument("output", help="folder to write to")
    args = parser.parse_args(argv)
    base = find_base_profile(args.base)

    if args.command == "dcp":
        os.makedirs(args.output, exist_ok=True)
        for look in EV:
            path = os.path.join(args.output, f"{CAMERA} {LABELS[look]}.dcp")
            dng.write_dcp(path, build_dcp(base, look))
            print(path)
        return 0

    files = sorted(glob.glob(args.input)) or [args.input]
    many = len(files) > 1 or os.path.isdir(args.output)
    if many:
        os.makedirs(args.output, exist_ok=True)
    for path in files:
        out = args.output
        if many:
            out = os.path.join(out, os.path.splitext(os.path.basename(path))[0] + f"_{args.look}.jpg")
        image = render(*decode(path, args.half), base, args.look, args.ev)
        if out.lower().endswith((".tif", ".tiff")):
            import tifffile
            tifffile.imwrite(out, (image * 65535 + 0.5).astype(np.uint16), photometric="rgb",
                             iccprofile=ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes())
        else:
            Image.fromarray((image * 255 + 0.5).astype(np.uint8)).save(
                out, quality=95, subsampling=0,
                icc_profile=ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes())
        print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
