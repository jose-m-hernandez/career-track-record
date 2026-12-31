"""Data-loss tests for the record folder layout (docs/specs/storage.md): CSV that round trips
every cell, versions that are only added to, finished files that are never written again, an
upgrade that keeps the earlier files and reads back the same claims, and a write that an error
interrupts. All data is invented."""

import contextlib
import hashlib
import io
import json
import os
import re
import shutil
import stat
import sys
import tempfile
import threading
import unittest
import zipfile
from pathlib import Path
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

from career_track_record import application, build, cli, claims, storage, tables  # noqa: E402

RESUME = """Avery Quintal
avery.quintal@example.com · +1 555 0142
EXPERIENCE
Stock Lead, Example Grocers (2020 - 2024)
• Counted 900 shelves each week.
"""
POSTING = """Inventory Clerk at Example Foods
- Count stock each week
"""
PAGE = """# Avery Quintal
Contact: avery.quintal@example.com · +1 555 0142

## Experience

### Stock Lead, Example Grocers | 2020 – 2024
- Counted 900 shelves each week.
"""


class StorageCase(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="ctr-storage-")
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.env = {"CTR_CONFIG_DIR": os.path.join(self.dir, "config")}

    def write(self, name, text):
        path = os.path.join(self.dir, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)
        return path

    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = cli.main(list(args), self.env)
        return code, out.getvalue(), err.getvalue()

    def started(self):
        code, out, err = self.run_cli("start", "--resume", self.write("cv.txt", RESUME),
                                      "--posting", self.write("posting.txt", POSTING),
                                      "--folder", os.path.join(self.dir, "record"))
        self.assertEqual(code, 0, "the command did not exit 0")
        apps = os.path.join(self.dir, "record", "applications")
        return os.path.join(apps, os.listdir(apps)[0])


class Tables(StorageCase):
    def test_every_cell_comes_back_as_written(self):
        cells = [["id", "name", "note"],
                 ["1", "José Ñúñez", "=SUM(A1:A9)"], ["2", "-5", "'-x"],
                 ["3", "@home", "a, b \"quoted\""], ["4", "+1 555", "'plain"]]
        path = os.path.join(self.dir, "t.csv")
        with open(path, "wb") as handle:
            handle.write(tables.data(cells[0], cells[1:]))
        self.assertTrue(tables.read(path) == (cells[0], cells[1:]), "a cell changed")
        with open(path, "rb") as handle:
            raw = handle.read()
        self.assertTrue(raw.startswith(tables.BOM), "no byte order mark")
        self.assertFalse(b",=SUM" in raw, "a formula cell was written bare")

    def test_tsv_converts_without_losing_a_cell(self):
        raw = "family\tpattern\tnote\nsql\tSQL\t=x\n\nexcel\t\"Excel\"\t\n".encode("utf-8")
        out = tables.convert(raw)
        path = os.path.join(self.dir, "terms.csv")
        with open(path, "wb") as handle:
            handle.write(out)
        self.assertTrue(tables.read(path) == (["family", "pattern", "note"],
                                              [["sql", "SQL", "=x"], ["excel", "\"Excel\"", ""]]),
                        "a cell changed in conversion")


class Versions(StorageCase):
    def test_a_new_version_only_adds_to_the_file(self):
        path = os.path.join(self.dir, "letter.md")
        storage.add_version(path, "# A\nfirst\n", "first")
        with open(path, "rb") as handle:
            before = handle.read()
        self.assertTrue(storage.add_version(path, "# A\nsecond\n", "second") == "v2",
                        "the new version is not v2")
        with open(path, "rb") as handle:
            after = handle.read()
        self.assertTrue(after.startswith(before), "an earlier version changed")
        self.assertTrue([v[0] for v in storage.versions(path)] == ["v1", "v2"],
                        "the versions are not v1 and v2")

    def test_a_text_that_would_open_a_why_entry_is_refused_and_the_file_kept(self):
        path = os.path.join(self.dir, "letter.md")
        storage.add_version(path, "# A\nfirst\n", "first")
        with open(path, "rb") as handle:
            before = handle.read()
        with self.assertRaises(storage.StorageError) as caught:
            storage.add_version(path, "# A\n## why\nversion: v1\n", "second")
        self.assertIn("(## why)", str(caught.exception))
        with open(path, "rb") as handle:
            self.assertTrue(handle.read() == before, "the file changed")
        self.assertTrue(storage.add_version(path, "# A\n## why\nbecause it matters\n", "third")
                        == "v2", "a why line before ordinary text was refused")
        self.assertTrue([v[0] for v in storage.versions(path)] == ["v1", "v2"],
                        "the versions are not v1 and v2")

    def test_an_interrupted_write_leaves_the_old_file(self):
        path = self.write("keep.csv", "old\n")
        with mock.patch("os.replace", side_effect=OSError("disk full")):
            with self.assertRaises(OSError):
                storage.write_new_or_replace(path, b"new\n")
        with open(path, encoding="utf-8") as handle:
            self.assertTrue(handle.read() == "old\n", "the old file changed")
        self.assertTrue(sorted(os.listdir(self.dir)) == ["keep.csv"], "a scratch file was left")


    def test_commands_at_once_each_add_their_own_version(self):
        # Known limit: on Windows the lock is taken on a file beside the versions file, a path
        # these tests do not run.
        path = os.path.join(self.dir, "resume.md")
        storage.add_version(path, "# A\nfirst\n", "first")
        start = threading.Barrier(6)
        failures = []

        def add(number):
            start.wait()
            try:
                storage.add_version(path, "# A\nedit %d\n" % number, "edit %d" % number)
            except Exception as error:  # noqa: BLE001 - reported below
                failures.append(error)

        workers = [threading.Thread(target=add, args=(n,)) for n in range(6)]
        for worker in workers:
            worker.start()
        for worker in workers:
            worker.join()
        self.assertTrue(not failures, "an edit stopped")
        found = storage.versions(path)
        self.assertTrue([v[0] for v in found] == ["v1", "v2", "v3", "v4", "v5", "v6", "v7"],
                        "an edit was lost or an id was used twice")
        self.assertTrue(sorted(v[1] for v in found[1:]) == ["# A\nedit %d\n" % n
                                                            for n in range(6)],
                        "an edit's text is missing")


