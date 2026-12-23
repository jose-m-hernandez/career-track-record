"""`finish --no-letter` (docs/specs/storage.md section 3): the résumé files only, and the run
says so. Without the option a missing, empty or unapproved letter still stops the run. All
data is invented. Assertions follow the hygiene rule (ci/hygiene.py): a boolean and a fixed
message."""

import os
import sys
import unittest
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

from career_track_record import claims, tables  # noqa: E402
from tests.test_storage import PAGE, StorageCase  # noqa: E402

BODY = ["I admire Example Foods.", "Counted 900 shelves each week.",
        "I would count every aisle.", "Thank you for reading."]
LETTER = PAGE.split("\n## ")[0].rstrip() + "\n\n" + "\n\n".join(BODY) + "\n"
SAYS = "letter: none, by --no-letter\n"
REFUSED = "Not finished: fix these first"


class FinishNoLetter(StorageCase):
    def application(self):
        """A started application whose résumé is approved; no letter version yet."""
        app = self.started()
        listing = Path(self.dir, "record", "record", "claims.csv")
        rows = [["approved", "Stock Lead, Example Grocers | 2020 – 2024", "sources/cv.txt",
                 "Stock Lead, Example Grocers (2020 - 2024)", "", "", ""],
                ["approved", "Counted 900 shelves each week.", "sources/cv.txt",
                 "Counted 900 shelves each week.", "", "", ""]] + [
            ["approved", line, "", "", "", "", ""] for line in BODY if line != BODY[1]]
        listing.write_bytes(tables.data(list(claims.LIST_COLUMNS), rows))
        self.add(app, "resume", PAGE)
        return app

    def add(self, app, document, text):
        source = self.write(document + "-in.md", text)
        code, _out, _err = self.run_cli("version", app, document, "--from", source,
                                        "--change", "a change")
        self.assertEqual(code, 0, "version did not exit 0")

    def final(self, app):
        folder = os.path.join(app, "final")
        return sorted(os.listdir(folder)) if os.path.isdir(folder) else []

    def kinds(self, app):
        """The (document, extension) of each file in final/."""
        return sorted((name.split("-")[2], os.path.splitext(name)[1]) for name in self.final(app))

    def refused(self, app, words):
        """Whether a plain finish exits 1, names ``words`` and makes no file."""
        code, out, _err = self.run_cli("finish", app)
        return (code == 1 and out.startswith(REFUSED) and words in out and SAYS not in out
                and self.final(app) == [])

    def test_resume_only_finishes(self):
        app = self.application()
        code, out, err = self.run_cli("finish", app, "--no-letter")
        self.assertEqual(code, 0, "finish did not exit 0")
        self.assertTrue(err == "", "finish wrote to standard error")
        self.assertTrue(out.startswith(SAYS), "the run does not say there is no letter")
        self.assertTrue(self.kinds(app) == [("Resume", ".md"), ("Resume", ".pdf")],
                        "the files are not the résumé's two")
        header, rows = tables.read(os.path.join(app, "versions.csv"))
        made = [row[header.index("document")] for row in rows
                if row[header.index("event")] == "finish"]
        self.assertTrue(made == ["resume"], "the finish rows are not the résumé's one")

    def test_letter_present_behaves_as_today(self):
        app = self.application()
        self.add(app, "letter", LETTER)
        code, out, _err = self.run_cli("finish", app)
        self.assertEqual(code, 0, "finish did not exit 0")
        self.assertTrue(SAYS not in out, "the run says there is no letter")
        self.assertTrue(self.kinds(app) == [("Letter", ".md"), ("Letter", ".pdf"),
                                            ("Resume", ".md"), ("Resume", ".pdf")],
                        "the files are not both documents'")

    def test_no_letter_version_still_refuses(self):
        self.assertTrue(self.refused(self.application(), "letter: no version yet"),
                        "finish did not refuse a missing letter")

    def test_empty_letter_file_still_refuses(self):
        app = self.application()
        Path(app, "letter.md").write_bytes(b"")
        self.assertTrue(self.refused(app, "letter: no version yet"),
                        "finish did not refuse an empty letter file")

    def test_unapproved_letter_still_refuses(self):
        app = self.application()
        self.add(app, "letter", LETTER.replace("every aisle", "every shelf twice"))
        self.assertTrue(self.refused(app, "is not approved"),
                        "finish did not refuse an unapproved letter")

    def test_no_letter_does_not_read_the_letter(self):
        app = self.application()
        self.add(app, "letter", LETTER.replace("every aisle", "every shelf twice"))
        code, out, _err = self.run_cli("finish", app, "--no-letter")
        self.assertEqual(code, 0, "finish did not exit 0")
        self.assertTrue(out.startswith(SAYS), "the run does not say there is no letter")
        self.assertTrue(self.kinds(app) == [("Resume", ".md"), ("Resume", ".pdf")],
                        "a letter file was made")

    def test_no_letter_still_refuses_an_unapproved_resume(self):
        app = self.application()
        self.add(app, "resume", PAGE.replace("900", "950"))
        code, out, _err = self.run_cli("finish", app, "--no-letter")
        self.assertEqual(code, 1, "finish did not exit 1")
        self.assertTrue(out.startswith(REFUSED) and "letter:" not in out,
                        "the refusal is not about the résumé alone")
        self.assertTrue(self.final(app) == [], "finish made files")

    def test_no_letter_with_a_letter_version_is_refused(self):
        app = self.application()
        self.add(app, "letter", LETTER)
        code, _out, err = self.run_cli("finish", app, "--no-letter", "--letter-version", "v1")
        self.assertEqual(code, 2, "finish did not exit 2")
        self.assertTrue("not allowed with" in err, "the message does not say why")
        self.assertTrue(self.final(app) == [], "finish made files")

    def test_status_does_not_count_the_letter_after_no_letter(self):
        """After finish --no-letter, status does not count the letter as left."""
        app = self.application()
        code, _out, _err = self.run_cli("finish", app, "--no-letter")
        self.assertEqual(code, 0, "finish did not exit 0")
        code, out, _err = self.run_cli("status", app)
        self.assertEqual(code, 0, "status did not exit 0")
        self.assertTrue("no version yet" not in out, "status still lists the letter as left")
        self.assertTrue("run track-record finish when both" not in out,
                        "status still lists the files to send as left")
        self.assertTrue("Resume-" in out and ".pdf" in out,
                        "status does not name the résumé's PDF as the files to send")

    def test_a_letter_version_after_no_letter_counts_again(self):
        app = self.application()
        code, _out, _err = self.run_cli("finish", app, "--no-letter")
        self.assertEqual(code, 0, "finish did not exit 0")
        self.add(app, "letter", LETTER)
        code, out, _err = self.run_cli("status", app)
        self.assertEqual(code, 0, "status did not exit 0")
        self.assertTrue("letter lines approved" in out,
                        "status does not list the letter's lines once a letter exists")


if __name__ == "__main__":
    unittest.main()
