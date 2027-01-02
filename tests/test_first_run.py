"""What a first real run met after a dry run on invented files (docs/guides/start.md): a
contact line that already says "Contact:", a version refused for its page format, and a fake
reader run counted as a reader test. All data is invented."""

import contextlib
import io
import os
import random
import re
import shlex
import shutil
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

from career_track_record import (application, build, claims, cli, docx_text, pdf_text,  # noqa: E402
                                 storage, tables)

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

    def start_output(self, resume):
        """(what start printed, the versions file's path inside the record folder)."""
        code, out, err = self.run_cli("start", "--resume", self.write("cv.txt", resume),
                                      "--posting", self.write("posting.txt", POSTING),
                                      "--folder", os.path.join(self.dir, "record"))
        self.assertEqual(code, 0, out + err)
        apps = os.path.join(self.dir, "record", "applications")
        return out, os.path.join("applications", os.listdir(apps)[0], "resume.md")

    def approve(self, *sentences):
        listing = Path(self.dir, "record", "record", "claims.csv")
        header, rows = tables.read(listing)
        rows.extend(["approved", sentence, "", "", ""] + [""] * (len(header) - 5)
                    for sentence in sentences)
        listing.write_bytes(tables.data(header, rows))


class PostingNotUtf8(FirstRun):
    """A posting.md saved in another encoding stops finish with a message, not a traceback."""

    def test_finish_says_to_save_it_as_utf8(self):
        app = self.started()
        with open(os.path.join(app, "posting.md"), "ab") as handle:
            handle.write(b"Caf\xe9\n")
        code, out, err = self.run_cli("finish", app)
        self.assertEqual(code, 2, out + err)
        self.assertIn("posting.md is not UTF-8 text; save it as UTF-8, then run the same "
                      "command again\n", err)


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
        markdown = final / "Avery-Quintal-Resume-Example-Foods-v1.md"
        self.assertNotIn("Contact: Contact:", markdown.read_text(encoding="utf-8"))
        words = pdf_text.pdf_text(str(markdown.with_suffix(".pdf")))
        self.assertNotIn("Contact", words)
        self.assertIn("avery.quintal@example.com", words)

    # The signed New block of card item 5 (2026-12-25), character for character.
    LABEL_NOTE = ('note: v1 has "Contact: " before a contact line of your résumé. version --from '
                  'takes a résumé only in the page format (docs/guides/build.md), so edit a page '
                  'written out from v1: track-record drafts extract APP/resume.md v1 --out FILE, '
                  'then run: track-record version APP resume --from FILE --change "contact line"')

    def test_start_says_once_when_it_added_the_label(self):
        unlabelled = RESUME.replace("Contact: avery.quintal@example.com | +1 555 0142",
                                    "avery.quintal@example.com\n+1 555 0142")
        out, _ = self.start_output(unlabelled)
        self.assertEqual(out.split("\n").count(self.LABEL_NOTE), 1, out)

    def test_start_says_nothing_when_the_label_was_already_there(self):
        out, _ = self.start_output(RESUME)
        self.assertNotIn("before a contact line of your résumé", out)

    def test_start_does_not_call_an_email_line_unlabelled(self):
        labelled = RESUME.replace("Contact: avery.quintal@example.com | +1 555 0142",
                                  "Email: avery.quintal@example.com")
        out, _ = self.start_output(labelled)
        self.assertEqual(out.split("\n").count(self.LABEL_NOTE), 1, out)
        self.assertNotIn("had no label", out)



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
        self.assertIn("For try --letter: track-record drafts extract %s v1 --out %s"
                      % (os.path.join(app, "letter.md"), os.path.join(app, "letter-v1.md")),
                      out)

    def test_version_distinguishes_facts_from_the_page_and_says_which_headings_it_asks_about(self):
        app = self.started()
        page = application.latest(app, "resume")[1].replace("## Experience", "## 12 projects")
        code, out, err = self.run_cli("version", app, "resume", "--from",
                                      self.write("page.md", page), "--change", "Add project count")
        self.assertEqual(code, 0, out + err)
        self.assertIn("claim check: 3 lines not approved", out)
        self.assertIn("The application asks approval for a name or section heading only when "
                      "it holds a figure", out)
        listing = str(Path(self.dir, "record", "record", "claims.csv"))
        for label, suffix, count in (("claims", "-facts.txt --facts-only", 2), ("try", ".md", 4)):
            with self.subTest(label=label):
                command = f"track-record drafts extract {app}/resume.md v2 --out {app}/resume-v2{suffix}"
                self.assertIn(f"For {label}: {command}\n", out)
                args = shlex.split(command)[1:]
                code, report, err = self.run_cli(*args)
                self.assertEqual(code, 0, report + err)
                code, report, err = self.run_cli("claims", "--list", listing, "--control",
                                                 "900 shelves", args[args.index("--out") + 1])
                self.assertEqual(code, 1, report + err)
                self.assertIn(f"{count} of {count} sentences not approved", report)

    def test_only_an_added_version_prompts_for_line_reasons(self):
        app = self.started()
        args = ("version", app, "letter", "--from", self.write("letter.md", LETTER),
                "--change", "first")
        code, out, err = self.run_cli(*args)
        self.assertEqual(code, 0, out + err)
        self.assertIn("append one ## why entry to letter.md for each line you changed", out)
        self.assertIn("source: not stated", out)
        code, out, err = self.run_cli(*args)
        self.assertEqual(code, 0, out + err)
        self.assertIn("nothing was added", out)
        self.assertNotIn("## why", out)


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

    def test_start_names_the_placeholder_and_its_line(self):
        out, versions = self.start_output(self.NO_CONTACT)
        self.assertIn("note: start read no contact line directly under your name, so v1 holds "
                      "a placeholder to replace with your own contact details: \"Contact: your "
                      "email and phone\" at %s line 8. A line like \"ana@example.com | "
                      "555-0142 | Portland, OR\" directly under your name is read; a town name "
                      "on its own, such as Portland, is not. If your details also show up lower "
                      "down in v1, delete the lower copy.\n" % versions, out)
        lines = Path(self.dir, "record", versions).read_text(encoding="utf-8").split("\n")
        self.assertEqual(lines[6:8], ["# Avery Quintal", "Contact: your email and phone"])

    REPLACE = "replace \"Contact: your email and phone\" with your own contact details"

    def test_start_says_to_replace_the_placeholder_in_an_edited_copy(self):
        out, versions = self.start_output(self.NO_CONTACT)
        app = os.path.dirname(os.path.join(self.dir, "record", versions))
        said = [line for line in out.split("\n") if self.REPLACE in line
                and line.startswith("note: ")]
        self.assertEqual(len(said), 1, out)
        self.assertIn(self.REPLACE + " in an edited copy, then add it with: track-record "
                      "version ", said[0])
        self.assertTrue(said[0].endswith(os.path.basename(app) + " resume --from FILE "
                                         "--change \"what changed\""), said[0])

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
        self.assertIn("claim check: every line it reads is approved", out)
        self.assertIn("line 2 is the contact placeholder, not a claim: " + self.REPLACE, out)

    def test_a_resume_with_a_contact_line_gets_no_note(self):
        out, versions = self.start_output(RESUME)
        self.assertNotIn("start read no contact line", out)
        self.assertNotIn("your email and phone",
                         Path(self.dir, "record", versions).read_text(encoding="utf-8"))

    def test_a_contact_label_with_no_readable_detail_is_named(self):
        for line in ("Contact: alex example at example dot com",
                     "- Contact: alex example at example dot com"):
            with self.subTest(line=line):
                shutil.rmtree(os.path.join(self.dir, "record"), True)
                out, versions = self.start_output(self.NO_CONTACT.replace("Springfield", line))
                self.assertIn(
                    "note: the line \"%s\" in your résumé holds no contact detail that start "
                    "can read (such as an email address or a phone number), so v1 holds a "
                    "placeholder to replace with your own contact details: \"Contact: your "
                    "email and phone\" at %s line 8.\n" % (line, versions), out)
                self.assertNotIn("start read no contact line", out)
                lines = Path(self.dir, "record", versions).read_text("utf-8").split("\n")
                self.assertEqual(lines[6:8], ["# Avery Quintal", "Contact: your email and phone"])

    def test_a_contact_label_behind_a_bullet_mark_is_named(self):
        for line in ("• Contact: ask at the front desk",
                     "– Contact: ask at the front desk",
                     "* Contact: ask at the front desk",
                     "· Contact: ask at the front desk"):
            with self.subTest(line=line):
                shutil.rmtree(os.path.join(self.dir, "record"), True)
                out, _ = self.start_output(self.NO_CONTACT.replace("Springfield", line))
                self.assertIn("the line \"%s\" in your résumé holds no contact detail" % line, out)
                self.assertNotIn("start read no contact line", out)

    def test_a_readable_contact_line_lower_down_keeps_the_present_note(self):
        # v1 holds the placeholder because the line is not directly under the name. It does
        # hold an email address, so saying that it holds no detail would be false.
        out, versions = self.start_output("Alex Example\nSpringfield\nContact: alex@example.com"
                                          "\n\nEXPERIENCE\n- Counted stock.\n")
        self.assertIn("note: start read no contact line directly under your name, so v1 holds "
                      "a placeholder to replace with your own contact details: \"Contact: your "
                      "email and phone\" at %s line 8. A line like \"ana@example.com | "
                      "555-0142 | Portland, OR\" directly under your name is read; a town name "
                      "on its own, such as Portland, is not. If your details also show up lower "
                      "down in v1, delete the lower copy.\n" % versions, out)
        self.assertNotIn("holds no contact detail", out)

    def test_a_labelled_line_that_holds_a_contact_detail_is_the_contact_line(self):
        # None of these is a contact line by the contact rule, yet each is the person's own.
        for line, held in (
                ("Contact: alex@example.com | Springfield", "alex@example.com · Springfield"),
                ("Contact: email alex@example.com", "email alex@example.com"),
                ("Contact: phone 503-555-0100", "phone 503-555-0100"),
                ("Contact: https://example.com/alex | Springfield",
                 "https://example.com/alex · Springfield"),
                ("Contact: 12 Example Street | open to travel",
                 "12 Example Street · open to travel")):
            with self.subTest(line=line):
                shutil.rmtree(os.path.join(self.dir, "record"), True)
                out, versions = self.start_output(self.NO_CONTACT.replace("Springfield", line))
                self.assertNotIn("contact placeholder", out)
                self.assertNotIn("start read no contact line", out)
                self.assertNotIn("holds no contact detail", out)
                text = Path(self.dir, "record", versions).read_text("utf-8")
                self.assertNotIn("your email and phone", text)
                self.assertEqual(text.split("\n")[6:8],
                                 ["# Avery Quintal", "Contact: " + held])


def clean_at_43ac2fca(line):
    """application._clean as it was at 43ac2fca, which read every < > ~ as a space."""
    line = re.sub(r"[\[\]`*\\|<>_~]", " ", line)
    line = re.sub(r"&", "and", line)
    return re.sub(r"\s+", " ", line).strip()


