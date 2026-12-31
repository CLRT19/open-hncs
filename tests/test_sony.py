import unittest
from unittest import mock

import colour
import numpy as np

from calibration import sony
from openhncs.color import PROPHOTO_TO_XYZ, SRGB_TO_XYZ
from tests import fakes


class SonyTest(unittest.TestCase):
    def setUp(self):
        """Two cameras that see like the eye, through the matrix of the made-up profile."""
        self.profile = {name: np.asarray(value, dtype=float) for name, value in fakes.calibration().items()
                        if name != "UniqueCameraModel"}
        matrix = self.profile["ColorMatrix1"].reshape(3, 3)
        self.eye = colour.MSDS_CMFS["CIE 1931 2 Degree Standard Observer"].copy().align(sony.SHAPE).values @ matrix.T
        # For this light the forward matrix must be the exact way back.
        self.xy = np.array([0.3457, 0.3585])
        self.light = sony.lamp("Daylight", self.xy)
        white = sony.seen(np.ones((1, len(self.light))), self.light)[0]
        self.profile["ForwardMatrix1"] = self.profile["ForwardMatrix2"] = (
            np.linalg.inv(matrix) @ np.diag(matrix @ white)).ravel()
        self.paints = sony.paints("BabelColor, adjusted")

    def test_the_paints_get_the_colours_the_maker_publishes(self):
        light = colour.SDS_ILLUMINANTS["D50"].copy().align(sony.SHAPE).values
        chart = colour.CCS_COLOURCHECKERS["ColorChecker24 - After November 2014"]
        wanted = np.array([colour.xyY_to_XYZ(xyY) for xyY in chart.data.values()])
        self.assertLess(np.abs(sony.lab(sony.seen(self.paints, light)) - sony.lab(wanted)).max(), 0.01)
        before = sony.paints("BabelColor")
        visible = slice(8, 61)  # from 420 to 680 nm. Beyond that, neither the eye nor the sensor sees much
        self.assertLess(np.abs(np.log(self.paints / before))[:, visible].max(), 0.35)

    def test_a_lamp_gets_the_measured_colour(self):
        for name in sony.LAMPS:
            light = sony.lamp(name, np.array([0.376, 0.392]))
            with self.subTest(name):
                self.assertTrue((light >= 0).all())
                xy = colour.XYZ_to_xy(sony.seen(np.ones((1, len(light))), light)[0])
                np.testing.assert_allclose(xy, [0.376, 0.392], atol=1e-5)

    def test_the_right_lamp_is_recognised(self):
        native = (self.paints * sony.lamp("LED-B3", np.array([0.376, 0.392]))) @ self.eye
        fits = {name: sony.explains(sony.lamp(name, np.array([0.376, 0.392])), self.paints, native, self.profile)
                for name in sony.LAMPS}
        self.assertEqual(min(fits, key=fits.get), "LED-B3")
        self.assertLess(fits["LED-B3"], 1e-6)

    def test_two_equal_cameras_do_not_differ(self):
        native = (self.paints * self.light) @ self.eye
        native /= native.max() / 0.5
        balance = native[18, 1] / native[18]
        picture = np.clip(sony.seen(self.paints, self.light) @ np.linalg.inv(SRGB_TO_XYZ).T, 0, 1)
        with (mock.patch.object(sony, "sensitivities", lambda: self.eye),
              mock.patch.object(sony, "load_calibration", lambda name: self.profile)):
            result = sony.compare(native, balance, picture, self.light, self.paints, "same greys", "every patch")
        self.assertLess(result["before the look"].max(), 0.02)
        self.assertLess(result["after the look"].max(), 0.02)
        np.testing.assert_allclose(result["Sony to Hasselblad's picture"], result["Hasselblad to Hasselblad's picture"], atol=0.02)

    def test_the_calibration_brings_back_the_true_colours(self):
        """The made-up camera and its profile fit together, so the test above really tests something."""
        native = (self.paints * self.light) @ self.eye
        white = self.light @ self.eye
        calibrated = sony.calibrate(native / native.max() / 2, white[1] / white, self.profile) @ PROPHOTO_TO_XYZ.T
        true = sony.seen(self.paints, self.light)
        self.assertLess(sony.difference(calibrated * true[18, 1] / calibrated[18, 1], true).max(), 0.05)


if __name__ == "__main__":
    unittest.main()
