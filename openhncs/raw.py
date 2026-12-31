"""Develop a raw file with a Hasselblad look."""

import os
import struct
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import rawpy
import tifffile
from PIL import Image, ImageCms

from openhncs.camera import OpenHNCSError, camera_name, hidden_exposure, load_calibration, sensor_tags
from openhncs.color import apply_look, calibrate, srgb_encode
from openhncs.dcp import read_tags
from openhncs.lens import FRINGE_TABLE, remove_fringes
from openhncs.look import LOOKS
from openhncs.noise import reduce_noise

_SRGB_ICC = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
_ROWS = 128  # pixel rows per work item, to save memory
_EXIF = 0x8769
_DATA_BLOCKS = ((273, 279), (324, 325))  # where the sensor data is: positions and sizes, of strips or tiles
_MAIN_DETAILS = (271, 272, 306)  # make, model, date
_SHOT_DETAILS = (33434, 33437, 34855, 36867, 36868, 36881, 37386, 41989, 42036)  # exposure, aperture, ISO, dates, lens


def decode(path, half_size=False, upright=True):
    """Demosaic only. Returns linear camera RGB, where 1.0 is sensor clipping, and the white balance."""
    try:
        with rawpy.imread(path) as raw:
            white_balance = np.array(raw.camera_whitebalance[:3])
            if not white_balance.min() > 0:
                raise OpenHNCSError("This raw photo does not say which white balance was used.")
            # Demosaicing compares the three colours with each other, so it needs them balanced.
            # Otherwise every fine edge gets a coloured outline. The balance is taken out again below.
            gain = (white_balance / white_balance.min()).astype(np.float32)
            rgb = raw.postprocess(output_color=rawpy.ColorSpace.raw, user_wb=[*gain, gain[1]], gamma=(1, 1),
                                  no_auto_bright=True, adjust_maximum_thr=0, output_bps=16,
                                  half_size=half_size, user_flip=None if upright else 0)
            return rgb / (65535 * gain), white_balance
    except rawpy.LibRawFileUnsupportedError:
        raise OpenHNCSError("This is not a raw photo, or a kind that OpenHNCS cannot read yet.") from None
    except rawpy.LibRawError:
        raise OpenHNCSError("This raw photo is damaged.") from None


def _is_complete(path, sensor):
    """False if the file ends before its photo does, as after an interrupted copy."""
    size = os.path.getsize(path)
    return all((sensor[start].astype(np.int64) + sensor[length]).max() <= size
               for start, length in _DATA_BLOCKS if start in sensor and length in sensor)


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
    sensor = sensor_tags(raw_path)
    if not _is_complete(raw_path, sensor):
        raise OpenHNCSError("Part of this raw photo is missing. Copy it from the memory card again.")
    native, white_balance = decode(raw_path, half_size)
    native = remove_fringes(native, sensor.get(FRINGE_TABLE))
    native = reduce_noise(native, white_balance)
    exposure = look.exposure + hidden_exposure(calibration["UniqueCameraModel"]) + ev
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
            if len(source.get(tag, ())):
                value = source[tag]
                target[tag] = value if isinstance(value, str) else value[0].item()
    return exif


def save(image, path, exif=None):
    """Write a 16-bit TIFF, or a JPEG for any other extension. Both carry an sRGB profile."""
    exif = exif or Image.Exif()
    unfinished = path + ".unfinished"  # a stopped run must not leave half a photo under its real name
    try:
        if path.lower().endswith((".tif", ".tiff")):
            details = [(tag, "s", 0, exif[tag], True) for tag in _MAIN_DETAILS if tag in exif]
            tifffile.imwrite(unfinished, (image * 65535 + 0.5).astype(np.uint16), photometric="rgb",
                             iccprofile=_SRGB_ICC, extratags=details, metadata=None)
        else:
            Image.fromarray((image * 255 + 0.5).astype(np.uint8)).save(
                unfinished, "JPEG", quality=95, subsampling=0, icc_profile=_SRGB_ICC, exif=exif)
        os.replace(unfinished, path)
    finally:
        if os.path.exists(unfinished):
            os.remove(unfinished)
