"""Tests for ``track-record drafts sends`` (docs/specs/drafts-sends.md).

All data here is invented. One test makes its files with a real ``finish``; the others write
a finish row and a stand-in file by hand, because the command only hashes the file."""

import contextlib
import hashlib
import io
import json
import os
import socket
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from career_track_record import claims, cli, drafts_sends, storage, tables  # noqa: E402

APP1 = "2026-03-02-quillmark-foods-inventory-analyst"
APP2 = "2026-03-04-pellmoor-kettle-records-clerk"
APP3 = "2026-03-05-thistlewick-labs-data-analyst"
APP4 = "2026-03-06-marrowby-press-editor"

NOTE = ("OK means the PDF on disk matches the row finish wrote. It is not proof of what was "
        "sent.")
SECRET_TEXT = "Invented line about counting shelves."
SECRET_NOTE = "invented change note"
DOT, DASH, BULLET = chr(0xB7), chr(0x2013), chr(0x2022)


class SendsCase(unittest.TestCase):
    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.dir = os.path.realpath(holder.name)
        self.record = os.path.join(self.dir, "record")
        os.makedirs(os.path.join(self.record, "applications"))
        self.configure(self.record)

    def configure(self, record):
        folder = os.path.join(self.dir, "config")
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, "config.json"), "w", encoding="utf-8") as handle:
            json.dump({"config-version": 1, "record-folder": record}, handle)
        self.env = {"CTR_CONFIG_DIR": folder}

    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = cli.main(list(args), self.env)
        return code, out.getvalue(), err.getvalue()

    def sends(self, *apps):
        return self.run_cli("drafts", "sends", *apps)

    def path(self, app, *parts):
        return os.path.join(self.record, "applications", app, *parts)

    def write(self, path, data):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as handle:
            handle.write(data if isinstance(data, bytes) else data.encode("utf-8"))

    def application(self, app):
        self.write(self.path(app, "posting.md"), "An invented posting.\n")
        for document in ("resume", "letter"):
            self.version(app, document)

    def version(self, app, document, text=SECRET_TEXT):
        return storage.add_version(self.path(app, document + ".md"), text, SECRET_NOTE,
                                   day="2026-03-01")

    def send(self, app, document, ident, day):
        with open(self.path(app, document + ".md"), "a", encoding="utf-8") as handle:
            handle.write("\n## send\nversion: %s\ndate: %s\n" % (ident, day))

    def finished(self, app, day, ident="v1", data=b"invented pdf", name="Resume.pdf",
                 document="resume"):
        """A finish row as ``finish`` writes it, and its file."""
        found = storage.versions(self.path(app, document + ".md"))
        text = dict((one[0], one[1]) for one in found)[ident]
        self.write(self.path(app, "final", name), data)
        storage.add_version_row(self.path(app), {
            "event": "finish", "document": document,
            "version": storage.version_id(self.path(app), document, ident, text), "day": day,
            "pdf": "final/" + name, "pdf-sha256": hashlib.sha256(data).hexdigest()})

    def snapshot(self):
        found = {}
        for folder, _dirs, names in os.walk(self.dir):
            for name in names:
                path = os.path.join(folder, name)
                with open(path, "rb") as handle:
                    found[path] = (handle.read(), os.stat(path).st_mtime_ns)
        return found

    def rows(self, out):
        """The table's rows as lists of cells, the header and rule lines left out."""
        table = [line for line in out.split("\n") if line.startswith("|")][2:]
        return [[cell.strip() for cell in line.strip("|").split("|")] for line in table]

    def assert_run(self, got, status, last):
        code, out, err = got
        self.assertEqual((code, err, out.rstrip("\n").split("\n")[-1]), (status, "", last), out)
        self.assertNotIn(SECRET_TEXT, out + err)
        self.assertNotIn(SECRET_NOTE, out + err)


