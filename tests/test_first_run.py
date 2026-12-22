"""What a first real run met after a dry run on invented files (docs/guides/start.md): a
contact line that already says "Contact:", a version refused for its page format, and a fake
reader run counted as a reader test. All data is invented."""

import contextlib
import io
import os
import re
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
        rows.extend(["approved", sentence, "", "", ""] + [""] * (len(header) - 5)
                    for sentence in sentences)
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
            "Avery Quintal\navery.quintal@example.com, Contact: +1 555 0142\n\nSkills\n")
        self.assertIn("Contact: avery.quintal@example.com, Contact: +1 555 0142\n", page)

    def test_the_finished_files_say_contact_once(self):
        app = self.started()
        _ident, text = application.latest(app, "resume")
        self.assertNotIn("Contact: Contact:", text)
        self.assertIn("\nContact: avery.quintal@example.com · +1 555 0142\n", text)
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



class PageFormatRefusal(FirstRun):
    """A version or a taken-back edit that cannot become a PDF is refused: nothing is added
    and the command exits 2, not 0."""

    NO_CONTACT = "# Avery Quintal\n\nDear hiring team,\n\nI admire Example Foods.\n"

    def test_version_refuses_and_adds_nothing(self):
        app = self.started()
        for document in ("letter", "resume"):
            with self.subTest(document=document):
                before = Path(app, document + ".md")
                kept = before.read_bytes() if before.exists() else None
                code, out, err = self.run_cli("version", app, document, "--from",
                                              self.write("draft.md", self.NO_CONTACT),
                                              "--change", "a draft")
                self.assertEqual(code, 2, out + err)
                self.assertIn("Stopped:", err)
                self.assertIn("add a Contact: line before the body", err)
                self.assertIn("nothing was added", err)
                self.assertEqual(before.read_bytes() if before.exists() else None, kept)

    def test_take_back_refuses_and_adds_nothing(self):
        app = self.started()
        kept = Path(app, "resume.md").read_bytes()
        code, out, err = self.run_cli("take-back", app, self.write(
            "Avery-Quintal-Resume-Example-Foods.md", self.NO_CONTACT))
        self.assertEqual(code, 2, out + err)
        self.assertIn("nothing was added", err)
        self.assertEqual(Path(app, "resume.md").read_bytes(), kept)

    def test_a_version_in_the_page_format_still_exits_0(self):
        app = self.started()
        code, out, err = self.run_cli("version", app, "letter", "--from",
                                      self.write("letter.md", LETTER), "--change", "first")
        self.assertEqual(code, 0, out + err)
        self.assertIn("added letter version v1", out)