class MarkersInText(FirstRun):
    """A < > or ~ stays in v1 as written where build takes the line with it, or refuses the line
    with or without it; otherwise the line is read with every one as a space. A leading < or >
    is always removed, and start says so; a tag or an address is not such a line."""

    ROWS = (
        ("- Moved > 40 pallets a day.", "- Moved > 40 pallets a day."),
        ("- Kept errors < 2% all year.", "- Kept errors < 2% all year."),
        ("- Kept errors <2% all year.", "- Kept errors <2% all year."),
        ("- Served ~40 stores.", "- Served ~40 stores."),
        ("- Old -> new queue.", "- Old -> new queue."),
        ("- ~~struck~~ words", "- struck words"),
        ("- <b>Led</b> x", "- b Led /b x"),
        ("- Mail <alex@example.com> daily", "- Mail alex@example.com daily"),
        ("> quoted line with a marker", "quoted line with a marker"),
        ("- > 40 pallets a day", "- 40 pallets a day"),
        # Where a sign would make build refuse the page, 43ac2fca's text is kept (a space).
        ("- Grew the <Company name> account", "- Grew the Company name account"),
        ("- a<b and c", "- a b and c"),
        ("- see <a href=x>here</a>", "- see a href=x here /a"),
        ("- x <br /> y", "- x br / y"),
        ("- Mail <1alex@example.com> daily", "- Mail 1alex@example.com daily"),
        (">> quoted", "quoted"),
        ("**> 40 pallets a day**", "- 40 pallets a day"),
        ("- ~= 40 stores", "- = 40 stores"),
    )

    def page(self, body):
        return application.to_build_markdown(
            "Avery Quintal\nContact: avery.quintal@example.com\n\nExperience\n%s\n" % body)

    def test_each_row_keeps_its_text_and_the_page_parses(self):
        for given, wanted in self.ROWS:
            with self.subTest(given=given):
                page = self.page(given)
                self.assertIn("\n" + wanted + "\n", page)
                build.parse_source(page)

    def test_lines_that_once_kept_a_refused_sign_still_build(self):
        for given in (">*-~~>/|", "[##><~~/.", "~-_*>a~|=", "~-*><@|!", "|##<5~~~"):
            with self.subTest(given=given):
                build.parse_source(self.page(given))

    def test_a_page_that_built_at_43ac2fca_still_builds(self):
        # The old page is computed with that commit's _clean; the rest of to_build_markdown is
        # the same there. Seeded, so the same lines are checked on every run; the control counts
        # lines whose page now differs, which are the ones that keep a sign.
        rng = random.Random(20261221)
        tokens = ["<", ">", "~", "~~", "-", "=", "a", "5", "b>", "/", "!", "?", "@", "*", "_",
                  "|", "#", "+", "[", "&", ".", " "]
        passing = differing = 0
        for _ in range(5000):
            line = "".join(rng.choice(tokens) for _ in range(rng.randint(1, 9)))
            if rng.random() < 0.5:
                line = "- " + line
            if not line.strip():
                continue
            with mock.patch.object(application, "_clean", clean_at_43ac2fca):
                before = self.page(line)
            try:
                build.parse_source(before)
            except build.BuildError:
                continue
            passing += 1
            page = self.page(line)
            if page != before:
                differing += 1
            with self.subTest(line=line):
                build.parse_source(page)
        self.assertGreater(differing, 100, "the control found too few lines that keep a sign")
        self.assertGreater(passing, differing)

    def test_a_sign_does_not_turn_a_heading_or_a_contact_line_into_text(self):
        # Each of these built at 43ac2fca. A kept sign hid the heading or the contact line, so a
        # "Contact:" line ended up after body text and build refused the page.
        head = "Avery Quintal\nContact: avery.quintal@example.com\n"
        for body in ("Contact: by post\nExperience ~\n- Counted 900 shelves.\n",
                     "Contact: by post\n~## Notes\n- Counted 900 shelves.\n",
                     "~Contact: by hand\nContact: by post\nExperience\n- Counted 900 shelves.\n"):
            with self.subTest(body=body):
                build.parse_source(application.to_build_markdown(head + body))
        page = application.to_build_markdown(head + "Experience ~\n- Counted 900 shelves.\n")
        self.assertIn("\n## Experience\n- Counted 900 shelves.\n", page)
        self.assertNotIn("Experience ~", page)

    def test_a_line_build_refuses_anyway_keeps_its_signs(self):
        # The numbered mark is what build refuses, so dropping the sign would only lose it. These
        # pages do not build, so only the line is compared.
        for given in ("1. Moved > 40 pallets a day", "2) Kept errors < 2%"):
            with self.subTest(given=given):
                self.assertIn("\n" + given + "\n", self.page(given))

    def test_a_bullet_refused_only_when_read_bare_still_builds(self):
        # Without "- " build reads these as contact lines and refuses them. The page writes them
        # as bullets, which it takes, so their signs have to go.
        for given in ("- Contact: +1 555 0142 <alex@example.com>", "- Contact: ~~"):
            with self.subTest(given=given):
                build.parse_source(self.page(given))

    def test_a_lost_opening_sign_that_is_not_a_closed_tag_is_noted(self):
        notes = application.leading_sign_notes("- <five percent of stock lost\n")
        self.assertEqual(len(notes), 1, notes)
        self.assertIn('so v1 reads "five percent of stock lost"', notes[0])

    def test_a_control_character_in_a_quoted_line_is_escaped(self):
        notes = application.leading_sign_notes("- <five\x1b percent\x07 of stock lost\n")
        self.assertEqual(len(notes), 1, notes)
        self.assertIn('so v1 reads "five\\x1b percent\\x07 of stock lost"', notes[0])
        self.assertNotIn("\x1b", notes[0])

    def test_a_sign_behind_marks_or_doubled_is_noted(self):
        text = ">> quoted\n**> 40 pallets a day**\n- <b>Led</b> x\n- Mail <alex@example.com> daily\n"
        notes = application.leading_sign_notes(text)
        self.assertEqual(len(notes), 2, notes)
        self.assertIn('began with ">", which a page line cannot start with, so v1 reads "quoted"',
                      notes[0])
        self.assertIn('so v1 reads "40 pallets a day"', notes[1])

    def test_a_wrapped_bullet_keeps_a_sign_in_its_first_line(self):
        page = self.page("- Moved > 40 pallets a day\nand kept the aisles clear.")
        self.assertIn("\n- Moved > 40 pallets a day and kept the aisles clear.\n", page)
        build.parse_source(page)

    NOTE_GT = ('note: a line of your résumé began with ">", which a page line cannot start with, '
               'so v1 reads "40 pallets a day"; if you meant "more than", add those words with '
               '"track-record version".')
    NOTE_LT = ('note: a line of your résumé began with "<", which a page line cannot start with, '
               'so v1 reads "2% of stock lost"; if you meant "less than", add those words with '
               '"track-record version".')

    def test_start_keeps_the_sign_and_notes_a_leading_one(self):
        resume = RESUME + "- Moved > 40 pallets a day.\n- > 40 pallets a day\n- < 2% of stock lost\n"
        code, out, err = self.run_cli("start", "--resume", self.write("cv.txt", resume),
                                      "--posting", self.write("posting.txt", POSTING),
                                      "--folder", os.path.join(self.dir, "record"))
        self.assertEqual(code, 0, out + err)
        self.assertIn(self.NOTE_GT + "\n", out)
        self.assertIn(self.NOTE_LT + "\n", out)
        self.assertEqual(out.count("note: a line of your résumé began with"), 2, out)
        app = os.path.join(self.dir, "record", "applications",
                           os.listdir(os.path.join(self.dir, "record", "applications"))[0])
        versions = Path(app, "resume.md").read_text(encoding="utf-8")
        self.assertIn("\n- Moved > 40 pallets a day.\n", versions)
        self.assertIn("\n- 40 pallets a day\n", versions)
        self.assertIn("\n- 2% of stock lost\n", versions)
        proposals = "".join(path.read_text(encoding="utf-8")
                            for path in Path(app).glob("*-proposals*.txt"))
        self.assertIn("Moved > 40 pallets a day.", proposals)
        self.assertNotIn("Moved 40 pallets", proposals)

    def test_a_resume_with_no_leading_sign_and_tags_gets_no_note(self):
        resume = RESUME + "- <b>Led</b> x\n- Mail <alex@example.com> daily\n"
        code, out, err = self.run_cli("start", "--resume", self.write("cv.txt", resume),
                                      "--posting", self.write("posting.txt", POSTING),
                                      "--folder", os.path.join(self.dir, "record"))
        self.assertEqual(code, 0, out + err)
        self.assertNotIn("began with", out)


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
        self.assertIn("v1: every line it reads is approved", self.run_cli("status", app)[1])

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
                      "(docs/guides/approve.md); a line under three words can be proposed only as "
                      "your Title: line, when a file under sources/ holds it as a Title: line, or "
                      "on a statement, when it is a whole line of a file under sources/answers/, "
                      "so reword any other into a longer line or drop it, then add the "
                      "edited file with: track-record version %s resume --from FILE --change "
                      "\"what changed\"\n" % app, out)

    def test_finish_next_step_says_to_reword_what_you_refused(self):
        app = self.started(self.RESUME)
        self.refuse("Stock Lead, Example Grocers, 2020 - 2024")
        code, out, err = self.run_cli("finish", app)
        self.assertEqual(code, 1, out + err)
        self.assertIn("Next: reword or remove each sentence you refused. For any other line, "
                      "approve it with track-record approve --proposals FILE, which lists it", out)
        self.refuse("Counted 900 shelves each week.",
                    "Shelf counts, cycle counts, reorder reports", "Excel, SQL")
        code, out, err = self.run_cli("finish", app)
        self.assertEqual(code, 1, out + err)
        self.assertIn("Next: reword or remove each sentence you refused, then add the edited file "
                      "with: track-record version %s resume --from FILE --change "
                      "\"what changed\"\n" % app, out)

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

    def refuse(self, *sentences):
        listing = Path(self.dir, "record", "record", "claims.csv")
        header, rows = tables.read(listing)
        rows.extend(["refused", sentence, "", "", ""] + [""] * (len(header) - 5)
                    for sentence in sentences)
        listing.write_bytes(tables.data(header, rows))

    def test_a_refused_line_is_not_offered_another_way_in(self):
        app = self.started()
        record = os.path.join(self.dir, "record")
        letter = LETTER.replace("Thank you for reading.", "Sincerely,")
        self.refuse("I admire Example Foods.")
        out = "\n".join(application.approval_offer(record, app, "letter", "v1", letter))
        self.assertIn("  1 line is not offered: you refused it. Reword or remove it, then add "
                      "the version again.\n    line 6: I admire Example Foods.", out)
        # The other line keeps the old words, and its count leaves the refused one out.
        self.assertIn("  1 line is not offered: it is not word for word in a file under "
                      "sources/", out)
        self.assertIn("see docs/guides/approve.md.\n    line 10: I would count every aisle.",
                      out)
        self.refuse("I would count every aisle.")
        out = "\n".join(application.approval_offer(record, app, "letter", "v1", letter))
        self.assertIn("  2 lines are not offered: you refused them. Reword or remove them, then "
                      "add the version again.\n    line 6: I admire Example Foods.\n"
                      "    line 10: I would count every aisle.", out)
        self.assertNotIn("not word for word", out)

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
        self.assertIn("v1: every line it reads is approved", self.run_cli("status", app)[1])


class BarredJobLine(FirstRun):
    """A page line cannot hold "|" outside a title or role line, so start takes it out of a job
    line. The person's own line, "|" and all, is then the quote that approves it."""

    # Known limit: a line start changed in another way too (bold marks, "&") gets no printed
    # quote, only the general form to fill in.
    JOB = "Analyst | Northwind Supply | 2019 - 2021"
    HELD = "Analyst Northwind Supply 2019 - 2021"
    RESUME = RESUME + "\nSKILLS\nShelf counts, cycle counts, reorder reports\n\n" + JOB + "\n"

    def printed_proposals(self, out):
        """The proposal and quote lines as printed, ready to save as the person would."""
        return "".join(line + "\n" for line in out.split("\n")
                       if line.startswith(("    proposed\t", "    quote\t")))

    def test_proposals_past_ten_are_accounted_for(self):
        lines = [(n, self.HELD + " %d" % n) for n in range(11)]
        source = self.write("cv.txt", "\n".join(self.JOB + " %d" % n for n, _ in lines))
        out = application._type_it_yourself(self.dir, lines, [("sources/cv.txt", source)])
        self.assertTrue(any("1 more" in line for line in out), "missing remaining count")
        self.assertTrue(any("THE WORDS IN THAT FILE" in line for line in out), "no general form")

    def test_the_printed_lines_approve_your_own_job_line(self):
        app = self.started(self.RESUME)
        code, out, err = self.run_cli("finish", app)
        self.assertEqual(code, 1, out + err)
        typed = self.printed_proposals(out)
        self.assertEqual(typed, "    proposed\t%s\tsources/cv.txt\n    quote\t%s\n"
                         % (self.HELD, self.JOB))
        proposals = self.write("record/applications/%s/own-lines.txt" % os.path.basename(app),
                               typed)
        code, listing, err = self.run_cli("approve", "--proposals", proposals)
        self.assertEqual(code, 0, listing + err)
        self.assertIn("    sentence: %s\n" % self.HELD, listing)
        self.assertIn("    quote: %s\n" % self.JOB, listing)
        shown = listing.split("shown: ")[1].strip()
        code, out, err = self.run_cli("approve", "--proposals", proposals, "--shown", shown,
                                      "--yes", "1")
        self.assertEqual(code, 0, out + err)
        self.assertNotIn("is not approved (unlisted): %s" % self.HELD,
                         self.run_cli("finish", app)[1])

    def test_a_line_with_other_words_is_never_bridged(self):
        app = self.started(self.RESUME)
        page = application.latest(app, "resume")[1].replace(self.HELD, "Analyst Northwind Supply")
        self.assertIn("Analyst Northwind Supply\n", page)
        out = self.run_cli("version", app, "resume", "--from", self.write("r2.md", page),
                           "--change", "shorter")[1]
        self.assertIn("  For any other line, the two lines are:\n", out)
        self.assertNotIn("    quote\tAnalyst", out)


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

    def test_a_marked_bullet_that_opens_with_an_instruction_is_a_requirement(self):
        for bullet, listed in (
                ("**Ensure** the company is an equal opportunity employer", True),
                ("__Ensure__ the company is an equal opportunity employer", True),
                ("*Make sure* every colleague is welcome to apply", True),
                ("**Check:** that students are encouraged", True),
                ("**We are an equal opportunity employer**", False)):
            with self.subTest(bullet=bullet):
                posting = "What you will do\n- Count stock each week\n- %s" % bullet
                self.assertEqual(application.requirement_lines(posting),
                                 ["Count stock each week"] + ([bullet] if listed else []))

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

    def test_start_says_when_the_first_look_stopped_at_twenty(self):
        text = "Clerk at Acme Widgets\nRequirements:\n" + "".join(
            "- Count aisle number %d\n" % number for number in range(1, 26))
        out = self.look(text)
        self.assertIn("First look shows the first 20 of 25 lines in the posting.\n", out)
        self.assertNotIn("| Count aisle number 21", out)

    def test_start_says_nothing_about_a_cap_at_twenty_lines_or_fewer(self):
        text = "Clerk at Acme Widgets\nRequirements:\n" + "".join(
            "- Count aisle number %d\n" % number for number in range(1, 21))
        self.assertNotIn("First look shows", self.look(text))

    def plain_posting(self, count, heading):
        """A posting of ``count`` plain duty lines, with a notice that is not one of them, and
        either a duties heading with a section after it or a header line and no heading."""
        duties = "".join("Count aisle number %d\n" % number for number in range(1, count + 1))
        notice = "We are an equal opportunity employer.\n"
        if heading:
            return ("Clerk at Acme Widgets\nResponsibilities:\n" + notice + duties
                    + "Benefits:\nFree parking on site\n")
        return "Clerk at Acme Widgets\nLocation: Remote\n" + notice + duties

    def test_start_says_when_the_first_look_stopped_at_twenty_plain_lines(self):
        for count in (25, 21):
            for heading in (True, False):
                with self.subTest(count=count, heading=heading):
                    out = self.look(self.plain_posting(count, heading))
                    self.assertIn("First look shows the first 20 of %d lines in the posting.\n"
                                  % count, out)
                    self.assertIn("| Count aisle number 20 ", out)
                    self.assertNotIn("| Count aisle number 21", out)

    def test_start_says_nothing_about_a_cap_at_twenty_plain_lines(self):
        for heading in (True, False):
            with self.subTest(heading=heading):
                out = self.look(self.plain_posting(20, heading))
                self.assertIn("| Count aisle number 20 ", out)
                self.assertNotIn("First look shows", out)

    def test_a_bulleted_line_keeps_todays_result(self):
        text = ("Inventory Clerk at Acme Widgets\nResponsibilities:\nA plain line here\n"
                "- Count stock each week\n* Label 900 pallets\n")
        rows = application.first_look(text, RESUME)
        self.assertEqual(rows, [("Count stock each week", ["count", "each", "stock", "week"], "4 of 4"),
                                ("Label 900 pallets", [], "0 of 2")])
        self.assertEqual(application.first_look(POSTING, RESUME),
                         [("Count stock each week", ["count", "each", "stock", "week"], "4 of 4")])


class FirstLookPerkLines(FirstRun):
    """Lines under a benefits or perks heading say what the employer gives, so they are no
    "Posting asks" row. A requirement outside the section stays."""

    # Known limit: plain perk lines followed by a heading with no colon that _NEXT_HEADING does
    # not name take the lines under that heading with them. They get no table row; start lists
    # them as left out, so the person can put one back.

    look = FirstLookPlainLines.look

    def test_lines_taken_with_an_unknown_heading_are_listed(self):
        # Red if start stops printing the lines the perk rule takes out.
        out = self.look("Inventory Clerk at Acme Widgets\n\nRequirements:\n"
                        "Two years of inventory control experience\nComfort with spreadsheets\n\n"
                        "Benefits\nHealth coverage from the first month\nPaid time off\n\n"
                        "Your toolkit\nHands-on experience with a barcode scanner\n")
        head, found, rest = out.partition(LEFT_OUT_PERKS)
        self.assertTrue(found, out)
        block = rest.split("\n\n")[0] + "\n"
        self.assertIn("\n  Hands-on experience with a barcode scanner\n", block)
        self.assertNotIn("barcode scanner", head)

    def test_a_benefits_section_adds_no_row(self):
        # Red if a perk gets a table row, keeps its bullet mark in the list, or is listed twice.
        out = self.look("Inventory Clerk at Acme Widgets\nRequirements:\n- Count stock each week\n"
                        "\nBenefits\n\n- Free parking on site\n- Paid time off\n\n"
                        "Requirements\n- Label incoming pallets\n")
        for kept in ("Count stock each week", "Label incoming pallets"):
            self.assertIn("| " + kept, out)
        for perk in ("Free parking on site", "Paid time off"):
            self.assertEqual(out.count(perk), 1, out)
            self.assertIn("\n  %s\n" % perk, out)
            self.assertNotIn("| " + perk, out)

    def test_no_perk_heading_prints_no_perk_list(self):
        # Red if the heading of the list is printed when no line was taken out.
        out = self.look("Inventory Clerk at Acme Widgets\n- Count stock each week\n"
                        "- Benefits administration\n")
        self.assertNotIn("Left out as benefits or perks", out)

    def test_each_shape_of_section(self):
        for text, expected in (
                # A bold heading, which also opens with a bullet's mark.
                ("**Perks**\n- Snacks\n## What you'll do\n- Count stock\n", ["Count stock"]),
                # A sentence leading in to the list.
                ("- Count stock\nWhat we offer:\nHere is what you get.\n- Snacks\n",
                 ["Count stock"]),
                # Plain perks, then a heading with no colon.
                ("Clerk\nResponsibilities:\nCount stock\nBenefits\nFree parking\nHow to apply\n"
                 "Send a letter\n", ["Count stock", "How to apply", "Send a letter"]),
                # The only bullets are perks, so the plain duty lines are read.
                ("Clerk\nCount stock\nBenefits:\n- Snacks\n", ["Count stock"]),
                # A bulleted list after plain perks and an unknown heading stays.
                ("- Count stock\nBenefits\nFree parking\nTools you know\n- Spreadsheets\n",
                 ["Count stock", "Spreadsheets"]),
                # A duty that only mentions benefits opens no section.
                ("- Benefits administration\n- Count stock\n",
                 ["Benefits administration", "Count stock"])):
            with self.subTest(text=text):
                self.assertEqual(application.requirement_lines(text), expected)


