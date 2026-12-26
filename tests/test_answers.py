"""Tests for ``track-record answers check`` and ``answers form``
(docs/specs/standing-answers.md). All data is invented: Alex Rivera of Springfield is not a real
person. Each refusal rule has a test that fails on code without the check and a control beside it
that passes. The clock is fixed, so an expiry does not depend on the day the tests run."""

from contextlib import redirect_stderr, redirect_stdout
import datetime
from io import StringIO
import os
import shutil
import tempfile
import unittest
from unittest.mock import patch

from career_track_record import answers, claims, config, record_check
from career_track_record.cli import main

HERE = os.path.dirname(os.path.abspath(__file__))
EXAMPLE = os.path.join(HERE, "fixtures", "standing-answers-example.csv")
HEADER = ("key,question_pattern,answer_type,answer,scope,status,approved_by,approved_on,"
          "expires_on,source,note")
TODAY = datetime.date(2026, 12, 20)
# An accepted row that is filled: the base each rule's case changes one cell of.
FILLED = "city,current city,text,Springfield,all,APPROVED,person,2026-12-01,2027-06-01,sources/a.md,"


def cli(args, today=TODAY, environ=None):
    """(exit code, stdout, stderr) of the command line, with the clock fixed at ``today``."""
    out, err = StringIO(), StringIO()
    with patch.object(answers, "_today", lambda: today), redirect_stdout(out), \
            redirect_stderr(err):
        code = main(list(args), {} if environ is None else environ)
    return code, out.getvalue(), err.getvalue()


ASKED_ONE = "filled 0, asked 1, left open 0, expired 0, refused 0"
FILLED_ONE = "filled 1, asked 0, left open 0, expired 0, refused 0"

class TableCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def table(self, *rows):
        path = os.path.join(self.tmp.name, "standing-answers.csv")
        with open(path, "w", encoding="utf-8", newline="") as handle:
            handle.write("\r\n".join((HEADER,) + rows) + "\r\n")
        return path

    def check(self, *rows, today=TODAY):
        return cli(["answers", "check", self.table(*rows)], today=today)

    def counts(self, out):
        return out.splitlines()[-1].split(": ", 1)[1]

    def assertRefused(self, row, words):
        code, out, err = self.check(FILLED, row)
        self.assertEqual(code, 1, err)
        self.assertIn("REFUSED line 3 ", out)
        self.assertIn(words, out)
        self.assertEqual(self.counts(out),
                         "filled 1, asked 0, left open 0, expired 0, refused 1")

    def assertAccepted(self, row):
        code, out, err = self.check(FILLED, row)
        self.assertEqual(code, 0, err)
        self.assertNotIn("REFUSED", out)


class Example(TableCase):
    def test_the_example_is_accepted_and_counted_with_no_record_folder(self):
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(self.tmp.name)
        code, out, err = cli(["answers", "check", EXAMPLE])
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(out.splitlines()[-1].split(": ", 1)[1],
                         "filled 7, asked 4, left open 1, expired 0, refused 0")
        self.assertEqual(len(out.splitlines()), 1)

    def test_the_example_a_month_later_names_its_expired_row(self):
        code, out, _err = cli(["answers", "check", EXAMPLE], today=datetime.date(2027, 1, 11))
        self.assertEqual(code, 0)
        self.assertEqual(out.splitlines()[0],
                         'EXPIRED "prior_employee_of_company": '
                         "expires_on 2027-01-10 has come; "
                         "it reads as CONFIRM again and is asked, not filled")
        self.assertEqual(self.counts(out), "filled 7, asked 4, left open 1, expired 1, refused 0")

    def test_the_guide_shows_the_lines_the_check_prints(self):
        with open(os.path.join(os.path.dirname(HERE), "docs", "guides", "answers.md"),
                  encoding="utf-8") as handle:
            guide = handle.read()
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(os.path.dirname(HERE))
        _code, out, _err = cli(["answers", "check", "tests/fixtures/standing-answers-example.csv"])
        self.assertIn("    " + out, guide)
        _code, out, _err = cli(["answers", "check", EXAMPLE], today=datetime.date(2027, 1, 11))
        self.assertIn("      " + out.splitlines()[0] + "\n", guide)

    def test_the_four_counts_add_up_to_the_rows(self):
        for today in (TODAY, datetime.date(2027, 1, 11), datetime.date(2028, 1, 1)):
            with self.subTest(today=today):
                _code, out, _err = cli(["answers", "check", EXAMPLE], today=today)
                words = self.counts(out).replace(",", "").split()
                count = dict((words[i - 1] if words[i - 2] != "left" else "open", int(words[i]))
                             for i in range(1, len(words)) if words[i].isdigit())
                self.assertEqual(count["filled"] + count["asked"] + count["open"]
                                 + count["refused"], 12)
                self.assertLessEqual(count["expired"], count["asked"])

    def test_the_example_is_invented(self):
        with open(EXAMPLE, encoding="utf-8") as handle:
            text = handle.read()
        self.assertIn("Alex Rivera", text)
        self.assertIn("Springfield, USA", text)


class EmptyKey(TableCase):
    def test_a_row_with_an_empty_key_is_refused(self):
        self.assertRefused(FILLED[len("city"):], ": key is empty")

    def test_control_a_row_with_a_key_is_accepted(self):
        self.assertAccepted(FILLED.replace("city,", "c,", 1))


class KeyShown(TableCase):
    def test_a_key_holding_a_line_break_is_printed_quoted_on_one_line(self):
        code, out, _err = self.check(FILLED, '"two\nlines",q,maybe,x,all,CONFIRM,,,,,')
        self.assertEqual(code, 1)
        refused = [line for line in out.splitlines() if line.startswith("REFUSED")]
        self.assertEqual(refused, ['REFUSED line 3 "two lines": answer_type "maybe" is not one '
                                   'of text, yes_no, number, date, choice'])

    def test_control_a_plain_key_is_printed_quoted(self):
        code, out, _err = self.check(FILLED.replace(",text,", ",maybe,"))
        self.assertEqual(code, 1)
        self.assertTrue(out.startswith('REFUSED line 2 "city": answer_type "maybe"'))


class DuplicateKey(TableCase):
    def test_a_second_row_with_the_same_key_is_refused_naming_both_lines(self):
        code, out, _err = self.check(FILLED, FILLED.replace("Springfield", "Shelbyville"))
        self.assertEqual(code, 1)
        self.assertIn('REFUSED line 3 "city": key "city" is already on line 2; a key is used once',
                      out)
        self.assertEqual(self.counts(out), "filled 1, asked 0, left open 0, expired 0, refused 1")

    def test_control_two_rows_with_different_keys_are_both_accepted(self):
        code, out, _err = self.check(FILLED, FILLED.replace("city,", "town,", 1))
        self.assertEqual(code, 0)
        self.assertEqual(self.counts(out), "filled 2, asked 0, left open 0, expired 0, refused 0")


