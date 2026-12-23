"""Tests for ``track-record claims --placement`` (docs/specs/claims-placement.md).

All data here is invented. Each case of the known answers is the clean résumé with one change."""

import csv
import io
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from career_track_record import claims as claims_module  # noqa: E402
from career_track_record import cli, config, storage  # noqa: E402
from tests.support.cli import run_cli  # noqa: E402

C1 = "Wrote the reorder list the buyers used"
C2 = "Counted the stock at two sites every week"
C3 = "Trained three new clerks"
C4 = "Placed the weekly order for sheet steel"
SENTENCES = (C1, C2, C3, C4)

J1_LINE = "Stock Clerk, Pellmoor Kettle Company, 2021 - 2025"
J2_LINE = "Inventory Analyst, Quillmark Foods, 2025 - 2026"
J3_LINE = "Junior Buyer, Pellmoor Kettle Company, 2019 - 2021"

JOBS = [
    ["id", "employer", "title", "start", "end", "note", "names"],
    ["J1", "Pellmoor Kettle Company", "Stock Clerk", "2021", "2025", "",
     "Pellmoor Kettle Company; Pellmoor"],
    ["J2", "Quillmark Foods", "Inventory Analyst", "2025", "2026", "", ""],
    ["J3", "Pellmoor Kettle Company", "Junior Buyer", "2019", "2021", "",
     "Pellmoor Kettle Company; Pellmoor"],
]
FACTS = [["id", "job"], ["F1", "J1"], ["F2", "J2"], ["F4", "J3"]]
CLAIMS = [("c1", C1, "F1"), ("c2", C2, "F2"), ("c3", C3, ""), ("c4", C4, "F4")]
DECLARATION = """label: demo
claims: record/claims.csv
facts: record/facts.csv
jobs: record/jobs.csv
neutral-headings:
  Summary
  Skills
  Education
  Experience
"""


def resume(*blocks):
    """The blocks as a Markdown file, a blank line between each two."""
    return "\n\n".join(blocks) + "\n"


def tight(text):
    """The same résumé with every blank line taken out."""
    return "".join(line + "\n" for line in text.splitlines() if line)


def bullet(sentence):
    return "- " + sentence


CLEAN = ("## Experience", J1_LINE, bullet(C1), J2_LINE, bullet(C2))

CASES = {
    "clean": resume(*CLEAN),
    "swapped": resume("## Experience", J1_LINE, bullet(C1) + "\n" + bullet(C2), J2_LINE),
    "no fact": resume(*(CLEAN + (bullet(C3),))),
    "no fact, neutral": resume("## Summary", bullet(C3), *CLEAN),
    "unmapped": resume("## Experience", J1_LINE, J2_LINE, bullet(C2), "## Highlights",
                       bullet(C1)),
    "neutral": resume("## Experience", J1_LINE, J2_LINE, bullet(C2), "## Summary", bullet(C1)),
    "extra line": resume(*(CLEAN + (bullet("Kept the loading bay tidy"),))),
    "two roles": resume(*(CLEAN + (J3_LINE, bullet(C4)))),
    "wrong role": resume("## Experience", J1_LINE, bullet(C1) + "\n" + bullet(C4), J2_LINE,
                         bullet(C2)),
    "shared": resume("## Experience", "Pellmoor Kettle Company, 2019 - 2025",
                     bullet(C1) + "\n" + bullet(C4), J2_LINE, bullet(C2)),
}
BLANK_CLAIMS = [(ident, sentence, "") for ident, sentence, _facts in CLAIMS]


def summary(found, under, misplaced=0, unplaced=0, shared=0, neutral=0, unlinked=0, other=0):
    return ("found %d, under a job %d, misplaced %d, unplaced %d, shared %d, neutral %d, "
            "unlinked %d, other lines %d\n" % (found, under, misplaced, unplaced, shared,
                                               neutral, unlinked, other))


class PlacementCase(unittest.TestCase):
    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.folder = holder.name
        os.mkdir(os.path.join(self.folder, "record"))
        self.write("placement.txt", DECLARATION)
        self.table("record/jobs.csv", JOBS)
        self.table("record/facts.csv", FACTS)
        self.claims(CLAIMS)

    def write(self, name, text):
        with open(os.path.join(self.folder, name), "w", encoding="utf-8", newline="") as handle:
            handle.write(text)

    def table(self, name, rows):
        out = io.StringIO(newline="")
        csv.writer(out).writerows(rows)
        self.write(name, out.getvalue())

    def claims(self, entries, statuses=None):
        rows = [["status", "sentence", "source", "quote", "note", "id", "facts"]]
        for ident, sentence, facts in entries:
            status = (statuses or {}).get(ident, "approved")
            rows.append([status, sentence, "", "", "", ident, facts])
        self.table("record/claims.csv", rows)

    def run_on(self, text, declaration="placement.txt"):
        self.write("resume.md", text)
        return run_cli(["claims", "--placement", declaration, "resume.md"], cwd=self.folder)

    def expect(self, got, status, out, err=""):
        code, got_out, got_err = got
        # One subtest, so a failure shows what was printed: every byte of it is invented.
        with self.subTest(code=code, out=got_out, err=got_err):
            self.assertTrue((code, got_out, got_err) == (status, out, err),
                            "the exit status or the output differs")

    def line_of(self, text, needle):
        return text[:text.index(needle)].count("\n") + 1


