"""Rows of the same specs that run through the application commands, record --ingest, change-page and
polish. All data is invented."""

import os
import sys
import unittest
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

from career_track_record import claims, tables  # noqa: E402
from tests.test_storage import PAGE, StorageCase  # noqa: E402

ANSWERS = "sources/answers/2026-12-22-example.md"
COUNTED = "Counted 900 shelves each week."
OWN = "your own words: "


class OnYourWord(StorageCase):
    def application(self, rows):
        app = self.started()
        self.write("record/record/unused.txt", "")
        listing = Path(self.dir, "record", "record", "claims.csv")
        listing.write_bytes(tables.data(list(claims.LAYOUT_COLUMNS), rows))
        return app

    def rows(self):
        return [["approved", "Stock Lead, Example Grocers | 2020 – 2024", "sources/cv.txt",
                 "Stock Lead, Example Grocers (2020 - 2024)", "", "", "", "", ""],
                ["approved", COUNTED, "", "", "", "", "",
                 OWN + COUNTED, ANSWERS]]

    def test_finish_version_and_build_count_lines_on_your_word(self):
        app = self.application(self.rows())
        source = self.write("resume-in.md", PAGE)
        code, out, err = self.run_cli("version", app, "resume", "--from", source,
                                      "--change", "a change")
        self.assertTrue((code) == (0), "the two values differ")
        number = PAGE.split("\n").index("- " + COUNTED) + 1
        want = ("on your word, with no document: 1 line (%d), 1 with a figure (%d)"
                % (number, number))
        self.assertTrue(want in out.splitlines(), "not as expected")
        code, out, err = self.run_cli("finish", app, "--no-letter")
        self.assertTrue((code) == (0), "the two values differ")
        lines = out.splitlines()
        self.assertTrue("resume v2: " + want in lines or "resume v1: " + want in lines, "not as expected")
        self.assertTrue(out.index("on your word") < out.index("Each Markdown file matches"), "not as expected")
        for name in os.listdir(os.path.join(app, "final")):
            data = Path(app, "final", name).read_bytes()
            self.assertTrue(b"own words" not in data and b"answers" not in data, "not as expected")

    def test_a_line_only_in_an_answers_file_is_offered_as_a_statement(self):
        app = self.application(self.rows()[:1])
        line = "Sorted the example crates by hand."
        self.write("record/" + ANSWERS, line + "\n")
        source = self.write("resume-in.md", PAGE.replace(COUNTED, line))
        code, out, err = self.run_cli("version", app, "resume", "--from", source,
                                      "--change", "a change")
        self.assertTrue((code) == (0), "the two values differ")
        names = [n for n in os.listdir(app) if "proposals" in n]
        text = "".join(Path(app, n).read_text(encoding="utf-8") for n in sorted(names))
        self.assertTrue("proposed\t%s\nstatement\t%s\t%s\n" % (line, line, ANSWERS)
                        in text, "not as expected")
        self.assertTrue("  1 line rests on a file under sources/answers/: add its label to each "
                        "statement line in " in out, "not as expected")


class PolishLock(unittest.TestCase):
    """K43: a lock covers the statement line; an entry without one hashes as before."""

    def test_k43_a_changed_label_changes_the_entry(self):
        from career_track_record import polish
        head = b"approved\tPython, SQL\n"
        line = b"statement\t%s: Python, SQL\tsources/answers/a.md\n"
        own = polish._claim_rows("c.txt", head + line % b"your own words")
        other = polish._claim_rows("c.txt", head + line % b"confirmed wording")
        self.assertTrue(len(own) == 1 and own != other, "the label is not covered")


if __name__ == "__main__":
    unittest.main()