class Rule1AnswerType(TableCase):
    def test_an_unknown_answer_type_is_refused_naming_the_row(self):
        self.assertRefused(FILLED.replace("city,", "state,", 1).replace(",text,", ",maybe,"),
                           '"state": answer_type "maybe" is not one of text, yes_no, number, '
                           'date, choice')

    def test_control_each_known_answer_type_is_accepted(self):
        for kind in answers.ANSWER_TYPES:
            with self.subTest(kind=kind):
                self.assertAccepted(FILLED.replace("city,", "other,", 1)
                                    .replace(",text,", ",%s," % kind))


class Rule2Scope(TableCase):
    CLAIM = "go,experience with Go,text,One merged change.,per_claim,CONFIRM,,,,%s,"

    def test_an_unknown_scope_is_refused_naming_the_row(self):
        self.assertRefused(FILLED.replace("city,", "state,", 1).replace(",all,", ",everyone,"),
                           '"state": scope "everyone" is not one of all, per_company, '
                           'per_application, per_claim')

    def test_a_per_claim_row_with_no_claim_id_is_refused(self):
        for source in ("", "sources/notes.md", "record/claims.csv", "record/claims.csv#",
                       "record/claims.csv#c 0042", "record/claims.csv#a#b",
                       "record/claims.csv #c-0042", "claims.csv#c-0042"):
            with self.subTest(source=source):
                self.assertRefused(self.CLAIM % source,
                                   '"go": scope per_claim needs a claim id in source')

    def test_control_a_per_claim_row_with_a_claim_id_is_accepted_and_asked(self):
        code, out, _err = self.check(FILLED, self.CLAIM % "record/claims.csv#c-0042")
        self.assertEqual(code, 0)
        self.assertEqual(self.counts(out), "filled 1, asked 1, left open 0, expired 0, refused 0")

    def test_control_the_other_scopes_are_accepted(self):
        for scope in ("all", "per_company", "per_application"):
            with self.subTest(scope=scope):
                self.assertAccepted(FILLED.replace("city,", "other,", 1)
                                    .replace(",all,", ",%s," % scope))


class Rule3Status(TableCase):
    def test_an_unknown_status_is_refused(self):
        for status in ("DONE", "approved", ""):
            with self.subTest(status=status):
                self.assertRefused(FILLED.replace("city,", "state,", 1)
                                   .replace(",APPROVED,", ",%s," % status),
                                   '"state": status')

    def test_a_status_with_a_space_at_its_end_or_start_is_printed_with_that_space(self):
        # The line must not contradict itself: "APPROVED " is printed with its space, so the
        # line shows why it is not one of the four words.
        for status, printed in (("APPROVED ", '"APPROVED "'), (" APPROVED", '" APPROVED"')):
            with self.subTest(status=status):
                self.assertRefused(FILLED.replace("city,", "state,", 1)
                                   .replace(",APPROVED,", ",%s," % status),
                                   '"state": status %s is not one of APPROVED, CONFIRM, OPEN, '
                                   'PERSON' % printed)

    def test_approved_without_approved_by_is_refused(self):
        self.assertRefused(FILLED.replace("city,", "state,", 1).replace(",person,", ",,"),
                           '"state": APPROVED needs approved_by')

    def test_approved_without_approved_on_is_refused(self):
        self.assertRefused(FILLED.replace("city,", "state,", 1).replace(",2026-12-01,", ",,"),
                           '"state": APPROVED needs approved_on')

    def test_an_open_row_that_holds_an_answer_is_refused(self):
        self.assertRefused("vendor,uses <vendor>,yes_no,No,per_application,OPEN,,,,,",
                           '"vendor": OPEN holds no answer')

    def test_a_person_row_that_holds_an_answer_is_refused(self):
        self.assertRefused("salary,salary expectation,choice,90000,per_application,PERSON,,,,,",
                           '"salary": PERSON is left blank for the person each time')

    def test_a_date_that_is_not_a_day_is_refused(self):
        self.assertRefused(FILLED.replace("city,", "state,", 1).replace("2027-06-01", "June"),
                           '"state": expires_on "June" is not a day as YYYY-MM-DD')
        self.assertRefused(FILLED.replace("city,", "state,", 1).replace("2026-12-01", "2026-02-30"),
                           '"state": approved_on "2026-02-30" is not a day as YYYY-MM-DD')

    def test_approved_with_an_empty_answer_is_refused(self):
        self.assertRefused(FILLED.replace("city,", "state,", 1).replace(",Springfield,", ",,"),
                           '"state": APPROVED needs an answer')

    def test_approved_with_an_answer_of_spaces_or_tabs_is_refused(self):
        # Check read these as filled before; an answer that shows nothing is the empty one.
        for answer in ("   ", "\t"):
            with self.subTest(answer=answer):
                self.assertRefused(FILLED.replace("city,", "state,", 1)
                                   .replace(",Springfield,", ",%s," % answer),
                                   '"state": APPROVED needs an answer')

    def test_approved_with_a_character_that_shows_nothing_is_refused(self):
        # Fillers, a braille blank, combining marks alone, a variation selector.
        for answer in ("\u3164", "\u2800", "\u034f", "\ufe0f", "\u115f", "\u1160", "\uffa0",
                       "\u0301"):
            with self.subTest(answer=answer):
                self.assertRefused(FILLED.replace("city,", "state,", 1)
                                   .replace(",Springfield,", ",%s," % answer),
                                   '"state": APPROVED needs an answer')

    def test_control_one_visible_character_or_a_letter_with_a_mark_is_filled(self):
        for answer in ("x", "e\u0301", "\u3164x"):
            with self.subTest(answer=answer):
                code, out, err = self.check(FILLED, FILLED.replace("city,", "state,", 1)
                                                    .replace(",Springfield,", ",%s," % answer))
                self.assertEqual((code, err), (0, ""))
                self.assertEqual(self.counts(out),
                                 "filled 2, asked 0, left open 0, expired 0, refused 0")

    def test_control_a_draft_with_spaces_for_an_answer_is_accepted(self):
        self.assertAccepted("draft,a draft,text,   ,all,CONFIRM,,,,,")

    def test_control_a_draft_with_an_empty_answer_is_accepted(self):
        self.assertAccepted("draft,a draft,text,,all,CONFIRM,,,,,")

    def test_approved_on_after_expires_on_is_refused(self):
        self.assertRefused(FILLED.replace("city,", "state,", 1)
                           .replace("2027-06-01", "2026-11-15"),
                           '"state": approved_on 2026-12-01 is after expires_on 2026-11-15')

    def test_control_approved_on_the_day_before_it_expires_is_accepted(self):
        self.assertAccepted(FILLED.replace("city,", "state,", 1)
                            .replace("2027-06-01", "2026-12-02"))

    def test_approved_on_later_than_today_is_refused(self):
        self.assertRefused(FILLED.replace("city,", "state,", 1)
                           .replace("2026-12-01", "2026-12-21"),
                           '"state": approved_on 2026-12-21 is later than today, 2026-12-20')

    def test_control_approved_today_is_accepted(self):
        self.assertAccepted(FILLED.replace("city,", "state,", 1)
                            .replace("2026-12-01", "2026-12-20"))

    def test_control_each_status_in_its_own_form_is_accepted(self):
        for row in ("vendor,uses <vendor>,yes_no,,per_application,OPEN,,,,,",
                    "salary,salary expectation,choice,,per_application,PERSON,,,,,",
                    "draft,a draft,text,Some words,all,CONFIRM,,,,,"):
            with self.subTest(row=row):
                self.assertAccepted(row)


