"""Tests for ``track-record roles`` (docs/specs/roles.md; the check is a draft).

All data here is invented. The known answers of sections 4 and 7 come first."""

import csv
import io
import os
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from tests.support.cli import empty_home, run_cli  # noqa: E402

C1 = "Wrote the reorder list the buyers used"
C2 = "Counted the stock at two sites every week"
C3 = "Trained three new clerks"
C4 = "Kept one count sheet across both jobs"
C5 = "Placed the weekly order for sheet steel"

HEADER = ["id", "employer", "title", "start", "end", "note"]
J1 = ["J1", "Pellmoor Kettle Company", "Stock Clerk", "2021-03", "2025-05", ""]
J2 = ["J2", "Quillmark Foods", "Inventory Analyst", "2025-06", "present", ""]
FACTS = [["id", "job"], ["F1", "J1"], ["F2", "J2"], ["F3", ""]]
CLAIMS = [("c1", C1, "F1"), ("c2", C2, "F2"), ("c3", C3, "F3"), ("c4", C4, "F1 F2")]
DECLARATION = """label: demo
claims: record/claims.csv
facts: record/facts.csv
jobs: record/jobs.csv
neutral-headings:
  Summary
"""

HELP = """\
usage: track-record roles DECLARATION --out FILE [--form [--dates STYLE]]
       track-record roles DECLARATION --check PASTE.txt [--title-first]

Role facts for application forms, from the declaration claims --placement takes.
Jobs are listed newest start first.

  --out FILE         a new file: each job's approved sentences under a heading
  --form             with --out: write one line for each form box instead
  --dates STYLE      with --form: MM/YYYY (default), MMYYYY or "Mon YYYY"
  --check PASTE.txt  paste in only the work-history part of the review page;
                     checks each job is there once, with its months and years
  --title-first      with --check: for a page that puts each job title first;
                     each entry starts at its title line
  -h, --help         show this summary and exit

exit, --out: 0 written, 1 written with a MISSING MONTH or NOT STATED, 2 cannot
    run, or (without --form) no approved sentence is linked to a job
exit, --check: 0 no finding, 1 findings, 2 cannot run or no entry found
"""

E1 = "Stock Clerk\nPellmoor Kettle Company\n03/2021 to 05/2025\n"
E2 = "Inventory Analyst\nQuillmark Foods\n06/2025 to present\n"


def _pages(*lines):
    return "".join(line + "\n" for line in lines)


HEADED = _pages("Work history: Quillmark Foods", "Stock Clerk", "Pellmoor Kettle Company",
                "03/2021 to 06/2025", "Inventory Analyst", "Quillmark Foods", "06/2025 to present")
HEADED_WRONG = HEADED.replace("06/2025 to present", "07/2025 to present")
PLAIN_WRONG = HEADED_WRONG.split("\n", 1)[1]
CITY = _pages("Work history: Quillmark Foods", "Stock Clerk", "Harbury",
              "Pellmoor Kettle Company", "03/2021 to 06/2025", "Inventory Analyst", "Harbury",
              "Quillmark Foods", "06/2025 to present")
EMPLOYER_FIRST = _pages("Pellmoor Kettle Company", "Stock Clerk", "03/2021 to 06/2025",
                        "Quillmark Foods", "Inventory Analyst", "06/2025 to present")
LOST = _pages("Work history: Quillmark Foods", "Stock Clerk", "Acme Orchard",
              "03/2021 to 05/2025", "Pellmoor Kettle Company counter", "Inventory Analyst",
              "Quillmark Foods", "06/2025 to present", "Quillmark Foods counter")
CHECK3_JOBS = (["J1", "Quillmark Foods", "Planner", "2015-10", "present", ""],
               ["J2", "Pellmoor Kettle Company", "Buyer", "2015-01", "2015-10", ""])
CHECK3 = _pages("Work history: Pellmoor Kettle Company", "Planner", "Quillmark Foods",
                "10/2015 to present", "Quillmark Foods shop floor", "Buyer",
                "Pellmoor Kettle Company", "01/2015 to 10/2015",
                "Pellmoor Kettle Company counter")


