"""Data-loss tests for the record folder layout (docs/specs/storage.md): CSV that round trips
every cell, versions that are only added to, finished files that are never written again, an
upgrade that keeps the earlier files and reads back the same claims, and a write that an error
interrupts. All data is invented."""

import contextlib
import io
import os
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

from career_track_record import cli, claims, storage, tables  # noqa: E402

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

    def test_an_interrupted_write_leaves_the_old_file(self):
        path = self.write("keep.csv", "old\n")
        with mock.patch("os.replace", side_effect=OSError("disk full")):
            with self.assertRaises(OSError):
                storage.write_new_or_replace(path, b"new\n")
        with open(path, encoding="utf-8") as handle:
            self.assertTrue(handle.read() == "old\n", "the old file changed")
        self.assertTrue(sorted(os.listdir(self.dir)) == ["keep.csv"], "a scratch file was left")


class Finished(StorageCase):
    def approve_all(self, app):
        record = os.path.join(self.dir, "record")
        rows = [["approved", "Stock Lead, Example Grocers | 2020 – 2024", "sources/cv.txt",
                 "Stock Lead, Example Grocers (2020 - 2024)", ""],
                ["approved", "Counted 900 shelves each week.", "sources/cv.txt",
                 "Counted 900 shelves each week.", ""]]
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


class SyncConflicts(StorageCase):
    def test_a_conflict_copy_is_reported_not_picked(self):
        self.write("f/claims.csv", "a\n")
        self.write("f/claims (Avery's conflicted copy 2026-01-02).csv", "b\n")
        lines = storage.check_folder(os.path.join(self.dir, "f"))
        self.assertTrue(len(lines) == 1 and "sync conflict" in lines[0], "not reported")


if __name__ == "__main__":
    unittest.main()
