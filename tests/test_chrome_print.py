"""A Chrome print's time limit, its ways of ending, and what it leaves behind, using a stand-in
browser and no real one.

The full limit is never waited out. A test divides whatever timeout chrome_print passes to
subprocess.run, so the 30 seconds that used to apply and the limit now scale together, or it
sets PRINT_TIMEOUT to a few seconds."""

import errno
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from career_track_record import build, chrome_print  # noqa: E402


WRITE_PDF = """for argument in "$@"; do
  case "$argument" in --print-to-pdf=*) out=${argument#--print-to-pdf=} ;; esac
done
printf '%%PDF-1.4' > "$out"
"""


@unittest.skipIf(os.name == "nt", "the stand-in browser is a shell script")
class PrintTimeLimitTest(unittest.TestCase):
    def print_with(self, script, divisor, stale=None):
        """Print with a shell stand-in; return whether a PDF was written."""
        real_run = subprocess.run

        def scaled_run(args, **options):
            options["timeout"] = options["timeout"] / divisor
            return real_run(args, **options)

        with tempfile.TemporaryDirectory() as folder:
            browser = Path(folder) / "browser"
            browser.write_text("#!/bin/sh\n" + script, encoding="utf-8")
            browser.chmod(0o700)
            html, pdf = Path(folder) / "page.html", Path(folder) / "page.pdf"
            html.write_text("<p>Mira Tern</p>", encoding="utf-8")
            if stale is not None:
                pdf.write_bytes(stale)
            with patch.object(chrome_print.subprocess, "run", scaled_run):
                chrome_print.print_pdf(html, pdf, {"CTR_CHROME": str(browser),
                                                   "PATH": "/usr/bin:/bin"})
            return pdf.is_file()

    def test_a_print_slower_than_the_old_limit_finishes(self):
        # Divided by 30, the old limit is 1 second; the stand-in takes 1.5.
        written = self.print_with("sleep 1.5\n" + WRITE_PDF, 30)
        self.assertTrue(written, "the slow print did not write a PDF")

    def test_a_hung_print_ends_and_says_how_long_it_waited(self):
        with self.assertRaises(chrome_print.PrintError) as caught:
            self.print_with("exec sleep 60\n", 300)
        self.assertTrue(str(caught.exception) == "Chrome or Chromium timed out while printing "
                        "(waited 300 seconds)", "the message for a hung print changed")


FIND_OUT = """for argument in "$@"; do
  case "$argument" in --print-to-pdf=*) out=${argument#--print-to-pdf=} ;; esac
done
"""
WHOLE = "printf '%%PDF-1.4\\n%%%%EOF\\n' > \"$out\"\n"
SIZE = 'n=$(($(wc -c < "$out")))\n'
WROTE = 'echo "$n bytes written to file $out" >&2\n'
WATCHDOG = "echo 'Teardown watchdog expired; recording dump and terminating.' >&2\n"
EXIT_2 = "exit 2\n"
FAILED = "Chrome or Chromium exited with status 2"
AFTER_WATCHDOG = FAILED + ": Teardown watchdog expired; recording dump and terminating."


