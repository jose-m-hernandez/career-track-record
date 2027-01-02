"""Tests for ``career_track_record.quote_check``. All data here is invented.

Every source and quote below is made up (Example Corp., the Example importer). Files are written
into a temporary folder at run time; no fixture file is used. PDF cases put a small stand-in
``pdftotext`` alone on PATH. Invisible characters, hyphens and curly quotes are written as
escapes, never raw. The timing pins each run in a fresh interpreter with a ten second limit.
"""

import contextlib
import io
import os
import random
import stat
import subprocess
import sys
import unicodedata
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "src")
sys.path.insert(0, SRC)

from career_track_record import barred, quote_check  # noqa: E402
from career_track_record.quote_check import DEAD, FOUND, NOT_FOUND, check_quote  # noqa: E402
from tests.support.workspace import Workspace  # noqa: E402

FOUND_T = (FOUND, "")
NOT_FOUND_T = (NOT_FOUND, "")


def stand_in(directory, body):
    path = os.path.join(directory, "pdftotext")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("#!/bin/sh\n" + body)
    os.chmod(path, os.stat(path).st_mode | stat.S_IXUSR | stat.S_IRUSR)


class QuoteCase(unittest.TestCase):
    def setUp(self):
        self._tmp = Workspace().__enter__()
        self.addCleanup(self._tmp.__exit__, None, None, None)
        self.dir = os.path.join(str(self._tmp.root), "work")
        self.bin = os.path.join(str(self._tmp.root), "bin")
        os.mkdir(self.dir)
        os.mkdir(self.bin)

    def write(self, name, data):
        mode = "wb" if isinstance(data, bytes) else "w"
        kwargs = {} if mode == "wb" else {"encoding": "utf-8", "newline": ""}
        path = os.path.join(self.dir, name)
        with open(path, mode, **kwargs) as handle:
            handle.write(data)
        return path

    def check(self, quote, data, name="source.txt"):
        return check_quote(quote, self.write(name, data))

    def pdf(self, quote, body, name="source.pdf"):
        """Run a PDF check with a stand-in pdftotext alone on PATH."""
        path = self.write(name, b"%PDF-1.4 invented\n")
        stand_in(self.bin, body)
        with mock.patch.dict(os.environ, {"PATH": self.bin}):
            return check_quote(quote, path)

    # ------------------------------------------------------------ A. found

    def test_found_plain(self):
        self.assertEqual(self.check("led a team", "She led a team of six.\n"), FOUND_T)

    def test_found_different_case(self):
        self.assertEqual(self.check("LED A TEAM", "She led a team of six.\n"), FOUND_T)

    def test_found_across_a_line_break(self):
        self.assertEqual(self.check("led a team", "She led\na team of six.\n"), FOUND_T)

    def test_a_line_break_separates_figures_in_single_and_repeated_searches(self):
        quote = "500 net change"
        path = self.write("source.txt", "-1\n500 net change\n")
        self.assertTrue(check_quote(quote, path) == FOUND_T, "separate figure refused")
        self.assertTrue(quote_check.found_in(quote, quote_check.searchable(path)),
                        "cached search joined separate figures")

    def test_found_curly_quotes_against_straight(self):
        source = "He said \u201cthe importer\u2019s speed\u201d was fine.\n"
        self.assertEqual(self.check("\"the importer's speed\"", source), FOUND_T)

    def test_found_special_hyphen_against_plain(self):
        self.assertEqual(self.check("end-to-end", "An end\u2011to\u2011end run.\n"), FOUND_T)

    def test_found_ligature(self):
        self.assertEqual(self.check("final", "The \ufb01nal report.\n"), FOUND_T)

    def test_found_zero_width_space_inside_a_word(self):
        self.assertEqual(self.check("importer", "The impor\u200bter ran.\n"), FOUND_T)

    def test_found_line_end_wrap_joined(self):
        self.assertEqual(
            self.check("cross-functional", "A cross-\nfunctional team.\n"), FOUND_T)

    def test_found_quote_with_final_stop_where_source_continues(self):
        self.assertEqual(
            self.check("Shipped the Example importer.", "Shipped the Example importer, then left.\n"),
            FOUND_T)

    def test_found_at_the_very_start_and_end(self):
        self.assertEqual(self.check("Example Corp", "Example Corp is here"), FOUND_T)
        self.assertEqual(self.check("is here", "Example Corp is here"), FOUND_T)

    def test_found_dot_net_inside_asp_net(self):
        self.assertEqual(self.check(".NET", "We used ASP.NET daily.\n"), FOUND_T)

    def test_found_c_plus_plus_inside_c_plus_plus_11(self):
        self.assertEqual(self.check("C++", "We used C++11.\n"), FOUND_T)

    def test_found_crlf_source(self):
        self.assertEqual(self.check("led a team", b"She led\r\na team.\r\n"), FOUND_T)

    def test_found_source_with_byte_order_mark(self):
        self.assertEqual(self.check("led a team", b"\xef\xbb\xbfled a team of six.\n"), FOUND_T)

    # ------------------------------------------------------- B. not found

    def test_not_found_one_word_changed(self):
        self.assertEqual(self.check("led a crew", "She led a team of six.\n"), NOT_FOUND_T)

    def test_not_found_start_boundary(self):
        self.assertEqual(self.check("led a team", "She misled a team of six.\n"), NOT_FOUND_T)

    def test_not_found_end_boundary(self):
        self.assertEqual(self.check("led a team", "She led a teammate.\n"), NOT_FOUND_T)

    def test_not_found_both_boundaries(self):
        self.assertEqual(self.check("led a team", "She misled a teammate.\n"), NOT_FOUND_T)

    def test_not_found_quote_longer_than_source(self):
        self.assertEqual(
            self.check("led a team of six engineers at Example Corp", "led a team"), NOT_FOUND_T)

    def test_not_found_empty_source(self):
        self.assertEqual(self.check("led a team", ""), NOT_FOUND_T)

    # ---------------------------------------------- B2. combining marks, digits, underscore

    MARK_CASES = (
        ("ab", "ab\u20dd", "ab "),
        ("b", "a b\u0301", "a b "),
        ("\u0915", "\u0915\u093f", "\u0915 "),
        ("\u0e01", "\u0e01\u0e34", "\u0e01 "),
    )

    def test_not_found_when_a_combining_mark_follows(self):
        for quote, marked, _bare in self.MARK_CASES:
            with self.subTest(quote=quote):
                self.assertEqual(self.check(quote, marked), NOT_FOUND_T)

    def test_found_when_the_bare_letters_are_followed_by_a_space(self):
        for quote, _marked, bare in self.MARK_CASES:
            with self.subTest(quote=quote):
                self.assertEqual(self.check(quote, bare), FOUND_T)

    def test_digit_and_underscore_are_word_characters(self):
        self.assertEqual(self.check("v2", "v23"), NOT_FOUND_T)
        self.assertEqual(self.check("foo", "foo_bar"), NOT_FOUND_T)
        self.assertEqual(self.check("foo", "foo-bar"), FOUND_T)

    # ------------------------------------------- B3. the catch-all and the NUL path

    def test_dead_when_an_unexpected_error_is_raised(self):
        path = self.write("source.txt", "She led a team of six.\n")
        with mock.patch.object(quote_check.claims, "_squash", side_effect=RuntimeError):
            self.assertEqual(check_quote("led a team", path), (DEAD, "cannot check"))

    def test_dead_when_the_path_holds_a_nul(self):
        path = os.path.join(self.dir, "a\x00.txt")
        self.assertEqual(check_quote("led a team", path), (DEAD, "cannot read"))

    # ------------------------------------------------------------ C. dead

    def test_dead_empty_quote(self):
        self.assertEqual(self.check("", "led a team"), (DEAD, "no quote"))

    def test_dead_blank_quote(self):
        self.assertEqual(self.check("   \n\t", "led a team"), (DEAD, "no quote"))

    def test_dead_punctuation_only_quote(self):
        self.assertEqual(self.check("...", "led a team..."), (DEAD, "no quote"))

    def test_dead_zero_width_only_quote(self):
        self.assertEqual(self.check("\u200b\u200d", "led a team"), (DEAD, "no quote"))

    def test_dead_none_quote(self):
        self.assertEqual(self.check(None, "led a team"), (DEAD, "no quote"))

    def test_dead_missing_file_and_directory(self):
        missing = os.path.join(self.dir, "nope.txt")
        self.assertEqual(check_quote("led a team", missing), (DEAD, "cannot read"))
        self.assertEqual(check_quote("led a team", self.dir), (DEAD, "cannot read"))

    def test_dead_none_path(self):
        self.assertEqual(check_quote("led a team", None), (DEAD, "cannot read"))

    def test_dead_not_utf_8(self):
        self.assertEqual(self.check("led a team", b"led a team \xff\xfe\n"), (DEAD, "not UTF-8"))

    def test_dead_pdf_without_pdftotext(self):
        path = self.write("source.pdf", b"%PDF-1.4 invented\n")
        with mock.patch.dict(os.environ, {"PATH": self.bin}):
            self.assertEqual(check_quote("led a team", path), (DEAD, "pdftotext not found"))

    def test_dead_pdf_stand_in_exits_one(self):
        self.assertEqual(self.pdf("led a team", "exit 1\n"), (DEAD, "pdftotext failed"))

    def test_dead_pdf_stand_in_exits_zero_but_writes_to_stderr(self):
        # pdftotext can exit 0 after a page it could not read and say so only on standard error.
        body = "printf 'She led a team of six.\\n'; echo 'Syntax Error: invented' >&2\n"
        data = b"%PDF-1.4 invented\n"
        path = self.write("source.pdf", data)
        stand_in(self.bin, body)
        with mock.patch.dict(os.environ, {"PATH": self.bin}):
            self.assertEqual(check_quote("led a team", path, data=data), (DEAD, "pdftotext failed"))
            self.assertEqual(
                quote_check.places("led a team", path, data=data), (None, "pdftotext failed"))

    def test_pdf_stand_in_text_found_and_not_found(self):
        body = "printf 'She led a team of six.\\n'\n"
        self.assertEqual(self.pdf("led a team", body), FOUND_T)
        self.assertEqual(self.pdf("led a crew", body), NOT_FOUND_T)
        self.assertEqual(self.pdf("misled a team", body), NOT_FOUND_T)

    def test_upper_case_pdf_name_goes_through_pdftotext(self):
        body = "printf 'She led a team of six.\\n'\n"
        self.assertEqual(self.pdf("led a team", body, name="SOURCE.PDF"), FOUND_T)

    def test_pdf_path_starting_with_a_dash(self):
        self.write("-dash.pdf", b"%PDF-1.4 invented\n")
        stand_in(self.bin, "printf 'She led a team of six.\\n'\n")
        before = os.getcwd()
        os.chdir(self.dir)
        try:
            with mock.patch.dict(os.environ, {"PATH": self.bin}):
                self.assertEqual(check_quote("led a team", "-dash.pdf"), FOUND_T)
        finally:
            os.chdir(before)

    # ---------------------------------------------------- D. timing pins

    def run_pin(self, setup, expected):
        code = (
            "from career_track_record.quote_check import check_quote\n"
            "import os, sys\n"
            + setup +
            "p = os.path.join(sys.argv[1], 's.txt')\n"
            "open(p, 'w', encoding='utf-8').write(s)\n"
            "r = check_quote(q, p)\n"
            "print(r[0])\n"
        )
        with Workspace() as workspace:
            folder = str(workspace.root)
            try:
                done = subprocess.run(
                    [sys.executable, "-c", code, folder], timeout=10,
                    env=dict(os.environ, PYTHONPATH=SRC), capture_output=True)
            except subprocess.TimeoutExpired:
                self.fail("the search did not finish within 10 seconds")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(done.stdout.decode().strip(), expected)

    def test_timing_one_long_word_run(self):
        self.run_pin("s = 'a' * 2_000_000\nq = 'a' * 10_000\n", NOT_FOUND)

    def test_timing_many_short_words(self):
        self.run_pin("s = 'a ' * 1_000_000\nq = 'a ' * 2_000 + 'b'\n", NOT_FOUND)

    def test_timing_many_medium_runs(self):
        self.run_pin("s = ('ab' * 500 + ' ') * 2_000\nq = 'ab' * 400\n", NOT_FOUND)

    def test_timing_late_match_in_long_source(self):
        self.run_pin(
            "s = 'word ' * 400_000 + 'Example importer'\nq = 'Example importer'\n", FOUND)

    def test_timing_overlapping_occurrences_failing_the_end(self):
        self.run_pin("q = ('-aa' * 6666) + '-a'\ns = '-aa' * 1400000\n", NOT_FOUND)

    def test_timing_overlapping_word_starts_failing_the_end(self):
        self.run_pin("q = ('ab-' * 6666) + 'a'\ns = 'ab-' * 1400000\n", NOT_FOUND)

    # ----------------------------------------------------------- E. quiet

    def test_nothing_is_printed(self):
        out = io.StringIO()
        err = io.StringIO()
        path = self.write("source.txt", "She led a team of six.\n")
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            self.assertEqual(check_quote("led a team", path), FOUND_T)
            self.assertEqual(check_quote("led a crew", path), NOT_FOUND_T)
            self.assertEqual(check_quote("", path), (DEAD, "no quote"))
        self.assertEqual((out.getvalue(), err.getvalue()), ("", ""))

    # ------------------------------------------------------ F. known limits

    # Known limit: pdftotext removes the hyphen of a wrap inside a page, so the quote is not found.
    def test_limit_pdf_wrap_inside_a_page(self):
        self.assertEqual(self.pdf("zebra-word", "printf 'zebraword\\n'\n"), NOT_FOUND_T)

    # Known limit: a word hyphenated by layout keeps its hyphen after the join, so it is not found.
    def test_limit_word_hyphenated_by_layout(self):
        self.assertEqual(self.check("experience", "Her experi-\nence grew.\n"), NOT_FOUND_T)

    # Known limit: Office files are not read; a .docx is bytes that are not UTF-8 text.
    def test_limit_docx_is_not_read(self):
        self.assertEqual(
            self.check("led a team", b"PK\x03\x04\x14\x00\x06\x00\x80\x81", name="source.docx"),
            (DEAD, "not UTF-8"))

    # ------------------------------------------------- G. the number boundary

    def test_number_not_found_inside_a_longer_number(self):
        source = "We shipped Version 2.5 today.\n"
        self.assertEqual(self.check("Version 2.", source), NOT_FOUND_T)
        self.assertEqual(self.check("Version 2", source), NOT_FOUND_T)

    def test_number_found_where_it_stops(self):
        self.assertEqual(
            self.check("Version 2.", "We shipped Version 2. Then we rested.\n"), FOUND_T)
        self.assertEqual(self.check("Version 2", "Version 2."), FOUND_T)
        self.assertEqual(self.check("Version 2", "Version 2.x"), FOUND_T)
        self.assertEqual(self.check("v2", "v23"), NOT_FOUND_T)

    def test_number_full_width_digit_folds_and_is_not_found(self):
        self.assertEqual(self.check("Version ２", "Version 2.5"), NOT_FOUND_T)

    # Known limit: only a full stop is tested after the number, so a comma does not stop the match.
    def test_limit_number_comma_is_not_tested(self):
        self.assertEqual(self.check("Version 2", "Version 2,5"), FOUND_T)

    # Known limit: the rule looks after the quote only, so a number inside a decimal can match.
    def test_limit_number_rule_looks_after_the_quote_only(self):
        self.assertEqual(self.check("2 engineers", "1.2 engineers"), FOUND_T)


