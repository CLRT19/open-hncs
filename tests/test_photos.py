import glob
import os
import unittest

from PIL import Image, features

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMAGES = os.path.join(ROOT, "docs", "images")


def read(*path):
    with open(os.path.join(ROOT, *path), encoding="utf-8") as file:
        return file.read()


class PhotosTest(unittest.TestCase):
    def setUp(self):
        self.photos = [name for name in os.listdir(IMAGES) if name.endswith(".jpg")]

    def test_every_photo_is_shown_and_credited(self):
        shown = read("README.md") + "".join(read("docs", page).replace("images/", "docs/images/")
                                            for page in ("science.md", "how-we-made-it.md"))
        for name in self.photos:
            with self.subTest(name):
                self.assertTrue(f"docs/images/{name}" in shown, "not shown anywhere")
                self.assertIn(f"(images/{name})", read("docs", "photos.md"))

    def test_no_photo_reveals_where_it_was_taken(self):
        for path in glob.glob(os.path.join(IMAGES, "*.jpg")) + glob.glob(os.path.join(IMAGES, "large", "*")):
            if path.endswith(".avif") and not features.check("avif"):
                continue  # Pillow reads AVIF since version 11.3
            with self.subTest(path), Image.open(path) as photo:
                self.assertFalse(photo.getexif())
                self.assertNotIn("xmp", photo.info)


if __name__ == "__main__":
    unittest.main()
