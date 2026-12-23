"""Tests for ``track-record keyword-count`` (docs/specs/keyword-polish-checks.md, section 2).

One test for each row of the table in section 2.9, named for its row, then tests for rules of
section 2 that no row covers. The fixtures are the spec's own and are invented: Alex Rivera is not
a real person. The command runs in this process through ``cli.main``."""

from contextlib import redirect_stderr, redirect_stdout
import hashlib
from io import StringIO
import os
import tempfile
import unittest
from unittest.mock import patch

from career_track_record import cli, keyword_count

PC = ("Records Clerk, Example County Office\n"
      "You will handle filing and indexing.\n"
      "Payroll support is a plus.\n")
T0 = ("Alex Rivera\n"
      "Summary: Records clerk, six years of filing.\n"
      "Skills: filing, scheduling, front desk\n"
      "- Handled filing for three county offices.\n"
      "- Made a name index.\n")
T1 = T0.replace("Skills: filing,", "Skills: indexing,")
COLUMNS = ("lines", "term", "variants", "value", "initial", "evidence", "skip", "decision",
           "final", "flag", "limit")
JOB_TITLE = {"lines": "1", "value": "other", "skip": "none: the job title"}
FILING = {"lines": "2", "term": "filing", "value": "required", "initial": "3",
          "evidence": "summary, skills, #4", "final": "2", "flag": "cut: skills entry replaced"}
INDEXING = {"lines": "2", "term": "indexing", "value": "required", "initial": "0",
            "evidence": "bullet at line 5",
            "decision": "accept: skills slot, replaces the duplicate", "final": "1"}
PAYROLL = {"lines": "3", "term": "payroll", "value": "distinctive", "initial": "0",
           "skip": "skip: no supporting work", "decision": "decline: no supporting work",
           "final": "0"}
TC = (JOB_TITLE, FILING, INDEXING, PAYROLL)
MET = "Keywords: proof met (3 terms: 2 covered, 1 skipped)"
FRONT_DESK = ("--control", "front desk")


