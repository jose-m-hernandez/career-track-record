"""Tests that the sample tone pack in examples/tone/ loads and works with `tone --rules`. All data
here is invented."""

import os
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from tests.support.cli import run_cli  # noqa: E402

PACK = os.path.join(ROOT, "examples", "tone", "general-writing.json")


class ToneExampleCase(unittest.TestCase):
    """`tone` tests every rule of a pack against its own examples before it reads a file."""

    def check(self, text):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "copy.txt").write_text(text, encoding="utf-8")
            return run_cli(("tone", "--rules", PACK, "copy.txt"), cwd=folder)

    def test_the_pack_loads_and_passes_plain_copy(self):
        code, out, err = self.check("I rewrote the returns form and halved the queue.\n")
        self.assertEqual(code, 0, "the pack did not load or flagged plain copy")
        self.assertTrue("copy.txt: clean" in out and err == "", "plain copy was not clean")

    def test_an_error_rule_of_the_pack_fails_the_run(self):
        code, out, _err = self.check("It is worth noting that the queue fell.\n")
        self.assertEqual(code, 1, "an error rule did not fail the run")
        self.assertTrue("error worth-noting" in out, "the finding did not name its rule")

    def pairs(self, name):
        text = Path(ROOT, "examples", "tone", name).read_text(encoding="utf-8")
        return [line for line in text.splitlines() if line]

    def test_every_before_line_is_flagged_and_every_after_line_is_clean(self):
        before, after = self.pairs("before.txt"), self.pairs("after.txt")
        self.assertTrue(len(before) == len(after), "the two files do not pair up")
        self.assertTrue(len(before) > 0, "there are no pairs")
        for line in before:
            code, out, _err = self.check(line + "\n")
            self.assertTrue(code in (0, 1) and "copy.txt:1: " in out, "a before line was not flagged")
        for line in after:
            code, out, _err = self.check(line + "\n")
            self.assertEqual(code, 0, "an after line failed the run")
            self.assertTrue("copy.txt: clean" in out, "an after line was flagged")


if __name__ == "__main__":
    unittest.main()
