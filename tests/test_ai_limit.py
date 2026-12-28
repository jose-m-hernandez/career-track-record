"""`start` asks whether the employer limits AI drafting, and the walk skill has the app ask,
save the answer and leave the wording to the person (DEV-20261222-106). All data is invented.

The skill test reads the text only: whether an AI app obeys it is not tested here."""

import contextlib
import io
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from career_track_record import cli  # noqa: E402

LINE = ("AI drafting: nothing to type here. Before anything is drafted, check: does this "
        "employer limit the use of AI in writing an application? Then tell your AI app the "
        "answer. If yes, or you are not sure, you write the lines and your AI app only orders, "
        "cuts and checks them. track-record cannot tell who wrote a line.")
RESUME = """Avery Quintal
Contact: avery.quintal@example.com

EXPERIENCE
- Counted 900 shelves each week.
"""
POSTING = """Inventory Analyst at Quillmark Foods
- Count stock each week
"""
LIMIT = "Please do not use AI tools to write your application.\n"


class StartAsks(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="ctr-ai-limit-")
        self.addCleanup(shutil.rmtree, self.dir, True)

    def write(self, name, text):
        path = os.path.join(self.dir, name)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)
        return path

    def start(self, posting, record="record"):
        """(exit status, stdout, stderr, record folder) of one start."""
        folder = os.path.join(self.dir, record)
        env = {"CTR_CONFIG_DIR": os.path.join(self.dir, "config-" + record)}
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = cli.main(["start", "--resume", self.write("cv.txt", RESUME), "--posting",
                             self.write("posting.txt", posting), "--folder", folder], env)
        return code, out.getvalue(), err.getvalue(), folder

    def assert_asked_once_before_next(self, out):
        lines = out.split("\n")
        self.assertEqual(lines.count(LINE), 1, out)
        self.assertTrue(lines[lines.index(LINE) + 1].startswith("Next: "), out)

    def test_start_asks(self):
        code, out, err, _ = self.start(POSTING)
        self.assertEqual(code, 0, out + err)
        self.assert_asked_once_before_next(out)

    def test_same_for_a_limit(self):
        silent = self.start(POSTING, "silent")
        limited = self.start(POSTING + LIMIT, "limited")
        self.assertEqual((silent[0], limited[0]), (0, 0), silent[2] + limited[2])
        self.assert_asked_once_before_next(limited[1])
        self.assertEqual(limited[1].replace(limited[3], "RECORD"),
                         silent[1].replace(silent[3], "RECORD"))

    def test_refused_start(self):
        code, out, err, folder = self.start("Inventory Analyst\n- Count stock each week\n")
        self.assertEqual(code, 2, out + err)
        self.assertNotIn("AI drafting", out + err)
        self.assertFalse(os.path.exists(os.path.join(folder, "applications")))
        # The control: the same folder, a start that is not refused, is asked.
        code, out, err, _ = self.start(POSTING)
        self.assertEqual(code, 0, out + err)
        self.assert_asked_once_before_next(out)

    def test_nothing_saved(self):
        code, out, err, folder = self.start(POSTING)
        self.assertEqual(code, 0, out + err)
        self.assert_asked_once_before_next(out)
        names = [name for _, _, files in os.walk(folder) for name in files]
        self.assertIn("posting.md", names)
        self.assertNotIn("ai-limit.md", names)


class SkillWords(unittest.TestCase):
    def test_skill_words(self):
        with open(os.path.join(ROOT, "skills", "walk-the-method", "SKILL.md"),
                  encoding="utf-8") as handle:
            text = handle.read()
        before = text[text.index("## Before stage 1"):text.index("## Stage 1. ")]
        for words in ('"Does this employer limit the use of AI in writing your application?"',
                      "`ai-limit.md`", "put their lines in order, cut whole lines"):
            self.assertIn(words, before)
        row = [line for line in text.split("\n") if line.startswith("| 3.2 |")]
        self.assertEqual(len(row), 1)
        self.assertIn("If it does, the person writes the lines, whatever `ai-limit.md` says: "
                      "write that on the walk log, show the person the sentence, and follow item "
                      '3 of "Before stage 1".', row[0])


if __name__ == "__main__":
    unittest.main()