class FourApplications(SendsCase):
    """The spec's record folder of four applications."""

    LAST = "applications 4; versions files 8; sends 3; faults 2"

    def setUp(self):
        super().setUp()
        for app in (APP1, APP2, APP3, APP4):
            self.application(app)
        self.finished(APP1, "2026-03-02")
        self.send(APP1, "resume", "v1", "2026-03-02")
        self.finished(APP2, "2026-03-04")
        self.version(APP2, "resume", "Invented second text.")
        self.send(APP2, "resume", "v2", "2026-03-04")
        self.finished(APP3, "2026-03-05")
        self.send(APP3, "resume", "v1", "2026-03-05")
        self.pdf = self.path(APP3, "final", "Resume.pdf")

    def expected(self, third):
        return [[APP1, "resume", "v1", "2026-03-02", "final/Resume.pdf", "OK"],
                [APP2, "resume", "v2", "2026-03-04", "", "NOFINISH"],
                [APP3, "resume", "v1", "2026-03-05", "final/Resume.pdf", third]]

    def test_the_pdf_deleted_then_put_back_with_one_byte_changed(self):
        os.remove(self.pdf)
        before = self.snapshot()
        got = self.sends()
        self.assert_run(got, 1, self.LAST)
        self.assertEqual(self.rows(got[1]), self.expected("NOFILE"))
        self.assertIn(NOTE, got[1])
        self.assertIn("Send section added", got[1])
        self.assertNotIn(APP4, got[1])
        self.assertEqual(self.snapshot(), before, "the run wrote something")
        self.write(self.pdf, b"invented pdF")
        got = self.sends()
        self.assert_run(got, 1, self.LAST)
        self.assertEqual(self.rows(got[1]), self.expected("CHANGED"))

    def test_named_applications_only_each_once(self):
        got = self.sends(APP1, self.path(APP1))
        self.assert_run(got, 0, "applications 1; versions files 2; sends 1; faults 0")

    def test_a_second_send_section_is_reported(self):
        self.send(APP1, "resume", "v1", "2026-03-03")
        got = self.sends(APP1)
        self.assert_run(got, 1, "applications 1; versions files 2; sends 2; faults 1")
        self.assertEqual(self.rows(got[1])[1],
                         [APP1, "resume", "v1", "2026-03-03", "", "SECOND"])

    def test_the_letter_is_read_and_a_resume_row_does_not_serve_it(self):
        self.send(APP1, "letter", "v1", "2026-03-02")
        got = self.sends(APP1)
        self.assert_run(got, 1, "applications 1; versions files 2; sends 2; faults 1")
        self.assertEqual(self.rows(got[1])[1][1::4], ["letter", "NOFINISH"])