class LeadingMinus(unittest.TestCase):
    """A figure without its minus is not a verbatim quote of the figure with it."""

    def found(self, quote, source):
        return quote_check.found_in(quote, quote_check.claims._squash(source))

    def test_the_positive_figure_is_not_found(self):
        for quote, source in (("12% operating margin", "-12% operating margin"),
                              ("12% operating margin", "Results\n-12% operating margin\n"),
                              ("12% churn", "Held (–12% churn) flat"),
                              ("$2M net result", "-$2M net result"),
                              ("2M net result", "-$2M net result"),
                              ("12%", "•-12%"), ("12%", "≤-12%"), ("12%", "→-12%"),
                              ("12M", "$-12M"), ("12M", "-₹12M"), ("12M", "-US$12M"),
                              ("12M", "-€ 12M"), ("US$12M", "-US$12M"), ("€ 12M", "-€ 12M"),
                              ("12%", "− 12%"), ("12%", "-**12%**"), ("12%", "—12%"),
                              ("5%", "-.5%"), ("5%", "-0.5%"), ("5%", "-1,5%"),
                              ("2023 loss", "2024 -2023 loss"),
                              ("20% growth", "10% –20% growth")):
            with self.subTest(quote=quote, source=source):
                self.assertFalse(self.found(quote, source), "the positive figure was found")

    def test_part_of_a_grouped_figure_does_not_drop_its_minus(self):
        for quote, source in (("500 units", "-1’500 units"), ("500 units", "-1'500 units"),
                              ("000 units", "-$1'500'000 units"),
                              ("500 units", "-1" + chr(0x066C) + "500 units"),
                              ("'500 units", "-1'500 units"), ("500** units", "-1 **500** units"),
                              ("500 units", "-**1** 500 units"),
                              ("500 units", "-**1**'500 units")):
            with self.subTest(quote=quote, source=source):
                self.assertFalse(self.found(quote, source), "the positive figure was found")

    def test_an_apostrophe_with_no_minus_before_it_still_matches(self):
        for quote, source in (("500 units", "1’500 units"), ("11 inches", "5'11 inches"),
                              ("20 plan", "FY2019-'20 plan"), ("'20 plan", "FY2019-'20 plan"),
                              ("500 reviews", "rated -2 (500 reviews)"),
                              ("500 units", "**2018 -2020** 500 units")):
            with self.subTest(quote=quote, source=source):
                self.assertTrue(self.found(quote, source), "the quote was not found")

    # Known limit: a range with a space on one side only, "10% –20%", reads as a minus unless
    # both ends are years, and so does the compact bullet "-5 years".
    # Known limit: a currency written only in letters is not seen ("12M" is in "-USD 12M").
    def test_other_dashes_still_match(self):
        for quote, source in (("-12% operating margin", "-12% operating margin"),
                              ("-5 years Python", "-5 years Python"),
                              ("12 reports", "- 12 reports"),
                              ("2023", "2019-2023"),
                              ("2023 led projects", "2019 -2023 led projects"),
                              ("12M", "$10M-$12M"),
                              ("20% growth", "10%-20% growth"),
                              ("2 engineers", "1.2 engineers")):
            with self.subTest(quote=quote, source=source):
                self.assertTrue(self.found(quote, source), "the quote was not found")