def sha256(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def table(*rows, posting=PC):
    lines = ["posting-sha256: " + sha256(posting), "", "\t".join(COLUMNS)]
    lines += ["\t".join(row.get(name, "") for name in COLUMNS) for row in rows]
    return "\n".join(lines) + "\n"


class CounterCase(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = temp.name

    def path(self, name):
        return os.path.join(self.dir, name)

    def write(self, name, text):
        with open(self.path(name), "w", encoding="utf-8", newline="") as handle:
            handle.write(text)
        return self.path(name)

    def read(self, name):
        with open(self.path(name), encoding="utf-8", newline="") as handle:
            return handle.read()

    def cli(self, *args):
        out, err = StringIO(), StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = cli.main(["keyword-count"] + list(args), {})
        return code, out.getvalue(), err.getvalue()

    def count(self, rows=TC, text=T1, earlier=T0, controls=FRONT_DESK, posting=PC, more=()):
        """Run as K1 does, but for what the row changes."""
        args = [self.write("table.txt", rows if isinstance(rows, str) else table(*rows)),
                "--posting", self.write("posting-clerk.txt", posting),
                "--text", self.write("text.txt", text)]
        if earlier is not None:
            args += ["--earlier", self.write("earlier.txt", earlier)]
        return self.cli(*args, *controls, *more)

    def findings(self, out):
        return [line[len("finding: "):] for line in out.splitlines()
                if line.startswith("finding: ")]

    def row(self, out, term):
        for line in out.splitlines():
            cells = [cell.strip() for cell in line.strip("|").split(" | ")]
            if cells[0] == term:
                return dict(zip(("term", "exact", "equivalent", "total", "status", "where",
                                 "limit", "flag"), cells))
        self.fail("no row for %s in:\n%s" % (term, out))

    def assertMet(self, got):
        code, out, err = got
        self.assertEqual((code, err), (0, ""), out)
        self.assertEqual(self.findings(out), [])
        self.assertEqual(out.splitlines()[-1], MET)

    def assertCannot(self, got, *words):
        code, out, err = got
        self.assertEqual((code, out), (2, ""), err)
        self.assertTrue(err.startswith("cannot run: "), err)
        self.assertEqual(err.count("\n"), 1, err)
        for word in words:
            self.assertIn(word, err)
        return err

    def assertHidden(self, got, name, line, *absent):
        err = self.assertCannot(got, name, "line %d" % line)
        for text in absent:
            self.assertNotIn(text, err)


class Rows(CounterCase):
    """Section 2.9, one test for each row."""

    def test_k1(self):
        got = self.count()
        self.assertMet(got)
        out = got[1]
        self.assertEqual((self.row(out, "filing")["total"], self.row(out, "filing")["where"]),
                         ("2", "2, 4"))
        self.assertEqual((self.row(out, "indexing")["total"],
                          self.row(out, "indexing")["where"]), ("1", "3"))
        self.assertEqual(self.row(out, "payroll")["total"], "0")
        self.assertIn("\ncontrol: front desk: 1\n", out)

    def test_k2(self):
        code, out, err = self.count(text=T0)
        self.assertEqual((code, err), (1, ""))
        self.assertEqual(sorted(self.findings(out)), [
            "filing: final says 2, the text has 3",
            "filing: total 3 is over the limit 2 and the flag says cut",
            "indexing: final says 1, the text has 0",
            "indexing: total 0 and no skip reason, so it is neither covered nor skipped "
            "(3 terms: 1 covered, 1 skipped)"])
        self.assertEqual(out.splitlines()[-1], "Keywords: proof not met (4 findings)")
        self.assertMet(self.count())

    K3 = T1.replace("Handled filing for", "Handled filing and filing for")

    def test_k3_r(self):
        code, out, _err = self.count(text=self.K3)
        self.assertEqual(code, 1)
        self.assertEqual(self.row(out, "filing")["where"], "2, 4, 4")
        self.assertEqual(self.findings(out), [
            "filing: total 3 is over the limit 2 and the flag says cut",
            "filing: final says 2, the text has 3"])

    def test_k3_c(self):
        code, out, _err = self.count(text=self.K3, more=("--repeat-limit", "4"))
        self.assertEqual(code, 1)
        self.assertEqual(self.findings(out), ["filing: final says 2, the text has 3"])
        self.assertEqual(self.row(out, "filing")["limit"], "4")

    def one_term(self, text, final="1", controls=(), **cells):
        """The counter on a one-line posting and a one-row table."""
        row = dict({"lines": "1", "value": "other", "initial": "0", "evidence": "line 1",
                    "final": final}, **cells)
        posting = "Clerk\n"
        return self.count(rows=table(row, posting=posting), text=text, earlier=None,
                          controls=controls, posting=posting)

    def test_k4(self):
        code, out, err = self.one_term("Filings and FILING and profiling.\n", term="filing")
        self.assertEqual((code, err), (0, ""), out)
        self.assertEqual(self.row(out, "filing")["total"], "1")
        code, out, _err = self.one_term("filing\n", term="filing")
        self.assertEqual((code, self.row(out, "filing")["total"]), (0, "1"))

    def test_k5(self):
        text = ("Alex Rivera\nRecords clerk\nSkills: front   desk\nKept the front\n"
                "desk open.\n")
        code, out, err = self.one_term(text, final="2", controls=FRONT_DESK, term="front desk")
        self.assertEqual((code, err), (0, ""), out)
        self.assertIn("\ncontrol: front desk: 2\n", out)
        self.assertEqual(self.row(out, "front desk")["where"], "3, 4")

    def test_k6(self):
        code, out, _err = self.one_term("Records clerk and clerk.\n", final="2",
                                        term="records clerk", variants="clerk")
        self.assertEqual(code, 0, out)
        found = self.row(out, "records clerk")
        self.assertEqual((found["exact"], found["equivalent"], found["total"]), ("1", "1", "2"))
        self.assertNotIn("posting's wording absent", out)

    # The spec's text for K7 has no "front desk", and it gives no --earlier; the control here
    # is a phrase that is on line 4 of it.
    K7 = T1.replace("Skills: indexing, scheduling, front desk", "Skills: scheduling")

    def k7(self, decision):
        return self.count(
            rows=(JOB_TITLE, FILING, dict(INDEXING, variants="name index", decision=decision),
                  PAYROLL), text=self.K7, earlier=None, controls=("--control", "county offices"))

    def test_k7_r(self):
        code, out, _err = self.k7("")
        self.assertEqual(code, 1)
        found = self.row(out, "indexing")
        self.assertEqual((found["exact"], found["equivalent"], found["status"]),
                         ("0", "1", "equivalent"))
        self.assertIn("\nposting's wording absent: indexing (matched: name index)\n", out)
        self.assertEqual(self.findings(out),
                         ["indexing: required, status equivalent, and no decision"])

    def test_k7_c(self):
        code, out, err = self.k7("accept: the posting allows it")
        self.assertEqual((code, err), (0, ""), out)
        self.assertEqual(self.row(out, "indexing")["status"], "equivalent")

    def test_k8_r(self):
        code, out, _err = self.count(rows=(JOB_TITLE, FILING, INDEXING,
                                           dict(PAYROLL, decision="")))
        self.assertEqual(code, 1)
        self.assertEqual(self.findings(out),
                         ["payroll: distinctive, status absent, and no decision"])

    def test_k8_c(self):
        self.assertMet(self.count())

    def test_k9_r(self):
        code, out, _err = self.count(rows=(JOB_TITLE, FILING, INDEXING))
        self.assertEqual(code, 1)
        self.assertEqual(self.findings(out), ["posting line 3 is not accounted for"])
        self.assertNotIn("payroll", out)

    def test_k9_c(self):
        self.assertMet(self.count())

    def test_k10(self):
        code, out, _err = self.count(rows=(JOB_TITLE, FILING, INDEXING, dict(PAYROLL, skip="")))
        self.assertEqual(code, 1)
        self.assertEqual(self.findings(out), [
            "payroll: total 0 and no skip reason, so it is neither covered nor skipped "
            "(3 terms: 2 covered, 0 skipped)"])

    def test_k11_r(self):
        got = self.count(rows=table(*TC, posting="Another posting\n"))
        self.assertEqual(self.assertCannot(got),
                         "cannot run: table does not match the posting\n")

    def test_k11_c(self):
        self.assertMet(self.count())

    def test_k12_r(self):
        self.assertCannot(self.count(controls=()), "counts 0", "--control")

    def test_k12_c(self):
        self.assertMet(self.count())

    def test_k13_r(self):
        self.assertCannot(self.count(controls=("--control", "night shift")),
                          "--control phrase 1 is not in the text file")

    def test_k13_c(self):
        self.assertMet(self.count())

    def test_k14_r(self):
        self.assertCannot(self.count(text=T1 + "<!-- payroll -->\n"), "a hidden comment",
                          "line 6")

    def test_k14_c(self):
        code, out, err = self.count(text=T1 + "Payroll clerk for two years.\n")
        self.assertEqual((code, err), (1, ""))
        self.assertEqual(self.row(out, "payroll")["total"], "1")
        self.assertEqual(self.findings(out), [
            "payroll: total 1 and a skip cell, so it is neither covered nor skipped "
            "(3 terms: 2 covered, 0 skipped)",
            "payroll: final says 0, the text has 1"])

    def test_k15_r(self):
        out_path = self.write("keywords-v1.txt", "kept\n")
        self.assertCannot(self.count(more=("--out", out_path)), "never overwritten")
        self.assertEqual(self.read("keywords-v1.txt"), "kept\n")

    def test_k15_c(self):
        got = self.count(more=("--out", self.path("keywords-v2.txt")))
        self.assertMet(got)
        self.assertEqual(self.read("keywords-v2.txt"), got[1])
        self.assertTrue(got[1].endswith(MET + "\n"))

    def test_k16(self):
        got = self.count(rows=TC + (FILING,))
        self.assertEqual(self.assertCannot(got), "cannot run: term on two rows: filing\n")
        self.assertMet(self.count())

    def test_k17_r(self):
        text = T1.replace("indexing", "index\u200bing")
        self.assertHidden(self.count(text=text), "text.txt", 3, "\u200b", "index", "200b")

    def test_k17_c(self):
        self.assertMet(self.count())

    def test_k18_r(self):
        rows = table(*TC).replace("\tindexing\t", "\tindex\u00ading\t")
        self.assertHidden(self.count(rows=rows), "table.txt", 6, "\u00ad", "index")

    def test_k18_c(self):
        self.assertMet(self.count())

    def test_k19_r(self):
        got = self.count(controls=("--control", "front\u202e desk"))
        err = self.assertCannot(got, "--control phrase 1 holds a hidden or control character")
        self.assertNotIn("front", err)
        self.assertNotIn("\u202e", err)

    def test_k19_c(self):
        self.assertMet(self.count())

    def test_k20_r(self):
        got = self.count(text=T1.replace("name index", "name index\x00"))
        self.assertHidden(got, "text.txt", 5, "\x00", "index")

    def test_k20_c(self):
        self.assertMet(self.count())

    def test_k21_r(self):
        got = self.count(text="\ufeff" + T1)
        self.assertHidden(got, "text.txt", 1, "\ufeff", "Alex")
        self.assertIn("re-save the file", got[2])

    def test_k21_c(self):
        self.assertMet(self.count())


class Rules(CounterCase):
    """Rules of section 2 that no row covers."""

    def test_help_reads_no_file_and_exits_0(self):
        code, out, err = self.cli("--help")
        self.assertEqual((code, err), (0, ""))
        self.assertTrue(out.startswith("usage: track-record keyword-count TABLE "))
        self.assertEqual(self.cli("missing.txt", "--posting", "-h")[0], 0)

    def test_usage_errors_exit_2_with_one_line(self):
        for args, word in (((), "TABLE"), (("a", "b"), "TABLE"), (("a",), "--posting"),
                           (("a", "--posting", "b"), "--text"),
                           (("a", "--postings", "b"), "unknown option --postings"),
                           (("a", "--posting", "b", "--posting", "c"), "given twice"),
                           (("a", "--text"), "needs a value")):
            with self.subTest(args):
                self.assertCannot(self.cli(*args), word)

    def test_a_missing_file_and_a_file_that_is_not_utf_8_are_refused(self):
        self.count()
        with open(self.path("bad.txt"), "wb") as handle:
            handle.write(b"Records clerk \xff\n")
        good = {"table": "table.txt", "--posting": "posting-clerk.txt", "--text": "text.txt",
                "--earlier": "earlier.txt"}
        for name in good:
            for bad in ("missing.txt", "bad.txt"):
                with self.subTest(name=name, bad=bad):
                    files = dict(good, **{name: bad})
                    args = [self.path(files.pop("table"))]
                    for option, value in files.items():
                        args += [option, self.path(value)]
                    self.assertCannot(self.cli(*args, *FRONT_DESK), bad)

    def test_a_table_with_a_column_missing_twice_or_out_of_place_is_refused(self):
        whole = table(*TC)
        header = "\t".join(COLUMNS)
        for changed, word in ((header.replace("\tflag", ""), "lacks the column flag"),
                              (header.replace("\tflag", "\tfinal"), "column"),
                              (header.replace("\tlimit", "\tlimit\tnote"), "in this order"),
                              ("term\tlines" + header[len("lines\tterm"):], "in this order")):
            with self.subTest(changed):
                self.assertCannot(self.count(rows=whole.replace(header, changed)), word)
        self.assertCannot(self.count(rows=whole.split("\n", 2)[2]), "posting-sha256")

    def test_a_comma_separated_table_is_told_it_must_be_tab_separated(self):
        whole = table(*TC)
        first = whole.split("\n", 1)[0]
        for name, rows in (
                ("commas in the header and rows", whole.replace("\t", ",")),
                ("saved as CSV, first line padded",
                 whole.replace("\t", ",").replace(first, first + "," * 10, 1))):
            with self.subTest(name):
                self.assertCannot(self.count(rows=rows), "tab-separated")
        missing = whole.replace("\t".join(COLUMNS), "\t".join(COLUMNS[:-1]))
        err = self.assertCannot(self.count(rows=missing), "lacks the column limit")
        self.assertNotIn("tab-separated", err)

    def test_a_row_with_more_cells_than_columns_is_refused_and_a_short_one_is_read(self):
        whole = table(*TC)
        self.assertCannot(self.count(rows=whole.replace("replaced\t\n", "replaced\t\t9\n")),
                          "table line 5 has 12 cells")
        self.assertMet(self.count(rows=whole.replace("replaced\t\n", "replaced\n")))

    def test_the_longest_string_that_matches_at_a_place_is_the_one_counted(self):
        folded = keyword_count.fold("Project management, then a project.")
        got = keyword_count.count(folded, "project", ["project management"])
        self.assertEqual((got.exact, got.equivalent, got.total), (1, 1, 2))

    def test_a_cell_that_breaks_its_form_is_refused_by_its_line(self):
        for name, cell in (("lines", "2-3"), ("lines", ""), ("lines", "4"), ("lines", "0"),
                           ("value", "nice"), ("initial", "x"), ("final", ""), ("final", "-1"),
                           ("limit", "two"), ("skip", "no work"), ("skip", "none: a title"),
                           ("decision", "yes"), ("flag", "drop: it")):
            with self.subTest(name=name, cell=cell):
                self.assertCannot(self.count(rows=(JOB_TITLE, dict(FILING, **{name: cell}),
                                                   INDEXING, PAYROLL)), "table line 5")

    def test_a_reason_that_is_missing_is_a_finding(self):
        for row, name, cell, word in (
                (PAYROLL, "skip", "skip:", "neither covered nor skipped"),
                (PAYROLL, "decision", "decline:", "the decision gives no reason"),
                (JOB_TITLE, "skip", "none:", "posting line 1 is not accounted for"),
                (JOB_TITLE, "skip", "", "posting line 1 is not accounted for"),
                (INDEXING, "evidence", "", "its evidence cell is empty")):
            with self.subTest(name=name, cell=cell):
                rows = tuple(dict(row, **{name: cell}) if item is row else item for item in TC)
                code, out, _err = self.count(rows=rows)
                self.assertEqual((code, len(self.findings(out))), (1, 1), out)
                self.assertIn(word, self.findings(out)[0])

    def test_a_term_over_its_limit_needs_a_keep_or_cut_reason(self):
        text = Rows.K3
        for flag, limit, finding in (("", "", "and no flag explains it"),
                                     ("keep:", "", "and the flag gives no reason"),
                                     ("keep: three posts", "", None), ("", "3", None)):
            with self.subTest(flag=flag, limit=limit):
                filing = dict(FILING, final="3", flag=flag, limit=limit)
                code, out, _err = self.count(rows=(JOB_TITLE, filing, INDEXING, PAYROLL),
                                             text=text)
                self.assertEqual(code, 0 if finding is None else 1, out)
                self.assertEqual(len(self.findings(out)), 0 if finding is None else 1)
                self.assertIn(finding or MET, out)

    def test_the_repeat_limit_is_a_whole_number_of_at_least_1(self):
        for value in ("0", "-1", "two", "1.5", ""):
            with self.subTest(value):
                self.assertCannot(self.count(more=("--repeat-limit=" + value,)),
                                  "--repeat-limit")

    def test_the_initial_column_is_checked_only_with_earlier(self):
        rows = (JOB_TITLE, dict(FILING, initial="9"), INDEXING, PAYROLL)
        code, out, _err = self.count(rows=rows)
        self.assertEqual((code, self.findings(out)),
                         (1, ["filing: initial says 9, the earlier text has 3"]))
        code, out, _err = self.count(rows=rows, earlier=None)
        self.assertEqual(code, 0)
        self.assertEqual(out.splitlines()[-2:],
                         ["initial counts: not checked (no --earlier)", MET])

    def test_an_empty_text_and_an_html_tag_are_refused(self):
        self.assertCannot(self.count(text=" \n\t\n"), "no text")
        for tag in ("<span style='display:none'>payroll</span>", "<br/>", "</p>",
                    "<p title=\"<\">"):
            with self.subTest(tag):
                self.assertCannot(self.count(text=T1 + tag + "\n"), "an HTML tag", "line 6")
        self.assertCannot(self.count(earlier=T0 + "<!-- filing -->\n"), "earlier.txt line 6")
        self.assertMet(self.count(text=T1 + "Fewer than <3 errors, <alex@example.com>\n"))

    def test_a_carriage_return_counts_only_before_a_line_feed(self):
        crlf = self.count(text=T1.replace("\n", "\r\n"))
        self.assertMet(crlf)
        self.assertEqual(crlf[1], self.count()[1])
        for name, more in (("text.txt", {"text": T1.replace("filing for", "filing\rfor")}),
                           ("earlier.txt", {"earlier": T0.replace("filing for", "filing\rfor")})):
            with self.subTest(name):
                self.assertHidden(self.count(**more), name, 4, "filing", "\r")

    def test_only_a_line_feed_ends_a_line_and_only_four_characters_are_white_space(self):
        text = "Alex\u2028Rivera\u2029\nfront\u00a0desk, front desk\n"
        code, out, _err = self.count(rows=table(
            {"lines": "1", "term": "front desk", "value": "other", "initial": "0",
             "evidence": "x", "final": "1"}, posting="Clerk\n"), posting="Clerk\n", text=text,
            earlier=None, controls=())
        self.assertEqual((code, self.row(out, "front desk")["where"]), (0, "2"), out)

    def test_a_headed_postings_six_header_lines_need_no_row(self):
        header = ("source_url: https://example.com/jobs/clerk\napi_endpoint: x\n"
                  "fetched_at: 2026-01-15T09:00:00Z\nhttp_status: 200\nsha256: x\nbytes: 1\n")
        moved = [dict(row, lines=str(int(row["lines"]) + 6)) for row in TC]
        self.assertMet(self.count(rows=table(*moved, posting=header + PC), posting=header + PC))
        # A header that is not whole hides nothing: every line of it needs a row.
        broken = header.replace("bytes:", "size:") + PC
        code, out, _err = self.count(rows=table(*moved, posting=broken), posting=broken)
        self.assertEqual((code, len(self.findings(out))), (1, 6), out)
        cut = header.split("\n")[0] + "\n"
        code, out, _err = self.count(rows=table(posting=cut), posting=cut)
        self.assertEqual((code, self.findings(out)),
                         (1, ["posting line 1 is not accounted for"]))

    HEADER = ("source_url: https://example.com/jobs/clerk\napi_endpoint: x\n"
              "fetched_at: 2026-01-15T09:00:00Z\nhttp_status: 200\nsha256: x\nbytes: 1\n")

    def test_a_posting_with_no_text_is_refused(self):
        for posting in ("", " \t\n\n"):
            with self.subTest(posting):
                self.assertCannot(self.count(rows=table(posting=posting), posting=posting),
                                  "the posting has no text")
        self.assertMet(self.count())

    def test_a_headed_posting_with_a_blank_body_is_refused(self):
        rows = [{"lines": str(number), "value": "other", "skip": "none: the header"}
                for number in range(1, 7)]
        for posting in (self.HEADER, self.HEADER + "\n \t\n"):
            with self.subTest(posting[len(self.HEADER):]):
                self.assertCannot(self.count(rows=table(*rows, posting=posting),
                                             posting=posting), "the posting has no text")
        posting = self.HEADER + "Clerk\n"
        code, out, err = self.count(
            rows=table({"lines": "7", "value": "other", "skip": "none: the job title"},
                       posting=posting), posting=posting)
        self.assertEqual((code, err), (0, ""), out)

    def test_a_headed_postings_control_line_is_not_its_text(self):
        header = [{"lines": str(number), "value": "other", "skip": "none: the header"}
                  for number in range(1, 7)]
        control = {"lines": "7", "value": "other", "skip": "none: metadata"}
        for posting in (self.HEADER + "control: clerk\n", self.HEADER + "control: clerk\n\n"):
            with self.subTest(posting[len(self.HEADER):]):
                self.assertCannot(self.count(rows=table(*header, control, posting=posting),
                                             posting=posting), "the posting has no text")
        # With a body line it runs as before, and line 7 still needs its row.
        posting = self.HEADER + "control: clerk\n\nClerk\n"
        body = {"lines": "9", "value": "other", "skip": "none: the job title"}
        code, out, err = self.count(rows=table(control, body, posting=posting), posting=posting)
        self.assertEqual((code, err), (0, ""), out)
        code, out, _err = self.count(rows=table(body, posting=posting), posting=posting)
        self.assertEqual((code, self.findings(out)),
                         (1, ["posting line 7 is not accounted for"]))
        # With no header the same words are a posting line like any other.
        posting = "control: clerk\n"
        code, out, err = self.count(
            rows=table({"lines": "1", "value": "other", "skip": "none: the job title"},
                       posting=posting), posting=posting)
        self.assertEqual((code, err), (0, ""), out)

    def earlier_count(self, earlier, controls=(), text="filing at the front desk\n"):
        """One term that the current text holds once and ``initial`` says was not there."""
        row = {"lines": "1", "term": "filing", "value": "other", "initial": "0",
               "evidence": "line 1", "final": "1"}
        return self.count(rows=table(row, posting="Clerk\n"), posting="Clerk\n", text=text,
                          earlier=earlier, controls=controls)

    def assertInitialZero(self, got):
        code, out, err = got
        self.assertEqual((code, err), (0, ""), out)
        self.assertNotIn("not checked", out)

    def test_a_blank_earlier_text_is_refused(self):
        for earlier in ("", " \n\t\n"):
            with self.subTest(earlier):
                self.assertCannot(self.earlier_count(earlier, FRONT_DESK),
                                  "the earlier text has no text", "earlier.txt")
        self.assertInitialZero(self.earlier_count("clerk at the front desk\n", FRONT_DESK))

    def test_a_zero_in_the_earlier_text_needs_a_control(self):
        self.assertCannot(self.earlier_count("clerk\n"), "counts 0", "--control")
        self.assertInitialZero(self.earlier_count("clerk\n", ("--control", "clerk"),
                                                  text="filing clerk\n"))

    def test_a_zero_in_the_earlier_text_needs_a_control_that_is_in_it(self):
        err = self.assertCannot(self.earlier_count("clerk\n", FRONT_DESK),
                                "--control phrase 1 is not in the earlier text", "earlier.txt")
        self.assertNotIn("front", err)
        # One control of the two is in the earlier text, and that is enough.
        self.assertInitialZero(self.earlier_count(
            "a front clerk\n", FRONT_DESK + ("--control", "front"),
            text="filing at the front desk, front\n"))

    def total(self, text, phrase):
        return keyword_count.count(keyword_count.fold(text), phrase).total

    def test_a_ligature_is_not_its_letters(self):
        for text, phrase in (("\ufb01ling", "filing"), ("filing", "\ufb01ling"),
                             ("sta\ufb00", "staff"), ("\ufb06ock", "stock")):
            with self.subTest(text=ascii(text), phrase=ascii(phrase)):
                self.assertEqual(self.total(text, phrase), 0)
        self.assertEqual(self.total("\ufb01ling", "\ufb01ling"), 1)
        self.assertEqual(self.total("\ufb01ling FILING", "filing"), 1)

    def test_a_ligature_in_the_text_is_not_counted_as_the_term(self):
        code, out, _err = Rows.one_term(self, "\ufb01ling clerk\n", term="filing",
                                        controls=("--control", "clerk"))
        self.assertEqual(code, 1, out)
        self.assertIn("filing: final says 1, the text has 0", self.findings(out))
        self.assertEqual(Rows.one_term(self, "filing clerk\n", term="filing",
                                       controls=("--control", "clerk"))[0], 0)

    def test_a_sharp_s_and_a_dotted_capital_i_fold_as_before(self):
        for text, phrase, total in (("STRASSE", "stra\u00dfe", 1), ("stra\u00dfe", "strasse", 1),
                                    ("STRA\u1e9eE", "stra\u00dfe", 1),
                                    ("\u0130zmir", "\u0130zmir", 1),
                                    ("\u0130zmir", "i\u0307zmir", 1),
                                    ("\u0130zmir", "izmir", 0)):
            with self.subTest(text=ascii(text), phrase=ascii(phrase)):
                self.assertEqual(self.total(text, phrase), total)

    def test_a_posting_line_of_white_space_needs_no_row(self):
        posting = PC + " \t\n\n"
        self.assertMet(self.count(rows=table(*TC, posting=posting), posting=posting))

    def test_a_symbol_at_an_edge_has_no_boundary_there(self):
        for phrase, text, total in (("c++", "C++ and c++11", 2), (".net", "asp.net .NET", 2),
                                    ("c", "c++ c# abc", 2), ("full-stack", "full stack", 0),
                                    ("caf\u00e9", "cafe", 0), ("index", "indexing index2", 0)):
            with self.subTest(phrase):
                self.assertEqual(keyword_count.count(keyword_count.fold(text), phrase).total,
                                 total)

    def test_the_flag_column_holds_the_whole_cell_escaped_like_a_term(self):
        filing = dict(FILING, flag="keep: posts | shelves", final="3")
        code, out, _err = self.count(rows=(JOB_TITLE, filing, INDEXING, PAYROLL), text=Rows.K3,
                                     more=("--out", self.path("counts.txt")))
        self.assertEqual(code, 0, out)
        self.assertIn("| filing | 3 | 0 | 3 | exact | 2, 4, 4 | 2 | keep: posts \\| shelves |\n",
                      out)
        self.assertEqual(self.read("counts.txt"), out)
        self.assertEqual(self.row(self.count()[1], "filing")["flag"],
                         "cut: skills entry replaced")

    def test_the_output_holds_no_sentence_and_no_reason_but_a_flags(self):
        code, out, _err = self.count()
        self.assertEqual(code, 0)
        for text in ("Records clerk", "Handled", "supporting work", "duplicate",
                     "summary", sha256(PC), "posting-clerk"):
            with self.subTest(text):
                self.assertNotIn(text, out)

    def test_no_file_is_changed_and_none_is_written_without_out(self):
        self.count()
        self.assertEqual(sorted(os.listdir(self.dir)),
                         ["earlier.txt", "posting-clerk.txt", "table.txt", "text.txt"])
        self.assertEqual((self.read("table.txt"), self.read("text.txt")), (table(*TC), T1))

    def test_no_out_file_is_left_when_the_output_cannot_be_written(self):
        def broken(_text):
            raise cli._OutputError()

        with patch.object(cli, "_out", broken):
            got = self.count(more=("--out", self.path("new.txt")))
        self.assertEqual(self.assertCannot(got), "cannot run: cannot write output\n")
        self.assertFalse(os.path.exists(self.path("new.txt")))


if __name__ == "__main__":
    unittest.main()
