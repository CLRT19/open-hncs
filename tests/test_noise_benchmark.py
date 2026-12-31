import unittest
from pathlib import Path
from unittest import mock

import numpy as np

from calibration import noise


class NoiseBenchmarkTest(unittest.TestCase):
    def test_shot_noise_and_read_noise(self):
        rng = np.random.default_rng(7)
        for iso in (1600, 6400, 12800):
            scale = (50_000 * 100 / iso) / (60000 - 2000)
            for signal in (0, 14500):
                clean = np.full((256, 256), 2000 + signal, np.uint16)
                noisy = noise.add_noise(clean, 2000, 60000, iso, rng)
                expected = np.sqrt(signal * scale + 2**2) / scale
                self.assertAlmostEqual(noisy.std() / expected, 1, delta=0.02)

    def test_a_perfect_picture_scores_zero(self):
        clean = np.random.default_rng(4).random((1, 50, 50, 3), dtype=np.float32)
        for size in (1, 5):
            self.assertEqual(noise.score(clean, [clean], size), [[0, 0, 0]])

    def test_matched_blur_loses_colour_detail(self):
        # One grey patch and one with narrow red stripes.
        clean = np.full((2, 258, 258, 3), 0.3, np.float32)
        clean[1, :, np.arange(258) % 18 < 9] = 0.65, 0.22, 0.2
        noisy = clean + 0.02 * np.random.default_rng(5).standard_normal(clean.shape, dtype=np.float32)
        # A filter that keeps all the detail and a fifth of the noise, so this only tests the blur it is compared with.
        ideal = (clean + (noisy - clean) / 5).reshape(-1, 258, 3)
        with mock.patch.object(noise.raw, "reduce_noise", return_value=ideal):
            pictures = noise.versions(noisy, np.ones(3), lambda rgb: rgb)
        for size in (1, 5):
            off, old, hncs, blur = noise.score(clean[:, 54:-54, 54:-54], pictures, size)
            self.assertLess(blur[0], off[0])
            self.assertGreater(blur[1], hncs[1])

    def test_train_only_reads_training_photos_and_writes_nothing(self):
        row = dict(body="x1d", group="one", split="train", file="first")
        rows = [dict(row, split="test", file="test"), row, dict(row, file="second")]
        with (mock.patch("sys.argv", ["noise", "--train"]), mock.patch("builtins.print") as show,
              mock.patch.object(noise, "samples", return_value=rows), mock.patch.object(Path, "is_file", return_value=True),
              mock.patch.object(noise.raw, "shot_details") as exif, mock.patch.object(noise, "RESULTS") as results,
              mock.patch.object(noise, "measure", return_value=np.zeros((4, 4, 6))) as measure):
            exif.return_value.get_ifd.return_value = {34855: 100}
            noise.main()
            self.assertEqual([call.args[0].name for call in exif.call_args_list], ["first", "second"])
            measure.assert_called_once_with(Path(noise.DATA, "x1d", "first"), 100)
            show.assert_called()
            results.write_text.assert_not_called()