class PlainLetter(FirstRun):
    """A cover letter written as plain text is read by fixed rules into the page format."""

    PLAIN = ("Avery Quintal\navery.quintal@example.com | +1 555 0142\n\nDear hiring team,\n\n"
             "I admire Example Foods.\n\nCounted 900 shelves\neach week.\n\n"
             "Sincerely,\nAvery Quintal\n")

    # Known limit: an address block or a date above the greeting, with no blank line between its lines, becomes one paragraph.
    def test_the_plain_form_becomes_the_page_format(self):
        page, note = application.plain_letter(self.PLAIN)
        self.assertEqual(page, "# Avery Quintal\nContact: avery.quintal@example.com · "
                               "+1 555 0142\n\nDear hiring team,\n\nI admire Example Foods."
                               "\n\nCounted 900 shelves each week.\n\nSincerely,\n\n"
                               "Avery Quintal\n")
        self.assertIn("line 2 as your contact line", note)

    def test_a_sign_off_with_no_blank_line_before_it_stands_alone(self):
        text = self.PLAIN.replace("each week.\n\nSincerely,", "each week.\nSincerely,")
        page, note = application.plain_letter(text)
        self.assertEqual(page, application.plain_letter(self.PLAIN)[0])
        self.assertIn("each line from the sign-off on as its own line", note)

    def test_a_letter_in_the_page_format_is_unchanged(self):
        self.assertEqual(application.plain_letter(LETTER), (LETTER, None))

    def test_a_letter_with_no_contact_line_is_left_to_the_page_format_check(self):
        text = "Avery Quintal\n\nDear hiring team,\n\nI admire Example Foods.\n"
        self.assertEqual(application.plain_letter(text), (text, None))

    # Known limit: a plain letter whose only contact line is a town or a bare name of a place is refused.
    def test_a_greeting_is_not_a_contact_line(self):
        app = self.started()
        for head in ("Avery\nDear team,", "Avery\nTo whom it may concern,",
                     "Avery\navery@example.com\nDear team,", "Avery\nHere is my letter"):
            with self.subTest(head=head):
                text = head + "\n\nI wrote this.\n"
                self.assertEqual(application.plain_letter(text), (text, None))
                code, out, err = self.run_cli("version", app, "letter", "--from",
                                              self.write("letter.txt", text), "--change", "x")
                self.assertEqual(code, 2, out + err)
                self.assertFalse(Path(app, "letter.md").exists())

    def test_prose_and_a_bare_at_sign_are_not_contact_lines(self):
        app = self.started()
        for head in ("I work in Florida.", "@", "Unit testing in Node.js.",
                     "We served 10000 clients.", "I worked 2019 - 2023."):
            with self.subTest(head=head):
                text = "Avery\n%s\n\nI wrote this.\n" % head
                self.assertEqual(application.plain_letter(text), (text, None))
                code, out, err = self.run_cli("version", app, "letter", "--from",
                                              self.write("letter.txt", text), "--change", "x")
                self.assertEqual(code, 2, out + err)
                self.assertFalse(Path(app, "letter.md").exists())

    # Known limit: a web address whose top-level name is not on the list (avery.xyz), a bare handle (LinkedIn: averyq), a town with no state code and a ZIP code with no state code are not contact details.
    def test_each_kind_of_contact_detail_is_read(self):
        for contact in ("avery@example.com", "Phone +1 555 0142", "averyquintal.dev",
                        "https://example.org/avery", "LinkedIn: linkedin.com/in/averyq",
                        "12 Elm Street", "12 Elm Street, Apt 4B", "Miami, FL 33101",
                        "Springfield IL 62704", "London SW1A 1AA", "Toronto, ON K1A 0B6",
                        "(555) 010-0142"):
            with self.subTest(contact=contact):
                page, note = application.plain_letter(
                    "Avery\n%s\n\nI wrote this.\n" % contact)
                self.assertIn("Contact: %s\n" % contact, page)

    def test_a_line_made_of_several_contact_items_is_read(self):
        for contact in ("avery@example.com · +1 555 0142 · averyquintal.dev",
                        "Email: avery@example.com, Phone: (555) 010-0142",
                        "12 Elm Street, Fresno, CA 93701-1234, avery@example.com"):
            with self.subTest(contact=contact):
                self.assertTrue(application.is_contact_line(contact))
        page, _note = application.plain_letter(
            "Avery\navery@example.com | +1 555 0142\n\nI wrote this.\n")
        self.assertIn("Contact: avery@example.com · +1 555 0142\n", page)

    def test_a_city_and_state_is_a_contact_item_without_a_postal_code(self):
        for contact in ("Portland, OR", "San Luis Obispo, CA", "Washington, DC",
                        "Portland, OR | a@example.com", "Location: Portland, OR"):
            with self.subTest(contact=contact):
                self.assertTrue(application.is_contact_line(contact))
        for line in ("Led teams, OR so.", "Portland, ZZ", "I moved to Portland, OR",
                     "Portland, or", "Portland, OR so."):
            with self.subTest(line=line):
                self.assertFalse(application.is_contact_line(line))
        page, _note = application.plain_letter(
            "Avery\nPortland, OR | a@example.com\n\nI wrote this.\n")
        self.assertIn("Contact: Portland, OR · a@example.com\n", page)

    def test_a_bullet_separates_contact_items_like_a_bar(self):
        for line in ("Portland, OR • a@example.com • 503-555-0142", "Portland, OR ◦ a@example.com"):
            with self.subTest(line=line):
                self.assertTrue(application.is_contact_line(line))
        self.assertFalse(application.is_contact_line("• a@example.com"))
        page, _note = application.plain_letter(
            "Avery\nPortland, OR • a@example.com • 503-555-0142\n\nI wrote this.\n")
        self.assertIn("Contact: Portland, OR · a@example.com · 503-555-0142\n", page)

    # Known limit: a capitalised line in the shape of an address, such as "5 Years Leading Product Drive" or "Led Teams, FL 33101", is read as a contact line.
    def test_a_sentence_that_mentions_a_contact_detail_is_not_a_contact_line(self):
        for line in ("Built example.com for clients.", "I use GitHub.", "a@b", "GitHub",
                     "Contact: Dear team,", "Mail avery@example.com today",
                     "avery@example.com I led the team", "Led 40 people, averyquintal.dev",
                     "Fresno, since 2019", "We served AI 10000", "3 teams led the way",
                     "2019-2023", "1 2 3 4", "LinkedIn: averyq", ""):
            with self.subTest(line=line):
                self.assertFalse(application.is_contact_line(line))

    def test_every_line_under_the_name_must_be_a_contact_line(self):
        app = self.started()
        for head in ("I use GitHub.", "a@b", "Contact: Dear team,\navery@example.com",
                     "avery@example.com\nI use GitHub.", "Built example.com for clients."):
            with self.subTest(head=head):
                text = "Avery\n%s\n\nI wrote this.\n" % head
                self.assertEqual(application.plain_letter(text), (text, None))
                code, out, err = self.run_cli("version", app, "letter", "--from",
                                              self.write("letter.txt", text), "--change", "x")
                self.assertEqual(code, 2, out + err)
                self.assertFalse(Path(app, "letter.md").exists())

    def test_start_keeps_a_sentence_that_mentions_a_web_address_as_text(self):
        line = "Built example.com for clients."
        app = self.started("Avery Quintal\n%s\n\nEXPERIENCE\n- Counted 900 shelves.\n" % line)
        _ident, text = application.latest(app, "resume")
        self.assertIn("\n%s\n" % line, text)
        self.assertNotIn("Contact: Built", text)
        self.assertIn("proposed\t%s\t" % line,
                      Path(app, "resume-v1-proposals.txt").read_text("utf-8"))

    def test_start_keeps_the_separators_of_a_contact_line(self):
        app = self.started("Avery Quintal\navery@example.com | +1 555 0142\n\nSkills\n")
        _ident, text = application.latest(app, "resume")
        self.assertIn("\nContact: avery@example.com · +1 555 0142\n", text)

    def test_start_reads_a_bullet_between_contact_items_as_a_bar(self):
        app = self.started("Avery Quintal\nPortland, OR • a@example.com • 503-555-0142\n\nSkills\n")
        _ident, text = application.latest(app, "resume")
        self.assertIn("\nContact: Portland, OR · a@example.com · 503-555-0142\n", text)
        self.assertNotIn("Contact: your email and phone", text)

    def test_a_sentence_on_a_contact_line_needs_a_yes(self):
        app = self.started()
        for contact in ("Built example.com for clients.", "I use GitHub.", "a@b"):
            with self.subTest(contact=contact):
                page = LETTER.replace("avery.quintal@example.com", contact)
                code, out, err = self.run_cli("version", app, "letter", "--from",
                                              self.write("letter.md", page), "--change", "x")
                self.assertEqual(code, 0, out + err)
                self.assertRegex(out, r"line 2 \([^)]*\): %s" % re.escape(contact))

    def test_take_back_reads_a_plain_letter(self):
        app = self.started()
        code, out, err = self.run_cli("take-back", app, self.write(
            "Avery-Quintal-Letter-Example-Foods.txt", self.PLAIN))
        self.assertEqual(code, 0, out + err)
        self.assertIn("as a plain letter", out)
        _ident, text = application.latest(app, "letter")
        self.assertEqual(text, application.plain_letter(self.PLAIN)[0])

    def test_a_formal_sign_off_stands_alone(self):
        for sign_off in ("Respectfully,", "Sincerely yours,", "Yours faithfully,",
                         "Cordially,", "All the best,"):
            with self.subTest(sign_off=sign_off):
                page, _note = application.plain_letter(
                    self.PLAIN.replace("each week.\n\nSincerely,", "each week.\n" + sign_off))
                self.assertIn("each week.\n\n%s\n\nAvery Quintal\n" % sign_off, page)

    def test_version_adds_the_plain_letter_and_says_how_it_was_read(self):
        app = self.started()
        code, out, err = self.run_cli("version", app, "letter", "--from",
                                      self.write("letter.txt", self.PLAIN), "--change", "first")
        self.assertEqual(code, 0, out + err)
        self.assertIn("read letter.txt as a plain letter", out)
        _ident, text = application.latest(app, "letter")
        self.assertTrue(text.startswith("# Avery Quintal\nContact: "), text)



