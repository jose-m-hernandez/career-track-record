"""Tests for ``track-record gather add PROPOSALS [--yes]`` (docs/specs/gather-add.md).

All data here is invented. The first case is the spec's section 13 example; the others follow
sections 4 to 12 of the spec. Table files are compared as bytes, and output as whole text."""

import csv
import datetime
import io
import os
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from career_track_record import config, storage, write_guard  # noqa: E402
from tests.support.cli import empty_environment, run_cli  # noqa: E402

PROPOSAL = ["job", "employer", "title", "start", "end", "source", "maker", "source-date",
            "kind", "statement", "fact-date", "quote"]
JOBS = ["id", "employer", "title", "start", "end"]
SOURCES = ["id", "path", "maker", "source-date", "kind"]
FACTS = ["id", "job", "statement", "fact-date", "cites", "grade", "recorded-date", "confirmed",
         "note", "corrects", "quote"]
F1_ROW = ["f1", "j1", "Joined as an inventory analyst", "2026-03-02", "s1", "B", "2026-01-05",
          "yes", "", "", "join Quillmark Foods as an Inventory Analyst"]

LETTER = "You will join Quillmark Foods as an Inventory Analyst on March 2, 2026.\n"
REVIEW = "Larkspur Books: you closed the stock count two days early.\n"
FRESH = "The lantern shop opened in May.\n"
ANSWER = "Answer text here, in words.\n"
COPY = "copy quote with words here\n"
MOTH = "The Velvetmoth ledger entry was filed in March.\n"
BIRCH = "Birch Co hired the clerk in June.\n"
CEDAR = "Cedar Yard hired a hand in April.\n"

HELD = "your facts table already holds this fact"
HELD_EARLIER = "an earlier line of this file has this fact"
NOT_IN = "the quote is not in its source; correct the quote or delete the line"
SHORT = ("the quote is under three words or cuts into a word; use three or more whole "
         "words")
BADROW = "a cell is missing or badly formed; correct the line or delete it"
TAKEN_DETAILS = ("your jobs table does not agree with this job; check the job name and its "
                 "details there")
TAKEN_OTHER = ("your jobs table has this job under another id; find it in record/jobs.csv "
               "and use that id in this line")
TAKEN_EARLIER_DETAILS = ("an earlier line of this file gives this job different details; make "
                         "the two lines match")
TAKEN_EARLIER_ID = ("an earlier line of this file gives this job another id; use the same id "
                    "in both lines")
ANSWERS = "source is under sources/answers/; a fact needs a document source"
NOT_A_SOURCE = "source is not a file under sources/"
NEW3 = "new job, new source, new fact"
NEW_SOURCE_FACT = "new source, new fact"
NEW_FACT = "new fact"
GRADE = ("each new fact has grade D and confirmed no; read it in record/facts.csv, set "
         "confirmed to yes if it is right, and raise the grade if the source earns it "
         "(docs/guides/grades.md)")
NOTHING = "nothing to add: your record already holds every line\n"
NO_TAIL = "nothing written: 0 to add, 1 held, 1 refused"
LEAKS = ("Velvetmoth", "ledger", "Bramblewick", "Ferncloud", "Plumlantern", "copy quote",
         "Copy statement", "copy.txt", "Quillmark")


def prop(job, source, statement, quote, employer="", title="", start="", end="", maker="",
         source_date="", kind="", fact_date=""):
    """One proposal row, in the twelve columns' order."""
    return [job, employer, title, start, end, source, maker, source_date, kind, statement,
            fact_date, quote]


# The spec's section 13 rows, invented.
JOB_TWO = prop("j2", "sources/review.txt", "Closed the stock count early",
               "closed the stock count two days early", employer="Larkspur Books",
               title="Stock Clerk", start="2024", end="2025", source_date="2025-01",
               kind="review", fact_date="2024")
JOB_ONE = prop("j1", "sources/offer-letter.txt", "Joined as an inventory analyst",
               "join Quillmark Foods as an Inventory Analyst", employer="Quillmark Foods",
               title="Inventory Analyst", start="2026-03", fact_date="2026-03-02")
PROMOTED = prop("j1", "sources/offer-letter.txt", "Was promoted",
                "promoted to Senior Analyst")


