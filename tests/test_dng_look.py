"""hybrid_engine/dng_look and tools/cli/hncs_sony: colour maths, DCP files, looks, recorded results.
Everything here is synthetic - no raw files, no Adobe profiles, no network."""
import json
import os
import plistlib
import tempfile
import unittest

import numpy as np

from hybrid_engine.dng_look import dng, evaluate, prepare
from tools.cli import hncs_sony


def fake_base_profile():
    cam = np.array([[0.66, -0.18, -0.05], [-0.52, 1.30, 0.25], [-0.10, 0.17, 0.65]])
    fwd = np.array([[0.55, 0.26, 0.1543], [0.32, 0.63, 0.05], [0.15, 0.0, 0.6751]])  # rows sum to D50
    identity = np.tile([0.0, 1.0, 1.0], (6, 2, 1))
    return {"UniqueCameraModel": hncs_sony.CAMERA, "ColorMatrix1": cam.ravel(), "ColorMatrix2": cam.ravel(),
            "ForwardMatrix1": fwd.ravel(), "ForwardMatrix2": fwd.ravel(), "CalibrationIlluminant1": 17,
            "CalibrationIlluminant2": 21, "HueSatMapDims": [6, 2, 1],
            "HueSatMapData1": identity.ravel(), "HueSatMapData2": identity.ravel()}


class TestColourMaths(unittest.TestCase):
    def test_hsv_round_trip(self):
        rgb = np.random.default_rng(0).random((2000, 3))
        np.testing.assert_allclose(dng.hsv_to_rgb(*dng.rgb_to_hsv(rgb)), rgb, atol=1e-12)

    def test_hue_table_shift_is_in_degrees(self):
        table = np.tile([120.0, 1.0, 1.0], (6, 2, 2, 1))
        np.testing.assert_allclose(dng.apply_hsv_table(np.array([[1.0, 0, 0]]), table), [[0, 1.0, 0]], atol=1e-9)

    def test_calibrate_maps_camera_neutral_to_grey(self):
        wb = np.array([2.2, 1.0, 1.6])
        grey, _ = dng.calibrate((0.2 / wb)[None], wb, fake_base_profile())
        self.assertLess(np.ptp(grey), 2e-3 * grey.max())

    def test_numpy_and_torch_renderers_agree(self):
        import torch
        from hybrid_engine.dng_look import fit
        x = np.random.default_rng(1).random((3000, 3)).astype(np.float32) * 0.9
        for look in hncs_sony.EV:
            table, curve = hncs_sony.load_look(look)
            with torch.no_grad():
                twin = fit.render(torch.tensor(table), torch.tensor(curve), torch.tensor(x), torch.full((3000,), 0.3))
            np.testing.assert_allclose(dng.apply_look(x, table, curve, 0.3), twin.numpy(), atol=2e-3)


class TestShippedLooks(unittest.TestCase):
    def test_neutrals_stay_neutral_and_monotone(self):
        ramp = np.repeat(np.linspace(0, 1, 256, dtype=np.float32)[:, None], 3, 1)
        for look in hncs_sony.EV:
            out = dng.apply_look(ramp, *hncs_sony.load_look(look))
            self.assertLess(np.ptp(out, axis=1).max(), 2e-3, look)
            self.assertGreaterEqual(np.diff(out[:, 1]).min(), -1e-6, look)

    def test_tables_are_gentle_enough_not_to_posterise(self):
        for look in hncs_sony.EV:
            table, _ = hncs_sony.load_look(look)
            self.assertLess(np.abs(table[..., 0]).max(), 15, look)
            self.assertLess(np.abs(np.diff(table[..., 0], axis=0)).max(), 8, look)
            np.testing.assert_allclose(table[:, 0, :, 2], 1.0, atol=1e-6)  # DNG spec: grey keeps its value


class TestDcpFile(unittest.TestCase):
    def test_profile_survives_the_file_and_renders_the_same(self):
        values = hncs_sony.build_dcp(fake_base_profile(), "x2d")
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "x.dcp")
            dng.write_dcp(path, values)
            with open(path, "rb") as f:
                self.assertEqual(f.read(4), b"IIRC")  # Lightroom ignores files with the plain TIFF magic
            back = dng.read_dcp(path)
        self.assertEqual(back["UniqueCameraModel"], "Sony ILCE-7RM3")
        self.assertEqual(set(back), set(values))
        nh, ns, nv = (int(n) for n in back["LookTableDims"])
        table = back["LookTableData"].reshape(nv, nh, ns, 3).transpose(1, 2, 0, 3)
        points, grid = back["ToneCurve"].reshape(-1, 2), np.linspace(0, 1, 2048)
        self.assertEqual((tuple(points[0]), tuple(points[-1])), ((0.0, 0.0), (1.0, 1.0)))
        curve = dng.srgb_encode(np.interp(dng.srgb_decode(grid), points[:, 0], points[:, 1]))
        x = np.random.default_rng(2).random((2000, 3)) * 0.9
        np.testing.assert_allclose(dng.srgb_encode(dng.apply_look(x, table, curve)),
                                   dng.srgb_encode(dng.apply_look(x, *hncs_sony.load_look("x2d"))), atol=6e-3)

    def test_rejects_non_dcp(self):
        with tempfile.NamedTemporaryFile(suffix=".dcp") as f:
            f.write(b"II*\0" + bytes(20))
            f.flush()
            with self.assertRaises(ValueError):
                dng.read_dcp(f.name)


class TestPrepare(unittest.TestCase):
    def _fff(self, points, **sliders):
        edited = {"ImageCorrection": {"Gradations": [{"Points": points}], **sliders}}
        plist = plistlib.dumps({"CurrentIx": 1, "ImageSettings": [{"ImageCorrection": {"Vibrancy": 50}}, edited]})
        f = tempfile.NamedTemporaryFile(suffix=".fff")
        f.write(b"raw bytes" + plist + b"more raw bytes")
        f.flush()
        return f

    def test_only_drawn_gradations_count_as_edits(self):
        ends = [{"X": 0, "Y": 0}, {"X": 255, "Y": 255}]
        with self._fff(ends) as f:
            self.assertFalse(prepare.phocus_edited(f.name))
        with self._fff([ends[0], {"X": 71, "Y": 31}, {"X": 184, "Y": 223}, ends[1]]) as f:
            self.assertTrue(prepare.phocus_edited(f.name))

    def test_creative_sliders_count_as_edits_but_exposure_does_not(self):
        with self._fff([], Vibrancy=27) as f:
            self.assertTrue(prepare.phocus_edited(f.name))
        with self._fff([], EV=1.7, Vibrancy=0) as f:
            self.assertFalse(prepare.phocus_edited(f.name))


class TestRecordedValidation(unittest.TestCase):
    """validation.json is the real run; the README's numbers must follow from it."""

    def test_beats_every_baseline(self):
        with open(evaluate.REPORT, encoding="utf-8") as f:
            scores = list(json.load(f).values())
        self.assertEqual(len(scores), 20)
        ours = [s[evaluate.OURS] for s in scores]
        self.assertAlmostEqual(np.mean(ours), 2.52, delta=0.005)
        for name in scores[0]:
            if name != evaluate.OURS:
                self.assertGreater(evaluate.summarize(ours, [s[name] for s in scores])["ci"][0], 0, name)

    def test_summarize_can_say_inconclusive(self):
        self.assertTrue(evaluate.summarize([1, 2, 3, 4], [2, 1, 4, 3])["inconclusive"])


if __name__ == "__main__":
    unittest.main()
