import unittest
from unittest import mock

import numpy as np

from hncs import noise
from hncs.noise import reduce_noise

WHITE_BALANCE = np.array([2.2, 1.0, 1.6])


def color_speckle(image):
    """How much the balance between the channels varies from pixel to pixel."""
    balanced = image * WHITE_BALANCE
    return np.std(balanced[..., 0] - balanced[..., 1]) + np.std(balanced[..., 2] - balanced[..., 1])


def grain(image):
    return np.std((image * WHITE_BALANCE).mean(-1))


class NoiseTest(unittest.TestCase):
    def setUp(self):
        self.flat = np.tile((np.array([0.10, 0.14, 0.05]) / WHITE_BALANCE).astype(np.float32), (256, 256, 1))
        grain = np.random.default_rng(0).normal(size=self.flat.shape)
        self.noisy = np.maximum(self.flat + 0.05 * np.sqrt(self.flat) * grain, 0).astype(np.float32)

    def test_removes_speckle_without_changing_the_color(self):
        clean = reduce_noise(self.noisy, WHITE_BALANCE)
        self.assertLess(color_speckle(clean), 0.4 * color_speckle(self.noisy))
        np.testing.assert_allclose(clean.mean((0, 1)), self.noisy.mean((0, 1)), rtol=0.01)
        self.assertEqual(clean.dtype, np.float32)

    def test_removes_blotches_that_are_still_there_in_a_smaller_picture(self):
        smaller = [image.reshape(32, 8, 32, 8, 3).mean((1, 3))
                   for image in (self.noisy, reduce_noise(self.noisy, WHITE_BALANCE))]
        self.assertLess(color_speckle(smaller[1]), 0.4 * color_speckle(smaller[0]))

    def test_keeps_some_grain(self):
        ratio = grain(reduce_noise(self.noisy, WHITE_BALANCE)) / grain(self.noisy)
        self.assertGreater(ratio, 0.2)
        self.assertLess(ratio, 0.7)

    def test_keeps_a_thin_colorful_line(self):
        for name, rows, columns in (("straight", slice(None), 100), ("diagonal", range(256), range(256))):
            with self.subTest(name):
                photo = self.noisy.copy()
                photo[rows, columns] = np.array([0.40, 0.05, 0.04]) / WHITE_BALANCE
                clean = reduce_noise(photo, WHITE_BALANCE)
                np.testing.assert_allclose(clean[rows, columns].mean(0), photo[rows, columns].mean(0), rtol=0.1)

    def test_leaves_no_seams_between_the_strips(self):
        with mock.patch.object(noise, "_ROWS", 1000):
            whole = reduce_noise(self.noisy, WHITE_BALANCE)
        np.testing.assert_allclose(reduce_noise(self.noisy, WHITE_BALANCE), whole, rtol=1e-3)

    def test_still_works_when_much_of_the_photo_is_blown_out(self):
        self.noisy[:128] = 1 / WHITE_BALANCE
        clean = reduce_noise(self.noisy, WHITE_BALANCE)[160:]
        self.assertLess(color_speckle(clean), 0.5 * color_speckle(self.noisy[160:]))

    def test_leaves_a_clean_photo_alone(self):
        photo = self.flat.copy()
        photo[:, 64:] = np.array([0.30, 0.06, 0.04]) / WHITE_BALANCE  # a hard edge between two colours
        np.testing.assert_allclose(reduce_noise(photo, WHITE_BALANCE), photo, rtol=0.01)


if __name__ == "__main__":
    unittest.main()