class DateAboveGreeting(FirstRun):
    """A line that is only a date, above a letter's greeting, needs no yes and does not stop the
    letter's parts from being read; a sentence with a date in it still needs one."""

    HEAD = "# Avery Quintal\nContact: avery.quintal@example.com\n\n"
    BODY = "Dear Hiring Manager,\n\nI admire Example Foods.\n\nSincerely,\nAvery Quintal\n"

    def version_out(self, app, text):
        code, out, err = self.run_cli("version", app, "letter", "--from",
                                      self.write("letter.md", text), "--change", "x")
        self.assertEqual(code, 0, out + err)
        return out

    def asked(self, out):
        return [line for line in out.splitlines() if line.startswith("  line ")]

    def test_a_date_only_line_above_the_greeting_needs_no_yes(self):
        app = self.started()
        for date in ("December 14, 2026", "14 December 2026", "2026-12-14"):
            with self.subTest(date=date):
                out = self.version_out(app, self.HEAD + date + "\n\n" + self.BODY)
                asked = self.asked(out)
                self.assertFalse(any(date in line or "Dear Hiring Manager" in line
                                     for line in asked), out)
                self.assertIn("letter why them: found", out)

    def test_a_sentence_with_a_date_still_needs_a_yes(self):
        app = self.started()
        out = self.version_out(app, self.HEAD + "On December 14, 2026 I counted shelves.\n\n"
                                    + self.BODY)
        self.assertTrue(any("On December 14, 2026 I counted shelves." in line
                            for line in self.asked(out)), out)

    def test_a_date_line_after_the_greeting_still_needs_a_yes(self):
        app = self.started()
        out = self.version_out(app, self.HEAD + "Dear Hiring Manager,\n\nDecember 14, 2026\n\n"
                                    "I admire Example Foods.\n\nSincerely,\nAvery Quintal\n")
        self.assertTrue(any("December 14, 2026" in line for line in self.asked(out)), out)


class OwnFilesFolder(FirstRun):
    """start lays out a folder that holds only a .DS_Store or the person's own files; only
    claims-list.txt, approvals.tsv or terms.tsv at its top mark an earlier record folder."""

    def test_a_folder_with_a_ds_store_and_your_own_files_is_laid_out(self):
        self.write("record/.DS_Store", "x")
        self.write("record/old-cv.txt", "mine\n")
        app = self.started()
        self.assertTrue(os.path.isdir(app))
        folder = os.path.join(self.dir, "record")
        self.assertTrue(os.path.isfile(os.path.join(folder, storage.LAYOUT_FILE)))
        self.assertEqual(Path(folder, "old-cv.txt").read_text(encoding="utf-8"), "mine\n")

    def test_a_folder_with_an_earlier_claims_list_is_refused(self):
        self.write("record/claims-list.txt", "")
        code, out, err = self.run_cli("start", "--resume", self.write("cv.txt", RESUME),
                                      "--posting", self.write("posting.txt", POSTING),
                                      "--folder", os.path.join(self.dir, "record"))
        self.assertEqual(code, 2, out + err)
        self.assertIn("upgrade --folder", err)


class ReaderTestCount(FirstRun):
    """status counts a reader test only when a real reader read the page: a run with the
    fake reader, or a preview that read nothing, leaves the step open."""

    def reader_row(self, app):
        code, out, err = self.run_cli("status", app)
        self.assertEqual(code, 0, out + err)
        return [line for line in out.splitlines() if line.startswith("| reader test")][0]

    def test_a_fake_reader_run_is_not_a_test(self):
        app = self.started()
        page = self.write("resume-v1.md", application.latest(app, "resume")[1])
        run = os.path.join(app, "tests", "2026-12-15-01")
        code, out, err = self.run_cli("try", page, os.path.join(app, "posting", "posting.txt"),
                                      "--out", run, "--reader", "fake", "--live")
        self.assertEqual(code, 0, out + err)
        self.assertTrue(os.path.isfile(os.path.join(run, "SUMMARY.md")), out + err)
        row = self.reader_row(app)
        self.assertIn("| left ", row)
        self.assertIn("2026-12-15-01: fake reader, not a test", row)

    def test_a_preview_is_not_a_test(self):
        app = self.started()
        self.write(os.path.join(app, "tests", "2026-12-15-01", "panel", "plan.txt"),
                   "reader:\n  reader-1 | claude | not-blind\n")
        row = self.reader_row(app)
        self.assertIn("| left ", row)
        self.assertIn("no reads, a preview", row)

    def test_a_run_whose_reader_failed_the_blindness_check_is_not_a_test(self):
        app = self.started()
        run = os.path.join(app, "tests", "2026-12-15-03")
        self.write(os.path.join(run, "panel", "plan.txt"),
                   "reader:\n  reader-1 | claude | not-blind\n")
        self.write(os.path.join(run, "panel", "result-panel.txt"), "Not counted\n")
        self.write(os.path.join(run, "SUMMARY.md"), "# Résumé reader test\n")
        row = self.reader_row(app)
        self.assertIn("| left ", row)
        self.assertIn("2026-12-15-03: failed the blindness check", row)

    def test_a_planned_reader_that_read_nothing_is_not_counted(self):
        app = self.started()
        run = os.path.join(app, "tests", "2026-12-15-04")
        self.write(os.path.join(run, "panel", "plan.txt"),
                   "reader:\n  reader-1 | claude | not-blind\n")
        self.write(os.path.join(run, "panel", "result-panel.txt"), "Not counted\n")
        self.write(os.path.join(run, "ab", "plan.txt"), "reader:\n  reader-1 | claude\n")
        self.write(os.path.join(run, "SUMMARY.md"), "# Résumé reader test\n")
        row = self.reader_row(app)
        self.assertIn("| left ", row)
        self.assertIn("2026-12-15-04: failed the blindness check", row)

    def test_a_run_with_a_real_reader_counts(self):
        app = self.started()
        run = os.path.join(app, "tests", "2026-12-15-02")
        self.write(os.path.join(run, "panel", "plan.txt"), "reader:\n  reader-1 | claude\n")
        self.write(os.path.join(run, "SUMMARY.md"), "# Résumé reader test\n")
        self.write(os.path.join(app, "tests", "2026-12-15-01", "panel", "plan.txt"),
                   "fake-reader:\n  strong | score 9\n")
        row = self.reader_row(app)
        self.assertIn("| done ", row)
        self.assertIn("2026-12-15-02", row)



