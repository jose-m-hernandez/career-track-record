"""versions.csv in an application folder (docs/specs/storage.md section 3, last bullet):
one row for each version `start`, `version` and `take-back` add, one row for each PDF `finish`
saves, the ten columns in order, rows only added. All data is invented. Assertions follow the
hygiene rule (ci/hygiene.py): a boolean and a fixed message."""

import contextlib
import datetime
import hashlib
import io
import os
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

from career_track_record import __version__, claims, cli, storage, tables  # noqa: E402
from tests.test_storage import PAGE, StorageCase  # noqa: E402

COLUMNS = ["event", "document", "version", "parent", "day", "sha256", "posting", "tool",
           "pdf", "pdf-sha256"]
BODY = ["I admire Example Foods.", "Counted 900 shelves each week.",
        "I would count every aisle.", "Thank you for reading."]
LETTER = PAGE.split("\n## ")[0].rstrip() + "\n\n" + "\n\n".join(BODY) + "\n"
RESUME_PDF = "final/Avery-Quintal-Resume-Example-Foods-v2.pdf"
LETTER_PDF = "final/Avery-Quintal-Letter-Example-Foods-v1.pdf"


class VersionsCsv(StorageCase):
    def rows(self, app):
        header, rows = tables.read(os.path.join(app, "versions.csv"))
        self.assertTrue(header == COLUMNS, "the header is not the ten columns in order")
        return [dict(zip(header, row)) for row in rows]

    def file_bytes(self, app):
        return Path(app, "versions.csv").read_bytes()

    def add(self, app, document, text, verb="version"):
        source = self.write(document + "-in.md", text)
        if verb == "version":
            args = ("version", app, document, "--from", source, "--change", "a change")
        else:
            args = ("take-back", app, source, "--document", document)
        code, _out, _err = self.run_cli(*args)
        self.assertEqual(code, 0, "the command did not exit 0")

    def finished(self):
        app = self.started()
        listing = Path(self.dir, "record", "record", "claims.csv")
        rows = [["approved", "Stock Lead, Example Grocers | 2020 – 2024", "sources/cv.txt",
                 "Stock Lead, Example Grocers (2020 - 2024)", "", "", ""],
                ["approved", "Counted 900 shelves each week.", "sources/cv.txt",
                 "Counted 900 shelves each week.", "", "", ""]] + [
            ["approved", line, "", "", "", "", ""] for line in BODY if line != BODY[1]]
        listing.write_bytes(tables.data(list(claims.LIST_COLUMNS), rows))
        self.add(app, "resume", PAGE)
        self.add(app, "letter", LETTER)
        code, _out, _err = self.run_cli("finish", app)
        self.assertEqual(code, 0, "finish did not exit 0")
        return app

    def test_event(self):
        app = self.started()
        self.add(app, "resume", PAGE)
        self.add(app, "resume", PAGE.replace("900", "950"), verb="take-back")
        self.assertTrue([row["event"] for row in self.rows(app)]
                        == ["start", "version", "take-back"], "the events are not in order")

    def test_document(self):
        app = self.started()
        self.add(app, "resume", PAGE)
        self.add(app, "letter", LETTER)
        self.assertTrue([row["document"] for row in self.rows(app)]
                        == ["resume", "resume", "letter"], "the documents are wrong")

    def test_version(self):
        app = self.started()
        row = self.rows(app)[0]
        text = storage.versions(os.path.join(app, "resume.md"))[0][1]
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
        self.assertTrue(row["version"] == "%s/resume/v1/%s" % (os.path.basename(app),
                                                                digest[:12]),
                        "the version id is not folder, document, version and 12 digits")

    def test_parent(self):
        app = self.started()
        self.add(app, "resume", PAGE)
        self.assertTrue([row["parent"] for row in self.rows(app)] == ["none", "v1"],
                        "the parents are wrong")

    def test_day(self):
        app = self.started()
        day = self.rows(app)[0]["day"]
        self.assertTrue(day == storage.utc_day(), "the day is not the UTC day")
        self.assertTrue(re.fullmatch(r"\d{4}-\d\d-\d\d", day) is not None,
                        "the day is not yyyy-mm-dd")

    def test_day_is_the_utc_day_not_the_local_day(self):
        # 23:30 on 2026-12-17 at UTC-8 is 07:30 on 2026-12-18 in UTC.
        west = datetime.timezone(datetime.timedelta(hours=-8))
        clock = datetime.datetime(2026, 12, 17, 23, 30, tzinfo=west)
        with mock.patch.object(storage, "_now", return_value=clock):
            app = self.started()
        self.assertTrue(self.rows(app)[0]["day"] == "2026-12-18",
                        "the day is not the UTC day")

    def test_sha256(self):
        app = self.started()
        self.add(app, "resume", PAGE)
        found = storage.versions(os.path.join(app, "resume.md"))
        want = [hashlib.sha256(text.encode("utf-8")).hexdigest()
                for _ident, text, _change, _date in found]
        self.assertTrue([row["sha256"] for row in self.rows(app)] == want,
                        "a sha256 is not the full sha256 of its version's text")

    def test_posting(self):
        app = self.started()
        row = self.rows(app)[0]
        self.assertTrue(row["posting"] == "applications/%s/posting.md" % os.path.basename(app),
                        "the posting path is not from the record folder")
        self.assertTrue(os.path.isfile(os.path.join(self.dir, "record", row["posting"])),
                        "the posting path names no file")

    def test_tool(self):
        app = self.started()
        shown = io.StringIO()
        with contextlib.redirect_stdout(shown), self.assertRaises(SystemExit):
            cli.main(["--version"], self.env)
        tool = self.rows(app)[0]["tool"]
        self.assertTrue(tool == shown.getvalue().strip(), "the tool is not what --version prints")
        self.assertTrue(tool == "track-record %s" % __version__, "the tool is not name and version")

    def test_pdf(self):
        app = self.finished()
        rows = self.rows(app)
        self.assertTrue(all(row["pdf"] == "" for row in rows if row["event"] != "finish"),
                        "a row that made no PDF names one")
        paths = [row["pdf"] for row in rows if row["event"] == "finish"]
        self.assertTrue(paths == [RESUME_PDF, LETTER_PDF], "the PDF paths are wrong")
        for path in paths:
            self.assertTrue(os.path.isfile(os.path.join(app, path)), "a PDF path names no file")

    def test_pdf_sha256(self):
        app = self.finished()
        rows = self.rows(app)
        finished = [row for row in rows if row["event"] == "finish"]
        self.assertTrue(len(finished) == 2, "finish did not add one row per PDF")
        for row in finished:
            want = hashlib.sha256(Path(app, row["pdf"]).read_bytes()).hexdigest()
            self.assertTrue(row["pdf-sha256"] == want, "pdf-sha256 is not the file's sha256")
        for row in rows:
            if row["event"] != "finish":
                self.assertTrue(row["pdf-sha256"] == "", "a row that made no PDF has a hash")

    def test_finish_row_repeats_the_version_fields(self):
        app = self.finished()
        rows = self.rows(app)
        for row in rows:
            if row["event"] == "finish":
                earlier = [r for r in rows if r["event"] != "finish"
                           and r["version"] == row["version"]]
                self.assertTrue(len(earlier) == 1, "a finish row has no single version row")
                for key in ("document", "parent", "sha256", "posting", "tool"):
                    self.assertTrue(row[key] == earlier[0][key],
                                    "a finish row differs from its version row")

    def test_header_written_once(self):
        app = self.started()
        self.add(app, "resume", PAGE)
        data = self.file_bytes(app)
        self.assertTrue(data.startswith(tables.BOM), "the file has no byte order mark")
        self.assertTrue(data.count(b"event,document,version") == 1, "the header is not once")
        self.assertTrue(data.count(b"\r\n") == 3, "the file is not a header and two rows")

    def test_an_equal_text_adds_no_row(self):
        app = self.started()
        self.add(app, "resume", PAGE)
        before = self.file_bytes(app)
        self.add(app, "resume", PAGE)
        self.assertTrue(self.file_bytes(app) == before, "an equal text changed the file")

    def test_a_row_once_written_is_not_changed(self):
        app = self.started()
        before = self.file_bytes(app)
        self.add(app, "resume", PAGE)
        self.assertTrue(self.file_bytes(app).startswith(before), "a written row changed")

    def test_finish_adds_no_row_when_the_files_are_already_there(self):
        app = self.finished()
        before = self.file_bytes(app)
        code, _out, _err = self.run_cli("finish", app)
        self.assertEqual(code, 0, "finish did not exit 0")
        self.assertTrue(self.file_bytes(app) == before, "a second finish added a row")


if __name__ == "__main__":
    unittest.main()