class FirstLookWholeWords(FirstRun):
    """The First look prints whole words; five letters are only how two words are matched."""

    def test_the_words_shown_are_whole(self):
        rows = application.first_look("Clerk at Acme Widgets\n- Company training on supplies\n",
                                      "Alex Example\nTrained supplied companies\n")
        self.assertEqual(rows, [("Company training on supplies",
                                 ["company", "supplies", "training"], "3 of 3")])

    def test_a_short_word_never_meets_a_word_with_other_first_five_letters(self):
        # The ending rule only takes matches away: "plan" does not reach "planning", nor
        # "file" "filing", though each is the short word with an ending.
        rows = application.first_look("Clerk at Acme Widgets\n- Planning and filing\n",
                                      "Alex Example\nWrote a plan, kept the file\n")
        self.assertEqual(rows, [("Planning and filing", [], "0 of 2")])

    def test_an_accented_letter_stays_in_its_word(self):
        # The second résumé spells the é as "e" and a combining accent.
        for held in ("Café", "Cafe\u0301"):
            with self.subTest(held=held):
                rows = application.first_look("Clerk at Acme Widgets\n- Ran the café\n",
                                              "Alex Example\n%s lead\n" % held)
                self.assertEqual(rows[0][1:], (["café"], "1 of 2"))

    def test_a_long_cell_of_words_is_not_cut_in_the_table(self):
        words = ("accounting budgeting forecasting inventory logistics purchasing receiving "
                 "reporting scheduling shipping")
        code, out, err = self.run_cli(
            "start", "--resume", self.write("cv.txt", RESUME + "- %s\n" % words),
            "--posting", self.write("posting.txt", "Clerk at Example Foods\n- %s\n" % words),
            "--folder", os.path.join(self.dir, "record"))
        self.assertEqual(code, 0, out + err)
        self.assertIn("| " + ", ".join(words.split()) + " |", out)

    def test_a_long_posting_line_is_not_cut_in_the_table(self):
        line = ("Two years of inventory counting across several warehouse sites, with a weekly "
                "written report of every shortage to the buyer")
        code, out, err = self.run_cli(
            "start", "--resume", self.write("cv.txt", RESUME),
            "--posting", self.write("posting.txt", "Clerk at Example Foods\n- %s\n" % line),
            "--folder", os.path.join(self.dir, "record"))
        self.assertEqual(code, 0, out + err)
        self.assertIn("| %s |" % line, out)

    def test_short_words_around_an_ampersand_are_one_word(self):
        rows = application.first_look(
            "Clerk at Acme Widgets\n- R&D, P&L, Q&A and AT&T\n- Own the R&amp;D plan\n",
            "Alex Example\nRan R&amp;D, the P&L, Q&A at AT&T\n")
        self.assertEqual(rows, [
            ("R&D, P&L, Q&A and AT&T", ["at&t", "p&l", "q&a", "r&d"], "4 of 4"),
            ("Own the R&amp;D plan", ["r&d"], "1 of 3")])

    def test_amp_is_never_a_word_from_the_entity(self):
        self.assertEqual(sorted(application._words("R&amp;D health&amp;safety").values()),
                         ["health", "r&d", "safety"])

    def test_longer_or_spaced_words_around_an_ampersand_stay_apart(self):
        self.assertEqual(sorted(application._words("health&safety P & L a&b&c").values()),
                         ["health", "safety"])


HEADER =('note: a page line cannot hold some characters, so v1 changed these lines of your '
          'résumé; if the meaning changed, correct them with "track-record version":')
ONLY_ONE = "note: 1 line of your résumé lost only bold, italic or code marks."
ONLY_TWO = "note: 2 lines of your résumé lost only bold, italic or code marks."
MORE_ONE = "  and 1 more line lost only bold, italic or code marks."
MORE_TWO = "  and 2 more lines lost only bold, italic or code marks."


def clean_at_d4f93fab(line):
    """application._clean as it was at d4f93fab, kept here so that a later change to the live
    code cannot move both sides of the comparison."""

    def collapse(text):
        text = re.sub(r"[\[\]`*\\|_]", " ", text).replace("&", "and")
        return re.sub(r"\s+", " ", text).strip()

    def builds(text):
        try:
            build._source_line(0, text)
        except build.BuildError:
            return False
        return True

    kept = collapse(line)
    plain = collapse(re.sub(r"[<>~]", " ", line))
    markers = ("## ", "Contact: ")
    hides = plain.startswith(markers) and not kept.startswith(markers)
    if (plain and not hides and not re.match(r"(?:- )?[<>]", kept)
            and (builds(kept) or (not builds(plain) and not builds("- " + plain)))):
        return kept
    return plain


class SaysWhatItChanged(FirstRun):
    """v1 keeps & and _ where the page takes them, and start names every other line it changed,
    counting those that lost only paired marks."""

    HEAD = "Avery Quintal\nContact: avery.quintal@example.com\n\nExperience\n"

    def said(self, body):
        """(start's output, v1's lines) for a résumé whose experience lines are ``body``."""
        code, out, err = self.run_cli(
            "start", "--resume", self.write("cv.txt", self.HEAD + body),
            "--posting", self.write("posting.txt", POSTING),
            "--folder", os.path.join(self.dir, "record"))
        self.assertEqual(code, 0, out + err)
        apps = os.path.join(self.dir, "record", "applications")
        app = os.path.join(apps, sorted(os.listdir(apps))[0])
        _ident, text = application.latest(app, "resume")
        return out, text.split("\n")

    def block(self, out):
        """The changed-lines note and the lines under it, or [] when start printed none."""
        lines = out.split("\n")
        if HEADER not in lines:
            return []
        first = lines.index(HEADER)
        last = first + 1
        while last < len(lines) and lines[last].startswith("  "):
            last += 1
        return lines[first:last]

    def test_ampersand_and_underscore_stay_where_the_page_takes_them(self):
        out, v1 = self.said("- Led R&D and AT&T work\n- Wrote snake_case name\n")
        self.assertIn("- Led R&D and AT&T work", v1)
        self.assertIn("- Wrote snake_case name", v1)
        self.assertNotIn("note: ", out)

    def test_a_line_the_page_refuses_is_as_before_and_is_listed(self):
        out, v1 = self.said("- Kept P & L &amp; more\n- _Led_ the team\n- cost | benefit\n")
        for held in ("- Kept P & L & more", "- Led the team", "- cost benefit"):
            self.assertIn(held, v1)
        # "_Led_" lost only its italic marks, so it is counted and not listed.
        self.assertEqual(self.block(out), [
            HEADER, '  v1 reads "Kept P & L & more"', '  v1 reads "cost benefit"',
            MORE_ONE])

    def test_amp_entity_is_stored_as_a_typed_ampersand_and_is_listed(self):
        # "&amp;" is what text copied from a web page holds.
        out, v1 = self.said("- Kept P & L &amp; more.\n- Led **R&amp;D** work\n- Kept the books "
                            "for\nthe P&amp;L group\n- > 40 R&amp;D pallets\n")
        for held in ("- Kept P & L & more.", "- Led R&D work",
                     "- Kept the books for the P&L group", "- 40 R&D pallets"):
            self.assertIn(held, v1)
        self.assertEqual(self.block(out), [
            HEADER, '  v1 reads "Kept P & L & more."', '  v1 reads "Led R&D work"',
            '  v1 reads "Kept the books for the P&L group"', '  v1 reads "40 R&D pallets"'])
        self.assertIn('so v1 reads "40 R&D pallets"', out)

    def test_amp_entity_in_a_contact_line_and_a_heading(self):
        page = application.to_build_markdown(
            "Alex Example\nalex@example.com | https://example.com/?a=1&amp;b=2\n\n"
            "Skills &amp; Tools\nSQL\n")
        self.assertIn("\nContact: alex@example.com · https://example.com/?a=1&b=2\n", page)
        self.assertIn("\n## Skills & Tools\n", page)

    def test_amp_entity_is_read_once(self):
        # A known limit: "&amp;amp;" is read as a typed "&amp;" was before, not as "&".
        page = application.to_build_markdown(self.HEAD + "- Kept &amp;amp; more\n")
        self.assertIn("\n- Kept andamp; more\n", page)

    def test_a_line_with_no_amp_entity_is_read_as_before(self):
        # A plain "&", and "&" and "amp;" that stand together only once the marks are off.
        _out, v1 = self.said("- Kept P & L & more.\n- &**amp;** rest\n")
        self.assertIn("- Kept P & L & more.", v1)
        self.assertIn("- andamp; rest", v1)

    STRUCK = ('note: v1 cannot show struck-through text, so "%s" is now ordinary text in your '
              'résumé; if you meant it gone, remove it with "track-record version".')

    def test_each_struck_span_that_reads_as_live_text_gets_a_note(self):
        out, v1 = self.said("- Cut from ~~9 s~~ 2 s\n- ~~a~~ and ~~b c~~\n- Kept the ~~old\n"
                            "ledger~~ books\n- Ran ~~a\u202eb~~ x\n")
        self.assertIn("- Cut from 9 s 2 s", v1)
        self.assertEqual([line for line in out.split("\n") if "struck-through" in line],
                         [self.STRUCK % span
                          for span in ("9 s", "a", "b c", "old ledger", "a\\u202eb")])

    def test_no_struck_note_without_a_span_that_lost_its_marks(self):
        # Nothing between the marks, a lone "~", spaces inside the marks, and a numbered line,
        # which build refuses with or without "~~", so v1 keeps them.
        out, v1 = self.said("- Kept ~~~~ and ~ one\n- ~~ apart ~~ desk\n\n1. ~~Led~~ the desk\n")
        self.assertIn("1. ~~Led~~ the desk", v1)
        self.assertNotIn("struck-through", out)

    def test_a_tag_like_sign_and_struck_text_are_listed(self):
        out, v1 = self.said("- Cut P99 <P99 to ~~2 s~~\n")
        self.assertIn("- Cut P99 P99 to 2 s", v1)
        self.assertEqual(self.block(out), [HEADER, '  v1 reads "Cut P99 P99 to 2 s"'])

    def test_a_sign_the_page_refuses_does_not_cost_the_ampersand(self):
        out, v1 = self.said("- R&D cut P99 <P99\n- > R&D led\n")
        self.assertIn("- R&D cut P99 P99", v1)
        self.assertIn("- R&D led", v1)
        self.assertEqual(self.block(out), [HEADER, '  v1 reads "R&D cut P99 P99"'])
        self.assertIn('so v1 reads "R&D led"', out)

    def test_marks_around_marks_leave_no_stray_underscore(self):
        out, v1 = self.said("- _**Led**_ the team\n- _[Ran]_ the desk\n")
        self.assertIn("- Led the team", v1)
        self.assertIn("- Ran the desk", v1)
        self.assertEqual(self.block(out), [HEADER, '  v1 reads "Ran the desk"', MORE_ONE])

    def test_an_underscore_does_not_hide_a_heading_or_a_contact_marker(self):
        for body in ("_## Notes\n", "_Contact: by post\n", "<## __\n"):
            with self.subTest(body=body):
                self.assertNotIn("_", application.to_build_markdown(self.HEAD + body))

    def test_a_known_heading_keeps_its_ampersand(self):
        page = application.to_build_markdown(
            "Avery Quintal\nContact: a@example.com\n\nSKILLS & TOOLS:\nSQL\n\nExperience ~\n"
            "- Counted stock\n")
        self.assertIn("\n## Skills & Tools\n", page)
        self.assertIn("\n## Experience\n", page)
        build.parse_source(page)

    def test_an_email_keeps_its_underscore(self):
        page = application.to_build_markdown("Alex Example\nalex_example@example.com\n")
        self.assertIn("\nContact: alex_example@example.com\n", page)

    def test_a_wrapped_bullet_keeps_both_and_is_named_once(self):
        out, v1 = self.said("- Led R&D for the\nsnake_case desk\n- Kept the books for\n"
                            "the P|L group\n")
        self.assertIn("- Led R&D for the snake_case desk", v1)
        self.assertEqual(self.block(out),
                         [HEADER, '  v1 reads "Kept the books for the P L group"'])

    def test_a_wrapped_bullet_that_began_with_a_sign_is_quoted_whole(self):
        out, v1 = self.said("- > 40 R&D pallets\na day\n")
        self.assertIn("- 40 R&D pallets a day", v1)
        self.assertIn('so v1 reads "40 R&D pallets a day"', out)
        self.assertEqual(self.block(out), [])

    def test_a_resume_with_no_such_characters_prints_no_note(self):
        code, out, err = self.run_cli("start", "--resume", self.write("cv.txt", RESUME),
                                      "--posting", self.write("posting.txt", POSTING),
                                      "--folder", os.path.join(self.dir, "record"))
        self.assertEqual(code, 0, out + err)
        self.assertNotIn("changed these lines", out)
        self.assertNotIn("lost only", out)

    def test_what_is_not_a_change(self):
        # Bullet marks, "#", a heading's capitals and colon, the contact label and bar, and
        # runs of spaces and tabs, a no-break space (common in Word and PDF text) among them;
        # a lone bullet mark says nothing was left of nothing.
        code, out, err = self.run_cli("start", "--resume", self.write(
            "cv.txt", "# Avery Quintal\nContact: avery@example.com\u00a0| +1 555 0142\n\n"
            "EXPERIENCE:\n\u2022 Counted\t900   shelves.\n\u2022\n## Side work\n"
            "\u2013 Kept\u00a0the books.\n"),
            "--posting", self.write("posting.txt", POSTING),
            "--folder", os.path.join(self.dir, "record"))
        self.assertEqual(code, 0, out + err)
        self.assertNotIn("changed these lines", out)
        self.assertNotIn("nothing is left", out)

    def test_paired_marks_only_are_counted_in_one_line(self):
        for body, wanted in (
                ("- **Led** the team\n", ONLY_ONE),
                ("**Led** the team\n", ONLY_ONE),
                ("- *Led* the team\n", ONLY_ONE),
                ("- _Led_ the team\n", ONLY_ONE),
                ("- __Led__ the team\n", ONLY_ONE),
                ("- ***Led*** the team\n", ONLY_ONE),
                ("- Kept the `count`\n", ONLY_ONE),
                ("- **Led** the team\n- Kept the `count`\n", ONLY_TWO)):
            with self.subTest(body=body):
                shutil.rmtree(os.path.join(self.dir, "record"), True)
                out, _v1 = self.said(body)
                self.assertEqual(out.count(wanted + "\n"), 1, out)
                self.assertNotIn(HEADER, out)
                self.assertNotIn("v1 reads", out)

    def test_counted_lines_come_after_the_listed_ones(self):
        out, _v1 = self.said("- **Led** the team\n- cost | benefit\n- *Ran* it\n")
        self.assertEqual(self.block(out),
                         [HEADER, '  v1 reads "cost benefit"', MORE_TWO])
        self.assertNotIn("note: 2 lines", out)

    def test_an_unpaired_mark_or_a_second_change_is_listed(self):
        out, _v1 = self.said("- Ran a 5* hotel desk\n- **Led** the cost | benefit review\n"
                             "- un*believ*able pace\n- Led **team**.\n")
        self.assertEqual(self.block(out), [
            HEADER, '  v1 reads "Ran a 5 hotel desk"',
            '  v1 reads "Led the cost benefit review"', '  v1 reads "un believ able pace"',
            MORE_ONE])

    def test_a_dropped_pair_leaves_no_stray_space(self):
        # A line that opens with a mark is read as a bullet, and stays one, a job line in bold
        # apart (the first row).
        for body, held in (
                ("**Acme**, 2020\n", "Acme, 2020"),
                ("- Led **Acme**, then left.\n", "- Led Acme, then left."),
                ("(**Acme**) 2020\n", "(Acme) 2020"),
                ("Joined `Acme`; shipped _fast_.\n", "Joined Acme; shipped fast."),
                ("- Kept **Acme**'s books\n", "- Kept Acme's books"),
                ("- Ran **Acme**-led work\n", "- Ran Acme-led work"),
                ("- Led **the\nteam**, then left\n", "- Led the team, then left")):
            with self.subTest(body=body):
                shutil.rmtree(os.path.join(self.dir, "record"), True)
                out, v1 = self.said(body)
                self.assertIn(held, v1)
                self.assertEqual(out.count(ONLY_ONE + "\n"), 1, out)
                self.assertNotIn(HEADER, out)

    def test_an_underscore_pair_taken_from_an_address_or_path_is_listed(self):
        # Without its "_" pair an address or file name is another one, so the line is named.
        # The last has a "/" and no ".", so each half of the rule has a case of its own.
        for line, read in (
                ("- Wrote https://example.com/_init_.py today",
                 "Wrote https://example.com/init.py today"),
                ("- Edited __init__.py", "Edited init.py"),
                ("- Ran `pkg/_a_.sh` nightly", "Ran pkg/a.sh nightly"),
                ("- Kept /srv/_a_ current", "Kept /srv/a current")):
            with self.subTest(line=line):
                shutil.rmtree(os.path.join(self.dir, "record"), True)
                out, v1 = self.said(line + "\n")
                self.assertIn("- " + read, v1)
                self.assertEqual(self.block(out), [HEADER, '  v1 reads "%s"' % read])
                self.assertNotIn("lost only", out)

    def test_a_pair_that_leaves_addresses_and_paths_as_written_is_counted(self):
        # Code and bold marks around a path change nothing in it, and a "." that ends a
        # sentence makes no path.
        for line in ("- Led **Acme**.", "- Shipped _fast_.", "- Read `src/app.py` first",
                     "- See **https://example.com/a** now", "- Kept _Acme_ books"):
            with self.subTest(line=line):
                shutil.rmtree(os.path.join(self.dir, "record"), True)
                out, _v1 = self.said(line + "\n")
                self.assertEqual(out.count(ONLY_ONE + "\n"), 1, out)
                self.assertNotIn(HEADER, out)

    def test_a_real_space_and_a_mark_that_is_not_a_pair_are_as_before(self):
        out, v1 = self.said("**Acme** , 2020\n- foo**bar**baz\n- foo`bar`baz\n- 5* hotel\n")
        for held in ("Acme , 2020", "- foo bar baz", "- 5 hotel"):
            self.assertIn(held, v1)
        self.assertEqual(self.block(out), [
            HEADER, '  v1 reads "foo bar baz"', '  v1 reads "foo bar baz"',
            '  v1 reads "5 hotel"', MORE_ONE])

    def test_dropping_a_pair_does_not_change_what_a_line_is(self):
        # Without the marks the first would be a contact line out of place and the second a
        # numbered list, which build refuses; both keep their spaces. A minus that a pair hid
        # is not taken for a bullet mark.
        out, v1 = self.said("`Contact`: led the team\n\n`1`. Led\n\n**-5%** waste\n\n"
                            "**-** Counted\n\n**Contact**: led the desk\n")
        for held in ("Contact : led the team", "1 . Led", "- -5% waste", "- Counted",
                     "- Contact: led the desk"):
            self.assertIn(held, v1)
        build.parse_source("\n".join(v1))

    def test_a_line_with_nothing_left_is_quoted_as_the_person_wrote_it(self):
        # "***" looks like a pair of marks around "*", but nothing of it is left to count.
        out, _v1 = self.said("- Counted stock.\n- ~~~\n## *\n***\n")
        self.assertEqual(self.block(out), [HEADER, '  nothing is left of "- ~~~"',
                                           '  nothing is left of "## *"',
                                           '  nothing is left of "***"'])
        self.assertNotIn("lost only", out)

    def test_a_sign_that_gets_no_sign_note_is_listed(self):
        out, _v1 = self.said("- <b>Led</b> x\n")
        self.assertNotIn("began with", out)
        self.assertEqual(self.block(out), [HEADER, '  v1 reads "b Led /b x"'])

    def test_a_leading_sign_alone_keeps_its_own_note_only(self):
        out, _v1 = self.said("- > 40 pallets a day\n**> 9 bays**\n")
        self.assertEqual(out.count("began with"), 2, out)
        self.assertEqual(self.block(out), [])
        self.assertNotIn("lost only", out)

    def test_every_quoted_line_is_a_line_of_v1(self):
        out, v1 = self.said("- Kept P & L &amp; more\n- cost | benefit\n- Ran a 5* desk\n"
                            "- > R&D led\n- Kept the books for\nthe P|L group\n")
        quoted = re.findall(r'v1 reads "([^"]*)"', out)
        self.assertEqual(len(quoted), 5, out)
        held = [line[2:] if line.startswith("- ") else line for line in v1]
        for line in quoted:
            self.assertIn(line, held)

    def test_control_characters_in_a_changed_line_are_escaped(self):
        out, _v1 = self.said("- Kept \x1b[2J the books\n")
        self.assertNotIn("\x1b", out)
        self.assertIn('  v1 reads "Kept \\x1b 2J the books"', out)

    def test_every_page_that_built_at_d4f93fab_still_builds(self):
        # Seeded, so the same lines are checked on every run. The control counts the lines that
        # now differ, which are the ones that keep & or _. A wrapped bullet is d4f93fab's clean of
        # its cleaned first line and the next line.
        rng = random.Random(20261221)
        tokens = ["&", "_", ";", "a", "#", "+", " ", "-", "|", "<", ">", "~", "*", "__",
                  "Contact:", "## ", "@", "`", "[", ".", "1", "amp"]
        header = "Avery Quintal\nContact: avery.quintal@example.com\n\nExperience\n"

        def words():
            return "".join(rng.choice(tokens) for _ in range(rng.randint(1, 9)))

        passing = differing = 0
        for number in range(6000):
            if number % 4:
                line = ("- " if rng.random() < 0.5 else "") + words()
                if not line.strip():
                    continue
                with mock.patch.object(application, "_clean", clean_at_d4f93fab):
                    before = application.to_build_markdown(header + line + "\n")
                page = application.to_build_markdown(header + line + "\n")
            else:
                first, rest = words().strip(), "a" + words()
                item = clean_at_d4f93fab(first)
                if not item or first[:1] in "-*#":
                    continue
                line = "- %s\n%s" % (first, rest)
                page = application.to_build_markdown(header + line + "\n")
                before = ("# Avery Quintal\nContact: avery.quintal@example.com\n\n"
                          "## Experience\n- %s\n" % clean_at_d4f93fab(item + " " + rest.strip()))
            try:
                build.parse_source(before)
            except build.BuildError:
                continue
            passing += 1
            if page != before:
                differing += 1
            with self.subTest(line=line):
                build.parse_source(page)
        self.assertGreater(differing, 100, "the control found too few lines that keep & or _")
        self.assertGreater(passing, differing)