class OneApplication(SendsCase):
    """A folder holding only application 1."""

    def setUp(self):
        super().setUp()
        self.application(APP1)
        self.finished(APP1, "2026-03-02")

    def one(self, sent, status, check):
        self.send(APP1, "resume", "v1", sent)
        got = self.sends()
        self.assert_run(got, status, "applications 1; versions files 2; sends 1; faults %d"
                        % status)
        row = self.rows(got[1])[0]
        self.assertEqual(row[-1], check, got[1])
        return row

    def test_ok(self):
        self.one("2026-03-02", 0, "OK")

    def test_sent_well_before_the_finish_row(self):
        self.assertEqual(self.one("2026-02-28", 1, "LATER")[4], "")

    def test_sent_the_day_before_the_finish_row_in_utc(self):
        self.one("2026-03-01", 0, "OK")

    def test_two_hashes_on_one_day(self):
        self.finished(APP1, "2026-03-02", data=b"another pdf", name="Other.pdf")
        self.assertEqual(self.one("2026-03-02", 1, "AMBIGUOUS")[4], "")

    def test_two_hashes_on_the_send_date_and_the_day_after(self):
        self.finished(APP1, "2026-03-03", data=b"another pdf", name="Other.pdf")
        self.one("2026-03-02", 1, "AMBIGUOUS")

    def test_a_row_long_after_the_send_is_not_a_candidate(self):
        self.finished(APP1, "2026-03-05", data=b"another pdf", name="Other.pdf")
        self.assertEqual(self.one("2026-03-03", 0, "OK")[4], "final/Resume.pdf")

    def test_the_last_row_before_the_send_is_chosen(self):
        self.finished(APP1, "2026-03-04", data=b"another pdf", name="Other.pdf")
        self.assertEqual(self.one("2026-03-09", 0, "OK")[4], "final/Other.pdf")

    def test_no_send_at_all(self):
        got = self.sends()
        self.assert_run(got, 0, "applications 1; versions files 2; sends 0; faults 0")
        self.assertEqual(self.rows(got[1]), [])

    def stops(self, *apps):
        self.send(APP1, "resume", "v1", "2026-03-02")
        code, out, err = self.sends(*apps)
        self.assertEqual((code, out), (2, ""), err)
        self.assertTrue(err.startswith("cannot run: "), err)
        self.assertEqual(err.count("\n"), 1, err)
        self.assertNotIn(SECRET_TEXT, err)
        self.assertNotIn(SECRET_NOTE, err)
        return err

    def test_a_versions_file_that_status_refuses(self):
        self.write(self.path(APP1, "letter.md"),
                   "## v1\nparent: v9\ndate: 2026-03-01\nchange: c\ntext:\nInvented.\n")
        self.assertIn("letter.md line 2: first version has a parent", self.stops())

    def test_a_versions_csv_that_cannot_be_read(self):
        with open(self.path(APP1, "versions.csv"), "ab") as handle:
            handle.write(b"finish,resume\r\n")
        self.assertIn("versions.csv", self.stops())

    def test_a_versions_csv_without_its_columns(self):
        self.write(self.path(APP1, "versions.csv"), "event,document\n")
        self.assertIn("versions.csv", self.stops())

    def test_an_application_that_is_not_there(self):
        self.stops("2026-01-01-nothing-here")

    def test_a_send_date_that_is_no_date(self):
        self.send(APP1, "letter", "v1", "soon")
        self.assertIn("letter.md", self.stops())

    def test_an_option_is_refused_and_help_is_the_drafts_summary(self):
        self.assertEqual(self.sends("--earlier"),
                         (2, "", "cannot run: unknown option --earlier\n"))
        self.assertEqual(self.sends("--help"), self.run_cli("drafts", "--help"))