class Rule4Expiry(TableCase):
    PAST = FILLED.replace("2027-06-01", "2026-11-30").replace("2026-12-01", "2026-06-01")

    def test_an_answer_past_its_expiry_is_not_filled_and_is_named(self):
        code, out, err = self.check(self.PAST)
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(out.splitlines()[0],
                         'EXPIRED "city": '
                         "expires_on 2026-11-30 has come; it reads as CONFIRM "
                         "again and is asked, not filled")
        self.assertEqual(self.counts(out), "filled 0, asked 1, left open 0, expired 1, refused 0")

    def test_on_its_expiry_day_the_answer_is_asked_again(self):
        code, out, _err = self.check(self.PAST, today=datetime.date(2026, 11, 30))
        self.assertEqual(code, 0)
        self.assertIn('EXPIRED "city": expires_on 2026-11-30 has come', out)
        self.assertEqual(self.counts(out), "filled 0, asked 1, left open 0, expired 1, refused 0")

    def test_control_the_day_before_its_expiry_the_answer_is_still_filled(self):
        code, out, _err = self.check(self.PAST, today=datetime.date(2026, 11, 29))
        self.assertEqual(code, 0)
        self.assertNotIn("EXPIRED", out)
        self.assertEqual(self.counts(out), "filled 1, asked 0, left open 0, expired 0, refused 0")

    def test_control_a_row_with_no_expiry_never_expires(self):
        code, out, _err = self.check(FILLED.replace("2027-06-01", ""),
                                     today=datetime.date(2099, 1, 1))
        self.assertEqual(code, 0)
        self.assertEqual(self.counts(out), "filled 1, asked 0, left open 0, expired 0, refused 0")


class Counts(TableCase):
    def test_an_open_row_is_left_open_not_asked(self):
        code, out, _err = self.check(FILLED, "vendor,uses <vendor>,yes_no,,all,OPEN,,,,,")
        self.assertEqual(code, 0)
        self.assertEqual(self.counts(out), "filled 1, asked 0, left open 1, expired 0, refused 0")

    def test_only_an_approved_row_counts_as_expired(self):
        draft = "draft,a draft,text,Some words,all,CONFIRM,,,2026-11-30,,"
        code, out, _err = self.check(draft, Rule4Expiry.PAST)
        self.assertEqual(code, 0)
        self.assertNotIn('EXPIRED "draft"', out)
        self.assertEqual(self.counts(out), "filled 0, asked 2, left open 0, expired 1, refused 0")


class RuleJPerCompany(TableCase):
    """Rule J (revision 3): a per_company row is filled only when its key is
    per_company:<name> and <name> equals the application's company, letter case ignored."""
    KEYED = ("per_company:harbor-lane,previously employed by this company,yes_no,No,per_company,"
             "APPROVED,person,2026-12-01,2027-06-01,record/jobs.csv,")
    BARE = KEYED.replace("per_company:harbor-lane,", "prior_employee,", 1)

    def check_for(self, company, *rows):
        args = ["answers", "check"]
        if company is not None:
            args += ["--company", company]
        return cli(args + [self.table(*rows)])

    def test_control_the_same_company_fills(self):
        code, out, err = self.check_for("harbor-lane", self.KEYED)
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(self.counts(out), "filled 1, asked 0, left open 0, expired 0, refused 0")

    def test_another_company_asks(self):
        code, out, _err = self.check_for("quarry-row", self.KEYED)
        self.assertEqual(code, 0)
        self.assertEqual(self.counts(out), "filled 0, asked 1, left open 0, expired 0, refused 0")

    def test_a_bare_per_company_row_asks(self):
        for company in (None, "harbor-lane", "prior_employee"):
            with self.subTest(company=company):
                code, out, _err = self.check_for(company, self.BARE)
                self.assertEqual(code, 0)
                self.assertEqual(self.counts(out),
                                 "filled 0, asked 1, left open 0, expired 0, refused 0")

    def test_control_letter_case_differences_still_fill(self):
        for company in ("Harbor-Lane", "HARBOR-LANE"):
            with self.subTest(company=company):
                code, out, _err = self.check_for(company, self.KEYED)
                self.assertEqual(code, 0)
                self.assertEqual(self.counts(out),
                                 "filled 1, asked 0, left open 0, expired 0, refused 0")

    def test_without_company_every_per_company_row_asks(self):
        code, out, _err = self.check_for(None, self.KEYED, FILLED)
        self.assertEqual(code, 0)
        self.assertEqual(self.counts(out), "filled 1, asked 1, left open 0, expired 0, refused 0")

    def test_control_company_changes_no_row_of_another_scope(self):
        code, out, _err = self.check_for("harbor-lane", FILLED)
        self.assertEqual(self.counts(out), "filled 1, asked 0, left open 0, expired 0, refused 0")
        self.assertEqual(code, 0)

    def test_company_with_equals_and_its_usage_errors(self):
        code, out, _err = cli(["answers", "check", "--company=harbor-lane",
                               self.table(self.KEYED)])
        self.assertEqual((code, self.counts(out)),
                         (0, "filled 1, asked 0, left open 0, expired 0, refused 0"))
        for args in (["--company="], ["--company", ""], ["x.csv", "--company"]):
            with self.subTest(args=args):
                self.assertEqual(cli(["answers", "check"] + args),
                                 (2, "", "cannot run: --company needs a name\n"))

    def test_the_example_with_a_company_still_asks_its_bare_row(self):
        code, out, _err = cli(["answers", "check", "--company", "example-corp", EXAMPLE])
        self.assertEqual(code, 0)
        self.assertEqual(self.counts(out), "filled 7, asked 4, left open 1, expired 0, refused 0")