NOTICE = ("We encourage people from every background and every kind of work history to "
          "apply | remote")
LEFT_OUT = "Left out as eligibility notices. If one is a duty, add it to "
LEFT_OUT_PERKS = "Left out as benefits or perks. If one asks something of you, add it to "


class WordStrikeThrough(FirstRun):
    """start says when words struck through in a .docx résumé are now ordinary text."""

    def started_word(self, *paragraphs):
        """start's output for a .docx whose paragraphs hold the runs given as (text, run
        properties)."""
        body = "".join(
            "<w:p>%s</w:p>" % "".join(
                '<w:r><w:rPr>%s</w:rPr><w:t xml:space="preserve">%s</w:t></w:r>' % (props, words)
                for words, props in runs)
            for runs in paragraphs)
        path = os.path.join(self.dir, "cv.docx")
        with zipfile.ZipFile(path, "w") as archive:
            archive.writestr("word/document.xml",
                             '<w:document xmlns:w="http://schemas.openxmlformats.org/'
                             'wordprocessingml/2006/main"><w:body>%s</w:body></w:document>' % body)
        code, out, err = self.run_cli("start", "--resume", path,
                                      "--posting", self.write("posting.txt", POSTING),
                                      "--folder", os.path.join(self.dir, "record"))
        self.assertEqual(code, 0, out + err)
        return [line for line in out.split("\n") if "struck-through" in line]

    HEAD = ([("Avery Quintal", "")], [("Contact: avery.quintal@example.com", "")],
            [("Experience", "")])

    def test_a_struck_run_gets_a_note(self):
        notes = self.started_word(*self.HEAD,
                                  [("Cut from ", ""), ("9 s", "<w:strike/>"), (" 2 s", "")])
        self.assertEqual(notes, [SaysWhatItChanged.STRUCK % "9 s"])

    def test_adjacent_struck_runs_are_one_span(self):
        once, twice = "<w:strike/>", '<w:dstrike w:val="true"/>'
        notes = self.started_word(*self.HEAD,
                                  [("Kept the", ""), (" old ", once), ("led", once),
                                   ("ger ", twice), ("books and ", ""), ("a pen", twice)])
        self.assertEqual(notes, [SaysWhatItChanged.STRUCK % span
                                 for span in ("old ledger", "a pen")])

    def test_a_struck_sign_with_no_letter_or_digit_gets_a_note(self):
        once = "<w:strike/>"
        notes = self.started_word(*self.HEAD,
                                  [("Changed cost by ", ""), ("-", once), ("5%", "")],
                                  [("Raised margin by 4", ""), ("%", once), (" in a year", "")],
                                  [("Saved ", ""), ("+", once), ("3 hours and ", ""),
                                   ("$", once), ("40", "")])
        self.assertEqual(notes, [SaysWhatItChanged.STRUCK % span
                                 for span in ("-", "%", "+", "$")])

    def test_strike_switched_off_or_no_words_gets_no_note(self):
        off = "".join('<w:%s w:val="%s"/>' % (tag, value)
                      for tag, value in (("strike", "0"), ("dstrike", "false")))
        notes = self.started_word(*self.HEAD,
                                  [("Kept ", off), ("the ", '<w:strike w:val="none"/>'),
                                   ("books", ""), (" ", "<w:strike/>")])
        self.assertEqual(notes, [])


class WordHeadingStyles(FirstRun):
    """A .docx heading style is stored as a "##" heading, except a Heading 2 or deeper that is a
    role line the page takes."""

    HEAD = ((None, "Avery Quintal"), (None, "Contact: avery.quintal@example.com"))

    def started_headings(self, *paragraphs, head=HEAD):
        """(start's output, v1's lines that start "#") for a .docx of an invented name and
        contact line and then ``paragraphs``, each (heading level or None, text)."""
        body = "".join(
            '<w:p>%s<w:r><w:t xml:space="preserve">%s</w:t></w:r></w:p>'
            % ('<w:pPr><w:pStyle w:val="Heading%d"/></w:pPr>' % level if level else "", words)
            for level, words in head + paragraphs)
        path = os.path.join(self.dir, "cv.docx")
        with zipfile.ZipFile(path, "w") as archive:
            archive.writestr("word/document.xml",
                             '<w:document xmlns:w="http://schemas.openxmlformats.org/'
                             'wordprocessingml/2006/main"><w:body>%s</w:body></w:document>' % body)
        code, out, err = self.run_cli("start", "--resume", path,
                                      "--posting", self.write("posting.txt", POSTING),
                                      "--folder", os.path.join(self.dir, "record"))
        self.assertEqual(code, 0, out + err)
        _ident, text = application.latest(self.app(), "resume")
        return out, [line for line in text.split("\n") if line.startswith("#")]

    def app(self):
        apps = os.path.join(self.dir, "record", "applications")
        return os.path.join(apps, os.listdir(apps)[0])

    def test_an_email_in_a_heading_style_under_the_name_is_the_contact_line(self):
        _out, headings = self.started_headings(
            (2, "Avery.Quintal@Example.Invalid"), (1, "Experience"), (None, "Led the team."),
            head=((None, "Avery Quintal"),))
        self.assertEqual(headings, ["# Avery Quintal", "## Experience"])
        _ident, text = application.latest(self.app(), "resume")
        self.assertTrue("Contact: Avery.Quintal@Example.Invalid" in text.split("\n"),
                        "the email line is not the contact line")
        self.assertTrue(application.CONTACT_PLACEHOLDER not in text,
                        "the placeholder stayed")

    def test_two_heading_2_sections_are_sections(self):
        out, headings = self.started_headings(
            (2, "Work History"), (None, "Led the team."),
            (2, "Volunteer Work"), (None, "Sorted donations."))
        self.assertEqual(headings, ["# Avery Quintal", "## Work History", "## Volunteer Work"])
        self.assertIn("v1 follows the page format", out)

    def test_headings_1_to_3_are_all_sections(self):
        _out, headings = self.started_headings(
            (1, "Career"), (2, "Warehouse Roles"), (3, "Night Shift"), (None, "Led the team."))
        self.assertEqual(headings, ["# Avery Quintal", "## Career", "## Warehouse Roles",
                                    "## Night Shift"])

    def test_capitals_bar_and_colon_are_tidied_and_the_notes_quote_the_page(self):
        out, headings = self.started_headings(
            (2, "side projects:"), (None, "Built a shed."),
            (2, "tools | systems"), (None, "Kept the scanner."))
        self.assertEqual(headings, ["# Avery Quintal", "## Side Projects", "## Tools Systems"])
        self.assertIn('  v1 reads "## Tools Systems"', out.split("\n"))

    def test_a_heading_2_role_line_stays_a_role_line(self):
        _out, headings = self.started_headings(
            (1, "Experience"), (2, "Stock Lead | 2019 - 2021"), (None, "Led the team."),
            (3, "Example Grocers | 2016 - 2019 | Stock Clerk"), (None, "Counted stock."))
        self.assertEqual(headings, ["# Avery Quintal", "## Experience",
                                    "### Stock Lead | 2019 - 2021",
                                    "### Example Grocers | 2016 - 2019 | Stock Clerk"])

    def test_a_heading_1_role_line_is_a_section(self):
        _out, headings = self.started_headings(
            (1, "Stock Lead | 2019 - 2021"), (None, "Led the team."))
        self.assertEqual(headings, ["# Avery Quintal", "## Stock Lead 2019 - 2021"])

    def test_a_heading_2_line_the_page_refuses_as_a_role_is_a_section(self):
        _out, headings = self.started_headings(
            (2, "Stock Lead | Example Grocers | 2019 - 2021"), (None, "Led the team."))
        self.assertEqual(headings, ["# Avery Quintal",
                                    "## Stock Lead Example Grocers 2019 - 2021"])

    def test_marks_typed_in_an_ordinary_paragraph_keep_their_level(self):
        _out, headings = self.started_headings(
            (2, "Experience"), (None, "### Night Shift"), (None, "Led the team."))
        self.assertEqual(headings, ["# Avery Quintal", "## Experience", "### Night Shift"])

    def test_a_role_line_above_your_experience_heading_gets_it_once(self):
        _out, headings = self.started_headings(
            (2, "Stock Lead | 2019 - 2021"), (None, "Led the team."), (1, "Experience"),
            (2, "Stock Clerk | 2016 - 2019"), (None, "Counted stock."))
        self.assertEqual(headings, ["# Avery Quintal", "## Experience",
                                    "### Stock Lead | 2019 - 2021",
                                    "### Stock Clerk | 2016 - 2019"])

    def test_a_role_line_above_your_capitals_experience_line_gets_it_once(self):
        _out, headings = self.started_headings(
            (2, "Stock Lead | 2019 - 2021"), (None, "Led the team."), (None, "EXPERIENCE"),
            (2, "Stock Clerk | 2016 - 2019"), (None, "Counted stock."))
        self.assertEqual(headings, ["# Avery Quintal", "## Experience",
                                    "### Stock Lead | 2019 - 2021",
                                    "### Stock Clerk | 2016 - 2019"])

    def test_another_section_between_a_role_line_and_experience_keeps_both_headings(self):
        _out, headings = self.started_headings(
            (2, "Stock Lead | 2019 - 2021"), (None, "Led the team."), (1, "Summary"),
            (None, "Kept shelves."), (1, "Experience"),
            (2, "Stock Clerk | 2016 - 2019"), (None, "Counted stock."))
        self.assertEqual(headings, ["# Avery Quintal", "## Experience",
                                    "### Stock Lead | 2019 - 2021", "## Summary",
                                    "## Experience", "### Stock Clerk | 2016 - 2019"])

    def test_a_markdown_role_line_above_your_experience_heading_gets_it_once(self):
        resume = self.write("cv.md", "Avery Quintal\nContact: avery.quintal@example.com\n\n"
                            "### Stock Lead | 2019 - 2021\n\n- Led the team.\n\n"
                            "## Experience\n\n### Stock Clerk | 2016 - 2019\n\n- Counted stock.\n")
        code, out, err = self.run_cli("start", "--resume", resume,
                                      "--posting", self.write("posting.txt", POSTING),
                                      "--folder", os.path.join(self.dir, "record"))
        self.assertEqual(code, 0, out + err)
        _ident, text = application.latest(self.app(), "resume")
        self.assertEqual([line for line in text.split("\n") if line.startswith("#")],
                         ["# Avery Quintal", "## Experience", "### Stock Lead | 2019 - 2021",
                          "### Stock Clerk | 2016 - 2019"])