class PdfPath(SendsCase):
    """A row's pdf cell that leads out of the application folder is not followed. In each
    refused case the file the cell would reach holds the row's hash, so reading it says OK."""

    DATA = b"invented pdf"

    def setUp(self):
        super().setUp()
        self.application(APP1)

    def row(self, named):
        """A finish row and a send of resume v1 whose pdf cell is ``named``."""
        text = storage.versions(self.path(APP1, "resume.md"))[0][1]
        storage.add_version_row(self.path(APP1), {
            "event": "finish", "document": "resume",
            "version": storage.version_id(self.path(APP1), "resume", "v1", text),
            "day": "2026-03-02", "pdf": named,
            "pdf-sha256": hashlib.sha256(self.DATA).hexdigest()})
        self.send(APP1, "resume", "v1", "2026-03-02")

    def opened(self):
        """The command's output and the real path of every file it opened."""
        seen, real = [], io.open

        def spy(path, *args, **kwargs):
            if not isinstance(path, int):
                seen.append(os.path.realpath(path))
            return real(path, *args, **kwargs)

        with mock.patch("builtins.open", spy), mock.patch("io.open", spy):
            got = self.sends(APP1)
        self.assertIn(os.path.realpath(self.path(APP1, "resume.md")), seen, "the spy saw nothing")
        return got, seen

    def refused(self, named, target):
        self.write(target, self.DATA)
        self.row(named)
        got, seen = self.opened()
        self.assert_run(got, 1, "applications 1; versions files 2; sends 1; faults 1")
        self.assertEqual(self.rows(got[1])[0][-1], "NOFILE", got[1])
        self.assertNotIn(os.path.realpath(target), seen)

    def test_dot_dot_out_of_the_record_folder(self):
        self.refused("../../../outside.pdf", os.path.join(self.dir, "outside.pdf"))

    def test_dot_dot_into_another_application(self):
        self.refused("../%s/final/Resume.pdf" % APP2, self.path(APP2, "final", "Resume.pdf"))

    @unittest.skipIf(os.name == "nt", "a file cannot have a drive path inside its name")
    def test_an_absolute_path(self):
        """The file is also made where the cell's parts land when joined to the application
        folder, so code that drops the leading slash reads it and says OK."""
        target = os.path.join(self.dir, "outside.pdf")
        self.write(self.path(APP1, *target.split("/")), self.DATA)
        self.refused(target, target)
        self.not_looked_up(target)

    # On a system that is not Windows the two forms below are plain file names, so the file
    # is made under that name in the application folder: the form alone refuses it.

    @unittest.skipIf(os.name == "nt", "a file cannot have a drive path as its name")
    def test_a_drive_path(self):
        named = "C:\\invented\\outside.pdf"
        self.refused(named, self.path(APP1, named))

    @unittest.skipIf(os.name == "nt", "a file cannot have a UNC path as its name")
    def test_a_unc_path(self):
        named = "\\\\host\\share\\x"
        self.refused(named, self.path(APP1, named))

    def test_drive_and_unc_forms_are_refused_on_every_system(self):
        for named in ("C:\\invented\\outside.pdf", "C:/invented/outside.pdf",
                      "\\\\host\\share\\x", "//host/share/x"):
            with self.subTest(named=named):
                self.assertIsNone(drafts_sends._pdf_path(self.path(APP1), named))

    def link(self, target, path):
        try:
            os.symlink(target, path)
        except (OSError, NotImplementedError):
            self.skipTest("links cannot be made here")

    def test_a_link_that_leads_out(self):
        target = os.path.join(self.dir, "outside.pdf")
        os.makedirs(self.path(APP1, "final"))
        self.link(target, self.path(APP1, "final", "Resume.pdf"))
        self.refused("final/Resume.pdf", target)

    def test_a_symlinked_parent_folder_that_leads_out(self):
        away = os.path.join(self.dir, "away")
        os.makedirs(away)
        self.link(away, self.path(APP1, "final"))
        self.refused("final/Resume.pdf", os.path.join(away, "Resume.pdf"))

    def test_a_link_to_itself(self):
        self.link("loop", self.path(APP1, "loop"))
        self.row("loop")
        got, _seen = self.opened()
        self.assert_run(got, 1, "applications 1; versions files 2; sends 1; faults 1")
        self.assertEqual(self.rows(got[1])[0][-1], "NOFILE", got[1])

    def test_a_loop_then_dot_dot_onto_a_link_that_leads_out(self):
        """On Python 3.9 realpath stops at the loop and leaves the link after it unfollowed."""
        target = os.path.join(self.dir, "outside.pdf")
        self.link("loop", self.path(APP1, "loop"))
        self.link(target, self.path(APP1, "out.pdf"))
        self.refused("loop/../out.pdf", target)

    def test_an_empty_cell(self):
        self.row("")
        got, _seen = self.opened()
        self.assert_run(got, 1, "applications 1; versions files 2; sends 1; faults 1")
        self.assertEqual(self.rows(got[1])[0][-1], "NOFILE", got[1])
        self.assertIsNone(drafts_sends._pdf_path(self.path(APP1), ""))

    def not_looked_up(self, named):
        with mock.patch.object(os.path, "realpath") as looked:
            found = drafts_sends._pdf_path(self.path(APP1), named)
        self.assertEqual((found, looked.call_count), (None, 0))

    @unittest.skipIf(os.name == "nt", "a file cannot have a UNC path in its name")
    def test_a_unc_path_after_a_slash(self):
        named = "final/\\\\host\\share\\x"
        self.refused(named, self.path(APP1, *named.split("/")))
        self.not_looked_up(named)

    @unittest.skipIf(os.name == "nt", "a file cannot have a rooted path in its name")
    def test_a_rooted_path_after_a_slash(self):
        named = "final/\\Windows\\x"
        self.refused(named, self.path(APP1, *named.split("/")))
        self.not_looked_up(named)

    @unittest.skipIf(os.name == "nt", "a file cannot have a drive as its name")
    def test_a_drive_after_a_slash(self):
        named = "final/D:/x"
        self.refused(named, self.path(APP1, *named.split("/")))
        self.not_looked_up(named)

    def test_a_normal_row_still_reads_ok(self):
        self.write(self.path(APP1, "final", "Resume.pdf"), self.DATA)
        self.row("final/Resume.pdf")
        got, seen = self.opened()
        self.assert_run(got, 0, "applications 1; versions files 2; sends 1; faults 0")
        self.assertEqual(self.rows(got[1])[0][-1], "OK", got[1])
        self.assertIn(os.path.realpath(self.path(APP1, "final", "Resume.pdf")), seen)


