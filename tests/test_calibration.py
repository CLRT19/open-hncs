import contextlib
import importlib
import io
import json
import os
import plistlib
import re
import tempfile
import unittest
from unittest import mock

import numpy as np
import torch

from calibration import benchmark, chart, evaluate, fit, others, prepare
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


class CommandsTest(unittest.TestCase):
    def test_every_documented_command_starts(self):
        for name in set(re.findall(r"python -m calibration\.(\w+)", read("docs", "accuracy.md") + read("CLAUDE.md"))):
            with self.subTest(name):
                self.assertTrue(callable(importlib.import_module(f"calibration.{name}").main))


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
                with open(os.path.join(folder, "x2d", "copy " + name), "wb") as file:
                    file.write(b"not in samples.csv")
            with contextlib.redirect_stdout(io.StringIO()) as output:
                found = [name for *_, name in prepare.find_raws()]
        groups = {prepare.pair_name(row): row["group"] for row in prepare.samples()}
        self.assertEqual([groups[name] for name in found], ["x2d-2025-09-01"] * len(names))
        self.assertEqual(output.getvalue().count("is skipped"), len(names))

    def test_the_test_photos_come_from_other_photographers(self):
        parts = {"train": set(), "validation": set(), "test": set()}
        shoots = {}
        for row in prepare.samples():
            parts[row["split"]].add(row["source"])
            shoots.setdefault(row["group"] or prepare.pair_name(row), set()).add(row["split"])
        self.assertFalse(parts["train"] & (parts["validation"] | parts["test"]))
        self.assertEqual([shoot for shoot, found in shoots.items() if len(found) > 1], [])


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


class SplitTest(unittest.TestCase):
    def test_only_training_photos_teach_a_look(self):
        """And a training shoot is scored with a look that never saw it."""
        empty = torch.zeros(1, 3), torch.zeros(1, 3), torch.zeros(1)
        scenes = [(split, fit.Scene(group, "x2d", "x2d", group, False, *empty))
                  for split, group in (("train", "a"), ("train", "b"), ("train", "c"), ("validation", "d"))]
        for shoot, teachers in (("b", ["a", "c"]), ("d", ["a", "b", "c"])):
            with (self.subTest(shoot), mock.patch.object(evaluate, "_scenes", scenes),
                  mock.patch.object(evaluate, "score", return_value=dict.fromkeys(evaluate.KINDS, 0)),
                  mock.patch.object(evaluate, "fit", return_value={"x2d": (np.zeros(1), np.zeros(1))}) as fitted):
                evaluate.score_held_out(shoot)
                self.assertEqual([scene.group for scene in fitted.call_args.args[0]], teachers)

    def test_photos_are_loaded_from_one_part_only(self):
        """Neither photos of another part nor stray copies get in."""
        spots = np.random.default_rng(5).random((300, 3))
        rows = [{"body": "x2d", "file": split + ".3FR", "group": "", "split": split, "download": "", "source": split}
                for split in ("train", "validation", "test")]
        with (tempfile.TemporaryDirectory() as folder, mock.patch.object(fit, "PAIRS", folder),
              mock.patch.object(prepare, "samples", return_value=rows)):
            for name in ("x2d-train", "x2d-train 2", "x2d-validation", "x2d-test", "x2d-unknown"):
                np.savez(os.path.join(folder, name + ".npz"), x=spots, y=spots, native=spots, edge=spots[:, 0],
                         white_balance=np.ones(3), adaptive=False)
            self.assertEqual([scene.name for scene in fit.load_scenes(100)], ["x2d-train"])
            self.assertEqual([scene.name for scene in fit.load_scenes(100, "test")], ["x2d-test"])

    def test_the_look_on_offer_learned_from_training_photos_only(self):
        trained = json.loads(read("calibration", "trained_on.json"))
        self.assertEqual(trained["looks"], fit.fingerprint(), "run python -m calibration.fit")
        rows = {prepare.pair_name(row): row for row in prepare.samples()}
        self.assertEqual({rows[name]["split"] for name in trained["photos"]}, {"train"})

    def test_the_benchmark_refuses_an_unfair_test(self):
        empty = torch.zeros(1, 3), torch.zeros(1, 3), torch.zeros(1)
        rows = {prepare.pair_name(row): row for row in prepare.samples()}
        fair = [fit.Scene(name, row["body"], "x2d", row["group"], False, *empty, photographer=row["source"])
                for name, row in rows.items() if row["split"] == "test" and not row["note"]]
        self.assertEqual(list(benchmark.problems(fair)), [])
        self.assertIn("is missing", " ".join(benchmark.problems(fair[1:])))
        teacher = next(fit.Scene(name, row["body"], "x2d", row["group"], False, *empty, photographer=row["source"])
                       for name, row in rows.items() if row["split"] == "train")
        self.assertIn("learned from the photographer", " ".join(benchmark.problems([*fair, teacher])))
        with mock.patch.object(benchmark, "fingerprint", return_value="another look"):
            self.assertIn("does not describe", " ".join(benchmark.problems(fair)))


