"""Tests for ``track-record change-page`` (guide: docs/guides/change-page.md).

The invented record in examples/first-release/ is copied to a scratch folder for each case,
and the command is run in this process through ``cli.main`` with an environment built from
nothing. All data here is invented."""

import csv
import io
import os
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from career_track_record import change_page, claims, cli  # noqa: E402

EXAMPLE = os.path.join(ROOT, "examples", "first-release")
GUIDE = os.path.join(ROOT, "docs", "guides", "change-page.md")
DOCS_INDEX = os.path.join(ROOT, "docs", "README.md")

ARGS = ["change-page", "--list", "claims-list.txt", "--control", "Dana Example",
        "--postings", "postings", "--terms", "terms.tsv", "--placeholders",
        "placeholders.txt", "--out", "change-page.md", "draft.txt"]

APPROVED_DRAFT = ("Dana Example, Oakland, California\n\n"
                  "Support Coordinator, Example Health Clinic, 2019 to 2023\n"
                  "- Answered patient calls and booked about 40 appointments a day.\n"
                  "- Trained two new front desk staff on the booking system.\n")


def read(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


class Case(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = os.path.realpath(temp.name)
        self.record = os.path.join(self.dir, "record")
        shutil.copytree(EXAMPLE, self.record)
        os.remove(os.path.join(self.record, "expected-change-page.md"))
        self.env = {"CTR_CONFIG_DIR": os.path.join(self.dir, "cfg")}
        here = os.getcwd()
        os.chdir(self.record)
        self.addCleanup(os.chdir, here)

    def write(self, name, text):
        with open(os.path.join(self.record, name), "w", encoding="utf-8") as handle:
            handle.write(text)

    def run_cli(self, args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = cli.main(args, environ=self.env)
        return code, out.getvalue(), err.getvalue()

    def page(self):
        return read(os.path.join(self.record, "change-page.md"))

    def assertNoPage(self):
        self.assertFalse(os.path.exists(os.path.join(self.record, "change-page.md")))


class ExampleCase(Case):
    def test_the_example_page_is_the_committed_page(self):
        code, out, err = self.run_cli(ARGS)
        self.assertEqual((code, err), (1, ""))
        self.assertEqual(out, "claims: FAIL  draft.txt: 2 of 6 sentences not approved\n"
                              "keywords: Keywords: reporting (100% of postings, 0 in copy)\n"
                              "left out: 1 approved sentences, 0 old lines, 1 refused\n"
                              "page: change-page.md\n")
        self.assertEqual(self.page(), read(os.path.join(EXAMPLE, "expected-change-page.md")))

    def test_a_withdrawn_entry_is_not_offered_or_called_approved(self):
        sentence = "Wrote reply templates for common billing questions."
        key = claims.record_key(claims.prepare(sentence), "sources/resume-2023.txt",
                                sentence.rstrip("."))
        with open(os.path.join(self.record, "approvals.tsv"), "a", encoding="utf-8") as handle:
            handle.write("2026-12-23\twithdrawn\t%s\tnone\n" % key)
        self.run_cli(ARGS)
        page = self.page()
        self.assertTrue("approval withdrawn, entry #6" in page, "the withdrawal did not match")
        self.assertTrue("Closest approved sentence, entry #6" not in page,
                        "offered as the closest sentence")
        self.assertTrue("entry #6, approved: " not in page, "still called approved")
        self.assertTrue("entry #6, withdrawn: " in page, "not called withdrawn")
        self.write("draft.txt", APPROVED_DRAFT)
        os.remove(os.path.join(self.record, "change-page.md"))
        self.run_cli(ARGS)
        self.assertTrue("every sentence is on your claims list.\n" in self.page(),
                        "still says as approved")

    def test_statements_have_their_own_heading(self):
        os.makedirs(os.path.join(self.record, "sources", "answers"), exist_ok=True)
        self.write("sources/answers/a.md", "Python, SQL\n")
        with open(os.path.join(self.record, "claims-list.txt"), "a", encoding="utf-8") as handle:
            handle.write("approved\tPython, SQL\nstatement\tyour own words: Python, SQL\t"
                         "sources/answers/a.md\n")
        self.run_cli(ARGS)
        page = self.page()
        self.assertTrue("Statements, not quotes from a document" in page, "no heading")
        after = page.split("Statements, not quotes from a document")[1]
        self.assertTrue("your own words" in after.split("### ")[0], "no label")
        unquoted = page.split("Entries with no quote, so no old line to show:")
        self.assertTrue(len(unquoted) == 1 or "Python, SQL" not in unquoted[1].split(
            "Statements, not quotes")[0].split("### ")[0], "listed as having no quote")

    def test_the_changed_and_added_lines_come_from_the_claims_findings(self):
        self.run_cli(ARGS)
        page = self.page()
        changed = page.index("Changed: an approved sentence is close")
        added = page.index("Added: no approved sentence is close.")
        self.assertLess(changed, page.index("on the help desk.`"))
        self.assertLess(page.index("on the help desk.`"), added)
        self.assertIn("Closest approved sentence, entry #6, 4 of 11 words differ", page)
        self.assertLess(added, page.index("Sent a weekly summary of [number]"))

    def test_the_signed_sentence_about_lines_needing_nothing_prints_when_lines_are_listed(self):
        # Card item 3 (2026-12-25), the New block character for character. The default ARGS page
        # lists changed and added lines, so the sentence prints there.
        self.run_cli(ARGS)
        self.assertIn(
            'A line listed above that is only your name, a section heading with no figure and no '
            '"I" or "we" in it, or a line the tool reads as contact details needs nothing from '
            'you: `build` and `finish` do not ask a yes for it. The claims check on this page asks '
            'a yes for every line, these included.', self.page())

    def test_the_gap_and_the_patterns_come_from_the_keyword_scan(self):
        self.run_cli(ARGS)
        page = self.page()
        self.assertIn("- `reporting`: in 100% of the postings, 0 times in the draft", page)
        self.assertIn("help-desk: `help desk`\n", page)
        self.assertIn("reporting: `report(ing)?`\n", page)

    def test_a_term_only_in_a_sentence_not_approved_is_a_gap(self):
        # "help desk" is in the draft only on line 6, which is not approved. The booking
        # system is on line 5, which is approved, so it is not a gap.
        # Known limit: a match that runs from one sentence into the next is in neither sentence.
        self.run_cli(ARGS)
        page = self.page()
        self.assertIn("- `help-desk`: in 100% of the postings, and in the draft only in line 6, "
                      "a sentence you have not approved\n", page)
        self.assertNotIn("- `booking-system`:", page)

    def test_one_old_line_shows_the_sentences_made_from_it(self):
        self.run_cli(ARGS)
        page = self.page()
        quote = ("`Answered patient calls and booked about 40 appointments a day, and kept the "
                 "front desk schedule`, in `sources/resume-2023.txt`\n"
                 "   - entry #3, approved: `Answered patient calls and booked about 40 "
                 "appointments a day.`\n")
        self.assertEqual(page.count(quote), 1)
        self.assertIn("- entry #4, refused: `Kept the front desk schedule.`", page)

    def test_the_approval_rows_are_matched_to_entries_and_a_refused_row_is_counted(self):
        self.run_cli(ARGS)
        page = self.page()
        self.assertEqual(page.count("`2026-12-13`, approved, entry #"), 5)
        self.assertIn("- 1 refused row: a refused entry is written to your claims list "
                      "without its source and quote", page)
        self.assertNotIn("not on your claims list now", page)

    def test_the_page_names_what_it_does_not_show(self):
        self.run_cli(ARGS)
        page = self.page()
        tail = page[page.index("## What this page does not show"):]
        for line in change_page.DOES_NOT_SHOW:
            self.assertIn("- " + line, tail)
        self.assertIn("Which approved entry covers each line that passes", tail)


class ChoiceCase(Case):
    def test_an_empty_placeholder_list_is_said_to_be_empty(self):
        self.write("placeholders.txt", "# none used\n\n")
        self.run_cli(ARGS)
        self.assertIn("Your app's placeholder list is empty: it listed no placeholder.",
                      self.page())

    def test_a_listed_placeholder_not_in_the_draft_is_marked(self):
        self.write("placeholders.txt", "[number]\n[date]\n")
        self.run_cli(ARGS)
        page = self.page()
        self.assertIn("- `[number]`: in the draft", page)
        self.assertIn("- `[date]`: not in the draft", page)

    def test_an_approved_draft_exits_0_and_lists_no_change(self):
        self.write("draft.txt", APPROVED_DRAFT)
        self.write("placeholders.txt", "")
        code, out, err = self.run_cli(ARGS)
        self.assertEqual((code, err), (0, ""))
        self.assertTrue(out.startswith("claims: OK"))
        page = self.page()
        self.assertNotIn("Changed: an approved sentence", page)
        self.assertNotIn("Added: no approved sentence", page)


class RefusalCase(Case):
    def test_an_existing_page_is_never_written_over(self):
        self.write("change-page.md", "mine\n")
        code, out, err = self.run_cli(ARGS)
        self.assertEqual((code, out), (2, ""))
        self.assertTrue(err.startswith("cannot run: "))
        self.assertEqual(self.page(), "mine\n")

    def test_a_draft_without_the_control_is_dead_and_writes_no_page(self):
        args = list(ARGS)
        args[args.index("Dana Example")] = "Nobody Here"
        code, out, err = self.run_cli(args)
        self.assertEqual((code, out), (2, ""))
        self.assertIn("the claims check exited 2", err)
        self.assertNoPage()

    def test_a_pdf_draft_is_refused(self):
        self.write("draft.pdf", "not a pdf\n")
        code, out, err = self.run_cli(ARGS[:-1] + ["draft.pdf"])
        self.assertEqual((code, out), (2, ""))
        self.assertTrue(err.startswith("cannot run: "))
        self.assertNoPage()

    def test_a_missing_option_stops_before_reading(self):
        args = ARGS[:ARGS.index("--out")] + ["draft.txt"]
        code, out, err = self.run_cli(args)
        self.assertEqual((code, out), (2, ""))
        self.assertTrue(err.startswith("cannot run: "))
        self.assertNoPage()

    def test_two_drafts_are_refused(self):
        code, out, err = self.run_cli(ARGS + ["draft.txt"])
        self.assertEqual((code, out), (2, ""))
        self.assertNoPage()


WROTE = "Wrote reply templates for common billing questions."
DANA = "Dana Example, Oakland, California"
RESUME = "sources/resume-2023.txt"
NONE_USED = "none: the draft uses every approved sentence\n"
NONE_OLD = "none: every line in the quoted files has an approved sentence\n"
NONE_REFUSED = "none: you have said no to no sentence\n"


class LeftOutCase(Case):
    """The section ``What this draft leaves out``. Each case changes the invented record in
    its own scratch copy."""

    def section(self):
        return self.page().split("## What this draft leaves out\n", 1)[1]

    def write_source(self, name, text):
        os.makedirs(os.path.dirname(os.path.join(self.record, name)), exist_ok=True)
        self.write(name, text)

    def append(self, name, text):
        with open(os.path.join(self.record, name), "a", encoding="utf-8") as handle:
            handle.write(text)

    def add_approved(self, sentence, source, quote):
        """An approved entry with its quote, and its row in approvals.tsv."""
        self.append("claims-list.txt", "approved\t%s\t%s\nquote\t%s\n" % (sentence, source, quote))
        key = claims.record_key(claims.prepare(sentence), source, quote)
        self.append("approvals.tsv", "2026-12-24\tapproved\t%s\tnone\n" % key)

    def test_an_approved_sentence_not_in_the_draft_is_listed_and_one_in_it_is_not(self):
        self.run_cli(ARGS)
        section = self.section()
        self.assertIn("#6  %s\n    holds: reply-templates\n" % WROTE, section)
        self.assertNotIn("#1  " + DANA, section)

    def test_a_withdrawn_approved_sentence_is_not_listed_as_approved(self):
        key = claims.record_key(claims.prepare(WROTE), RESUME,
                                "Wrote reply templates for common billing questions")
        self.append("approvals.tsv", "2026-12-24\twithdrawn\t%s\tnone\n" % key)
        code, out, err = self.run_cli(ARGS)
        self.assertEqual(out.split("\n")[2], "left out: 0 approved sentences, 1 old lines, "
                                             "1 refused")
        self.assertIn(NONE_USED, self.section())
        # Not in the approved list, and its line now has no approved quote, so it is an old line.
        self.assertNotIn("#6  " + WROTE, self.section())
        self.assertIn("%s line 6: %s\n" % (RESUME, WROTE), self.section())

    def test_an_approved_sentence_wrapped_over_two_lines_counts_as_used(self):
        self.write("draft.txt", APPROVED_DRAFT + "- Wrote reply templates for common billing\n"
                                                 "  questions.\n")
        self.run_cli(ARGS)
        self.assertIn(NONE_USED, self.section())

    def test_an_approved_sentence_on_a_line_with_an_unapproved_one_counts(self):
        self.write("draft.txt", APPROVED_DRAFT + "- Wrote reply templates for common billing "
                                                 "questions. Sent a weekly summary to the "
                                                 "manager.\n")
        self.run_cli(ARGS)
        self.assertNotIn("#6  " + WROTE, self.section())
        # The unapproved sentence on that line is still listed, as changed or added, not approved.
        changed = self.page().split("## Sentences changed or added", 1)[1]
        changed = changed.split("## Searched terms", 1)[0]
        self.assertIn("Sent a weekly summary to the manager.", changed)

    def test_a_page_format_draft_uses_the_sentences_find_lines_uses(self):
        self.write("draft.txt", "# Dana Example\nContact: dana@example.com\n\n## Experience\n\n"
                                "Support Coordinator, Example Health Clinic, 2019 to 2023\n"
                                "- Answered patient calls and booked about 40 appointments a "
                                "day.\n"
                                "- Trained two new front desk staff on the booking system.\n"
                                "- %s\n" % WROTE)
        self.run_cli(ARGS)
        section = self.section()
        self.assertNotIn("#3  ", section)
        self.assertNotIn("#5  ", section)
        self.assertNotIn("#6  ", section)
        self.assertIn("#1  %s" % DANA, section)

    def test_a_page_format_bullet_with_an_unapproved_sentence_still_counts_its_approved_one(self):
        self.write("draft.txt", "# Dana Example\nContact: dana@example.com\n\n## Experience\n\n"
                                "Support Coordinator, Example Health Clinic, 2019 to 2023\n"
                                "- Answered patient calls and booked about 40 appointments a "
                                "day.\n"
                                "- Trained two new front desk staff on the booking system.\n"
                                "- %s Sent a weekly summary to the manager.\n" % WROTE)
        self.run_cli(ARGS)
        self.assertNotIn("#6  ", self.section())

    def test_a_page_draft_with_other_line_ends_or_a_byte_order_mark_uses_its_title_line(self):
        self.write_source("sources/title.txt", "Title: Operations Manager\n")
        self.add_approved("Operations Manager", "sources/title.txt", "Operations Manager")
        page = ("# Dana Example\nTitle: Operations Manager\nContact: dana@example.com\n\n"
                "## Experience\n\n- %s\n" % WROTE).encode("utf-8")
        cases = (("crlf", page.replace(b"\n", b"\r\n")), ("cr", page.replace(b"\n", b"\r")),
                 ("byte order mark", b"\xef\xbb\xbf" + page))
        for label, data in cases:
            with self.subTest(draft=label):
                with open(os.path.join(self.record, "draft.txt"), "wb") as handle:
                    handle.write(data)
                self.run_cli(ARGS)
                section = self.section()
                os.remove(os.path.join(self.record, "change-page.md"))
                self.assertIn("#1  %s" % DANA, section)
                self.assertNotIn("#7  ", section)

    def test_a_sentence_holding_a_gap_term_comes_first_with_holds(self):
        self.write("draft.txt", APPROVED_DRAFT + "- %s\n" % WROTE)
        self.write_source("sources/extra.txt", "Filed insurance paperwork each week.\n"
                                               "Ran a monthly report of booking volume.\n")
        self.add_approved("Filed insurance paperwork each week.", "sources/extra.txt",
                          "Filed insurance paperwork each week")
        self.add_approved("Ran a monthly report of booking volume.", "sources/extra.txt",
                          "Ran a monthly report of booking volume")
        self.run_cli(ARGS)
        section = self.section()
        holding = "#8  Ran a monthly report of booking volume.\n    holds: reporting\n"
        self.assertIn(holding, section)
        self.assertLess(section.index(holding), section.index("#7  Filed insurance"))

    def test_old_lines_are_listed_unless_an_approved_quote_covers_them(self):
        self.write_source("sources/extra.txt", "Ran the front desk for three clinics.\n"
                                               "Led the scheduling project.\n"
                                               "Front desk.\n"
                                               "Kept the schedule tidy.\n")
        self.write_source("sources/unread.txt", "Nothing approved is quoted from this file.\n")
        self.add_approved("Ran the front desk for three clinics.", "sources/extra.txt",
                          "Ran the front desk for three clinics")
        self.append("claims-list.txt", "refused\tKept the schedule tidy.\n")
        code, out, err = self.run_cli(ARGS)
        self.assertEqual((code, err), (1, ""))
        section = self.section()
        self.assertIn("sources/extra.txt line 2: Led the scheduling project.\n", section)
        self.assertIn("sources/extra.txt line 4: Kept the schedule tidy.\n", section)
        self.assertNotIn("line 1: Ran the front desk", section)
        self.assertNotIn("line 3: Front desk.", section)
        self.assertNotIn("unread", section)

    def test_a_file_spelled_two_ways_is_covered_by_the_quotes_of_both(self):
        self.write_source("sources/extra.txt", "Ran the front desk for three clinics.\n"
                                               "Led the scheduling project.\n"
                                               "Ordered the printer paper monthly.\n"
                                               "Kept the supply closet stocked.\n")
        # On a disk that ignores case, a third spelling that differs as a path even when
        # resolved. Elsewhere it would name no file, so the second spelling is used again.
        ignores_case = os.path.exists(os.path.join(self.record, "sources", "Extra.txt"))
        third = "sources/Extra.txt" if ignores_case else "./sources/extra.txt"
        for sentence, source in (("Ran the front desk for three clinics", "sources/extra.txt"),
                                 ("Led the scheduling project", "./sources/extra.txt"),
                                 ("Ordered the printer paper monthly", third)):
            self.add_approved(sentence + ".", source, sentence)
        self.run_cli(ARGS)
        section = self.section()
        # The one line no quote covers is listed once, under the first spelling on the list.
        self.assertIn("\nsources/extra.txt line 4: Kept the supply closet stocked.\n", section)
        self.assertEqual(section.count(" line "), 1)

    def test_a_list_with_nothing_refused_says_none(self):
        text = read(os.path.join(self.record, "claims-list.txt"))
        self.write("claims-list.txt", text.replace("refused\tKept the front desk schedule.\n", ""))
        self.write("draft.txt", APPROVED_DRAFT + "- %s\n" % WROTE)
        self.run_cli(ARGS)
        section = self.section()
        self.assertIn(NONE_USED, section)
        self.assertIn(NONE_OLD, section)
        self.assertIn(NONE_REFUSED, section)

    def test_a_refused_sentence_shows_the_note_from_a_csv_list(self):
        rows = [["status", "sentence", "source", "quote", "note", "id", "facts"],
                ["approved", DANA, RESUME, DANA, "", "c1", ""],
                ["refused", "Kept the front desk schedule.", "", "", "I did not keep it",
                 "c2", ""],
                ["refused", "Led forty engineers.", "", "", "I helped; I did not lead", "c3", ""],
                ["refused", "Ran the books.", "", "", "", "c4", ""]]
        # The layout's place for a CSV list is record/claims.csv, with approvals.csv beside it.
        os.makedirs(os.path.join(self.record, "record"))
        with open(os.path.join(self.record, "record", "claims.csv"), "w", encoding="utf-8",
                  newline="") as handle:
            csv.writer(handle).writerows(rows)
        with open(os.path.join(self.record, "record", "approvals.csv"), "w", encoding="utf-8",
                  newline="") as handle:
            csv.writer(handle).writerows(
                [["date", "decision", "key", "shown"],
                 ["2026-12-24", "approved", claims.record_key(claims.prepare(DANA), RESUME, DANA),
                  "none"]])
        args = [os.path.join("record", "claims.csv") if item == "claims-list.txt" else item
                for item in ARGS]
        self.run_cli(args)
        section = self.section()
        self.assertIn("#2  Kept the front desk schedule.\n    your reason: I did not keep it\n",
                      section)
        self.assertIn("#3  Led forty engineers.\n    your reason: I helped; I did not lead\n",
                      section)
        self.assertIn("#4  Ran the books.\n    no reason recorded\n", section)
        # A CSV list has approvals.csv beside it: the page names that file and never the .tsv.
        page = self.page()
        self.assertIn("approvals.csv", page)
        self.assertNotIn("approvals.tsv", page)

    def test_a_csv_list_from_another_place_shows_the_reason_for_a_refused_row(self):
        rows = [["status", "sentence", "source", "quote", "note", "id", "facts"],
                ["refused", "Kept the front desk schedule.", "", "", "I did not keep it",
                 "c1", ""]]
        # A CSV list given with --list from outside the record folder: its notes still show.
        folder = os.path.join(self.dir, "elsewhere")
        os.makedirs(folder)
        list_path = os.path.join(folder, "claims.csv")
        with open(list_path, "w", encoding="utf-8", newline="") as handle:
            csv.writer(handle).writerows(rows)
        args = [list_path if item == "claims-list.txt" else item for item in ARGS]
        code, out, err = self.run_cli(args)
        self.assertEqual((code, err), (1, ""))
        self.assertIn("#1  Kept the front desk schedule.\n    your reason: I did not keep it\n",
                      self.section())

    def test_an_approved_source_that_is_not_a_file_does_not_stop_the_page(self):
        # An address and a record id are quoted, and neither is a file under sources/.
        self.add_approved("Ran the Example archive project.", "https://example.invalid/profile",
                          "Ran the Example archive project")
        self.add_approved("Led the quarterly audit.", "2026-12-24-0042",
                          "Led the quarterly audit")
        code, out, err = self.run_cli(ARGS)
        self.assertEqual((code, err), (1, ""))
        self.assertIn("left out: 3 approved sentences, 0 old lines, 1 refused\n", out)
        self.assertTrue(os.path.isfile(os.path.join(self.record, "change-page.md")))
        section = self.section()
        self.assertIn("#7  Ran the Example archive project.\n", section)
        self.assertIn("#8  Led the quarterly audit.\n", section)
        self.assertIn(NONE_OLD, section)
        self.assertNotIn("example.invalid", section)
        self.assertNotIn("could not read", section)

    def test_each_heading_of_the_section_is_followed_by_its_list_or_none_line(self):
        self.run_cli(ARGS)
        section = self.section()
        for title in change_page._LEFT_TITLES:
            after = section.split("### " + title + "\n\n", 1)[1]
            self.assertTrue(after.startswith(("```", "none: ")), title)

    def test_the_section_is_the_last_one_on_the_page(self):
        self.run_cli(ARGS)
        page = self.page()
        self.assertLess(page.index("## What this page does not show"),
                        page.index("## What this draft leaves out"))
        self.assertNotIn("\n## ", page.split("## What this draft leaves out\n", 1)[1])

    def test_a_good_reasons_file_prints_each_reason(self):
        self.write("reasons.txt", "# why\n%s\tOlder than the roles this posting asks about\n"
                   % WROTE)
        args = ARGS[:-1] + ["--left-out-reasons", "reasons.txt", "draft.txt"]
        code, out, err = self.run_cli(args)
        self.assertEqual((code, err), (1, ""))
        self.assertIn("    your app's reason: Older than the roles this posting asks about\n",
                      self.section())

    def test_each_refused_reasons_file_stops_the_run_and_writes_no_page(self):
        cases = [
            (DANA + "\tfine\n",
             "reasons.txt line 1: this is not an approved sentence the draft leaves out; "
             "take the line out and run again"),
            ("%s\tfirst\n%s\tsecond\n" % (WROTE, WROTE),
             "reasons.txt line 2: this sentence already has a reason; keep one and run again"),
            (WROTE + "\n",
             "reasons.txt line 1: give the sentence, a tab, and the reason"),
        ]
        args = ARGS[:-1] + ["--left-out-reasons", "reasons.txt", "draft.txt"]
        for text, message in cases:
            with self.subTest(message=message):
                self.write("reasons.txt", text)
                code, out, err = self.run_cli(args)
                self.assertEqual((code, out, err), (2, "", "cannot run: " + message + "\n"))
                self.assertNoPage()

    def test_the_reasons_option_given_twice_stops_the_run_and_writes_no_page(self):
        self.write("reasons.txt", "")
        args = ARGS[:-1] + ["--left-out-reasons", "reasons.txt",
                            "--left-out-reasons", "reasons.txt", "draft.txt"]
        code, out, err = self.run_cli(args)
        self.assertEqual((code, out, err),
                         (2, "", "cannot run: --left-out-reasons given twice\n"))
        self.assertNoPage()


class HelpAndDocsCase(Case):
    def test_help_is_the_fixed_text(self):
        code, out, err = self.run_cli(["change-page", "--help"])
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(out, cli._CHANGE_PAGE_HELP)
        self.assertTrue(out.startswith("usage: track-record change-page --list FILE"))

    def test_the_guide_and_the_docs_index_carry_the_same_starting_sentence(self):
        guide = read(GUIDE)
        start = guide.index("    Follow docs/guides/change-page.md")
        sentence = guide[start:guide.index("\n", start)]
        self.assertIn("\n" + sentence + "\n", read(DOCS_INDEX))

    def test_the_guide_command_is_the_tested_command(self):
        self.assertIn(" ".join(["track-record"] + ARGS).replace(
            "Dana Example", '"Your Name"'), read(GUIDE))


if __name__ == "__main__":
    unittest.main()
