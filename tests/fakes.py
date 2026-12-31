"""A made-up camera, so the tests need no raw files and none of Adobe's data."""

import os

import numpy as np
import tifffile

from openhncs.dcp import write_dcp

CAMERA = "Sony ILCE-7RM3"


def calibration():
    camera = np.array([[0.66, -0.18, -0.05], [-0.52, 1.30, 0.25], [-0.10, 0.17, 0.65]]).ravel()
    forward = np.array([[0.55, 0.26, 0.1543], [0.32, 0.63, 0.05], [0.15, 0.0, 0.6751]]).ravel()  # rows add up to D50
    unchanged = np.tile([0.0, 1.0, 1.0], (6, 2, 1)).ravel()
    return {
        "UniqueCameraModel": CAMERA,
        "ColorMatrix1": camera, "ColorMatrix2": camera,
        "ForwardMatrix1": forward, "ForwardMatrix2": forward,
        "CalibrationIlluminant1": 17, "CalibrationIlluminant2": 21,
        "HueSatMapDims": [6, 2, 1], "HueSatMapData1": unchanged, "HueSatMapData2": unchanged,
    }


def install(folder, camera=CAMERA, **changes):
    """Lay out a folder the way Adobe does."""
    os.makedirs(os.path.join(folder, "Adobe Standard"), exist_ok=True)
    profile = {**calibration(), "UniqueCameraModel": camera, **changes}
    write_dcp(os.path.join(folder, "Adobe Standard", f"{camera} Adobe Standard.dcp"), profile)


def raw_photo(path, native, white_balance):
    """Write linear camera RGB the way a sensor sees it, one colour per pixel, as a small DNG."""
    mosaic = native[..., 1].copy()
    mosaic[::2, ::2], mosaic[1::2, 1::2] = native[::2, ::2, 0], native[1::2, 1::2, 2]
    neutral = [int(n) for gain in white_balance for n in (1_000_000, round(gain * 1_000_000))] if white_balance else []
    matrix = [int(n) for value in calibration()["ColorMatrix1"] for n in (round(value * 10_000), 10_000)]
    tags = [(33421, "H", 2, (2, 2), True), (33422, "B", 4, (0, 1, 1, 2), True), (50706, "B", 4, (1, 4, 0, 0), True),
            (50708, "s", 0, CAMERA, True), (50717, "I", 1, 65535, True), (50721, "2i", 9, matrix, True)]
    if neutral:
        tags.append((50728, "2I", 3, neutral, True))
    tifffile.imwrite(path, (mosaic * 65535).astype(np.uint16), photometric="cfa", extratags=tags, metadata=None)