class RolesCase(unittest.TestCase):
    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.folder = holder.name
        os.mkdir(os.path.join(self.folder, "record"))
        self.write("roles.txt", DECLARATION)
        self.jobs(J1, J2)
        self.table("record/facts.csv", FACTS)
        self.claims(CLAIMS)

    def write(self, name, text):
        with open(os.path.join(self.folder, name), "w", encoding="utf-8", newline="") as handle:
            handle.write(text)

    def read(self, name):
        with open(os.path.join(self.folder, name), encoding="utf-8", newline="") as handle:
            return handle.read()

    def table(self, name, rows):
        out = io.StringIO(newline="")
        csv.writer(out).writerows(rows)
        self.write(name, out.getvalue())

    def jobs(self, *rows, header=HEADER):
        self.table("record/jobs.csv", [header] + list(rows))

    def claims(self, entries, statuses=None):
        rows = [["status", "sentence", "source", "quote", "note", "id", "facts"]]
        for ident, sentence, facts in entries:
            status = (statuses or {}).get(ident, "approved")
            rows.append([status, sentence, "", "", "", ident, facts])
        self.table("record/claims.csv", rows)

    def roles(self, *args):
        with empty_home():
            return run_cli(["roles"] + list(args), cwd=self.folder)

    def expect(self, got, status, out, err=""):
        with self.subTest(got=got):
            self.assertTrue(got == (status, out, err), "the exit status or the output differs")

    def cannot(self, got, needle):
        code, out, err = got
        with self.subTest(got=got):
            self.assertTrue(code == 2 and out == "" and err.startswith("cannot run: ")
                            and needle in err, "not the expected refusal")

    def paste(self, text):
        self.write("paste.txt", text)
        return self.roles("roles.txt", "--check", "paste.txt")

    def absent(self, name="out.md"):
        self.assertFalse(os.path.lexists(os.path.join(self.folder, name)), "a file was written")

    def holds(self, name, part):
        text = self.read(name)
        with self.subTest(text=text):
            self.assertTrue(part in text, "the file lacks the expected text")

    def lacks(self, text, *parts):
        with self.subTest(text=text):
            self.assertTrue(not any(part in text for part in parts),
                            "text that must be left out is there")

    def same(self, name, expected):
        text = self.read(name)
        with self.subTest(text=text):
            self.assertTrue(text == expected, "the file differs")


class KnownAnswers(RolesCase):
    """Sections 4 and 7."""

    def test_clean(self):
        self.expect(self.paste(E1 + "\n" + E2), 0, "jobs 2, entries 2, findings 0\n")

    def test_dropped(self):
        self.expect(self.paste(E2), 1, "MISSING J1\njobs 2, entries 1, findings 1\n")

    def test_doubled(self):
        self.expect(self.paste(E1 + E2 + E2), 1,
                    "TWICE J2: 2 entries\njobs 2, entries 3, findings 1\n")

    def test_bad_year(self):
        self.expect(self.paste(E1.replace("03/2021", "01/1900") + E2), 1,
                    "DATE J1 line 1: start\nYEAR line 3: 1900\njobs 2, entries 2, findings 2\n")

    def test_wrong_employer(self):
        wrong = E1.replace("Pellmoor Kettle Company", "Quillmark Foods")
        self.expect(self.paste(wrong + E2), 1,
                    "MISSING J1\nUNMATCHED line 1\njobs 2, entries 2, findings 2\n")

    def test_wrong_file(self):
        self.expect(self.paste("eggs\nflour\nsoap 2 bars\n"), 2,
                    "DEAD  no entry found: no line is a job's title\n")

    def form_page(self):
        self.expect(self.roles("roles.txt", "--form", "--out", "form.txt"), 0, "")
        return self.read("form.txt")

    def test_the_form_output_given_back(self):
        self.form_page()
        self.expect(self.roles("roles.txt", "--check", "form.txt"), 0,
                    "jobs 2, entries 2, findings 0\n")

    def test_the_form_output_with_a_wrong_start_year(self):
        self.expect(self.paste(self.form_page().replace("03/2021", "01/1900")), 1,
                    "DATE J1 line 7: start\nYEAR line 8: 1900\njobs 2, entries 2, findings 2\n")

    def test_one_employer_two_titles_employer_first(self):
        second = ["J2", "Pellmoor Kettle Company", "Buyer", "2025-06", "2025-12", ""]
        self.jobs(J1, second)
        page = ("Pellmoor Kettle Company\nStock Clerk\n03/2021 to 05/2025\n\n"
                "Pellmoor Kettle Company\nBuyer\n06/2025 to 12/2025\n")
        self.expect(self.paste(page), 0, "jobs 2, entries 2, findings 0\n")
        self.expect(self.paste(page.replace("12/2025", "11/2025")), 1,
                    "DATE J2 line 6: end\njobs 2, entries 2, findings 1\n")
        # The form output lists the newer job first; change the end of its second entry.
        form = self.form_page()
        self.expect(self.paste(form.replace("05/2025", "04/2025")), 1,
                    "DATE J1 line 7: end\njobs 2, entries 2, findings 1\n")

    def test_a_school_year_before_the_first_job(self):
        self.expect(self.paste(E1 + "\n" + E2 + "\nHarbury College, 2015\n"), 1,
                    "YEAR line 9: 2015\njobs 2, entries 2, findings 1\n")

    def test_form_year_only(self):
        self.jobs(J1[:3] + ["2021"] + J1[4:], J2)
        self.expect(self.roles("roles.txt", "--form", "--out", "out.md"), 1, "")
        self.holds("out.md", "title: Stock Clerk\nstart: MISSING MONTH (2021)\nend: 05/2025\n")


