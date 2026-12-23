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
    def print_with(self, script, divisor):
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


if __name__ == "__main__":
    unittest.main()