def reference_search(q, s):
    """Brute-force oracle for the search: every position, boundary rules written plainly."""
    for p in range(len(s) - len(q) + 1):
        if not s.startswith(q, p):
            continue
        end = p + len(q)
        start_ok = True
        if barred._is_word_char(q[0]):
            start_ok = p == 0 or not barred._is_word_char(s[p - 1])
        end_ok = True
        if barred._is_word_char(q[-1]):
            end_ok = end == len(s) or not barred._is_word_char(s[end])
        if start_ok and end_ok:
            return True
    return False


class SearchParity(unittest.TestCase):
    def test_search_matches_the_brute_force_oracle(self):
        rng = random.Random(20261103)
        alphabet = "ab- ."
        for _ in range(20000):
            s = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 30)))
            if s and rng.random() < 0.5:
                a = rng.randint(0, len(s) - 1)
                q = s[a:a + rng.randint(1, 6)]
            else:
                q = "".join(rng.choice(alphabet) for _ in range(rng.randint(1, 6)))
            if not q:
                continue
            self.assertEqual(
                quote_check._search(q, s), reference_search(q, s), "q=%r s=%r" % (q, s))


class SearchOverlap(unittest.TestCase):
    ROWS = (
        ("ab-ab", "xab-ab-ab", True),
        ("--a----", "--a---a----", True),
        ("aab", "aaab", False),
        ("-aa-", "-aa-aa-", True),
        ("ab-ab", "xab-ab", False),
        ("ab-ab", "ab-aab-ab", False),
        ("aab", "aabb", False),
    )

    def test_search_overlap_cases(self):
        for q, s, expected in self.ROWS:
            with self.subTest(q=q, s=s):
                self.assertEqual(quote_check._search(q, s), expected)
                self.assertEqual(reference_search(q, s), expected)