class EntryStarts(RolesCase):
    """Section 5, the first bullet."""

    def test_an_employer_three_lines_above_makes_the_page_employer_first(self):
        page = ("Pellmoor Kettle Company\nHarbury\n\nStock Clerk\n03/2021 to 05/2025\n"
                "Quillmark Foods\nHarbury\n\nInventory Analyst\n06/2025 to present\n")
        self.expect(self.paste(page), 0, "jobs 2, entries 2, findings 0\n")

    def test_the_nearest_employer_line_starts_the_entry(self):
        page = ("Pellmoor Kettle Company\nStock Clerk\n03/2021 to 05/2025\n"
                "left for Pellmoor Kettle Company\nQuillmark Foods\nInventory Analyst\n"
                "06/2025 to present\n")
        self.expect(self.paste(page), 0, "jobs 2, entries 2, findings 0\n")

    def test_a_title_with_no_employer_above_it_starts_its_own_entry(self):
        page = ("Pellmoor Kettle Company\nStock Clerk\n03/2021 to 05/2025\n\n\n\n"
                "Inventory Analyst\nQuillmark Foods\n06/2025 to present\n")
        self.expect(self.paste(page), 0, "jobs 2, entries 2, findings 0\n")

    def test_an_entry_never_starts_at_or_above_the_title_before_it(self):
        page = ("Pellmoor Kettle Company\nStock Clerk\nInventory Analyst\n"
                "06/2025 to present\n")
        self.expect(self.paste(page), 1,
                    "MISSING J2\nDATE J1 line 2: start\nDATE J1 line 2: end\n"
                    "UNMATCHED line 3\njobs 2, entries 2, findings 4\n")