class VersionsFile(FirstRun):
    """try names the exact extract command when it is given a versions file, and version
    prints the same command for the version it added."""

    def test_try_gives_the_extract_command_and_the_command_works(self):
        app = self.started()
        resume = os.path.join(app, "resume.md")
        posting = os.path.join(app, "posting", "posting.txt")
        code, out, err = self.run_cli("try", resume, posting, "--out",
                                      os.path.join(self.dir, "run"))
        self.assertEqual(code, 2, out + err)
        command = "track-record drafts extract %s v1 --out %s" % (
            resume, os.path.join(app, "resume-v1.md"))
        self.assertIn(command, err)
        code, out, err = self.run_cli(*command.split()[1:])
        self.assertEqual(code, 0, out + err)
        code, out, err = self.run_cli("try", os.path.join(app, "resume-v1.md"), posting,
                                      "--out", os.path.join(self.dir, "run"))
        self.assertEqual(code, 0, out + err)

    def test_version_prints_the_extract_command(self):
        app = self.started()
        code, out, err = self.run_cli("version", app, "letter", "--from",
                                      self.write("letter.md", LETTER), "--change", "first")
        self.assertEqual(code, 0, out + err)
        self.assertIn("write it out first: track-record drafts extract %s v1 --out %s"
                      % (os.path.join(app, "letter.md"), os.path.join(app, "letter-v1.md")),
                      out)


class SecondStart(FirstRun):
    """A second start for the same company and role says it made a second folder."""

    def test_a_second_start_names_both_folders(self):
        first = self.started()
        code, out, err = self.run_cli("start", "--resume", self.write("cv.txt", RESUME),
                                      "--posting", self.write("posting.txt", POSTING),
                                      "--folder", os.path.join(self.dir, "record"))
        self.assertEqual(code, 0, out + err)
        base = os.path.basename(first)
        self.assertIn("note: a folder for this application already exists, %s, so this start "
                      "made a second one, %s; \"track-record status\" with no application "
                      "lists both as their own applications.\n"
                      % (os.path.join("applications", base),
                         os.path.join("applications", base + "-2")), out)
        listing = self.run_cli("status")[1]
        self.assertIn(base + " ", listing)
        self.assertIn(base + "-2 ", listing)


class BuildOnAVersionsFile(FirstRun):
    """build on a versions file names the drafts extract route instead of "start with # Name"."""

    def test_build_on_the_versions_file_names_the_extract_command(self):
        app = self.started()
        versions = os.path.join(app, "resume.md")
        code, out, err = self.run_cli("build", versions, "--out",
                                      os.path.join(self.dir, "resume.pdf"))
        self.assertEqual(code, 2, out + err)
        self.assertEqual(err, "cannot run: %s is a versions file, not a page; write one version "
                              "out as a page first, then build that file: track-record drafts "
                              "extract %s v1 --out %s\n"
                         % (versions, versions, os.path.join(app, "resume-v1.md")))
        self.assertFalse(os.path.exists(os.path.join(self.dir, "resume.pdf")))

    def test_build_help_says_what_build_and_finish_each_make(self):
        code, out, err = self.run_cli("build", "--help")
        self.assertEqual((code, err), (0, ""))
        said = " ".join(out.split())
        self.assertIn("build makes a PDF from the Markdown you already have and leaves that "
                      "file as it is. For an application, finish makes the two files to send, "
                      "the Markdown and the PDF, and checks one against the other.", said)


class ContactPlaceholder(FirstRun):
    """start says when v1 holds the contact placeholder, and where; when it is written is
    unchanged (docs/decisions/2026-12-15-a-plain-letter-needs-a-contact-line.md)."""

    NO_CONTACT = RESUME.replace("Contact: avery.quintal@example.com | +1 555 0142\n",
                                "Springfield\n")

    def start_output(self, resume):
        code, out, err = self.run_cli("start", "--resume", self.write("cv.txt", resume),
                                      "--posting", self.write("posting.txt", POSTING),
                                      "--folder", os.path.join(self.dir, "record"))
        self.assertEqual(code, 0, out + err)
        apps = os.path.join(self.dir, "record", "applications")
        return out, os.path.join("applications", os.listdir(apps)[0], "resume.md")

    def test_start_names_the_placeholder_and_its_line(self):
        out, versions = self.start_output(self.NO_CONTACT)
        self.assertIn("note: no contact line was found in your résumé, so v1 holds a "
                      "placeholder to replace with your own contact details: \"Contact: your "
                      "email and phone\" at %s line 8.\n" % versions, out)
        lines = Path(self.dir, "record", versions).read_text(encoding="utf-8").split("\n")
        self.assertEqual(lines[6:8], ["# Avery Quintal", "Contact: your email and phone"])

    REPLACE = "replace \"Contact: your email and phone\" with your own contact details"

    def test_the_placeholder_is_never_offered_for_approval(self):
        # A source that holds the same words, so that the line could be quoted.
        self.write("record/sources/note.txt", "your email and phone\n")
        out, versions = self.start_output(self.NO_CONTACT)
        self.assertIn("line 2 is the contact placeholder, not a claim: " + self.REPLACE, out)
        self.assertNotIn("line 2: your email and phone", out)
        app = os.path.dirname(os.path.join(self.dir, "record", versions))
        for proposals in Path(app).glob("*-proposals*.txt"):
            self.assertNotIn("your email and phone", proposals.read_text(encoding="utf-8"))

    def test_finish_says_to_replace_the_placeholder(self):
        app = self.started(self.NO_CONTACT)
        code, out, err = self.run_cli("finish", app)
        self.assertEqual(code, 1, out + err)
        self.assertIn("- resume v1 line 2 is the contact placeholder: " + self.REPLACE, out)
        self.assertIn("track-record version", out)
        self.assertNotIn("line 2 is not approved", out)

    def test_finish_fails_on_the_placeholder_even_when_it_was_approved(self):
        app = self.started(self.NO_CONTACT)
        self.approve("your email and phone", "Springfield",
                     *[line[2:] for line in Path(app, "resume.md").read_text("utf-8").split("\n")
                       if line.startswith("- ")])
        code, out, err = self.run_cli("finish", app)
        self.assertEqual(code, 1, out + err)
        self.assertIn("resume v1 line 2 is the contact placeholder", out)
        self.assertFalse(os.path.isdir(os.path.join(app, "final")))

    def versioned(self, app):
        page = "# Avery Quintal\nContact: your email and phone\n\n## Skills\n\n- Excel and SQL\n"
        code, out, err = self.run_cli("version", app, "resume", "--from",
                                      self.write("edited.md", page), "--change", "x")
        self.assertEqual(code, 0, out + err)
        return out

    def test_version_does_not_list_the_placeholder_as_an_unapproved_claim(self):
        out = self.versioned(self.started(self.NO_CONTACT))
        self.assertNotIn("(unlisted): your email and phone", out)
        self.assertIn("line 2: the contact placeholder, not a claim", out)
        self.assertIn(self.REPLACE, out)

    def test_version_says_to_replace_an_approved_placeholder(self):
        app = self.started(self.NO_CONTACT)
        self.approve("your email and phone", "Excel and SQL")
        out = self.versioned(app)
        self.assertIn("claim check: every line is approved", out)
        self.assertIn("line 2 is the contact placeholder, not a claim: " + self.REPLACE, out)

    def test_a_resume_with_a_contact_line_gets_no_note(self):
        out, versions = self.start_output(RESUME)
        self.assertNotIn("no contact line was found", out)
        self.assertNotIn("your email and phone",
                         Path(self.dir, "record", versions).read_text(encoding="utf-8"))


