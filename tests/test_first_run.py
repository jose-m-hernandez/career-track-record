"""What a first real run met after a dry run on invented files (docs/guides/start.md): a
contact line that already says "Contact:", a version refused for its page format, and a fake
reader run counted as a reader test. All data is invented."""

import contextlib
import io
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

from career_track_record import application, claims, cli, pdf_text, storage, tables  # noqa: E402

RESUME = """Avery Quintal
Contact: avery.quintal@example.com | +1 555 0142

EXPERIENCE
Stock Lead, Example Grocers, 2020 - 2024
- Counted 900 shelves each week.
"""
POSTING = """Inventory Clerk at Example Foods
- Count stock each week
"""
LETTER = """# Avery Quintal
Contact: avery.quintal@example.com

Dear hiring team,

I admire Example Foods.

Counted 900 shelves each week.

I would count every aisle.

Thank you for reading.
"""


class FirstRun(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="ctr-first-run-")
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

    def started(self, resume=RESUME):
        code, out, err = self.run_cli("start", "--resume", self.write("cv.txt", resume),
                                      "--posting", self.write("posting.txt", POSTING),
                                      "--folder", os.path.join(self.dir, "record"))
        self.assertEqual(code, 0, out + err)
        apps = os.path.join(self.dir, "record", "applications")
        return os.path.join(apps, os.listdir(apps)[0])

    def approve(self, *sentences):
        listing = Path(self.dir, "record", "record", "claims.csv")
        header, rows = tables.read(listing)
        rows.extend(["approved", sentence, "", "", ""] for sentence in sentences)
        listing.write_bytes(tables.data(header, rows))


class ContactLabel(FirstRun):
    """A résumé whose contact line starts "Contact:" gets one label, not two, in the Markdown
    and in the PDF that finish makes."""

    def test_the_label_is_not_doubled(self):
        for line in ("Contact: avery.quintal@example.com", "contact:avery.quintal@example.com",
                     "CONTACT : avery.quintal@example.com"):
            with self.subTest(line=line):
                page = application.to_build_markdown("Avery Quintal\n%s\n\nSkills\n" % line)
                self.assertIn("\nContact: avery.quintal@example.com\n", page)
                self.assertEqual(page.count("Contact:"), 1, page)

    def test_a_contact_word_later_in_the_line_is_kept(self):
        page = application.to_build_markdown(
            "Avery Quintal\navery.quintal@example.com, Contact: weekdays\n\nSkills\n")
        self.assertIn("Contact: avery.quintal@example.com, Contact: weekdays\n", page)

    def test_the_finished_files_say_contact_once(self):
        app = self.started()
        _ident, text = application.latest(app, "resume")
        self.assertNotIn("Contact: Contact:", text)
        self.assertIn("\nContact: avery.quintal@example.com +1 555 0142\n", text)
        self.approve("Stock Lead, Example Grocers, 2020 - 2024", "Counted 900 shelves each week.",
                     "I admire Example Foods.", "I would count every aisle.",
                     "Thank you for reading.")
        storage.add_version(os.path.join(app, "letter.md"), LETTER, "first letter")
        code, out, err = self.run_cli("finish", app)
        self.assertEqual(code, 0, out + err)
        final = Path(app, "final")
        markdown = final / "Avery-Quintal-Resume-Example-Foods.md"
        self.assertNotIn("Contact: Contact:", markdown.read_text(encoding="utf-8"))
        words = pdf_text.pdf_text(str(markdown.with_suffix(".pdf")))
        self.assertNotIn("Contact", words)
        self.assertIn("avery.quintal@example.com", words)


if __name__ == "__main__":
    unittest.main()
