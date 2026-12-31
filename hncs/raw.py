"""Develop a raw file with a Hasselblad look."""

import os
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import rawpy
import tifffile
from PIL import Image, ImageCms

from hncs.camera import camera_name, load_calibration
from hncs.color import apply_look, calibrate, srgb_encode
from hncs.look import LOOKS
from hncs.noise import reduce_color_noise

_SRGB_ICC = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
_ROWS = 128  # pixel rows per work item: keeps memory low on 40-100 megapixel files


def decode(path, half_size=False):
    """Demosaic only. Returns upright linear camera RGB and the camera's white balance."""
    with rawpy.imread(path) as raw:
        rgb = raw.postprocess(output_color=rawpy.ColorSpace.raw, user_wb=[1, 1, 1, 1], gamma=(1, 1),
                              no_auto_bright=True, output_bps=16, half_size=half_size)
        return rgb.astype(np.float32) / 65535, np.array(raw.camera_whitebalance[:3])


def develop(native, white_balance, calibration, look, ev):
    """Camera RGB to sRGB-encoded RGB between 0 and 1."""
    table, curve = look.table, look.curve

    def strip(top):
        prophoto = calibrate(native[top:top + _ROWS], white_balance, calibration)
        return srgb_encode(apply_look(prophoto, table, curve, ev)).astype(np.float32)

    with ThreadPoolExecutor(min(8, os.cpu_count() or 1)) as pool:
        return np.concatenate(list(pool.map(strip, range(0, len(native), _ROWS))))


def render(raw_path, look="x2d", ev=0.0, camera=None, half_size=False):
    """Develop a raw file. Returns an sRGB image as a float array, height x width x 3.

    ev adds exposure in stops. camera overrides the name stored in the file.
    """
    look = LOOKS[look]
    calibration = load_calibration(camera or camera_name(raw_path))
    native, white_balance = decode(raw_path, half_size)
    native = reduce_color_noise(native, white_balance)
    exposure = look.exposure_for(calibration["UniqueCameraModel"]) + ev
    return develop(native, white_balance, calibration, look, exposure)


def save(image, path):
    """Write a 16-bit TIFF, or a JPEG for any other extension. Both carry an sRGB profile."""
    if path.lower().endswith((".tif", ".tiff")):
        tifffile.imwrite(path, (image * 65535 + 0.5).astype(np.uint16), photometric="rgb", iccprofile=_SRGB_ICC)
    else:
        Image.fromarray((image * 255 + 0.5).astype(np.uint8)).save(
            path, "JPEG", quality=95, subsampling=0, icc_profile=_SRGB_ICC)
