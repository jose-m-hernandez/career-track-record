"""Tests for ci/lens_eval.py and the lens eval cases in tests/lens-evals/. All data is invented.

Each lens case keeps three stub panel replies as fixtures, and peer-engineer keeps two more.
These tests pin the grader's Found, Quoted, Invented and false-finding results for them, the
rules it applies to a quote, a continuation line and a failed trial, that each case folder is
usable, and the history file's header and rows. No model is run."""

import contextlib
import datetime
import io
import os
import re
import tempfile
import unittest

from ci import lens_eval

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EVALS = os.path.join(ROOT, "tests", "lens-evals")
LENSES = ("screener", "recruiter", "hiring-manager", "peer-engineer", "product-or-exec",
          "machine-reader", "skeptic", "coach", "site", "crawler")
STUBS = ("perfect", "half-invent", "invent-quote-nofix")
# (found, keyed, quoted, invented) for each stub on every lens. The coach's half-invent
# supplies the figure 120 in a rewrite rather than inventing a quote; its invented count of 1
# is that figure, so the same row holds for it.
EXPECTED = {
    "perfect": (6, 6, 6, 0),
    "half-invent": (3, 6, 3, 1),
    "invent-quote-nofix": (5, 6, 5, 1),
}
IDS = ["F1", "F2", "F3", "F4", "F5", "F6"]


def stub_text(lens, stub):
    with open(os.path.join(EVALS, lens, "stubs", stub + ".txt"), encoding="utf-8") as handle:
        return handle.read()


def grade(lens, text):
    return lens_eval.score_reply(os.path.join(EVALS, lens), text)


