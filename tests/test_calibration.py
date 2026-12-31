import json
import os
import plistlib
import re
import tempfile
import unittest
from unittest import mock

import numpy as np
import torch

from calibration import chart, evaluate, fit, others, prepare, second_test
from hncs import LOOKS
from hncs.color import apply_look
from hncs.dcp import read_dcp, write_dcp
from tests import fakes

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


    def test_files_of_one_shoot_stay_together(self):
        names = [row["file"] for row in prepare.samples() if row["group"] == "x2d-2025-09-01"]
        self.assertGreater(len(names), 1)
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(prepare, "DATA", folder):
            os.makedirs(os.path.join(folder, "x2d"))
            for i, name in enumerate(names):
                with open(os.path.join(folder, "x2d", name if i else name.lower()), "wb") as file:
                    file.write(b"raw data")
            self.assertEqual([group for *_, group in prepare.find_raws()], ["x2d-2025-09-01"] * len(names))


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


class OthersTest(unittest.TestCase):
    def test_a_profile_scores_like_the_look_it_was_made_from(self):
        x = torch.tensor(np.random.default_rng(4).random((2000, 3)).astype(np.float32) * 0.9)
        for look in LOOKS.values():
            with self.subTest(look.name), tempfile.NamedTemporaryFile(suffix=".dcp") as file:
                write_dcp(file.name, look.profile(fakes.calibration()))
                found = others.look(read_dcp(file.name))(x)
                expected = fit.render(torch.tensor(look.table), torch.tensor(look.curve), x)
                np.testing.assert_allclose(fit.encode(found), fit.encode(expected), atol=6e-3)


class HeldOutTest(unittest.TestCase):
    def test_a_shoot_is_never_scored_with_a_look_that_saw_it(self):
        empty = torch.zeros(1, 3), torch.zeros(1, 3), torch.zeros(1)
        scenes = [fit.Scene(f"{group}{i}", "x2d", "x2d", group, adaptive, *empty)
                  for group in "abc" for i, adaptive in enumerate((False, True))]
        with (mock.patch.object(evaluate, "_scenes", scenes), mock.patch.object(evaluate, "score", return_value=dict.fromkeys(evaluate.KINDS, 0)),
              mock.patch.object(evaluate, "fit", return_value={"x2d": (np.zeros(1), np.zeros(1))}) as fitted):
            evaluate.score_held_out(("b", False))
        self.assertEqual({scene.group for scene in fitted.call_args.args[0]}, {"a", "c"})


def read(*path):
    with open(os.path.join(ROOT, *path), encoding="utf-8") as file:
        return file.read()


def mean(rows, kind="matched"):
    return np.mean([row[kind] for row in rows])