@unittest.skipIf(os.name == "nt", "the stand-in browser is a shell script")
class NonZeroExitTest(unittest.TestCase):
    """Chrome can write the whole PDF, hang while closing and exit 2."""

    print_with = PrintTimeLimitTest.print_with

    def message_of(self, script, stale=None):
        with self.assertRaises(chrome_print.PrintError) as caught:
            self.print_with(FIND_OUT + script, 1, stale)
        return str(caught.exception)

    def kept(self, script):
        try:
            return self.print_with(FIND_OUT + script, 1)
        except chrome_print.PrintError:
            return False

    def test_a_whole_pdf_with_its_byte_count_is_kept(self):
        self.assertTrue(self.kept(WHOLE + SIZE + WROTE + WATCHDOG + EXIT_2),
                        "a whole PDF was thrown away")

    def test_a_whole_pdf_with_no_newline_after_the_end_mark_is_kept(self):
        script = "printf '%%PDF-1.4\\n%%%%EOF' > \"$out\"\n" + SIZE + WROTE + EXIT_2
        self.assertTrue(self.kept(script), "a whole PDF was thrown away")

    def test_no_pdf_still_raises(self):
        script = 'n=15\n' + WROTE + WATCHDOG + EXIT_2
        self.assertTrue(self.message_of(script) == AFTER_WATCHDOG,
                        "a print with no PDF did not fail as expected")

    def test_a_count_larger_than_the_file_still_raises(self):
        script = WHOLE + SIZE + "n=$((n + 1000))\n" + WROTE + WATCHDOG + EXIT_2
        self.assertTrue(self.message_of(script) == AFTER_WATCHDOG,
                        "a count larger than the file was accepted")

    def test_a_cut_off_file_with_a_matching_count_still_raises(self):
        script = "printf '%%PDF-1.4\\nhalf' > \"$out\"\n" + SIZE + WROTE + WATCHDOG + EXIT_2
        self.assertTrue(self.message_of(script) == AFTER_WATCHDOG,
                        "a file with no end mark was accepted")

    # Known limit: a file that ends exactly at an inner `%%EOF` and whose length matches Chrome's own
    # byte count is kept, because the file is not parsed; this needs Chrome to report a short count,
    # and `build`'s checks still run on it.
    def test_an_end_mark_in_the_middle_still_raises(self):
        script = ("printf '%%PDF-1.4\\n%%%%EOF\\nhalf' > \"$out\"\n" + SIZE + WROTE + WATCHDOG
                  + EXIT_2)
        self.assertTrue(self.message_of(script) == AFTER_WATCHDOG,
                        "an end mark in the middle was accepted")

    def test_a_file_that_is_not_a_pdf_still_raises(self):
        script = "printf 'half\\n%%%%EOF\\n' > \"$out\"\n" + SIZE + WROTE + WATCHDOG + EXIT_2
        self.assertTrue(self.message_of(script) == AFTER_WATCHDOG,
                        "a file that does not start as a PDF was accepted")

    def test_a_whole_file_with_no_byte_count_still_raises(self):
        self.assertTrue(self.message_of(WHOLE + WATCHDOG + EXIT_2) == AFTER_WATCHDOG,
                        "a file with no byte count was accepted")

    def test_a_byte_count_for_another_file_still_raises(self):
        script = (WHOLE + SIZE + 'echo "$n bytes written to file $out.other" >&2\n' + WATCHDOG
                  + EXIT_2)
        self.assertTrue(self.message_of(script) == AFTER_WATCHDOG,
                        "a byte count for another file was accepted")

    def test_a_pdf_already_at_the_path_is_not_kept(self):
        stale = b"%PDF-1.4\n%%EOF\n"
        script = "n=%d\n" % len(stale) + WROTE + WATCHDOG + EXIT_2
        self.assertTrue(self.message_of(script, stale) == AFTER_WATCHDOG,
                        "a PDF from before the run was accepted")

    def test_the_message_ends_with_the_last_non_empty_stderr_line(self):
        script = "printf 'first line\\nlast line\\n\\n   \\n' >&2\n" + EXIT_2
        self.assertTrue(self.message_of(script) == FAILED + ": last line",
                        "the message does not carry the last stderr line")

    def test_control_characters_in_the_stderr_line_are_replaced(self):
        script = "printf 'a\\001b\\033[31mc\\rd\\n' >&2\n" + EXIT_2
        self.assertTrue(self.message_of(script) == FAILED + ": a?b?[31mc?d",
                        "a control character reached the message")

    def test_the_stderr_line_is_cut_to_200_characters(self):
        script = "printf '" + "x" * 300 + "\\n' >&2\n" + EXIT_2
        self.assertTrue(self.message_of(script) == FAILED + ": " + "x" * 200,
                        "the stderr line was not cut to 200 characters")

    def test_no_stderr_leaves_the_message_as_it_was(self):
        self.assertTrue(self.message_of(EXIT_2) == FAILED, "the message changed with no stderr")