class NoApplication(SendsCase):
    def test_an_empty_record_folder_is_dead(self):
        for record in (self.record, os.path.join(self.dir, "empty")):
            os.makedirs(record, exist_ok=True)
            self.configure(record)
            code, out, err = self.sends()
            self.assertEqual((code, err), (2, ""), out)
            self.assertEqual(out, "DEAD  %s: no application found\n"
                             "applications 0; versions files 0; sends 0; faults 0\n" % record)


class RealFinish(SendsCase):
    """The row ``finish`` writes is the row this command reads."""

    PAGE = ("# Avery Quintal\nContact: avery.quintal@example.com " + DOT + " +1 555 0142\n\n"
            "## Experience\n\n### Stock Lead, Example Grocers | 2020 " + DASH + " 2024\n"
            "- Counted 900 shelves each week.\n")

    def test_finish_then_send(self):
        resume = os.path.join(self.dir, "cv.txt")
        posting = os.path.join(self.dir, "posting.txt")
        self.write(resume, "Avery Quintal\navery.quintal@example.com " + DOT + " +1 555 0142\n"
                   "EXPERIENCE\nStock Lead, Example Grocers (2020 - 2024)\n"
                   + BULLET + " Counted 900 shelves each week.\n")
        self.write(posting, "Inventory Clerk at Example Foods\n- Count stock each week\n")
        code, out, err = self.run_cli("start", "--resume", resume, "--posting", posting,
                                      "--folder", self.record)
        self.assertEqual(code, 0, out + err)
        app = os.listdir(os.path.join(self.record, "applications"))[0]
        body = ["I admire Example Foods.", "I would count every aisle.",
                "Thank you for reading."]
        sentences = ["Stock Lead, Example Grocers | 2020 " + DASH + " 2024",
                     "Counted 900 shelves each week."] + body
        self.write(os.path.join(self.record, "record", "claims.csv"),
                   tables.data(list(claims.LIST_COLUMNS),
                               [["approved", one, "", "", "", "", ""] for one in sentences]))
        storage.add_version(self.path(app, "resume.md"), self.PAGE, "page form")
        letter = self.PAGE.split("\n## ")[0] + "\n\n" + "\n\n".join(
            [body[0], "Counted 900 shelves each week.", body[1], body[2]]) + "\n"
        storage.add_version(self.path(app, "letter.md"), letter, "draft")
        with mock.patch.object(storage, "utc_day", return_value="2026-03-02"):
            code, out, err = self.run_cli("finish", app)
        self.assertEqual(code, 0, out + err)
        latest = storage.versions(self.path(app, "resume.md"))[-1][0]
        self.send(app, "resume", latest, "2026-03-02")
        got = self.sends()
        self.assert_run(got, 0, "applications 1; versions files 2; sends 1; faults 0")
        row = self.rows(got[1])[0]
        self.assertEqual(row[-1], "OK", got[1])
        self.assertTrue(os.path.isfile(self.path(app, *row[4].split("/"))))


class NoSendRecorded(SendsCase):
    def test_a_count_of_no_sends_says_how_to_record_one(self):
        self.application(APP1)
        code, out, err = self.sends()
        self.assertEqual((code, err), (0, ""), out)
        self.assertEqual(out, 'To record a send, add a "## send" section with its "version:" and '
                              '"date:" lines at the end of resume.md or letter.md '
                              '(docs/guides/drafts.md).\n'
                              "applications 1; versions files 2; sends 0; faults 0\n")

