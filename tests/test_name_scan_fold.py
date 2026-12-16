"""Reader preflight folding with an invented author and fake readers."""

import unittest
from unittest import mock

from career_track_record import panel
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

    def refused(self, *args, **kwargs):
        result = self.scan(*args, **kwargs)
        code = result.exit_code
        self.assertEqual(code, 2, "name match did not refuse")
        self.assertTrue(result.text == "", "refusal printed output")
        self.assertTrue(result.error == "name scan failed: draft.txt line 2: "
                        "the author name or a variant appears there",
                        "refusal exposed text or gave the wrong location")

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
            with mock.patch.object(panel.harness, "text_of", return_value=data):
                result = self.scan("the team")
            code = result.exit_code
            self.assertEqual(code, 2, "invalid bytes did not refuse")
            self.assertTrue(result.error == "name scan failed: posting.txt is not valid UTF-8",
                            "wrong invalid encoding refusal")


if __name__ == "__main__":
    unittest.main()
