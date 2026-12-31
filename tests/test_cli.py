import contextlib
import io
import os
import struct
import tempfile
import unittest
from unittest import mock

import numpy as np
from PIL import Image

from openhncs import camera, cli, raw
from openhncs.dcp import read_dcp
from openhncs.lens import FRINGE_TABLE
from tests import fakes

PICTURE = np.zeros((4, 6, 3), np.float32)


def sony_raw(path, size=1000, table=(4, -5, 6, 7, -8)):
    """The smallest file laid out like a Sony raw: names, a lens table, and `size` bytes of sensor data."""
    def directory(start, *tags):
        """tags: (number, type, bytes). Values that do not fit in four bytes follow the directory."""
        after, entries, values = start + 2 + 12 * len(tags) + 4, b"", b""
        for number, kind, data in tags:
            count = len(data) // {2: 1, 4: 4, 8: 2}[kind]
            field = data.ljust(4, b"\0") if len(data) <= 4 else struct.pack("<I", after + len(values))
            values += data if len(data) > 4 else b""
            entries += struct.pack("<HHI", number, kind, count) + field
        return struct.pack("<H", len(tags)) + entries + bytes(4) + values

    main = directory(8, (271, 2, b"SONY\0"), (272, 2, b"ILCE-7RM3\0"), (330, 4, struct.pack("<I", 200)))
    sensor = directory(200, (273, 4, struct.pack("<I", 400)), (279, 4, struct.pack("<I", size)),
                       (FRINGE_TABLE, 8, struct.pack(f"<{len(table)}h", *table)))
    with open(path, "wb") as file:
        file.write((struct.pack("<2sHI", b"II", 42, 8) + main).ljust(200, b"\0"))
        file.write(sensor.ljust(200, b"\0") + bytes(size))
    return path


class CommandLineTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = folder.name
        self.results = os.path.join(self.folder, "results")

    def photo(self, *parts):
        path = os.path.join(self.folder, *parts)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        return sony_raw(path)

    def run_command(self, *arguments, **patches):
        """Returns (exit code, printed text, printed problems)."""
        output, errors = io.StringIO(), io.StringIO()
        with (mock.patch.multiple(cli, **{"render": mock.Mock(return_value=PICTURE), **patches}),
              contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors)):
            code = cli.main([*arguments, "-o", self.results])
        return code, output.getvalue(), errors.getvalue()

    def test_never_replaces_a_file(self):
        photo = self.photo("day 1", "DSC1.ARW")
        self.run_command("render", photo)
        edited = os.path.join(self.results, "DSC1-hncs-x2d.jpg")
        with open(edited, "wb") as file:
            file.write(b"hours of work")
        self.run_command("render", photo, self.photo("day 2", "DSC1.ARW"))
        self.assertEqual(sorted(os.listdir(self.results)),
                         ["DSC1-hncs-x2d-2.jpg", "DSC1-hncs-x2d-3.jpg", "DSC1-hncs-x2d.jpg"])
        with open(edited, "rb") as file:
            self.assertEqual(file.read(), b"hours of work")

    def test_a_folder_means_the_raw_photos_in_it(self):
        for name in ("B.arw", "A.ARW", "A.JPG", "._A.ARW", "notes.txt"):
            self.photo("trip", name)
        code, output, _ = self.run_command("render", os.path.join(self.folder, "trip"))
        self.assertEqual(code, 0)
        self.assertEqual([os.path.basename(line) for line in output.splitlines()],
                         ["A-hncs-x2d.jpg", "B-hncs-x2d.jpg"])
        os.mkdir(os.path.join(self.folder, "empty"))
        self.assertIn("no raw photos", self.run_command("render", os.path.join(self.folder, "empty"))[2])

    def test_names_every_photo_that_failed_and_carries_on(self):
        photos = [self.photo(name) for name in ("bad.ARW", "good.ARW")]
        render = mock.Mock(side_effect=[camera.OpenHNCSError("This raw photo is damaged."), PICTURE])
        code, output, errors = self.run_command("render", *photos, os.path.join(self.folder, "gone.ARW"),
                                                render=lambda path, *rest: raw.render(path) if "gone" in path else render())
        self.assertEqual(code, 1)
        self.assertIn("good-hncs-x2d.jpg", output)
        self.assertIn("bad.ARW: This raw photo is damaged.", errors)
        self.assertIn("gone.ARW: No such file", errors)

    def test_a_stopped_or_failed_save_leaves_nothing_behind(self):
        for problem, message in ((KeyboardInterrupt, "stopped"), (OSError(28, "No space left"), "Is the drive full")):
            for option, writer in (((), (Image.Image, "save")), (("--tiff",), (raw.tifffile, "imwrite"))):
                def write_a_bit(*arguments, **_):
                    target = next(value for value in arguments if isinstance(value, str))
                    with open(target, "wb") as file:
                        file.write(b"half a pho")
                    raise problem
                with self.subTest(message, option=option), mock.patch.object(*writer, write_a_bit):
                    code, _, errors = self.run_command("render", self.photo("DSC1.ARW"), *option)
                    self.assertNotEqual(code, 0)
                    self.assertIn(message, errors)
                    self.assertEqual(os.listdir(self.results), [])

    def test_an_incomplete_copy_is_refused(self):
        photo = self.photo("DSC1.ARW")
        fakes.install(self.folder)
        with (mock.patch.object(camera, "PROFILE_FOLDERS", [self.folder]),
              mock.patch.object(raw, "decode", return_value=(PICTURE, np.array([2.0, 1.0, 1.5])))):
            self.assertEqual(raw.render(photo).shape, PICTURE.shape)
            os.truncate(photo, os.path.getsize(photo) - 1)
            with self.assertRaisesRegex(camera.OpenHNCSError, "Copy it from the memory card again"):
                raw.render(photo)

    def test_reads_what_the_camera_noted_about_the_lens(self):
        self.assertEqual(camera.sensor_tags(self.photo("DSC1.ARW"))[FRINGE_TABLE].tolist(), [4, -5, 6, 7, -8])
        other = os.path.join(self.folder, "photo.RAF")
        with open(other, "wb") as file:
            file.write(b"FUJIFILM, which is not laid out like a TIFF")
        self.assertEqual(camera.sensor_tags(other), {})

    def test_common_slips_get_a_helpful_answer(self):
        jpeg = os.path.join(self.folder, "photo.JPG")
        Image.new("RGB", (8, 8)).save(jpeg)
        for arguments, answer in (
                (["install", jpeg], "This is a JPEG"),
                (["install", self.folder], "Choose one raw photo in it"),
                (["install", "missing.ARW"], "no file missing.ARW"),
                (["install", "Foo Bar"], 'no calibration for "Foo Bar"')):
            fakes.install(self.folder)
            with self.subTest(answer), mock.patch.object(camera, "PROFILE_FOLDERS", [self.folder]):
                code, _, errors = self.run_command(*arguments)
                self.assertEqual(code, 1)
                self.assertIn(answer, errors)
        self.results = os.path.join(self.folder, "result.jpg")
        self.assertIn("-o takes a folder", self.run_command("render", self.photo("DSC1.ARW"))[2])

    def test_install_writes_both_looks(self):
        fakes.install(self.folder)
        with mock.patch.object(camera, "PROFILE_FOLDERS", [self.folder]):
            code, output, _ = self.run_command("install", self.photo("DSC1.ARW"))
        self.assertEqual(code, 0)
        names = [read_dcp(os.path.join(self.results, name))["ProfileName"] for name in sorted(os.listdir(self.results))]
        self.assertEqual(names, ["OpenHNCS X1D", "OpenHNCS X2D II"])
        self.assertIn(self.results, output)


if __name__ == "__main__":
    unittest.main()