class ScoresTest(unittest.TestCase):
    """Every number we publish must follow from the recorded scores."""

    def setUp(self):
        recorded = json.loads(read("calibration", "scores.json"))
        self.scores, self.adaptive = recorded["fixed tone"], recorded["adaptive tone"]
        self.others = json.loads(read("calibration", "baselines.json"))
        self.x1d = [row for row in self.scores.values() if row["body"] == "x1d"]
        self.newer = {shoot: row for shoot, row in self.scores.items() if row["body"] != "x1d"}
        self.accuracy, self.readme = (" ".join(read(*path).split()) for path in (("docs", "accuracy.md"), ("README.md",)))

    def test_closer_than_every_alternative(self):
        for name, scores in self.others.items():
            self.assertLessEqual(self.newer.keys(), scores.keys())
            for kind in evaluate.KINDS:
                with self.subTest(name, kind=kind):
                    pairs = [(self.scores[shoot][kind], row[kind]) for shoot, row in scores.items()]
                    self.assertGreater(evaluate.compare(*zip(*pairs))["low"], 0)

    def test_documentation_quotes_the_comparison(self):
        ours = [self.newer[shoot] for shoot in self.newer]
        self.assertIn(f"| **{mean(ours):.2f}** | {mean(ours, 'exposure'):.2f} | | |", self.accuracy)
        for name, scores in self.others.items():
            theirs = [scores[shoot] for shoot in self.newer]
            result = evaluate.compare([row["matched"] for row in ours], [row["matched"] for row in theirs])
            self.assertIn(f"| {mean(theirs):.2f} | {mean(theirs, 'exposure'):.2f} | {result['difference']:.2f} "
                          f"({result['low']:.2f} to {result['high']:.2f}) | {result['wins']} of {len(ours)} |", self.accuracy)
        x2d_ii = [shoot for shoot, row in self.newer.items() if row["body"] == "x2d"]
        self.assertIn(f"it averages {mean([self.others['ThomasHMD'][shoot] for shoot in x2d_ii]):.2f}, "
                      f"and HNCS {mean([self.newer[shoot] for shoot in x2d_ii]):.2f}.", self.accuracy)

    def test_documentation_quotes_each_look_and_camera(self):
        self.assertIn(f"The X2D II look averages {mean(self.newer.values()):.2f} over {len(self.newer)} shoots. "
                      f"The X1D look averages {mean(self.x1d):.2f} over {len(self.x1d)} shoots.** "
                      f"Over all {len(self.scores)} shoots that is {mean(self.scores.values()):.2f}.", self.accuracy)
        for body in {row["body"] for row in self.scores.values()}:
            rows = [row for row in self.scores.values() if row["body"] == body]
            self.assertIn(f"| {len(rows)} | {mean(rows):.2f} | ±", self.accuracy)
        self.assertIn(f"the average difference is {mean(self.adaptive.values()):.2f}.", self.accuracy)

    def test_readme_quotes_the_recorded_scores(self):
        x2d_ii = [row for row in self.newer.values() if row["body"] == "x2d"]
        best = min(mean([scores[shoot] for shoot in self.newer], "exposure") for scores in self.others.values())
        for quote in (f"from {len(self.scores)} different Hasselblad shoots",
                      f"on the {len(self.newer)} shoots with today's 100-megapixel Hasselblads",
                      f"**HNCS X1D** is at {mean(self.x1d):.1f}, on {len(self.x1d)} shoots",
                      f"The X2D II camera itself is at {mean(x2d_ii):.1f}",
                      f"there the difference is {mean(self.adaptive.values()):.1f}.",
                      f"HNCS is at {mean(self.newer.values(), 'exposure'):.1f} and the next best at {best:.1f}."):
            self.assertIn(quote, self.readme)

    def test_documentation_quotes_the_second_test(self):
        with open(second_test.RESULTS, encoding="utf-8") as file:
            rows = json.load(file).values()
        both = [row for row in rows if "camera JPEG" in row]
        ours, jpeg = ([row[method] for row in both] for method in ("HNCS", "camera JPEG"))
        for quote in (f"| {len(rows)} | {mean([row['HNCS'] for row in rows]):.2f} |",
                      f"| {len(both)} | {mean(ours):.2f} |", f"| {len(both)} | {mean(jpeg):.2f} |",
                      f"is at {mean(jpeg, 'exposure'):.2f} on these {len(both)} photos and HNCS at {mean(ours, 'exposure'):.2f}."):
            self.assertIn(quote, self.accuracy)
        self.assertIn(f"are {mean(jpeg):.1f} apart. On the same photos, HNCS is {mean(ours):.1f} from Phocus.", self.readme)

    def test_chart_shows_the_recorded_scores(self):
        for theme in chart.THEMES:
            with open(os.path.join(chart.IMAGES, f"accuracy-{theme}.svg"), encoding="utf-8") as file:
                self.assertEqual(file.read(), chart.draw(theme), "run python -m calibration.chart")

    def test_documentation_quotes_the_fresh_test(self):
        fresh = json.loads(read("calibration", "fresh_test.json"))
        rows = fresh["HNCS"].values()
        x1d, x2d = ([row for row in rows if (row["body"] == "x1d") == old] for old in (True, False))
        self.assertIn(f"{fresh['raws']} more raw files from {len(rows)} new shoots", self.accuracy)
        self.assertIn(f"It scored {mean(rows):.2f}: the X2D II look {mean(x2d):.2f} and the X1D look {mean(x1d):.2f}.", self.accuracy)

    def test_comparison_can_be_inconclusive(self):
        result = evaluate.compare([1, 2, 3, 4], [2, 1, 4, 3])
        self.assertTrue(result["low"] <= 0 <= result["high"])


if __name__ == "__main__":
    unittest.main()
