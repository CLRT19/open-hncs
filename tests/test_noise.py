import unittest

import numpy as np

from hncs.noise import reduce_color_noise

WHITE_BALANCE = np.array([2.2, 1.0, 1.6])


def color_speckle(image):
    """How much the balance between the channels varies from pixel to pixel."""
    balanced = image * WHITE_BALANCE
    return np.std(balanced[..., 0] - balanced[..., 1]) + np.std(balanced[..., 2] - balanced[..., 1])


class NoiseTest(unittest.TestCase):
    def setUp(self):
        self.flat = np.tile((np.array([0.10, 0.14, 0.05]) / WHITE_BALANCE).astype(np.float32), (128, 128, 1))
        grain = np.random.default_rng(0).normal(size=self.flat.shape)
        self.noisy = np.maximum(self.flat + 0.05 * np.sqrt(self.flat) * grain, 0).astype(np.float32)

    def test_removes_speckle_without_changing_the_color(self):
        clean = reduce_color_noise(self.noisy, WHITE_BALANCE)
        self.assertLess(color_speckle(clean), 0.4 * color_speckle(self.noisy))
        np.testing.assert_allclose(clean.mean((0, 1)), self.noisy.mean((0, 1)), rtol=0.01)
        self.assertEqual(clean.dtype, np.float32)

    def test_still_works_when_much_of_the_photo_is_blown_out(self):
        self.noisy[:64] = 1 / WHITE_BALANCE
        clean = reduce_color_noise(self.noisy, WHITE_BALANCE)[80:]
        self.assertLess(color_speckle(clean), 0.5 * color_speckle(self.noisy[80:]))

    def test_leaves_a_clean_photo_alone(self):
        photo = self.flat.copy()
        photo[:, 64:] = np.array([0.30, 0.06, 0.04]) / WHITE_BALANCE  # a hard edge between two colours
        np.testing.assert_allclose(reduce_color_noise(photo, WHITE_BALANCE), photo, rtol=0.01)


if __name__ == "__main__":
    unittest.main()
