import contextlib
import io
import os
import struct
import tempfile
import unittest
from unittest import mock

import numpy as np

from hncs import LOOKS, camera, cli, color
from hncs.dcp import read_dcp, write_dcp
from tests import fakes


class FolderTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = folder.name
        self.path = os.path.join(self.folder, "test.dcp")


class ProfileTest(FolderTest):
    def test_a_profile_file_renders_like_the_look_it_was_made_from(self):
        x = np.random.default_rng(2).random((2000, 3)) * 0.9
        steps = np.linspace(0, 1, 2048)
        for look in LOOKS.values():
            with self.subTest(look.name):
                write_dcp(self.path, look.profile(fakes.calibration()))
                profile = read_dcp(self.path)
                hues, saturations, values = profile["LookTableDims"]
                table = profile["LookTableData"].reshape(values, hues, saturations, 3).transpose(1, 2, 0, 3)
                points = profile["ToneCurve"].reshape(-1, 2)
                curve = color.srgb_encode(np.interp(color.srgb_decode(steps), points[:, 0], points[:, 1]))
                np.testing.assert_allclose(color.srgb_encode(color.apply_look(x, table, curve)),
                                           color.srgb_encode(color.apply_look(x, look.table, look.curve)), atol=6e-3)

    def test_file_has_what_lightroom_checks(self):
        write_dcp(self.path, LOOKS["x2d"].profile(fakes.calibration()))
        with open(self.path, "rb") as file:
            data = file.read()
        self.assertEqual(data[:4], b"IIRC")  # Lightroom ignores profiles with the normal TIFF magic number
        count, = struct.unpack_from("<H", data, 8)
        tags = [struct.unpack_from("<H", data, 10 + 12 * i)[0] for i in range(count)]
        self.assertEqual(tags, sorted(tags))
        profile = read_dcp(self.path)
        self.assertEqual(profile["UniqueCameraModel"], fakes.CAMERA)
        curve = profile["ToneCurve"].reshape(-1, 2)
        self.assertEqual((tuple(curve[0]), tuple(curve[-1])), ((0, 0), (1, 1)))

    def test_other_files_are_rejected(self):
        for content in (b"II*\0" + struct.pack("<IH", 8, 0), b"not a profile at all"):
            with open(self.path, "wb") as file:
                file.write(content)
            with self.assertRaises(ValueError):
                read_dcp(self.path)


class CameraTest(FolderTest):
    def raw_file(self, make, model):
        """The smallest TIFF that names a camera."""
        make, model = make.encode() + b"\0", model.encode() + b"\0"
        start = 8 + 2 + 2 * 12 + 4
        path = os.path.join(self.folder, "photo.ARW")
        with open(path, "wb") as file:
            file.write(b"II*\0" + struct.pack("<IH", 8, 2)
                       + struct.pack("<HHII", 271, 2, len(make), start)
                       + struct.pack("<HHII", 272, 2, len(model), start + len(make))
                       + bytes(4) + make + model)
        return path

    def test_finds_the_calibration_for_a_raw_file(self):
        fakes.install(self.folder)
        fakes.install(self.folder, "Canon EOS R5")
        for make, model, expected in (("SONY", "ILCE-7RM3", "Sony ILCE-7RM3"), ("Canon", "Canon EOS R5", "Canon EOS R5")):
            name = camera.camera_name(self.raw_file(make, model))
            self.assertEqual(camera.load_calibration(name, [self.folder])["UniqueCameraModel"], expected)

    def test_errors_say_what_to_do(self):
        with self.assertRaisesRegex(camera.CameraError, "DNG Converter"):
            camera.load_calibration(fakes.CAMERA, [self.folder])
        fakes.install(self.folder)
        with self.assertRaisesRegex(camera.CameraError, "Check the name"):
            camera.load_calibration("Sony ILCE-7RM33", [self.folder])
        fakes.install(self.folder, "Old Camera", ForwardMatrix1=np.eye(3)[:1])
        with self.assertRaisesRegex(camera.CameraError, "too old"):
            camera.load_calibration("Old Camera", [self.folder])
        unknown = os.path.join(self.folder, "photo.raw")
        with open(unknown, "wb") as file:
            file.write(b"something else")
        with self.assertRaisesRegex(camera.CameraError, "--camera"):
            camera.camera_name(unknown)

    def test_a_plus_in_a_name_counts(self):
        fakes.install(self.folder, "Phase One P45")
        with self.assertRaises(camera.CameraError):
            camera.load_calibration("Phase One P45+", [self.folder])

    def test_render_reports_bad_files_and_carries_on(self):
        broken = os.path.join(self.folder, "broken.ARW")
        with open(broken, "wb") as file:
            file.write(b"II*\0" + struct.pack("<I", 8))  # cut short
        output, errors = io.StringIO(), io.StringIO()
        image = np.zeros((4, 6, 3), np.float32)
        good = [os.path.join(self.folder, folder, "photo.ARW") for folder in ("a", "b")]
        for path in good:
            os.mkdir(os.path.dirname(path))
            with open(path, "wb") as file:
                file.write(b"any raw format")
        with (mock.patch.object(cli, "render", side_effect=[camera.CameraError("broken"), image, image]),
              contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors)):
            self.assertEqual(cli.main(["render", broken, *good, "-o", os.path.join(self.folder, "out")]), 1)
        self.assertIn("broken", errors.getvalue())
        self.assertEqual(sorted(os.listdir(os.path.join(self.folder, "out"))),
                         ["photo-hncs-x2d-2.jpg", "photo-hncs-x2d.jpg"])  # same name, but nothing is overwritten

    def test_install_command(self):
        fakes.install(self.folder)
        output, errors = io.StringIO(), io.StringIO()
        with (mock.patch.object(camera, "PROFILE_FOLDERS", [self.folder]),
              contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors)):
            folder = os.path.join(self.folder, "out")
            self.assertEqual(cli.main(["install", fakes.CAMERA, "-o", folder]), 0)
            self.assertEqual(cli.main(["install", "Foo Bar", "-o", folder]), 1)
            self.assertEqual(cli.main(["install", "missing.ARW", "-o", folder]), 1)
        names = [read_dcp(os.path.join(folder, name))["ProfileName"] for name in sorted(os.listdir(folder))]
        self.assertEqual(names, ["HNCS X1D", "HNCS X2D II"])
        self.assertIn(folder, output.getvalue())
        self.assertIn("Foo Bar", errors.getvalue())
        self.assertIn("no file missing.ARW", errors.getvalue())


if __name__ == "__main__":
    unittest.main()