class JobLines(FirstRun):
    """Job lines and skills lines need a yes like any other line, and start offers every line
    kept word for word from the résumé for approval in one step that lists each line."""

    # Known limit: a line is offered whole, so a line holding two claims is offered as one.

    RESUME = RESUME + "\nSKILLS\nShelf counts, cycle counts, reorder reports\nExcel, SQL\n"

    def proposals(self, app):
        return Path(app, "resume-v1-proposals.txt")

    def test_start_says_job_lines_need_a_yes_and_writes_the_proposals(self):
        out = self.run_cli("start", "--resume", self.write("cv.txt", self.RESUME),
                           "--posting", self.write("posting.txt", POSTING),
                           "--folder", os.path.join(self.dir, "record"))[1]
        self.assertIn("job lines (title, employer, dates) and skills lines included", out)
        self.assertIn("approve in one step: 3 of the 4 lines not approved yet are word for "
                      "word", out)
        self.assertIn("  It shows each line and where it is found.", out)
        self.assertIn("1 line under three words cannot be proposed", out)
        apps = os.path.join(self.dir, "record", "applications")
        text = self.proposals(os.path.join(apps, os.listdir(apps)[0])).read_text("utf-8")
        self.assertIn("proposed\tStock Lead, Example Grocers, 2020 - 2024\tsources/cv.txt\n"
                      "quote\tStock Lead, Example Grocers, 2020 - 2024\n", text)
        self.assertIn("Shelf counts, cycle counts, reorder reports", text)
        self.assertNotIn("Excel, SQL", text)

    def test_one_approve_step_lists_each_line_and_clears_them(self):
        app = self.started(self.RESUME)
        proposals = str(self.proposals(app))
        code, listing, err = self.run_cli("approve", "--proposals", proposals)
        self.assertEqual(code, 0, listing + err)
        for line in ("Stock Lead, Example Grocers, 2020 - 2024",
                     "Counted 900 shelves each week.",
                     "Shelf counts, cycle counts, reorder reports"):
            self.assertIn("    sentence: %s\n" % line, listing)
        shown = listing.split("shown: ")[1].strip()
        code, out, err = self.run_cli("approve", "--proposals", proposals, "--shown", shown,
                                      "--yes", "1,2,3")
        self.assertEqual(code, 0, out + err)
        status = self.run_cli("status", app)[1]
        self.assertIn("v1: 1 line not approved", status)
        self.approve("Excel, SQL")
        self.assertIn("v1: every line approved", self.run_cli("status", app)[1])

    def test_start_and_status_count_the_same_lines_not_approved(self):
        # The rule: start, status, version and finish print one count of lines not approved,
        # a line counted once however many of its sentences are not approved.
        app = self.started(self.RESUME + "Ran stock rooms. Trained new staff.\n")
        record = os.path.join(self.dir, "record")
        text = application.latest(app, "resume")[1]
        out = "\n".join(application.approval_offer(record, app, "resume", "v1", text))
        self.assertIn("approve in one step: 4 of the 5 lines not approved yet", out)
        self.assertIn("v1: 5 lines not approved", self.run_cli("status", app)[1])

    def test_a_count_with_nothing_to_propose_still_names_the_total(self):
        app = self.started(self.RESUME)
        record = os.path.join(self.dir, "record")
        self.approve("Stock Lead, Example Grocers, 2020 - 2024", "Counted 900 shelves each week.",
                     "Shelf counts, cycle counts, reorder reports")
        text = application.latest(app, "resume")[1]
        out = application.approval_offer(record, app, "resume", "v1", text)
        self.assertEqual(out[0], "1 line not approved yet; none can be proposed in one step:")
        self.assertIn("v1: 1 line not approved", self.run_cli("status", app)[1])

    def test_finish_names_the_next_step_for_a_line_not_approved(self):
        app = self.started(self.RESUME)
        code, out, err = self.run_cli("finish", app)
        self.assertEqual(code, 1, out + err)
        self.assertIn("is not approved (unlisted): Excel, SQL\n", out)
        self.assertIn("Next: approve a line with track-record approve --proposals FILE, which "
                      "lists it, then the same command with --shown and --yes "
                      "(docs/guides/approve.md); a line under three words cannot be proposed, "
                      "so reword it into a longer line or drop it, then add the edited file "
                      "with: track-record version %s resume --from FILE --change \"what "
                      "changed\"\n" % app, out)

    def test_the_proposals_file_is_written_again_when_the_offer_changes(self):
        app = self.started(self.RESUME)
        record = os.path.join(self.dir, "record")
        self.approve("Stock Lead, Example Grocers, 2020 - 2024")
        text = application.latest(app, "resume")[1]
        out = "\n".join(application.approval_offer(record, app, "resume", "v1", text))
        self.assertIn("approve in one step: 2 of the 3 lines", out)
        written = self.proposals(app).read_text("utf-8")
        self.assertEqual(written.count("proposed\t"), 2)
        self.assertNotIn("Stock Lead", written)

    def test_each_source_is_read_once_however_many_lines_are_checked(self):
        from unittest import mock
        from career_track_record import quote_check
        app = self.started(self.RESUME)
        for number in range(4):
            self.write("record/sources/other-%d.txt" % number, "Nothing that matches.\n")
        self.proposals(app).unlink()
        reads = []
        real = quote_check._source_text

        def counted(path, data=None):
            reads.append(path)
            return real(path, data)

        with mock.patch.object(quote_check, "_source_text", counted):
            application.approval_offer(os.path.join(self.dir, "record"), app, "resume", "v1",
                                       application.latest(app, "resume")[1])
        self.assertEqual(sorted(reads), sorted(set(reads)))
        self.assertTrue(self.proposals(app).is_file())

    def test_a_line_not_in_sources_is_not_offered(self):
        app = self.started()
        page = application.latest(app, "resume")[1].replace(
            "Counted 900 shelves each week.", "Counted 950 shelves each week.")
        out = self.run_cli("version", app, "resume", "--from", self.write("r2.md", page),
                           "--change", "a new count")[1]
        text = Path(app, "resume-v2-proposals.txt").read_text("utf-8")
        self.assertNotIn("950", text)
        self.assertIn("Stock Lead, Example Grocers", text)
        self.assertIn("1 line is not offered", out)

    def test_the_refusal_quotes_each_letter_line_that_is_in_no_source(self):
        app = self.started()
        record = os.path.join(self.dir, "record")
        letter = LETTER.replace("Thank you for reading.", "Sincerely,")
        out = "\n".join(application.approval_offer(record, app, "letter", "v1", letter))
        self.assertIn("2 lines are not offered", out)
        self.assertIn("line 6: I admire Example Foods.", out)
        self.assertIn("line 10: I would count every aisle.", out)
        long = ("I would count every aisle " + "and every shelf " * 8).strip()
        out = "\n".join(application.approval_offer(
            record, app, "letter", "v1", letter.replace("I would count every aisle.", long + ".")))
        self.assertIn("line 10: " + long[:80] + "...", out)
        self.assertNotIn(long[:81], out)

    def test_the_refusal_points_to_a_note_of_your_own_and_the_guide_says_so(self):
        app = self.started()
        out = "\n".join(application.approval_offer(
            os.path.join(self.dir, "record"), app, "letter", "v1", LETTER))
        self.assertIn("or write a note of your own under sources/; see docs/guides/approve.md",
                      out)
        guide = Path(HERE).parent.joinpath("docs", "guides", "approve.md").read_text("utf-8")
        self.assertIn("A note you write fresh yourself, saved as a text file under `sources/`, "
                      "is a valid source for letter lines.", guide)
        self.assertIn("never paste an AI draft into it", guide)

    def test_the_refusal_names_ten_lines_then_counts_the_rest(self):
        app = self.started()
        extra = "".join("Invented note number %d here.\n\n" % n for n in range(12))
        out = "\n".join(application.approval_offer(
            os.path.join(self.dir, "record"), app, "letter", "v1",
            LETTER.replace("I would count every aisle.\n\n", extra)))
        self.assertEqual(out.count("\n    line "), 10)
        self.assertIn("    and 4 more", out)

    def test_finish_does_not_write_over_a_proposals_file_you_edited(self):
        app = self.started(self.RESUME)
        edited = b"My revised proposals\n"
        self.proposals(app).write_bytes(edited)
        for _run in range(2):
            code, out, err = self.run_cli("finish", app)
            self.assertEqual(code, 1, out + err)
            self.assertEqual(self.proposals(app).read_bytes(), edited)
            self.assertIn("resume-v1-proposals.txt holds changes of yours", out)
            self.assertIn("in resume-v1-proposals-2.txt", out)
        self.assertFalse(Path(app, "resume-v1-proposals-3.txt").exists())
        second = str(Path(app, "resume-v1-proposals-2.txt"))
        code, listing, err = self.run_cli("approve", "--proposals", second)
        self.assertEqual(code, 0, listing + err)

    def test_an_edit_inside_the_written_lines_is_kept_too(self):
        app = self.started(self.RESUME)
        edited = self.proposals(app).read_bytes().replace(b"Stock Lead", b"Stock Clerk")
        self.proposals(app).write_bytes(edited)
        self.run_cli("finish", app)
        self.assertEqual(self.proposals(app).read_bytes(), edited)

    def test_a_line_repeated_on_the_page_is_proposed_once(self):
        line = "- Counted 900 shelves each week.\n"
        app = self.started(self.RESUME.replace(line, line + line))
        self.assertEqual(self.proposals(app).read_text("utf-8").count("proposed\t"), 3)
        proposals = str(self.proposals(app))
        code, listing, err = self.run_cli("approve", "--proposals", proposals)
        self.assertEqual(code, 0, listing + err)
        shown = listing.split("shown: ")[1].strip()
        code, out, err = self.run_cli("approve", "--proposals", proposals, "--shown", shown,
                                      "--yes", "1,2,3")
        self.assertEqual(code, 0, out + err)
        self.approve("Excel, SQL")
        self.assertIn("v1: every line approved", self.run_cli("status", app)[1])