class CheckedVersions(StorageCase):
    def saved(self):
        path = os.path.join(self.dir, "resume.md")
        storage.add_version(path, "# A\nCounted 900 shelves.\n", "first")
        storage.add_version(path, "# A\nCounted 900 shelves each week.\n", "second")
        with open(path, encoding="utf-8") as handle:
            return path, handle.read()

    def changed(self, path, text, old, new):
        self.assertTrue(old in text, "the test's text is not in the file")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text.replace(old, new, 1))

    def refused(self, path, words):
        with self.assertRaises(storage.StorageError):
            storage.versions(path)
        try:
            storage.versions(path)
        except storage.StorageError as error:
            self.assertTrue(words in str(error), "the message does not say what is wrong")
        with self.assertRaises(storage.StorageError):
            storage.add_version(path, "# A\nthird\n", "third")

    def test_a_text_changed_after_its_sha256_is_refused(self):
        path, text = self.saved()
        self.changed(path, text, "900 shelves each", "9000 shelves each")
        self.refused(path, "sha256 does not match the text")

    def test_a_version_without_its_sha256_line_is_read_as_it_stands(self):
        # The drafts spec makes the sha256 line optional, and drafts check passes such a file.
        path, text = self.saved()
        lines = text.split("\n")
        last = max(n for n, line in enumerate(lines) if line.startswith("sha256: "))
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("\n".join(lines[:last] + lines[last + 1:]))
        self.assertEqual([found[0] for found in storage.versions(path)], ["v1", "v2"])
        self.assertEqual(storage.add_version(path, "# A\nthird\n", "third"), "v3")

    def test_a_wrong_sha256_says_to_put_the_text_back(self):
        path, text = self.saved()
        self.changed(path, text, "900 shelves each", "9000 shelves each")
        self.refused(path, "put back the text this version was saved with")

    def test_a_hand_written_record_without_sha256_goes_through_version_and_finish(self):
        app = self.started()
        Finished.approve_all(self, app)
        listing = Path(self.dir, "record", "record", "claims.csv")
        header, rows = tables.read(listing)
        body = ["I admire Example Foods.", "I would count every aisle.", "Thank you for reading."]
        rows.extend([["approved", line, "", "", "", "", ""] for line in body])
        listing.write_bytes(tables.data(header, rows))
        letter = (PAGE.split("\n## ")[0].rstrip() + "\n\n" + "\n\n".join(
            [body[0], "Counted 900 shelves each week.", body[1], body[2]]) + "\n")
        for name, text in (("resume.md", PAGE), ("letter.md", letter)):
            with open(os.path.join(app, name), "w", encoding="utf-8") as handle:
                handle.write("## v1\nparent: none\ndate: 2026-12-01\nchange: written by hand\n"
                             "text:\n" + text)
        code, out, err = self.run_cli("drafts", "check", os.path.join(app, "resume.md"))
        self.assertEqual(code, 0, out + err)
        code, out, err = self.run_cli("version", app, "resume", "--from",
                                      self.write("new.md", PAGE + "- Counted 900 shelves each "
                                                 "week.\n"), "--change", "a second line")
        self.assertEqual(code, 0, out + err)
        code, out, err = self.run_cli("finish", app)
        self.assertEqual(code, 0, out + err)
        self.assertTrue(os.path.isdir(os.path.join(app, "final")), "finish made nothing")

    def test_a_repeated_id_or_a_wrong_parent_is_refused(self):
        path, text = self.saved()
        self.changed(path, text, "## v2", "## v1")
        self.refused(path, "repeated id")
        self.changed(path, text, "parent: v1", "parent: v7")
        self.refused(path, "parent not found")

    def test_finish_does_not_send_a_changed_text(self):
        app = self.started()
        Finished.approve_all(self, app)
        storage.add_version(os.path.join(app, "resume.md"), PAGE, "page form")
        path = os.path.join(app, "resume.md")
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
        self.changed(path, text, "Counted 900 shelves", "Counted 9000 shelves")
        code, _out, err = self.run_cli("finish", app)
        self.assertEqual(code, 2, "finish did not stop")
        self.assertTrue("sha256 does not match" in err, "the message does not say why")
        self.assertFalse(os.path.exists(os.path.join(app, "final")), "finish made files")


class WriteOnce(StorageCase):
    """A volume without hard links: ``os.link`` fails there, and nothing is overwritten."""

    # Known limit: a process killed between reserving the name and renaming over it leaves an
    # empty file at that name.
    def test_a_second_writer_cannot_overwrite_the_first(self):
        path = os.path.join(self.dir, "posting.md")
        real_replace = os.replace
        refused = []

        def replace_while_another_writes(source, target):
            if not refused:
                refused.append(False)
                try:
                    storage.write_new_or_replace(path, b"second\n", new_only=True)
                except storage.StorageError:
                    refused[0] = True
            real_replace(source, target)

        with mock.patch("os.link", side_effect=OSError("no hard links")), \
                mock.patch("os.replace", side_effect=replace_while_another_writes):
            storage.write_new_or_replace(path, b"first\n", new_only=True)
        self.assertEqual(refused, [True], "the second writer was not refused")
        self.assertEqual(Path(path).read_bytes(), b"first\n")
        self.assertEqual(os.listdir(self.dir), ["posting.md"], "a scratch file was left")

    def test_a_file_made_after_the_check_is_not_overwritten(self):
        path = os.path.join(self.dir, "posting.md")

        def link_after_another_writer(_source, target):
            Path(target).write_bytes(b"theirs\n")
            raise OSError("no hard links")

        real_lexists = os.path.lexists
        with mock.patch("os.link", side_effect=link_after_another_writer), \
                mock.patch("os.path.lexists", side_effect=lambda name: False
                           if name == path else real_lexists(name)):
            with self.assertRaises(storage.StorageError):
                storage.write_new_or_replace(path, b"ours\n", new_only=True)
        self.assertEqual(Path(path).read_bytes(), b"theirs\n")

    def test_a_name_taken_after_it_was_reserved_is_kept(self):
        path = os.path.join(self.dir, "posting.md")
        real_fstat = os.fstat

        def fstat_after_a_takeover(handle):
            held = real_fstat(handle)
            os.remove(path)
            Path(path).write_bytes(b"theirs\n")
            return held

        with mock.patch("os.link", side_effect=OSError("no hard links")), \
                mock.patch("os.fstat", side_effect=fstat_after_a_takeover):
            with self.assertRaises(storage.StorageError):
                storage.write_new_or_replace(path, b"ours\n", new_only=True)
        self.assertEqual(Path(path).read_bytes(), b"theirs\n")
        self.assertEqual(os.listdir(self.dir), ["posting.md"])

    def test_a_refused_delete_does_not_stop_a_write(self):
        path = os.path.join(self.dir, "posting.md")
        err = io.StringIO()
        with mock.patch("os.remove", side_effect=PermissionError("denied")), \
                mock.patch("sys.stderr", err):
            storage.write_new_or_replace(path, b"new\n", new_only=True)
        self.assertEqual(Path(path).read_bytes(), b"new\n")
        self.assertIn("could not delete", err.getvalue())

    def test_a_failed_rename_leaves_no_empty_file(self):
        path = os.path.join(self.dir, "posting.md")
        with mock.patch("os.link", side_effect=OSError("no hard links")), \
                mock.patch("os.replace", side_effect=OSError("disk full")):
            with self.assertRaises(OSError):
                storage.write_new_or_replace(path, b"new\n", new_only=True)
        self.assertEqual(os.listdir(self.dir), [])


@unittest.skipIf(os.name == "nt", "making a symbolic link needs a privilege on Windows")
class LinkedFolders(StorageCase):
    """A folder of the record that is a link to another place gets nothing written into it."""

    def test_start_writes_nothing_through_a_linked_folder(self):
        for part in ("sources", "record", "applications"):
            with self.subTest(part=part):
                folder = os.path.join(self.dir, part + "-case")
                elsewhere = os.path.join(self.dir, part + "-elsewhere")
                os.makedirs(folder)
                os.makedirs(elsewhere)
                self.write(os.path.join(folder, "layout.txt"), storage.LAYOUT_TEXT)
                os.symlink(elsewhere, os.path.join(folder, part))
                code, _out, err = self.run_cli(
                    "start", "--resume", self.write("cv.txt", RESUME), "--posting",
                    self.write("posting.txt", POSTING), "--folder", folder)
                self.assertEqual(code, 2, err)
                self.assertIn("outside the record folder", err)
                self.assertEqual(os.listdir(elsewhere), [])

    def test_finish_writes_nothing_through_a_linked_final(self):
        app = self.started()
        record = Path(self.dir, "record", "record")
        sentences = ["Stock Lead, Example Grocers | 2020 – 2024",
                     "Counted 900 shelves each week.", "I admire Example Foods.",
                     "I would count every aisle.", "Thank you for reading."]
        (record / "claims.csv").write_bytes(tables.data(
            list(claims.LIST_COLUMNS), [["approved", line, "", "", "", "", ""] for line in sentences]))
        storage.add_version(os.path.join(app, "resume.md"), PAGE, "page form")
        letter = PAGE.split("\n## ")[0].rstrip() + "\n\n" + "\n\n".join(
            [sentences[2], sentences[1], sentences[3], sentences[4]]) + "\n"
        storage.add_version(os.path.join(app, "letter.md"), letter, "draft")
        elsewhere = os.path.join(self.dir, "elsewhere")
        os.makedirs(elsewhere)
        os.symlink(elsewhere, os.path.join(app, "final"))
        code, out, err = self.run_cli("finish", app)
        self.assertEqual(code, 2, out + err)
        self.assertIn("outside the record folder", err)
        self.assertEqual(os.listdir(elsewhere), [])