class WordHyphens(FirstRun):
    """A .docx non-breaking hyphen is read as "-"; a soft hyphen is dropped."""

    def word(self, *runs):
        """The path of a .docx of the invented head lines and one paragraph of the runs given."""
        head = "".join("<w:p><w:r><w:t>%s</w:t></w:r></w:p>" % line for line in
                       ("Avery Quintal", "Contact: avery.quintal@example.com", "Experience"))
        path = os.path.join(self.dir, "cv.docx")
        with zipfile.ZipFile(path, "w") as archive:
            archive.writestr("word/document.xml",
                             '<w:document xmlns:w="http://schemas.openxmlformats.org/'
                             'wordprocessingml/2006/main"><w:body>%s<w:p>%s</w:p></w:body>'
                             '</w:document>' % (head, "".join(runs)))
        return path

    @staticmethod
    def run_of(words, mark="", struck=False):
        """A run of ``words``, with the empty element ``mark`` before them."""
        return ('<w:r><w:rPr>%s</w:rPr>%s<w:t xml:space="preserve">%s</w:t></w:r>'
                % ("<w:strike/>" if struck else "", "<w:%s/>" % mark if mark else "", words))

    def test_a_non_breaking_hyphen_is_a_hyphen(self):
        path = self.word(self.run_of("Changed cost by "), self.run_of("5%", "noBreakHyphen"))
        self.assertIn("\nChanged cost by -5%\n", docx_text.text(path))

    def test_a_soft_hyphen_is_dropped(self):
        path = self.word(self.run_of("Kept the in"), self.run_of("ventory", "softHyphen"))
        self.assertIn("\nKept the inventory\n", docx_text.text(path))

    def test_a_struck_non_breaking_hyphen_gets_the_note(self):
        path = self.word(self.run_of("Changed cost by "),
                         self.run_of("", "noBreakHyphen", struck=True), self.run_of("5%"))
        code, out, err = self.run_cli("start", "--resume", path,
                                      "--posting", self.write("posting.txt", POSTING),
                                      "--folder", os.path.join(self.dir, "record"))
        self.assertEqual(code, 0, out + err)
        self.assertEqual([line for line in out.split("\n") if "struck-through" in line],
                         [SaysWhatItChanged.STRUCK % "-"])

    def test_a_tracked_deleted_non_breaking_hyphen_stays_dropped(self):
        deleted = ('<w:del w:id="1" w:author="Avery"><w:r><w:delText xml:space="preserve">about'
                   '</w:delText><w:noBreakHyphen/></w:r></w:del>')
        path = self.word(self.run_of("Changed cost by "), deleted, self.run_of("5%"))
        self.assertIn("\nChanged cost by 5%\n", docx_text.text(path))

    def test_a_deleted_struck_non_breaking_hyphen_alone_leaves_nothing(self):
        deleted = ('<w:del w:id="1" w:author="Avery">%s</w:del>'
                   % self.run_of("", "noBreakHyphen", struck=True))
        struck = []
        got = docx_text.text(self.word(deleted), struck)
        self.assertEqual(got, "Avery Quintal\nContact: avery.quintal@example.com\nExperience\n")
        self.assertEqual(struck, [])

    def test_a_moved_from_non_breaking_hyphen_goes_with_its_words(self):
        for tag, line in (("delText", "Led the team."), ("t", "Led the second-shift team.")):
            moved = ('<w:moveFrom w:id="1" w:author="Avery"><w:r><w:%s>second</w:%s>'
                     '<w:noBreakHyphen/><w:%s xml:space="preserve">shift </w:%s></w:r></w:moveFrom>'
                     % (tag, tag, tag, tag))
            path = self.word(self.run_of("Led the "), moved, self.run_of("team."))
            self.assertIn("\n%s\n" % line, docx_text.text(path), tag)

    def test_an_inserted_non_breaking_hyphen_is_a_hyphen(self):
        inserted = ('<w:ins w:id="1" w:author="Avery">%s</w:ins>'
                    % self.run_of("5%", "noBreakHyphen"))
        path = self.word(self.run_of("Changed cost by "), inserted)
        self.assertIn("\nChanged cost by -5%\n", docx_text.text(path))


