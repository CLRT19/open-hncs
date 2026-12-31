import os
import tempfile
import unittest

import numpy as np
import tifffile
from PIL import Image

from openhncs import LOOKS, raw
from openhncs.camera import OpenHNCSError
from tests import fakes

WHITE_BALANCE = [2.4, 1.0, 1.6]


class RawTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = folder.name
        self.photo = os.path.join(self.folder, "photo.dng")

    def decode_balanced(self, scene):
        """Photograph a scene, given in balanced colours, and decode it again."""
        fakes.raw_photo(self.photo, (scene / WHITE_BALANCE).astype(np.float32), WHITE_BALANCE)
        native, white_balance = raw.decode(self.photo)
        np.testing.assert_allclose(white_balance / white_balance[1], WHITE_BALANCE, rtol=1e-3)
        return (native * white_balance / white_balance[1])[8:-8, 8:-8]  # the border is guesswork

    def test_colors_survive(self):
        color = np.array([0.6, 0.3, 0.15])
        np.testing.assert_allclose(self.decode_balanced(np.tile(color, (64, 64, 1))).mean((0, 1)), color, rtol=0.01)

    def test_fine_grey_detail_stays_grey(self):
        y, x = np.mgrid[:128, :128]
        twigs = np.where((x + y // 3) % 7 < 2, 0.05, 0.8)
        found = self.decode_balanced(np.repeat(twigs[..., None], 3, 2))
        self.assertLess(np.abs(found - found[..., 1:2]).mean(), 0.03)

    def test_a_missing_white_balance_is_reported(self):
        fakes.raw_photo(self.photo, np.full((64, 64, 3), 0.2, np.float32), None)
        with self.assertRaisesRegex(OpenHNCSError, "white balance"):
            raw.decode(self.photo)

    def test_the_looks_have_not_changed_by_accident(self):
        """After a new fit, check the photos, then record the new values here."""
        spots = np.array([[[0.20, 0.20, 0.20], [0.30, 0.10, 0.05], [0.05, 0.20, 0.08], [0.06, 0.12, 0.35]]])
        for key, expected in EXPECTED.items():
            look = LOOKS[key]
            image = raw.develop((spots / WHITE_BALANCE).astype(np.float32), np.array(WHITE_BALANCE),
                                fakes.calibration(), look, look.exposure)
            with self.subTest(look.name):
                np.testing.assert_allclose(image[0] * 255, expected, atol=1)
                for name in ("photo.tif", "photo.jpg"):
                    path = os.path.join(self.folder, name)
                    raw.save(image, path)
                    with Image.open(path) if name.endswith("jpg") else tifffile.TiffFile(path) as file:
                        profile = file.info["icc_profile"] if name.endswith("jpg") else file.pages[0].tags[34675].value
                    self.assertEqual(profile, raw._SRGB_ICC)
                np.testing.assert_allclose(tifffile.imread(os.path.join(self.folder, "photo.tif")) / 65535, image, atol=1e-4)


# sRGB values of a grey, a red, a green and a blue
EXPECTED = {
    "x2d": [[177, 177, 177], [223, 137, 118], [0, 174, 81], [102, 124, 215]],
    "x1d": [[171, 171, 171], [212, 127, 109], [10, 173, 72], [78, 111, 209]],
}


if __name__ == "__main__":
    unittest.main()
