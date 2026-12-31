"""Develop a raw file with a Hasselblad look."""

import os
import struct
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import rawpy
import tifffile
from PIL import Image, ImageCms

from hncs.camera import camera_name, load_calibration
from hncs.color import apply_look, calibrate, srgb_encode
from hncs.dcp import read_tags
from hncs.lens import fringe_table, remove_fringes
from hncs.look import LOOKS
from hncs.noise import reduce_color_noise

_SRGB_ICC = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
_ROWS = 128  # pixel rows per work item, to save memory
_EXIF = 0x8769
_MAIN_DETAILS = (271, 272, 306)  # make, model, date
_SHOT_DETAILS = (33434, 33437, 34855, 36867, 36868, 36881, 37386, 41989, 42036)  # exposure, aperture, ISO, dates, lens


def decode(path, half_size=False, upright=True):
    """Demosaic only. Returns linear camera RGB, where 1.0 is sensor clipping, and the white balance."""
    with rawpy.imread(path) as raw:
        rgb = raw.postprocess(output_color=rawpy.ColorSpace.raw, user_wb=[1, 1, 1, 1], gamma=(1, 1),
                              no_auto_bright=True, adjust_maximum_thr=0, output_bps=16,
                              half_size=half_size, user_flip=None if upright else 0)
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
    native = remove_fringes(native, fringe_table(raw_path))
    native = reduce_color_noise(native, white_balance)
    exposure = look.exposure_for(calibration["UniqueCameraModel"]) + ev
    return develop(native, white_balance, calibration, look, exposure)


def shot_details(raw_path):
    """Camera, lens, date and exposure settings, as EXIF for the finished photo. No location."""
    exif = Image.Exif()
    try:
        with open(raw_path, "rb") as file:
            data = file.read(1 << 20)
        main = read_tags(data)[1]
        details = read_tags(data, int(main[_EXIF][0]))[1]
    except (ValueError, KeyError, IndexError, struct.error):
        return exif  # not based on TIFF: the photo is fine, it only lacks these details
    for source, tags, target in ((main, _MAIN_DETAILS, exif), (details, _SHOT_DETAILS, exif.get_ifd(_EXIF))):
        for tag in tags:
            if tag in source:
                value = source[tag]
                target[tag] = value if isinstance(value, str) else value[0].item()
    return exif


def save(image, path, exif=None):
    """Write a 16-bit TIFF, or a JPEG for any other extension. Both carry an sRGB profile."""
    exif = exif or Image.Exif()
    if path.lower().endswith((".tif", ".tiff")):
        details = [(tag, "s", 0, exif[tag], True) for tag in _MAIN_DETAILS if tag in exif]
        tifffile.imwrite(path, (image * 65535 + 0.5).astype(np.uint16), photometric="rgb",
                         iccprofile=_SRGB_ICC, extratags=details, metadata=None)
    else:
        Image.fromarray((image * 255 + 0.5).astype(np.uint8)).save(
            path, "JPEG", quality=95, subsampling=0, icc_profile=_SRGB_ICC, exif=exif)
