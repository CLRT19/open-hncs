import unittest

import numpy as np

from openhncs import LOOKS, color
from tests import fakes


class ColorTest(unittest.TestCase):
    def test_hsv_round_trip(self):
        rgb = np.random.default_rng(0).random((2000, 3))
        np.testing.assert_allclose(color.hsv_to_rgb(*color.rgb_to_hsv(rgb)), rgb, atol=1e-12)

    def test_srgb_round_trip(self):
        x = np.linspace(0, 1, 500)
        np.testing.assert_allclose(color.srgb_decode(color.srgb_encode(x)), x, atol=1e-6)

    def test_table_shifts_hue_in_degrees(self):
        table = np.tile([120.0, 1.0, 1.0], (6, 2, 2, 1))
        np.testing.assert_allclose(color.apply_hsv_table(np.array([[1.0, 0, 0]]), table), [[0, 1.0, 0]], atol=1e-9)

    def test_value_scale_follows_the_dng_standard(self):
        """The value is scaled as the table says, encoded or linear. With a single step it is always linear."""
        grey = np.full((1, 3), 0.5)
        for steps, encoded, expected in ((2, True, color.srgb_decode(color.srgb_encode(0.5) * 0.8)),
                                         (2, False, 0.5 * 0.8), (1, True, 0.5 * 0.8)):
            table = np.tile([0.0, 1.0, 0.8], (6, 2, steps, 1))
            np.testing.assert_allclose(color.apply_hsv_table(grey, table, encoded), np.full((1, 3), expected), atol=1e-9)

    def test_brightening_a_highlight_keeps_its_hue(self):
        table = np.tile([0.0, 1.0, 1.5], (6, 2, 2, 1))
        before = np.array([[0.9, 0.6, 0.3]])
        after = color.apply_hsv_table(before, table)
        self.assertLessEqual(after.max(), 1)
        self.assertAlmostEqual(color.rgb_to_hsv(before)[0][0], color.rgb_to_hsv(after)[0][0], places=9)

    def test_what_the_camera_calls_neutral_becomes_grey(self):
        white_balance = np.array([2.2, 1.0, 1.6])
        grey = color.calibrate((0.2 / white_balance)[None], white_balance, fakes.calibration())
        self.assertLess(np.ptp(grey), 2e-3 * grey.max())


class LooksTest(unittest.TestCase):
    def test_greys_stay_grey_and_never_get_darker_with_more_light(self):
        ramp = np.repeat(np.linspace(0, 1, 256, dtype=np.float32)[:, None], 3, 1)
        for look in LOOKS.values():
            with self.subTest(look.name):
                out = color.apply_look(ramp, look.table, look.curve)
                self.assertLess(np.ptp(out, axis=1).max(), 2e-3)
                self.assertGreaterEqual(np.diff(out[:, 1]).min(), -1e-6)

    def test_colours_never_get_much_darker_with_more_light(self):
        hue, saturation, light = np.meshgrid(np.arange(0, 6, 1 / 12), np.linspace(0.1, 1, 91),
                                             np.linspace(0.5, 1, 51), indexing="ij")
        colors = color.hsv_to_rgb(hue.ravel(), saturation.ravel(), color.srgb_decode(light.ravel())).astype(np.float32)
        for look in LOOKS.values():
            with self.subTest(look.name):
                out = color.apply_look(colors, look.table, look.curve) @ color.SRGB_TO_XYZ[1]
                levels = 255 * color.srgb_encode(out).reshape(light.shape)
                falls = np.maximum.accumulate(levels, axis=-1) - levels
                self.assertLess(falls.max(), 4)

    def test_tables_are_smooth_enough_not_to_cause_banding(self):
        for look in LOOKS.values():
            with self.subTest(look.name):
                hue_shift = look.table[..., 0]
                step = 360 / len(hue_shift)
                # Hues keep their order. The purest colours of a screen may share a hue, give or take a degree.
                self.assertGreater((step + np.roll(hue_shift, -1, axis=0) - hue_shift).min(), -1)
                np.testing.assert_allclose(look.table[:, 0, :, 2], 1, atol=1e-6)  # the DNG standard requires this


if __name__ == "__main__":
    unittest.main()
