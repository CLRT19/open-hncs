import unittest

import numpy as np

from openhncs.lens import remove_fringes

STEPS = 16
# Red 0.2% smaller than green and blue 0.15% larger, in Sony's units.
TABLE = np.array([2 * STEPS] + [-4194] * STEPS + [3146] * STEPS, dtype=np.int16)


def rings(size, height=600, width=900):
    """Smooth rings around the centre, drawn at a given size."""
    y, x = np.mgrid[:height, :width]
    distance = np.hypot(y - (height - 1) / 2, x - (width - 1) / 2) / size
    return (0.5 + 0.4 * np.sin(distance / 4)).astype(np.float32)


class LensTest(unittest.TestCase):
    def test_lines_up_red_and_blue_with_green(self):
        fringed = np.stack([rings(1 - 4194 / 2 ** 21), rings(1), rings(1 + 3146 / 2 ** 21)], -1)
        clean = remove_fringes(fringed, TABLE)
        inside = clean[8:-8, 8:-8]  # the outermost pixels have no neighbours to borrow from
        self.assertGreater(np.abs(fringed - rings(1)[..., None]).max(), 0.05)
        self.assertLess(np.abs(inside - rings(1)[8:-8, 8:-8, None]).max(), 0.002)
        np.testing.assert_array_equal(clean[..., 1], fringed[..., 1])
        self.assertEqual(clean.dtype, np.float32)

    def test_leaves_the_photo_alone_without_a_usable_table(self):
        photo = np.random.default_rng(0).random((40, 60, 3), dtype=np.float32)
        for table in (None, np.zeros(33, np.int16), TABLE[:20], np.array([1, 5], np.int16)):
            self.assertIs(remove_fringes(photo, table), photo)


if __name__ == "__main__":
    unittest.main()