class KnownAnswers(PlacementCase):
    def check(self, case, code, out):
        self.expect(self.run_on(CASES[case]), code, out)

    def test_clean(self):
        self.check("clean", 0, summary(2, 2))

    def test_swapped(self):
        line = self.line_of(CASES["swapped"], C2)
        self.check("swapped", 1,
                   "MISPLACED  resume.md:%d: claim c2: under J1, belongs to J2\n" % line
                   + summary(2, 1, misplaced=1))

    def test_no_fact(self):
        line = self.line_of(CASES["no fact"], C3)
        self.check("no fact", 1, "UNPLACED  resume.md:%d: claim c3: under J2, no job\n" % line
                   + summary(3, 2, unplaced=1))

    def test_no_fact_neutral(self):
        self.check("no fact, neutral", 0, summary(3, 2, neutral=1))

    def test_unmapped(self):
        line = self.line_of(CASES["unmapped"], C1)
        self.check("unmapped", 2, summary(1, 1)
                   + "DEAD  resume.md:%d: claim c1: has a job and sits under no job and no "
                     "neutral heading\n" % line)

    def test_neutral(self):
        self.check("neutral", 0, summary(2, 1, neutral=1))

    def test_blank(self):
        self.claims(BLANK_CLAIMS)
        text = CASES["clean"]
        self.check("clean", 2,
                   "UNPLACED  resume.md:%d: claim c1: under J1, no job\n" % self.line_of(text, C1)
                   + "UNPLACED  resume.md:%d: claim c2: under J2, no job\n"
                   % self.line_of(text, C2)
                   + summary(2, 0, unplaced=2)
                   + "DEAD  resume.md: no sentence with a job was found under a job\n")

    def test_extra_line(self):
        self.check("extra line", 0, summary(2, 2, other=1)
                   + "run claims on this file for the other lines\n")

    def test_two_roles(self):
        self.check("two roles", 0, summary(3, 3))

    def test_wrong_role(self):
        line = self.line_of(CASES["wrong role"], C4)
        self.check("wrong role", 1,
                   "MISPLACED  resume.md:%d: claim c4: under J1, belongs to J3\n" % line
                   + summary(3, 2, misplaced=1))

    def test_shared(self):
        self.check("shared", 0, summary(3, 1, shared=2))


class KnownAnswersWithoutBlankLines(KnownAnswers):
    """Every known answer again, the résumé written with no blank line."""

    def setUp(self):
        patch = mock.patch.dict(CASES, {name: tight(text) for name, text in CASES.items()})
        patch.start()
        self.addCleanup(patch.stop)
        super().setUp()