class ByRole(RolesCase):
    def test_newest_first_with_shared_and_unlinked_sentences(self):
        self.expect(self.roles("roles.txt", "--out", "out.md"), 0,
                    "jobs 2, sentences 3, unlinked 1\n")
        self.same("out.md", (
            "## Inventory Analyst, Quillmark Foods, 2025-06 - present\n\n- %s\n- %s\n\n"
            "## Stock Clerk, Pellmoor Kettle Company, 2021-03 - 2025-05\n\n- %s\n- %s\n")
            % (C2, C4, C1, C4))

    def test_a_withdrawn_approval_and_a_refused_claim_are_left_out(self):
        self.claims(CLAIMS + [("c5", C5, "F1")], statuses={"c5": "refused"})
        self.table("record/approvals.csv", [["date", "decision", "key", "shown"]])
        from career_track_record import claims as claim_module
        real = claim_module.current_entries_and_sentences

        def withdrawn(path):
            entries, written = real(path)
            return [(n, "withdrawn" if n == 1 else s, p) for n, s, p in entries], written

        with mock.patch.object(claim_module, "current_entries_and_sentences", withdrawn):
            self.expect(self.roles("roles.txt", "--out", "out.md"), 0,
                        "jobs 2, sentences 2, unlinked 1\n")
        self.lacks(self.read("out.md"), C1, C5)

    def test_a_date_that_is_no_date_is_not_stated(self):
        self.jobs(J1[:3] + ["spring 2021", ""] + [""], J2)
        self.expect(self.roles("roles.txt", "--out", "out.md"), 1,
                    "jobs 2, sentences 3, unlinked 1\n")
        self.holds("out.md", "## Stock Clerk, Pellmoor Kettle Company, NOT STATED - NOT STATED\n")

    def test_no_sentence_linked_to_a_job_writes_nothing(self):
        self.claims([("c3", C3, "F3")])
        self.expect(self.roles("roles.txt", "--out", "out.md"), 2,
                    "DEAD  no approved sentence is linked to a job; nothing written\n"
                    "jobs 2, sentences 0, unlinked 1\n")
        self.absent()

    def test_an_existing_file_is_never_overwritten(self):
        self.write("out.md", "mine\n")
        for extra in ((), ("--form",)):
            self.cannot(self.roles("roles.txt", "--out", "out.md", *extra), "never overwritten")
        self.same("out.md", "mine\n")

    def test_an_unknown_fact_id_writes_nothing(self):
        self.claims([("c1", C1, "F9")])
        self.cannot(self.roles("roles.txt", "--out", "out.md"), "facts table lacks")
        self.absent()


class Form(RolesCase):
    def test_boxes_styles_and_city(self):
        self.jobs(J1 + ["Harbury"], J2 + [""], header=HEADER + ["city"])
        for style, start, end, newest in (
                ("MM/YYYY", "03/2021", "05/2025", "06/2025"),
                ("MMYYYY", "032021", "052025", "062025"),
                ("Mon YYYY", "Mar 2021", "May 2025", "Jun 2025")):
            name = "out-%s.txt" % start.replace("/", "-")
            self.expect(self.roles("roles.txt", "--form", "--dates", style, "--out", name), 0, "")
            self.same(name, (
                "employer: Quillmark Foods\ntitle: Inventory Analyst\nstart: %s\nend: present\n\n"
                "employer: Pellmoor Kettle Company\ntitle: Stock Clerk\nstart: %s\nend: %s\n"
                "city: Harbury\n\n") % (newest, start, end))

    def test_blank_dates_are_not_stated(self):
        self.jobs(J1[:3] + ["", "2025-13", ""])
        self.expect(self.roles("roles.txt", "--form", "--out", "out.txt"), 1, "")
        self.holds("out.txt", "start: NOT STATED\nend: NOT STATED\n")

    def test_the_form_needs_no_claims_table(self):
        os.remove(os.path.join(self.folder, "record", "claims.csv"))
        self.expect(self.roles("roles.txt", "--form", "--out", "out.txt"), 0, "")


