"""A record folder with links in it, and a picture of everything a command could change. All
data is invented."""

import contextlib
import io
import os
import shutil
import tempfile
import unittest

from career_track_record import cli

RESUME = """Avery Quintal
avery.quintal@example.com · +1 555 0142
EXPERIENCE
Stock Lead, Example Grocers (2020 - 2024)
• Counted 900 shelves each week.
"""
POSTING = """Inventory Clerk at Example Foods
- Count stock each week
"""


class LinkedCase(unittest.TestCase):
    """self.dir holds the record folder R, a folder away/ for what links lead to, the
    settings folder and the inputs, so one picture of it shows any change."""

    def setUp(self):
        self.dir = os.path.realpath(tempfile.mkdtemp(prefix="ctr-linked-"))
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.env = {"CTR_CONFIG_DIR": os.path.join(self.dir, "config"),
                    "HOME": os.path.join(self.dir, "home")}
        os.mkdir(os.path.join(self.dir, "away"))
        self.folder("R")

    def folder(self, name):
        """Use a new, empty record folder of this name."""
        self.r = os.path.join(self.dir, name)

    def at(self, name):
        return os.path.join(self.r, *name.split("/"))

    def write(self, path, text):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="") as handle:
            handle.write(text)
        return path

    def read(self, path):
        with open(path, "rb") as handle:
            return handle.read()

    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = cli.main(list(args), self.env)
        return code, out.getvalue(), err.getvalue()

    def ran(self, *args):
        code, out, err = self.run_cli(*args)
        self.assertTrue(code == 0, "a command that should succeed did not")
        return out, err

    def setup_folder(self):
        self.ran("setup", "--folder", self.r)

    def start_args(self, resume=None, name="resume.txt"):
        return ("start", "--resume",
                resume or self.write(os.path.join(self.dir, "in", name), RESUME),
                "--posting", self.write(os.path.join(self.dir, "in", "posting.txt"), POSTING),
                "--folder", self.r, "--company", "Example Foods", "--role", "Inventory Clerk")

    def started(self):
        """A set up folder with one application; returns the application folder."""
        self.setup_folder()
        self.ran(*self.start_args())
        apps = self.at("applications")
        return os.path.join(apps, os.listdir(apps)[0])

    def _away(self):
        self.count = getattr(self, "count", 0) + 1
        return os.path.join(self.dir, "away", "a%d" % self.count)

    def live(self, path):
        """Move what is at ``path`` away and link to it; returns where it went."""
        target = self._away()
        os.rename(path, target)
        os.symlink(target, path)
        return target

    def dead(self, path):
        """A link at ``path`` to nothing; returns a function that brings its target back."""
        if os.path.lexists(path):
            target = self.live(path)
            kept = target + ".gone"
            os.rename(target, kept)
            return lambda: os.rename(kept, target)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        os.symlink(self._away(), path)
        return None

    def to_a_folder(self, path):
        """A link at ``path`` to an empty folder, where a file belongs."""
        if os.path.lexists(path):
            os.rename(path, self._away())
        target = self._away()
        os.mkdir(target)
        os.symlink(target, path)

    def picture(self):
        """Every name under self.dir with its bytes, or where it links."""
        found = {}
        for top, folders, files in os.walk(self.dir):
            for name in folders + files:
                path = os.path.join(top, name)
                key = os.path.relpath(path, self.dir)
                if key.split(os.sep)[0] == "in":
                    continue
                if os.path.islink(path):
                    found[key] = ("link", os.readlink(path))
                elif os.path.isdir(path):
                    found[key] = ("folder",)
                else:
                    found[key] = ("file", self.read(path))
        return found

    def stops(self, args, line):
        """``args`` prints exactly ``line``, exits 2 and changes nothing."""
        before = self.picture()
        code, out, err = self.run_cli(*args)
        after = self.picture()
        with self.subTest(err=err, want=line):
            self.assertTrue(err == line + "\n", "not the one signed line on standard error")
            self.assertTrue(out == "", "something went to standard output")
        self.assertEqual(code, 2, "the command did not exit 2")
        self.assertTrue(after == before, "a name, link or byte changed")