HANG = "exec sleep 60\n"
TIMED_OUT = "Chrome or Chromium timed out while printing (waited %d seconds)"
NOTE = "note: the temporary browser profile could not be removed: "
PAGE = "# Mira Tern\nContact: mira@example.invalid\n\n## Experience\n- Organizes tools.\n"
FIND_PROFILE = """for argument in "$@"; do
  case "$argument" in --user-data-dir=*) profile=${argument#--user-data-dir=} ;; esac
done
"""


def leaving(body):
    """Shell for a stand-in that leaves a program running ``body`` until the test ends it, or
    until the test's folder is gone. ``true`` rather than ``:``, whose failed redirection
    ends a shell."""
    return ('here=${0%%/*}\n'
            'true > "$here/flag"\n'
            'true > "$here/started"\n'
            '( while [ -e "$here/flag" ]; do %s; done\n'
            '  true > "$here/ended" ) &\n' % body)


HOLDING_ITS_OUTPUT = leaving("sleep 0.05")
# The names cycle, so the folder stays small; the stand-in ends only once the writing has begun.
WRITING_IN_THE_PROFILE = (
    FIND_PROFILE + "i=0\n"
    + leaving('i=$(( (i + 1) % 500 )); true 2>/dev/null > "$profile/more-$i"')
    + 'while [ ! -e "$profile/more-1" ]; do sleep 0.01; done\n')