class AfterSend(SendsCase):
    """``drafts after-send APP`` on one application: resume v1 finished and sent."""

    DATA = b"invented pdf"
    HEAD = ["After-send checklist for " + APP1, "Found in your record folder:"]
    DEFAULTS = [
        "  [ ] send record: role_id, sent_at, channel, resume_version_id, evidence, "
        "evidence_tier",
        "  [ ] first stage of the application: application_id, at, stage, evidence",
        "  [ ] resume version entry: state, recipient, sent_at, sent_channel, "
        "sent_receipt_path, send_copy_path, pdf_sha256",
    ]
    NOT_DONE = ("Not done by track-record: it sent nothing and wrote nothing. It does not read "
                "your tracker, so it cannot tell which of these you have written:")

    def setUp(self):
        super().setUp()
        self.application(APP1)
        self.finished(APP1, "2026-03-02")
        self.pdf = self.path(APP1, "final", "Resume.pdf")

    def sent(self, day="2026-03-02"):
        self.send(APP1, "resume", "v1", day)

    def after(self, *args):
        return self.run_cli("drafts", "after-send", *(args or (APP1,)))

    def checklist(self, status, *args):
        """The output's lines, with nothing on standard error."""
        code, out, err = self.after(*args)
        self.assertEqual((code, err), (status, ""), out + err)
        self.assertTrue(out.endswith("\n"), out)
        return out.split("\n")[:-1]

    def identity(self):
        text = storage.versions(self.path(APP1, "resume.md"))[0][1]
        return storage.version_id(self.path(APP1), "resume", "v1", text)

    def resume_lines(self, day="2026-03-02"):
        return ["  resume v1: send section added %s, PDF check OK" % day,
                "    resume_version_id: " + self.identity(),
                "    send_copy_path: final/Resume.pdf",
                "    pdf_sha256: " + hashlib.sha256(self.DATA).hexdigest()]

    def rows_file(self, data):
        self.write(os.path.join(self.record, "record", "send-checklist.csv"), data)

    def test_after_send_prints_the_three_default_rows_exactly(self):
        self.sent()
        expected = (self.HEAD + self.resume_lines() + ["  letter: no send section", NOTE,
                    self.NOT_DONE] + self.DEFAULTS
                    + ["send sections 1; faults 0; rows 3, 0 from your file"])
        self.assertEqual(self.checklist(0), expected)
        self.assertEqual(self.checklist(0, self.path(APP1)), expected)

    def test_after_send_writes_nothing_and_opens_no_socket(self):
        self.sent()
        self.rows_file("row,fields\nfollow-up reminder,due_at\n")

        def everything():
            folders = sorted(folder for folder, _dirs, _names in os.walk(self.dir))
            return folders, self.snapshot()

        before = everything()
        refused = AssertionError("a socket was opened")
        with mock.patch.object(socket, "socket", side_effect=refused) as opened, \
                mock.patch.object(socket, "create_connection", side_effect=refused) as made:
            self.checklist(0)
        self.assertEqual((opened.call_count, made.call_count), (0, 0))
        self.assertEqual(everything(), before, "the run wrote something")

    def test_values_come_only_from_an_ok_resume_send(self):
        self.sent()
        self.finished(APP1, "2026-03-02", data=b"letter pdf", name="Letter.pdf",
                      document="letter")
        self.send(APP1, "letter", "v1", "2026-03-02")
        lines = self.checklist(0)
        self.assertEqual(lines[2:7], self.resume_lines()
                         + ["  letter v1: send section added 2026-03-02, PDF check OK"])
        self.assertEqual(lines[7], NOTE)
        for check, spoil in (("CHANGED", lambda: self.write(self.pdf, b"invented pdF")),
                             ("NOFILE", lambda: os.remove(self.pdf))):
            with self.subTest(check=check):
                spoil()
                lines = self.checklist(1)
                self.assertEqual(lines[2:5], [
                    "  resume v1: send section added 2026-03-02, PDF check " + check,
                    "    resume_version_id: " + self.identity(),
                    "  letter v1: send section added 2026-03-02, PDF check OK"])
                self.assertEqual(lines[5], NOTE)
        self.sent("2026-03-03")
        lines = self.checklist(1)
        self.assertEqual(lines[4:6], [
            "  resume v1: send section added 2026-03-03, PDF check SECOND",
            "  letter v1: send section added 2026-03-02, PDF check OK"])

    def test_send_date_is_never_offered_as_sent_at(self):
        self.sent("2026-03-09")
        lines = self.checklist(0)
        self.assertEqual([line for line in lines if "2026-03-09" in line],
                         ["  resume v1: send section added 2026-03-09, PDF check OK"])
        self.assertEqual([line for line in lines if "sent_at" in line],
                         [self.DEFAULTS[0], self.DEFAULTS[2]])

    def test_no_send_section_exits_1_and_says_how(self):
        lines = self.checklist(1)
        how = ('To record a send, add a "## send" section with its "version:" and "date:" lines '
               'at the end of resume.md or letter.md (docs/guides/drafts.md).')
        self.assertEqual(lines, self.HEAD + ["  resume: no send section",
                         "  letter: no send section", how, self.NOT_DONE] + self.DEFAULTS
                         + ["send sections 0; faults 0; rows 3, 0 from your file"])

    def test_changed_pdf_exits_1_and_still_lists_rows(self):
        self.sent()
        self.write(self.pdf, b"invented pdF")
        lines = self.checklist(1)
        self.assertIn("  resume v1: send section added 2026-03-02, PDF check CHANGED", lines)
        self.assertEqual(lines[-4:-1], self.DEFAULTS)
        self.assertEqual(lines[-1], "send sections 1; faults 1; rows 3, 0 from your file")

    def test_your_rows_follow_the_defaults(self):
        self.sent()
        self.rows_file("row,fields\n")
        self.assertEqual(self.checklist(0)[-1],
                         "send sections 1; faults 0; rows 3, 0 from your file")
        self.rows_file(tables.data(["note", "fields", "row"], [
            ["x", "due_at  note", "follow-up reminder"], ["y", "mine", "send record"]]))
        lines = self.checklist(0)
        self.assertEqual(lines[-6:], self.DEFAULTS + [
            "  [ ] follow-up reminder: due_at, note (send-checklist.csv)",
            "  [ ] send record: mine (send-checklist.csv)",
            "send sections 1; faults 0; rows 5, 2 from your file"])

    def test_bad_rows_file_is_refused_with_nothing_printed(self):
        self.sent()
        escape = chr(27)
        columns = "send-checklist.csv needs each of these columns once: row, fields"
        good = "row,fields\ngood,at\n"
        cases = [
            ("row\ngood\n", columns),
            ("row,fields,row\na,b,c\n", columns),
            (good + "bad" + escape + "[2J,at\n", "send-checklist.csv row 2: bad row name"),
            (good + "n" * 61 + ",at\n", "send-checklist.csv row 2: bad row name"),
            (good + ",at\n", "send-checklist.csv row 2: bad row name"),
            (good + "other,at " + escape + "x\n", "send-checklist.csv row 2: bad field name"),
            (good + "other,1st\n", "send-checklist.csv row 2: bad field name"),
            (good + "other,Due\n", "send-checklist.csv row 2: bad field name"),
            (good + "other, \n", "send-checklist.csv row 2: no field names"),
            (good + "other\n", "send-checklist.csv line 3 has 1 cells where the header has 2"),
        ]
        for data, message in cases:
            with self.subTest(data=data):
                self.rows_file(data)
                self.assertEqual(self.after(), (2, "", "cannot run: %s\n" % message))
        self.rows_file(b"\xff\xfe")
        self.assertEqual(self.after(),
                         (2, "", "cannot run: send-checklist.csv cannot be read: not UTF-8\n"))

    def test_after_send_prints_no_version_text_or_note(self):
        self.sent()
        self.send(APP1, "letter", "v1", "2026-03-02")
        code, out, err = self.after()
        self.assertEqual((code, err), (1, ""), out)
        self.assertIn("  letter v1: send section added 2026-03-02, PDF check NOFINISH\n", out)
        self.assertNotIn(SECRET_TEXT, out)
        self.assertNotIn(SECRET_NOTE, out)

    def test_after_send_takes_exactly_one_app(self):
        self.sent()
        one = (2, "", "cannot run: drafts after-send takes one APP\n")
        self.assertEqual(self.run_cli("drafts", "after-send"), one)
        self.assertEqual(self.after(APP1, APP1), one)
        self.assertEqual(self.after(APP1, "--all"),
                         (2, "", "cannot run: unknown option --all\n"))
        self.assertEqual(self.after("--help"), self.run_cli("drafts", "--help"))


if __name__ == "__main__":
    unittest.main()