class GreetingPosition(StorageCase):
    """Only a letter's first body line can pass as its greeting without approval."""

    CLAIM = "To date I have generated $2 million,"

    def checked(self, document, body):
        app = self.started()
        text = PAGE.split("\n## ")[0].rstrip() + "\n\n" + body
        code, out, err = self.run_cli("version", app, document, "--from",
                                      self.write("new.md", text), "--change", "a test line")
        self.assertEqual(code, 0, out + err)
        return out

    def test_a_resume_has_no_greeting(self):
        out = self.checked("resume", "## Summary\n\n%s\n" % self.CLAIM)
        self.assertIn("1 line not approved", out)
        self.assertIn(self.CLAIM, out)

    def first_line_checked(self, line):
        return self.checked("letter", "%s\n\nI count every aisle.\n\nSincerely,\n\n"
                                      "Avery Quintal\n" % line)

    def test_a_first_line_that_says_something_is_not_a_greeting(self):
        for line in (self.CLAIM, "Hi I have led five teams,",
                     "To the best of my knowledge I led the team,",
                     "Hello Team A$2M,", "Dear Ann Bo Cy Di Ed Flo,"):
            with self.subTest(line=line):
                out = self.first_line_checked(line)
                self.assertIn("2 lines not approved", out)
                self.assertIn(line, out)

    # Known limit: a first body line of a greeting's shape passes, whatever its words say:
    # "Dear", "Hello" or "Hi" and up to five capitalised words, or "To the", up to four, and
    # "team", "committee", "manager" or "panel".
    def test_an_ordinary_greeting_passes(self):
        for line in ("Dear Hiring Manager,", "Dear Ms. O'Neil,", "Hello,", "Hi there,",
                     "Dear Sir or Madam,",
                     "Dear hiring team,", "To whom it may concern,",
                     "To the Example Foods hiring committee,"):
            with self.subTest(line=line):
                out = self.first_line_checked(line)
                self.assertIn("1 line not approved", out)
                self.assertNotIn(line, out)

    def test_a_line_further_down_a_letter_is_not_a_greeting(self):
        out = self.checked("letter", "Dear hiring team,\n\n%s\n\nSincerely,\n\nAvery Quintal\n"
                           % self.CLAIM)
        self.assertIn("1 line not approved", out)
        self.assertIn(self.CLAIM, out)
        self.assertNotIn("Dear hiring team", out)


class HeadingsAndContacts(StorageCase):
    """A name, contact line or section heading that holds a figure or a first-person sentence
    is checked like any other line; an ordinary one is not."""

    def checked(self, head, section="Experience"):
        app = self.started()
        listing = Path(self.dir, "record", "record", "claims.csv")
        listing.write_bytes(tables.data(list(claims.LIST_COLUMNS), [
            ["approved", "Stock Lead, Example Grocers | 2020 – 2024", "", "", "", "", ""],
            ["approved", "Counted 900 shelves each week.", "", "", "", "", ""]]))
        text = head + PAGE.split("\n", 2)[2].replace("## Experience", "## " + section)
        code, out, err = self.run_cli("version", app, "resume", "--from",
                                      self.write("new.md", text), "--change", "a test line")
        self.assertEqual(code, 0, out + err)
        return out

    def test_a_heading_with_a_figure_needs_approval(self):
        for heading in ("I have generated $2 million", "Top 5% of sellers",
                        "Led five teams", "We tripled the count"):
            with self.subTest(heading=heading):
                out = self.checked("# Avery Quintal\nContact: avery.quintal@example.com\n",
                                   heading)
                self.assertIn("1 line not approved", out)
                self.assertIn(heading, out)

    def test_a_contact_line_with_a_claim_needs_approval(self):
        for contact in ("github: I have generated 2 million dollars",
                        "avery.quintal@example.com · $2M in sales", "Led 40 people",
                       "avery.quintal@example.com · Fresno, since 2019",
                       "Built example.com for clients."):
            with self.subTest(contact=contact):
                out = self.checked("# Avery Quintal\nContact: %s\n" % contact)
                self.assertIn("1 line not approved", out)
                self.assertIn(contact, out)

    def test_a_year_or_a_year_range_is_not_a_claim(self):
        head = "# Avery Quintal\nContact: avery.quintal@example.com\n"
        for section in ("Acme, 2019-2023", "Support Coordinator, Example Health Clinic, 2019 to "
                        "2023", "Example Grocers 2020 – 2024", "Volunteer work, 2021–present"):
            with self.subTest(section=section):
                out = self.checked(head, section)
                self.assertIn("claim check: every line it reads is approved", out)

    def test_a_count_beside_a_year_still_needs_approval(self):
        for heading in ("Acme, 2019-2023, 40 stores", "2023: $2 million in sales",
                        "Staff of 12 since 2019", "2019 to 2023, I led the team"):
            with self.subTest(heading=heading):
                out = self.checked("# Avery Quintal\nContact: avery.quintal@example.com\n",
                                   heading)
                self.assertIn("1 line not approved", out)
                self.assertIn(heading, out)

    def test_ordinary_headings_and_contact_lines_pass(self):
        contacts = ["avery.quintal@example.com · +1 555 0142", "(555) 010-0100",
                    "12 Elm St, Fresno, CA 93701-1234",
                    "Apt 4B, 900 Oak Avenue, Springfield, IL 62704",
                    "linkedin.com/in/avery-q2020 · github.com/avery-q",
                    "https://example.org/2024/work", "London SW1A 1AA", "Toronto, ON K1A 0B6"]
        head = "# Avery Quintal, CPA\n" + "".join("Contact: %s\n" % c for c in contacts)
        for section in ("Experience", "My Projects", "About me", "US Operations"):
            with self.subTest(section=section):
                out = self.checked(head, section)
                self.assertIn("claim check: every line it reads is approved", out)


class CommandPaths(StorageCase):
    """A hint names an application outside the current folder in full, not through ../."""

    def setUp(self):
        super().setUp()
        here = os.getcwd()
        self.addCleanup(os.chdir, here)
        elsewhere = tempfile.mkdtemp(prefix="ctr-elsewhere-")
        self.addCleanup(shutil.rmtree, elsewhere, ignore_errors=True)
        os.chdir(elsewhere)

    def test_start_and_finish_name_a_far_application_in_full(self):
        app = self.started()
        Finished.approve_all(self, app)
        storage.add_version(os.path.join(app, "resume.md"), PAGE, "page form")
        body = ["I admire Example Foods.", "Counted 900 shelves each week.",
                "I would count every aisle.", "Thank you for reading."]
        listing = Path(self.dir, "record", "record", "claims.csv")
        header, rows = tables.read(listing)
        rows.extend([["approved", line, "", "", "", "", ""] for line in body if line != body[1]])
        listing.write_bytes(tables.data(header, rows))
        letter = PAGE.split("\n## ")[0].rstrip() + "\n\n" + "\n\n".join(body) + "\n"
        storage.add_version(os.path.join(app, "letter.md"), letter, "first letter")
        code, out, err = self.run_cli("finish", app)
        self.assertEqual(code, 0, out + err)
        self.assertIn("track-record take-back %s FILE" % os.path.realpath(app),
                      out.replace(app, os.path.realpath(app)))
        self.assertNotIn("../", out)

    def test_a_near_application_is_named_relative_to_here(self):
        os.chdir(self.dir)
        app = self.started()
        named = application._command_path(app)
        self.assertFalse(os.path.isabs(named), named)
        self.assertNotIn("..", named.split(os.sep))
        self.assertEqual(os.path.realpath(named), os.path.realpath(app))

    @unittest.skipIf(os.name == "nt", "making a symbolic link needs a privilege on Windows")
    def test_a_near_application_reached_through_a_link_is_still_relative(self):
        # macOS keeps temporary folders under /var, a link to /private/var.
        linked = os.path.join(tempfile.mkdtemp(prefix="ctr-link-"), "here")
        self.addCleanup(shutil.rmtree, os.path.dirname(linked), ignore_errors=True)
        os.symlink(self.dir, linked)
        os.chdir(linked)
        app = self.started()
        self.assertEqual(application._command_path(os.path.join(linked, os.path.relpath(app, self.dir))),
                         os.path.relpath(app, self.dir))