class Check(RolesCase):
    def test_labels_case_names_and_every_date_style(self):
        self.jobs(J1 + ["Pellmoor; PKC"], J2 + [""], header=HEADER + ["names"])
        self.expect(self.paste("My history\nJob title: STOCK CLERK\nEmployer: pkc\n"
                               "From Mar 2021 To 2025-05\nPosition: Inventory Analyst\n"
                               "Company: Quillmark Foods\nFrom 062025 to Present\n"),
                    0, "jobs 2, entries 2, findings 0\n")

    def test_the_end_month_is_missing(self):
        self.expect(self.paste(E1.replace("05/2025", "2025") + E2), 1,
                    "DATE J1 line 1: end\njobs 2, entries 2, findings 1\n")

    def test_a_year_after_this_year(self):
        self.expect(self.paste(E1 + E2 + "renews 2099\n"), 1,
                    "YEAR line 7: 2099\njobs 2, entries 2, findings 1\n")

    def test_jobs_with_one_title_and_employer_are_told_apart_by_dates(self):
        early = ["J0", "Pellmoor Kettle Company", "Stock Clerk", "2018-01", "2019-02", ""]
        self.jobs(early, J1)
        first = E1.replace("03/2021 to 05/2025", "01/2018 to 02/2019")
        self.expect(self.paste(first + E1), 0, "jobs 2, entries 2, findings 0\n")
        self.expect(self.paste(E1 + first), 0, "jobs 2, entries 2, findings 0\n")
        self.expect(self.paste(E1), 1, "MISSING J0\njobs 2, entries 1, findings 1\n")
        self.expect(self.paste(first), 1, "MISSING J1\njobs 2, entries 1, findings 1\n")
        self.expect(self.paste(E1 + E1 + first), 1,
                    "TWICE J1: 2 entries\njobs 2, entries 3, findings 1\n")

    def test_nothing_pasted_is_printed(self):
        secret = E1.replace("Pellmoor Kettle Company", "Zebulon Secret Works") + "quokka\n"
        code, out, err = self.paste(secret)
        self.assertEqual(code, 1, "the page has findings")
        self.lacks(out + err, "Zebulon", "quokka", "Stock Clerk")

    def test_an_unreadable_page_cannot_run(self):
        self.cannot(self.roles("roles.txt", "--check", "nothing.txt"), "pasted page")


class MoreChecks(RolesCase):
    """What the first version of --check let through."""

    def one(self, ident, entry):
        return "DATE %s line 1: %s\njobs 2, entries 2, findings 1\n" % (ident, entry)

    def clean(self, page):
        self.expect(self.paste(page), 0, "jobs 2, entries 2, findings 0\n")

    def test_a_current_job_shown_with_an_end_date(self):
        self.expect(self.paste(E1 + E2.replace("present", "08/2026")), 1,
                    "DATE J2 line 4: end\njobs 2, entries 2, findings 1\n")

    def test_present_in_a_sentence_is_not_the_end_of_a_job(self):
        page = E2.replace("present", "08/2026") + "I present the weekly counts.\n"
        self.expect(self.paste(E1 + page), 1,
                    "DATE J2 line 4: end\njobs 2, entries 2, findings 1\n")

    def test_the_ways_present_is_read(self):
        for written in ("06/2025 - Present", "06/2025 " + chr(0x2013) + " present",
                        "From 06/2025\nTo: Present", "06/2025\nPresent", "06/2025 until present"):
            with self.subTest(written=written):
                self.clean(E1 + E2.replace("06/2025 to present", written))

    def test_start_and_end_swapped(self):
        self.expect(self.paste(E1.replace("03/2021 to 05/2025", "05/2025 to 03/2021") + E2), 1,
                    "SWAPPED J1 line 1\njobs 2, entries 2, findings 1\n")
        self.expect(self.paste(E1 + E2.replace("06/2025 to present", "present to 06/2025")), 1,
                    "DATE J2 line 4: end\njobs 2, entries 2, findings 1\n")

    def test_present_above_the_start_is_swapped(self):
        page = E2.replace("06/2025 to present", "End: present\nStart: 06/2025")
        self.expect(self.paste(E1 + page), 1,
                    "SWAPPED J2 line 4\njobs 2, entries 2, findings 1\n")

    def test_a_full_month_name(self):
        self.clean(E1.replace("03/2021 to 05/2025", "March 2021 to May 2025")
                   + E2.replace("06/2025", "June 2025"))

    def years(self, start, end):
        self.jobs(J1[:3] + [start, end] + J1[5:], J2)

    def test_a_wrong_year_on_a_year_only_job(self):
        self.years("2021", "2023")
        self.clean(E1.replace("03/2021 to 05/2025", "2021 to 2023") + E2)
        self.clean(E1.replace("03/2021 to 05/2025", "03/2021 to 05/2023") + E2)
        self.expect(self.paste(E1.replace("03/2021 to 05/2025", "2022 to 2023") + E2), 1,
                    self.one("J1", "start"))
        self.expect(self.paste(E1.replace("03/2021 to 05/2025", "2021 to 2024") + E2), 1,
                    self.one("J1", "end"))

    def test_year_only_swapped(self):
        self.years("2021", "2023")
        self.expect(self.paste(E1.replace("03/2021 to 05/2025", "2023 to 2021") + E2), 1,
                    "SWAPPED J1 line 1\njobs 2, entries 2, findings 1\n")

    def test_one_year_does_not_answer_for_both_boxes(self):
        self.years("2025", "2025-05")
        self.clean(E1.replace("03/2021 to 05/2025", "2025 to 05/2025") + E2)
        self.expect(self.paste(E1.replace("03/2021 to 05/2025", "2026 to 05/2025") + E2), 1,
                    self.one("J1", "start"))
        self.years("2025", "2025")
        self.clean(E1.replace("03/2021 to 05/2025", "2025 to 2025") + E2)
        self.expect(self.paste(E1.replace("03/2021 to 05/2025", "2025") + E2), 1,
                    self.one("J1", "end"))

    def test_a_placeholder_left_on_the_page(self):
        self.years("2021", "2023")
        page = E1.replace("03/2021 to 05/2025", "MISSING MONTH (2021) to 2023") + E2
        self.expect(self.paste(page), 1,
                    "LEFTOVER line 3: MISSING MONTH\njobs 2, entries 2, findings 1\n")
        self.expect(self.paste(E1.replace("03/2021 to 05/2025", "2021 to 2023") + E2
                               + "City: NOT STATED\n"), 1,
                    "LEFTOVER line 7: NOT STATED\njobs 2, entries 2, findings 1\n")
        self.clean(E1.replace("03/2021 to 05/2025", "2021 to 2023") + E2 + "salary not stated\n")