class Behaviour(PlacementCase):
    def test_a_job_line_ends_the_sentence_before_it(self):
        text = tight(resume("## Experience", J1_LINE, bullet(C1), bullet(C2), J2_LINE))
        self.expect(self.run_on(text), 1,
                    "MISPLACED  resume.md:%d: claim c2: under J1, belongs to J2\n"
                    % self.line_of(text, C2) + summary(2, 1, misplaced=1))

    def test_a_job_line_starts_a_new_sentence_after_it(self):
        text = resume("## Experience", J1_LINE + "\n" + C2)
        self.expect(self.run_on(text), 1,
                    "MISPLACED  resume.md:%d: claim c2: under J1, belongs to J2\n"
                    % self.line_of(text, C2) + summary(1, 0, misplaced=1))

    def test_a_job_line_ends_a_wrapped_sentence_that_names_a_job_and_a_year(self):
        self.claims(CLAIMS + [
            ("c5", "Rebuilt the count sheet later used at Quillmark Foods from 2025", "F2")])
        wrapped = "- Rebuilt the count sheet later used at\nQuillmark Foods from 2025"
        text = tight(resume("## Experience", J1_LINE, wrapped, J2_LINE, bullet(C2)))
        self.expect(self.run_on(text), 1,
                    "MISPLACED  resume.md:%d: claim c5: under J1, belongs to J2\n"
                    % self.line_of(text, "- Rebuilt") + summary(2, 1, misplaced=1))

    def test_a_wrapped_bullet_is_still_found(self):
        wrapped = "- Counted the stock at two sites\n  every week"
        self.expect(self.run_on(resume(*(CLEAN[:-1] + (wrapped,)))), 0, summary(2, 2))

    def test_a_wrapped_line_with_an_employer_and_a_year_starts_no_job(self):
        long_one = "Rebuilt the count sheet later used at Quillmark Foods from 2025"
        self.claims(CLAIMS + [("c5", long_one, "F1")])
        wrapped = "- Rebuilt the count sheet later used at\nQuillmark Foods from 2025"
        text = resume("## Experience", J1_LINE, wrapped, bullet(C2))
        self.expect(self.run_on(text), 1,
                    "MISPLACED  resume.md:%d: claim c2: under J1, belongs to J2\n"
                    % self.line_of(text, C2) + summary(2, 1, misplaced=1))

    def test_a_role_line_under_a_shared_employer_heading(self):
        text = resume("## Experience", "### Pellmoor", "#### Stock Clerk, 2021 - 2025",
                      bullet(C1), "#### Junior Buyer, 2019 - 2021", bullet(C4))
        self.expect(self.run_on(text), 0, summary(2, 2))

    def role_under_a_shared_employer(self, employer, role, first="#### Clerk work",
                                     second="#### Buyer work"):
        text = resume("## Experience", employer, first, role, bullet(C1), second, bullet(C4))
        self.expect(self.run_on(text), 0, summary(2, 1, shared=1))

    def test_a_heading_ends_a_role_line_that_does_not_name_the_employer(self):
        self.role_under_a_shared_employer("### Pellmoor", "Stock Clerk, 2021 - 2025")

    def test_a_subheading_ends_a_role_under_a_plain_employer_line(self):
        self.role_under_a_shared_employer("Pellmoor Kettle Company, 2019 - 2025",
                                          "Stock Clerk, 2021 - 2025",
                                          "### Clerk work", "### Buyer work")

    def test_a_heading_ends_a_bold_role_line(self):
        self.role_under_a_shared_employer("### Pellmoor", "**Stock Clerk, 2021 - 2025**")

    def test_a_deeper_heading_does_not_end_a_role_line(self):
        text = resume("## Experience", "### Pellmoor", "#### Clerk work",
                      "Stock Clerk, 2021 - 2025", "##### Highlights", bullet(C1))
        self.expect(self.run_on(text), 0, summary(1, 1))

    def test_a_job_ends_at_a_heading_of_its_level_and_not_at_a_deeper_one(self):
        deeper = resume("## Experience", J1_LINE, "### Highlights", bullet(C1))
        self.expect(self.run_on(deeper), 0, summary(1, 1))
        same = resume("## Experience", J2_LINE, bullet(C2), "## Projects", bullet(C1))
        code, _out, _err = self.run_on(same)
        self.assertEqual(code, 2, "a heading of the job's level did not end it")

    def test_a_withdrawn_or_proposed_entry_is_not_an_approved_sentence(self):
        self.claims(CLAIMS, statuses={"c2": "proposed"})
        self.expect(self.run_on(CASES["swapped"]), 0, summary(1, 1, other=1)
                    + "run claims on this file for the other lines\n")

    def test_a_row_without_an_id_is_named_by_its_row(self):
        self.claims([("c1", C1, "F1"), ("", C2, "F2")])
        _code, out, _err = self.run_on(CASES["swapped"])
        self.assertTrue("claim 2: under J1, belongs to J2" in out, "the row number is not used")

    def test_a_bom_first_row_the_list_skips_shifts_no_facts(self):
        line = self.line_of(CASES["swapped"], C2)
        for status in ("\ufeff", "\ufeff# x"):
            with self.subTest(status=ascii(status)):
                self.claims([("c0", "", "F1"), ("c1", C1, "F1"), ("c2", C2, "F2")],
                            statuses={"c0": status})
                self.expect(self.run_on(CASES["swapped"]), 1,
                            "MISPLACED  resume.md:%d: claim c2: under J1, belongs to J2\n" % line
                            + summary(2, 1, misplaced=1))

    def test_an_unknown_fact_id_cannot_run(self):
        self.claims([("c1", C1, "F1"), ("c2", C2, "F9")])
        self.expect(self.run_on(CASES["swapped"]), 2, "",
                    "cannot run: claim c2: facts names an id the facts table lacks\n")

    def test_a_fact_with_a_job_the_jobs_table_lacks_cannot_run(self):
        self.table("record/facts.csv", FACTS + [["F5", "J9"]])
        self.expect(self.run_on(CASES["clean"]), 2, "",
                    "cannot run: record/facts.csv:5: job is not a jobs id\n")

    def test_a_missing_table_cannot_run(self):
        os.remove(os.path.join(self.folder, "record", "facts.csv"))
        self.expect(self.run_on(CASES["clean"]), 2, "",
                    "cannot run: the facts table cannot be used: file missing\n")

    def test_no_output_holds_a_sentence(self):
        for name, text in sorted(CASES.items()):
            for entries in (CLAIMS, BLANK_CLAIMS):
                with self.subTest(name):
                    self.claims(entries)
                    _code, out, err = self.run_on(text)
                    for sentence in SENTENCES:
                        self.assertFalse(sentence in out + err, "a sentence was printed")

    def test_swapped_arguments_print_no_resume_text(self):
        self.write("resume.md", resume(C1 + ": " + C2))
        code, out, err = run_cli(["claims", "--placement", "resume.md", "placement.txt"],
                                 cwd=self.folder)
        self.assertEqual(code, 2, "a résumé as the declaration did not stop the run")
        self.assertFalse(C1[:20] in out + err, "résumé text was printed")

    def test_a_line_naming_two_employers_is_shared_unless_a_year_picks_one_job(self):
        line = "Quillmark Foods work at Pellmoor Kettle Company, %s"
        pair = bullet(C2) + "\n" + bullet(C1)
        self.expect(self.run_on(resume(line % "2021", pair)), 0, summary(2, 0, shared=2))
        text = resume(line % "2026", pair)
        self.expect(self.run_on(text), 1,
                    "MISPLACED  resume.md:%d: claim c1: under J2, belongs to J1\n"
                    % self.line_of(text, C1) + summary(2, 1, misplaced=1))


