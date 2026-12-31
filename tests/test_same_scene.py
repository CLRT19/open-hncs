import unittest

import cv2
import numpy as np
import torch

from calibration import same_scene
from calibration.evaluate import score
from calibration.fit import render
from openhncs import LOOKS


class SameSceneTest(unittest.TestCase):
    def setUp(self):
        """A flat wall of coloured tiles, seen by a second camera from another place."""
        random = np.random.default_rng(4)
        tiles = random.uniform(0.03, 0.5, (18, 24, 3)).astype(np.float32)
        self.wall = cv2.GaussianBlur(cv2.resize(tiles, (1080, 810), interpolation=cv2.INTER_NEAREST), (0, 0), 1)
        self.place = np.float32([[0.96, 0.03, 20], [-0.02, 0.97, 14], [1e-5, -2e-5, 1]])  # in the reference -> in the photo
        self.photo = cv2.warpPerspective(self.wall, self.place, (1080, 810), borderValue=(0.1, 0.1, 0.1))
        self.look = tuple(torch.tensor(part) for part in (LOOKS["x2d"].table, LOOKS["x2d"].curve))
        flat = render(*self.look, torch.tensor(self.wall.reshape(-1, 3)))
        self.picture = flat.numpy().reshape(self.wall.shape).astype(np.float32)

    def test_the_same_places_are_found(self):
        found = same_scene.align(self.photo @ same_scene._FROM_PROPHOTO / 3, self.picture @ same_scene._FROM_SRGB)
        corners = np.float32([[[100, 100]], [[980, 100]], [[980, 710]], [[100, 710]]])
        moved = [cv2.perspectiveTransform(corners, matrix) for matrix in (found, self.place)]
        self.assertLess(np.abs(moved[0] - moved[1]).max(), 0.5)

    def test_a_perfect_look_scores_zero(self):
        scene, usable = same_scene.spots(self.photo / 2, self.photo / 2, self.picture)
        self.assertGreater(usable.sum(), 2000)
        result = score(lambda prophoto: render(*self.look, prophoto), scene)
        self.assertLess(result["exposure"], 0.3)

    def test_different_scenes_are_refused(self):
        other = np.random.default_rng(5).uniform(0.03, 0.5, (30, 40, 3)).astype(np.float32)
        with self.assertRaises(SystemExit):
            same_scene.align(cv2.resize(other, (1080, 810))[..., 1], self.picture[..., 1])


if __name__ == "__main__":
    unittest.main()
