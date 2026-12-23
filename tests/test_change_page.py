"""Tests for ``track-record change-page`` (guide: docs/guides/change-page.md).

The invented record in examples/first-release/ is copied to a scratch folder for each case,
and the command is run in this process through ``cli.main`` with an environment built from
nothing. All data here is invented."""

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
