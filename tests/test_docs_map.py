"""Tests that the front page and the pages under it hold together: every command the program
runs has a row and an exit-code line, every guide is on the documentation page, every relative
link and anchor resolves, and what the README tells a first-time reader to run gives what it says."""

import glob
import inspect
import os
import re
import sys
import tempfile
import unittest

from tests.support.cli import run_cli_subprocess
from tests.test_doc_cites import fence_states

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from career_track_record import cli  # noqa: E402

README = os.path.join(ROOT, "README.md")
DOCS = os.path.join(ROOT, "docs")
COMMANDS = os.path.join(DOCS, "commands.md")
EXIT_CODES = os.path.join(DOCS, "exit-codes.md")
INDEX = os.path.join(DOCS, "README.md")
START = os.path.join(DOCS, "guides", "start.md")

# The commands that only group others, with the ones under them.
GROUPS = {"gather": ("inventory", "mine", "evidence", "add", "authors", "fleet"),
          "polish": ("lock", "compare"),
          "answers": ("check", "form")}

LINK = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)\)|!\[[^\]]*\]\(([^)\s]+)\)")
HEADING = re.compile(r"^#{1,6} (.*?)\s*$")


def read(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def shipped():
    """Every command a person can run: the names ``cli._main`` sends to a command, and
    ``keywords``, where every other word goes. ``--help`` alone would miss some."""
    found = set(re.findall(r'argv\[0\] == "([a-z-]+)"', inspect.getsource(cli._main)))
    found.update(cli._PLAN_COMMANDS)
    found.update(cli._APPLICATION_COMMANDS)
    found.add("keywords")
    names = []
    for name in sorted(found):
        names += ["%s %s" % (name, sub) for sub in GROUPS[name]] if name in GROUPS else [name]
    return names


def anchors(text):
    """The anchors GitHub makes of a page's headings."""
    lines = text.split("\n")
    seen, found = {}, set()
    for line, fenced in zip(lines, fence_states(lines)):
        match = HEADING.match(line)
        if fenced or not match:
            continue
        words = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", match.group(1)).lower()
        slug = re.sub(r"[^\w\- ]", "", words).replace(" ", "-")
        count = seen.get(slug, 0)
        seen[slug] = count + 1
        found.add(slug if count == 0 else "%s-%d" % (slug, count))
    return found


def broken(path):
    """The relative links of one page that lead to no file, folder or heading."""
    lines = read(path).split("\n")
    out = []
    for line, fenced in zip(lines, fence_states(lines)):
        if fenced or line.startswith("    "):
            continue
        for match in LINK.finditer(re.sub(r"`[^`]*`", "", line)):
            target = match.group(1) or match.group(2)
            if re.match(r"[a-z]+:", target):
                continue
            name, _, anchor = target.partition("#")
            place = os.path.normpath(os.path.join(os.path.dirname(path), name)) if name else path
            if not os.path.exists(place):
                out.append(target)
            elif anchor and anchor not in anchors(read(place)):
                out.append(target)
    return out


def pages():
    return (sorted(glob.glob(os.path.join(ROOT, "*.md"))) + sorted(glob.glob(os.path.join(DOCS, "*.md")))
            + sorted(glob.glob(os.path.join(DOCS, "guides", "*.md")))
            + sorted(glob.glob(os.path.join(ROOT, "skills", "*", "*.md"))))


class DocsMap(unittest.TestCase):
    def test_every_command_has_a_row_and_an_exit_code_line(self):
        names = shipped()
        self.assertTrue(len(names) > 30, "too few commands were found in the source")
        rows = re.findall(r"^\| `track-record ([^`]+)` \|", read(COMMANDS), re.MULTILINE)
        lines = re.findall(r"^- `track-record ([^`]+)`", read(EXIT_CODES), re.MULTILINE)
        with self.subTest(differ=", ".join(sorted(set(rows) ^ set(names)))):
            self.assertTrue(sorted(rows) == sorted(names),
                            "the commands page and the program do not hold the same commands")
        with self.subTest(differ=", ".join(sorted(set(rows) ^ set(lines)))):
            self.assertTrue(lines == rows, "the exit codes page and the commands page differ")

    def test_every_guide_is_on_the_documentation_page(self):
        index = read(INDEX)
        missing = [os.path.basename(p) for p in glob.glob(os.path.join(DOCS, "guides", "*.md"))
                   if "](guides/%s)" % os.path.basename(p) not in index]
        with self.subTest(missing=", ".join(missing)):
            self.assertTrue(not missing, "a guide is not linked from docs/README.md")

    def test_every_relative_link_resolves(self):
        for page in pages():
            found = broken(page)
            with self.subTest(page=os.path.relpath(page, ROOT), broken=", ".join(found)):
                self.assertTrue(not found, "a link leads to no file, folder or heading")

    def test_the_link_check_sees_a_broken_link(self):
        with tempfile.TemporaryDirectory() as folder:
            page = os.path.join(folder, "page.md")
            with open(page, "w", encoding="utf-8") as handle:
                handle.write("# A `b` c, d\n```\n# e\n```\n# A `b` c, d\n[1](#a-b-c-d) [2](#a-b-c-d-1) "
                             "[3](#e) [4](gone.md) [5](page.md#no) `[6](code.md)`\n")
            self.assertTrue(broken(page) == ["#e", "gone.md", "page.md#no"],
                            "the link check missed a broken link or refused a good one")

    def test_the_readme_and_the_start_guide_give_the_same_words_to_paste(self):
        blocks = re.findall(r"\n((?:        Follow skills/.*\n)(?:        \S.*\n)*)", read(README))
        self.assertTrue(len(blocks) == 1,
                        "the README has no one block to paste")
        self.assertTrue("\n\n" + blocks[0].replace("        ", "    ") + "\n" in read(START),
                        "the start guide does not give the README's words to paste")

    def test_the_readme_example_prints_what_the_readme_shows(self):
        section = read(README).split("## See it catch a line\n")[1].split("\n## ")[0]
        blocks = re.findall(r"(?:^    .*\n)+", section, re.MULTILINE)
        self.assertTrue(len(blocks) == 2, "the example is not one command and one answer")
        command, shown = [re.sub(r"^    ", "", b, flags=re.MULTILINE) for b in blocks]
        words = command.split()
        self.assertTrue(words[0] == "./track-record", "the example does not run the program")
        code, out, err = run_cli_subprocess(words[1:], cwd=ROOT)
        self.assertEqual(code, 1, "the example did not find the sentence")
        self.assertTrue(out.startswith(shown), "the example does not print what the README shows")


if __name__ == "__main__":
    unittest.main()
