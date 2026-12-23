"""Tests for reading PDFs in ``track-record barred``. All data here is invented.

Most tests put a small stand-in ``pdftotext`` first on PATH; one runs the real program.
No test reads a real list: BARRED_STRINGS_PATH and BARRED_STRINGS are removed from every
environment passed.
"""

import os
import inspect
import shutil
import stat
import sys
import time
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "src")
FX = os.path.join(ROOT, "tests", "fixtures", "barred")
sys.path.insert(0, SRC)

from career_track_record import pdf_text  # noqa: E402
from tests.support import cli as support_cli  # noqa: E402
from tests.support.workspace import Workspace  # noqa: E402

PAD = "Example Corp shipped a reporting tool for teams."
CTRL = ["--control", "Example Corp"]
LIST_L1 = os.path.join(FX, "list-l1.txt")


def page(block):
    return "".join(line + "\n" for line in [PAD] * 12 + list(block) + [PAD] * 12)


def run_cli(args, cwd, path):
    """Run barred in this process, with this process's environment less the two list
    variables, and PATH set to path."""
    env = dict(os.environ)
    env.pop("BARRED_STRINGS_PATH", None)
    env.pop("BARRED_STRINGS", None)
    env["PYTHONPATH"] = SRC
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PATH"] = path
    with mock.patch.dict(os.environ, env, clear=True):
        return support_cli.run_cli(["barred"] + list(args), cwd=cwd)


def stand_in(directory, body):
    path = os.path.join(directory, "pdftotext")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("#!/bin/sh\n" + body)
    os.chmod(path, os.stat(path).st_mode | stat.S_IXUSR | stat.S_IRUSR)


def prints(text):
    assert "'" not in text
    return "printf '%s' '" + text + "'\n"


