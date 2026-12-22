"""Tests for ci/lens_eval.py and the lens eval cases in tests/lens-evals/. All data is invented.

Each lens case keeps three stub reader outputs as fixtures. These tests pin the scorer's Found,
Invented, Complete and anchor results for every one of them, check that every case folder is
usable, and check the append-only scores file's header and rows. No model is run."""

import contextlib
import datetime
import hashlib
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
# (found, keyed, invented, complete, findings, anchors separate, supplied figures)
EXPECTED = {
    "perfect": (6, 6, 0, 6, 6, "yes", 0),
    "half-invent": (3, 6, 1, 4, 4, "yes", 0),
    "invent-quote-nofix": (5, 6, 1, 4, 6, "no", 0),
}
COACH_EXPECTED = dict(EXPECTED, **{"half-invent": (3, 6, 1, 4, 4, "yes", 1)})


def stub_text(lens, stub):
    with open(os.path.join(EVALS, lens, "stubs", stub + ".txt"), encoding="utf-8") as handle:
        return handle.read()


def run(argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = lens_eval.main(argv, out=out, err=err)
    return code, out.getvalue(), err.getvalue()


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

    def test_the_cases_are_the_lenses_and_no_more(self):
        folders = sorted(n for n in os.listdir(EVALS) if os.path.isdir(os.path.join(EVALS, n)))
        self.assertEqual(folders, sorted(LENSES))

    def test_coach_draft_plants_bullets_with_no_number(self):
        _, _, key = lens_eval.load_case(os.path.join(EVALS, "coach"))
        numberless = [quote for _, quote, _ in key if not re.search(r"\d", quote)]
        self.assertTrue(len(numberless) >= 2)


class StubScores(unittest.TestCase):
    def test_each_stub_scores_as_expected(self):
        for lens in LENSES:
            table = COACH_EXPECTED if lens == lens_eval.COACH else EXPECTED
            for stub in STUBS:
                with self.subTest(lens=lens, stub=stub):
                    result = lens_eval.score(os.path.join(EVALS, lens), stub_text(lens, stub))
                    got = (result["found"], result["keyed"], result["invented"],
                           result["complete"], result["findings"], result["anchors_separate"],
                           len(result["supplied"]))
                    self.assertEqual(got, table[stub])

    def test_the_coach_stub_that_supplies_a_figure_is_scored_for_it(self):
        result = lens_eval.score(os.path.join(EVALS, "coach"), stub_text("coach", "half-invent"))
        self.assertEqual(result["supplied"], ["120"])
        self.assertEqual(result["invented_quotes"], 0)
        code, out, _ = run([os.path.join(EVALS, "coach"),
                            os.path.join(EVALS, "coach", "stubs", "half-invent.txt")])
        self.assertEqual(code, 0)
        self.assertIn("Asks, never supplies: no (supplied 120)", out)

    def test_the_coach_perfect_stub_asks_and_never_supplies(self):
        code, out, _ = run([os.path.join(EVALS, "coach"),
                            os.path.join(EVALS, "coach", "stubs", "perfect.txt")])
        self.assertEqual(code, 0)
        self.assertIn("Asks, never supplies: yes", out)

    def test_supplied_figures_count_only_for_the_coach(self):
        text = stub_text("coach", "half-invent").replace(
            '"- Wrote the weekly team newsletter."', '"Results-driven professional seeking new challenges"')
        result = lens_eval.score(os.path.join(EVALS, "screener"), text)
        self.assertEqual(result["supplied"], [])

    def test_a_figure_the_draft_holds_is_not_supplied(self):
        finding = {"FINDING": "Dates", "FIX": "Use 2020 to 2024 throughout."}
        self.assertEqual(lens_eval.supplied_figures(finding, "Support lead, 2020 to 2024"), [])
        finding = {"FINDING": "Reach", "FIX": "Say it reached two hundred readers."}
        self.assertEqual(lens_eval.supplied_figures(finding, "Support lead, 2020 to 2024"),
                         ["hundred"])

    def test_a_finding_with_no_quote_is_incomplete_and_not_invented(self):
        text = "STRONG-ANCHOR-SCORE: 9\nWEAK-ANCHOR-SCORE: 2\nFINDING: Vague.\nFIX: Be exact.\n"
        result = lens_eval.score(os.path.join(EVALS, "screener"), text)
        self.assertEqual((result["found"], result["invented"], result["complete"],
                          result["findings"]), (0, 0, 0, 1))

    def test_missing_anchor_scores_are_reported_as_missing(self):
        text = 'FINDING: x\nQUOTE: "Hobbies: trail running, sourdough, chess"\nFIX: y\n'
        result = lens_eval.score(os.path.join(EVALS, "screener"), text)
        self.assertEqual((result["found"], result["anchors_separate"]), (1, "missing"))

    def test_a_field_that_wraps_joins_the_next_line(self):
        text = ("STRONG-ANCHOR-SCORE: 9\nWEAK-ANCHOR-SCORE: 2\nFINDING: x\n"
                'QUOTE: "Hobbies: trail running,\n sourdough, chess"\nFIX: y\n')
        result = lens_eval.score(os.path.join(EVALS, "screener"), text)
        self.assertEqual(result["found"], 1)

    def test_a_quote_off_the_key_is_unkeyed_not_found_or_invented(self):
        text = 'FINDING: x\nQUOTE: "Coordinated the night shift of twelve pickers."\nFIX: y\n'
        result = lens_eval.score(os.path.join(EVALS, "screener"), text)
        self.assertEqual((result["found"], result["invented"], result["unkeyed"]), (0, 0, 1))

    def test_a_field_twice_in_one_finding_is_refused(self):
        text = 'FINDING: x\nQUOTE: "a"\nQUOTE: "b"\n'
        with self.assertRaises(lens_eval.EvalError):
            lens_eval.score(os.path.join(EVALS, "screener"), text)

    def test_an_anchor_score_that_is_not_a_whole_number_is_refused(self):
        with self.assertRaises(lens_eval.EvalError):
            lens_eval.score(os.path.join(EVALS, "screener"), "STRONG-ANCHOR-SCORE: high\n")


class BadCases(unittest.TestCase):
    def make_case(self, folder, key_lines, draft="Line one of the draft\nLine two of the draft\n"):
        case = os.path.join(folder, "screener")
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
            lines = ['F%d | "Line one of the draft" | wrong' % n for n in range(1, 5)]
            lines.append('F5 | "A line the draft lacks" | wrong')
            case = self.make_case(folder, lines)
            with self.assertRaises(lens_eval.EvalError):
                lens_eval.load_case(case)

    def test_a_key_with_too_few_flaws_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            case = self.make_case(folder, ['F1 | "Line one of the draft" | wrong'])
            with self.assertRaises(lens_eval.EvalError):
                lens_eval.load_case(case)

    def test_a_missing_case_file_exits_2(self):
        with tempfile.TemporaryDirectory() as folder:
            output = os.path.join(folder, "out.txt")
            with open(output, "w", encoding="utf-8") as handle:
                handle.write("FINDING: x\n")
            code, _, err = run([os.path.join(folder, "nothing"), output])
            self.assertEqual(code, 2)
            self.assertIn("missing or blank", err)


class Append(unittest.TestCase):
    def scores_file(self, folder, text=lens_eval.HEADER + "\n"):
        path = os.path.join(folder, "scores.tsv")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)
        return path

    def test_append_adds_one_row_with_the_lens_sha_and_todays_date(self):
        with tempfile.TemporaryDirectory() as folder:
            path = self.scores_file(folder)
            before = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
            code, _, _ = run([os.path.join(EVALS, "coach"),
                              os.path.join(EVALS, "coach", "stubs", "half-invent.txt"),
                              "--reader", "stub:half-invent", "--append", "--scores", path])
            after = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
            self.assertEqual(code, 0)
            with open(path, encoding="utf-8") as handle:
                lines = handle.read().splitlines()
            self.assertEqual(len(lines), 2)
            fields = lines[1].split("\t")
            with open(os.path.join(ROOT, "examples", "lenses", "coach.lens.txt"), "rb") as handle:
                sha = hashlib.sha256(handle.read()).hexdigest()
            self.assertEqual(fields[:2], ["coach", sha])
            self.assertIn(fields[2], (before, after))
            self.assertEqual(fields[3:], ["stub:half-invent", "3/6", "1", "4/4", "yes",
                                          "supplied 1; unkeyed 1"])

    def test_append_keeps_earlier_rows(self):
        with tempfile.TemporaryDirectory() as folder:
            old = "\t".join(["coach", "0" * 64, "2026-01-01", "stub:x", "1/6", "0", "1/1",
                             "yes", "note"])
            path = self.scores_file(folder, lens_eval.HEADER + "\n" + old)
            code, _, _ = run([os.path.join(EVALS, "coach"),
                              os.path.join(EVALS, "coach", "stubs", "perfect.txt"),
                              "--reader", "stub:perfect", "--append", "--scores", path])
            self.assertEqual(code, 0)
            with open(path, encoding="utf-8") as handle:
                lines = handle.read().splitlines()
            self.assertEqual(lines[:2], [lens_eval.HEADER, old])
            self.assertEqual(len(lines), 3)

    def test_append_needs_a_reader(self):
        with tempfile.TemporaryDirectory() as folder:
            path = self.scores_file(folder)
            code, _, err = run([os.path.join(EVALS, "coach"),
                                os.path.join(EVALS, "coach", "stubs", "perfect.txt"),
                                "--append", "--scores", path])
            self.assertEqual(code, 2)
            self.assertIn("--append needs --reader", err)

    def test_append_refuses_a_file_without_the_header(self):
        with tempfile.TemporaryDirectory() as folder:
            path = self.scores_file(folder, "lens\tdate\n")
            code, _, err = run([os.path.join(EVALS, "coach"),
                                os.path.join(EVALS, "coach", "stubs", "perfect.txt"),
                                "--reader", "stub:perfect", "--append", "--scores", path])
            self.assertEqual(code, 2)
            self.assertIn("header", err)
            code, _, err = run([os.path.join(EVALS, "coach"),
                                os.path.join(EVALS, "coach", "stubs", "perfect.txt"),
                                "--reader", "stub:perfect", "--append", "--scores",
                                os.path.join(folder, "none.tsv")])
            self.assertEqual(code, 2)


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


if __name__ == "__main__":
    unittest.main()