class SetupLineNamesTheFolder(FirstRun):
    """With no config, the refusal that says to run setup names the exact folder start made
    when the current folder is inside it, and stays as it was anywhere else."""

    def refusal(self, where):
        self.env = {"CTR_CONFIG_DIR": os.path.join(self.dir, "no-config")}
        before = os.getcwd()
        os.chdir(where)
        self.addCleanup(os.chdir, before)
        err = self.run_cli("approve", "--proposals", "x.txt")[2]
        os.chdir(before)
        return err

    def test_inside_a_folder_start_made_the_setup_line_has_the_folder(self):
        app = self.started()
        record = os.path.realpath(os.path.join(self.dir, "record"))
        want = "run track-record setup --folder %s\n" % record
        for where in (record, app, os.path.join(record, "sources")):
            err = self.refusal(where)
            self.assertTrue(err.endswith(want), err)
            self.assertNotIn("<folder>", err)
        self.assertFalse(os.path.exists(os.path.join(self.dir, "no-config")))

    def test_elsewhere_the_setup_line_is_as_before(self):
        self.started()
        err = self.refusal(self.dir)
        self.assertEqual(err, "cannot run: no record folder is set up; run track-record "
                              "setup --folder <folder>\n")


class CapitalLines(FirstRun):
    """Only a known section name becomes a heading; another line in capitals stays as it is
    written, and needs a yes like any other line."""

    # Known limit: a heading of your own in capitals becomes an ordinary line; under three words it cannot be proposed until you put "## " in front.

    def test_plain_duties_skip_recent_graduate_notice(self):
        posting = ("What you will do\nCount stock each week\nKeep the storeroom tidy\n"
                   "Recent graduates are welcome to apply")
        self.assertEqual(application.requirement_lines(posting),
                         ["Count stock each week", "Keep the storeroom tidy"])

    def test_bullets_skip_recent_graduate_notice(self):
        posting = ("What you will do\n- Count stock each week\n- Keep the storeroom tidy\n"
                   "- Recent graduates are welcome to apply")
        self.assertEqual(application.requirement_lines(posting),
                         ["Count stock each week", "Keep the storeroom tidy"])

    DUTIES = ("Run equal opportunity training for managers",
              "Mentor recent graduates on the team",
              "Hire new grads into the support rota",
              "Manage equal opportunity employer reporting",
              "Equal opportunity employer filings for the region",
              "Recent graduates hired this year need a mentor",
              "We value equal opportunity training",
              "Ensure the company is an equal opportunity employer",
              "Make sure every colleague is welcome to apply",
              "Check that students are encouraged",
              "Own our equal opportunity compliance reporting",
              "Coach recent graduates in the records team",
              "Make every visitor feel welcome to apply for the volunteer program")

    NOTICES = ("Recent graduates are welcome to apply",
               "Recent graduates within 12 months of graduation are eligible to apply",
               "Veterans are welcome to apply",
               "Applicants from all backgrounds are welcome to apply",
               "All are welcome to apply",
               "Career changers welcome to apply",
               "Even without every item above, you're welcome to apply",
               "Recent graduates encouraged to apply",
               "New grads welcome!",
               "We also welcome applications from recent graduates",
               "Students are encouraged to get in touch",
               "We are an equal opportunity employer",
               "Example Foods is an Equal Opportunity Employer and values every applicant.",
               "Example Foods is proud to be an equal-opportunity and affirmative action employer",
               "Equal Opportunity Employer",
               "Equal Opportunity/Affirmative Action Employer M/F",
               "We are committed to equal opportunity for all applicants",
               "An equal opportunity employer",
               "EEO: Equal Opportunity Employer",
               "Example Foods, an equal opportunity employer, is hiring",
               "We value equal opportunity for everyone")

    def test_a_duty_that_names_a_notice_phrase_stays_a_requirement(self):
        for duty in self.DUTIES:
            for mark in ("- ", "• ", ""):
                with self.subTest(duty=duty, mark=mark):
                    self.assertEqual(application.requirement_lines(
                        "What you will do\n%sCount stock each week\n%s%s" % (mark, mark, duty)),
                        ["Count stock each week", duty])

    def test_an_eligibility_notice_is_not_a_requirement(self):
        for notice in self.NOTICES:
            for mark in ("- ", "• ", ""):
                with self.subTest(notice=notice, mark=mark):
                    self.assertEqual(application.requirement_lines(
                        "What you will do\n%sCount stock each week\n%s%s" % (mark, mark, notice)),
                        ["Count stock each week"])

    def test_graduate_degree_stays_a_requirement(self):
        degree = "Graduate degree in logistics"
        self.assertEqual(application.requirement_lines("What you will do\n" + degree), [degree])

    def test_a_skills_line_in_capitals_is_not_a_heading(self):
        app = self.started(RESUME + "\nSKILLS\nSQL PYTHON EXCEL\n")
        _ident, text = application.latest(app, "resume")
        self.assertIn("\nSQL PYTHON EXCEL\n", text)
        self.assertNotIn("Sql", text)
        self.assertIn("## Skills\n", text)
        self.assertIn("proposed\tSQL PYTHON EXCEL\t",
                      Path(app, "resume-v1-proposals.txt").read_text("utf-8"))

    def test_common_headings_in_capitals_are_still_headings(self):
        for heading in ("EXPERIENCE", "WORK HISTORY", "KEY SKILLS:", "PROFESSIONAL SUMMARY",
                        "EDUCATION & TRAINING"):
            with self.subTest(heading=heading):
                page = application.to_build_markdown(
                    "Avery Quintal\navery.quintal@example.com\n%s\n" % heading)
                self.assertIn("\n## ", page)

