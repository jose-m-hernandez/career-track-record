"""Build sources and output refusal, using invented text and no browser."""

import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from career_track_record import build, chrome_print, claims


SOURCE = """\
# Mira Tern
Contact: mira@example.invalid

## Experience
### Monitor, Fen Library | 2022-01 – Present
- Organizes tools & supplies.

Writes the weekly schedule.
"""


class BuildSourceTest(unittest.TestCase):
    def test_uses_only_source_text_and_keeps_line_numbers(self):
        lines = build.parse_source(SOURCE)
        self.assertEqual([line.number for line in lines], [1, 2, 4, 5, 6, 8])
        self.assertEqual([line.kind for line in lines],
                         ["name", "contact", "section", "role", "bullet", "paragraph"])
        html = build.render_html(lines)
        self.assertIn("<li>\u2022 Organizes tools &amp; supplies.</li>", html)
        self.assertNotIn("Contact:", html)
        self.assertLess(html.index("<h3>"), html.index("<li>"))

    def test_unsupported_syntax_points_to_the_source_line(self):
        for text in ("![alt](https://example.invalid/image)", "<script>alert(1)</script>",
                     "```", "---", "**bold**", "  - nested", "1. numbered", "| cell |",
                     "### Role | 2022-17", "A line\nAnother line"):
            with self.subTest(text=text):
                number = 9 if "\n" in text else 8
                with self.assertRaisesRegex(build.BuildError, "line %d:" % number):
                    build.parse_source(SOURCE.replace("Writes the weekly schedule.", text))


    def test_claims_use_approval_status_and_original_line_numbers(self):
        with tempfile.TemporaryDirectory() as folder:
            approved = Path(folder) / "claims-list.txt"
            approved.write_text("approved\torganizes tools & supplies\n"
                                "proposed\tWrites the weekly schedule.\n", encoding="utf-8")
            lines = [(line.number, line.text) for line in build.parse_source(SOURCE)
                     if line.kind in ("bullet", "paragraph", "role")]
            findings = claims.check_source_lines(approved, lines)
        self.assertEqual([(number, reason) for number, reason, _ in findings],
                         [(5, "unlisted"), (8, "proposed, entry #2")])


class BuildOutputTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.out = Path(folder.name) / "document.pdf"
        self.html = self.out.with_suffix(".html")
        self.source = self.out.with_suffix(".md")
        self.source.write_text(SOURCE, encoding="utf-8")
        self.child_env = {"CTR_CONFIG_DIR": folder.name}

    def run_build(self, force=False):
        return build.run(source=self.source, out=self.out, max_pages="1", force=force,
                         environ=self.child_env, renderer="chrome")

    def test_refuses_existing_pdf_or_html_before_starting_chrome(self):
        for path in (self.out, self.html):
            with self.subTest(path=path), patch.object(chrome_print, "print_pdf") as browser:
                path.write_bytes(b"keep")
                result = self.run_build()
                self.assertEqual(result.exit_code, 2)
                self.assertIn("already exists", result.error)
                self.assertEqual(path.read_bytes(), b"keep")
                browser.assert_not_called()
                path.unlink()

    def test_refuses_an_output_created_while_chrome_is_printing(self):
        def print_pdf(_html, pdf, _environ):
            self.out.write_bytes(b"concurrent")
            pdf.write_bytes(b"%PDF-new")

        with patch.object(chrome_print, "print_pdf", side_effect=print_pdf):
            result = self.run_build()
        self.assertEqual(result.exit_code, 2)
        self.assertEqual(self.out.read_bytes(), b"concurrent")

    def test_force_cannot_replace_the_source_through_a_hard_link(self):
        os.link(self.source, self.html)
        result = self.run_build(force=True)
        self.assertEqual(result.exit_code, 2)
        self.assertIn("is the source file", result.error)
        self.assertEqual(self.source.read_text(encoding="utf-8"), SOURCE)

    def test_browser_failure_saves_html_and_preserves_the_old_pdf(self):
        self.out.write_bytes(b"old")
        self.html.write_bytes(b"old fallback")
        with patch.object(chrome_print, "print_pdf",
                          side_effect=chrome_print.PrintError("no browser")):
            result = self.run_build(force=True)
        self.assertEqual(result.exit_code, 2)
        self.assertIn("cannot run: no browser", result.error)
        self.assertIn("page-budget: skipped", result.text)
        self.assertEqual(self.out.read_bytes(), b"old")
        self.assertIn("<h1>Mira Tern</h1>", self.html.read_text(encoding="utf-8"))
        self.assertEqual(self.source.read_text(encoding="utf-8"), SOURCE)


if __name__ == "__main__":
    unittest.main()
