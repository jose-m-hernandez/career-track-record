"""Invented source trees for track-record gather authors."""

import contextlib
import io
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from career_track_record import cli, gather_authors  # noqa: E402


class Authors(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.tree = Path(temp.name).resolve()
        for path, text in {
            "src/a.js": " * @author Pat   Example\n * @created 2013-03-26",
            "src/b.js": "/** @author pat example\n * @created 26MAR2013 */",
            "src/c.py": "# @author Pat Example, Sam Sample\n# @created 26March2013",
            "src/d.ts": "/** @author Sam Sample <sam@example.com>\n * @created 2014/01/09 */",
            "src/e.js": "/** @author Sam Sample\n * @created sometime in spring */",
            "src/f.js": "no header",
            "src/g.js": "/** @created 2013-03-26 */",
            "lib/h.css": "/* @author Sam Sample */",
            "node_modules/i.js": "/** @author Ghost Writer */",
            "src/long.js": "x" * 1600 + "/** @author Late Person */",
        }.items():
            target = self.tree / path
            target.parent.mkdir(exist_ok=True)
            target.write_text(text, encoding="utf-8")
        (self.tree / "src/bad.js").write_bytes(b"\xff\xfe\n/** @author Bad Bytes */")

    def command(self, *args, folder=None):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = cli.main(["gather", "authors", str(folder or self.tree), *args], {})
        return code, out.getvalue(), err.getvalue()

    def test_default(self):
        code, out, err = self.command()
        self.assertEqual(code, 0, "the default tree should produce a report")
        self.assertTrue(err == gather_authors.NOTICE + "\n"
                        and out.startswith("7 files with an @author header under "),
                        "wrong header total or stderr")
        self.assertTrue("3 files with a listed extension had no header; 0 could not be read" in out,
                        "the exclusions do not reconcile")
        self.assertTrue([line for line in out.splitlines() if "\t" in line][1:] == [
            "Sam Sample\t3\t1\t2014-01-09\t2014-01-09",
            "Pat Example\t2\t2\t2013-03-26\t2013-03-26",
            "Bad Bytes\t1\t0\t-\t-",
            "Pat Example, Sam Sample\t1\t1\t2013-03-26\t2013-03-26"],
            "wrong rows, first spelling, dates or tie order")
        self.assertTrue(all(s in out for s in ("later rewrote", "template", "file times",
                                               "group totals can overlap")), "missing limits")

    def test_notice_on_stderr_once_and_stdout_unchanged(self):
        with tempfile.TemporaryDirectory() as name:
            planted = Path(name).resolve()
            (planted / "a.js").write_text("/** @author Ada Quill */", encoding="utf-8")
            (planted / "b.js").write_text("/** @author Alex Rivera */", encoding="utf-8")
            code, out, err = self.command(folder=planted)
            control = gather_authors.run(str(planted))
        self.assertEqual(code, 0, "planted tree refused")
        self.assertEqual(err, gather_authors.NOTICE + "\n", "stderr is not the one notice line")
        self.assertEqual(err.count(gather_authors.NOTICE), 1, "notice not exactly once")
        self.assertTrue(gather_authors.NOTICE not in out, "notice leaked to stdout")
        self.assertEqual(out, control.text, "stdout differs from the report itself")
        self.assertTrue("Ada Quill" in out and "Alex Rivera" in out, "control tree not read")

    def test_groups(self):
        code, out, _ = self.command("--group", "sample", "--group", "PAT")
        self.assertEqual(code, 0, "grouping failed")
        self.assertTrue("group sample: 4 files, 2 dated, 2013-03-26 to 2014-01-09 "
                        "(group totals can overlap)" in out and "group PAT: 3 files, 3 dated" in out,
                        "co-credit or repeated groups counted incorrectly")

    def test_list(self):
        code, out, _ = self.command("--list", "SAMPLE")
        self.assertEqual(code, 0, "listing failed")
        self.assertTrue(out.split("Limits")[0].splitlines()[-4:] ==
                        ["lib/h.css", "src/c.py", "src/d.ts", "src/e.js"], "wrong relative paths")

    def test_longer_head(self):
        code, out, _ = self.command("--head", "5000")
        self.assertEqual(code, 0, "the longer read failed")
        self.assertTrue("Late Person\t1" in out, "late header missed")

    def test_extensions(self):
        code, out, _ = self.command("--ext", "ts", "--list", "sample")
        self.assertEqual(code, 0, "extension selection failed")
        self.assertTrue(out.startswith("1 files with") and "\nsrc/d.ts\n" in out, "wrong selection")

    def test_no_headers(self):
        code, out, _ = self.command("--head", "1")
        self.assertEqual(code, 2, "zero headers passed")
        self.assertTrue("DEAD   " in out and "--ext" in out and "--head" in out and "Limits" in out,
                        "no guidance on a zero")

    def test_missing_directory(self):
        code, out, err = self.command(folder=self.tree / "absent")
        self.assertEqual(code, 2, "missing directory accepted")
        self.assertTrue(not out and "DIR" in err and "absent" in err, "missing directory not named")

    # Known limit: a date tag on the author line is part of the declared name.
    def test_same_line(self):
        (self.tree / "one.rb").write_text("@author Pat Example @created 2013-03-26", encoding="utf-8")
        code, out, _ = self.command("--ext", ".rb")
        self.assertEqual(code, 0, "same-line header refused")
        self.assertTrue("Pat Example @created 2013-03-26\t1\t1" in out, "same-line name truncated")

    def test_invalid_options(self):
        for flag, value in (("--head", "0"), ("--head", "many"), ("--ext", "")):
            with self.subTest(flag=flag, value=value):
                code, out, err = self.command(flag, value)
                self.assertEqual(code, 2, "invalid option passed")
                self.assertTrue(not out and flag in err, "error did not name the flag")

    def test_unreadable(self):
        target = self.tree / "src/a.js"
        target.chmod(0)
        self.addCleanup(target.chmod, 0o600)
        real_open = open

        def read(path, *args, **kwargs):
            if Path(path) == target and os.access(target, os.R_OK):
                # Privileged test runners can still read a mode-zero file.
                raise PermissionError
            return real_open(path, *args, **kwargs)

        with mock.patch.object(gather_authors, "open", read, create=True):
            code, out, _ = self.command()
        self.assertEqual(code, 0, "one unreadable file stopped the report")
        self.assertTrue("6 files with an @author" in out and "1 could not be read" in out,
                        "unreadable file not accounted for")

    def test_control_must_find_the_plant_before_reading_the_tree(self):
        with mock.patch.object(gather_authors, "_scan", return_value=([], 1, 0, 0)) as scan:
            code, out, _ = self.command()
        self.assertEqual(code, 2, "failed control passed")
        self.assertTrue(scan.call_count == 1 and scan.call_args[0][0] != str(self.tree)
                        and out.startswith("DEAD   "), "real tree scanned after failed control")

    def test_skipped_folders_and_links(self):
        for name in (".git", "vendor"):
            (self.tree / name).mkdir()
            (self.tree / name / "copy.js").write_text("@author Ghost Writer", encoding="utf-8")
        (self.tree / "link.js").symlink_to(self.tree / "src/a.js")
        (self.tree / "link").symlink_to(self.tree / "src")
        code, out, _ = self.command()
        self.assertEqual(code, 0, "skipping links failed")
        self.assertTrue(out.startswith("7 files with"), "a skipped file was counted")

    def test_first_tags_and_date_forms(self):
        for i, token in enumerate(("26-mAr-2013", "2013-02-30", "26-March-2013", "03/26/2013")):
            (self.tree / ("%d.rb" % i)).write_text(
                "@author Dana\n@author Other\n@created " + token + "\n@created 2014-01-01",
                encoding="utf-8")
        code, out, _ = self.command("--ext", ".rb,java")
        self.assertEqual(code, 0, "date selection failed")
        self.assertTrue("Dana\t4\t1\t2013-03-26\t2013-03-26" in out, "wrong first tag or date")

    def test_credential_named_file_is_not_opened(self):
        (self.tree / "src/secret-token.js").write_text("/** @author Pat Example */", encoding="utf-8")
        real_open = open
        opened = []

        def record(path, *args, **kwargs):
            opened.append(Path(path).name)
            return real_open(path, *args, **kwargs)

        with mock.patch.object(gather_authors, "open", record, create=True):
            code, out, _ = self.command("--list", "pat")
        self.assertEqual(code, 0, "skipping credential names failed")
        self.assertTrue("1 files skipped because their name looks like a credential" in out,
                        "credential-named file not counted in the new line")
        self.assertTrue(opened, "the mock did not see any file opened")
        self.assertTrue("secret-token.js" not in opened and "secret-token.js" not in out,
                        "credential-named file was read or listed")


if __name__ == "__main__":
    unittest.main()
