"""Tests for ``track-record roles`` (docs/specs/roles.md).

All data here is invented. The known answers of section 6 come first."""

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

Role facts for application forms, from the declaration claims --placement takes.
Jobs are listed newest start first.

  --out FILE         a new file: each job's approved sentences under a heading
  --form             with --out: write one line for each form box instead
  --dates STYLE      with --form: MM/YYYY (default), MMYYYY or "Mon YYYY"
  -h, --help         show this summary and exit

exit, --out: 0 written, 1 written with a MISSING MONTH or NOT STATED, 2 cannot
    run, or (without --form) no approved sentence is linked to a job
"""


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
    """Section 4."""

    def test_form_year_only(self):
        self.jobs(J1[:3] + ["2021"] + J1[4:], J2)
        self.expect(self.roles("roles.txt", "--form", "--out", "out.md"), 1, "")
        self.holds("out.md", "title: Stock Clerk\nstart: MISSING MONTH (2021)\nend: 05/2025\n")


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


class Usage(RolesCase):
    def test_bad_lines_cannot_run_and_write_nothing(self):
        for args, needle in (
                (("roles.txt",), "needs --out"),
                (("--out", "out.md"), "one DECLARATION"),
                (("roles.txt", "--out", "out.md", "--dates", "MMYYYY"), "goes with --form"),
                (("roles.txt", "--out", "out.md", "--form", "--dates", "ISO"), "--dates is"),
                (("roles.txt", "--check", "x"), "no option --check"),
                (("roles.txt", "--out", "out.md", "--check", "x"), "no option --check"),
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