class SetupThenStart(StorageCase):
    def test_start_uses_the_folder_setup_made(self):
        folder = os.path.join(self.dir, "record")
        code, out, err = self.run_cli("setup", "--folder", folder)
        self.assertEqual(code, 0, out + err)
        self.write("record/postings/saved.txt", POSTING)
        code, out, err = self.run_cli("start", "--resume", self.write("cv.txt", RESUME),
                                      "--posting", self.write("posting.txt", POSTING))
        self.assertEqual(code, 0, out + err)
        self.assertNotIn("upgrade", out + err)
        self.assertEqual(len(os.listdir(os.path.join(folder, "applications"))), 1)
        self.assertTrue(os.path.isfile(os.path.join(folder, "postings", "saved.txt")))


@unittest.skipIf(os.name == "nt", "making a symbolic link needs a privilege on Windows")
class NewFolderWithSources(StorageCase):
    """A new folder holding only a sources/ folder is a new record folder, not an earlier
    one, so start does not ask for an upgrade."""

    def start_in(self, folder):
        return self.run_cli("start", "--resume", self.write("cv.txt", RESUME), "--posting",
                            self.write("posting.txt", POSTING), "--folder", folder)

    def test_a_linked_sources_outside_is_refused_without_naming_upgrade(self):
        folder = os.path.join(self.dir, "new")
        elsewhere = os.path.join(self.dir, "my-files")
        os.makedirs(folder)
        os.makedirs(elsewhere)
        os.symlink(elsewhere, os.path.join(folder, "sources"))
        code, _out, err = self.start_in(folder)
        self.assertEqual(code, 2, err)
        self.assertIn("outside the record folder", err)
        self.assertNotIn("upgrade", err)
        self.assertEqual(os.listdir(elsewhere), [])

    def test_a_folder_holding_only_sources_starts_a_new_record(self):
        folder = os.path.join(self.dir, "new")
        self.write("new/sources/old-cv.txt", "Ran counts.\n")
        code, out, err = self.start_in(folder)
        self.assertEqual(code, 0, out + err)
        self.assertIn("made your record folder", out)
        self.assertTrue(os.path.isfile(os.path.join(folder, "layout.txt")))
        self.assertEqual(Path(folder, "sources", "old-cv.txt").read_text(encoding="utf-8"),
                         "Ran counts.\n")


class FirstStart(StorageCase):
    """A first start names the folder it made and says how to choose another."""

    LINE = ('later commands will use this record folder without asking; to choose another, '
            'run "track-record setup --folder FOLDER"\n')

    def test_the_first_start_says_where_and_how_to_choose_another(self):
        folder = os.path.join(self.dir, "record")
        code, out, err = self.run_cli("start", "--resume", self.write("cv.txt", RESUME),
                                      "--posting", self.write("posting.txt", POSTING),
                                      "--folder", folder)
        self.assertEqual(code, 0, out + err)
        self.assertIn("made your record folder: %s\n" % folder, out)
        self.assertIn(self.LINE, out)


class Withdrawn(StorageCase):
    """A claim whose approval was withdrawn is not approved, though the list still says so."""

    BULLET = "Counted 900 shelves each week."

    def approved_then_withdrawn(self):
        app = self.started()
        proposal = self.write("record/proposals.txt",
                              "proposed\t%s\tsources/cv.txt\nquote\t%s\n"
                              % (self.BULLET, self.BULLET))
        out = self.run_cli("approve", "--proposals", proposal)[1]
        code = self.run_cli("approve", "--proposals", proposal, "--shown",
                            out.split("shown: ")[1].strip(), "--yes", "1")[0]
        self.assertEqual(code, 0)
        self.assertEqual(self.run_cli("approve", "--withdraw", "1")[0], 0)
        return app

    def test_a_withdrawn_line_on_its_own_is_not_approved(self):
        app = self.approved_then_withdrawn()
        storage.add_version(os.path.join(app, "resume.md"), PAGE, "page form")
        code, out, err = self.run_cli("finish", app)
        self.assertEqual(code, 1, out + err)
        self.assertIn("(withdrawn, entry #1): " + self.BULLET, out)
        self.assertFalse(os.path.exists(os.path.join(app, "final")))

    def test_a_withdrawn_sentence_inside_a_longer_line_is_not_approved(self):
        app = self.approved_then_withdrawn()
        listing = Path(self.dir, "record", "record", "claims.csv")
        header, rows = tables.read(listing)
        rows.append(["approved", "Led the night count."] + [""] * (len(header) - 2))
        listing.write_bytes(tables.data(header, rows))
        page = PAGE.replace(self.BULLET, "Led the night count. " + self.BULLET)
        storage.add_version(os.path.join(app, "resume.md"), page, "page form")
        out = self.run_cli("finish", app)[1]
        self.assertIn("(withdrawn, entry #1)", out)


class OwnColumns(StorageCase):
    """``approve`` writes its rows in the order of the header that is in the table."""

    CLAIM = "Counted 900 shelves each week."

    def proposal(self):
        self.started()
        self.record = Path(self.dir, "record", "record")
        return self.write("record/proposals.txt", "proposed\t%s\tsources/cv.txt\nquote\t%s\n"
                          % (self.CLAIM, self.CLAIM))

    def decide(self, proposal):
        out = self.run_cli("approve", "--proposals", proposal)[1]
        return self.run_cli("approve", "--proposals", proposal, "--shown",
                            out.split("shown: ")[1].strip(), "--yes", "1")

    def test_added_and_moved_columns_still_read(self):
        proposal = self.proposal()
        claim_header = ["mine", "status", "sentence", "quote", "source", "note"]
        record_header = ["decision", "date", "mine", "key", "shown"]
        (self.record / "claims.csv").write_bytes(tables.data(claim_header, []))
        (self.record / "approvals.csv").write_bytes(tables.data(record_header, []))
        code, out, err = self.decide(proposal)
        self.assertEqual(code, 0, out + err)
        header, rows = tables.read(self.record / "claims.csv")
        self.assertEqual(header, claim_header)
        self.assertEqual(rows, [["", "approved", self.CLAIM, self.CLAIM, "sources/cv.txt", ""]])
        code, out, err = self.run_cli("approve", "--withdraw", "1")
        self.assertEqual(code, 0, out + err)
        header, rows = tables.read(self.record / "approvals.csv")
        self.assertEqual([row[0] for row in rows], ["approved", "withdrawn"])
        self.assertEqual([row[2] for row in rows], ["", ""])

    def test_a_table_with_no_column_for_the_evidence_is_left_alone(self):
        proposal = self.proposal()
        before = tables.data(["status", "sentence"], [])
        (self.record / "claims.csv").write_bytes(before)
        ledger = (self.record / "approvals.csv").read_bytes()
        code, out, err = self.decide(proposal)
        self.assertEqual(code, 2, out + err)
        self.assertIn("nothing was changed", err)
        self.assertEqual((self.record / "claims.csv").read_bytes(), before)
        self.assertEqual((self.record / "approvals.csv").read_bytes(), ledger)


