"""The time limit on a Chrome print, using a stand-in browser and no real one.

The limit is not waited out: each test divides whatever timeout chrome_print passes to
subprocess.run, so the 30 seconds that used to apply and the limit now scale together."""

import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from career_track_record import chrome_print  # noqa: E402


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


if __name__ == "__main__":
    unittest.main()
