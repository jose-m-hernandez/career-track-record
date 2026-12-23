"""An approval record that names a column twice is refused (claims.md R9.1, approve.md R5.1).
All data is invented. Assertions follow the hygiene rule (ci/hygiene.py): a boolean and a fixed
message."""

import os
import sys
import unittest
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

from career_track_record import claims, tables  # noqa: E402
from tests.test_storage import PAGE, StorageCase  # noqa: E402

SENTENCE = "Counted 900 shelves each week."
SOURCE = "sources/cv.txt"
KEY = claims.record_key(claims.prepare(SENTENCE), "", "")
HEADER = "date,decision,key,shown"
GOOD = HEADER + "\n2026-01-05,approved,%s,none\n" % KEY
COLUMNS = ("date", "decision", "key", "shown")


def repeated(column, first="approved", second=None):
    """A record with ``column`` named a second time at the end of the header."""
    cells = {"date": "2026-01-05", "decision": first, "key": KEY, "shown": "none"}
    last = cells[column] if second is None else second
    return "%s,%s\n%s,%s\n" % (HEADER, column, ",".join(cells[c] for c in COLUMNS), last)


def line(column, opening="cannot run: "):
    return "%sapprovals.csv has the %s column more than once\n" % (opening, column)


class Case(StorageCase):
    def setUp(self):
        super().setUp()
        self.record = os.path.join(self.dir, "record", "record")
        self.list = os.path.join(self.record, "claims.csv")
        self.approvals = os.path.join(self.record, "approvals.csv")
        self.write("record/record/claims.csv", "%s\napproved,%s,,,,,\n" % (",".join(claims.LIST_COLUMNS), SENTENCE))
        self.page = self.write("page.md", SENTENCE + "\n")

    def put(self, text):
        self.write("record/record/approvals.csv", text)

    def gate(self, flag=True):
        args = ["claims", "--list", self.list, "--control", "shelves"]
        return self.run_cli(*args, *(["--require-approval-record"] if flag else []), self.page)


class Claims(Case):
    def test_a_repeated_record_column_is_refused_and_named(self):
        for column in COLUMNS:
            with self.subTest(column=column):
                self.put(repeated(column))
                self.assertTrue(self.gate() == (2, "", line(column)), "not the refusal")

    def test_a_withdrawal_hidden_by_a_second_decision_column_is_refused(self):
        self.put(repeated("decision", first="withdrawn", second="approved"))
        self.assertTrue(self.gate() == (2, "", line("decision")), "not the refusal")

    def test_equal_repeated_columns_are_refused(self):
        self.put(repeated("key"))
        self.assertTrue(self.gate() == (2, "", line("key")), "not the refusal")
        self.put(GOOD)
        self.assertTrue(self.gate()[0] == 0, "the good record did not pass")

    def test_the_first_of_the_four_is_named_and_names_are_compared_as_in_the_list(self):
        self.put("date,decision,key,shown, shown , key \n")
        self.assertTrue(self.gate() == (2, "", line("key")), "not the first of the four")

    def test_a_repeated_column_of_the_persons_own_still_loads(self):
        self.put(HEADER + ",mine,mine,Decision\n2026-01-05,approved,%s,none,a,b,c\n" % KEY)
        self.assertTrue(self.gate()[0] == 0, "a good file stopped loading")
        self.put(repeated("shown"))
        self.assertTrue(self.gate()[0] == 2, "the repeat of a read column passed")

    def test_the_column_is_named_before_a_bad_row(self):
        self.put(repeated("decision") + "only,two\n")
        self.assertTrue(self.gate() == (2, "", line("decision")), "the repeat was not named")

    def test_claims_without_the_record_flag_ignores_the_header(self):
        self.put(repeated("decision"))
        self.assertTrue(self.gate(flag=False)[0] == 0, "the record was read without the flag")
        self.assertTrue(self.gate()[0] == 2, "the record was not read with the flag")