class Rule5NeverFilled(TableCase):
    def test_never_filled_rows_are_asked_even_when_approved(self):
        for row, left_open in (
                (FILLED.replace(",all,", ",per_application,"), 0),
                (FILLED.replace("city,", "pay,", 1), 0),
                (FILLED.replace("city,", "expected_pay,", 1), 0),
                (FILLED.replace("city,", "referrer_name,", 1), 0),
                (FILLED.replace("city,", "salary,", 1), 0),
                (FILLED.replace("city,", "pay2,", 1), 0),
                (FILLED.replace("city,", "referral_source,", 1), 0),
                (FILLED.replace("current city", "who referred you"), 0),
                (FILLED.replace("current city", "base Compensation range"), 0),
                (FILLED.replace("current city", "expected salary (yearly)"), 0),
                ("vendor,uses <vendor>,yes_no,,all,OPEN,,,,,", 1)):
            with self.subTest(row=row):
                code, out, _err = self.check(row)
                self.assertEqual(code, 0)
                self.assertEqual(self.counts(out), "filled 0, asked %d, left open %d, expired 0, "
                                 "refused 0" % (1 - left_open, left_open))

    def test_control_a_key_that_only_holds_the_letters_of_pay_is_filled(self):
        for key in ("prepaid_card", "city"):
            with self.subTest(key=key):
                code, out, _err = self.check(FILLED.replace("city,", key + ",", 1))
                self.assertEqual(code, 0)
                self.assertEqual(self.counts(out),
                                 "filled 1, asked 0, left open 0, expired 0, refused 0")

    def test_control_a_question_that_only_holds_the_letters_of_the_words_is_filled(self):
        for question in ("salaryman films", "referees for sports"):
            with self.subTest(question=question):
                code, out, _err = self.check(FILLED.replace("current city", question))
                self.assertEqual(code, 0)
                self.assertEqual(self.counts(out),
                                 "filled 1, asked 0, left open 0, expired 0, refused 0")


class Revision4(TableCase):
    """Revision 4, part K: `salaries`, `payroll`, and the parts of a run cut at a capital."""

    def assertCounts(self, row, counts):
        code, out, _err = self.check(row)
        self.assertEqual(code, 0)
        self.assertEqual(self.counts(out), counts)

    def keyed(self, key, counts):
        with self.subTest(key=key):
            self.assertCounts(FILLED.replace("city,", key + ",", 1), counts)

    def test_a_camel_case_key_is_asked(self):
        self.keyed("desiredSalary", ASKED_ONE)

    def test_a_camel_case_question_is_asked(self):
        self.assertCounts(FILLED.replace("current city", "desiredSalary"), ASKED_ONE)

    def test_salaries_and_payroll_are_asked(self):
        for key in ("salaries", "payroll_system"):
            self.keyed(key, ASKED_ONE)

    def test_the_whole_run_is_still_a_word_beside_its_parts(self):
        for key in ("sAlary", "PaY", "reFerral"):
            self.keyed(key, ASKED_ONE)

    def test_no_cut_before_every_capital(self):
        self.keyed("XPay", FILLED_ONE)

    def test_no_substring_matches(self):
        for key in ("desiredsalary", "salaryman films", "referrals", "paypal"):
            self.keyed(key, FILLED_ONE)

    def test_todays_words_are_those_of_the_lower_cased_cell(self):
        self.keyed(chr(0x130) + "pay", ASKED_ONE)

    def test_the_cut_knows_letters_beyond_a_to_z(self):
        self.keyed("d" + chr(0xe9) + "j" + chr(0xe0) + "Pay", ASKED_ONE)


class Rule6Approver(TableCase):
    def test_approved_by_anyone_but_the_person_is_refused(self):
        for approver in ("agent", "assistant", "Person"):
            with self.subTest(approver=approver):
                self.assertRefused(FILLED.replace("city,", "state,", 1)
                                   .replace(",person,", ",%s," % approver),
                                   '"state": APPROVED by "%s": only a row approved by person '
                                   'counts as APPROVED' % approver)

    def test_control_an_agent_may_draft_a_row_as_confirm(self):
        code, out, _err = self.check(FILLED.replace(",APPROVED,person,", ",CONFIRM,agent,"))
        self.assertEqual(code, 0)
        self.assertEqual(self.counts(out), "filled 0, asked 1, left open 0, expired 0, refused 0")


class CommandLine(TableCase):
    def test_help(self):
        for args in (["answers", "--help"], ["answers", "check", "-h"]):
            with self.subTest(args=args):
                code, out, err = cli(args)
                self.assertEqual((code, err), (0, ""))
                self.assertTrue(out.startswith("usage: track-record answers check "
                                               "[--today YYYY-MM-DD] [--company NAME] [FILE]\n"))
                self.assertIn("without --company, every per_company row is\n", out)

    def test_today_sets_the_day_expiry_is_judged_on(self):
        for args in (["--today", "2027-01-11"], ["--today=2027-01-11"]):
            with self.subTest(args=args):
                code, out, _err = cli(["answers", "check"] + args + [EXAMPLE])
                self.assertEqual(code, 0)
                self.assertIn('EXPIRED "prior_employee_of_company"', out)
                self.assertEqual(self.counts(out),
                                 "filled 7, asked 4, left open 1, expired 1, refused 0")

    def test_control_today_on_the_clock_day_changes_nothing(self):
        self.assertEqual(cli(["answers", "check", "--today", "2026-12-20", EXAMPLE]),
                         cli(["answers", "check", EXAMPLE]))

    def test_today_that_is_not_a_real_day_cannot_run(self):
        for value in ("2027-02-30", "tomorrow", "2027-1-5", ""):
            with self.subTest(value=value):
                self.assertEqual(cli(["answers", "check", "--today=" + value, EXAMPLE]),
                                 (2, "", "cannot run: --today %s is not a day as YYYY-MM-DD\n"
                                  % value))
        self.assertEqual(cli(["answers", "check", EXAMPLE, "--today"]),
                         (2, "", "cannot run: --today needs a day as YYYY-MM-DD\n"))

    def test_usage_errors_exit_2(self):
        for args, line in (
                (["answers"], "cannot run: answers needs a subcommand: check or form\n"),
                (["answers", "fill"], "cannot run: unknown subcommand fill; answers has two: "
                                      "check and form\n"),
                (["answers", "check", "--all"], "cannot run: unknown option --all\n"),
                (["answers", "check", "a.csv", "b.csv"],
                 "cannot run: answers check takes one FILE, not several\n")):
            with self.subTest(args=args):
                self.assertEqual(cli(args), (2, "", line))

    def test_a_missing_file_or_column_cannot_run(self):
        missing = os.path.join(self.tmp.name, "none.csv")
        code, out, err = cli(["answers", "check", missing])
        self.assertEqual((code, out), (2, ""))
        self.assertTrue(err.startswith("cannot run: "))
        path = os.path.join(self.tmp.name, "short.csv")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("key,answer\nname,Alex\n")
        code, out, err = cli(["answers", "check", path])
        self.assertEqual((code, out), (2, ""))
        self.assertIn("has no column question_pattern", err)

    def test_no_file_and_no_config_cannot_run(self):
        environ = {"CTR_CONFIG_DIR": os.path.join(self.tmp.name, "config")}
        self.assertEqual(cli(["answers", "check"], environ=environ),
                         (2, "", "cannot run: answers check needs a FILE, or a record folder "
                                 "chosen with track-record setup\n"))

    def test_without_a_file_the_record_folders_table_is_read(self):
        folder = os.path.join(self.tmp.name, "my-record")
        os.makedirs(os.path.join(folder, "record"))
        with open(EXAMPLE, "rb") as source, \
                open(os.path.join(folder, "record", "standing-answers.csv"), "wb") as copy:
            copy.write(source.read())
        environ = {"CTR_CONFIG_DIR": os.path.join(self.tmp.name, "config")}
        config.write_config(folder, environ)
        code, out, err = cli(["answers", "check"], environ=environ)
        self.assertEqual(code, 0)
        self.assertIn("standing-answers.csv (from config ", err)
        self.assertEqual(self.counts(out), "filled 7, asked 4, left open 1, expired 0, refused 0")

    def test_control_and_format_characters_in_a_cell_print_as_escapes(self):
        code, out, err = self.check(
            FILLED.replace("city,", "c\x1bty\u202e,", 1).replace("2027-06-01", "2026-12-01"),
            FILLED.replace("city,", "state,", 1).replace(",all,", ",al\x1bl\u202e,"),
            FILLED.replace("city,", "c\x1bty\u202e,", 1),
            FILLED.replace("city,", "Café town,", 1).replace(",text,", ",te\u202ext,"))
        self.assertEqual(code, 1, err)
        self.assertNotIn("\x1b", out)
        self.assertNotIn("\u202e", out)
        for part in ('EXPIRED "c\\x1bty\\u202e": ', '"state": scope "al\\x1bl\\u202e" is not ',
                     'key "c\\x1bty\\u202e" is already on line 2',
                     '"Café town": answer_type "te\\u202ext" is not '):
            self.assertIn(part, out)
        self.assertEqual(len(out.splitlines()), 5)

    def test_it_writes_nothing(self):
        path = self.table(FILLED)
        before = sorted(os.listdir(self.tmp.name))
        cli(["answers", "check", path])
        self.assertEqual(sorted(os.listdir(self.tmp.name)), before)


