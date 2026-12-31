import json
import os
import plistlib
import re
import tempfile
import unittest

import numpy as np
import torch

from calibration import chart, evaluate, fit, prepare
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
                ours = apply_look(x, look.table, look.curve)
                twin = fit.render(torch.tensor(look.table), torch.tensor(look.curve), torch.tensor(x))
                np.testing.assert_allclose(ours, twin.numpy(), atol=2e-3)

    def test_scoring_ignores_exposure_white_balance_and_shading(self):
        """A sample that differs only in these is a perfect match."""
        rng = np.random.default_rng(3)
        source = torch.tensor(rng.random((1500, 3)).astype(np.float32) * 0.5)
        edge = torch.tensor(rng.random(1500).astype(np.float32))
        look = LOOKS["x2d"]
        table, curve = torch.tensor(look.table), torch.tensor(look.curve)
        conditions = torch.tensor([0.30, -0.06, 0.08, -0.20, -0.10])
        target = fit.render(table, curve, fit.apply_conditions(source, edge, conditions))
        scene = fit.Scene("test", "x2d", "x2d", "test", False, source, target, edge)
        result = evaluate.score(lambda prophoto: fit.render(table, curve, prophoto), scene)
        self.assertLess(result["matched"], 0.15)
        self.assertGreater(result["exposure"], 1)


class LutTest(unittest.TestCase):
    def test_a_neutral_lut_changes_nothing(self):
        steps = np.linspace(0, 1, 5)
        with tempfile.NamedTemporaryFile("w", suffix=".cube") as file:
            file.write("LUT_3D_SIZE 5\n")
            file.writelines(f"{r} {g} {b}\n" for b in steps for g in steps for r in steps)
            file.flush()
            cube = evaluate.read_cube(file.name)
        rgb = torch.rand(500, 3, generator=torch.Generator().manual_seed(0))
        np.testing.assert_allclose(evaluate._look_up(cube, rgb).numpy(), rgb.numpy(), atol=1e-6)


class ScoresTest(unittest.TestCase):
    """Every number we publish must follow from the recorded scores."""

    def setUp(self):
        with open(evaluate.SCORES, encoding="utf-8") as file:
            self.scores = json.load(file)
        with open(evaluate.BASELINES, encoding="utf-8") as file:
            self.baselines = json.load(file)

    def test_closer_than_every_alternative(self):
        for part, ours in self.scores.items():
            for name, scores in self.baselines[part].items():
                for kind in evaluate.KINDS:
                    with self.subTest(name, part=part, kind=kind):
                        self.assertEqual(scores.keys(), ours.keys())
                        pairs = [(ours[shoot][kind], scores[shoot][kind]) for shoot in ours]
                        self.assertGreater(evaluate.compare(*zip(*pairs))["low"], 0)

    def test_documentation_quotes_the_recorded_scores(self):
        expected = [[f"{np.mean([row[kind] for row in scores.values()]):.2f}" for kind in evaluate.KINDS]
                    for scores in (self.scores["fixed tone"], *self.baselines["fixed tone"].values())]
        with open(os.path.join(ROOT, "docs", "accuracy.md"), encoding="utf-8") as file:
            text = file.read()
        table = re.findall(r"^\|[^|]+\| \**(\d+\.\d+)\** \| (\d+\.\d+) \|", text, re.M)
        self.assertEqual(sorted(map(list, table)), sorted(expected))

        rows = list(self.scores["fixed tone"].values())
        expected = [[row["matched"] for row in rows if row["body"] == body] for body in {row["body"] for row in rows}]
        table = re.findall(r"^\|[^|]+\| (\d+) \| (\d+\.\d+) \|", text, re.M)
        self.assertEqual(sorted(table), sorted((str(len(values)), f"{np.mean(values):.2f}") for values in expected))

    def test_chart_shows_the_recorded_scores(self):
        for theme in chart.THEMES:
            with open(os.path.join(chart.IMAGES, f"accuracy-{theme}.svg"), encoding="utf-8") as file:
                self.assertEqual(file.read(), chart.draw(theme), "run python -m calibration.chart")

    def test_readme_quotes_the_stricter_numbers(self):
        def mean(scores, kind):
            return np.mean([row[kind] for row in scores.values()])

        with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as file:
            text = " ".join(file.read().split())
        best = min(mean(scores, "exposure") for scores in self.baselines["fixed tone"].values())
        self.assertIn(f"HNCS is at {mean(self.scores['fixed tone'], 'exposure'):.1f} and the best LUT at {best:.1f}.", text)
        self.assertIn(f"there the difference is {mean(self.scores['adaptive tone'], 'matched'):.1f}.", text)

    def test_documentation_quotes_each_look(self):
        with open(evaluate.SCORES, encoding="utf-8") as file:
            shoots = json.load(file)["fixed tone"].values()
        x1d = [shoot["matched"] for shoot in shoots if shoot["body"] == "x1d"]
        x2d = [shoot["matched"] for shoot in shoots if shoot["body"] != "x1d"]
        with open(os.path.join(ROOT, "docs", "accuracy.md"), encoding="utf-8") as file:
            text = " ".join(file.read().split())
        self.assertIn(f"The X2D II look averages {np.mean(x2d):.2f} over {len(x2d)} shoots. "
                      f"The X1D look averages {np.mean(x1d):.2f} over {len(x1d)} shoots.", text)

    def test_documentation_quotes_the_fresh_test(self):
        with open(os.path.join(os.path.dirname(evaluate.SCORES), "fresh_test.json"), encoding="utf-8") as file:
            fresh = json.load(file)
        ours, *luts = ([row["matched"] for row in fresh[name].values()] for name in ("HNCS", "X1D II LUT", "Portrait LUT"))
        wins = sum(own < min(others) for own, *others in zip(ours, *luts))
        with open(os.path.join(ROOT, "docs", "accuracy.md"), encoding="utf-8") as file:
            text = " ".join(file.read().split())
        for quote in (f"{fresh['raws']} more raw files from {len(ours)} new shoots", f"It scored {np.mean(ours):.2f}",
                      f"{np.mean(luts[0]):.2f} for the X1D II LUT", f"{np.mean(luts[1]):.2f} for the Portrait LUT",
                      f"{wins} of {len(ours)} shoots"):
            self.assertIn(quote, text)

    def test_comparison_can_be_inconclusive(self):
        result = evaluate.compare([1, 2, 3, 4], [2, 1, 4, 3])
        self.assertTrue(result["low"] <= 0 <= result["high"])


if __name__ == "__main__":
    unittest.main()