class Routing(PlacementCase):
    def test_help_beside_placement_is_the_claims_summary(self):
        expected = run_cli(["claims", "--help"])
        for args in (["--placement", "x", "y", "--help"], ["--placement", "x", "-h"]):
            with self.subTest(args):
                self.assertTrue(run_cli(["claims"] + args) == expected,
                                "the line did not print the claims summary")

    def test_placement_anywhere_else_stays_an_unknown_option(self):
        for args in (["--list", "L", "--control", "T", "--placement"],
                     ["x", "--placement", "y"], ["--placement", "x"],
                     ["--placement", "x", "y", "z"]):
            with self.subTest(args):
                self.expect(run_cli(["claims"] + args), 2, "",
                            "cannot run: unknown option --placement\n")


class TheRecordWithoutTheFlag(PlacementCase):
    """Who reads the approval record with no flag (claims.md R10.1, approve.md R7.1), on a record
    with one withdrawn entry. The rows are written by script with claims.record_key."""

    def setUp(self):
        super().setUp()
        self.env = {"XDG_CONFIG_HOME": os.path.join(self.folder, "config")}
        self.record([(C1, "approved"), (C1, "withdrawn"), (C2, "approved")])

    def record(self, decisions):
        self.table("record/approvals.csv", [["date", "decision", "key", "shown"]] + [
            ["2026-01-05", decision,
             claims_module.record_key(claims_module.prepare(sentence), "", ""), "none"]
            for sentence, decision in decisions])

    def plain_claims(self):
        self.write("line.md", bullet(C1) + "\n")
        return run_cli(["claims", "--list", "record/claims.csv", "--control", "reorder",
                        "line.md"], cwd=self.folder)

    def test_claims_without_the_flag_passes_a_withdrawn_sentence(self):
        code, out, _err = self.plain_claims()
        self.assertTrue(code == 0 and out.startswith("OK "), "plain claims did not pass it")

    def test_find_lines_leaves_it_out_with_no_flag(self):
        config.write_config(self.folder, self.env)
        storage.write_new_or_replace(os.path.join(self.folder, storage.LAYOUT_FILE),
                                     storage.LAYOUT_TEXT.encode("utf-8"))
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = cli.main(["find-lines", "--folder", self.folder, "--word", "reorder"],
                            self.env)
        self.assertTrue(code == 0 and "0 of 3 approved lines hold: reorder" in out.getvalue(),
                        "find-lines counts a withdrawn approval")

    def test_a_damaged_record_stops_placement_and_not_plain_claims(self):
        self.write("record/approvals.csv", "date,decision\nbroken\n")
        self.assertTrue(self.plain_claims()[0] == 0, "plain claims opens the record")
        self.assertTrue(self.run_on(CASES["clean"])[0] == 2, "placement does not read it")

    def test_placement_counts_a_withdrawn_line_as_another_line(self):
        self.expect(self.run_on(CASES["clean"]), 0,
                    summary(1, 1, other=1) + "run claims on this file for the other lines\n")

    def test_placement_is_dead_when_the_only_sentence_with_a_job_is_withdrawn(self):
        text = resume("## Experience", J1_LINE, bullet(C1))
        code, out, err = self.run_on(text)
        self.assertTrue(code == 2 and "no sentence with a job was found under a job" in out + err,
                        "not DEAD")
        self.record([(C1, "approved")])
        self.assertTrue(self.run_on(text)[0] == 0, "the approved line is not placed")


if __name__ == "__main__":
    unittest.main()
