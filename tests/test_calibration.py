import json
import os
import plistlib
import re
import tempfile
import unittest

import numpy as np
import torch

from calibration import evaluate, fit, prepare
from hncs import LOOKS
from hncs.color import apply_look

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def phocus_file(points=(), **sliders):
    """A stand-in for a .fff raw: Phocus stores its edit history as XML inside the file."""
    older = {"ImageCorrection": {"Vibrancy": 50}}
    current = {"ImageCorrection": {"Gradations": [{"Points": list(points)}], **sliders}}
    file = tempfile.NamedTemporaryFile(suffix=".fff")
    file.write(b"raw data" + plistlib.dumps({"CurrentIx": 1, "ImageSettings": [older, current]}) + b"raw data")
    file.flush()
    return file


class PrepareTest(unittest.TestCase):
    def test_creative_edits_are_detected(self):
        ends = [{"X": 0, "Y": 0}, {"X": 255, "Y": 255}]
        curve = [ends[0], {"X": 71, "Y": 31}, {"X": 184, "Y": 223}, ends[1]]
        for edited, arguments in ((True, {"points": curve}), (True, {"Vibrancy": 27}), (True, {"Contrast": 11}),
                                  (False, {"points": ends}), (False, {"EV": 1.7, "Vibrancy": 0})):
            with self.subTest(arguments), phocus_file(**arguments) as file:
                self.assertEqual(prepare.phocus_edited(file.name), edited)


class FitTest(unittest.TestCase):
    def test_both_renderers_agree(self):
        x = np.random.default_rng(1).random((3000, 3)).astype(np.float32) * 0.9
        for look in LOOKS.values():
            with self.subTest(look.name):
                ours = apply_look(x, look.table, look.curve, 0.3)
                twin = fit.render(torch.tensor(look.table), torch.tensor(look.curve), torch.tensor(x),
                                  torch.full((len(x),), 0.3))
                np.testing.assert_allclose(ours, twin.numpy(), atol=2e-3)


class ScoresTest(unittest.TestCase):
    """Every number we publish must follow from the recorded scores."""

    def setUp(self):
        with open(evaluate.SCORES, encoding="utf-8") as file:
            self.scores = json.load(file)
        with open(evaluate.BASELINES, encoding="utf-8") as file:
            self.baselines = json.load(file)["scores"]
        self.assertEqual(self.scores.keys(), self.baselines.keys())

    def test_closer_than_every_alternative(self):
        ours = list(self.scores.values())
        for name in next(iter(self.baselines.values())):
            with self.subTest(name):
                other = [self.baselines[group][name] for group in self.scores]
                self.assertGreater(evaluate.compare(ours, other)["low"], 0)

    def test_documentation_quotes_the_recorded_scores(self):
        means = [np.mean(list(self.scores.values()))]
        for name in next(iter(self.baselines.values())):
            means.append(np.mean([row[name] for row in self.baselines.values()]))
        with open(os.path.join(ROOT, "docs", "accuracy.md"), encoding="utf-8") as file:
            table = re.findall(r"^\|[^|]+\| \**(\d+\.\d+)\** \|", file.read(), re.M)
        self.assertEqual(sorted(table), sorted(f"{mean:.2f}" for mean in means))

    def test_comparison_can_be_inconclusive(self):
        result = evaluate.compare([1, 2, 3, 4], [2, 1, 4, 3])
        self.assertTrue(result["low"] <= 0 <= result["high"])


if __name__ == "__main__":
    unittest.main()