class Finished(StorageCase):
    def approve_all(self, app):
        record = os.path.join(self.dir, "record")
        rows = [["approved", "Stock Lead, Example Grocers | 2020 – 2024", "sources/cv.txt",
                 "Stock Lead, Example Grocers (2020 - 2024)", "", "", ""],
                ["approved", "Counted 900 shelves each week.", "sources/cv.txt",
                 "Counted 900 shelves each week.", "", "", ""]]
        with open(os.path.join(record, "record", "claims.csv"), "wb") as handle:
            handle.write(tables.data(list(claims.LIST_COLUMNS), rows))

    def test_finished_files_are_never_written_again(self):
        app = self.started()
        self.approve_all(app)
        storage.add_version(os.path.join(app, "resume.md"), PAGE, "page form")
        final = os.path.join(app, "final")
        # The letter is not written, so finish stops before making anything.
        code, _out, _err = self.run_cli("finish", app)
        self.assertEqual(code, 1, "finish did not stop")
        self.assertFalse(os.path.exists(final), "finish made files")
        letter = PAGE.split("\n## ")[0] + ("\n\nI admire Example Foods.\n\nCounted 900 shelves "
                                           "each week.\n\nI would count every aisle.\n\nThank "
                                           "you for reading.\n")
        storage.add_version(os.path.join(app, "letter.md"), letter, "draft")
        # The letter's lines are not approved: still nothing is made.
        code = self.run_cli("finish", app)[0]
        self.assertEqual(code, 1, "finish did not stop")
        self.assertFalse(os.path.exists(final), "finish made files")

    def test_take_back_adds_a_version_and_keeps_final(self):
        app = self.started()
        os.makedirs(os.path.join(app, "final"))
        sent = self.write(os.path.join(app, "final", "Avery-Quintal-Resume-Example-Foods.md"),
                          PAGE)
        edited = self.write("Avery-Quintal-Resume-Example-Foods.md",
                            PAGE.replace("900", "950"))
        code, out, err = self.run_cli("take-back", app, edited)
        self.assertEqual(code, 0, "the command did not exit 0")
        with open(sent, encoding="utf-8") as handle:
            self.assertTrue(handle.read() == PAGE, "the finished file changed")
        found = storage.versions(os.path.join(app, "resume.md"))
        self.assertTrue(found[-1][1] == PAGE.replace("900", "950"), "the edit was not added")
        self.assertTrue("not approved" in out, "the claim check did not run")

    def test_finishing_after_a_letter_take_back_keeps_the_previous_exports(self):
        app = self.started()
        self.approve_all(app)
        storage.add_version(os.path.join(app, "resume.md"), PAGE, "page form")
        body = ["I admire Example Foods.", "Counted 900 shelves each week.",
                "I would count every aisle.", "Thank you for reading."]
        letter = PAGE.split("\n## ")[0].rstrip() + "\n\n" + "\n\n".join(body) + "\n"
        listing = Path(self.dir, "record", "record", "claims.csv")
        header, rows = tables.read(listing)
        rows.extend([["approved", line, "", "", "", "", ""] for line in body if line != body[1]])
        listing.write_bytes(tables.data(header, rows))
        storage.add_version(os.path.join(app, "letter.md"), letter, "first letter")
        code, out, err = self.run_cli("finish", app)
        self.assertEqual(code, 0, out + err)
        final = Path(app, "final")
        before = {path.name: path.read_bytes() for path in final.iterdir()}
        stem = "Avery-Quintal-Letter-Example-Foods"
        changed = letter.replace("reading.", "reading!")
        # Reproduce the older instructions, which directed people to edit inside final/.
        (final / (stem + "-v1.md")).write_text(changed, encoding="utf-8")
        before[stem + "-v1.md"] = changed.encode("utf-8")
        code, out, err = self.run_cli("take-back", app, str(final / (stem + "-v1.md")))
        self.assertEqual(code, 0, out + err)
        code, out, err = self.run_cli("finish", app, "--letter-version", "v2")
        self.assertEqual(code, 0, out + err)
        self.assertEqual(set(path.name for path in final.iterdir()),
                         set(before) | {stem + "-v2.md", stem + "-v2.pdf"})
        self.assertEqual((final / (stem + "-v2.md")).read_text(encoding="utf-8"), changed)
        self.assertEqual(out.count("words match"), 2, out)
        for name, content in before.items():
            self.assertEqual((final / name).read_bytes(), content, name)
        code, out, err = self.run_cli("finish", app, "--letter-version", "v2")
        self.assertEqual(code, 0, out + err)
        self.assertEqual(len(list(final.iterdir())), 6)


class FinalFiles(StorageCase):
    """finish names every file with its version id and prints what to check before an
    upload. Names, sizes and digests are read back from disk. All text is invented."""

    LETTER_BODY = ["I admire Example Foods.", "Counted 900 shelves each week.",
                   "I would count every aisle.", "Thank you for reading."]
    RESUME_STEM = "Avery-Quintal-Resume-Example-Foods"
    LETTER_STEM = "Avery-Quintal-Letter-Example-Foods"

    def ready(self):
        app = self.started()
        Finished.approve_all(self, app)
        listing = Path(self.dir, "record", "record", "claims.csv")
        header, rows = tables.read(listing)
        rows.extend([["approved", line, "", "", "", "", ""] for line in self.LETTER_BODY
                     if line != self.LETTER_BODY[1]])
        listing.write_bytes(tables.data(header, rows))
        storage.add_version(os.path.join(app, "resume.md"), PAGE, "page form")
        letter = PAGE.split("\n## ")[0].rstrip() + "\n\n" + "\n\n".join(self.LETTER_BODY) + "\n"
        storage.add_version(os.path.join(app, "letter.md"), letter, "first letter")
        return app, Path(app, "final")

    def versioned(self, app):
        names = set()
        for document, stem in (("resume", self.RESUME_STEM), ("letter", self.LETTER_STEM)):
            ident = storage.versions(os.path.join(app, document + ".md"))[-1][0]
            names.update("%s-%s%s" % (stem, ident, end) for end in (".md", ".pdf"))
        return names

    def finish(self, app):
        code, out, err = self.run_cli("finish", app)
        self.assertEqual(code, 0, out + err)
        return out

    def assert_sizes(self, out, paths):
        rows = [[cell.strip() for cell in line.strip("|").split("|")]
                for line in out.split("\n") if line.startswith("| ")]
        self.assertIn(["File", "Bytes", "KiB", "sha256"], rows)
        found = {row[0]: row[1:] for row in rows if len(row) == 4 and re.fullmatch("[0-9a-f]{64}", row[3])}
        want = {}
        for path in paths:
            data = path.read_bytes()
            want[path.name] = [str(len(data)), "%.1f" % (len(data) / 1024),
                               hashlib.sha256(data).hexdigest()]
        self.assertEqual(found, want, out)

    def test_the_first_finish_puts_the_version_id_in_each_name(self):
        app, final = self.ready()
        self.finish(app)
        self.assertEqual(set(os.listdir(final)), self.versioned(app))

    def test_finish_prints_the_size_and_sha256_of_each_file(self):
        app, final = self.ready()
        self.assert_sizes(self.finish(app), list(final.iterdir()))
        # A second run makes nothing and lists the same files.
        self.assert_sizes(self.finish(app), list(final.iterdir()))

    def test_other_files_under_the_plain_name_stay_as_they_are(self):
        app, final = self.ready()
        final.mkdir()
        for end in (".md", ".pdf"):
            (final / (self.RESUME_STEM + end)).write_bytes(b"an earlier file\n")
        out = self.finish(app)
        for end in (".md", ".pdf"):
            self.assertEqual((final / (self.RESUME_STEM + end)).read_bytes(),
                             b"an earlier file\n")
        self.assert_sizes(out, [final / name for name in self.versioned(app)])

    def test_a_plain_pair_of_the_same_version_is_still_found(self):
        app, final = self.ready()
        self.finish(app)
        # As an earlier release left them: the same files under the plain names.
        for path in list(final.iterdir()):
            stem = self.RESUME_STEM if "-Resume-" in path.name else self.LETTER_STEM
            path.rename(final / (stem + path.suffix))
        before = {path.name: path.read_bytes() for path in final.iterdir()}
        out = self.finish(app)
        self.assertEqual({path.name: path.read_bytes() for path in final.iterdir()}, before)
        self.assert_sizes(out, list(final.iterdir()))

    def test_status_and_take_back_read_plain_and_versioned_names(self):
        app, final = self.ready()
        self.finish(app)
        (final / (self.RESUME_STEM + ".pdf")).write_bytes(b"an earlier file\n")
        _info, rows, _warnings = application.status_board(os.path.join(self.dir, "record"), app)
        detail = [row[2] for row in rows if row[0] == "files to send"][0]
        # The other file under the plain name is no version's PDF, so it is not one to send.
        self.assertEqual(set(detail.split(", ")), {
            name for name in self.versioned(app) if name.endswith(".pdf")})
        ident = storage.versions(os.path.join(app, "resume.md"))[-1][0]
        for name in ("%s-%s.md" % (self.RESUME_STEM, ident), self.RESUME_STEM + ".md"):
            edited = self.write(name, PAGE.replace("900", "950"))
            code, out, err = self.run_cli("take-back", app, edited)
            self.assertEqual(code, 0, out + err)
            self.assertIn("resume", out)

    def test_a_different_file_under_a_version_name_is_kept_and_finish_refuses(self):
        app, final = self.ready()
        final.mkdir()
        ident = storage.versions(os.path.join(app, "resume.md"))[-1][0]
        name = "%s-%s.md" % (self.RESUME_STEM, ident)
        (final / name).write_bytes(b"an earlier file\n")
        code, out, err = self.run_cli("finish", app)
        self.assertNotEqual(code, 0, out + err)
        self.assertIn("finished files are kept", out + err)
        self.assertEqual((final / name).read_bytes(), b"an earlier file\n")
        self.assertFalse((final / (name[:-3] + ".pdf")).exists())


