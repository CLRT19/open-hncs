"""The two Hasselblad looks, and how to turn one into a Lightroom profile."""

import os
from dataclasses import dataclass

import numpy as np

from openhncs.color import srgb_decode

_DATA = os.path.join(os.path.dirname(__file__), "looks.npz")


@dataclass(frozen=True)
class Look:
    key: str
    name: str
    exposure: float  # stops on top of Lightroom's hidden exposure, so mid-tones are as bright as the camera's JPEG

    def _load(self, part):
        with np.load(_DATA) as data:
            return data[f"{self.key}_{part}"]

    @property
    def table(self):
        """[72 hues, 16 saturations, 16 values] -> (hue shift in degrees, saturation scale, value scale)"""
        return self._load("table")

    @property
    def curve(self):
        """Tone curve: sRGB-encoded output at 28 even steps of sRGB-encoded input."""
        return self._load("curve")

    def profile(self, calibration):
        """Combine a camera's calibration with this look, ready for write_dcp()."""
        camera = {tag: value for tag, value in calibration.items()
                  if tag.startswith(("ColorMatrix", "ForwardMatrix", "HueSatMap", "CalibrationIlluminant",
                                     "ProfileCalibrationSignature"))}
        x = np.linspace(0, 1, 256)
        y = np.interp(x, np.linspace(0, 1, len(self.curve)), self.curve)
        return {
            **camera,
            "UniqueCameraModel": calibration["UniqueCameraModel"],
            "ProfileName": self.name,
            "Copyright": "Look: OpenHNCS project, MIT. Calibration: Adobe, from this computer.",
            "EmbedPolicy": 0,
            "LookTableDims": self.table.shape[:3],
            "LookTableData": self.table.transpose(2, 0, 1, 3),  # stored by value, hue, saturation
            "LookTableEncoding": 1,  # the value axis is sRGB-encoded
            "ToneCurve": np.stack([srgb_decode(x), srgb_decode(y)], 1),
            "BaselineExposureOffset": self.exposure,
            "DefaultBlackRender": 1,  # no automatic black point: the curve already has one
        }


LOOKS = {look.key: look for look in (
    Look("x2d", "OpenHNCS X2D II", exposure=0.47),
    Look("x1d", "OpenHNCS X1D", exposure=0.30),
)}
