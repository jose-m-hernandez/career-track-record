"""Tests of ``track-record gather evidence``. Every table and name is invented and made by the test."""

import contextlib
import hashlib
import io
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from career_track_record import cli, gather_evidence  # noqa: E402

JOBS = [["id", "note"], ["job-1", "records clerk"], ["job-2", "filing project"]]
SOURCES = [["id", "path", "maker", "source-date", "kind"],
           ["src-offer", "offer-letter.txt", "Example Harbor Co", "2026-03-02", "letter"],
           ["src-page", "project-page.txt", "Example Harbor Co", "2026-06", "web page"],
           ["src-colleague", "", "A former colleague", "2026-08-14", "testimony"]]
FACTS = [["id", "job", "statement", "fact-date", "cites", "grade", "recorded-date", "confirmed"],
         ["fact-1", "job-1", "Held the role.", "2026-03", "src-offer", "A", "2026-12-13", "yes"],
         ["fact-2", "job-2", "Cleared the backlog.", "2026-06", "src-page", "B", "2026-12-13",
          "yes"],
         ["fact-3", "job-1", "Supervised two clerks.", "2026", "src-colleague", "D", "2026-12-13",
          "no"]]
DECLARATION = ("label: invented\nsources: sources.tsv\nfacts: facts.tsv\njobs: jobs.tsv\n"
               "grades:\n  A\n  B\n  C\n  D\n")
# The words that may never reach standard output, however they got into a table.
SECRET_WORDS = ("Sentinel", "Harbor", "Ragged", "Supervised")
DATE_FINDING = "%s is empty or not YYYY, YYYY-MM or YYYY-MM-DD"


def tsv(rows):
    return "".join("\t".join(row) + "\n" for row in rows)


def edit(rows, line, column, value):
    """A copy of ``rows`` with one cell changed. ``line`` is the line number in the file."""
    changed = [list(row) for row in rows]
    changed[line - 1][changed[0].index(column)] = value
    return changed


class EvidenceCase(unittest.TestCase):
    def setUp(self):
        made = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, made)
        # The temporary folder may be reached through a link, which gather does not follow.
        self.top = os.path.realpath(made)
        # Nothing of the person's own environment reaches the command: no config is found.
        self.settings = {"CTR_CONFIG_DIR": self.path("no-config")}
        self.write("declaration.txt", DECLARATION)
        self.tables()

    def path(self, *parts):
        return os.path.join(self.top, *parts)

    def write(self, name, data):
        if isinstance(data, str):
            data = data.encode("utf-8")
        with open(self.path(name), "wb") as handle:
            handle.write(data)

    def tables(self, jobs=JOBS, sources=SOURCES, facts=FACTS):
        self.write("jobs.tsv", tsv(jobs))
        self.write("sources.tsv", tsv(sources))
        self.write("facts.tsv", tsv(facts))

    def check(self):
        return gather_evidence.run(self.path("declaration.txt"), self.settings)

    def command(self, *args):
        """(exit code, standard output, standard error) of the command line, in process."""
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = cli.main(list(args), self.settings)
        return code, out.getvalue(), err.getvalue()

    def fails(self, result):
        return [line for line in result.text.splitlines() if line.startswith("FAIL")]


class Corrections(EvidenceCase):
    def check_csv(self, rows):
        self.write("declaration.txt", DECLARATION.replace("facts.tsv", "facts.csv"))
        self.write("facts.csv", tsv(rows).replace("\t", ","))
        return self.check()

    def test_missing_fact(self):
        rows = [row + [cell] for row, cell in zip(FACTS, ["corrects", "", "missing", ""])]
        result = self.check_csv(rows)
        self.assertEqual(result.exit_code, 1, result.text)
        self.assertEqual(self.fails(result), ["FAIL  facts.csv:3: corrects a missing row"])

    def test_old_facts_csv_without_corrects(self):
        result = self.check_csv(FACTS)
        self.assertEqual(result.exit_code, 0, result.text)