class OneClaimsList(StorageCase):
    """Each command reads, and names, the claims list the record folder has."""

    LINES = ["Mira Tern", "mira@example.invalid", "Experience", "Counted 900 shelves each week."]
    SOURCE = ("# Mira Tern\nContact: mira@example.invalid\n\n## Experience\n\n"
              "- Counted 900 shelves each week.\n")

    def folders(self):
        """(record folder, claims list, its bytes with every line approved) of each layout."""
        self.started()
        new = os.path.join(self.dir, "record")
        rows = [["approved", line] + [""] * 5 for line in self.LINES]
        yield new, os.path.join(new, "record", "claims.csv"), tables.data(
            list(claims.LIST_COLUMNS), rows)
        old = os.path.join(self.dir, "old")
        os.makedirs(old)
        yield old, os.path.join(old, "claims-list.txt"), "".join(
            "approved\t%s\n" % line for line in self.LINES).encode("utf-8")

    def test_build_claims_and_setup_use_the_file_the_folder_has(self):
        source = self.write("page.md", self.SOURCE)
        text = self.write("page.txt", "Counted 900 shelves each week.\n")
        for folder, listing, data in self.folders():
            with self.subTest(listing=listing):
                with open(listing, "wb") as handle:
                    handle.write(data)
                self.write("config/config.json", json.dumps(
                    {"config-version": 1, "record-folder": folder}))
                out_path = os.path.join(self.dir, os.path.basename(folder) + ".pdf")
                code, out, err = self.run_cli("build", source, "--out", out_path)
                self.assertIn("claims: OK, all source lines approved", out, err)
                code, out, err = self.run_cli("claims", "--control", "shelves", text)
                self.assertEqual(code, 0, out + err)
                self.assertTrue(err.startswith("using %s (from config " % listing), err)
                code, out, err = self.run_cli("setup", "--show")
                self.assertIn("claims --list: %s (not checked)" % listing, out, err)

    def test_the_build_guide_names_both_lists(self):
        guide = Path(__file__).resolve().parents[1] / "docs" / "guides" / "build.md"
        words = " ".join(guide.read_text(encoding="utf-8").split())
        self.assertIn("`record/claims.csv`, or `claims-list.txt` in an earlier folder", words)


class TitleNeedsAYes(StorageCase):
    """A title line is a claim line: it needs a yes with or without a figure or a first-person
    sentence, and it is never read as a letter's greeting."""

    TITLE = "Award-winning engineer who led the platform team"

    def titled(self, page, title):
        return page.replace("# Avery Quintal\n", "# Avery Quintal\nTitle: %s\n" % title)

    def test_finish_refuses_a_title_line_until_it_is_approved(self):
        app = self.started()
        body = ["I admire Example Foods.", "Counted 900 shelves each week.",
                "I would count every aisle.", "Thank you for reading."]
        letter = PAGE.split("\n## ")[0].rstrip() + "\n\n" + "\n\n".join(body) + "\n"
        listing = Path(self.dir, "record", "record", "claims.csv")
        lines = ["Stock Lead, Example Grocers | 2020 – 2024"] + body
        rows = [["approved", line, "", "", "", "", ""] for line in lines]
        listing.write_bytes(tables.data(list(claims.LIST_COLUMNS), rows))
        storage.add_version(os.path.join(app, "resume.md"), self.titled(PAGE, self.TITLE),
                            "a title line")
        storage.add_version(os.path.join(app, "letter.md"), letter, "first letter")
        code, out, err = self.run_cli("finish", app)
        self.assertEqual(code, 1, out + err)
        self.assertIn("line 2", out + err)
        self.assertIn(self.TITLE, out + err)
        self.assertFalse(os.path.exists(os.path.join(app, "final")), "finish made files")
        listing.write_bytes(tables.data(list(claims.LIST_COLUMNS),
                                        rows + [["approved", self.TITLE, "", "", "", "", ""]]))
        code, out, err = self.run_cli("finish", app)
        self.assertEqual(code, 0, out + err)

    def test_a_title_line_is_never_taken_as_a_letter_greeting(self):
        for title in (self.TITLE, "Hello Team,", "Best regards,"):
            with self.subTest(title=title):
                letter = self.titled("# Avery Quintal\nContact: avery.quintal@example.com\n\n"
                                     "December 14, 2026\n\nDear Team,\n\n"
                                     "Counted 900 shelves each week.\n", title)
                lines = build.parse_source(letter)
                asked = [row[2] for row in application.claim_check(self.dir, lines, "letter")]
                self.assertEqual(asked, [title, "Counted 900 shelves each week."])


class WordSource(StorageCase):
    def test_start_keeps_the_word_original_and_saves_a_quotable_extract(self):
        self.started()
        resume = Path(self.dir, "old-resume.DOCX")
        namespace = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
        paragraphs = "".join("<w:p><w:r><w:t>%s</w:t></w:r></w:p>" % line
                             for line in RESUME.splitlines())
        with zipfile.ZipFile(resume, "w") as archive:
            archive.writestr("word/document.xml", '<w:document xmlns:w="%s"><w:body>%s'
                             '</w:body></w:document>' % (namespace, paragraphs))
        original = resume.read_bytes()
        earlier = Path(self.write("record/sources/old-resume-text.txt", "Earlier source.\n"))
        args = ("start", "--resume", str(resume), "--posting", self.write("posting.txt", POSTING),
                "--folder", os.path.join(self.dir, "record"))
        code, out, err = self.run_cli(*args)
        self.assertEqual(code, 0, out + err)
        relative = "sources/old-resume-text-2.txt"
        self.assertIn(relative, out)
        record = Path(self.dir, "record")
        self.assertEqual((record / "sources" / resume.name).read_bytes(), original)
        self.assertEqual(earlier.read_text(encoding="utf-8"), "Earlier source.\n")
        self.assertEqual((record / relative).read_text(encoding="utf-8"), RESUME)
        code, out, err = self.run_cli(*args)
        self.assertEqual(code, 0, out + err)
        self.assertIn(relative, out)
        header, rows = tables.read(record / "record" / "sources.csv")
        self.assertEqual([row[header.index("path")] for row in rows],
                         ["sources/cv.txt", "sources/" + resume.name, relative])
        self.assertIn("sources/" + resume.name, rows[-1][header.index("note")])

        proposal = self.write("record/proposals.txt",
                              "proposed\tCounted 900 shelves each week.\t%s\n"
                              "quote\tCounted 900 shelves each week.\n" % relative)
        code, out, err = self.run_cli("approve", "--proposals", proposal)
        self.assertEqual(code, 0, out + err)
        self.assertIn("offered #1", out)


class StrictClaims(StorageCase):
    def test_strict_claims_use_the_sources_and_approval_written_for_a_new_record(self):
        self.started()
        proposal = self.write("record/proposals.txt",
                              "proposed\tCounted 900 shelves each week.\tsources/cv.txt\n"
                              "quote\tCounted 900 shelves each week.\n")
        code, out, err = self.run_cli("approve", "--proposals", proposal)
        self.assertEqual(code, 0, out + err)
        shown = out.split("shown: ")[1].strip()
        code, out, err = self.run_cli("approve", "--proposals", proposal, "--shown", shown,
                                      "--yes", "1")
        self.assertEqual(code, 0, out + err)
        code, out, err = self.run_cli("setup", "--show")
        self.assertEqual(code, 0, out + err)
        listing = Path(self.dir, "record", "record", "claims.csv")
        self.assertIn("claims --list: %s" % listing, out)
        draft = self.write("sentences.txt", "Counted 900 shelves each week.\n")
        strict = ("--control", "900 shelves", "--require-local-sources",
                  "--require-approval-record", draft)
        for options in ((), ("--list", str(listing))):
            code, out, err = self.run_cli("claims", *options, *strict)
            self.assertEqual(code, 0, out + err)
            self.assertIn("quotes, approved: 1 found, 0 not found", out)

        code, out, err = self.run_cli("approve", "--withdraw", "1")
        self.assertEqual(code, 0, out + err)
        code, out, err = self.run_cli("claims", *strict)
        self.assertEqual(code, 1, out + err)
        self.assertIn("approval withdrawn, entry #1", out)