def snapshot(folder):
    """{path under ``folder``: the bytes of a file, or None for a folder}."""
    found = {}
    for root, folders, files in os.walk(folder):
        for name in folders + files:
            path = os.path.join(root, name)
            data = None
            if name in files:
                with open(path, "rb") as handle:
                    data = handle.read()
            found[os.path.relpath(path, folder)] = data
    return found


class Form(TableCase):
    """answers form (revision 5): which application folder is read, which row a line's key
    finds, where each question lands, and what stops a run."""

    CLAIM = "Ran stock counts."
    PERSON = "city,current city,text,,all,PERSON,,,,,"
    # One question each, in the order of revision 5 rule N: (the table's row, the line of the
    # questions file, the reason printed, the exit status). The claim on the list is only
    # proposed, and the posting's company is Example Co.
    NEEDS = (
        (FILLED, "Your current city?", "no saved answer is paired with it", 0),
        # Rules 1 and 2 both fit: the earlier one is printed.
        (FILLED, "What salary do you expect?", "no saved answer is paired with it", 0),
        (FILLED, "What salary do you expect?\tcity", "a pay or referrer question", 0),
        # A key that names no row gives exit 1, whatever reason decided the line.
        (FILLED, "What salary do you expect?\ttown", "a pay or referrer question", 1),
        (FILLED, "Your current city?\ttown", 'no row has the key "town"', 1),
        (FILLED.replace(",person,", ",agent,"), "Your current city?\tcity",
         "that row breaks a rule; run answers check", 1),
        # Rules 4 and 5 both fit: a PERSON row that holds an answer is refused first.
        ("city,current city,text,Springfield,all,PERSON,,,,,", "Your current city?\tcity",
         "that row breaks a rule; run answers check", 1),
        (PERSON, "Your current city?\tcity", "you answer this each time", 0),
        ("city,current city,text,,all,OPEN,,,,,", "Your current city?\tcity",
         "nobody knows yet", 0),
        (FILLED.replace(",all,", ",per_application,"), "Your current city?\tcity",
         "asked for each application", 0),
        ("per_company:harbor-lane,current city,text,Springfield,per_company,APPROVED,person,"
         "2026-12-01,,sources/a.md,", "Your current city?\tper_company:harbor-lane",
         "not saved for this company", 0),
        ("city,current city,text,Springfield,per_claim,APPROVED,person,2026-12-01,,"
         "record/claims.csv#c-0001,", "Your current city?\tcity", "its claim is not approved",
         0),
        ("city,current city,text,,all,CONFIRM,,,,,", "Your current city?\tcity",
         "no answer is saved", 0),
    )
    DRAFT = FILLED.replace(",APPROVED,person,2026-12-01,2027-06-01,", ",CONFIRM,,,,")
    EXPIRED = FILLED.replace("2027-06-01", "2026-12-20")
    NOT_HELD = 'the saved pattern "current city" is not in the question'
    # (the table's row, the question, the because: lines it gets)
    BECAUSE = (
        (FILLED, "Where do you live?", (NOT_HELD,)),
        (DRAFT, "Your current city?", ("the answer is a draft",)),
        (EXPIRED, "Your current city?", ("the answer expired on 2026-12-20",)),
        (DRAFT, "Where do you live?", (NOT_HELD, "the answer is a draft")),
        (EXPIRED, "Where do you live?", (NOT_HELD, "the answer expired on 2026-12-20")),
        # An empty pattern is never held.
        (FILLED.replace("current city", ""), "Your current city?",
         ('the saved pattern "" is not in the question',)),
    )

    def setUp(self):
        super().setUp()
        self.record = os.path.join(self.tmp.name, "my-record")
        self.app = os.path.join(self.record, "applications", "job")
        self.settings = {"CTR_CONFIG_DIR": os.path.join(self.tmp.name, "config"),
                         "HOME": os.path.join(self.tmp.name, "home")}

    def put(self, relative, text):
        path = os.path.join(self.tmp.name, relative)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="") as handle:
            handle.write(text)

    def folder_with(self, name, *rows):
        self.put(name + "/layout.txt", "record folder layout 2\n")
        self.put(name + "/record/claims.csv", ",".join(claims.LAYOUT_COLUMNS) + "\n")
        self.put(name + "/record/standing-answers.csv", "\n".join((HEADER,) + rows) + "\n")

    def record_with(self, *rows):
        self.folder_with("my-record", *rows)
        config.write_config(self.record, self.settings)

    def claim(self, status):
        """A claims list of one entry, id c-0001."""
        self.put("my-record/record/claims.csv", "%s\n%s,%s,sources/a.md,,,c-0001,,,\n"
                 % (",".join(claims.LAYOUT_COLUMNS), status, self.CLAIM))

    def summary(self, questions, found, confirm, needs):
        return ("form %s: %d questions: saved answer found %d, to confirm %d, needs you %d"
                % (self.app, questions, found, confirm, needs))

    def application(self, record, name, *lines):
        folder = record + "/applications/" + name + "/"
        self.put(folder + "posting.md", "Company: Example Co\n")
        self.put(folder + "form-questions.txt", "".join(line + "\n" for line in lines))

    def form(self, name="job"):
        return cli(["answers", "form", name], environ=self.settings)

    def link(self, target, name):
        os.symlink(target, os.path.join(self.record, "applications", name))

    def test_a_link_into_another_record_folder_is_refused(self):
        self.record_with(FILLED)
        self.application("other-record", "theirs", "Your current city?\tcity")
        os.makedirs(os.path.join(self.record, "applications"))
        self.link(os.path.join(self.tmp.name, "other-record", "applications", "theirs"), "job")
        self.assertEqual(self.form(), (2, "", "cannot run: job is not an application in this "
                                              "record folder\n"))

    def test_control_a_link_to_another_application_of_this_record_is_read(self):
        self.record_with(FILLED)
        self.application("my-record", "real", "Your current city?\tcity")
        self.link("real", "alias")
        code, out, err = self.form("alias")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(out.splitlines()[:3], ["saved answer found 1: Your current city?",
                                                "    key: city", "    answer: Springfield"])

    def test_an_applications_folder_linked_into_another_record_is_refused(self):
        # The application's own path resolves into another record, and so does its parent.
        self.record_with(FILLED)
        self.application("other-record", "theirs", "Your current city?\tcity")
        os.symlink(os.path.join(self.tmp.name, "other-record", "applications"),
                   os.path.join(self.record, "applications"))
        self.assertEqual(self.form("theirs"), (2, "", "cannot run: theirs is not an application "
                                                      "in this record folder\n"))

    def test_a_questions_file_linked_into_another_application_is_refused(self):
        self.record_with(FILLED)
        self.application("my-record", "job")
        self.application("other-record", "theirs", "Your current city?\tcity")
        os.remove(os.path.join(self.app, "form-questions.txt"))
        os.symlink(os.path.join(self.tmp.name, "other-record", "applications", "theirs",
                                "form-questions.txt"),
                   os.path.join(self.app, "form-questions.txt"))
        self.assertEqual(self.form(), (2, "", "cannot run: form-questions.txt cannot be read; "
                                              "check that it is a file you can open, and run "
                                              "again\n"))

    def test_an_answers_table_linked_into_another_record_is_refused(self):
        self.record_with()
        self.folder_with("other-record", FILLED)
        self.application("my-record", "job", "Your current city?\tcity")
        refused = (2, "", "cannot run: record/standing-answers.csv cannot be read; check that it "
                          "is a file you can open, and run again\n")
        kept = os.path.join(self.record, "record")
        table = os.path.join(kept, "standing-answers.csv")
        other = os.path.join(self.tmp.name, "other-record", "record")
        os.remove(table)
        os.symlink(os.path.join(other, "standing-answers.csv"), table)
        self.assertEqual(self.form(), refused)
        # The same through record/ itself.
        shutil.rmtree(kept)
        os.symlink(other, kept)
        self.assertEqual(self.form(), refused)
        # Control: a link that stays inside the record folder is read.
        os.remove(kept)
        self.folder_with("my-record", FILLED)
        os.rename(table, os.path.join(kept, "kept.csv"))
        os.symlink("kept.csv", table)
        code, out, err = self.form()
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(out.splitlines()[2], "    answer: Springfield")

    def test_a_posting_linked_out_of_the_folder_is_refused(self):
        self.record_with(FILLED)
        self.application("my-record", "job", "Your current city?\tcity")
        self.put("other-record/posting.md", "Company: Example Co\n")
        os.remove(os.path.join(self.app, "posting.md"))
        os.symlink(os.path.join(self.tmp.name, "other-record", "posting.md"),
                   os.path.join(self.app, "posting.md"))
        self.assertEqual(self.form(), (2, "", "cannot run: posting.md cannot be read; check "
                                              "that it is a file you can open, and run again\n"))

    # Standing-answers spec, revision 9 (card item 7): the application's layout.txt.
    LAYOUT_REFUSED = (2, "", "cannot run: layout.txt cannot be read; check that it is a file you "
                             "can open, and run again\n")

    def layout_linked_to(self, target):
        os.symlink(target, os.path.join(self.app, "layout.txt"))

    def test_a_layout_linked_out_of_the_folder_is_refused(self):
        self.record_with(FILLED)
        self.application("my-record", "job", "Your current city?\tcity")
        self.put("other-record/layout.txt", "record folder layout 2\n")
        self.layout_linked_to(os.path.join(self.tmp.name, "other-record", "layout.txt"))
        self.assertEqual(self.form(), self.LAYOUT_REFUSED)

    def test_a_linked_layout_with_a_higher_number_gets_the_link_line_not_the_layout_message(self):
        # Read, this file would give "this record folder uses layout 9"; the check comes first.
        self.record_with(FILLED)
        self.application("my-record", "job", "Your current city?\tcity")
        self.put("other-record/layout.txt", "record folder layout 9\n")
        self.layout_linked_to(os.path.join(self.tmp.name, "other-record", "layout.txt"))
        self.assertEqual(self.form(), self.LAYOUT_REFUSED)

    def test_a_layout_linked_to_nothing_outside_the_folder_is_refused(self):
        self.record_with(FILLED)
        self.application("my-record", "job", "Your current city?\tcity")
        self.layout_linked_to(os.path.join(self.tmp.name, "gone", "layout.txt"))
        self.assertEqual(self.form(), self.LAYOUT_REFUSED)

    def test_control_a_regular_layout_in_the_application_folder_is_read(self):
        self.record_with(FILLED)
        self.application("my-record", "job", "Your current city?\tcity")
        self.put("my-record/applications/job/layout.txt", "record folder layout 2\n")
        code, out, err = self.form()
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(out.splitlines()[0], "saved answer found 1: Your current city?")

    def test_control_a_questions_file_linked_within_the_folder_is_read(self):
        self.record_with(FILLED)
        self.application("my-record", "job")
        self.put("my-record/applications/job/questions-v2.txt", "Your current city?\tcity\n")
        os.remove(os.path.join(self.app, "form-questions.txt"))
        os.symlink("questions-v2.txt", os.path.join(self.app, "form-questions.txt"))
        code, out, err = self.form()
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(out.splitlines()[0], "saved answer found 1: Your current city?")

    # Keys that differ only by a space at one end.
    SPACED = ("work,able to work,text,Yes,all,APPROVED,person,2026-12-01,,sources/a.md,",
              "work ,able to work,text,,all,PERSON,,,,,",
              "town ,home town,text,Shelbyville,all,APPROVED,person,2026-12-01,,sources/a.md,",
              "two ,two words,text,One,all,CONFIRM,,,,,",
              " two,two words,text,Other,all,CONFIRM,,,,,")

    def test_of_an_exact_and_a_clean_row_the_one_not_approved_decides(self):
        # The line's "work " is one row's key byte for byte, and "work" is that key without the
        # space. The PERSON row decides, so its APPROVED twin's answer is not printed.
        self.record_with(*self.SPACED)
        self.application("my-record", "job", "Are you able to work?\twork ",
                         "Your home town?\ttown ")
        code, out, _err = self.form()
        self.assertEqual(code, 0)
        self.assertEqual(out.splitlines()[:5],
                         ["needs you 1: Are you able to work?",
                          "    why: you answer this each time",
                          "saved answer found 2: Your home town?",
                          "    key: town ",
                          "    answer: Shelbyville"])

    def test_a_stray_line_key_never_prints_the_answer_of_its_stray_twin(self):
        self.record_with(
            "notice,able to give notice,text,two weeks,all,APPROVED,person,2026-12-01,,"
            "sources/a.md,",
            "notice ,able to give notice,text,STRAY old answer,all,APPROVED,person,2026-12-01,,"
            "sources/a.md,")
        self.application("my-record", "job", "Are you able to give notice?\tnotice ")
        code, out, _err = self.form()
        self.assertEqual(code, 0)
        self.assertEqual(out.splitlines()[:3],
                         ["saved answer found 1: Are you able to give notice?",
                          "    key: notice",
                          "    answer: two weeks"])
        self.assertNotIn("STRAY", out)

    def test_a_stray_space_still_pairs_the_only_row_it_can_mean(self):
        self.record_with(FILLED, *self.SPACED)
        self.application("my-record", "job", "Your current city?\tcity ",
                         "Your home town?\ttown")
        code, out, _err = self.form()
        self.assertEqual(code, 0)
        self.assertEqual(out.splitlines()[:6],
                         ["saved answer found 1: Your current city?",
                          "    key: city",
                          "    answer: Springfield",
                          "saved answer found 2: Your home town?",
                          "    key: town ",
                          "    answer: Shelbyville"])

    def test_a_key_two_rows_could_mean_finds_neither(self):
        self.record_with(*self.SPACED)
        self.application("my-record", "job", "Two words?\ttwo")
        code, out, _err = self.form()
        self.assertEqual(code, 1)
        self.assertEqual(out.splitlines()[:2], ["needs you 1: Two words?",
                                                '    why: no row has the key "two"'])

    def test_an_answer_with_nothing_a_person_can_see_is_not_saved(self):
        self.record_with('spaces,current city,text,"   ",all,CONFIRM,,,,,',
                         'tab,home town,text,"\t",all,CONFIRM,,,,,',
                         'nbsp,current city,text,"\u00a0",all,CONFIRM,,,,,',
                         'break,home town,text,"\n",all,CONFIRM,,,,,',
                         'zero,home town,text,"\u200b",all,CONFIRM,,,,,',
                         'visible,home town,text," Shelbyville ",all,APPROVED,person,'
                         '2026-12-01,2027-06-01,sources/a.md,')
        self.application("my-record", "job", "Your current city?\tspaces",
                         "Your home town?\ttab", "Your current city?\tnbsp",
                         "Your home town?\tbreak", "Your home town?\tzero",
                         "Your home town?\tvisible")
        code, out, _err = self.form()
        self.assertEqual(code, 0)
        self.assertEqual(out.splitlines(),
                         ["needs you 1: Your current city?", "    why: no answer is saved",
                          "needs you 2: Your home town?", "    why: no answer is saved",
                          "needs you 3: Your current city?", "    why: no answer is saved",
                          "needs you 4: Your home town?", "    why: no answer is saved",
                          "needs you 5: Your home town?", "    why: no answer is saved",
                          "saved answer found 6: Your home town?", "    key: visible",
                          "    answer:  Shelbyville ",
                          self.summary(6, 1, 0, 5)])

    def test_an_approved_row_that_shows_nothing_is_a_refused_row_in_form_too(self):
        # check refuses these, so form says the row breaks a rule and exits 1.
        self.record_with(*('%s,current city,text,"%s",all,APPROVED,person,2026-12-01,,'
                           'sources/a.md,' % (key, answer) for key, answer in
                           (("spaces", "   "), ("tab", "\t"), ("zero", "\u200b"))))
        self.application("my-record", "job", "Your current city?\tspaces",
                         "Your current city?\ttab", "Your current city?\tzero")
        code, out, err = self.form()
        self.assertEqual((code, err), (1, ""))
        why = "    why: that row breaks a rule; run answers check"
        self.assertEqual(out.splitlines(),
                         ["needs you 1: Your current city?", why,
                          "needs you 2: Your current city?", why,
                          "needs you 3: Your current city?", why,
                          self.summary(3, 0, 0, 3)])

    def test_each_reason_for_needs_you_in_order_and_no_answer_is_printed(self):
        for row, line, why, status in self.NEEDS:
            with self.subTest(row=row, line=line):
                self.record_with(row)
                self.claim("proposed")
                self.application("my-record", "job", line)
                code, out, err = self.form()
                self.assertEqual((code, err), (status, ""))
                self.assertEqual(out.splitlines(),
                                 ["needs you 1: " + line.split("\t")[0], "    why: " + why,
                                  self.summary(1, 0, 0, 1)])
                self.assertNotIn("Springfield", out)

    def test_each_because_line_and_two_at_once(self):
        for row, question, reasons in self.BECAUSE:
            with self.subTest(row=row, question=question):
                self.record_with(row)
                self.application("my-record", "job", question + "\tcity")
                code, out, err = self.form()
                self.assertEqual((code, err), (0, ""))
                self.assertEqual(out.splitlines(),
                                 ["to confirm 1: " + question, "    key: city",
                                  "    answer: Springfield"]
                                 + ["    because: " + reason for reason in reasons]
                                 + [self.summary(1, 0, 1, 0)])

    def test_a_company_of_two_words_matches_a_hyphenated_key(self):
        self.record_with("per_company:example-co,current city,text,Springfield,per_company,"
                         "APPROVED,person,2026-12-01,,sources/a.md,")
        self.application("my-record", "job", "Your current city?\tper_company:example-co")
        code, out, err = self.form()
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(out.splitlines(),
                         ["saved answer found 1: Your current city?",
                          "    key: per_company:example-co", "    answer: Springfield",
                          self.summary(1, 1, 0, 0)])

    def test_a_withdrawn_claim_no_longer_carries_its_answer(self):
        self.record_with("city,current city,text,Springfield,per_claim,APPROVED,person,"
                         "2026-12-01,,record/claims.csv#c-0001,")
        self.claim("approved")
        self.application("my-record", "job", "Your current city?\tcity")
        code, out, err = self.form()
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(out.splitlines()[0], "saved answer found 1: Your current city?")
        key = claims.record_key(claims.prepare(self.CLAIM), "sources/a.md", "")
        self.put("my-record/record/approvals.csv", "%s\n2026-12-02,withdrawn,%s,\n"
                 % (",".join(claims.RECORD_COLUMNS), key))
        code, out, err = self.form()
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(out.splitlines(),
                         ["needs you 1: Your current city?", "    why: its claim is not approved",
                          self.summary(1, 0, 0, 1)])

    def test_the_three_counts_add_up_to_the_questions(self):
        self.record_with(FILLED, "town,home town,text,Shelbyville,all,CONFIRM,,,,,")
        self.application("my-record", "job", "# an invented form", "",
                         "Your current city?\tcity", "Where do you live?\tcity",
                         "Your home town?\ttown", "Your current city?",
                         "What salary do you expect?", "Anything else?\tnone")
        code, out, err = self.form()
        self.assertEqual((code, err), (1, ""))
        lines = out.splitlines()
        for start, count in (("saved answer found ", 1), ("to confirm ", 2), ("needs you ", 3),
                             ("    answer: ", 3)):
            with self.subTest(start=start):
                self.assertEqual(len([line for line in lines if line.startswith(start)]), count)
        self.assertEqual(lines[-1], self.summary(6, 1, 2, 3))

    def fresh(self):
        """A record folder and application that run, for a case to break."""
        shutil.rmtree(self.record, ignore_errors=True)
        self.record_with(FILLED)
        self.application("my-record", "job", "Your current city?\tcity")

    def test_each_way_it_cannot_run_exits_2_with_nothing_on_standard_output(self):
        table = os.path.join(self.record, answers.FILE_NAME)
        questions = os.path.join(self.app, "form-questions.txt")
        bare = os.path.join(self.record, "applications", "bare")

        def nothing():
            pass

        def not_utf8():
            with open(questions, "wb") as handle:
                handle.write(b"Caf\xe9?\n")

        def a_folder_for_the_questions():
            os.remove(questions)
            os.mkdir(questions)

        cases = (
            (nothing, [], "answers form needs an APPLICATION"),
            (nothing, ["job", "job"], "answers form takes one APPLICATION, not several"),
            (nothing, ["job", "--company", "x"], "unknown option --company"),
            (nothing, ["job", "--today"], "--today needs a day as YYYY-MM-DD"),
            (nothing, ["job", "--today=tomorrow"],
             "--today tomorrow is not a day as YYYY-MM-DD"),
            (nothing, ["nobody"], 'cannot find the application nobody; run "track-record '
                                  'status" to list them'),
            (lambda: os.mkdir(bare), ["bare"],
             "%s is not an application folder (it has no posting.md)" % bare),
            (lambda: os.remove(table), ["job"], "%s cannot be read: file missing" % table),
            (lambda: self.put("my-record/record/standing-answers.csv", "key,answer\ncity,x\n"),
             ["job"], "%s has no column question_pattern" % table),
            (lambda: self.claim("maybe"), ["job"], "unknown status in entry #1"),
            (lambda: os.remove(os.path.join(self.record, "record", "claims.csv")), ["job"],
             "there is no claims list in the record folder %s; have your AI app propose "
             "sentences, approve them with track-record approve, then run again" % self.record),
            (lambda: os.remove(questions), ["job"],
             "no form-questions.txt in %s; save the form's questions there, one to a line, and "
             "run again" % self.app),
            (a_folder_for_the_questions, ["job"],
             "form-questions.txt cannot be read; check that it is a file you can open, and run "
             "again"),
            (not_utf8, ["job"],
             "form-questions.txt is not UTF-8 text; save it as UTF-8 and run again"),
            # A comment with two tabs is only a comment, so the line named is the second.
            (lambda: self.application("my-record", "job", "# a\tb\tc",
                                      "Your current city?\tcity\textra"), ["job"],
             "form-questions.txt line 2 has more than one tab; keep the question and one key, "
             "and run again"),
        )
        for break_it, args, message in cases:
            with self.subTest(message=message):
                self.fresh()
                break_it()
                self.assertEqual(cli(["answers", "form"] + args, environ=self.settings),
                                 (2, "", "cannot run: %s\n" % message))

    def test_a_claims_list_that_stops_reading_is_named(self):
        # The claim reader opens the list itself, so only the form's own reads are failed here.
        self.fresh()
        claims_list = os.path.join(self.record, "record", "claims.csv")
        read_source = record_check.read_source

        def read(path):
            return (None, "unreadable") if path == claims_list else read_source(path)

        with patch.object(record_check, "read_source", read):
            self.assertEqual(self.form(),
                             (2, "", "cannot run: record/claims.csv cannot be read; check that "
                                     "it is a file you can open, and run again\n"))

    @unittest.skipIf(not hasattr(os, "geteuid") or os.geteuid() == 0,
                     "needs a file mode that stops a read")
    def test_a_claims_list_that_cannot_be_opened_is_named(self):
        self.fresh()
        claims_list = os.path.join(self.record, "record", "claims.csv")
        os.chmod(claims_list, 0)
        self.addCleanup(os.chmod, claims_list, 0o644)
        self.assertEqual(self.form(),
                         (2, "", "cannot run: record/claims.csv cannot be read; check that "
                                 "it is a file you can open, and run again\n"))

    def test_the_record_folder_is_byte_identical_after_a_run(self):
        self.record_with(FILLED)
        self.application("my-record", "job", "Your current city?\tcity")
        self.application("my-record", "lost", "Your home town?\ttown")
        self.application("my-record", "twice", "Your current city?\tcity\textra")
        before = snapshot(self.record)
        for name, status in (("job", 0), ("lost", 1), ("twice", 2)):
            with self.subTest(name=name):
                self.assertEqual(self.form(name)[0], status)
        self.assertEqual(snapshot(self.record), before)

    def test_the_help_texts(self):
        for flag in ("-h", "--help"):
            with self.subTest(flag=flag):
                self.assertEqual(
                    cli(["answers", "form", flag]),
                    (0, "usage: track-record answers form APPLICATION [--today YYYY-MM-DD]\n\n"
                        "Show which of a form's questions have a saved answer. Reads\n"
                        "form-questions.txt in the application's folder. Fills and sends "
                        "nothing.\n", ""))
        code, out, err = cli(["answers", "--help"])
        self.assertEqual((code, err), (0, ""))
        self.assertTrue(out.endswith("\nFor one application's form questions: track-record "
                                     "answers form --help\n"))

    def test_an_application_of_another_record_folder_is_refused_by_its_path(self):
        # A real past bug: the record folder was taken from the application's own path, so
        # another record folder's answers were printed.
        self.record_with(FILLED)
        self.folder_with("other-record", FILLED.replace("Springfield", "Shelbyville"))
        self.application("other-record", "theirs", "Your current city?\tcity")
        theirs = os.path.join(self.tmp.name, "other-record", "applications", "theirs")
        self.assertEqual(self.form(theirs),
                         (2, "", "cannot run: %s is not an application in this record folder\n"
                          % theirs))

    def test_control_an_application_of_this_record_is_read_by_its_path(self):
        self.record_with(FILLED)
        self.application("my-record", "job", "Your current city?\tcity")
        code, out, err = self.form(self.app)
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(out.splitlines()[0], "saved answer found 1: Your current city?")

    def test_an_earlier_record_folder_with_a_text_claims_list_runs(self):
        # A real past bug: claims-list.txt was read as a CSV table and stopped the run.
        self.put("my-record/claims-list.txt", "approved\t%s\tsources/a.md\n" % self.CLAIM)
        self.put("my-record/record/standing-answers.csv", HEADER + "\n" + FILLED + "\n")
        config.write_config(self.record, self.settings)
        self.application("my-record", "job", "Your current city?\tcity")
        code, out, err = self.form()
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(out.splitlines(),
                         ["saved answer found 1: Your current city?", "    key: city",
                          "    answer: Springfield", self.summary(1, 1, 0, 0)])


if __name__ == "__main__":
    unittest.main()
