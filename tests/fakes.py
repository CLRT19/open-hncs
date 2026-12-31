"""A made-up camera, so the tests need no raw files and none of Adobe's data."""

import os

import numpy as np

from hncs.dcp import write_dcp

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