class Upgrade(StorageCase):
    def test_upgrade_keeps_the_earlier_files_and_the_same_claims(self):
        folder = os.path.join(self.dir, "old")
        self.write("old/sources/r.txt", "Ran counts.\n")
        listing = ("# a comment\napproved\tRan counts.\tsources/r.txt\tmy note\n"
                   "quote\tRan counts.\nrefused\tWas great, \"truly\".\n")
        self.write("old/claims-list.txt", listing)
        code, _out, _err = self.run_cli("upgrade", "--folder", folder)
        self.assertEqual(code, 0, "the dry run did not exit 0")
        self.assertFalse(os.path.exists(os.path.join(folder, "layout.txt")), "it changed")
        code, out, err = self.run_cli("upgrade", "--folder", folder, "--yes")
        self.assertEqual(code, 0, "the command did not exit 0")
        with open(os.path.join(folder, "claims-list.txt"), encoding="utf-8") as handle:
            self.assertTrue(handle.read() == listing, "the earlier list changed")
        self.assertTrue(claims.load_list(os.path.join(folder, "claims-list.txt"))
                        == claims.load_list(os.path.join(folder, "record", "claims.csv")),
                        "the converted list reads differently")
        self.assertTrue(storage.claims_paths(folder)[0]
                        == os.path.join(folder, "record", "claims.csv"), "the CSV is not used")

    def test_start_refuses_an_earlier_folder_and_moves_nothing(self):
        folder = os.path.join(self.dir, "old")
        self.write("old/claims-list.txt", "approved\tRan counts.\n")
        code, _out, err = self.run_cli("start", "--resume", self.write("cv.txt", RESUME),
                                       "--posting", self.write("p.txt", POSTING),
                                       "--folder", folder)
        self.assertEqual(code, 2, "start did not stop")
        self.assertTrue("upgrade" in err, "the message does not name upgrade")
        self.assertTrue(os.listdir(folder) == ["claims-list.txt"], "the folder changed")


    def test_a_target_that_holds_something_else_stops_before_any_write(self):
        folder = os.path.join(self.dir, "old")
        self.write("old/claims-list.txt", "approved\tRan counts.\n")
        self.write("old/approvals.tsv", "")
        self.write("old/record/approvals.csv", "kept by hand\n")
        code, _out, err = self.run_cli("upgrade", "--folder", folder, "--yes")
        self.assertEqual(code, 2, "upgrade did not stop")
        self.assertTrue("nothing was changed" in err, "the message does not say so")
        self.assertTrue(sorted(os.listdir(os.path.join(folder, "record"))) == ["approvals.csv"],
                        "upgrade wrote a file before it stopped")
        self.assertFalse(os.path.exists(os.path.join(folder, "layout.txt")), "it changed")

    def test_a_retry_keeps_what_an_earlier_attempt_wrote(self):
        folder = os.path.join(self.dir, "old")
        self.write("old/claims-list.txt", "approved\tRan counts.\n")
        converted = tables.data(list(claims.LAYOUT_COLUMNS),
                                application._legacy_claims_rows(
                                    os.path.join(folder, "claims-list.txt")))
        os.makedirs(os.path.join(folder, "record"))
        with open(os.path.join(folder, "record", "claims.csv"), "wb") as handle:
            handle.write(converted)
        code, _out, _err = self.run_cli("upgrade", "--folder", folder, "--yes")
        self.assertEqual(code, 0, "the retry did not finish")
        self.assertTrue(storage.layout_version(folder) == 2, "the folder has no layout")


class DanglingLayoutLink(unittest.TestCase):
    """A layout.txt that is a link leading nowhere is not an earlier folder, so status stops on
    it. layout_version keeps reading it as earlier, as every other command did before."""

    def test_status_refuses_a_dangling_layout_link(self):
        with tempfile.TemporaryDirectory() as folder:
            os.symlink(os.path.join(folder, "nowhere.txt"),
                       os.path.join(folder, storage.LAYOUT_FILE))
            with self.assertRaises(storage.StorageError):
                storage.refuse_dangling_layout(folder)


@unittest.skipIf(getattr(os, "geteuid", lambda: 1)() == 0,
                 "the mode does not stop the root user")
class ReadOnlyStopsFirst(StorageCase):
    """finish, upgrade and start stop at a read-only file they would write before they change
    or make anything else."""

    def snapshot(self):
        """Every file and folder under the test's folder: its mode, and a file's bytes."""
        found = {}
        for path in Path(self.dir).rglob("*"):
            found[str(path)] = (stat.S_IMODE(path.stat().st_mode),
                                path.read_bytes() if path.is_file() else None)
        return found

    def stops_first(self, target, *args):
        """Run with ``target`` read only: the system's refusal of it, and nothing differs."""
        os.chmod(target, 0o444)
        before = self.snapshot()
        code, _out, err = self.run_cli(*args)
        self.assertTrue(self.snapshot() == before, "something was changed or made")
        self.assertEqual(code, 2, "the run did not exit 2")
        self.assertTrue(err == "Stopped: Permission denied: %s\n" % target,
                        "the line does not name the read-only file")

    def test_finish_makes_no_file_at_a_read_only_versions_csv(self):
        app = self.started()
        Finished.approve_all(self, app)
        resume = os.path.join(app, "resume.md")
        storage.add_version(resume, PAGE, "page form")
        code = self.run_cli("finish", app, "--no-letter")[0]
        self.assertEqual(code, 0, "the first finish did not finish")
        storage.add_version(resume, PAGE.replace("0142", "0143"), "a new phone number")
        self.stops_first(os.path.join(app, "versions.csv"), "finish", app, "--no-letter")

    def test_finish_keeps_the_resume_proposals_at_a_read_only_letter_one(self):
        app = self.started()
        documents = (("resume", PAGE + "- Kept the aisles clear.\n"),
                     ("letter", PAGE.split("\n## ")[0].rstrip()
                      + "\n\nCounted 900 shelves each week.\n\nI kept the stock room tidy.\n"))
        for document, text in documents:
            code = self.run_cli("version", app, document, "--from",
                                self.write(document + "-in.md", text), "--change", "a change")[0]
            self.assertEqual(code, 0, "version did not add the version")
        # A file added since puts one more line of each on offer, so finish would write both
        # proposals files again.
        self.write("record/sources/note.txt",
                   "Kept the aisles clear.\nI kept the stock room tidy.\n")
        self.stops_first(os.path.join(app, "letter-v1-proposals.txt"), "finish", app)

    def layout_one(self):
        """A layout 1 folder whose upgrade writes claims.csv, README.md and layout.txt."""
        folder = os.path.join(self.dir, "old")
        self.write("old/layout.txt", "record folder layout 1\n")
        self.write("old/README.md", "My notes.\n")
        columns = [name for name in claims.LAYOUT_COLUMNS if name not in claims.STATEMENT_COLUMNS]
        os.makedirs(os.path.join(folder, "record"))
        Path(folder, "record", "claims.csv").write_bytes(tables.data(columns, []))
        return folder

    def test_upgrade_keeps_the_claims_list_at_a_read_only_readme(self):
        folder = self.layout_one()
        self.stops_first(os.path.join(folder, "README.md"), "upgrade", "--folder", folder,
                         "--yes")

    def test_upgrade_keeps_the_claims_list_at_a_read_only_layout_file(self):
        folder = self.layout_one()
        self.stops_first(os.path.join(folder, "layout.txt"), "upgrade", "--folder", folder,
                         "--yes")

    def test_upgrade_makes_nothing_in_an_earlier_folder_at_a_read_only_readme(self):
        folder = os.path.join(self.dir, "old")
        self.write("old/README.md", "My notes.\n")
        self.stops_first(os.path.join(folder, "README.md"), "upgrade", "--folder", folder,
                         "--yes")

    def test_start_keeps_no_resume_at_a_read_only_source_list(self):
        self.started()
        folder = os.path.join(self.dir, "record")
        self.stops_first(os.path.join(folder, "record", "sources.csv"), "start", "--resume",
                         self.write("second/cv.txt", RESUME.replace("900", "950")), "--posting",
                         self.write("second/posting.txt", POSTING), "--folder", folder)