class Approve(Case):
    def test_approve_yes_no_and_withdraw_write_nothing(self):
        self.write("record/sources/cv.txt", "Stocked 40 aisles each night.\n"
                                            "Trained two new clerks in receiving.\n")
        proposals = self.write("record/proposals.txt", "".join(
            "proposed\t%s\t%s\nquote\t%s\n" % (text, SOURCE, text) for text in
            ("Stocked 40 aisles each night.", "Trained two new clerks in receiving.")))
        folder = os.path.join(self.dir, "record")
        self.write("config/config.json", '{"config-version": 1, "record-folder": "%s"}'
                   % folder.replace(os.sep, "/"))
        self.write("record/layout.txt", "layout 1\n")
        self.put(repeated("decision"))
        code, out, _err = self.run_cli("approve", "--proposals", proposals)
        self.assertTrue(code == 0 and "offered #2" in out, "the listing changed")
        shown = out.split()[-1]

        def files():
            return Path(self.list).read_bytes(), Path(self.approvals).read_bytes()

        before = files()
        for args in (("--proposals", proposals, "--shown", shown, "--yes", "1"),
                     ("--proposals", proposals, "--shown", shown, "--no", "2"),
                     ("--withdraw", "1")):
            with self.subTest(args=args[-2]):
                got = self.run_cli("approve", *args)
                self.assertTrue(got == (2, "", line("decision")), "not the refusal")
                self.assertTrue(files() == before, "a file changed")


class Commands(Case):
    def spoiled(self):
        """An application with a saved version, then a record that repeats a column."""
        app = self.started()
        self.put(repeated("decision"))
        return app

    def test_build_change_page_version_and_take_back_name_the_column(self):
        app = self.spoiled()
        page = self.write("resume-in.md", PAGE)
        stopped = line("decision", "Stopped: ")
        for args in (("status", app),
                     ("version", app, "resume", "--from", page, "--change", "a change"),
                     ("take-back", app, page, "--document", "resume"),
                     ("finish", app, "--no-letter"),
                     ("start", "--resume", os.path.join(self.dir, "cv.txt"), "--posting",
                      os.path.join(self.dir, "posting.txt"), "--folder",
                      os.path.join(self.dir, "record"), "--role", "Night Lead")):
            with self.subTest(command=args[0]):
                code, _out, err = self.run_cli(*args)
                self.assertTrue(code == 2 and err.endswith(stopped), "not the stop line")
        got = self.run_cli("find-lines", "--word", "shelves", "--folder",
                           os.path.join(self.dir, "record"))
        self.assertTrue(got == (2, "", line("decision")), "find-lines reworded the reason")
        terms = self.write("terms.tsv", "family\tpattern\nstock\tstock\n")
        os.mkdir(os.path.join(self.dir, "postings"))
        self.write("postings/one.txt", "Stock shelves\n")
        holders = self.write("placeholders.txt", "")
        made = os.path.join(self.dir, "change-page.md")
        got = self.run_cli("change-page", "--list", self.list, "--control", "shelves",
                           "--postings", os.path.join(self.dir, "postings"), "--terms", terms,
                           "--placeholders", holders, "--out", made, self.page)
        self.assertTrue(got == (2, "", line("decision", "cannot run: claims: ")),
                        "change-page reworded the reason")
        self.assertFalse(os.path.exists(made), "a page was written")
        pdf = os.path.join(self.dir, "out.pdf")
        code, out, _err = self.run_cli("build", page, "--out", pdf)
        self.assertTrue(code == 2 and os.path.isfile(pdf), "build did not write and stop")
        self.assertTrue("claims: " + line("decision") in out and "Not passed" in out,
                        "build reworded the reason")

    def test_report_refuses_an_unusable_record(self):
        app = self.started()
        report = os.path.join(app, "report.html")
        self.assertTrue(self.run_cli("report", app, "--html")[0] == 0, "no report to keep")
        earlier = Path(report).read_bytes()
        for label, text, want in (
                ("repeated", repeated("decision"), line("decision")),
                ("bad row", HEADER + "\nonly,two\n", "cannot run: cannot read approvals.csv\n")):
            with self.subTest(label):
                self.put(text)
                try:
                    got = self.run_cli("report", app, "--html")
                except claims.ListError:
                    got = None
                self.assertTrue(got == (2, "", want), "not the refusal line")
                self.assertTrue(Path(report).read_bytes() == earlier, "the page changed")


if __name__ == "__main__":
    unittest.main()
