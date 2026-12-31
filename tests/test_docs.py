import os
import re
import shlex
import unittest

from openhncs.cli import _parser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGES = ("README.md", "docs/guide.md", "skills/openhncs/SKILL.md")


def read(page):
    with open(os.path.join(ROOT, page), encoding="utf-8") as file:
        return file.read()


class DocumentationTest(unittest.TestCase):
    def test_every_command_and_option_works(self):
        for page in PAGES:
            text = read(page)
            commands = re.findall(r"^\s*uvx --from \S+ openhncs (.+)$", text, re.M)
            options = re.findall(r"^\| `(--?\w+[^`]*)`", text, re.M)
            self.assertGreaterEqual(len(commands), 2, page)
            for command in [*commands, *(f"render {option}" for option in options)]:
                with self.subTest(command, page=page):
                    _parser().parse_args(shlex.split(re.sub(r"\[.*\]", "", command)) + ["photo.ARW"] * ("photo" not in command.lower()))

    def test_the_skill_follows_the_agent_skills_standard(self):
        header, body = re.match(r"---\n(.*?)\n---\n(.*)", read("skills/openhncs/SKILL.md"), re.S).groups()
        fields = dict(line.split(": ", 1) for line in header.splitlines())
        self.assertEqual(fields["name"], "openhncs")  # must equal the folder name
        self.assertLessEqual(len(fields["description"]), 1024)
        self.assertLess(len(body.splitlines()), 500)


if __name__ == "__main__":
    unittest.main()