PLAIN_POSTING = """Inventory Clerk at Acme Widgets
Company: Acme Widgets
Location: Remote

Responsibilities:
Count stock each week
Reconcile the counts with the ledger
Report shortages to the buyer
Label incoming pallets

Requirements:
Two years in a warehouse
"""


class FirstLookPlainLines(FirstRun):
    """A posting with no bulleted line: the plain duty lines are the first look."""

    def look(self, posting):
        code, out, err = self.run_cli("start", "--resume", self.write("cv.txt", RESUME),
                                      "--posting", self.write("posting.txt", posting),
                                      "--folder", os.path.join(self.dir, "record"))
        self.assertEqual(code, 0, out + err)
        return out

    def test_four_plain_duty_lines_are_four_duties(self):
        out = self.look(PLAIN_POSTING)
        self.assertNotIn("no bulleted lines", out)
        for duty in ("Count stock each week", "Reconcile the counts with the ledger",
                     "Report shortages to the buyer", "Label incoming pallets"):
            self.assertIn("| " + duty, out)
        self.assertNotIn("| Two years in a warehouse", out)
        self.assertEqual(len(application.first_look(PLAIN_POSTING, RESUME)), 4)

    def test_with_no_section_the_plain_lines_after_the_title_are_read(self):
        rows = application.first_look("Inventory Clerk at Acme Widgets\nCount stock each "
                                      "week\nLabel incoming pallets\n", RESUME)
        self.assertEqual([row[0] for row in rows],
                         ["Count stock each week", "Label incoming pallets"])

    def test_twenty_five_plain_lines_give_twenty(self):
        text = "Clerk at Acme Widgets\n" + "".join(
            "Count aisle number %d\n" % number for number in range(1, 26))
        rows = application.first_look(text, RESUME)
        self.assertEqual(len(rows), 20)
        self.assertEqual(rows[0][0], "Count aisle number 1")
        self.assertEqual(rows[19][0], "Count aisle number 20")

    def test_a_bulleted_line_keeps_todays_result(self):
        text = ("Inventory Clerk at Acme Widgets\nResponsibilities:\nA plain line here\n"
                "- Count stock each week\n* Label 900 pallets\n")
        rows = application.first_look(text, RESUME)
        self.assertEqual(rows, [("Count stock each week", ["count", "each", "stock", "week"], "4 of 4"),
                                ("Label 900 pallets", [], "0 of 2")])
        self.assertEqual(application.first_look(POSTING, RESUME),
                         [("Count stock each week", ["count", "each", "stock", "week"], "4 of 4")])


