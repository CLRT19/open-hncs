import os
import struct
import tempfile
import unittest

import numpy as np

from openhncs import LOOKS, camera, color
from openhncs.dcp import read_dcp, write_dcp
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

    def test_finds_the_calibration_for_a_hasselblad(self):
        """Adobe calls it by its sensor. Some raw files repeat the maker's name."""
        fakes.install(self.folder, "Hasselblad 100-22-Coated6")
        for name in ("Hasselblad X2D II 100C", "Hasselblad Hasselblad X2D II 100C"):
            self.assertEqual(camera.load_calibration(name, [self.folder])["UniqueCameraModel"], "Hasselblad 100-22-Coated6")

    def test_errors_say_what_to_do(self):
        with self.assertRaisesRegex(camera.OpenHNCSError, "DNG Converter"):
            camera.load_calibration(fakes.CAMERA, [self.folder])
        fakes.install(self.folder)
        with self.assertRaisesRegex(camera.OpenHNCSError, "Check the name"):
            camera.load_calibration("Sony ILCE-7RM33", [self.folder])
        fakes.install(self.folder, "Old Camera", ForwardMatrix1=np.eye(3)[:1])
        with self.assertRaisesRegex(camera.OpenHNCSError, "too old"):
            camera.load_calibration("Old Camera", [self.folder])
        unknown = os.path.join(self.folder, "photo.raw")
        with open(unknown, "wb") as file:
            file.write(b"something else")
        with self.assertRaisesRegex(camera.OpenHNCSError, "--camera"):
            camera.camera_name(unknown)

    def test_adobes_own_profiles_reveal_the_hidden_exposure(self):
        folder = os.path.join(self.folder, "Camera", fakes.CAMERA)
        os.makedirs(folder)
        for name, offset in (("Neutral", -0.35), ("Standard", -0.35), ("Vivid HDR", -2.0)):
            write_dcp(os.path.join(folder, f"{name}.dcp"), {**fakes.calibration(), "BaselineExposureOffset": offset})
        self.assertEqual(camera.hidden_exposure(fakes.CAMERA, [self.folder]), 0.35)
        self.assertEqual(camera.hidden_exposure("Another Camera", [self.folder]), 0)

    def test_a_plus_in_a_name_counts(self):
        fakes.install(self.folder, "Phase One P45")
        with self.assertRaises(camera.OpenHNCSError):
            camera.load_calibration("Phase One P45+", [self.folder])


if __name__ == "__main__":
    unittest.main()
