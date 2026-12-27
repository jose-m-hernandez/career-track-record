"""A saved record folder that is not there is not replaced (docs/specs/storage.md, revision 19).
All data is invented."""

import contextlib
import io
import os
import tempfile
import unittest
from unittest import mock

from career_track_record import application, barred, cli, config

# The signed line without its opening, copied from the spec and not from the program.
LINE = ("your record folder is not there: %s. Nothing was written. Connect the drive or restore "
        "the folder, then run this again. To use another folder, run: track-record setup "
        "--folder FOLDER")

RESUME = """Avery Quintal
Contact: avery.quintal@example.com

EXPERIENCE
Stock Lead, Example Grocers, 2020 - 2024
- Counted 900 shelves each week.
"""
POSTING = """Inventory Clerk at Example Foods
- Count stock each week
"""

# Each command that would use the saved folder, and how its line opens.
STOPS = (
    ("Stopped", ("start", "--resume", "cv.txt", "--posting", "posting.txt")),
    ("Stopped", ("status",)),
    ("Stopped", ("status", "job")),
    ("Stopped", ("status", "job", "--versions")),
    ("Stopped", ("upgrade",)),
    ("Stopped", ("upgrade", "--yes")),
    ("Stopped", ("version", "job", "resume", "--from", "cv.txt", "--change", "new")),
    ("Stopped", ("finish", "job")),
    ("Stopped", ("take-back", "job", "cv.txt")),
    ("Stopped", ("report", "job", "--html")),
    ("Stopped", ("drafts", "sends", "job")),
    ("cannot run", ("note", "job", "--kind", "source", "--what", "a thing")),
    ("cannot run", ("trail", "show", "job")),
    ("cannot run", ("trail", "confirm", "job", "t-0001", "--text", "words")),
    ("cannot run", ("answers", "form", "job")),
    ("cannot run", ("find-lines", "--word", "shelves")),
    ("cannot run", ("find-lines", "--word", "shelves", "--not-in", "job")),
    ("cannot run", ("drafts", "after-send", "job")),
)


class SavedFolderMissing(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = os.path.realpath(temp.name)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(self.dir)
        # As if the program sat here: a my-record made by mistake lands in this folder, never
        # in the checkout.
        program = os.path.join(self.dir, "program", "src", "career_track_record",
                               "application.py")
        patch = mock.patch.object(application, "__file__", program)
        patch.start()
        self.addCleanup(patch.stop)
        self.env = {"CTR_CONFIG_DIR": os.path.join(self.dir, "config")}
        self.saved = os.path.join(self.dir, "unplugged", "record")
        self.config = config.write_config(self.saved, self.env)
        for name, text in (("cv.txt", RESUME), ("posting.txt", POSTING)):
            with open(name, "w", encoding="utf-8") as handle:
                handle.write(text)

    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = cli.main(list(args), self.env)
        return code, out.getvalue(), err.getvalue()

    def config_bytes(self):
        with open(self.config, "rb") as handle:
            return handle.read()

    def paths(self):
        return sorted(os.path.join(root, name) for root, folders, files in os.walk(self.dir)
                      for name in folders + files)

    def test_each_command_that_would_use_it_stops_and_writes_nothing(self):
        held, before = self.config_bytes(), self.paths()
        for opening, args in STOPS:
            with self.subTest(args=args):
                want = "%s: %s\n" % (opening, LINE % barred.printed_path(self.saved))
                self.assertEqual(self.run_cli(*args), (2, "", want))
                self.assertEqual(self.config_bytes(), held)
                self.assertEqual(self.paths(), before)

    def test_start_with_a_folder_uses_it_and_leaves_the_saved_choice(self):
        held = self.config_bytes()
        other = os.path.join(self.dir, "other")
        code, out, err = self.run_cli("start", "--resume", "cv.txt", "--posting", "posting.txt",
                                      "--folder", other)
        self.assertEqual((code, err), (0, ""), out)
        self.assertEqual(self.config_bytes(), held)
        self.assertIn('note: your usual record folder is %s; this application is in %s. Run '
                      '"track-record setup --folder %s" to make it the usual one.\n'
                      % (self.saved, other, other), out)
        self.assertEqual(len(os.listdir(os.path.join(other, "applications"))), 1)
        self.assertFalse(os.path.exists(self.saved))


if __name__ == "__main__":
    unittest.main()