class PdfSeamCase(unittest.TestCase):
    def setUp(self):
        self._tmp = Workspace().__enter__()
        self.addCleanup(self._tmp.__exit__, None, None, None)
        self.work = os.path.join(str(self._tmp.root), "work")
        self.bin = os.path.join(str(self._tmp.root), "bin")
        self.empty = os.path.join(str(self._tmp.root), "empty")
        for folder in (self.work, self.bin, self.empty):
            os.mkdir(folder)
        for name in ("x.pdf", "X.PDF"):
            with open(os.path.join(self.work, name), "wb") as handle:
                handle.write(b"not really a pdf\n")

    def lists_no_link(self):
        """Put a stand-in pdfinfo that says it is 26.07.0 and lists no link beside the
        stand-in pdftotext (barred.md section 10.11): the real one could not read these
        files."""
        link_list = os.path.join(self.bin, "pdfinfo")
        with open(link_list, "w", encoding="utf-8") as handle:
            handle.write('#!/bin/sh\nif [ "$1" = "-v" ]; then '
                         "echo 'pdfinfo version 26.07.0' >&2; exit 0; fi\n"
                         "echo 'Page  Type          URL'\n")
        os.chmod(link_list, os.stat(link_list).st_mode | stat.S_IXUSR)

    def run_with(self, body, args, name="x.pdf"):
        stand_in(self.bin, body)
        self.lists_no_link()
        path = self.bin + os.pathsep + os.environ.get("PATH", "")
        return run_cli(["--list", LIST_L1] + CTRL + list(args) + [name], self.work, path)

    def test_text_is_read(self):
        code, out, err = self.run_with(prints(page(["a turnkey synergy here"])), [])
        self.assertEqual((code, out, err), (1, "FAIL  x.pdf: 1 entries\n"
                                                "x.pdf:13: entry #1 (1 x)\n", ""))

    def test_extension_is_matched_in_any_case(self):
        code, out, err = self.run_with(prints(page(["a turnkey synergy here"])), [],
                                       name="X.PDF")
        self.assertEqual((code, out, err), (1, "FAIL  X.PDF: 1 entries\n"
                                                "X.PDF:13: entry #1 (1 x)\n", ""))

    def test_strip_comments_never_applies_to_a_pdf(self):
        code, out, err = self.run_with(prints(page(["// turnkey synergy"])),
                                       ["--strip-comments"])
        self.assertEqual((code, out, err), (1, "FAIL  x.pdf: 1 entries\n"
                                                "x.pdf:13: entry #1 (1 x)\n", ""))

    def test_form_feed_between_pages_is_not_a_line_break(self):
        first = "".join(PAD + "\n" for _ in range(12))
        second = "turnkey synergy on page two\n" + "".join(PAD + "\n" for _ in range(12))
        code, out, err = self.run_with(prints(first + "\f" + second + "\f"), [])
        self.assertEqual((code, out, err), (1, "FAIL  x.pdf: 1 entries\n"
                                                "x.pdf:13: entry #1 (1 x)\n", ""))

    def test_pdftotext_failed(self):
        code, out, err = self.run_with("exit 1\n", [])
        self.assertEqual((code, out, err), (2, "DEAD  x.pdf: pdftotext failed\n", ""))

    def test_failed_run_never_passes_a_file(self):
        code, out, err = self.run_with(prints(page(["fine"])) + "exit 3\n", [])
        self.assertEqual((code, out, err), (2, "DEAD  x.pdf: pdftotext failed\n", ""))

    def test_pdftotext_not_found(self):
        code, out, err = run_cli(["--list", LIST_L1] + CTRL + ["x.pdf"], self.work, self.empty)
        self.assertEqual((code, out, err), (2, "DEAD  x.pdf: pdftotext not found\n", ""))

    def test_missing_pdf_cannot_be_read(self):
        stand_in(self.bin, prints(page(["fine"])))
        code, out, err = run_cli(["--list", LIST_L1] + CTRL + ["absent.pdf"], self.work,
                                 self.bin)
        self.assertEqual((code, out, err), (2, "DEAD  absent.pdf: cannot read\n", ""))

    def test_clean_pdf_is_ok(self):
        code, out, err = self.run_with(prints(page(["nothing listed"])), [])
        self.assertEqual((code, err), (0, ""))
        self.assertRegex(out, r"\AOK    x.pdf: 0 of 5 entries \(control found; [0-9]+ chars\)\n\Z")

    def test_a_leading_dash_path_is_passed_safely(self):
        with open(os.path.join(self.work, "-x.pdf"), "wb") as handle:
            handle.write(b"not really a pdf\n")
        body = ('case "$1" in -*) exit 1;; esac\n'
                + prints(page(["turnkey synergy"])))
        code, out, err = self.run_with(body, ["--"], name="-x.pdf")
        self.assertEqual((code, out, err), (1, "FAIL  -x.pdf: 1 entries\n"
                                                "-x.pdf:13: entry #1 (1 x)\n", ""))

    def test_a_leading_dash_path_is_guarded_inside_pdf_text(self):
        # Callers such as the reader harness pass the name as written; the guard is here.
        with open(os.path.join(self.work, "-x.pdf"), "wb") as handle:
            handle.write(b"not really a pdf\n")
        stand_in(self.bin, 'case "$1" in -*) exit 1;; esac\nprintf \'%s\' "$1"\n')
        old_path, old_cwd = os.environ.get("PATH"), os.getcwd()
        try:
            os.environ["PATH"] = self.bin
            os.chdir(self.work)
            self.assertEqual(pdf_text.pdf_text("-x.pdf", timeout=5), "./-x.pdf")
        finally:
            os.chdir(old_cwd)
            if old_path is None:
                del os.environ["PATH"]
            else:
                os.environ["PATH"] = old_path

    def test_module_reasons(self):
        stand_in(self.bin, "exit 1\n")
        old = os.environ.get("PATH")
        try:
            os.environ["PATH"] = self.bin
            with self.assertRaises(pdf_text.PdfTextError) as failed:
                pdf_text.pdf_text(os.path.join(self.work, "x.pdf"))
            os.environ["PATH"] = self.empty
            with self.assertRaises(pdf_text.PdfTextError) as missing:
                pdf_text.pdf_text(os.path.join(self.work, "x.pdf"))
        finally:
            if old is None:
                del os.environ["PATH"]
            else:
                os.environ["PATH"] = old
        self.assertEqual(failed.exception.reason, "failed")
        self.assertEqual(missing.exception.reason, "not found")


    def test_invalid_bytes_become_replacement_characters_and_break_a_match(self):
        with open(os.path.join(self.work, "list.txt"), "w", encoding="utf-8") as handle:
            handle.write("turnkey synergy\n")
        body = (prints("".join(PAD + "\n" for _ in range(12)))
                + "printf 'turnkey syn\\377ergy\\n'\n"
                + prints("".join(PAD + "\n" for _ in range(12))))
        stand_in(self.bin, body)
        self.lists_no_link()
        path = self.bin + os.pathsep + os.environ.get("PATH", "")
        code, out, err = run_cli(["--list", "list.txt"] + CTRL + ["x.pdf"], self.work, path)
        self.assertEqual((code, out, err),
                         (0, "OK    x.pdf: 0 of 1 entries (control found; 1193 chars)\n", ""))

    def test_a_slow_pdftotext_is_stopped_by_the_timeout(self):
        stand_in(self.bin, "exec sleep 5\n")
        old = os.environ.get("PATH")
        started = time.time()
        try:
            os.environ["PATH"] = self.bin + os.pathsep + "/usr/bin:/bin"
            with self.assertRaises(pdf_text.PdfTextError) as slow:
                pdf_text.pdf_text(os.path.join(self.work, "x.pdf"), timeout=1)
        finally:
            if old is None:
                del os.environ["PATH"]
            else:
                os.environ["PATH"] = old
        elapsed = time.time() - started
        self.assertGreaterEqual(elapsed, 0.9)
        self.assertLess(elapsed, 4)
        self.assertEqual(slow.exception.reason, "failed")

    def test_pdftotext_does_not_inherit_stdin(self):
        # The stand-in echoes the first line of its standard input. Standard input of
        # this process is pointed at a file holding "inherited", so a child that
        # inherited it would print that; a child given /dev/null prints nothing.
        feed = os.path.join(self.work, "feed.txt")
        with open(feed, "w", encoding="utf-8") as handle:
            handle.write("inherited\n")
        stand_in(self.bin, "read line\nprintf '%s' \"$line\"\n")
        old_path = os.environ.get("PATH")
        saved = os.dup(0)
        feed_fd = os.open(feed, os.O_RDONLY)
        try:
            os.dup2(feed_fd, 0)
            os.environ["PATH"] = self.bin
            text = pdf_text.pdf_text(os.path.join(self.work, "x.pdf"), timeout=5)
        finally:
            os.dup2(saved, 0)
            os.close(saved)
            os.close(feed_fd)
            if old_path is None:
                del os.environ["PATH"]
            else:
                os.environ["PATH"] = old_path
        self.assertEqual(text, "")

    def test_the_default_timeout_is_60_seconds(self):
        self.assertEqual(inspect.signature(pdf_text.pdf_text).parameters["timeout"].default,
                         60)

    def _call_with_invalid_bytes(self, **kwargs):
        stand_in(self.bin, "printf 'ok \\377\\n'\n")
        old = os.environ.get("PATH")
        try:
            os.environ["PATH"] = self.bin
            return pdf_text.pdf_text(os.path.join(self.work, "x.pdf"), **kwargs)
        finally:
            if old is None:
                del os.environ["PATH"]
            else:
                os.environ["PATH"] = old

    def test_strict_errors_raise_on_invalid_utf8(self):
        with self.assertRaises(UnicodeDecodeError):
            self._call_with_invalid_bytes(errors="strict")

    def test_default_still_replaces_invalid_utf8(self):
        self.assertEqual(self._call_with_invalid_bytes(), "ok �\n")


class RealPdftotextCase(unittest.TestCase):
    def test_real_pdftotext_reads_the_sample(self):
        from tests.test_barred_pdf_layout import as_if_links_were_read
        if shutil.which("pdftotext") is None:
            self.skipTest("pdftotext is not installed")
        result = run_cli(["--list", "list-l1.txt"] + CTRL + ["sample.pdf"], FX,
                         os.environ.get("PATH", ""))
        code, out, err = as_if_links_were_read(result)
        self.assertEqual((code, out, err), (1, "FAIL  sample.pdf: 1 entries\n"
                                                "sample.pdf:13: entry #1 (1 x)\n", ""))


if __name__ == "__main__":
    unittest.main()
