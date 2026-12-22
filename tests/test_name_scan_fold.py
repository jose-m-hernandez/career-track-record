"""Reader preflight folding with an invented author and fake readers."""

import os
import unittest
from unittest import mock

from career_track_record import barred, panel
from tests import test_panel
from tests.test_reader_program import track


class NameScanTests(unittest.TestCase):
    def freeze(self, text):
        setup = test_panel.Setup(self, version="draft.txt")
        setup.write("draft.txt", "Draft line\nby " + text + "\n")
        code = setup.freeze().exit_code
        self.assertEqual(code, 0, "panel plan did not freeze")
        return setup.plan_path

    def scan(self, text, author="Ada Quill", variants=()):
        return panel.run(self.freeze(text), author=author, author_variants=variants)

    def refused(self, *args, line=2, **kwargs):
        result = self.scan(*args, **kwargs)
        code = result.exit_code
        self.assertEqual(code, 2, "name match did not refuse")
        self.assertTrue(result.text == "", "refusal printed output")
        self.assertTrue(result.error == "name scan failed: draft.txt line %d: "
                        "the author name or a variant appears there" % line,
                        "refusal exposed text or gave the wrong location")

    def passed(self, text):
        result = self.scan(text)
        code = result.exit_code
        self.assertEqual(code, 0, "unrelated text refused")
        self.assertTrue("name scan: passed" in result.text, "scan did not run")

    def pair(self, text, line=2):
        """Refuse the name and pass the same text with Quail for Quill, in one run."""
        self.refused(text, line=line)
        self.passed(text.replace("ill", "ail"))

    def test_eight_forms(self):
        for index, text in enumerate(("Ada Qu\u00adill", "Ada Qu\u200bill", "Ada\nQuill",
                                      "Ada  Quill", "Ada\u00a0Quill", "Ad-\na Quill",
                                      "Ada Qu-\nill", "Ａｄａ Ｑｕｉｌｌ", "Àda Quíll")):
            with self.subTest(case=index):
                self.refused(text)

    def test_controls(self):
        for text in ("Ada Quill", "ADA QUILL", "Ada Quillen"):
            self.refused(text)
        self.refused("A. Quill", variants=("A. Quill",))
        self.refused("Quill", variants=("Quill",))
        for text in ("the team", "Ada Lovelace", "Quill", "Quillen"):
            result = self.scan(text, variants=("A. Quill",))
            code = result.exit_code
            self.assertEqual(code, 0, "unrelated text refused")
            self.assertTrue("name scan: passed" in result.text, "scan did not run")

    def test_fold_supplied_names(self):
        code, out, err = track("panel", "run", self.freeze("Ada Quill"),
                               "--author", "Ada\u00a0Quill")
        self.assertEqual(code, 2, "command-line name was not folded")
        self.assertTrue(out == "" and err == "cannot run: name scan failed: draft.txt line 2: "
                        "the author name or a variant appears there\n",
                        "wrong command-line refusal")
        self.refused("A. Quill", variants=("A.\u00a0Quíll",))

    def test_invalid_utf8(self):
        for data in (b"bad\xff", "Àda Quíll".encode() + b"\xff"):
            with mock.patch.object(panel.harness, "verified_text_of", return_value=data):
                result = self.scan("the team")
            code = result.exit_code
            self.assertEqual(code, 2, "invalid bytes did not refuse")
            self.assertTrue(result.error == "name scan failed: posting.txt is not valid UTF-8",
                            "wrong invalid encoding refusal")


    def test_soft_hyphen_at_line_end(self):
        for text in ("Ada Qu\u00ad\nill", "Ada Qu\u00ad  \nill", "Ada Qu\u00ad\t\r\nill",
                     "Ada Qu\u00ad\rill"):
            with self.subTest(text=text):
                self.pair(text)

    def test_hyphens_at_line_end(self):
        for text in ("Ada Qu\u2010\nill", "Ada Qu\u2011\nill", "Ada Qu\u2010 \r\nill",
                     "Ad\u2011\na Quill"):
            with self.subTest(text=text):
                self.pair(text)

    def test_control_characters(self):
        for text in ("Ada Qu\x00ill", "Ada Qu\x08ill", "Ada Qu\x1bill", "Ada Qu\x7fill",
                     "Ada Qu\x00\x08ill", "\x00Ada Quill", "Ada\tQuill"):
            with self.subTest(text=text):
                self.pair(text)

    def test_line_numbers_follow_splitlines(self):
        for mark in ("\x0b", "\x0c", "\x1c", "\x1d", "\x1e", "\x85", "\u2028", "\u2029"):
            text = "the team" + mark + "and" + mark + "Ada Quill"
            whole = "Draft line\nby " + text + "\n"
            line = next(number for number, part in enumerate(whole.splitlines(), 1)
                        if "Quill" in part)
            with self.subTest(mark=mark):
                self.assertTrue(line == 4, "splitlines did not break here")
                self.pair(text, line=line)

    def test_marker_never_shown(self):
        marker = "zq-marker-7f3a"
        for text in ("Ada Qu\u00ad\nill " + marker, marker + " Ada Qu\x00ill",
                     marker + "\x85Ada Qu\u2011\nill"):
            with self.subTest(text=text):
                result = self.scan(text)
                code = result.exit_code
                self.assertEqual(code, 2, "name match did not refuse")
                self.assertTrue(marker not in result.text + result.error, "refusal showed text")

    def test_crash_and_odd_name_deny(self):
        plan = self.freeze("the team")
        folder = os.path.dirname(plan)
        before = sorted(os.listdir(folder))
        with mock.patch.object(barred, "_name_forms", side_effect=RuntimeError("crash")):
            with self.assertRaises(RuntimeError):
                panel.run(plan, author="Ada Quill")
        result = panel.run(plan, author=chr(0) + chr(0x200B))
        self.assertTrue((result.exit_code, result.error) == (2, "no author given"),
                        "a name the scan reads as empty did not refuse")
        self.assertTrue(sorted(os.listdir(folder)) == before, "a denied scan wrote files")
        code = panel.run(plan, author="Ada Quill").exit_code
        self.assertEqual(code, 0, "the same plan did not pass with a usable name")

    def test_known_limits(self):
        # Known limit: a wrap whose next line starts with a space, or a hyphen inside a line.
        for text in ("Ada Qu\u00ad\n ill", "Ada Qu\u2010ill", "Ada Qu\u00ad.\nill"):
            with self.subTest(text=text):
                self.passed(text)
        self.refused("Ada Qu\u00ad\n ill", variants=("Qu ill",))


if __name__ == "__main__":
    unittest.main()