class StatisticsTest(unittest.TestCase):
    def test_many_shoots_by_one_person_do_not_count_as_many_opinions(self):
        difference = np.tile([0.1, 0.3, 0.5], 4)
        ours = np.zeros(12)
        alone = evaluate.compare(ours, difference, np.arange(12))
        together = evaluate.compare(ours, difference, np.tile([0, 1, 2], 4))
        self.assertAlmostEqual(alone["difference"], together["difference"])
        self.assertGreater(together["high"] - together["low"], 2 * (alone["high"] - alone["low"]))
        self.assertEqual(evaluate.margin([1, 2], ["one", "one"]), float("inf"))

    def test_with_one_shoot_each_it_is_the_usual_interval(self):
        values = [1.0, 2.0, 4.0, 5.0]
        usual = 3.182446 * np.std(values, ddof=1) / 2
        self.assertAlmostEqual(evaluate.margin(values, range(4)), usual, places=4)

    def test_comparison_can_be_inconclusive(self):
        result = evaluate.compare([1, 2, 3, 4], [2, 1, 4, 3], range(4))
        self.assertTrue(result["low"] <= 0 <= result["high"])


def read(*path):
    with open(os.path.join(ROOT, *path), encoding="utf-8") as file:
        return file.read()


def mean(shoots, method="HNCS", kind="matched"):
    return np.mean([row[method][kind] for row in shoots.values() if method in row])


