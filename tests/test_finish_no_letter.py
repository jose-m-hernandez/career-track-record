"""`finish --no-letter` (docs/specs/storage.md section 3): the résumé files only, and the run
says so. Without the option a missing, empty or unapproved letter still stops the run. Also: a
refused name, section heading or contact line is reported by the commands that report a refused
line of the body. All data is invented. Assertions follow the hygiene rule (ci/hygiene.py): a
boolean and a fixed message."""

import os
import sys
import unittest
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

from career_track_record import claims, tables  # noqa: E402
from tests.test_storage import PAGE, POSTING, RESUME, StorageCase  # noqa: E402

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


class RefusedHeaderLines(StorageCase):
    """A name, section heading or contact line that is, as a whole line, a refused sentence is
    reported by every command that reports a refused line of the body (storage spec, section 2,
    revision 17), though none of the three is read for a yes. build's case is in test_build.py.
    Each command runs first without the refusal, as its control."""

    # The contact line of PAGE and of the v1 that start makes from RESUME: line 2 of both.
    CONTACT = "avery.quintal@example.com · +1 555 0142"
    PASSED = "every line it reads is approved"
    COUNTED = "1 line not approved"

    application = FinishNoLetter.application
    add = FinishNoLetter.add
    final = FinishNoLetter.final

    def refuse(self, sentence):
        listing = Path(self.dir, "record", "record", "claims.csv")
        header, rows = tables.read(str(listing))
        listing.write_bytes(tables.data(header, rows + [["refused", sentence, "", "", "", "",
                                                         ""]]))

    def said(self, *args):
        code, out, _err = self.run_cli(*args)
        return code, out

    def test_finish_reports_a_refused_contact_line(self):
        app = self.application()
        code, out = self.said("finish", app, "--no-letter")
        self.assertEqual(code, 0, "the control did not exit 0")
        self.refuse(self.CONTACT)
        code, out = self.said("finish", app, "--no-letter")
        self.assertEqual(code, 1, "finish did not exit 1")
        self.assertTrue("resume v2 line 2 is not approved (refused, entry #" in out,
                        "finish did not report the contact line")

    def finish_refuses(self, sentence, number):
        app = self.application()
        self.refuse(sentence)
        code, out = self.said("finish", app, "--no-letter")
        self.assertEqual(code, 1, "finish did not exit 1")
        self.assertTrue("resume v2 line %d is not approved (refused, entry #" % number in out,
                        "finish did not report the line")
        self.assertTrue(self.final(app) == [], "finish made files")

    def test_finish_reports_a_refused_name(self):
        self.finish_refuses("Avery Quintal", 1)

    def test_finish_reports_a_refused_heading(self):
        self.finish_refuses("Experience", 4)

    def test_version_and_take_back_report_a_refused_contact_line(self):
        app = self.application()
        source = self.write("again.md", PAGE)
        runs = (("version", app, "resume", "--from", source, "--change", "again"),
                ("take-back", app, source, "--document", "resume"))
        for args in runs:
            code, out = self.said(*args)
            self.assertTrue(code == 0 and self.PASSED in out, "the control did not pass")
        self.refuse(self.CONTACT)
        for args in runs:
            code, out = self.said(*args)
            self.assertEqual(code, 0, "the command did not exit 0")
            self.assertTrue("  line 2 (refused, entry #" in out and self.COUNTED in out,
                            "the contact line was not reported")

    def test_status_and_report_count_a_refused_contact_line(self):
        app = self.application()

        def pages(name):
            code, out = self.said("status", app)
            self.assertEqual(code, 0, "status did not exit 0")
            page = os.path.join(self.dir, name)
            code, _out = self.said("report", app, "--html", "--out", page)
            self.assertEqual(code, 0, "report did not exit 0")
            return out, Path(page).read_text(encoding="utf-8")

        for shown in pages("before.html"):
            self.assertTrue(self.PASSED in shown and self.COUNTED not in shown,
                            "the control did not pass")
        self.refuse(self.CONTACT)
        for shown in pages("after.html"):
            self.assertTrue(self.COUNTED in shown, "the contact line was not counted")

    def test_start_lists_a_refused_contact_line(self):
        self.application()  # the record folder and its approved list
        args = ("start", "--resume", self.write("cv.txt", RESUME), "--posting",
                self.write("posting.txt", POSTING), "--folder", os.path.join(self.dir, "record"))
        listed = "    line 2: " + self.CONTACT
        code, out = self.said(*args)
        self.assertTrue(code == 0 and listed not in out, "the control lists the contact line")
        self.refuse(self.CONTACT)
        code, out = self.said(*args)
        self.assertEqual(code, 0, "start did not exit 0")
        self.assertTrue(listed in out, "start did not list the contact line")


if __name__ == "__main__":
    unittest.main()
