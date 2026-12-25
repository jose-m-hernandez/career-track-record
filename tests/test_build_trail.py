"""The trail row that build adds when it writes a PDF from a page in an application folder, and
the one line it prints about it. All data is invented; each test works in a record folder that
LinkedCase makes, with one application started in it."""

import hashlib
import os
from unittest.mock import patch

from career_track_record import build, chrome_print, trail
from tests.support.linked_case import LinkedCase

PAGE = """\
# Avery Quintal
Contact: avery.quintal@example.invalid

## Experience
### Stock Lead, Example Grocers | 2020 – 2024
- Counted 900 shelves each week.
"""
ADDED = "trail: added a row to this application's trail"
NOT_DIRECT = "trail: no row added: the page is not directly in its application folder"
WARNED = "warning: the step was done, but its row could not be added to trail.csv:"


def lines_of(text):
    return text.splitlines()


class BuildTrailTest(LinkedCase):
    def setUp(self):
        super().setUp()
        self.app = self.started()
        self.out_dir = os.path.join(self.dir, "out")
        os.mkdir(self.out_dir)

    def pdf(self, name):
        return os.path.join(self.out_dir, name)

    def build(self, source, name, *extra):
        """Build to a PDF of this name. A PDF is expected unless the case says it is refused:
        the negative cases below must show the build ran, or an empty run would pass them."""
        result = self.run_cli("build", source, "--out", self.pdf(name), *extra)
        self.assertTrue(os.path.exists(self.pdf(name)), "no PDF: the case proves nothing")
        return result

    def page_in(self, *parts):
        return self.write(os.path.join(self.app, *parts), PAGE)

    def no_trail_line(self, out, err):
        self.assertFalse(ADDED in lines_of(out), "the row was announced")
        self.assertFalse(NOT_DIRECT in lines_of(out), "the page was announced as not direct")
        self.assertFalse("trail:" in out + err, "a trail line was printed")

    def test_a_page_directly_in_the_folder_adds_one_row(self):
        page = self.page_in("page.md")
        before = trail.read(self.app)
        code, out, err = self.build(page, "one.pdf")
        after = trail.read(self.app)
        self.assertEqual(code, 1, "a new application fails its claims check")
        self.assertTrue(len(after) == len(before) + 1, "not exactly one new row")
        row = after[-1]
        self.assertTrue(row["kind"] == "change", "the row is not a change")
        self.assertTrue(row["evidence"] == "page.md", "evidence is not the page name")
        self.assertTrue(row["sha256"] == hashlib.sha256(self.read(page)).hexdigest(),
                        "sha256 is not the page's")
        self.assertTrue(row["what"].startswith("built one.pdf (sha256 "),
                        "what does not name the PDF")
        for cell in row.values():
            self.assertFalse(self.dir in str(cell), "a row holds a full path")
        self.assertTrue(lines_of(out).count(ADDED) == 1, "the added line is not printed once")
        self.assertTrue(err == "", "a warning was printed for a row that was added")

    def test_a_page_edited_while_it_prints_is_recorded_as_it_was_rendered(self):
        page = self.page_in("page.md")
        rendered = self.read(page)

        def print_pdf(_html, pdf, _environ):
            self.write(page, PAGE + "- Counted 40 aisles.\n")
            pdf.write_bytes(build.render_pdf(build.parse_source(PAGE)))

        with patch.object(chrome_print, "print_pdf", side_effect=print_pdf):
            self.build(page, "edited.pdf", "--renderer", "chrome")
        row = trail.read(self.app)[-1]
        self.assertTrue(self.read(page) != rendered, "the page was not edited: nothing is proved")
        self.assertTrue(row["what"].startswith("built edited.pdf (sha256 "), "no build row")
        self.assertTrue(row["sha256"] == hashlib.sha256(rendered).hexdigest(),
                        "sha256 is not that of the page as rendered")

    def test_a_failing_claims_check_is_recorded_and_the_line_comes_before_the_paragraph(self):
        page = self.page_in("page.md")
        code, out, err = self.build(page, "fail.pdf")
        self.assertEqual(code, 1, "a failing claims check did not exit 1")
        self.assertTrue(trail.read(self.app)[-1]["what"].endswith("; a check did not pass"),
                        "the row does not say a check failed")
        lines = lines_of(out)
        passed = [i for i, line in enumerate(lines) if line.startswith("Not passed:")]
        self.assertTrue(len(passed) == 1, "no single Not passed paragraph")
        self.assertTrue(ADDED in lines and lines.index(ADDED) < passed[0],
                        "the added line does not come before the Not passed paragraph")
        self.assertTrue(passed[0] == len(lines) - 1, "the Not passed paragraph is not last")

    def test_a_run_with_no_settings_file_and_exit_zero_says_claims_not_checked(self):
        os.remove(os.path.join(self.dir, "config", "config.json"))
        page = self.page_in("page.md")
        code, out, err = self.build(page, "skipped.pdf")
        self.assertEqual(code, 0, "a run with the claims check skipped did not exit 0")
        self.assertTrue(trail.read(self.app)[-1]["what"].endswith(
            "; no check failed, claims not checked"), "the row does not say claims were skipped")
        self.assertTrue(lines_of(out).count(ADDED) == 1, "the added line is not printed once")

    def test_a_copy_outside_the_record_folder_adds_no_row_and_no_line(self):
        copy = self.write(os.path.join(self.dir, "away", "copy.md"), PAGE)
        before = trail.read(self.app)
        code, out, err = self.build(copy, "copy.pdf")
        self.assertTrue(trail.read(self.app) == before, "a row was added for a copy")
        self.no_trail_line(out, err)

    def test_a_page_in_a_subfolder_adds_no_row_and_prints_not_direct_once(self):
        page = self.page_in("final", "page.md")
        before = trail.read(self.app)
        code, out, err = self.build(page, "final.pdf")
        self.assertTrue(trail.read(self.app) == before, "a row was added for a subfolder page")
        self.assertTrue(lines_of(out).count(NOT_DIRECT) == 1, "not direct is not printed once")
        self.assertFalse(ADDED in lines_of(out), "the added line was printed for no row")

    def test_a_link_from_outside_adds_one_row_and_a_link_inside_to_a_copy_adds_none(self):
        page = self.page_in("page.md")
        link = os.path.join(self.dir, "away", "link.md")
        os.symlink(page, link)
        before = trail.read(self.app)
        self.build(link, "link.pdf")
        after = trail.read(self.app)
        self.assertTrue(len(after) == len(before) + 1, "a link to the page added no row")
        self.assertTrue(after[-1]["evidence"] == "page.md", "the link row names another file")
        copy = self.write(os.path.join(self.dir, "away", "copy.md"), PAGE)
        inner = os.path.join(self.app, "inner.md")
        os.symlink(copy, inner)
        before = trail.read(self.app)
        code, out, err = self.build(inner, "inner.pdf")
        self.assertTrue(trail.read(self.app) == before, "a link to a copy added a row")
        self.no_trail_line(out, err)

    def test_a_page_named_through_dotdot_adds_one_row(self):
        os.mkdir(os.path.join(self.app, "final"))
        self.page_in("page.md")
        through = os.path.join(self.app, "final", "..", "page.md")
        before = trail.read(self.app)
        code, out, err = self.build(through, "dotdot.pdf")
        self.assertTrue(len(trail.read(self.app)) == len(before) + 1,
                        "a page named through .. added no row")
        self.assertTrue(lines_of(out).count(ADDED) == 1, "the added line is not printed once")

    def test_a_folder_named_applications_with_posting_md_alone_gets_no_trail(self):
        loose = os.path.join(self.dir, "loose", "applications", "X")
        self.write(os.path.join(loose, "posting.md"), "Company: Larkfen\n")
        page = self.write(os.path.join(loose, "page.md"), PAGE)
        code, out, err = self.build(page, "loose.pdf")
        self.assertFalse(os.path.exists(os.path.join(loose, trail.FILE)),
                         "a trail was made in a folder that proves nothing")
        self.no_trail_line(out, err)

    def test_an_application_folder_without_posting_md_gets_no_row(self):
        os.remove(os.path.join(self.app, "posting.md"))
        page = self.page_in("page.md")
        before = trail.read(self.app)
        code, out, err = self.build(page, "noposting.pdf")
        self.assertTrue(trail.read(self.app) == before, "a row was added without posting.md")
        self.no_trail_line(out, err)

    def test_an_application_folder_without_the_record_tables_gets_no_row(self):
        os.remove(os.path.join(self.r, "record", "claims.csv"))
        page = self.page_in("page.md")
        before = trail.read(self.app)
        code, out, err = self.build(page, "notables.pdf")
        self.assertTrue(trail.read(self.app) == before, "a row was added without the tables")
        self.no_trail_line(out, err)

    def test_a_refused_run_adds_no_row_and_prints_no_line(self):
        page = self.page_in("page.md")
        before = trail.read(self.app)
        code, out, err = self.run_cli("build", page, "--out", self.pdf("not-a-pdf.txt"))
        self.assertEqual(code, 2, "a run without a .pdf name was not refused")
        self.assertFalse(os.path.exists(self.pdf("not-a-pdf.txt")), "a file was written")
        self.assertTrue(trail.read(self.app) == before, "a refused run added a row")
        self.no_trail_line(out, err)

    def test_a_chrome_run_that_saves_only_html_adds_no_row_and_prints_no_line(self):
        page = self.page_in("page.md")
        self.env["CTR_CHROME"] = os.path.join(self.dir, "no-such-chrome")
        before = trail.read(self.app)
        code, out, err = self.run_cli("build", page, "--out", self.pdf("chrome.pdf"),
                                      "--renderer", "chrome")
        self.assertEqual(code, 2, "a Chrome run that failed did not exit 2")
        self.assertFalse(os.path.exists(self.pdf("chrome.pdf")), "a PDF was written")
        self.assertTrue(trail.read(self.app) == before, "a failed Chrome run added a row")
        self.no_trail_line(out, err)

    def test_a_trail_that_is_a_link_keeps_the_exit_status_and_warns_once(self):
        page = self.page_in("page.md")
        control_code, _out, _err = self.build(page, "control.pdf")
        trail_path = os.path.join(self.app, trail.FILE)
        target = self.live(trail_path)
        kept = self.read(target)
        code, out, err = self.build(page, "linked.pdf")
        self.assertTrue(code == control_code, "the exit status changed with a linked trail")
        warnings = lines_of(err)
        self.assertTrue(len(warnings) == 1, "not one warning line")
        self.assertTrue(warnings[0].startswith(WARNED), "the warning does not name the trail")
        self.assertFalse(ADDED in lines_of(out), "the added line was printed for no row")
        self.assertTrue(self.read(target) == kept, "the linked trail file changed")