class ResultsTest(unittest.TestCase):
    """Every number we publish must follow from the recorded result of the test."""

    def setUp(self):
        self.recorded = json.loads(read("calibration", "benchmark.json"))
        self.shoots = self.recorded["shoots"]
        self.newer = self.where(lambda row: row["body"] != "x1d")
        self.hammoudi = self.where(lambda row: "Hammoudi" in row["photographer"])
        self.others = {shoot: row for shoot, row in self.newer.items() if shoot not in self.hammoudi}
        self.x1d = self.where(lambda row: row["body"] == "x1d")
        self.accuracy, self.readme = (" ".join(read(*path).split()) for path in (("docs", "accuracy.md"), ("README.md",)))

    def where(self, condition):
        return {shoot: row for shoot, row in self.shoots.items() if condition(row)}

    def assert_quoted(self, page, *quotes):
        for quote in quotes:
            with self.subTest(quote):
                self.assertTrue(quote in page, "not on the page")

    def test_the_look_on_offer_is_the_one_that_was_tested(self):
        self.assertEqual(self.recorded["looks"], fit.fingerprint(), "run python -m calibration.benchmark --again")

    def test_every_test_photo_was_scored(self):
        expected = {}
        for row in prepare.samples():
            if row["split"] == "test" and not row["note"]:
                shoot = row["group"] or prepare.pair_name(row)
                expected[shoot] = expected.get(shoot, 0) + 1
        self.assertEqual({shoot: row["photos"] for shoot, row in self.shoots.items()}, expected)

    def test_accuracy_page_quotes_the_comparison(self):
        for shoots in (self.newer, self.others):
            self.assert_quoted(self.accuracy, f"| **{mean(shoots):.2f}** | {mean(shoots, kind='exposure'):.2f} | | |")
            for name in others.PROFILES:
                _, theirs, result = benchmark.comparison(shoots, name, "matched")
                gap = f"{result['difference']:.2f} ({result['low']:.2f} to {result['high']:.2f})".replace("-", "\N{MINUS SIGN}")
                self.assert_quoted(self.accuracy, f"| {theirs:.2f} | {mean(shoots, name, 'exposure'):.2f} | {gap} "
                                                  f"| {result['wins']} of {len(shoots)} |")
        self.assert_quoted(self.accuracy, f"| **{mean(self.hammoudi):.2f}** | {mean(self.hammoudi, kind='exposure'):.2f} |")
        self.assert_quoted(self.accuracy, *(f"| {mean(self.hammoudi, name):.2f} | {mean(self.hammoudi, name, 'exposure'):.2f} |"
                                            for name in others.PROFILES))
        for person in {row["photographer"] for row in self.newer.values()}:
            shoots = {shoot: row for shoot, row in self.newer.items() if row["photographer"] == person}
            scores = " | ".join(f"{mean(shoots, name):.2f}" for name in ("HNCS", *others.PROFILES))
            self.assert_quoted(self.accuracy, f"| {len(shoots)} | {sum(row['photos'] for row in shoots.values())} | {scores} |")

    def test_accuracy_page_says_who_is_level(self):
        for name in others.PROFILES:
            *_, together = benchmark.comparison(self.newer, name, "matched")
            self.assertLess(together["low"], 0)
            self.assertGreater(together["high"], 0)
            *_, apart = benchmark.comparison(self.others, name, "matched")
            self.assertGreater(apart["low"], 0)
            self.assertEqual(apart["wins"], len(self.others))
            *_, stricter = benchmark.comparison(self.others, name, "exposure")
            self.assertLess(stricter["low"], 0)
        closest = [min(("HNCS", *others.PROFILES), key=lambda name: row[name]["exposure"]) for row in self.others.values()]
        self.assertEqual(closest.count("HNCS"), 6)
        self.assert_quoted(self.accuracy, "With only exposure matched, HNCS is the closest on six of the seven")
        *_, own = benchmark.comparison(self.hammoudi, "ThomasHMD", "matched")
        self.assertEqual((own["wins"], len(self.hammoudi)), (0, 11))

    def test_accuracy_page_quotes_the_rest(self):
        original = self.where(lambda row: "Original repo" in row)
        newer, older = ({shoot: row for shoot, row in original.items() if (row["body"] == "x1d") == old} for old in (False, True))
        adaptive = self.where(lambda row: row["adaptive"])
        photos = sum(row["photos"] for row in self.shoots.values())
        people = len({row["photographer"] for row in self.shoots.values()})
        self.assert_quoted(
            self.accuracy,
            f"{photos} photos from {len(self.shoots)} shoots, by {people} photographers.",
            f"| Test | {photos} | {len(self.shoots)} | {people} |",
            f"averages {mean(self.x1d):.2f} over {len(self.x1d)} shoots by three photographers. "
            f"baoraven's profile averages {mean(self.x1d, 'baoraven'):.2f}",
            f"it averages {mean(newer, 'Original repo'):.2f}, and HNCS {mean(newer):.2f}.",
            f"it averages {mean(older, 'Original repo'):.2f}, and HNCS {mean(older):.2f}. HNCS is closer on all {len(original)}.",
            f"the average difference is {mean(adaptive):.2f}.")
        self.assertTrue(all(row["Original repo"]["matched"] > row["HNCS"]["matched"] for row in original.values()))

    def test_accuracy_page_quotes_how_the_photos_were_divided(self):
        trained = json.loads(read("calibration", "trained_on.json"))["photos"]
        rows = {prepare.pair_name(row): row for row in prepare.samples()}
        validation = [row for row in rows.values() if row["split"] == "validation"]
        for name, part in (("Training", [rows[photo] for photo in trained]), ("Validation", validation)):
            shoots = {row["group"] or prepare.pair_name(row) for row in part}
            self.assert_quoted(self.accuracy, f"| {name} | {len(part)} | {len(shoots)} | {len({row['source'] for row in part})} |")

    def test_pages_quote_hasselblad_against_itself(self):
        both = self.recorded["two Hasselblad renderings"]
        phocus, camera = both["compared with Phocus"], both["compared with the camera's JPEG"]
        self.assert_quoted(self.accuracy, f"| The camera's JPEG | {phocus[benchmark.CAMERA]['matched']:.2f} | |",
                           *(f"| {phocus[name]['matched']:.2f} | {camera[name]['matched']:.2f} |" for name in camera),
                           f"is {phocus[benchmark.CAMERA]['exposure']:.2f} from Phocus and HNCS {phocus['HNCS']['exposure']:.2f}.")
        self.assert_quoted(self.readme, f"On {both['photos']} of the photos, the JPEG",
                           f"are {phocus[benchmark.CAMERA]['matched']:.1f} apart. On the same photos, "
                           f"HNCS is {phocus['HNCS']['matched']:.1f} from Phocus.")

    def test_readme_quotes_the_result(self):
        thomas, bao = others.PROFILES
        self.assertEqual(f"{mean(self.hammoudi):.1f}", f"{mean(self.hammoudi, bao):.1f}")
        self.assertEqual(f"{mean(self.newer, thomas, 'exposure'):.1f}", f"{mean(self.newer, bao, 'exposure'):.1f}")
        self.assertEqual((len(self.others), len(self.hammoudi)), (7, 11))
        self.assert_quoted(
            self.readme,
            f"We developed {sum(row['photos'] for row in self.shoots.values())} Hasselblad photos",
            f"on all {len(self.newer)} test shoots with today's 100-megapixel Hasselblads",
            f"{mean(self.others):.1f} on average, against {mean(self.others, thomas):.1f} for ThomasHMD "
            f"and {mean(self.others, bao):.1f} for baoraven.",
            f"{mean(self.hammoudi, thomas):.1f}, against {mean(self.hammoudi):.1f} for both HNCS and baoraven.",
            f"**HNCS X1D** is at {mean(self.x1d):.1f}, on {len(self.x1d)} shoots",
            f"there the difference is {mean(self.where(lambda row: row['adaptive'])):.1f}.",
            f"HNCS is at {mean(self.newer, kind='exposure'):.1f} and both others at {mean(self.newer, thomas, 'exposure'):.1f}.",
            "; ".join(f"{name}, {maker}, {value:.1f}" if i == 0 else f"{name} by {maker}, {value:.1f}"
                      for i, (name, maker, value) in enumerate(chart.rows())))

    def test_website_quotes_the_result(self):
        page = " ".join(re.sub(r"<[^>]+>", "", read("docs", "index.html")).split())
        adaptive = self.where(lambda row: row["adaptive"])
        self.assertEqual((len(self.newer), len({row["photographer"] for row in self.newer.values()})), (18, 6))
        self.assert_quoted(page, f"How close it is {mean(self.newer):.1f} The average colour difference",
                           "18 shoots by six photographers, and today’s look was made without them",
                           f"{mean(self.newer, kind='exposure'):.1f} Exposure, white balance", f"{mean(adaptive):.1f} The X2D",
                           f"With only exposure matched, the difference is {mean(self.newer, kind='exposure'):.1f}.",
                           f"In those photos the difference is {mean(adaptive):.1f}.")

    def test_chart_shows_the_recorded_scores(self):
        for theme in chart.THEMES:
            with open(os.path.join(chart.IMAGES, f"accuracy-{theme}.svg"), encoding="utf-8") as file:
                self.assertEqual(file.read(), chart.draw(theme), "run python -m calibration.chart")


if __name__ == "__main__":
    unittest.main()
