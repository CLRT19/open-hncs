import unittest
from unittest import mock

import numpy as np

from openhncs import noise
from openhncs.noise import reduce_noise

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

    def test_leaves_no_seams_between_tiles_on_an_odd_sized_photo(self):
        photo = np.tile(self.noisy, (2, 2, 1))[:481, :503]
        with mock.patch.object(noise, "_ROWS", 1000):
            whole = reduce_noise(photo, WHITE_BALANCE)
        with mock.patch.object(noise, "_ROWS", 237):
            tiled = reduce_noise(photo, WHITE_BALANCE)
        np.testing.assert_allclose(tiled, whole, atol=1e-7, rtol=0)

    def test_leaves_low_iso_grain_and_fine_detail_alone(self):
        photo = self.flat.copy()
        photo[:, 101:103] *= 0.4
        rng = np.random.default_rng(2)
        photo += 0.003 * np.sqrt(photo) * rng.standard_normal(photo.shape)
        np.testing.assert_array_equal(reduce_noise(photo, WHITE_BALANCE), photo)

    def test_keeps_the_contrast_of_fine_stripes(self):
        position = np.arange(256)
        for name, along in (("straight", position[None]), ("diagonal", position[None] + position[:, None])):
            with self.subTest(name):
                stripes = np.broadcast_to(0.20 + 0.04 * np.cos(2 * np.pi * along / 8), (256, 256))
                photo = np.repeat(stripes[..., None], 3, axis=2).astype(np.float32)
                clean = reduce_noise(photo, np.ones(3))
                self.assertGreater(clean[32:-32, 32:-32].std(), 0.95 * photo[32:-32, 32:-32].std())

    def test_keeps_faint_texture_that_is_weaker_than_the_noise(self):
        wave = np.cos(2 * np.pi * np.arange(256) / 7) * np.ones((256, 1))
        photo = np.repeat((0.20 + 0.018 * wave)[..., None], 3, axis=2)
        photo += 0.05 * np.sqrt(photo) * np.random.default_rng(5).standard_normal(photo.shape)
        clean = reduce_noise(photo.astype(np.float32), np.ones(3)).mean(-1)
        kept = (clean * wave).sum() / (0.018 * (wave ** 2).sum())
        self.assertGreater(kept, 0.7)

    def test_leaves_no_stripes_in_a_smooth_area(self):
        """In plain grain no direction stands out. Filters that work on small blocks can leave a woven pattern."""
        light = reduce_noise(self.noisy, WHITE_BALANCE).mean(-1)
        tiles = light.reshape(8, 32, 8, 32).swapaxes(1, 2).reshape(-1, 32, 32)
        tiles = (tiles - tiles.mean((1, 2), keepdims=True)) * np.outer(np.hanning(32), np.hanning(32))
        power = np.abs(np.fft.rfft2(tiles)) ** 2
        power /= power.mean(0)
        self.assertLess(power.max((1, 2)).mean(), 7.5)

    def test_paints_no_colored_line_next_to_an_edge(self):
        photo = np.full((768, 512, 3), 0.01, np.float32)
        photo[:, 256:] = 0.36, 0.24, 0.12
        photo += 0.05 * np.sqrt(photo) * np.random.default_rng(4).standard_normal(photo.shape)
        clean = reduce_noise(np.maximum(photo, 0).astype(np.float32), np.ones(3))
        red_against_blue = (clean[..., 0] - clean[..., 2]).mean(0)
        self.assertLess(np.abs(red_against_blue[200:237]).max(), 0.001)

    def test_works_with_any_white_balance(self):
        """Blown-out areas must not hide the noise next to them, whichever channel has the smallest gain."""
        white_balance = np.array([0.5, 1.0, 1.5])
        photo = self.noisy.copy()
        photo[:160] = white_balance.min() / white_balance
        clean = reduce_noise(photo, white_balance)[192:]
        self.assertLess(clean.std((0, 1)).max(), 0.6 * photo[192:].std((0, 1)).max())

    def test_preserves_the_linear_average_even_in_deep_shadows(self):
        rng = np.random.default_rng(3)
        for light in (0.001, 0.008, 0.04):
            with self.subTest(light=light):
                signal = light * np.array([0.42, 1.0, 0.78], np.float32)
                grain = rng.standard_normal(self.flat.shape, dtype=np.float32)
                photo = np.maximum(signal + grain * np.sqrt(0.002 * signal + 0.000004), 0)
                clean = reduce_noise(photo, WHITE_BALANCE)
                self.assertLess(clean.std((0, 1)).max(), photo.std((0, 1)).max() * 0.6)
                np.testing.assert_allclose(clean.mean((0, 1), dtype=float),
                                           photo.mean((0, 1), dtype=float), rtol=0.005)

    def test_black_next_to_a_bright_edge_stays_black(self):
        photo = self.noisy.copy()
        photo[:, 128:] = 0
        clean = reduce_noise(photo, WHITE_BALANCE)
        self.assertTrue(np.isfinite(clean).all())
        self.assertGreaterEqual(clean.min(), 0)
        self.assertLess(clean[:, 136:].max(), 0.0001)

    def test_repeatable_and_does_not_modify_the_input(self):
        photo = self.noisy.copy()
        result = reduce_noise(photo, WHITE_BALANCE)
        np.testing.assert_array_equal(photo, self.noisy)
        with mock.patch.object(noise, "_THREADS", 1):
            np.testing.assert_array_equal(reduce_noise(photo, WHITE_BALANCE), result)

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