class SynthesisHeader(StorageCase):
    def test_start_writes_synthesis_headers(self):
        with mock.patch.object(storage, "today", return_value="2026-04-03"):
            app = self.started()
        for kind in ("research", "requirement-map", "connections"):
            with self.subTest(kind=kind):
                text = Path(app, kind + ".md").read_text(encoding="utf-8")
                self.assertEqual(text.split("\n\n", 1)[0],
                                 "Kind: %s\nMade from: none\nMade: 2026-04-03\n---" % kind)

    def test_status_reads_tables_and_verdict_with_and_without_headers(self):
        app = self.started()
        rows = {"research.md": "| New store | Notice | 2026-04-03 |",
                "requirement-map.md": "| Count stock | Shelf counts | on record |"}
        for name, row in rows.items():
            path = Path(app, name)
            text = path.read_text(encoding="utf-8")
            text = text.replace("Verdict: not decided yet", "Verdict: apply")
            divider = "| --- | --- | --- |\n"
            path.write_text(text.replace(divider, divider + row + "\n"), encoding="utf-8")

        for headers in (True, False):
            with self.subTest(headers=headers):
                if not headers:
                    for name in rows:
                        path = Path(app, name)
                        body = path.read_text(encoding="utf-8").split("\n---\n\n", 1)[1]
                        path.write_text(body, encoding="utf-8")
                code, out, err = self.run_cli("status", app)
                self.assertEqual(code, 0, err)
                self.assertRegex(out, r"employer research +\| done +\| research\.md")
                self.assertRegex(out, r"requirement map +\| done +\| requirement-map\.md")
                self.assertRegex(out, r"apply-or-drop verdict +\| done +\| apply +\|")


class PostingHeader(StorageCase):
    def test_the_company_given_is_kept_over_a_posting_that_names_another(self):
        posting = self.write("p.txt", "Company: Other Grocers\nRole: Buyer\n\n" + POSTING)
        code, _out, err = self.run_cli("start", "--resume", self.write("cv.txt", RESUME),
                                       "--posting", posting, "--company", "Acme Grocers",
                                       "--role", "Stock Lead",
                                       "--folder", os.path.join(self.dir, "record"))
        self.assertEqual(code, 0, "start did not finish")
        apps = os.path.join(self.dir, "record", "applications")
        app = os.path.join(apps, os.listdir(apps)[0])
        self.assertTrue(application.meta(app).get("company") == "Acme Grocers",
                        "the posting's own Company line was read as the header")
        code, out, _err = self.run_cli("status", app)
        self.assertEqual(code, 0, "status did not finish")
        self.assertTrue(out.startswith("Stock Lead, Acme Grocers"), "status names another")

    def test_a_line_break_in_a_header_value_is_refused(self):
        for option, value in (("--company", "Acme\nRole: Buyer"), ("--role", "Lead\u2028x"),
                              ("--url", "https://example.invalid/\rCompany: Other")):
            with self.subTest(option=option):
                code, _out, err = self.run_cli(
                    "start", "--resume", self.write("cv.txt", RESUME),
                    "--posting", self.write("p.txt", POSTING), "--company", "Acme",
                    "--role", "Lead", option, value,
                    "--folder", os.path.join(self.dir, "record"))
                self.assertEqual(code, 2, "start did not stop")
                self.assertTrue("line break" in err, "the message does not say why")
                self.assertFalse(os.path.exists(os.path.join(self.dir, "record",
                                                             "applications")),
                                 "start made an application")


class OnlineOnly(StorageCase):
    def test_a_placeholder_without_the_file_is_reported_online_only(self):
        self.write(".cv.txt.icloud", "placeholder")
        with self.assertRaises(application.ApplicationError):
            application.read_text(os.path.join(self.dir, "cv.txt"))
        try:
            application.read_text(os.path.join(self.dir, "cv.txt"))
        except application.ApplicationError as error:
            self.assertTrue("online only" in str(error), "it was reported missing")


class FinishPages(StorageCase):
    def test_a_page_limit_below_one_is_refused(self):
        for option in ("--resume-pages", "--letter-pages"):
            for value in ("0", "-1", "two"):
                with self.subTest(option=option, value=value):
                    code, _out, err = self.run_cli("finish", "anything", option, value)
                    self.assertEqual(code, 2, "finish accepted the limit")
                    self.assertTrue("whole number from 1" in err, "the message does not say")


class PrintedReplacements(StorageCase):
    """build prints five characters the built-in fonts lack as ASCII; finish's check of the
    PDF against the Markdown reads the same five, and nothing else, the same way."""

    CHARS = "→←↔⇒✓"
    CHECK = "PDF text matches the Markdown"

    def lines(self, text):
        return build.parse_source("# Avery Quintal\nContact: avery.quintal@example.com\n"
                                  "- %s\n" % text)

    def compare(self, printed, wanted):
        """The text check of a PDF made from ``printed`` against the page ``wanted``."""
        pdf = os.path.join(self.dir, "page.pdf")
        with open(pdf, "wb") as handle:
            handle.write(build.render_pdf(self.lines(printed)))
        checks = application._check_final(pdf, self.lines(wanted), "", None)
        return [(ok, detail) for name, ok, detail in checks if name == self.CHECK][0]

    def test_each_character_matches_its_own_printed_form(self):
        for char in self.CHARS:
            for text in ("Cut counts from 8 %s 3 an hour", "Marked %sDone on 3 shelves",
                         "Counted 3 shelves %s"):
                with self.subTest(char=char, text=text):
                    ok, detail = self.compare(text % char, text % char)
                    self.assertTrue(ok, detail)

    def test_a_real_difference_on_such_a_line_is_named(self):
        for char in self.CHARS:
            with self.subTest(char=char):
                ok, detail = self.compare("Cut counts from 8 %s 3 an hour" % char,
                                          "Cut counts from 8 %s 4 an hour" % char)
                self.assertFalse(ok, "a different number passed")
                self.assertTrue("expected '4', the PDF has '3'" in detail, detail)

    def test_nothing_else_is_forgiven(self):
        for printed, wanted in (("8 ← 3", "8 → 3"), ("8 - 3", "8 — 3"), ("8 v 3", "8 → 3")):
            with self.subTest(printed=printed, wanted=wanted):
                ok, _detail = self.compare(printed, wanted)
                self.assertFalse(ok, "a different character passed")

    def test_finish_makes_the_files_for_a_page_with_all_five(self):
        app = self.started()
        line = "Moved stock A → B, B ← C, C ↔ D, so D ⇒ E, ✓Checked."
        resume = PAGE + "- %s\n" % line
        body = ["I admire Example Foods.", "Counted 900 shelves each week.",
                "I would count every aisle.", "Thank you for reading."]
        letter = PAGE.split("\n## ")[0].rstrip() + "\n\n" + "\n\n".join(body) + "\n"
        Finished.approve_all(self, app)
        listing = Path(self.dir, "record", "record", "claims.csv")
        header, rows = tables.read(listing)
        rows.extend([["approved", sentence, "", "", "", "", ""]
                     for sentence in [line, body[0], body[2], body[3]]])
        listing.write_bytes(tables.data(header, rows))
        storage.add_version(os.path.join(app, "resume.md"), resume, "page form")
        storage.add_version(os.path.join(app, "letter.md"), letter, "first letter")
        code, out, err = self.run_cli("finish", app)
        self.assertEqual(code, 0, out + err)
        self.assertEqual(out.count("words match"), 2, out)


class SyncConflicts(StorageCase):
    def test_a_conflict_copy_is_reported_not_picked(self):
        self.write("f/claims.csv", "a\n")
        self.write("f/claims (Avery's conflicted copy 2026-01-02).csv", "b\n")
        lines = storage.check_folder(os.path.join(self.dir, "f"))
        self.assertTrue(len(lines) == 1 and "sync conflict" in lines[0], "not reported")


if __name__ == "__main__":
    unittest.main()