class TitleFirst(RolesCase):
    """Section 8: the option `--title-first`. The outputs without it are pinned from base."""

    def setUp(self):
        super().setUp()
        self.jobs(J1[:4] + ["2025-06"] + J1[5:], J2)

    def titled(self, text):
        self.write("paste.txt", text)
        return self.roles("roles.txt", "--check", "paste.txt", "--title-first")

    def both(self, page, with_it, without):
        self.expect(self.titled(page), *with_it)
        self.expect(self.paste(page), *without)

    def test_without_the_option_every_page_reads_as_on_base(self):
        unmatched = (1, "MISSING J1\nUNMATCHED line 2\njobs 2, entries 2, findings 2\n")
        for page, status, out in (
                (HEADED, ) + unmatched,
                (HEADED_WRONG, ) + unmatched,
                (PLAIN_WRONG, 1, "DATE J2 line 4: start\njobs 2, entries 2, findings 1\n"),
                (CITY, ) + unmatched,
                (EMPLOYER_FIRST, 0, "jobs 2, entries 2, findings 0\n"),
                (LOST, ) + unmatched,
                (CHECK3, 0, "jobs 2, entries 2, findings 0\n")):
            with self.subTest(page=page):
                if page is CHECK3:
                    self.jobs(*CHECK3_JOBS)
                self.expect(self.paste(page), status, out)

    def test_title_first_under_a_heading_is_clean(self):
        self.expect(self.titled(HEADED), 0, "jobs 2, entries 2, findings 0\n")

    def test_title_first_reports_the_next_wrong_date(self):
        self.expect(self.titled(HEADED_WRONG), 1,
                    "DATE J2 line 5: start\njobs 2, entries 2, findings 1\n")
        self.expect(self.titled(PLAIN_WRONG), 1,
                    "DATE J2 line 4: start\njobs 2, entries 2, findings 1\n")

    def test_title_first_with_city_at_label_or_date_before_the_employer(self):
        for page in (CITY,
                     HEADED.replace("Pellmoor Kettle Company\n", "at: Pellmoor Kettle Company\n"),
                     HEADED.replace("Pellmoor Kettle Company\n03/2021 to 06/2025\n",
                                    "03/2021 to 06/2025\nPellmoor Kettle Company\n")):
            with self.subTest(page=page):
                self.expect(self.titled(page), 0, "jobs 2, entries 2, findings 0\n")

    def test_title_first_without_check_is_a_usage_error(self):
        for args in (("roles.txt", "--out", "out.md", "--title-first"),
                     ("roles.txt", "--out", "out.md", "--form", "--title-first"),
                     ("roles.txt", "--title-first")):
            with self.subTest(args=args):
                self.expect(self.roles(*args), 2, "",
                            "cannot run: --title-first goes with --check\n")
                self.absent()

    def test_check_with_title_first_in_either_order(self):
        self.write("paste.txt", HEADED)
        clean = "jobs 2, entries 2, findings 0\n"
        self.expect(self.roles("roles.txt", "--title-first", "--check", "paste.txt"), 0, clean)
        self.expect(self.roles("--title-first", "roles.txt", "--check=paste.txt"), 0, clean)

    def test_title_first_given_twice_is_refused(self):
        self.write("paste.txt", HEADED)
        self.expect(self.roles("roles.txt", "--check", "paste.txt", "--title-first",
                               "--title-first"),
                    2, "", "cannot run: --title-first given twice\n")

    def test_title_first_on_an_employer_first_page_reports(self):
        self.both(EMPLOYER_FIRST,
                  (1, "MISSING J2\nMISSING J1\nUNMATCHED line 2\nUNMATCHED line 5\n"
                      "jobs 2, entries 2, findings 4\n"),
                  (0, "jobs 2, entries 2, findings 0\n"))

    def test_title_first_loses_what_section_8_says(self):
        clean = (0, "jobs 2, entries 2, findings 0\n")
        unmatched = (1, "MISSING J1\nUNMATCHED line 2\njobs 2, entries 2, findings 2\n")
        # the wrong employer row of section 8, on the jobs of section 7
        self.jobs(J1, J2)
        self.both(LOST, clean, unmatched)
        # check 3's page: J1's own further line answers for the employer
        self.jobs(*CHECK3_JOBS)
        self.both(CHECK3, clean, clean)
        for page in (CHECK3.replace("Planner\nQuillmark Foods\n", "Planner\nAcme Orchard\n"),
                     CHECK3.replace("Planner\nQuillmark Foods\n", "Planner\n")):
            with self.subTest(page=page):
                self.both(page, clean, unmatched)
        # dates swapped between two employer-first jobs of one title
        self.jobs(J1, ["J2", "Quillmark Foods", "Stock Clerk", "2025-06", "present", ""])
        swapped = ("Quillmark Foods\nStock Clerk\n03/2021 to 05/2025\n"
                   "Pellmoor Kettle Company\nStock Clerk\n06/2025 to present\n"
                   "Quillmark Foods shop floor\n")
        self.expect(self.paste(swapped), 1,
                    "TWICE J2: 2 entries\nDATE J2 line 2: start\nDATE J2 line 2: end\n"
                    "DATE J1 line 5: start\nDATE J1 line 5: end\njobs 2, entries 2, findings 5\n")
        self.expect(self.titled(swapped), *clean)


class Usage(RolesCase):
    def test_bad_lines_cannot_run_and_write_nothing(self):
        for args, needle in (
                (("roles.txt",), "needs --out"),
                (("--out", "out.md"), "one DECLARATION"),
                (("roles.txt", "--out", "out.md", "--dates", "MMYYYY"), "goes with --form"),
                (("roles.txt", "--out", "out.md", "--form", "--dates", "ISO"), "--dates is"),
                (("roles.txt", "--check", "p", "--out", "out.md"), "--check takes no"),
                (("roles.txt", "--out"), "needs a value"),
                (("roles.txt", "--force"), "no option")):
            with self.subTest(args=args):
                self.cannot(self.roles(*args), needle)
                self.absent()

    def test_help_reads_nothing(self):
        for flag in ("-h", "--help"):
            self.expect(self.roles("no-such-file", flag), 0, HELP)


if __name__ == "__main__":
    unittest.main()