def reference_search_with_numbers(q, s):
    """Brute-force oracle with the number boundary: every position, each rule written plainly."""
    def is_digit(ch):
        return unicodedata.category(ch) == "Nd"

    for p in range(len(s) - len(q) + 1):
        if not s.startswith(q, p):
            continue
        end = p + len(q)
        start_ok = True
        if barred._is_word_char(q[0]):
            start_ok = p == 0 or not barred._is_word_char(s[p - 1])
        end_ok = True
        if barred._is_word_char(q[-1]):
            end_ok = end == len(s) or not barred._is_word_char(s[end])
        number_ok = True
        if is_digit(q[-1]):
            if end < len(s) and is_digit(s[end]):
                number_ok = False
            if end + 1 < len(s) and s[end] == "." and is_digit(s[end + 1]):
                number_ok = False
        starts_number = is_digit(q[0]) or (q[0] == "." and len(q) > 1 and is_digit(q[1]))
        if starts_number:
            # Read back over the number's own earlier digits and single points to its dash.
            back = p
            while back > 0 and (is_digit(s[back - 1]) or (
                    s[back - 1] == "." and not (back > 1 and s[back - 2] == "."))):
                back -= 1
            if back > 0 and s[back - 1] == "-" and (back == 1 or not s[back - 2].isalnum()):
                number_ok = False
        if start_ok and end_ok and number_ok:
            return True
    return False


class SearchNumberParity(unittest.TestCase):
    def test_search_matches_the_number_oracle(self):
        rng = random.Random(20261105)
        alphabet = "1.a- "
        for _ in range(20000):
            s = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 30)))
            if s and rng.random() < 0.5:
                a = rng.randint(0, len(s) - 1)
                q = s[a:a + rng.randint(1, 6)]
            else:
                q = "".join(rng.choice(alphabet) for _ in range(rng.randint(1, 6)))
            if not q:
                continue
            self.assertEqual(
                quote_check._search(q, s), reference_search_with_numbers(q, s),
                "q=%r s=%r" % (q, s))


if __name__ == "__main__":
    unittest.main()