class AddCase(unittest.TestCase):
    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        base = os.path.realpath(holder.name)
        self.folder = os.path.join(base, "my-record")
        self.variables = {"XDG_CONFIG_HOME": os.path.join(base, "config"),
                          "PATH": os.defpath}
        for name in ("record", "sources", os.path.join("sources", "answers"), "notes"):
            os.makedirs(os.path.join(self.folder, name))
        config.write_config(self.folder, self.variables)
        self.write("sources/offer-letter.txt", LETTER)
        self.write("sources/review.txt", REVIEW)
        self.write("sources/fresh.txt", FRESH)
        self.write("sources/answers/q1.txt", ANSWER)
        self.write("notes/copy.txt", COPY)
        self.stock()

    # ------------------------------------------------------------ helpers

    # All data is invented, so a failing comparison may show it.
    def same(self, got, wanted):
        with self.subTest(got=repr(got), wanted=repr(wanted)):
            self.assertTrue(got == wanted, "the two values differ")

    def holds(self, part, whole):
        with self.subTest(part=repr(part)):
            self.assertTrue(part in whole, "a part is missing")

    def lacks(self, part, whole):
        with self.subTest(part=repr(part)):
            self.assertTrue(part not in whole, "a part is there that must not be")

    def path(self, name):
        return os.path.join(self.folder, name)

    def write(self, name, text):
        with open(self.path(name), "w", encoding="utf-8", newline="") as handle:
            handle.write(text)

    def table(self, name, rows):
        out = io.StringIO(newline="")
        csv.writer(out).writerows(rows)
        self.write(name, out.getvalue())

    def read_bytes(self, name):
        with open(self.path(name), "rb") as handle:
            return handle.read()

    def grid(self, name):
        """The rows of a CSV file under the folder, header first, as the cells are written."""
        with open(self.path(name), encoding="utf-8", newline="") as handle:
            return list(csv.reader(handle))

    def snapshot(self):
        """The bytes of each record table that exists, by name."""
        found = {}
        for name in ("jobs", "sources", "facts"):
            if os.path.exists(self.path("record/%s.csv" % name)):
                found[name] = self.read_bytes("record/%s.csv" % name)
        return found

    def stock(self):
        """The record of the spec's section 13: one job, one source and one fact."""
        self.table("record/jobs.csv",
                   [JOBS, ["j1", "Quillmark Foods", "Inventory Analyst", "2026-03", "present"]])
        self.table("record/sources.csv",
                   [SOURCES, ["s1", "sources/offer-letter.txt", "Quillmark HR", "2026-02",
                              "offer letter"]])
        self.table("record/facts.csv", [FACTS, F1_ROW])

    def empty_tables(self):
        self.table("record/jobs.csv", [JOBS])
        self.table("record/sources.csv", [SOURCES])
        self.table("record/facts.csv", [FACTS])

    def proposals(self, rows):
        self.table("proposals.csv", [PROPOSAL] + rows)

    def link(self, target, name):
        try:
            os.symlink(target, self.path(name))
        except (OSError, NotImplementedError):
            self.skipTest("no symbolic links here")

    def cli(self, *args):
        with empty_environment(self.variables):
            return run_cli(["gather", *args], cwd=self.folder)

    def add(self, *flags):
        return self.cli("add", "proposals.csv", *flags)

    def line(self, word, number, phrase):
        """A result line: the word in nine characters, or with one space after UNCHECKED."""
        shown = word.ljust(9) if len(word) < 9 else word + " "
        return "%sproposals.csv:%d  %s\n" % (shown, number, phrase)

    # ------------------------------------------------------------ cases

    def test_section_13_example_three_runs(self):
        today = datetime.date.today().isoformat()
        self.proposals([JOB_TWO, JOB_ONE, PROMOTED])
        before = self.snapshot()
        code, out, err = self.add()
        self.assertEqual(code, 1, "the dry run should exit 1 for its one refused line")
        self.same(err, "")
        self.same(out, "ADD      proposals.csv:2  new job, new source, new fact\n"
                       "HAVE     proposals.csv:3  your facts table already holds this fact\n"
                       "NOQUOTE  proposals.csv:4  " + NOT_IN + "\n"
                       "nothing written: 1 to add, 1 held, 1 refused; run again with --yes to "
                       "add\n")
        self.same(self.snapshot(), before)

        code, out, err = self.add("--yes")
        self.assertEqual(code, 1, "the --yes run should exit 1 for its refused line")
        self.same(err, "")
        self.same(out, "NOQUOTE  proposals.csv:4  " + NOT_IN + "\n"
                       "added 1 job, 1 source, 1 fact; refused 1\n" + GRADE + "\n")
        self.same(self.grid("record/jobs.csv")[2],
                  ["j2", "Larkspur Books", "Stock Clerk", "2024", "2025"])
        self.same(self.grid("record/sources.csv")[2],
                  ["s2", "sources/review.txt", "", "2025-01", "review"])
        self.same(self.grid("record/facts.csv")[2],
                  ["f2", "j2", "Closed the stock count early", "2024", "s2", "D", today, "no",
                   "", "", "closed the stock count two days early"])
        after = self.snapshot()
        for name in before:
            self.same(after[name][:len(before[name])], before[name])

        self.proposals([JOB_TWO, JOB_ONE])
        code, out, err = self.add("--yes")
        self.assertEqual(code, 0, "a run where every line is held should exit 0")
        self.same((out, err), (NOTHING, ""))
        self.same(self.snapshot(), after)

    def test_every_line_adds_to_empty_record_then_nothing_to_add(self):
        today = datetime.date.today().isoformat()
        self.empty_tables()
        self.proposals([
            prop("j1", "sources/fresh.txt", "Opened the lantern shop",
                 "The lantern shop opened in May", employer="Lantern Works",
                 title="Shop Clerk"),
            prop("j1", "sources/fresh.txt", "Ran the lantern shop",
                 "lantern shop opened in May"),
        ])
        before = self.snapshot()
        code, out, err = self.add()
        self.assertEqual(code, 0, "a dry run where every line adds should exit 0")
        self.same(out, self.line("ADD", 2, NEW3) + self.line("ADD", 3, NEW_FACT)
                       + "nothing written: 2 to add, 0 held, 0 refused; run again with --yes "
                         "to add\n")
        self.same(self.snapshot(), before)

        code, out, err = self.add("--yes")
        self.assertEqual(code, 0, "the --yes run should exit 0")
        self.same((out, err), ("added 1 job, 1 source, 2 facts; refused 0\n" + GRADE + "\n",
                               ""))
        self.same(self.grid("record/jobs.csv"),
                  [JOBS, ["j1", "Lantern Works", "Shop Clerk", "", ""]])
        self.same(self.grid("record/sources.csv"),
                  [SOURCES, ["s1", "sources/fresh.txt", "", "unknown", ""]])
        self.same(self.grid("record/facts.csv"),
                  [FACTS,
                   ["f1", "j1", "Opened the lantern shop", "", "s1", "D", today, "no", "", "",
                    "The lantern shop opened in May"],
                   ["f2", "j1", "Ran the lantern shop", "", "s1", "D", today, "no", "", "",
                    "lantern shop opened in May"]])
        after = self.snapshot()

        code, out, err = self.add("--yes")
        self.assertEqual(code, 0, "a second --yes run should exit 0")
        self.same((out, err), (NOTHING, ""))
        self.same(self.snapshot(), after)

    def test_nothing_is_overwritten(self):
        self.write("record/jobs.csv", "id,employer,title,start,end,note\r\n"
                   "j1,Quillmark Foods,Inventory Analyst,2026-03,present,kept")
        self.write("record/sources.csv", "id,path,maker,source-date,kind,note\r\n"
                   "s1,sources/offer-letter.txt,Quillmark HR,2026-02,offer letter,kept\r\n")
        self.write("record/facts.csv", "id,job,statement,fact-date,cites,grade,recorded-date,"
                   "confirmed,note,corrects,quote,extra\r\n"
                   "f1,j1,Joined as an inventory analyst,2026-03-02,s1,B,2026-01-05,yes,,,"
                   "join Quillmark Foods as an Inventory Analyst,kept\r\n")
        today = datetime.date.today().isoformat()
        before = self.snapshot()
        self.proposals([JOB_TWO])
        code, out, err = self.add("--yes")
        self.assertEqual(code, 0, "the --yes run should exit 0")
        self.same((out, err), ("added 1 job, 1 source, 1 fact; refused 0\n" + GRADE + "\n", ""))
        after = self.snapshot()
        for name in ("jobs", "sources", "facts"):
            self.same(after[name][:len(before[name])], before[name])
        self.same(self.grid("record/jobs.csv")[2],
                  ["j2", "Larkspur Books", "Stock Clerk", "2024", "2025", ""])
        self.same(self.grid("record/sources.csv")[2],
                  ["s2", "sources/review.txt", "", "2025-01", "review", ""])
        self.same(self.grid("record/facts.csv")[2],
                  ["f2", "j2", "Closed the stock count early", "2024", "s2", "D", today, "no",
                   "", "", "closed the stock count two days early", ""])

    def test_new_facts_are_grade_d_unconfirmed_with_empty_note_and_corrects(self):
        self.proposals([JOB_TWO])
        code, out, err = self.add("--yes")
        self.assertEqual(code, 0, "the --yes run should exit 0")
        rows = self.grid("record/facts.csv")
        fact = dict(zip(rows[0], rows[2]))
        self.same((fact["grade"], fact["confirmed"], fact["note"], fact["corrects"]),
                  ("D", "no", "", ""))

    def test_output_carries_no_statement_quote_or_path(self):
        self.write("sources/bramblewick-letter.txt", MOTH)
        self.proposals([
            prop("j4", "sources/bramblewick-letter.txt", "Velvetmoth ledger entry",
                 "Velvetmoth ledger entry was filed", employer="Bramblewick Co"),
            prop("j4", "sources/bramblewick-letter.txt", "Velvetmoth ledger entry",
                 "Velvetmoth ledger entry was filed", employer="Bramblewick Co"),
            prop("j1", "sources/offer-letter.txt", "Ferncloud statement",
                 "join Quillmark Foods as an Inventory Analyst", employer="Ferncloud Works"),
            prop("j1", "sources/offer-letter.txt", "Plumlantern statement",
                 "Plumlantern words were never said"),
            prop("j6", "notes/copy.txt", "Copy statement", "copy quote with words"),
        ])
        code, out, err = self.add()
        self.assertEqual(code, 1, "the dry run should exit 1 for its refused lines")
        self.same((out, err), (self.line("ADD", 2, NEW3) + self.line("HAVE", 3, HELD_EARLIER)
                               + self.line("TAKEN", 4, TAKEN_DETAILS)
                               + self.line("NOQUOTE", 5, NOT_IN)
                               + self.line("UNCHECKED", 6, NOT_A_SOURCE)
                               + "nothing written: 1 to add, 1 held, 3 refused; run again "
                                 "with --yes to add\n", ""))
        for token in LEAKS:
            self.lacks(token, out)
            self.lacks(token, err)
        code, out, err = self.add("--yes")
        self.assertEqual(code, 1, "the --yes run should exit 1 for its refused lines")
        self.same((out, err), (self.line("TAKEN", 4, TAKEN_DETAILS)
                               + self.line("NOQUOTE", 5, NOT_IN)
                               + self.line("UNCHECKED", 6, NOT_A_SOURCE)
                               + "added 1 job, 1 source, 1 fact; refused 3\n" + GRADE + "\n",
                               ""))
        for token in LEAKS:
            self.lacks(token, out)
            self.lacks(token, err)

    def test_bad_rows_are_badrow_and_unknown_source_date_is_accepted(self):
        self.write("sources/fresh.txt", FRESH)
        self.proposals([
            ["j1", "Quillmark Foods"],
            prop("j1", "sources/offer-letter.txt", "Empty quote", ""),
            prop("j1", "sources/offer-letter.txt", "   ",
                 "join Quillmark Foods as an Inventory Analyst"),
            prop("j1", "sources/offer-letter.txt", "Line break",
                 "join Quillmark Foods as an Inventory Analyst", employer="Quill\nmark Foods"),
            prop("j1", "sources/offer-letter.txt", "Bad fact date",
                 "join Quillmark Foods as an Inventory Analyst", fact_date="2026/03"),
            prop("j1", "sources/offer-letter.txt", "Bad source date",
                 "join Quillmark Foods as an Inventory Analyst", source_date="March 2026"),
            prop("j3", "sources/fresh.txt", "Opened the lantern shop",
                 "The lantern shop opened in May", employer="Lantern Works",
                 title="Shop Clerk", source_date="unknown"),
        ])
        # The line break makes row 5 two physical lines, so the next row starts at line 7.
        expected = (self.line("BADROW", 2, BADROW) + self.line("BADROW", 3, BADROW)
                    + self.line("BADROW", 4, BADROW) + self.line("BADROW", 5, BADROW)
                    + self.line("BADROW", 7, BADROW) + self.line("BADROW", 8, BADROW))
        code, out, err = self.add()
        self.assertEqual(code, 1, "the dry run should exit 1 for its six refused lines")
        self.same((out, err), (expected + self.line("ADD", 9, NEW3)
                               + "nothing written: 1 to add, 0 held, 6 refused; run again with "
                                 "--yes to add\n", ""))
        code, out, err = self.add("--yes")
        self.assertEqual(code, 1, "the --yes run should exit 1 for its six refused lines")
        self.same((out, err), (expected + "added 1 job, 1 source, 1 fact; refused 6\n"
                               + GRADE + "\n", ""))
        self.same(self.grid("record/sources.csv")[2],
                  ["s2", "sources/fresh.txt", "", "unknown", ""])

    def test_taken_has_its_four_phrases(self):
        self.write("sources/birch.txt", BIRCH)
        self.write("sources/cedar.txt", CEDAR)
        self.proposals([
            prop("j1", "sources/offer-letter.txt", "Other employer",
                 "join Quillmark Foods as an Inventory Analyst", employer="Other Works"),
            prop("j9", "sources/offer-letter.txt", "Worked at the plant",
                 "join Quillmark Foods as an Inventory Analyst", employer="Quillmark Foods",
                 title="Inventory Analyst", start="2026-03", end="present"),
            prop("j5", "sources/birch.txt", "Hired as a clerk", "hired the clerk in June",
                 employer="Birch Co", title="Clerk"),
            prop("j5", "sources/birch.txt", "Hired as a driver", "hired the clerk in June",
                 employer="Birch Co", title="Driver"),
            prop("j6", "sources/cedar.txt", "Hand in April", "hired a hand in April",
                 employer="Cedar Yard", title="Hand"),
            prop("j7", "sources/cedar.txt", "Hand again", "hired a hand in April",
                 employer="Cedar Yard", title="Hand"),
        ])
        code, out, err = self.add()
        self.assertEqual(code, 1, "the dry run should exit 1 for its four refused lines")
        self.same((out, err), (self.line("TAKEN", 2, TAKEN_DETAILS)
                               + self.line("TAKEN", 3, TAKEN_OTHER)
                               + self.line("ADD", 4, NEW3)
                               + self.line("TAKEN", 5, TAKEN_EARLIER_DETAILS)
                               + self.line("ADD", 6, NEW3)
                               + self.line("TAKEN", 7, TAKEN_EARLIER_ID)
                               + "nothing written: 2 to add, 0 held, 4 refused; run again with "
                                 "--yes to add\n", ""))

    def test_answers_and_both_unchecked_forms(self):
        with open(self.path("sources/binary.txt"), "wb") as handle:
            handle.write(b"\xff\xfe bad bytes here\n")
        self.proposals([
            prop("j1", "sources/answers/q1.txt", "Answered the question",
                 "Answer text here, in words"),
            prop("j1", "notes/copy.txt", "Copied the notice", "copy quote with words"),
            prop("j1", "sources/binary.txt", "Read the bad file", "bad bytes here"),
            JOB_ONE,
        ])
        code, out, err = self.add()
        self.assertEqual(code, 1, "the dry run should exit 1 for its three refused lines")
        self.same(err, "")
        lines = out.splitlines(True)
        self.same(lines[0], self.line("ANSWERS", 2, ANSWERS))
        self.same(lines[1], self.line("UNCHECKED", 3, NOT_A_SOURCE))
        self.holds("UNCHECKED proposals.csv:4  source unreadable (", lines[2])
        self.same(lines[3], self.line("HAVE", 5, HELD))
        self.same(lines[4], "nothing written: 0 to add, 1 held, 3 refused\n")
        self.same(len(lines), 5)

    def test_noquote_phrases_for_missing_short_and_cut_quotes(self):
        self.proposals([
            prop("j1", "sources/offer-letter.txt", "Never hired anyone",
                 "Quillmark never hired anyone"),
            prop("j1", "sources/offer-letter.txt", "Two words only", "Quillmark Foods"),
            prop("j1", "sources/offer-letter.txt", "Cut words", "oin Quillmark Foods as an"),
        ])
        code, out, err = self.add()
        self.assertEqual(code, 1, "the dry run should exit 1 for its three refused lines")
        self.same((out, err), (self.line("NOQUOTE", 2, NOT_IN) + self.line("NOQUOTE", 3, SHORT)
                               + self.line("NOQUOTE", 4, SHORT)
                               + "nothing written: 0 to add, 0 held, 3 refused\n", ""))

    def test_have_has_both_phrases(self):
        self.proposals([
            JOB_ONE,
            prop("j4", "sources/review.txt", "Closed the stock count early",
                 "closed the stock count two days early", employer="Larkspur Books",
                 title="Stock Clerk"),
            prop("j4", "sources/review.txt", "Closed the stock count early",
                 "closed the stock count two days early", employer="Larkspur Books",
                 title="Stock Clerk"),
        ])
        code, out, err = self.add()
        self.assertEqual(code, 0, "a dry run with nothing refused should exit 0")
        self.same((out, err), (self.line("HAVE", 2, HELD) + self.line("ADD", 3, NEW3)
                               + self.line("HAVE", 4, HELD_EARLIER)
                               + "nothing written: 1 to add, 2 held, 0 refused; run again with "
                                 "--yes to add\n", ""))

    def test_closing_lines(self):
        # Nothing to add, one refused line: no "run again" tail in the dry run.
        self.proposals([JOB_ONE, PROMOTED])
        before = self.snapshot()
        code, out, err = self.add()
        self.assertEqual(code, 1, "the dry run should exit 1 for its refused line")
        self.same((out, err), (self.line("HAVE", 2, HELD) + self.line("NOQUOTE", 3, NOT_IN)
                               + "nothing written: 0 to add, 1 held, 1 refused\n", ""))
        # With --yes and only refused and held lines: the zero counts, and no grade line.
        code, out, err = self.add("--yes")
        self.assertEqual(code, 1, "the --yes run should exit 1 for its refused line")
        self.same((out, err), (self.line("NOQUOTE", 3, NOT_IN)
                               + "added 0 jobs, 0 sources, 0 facts; refused 1\n", ""))
        self.same(self.snapshot(), before)
        # Two new lines: the plural forms, and exit 0 with nothing refused.
        self.proposals([JOB_TWO, prop("j5", "sources/fresh.txt", "Opened the lantern shop",
                                      "The lantern shop opened in May",
                                      employer="Lantern Works", title="Shop Clerk")])
        code, out, err = self.add("--yes")
        self.assertEqual(code, 0, "a --yes run with nothing refused should exit 0")
        self.same((out, err), ("added 2 jobs, 2 sources, 2 facts; refused 0\n" + GRADE + "\n",
                               ""))

    def test_dead_inputs_exit_2_and_change_nothing(self):
        # A facts table that is missing.
        self.proposals([JOB_TWO])
        os.remove(self.path("record/facts.csv"))
        before = self.snapshot()
        code, out, err = self.add()
        self.assertEqual(code, 2, "a missing table should exit 2")
        self.same((out, err), ("DEAD  the facts table cannot be used: file missing\n", ""))
        self.same(self.snapshot(), before)

        # A facts table with no grade column.
        self.stock()
        self.table("record/facts.csv", [[c for c in FACTS if c != "grade"],
                                        [v for c, v in zip(FACTS, F1_ROW) if c != "grade"]])
        before = self.snapshot()
        code, out, err = self.add()
        self.assertEqual(code, 2, "a missing column should exit 2")
        self.same((out, err), ("DEAD  the facts table: no column grade\n", ""))
        self.same(self.snapshot(), before)

        # A facts table with no quote column: a cannot-run line on standard error.
        self.stock()
        self.table("record/facts.csv", [[c for c in FACTS if c != "quote"],
                                        [v for c, v in zip(FACTS, F1_ROW) if c != "quote"]])
        before = self.snapshot()
        code, out, err = self.add()
        self.assertEqual(code, 2, "a facts table with no quote column should exit 2")
        self.same((out, err), ("", "cannot run: the facts table has no quote column; add an "
                               "empty column named quote, with a cell in every row, and run "
                               "again\n"))
        self.same(self.snapshot(), before)

        # A facts row with one cell too many.
        self.stock()
        self.table("record/facts.csv", [FACTS, F1_ROW + ["extra"]])
        before = self.snapshot()
        code, out, err = self.add()
        self.assertEqual(code, 2, "a ragged row should exit 2")
        self.same((out, err), ("DEAD  the facts table: a row has more or fewer cells than the "
                               "header\n", ""))
        self.same(self.snapshot(), before)

        # A proposals header that is not the twelve names.
        self.stock()
        self.table("proposals.csv", [PROPOSAL[:-1] + ["quotes"], JOB_TWO])
        before = self.snapshot()
        code, out, err = self.add()
        self.assertEqual(code, 2, "a wrong proposals header should exit 2")
        self.same((out, err), ("DEAD  the proposals table: its header is not job, employer, "
                               "title, start, end, source, maker, source-date, kind, statement, "
                               "fact-date, quote\n", ""))
        self.same(self.snapshot(), before)

        # A proposals file with no rows.
        self.table("proposals.csv", [PROPOSAL])
        code, out, err = self.add()
        self.assertEqual(code, 2, "no proposal rows should exit 2")
        self.same((out, err), ("DEAD  no proposal rows\n", ""))

        # Lines judged, but no source opened: the result lines, then the DEAD line.
        self.proposals([["j1", "Quillmark Foods"]])
        code, out, err = self.add()
        self.assertEqual(code, 2, "no source opened should exit 2")
        self.same((out, err), (self.line("BADROW", 2, BADROW)
                               + "DEAD  no source was opened\n", ""))
        self.same(self.snapshot(), before)

    def test_command_line_refusals_and_help(self):
        self.proposals([JOB_TWO])
        code, out, err = self.cli("add")
        self.assertEqual(code, 2, "no PROPOSALS should exit 2")
        self.same((out, err), ("", "cannot run: gather add takes one PROPOSALS file\n"))

        code, out, err = self.cli("add", "proposals.csv", "other.csv")
        self.assertEqual(code, 2, "two PROPOSALS should exit 2")
        self.same((out, err), ("", "cannot run: gather add takes one PROPOSALS file\n"))

        code, out, err = self.cli("add", "proposals.csv", "--foo")
        self.assertEqual(code, 2, "an unknown option should exit 2")
        self.same((out, err), ("", "cannot run: unknown option --foo\n"))

        code, out, err = self.cli("add", "proposals.csv", "--yes=1")
        self.assertEqual(code, 2, "--yes with a value should exit 2")
        self.same((out, err), ("", "cannot run: --yes takes no value\n"))

        code, out, err = self.cli("add", "proposals.csv", "--yes", "--yes")
        self.assertEqual(code, 2, "--yes given twice should exit 2")
        self.same((out, err), ("", "cannot run: --yes given twice\n"))

        code, out, err = self.cli()
        self.assertEqual(code, 2, "gather with no subcommand should exit 2")
        self.same((out, err), ("", "cannot run: gather needs a subcommand: inventory, mine, "
                               "evidence, authors, fleet or add\n"))

        code, out, err = self.cli("add", "--help")
        self.assertEqual(code, 0, "gather add --help should exit 0")
        self.holds("track-record gather add PROPOSALS [--yes]", out)
        self.holds("add jobs, sources and facts your app proposes", out)
        self.same(err, "")

        # No config set up: the folder is empty, so the run names the fix.
        with empty_environment():
            code, out, err = run_cli(["gather", "add", "proposals.csv"], cwd=self.folder)
        self.assertEqual(code, 2, "no record folder set up should exit 2")
        self.same((out, err[:len("cannot run: no record folder is set up; ")]),
                  ("", "cannot run: no record folder is set up; "))

    def test_a_statement_starting_with_equals_is_guarded_and_held_next_run(self):
        self.proposals([prop("j3", "sources/fresh.txt", "'=Opened the lantern shop",
                             "The lantern shop opened in May", employer="Lantern Works",
                             title="Shop Clerk")])
        code, out, err = self.add("--yes")
        self.assertEqual(code, 0, "the --yes run should exit 0")
        self.same((out, err), ("added 1 job, 1 source, 1 fact; refused 0\n" + GRADE + "\n", ""))
        # The cell is written with one guard apostrophe in front of the equals sign.
        self.same(self.grid("record/facts.csv")[2][2], "'=Opened the lantern shop")
        code, out, err = self.add()
        self.assertEqual(code, 0, "the next run should exit 0")
        self.same((out, err), (NOTHING, ""))

    def test_a_double_apostrophe_is_written_one_taken_off_and_held_next_run(self):
        self.proposals([prop("j3", "sources/fresh.txt", "''=x",
                             "The lantern shop opened in May", employer="Lantern Works",
                             title="Shop Clerk")])
        code, out, err = self.add("--yes")
        self.assertEqual(code, 0, "the --yes run should exit 0")
        # The proposal's value is "'=x"; the guard of the writer makes the cell "''=x".
        self.same(self.grid("record/facts.csv")[2][2], "''=x")
        code, out, err = self.add()
        self.assertEqual(code, 0, "the next run should exit 0")
        self.same((out, err), (NOTHING, ""))

    def test_a_linked_facts_table_stays_a_link_and_its_target_gets_the_row(self):
        os.makedirs(self.path(os.path.join("record", "tables")))
        target = self.path(os.path.join("record", "tables", "facts-real.csv"))
        os.replace(self.path("record/facts.csv"), target)
        self.link(target, "record/facts.csv")
        self.proposals([JOB_TWO])
        code, out, err = self.add("--yes")
        self.assertEqual(code, 0, "the --yes run should exit 0")
        self.same(os.path.islink(self.path("record/facts.csv")), True)
        self.same(self.grid("record/tables/facts-real.csv")[2][0], "f2")

    def test_a_refusing_record_folder_check_writes_nothing(self):
        self.proposals([JOB_TWO])
        before = self.snapshot()
        with mock.patch.object(write_guard, "recheck",
                               side_effect=write_guard.Refusal(1, "x")):
            code, out, err = self.add("--yes")
        self.assertEqual(code, 2, "a refused check should exit 2")
        self.same((out, err), ("", "cannot run: cannot write the jobs table: the record folder "
                               "check refused it (run track-record setup --show); nothing was "
                               "changed\n"))
        self.same(self.snapshot(), before)

    def test_a_failed_first_write_changes_nothing(self):
        self.proposals([JOB_TWO])
        before = self.snapshot()
        with mock.patch.object(storage, "write_new_or_replace", side_effect=OSError("x")):
            code, out, err = self.add("--yes")
        self.assertEqual(code, 2, "a failed first write should exit 2")
        self.same((out, err), ("", "cannot run: cannot write the jobs table; nothing was "
                               "changed\n"))
        self.same(self.snapshot(), before)

    def test_a_failed_third_write_is_run_again_and_adds_what_is_left(self):
        today = datetime.date.today().isoformat()
        self.proposals([JOB_TWO])
        real = storage.write_new_or_replace
        calls = []

        def third_fails(path, data, **kwargs):
            calls.append(path)
            if len(calls) == 3:
                raise OSError("x")
            return real(path, data, **kwargs)

        with mock.patch.object(storage, "write_new_or_replace", new=third_fails):
            code, out, err = self.add("--yes")
        self.assertEqual(code, 2, "a failed third write should exit 2")
        self.same((out, err), ("", "cannot run: cannot write the facts table; rows already "
                               "added to the tables before it stay; run again\n"))
        self.same(len(self.grid("record/jobs.csv")), 3)
        self.same(len(self.grid("record/sources.csv")), 3)
        self.same(len(self.grid("record/facts.csv")), 2)

        code, out, err = self.add("--yes")
        self.assertEqual(code, 0, "the run again should exit 0")
        self.same((out, err), ("added 0 jobs, 0 sources, 1 fact; refused 0\n" + GRADE + "\n",
                               ""))
        self.same(self.grid("record/jobs.csv")[2],
                  ["j2", "Larkspur Books", "Stock Clerk", "2024", "2025"])
        self.same(self.grid("record/facts.csv")[2][0], "f2")
        self.same(self.grid("record/facts.csv")[2][6], today)
        self.same(len(self.grid("record/jobs.csv")), 3)

    def test_a_table_that_changes_during_the_run_stops_it(self):
        self.proposals([JOB_TWO])
        before = self.snapshot()
        appended = b"j9,Other Co,Clerk,2020,2021\r\n"
        calls = []

        def tamper(*args, **kwargs):
            calls.append(args)
            if len(calls) == 1:
                with open(self.path("record/jobs.csv"), "ab") as handle:
                    handle.write(appended)

        with mock.patch.object(write_guard, "recheck", side_effect=tamper):
            code, out, err = self.add("--yes")
        self.assertEqual(code, 2, "a table that changed during the run should exit 2")
        self.same((out, err), ("", "cannot run: the jobs table changed during the run; nothing "
                               "was changed\n"))
        self.same(self.read_bytes("record/jobs.csv"), before["jobs"] + appended)
        self.same(self.read_bytes("record/sources.csv"), before["sources"])
        self.same(self.read_bytes("record/facts.csv"), before["facts"])


if __name__ == "__main__":
    unittest.main()
