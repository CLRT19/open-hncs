import html
import os
import re
import shlex
import unittest

from openhncs.cli import _parser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, "docs")
GUIDES = ("guide", "how-it-works", "accuracy", "science", "how-we-made-it", "film", "contribute", "contribute-zh", "photos")


def read(*path):
    with open(os.path.join(DOCS, *path), encoding="utf-8") as file:
        return file.read()


@unittest.skipUnless(os.path.isdir(os.path.join(DOCS, "fonts")), "the downloaded archive leaves the website's pictures out")
class WebsiteTest(unittest.TestCase):
    def setUp(self):
        self.home, self.frame = read("index.html"), read("_layouts", "site.html")

    def test_every_command_works(self):
        commands = [html.unescape(re.sub(r"<[^>]+>", "", code)) for code in re.findall(r"<pre><code>(.*?)</code>", self.home)]
        self.assertEqual(len(commands), 3)
        for command in commands:
            with self.subTest(command):
                self.assertIn(re.sub(r"\s*photo\.ARW$", "", command), read("guide.md"))
                if " openhncs " in command:
                    _parser().parse_args(shlex.split(command.split(" openhncs ", 1)[1]))

    def test_every_link_leads_somewhere(self):
        links = set(re.findall(r'(?:href|src|srcset|poster)="([^"{]+)"', self.home + self.frame))
        for link in sorted(links):
            page, _, section = link.partition("#")
            with self.subTest(link):
                if page.startswith("https://"):
                    continue
                if section and page in ("", "./"):
                    self.assertIn(f'id="{section}"', self.home + self.frame)
                elif page.endswith(".html"):
                    self.assertIn(page.removesuffix(".html"), GUIDES)
                elif page != "./":
                    self.assertTrue(os.path.isfile(os.path.join(DOCS, page)))

    def test_every_large_photo_is_used(self):
        for name in os.listdir(os.path.join(DOCS, "images", "large")):
            with self.subTest(name):
                self.assertIn(f"images/large/{name}", self.home + self.frame)

    def test_every_photo_is_credited(self):
        table = read("photos.md")
        captions = re.findall(r'<h3>([^<]+)</h3>\s*<p class="small">(.*?)</p>', self.home)
        self.assertEqual(len(captions), 7)
        for title, credit in captions:
            row = next(line for line in table.splitlines() if line.startswith(f"| {title} |"))
            with self.subTest(title):
                for part in re.findall(r'href="([^"]+)"', credit) or ["| This project |"]:  # no link: it must be ours
                    self.assertIn(part, row)

    def test_every_page_describes_itself(self):
        config = read("_config.yml")
        for name in GUIDES:
            self.assertRegex(config, rf'path: {name}\.md }}\n    values: {{ (lang: \S+, )?description: "')

    def test_it_never_pretends_to_be_hasselblad(self):
        first_screen = self.home.split("</section>")[0]
        for text in (self.home.split("---")[1], first_screen, self.frame):
            self.assertRegex(text, "[Ii]ndependent.*not made by Hasselblad")


if __name__ == "__main__":
    unittest.main()