class Findings(EvidenceCase):
    def assertOnlyFinding(self, expected, **tables):
        self.tables(**tables)
        result = self.check()
        self.assertEqual(result.exit_code, 1, result.text)
        self.assertEqual(self.fails(result), [expected])

    def test_1_ragged_row_empty_id_and_repeated_id(self):
        with self.subTest("ragged"):
            self.assertOnlyFinding(
                "FAIL  sources.tsv:5: fields 2, the header has 5",
                sources=SOURCES + [["src-extra", "file.txt"]])
        with self.subTest("empty id"):
            self.assertOnlyFinding("FAIL  jobs.tsv:4: empty key", jobs=JOBS + [["", "no id"]])
        with self.subTest("repeated id"):
            repeat = ["fact-1", "job-1", "Repeated.", "2026", "src-offer", "A", "2026-12-13",
                      "yes"]
            self.assertOnlyFinding("FAIL  facts.tsv:5: repeated key, first on line 2",
                                   facts=FACTS + [repeat])

    def test_2_job_not_a_jobs_id(self):
        self.assertOnlyFinding("FAIL  facts.tsv:2: job is not a jobs id",
                               facts=edit(FACTS, 2, "job", "job-9"))

    def test_3_cites_empty_or_not_a_source(self):
        with self.subTest("empty"):
            self.assertOnlyFinding("FAIL  facts.tsv:2: cites holds no source id",
                                   facts=edit(FACTS, 2, "cites", ""))
        with self.subTest("one cite, not a source"):
            self.assertOnlyFinding("FAIL  facts.tsv:2: cite 1 is not a sources id",
                                   facts=edit(FACTS, 2, "cites", "src-missing"))
        with self.subTest("second cite, not a source"):
            self.assertOnlyFinding("FAIL  facts.tsv:2: cite 2 is not a sources id",
                                   facts=edit(FACTS, 2, "cites", "src-offer, src-gone"))
        with self.subTest("second cite after a space, not a source"):
            self.assertOnlyFinding("FAIL  facts.tsv:2: cite 2 is not a sources id",
                                   facts=edit(FACTS, 2, "cites", "src-offer src-gone"))

    def test_3_cites_may_be_separated_by_spaces(self):
        # The README that start writes into the record folder says "separated by spaces".
        self.tables(facts=edit(FACTS, 2, "cites", "src-offer src-page"))
        result = self.check()
        self.assertEqual(result.exit_code, 0, result.text)

    def test_4_grade_not_in_grades(self):
        self.assertOnlyFinding("FAIL  facts.tsv:2: grade is not in grades",
                               facts=edit(FACTS, 2, "grade", "E"))

    def test_5_path_empty_for_a_kind_that_is_not_testimony(self):
        self.assertOnlyFinding("FAIL  sources.tsv:3: path is empty, and kind is not testimony",
                               sources=edit(SOURCES, 3, "path", ""))

    def test_6_testimony_only_and_above_the_lowest_grade(self):
        for grade in ("A", "C"):
            with self.subTest(grade=grade):
                self.assertOnlyFinding(
                    "FAIL  facts.tsv:4: grade is above the lowest grade, and every cited "
                    "source is testimony",
                    facts=edit(FACTS, 4, "grade", grade))

    def test_7_confirmed_not_yes_or_no(self):
        self.assertOnlyFinding("FAIL  facts.tsv:2: confirmed is not yes or no",
                               facts=edit(FACTS, 2, "confirmed", "maybe"))

    def test_8_date_empty_or_not_a_date(self):
        with self.subTest("fact-date"):
            self.assertOnlyFinding("FAIL  facts.tsv:2: " + DATE_FINDING % "fact-date",
                                   facts=edit(FACTS, 2, "fact-date", "2026/03"))
        with self.subTest("recorded-date"):
            self.assertOnlyFinding("FAIL  facts.tsv:3: " + DATE_FINDING % "recorded-date",
                                   facts=edit(FACTS, 3, "recorded-date", "2026-12-1"))
        with self.subTest("source-date"):
            self.assertOnlyFinding("FAIL  sources.tsv:2: source-date is empty or not YYYY, "
                                   "YYYY-MM, YYYY-MM-DD or unknown",
                                   sources=edit(SOURCES, 2, "source-date", ""))
        with self.subTest("unknown source-date"):
            self.tables(sources=edit(SOURCES, 2, "source-date", "unknown"))
            self.assertEqual(self.fails(self.check()), [])


class Dead(EvidenceCase):
    def assertDead(self, reason):
        result = self.check()
        self.assertEqual(result.exit_code, 2, result.text)
        self.assertTrue(result.ran)
        self.assertEqual(result.text.splitlines()[1:], ["DEAD   invented: " + reason])

    def test_a_table_that_cannot_be_used_is_dead(self):
        with self.subTest("missing"):
            self.tables()
            os.remove(self.path("jobs.tsv"))
            self.assertDead("the jobs table cannot be used: file missing")
        with self.subTest("missing a named column"):
            self.tables(facts=[["rating" if cell == "grade" else cell for cell in row]
                               for row in FACTS])
            self.assertDead("the facts table: no column grade")
        with self.subTest("no whole row"):
            self.tables(sources=SOURCES[:1])
            self.assertDead("the sources table: no whole rows")
        with self.subTest("not UTF-8"):
            self.tables()
            self.write("jobs.tsv", b"id\n\xff\n")
            self.assertDead("the jobs table cannot be used: not UTF-8")


class Clean(EvidenceCase):
    def test_a_clean_run_counts_and_says_what_it_does_not_check(self):
        with open(self.path("declaration.txt"), "rb") as handle:
            digest = hashlib.sha256(handle.read()).hexdigest()
        result = self.check()
        self.assertEqual(result.exit_code, 0, result.text)
        self.assertEqual(result.text.splitlines(), [
            "declaration sha256 " + digest,
            "jobs 2",
            "sources 3",
            "facts 3",
            "facts confirmed yes 2",
            "findings 0",
            "the check does not read the sources and does not say a fact is true",
        ])
        self.assertEqual(self.command("gather", "evidence", self.path("declaration.txt")),
                         (0, result.text, ""))
        self.assertEqual(self.command("gather", "evidence", "--help"), (0, cli._GATHER_HELP, ""))


class NoValue(EvidenceCase):
    def test_no_value_from_a_table_is_printed(self):
        jobs = JOBS + [["", "Sentinel note"]]
        sources = SOURCES + [["src-ragged", "Ragged row"]]
        sources = edit(sources, 2, "maker", "Sentinel Harbor Co")
        sources = edit(sources, 3, "path", "")
        facts = edit(FACTS, 2, "statement", "Supervised Sentinel work")
        facts = edit(facts, 2, "job", "Sentinel job")
        facts = edit(facts, 3, "cites", "Sentinel-id")
        self.tables(jobs=jobs, sources=sources, facts=facts)
        code, out, err = self.command("gather", "evidence", self.path("declaration.txt"))
        # A positive control: the run really did find faults, and printed them.
        self.assertEqual((code, err), (1, ""))
        self.assertGreater(out.count("FAIL  "), 2)
        for word in SECRET_WORDS:
            self.assertNotIn(word, out)


if __name__ == "__main__":
    unittest.main()