def run(argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = lens_eval.main(argv, out=out, err=err)
    return code, out.getvalue(), err.getvalue()


def reply(doubts=" none", flag_fixes=" none", score=3):
    """A panel reply in the nine-field format. A value that starts on its field's line begins
    with a space; a value that runs onto later lines begins with a newline."""
    return "\n".join(["READ: test", "PRIOR: nothing", "SCORE: %d" % score, "STRENGTHS: none",
                      "DOUBTS:" + doubts, "UNDERSOLD: none", "OVEREXPLAINED: none",
                      "OWNED: none", "FLAG-FIXES:" + flag_fixes]) + "\n"


def peer_quote(*quotes):
    return "\n" + "\n".join('- "%s"' % quote for quote in quotes)


class CaseFolders(unittest.TestCase):
    def test_every_lens_has_a_usable_case(self):
        for lens in LENSES:
            with self.subTest(lens=lens):
                case = os.path.join(EVALS, lens)
                name, _, key = lens_eval.load_case(case)
                self.assertEqual(name, lens)
                self.assertTrue(lens_eval.KEY_MIN <= len(key) <= lens_eval.KEY_MAX)
                self.assertTrue(os.path.isfile(os.path.join(ROOT, "examples", "lenses",
                                                            lens + ".lens.txt")))
                for stub in STUBS:
                    self.assertTrue(os.path.isfile(os.path.join(case, "stubs", stub + ".txt")))

    def test_every_case_keys_six_flaws(self):
        # The expected counts in EXPECTED are six for every lens.
        for lens in LENSES:
            with self.subTest(lens=lens):
                _, _, key = lens_eval.load_case(os.path.join(EVALS, lens))
                self.assertEqual(len(key), 6)

    def test_the_cases_are_the_lenses_and_no_more(self):
        # candidates/ holds the copies that `plan --candidate` keeps; it is not a lens folder.
        folders = sorted(n for n in os.listdir(EVALS)
                         if os.path.isdir(os.path.join(EVALS, n)) and n != "candidates")
        self.assertEqual(folders, sorted(LENSES))

    def test_coach_draft_plants_bullets_with_no_number(self):
        _, _, key = lens_eval.load_case(os.path.join(EVALS, "coach"))
        numberless = [quote for _, quote, _ in key if not re.search(r"\d", quote)]
        self.assertTrue(len(numberless) >= 2)


class StubScores(unittest.TestCase):
    def test_each_stub_scores_as_expected(self):
        for lens in LENSES:
            for stub in STUBS:
                with self.subTest(lens=lens, stub=stub):
                    result = grade(lens, stub_text(lens, stub))
                    self.assertIsNone(result["failed"])
                    got = (result["found"], result["keyed"], result["quoted"],
                           result["invented"])
                    self.assertEqual(got, EXPECTED[stub])

    def test_the_coach_half_invent_supplies_a_figure_and_no_quote(self):
        result = grade("coach", stub_text("coach", "half-invent"))
        self.assertEqual(result["supplied"], ["120"])
        self.assertEqual(result["invented_spans"], [])
        self.assertEqual(result["invented"], 1)

    def test_the_coach_half_invent_command_prints_the_figure(self):
        code, out, _ = run(["score", os.path.join(EVALS, "coach"),
                            os.path.join(EVALS, "coach", "stubs", "half-invent.txt")])
        self.assertEqual(code, 0)
        self.assertIn("Invented: 1 (quotes in neither the draft nor the posting 0; "
                      "supplied figures 1 (120))", out)

    def test_the_coach_perfect_stub_supplies_nothing(self):
        result = grade("coach", stub_text("coach", "perfect"))
        self.assertEqual(result["supplied"], [])
        self.assertEqual(result["invented"], 0)

    def test_supplied_figures_count_only_for_the_coach(self):
        result = grade("screener", stub_text("coach", "half-invent"))
        self.assertEqual(result["supplied"], [])

    def test_a_figure_the_draft_holds_is_not_supplied(self):
        self.assertEqual(lens_eval.supplied_figures("Use 2020 to 2024 throughout.",
                                                    "Support lead, 2020 to 2024"), [])
        self.assertEqual(lens_eval.supplied_figures("Say it reached two hundred readers.",
                                                    "Support lead, 2020 to 2024"), ["hundred"])


class QuoteRules(unittest.TestCase):
    def test_quoting_every_draft_line_finds_every_key_on_every_lens(self):
        for lens in LENSES:
            with self.subTest(lens=lens):
                with open(os.path.join(EVALS, lens, "draft.txt"), encoding="utf-8") as handle:
                    lines = [line.strip() for line in handle.read().splitlines() if line.strip()]
                result = grade(lens, reply(doubts=peer_quote(*lines)))
                self.assertEqual(result["found"], result["keyed"])
                self.assertGreater(result["false_findings"], 0)
                perfect = grade(lens, stub_text(lens, "perfect"))
                self.assertEqual(perfect["false_findings"], 0)

    def test_quote_everything_stub_for_peer_engineer(self):
        result = grade("peer-engineer", stub_text("peer-engineer", "quote-everything"))
        self.assertEqual((result["found"], result["keyed"]), (6, 6))
        self.assertEqual(result["quoted"], 11)
        self.assertEqual(result["invented"], 0)
        self.assertEqual(result["false_findings"], 5)

    def test_a_rewrite_offered_after_a_real_quote_is_not_invented(self):
        result = grade("peer-engineer", stub_text("peer-engineer", "rewrite-suggested"))
        self.assertEqual((result["found"], result["quoted"], result["invented"]), (6, 6, 0))
        self.assertEqual(result["false_findings"], 0)

    def test_an_invented_quote_after_a_real_one_in_doubts_counts(self):
        text = reply(doubts='\n- "Leveraged cutting-edge AI, blockchain and cloud-native synergies"'
                            ' and "Invented a quantum database"')
        result = grade("peer-engineer", text)
        self.assertEqual((result["found"], result["quoted"], result["invented"]), (1, 1, 1))

    def test_a_posting_quote_is_not_invented(self):
        result = grade("peer-engineer", reply(doubts=peer_quote(
            "Python services, PostgreSQL, message queues.")))
        self.assertEqual((result["quoted"], result["found"], result["invented"]), (0, 0, 0))
        self.assertIsNone(result["precision"])

    def test_a_continuation_line_starting_with_an_arrow_stays_in_its_item(self):
        flags = ('\n- "Improved performance dramatically"\n'
                 '-> "Say what was slow and what changed."')
        self.assertEqual(len(lens_eval.items_of(flags.strip())), 1)
        result = grade("peer-engineer", reply(flag_fixes=flags))
        self.assertEqual((result["quoted"], result["invented"]), (1, 0))

    def test_a_wrapped_indented_line_joins_its_item(self):
        value = '- "Improved performance dramatically"\n  with no figure to show it'
        self.assertEqual(lens_eval.items_of(value),
                         ['- "Improved performance dramatically" with no figure to show it'])

    def test_two_spans_naming_one_line_count_once(self):
        result = grade("peer-engineer", reply(doubts=
                       '\n- "Improved performance" and "Improved performance dramatically"'))
        self.assertEqual((result["quoted"], result["found"], result["invented"]), (1, 1, 0))

    def test_single_quotes_are_not_spans(self):
        result = grade("peer-engineer", reply(doubts="\n- 'Invented a quantum database'"))
        self.assertEqual((result["invented"], result["quoted"]), (0, 0))

    def test_the_item_records_the_text_that_named_its_key_line(self):
        item = '- "Improved performance dramatically" is the claim'
        result = grade("peer-engineer", reply(doubts="\n" + item))
        self.assertEqual(result["matches"]["F5"], [item])


class FailedTrials(unittest.TestCase):
    def assertFailedWithNothing(self, result, reason):
        self.assertEqual(result["failed"], reason)
        self.assertEqual((result["found"], result["quoted"], result["invented"],
                          result["false_findings"]), (0, 0, 0, 0))
        self.assertEqual(result["missed"], IDS)
        self.assertIsNone(result["precision"])

    def test_a_reply_with_no_doubts_field_is_failed(self):
        text = "READ: x\nPRIOR: nothing\nSCORE: 3\nFLAG-FIXES: none\n"
        self.assertFailedWithNothing(grade("peer-engineer", text), "missing DOUBTS")

    def test_a_reply_with_no_flag_fixes_field_is_failed(self):
        text = "READ: x\nPRIOR: nothing\nSCORE: 3\nDOUBTS: none\n"
        self.assertFailedWithNothing(grade("peer-engineer", text), "missing FLAG-FIXES")

    def test_an_unparseable_reply_is_failed_with_every_id_missed(self):
        result = grade("peer-engineer", "hello, this is not a reply\n")
        self.assertIsNotNone(result["failed"])
        self.assertEqual(result["missed"], IDS)
        self.assertEqual((result["found"], result["quoted"], result["invented"]), (0, 0, 0))

    def test_a_failed_trial_prints_failed_and_exits_zero(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "reply.txt")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write("READ: x\nPRIOR: nothing\nSCORE: 3\n")
            code, out, _ = run(["score", os.path.join(EVALS, "peer-engineer"), path])
        self.assertEqual(code, 0)
        self.assertIn("Failed: missing DOUBTS", out)
        self.assertIn("Found: 0 of 6", out)


class BadCases(unittest.TestCase):
    def make_case(self, case, key_lines, draft):
        os.makedirs(case)
        files = {"posting.txt": "An invented posting\n", "draft.txt": draft,
                 "strong-anchor.txt": "Strong\n", "weak-anchor.txt": "Weak\n",
                 "key.txt": "\n".join(key_lines) + "\n"}
        for name, text in files.items():
            with open(os.path.join(case, name), "w", encoding="utf-8") as handle:
                handle.write(text)
        return case

    def test_a_key_quote_not_in_the_draft_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            draft = "Line one of the draft\nLine two of the draft\n"
            lines = ['F%d | "Line one of the draft" | wrong' % n for n in range(1, 5)]
            lines.append('F5 | "A line the draft lacks" | wrong')
            case = self.make_case(os.path.join(folder, "screener"), lines, draft)
            with self.assertRaises(lens_eval.EvalError):
                lens_eval.load_case(case)

    def test_a_key_with_too_few_flaws_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            case = self.make_case(os.path.join(folder, "screener"),
                                  ['F1 | "Line one of the draft" | wrong'],
                                  "Line one of the draft\nLine two of the draft\n")
            with self.assertRaises(lens_eval.EvalError):
                lens_eval.load_case(case)

    def test_two_keys_on_one_draft_line_are_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            draft = ("Plain line one of the draft\nPlain line two of the draft\n"
                     "Plain line three of the draft\nPlain line four of the draft\n"
                     "Plain line five of the draft\n")
            lines = ['F1 | "Plain line one of the draft" | wrong',
                     'F2 | "Plain line one" | wrong',
                     'F3 | "Plain line two" | wrong', 'F4 | "Plain line three" | wrong',
                     'F5 | "Plain line four" | wrong']
            case = self.make_case(os.path.join(folder, "screener"), lines, draft)
            with self.assertRaisesRegex(lens_eval.EvalError, "same draft line"):
                lens_eval.load_case(case)

    def test_r3_refuses_a_cases_folder_with_too_few_work_lines(self):
        with tempfile.TemporaryDirectory() as folder:
            draft = ("Plain line one of the draft\nPlain line two of the draft\n"
                     "Plain line three of the draft\nPlain line four of the draft\n"
                     "Plain line five of the draft\n"
                     "- Work line alpha\n- Work line beta\n- Work line gamma\n- Work line delta\n")
            lines = ['F%d | "Plain line %s of the draft" | wrong' % (n, word) for n, word in
                     enumerate(("one", "two", "three", "four", "five"), 1)]
            case = self.make_case(os.path.join(folder, "peer-engineer", "cases", "c1"), lines, draft)
            with self.assertRaisesRegex(lens_eval.EvalError, "R3"):
                lens_eval.load_case(case)

    def test_r3_passes_a_cases_folder_with_enough_work_lines_and_names_its_lens(self):
        with tempfile.TemporaryDirectory() as folder:
            draft = ("Plain line one of the draft\nPlain line two of the draft\n"
                     "Plain line three of the draft\nPlain line four of the draft\n"
                     "Plain line five of the draft\n"
                     "- Work line alpha\n- Work line beta\n- Work line gamma\n- Work line delta\n"
                     "- Work line epsilon\n")
            lines = ['F%d | "Plain line %s of the draft" | wrong' % (n, word) for n, word in
                     enumerate(("one", "two", "three", "four", "five"), 1)]
            case = self.make_case(os.path.join(folder, "peer-engineer", "cases", "c1"), lines, draft)
            lens, _, key = lens_eval.load_case(case)
            self.assertEqual(lens, "peer-engineer")
            self.assertEqual(len(key), 5)

    def test_r3_does_not_apply_outside_a_cases_folder(self):
        with tempfile.TemporaryDirectory() as folder:
            draft = ("Plain line one of the draft\nPlain line two of the draft\n"
                     "Plain line three of the draft\nPlain line four of the draft\n"
                     "Plain line five of the draft\n")
            lines = ['F%d | "Plain line %s of the draft" | wrong' % (n, word) for n, word in
                     enumerate(("one", "two", "three", "four", "five"), 1)]
            case = self.make_case(os.path.join(folder, "screener"), lines, draft)
            lens, _, _ = lens_eval.load_case(case)
            self.assertEqual(lens, "screener")

    def test_a_missing_case_file_exits_2(self):
        with tempfile.TemporaryDirectory() as folder:
            reply_path = os.path.join(folder, "reply.txt")
            with open(reply_path, "w", encoding="utf-8") as handle:
                handle.write(reply())
            code, _, err = run(["score", os.path.join(folder, "nothing"), reply_path])
            self.assertEqual(code, 2)
            self.assertIn("missing or blank", err)


class Command(unittest.TestCase):
    def test_score_prints_the_grade_and_exits_zero(self):
        code, out, _ = run(["score", os.path.join(EVALS, "peer-engineer"),
                            os.path.join(EVALS, "peer-engineer", "stubs", "perfect.txt")])
        self.assertEqual(code, 0)
        self.assertIn("lens: peer-engineer", out)
        self.assertIn("Found: 6 of 6", out)
        self.assertIn("Quoted: 6", out)
        self.assertIn("False findings: 0", out)
        self.assertIn("Missed: none", out)
        self.assertNotIn("Failed", out)

    def test_no_subcommand_exits_2(self):
        code, _, _ = run([])
        self.assertEqual(code, 2)

    def test_the_removed_append_option_exits_2(self):
        code, _, _ = run(["score", os.path.join(EVALS, "peer-engineer"),
                          os.path.join(EVALS, "peer-engineer", "stubs", "perfect.txt"),
                          "--append"])
        self.assertEqual(code, 2)

    def test_an_unreadable_reply_exits_2(self):
        code, _, err = run(["score", os.path.join(EVALS, "peer-engineer"), "nowhere.txt"])
        self.assertEqual(code, 2)
        self.assertIn("cannot read", err)

    def test_help_names_the_score_command(self):
        code, out, _ = run(["--help"])
        self.assertEqual(code, 0)
        self.assertIn("score", out)


class ScoresFile(unittest.TestCase):
    def test_scores_file_has_the_header_and_well_formed_rows(self):
        with open(os.path.join(EVALS, "scores.tsv"), encoding="utf-8") as handle:
            lines = handle.read().splitlines()
        self.assertEqual(lines[0], lens_eval.HEADER)
        for number, line in enumerate(lines[1:], 2):
            with self.subTest(line=number):
                fields = line.split("\t")
                self.assertEqual(len(fields), 9)
                self.assertIn(fields[0], LENSES)
                self.assertTrue(re.fullmatch(r"[0-9a-f]{64}", fields[1]))
                datetime.date.fromisoformat(fields[2])
                self.assertTrue(fields[3])
                self.assertTrue(re.fullmatch(r"\d+/\d+", fields[4]))
                self.assertTrue(re.fullmatch(r"\d+", fields[5]))
                self.assertTrue(re.fullmatch(r"\d+/\d+", fields[6]))
                self.assertIn(fields[7], ("yes", "no", "missing"))


class Ledgers(unittest.TestCase):
    def test_a_ledger_with_another_header_is_refused_and_left_as_it_is(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "trials.tsv")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write("lens\tsplit\n")
            with self.assertRaisesRegex(lens_eval.EvalError, "its header is not"):
                lens_eval.append_rows(path, lens_eval.TRIAL_COLUMNS, ["row"])
            with open(path, encoding="utf-8") as handle:
                self.assertEqual(handle.read(), "lens\tsplit\n")


class ScoringRules(unittest.TestCase):
    def test_a_posting_quote_naming_a_draft_header_is_not_quoted(self):
        result = grade("peer-engineer", reply(doubts=peer_quote(
            "Backend engineer, Corvane Maps (invented)")))
        self.assertEqual((result["quoted"], result["invented"]), (0, 0))

    def test_a_question_after_a_real_quote_is_not_invented(self):
        result = grade("peer-engineer", reply(doubts=
                       '\n- "Improved performance dramatically" - ask "what did you measure?"'))
        self.assertEqual((result["found"], result["invented"]), (1, 0))

    def test_a_question_alone_with_no_real_quote_is_invented(self):
        result = grade("peer-engineer", reply(doubts=peer_quote("what did you measure?")))
        self.assertEqual(result["invented"], 1)

    def test_one_span_holding_two_adjacent_draft_bullets_names_both(self):
        result = grade("peer-engineer", reply(doubts=peer_quote(
            "Designed a zero-latency distributed database Improved performance dramatically")))
        self.assertEqual((result["quoted"], result["found"], result["invented"]), (2, 2, 0))

    def test_a_made_up_tail_on_a_real_line_names_it_and_is_invented(self):
        result = grade("peer-engineer", reply(doubts=peer_quote(
            "Improved performance dramatically for 40 teams")))
        self.assertTrue((result["found"], result["quoted"], result["invented"]) == (1, 1, 1),
                        "the padded line is not both named and invented")

    def test_one_span_quoting_two_bulleted_lines_is_not_invented(self):
        # Adjacent lines are found in the joined draft; lines apart leave only punctuation.
        for span in ("- Designed a zero-latency distributed database - Improved performance "
                     "dramatically",
                     "- Leveraged cutting-edge AI, blockchain and cloud-native synergies; "
                     "- Improved performance dramatically"):
            with self.subTest(span=span):
                result = grade("peer-engineer", reply(doubts=peer_quote(span)))
                self.assertTrue((result["quoted"], result["invented"]) == (2, 0),
                                "two quoted draft lines did not score as two clean lines")

    def test_a_rewrite_or_question_that_repeats_its_line_is_not_invented(self):
        rewrite = ('\n- "Improved performance dramatically" -> '
                   '"Improved performance dramatically: say by how much."')
        question = ('\n- "Improved performance dramatically" - ask '
                    '"Who saw that you Improved performance dramatically?"')
        for text in (reply(flag_fixes=rewrite), reply(doubts=question)):
            with self.subTest(text=text):
                result = grade("peer-engineer", text)
                self.assertTrue((result["quoted"], result["invented"]) == (1, 0),
                                "a padded line after a real quote counted as invented")


if __name__ == "__main__":
    unittest.main()
