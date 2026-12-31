import contextlib
import html
import importlib
import io
import json
import os
import plistlib
import re
import struct
import tempfile
import unittest
import zlib
from unittest import mock

import numpy as np
import torch

from calibration import benchmark, chart, details, evaluate, figures, fit, others, prepare, story
from openhncs import LOOKS
from openhncs.color import PROPHOTO_TO_SRGB, apply_hsv_table, apply_look, apply_tone_curve, hsv_to_rgb, srgb_decode, srgb_encode
from openhncs.dcp import read_dcp, write_dcp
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
        for name in set(re.findall(r"python -m calibration\.(\w+)", read("docs", "science.md") + read("CLAUDE.md"))):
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
        """Except for the photos that ThomasHMD kept aside. There, the photos that taught their profile teach ours too."""
        parts, shoots = {"train": set(), "test": set()}, {}
        for row in prepare.samples():
            if row["download"] != "measured":
                parts[row["split"]].add(row["source"])
                shoots.setdefault(row["group"] or prepare.pair_name(row), set()).add(row["split"])
        self.assertFalse(parts["train"] & parts["test"])
        self.assertEqual([shoot for shoot, found in shoots.items() if len(found) > 1], [])
        theirs = [row["split"] for row in prepare.samples() if row["download"] == "measured"]
        self.assertEqual((theirs.count("train"), theirs.count("test"), len(theirs)), (128, 42, 170))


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

    def test_reads_the_table_of_a_lightroom_look(self):
        table = np.random.default_rng(6).random((3, 5, 4, 3)).astype("<f4")  # stored by value, hue, saturation
        data = struct.pack("<5I", 0, 1, 5, 4, 3) + table.tobytes() + struct.pack("<I", 1)
        packed = struct.pack("<I", len(data)) + zlib.compress(data)
        text = ""
        for start in range(0, len(packed), 4):
            word = packed[start:start + 4]
            number = int.from_bytes(word, "little")
            text += "".join(others._DIGITS[number // 85 ** i % 85] for i in range(len(word) + 1))
        with tempfile.NamedTemporaryFile("w", suffix=".xmp") as file:
            file.write(f'<x crs:LookTable="AB" crs:Table_AB="{html.escape(text)}"/>')
            file.flush()
            found, encoded = others._table(others.read_xmp(file.name))
        self.assertTrue(encoded)
        np.testing.assert_array_equal(found, table.transpose(1, 2, 0, 3))

    def test_a_look_for_adobe_standard_comes_after_adobes_table(self):
        def profile(turn, brighter):
            table = np.tile([turn, 1, 1], (2, 6, 2, 1)).astype(np.float32)
            table[1, 1, 1, 2] = brighter  # only for one hue, so that the order of two tables matters
            return {"LookTableDims": (6, 2, 2), "LookTableData": table, "ToneCurve": [0, 0, 1, 1]}
        first, second = profile(60, 1), profile(0, 0.5)
        yellow = torch.tensor([[0.5, 0.5, 0.0], [0.5, 0.0, 0.0]])
        found = others.look(second, base=first)(yellow)
        step = fit.apply_table(others._table(first)[0], yellow, False)
        np.testing.assert_allclose(found, others.look(second)(step), atol=1e-6)
        self.assertGreater(float((found - others.look(first, base=second)(yellow)).abs().max()), 0.05)


class SplitTest(unittest.TestCase):
    def test_a_photographer_is_scored_with_a_look_that_never_saw_them(self):
        empty = torch.zeros(1, 3), torch.zeros(1, 3), torch.zeros(1)
        scenes = [fit.Scene(group, "x2d", "x2d", group, False, *empty, photographer=person)
                  for group, person in (("a", "Ann"), ("b", "Ann"), ("c", "Bo"), ("d", "Cy"))]
        for person, teachers in (("Ann", ["c", "d"]), ("Bo", ["a", "b", "d"])):
            with (self.subTest(person), mock.patch.object(evaluate, "_scenes", scenes),
                  mock.patch.object(evaluate, "score", return_value=dict.fromkeys(evaluate.KINDS, 0)),
                  mock.patch.object(evaluate, "fit", return_value={"x2d": (np.zeros(1), np.zeros(1))}) as fitted):
                self.assertEqual(set(evaluate.score_held_out(person)), {"a", "b", "c", "d"} - set(teachers))
                self.assertEqual([scene.group for scene in fitted.call_args.args[0]], teachers)

    def test_photos_are_loaded_from_one_part_only(self):
        """Neither photos of another part nor stray copies get in."""
        spots = np.random.default_rng(5).random((300, 3))
        rows = [{"body": "x2d", "file": split + ".3FR", "group": "", "split": split, "note": "", "download": "", "source": split}
                for split in ("train", "test")]
        with (tempfile.TemporaryDirectory() as folder, mock.patch.object(fit, "PAIRS", folder),
              mock.patch.object(prepare, "samples", return_value=rows)):
            for name in ("x2d-train", "x2d-train 2", "x2d-test", "x2d-unknown"):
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


def interval(result):
    return f"{result['difference']:.2f} ({result['low']:.2f} to {result['high']:.2f})".replace("-", "\N{MINUS SIGN}")


def mean(shoots, method="OpenHNCS", kind="matched"):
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
        self.accuracy, self.science, self.readme = (
            " ".join(read(*path).split()) for path in (("docs", "accuracy.md"), ("docs", "science.md"), ("README.md",)))
        self.details = json.loads(read("calibration", "details.json"))
        self.sony = json.loads(read("calibration", "sony.json"))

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

    def rivals(self, shoots):
        """{name: scores per shoot} of everything OpenHNCS is compared with, and who took each shoot."""
        names = (*others.PROFILES, "Curve only", "Adobe Standard")
        return ({name: [self.details["shoots"][shoot][name]["score"]["matched"] for shoot in shoots] for name in ("OpenHNCS", *names)},
                [row["photographer"] for row in shoots.values()])

    def test_the_closer_look_saw_the_same_test(self):
        self.assertEqual(self.details["looks"], self.recorded["looks"])
        self.assertEqual(self.sony["looks"], self.recorded["looks"])
        for shoot, row in self.shoots.items():
            for name in ("OpenHNCS", *others.PROFILES):
                if name in row:
                    for kind, score in self.details["shoots"][shoot][name]["score"].items():
                        self.assertAlmostEqual(score, row[name][kind], places=3)

    def test_accuracy_page_quotes_the_comparison(self):
        for name, row in self.details["x2d"].items():
            score, spots = (f"**{row['score'][kind]:.2f}**" if (name, kind) == ("OpenHNCS", "matched") else f"{row['score'][kind]:.2f}"
                            for kind in ("matched", "exposure")), row["matched"]
            self.assert_quoted(self.accuracy, f"| {' | '.join(score)} | {spots['95th percentile']:.1f} | {spots['visible']:.0%} |")
        scores, people = self.rivals(self.newer)
        for name in list(scores)[1:]:
            shoot, person = (count(scores["OpenHNCS"], scores[name], people) for count in (evaluate.compare, evaluate.compare_people))
            self.assert_quoted(self.accuracy, f"| {interval(shoot)} | {shoot['wins']} of 20 | {interval(person)} | {person['wins']} of 6 |")
        self.assert_quoted(self.accuracy, f"| **{mean(self.others):.2f}** | {mean(self.others, kind='exposure'):.2f} | | |")
        scores, people = self.rivals(self.others)
        for name in list(scores)[1:]:
            result, row = evaluate.compare(scores["OpenHNCS"], scores[name], people), self.details["x2d without Thomas Hammoudi"][name]["score"]
            self.assert_quoted(self.accuracy, f"| {row['matched']:.2f} | {row['exposure']:.2f} | {interval(result)} | {result['wins']} of 7 |")
            if name in others.PROFILES:
                self.assertEqual(result["wins"], 7)
                self.assertEqual(evaluate.compare_people(scores["OpenHNCS"], scores[name], people)["chance"], 1 / 16)
        adaptive = self.where(lambda row: row["adaptive"])
        plain = np.mean([self.details["shoots"][shoot]["Adobe Standard"]["score"]["matched"] for shoot in adaptive])
        self.assert_quoted(self.accuracy, f"closer than OpenHNCS: {plain:.2f} against {mean(adaptive):.2f}.",
                           f"OpenHNCS is at {self.details['x2d']['OpenHNCS']['matched']['mean']:.2f} instead of {mean(self.newer):.2f}.")
        for name, words in (("Curve only", "OpenHNCS without its colour table"), ("Adobe Standard", "Adobe Standard, rendered by us")):
            score = [np.mean([self.details["shoots"][shoot][name]["score"][kind] for shoot in self.hammoudi]) for kind in evaluate.KINDS]
            self.assert_quoted(self.accuracy, f"| {words} | {score[0]:.2f} | {score[1]:.2f} |")

    def test_accuracy_page_quotes_the_colours(self):
        rows = {"grey": "Greys", "skin": "Skin, also sand and wood", "sky": "Blue sky", "foliage": "Leaves and grass",
                "saturated": "Very saturated colours", "highlights": "Highlights", "shadows": "Shadows"}
        self.assertEqual(set(rows), set(details.FAMILIES))
        for family, words in rows.items():
            found = {name: row["matched"][family] for name, row in self.details["x2d"].items()}
            ours = found["OpenHNCS"]
            scores = " | ".join(f"{found[name]['mean']:.1f}" for name in ("OpenHNCS", *others.PROFILES, "Adobe Standard"))
            about = [f"{'a little ' if abs(ours[key]) < 1 else ''}{ours[key] > 0 and more or less}" for key, more, less in
                     (("lighter", "lighter", "darker"), ("richer", "richer", "paler")) if abs(ours[key]) >= 0.5]
            self.assertLess(abs(ours["hue"]), 0.5)
            self.assert_quoted(self.accuracy, f"| {words} | {scores} | {', '.join(about) or 'hardly'} | {ours['shoots']} | {ours['people']} |")

    def test_accuracy_page_quotes_the_calculation_for_the_sony(self):
        best, every = self.sony["main"], self.sony["every choice"]
        spread = self.sony["range of the mean over all choices"]
        for words, kind in (("**Sony and Hasselblad, both with OpenHNCS**", "after the look"),
                            ("Sony with OpenHNCS, and Hasselblad's own picture", "Sony to Hasselblad's picture")):
            low, _, high = spread[kind]
            self.assert_quoted(self.accuracy, f"| {words} | {best[kind]['mean']:.1f} | {low:.1f} to {high:.1f} |")
        self.assert_quoted(self.accuracy, f"all {len(every)} guesses", "Hasselblad with OpenHNCS, and Hasselblad's own picture "
                                          f"| {best[chr(72) + 'asselblad to Hasselblad' + chr(39) + 's picture']['mean']:.1f} |")
        lamps = [row["after the look"] for row in every if row["choice"][1:] == best["choice"][1:]]
        self.assert_quoted(self.accuracy, f"from {min(lamps):.1f} to {max(lamps):.1f}.")
        self.assertFalse(self.sony["light"]["identified"])
        patches = {row["name"]: row.get("Sony to Hasselblad's picture") for row in self.sony["patches"]}
        self.assertLess(max(patches[name] for name in ("light skin", "blue sky", "foliage")), 1.2)
        self.assertEqual({name for name, value in patches.items() if value and value > 3}, {"purple"})

    def test_accuracy_page_quotes_the_photographers(self):
        self.assert_quoted(self.accuracy, f"| **{mean(self.hammoudi):.2f}** | {mean(self.hammoudi, kind='exposure'):.2f} |")
        self.assert_quoted(self.accuracy, *(f"| {mean(self.hammoudi, name):.2f} | {mean(self.hammoudi, name, 'exposure'):.2f} |"
                                            for name in others.PROFILES))
        for person in {row["photographer"] for row in self.newer.values()}:
            shoots = {shoot: row for shoot, row in self.newer.items() if row["photographer"] == person}
            scores = " | ".join(f"{mean(shoots, name):.2f}" for name in ("OpenHNCS", *others.PROFILES))
            self.assert_quoted(self.accuracy, f"| {len(shoots)} | {sum(row['photos'] for row in shoots.values())} | {scores} |")

    def test_accuracy_page_counts_the_photos(self):
        aside, fresh = (sum(row["photos"] for row in part.values()) for part in (self.hammoudi, self.others))
        self.assert_quoted(self.accuracy, f"{aside + fresh} photos by 6 photographers, from {len(self.newer)} shoots",
                           f"{fresh} photos from seven shoots, by five photographers", f"The other {aside}, from {len(self.hammoudi)} shoots,",
                           f"One person took {len(self.hammoudi)} of the {len(self.newer)} shoots")

    def test_accuracy_page_says_who_is_closer(self):
        for name in others.PROFILES:
            *_, apart = benchmark.comparison(self.others, name, "matched")
            self.assertEqual(apart["wins"], len(self.others))
        closest = [min(("OpenHNCS", *others.PROFILES), key=lambda name: row[name]["exposure"]) for row in self.others.values()]
        self.assertEqual(closest.count("OpenHNCS"), 6)
        self.assert_quoted(self.accuracy, "closest of the four projects on all seven shoots, and on six of the seven with only exposure matched")
        *_, own = benchmark.comparison(self.hammoudi, "ThomasHMD", "matched")
        self.assertEqual((own["wins"], len(self.hammoudi)), (3, 13))
        self.assert_quoted(self.accuracy, "closer here, on 10 of the 13 shoots")
        *_, together = benchmark.comparison(self.newer, "ThomasHMD", "matched")
        self.assertLess(together["low"], 0)
        self.assertGreater(together["high"], 0)
        self.assert_quoted(self.accuracy, "we cannot tell OpenHNCS and ThomasHMD's profile apart")

    def test_accuracy_page_quotes_the_rest(self):
        original = self.where(lambda row: "Original repo" in row)
        newer, older = ({shoot: row for shoot, row in original.items() if (row["body"] == "x1d") == old} for old in (False, True))
        adaptive = self.where(lambda row: row["adaptive"])
        photos = sum(row["photos"] for row in self.shoots.values())
        people = len({row["photographer"] for row in self.shoots.values()})
        self.assert_quoted(
            self.accuracy,
            f"{photos} photos from {len(self.shoots)} shoots, by {people} photographers.",
            f"averages {mean(self.x1d):.2f} over {len(self.x1d)} shoots by three photographers. "
            f"baoraven's profile averages {mean(self.x1d, 'baoraven'):.2f} there, the tone curve alone "
            f"{self.details['x1d']['Curve only']['score']['matched']:.2f}, Adobe Standard "
            f"{self.details['x1d']['Adobe Standard']['score']['matched']:.2f}, and fishvivfish's look {mean(self.x1d, 'fishvivfish'):.2f}.",
            f"| **OpenHNCS, this project** | **{mean(original):.2f}** | {mean(newer):.2f} | {mean(older):.2f} | {mean(original, kind='exposure'):.2f} |",
            "| The original repo | " + " | ".join(f"{mean(part, 'Original repo'):.2f}" for part in (original, newer, older))
            + f" | {mean(original, 'Original repo', 'exposure'):.2f} |",
            f"On the same {len(original)} shoots, by five photographers", f"OpenHNCS is closer on all {len(original)}, and three",
            f"the average difference is {mean(adaptive):.2f}.")
        self.assert_quoted(self.science, f"| Test | {photos} | {len(self.shoots)} | {people} |")
        self.assertTrue(all(row["Original repo"]["matched"] > row["OpenHNCS"]["matched"] for row in original.values()))
        self.assertEqual(len({row["photographer"] for row in original.values()}), 5)

    def test_accuracy_page_quotes_how_the_photos_were_divided(self):
        trained = json.loads(read("calibration", "trained_on.json"))["photos"]
        rows = {prepare.pair_name(row): row for row in prepare.samples()}
        teachers = [rows[photo] for photo in trained]
        tested = [row for row in rows.values() if row["split"] == "test" and not row["note"]]
        shoots = {name: {row["group"] or prepare.pair_name(row) for row in part} for name, part in (("Training", teachers), ("Test", tested))}
        for name, part in (("Training", teachers), ("Test", tested)):
            self.assert_quoted(self.science, f"| {name} | {len(part)} | {len(shoots[name])} | {len({row['source'] for row in part})} |")
        aside, new = ([row for row in tested if (row["download"] == "measured") == same] for same in (True, False))
        near = sum(row["group"] in shoots["Training"] for row in aside)
        self.assert_quoted(self.science, f"{sum(row['download'] == 'measured' for row in teachers)} of them taught",
                           f"because {near} of the {len(aside)} come from", f"the other {len(new)} test photos.")
        self.assertEqual(len({row["source"] for row in new}), 7)
        self.assertFalse({row["source"] for row in new} & {row["source"] for row in teachers})

    def test_accuracy_page_quotes_the_noise(self):
        recorded = json.loads(read("calibration", "noise.json"))
        added, real = recorded["added noise"], recorded["against Hasselblad"]
        full, web = 2, 5  # the average over the whole picture, at both sizes
        for method, words in (("off", "Noise left in"), ("1.5.0", "OpenHNCS 1.5.0"), ("OpenHNCS", "**OpenHNCS now**"),
                              ("blur", "A plain blur, as strong as OpenHNCS in smooth areas")):
            scores = [added[iso][method][full] for iso in ("1600", "6400", "12800")] + [added["6400"][method][web]]
            cells = [f"**{score:.2f}**" if method == "OpenHNCS" else f"{score:.2f}" for score in scores]
            self.assert_quoted(self.accuracy, f"| {words} | {' | '.join(cells)} |")
        self.assert_quoted(self.accuracy, f"{len(recorded['shoots'])} clean test photos", f"unchanged: {added['100']['OpenHNCS'][full]:.2f}. "
                           f"Version 1.5.0 changed it by {added['100']['1.5.0'][full]:.2f}.")
        for row in real.values():
            cells = [f"{row[method][kind]:.2f}" for kind in (0, 1) for method in ("Hasselblad", "OpenHNCS", "1.5.0")]
            self.assert_quoted(self.accuracy, f"| {' | '.join(cells)} |")
            self.assertGreaterEqual(row["OpenHNCS"][2], 0.95)
        self.assert_quoted(self.readme, f"is now off by {added['6400']['OpenHNCS'][full]:.1f} instead of {added['6400']['1.5.0'][full]:.1f}.")

    def test_pages_quote_hasselblad_against_itself(self):
        both = self.recorded["two Hasselblad renderings"]
        phocus, camera = both["compared with Phocus"], both["compared with the camera's JPEG"]
        self.assert_quoted(self.accuracy, f"| The camera's JPEG | {phocus[benchmark.CAMERA]['matched']:.2f} | |",
                           *(f"| {phocus[name]['matched']:.2f} | {camera[name]['matched']:.2f} |" for name in camera),
                           f"is {phocus[benchmark.CAMERA]['exposure']:.2f} from Phocus and OpenHNCS {phocus['OpenHNCS']['exposure']:.2f}.")
        self.assert_quoted(self.readme, f"On {both['photos']} of the photos, the JPEG",
                           f"are {phocus[benchmark.CAMERA]['matched']:.1f} apart. On the same photos, "
                           f"OpenHNCS is {phocus['OpenHNCS']['matched']:.1f} from that software.")

    def test_readme_quotes_the_result(self):
        both = self.where(lambda row: "Original repo" in row)
        for person in {row["photographer"] for row in self.others.values()}:
            shoots = {shoot: row for shoot, row in self.others.items() if row["photographer"] == person}
            self.assertLess(mean(shoots), min(mean(shoots, name) for name in others.PROFILES))
        self.assertEqual(len({row["photographer"] for row in self.others.values()}), 5)
        rivals = [f"{mean(self.others, name):.1f} for {name}" for name in others.PROFILES]
        self.assert_quoted(
            self.readme,
            f"We developed {sum(row['photos'] for row in self.newer.values())} raw photos",
            f"On average, the difference is {mean(self.newer):.1f}.", f"They come from {len(self.newer)} shoots,",
            f"On the {len(both)} shoots where we could test both, OpenHNCS is at {mean(both):.1f} and the original at {mean(both, 'Original repo'):.1f}.",
            f"OpenHNCS was the closest: {mean(self.others):.1f}, against {rivals[0]}, {rivals[1]} and {rivals[2]}.",
            f"with {mean(self.hammoudi, 'ThomasHMD'):.1f} against {mean(self.hammoudi):.1f}.",
            f"If we only match the exposure, OpenHNCS is at {mean(self.newer, kind='exposure'):.1f}.",
            chart.describe())

    def test_website_quotes_the_result(self):
        page = " ".join(re.sub(r"<[^>]+>", "", read("docs", "index.html")).split())
        self.assertEqual((len(self.newer), len({row["photographer"] for row in self.newer.values()})), (20, 6))
        self.assert_quoted(page, f"We developed {sum(row['photos'] for row in self.newer.values())} raw photos from Hasselblad cameras",
                           "by six photographers, and none of these photos were used to make OpenHNCS",
                           f"{mean(self.newer):.1f} if we first match exposure, white balance and the darker corners",
                           f"{mean(self.newer, kind='exposure'):.1f} if we only match the exposure")

    def test_science_page_follows_one_colour(self):
        table, curve = LOOKS["x2d"].table, LOOKS["x2d"].curve
        untouched = np.zeros_like(table)
        untouched[..., 1:] = 1
        leaf = np.array([[0.06, 0.09, 0.03]], np.float32)
        changed = apply_hsv_table(leaf, table)
        for step in (leaf, changed, apply_tone_curve(changed, curve)):
            self.assert_quoted(self.science, "| " + " | ".join(f"{value:.4f}" for value in step[0]) + " |")
        screen, plain = ([f"{value:.0f}" for value in srgb_encode(apply_look(leaf, each, curve))[0] * 255] for each in (table, untouched))
        self.assert_quoted(self.science, f"| **{'** | **'.join(screen)}** |", f"| Without the table it would be | {' | '.join(plain)} |")

    def test_science_page_quotes_the_size_of_the_look(self):
        table = LOOKS["x2d"].table
        hue, saturation, value = np.meshgrid(*(np.arange(n) / each for n, each in zip(table.shape, (table.shape[0] / 6, 15, 15))),
                                             indexing="ij")
        rgb = hsv_to_rgb(hue, saturation, srgb_decode(value)) @ PROPHOTO_TO_SRGB.T
        on_screen = table[(rgb.min(-1) > -1e-6) & (rgb.max(-1) <= 1) & (saturation > 0) & (value > 0)]
        (low, high), (pale, rich) = (np.percentile(on_screen[:, i], [5, 95]) for i in (0, 1))
        self.assert_quoted(self.science, f"{table[..., 0].size:,} entries", " × ".join(
            f"{n} {words}" for n, words in zip(table.shape, ("hues", "saturations", "levels of brightness"))),
                           f"turn the hue by \N{MINUS SIGN}{-low:.1f} to +{high:.1f} degrees, "
                           f"and change saturation by a factor of {pale:.2f} to {rich:.2f}.")

    def test_figures_show_the_look_on_offer(self):
        number = r"-?\d+\.\d+"
        for name in ("science-table", "science-curve"):
            saved, drawn = read("docs", "images", name + ".svg"), figures.FIGURES[name]()
            self.assertEqual(re.sub(number, "", saved), re.sub(number, "", drawn), "run python -m calibration.figures")
            np.testing.assert_allclose(*(np.array(re.findall(number, svg), float) for svg in (saved, drawn)), atol=0.11)

    def test_the_story_shows_the_test_as_it_is(self):
        for name in ("story-samples", "story-test"):  # the others need photos or the project's history
            self.assertEqual(read("docs", "images", name + ".svg"), story.FIGURES[name](), "run python -m calibration.story")

    def test_chart_shows_the_recorded_scores(self):
        for theme in chart.THEMES:
            with open(os.path.join(chart.IMAGES, f"accuracy-{theme}.svg"), encoding="utf-8") as file:
                self.assertEqual(file.read(), chart.draw(theme), "run python -m calibration.chart")


if __name__ == "__main__":
    unittest.main()
