import unittest

import numpy as np
import torch

from calibration import details
from calibration.evaluate import compare_people, per_person
from calibration.fit import Scene, lab


class PeopleTest(unittest.TestCase):
    def test_everybody_counts_once(self):
        self.assertEqual(per_person([1, 3, 10], ["a", "a", "b"]).tolist(), [2, 10])

    def test_chance_is_counted_exactly(self):
        """If all five agree, only 2 of the 32 ways to flip them are as extreme."""
        result = compare_people(np.zeros(6), [1, 1, 1, 2, 1, 3], list("aabcde"))
        self.assertEqual((result["people"], result["wins"], result["chance"]), (5, 5, 2 / 32))
        self.assertEqual(compare_people([0, 0], [1, -1], ["a", "b"])["chance"], 1)

    def test_equal_projects_are_level(self):
        result = compare_people([1, 2, 3], [1.1, 1.9, 3], ["a", "b", "c"])
        self.assertLess(result["low"], 0)
        self.assertGreater(result["high"], 0)


class FamiliesTest(unittest.TestCase):
    def test_colours_find_their_family(self):
        # The maker's CIELAB values for the light skin, foliage, blue sky and neutral 5 patches
        colours = np.array([[65.4, 18.1, 17.8], [42.9, -13.1, 22.0], [49.3, -4.4, -22.4], [50.8, -0.2, 0.2]])
        found = {name: chosen.tolist() for name, chosen in details.members(colours).items()}
        for i, name in enumerate(("skin", "foliage", "sky", "grey")):
            self.assertEqual(found[name], [k == i for k in range(4)])

    def test_the_direction_of_a_difference_is_right(self):
        grey = torch.full((50, 3), 0.2)
        warm = torch.tensor([[0.4, 0.2, 0.1]]).repeat(50, 1)
        scene = Scene("", "", "", "", False, warm, warm, torch.zeros(50))
        paler = details.closer_look(lambda x: 0.8 * x + 0.2 * grey, scene, torch.zeros(5), {"all": np.full(50, True)})
        self.assertLess(paler["all"]["richer"], -1)
        self.assertEqual(paler["visible"], 1)
        same = details.closer_look(lambda x: x, scene, torch.zeros(5), {"all": np.full(50, True)})
        self.assertAlmostEqual(same["mean"], 0, places=4)

    def test_a_missing_family_is_left_out(self):
        rows = [{"OpenHNCS": {"mean": 1.0, "sky": {"mean": 2.0}}}, {"OpenHNCS": {"mean": 3.0}}]
        self.assertEqual(details.mean_of(rows), {"OpenHNCS": {"mean": 2.0, "sky": {"mean": 2.0}}})

    def test_hue_angles_are_those_of_lab(self):
        yellow = lab(torch.tensor([[0.5, 0.5, 0.05]])).numpy()
        self.assertAlmostEqual(float(details.polar(yellow)[0, 2]), 105, delta=8)


if __name__ == "__main__":
    unittest.main()