@unittest.skipIf(os.name == "nt", "the stand-in browser is a shell script")
class LeftRunningTest(unittest.TestCase):
    """A program the browser leaves running, and a browser that does not close in time."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        # Profiles are made in the test's folder, so one that is left behind goes with it.
        patcher = patch.object(tempfile, "tempdir", folder.name)
        patcher.start()
        self.addCleanup(patcher.stop)
        # Added last, so it runs first: nothing still writes when the folder is removed.
        self.addCleanup(self.end_left_running)
        self.browser = self.folder / "browser"
        # Not page.html: build refuses an existing file where it would keep its HTML.
        self.html, self.out = self.folder / "input.html", self.folder / "page.pdf"
        self.source = self.folder / "page.md"
        self.html.write_text("<p>Mira Tern</p>", encoding="utf-8")
        self.source.write_text(PAGE, encoding="utf-8")

    def end_left_running(self):
        if not (self.folder / "started").exists():
            return
        (self.folder / "flag").unlink(missing_ok=True)
        deadline = time.monotonic() + 30
        while not (self.folder / "ended").exists():
            self.assertTrue(time.monotonic() < deadline, "the program left running did not end")
            time.sleep(0.05)

    def stand_in(self, script):
        """Write the stand-in browser and return the settings that name it."""
        self.browser.write_text("#!/bin/sh\n" + FIND_OUT + script, encoding="utf-8")
        self.browser.chmod(0o700)
        return {"CTR_CHROME": str(self.browser), "PATH": "/usr/bin:/bin",
                "CTR_CONFIG_DIR": str(self.folder)}

    def printed(self, script, limit):
        settings = self.stand_in(script)
        with patch.object(chrome_print, "PRINT_TIMEOUT", limit):
            return chrome_print.print_pdf(self.html, self.out, settings)

    def built(self, script, limit=20):
        settings = self.stand_in(script)
        with patch.object(chrome_print, "PRINT_TIMEOUT", limit):
            return build.run(source=self.source, out=self.out, max_pages=None, force=False,
                             environ=settings, renderer="chrome")

    def notes(self, result):
        return [line for line in result.text.splitlines() if line.startswith(NOTE)]

    def test_a_program_holding_the_output_does_not_cost_the_pdf(self):
        leftover = self.printed(HOLDING_ITS_OUTPUT + WHOLE, 20)
        self.assertTrue(leftover is None, "the profile folder was reported as left behind")
        self.assertTrue(self.out.is_file(), "no PDF")

    def test_a_profile_that_cannot_be_removed_is_forced_and_noted(self):
        # The removal is forced to fail, so the note is certain: this tests the note, not a race.
        plain = self.built(WHOLE)
        self.assertTrue(not self.notes(plain), "a note with nothing left behind")
        self.out.unlink()
        real_cleanup = tempfile.TemporaryDirectory.cleanup
        refused = []

        def cleanup(folder):
            if Path(folder.name).name.startswith("track-record-chrome-"):
                refused.append(folder)
                raise OSError(errno.ENOTEMPTY, "Directory not empty")
            real_cleanup(folder)

        with patch.object(tempfile.TemporaryDirectory, "cleanup", cleanup):
            result = self.built(WHOLE)
        # Kept above until the test ends: a folder object that is garbage-collected removes its
        # folder by itself, and the note must then name a folder that is still there.
        for folder in refused:
            self.addCleanup(real_cleanup, folder)
        self.assertTrue("PDF written: " in result.text, "no PDF line")
        self.assertTrue(self.out.read_bytes() == b"%PDF-1.4\n%%EOF\n", "not the printed PDF")
        self.assertTrue(result.exit_code == plain.exit_code, "the exit status changed")
        notes = self.notes(result)
        self.assertTrue(len(notes) == 1, "not one note line")
        profile = Path(notes[0][len(NOTE):])
        self.assertTrue(profile.name.startswith("track-record-chrome-") and profile.is_dir(),
                        "the note does not name the profile folder")

    def test_a_program_writing_in_the_profile_races_its_removal(self):
        # The stand-in keeps writing in the profile while print_pdf removes it. Either the removal
        # wins (no folder is left, so no note) or the writing makes it fail (the folder is left,
        # and the note names it). Both are right, so both are accepted; any other pairing is a
        # fault. Revisit if the stand-in can be stopped before the removal: then one outcome can
        # be pinned.
        plain = self.built(WHOLE)
        self.assertTrue(not self.notes(plain), "a note with nothing left behind")
        self.out.unlink()
        result = self.built(WRITING_IN_THE_PROFILE + WHOLE)
        self.assertTrue("PDF written: " in result.text, "no PDF line")
        self.assertTrue(self.out.read_bytes() == b"%PDF-1.4\n%%EOF\n", "not the printed PDF")
        self.assertTrue(result.exit_code == plain.exit_code, "the exit status changed")
        left = list(self.folder.glob("track-record-chrome-*"))
        notes = self.notes(result)
        if not left:
            self.assertTrue(not notes, "a note with no profile folder left")
        else:
            self.assertTrue(len(left) == 1, "more than one profile folder left")
            self.assertTrue(len(notes) == 1, "not one note line")
            self.assertTrue(Path(notes[0][len(NOTE):]).name == left[0].name,
                            "the note does not name the profile folder left")

    def test_the_note_is_printed_when_the_print_or_the_publishing_fails(self):
        real_cleanup = tempfile.TemporaryDirectory.cleanup

        def cleanup(folder):
            real_cleanup(folder)
            if Path(folder.name).name.startswith("track-record-chrome-"):
                raise OSError(errno.ENOTEMPTY, "Directory not empty")

        with patch.object(tempfile.TemporaryDirectory, "cleanup", cleanup):
            failed = self.built(EXIT_2)
            self.out.with_suffix(".html").unlink()
            # The output appears while the browser prints, so publishing refuses it.
            refused = self.built(WHOLE + 'printf other > "${0%/*}/page.pdf"\n')
        code = failed.exit_code
        self.assertEqual(code, 2, "a failed print does not exit 2")
        self.assertTrue(failed.error == "cannot run: " + FAILED, "the reason changed")
        self.assertTrue("HTML saved: " in failed.text, "no HTML line")
        self.assertTrue(len(self.notes(failed)) == 1, "not one note after a failed print")
        code = refused.exit_code
        self.assertEqual(code, 2, "a refusal does not exit 2")
        self.assertTrue(refused.error.startswith("cannot run: "), "no refusal")
        self.assertTrue(len(self.notes(refused)) == 1, "not one note with a refusal")
        self.assertTrue(self.out.read_bytes() == b"other", "the other file was replaced")

    def test_a_reported_whole_pdf_is_kept_when_the_browser_does_not_end(self):
        self.printed(WHOLE + SIZE + WROTE + HANG, 3)
        self.assertTrue(self.out.read_bytes() == b"%PDF-1.4\n%%EOF\n", "the PDF was not kept")

    def test_with_no_report_a_failed_print_says_what_it_did_before(self):
        for label, ending, message in (("does not end", HANG, TIMED_OUT % 3),
                                       ("ends non-zero", EXIT_2, FAILED)):
            with self.subTest(label):
                result = self.built(WHOLE + ending, 3)
                code = result.exit_code
                self.assertEqual(code, 2, "a failed print does not exit 2")
                self.assertTrue(result.error == "cannot run: " + message, "the reason changed")
                self.assertFalse(self.out.exists(), "a PDF was kept")
                self.assertTrue(self.out.with_suffix(".html").is_file(), "no HTML")
                self.out.with_suffix(".html").unlink()

    def test_only_a_tail_of_the_error_text_is_read(self):
        noise = "head -c 2097152 /dev/zero >&2\necho >&2\n"
        seen = []
        real = chrome_print._wrote_whole_pdf

        def check(stderr, pdf_path):
            seen.append(len(stderr))
            return real(stderr, pdf_path)

        with patch.object(chrome_print, "_wrote_whole_pdf", check):
            self.printed(WHOLE + SIZE + noise + WROTE + EXIT_2, 20)
        self.assertTrue(self.out.is_file(), "the PDF was not kept")
        self.assertTrue(len(seen) == 1 and seen[0] <= 1 << 20, "the whole error text was read")

    def test_a_wrong_byte_count_is_not_kept(self):
        for label, change, ending, message in (
                ("short, does not end", "n=$((n - 1))\n", HANG, TIMED_OUT % 3),
                ("long, does not end", "n=$((n + 1000))\n", HANG, TIMED_OUT % 3),
                ("short, ends non-zero", "n=$((n - 1))\n", EXIT_2, None)):
            with self.subTest(label):
                with self.assertRaises(chrome_print.PrintError) as caught:
                    self.printed(WHOLE + SIZE + change + WROTE + ending, 3)
                if message is None:
                    self.assertTrue(str(caught.exception).startswith(FAILED + ": "),
                                    "not the message for a non-zero end")
                else:
                    self.assertTrue(str(caught.exception) == message,
                                    "not the message for a print that does not end")


@unittest.skipIf(os.name == "nt", "the stand-in browser is a shell script")
class ArgumentListTest(unittest.TestCase):
    """The browser is started with exactly these arguments: no more, no fewer, in this order."""

    def test_the_browser_is_given_exactly_this_argument_list(self):
        calls, profiles = [], []

        def record(args, **options):
            calls.append(list(args))
            # The error file is opened in the profile, so it names the profile this call used.
            profiles.append(os.path.dirname(options["stderr"].name))
            pdf.write_bytes(b"%PDF-1.4\n%%EOF\n")
            return subprocess.CompletedProcess(args, 0)

        with tempfile.TemporaryDirectory() as folder:
            browser = Path(folder) / "browser"
            browser.write_text("#!/bin/sh\n", encoding="utf-8")
            browser.chmod(0o700)
            html, pdf = Path(folder) / "page.html", Path(folder) / "page.pdf"
            html.write_text("<p>Mira Tern</p>", encoding="utf-8")
            with patch.object(chrome_print.subprocess, "run", record):
                chrome_print.print_pdf(html, pdf, {"CTR_CHROME": str(browser),
                                                   "PATH": "/usr/bin:/bin"})
            self.assertTrue(len(calls) == 1, "not exactly one browser call")
            expected = [
                str(browser),
                "--headless",
                "--no-first-run",
                "--no-default-browser-check",
                "--disable-background-networking",
                "--disable-component-update",
                "--disable-sync",
                "--disable-extensions",
                "--no-pings",
                "--use-mock-keychain",
                "--password-store=basic",
                "--host-resolver-rules=MAP * ~NOTFOUND",
                "--user-data-dir=" + profiles[0],
                "--no-pdf-header-footer",
                "--print-to-pdf=" + str(pdf),
                html.as_uri(),
            ]
            self.assertTrue(calls[0] == expected, "the browser's argument list changed")


if __name__ == "__main__":
    unittest.main()