NOTICE = ("We encourage people from every background and every kind of work history to "
          "apply | remote")
LEFT_OUT = "Left out as eligibility notices. If one is a duty, add it to "


class FirstLookLeftOutNotices(FirstRun):
    """A line left out as an eligibility notice is printed, whole, so a duty is not lost."""

    look = FirstLookPlainLines.look

    def test_a_notice_is_printed_under_the_heading_and_not_in_the_table(self):
        out = self.look("Inventory Clerk at Example Foods\n- Count stock each week\n- %s\n"
                        % NOTICE)
        self.assertEqual(out.count(LEFT_OUT), 1, out)
        self.assertIn("requirement-map.md:\n  %s\n" % NOTICE, out)
        self.assertNotIn("| We encourage", out)

    def test_no_notice_prints_no_heading(self):
        out = self.look(POSTING)
        self.assertNotIn("eligibility notices", out)

    def test_a_plain_posting_prints_its_notice(self):
        out = self.look(PLAIN_POSTING.replace("Label incoming pallets",
                                              "All students are welcome to apply"))
        self.assertIn("requirement-map.md:\n  All students are welcome to apply\n", out)
        self.assertNotIn("| All students", out)

    def test_a_posting_of_only_notices_prints_each_once(self):
        out = self.look("Inventory Clerk at Example Foods\n- All students are welcome to "
                        "apply\n- We encourage veterans to apply\n")
        self.assertIn("requirement-map.md:\n  All students are welcome to apply\n"
                      "  We encourage veterans to apply\n\n", out)

    def test_a_line_the_plain_reading_lists_is_not_called_left_out(self):
        out = self.look("Inventory Clerk at Example Foods\n"
                        "- Recent graduates are eligible to apply\n")
        self.assertIn("| - Recent graduates are eligible to apply", out)
        self.assertNotIn("eligibility notices", out)

    def test_control_characters_are_not_printed_raw(self):
        out = self.look("Inventory Clerk at Example Foods\n- Count\x1b[2J stock\x9b each week\n"
                        "- All students are welcome to apply\x1b]0;x\x07 now\n")
        for raw in ("\x1b", "\x07", "\x9b"):
            self.assertNotIn(raw, out)
        self.assertIn("| Count\\x1b[2J stock\\x9b each week", out)
        self.assertIn("\n  All students are welcome to apply\\x1b]0;x\\x07 now\n", out)


WRAPPED = """Alex Example
alex@example.com

EXPERIENCE
Billing Lead, Acme Widgets, 2020 - 2024
- Led the migration of the billing service to a new
queue and cut retries by half.
- Counted 900 shelves each week.
Warehouse Clerk, Acme Widgets, 2018 - 2020
"""


class WrappedBullet(FirstRun):
    """A wrapped bullet in new text becomes one line in v1; nothing stored changes."""

    def test_a_wrapped_bullet_is_one_line(self):
        page = application.to_build_markdown(WRAPPED)
        self.assertIn("\n- Led the migration of the billing service to a new queue and cut "
                      "retries by half.\n", page)
        self.assertNotIn("\nqueue and cut", page)
        _ident, text = application.latest(self.started(WRAPPED), "resume")
        self.assertIn("- Led the migration of the billing service to a new queue and cut "
                      "retries by half.\n", text)

    def test_a_job_line_or_heading_after_a_bullet_is_not_joined(self):
        page = application.to_build_markdown(WRAPPED)
        self.assertIn("\n\nWarehouse Clerk, Acme Widgets, 2018 - 2020\n", page)
        page = application.to_build_markdown("Alex Example\n- Counted stock\nskills\nSQL\n")
        self.assertIn("- Counted stock\n\n## Skills\n", page)

    def test_a_lowercase_line_after_a_blank_line_is_not_joined(self):
        page = application.to_build_markdown("Alex Example\n- Counted stock\n\nremote\n")
        self.assertIn("- Counted stock\n\nremote\n", page)

    def test_a_text_with_no_wrapped_bullet_is_byte_identical(self):
        self.assertEqual(application.to_build_markdown(RESUME),
                         "# Avery Quintal\nContact: avery.quintal@example.com | +1 555 0142"
                         "\n\n## Experience\n\nStock Lead, Example Grocers, 2020 - 2024\n"
                         "- Counted 900 shelves each week.\n".replace(" | ", " · "))

    def test_an_approved_line_in_an_earlier_v1_is_not_rewritten(self):
        app = self.started(WRAPPED.replace("new\nqueue", "new queue"))
        versions = Path(app, "resume.md")
        before = versions.read_bytes()
        self.run_cli("start", "--resume", self.write("cv.txt", WRAPPED),
                     "--posting", self.write("posting.txt", POSTING),
                     "--folder", os.path.join(self.dir, "record"))
        self.assertEqual(versions.read_bytes(), before)
        self.assertIn(b"- Led the migration of the billing service to a new queue and cut "
                      b"retries by half.", before)


if __name__ == "__main__":
    unittest.main()