class WordUnreadParts(FirstRun):
    """start says which parts of a Word résumé hold words it does not read; invented text only."""

    WORDS = ("Avery Quintal", "Contact: avery.quintal@example.com", "Experience", "Led the team.")
    PREFIX = "note: start does not read the "
    TAIL = (" of a Word file, so v1 does not hold the words there. To add any you need, edit a "
            "page written out from v1: track-record drafts extract APP/resume.md v1 --out FILE, "
            "then run: track-record version APP resume --from FILE --change "
            "\"words start did not read\"")

    def notes_for(self, parts):
        """The note lines of start's output for a .docx whose body holds WORDS and whose other
        parts are the ``parts`` given as {archive name: XML}."""
        body = "".join("<w:p><w:r><w:t>%s</w:t></w:r></w:p>" % line for line in self.WORDS)
        path = os.path.join(self.dir, "cv.docx")
        with zipfile.ZipFile(path, "w") as archive:
            archive.writestr("word/document.xml",
                             '<w:document xmlns:w="http://schemas.openxmlformats.org/'
                             'wordprocessingml/2006/main"><w:body>%s</w:body></w:document>' % body)
            for name, xml in parts.items():
                archive.writestr(name, xml)
        code, out, err = self.run_cli("start", "--resume", path,
                                      "--posting", self.write("posting.txt", POSTING),
                                      "--folder", os.path.join(self.dir, "record"))
        self.assertEqual(code, 0, out + err)
        return [line for line in out.split("\n") if line.startswith(self.PREFIX)]

    @staticmethod
    def part(tag, text):
        return ('<w:%s xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                '<w:p><w:r><w:t>%s</w:t></w:r></w:p></w:%s>' % (tag, text, tag))

    def test_one_part_with_words_is_named_in_one_note(self):
        notes = self.notes_for({"word/header1.xml": self.part("hdr", "Acme Ltd, Leeds")})
        self.assertEqual(notes, [self.PREFIX + "header" + self.TAIL])

    def test_two_parts_are_named_with_and(self):
        notes = self.notes_for({"word/header1.xml": self.part("hdr", "Acme Ltd, Leeds"),
                                "word/footnotes.xml": self.part("footnotes", "A note.")})
        self.assertEqual(notes, [self.PREFIX + "header and footnotes" + self.TAIL])

    def test_three_parts_are_named_with_a_comma_and_and(self):
        notes = self.notes_for({"word/footer1.xml": self.part("ftr", "Quintal footer"),
                                "word/endnotes.xml": self.part("endnotes", "An end note."),
                                "word/header1.xml": self.part("hdr", "Acme Ltd, Leeds")})
        self.assertEqual(len(notes), 1, notes)
        self.assertTrue(notes[0].startswith(self.PREFIX + "header, footer and endnotes"),
                        notes[0])

    def test_an_empty_footnotes_part_gets_no_note(self):
        separator = ('<w:footnotes xmlns:w="http://schemas.openxmlformats.org/'
                     'wordprocessingml/2006/main"><w:footnote w:type="separator" w:id="-1">'
                     '<w:p><w:r><w:separator/></w:r></w:p></w:footnote></w:footnotes>')
        self.assertEqual(self.notes_for({"word/footnotes.xml": separator}), [])

    def test_a_file_with_none_of_these_parts_gets_no_note(self):
        self.assertEqual(self.notes_for({}), [])

    def test_a_damaged_header_is_named_and_start_finishes(self):
        notes = self.notes_for({"word/header1.xml":
                                '<w:hdr xmlns:w="http://schemas.openxmlformats.org/'
                                'wordprocessingml/2006/main"><w:p><w:r><w:t>Acme'})
        self.assertEqual(notes, [self.PREFIX + "header" + self.TAIL])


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


class ClaimCheckNotRead(FirstRun):
    """The version claim check says which lines it does not read, and every line it reads is
    approved on these pages: a contact line and a plain heading on a résumé, a date, a greeting
    and a sign-off with the name under it on a letter."""

    RESUME_CHECK = ("claim check: every line it reads is approved (not read: sign-off and your name "
                    "where it repeats; read only for sentences you refused: contact-only lines, and "
                    "your name or section headings with no figure other than a year, \"I\" or "
                    "\"we\")")
    LETTER_CHECK = ("claim check: every line it reads is approved (not read: the greeting and any "
                    "date above it, sign-off, and your name where it repeats; read only for "
                    "sentences you refused: contact-only lines, and your name or section headings "
                    "with no figure other than a year, \"I\" or \"we\")")

    def test_a_resume_says_what_it_does_not_read(self):
        app = self.started()
        self.approve("Counted 900 shelves each week.")
        code, out, err = self.run_cli("version", app, "resume", "--from", self.write(
            "plain.md", "# Avery Quintal\nContact: avery.quintal@example.com · +1 555 0142\n\n"
                        "## Skills\n\n- Counted 900 shelves each week.\n"),
            "--change", "a plain heading")
        self.assertEqual(code, 0, out + err)
        self.assertIn(self.RESUME_CHECK, out)

    def test_a_letter_says_what_it_does_not_read(self):
        app = self.started()
        self.approve("I admire Example Foods.", "Counted 900 shelves each week.")
        code, out, err = self.run_cli("version", app, "letter", "--from", self.write(
            "dated.md", "# Avery Quintal\nContact: avery.quintal@example.com\n\nMarch 12, 2026\n\n"
                        "Dear hiring team,\n\nI admire Example Foods.\n\n"
                        "Counted 900 shelves each week.\n\nSincerely,\n\nAvery Quintal\n"),
            "--change", "a dated letter")
        self.assertEqual(code, 0, out + err)
        self.assertIn(self.LETTER_CHECK, out)


class TitleLine(FirstRun):
    """start keeps a "Title:" line directly after the name, where the page format puts it; the
    contact lines, or the placeholder, go under it."""

    CONTACT = "Contact: ada@example.invalid\n"
    BODY = "\nEXPERIENCE\n- Counted stock each week.\n"
    PAGE_BODY = "\n\n## Experience\n- Counted stock each week.\n"

    def page(self, versions):
        app = os.path.dirname(os.path.join(self.dir, "record", versions))
        return application.latest(app, "resume")[1]

    def test_the_format_line_is_about_v1_and_not_your_file(self):
        out, _versions = self.start_output("# Ada Example\nTitle: Warehouse Lead\n"
                                           + self.BODY + "ada@example.invalid\n")
        self.assertIn("made résumé version v1 from your résumé; v1 follows the page format\n",
                      out)
        self.assertNotIn("already follows", out)

    def test_v1_keeps_the_name_title_and_contact_lines(self):
        out, versions = self.start_output(
            "# Ada Example\nTitle: Warehouse Lead\n" + self.CONTACT + self.BODY)
        page = self.page(versions)
        self.assertEqual(page, "# Ada Example\nTitle: Warehouse Lead\n"
                         "Contact: ada@example.invalid" + self.PAGE_BODY)
        build.parse_source(page)
        self.assertIn("v1 follows the page format", out)
        self.assertNotIn("placeholder", out)
        self.assertNotIn("v1 reads", out)

    def test_a_resume_with_no_title_line_is_as_before(self):
        out, versions = self.start_output("# Ada Example\n" + self.CONTACT + self.BODY)
        self.assertEqual(self.page(versions),
                         "# Ada Example\nContact: ada@example.invalid" + self.PAGE_BODY)
        self.assertNotIn("placeholder", out)

    def test_with_no_contact_line_the_placeholder_goes_under_the_title(self):
        # No section heading either, so that the added one must go under the placeholder.
        out, versions = self.start_output(
            "Ada Example\nTitle: Warehouse Lead\n- Counted stock each week.\n")
        self.assertEqual(self.page(versions), "# Ada Example\nTitle: Warehouse Lead\n"
                         "Contact: your email and phone" + self.PAGE_BODY)
        self.assertIn("note: start read no contact line directly under your name, so v1 holds "
                      "a placeholder to replace with your own contact details: \"Contact: your "
                      "email and phone\" at %s line 9. A line like \"ana@example.com | "
                      "555-0142 | Portland, OR\" directly under your name is read; a town name "
                      "on its own, such as Portland, is not. If your details also show up lower "
                      "down in v1, delete the lower copy.\n" % versions, out)
        lines = Path(self.dir, "record", versions).read_text(encoding="utf-8").split("\n")
        self.assertEqual(lines[8], "Contact: your email and phone")

    def test_a_title_keeps_its_bar_and_is_offered_for_approval(self):
        title = "Warehouse Lead | Inventory Control"
        for label in ("Title:", "**Title:**"):
            with self.subTest(label=label):
                shutil.rmtree(os.path.join(self.dir, "record"), True)
                out, versions = self.start_output(
                    "Ada Example\n%s %s\n%s%s" % (label, title, self.CONTACT, self.BODY))
                page = self.page(versions)
                self.assertEqual(page, "# Ada Example\nTitle: %s\nContact: ada@example.invalid"
                                 % title + self.PAGE_BODY)
                build.parse_source(page)
                self.assertNotIn("v1 reads", out)
                app = Path(self.dir, "record", versions).parent
                proposals = "".join(path.read_text(encoding="utf-8")
                                    for path in app.glob("*proposals*.txt"))
                self.assertIn("proposed\t%s\t" % title, proposals)


class ShortTitle(FirstRun):
    """A title of one or two words is offered on its "Title:" line when a file under sources/
    holds it that way (docs/specs/approve.md section 3); every other short line is counted."""

    CONTACT = "Contact: ada@example.invalid\n"
    BODY = "\nEXPERIENCE\n- Counted stock each week.\n"
    LETTER = ("# Ada Example\nContact: ada@example.invalid\n\nDear hiring team,\n\n"
              "I admire Example Foods.\n\nCounted stock each week.\n\n"
              "I would count every aisle.\n\nThank you for reading.\n")

    def add_letter(self, app):
        self.approve("I admire Example Foods.", "I would count every aisle.",
                     "Thank you for reading.")
        storage.add_version(os.path.join(app, "letter.md"), self.LETTER, "first letter")

    def approve_offered(self, proposals):
        """List ``proposals`` and say yes to every entry offered."""
        code, listing, err = self.run_cli("approve", "--proposals", proposals)
        self.assertEqual(code, 0, listing + err)
        numbers = ",".join(re.findall(r"^offered #(\d+)$", listing, re.M))
        code, out, err = self.run_cli("approve", "--proposals", proposals, "--shown",
                                      listing.split("shown: ")[1].strip(), "--yes", numbers)
        self.assertEqual(code, 0, out + err)

    def offered(self, app, version_text):
        """(what approval_offer says of ``version_text``, everything it proposes)."""
        record = os.path.join(self.dir, "record")
        out = "\n".join(application.approval_offer(record, app, "resume", "v9", version_text))
        return out, "".join(path.read_text(encoding="utf-8")
                            for path in Path(app).glob("resume-v9-proposals*.txt"))

    def test_a_two_word_title_is_approved_and_finishes(self):
        app = self.started("Ada Example\nTitle: Warehouse Lead\n" + self.CONTACT + self.BODY)
        proposals = Path(app, "resume-v1-proposals.txt")
        self.assertIn("proposed\tWarehouse Lead\tsources/cv.txt\nquote\tWarehouse Lead\n",
                      proposals.read_text(encoding="utf-8"))
        self.approve_offered(str(proposals))
        self.add_letter(app)
        code, out, err = self.run_cli("finish", app)
        self.assertEqual(code, 0, out + err)

    def test_the_message_about_short_lines_gets_an_unlabelled_title_finished(self):
        # Known limit: with the title above the contact line, v1 fails the page format, so the
        # message is printed only once that is put right.
        resume = "Ada Example\n" + self.CONTACT + "Warehouse Lead\n" + self.BODY
        for where in ("cv.txt", "note.txt"):
            with self.subTest(the_line_is_written_in=where):
                shutil.rmtree(os.path.join(self.dir, "record"), True)
                code, out, err = self.run_cli(
                    "start", "--resume", self.write("cv.txt", resume), "--posting",
                    self.write("posting.txt", POSTING), "--folder",
                    os.path.join(self.dir, "record"))
                self.assertEqual(code, 0, out + err)
                self.assertIn("If one is your job title, keep it: start that line with "
                              "\"Title: \" and put it directly under your name in the version, "
                              "have the same line in a plain text file under sources/ (your "
                              "résumé there if it is plain text, or a note of your own), then "
                              "add the version again.", out)
                apps = Path(self.dir, "record", "applications")
                app = str(apps / os.listdir(apps)[0])
                # As told: the label and the place in the version, the same line in sources/.
                held = resume.replace("\nWarehouse Lead\n", "\nTitle: Warehouse Lead\n") \
                    if where == "cv.txt" else "Title: Warehouse Lead\n"
                self.write("record/sources/" + where, held)
                version = application.latest(app, "resume")[1].replace("\n\nWarehouse Lead", "")
                version = version.replace("# Ada Example\n",
                                          "# Ada Example\nTitle: Warehouse Lead\n")
                code, out, err = self.run_cli("version", app, "resume", "--from",
                                              self.write("edit.md", version), "--change", "title")
                self.assertEqual(code, 0, out + err)
                self.approve_offered(str(Path(app, "resume-v2-proposals.txt")))
                self.add_letter(app)
                code, out, err = self.run_cli("finish", app)
                self.assertEqual(code, 0, out + err)

    def followed(self, resume):
        """Run start on ``resume`` and then do what the output says, and only that, up to a
        finish that exits 0."""
        out, _path = self.start_output(resume)
        first = next(line for line in out.split("\n") if line.startswith("made résumé version"))
        self.assertIn('a job title directly under the name starts "Title: "', first)
        self.assertIn("If it is your job title", out)
        commands = [shlex.split(found)[1:] for found in
                    re.findall(r"^ +(?:\d\. .*?: )?(track-record .+)$", out, re.M)]
        extract, version = commands
        code, said, err = self.run_cli(*extract)
        self.assertEqual(code, 0, said + err)
        page = Path(extract[extract.index("--out") + 1])
        delete = re.findall(r"^ +delete the line: (.+)$", out, re.M)
        put = re.findall(r"^ {8}((?:Title|Contact): .+)$", out, re.M)
        lines = page.read_text(encoding="utf-8").split("\n")
        for line in delete:
            lines.remove(line)
        lines[1:1] = put
        page.write_text("\n".join(lines), encoding="utf-8")
        source = re.search(r"new plain text file in (.+?) that holds the line: (.+)$", out, re.M)
        if source:
            self.write(os.path.join(source.group(1), "job-title.txt"), source.group(2) + "\n")
        code, said, err = self.run_cli(*version)
        self.assertEqual(code, 0, said + err)
        apps = Path(self.dir, "record", "applications")
        app = str(apps / os.listdir(apps)[0])
        self.approve_offered(str(Path(app, "resume-v2-proposals.txt")))
        self.add_letter(app)
        code, said, err = self.run_cli("finish", app)
        self.assertEqual(code, 0, said + err)
        return out, application.latest(app, "resume")[1]

    def test_an_unlabelled_title_above_the_contact_line_is_told_how_from_the_start(self):
        for title, contact, short in (
                ("Warehouse Lead", self.CONTACT, True),
                ("**Warehouse Lead**", "ada@example.invalid | 503-555-0142\n", True),
                ("Senior Warehouse Operations Lead", self.CONTACT, False)):
            with self.subTest(title=title):
                shutil.rmtree(os.path.join(self.dir, "record"), True)
                out, page = self.followed("Ada Example\n%s\n%s%s" % (title, contact, self.BODY))
                self.assertEqual("that holds the line:" in out, short)
                self.assertTrue(page.startswith(
                    "# Ada Example\nTitle: %s\nContact: ada@example.invalid" % title.strip("*")),
                    page)

    def test_a_line_that_is_not_a_title_above_the_contact_line_gets_no_title_advice(self):
        for under_name in ("SUMMARY", "- Counted stock each week."):
            with self.subTest(under_name=under_name):
                shutil.rmtree(os.path.join(self.dir, "record"), True)
                out, _path = self.start_output(
                    "Ada Example\n%s\n%s%s" % (under_name, self.CONTACT, self.BODY))
                self.assertNotIn("If it is your job title", out)

    def test_a_title_no_source_holds_as_a_title_line_is_counted(self):
        app = self.started("Ada Example\n" + self.CONTACT + "Dock Lead\n" + self.BODY)
        out, proposals = self.offered(app, "# Ada Example\nTitle: Dock Lead\n" + self.CONTACT
                                      + "\n## Experience\n- Counted stock each week.\n")
        self.assertIn("1 line under three words cannot be proposed", out)
        self.assertNotIn("Dock Lead", proposals)

    def test_only_the_title_line_of_the_page_is_proposed_under_three_words(self):
        app = self.started("Ada Example\nTitle: Warehouse Lead\n" + self.CONTACT + self.BODY)
        out, proposals = self.offered(app, "# Ada Example\n" + self.CONTACT
                                      + "\n## Experience\n\nWarehouse Lead\n")
        self.assertIn("1 line under three words cannot be proposed", out)
        self.assertNotIn("Warehouse Lead", proposals)


class OwnContactLine(unittest.TestCase):
    """A "Contact:" line under the name that the contact rule does not read whole is still the
    person's: v1 holds it as the contact line, never beside the placeholder."""

    def test_v1_holds_the_line_and_no_placeholder(self):
        mail = "pip.vale@example.com"
        for line, held in (
                ("**Contact:** %s | (503) 555-0142" % mail, "%s · (503) 555-0142" % mail),
                ("**Contact: %s**" % mail, mail),
                ("Contact: %s | Portland, Oregon" % mail, "%s · Portland, Oregon" % mail),
                ("Contact: %s · London, UK" % mail, "%s · London, UK" % mail),
                ("Contact: %s | LinkedIn: in/pipvale" % mail, "%s · LinkedIn: in/pipvale" % mail),
                ("Contact: Email: %s | Phone: 503-555-0142" % mail,
                 "Email: %s · Phone: 503-555-0142" % mail),
                ("Contact: %s | Remote" % mail, "%s · Remote" % mail),
                ("Contact: %s; 503-555-0142" % mail, "%s; 503-555-0142" % mail),
                ("Contact: %s - 503-555-0142" % mail, "%s - 503-555-0142" % mail),
                ("Contact: %s." % mail, "%s." % mail),
                ("Contact: %s / 503-555-0142" % mail, "%s / 503-555-0142" % mail),
                ("Contact: %s | pipvale.xyz" % mail, "%s · pipvale.xyz" % mail),
                ("Contact: %s | open to relocation" % mail, "%s · open to relocation" % mail)):
            with self.subTest(line=line):
                page = application.to_build_markdown(
                    "Pip Vale\n%s\n\nEXPERIENCE\n- Counted stock.\n" % line)
                self.assertNotIn(application.CONTACT_PLACEHOLDER, page)
                self.assertTrue(page.startswith("# Pip Vale\nContact: %s\n\n" % held), page)
                self.assertEqual(page.count("Contact:"), 1, page)
                build.parse_source(page)

    def test_a_bullet_mark_is_taken_off_the_line(self):
        mail = "pip.vale@example.com"
        for mark in ("• ", "* ", "– ", "•"):
            for said, held in (("Contact: %s" % mail, mail),
                               ("Contact: %s | Remote" % mail, "%s · Remote" % mail),
                               ("**Contact:** %s" % mail, mail)):
                line = mark + said
                with self.subTest(line=line):
                    text = "Pip Vale" + chr(10) + line + """

EXPERIENCE
- Counted stock.
"""
                    page = application.to_build_markdown(text)
                    self.assertNotIn(application.CONTACT_PLACEHOLDER, page)
                    self.assertEqual(page.splitlines()[:3],
                                     ["# Pip Vale", "Contact: " + held, ""], page)
                    self.assertEqual(page.count("Contact:"), 1, page)
                    self.assertFalse(any("v1 reads" in note
                                         for note in application.change_notes(text)))
                    build.parse_source(page)

    def test_a_bulleted_label_with_no_contact_detail_is_still_not_the_contact_line(self):
        page = application.to_build_markdown("""Pip Vale
• Contact: ask at the front desk

Skills
SQL
""")
        self.assertIn(application.CONTACT_PLACEHOLDER, page)

    def test_contact_lines_under_it_stay_with_it(self):
        page = application.to_build_markdown(
            "Pip Vale\nContact: pip.vale@example.com | Remote\nPortland, OR\n\nSkills\nSQL\n")
        self.assertIn("\nContact: pip.vale@example.com · Remote\nContact: Portland, OR\n", page)


class HeadingCapitals(unittest.TestCase):
    """v1 keeps the capitals a person typed in a heading of theirs."""

    def test_acronyms_and_camel_case_names_are_kept(self):
        for line, held in (
                ("### Senior Engineer, NASA", "### Senior Engineer, NASA"),
                ("## DevOps Lead at McExample", "## DevOps Lead at McExample"),
                ("# XYZ - GraphQL Architect", "## XYZ - GraphQL Architect"),
                ("# devOps lead at McExample", "## devOps Lead At McExample"),
                ("### **ExampleX** engineer", "### ExampleX engineer"),
                ("### Lead, iExample (2008-2009)", "### Lead, iExample (2008-2009)"),
                ("## projects for the FDA and UX:", "## projects for the FDA and UX:")):
            with self.subTest(line=line):
                page = application.to_build_markdown(
                    "Pip Vale\nContact: pip.vale@example.com\n\n%s\n- Shipped a tool\n" % line)
                self.assertIn("\n%s\n" % held, page)

    def test_only_unmarked_section_names_are_normalized(self):
        for line, held in (("EXPERIENCE", "Experience"), ("## KEY SKILLS:", "KEY SKILLS:"),
                           ("KEY SKILLS:", "Key Skills"),
                           ("technical skills", "Technical Skills")):
            with self.subTest(line=line):
                page = application.to_build_markdown(
                    "Pip Vale\nContact: pip.vale@example.com\n\n%s\n- Shipped a tool\n" % line)
                self.assertIn("\n## %s\n" % held, page)


class OwnHeadingsAndBoldJobLines(FirstRun):
    """start keeps the person's heading words and reads a job line set in bold as a line
    of its own, not a bullet. Each test reads the saved first version."""

    HEAD = "Avery Quintal\nContact: avery.quintal@example.com\n\n## Experience\n\n"
    TAIL = "\n- Counted 900 shelves each week.\n"

    def saved(self, line):
        """The lines of v1 as start saved it, for a résumé holding ``line`` under a section."""
        shutil.rmtree(os.path.join(self.dir, "record"), True)
        app = self.started(self.HEAD + line + self.TAIL)
        return application.latest(app, "resume")[1].split("\n")

    def test_a_heading_keeps_its_words_and_capitals(self):
        # Mutant: pass a kept heading through _title_words; "to" comes back as "To".
        line = "## stock lead, Example Grocers, 2019 to 2021"
        self.assertIn(line, self.saved(line))

    def versioned_headings(self, body):
        """Submit the extracted v1 unchanged and return its sections and roles in order."""
        shutil.rmtree(os.path.join(self.dir, "record"), True)
        app = self.started(self.HEAD.partition("## ")[0] + body + self.TAIL)
        page = Path(app, "resume-v1.md")
        code, out, err = self.run_cli("drafts", "extract", os.path.join(app, "resume.md"),
                                      "v1", "--out", str(page))
        self.assertEqual(code, 0, out + err)
        code, out, err = self.run_cli("version", app, "resume", "--from", str(page),
                                      "--change", "Check imported page")
        self.assertEqual(code, 0, out + err)
        return [line for line in page.read_text(encoding="utf-8").splitlines()
                if line.startswith("##")]

    def test_a_role_reuses_the_first_experience_heading_as_written(self):
        role = "### Analyst | 2020 - 2023"
        for heading in ("## EXPERIENCE:", "## eXperience!", "## experience"):
            with self.subTest(heading=heading):
                body = role + "\n- Counted stock.\n\n" + heading
                self.assertEqual(self.versioned_headings(body), [heading, role])

    def test_known_sections_keep_their_words_at_the_level_version_accepts(self):
        for line, held in (("## EXPERIENCE:", "## EXPERIENCE:"), ("### SKILLS", "## SKILLS"),
                           ("#### work HISTORY:", "## work HISTORY:"),
                           ("### KEY | Skills:", "## KEY Skills:"), ("SKILLS:", "## Skills")):
            with self.subTest(line=line):
                self.assertEqual(self.versioned_headings(line), [held])

    def test_a_heading_keeps_its_level(self):
        # Mutant: mark every heading "## ".
        for line in ("### Stock Lead, Example Grocers, 2019 - 2021",
                     "#### Stock Lead, Example Grocers, 2019 - 2021"):
            with self.subTest(line=line):
                self.assertIn(line, self.saved(line))

    def test_a_heading_keeps_its_bars(self):
        # Mutant: hold a kept heading with _held, not _held_with_bars.
        for line in ("## Example Grocers | 2019 - 2021",
                     "### Example Grocers | 2019 - 2021 | Stock Lead"):
            with self.subTest(line=line):
                self.assertIn(line, self.saved(line))

    def test_a_bold_job_line_is_not_a_bullet(self):
        # The bold marks come off, as on every line, since a page line cannot hold them.
        # Mutants: drop "and not bold_job" (the first, third and fifth rows turn into bullets);
        # drop the year test in _is_bold_job_line (the fifth row, "**Stock Lead** 2019 - 2021");
        # drop its whole-line test (the second row); hold a bold job line with _held (the third
        # row); drop the punctuation-or-year test after the pair (the "**Led** ... 2021" rows
        # turn into job lines); accept any digit after the pair, as before the year test (the
        # "**Led** 3 engineers in 2021" row turns into a job line); call every "**" line a job
        # line (the last row).
        for line, held in (
                ("**Stock Lead**, Example Grocers, 2019 - 2021",
                 "Stock Lead, Example Grocers, 2019 - 2021"),
                ("**Stock Lead, Example Grocers**", "Stock Lead, Example Grocers"),
                ("**Example Grocers** | 2019 - 2021", "Example Grocers | 2019 - 2021"),
                ("**Stock Lead** 2019 - 2021", "Stock Lead 2019 - 2021"),
                ("**Led** 3 engineers in 2021", "- Led 3 engineers in 2021"),
                ("**Led** the migration in 2021", "- Led the migration in 2021"),
                ("**Led** the migration in 2021\nand trained the team",
                 "- Led the migration in 2021 and trained the team"),
                ("**Led** the team", "- Led the team")):
            with self.subTest(line=line):
                self.assertIn(held, self.saved(line))

    # Mutant: keep the old rule (insert "## Experience" only when the page has no "## " line); the
    # role line then has no section above it, and build.parse_source refuses the page.
    def test_a_role_line_before_any_section_gets_an_experience_section(self):
        page = ("Avery Quintal\nContact: avery.quintal@example.com\n\n"
                "### Analyst | 2020 - 2023\n\n- Counted 900 shelves each week.\n\n"
                "## Education\n\nCertificate in stock control.\n")
        app = self.started(page)
        saved = application.latest(app, "resume")[1]
        self.assertLess(saved.index("## Experience\n"), saved.index("### Analyst"))
        build.parse_source(saved)

    # Mutant: drop the notes.extend in _check_final; finish then prints no dates line.
    def test_finish_prints_the_dates_warning_for_two_date_forms_only(self):
        page = ("Avery Quintal\nContact: avery.quintal@example.com\n\n## Experience\n\n"
                "### Stock Lead, Example Grocers | %s\n\n- Counted 900 shelves each week.\n\n"
                "### Stock Clerk, Example Depot | %s\n\n- Counted 900 shelves each week.\n")
        for first, second, warned in (("Jan 2020 - Present", "2017 - 2019", True),
                                      ("2019 - 2020", "2017 - 2019", False)):
            with self.subTest(first=first, second=second):
                shutil.rmtree(os.path.join(self.dir, "record"), True)
                app = self.started(page % (first, second))
                self.approve("Stock Lead, Example Grocers | %s" % first,
                             "Stock Clerk, Example Depot | %s" % second,
                             "Counted 900 shelves each week.")
                code, out, err = self.run_cli("finish", app, "--no-letter")
                self.assertEqual(code, 0, out + err)
                dates = [line for line in out.split("\n") if "dates:" in line]
                if warned:
                    self.assertEqual(len(dates), 1, out)
                    self.assertIn("(warning: more than one date form; not a finding)", dates[0])
                else:
                    self.assertEqual(dates, [], out)

    def test_claims_no_longer_lists_an_approved_job_line_with_bars(self):
        # Mutant: hold a kept heading with _held; v1 loses the bars and claims lists the line.
        sentence = "Example Grocers | 2019 - 2021 | Stock Lead"
        self.saved("### " + sentence)
        app = str(next(Path(self.dir, "record", "applications").iterdir()))
        # The yes is given on the line as the person's own file holds it, not on what v1 holds.
        proposals = Path(app, "own-proposals.txt")
        proposals.write_text("proposed\t%s\tsources/cv.txt\nquote\t%s\n" % (sentence, sentence),
                             encoding="utf-8")
        self.approve_offered(str(proposals))
        draft = self.write("draft.md", application.latest(app, "resume")[1] + "\n")
        _code, out, err = self.run_cli(
            "claims", "--list", os.path.join(self.dir, "record", "record", "claims.csv"),
            "--control", "900 shelves", "--require-approval-record", draft)
        # The bullet has no yes, so its finding shows the file was read.
        self.assertIn("unlisted: Counted 900 shelves each week.", out, err)
        self.assertNotIn("Grocers", out)

    # Mutant: without heading_refusal_text, the colon hides the refused heading: without the fix,
    # finish exits 0, and build of the saved page reports no refusal.
    def test_a_refused_heading_typed_with_a_colon_is_still_refused(self):
        sentence = "Licensed Civil Engineer"
        app = self.started(self.HEAD + "## %s\n" % sentence + self.TAIL)
        proposals = Path(app, "own-proposals.txt")
        proposals.write_text("proposed\t%s\tsources/cv.txt\nquote\t%s\n" % (sentence, sentence),
                             encoding="utf-8")
        code, listing, err = self.run_cli("approve", "--proposals", str(proposals))
        self.assertEqual(code, 0, listing + err)
        shown = listing.split("shown: ")[1].strip()
        code, out, err = self.run_cli("approve", "--proposals", str(proposals), "--shown", shown,
                                      "--no", "1")
        self.assertEqual(code, 0, out + err)
        apps = Path(self.dir, "record", "applications")
        for heading in ("## Licensed Civil Engineer:", "## Licensed Civil Engineer ::",
                        "## licensed civil engineer:"):
            with self.subTest(heading=heading):
                before = set(apps.iterdir())
                code, out, err = self.run_cli(
                    "start", "--resume", self.write("cv2.txt", self.HEAD + heading + "\n"
                                                    + self.TAIL),
                    "--posting", self.write("posting2.txt", "Inventory Clerk at Example Foods\n"),
                    "--folder", os.path.join(self.dir, "record"))
                self.assertEqual(code, 0, out + err)
                second = (set(apps.iterdir()) - before).pop()
                offered = "".join(path.read_text(encoding="utf-8")
                                  for path in Path(second).glob("resume-v*-proposals*.txt"))
                self.assertNotIn(sentence, offered)
                code, out, err = self.run_cli("finish", str(second), "--no-letter")
                self.assertEqual(code, 1, out + err)
                self.assertRegex(out + err, r"refused, entry #\d+")
                page = self.write("page.md", application.latest(str(second), "resume")[1] + "\n")
                config_dir = Path(self.dir, "build-config")
                config_dir.mkdir(exist_ok=True)
                config_dir.joinpath("config.json").write_text(
                    '{"config-version": 1, "record-folder": "%s"}' % config_dir, encoding="utf-8")
                config_dir.joinpath("claims-list.txt").write_text(
                    "refused\t%s\n" % sentence, encoding="utf-8")
                # Each subtest builds its own PDF: build writes it before the claims check, so a
                # path shared by the subtests stops the next one at "already exists" (exit 2).
                result = build.run(source=Path(page),
                                   out=Path(self.dir, "%s.pdf" % Path(second).name),
                                   max_pages=None, force=False,
                                   environ={"CTR_CONFIG_DIR": str(config_dir)})
                self.assertEqual(result.exit_code, 1, result.text + result.error)
                self.assertIn("refused, entry #", result.text)

    # Mutant: check only the colon-less text of a heading (heading_refusal_text alone, not
    # heading_refusal_texts): the list refuses "Licensed Civil Engineer:" with its colon, so
    # finish exits 0 for "## Licensed Civil Engineer:" and this test goes red.
    def test_a_refused_heading_typed_with_its_colon_is_refused_as_written(self):
        sentence = "Licensed Civil Engineer:"
        app = self.started(self.HEAD + "## %s\n" % sentence + self.TAIL)
        proposals = Path(app, "own-proposals.txt")
        proposals.write_text("proposed\t%s\tsources/cv.txt\nquote\t%s\n" % (sentence, sentence),
                             encoding="utf-8")
        code, listing, err = self.run_cli("approve", "--proposals", str(proposals))
        self.assertEqual(code, 0, listing + err)
        shown = listing.split("shown: ")[1].strip()
        code, out, err = self.run_cli("approve", "--proposals", str(proposals), "--shown", shown,
                                      "--no", "1")
        self.assertEqual(code, 0, out + err)
        apps = Path(self.dir, "record", "applications")
        before = set(apps.iterdir())
        code, out, err = self.run_cli(
            "start", "--resume",
            self.write("cv2.txt", self.HEAD + "## %s\n" % sentence + self.TAIL),
            "--posting", self.write("posting2.txt", "Inventory Clerk at Example Foods\n"),
            "--folder", os.path.join(self.dir, "record"))
        self.assertEqual(code, 0, out + err)
        second = (set(apps.iterdir()) - before).pop()
        offered = "".join(path.read_text(encoding="utf-8")
                          for path in Path(second).glob("resume-v*-proposals*.txt"))
        self.assertNotIn(sentence, offered)
        code, out, err = self.run_cli("finish", str(second), "--no-letter")
        self.assertEqual(code, 1, out + err)
        self.assertRegex(out + err, r"refused, entry #\d+")

    approve_offered = ShortTitle.approve_offered


class RefusedColonHeading(FirstRun):
    """A "## " heading that ends in ":" and whose words without it you refused: claims and approve
    give the verdict build and finish give."""

    HEAD = OwnHeadingsAndBoldJobLines.HEAD
    TAIL = OwnHeadingsAndBoldJobLines.TAIL
    TITLE = "Licensed Civil Engineer"

    def refused(self, note=""):
        """(the application of a résumé holding "## Licensed Civil Engineer:", its saved page),
        with the words without the colon refused on the claims list, as entry #1."""
        app = self.started(self.HEAD + "## %s:\n" % self.TITLE + self.TAIL)
        self.refuse(note)
        saved = application.latest(app, "resume")[1]
        self.assertIn("## %s:\n" % self.TITLE, saved)
        return app, saved

    def refuse(self, note=""):
        listing = Path(self.claims_list())
        header, rows = tables.read(listing)
        rows.append(["refused", self.TITLE, "", "", note] + [""] * (len(header) - 5))
        listing.write_bytes(tables.data(header, rows))

    def claims_list(self):
        return os.path.join(self.dir, "record", "record", "claims.csv")

    def claims_of(self, page, *options):
        code, out, err = self.run_cli("claims", "--list", self.claims_list(), "--control",
                                      "900 shelves", *options, self.write("page.md", page))
        self.assertEqual(code, 1, out + err)
        return out

    def listing_of(self, app, proposals):
        path = Path(app, "own-proposals.txt")
        path.write_text(proposals, encoding="utf-8")
        code, out, err = self.run_cli("approve", "--proposals", str(path))
        self.assertEqual(code, 0, out + err)
        return str(path), out

    # Mutant: drop the heading_refusal call in claims._check_text; each heading reads "unlisted".
    def test_claims_reports_a_refused_heading_with_its_colon_as_refused(self):
        _app, saved = self.refused()
        for words in ("Licensed Civil Engineer", "licensed civil engineer"):
            without = self.claims_of(saved.replace(self.TITLE + ":", words))
            self.assertIn(": refused, entry #1: %s\n" % words, without)
            for end in (":", " ::"):
                with self.subTest(words=words, end=end):
                    # The whole output is what the heading without a colon gets.
                    self.assertEqual(
                        self.claims_of(saved.replace(self.TITLE + ":", words + end)), without)

    # Mutant: continue to the next block after a refused heading; the line under it goes unread.
    def test_claims_still_reads_the_line_directly_under_a_refused_heading(self):
        _app, saved = self.refused()
        out = self.claims_of(saved.replace(self.TITLE + ":\n",
                                           self.TITLE + ":\nCounted 40 aisles.\n"))
        self.assertIn(": refused, entry #1: %s\n" % self.TITLE, out)
        self.assertIn(": unlisted: Counted 40 aisles.\n", out)

    # Mutant: skip a heading that an entry covers as written; the earlier yes hides the refusal.
    def test_an_earlier_yes_for_the_colon_heading_does_not_lift_the_refusal(self):
        app, saved = self.refused()
        self.approve(self.TITLE + ":")  # entry #2: a yes approve could record before this rule
        out = self.claims_of(saved, "--stale-check")
        self.assertIn(": refused, entry #1: %s\n" % self.TITLE, out)
        # The yes still counts as used, so it is not reported as stale.
        self.assertNotIn("stale entry", out)
        code, out, err = self.run_cli("finish", app, "--no-letter")
        self.assertEqual(code, 1, out + err)
        self.assertIn("refused, entry #1", out + err)

    # Mutant: match the text of every "#" line, or of every line, without its colon.
    def test_claims_leaves_a_colon_line_that_is_no_section_heading(self):
        _app, saved = self.refused()
        for line in ("%s:", "### %s:", "- %s:", "# %s:"):
            with self.subTest(line=line):
                out = self.claims_of(saved.replace("## %s:" % self.TITLE, line % self.TITLE))
                self.assertIn(": unlisted: %s:\n" % self.TITLE, out)
                self.assertNotIn("refused", out)

    # Mutant: drop the refused-heading check in approve._offer; both entries are offered.
    def test_approve_records_no_yes_for_a_refused_heading_with_its_colon(self):
        app, _saved = self.refused(note="not licensed yet")
        self.write("record/sources/answers/title.txt", self.TITLE + ":\n")
        before = Path(self.claims_list()).read_bytes()
        for kind, proposal in (
                ("quoted", "proposed\t%s:\tsources/cv.txt\nquote\t%s:\n" % ((self.TITLE,) * 2)),
                ("stated", "proposed\t%s:\nstatement\tyour own words: %s:\t"
                           "sources/answers/title.txt\n" % ((self.TITLE,) * 2))):
            with self.subTest(kind=kind):
                path, listing = self.listing_of(app, proposal)
                self.assertIn("not offered, proposal entry #1: already in the claims list\n"
                              "    your reason: not licensed yet\n", listing)
                self.assertNotIn("offered #1\n", listing)
                code, out, err = self.run_cli(
                    "approve", "--proposals", path, "--shown",
                    listing.split("shown: ")[1].strip(), "--yes", "1")
                self.assertEqual((code, out), (2, ""), err)
                self.assertIn("1 is not an offered entry", err)
        self.assertEqual(Path(self.claims_list()).read_bytes(), before)

    # Mutant: refuse every proposal ending in ":" whose words without it were refused.
    def test_approve_still_offers_a_colon_line_that_no_source_holds_as_a_heading(self):
        app = self.started()  # a résumé with no such heading
        self.refuse()
        self.write("record/sources/notes.txt", "- %s:\n### %s:\n%s:\n" % ((self.TITLE,) * 3))
        _path, listing = self.listing_of(
            app, "proposed\t%s:\tsources/notes.txt\nquote\t%s:\n" % ((self.TITLE,) * 2))
        self.assertIn("offered #1\n", listing)
        self.assertNotIn("not offered", listing)


class FinishRecordFolder(FirstRun):
    """finish takes no --folder, and says how the record folder is chosen."""

    def test_help_and_usage_say_how_the_folder_is_chosen(self):
        code, out, err = self.run_cli("finish", "--help")
        self.assertEqual(code, 0, err)
        words = " ".join(out.split())
        self.assertIn("APP_FOLDER_OR_NAME", words)
        self.assertIn("its name in your usual record folder (track-record setup --show "
                      "prints it)", words)
        self.assertNotIn("--folder FOLDER", words)
        code, out, err = self.run_cli("finish")
        self.assertEqual(code, 2, out)
        self.assertIn("APP_FOLDER_OR_NAME", err)

    def test_folder_option_names_the_path_to_give_instead(self):
        app = self.started()
        record = os.path.join(self.dir, "record")
        for given in (os.path.basename(app), app):
            with self.subTest(given=given):
                code, out, err = self.run_cli("finish", given, "--folder", record)
                self.assertEqual((code, out), (2, ""))
                self.assertIn("error: finish takes no --folder: the application folder names "
                              "its record folder. Leave --folder out and give the application "
                              "as %s\n" % shlex.quote(app), err)
        self.assertFalse(os.path.exists(os.path.join(app, "final")))

    def test_folder_option_without_a_known_application(self):
        code, out, err = self.run_cli("finish", "nothing-here", "--folder", self.dir)
        self.assertEqual((code, out), (2, ""))
        self.assertIn("error: finish takes no --folder: the application folder names its record "
                      "folder. Leave --folder out and give the application folder's path, "
                      "FOLDER/applications/NAME\n", err)


class CompanyOnTheFirstLine(FirstRun):
    """A first line that is only the company is guessed as the role; with --company alone,
    start must not save the company as the role."""

    def start_with(self, *extra):
        record = os.path.join(self.dir, "record")
        got = self.run_cli("start", "--resume", self.write("cv.txt", RESUME), "--posting",
                           self.write("posting.txt", "Quillmark Foods\n- Count stock each week\n"),
                           "--folder", record, *extra)
        return got, record

    def test_company_equal_to_the_guessed_role_asks_for_the_role(self):
        for company in ("Quillmark Foods", "quillmark foods "):
            with self.subTest(company=company):
                (code, out, err), record = self.start_with("--company", company)
                self.assertEqual((code, out), (2, ""), err)
                self.assertIn('cannot tell the role from the posting; run start again with '
                              '--role "Job Title"', err)
                self.assertFalse(os.path.exists(record))

    def test_with_the_role_given_it_starts(self):
        (code, out, err), _record = self.start_with("--company", "Quillmark Foods",
                                                    "--role", "Inventory Clerk")
        self.assertEqual(code, 0, out + err)


class HiringSentence(FirstRun):
    """A posting that opens in prose names its company and role in that first sentence."""

    OPENING = "Quillmark Foods is hiring an Inventory Analyst"

    def start_on(self, first_line):
        record = os.path.join(self.dir, "record")
        got = self.run_cli("start", "--resume", self.write("cv.txt", RESUME), "--posting",
                           self.write("posting.txt", first_line + "\n- Count stock each week\n"),
                           "--folder", record)
        return got, record

    def test_the_sentence_gives_company_and_role(self):
        (code, out, err), record = self.start_on(self.OPENING)
        self.assertEqual(code, 0, out + err)
        apps = os.path.join(record, "applications")
        meta = application.meta(os.path.join(apps, os.listdir(apps)[0]))
        self.assertEqual((meta["company"], meta["role"]),
                         ("Quillmark Foods", "Inventory Analyst"))

    def test_a_sentence_with_neither_still_stops(self):
        (code, out, err), record = self.start_on(
            "We are looking for a careful person who likes to count things and keep the "
            "stockroom in good order.")
        self.assertEqual((code, out), (2, ""), err)
        self.assertIn("cannot tell the company and role from the posting", err)
        self.assertFalse(os.path.exists(record))

    def test_what_is_read_and_what_is_left(self):
        for line, expected in (
                (self.OPENING + " to join its Portland team, where the work is counting stock "
                 "and matching every count to the ledger.",
                 ("Inventory Analyst", "Quillmark Foods")),
                ("Quillmark Foods Inc. is hiring a Sr. Buyer.",
                 ("Sr. Buyer", "Quillmark Foods Inc.")),
                ("Quillmark Foods is hiring a Buyer in our Portland office",
                 ("Buyer", "Quillmark Foods"))):
            with self.subTest(line=line):
                self.assertEqual(application.guess_role_and_company(line), expected)
        # Each of these is left to the older guess, which finds no company in them. The title
        # "Software Engineer in Test" runs on past "in", so the sentence is not read at all.
        for line in ("Quillmark Foods is hiring a Senior analyst",
                     "Quillmark Foods is hiring a Sr. analyst",
                     "Quillmark Foods is hiring a Node.js Developer",
                     "Quillmark Foods is hiring a Software Engineer in Test",
                     "Our Company is hiring a Buyer"):
            with self.subTest(line=line):
                self.assertEqual(application.guess_role_and_company(line)[1], "")

    def test_a_labelled_line_wins(self):
        self.assertEqual(
            application.guess_role_and_company(
                self.OPENING + "\nCompany: Example Foods\nRole: Stock Lead\n"),
            ("Stock Lead", "Example Foods"))


class NameOnThePage(FirstRun):
    """start --name is the name on the page's "# " line. The résumé's first line is then dropped
    only when it is that name (capitals aside), written "Contact: <line>" when it holds a contact
    detail, and kept as an ordinary line otherwise. Before this, --name never reached the page,
    and a first line with a city and an email became the name (order W94, item 1a)."""

    def first_version(self, resume, *extra):
        """The lines of the first version of the résumé that start makes, as Markdown."""
        record = os.path.join(self.dir, "record")
        code, out, err = self.run_cli("start", "--resume", self.write("cv.txt", resume),
                                      "--posting", self.write("posting.txt", POSTING),
                                      "--folder", record, *extra)
        self.assertEqual(code, 0, out + err)
        apps = os.path.join(record, "applications")
        app = os.path.join(apps, os.listdir(apps)[0])
        return application.latest(app, "resume")[1].split("\n")

    def test_the_name_is_the_name_line_and_a_first_line_that_is_it_is_not_repeated(self):
        page = self.first_version("Pat Invented\nContact: pat.invented@example.com\n\n"
                                  "Experience\n- Counted stock each week.\n",
                                  "--name", "Pat Invented")
        self.assertEqual(page[0], "# Pat Invented")
        self.assertEqual(page.count("# Pat Invented"), 1)
        self.assertIn("Contact: pat.invented@example.com", page)

    def test_a_first_line_that_is_the_name_in_capitals_is_dropped(self):
        page = self.first_version("PAT INVENTED\nContact: pat.invented@example.com\n\n"
                                  "Experience\n- Counted stock each week.\n",
                                  "--name", "Pat Invented")
        self.assertEqual(page[0], "# Pat Invented")
        self.assertNotIn("PAT INVENTED", "\n".join(page))

    def test_a_first_line_with_a_contact_detail_is_written_as_a_contact_line(self):
        page = self.first_version("Lyon, France pat.invented@example.com\nSenior Engineer\n\n"
                                  "Experience\n- Counted stock each week.\n",
                                  "--name", "Pat Invented")
        self.assertEqual(page[0], "# Pat Invented")
        self.assertIn("Contact: Lyon, France pat.invented@example.com", page)
        self.assertNotIn("# Lyon, France pat.invented@example.com", page)

    def test_a_first_line_that_is_neither_is_kept_as_an_ordinary_line_under_the_name(self):
        page = self.first_version("Senior Engineer\nExperience\n- Counted stock each week.\n",
                                  "--name", "Pat Invented")
        self.assertEqual(page[0], "# Pat Invented")
        self.assertIn("Senior Engineer", page)

    def test_a_contact_line_loses_its_heading_marks_and_keeps_the_rest(self):
        # The order's input (DEV-20261224-41): line 1 written with a heading mark and the name
        # and an email. Its marks are dropped; the page line is "Contact: " and the text.
        page = self.first_version("# Pat Invented pat.invented@example.invalid\n\n"
                                  "Experience\n- Counted stock each week.\n",
                                  "--name", "Pat Invented")
        self.assertEqual(page[0], "# Pat Invented")
        self.assertIn("Contact: Pat Invented pat.invented@example.invalid", page)
        self.assertNotIn("Contact: # Pat Invented pat.invented@example.invalid", page)


class LongNamesInStatus(FirstRun):
    """status prints a folder name and the files to send whole, so they can be copied."""

    COMPANY = "Brindlecombe Seed Cooperative"
    ROLE = "Inventory Coordinator"

    def long_application(self):
        code, out, err = self.run_cli("start", "--resume", self.write("cv.txt", RESUME),
                                      "--posting", self.write("posting.txt", POSTING),
                                      "--company", self.COMPANY, "--role", self.ROLE,
                                      "--folder", os.path.join(self.dir, "record"))
        self.assertEqual(code, 0, out + err)
        apps = os.path.join(self.dir, "record", "applications")
        return os.path.join(apps, os.listdir(apps)[0])

    def test_a_long_application_folder_name_is_whole_in_the_list(self):
        name = os.path.basename(self.long_application())
        self.assertGreater(len(name), 60)
        code, out, err = self.run_cli("status")
        self.assertEqual(code, 0, out + err)
        self.assertIn("| %s | " % name, out)

    def test_long_file_names_to_send_are_whole_for_one_application(self):
        app = self.long_application()
        names = ["Avery-Quintal-%s-Brindlecombe-Seed-Cooperative-v1.pdf" % kind
                 for kind in ("Letter", "Resume")]
        made = dict(zip(("letter", "resume"), names))
        cell = ", ".join(names)
        self.assertGreater(len(cell), 60)
        # The names alone are under test: status is told these are the current versions' PDFs.
        with mock.patch.object(application, "_current_pdf",
                               side_effect=lambda _app, document: made[document]):
            code, out, err = self.run_cli("status", app)
        self.assertEqual(code, 0, out + err)
        self.assertIn("| %s |" % cell, out)


class LeadingMinus(FirstRun):
    """A minus before a number is part of the figure, not a bullet mark."""

    def test_start_keeps_the_minus(self):
        for line in ("-12% operating margin", "-$2M net result", "–12% churn"):
            with self.subTest(line=line):
                shutil.rmtree(os.path.join(self.dir, "record"), True)
                app = self.started(RESUME + "\n" + line + "\n")
                page = storage.versions(os.path.join(app, "resume.md"))[-1][1]
                self.assertTrue(line in page.split("\n"), "v1 changed the figure")


class DashThatMayBeAMinus(unittest.TestCase):
    """A glued dash is taken off only where no figure can change."""

    HEAD = "Avery Quintal\nquintal@example.org\n## Experience\n"

    def test_marks_between_a_minus_and_its_number_come_out(self):
        for raw, expected in (("-**$**500", "-$500"), ("-**€**750", "-€750"),
                              ("-\\$500", "-$500"), ("-`$`500", "-$500"),
                              ("-**USD**12M", "-USD12M"), ("- -**$**500", "- -$500"),
                              ("cost -**$**500", "cost -$500")):
            with self.subTest(raw=raw):
                page = application.to_build_markdown(self.HEAD + raw + " net change\n")
                self.assertTrue(expected + " net change" in page.splitlines(),
                                "the negative amount lost its minus")

    def test_taking_marks_out_never_joins_two_groups_of_digits(self):
        for raw, expected in (("-\\$40*12 monthly cost", "-$40 12 monthly cost"),
                              ("-**$**40*12 monthly cost", "-$40 12 monthly cost"),
                              ("-\\$5**1** fee", "-$5 1 fee"),
                              ("-\\$2*3 units", "-$2 3 units"),
                              ("-**$**5*10 bonus", "-$5 10 bonus")):
            with self.subTest(raw=raw):
                page = application.to_build_markdown(self.HEAD + raw + "\n")
                self.assertTrue(expected in page.split("\n"), "v1 states another figure")

    def test_bold_digit_groups_around_a_comma_still_read_as_one_figure(self):
        page = application.to_build_markdown(self.HEAD + "-\\$**1**,**000** fee\n")
        self.assertTrue("-$1,000 fee" in page.split("\n"), "v1 split a figure")

    def test_only_a_mark_touching_a_digit_on_both_sides_splits_a_figure(self):
        for raw, expected in (
                # The figure's own punctuation is beside the mark, so the figure stays whole.
                ("-\\$1**,**000", "-$1,000"), ("-**$**1**,**000", "-$1,000"),
                ("-\\$40**.00**", "-$40.00"), ("-\\$12**.5**M", "-$12.5M"),
                ("-**$**1,**000**", "-$1,000"), ("-\\$1**.**5", "-$1.5"),
                ("-\\$1*,*000", "-$1,000"), ("-\\$1`,`000", "-$1,000"),
                ("-\\$1**,000**", "-$1,000"), ("-\\$**1,**000", "-$1,000"),
                ("-**$**1**'**000", "-$1'000"), ("-**$**40.**00**", "-$40.00"),
                ("-\\$1.**5**M", "-$1.5M"), ("-**$**1**,**250**,**000", "-$1,250,000"),
                ("-**€**1**.**000**,**50", "-€1.000,50"),
                # The mark is directly between two digits, so they stay apart.
                ("-\\$1,2**50**", "-$1,2 50"), ("-\\$3**0%**", "-$3 0%")):
            with self.subTest(raw=raw):
                page = application.to_build_markdown(self.HEAD + raw + " fee\n")
                self.assertTrue(expected + " fee" in page.split("\n"), "v1 states another figure")

    def test_a_name_with_marks_after_a_dash_is_left_as_typed(self):
        self.assertEqual(application._whole_figures("-v_2 and -__init2__.py"),
                         "-v_2 and -__init2__.py")

    # Known limit: a currency name the program does not know, or one with a word between it and
    # the number, can still lose the minus.
    def test_a_currency_named_in_several_words_keeps_the_minus(self):
        for line in ("-Swiss francs 500 loss", "-US dollars 500 loss",
                     "-Pounds sterling 500 loss", "-Hong Kong dollars 500 loss",
                     "-Danish kroner 500 loss"):
            with self.subTest(line=line):
                page = application.to_build_markdown(self.HEAD + line + "\n")
                self.assertTrue(line in page.split("\n"), "v1 changed the figure")

    def test_formatted_amounts_and_currency_words_keep_the_minus(self):
        for raw, expected in (("-**12%**", "-12%"), ("-**$12M**", "-$12M"),
                              ("-Yen 500", "-Yen 500"), ("-Euro 300", "-Euro 300")):
            with self.subTest(raw=raw):
                page = application.to_build_markdown(self.HEAD + raw + " net change\n")
                self.assertTrue(expected + " net change" in page.splitlines(),
                                "the negative amount became a bullet")

    def test_a_currency_or_a_short_number_form_keeps_its_dash(self):
        for line in ("-₹2M net result", "-US$12M loss", "-€ 12M balance", "-,5% margin",
                     "-½ point decline", "-USD 12M loss", "-Rs 500 loss"):
            with self.subTest(line=line):
                page = application.to_build_markdown(self.HEAD + line + "\n")
                self.assertTrue(line in page.split("\n"), "v1 changed the figure")

    def test_a_compact_bullet_is_still_a_bullet(self):
        for line in ("-Led the team", "-Cut 12% of cost", "-AWS migration lead", "-Won 15 awards"):
            with self.subTest(line=line):
                page = application.to_build_markdown(self.HEAD + line + "\n")
                self.assertTrue("- " + line[1:] in page.split("\n"), "not held as a bullet")

    def test_a_contact_line_keeps_the_minus(self):
        for text, name in (
                ("Avery Quintal\n-1234567\n", None),
                ("-1234567 net loss\n", "Avery Quintal"),
                ("-12% margin quintal@example.org\n", "Avery Quintal")):
            with self.subTest(text=text):
                contact = application.to_build_markdown(text, name).split("\n")[1]
                self.assertTrue(contact.startswith("Contact: -1"), "v1 changed the figure")

    def test_a_wrapped_line_still_joins(self):
        text = self.HEAD + "-5% ~~bad\nmargin~~\n"
        self.assertTrue("-5% bad margin" in application.to_build_markdown(text).split("\n"),
                        "the two lines were not joined")
        self.assertEqual(len(application.struck_notes(text)), 1, "no struck-through note")

    def test_a_posting_keeps_the_requirement(self):
        for posting, wanted in (
                ("-5 years Python\n- Write code", ["-5 years Python", "Write code"]),
                ("Benefits\nDental\n-5 years Python\n- Code", ["-5 years Python", "Code"]),
                ("Benefits\n- Dental\n-20 days off\n- Life cover", [])):
            with self.subTest(posting=posting):
                self.assertEqual(application.requirement_lines(posting), wanted)


class ContactInAHeadingStyle(unittest.TestCase):
    """A contact line under the name is one in any heading style."""

    def page(self, under):
        text = "Avery Quintal\n" + under + "\n## Experience\nRan the stock room.\n"
        return application.to_build_markdown(text).split("\n")

    def test_an_email_or_phone_heading_is_the_contact_line(self):
        for line in ("# Avery.Quintal@Example.Invalid", "## Avery.Quintal@Example.Invalid",
                     "### Avery.Quintal@Example.Invalid", "## +1 201 555 0190"):
            with self.subTest(line=line):
                self.assertEqual(self.page(line)[1], "Contact: " + line.lstrip("# "))

    def test_another_heading_stays_a_heading(self):
        for line in ("## Profile", "## Austin, TX", "## 2019 - 2021", "## 2019-06 - 2021-03",
                     "## Write to avery@example.org"):
            with self.subTest(line=line):
                self.assertEqual(self.page(line)[1], application.CONTACT_PLACEHOLDER)


class LineOneWithName(unittest.TestCase):
    """With --name, a job line on line 1 is not taken for a contact line."""

    def page(self, first):
        text = first + "\nRan the stock room.\n"
        return application.to_build_markdown(text, "Avery Quintal").split("\n")

    def test_a_job_line_is_kept_and_is_not_a_contact_line(self):
        for line in ("### Stock Lead | 2019 - 2021", "Stock Lead | 2019 - 2021",
                     "Stock Lead, Example Grocers, 2019 to Present",
                     "## Stock Lead, Austin, TX | Jan 2019 - Mar 2021",
                     "Stock Lead 06/2019 - 12/2021", "### Stock Lead, Austin, TX"):
            with self.subTest(line=line):
                page = self.page(line)
                self.assertEqual(page[1], application.CONTACT_PLACEHOLDER)
                self.assertTrue(any("Stock Lead" in row for row in page[2:]),
                                "the job line was lost")

    # Known limit: a job line with no span of years and no "##", such as "Stock Lead, Austin,
    # TX", is still read as a contact line, and so is "2019-06 - 2021-03" under the name.
    def test_a_line_with_a_contact_detail_is_still_a_contact_line(self):
        for line in ("Avery quintal@example.org 2019 - 2021", "# Avery Q quintal@example.org",
                     "## Reach me +1 201 555 0190", "## Austin, TX",
                     "Reach me at 201 555 0119"):
            with self.subTest(line=line):
                contact = self.page(line)[1]
                # The placeholder starts "Contact: " too, so the label alone proves nothing.
                self.assertTrue(contact.startswith("Contact: ")
                                and contact != application.CONTACT_PLACEHOLDER,
                                "the contact detail lost its label")


if __name__ == "__main__":
    unittest.main()
