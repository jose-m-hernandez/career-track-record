"""Tests for revision 3 of the Reader A/B spec (docs/specs/reader-ab.md). All data here is invented."""

import hashlib
import os
import shutil
import sys
import unittest
from fractions import Fraction

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from career_track_record import ab  # noqa: E402
from tests.test_ab import (  # noqa: E402
    EIGHT, PREFER_GLANCE, SCOPE, SIX, TOO_LONG, TWO, WITHOUT_GLANCE, WRITE_TOO_LONG, Setup,
    items)

NB = ["r1 | fake | family m1", "r2 | fake | not-blind | family m2"]
THREE = "SUPPORTED if skills-top preferred in 3 or more; otherwise INCONCLUSIVE"
REFUTED_AT_TWO = "REFUTED if base preferred in 2 or more; otherwise INCONCLUSIVE"
P = "ninety minutes"
WEAK_VERSIONS = ["base | base.txt | drafted-by user", "skills-top | skills-top.txt | drafted-by user",
                 "base-weak | base-weak.txt | drafted-by user"]
SENSITIVITY = dict(versions=WEAK_VERSIONS, sensitivity="base vs base-weak",
                   sensitivity_scope=["^hours to "])
SKILLS_SIX = "SUPPORTED if skills-top preferred in 6 of 6; otherwise INCONCLUSIVE"
GOLDEN = os.path.join(ROOT, "tests", "fixtures", "ab", "golden")
AB_PROMPT_SHA256_0_7_0 = "567b9bc16d86abfe4af935a844e28a1b6d2d257aa4f93b6ab3de8e97ce1fdd14"

GOLDEN_PLANS = {
    "10-1": dict(hypotheses=[SIX], fake_reader=[PREFER_GLANCE]),
    "10-8": dict(hypotheses=[SIX], fake_reader=[PREFER_GLANCE]
                 + items("random seed 1 non-tie", arm="aa", strength="strongly")),
    "10-9": dict(hypotheses=[SIX], fake_reader=[PREFER_GLANCE, "omit PREFER | read 1"]),
    "10-11": dict(hypotheses=[SIX], mechanisms=[TOO_LONG],
                  fake_reader=items(WRITE_TOO_LONG, reads=EIGHT)),
}


class BlindOnlyCase(unittest.TestCase):
    def done(self, **overrides):
        overrides.setdefault("hypotheses", [SIX])
        s = Setup(self, **overrides)
        result = s.frozen_run()
        return s, result, s.result_lines()

    def test_10_71_six_of_six_is_inconclusive_with_three_blind_reads(self):
        # 0.7.0: hypothesis h1 verdict: SUPPORTED [not blind: 3 of 6 valid reads]
        s, result, lines = self.done(readers=NB, fake_reader=[PREFER_GLANCE])
        self.assertIn("reads blind readers c1: valid=6 base=0 skills-top=6 tie=0", lines)
        self.assertIn("reads not-blind readers c1: valid=6 base=0 skills-top=6 tie=0", lines)
        self.assertIn("hypothesis h1 pair counts: valid=3 base=0 skills-top=3 tie=0", lines)
        self.assertIn("hypothesis h1 verdict: INCONCLUSIVE [not blind: 6 reads left out]", lines)
        self.assertIn("A/A gate: passed (0 of 6 valid A/A reads non-TIE, at any strength; "
                      "threshold 1/2)", lines)
        self.assertIn("hypothesis h1 evidence: skills-top 3 of 3 non-TIE paired picks, 0 TIE; "
                      "p = 0.2500 two-sided (reads may be correlated; may be too small); "
                      "95% interval 0.438 to 1.000", lines)
        self.assertFalse([x for x in lines if x.startswith("hypothesis h1 reason:")])
        self.assertFalse([x for x in lines if x.startswith("hypothesis h1 flag:")])
        self.assertEqual(result.exit_code, 0)

    def test_or_more_clause_loses_the_not_blind_picks(self):
        # 0.7.0: hypothesis h1 verdict: REFUTED [not blind: 3 of 6 valid reads]
        s, result, lines = self.done(
            readers=NB, fake_reader=items(WITHOUT_GLANCE, reads=[1, 2, 3, 4, 7, 8, 9, 10]))
        self.assertIn("hypothesis h1 pair counts: valid=3 base=2 skills-top=0 tie=1", lines)
        self.assertIn("hypothesis h1 verdict: INCONCLUSIVE [not blind: 6 reads left out]", lines)
        self.assertIn("position c1: 2 of 4 non-TIE reads in slot A (50%): no slot bias", lines)

    def test_not_blind_aa_noise_no_longer_trips_the_gate(self):
        # 0.7.0: A/A gate: tripped (3 of 6 valid A/A reads clearly or strongly non-TIE, 50%;
        # threshold 1/2) and hypothesis h1 verdict: INCONCLUSIVE [not blind: 3 of 6 valid reads]
        s, result, lines = self.done(
            readers=NB, hypotheses=[THREE],
            fake_reader=[PREFER_GLANCE]
            + items("random seed 1 non-tie", reads=[7, 8, 9, 10, 11, 12], arm="aa",
                    strength="strongly"))
        self.assertIn("A/A gate: passed (0 of 6 valid A/A reads non-TIE, at any strength; "
                      "threshold 1/2)", lines)
        self.assertIn("hypothesis h1 verdict: SUPPORTED; the verdict holds only when slightly counts as a pick [not blind: 6 reads left out]", lines)
        self.assertFalse([x for x in lines if x.startswith("hypothesis h1 reason:")])
        self.assertEqual(result.exit_code, 0)

    def test_a_failed_not_blind_aa_read_leaves_the_gate_evaluated(self):
        # 0.7.0: A/A gate: not evaluated (5 valid reads of 6 planned) and
        # hypothesis h1 verdict: INCONCLUSIVE [not blind: 3 of 6 valid reads]
        s, result, lines = self.done(
            readers=NB, hypotheses=[THREE],
            fake_reader=[PREFER_GLANCE, "aa | omit PREFER | read 10"])
        self.assertIn("A/A gate: passed (0 of 6 valid A/A reads non-TIE, at any strength; "
                      "threshold 1/2)", lines)
        self.assertIn("missing aa: 0 of 6 planned reads (failed 0, not run 0)", lines)
        self.assertIn("read aa/10: reader=r2 A=skills-top B=skills-top FAILED (missing PREFER)",
                      lines)
        self.assertIn("hypothesis h1 verdict: SUPPORTED; the verdict holds only when slightly counts as a pick [not blind: 6 reads left out]", lines)
        self.assertIn("failed reads: 1", lines)
        self.assertEqual(result.exit_code, 1)

    def test_position_counts_blind_picks_only(self):
        # 0.7.0: position c1: 3 of 6 non-TIE picks in slot A (50%): no slot bias and
        # hypothesis h1 verdict: REFUTED [not blind: 3 of 6 valid reads]
        s, result, lines = self.done(
            readers=NB, hypotheses=[REFUTED_AT_TWO],
            fake_reader=items("prefer slot A", reads=[1, 2, 3, 4, 5, 6])
            + items("prefer slot B", reads=[7, 8, 9, 10, 11, 12]))
        self.assertIn("hypothesis h1 pair counts: valid=3 base=0 skills-top=0 tie=3", lines)
        self.assertIn("position c1: 6 of 6 non-TIE reads in slot A (100%): INCONCLUSIVE", lines)
        self.assertIn("position overall: 6 of 6 non-TIE reads in slot A (100%): INCONCLUSIVE",
                      lines)
        self.assertIn("hypothesis h1 verdict: INCONCLUSIVE [not blind: 6 reads left out]", lines)
        self.assertIn("hypothesis h1 reason: position is INCONCLUSIVE on c1", lines)

    def test_mechanism_count_and_floor_are_blind_only(self):
        # 0.7.0: mechanism too long in c1 count: 4 of 6 valid reads and
        # mechanism too long in c1 verdict: SUPPORTED (SUPPORTED at 3 or more)
        # [not blind: 3 of 6 valid reads]
        s, result, lines = self.done(
            readers=NB, mechanisms=[TOO_LONG],
            fake_reader=items(WRITE_TOO_LONG, reads=[1, 2, 7, 8, 9, 10, 11, 12]))
        self.assertIn("mechanism too long in c1 count: 2 of 6 valid reads", lines)
        self.assertIn("mechanism too long in c1 A/A floor: 0 of 6 valid reads", lines)
        self.assertIn("mechanism too long in c1 verdict: INCONCLUSIVE (SUPPORTED at 3 or more) "
                      "(what readers wrote, not a cause) [not blind: 6 reads left out]", lines)

    def test_every_reader_not_blind_counts_nothing(self):
        # 0.7.0: hypothesis h1 verdict: SUPPORTED [not blind: 6 of 6 valid reads]
        s, result, lines = self.done(
            readers=["r1 | fake | not-blind | family m1", "r2 | fake | not-blind | family m2"],
            fake_reader=[PREFER_GLANCE])
        self.assertIn("A/A gate: not evaluated (0 valid reads of 0 planned)", lines)
        self.assertIn("hypothesis h1 pair counts: valid=0 base=0 skills-top=0 tie=0", lines)
        self.assertIn("hypothesis h1 verdict: INCONCLUSIVE [not blind: 12 reads left out]",
                      lines)
        self.assertIn("hypothesis h1 reason: the A/A gate was not evaluated", lines)
        self.assertIn("hypothesis h1 evidence: no non-TIE paired pick, 0 TIE; "
                      "p and interval not computed", lines)
        self.assertIn("reads blind readers c1: valid=0 base=0 skills-top=0 tie=0", lines)
        self.assertFalse([x for x in lines if x.startswith("DEAD")])
        self.assertEqual(result.exit_code, 0)

    def test_the_suffix_counts_valid_not_blind_reads_only(self):
        # 0.7.0: hypothesis h1 verdict: INCONCLUSIVE [not blind: 2 of 5 valid reads]
        s, result, lines = self.done(
            readers=NB, fake_reader=[PREFER_GLANCE, "omit PREFER | read 10"])
        self.assertIn("hypothesis h1 verdict: INCONCLUSIVE [not blind: 5 reads left out]", lines)
        self.assertIn("missing c1: 0 of 6 planned reads (failed 0, not run 0), costing 0 of 3 "
                      "planned pairs", lines)
        self.assertEqual(result.exit_code, 1)

    def test_10_62_results_without_a_sensitivity_key_match_the_goldens(self):
        # The goldens are results of 10.1, 10.8, 10.9 and 10.11 under the default plan of
        # revision 4 (the earlier goldens came from a three-read plan that revision 4
        # refuses). Each says the sensitivity gate was not tested, directly after the A/A
        # gate line, and every verdict line ends in the not-blind suffix.
        for name, overrides in GOLDEN_PLANS.items():
            with self.subTest(golden=name):
                s = Setup(self, **overrides)
                result = s.frozen_run()
                with open(os.path.join(GOLDEN, name + ".txt"), encoding="utf-8",
                          newline="") as handle:
                    golden = handle.read()
                # The only addition to the frozen revision 4 result is the skip notice.
                expected = golden.replace(
                    "spend tally:", "preflight: skipped (no live reader, no author)\nspend tally:", 1)
                self.assertEqual(result.text, expected)
                lines = golden.splitlines()
                at = [i for i, x in enumerate(lines) if x.startswith("A/A gate: ")]
                self.assertEqual(len(at), 1)
                self.assertEqual(lines[at[0] + 1], "sensitivity gate: not tested")
                verdicts = [x for x in lines if " verdict: " in x]
                self.assertTrue(verdicts)
                for line in verdicts:
                    self.assertRegex(line, r" \[not blind: [0-9]+ reads left out\]\Z")

    def test_the_prompt_is_unchanged_from_0_7_0(self):
        self.assertEqual(ab.prompt_sha256(), AB_PROMPT_SHA256_0_7_0)

    def test_scores_count_blind_reads_only(self):
        # 0.7.0: A/A score spread: 8 (highest 9, lowest 1); scores c1 version base: scores=6 total=26 mean=4.33
        s, result, lines = self.done(
            readers=NB,
            fake_reader=items("score 9 1", reads=[7, 8, 9, 10, 11, 12], arm="aa")
            + items("score 9 1", reads=[7, 8, 9, 10, 11, 12]))
        self.assertIn("A/A score spread: 0 (highest 5, lowest 5)", lines)
        self.assertIn("scores c1 version base: scores=6 total=30 mean=5.00", lines)
        self.assertIn("scores c1 separation: 6 of 6 valid reads give both slots the same score",
                      lines)
        self.assertFalse([x for x in lines if x.startswith("scores c1 reader r2 ")])


class ReaderGroupCase(unittest.TestCase):
    def done(self, **overrides):
        overrides.setdefault("hypotheses", [SIX])
        s = Setup(self, **overrides)
        result = s.frozen_run()
        return s, result, s.result_lines()

    def assertRefused(self, s, line_text, message):
        """Freeze exits 2, names the plan line number, and writes no freeze file."""
        result = s.freeze()
        self.assertEqual(result.exit_code, 2, result.error)
        self.assertFalse(result.ran)
        number = s.line_of(line_text)
        self.assertIn("plan line %d: %s" % (number, message), result.error.splitlines())
        self.assertFalse(s.exists("plan.txt.freeze"))
        self.assertFalse(s.exists(ab.READS_DIR))

    def two_groups(self):
        return self.done(readers=["r1 | fake | reader-group g2 | family m1",
                                  "r2 | fake | reader-group g1 | family m2"],
                         fake_reader=[PREFER_GLANCE])

    def test_10_76_one_group_counts_every_valid_read(self):
        s, result, lines = self.done(
            readers=["reader-1 | fake | reader-group f1 | family m1",
                     "reader-2 | fake | reader-group f1 | family m2"],
            fake_reader=[PREFER_GLANCE])
        self.assertIn("reader-group f1: 24 valid reads", lines)
        self.assertIn("hypothesis h1 verdict: SUPPORTED; the verdict holds only when slightly counts as a pick [not blind: 0 reads left out]", lines)
        self.assertEqual(result.exit_code, 0)

    def test_groups_are_listed_in_order_of_first_appearance(self):
        s, result, lines = self.two_groups()
        self.assertEqual([x for x in lines if x.startswith("reader-group ")],
                         ["reader-group g2: 12 valid reads", "reader-group g1: 12 valid reads"])

    def test_a_group_counts_not_blind_reads_and_skips_failed_ones(self):
        s, result, lines = self.done(
            readers=["r1 | fake | not-blind | reader-group g | family m1",
                     "r2 | fake | reader-group g | family m2"],
            fake_reader=[PREFER_GLANCE, "omit PREFER | read 1"])
        self.assertIn("reader-group g: 23 valid reads", lines)

    def test_no_group_line_without_a_group(self):
        s, result, lines = self.done(fake_reader=[PREFER_GLANCE])
        self.assertFalse([x for x in lines if x.startswith("reader-group ")])

    def test_the_group_lines_come_just_before_the_validity_line(self):
        s, result, lines = self.two_groups()
        i = lines.index("reader-group g2: 12 valid reads")
        self.assertEqual(lines[i + 1], "reader-group g1: 12 valid reads")
        self.assertTrue(lines[i + 2].startswith("validity: "))

    def test_reader_group_fields_freeze_and_parse(self):
        s = Setup(self, hypotheses=[SIX],
                  readers=["r1 | fake | reader-group a-1 | family m1",
                           "r2 | fake | cost 2 | not-blind | reader-group B2 | family m2",
                           "r3 | fake | family m2"])
        result = s.freeze()
        self.assertEqual(result.exit_code, 0, result.error)
        readers = s.plan.readers
        self.assertEqual([r.group for r in readers], ["a-1", "B2", None])
        self.assertTrue(readers[1].not_blind)

    def test_reader_group_refusals(self):
        extra = ("a reader's extra fields may be not-blind, cost <n>, reader-group <name> "
                 "and family <name>, each at most once: ")
        cases = [
            ("r1 | fake | reader-group g | reader-group h", "reader-group h",
             extra + "reader-group h"),
            ("r1 | fake | reader-group a_b", "a_b",
             "a name holds letters, digits and - only: a_b"),
            ("r1 | fake | reader-group", "| reader-group", extra + "reader-group"),
        ]
        for reader, line_text, message in cases:
            with self.subTest(reader=reader):
                s = Setup(self, hypotheses=[SIX], readers=[reader, "r2 | fake | family m2"])
                self.assertRefused(s, line_text, message)


class SensitivityArmCase(unittest.TestCase):
    def setup(self, **overrides):
        s = Setup(self, **dict(SENSITIVITY, **overrides))
        shutil.copyfile(os.path.join(ROOT, "tests", "fixtures", "ab", "base-weak.txt"),
                        os.path.join(s.folder, "base-weak.txt"))
        return s

    def done(self, **overrides):
        overrides.setdefault("hypotheses", [SKILLS_SIX])
        s = self.setup(**overrides)
        frozen = s.freeze()
        self.assertEqual(frozen.exit_code, 0, frozen.error)
        result = s.run()
        return s, result, s.result_lines()

    def assertRefused(self, s, line_text, message):
        """Freeze exits 2, names the plan line number, and writes no freeze file."""
        result = s.freeze()
        self.assertEqual(result.exit_code, 2, result.error)
        self.assertFalse(result.ran)
        number = s.line_of(line_text)
        self.assertIn("plan line %d: %s" % (number, message), result.error.splitlines())
        self.assertFalse(s.exists("plan.txt.freeze"))
        self.assertFalse(s.exists(ab.READS_DIR))

    def test_10_68_threshold_and_pairing_refusals(self):
        above = "sensitivity-threshold must be above 1/2 and at most 1"
        fraction = "sensitivity-threshold is written as a fraction n/d"
        cases = [
            (dict(sensitivity_threshold="1/2"), "sensitivity-threshold", above),
            (dict(sensitivity_threshold="2/5"), "sensitivity-threshold", above),
            (dict(sensitivity_threshold="7/6"), "sensitivity-threshold", above),
            (dict(sensitivity_threshold="0.8"), "sensitivity-threshold", fraction),
            (dict(sensitivity_threshold="5/0"), "sensitivity-threshold", fraction),
            (dict(sensitivity_scope=None), "sensitivity:",
             "a sensitivity pair needs a sensitivity-scope"),
            (dict(sensitivity=None), "sensitivity-scope",
             "sensitivity-scope needs a sensitivity pair"),
        ]
        for overrides, line_text, message in cases:
            with self.subTest(overrides=overrides):
                s = self.setup(**overrides)
                self.assertRefused(s, line_text, message)

    def test_10_68_good_thresholds_freeze(self):
        s = self.setup(sensitivity_threshold="4/6")
        result = s.freeze()
        self.assertEqual(result.exit_code, 0, result.error)
        self.assertEqual(s.plan.sensitivity_threshold, Fraction(2, 3))
        s = self.setup(sensitivity_threshold="1/1")
        result = s.freeze()
        self.assertEqual(result.exit_code, 0, result.error)
        self.assertEqual(s.plan.sensitivity_threshold, Fraction(1))
        s = self.setup()
        self.assertEqual(s.freeze().exit_code, 0)
        self.assertEqual(s.plan.sensitivity_threshold, Fraction(5, 6))
        self.assertEqual(s.plan.sensitivity, ("base", "base-weak"))
        self.assertEqual(s.plan.sensitivity_scope, ["^hours to"])

    def test_10_70_a_hypothesis_may_not_name_the_weakened_copy(self):
        # The spec's owner ruled (2026-11-10) that only the weakened copy is barred; 10.70 names base-weak.
        s = self.setup(hypotheses=["SUPPORTED if base-weak preferred in 2 or more; "
                                   "otherwise INCONCLUSIVE"])
        self.assertRefused(s, "base-weak preferred",
                           "a hypothesis may not name the weakened copy of the sensitivity pair: "
                           "base-weak")
        s = self.setup(hypotheses=["REFUTED if base preferred in 2 or more; "
                                   "otherwise INCONCLUSIVE"])
        result = s.freeze()
        self.assertEqual(result.exit_code, 0, result.error)

    def test_the_pair_is_two_versions_of_the_plan(self):
        cases = [
            (dict(sensitivity="base vs nope"), "base vs nope",
             "the sensitivity pair names a version the plan does not have"),
            (dict(sensitivity="base-weak"), "sensitivity: base-weak",
             "sensitivity is written: X vs W"),
            (dict(sensitivity_scope=["base vs base-weak | ^hours"]), "| ^hours",
             "a sensitivity-scope item is a pattern"),
            (dict(sensitivity_scope=["x?"]), "x?",
             "a sensitivity-scope pattern must not match empty text"),
        ]
        for overrides, line_text, message in cases:
            with self.subTest(overrides=overrides):
                s = self.setup(**overrides)
                self.assertRefused(s, line_text, message)

    def test_10_60_a_pair_of_one_file_stops_before_reading(self):
        s = self.setup(sensitivity="base vs base")
        self.assertEqual(s.freeze().exit_code, 0)
        result = s.run()
        self.assertEqual(result.exit_code, 2)
        self.assertIn("s (base vs base): no changed line; a file compared with itself is "
                      "the control, not a test", result.error)
        self.assertFalse(s.exists(ab.READS_DIR))

    def test_10_61_a_change_outside_the_sensitivity_scope_stops_before_reading(self):
        s = self.setup()
        s.edit("base-weak.txt", lambda text: text.replace("Lakeside City", "Riverside Town"))
        self.assertEqual(s.freeze().exit_code, 0)
        result = s.run()
        self.assertEqual(result.exit_code, 2)
        self.assertIn("s: changed line outside the sensitivity scope: "
                      "+ marlow.quenby@example.com | 555-0100 | Riverside Town", result.error)
        self.assertFalse(s.exists(ab.READS_DIR))

    def test_the_s_arm_runs_after_aa_and_before_the_comparisons(self):
        s, result, lines = self.done(fake_reader=[PREFER_GLANCE])
        ids = [x.split(":")[0][len("key "):] for x in lines if x.startswith("key ")]
        expected = ["%s/%d" % (arm, n) for arm in ("aa", "s", "c1") for n in range(1, 13)]
        self.assertEqual(ids, expected)
        self.assertIn("key s/1: reader=r1 A=base B=base-weak", lines)
        self.assertIn("key s/2: reader=r1 A=base-weak B=base", lines)
        self.assertIn("slot split s r1: base in slot A 3, base-weak in slot A 3", lines)
        self.assertEqual(result.exit_code, 0)

    def test_10_64_the_spend_ceiling_cuts_the_s_arm(self):
        s, result, lines = self.done(spend_ceiling="18", fake_reader=[PREFER_GLANCE])
        self.assertIn("cut: ran 18 of 36 planned reads at spend ceiling 18", lines)
        sixth = [x for x in lines if x.startswith("read s/6:")]
        self.assertEqual(len(sixth), 1)
        self.assertFalse(sixth[0].endswith("not run"))
        self.assertIn("read s/8: reader=r2 A=base-weak B=base not run", lines)
        c1 = [x for x in lines if x.startswith("read c1/")]
        self.assertEqual(len(c1), 12)
        for line in c1:
            self.assertTrue(line.endswith("not run"), line)
        self.assertEqual(result.exit_code, 1)

    def test_10_67_all_does_not_reach_s(self):
        s, result, lines = self.done(fake_reader=["all | prefer slot B"])
        self.assertIn("reads all readers s: valid=12 base=0 base-weak=0 tie=12", lines)

    def test_an_s_rule_reaches_only_s(self):
        s, result, lines = self.done(fake_reader=['s | prefer containing "%s"' % P])
        self.assertIn("reads all readers s: valid=12 base=12 base-weak=0 tie=0", lines)
        self.assertIn("reads all readers c1: valid=12 base=0 skills-top=0 tie=12", lines)
        self.assertIn("reads all readers aa: valid=12 skills-top=0 tie=12", lines)

    def test_an_s_rule_without_a_pair_is_refused(self):
        s = Setup(self, fake_reader=["s | tie"])
        self.assertRefused(s, "s | tie", "an s rule needs a sensitivity pair")

    def test_a_random_seed_on_s_uses_s_as_the_arm_text(self):
        s, result, lines = self.done(fake_reader=["s | random seed 7"])
        for k in range(1, 13):
            pick = ab.random_pick(7, "s", k)
            self.assertIn(pick, ("A", "B", "TIE"))
            expected = "prefer=TIE" if pick == "TIE" else "prefer=%s, slightly" % pick
            line = [x for x in lines if x.startswith("read s/%d:" % k)]
            self.assertEqual(len(line), 1)
            self.assertIn(expected, line[0])

    def test_two_preference_rules_on_s_are_refused(self):
        s = self.setup(fake_reader=["s | tie", "s | prefer slot A"])
        result = s.freeze()
        self.assertEqual(result.exit_code, 2, result.error)
        number = s.line_of("s | prefer slot A")
        prefix = "plan line %d: two preference rules apply to read 1 of s" % number
        self.assertTrue([x for x in result.error.splitlines() if x.startswith(prefix)],
                        result.error)


S_PREFER_P = 's | prefer containing "%s"' % P
GATE_FAILED_REASON = ("the sensitivity gate failed: the readers did not detect the planted "
                      "difference")
GATE_UNEVALUATED_REASON = "the sensitivity gate was not evaluated"
PASSED_6 = "sensitivity gate: passed (6 of 6 valid sensitivity pairs prefer base; threshold 5/6)"
FAILED_0 = "sensitivity gate: failed (0 of 6 valid sensitivity pairs prefer base; threshold 5/6)"


class SensitivityGateCase(unittest.TestCase):
    # Share the arm case's helpers without inheriting (and so re-running) its tests.
    setup = SensitivityArmCase.setup
    done = SensitivityArmCase.done

    def test_10_58_a_passed_gate_lets_the_comparison_stand(self):
        s, result, lines = self.done(fake_reader=[PREFER_GLANCE, S_PREFER_P])
        self.assertIn(PASSED_6, lines)
        self.assertIn("sensitivity gate evidence: p = 0.0156 one-sided greater (reads may be "
                      "correlated; may be too small); 95% interval 0.609 to 1.000", lines)
        self.assertIn("hypothesis h1 verdict: SUPPORTED; the verdict holds only when slightly counts as a pick [not blind: 0 reads left out]", lines)
        self.assertIn("sensitivity score gap r1: 0.00", lines)
        self.assertIn("sensitivity score gap r2: 0.00", lines)
        self.assertEqual(result.exit_code, 0)

    def test_10_58_with_the_default_hypothesis_naming_x(self):
        s, result, lines = self.done(hypotheses=[SIX], fake_reader=[PREFER_GLANCE, S_PREFER_P])
        self.assertIn(PASSED_6, lines)
        self.assertIn("hypothesis h1 verdict: SUPPORTED; the verdict holds only when slightly counts as a pick [not blind: 0 reads left out]", lines)
        self.assertEqual(result.exit_code, 0)

    def test_10_59_a_failed_gate_voids_the_comparison_without_a_flag(self):
        s, result, lines = self.done(fake_reader=[PREFER_GLANCE, "s | tie"])
        self.assertIn(FAILED_0, lines)
        self.assertIn("sensitivity gate evidence: p = 1.0000 one-sided greater (reads may be "
                      "correlated; may be too small); 95% interval 0.000 to 0.391", lines)
        self.assertIn("hypothesis h1 verdict: INCONCLUSIVE [not blind: 0 reads left out]", lines)
        self.assertIn("hypothesis h1 reason: " + GATE_FAILED_REASON, lines)
        self.assertIn("hypothesis h1 evidence: skills-top 6 of 6 non-TIE paired picks, 0 TIE; "
                      "p = 0.0313 two-sided (reads may be correlated; may be too small); "
                      "95% interval 0.609 to 1.000", lines)
        self.assertFalse([x for x in lines if x.startswith("hypothesis h1 flag:")])
        self.assertEqual(result.exit_code, 0)

    def test_10_62_a_plan_without_a_pair_says_not_tested(self):
        s = Setup(self, hypotheses=[SIX], fake_reader=[PREFER_GLANCE])
        s.frozen_run()
        lines = s.result_lines()
        at = lines.index("A/A gate: passed (0 of 12 valid A/A reads non-TIE, at any strength; "
                         "threshold 1/2)")
        self.assertEqual(lines[at + 1], "sensitivity gate: not tested")
        self.assertFalse([x for x in lines if x.startswith("sensitivity gate evidence")])
        self.assertFalse([x for x in lines if x.startswith("sensitivity score gap")])

    def test_10_63_a_failed_sensitivity_read_leaves_the_gate_unevaluated(self):
        s, result, lines = self.done(
            fake_reader=[PREFER_GLANCE, S_PREFER_P, "s | omit PREFER | read 1"])
        self.assertIn("sensitivity gate: not evaluated (5 valid pairs of 6 planned)", lines)
        self.assertFalse([x for x in lines if x.startswith("sensitivity gate evidence")])
        self.assertIn("hypothesis h1 verdict: INCONCLUSIVE [not blind: 0 reads left out]", lines)
        self.assertIn("hypothesis h1 reason: " + GATE_UNEVALUATED_REASON, lines)
        self.assertEqual(result.exit_code, 1)

    def test_10_64_a_cut_sensitivity_arm_leaves_the_gate_unevaluated(self):
        s, result, lines = self.done(spend_ceiling="18",
                                     fake_reader=[PREFER_GLANCE, S_PREFER_P])
        self.assertIn("sensitivity gate: not evaluated (3 valid pairs of 6 planned)", lines)
        self.assertIn("hypothesis h1 reason: " + GATE_UNEVALUATED_REASON, lines)
        self.assertEqual(result.exit_code, 1)

    def test_10_65_slot_a_picks_fail_the_gate(self):
        s, result, lines = self.done(fake_reader=[PREFER_GLANCE, "s | prefer slot A"])
        # base wins the odd reads only, so every pair is order-split.
        self.assertIn("sensitivity gate: failed (0 of 6 valid sensitivity pairs prefer base; "
                      "threshold 5/6)", lines)
        self.assertIn("position s: 12 of 12 non-TIE reads in slot A (100%): INCONCLUSIVE",
                      lines)

    def test_10_66_score_gaps_follow_the_slots(self):
        s, result, lines = self.done(fake_reader=[PREFER_GLANCE, "s | score 8 5"])
        # Each reader sees each order equally often, so each gap is 0 (revision 3: 1 and -1).
        self.assertIn("sensitivity score gap r1: 0.00", lines)
        self.assertIn("sensitivity score gap r2: 0.00", lines)

    def test_10_67_all_does_not_reach_s_so_the_gate_fails(self):
        s, result, lines = self.done(fake_reader=["all | prefer slot B"])
        self.assertIn(FAILED_0, lines)

    def test_10_69_a_failed_gate_voids_a_mechanism_but_shows_its_count(self):
        s, result, lines = self.done(
            mechanisms=[TOO_LONG],
            fake_reader=items(WRITE_TOO_LONG, reads=EIGHT) + ["s | tie"])
        self.assertIn("mechanism too long in c1 count: 8 of 12 valid reads", lines)
        self.assertIn("mechanism too long in c1 verdict: INCONCLUSIVE (SUPPORTED at 3 or more) "
                      "(what readers wrote, not a cause) [not blind: 0 reads left out]", lines)
        self.assertIn("mechanism too long in c1 reason: " + GATE_FAILED_REASON, lines)

    def test_the_gate_passes_exactly_at_the_threshold_and_counts_ties_in_n(self):
        rules = [S_PREFER_P + " | read %d" % k for k in range(1, 11)]
        s, result, lines = self.done(fake_reader=rules + ["s | tie | read 11", "s | tie | read 12",
                                                          PREFER_GLANCE])
        self.assertIn("sensitivity gate: passed (5 of 6 valid sensitivity pairs prefer base; "
                      "threshold 5/6)", lines)
        self.assertIn("sensitivity gate evidence: p = 0.1094 one-sided greater (reads may be "
                      "correlated; may be too small); 95% interval 0.436 to 0.970", lines)

    def test_the_threshold_prints_reduced(self):
        s, result, lines = self.done(sensitivity_threshold="4/6",
                                     fake_reader=[PREFER_GLANCE, S_PREFER_P])
        self.assertIn("sensitivity gate: passed (6 of 6 valid sensitivity pairs prefer base; "
                      "threshold 2/3)", lines)

    def test_the_gate_lines_sit_between_the_aa_gate_and_its_interval(self):
        s, result, lines = self.done(fake_reader=[PREFER_GLANCE, S_PREFER_P])
        heads = ("A/A gate: ", "sensitivity gate: ", "sensitivity gate evidence: ",
                 "A/A gate interval: ")
        at = [i for i, x in enumerate(lines) if x.startswith(heads[0])]
        self.assertEqual(len(at), 1)
        for offset, head in enumerate(heads):
            self.assertTrue(lines[at[0] + offset].startswith(head), lines[at[0] + offset])

    def test_the_gap_lines_follow_the_score_lines(self):
        s, result, lines = self.done(fake_reader=[PREFER_GLANCE, S_PREFER_P])
        last_score = max(i for i, x in enumerate(lines) if x.startswith("scores "))
        gaps = [i for i, x in enumerate(lines) if x.startswith("sensitivity score gap")]
        self.assertEqual(gaps[0], last_score + 1)
        self.assertTrue(lines[gaps[-1] + 1].startswith("validity: "), lines[gaps[-1] + 1])

    def test_reason_order_aa_then_sensitivity_then_position(self):
        s, result, lines = self.done(
            fake_reader=["all | prefer slot A", "s | tie"]
            + items("random seed 1 non-tie", arm="aa", strength="strongly"))
        reasons = [x for x in lines if x.startswith("hypothesis h1 reason: ")]
        self.assertEqual(reasons, ["hypothesis h1 reason: the A/A gate tripped",
                                   "hypothesis h1 reason: " + GATE_FAILED_REASON,
                                   "hypothesis h1 reason: position is INCONCLUSIVE on c1"])

    def test_a_not_blind_reader_is_left_out_of_the_gate(self):
        s, result, lines = self.done(readers=NB, fake_reader=[PREFER_GLANCE, S_PREFER_P])
        self.assertIn("sensitivity gate: passed (3 of 3 valid sensitivity pairs prefer base; "
                      "threshold 5/6)", lines)
        self.assertIn("sensitivity score gap r1: 0.00", lines)
        self.assertFalse([x for x in lines if x.startswith("sensitivity score gap r2")])

    def test_change_scope_by_comparison_still_works_with_a_pair(self):
        s = self.setup(versions=WEAK_VERSIONS + ["skills-top-short | skills-top-short.txt | drafted-by user"],
                       comparisons=TWO,
                       change_scope=["base vs skills-top | " + x for x in SCOPE]
                       + ["base vs skills-top-short | " + x for x in SCOPE],
                       fake_reader=[PREFER_GLANCE])
        frozen = s.freeze()
        self.assertEqual(frozen.exit_code, 0, frozen.error)
        self.assertEqual(s.run().exit_code, 0)


FIVE_OF_SIX = "SUPPORTED if skills-top preferred in 5 of 6; otherwise INCONCLUSIVE"
OMIT_1 = "omit PREFER | read 1"
AA_NOISE = items("random seed 1 non-tie", arm="aa", strength="strongly")
LIFT_5 = ("hypothesis h1 reason: lifted from INCONCLUSIVE: settled under every completion of "
          "1 missing pairs; read floor of 5 pairs met")
COMPLETIONS_SUPPORTED = ("hypothesis h1 completions (missing pairs: 1): settled: SUPPORTED; "
                         "p from 0.0313 to 0.0625")


class ReadFloorCase(unittest.TestCase):
    def done(self, **overrides):
        overrides.setdefault("hypotheses", [SIX])
        s = Setup(self, **overrides)
        result = s.frozen_run()
        return s, result, s.result_lines()

    def sensitivity_done(self, **overrides):
        s = Setup(self, **dict(SENSITIVITY, **overrides))
        shutil.copyfile(os.path.join(ROOT, "tests", "fixtures", "ab", "base-weak.txt"),
                        os.path.join(s.folder, "base-weak.txt"))
        frozen = s.freeze()
        self.assertEqual(frozen.exit_code, 0, frozen.error)
        result = s.run()
        return s, result, s.result_lines()

    def assertRefused(self, s, line_text, message):
        """Freeze exits 2, names the plan line number, and writes no freeze file."""
        result = s.freeze()
        self.assertEqual(result.exit_code, 2, result.error)
        self.assertFalse(result.ran)
        number = s.line_of(line_text)
        self.assertIn("plan line %d: %s" % (number, message), result.error.splitlines())
        self.assertFalse(s.exists("plan.txt.freeze"))
        self.assertFalse(s.exists(ab.READS_DIR))

    def test_10_72_below_the_floor(self):
        s, result, lines = self.done(fake_reader=[PREFER_GLANCE, OMIT_1], min_valid_reads="6")
        self.assertIn("hypothesis h1 verdict: INCONCLUSIVE [not blind: 0 reads left out]", lines)
        self.assertIn("hypothesis h1 reason: below the read floor (5 valid pairs, floor 6)",
                      lines)
        self.assertEqual(result.exit_code, 1)

    def test_10_72_at_the_floor_the_reason_is_the_rules_own(self):
        s, result, lines = self.done(fake_reader=[PREFER_GLANCE, OMIT_1], min_valid_reads="5")
        self.assertIn("hypothesis h1 verdict: INCONCLUSIVE [not blind: 0 reads left out]", lines)
        self.assertFalse([x for x in lines if x.startswith("hypothesis h1 reason:")])

    def test_10_73_without_a_floor_nothing_is_lifted(self):
        s, result, lines = self.done(hypotheses=[FIVE_OF_SIX],
                                     fake_reader=[PREFER_GLANCE, OMIT_1])
        self.assertIn("hypothesis h1 verdict: INCONCLUSIVE [not blind: 0 reads left out]", lines)
        self.assertIn(COMPLETIONS_SUPPORTED, lines)
        self.assertFalse([x for x in lines if x.startswith("hypothesis h1 reason:")])
        self.assertFalse([x for x in lines if x.startswith("hypothesis h1 flag:")])
        self.assertEqual(result.exit_code, 1)

    def test_10_73_a_floor_met_lifts_a_settled_completion(self):
        s, result, lines = self.done(hypotheses=[FIVE_OF_SIX],
                                     fake_reader=[PREFER_GLANCE, OMIT_1],
                                     min_valid_reads="5")
        verdict = "hypothesis h1 verdict: SUPPORTED; the verdict holds only when slightly counts as a pick [not blind: 0 reads left out]"
        self.assertIn(verdict, lines)
        self.assertIn(LIFT_5, lines)
        self.assertIn("hypothesis h1 flag: evidence disagrees: SUPPORTED at p = 0.0625, "
                      "at or above alpha 0.05", lines)
        self.assertIn(COMPLETIONS_SUPPORTED, lines)
        self.assertEqual(lines.index(verdict) + 1, lines.index(LIFT_5))
        mine = [x for x in lines if x.startswith("hypothesis h1 ")]
        self.assertEqual(mine[-1], COMPLETIONS_SUPPORTED)
        self.assertEqual(result.exit_code, 1)

    def test_a_lifted_one_sided_flag_takes_the_first_clause_of_its_kind(self):
        a = ("SUPPORTED if base preferred in 5 of 6; SUPPORTED if skills-top preferred in 5 of 6; "
             "otherwise INCONCLUSIVE")
        b = ("SUPPORTED if skills-top preferred in 5 of 6; SUPPORTED if base preferred in 5 of 6; "
             "otherwise INCONCLUSIVE")
        verdict = "hypothesis h1 verdict: SUPPORTED; the verdict holds only when slightly counts as a pick [not blind: 0 reads left out]"
        with self.subTest(order="a"):
            s, result, lines = self.done(hypotheses=[a], fake_reader=[PREFER_GLANCE, OMIT_1],
                                         min_valid_reads="5", sidedness="greater")
            self.assertIn(verdict, lines)
            self.assertIn(LIFT_5, lines)
            self.assertIn("hypothesis h1 flag: one-sided test: this direction not tested", lines)
        with self.subTest(order="b"):
            s, result, lines = self.done(hypotheses=[b], fake_reader=[PREFER_GLANCE, OMIT_1],
                                         min_valid_reads="5", sidedness="greater")
            self.assertIn(verdict, lines)
            self.assertIn(LIFT_5, lines)
            self.assertFalse([x for x in lines if x.startswith("hypothesis h1 flag:")])

    def test_10_74_nothing_is_lifted_under_the_aa_gate(self):
        s, result, lines = self.done(hypotheses=[FIVE_OF_SIX],
                                     fake_reader=[PREFER_GLANCE, OMIT_1] + AA_NOISE,
                                     min_valid_reads="5")
        self.assertIn("hypothesis h1 verdict: INCONCLUSIVE [not blind: 0 reads left out]", lines)
        self.assertIn("hypothesis h1 reason: the A/A gate tripped", lines)
        self.assertFalse([x for x in lines if "lifted from" in x])

    def test_nothing_is_lifted_under_the_sensitivity_gate(self):
        s, result, lines = self.sensitivity_done(
            hypotheses=[FIVE_OF_SIX], fake_reader=[PREFER_GLANCE, OMIT_1, "s | tie"],
            min_valid_reads="5")
        self.assertIn("hypothesis h1 verdict: INCONCLUSIVE [not blind: 0 reads left out]", lines)
        self.assertIn("hypothesis h1 reason: the sensitivity gate failed: the readers did "
                      "not detect the planted difference", lines)
        self.assertFalse([x for x in lines if "lifted from" in x])

    def test_nothing_is_lifted_under_position(self):
        # With paired picks, an arm whose non-TIE reads all sit in one slot has only
        # order-split pairs, so the completions cannot settle on a pick either.
        s, result, lines = self.done(
            hypotheses=["REFUTED if base preferred in 3 of 6; otherwise INCONCLUSIVE"],
            fake_reader=["prefer slot A", "omit PREFER | read 2"], min_valid_reads="5")
        self.assertIn("position c1: 11 of 11 non-TIE reads in slot A (100%): INCONCLUSIVE",
                      lines)
        self.assertIn("hypothesis h1 completions (missing pairs: 1): settled: INCONCLUSIVE; "
                      "p from 1.0000 to 1.0000", lines)
        self.assertIn("hypothesis h1 verdict: INCONCLUSIVE [not blind: 0 reads left out]", lines)
        self.assertIn("hypothesis h1 reason: position is INCONCLUSIVE on c1", lines)
        self.assertFalse([x for x in lines if "lifted from" in x])

    def test_a_settled_inconclusive_lifts_nothing(self):
        s, result, lines = self.done(fake_reader=["tie", OMIT_1], min_valid_reads="5")
        # The half-read pair's valid read is a TIE, so it completes only as a TIE.
        self.assertIn("hypothesis h1 completions (missing pairs: 1): settled: INCONCLUSIVE; "
                      "p not computed", lines)
        self.assertFalse([x for x in lines if x.startswith("hypothesis h1 reason:")])

    def test_no_missing_read_means_no_lift(self):
        s, result, lines = self.done(hypotheses=[FIVE_OF_SIX], fake_reader=["tie"],
                                     min_valid_reads="5")
        self.assertIn("hypothesis h1 verdict: INCONCLUSIVE [not blind: 0 reads left out]", lines)
        self.assertFalse([x for x in lines if x.startswith("hypothesis h1 completions")])
        self.assertFalse([x for x in lines if x.startswith("hypothesis h1 reason:")])

    def test_the_floor_counts_ties(self):
        s, result, lines = self.done(fake_reader=["tie"], min_valid_reads="6")
        self.assertFalse([x for x in lines if "below the read floor" in x])

    def test_a_mechanism_below_the_floor(self):
        s, result, lines = self.done(
            mechanisms=[TOO_LONG],
            fake_reader=items(WRITE_TOO_LONG, reads=EIGHT) + ["omit PREFER | read 12"],
            min_valid_reads="6")
        self.assertIn("mechanism too long in c1 count: 8 of 11 valid reads", lines)
        self.assertIn("mechanism too long in c1 verdict: INCONCLUSIVE (SUPPORTED at 3 or more) "
                      "(what readers wrote, not a cause) [not blind: 0 reads left out]", lines)
        self.assertIn("mechanism too long in c1 reason: below the read floor "
                      "(5 valid pairs, floor 6)", lines)

    def test_the_floor_counts_blind_reads_only(self):
        s, result, lines = self.done(readers=NB, fake_reader=[PREFER_GLANCE],
                                     min_valid_reads="4")
        self.assertIn("hypothesis h1 reason: below the read floor (3 valid pairs, floor 4)",
                      lines)

    def test_the_floor_reason_follows_position(self):
        s, result, lines = self.done(
            hypotheses=["REFUTED if base preferred in 3 of 6; otherwise INCONCLUSIVE"],
            fake_reader=["prefer slot A", "omit PREFER | read 2"], min_valid_reads="6")
        first = "hypothesis h1 reason: position is INCONCLUSIVE on c1"
        second = "hypothesis h1 reason: below the read floor (5 valid pairs, floor 6)"
        self.assertIn(first, lines)
        self.assertIn(second, lines)
        self.assertEqual(lines.index(first) + 1, lines.index(second))

    def test_a_mechanism_at_the_floor_is_not_below_it(self):
        s, result, lines = self.done(
            mechanisms=[TOO_LONG],
            fake_reader=items(WRITE_TOO_LONG, reads=EIGHT) + ["omit PREFER | read 12"],
            min_valid_reads="5")
        self.assertIn("mechanism too long in c1 verdict: SUPPORTED (SUPPORTED at 3 or more) "
                      "(what readers wrote, not a cause) [not blind: 0 reads left out]", lines)
        self.assertFalse([x for x in lines if "below the read floor" in x])

    def test_an_unsettled_completion_lifts_nothing(self):
        s, result, lines = self.done(
            hypotheses=["SUPPORTED if skills-top preferred in 4 of 6; "
                        "REFUTED if base preferred in 2 of 6; otherwise INCONCLUSIVE"],
            fake_reader=items(PREFER_GLANCE, reads=[2, 3, 4, 5, 6, 7, 8])
            + items(WITHOUT_GLANCE, reads=[9, 10, 11, 12]) + ["omit PREFER | read 1"],
            min_valid_reads="5")
        self.assertIn("hypothesis h1 completions (missing pairs: 1): unsettled: SUPPORTED, "
                      "REFUTED possible; p from 0.6875 to 1.0000", lines)
        self.assertIn("hypothesis h1 verdict: INCONCLUSIVE [not blind: 0 reads left out]", lines)
        self.assertFalse([x for x in lines if x.startswith("hypothesis h1 reason:")])

    def test_min_valid_reads_refusals(self):
        for value in ("0", "x"):
            with self.subTest(value=value):
                s = Setup(self, hypotheses=[SIX], min_valid_reads=value)
                self.assertRefused(s, "min-valid-reads",
                                   "min-valid-reads must be a positive whole number")


REPL_ERR = ("the plan differs from the first plan in more than its replicate-of line: "
            "plan.txt")


class ReplicateCase(unittest.TestCase):
    def rel(self, s, name):
        return os.path.join("..", os.path.basename(s.folder), name)

    def freeze_ok(self, s):
        result = s.freeze()
        self.assertEqual(result.exit_code, 0, result.error)
        return result

    def pair(self, run_first=True, **overrides):
        overrides.setdefault("hypotheses", [SIX])
        first = Setup(self, **overrides)
        self.freeze_ok(first)
        if run_first:
            result = first.run()
            self.assertEqual(result.exit_code, 0, result.error)
        second = Setup(self, **dict(overrides, replicate_of=self.rel(first, "plan.txt.freeze")))
        return first, second

    def tree(self, folder):
        digest = hashlib.sha256()
        for where, dirs, names in os.walk(folder):
            dirs.sort()
            for name in sorted(names):
                path = os.path.join(where, name)
                digest.update(os.path.relpath(path, folder).encode("utf-8") + b"\0")
                with open(path, "rb") as handle:
                    digest.update(handle.read())
        return digest.hexdigest()

    def freeze_error(self, s):
        result = s.freeze()
        self.assertEqual(result.exit_code, 2, result.error)
        self.assertFalse(s.exists("plan.txt.freeze"))
        return result.error.splitlines()

    def sha(self, s, name):
        with open(s.path(name), "rb") as handle:
            return hashlib.sha256(handle.read()).hexdigest()

    def test_10_75_a_replicate_of_10_1(self):
        first, second = self.pair(fake_reader=[PREFER_GLANCE])
        before = self.tree(first.folder)
        self.freeze_ok(second)
        first_sha = self.sha(first, "plan.txt.freeze")
        self.assertIn("%s  %s" % (first_sha, self.rel(first, "plan.txt.freeze")),
                      second.read("plan.txt.freeze").splitlines())
        result = second.run()
        self.assertEqual(result.exit_code, 0, result.error)
        lines = result.text.splitlines()
        prompt = [i for i, x in enumerate(lines) if x.startswith("prompt sha256:")][0]
        self.assertEqual(lines[prompt + 1], "replicate of: %s" % first_sha)
        self.assertIn("hypothesis h1 verdict: SUPPORTED; the verdict holds only when slightly counts as a pick [not blind: 0 reads left out]", lines)
        line = ("hypothesis h1 replicate: first run skills-top 6 of 6 paired picks, this run "
                "6 of 6; Fisher exact p = 1.0000 two-sided")
        mine = [x for x in lines if x.startswith("hypothesis h1 ")]
        self.assertEqual(mine[-1], line)
        scored = second.score()
        self.assertEqual(scored.exit_code, 0, scored.error)
        self.assertIn(line, second.result_lines(2))
        self.assertEqual(self.tree(first.folder), before)

    def test_the_first_runs_blind_replies_are_read(self):
        first, second = self.pair(readers=NB, fake_reader=[PREFER_GLANCE])

        def swap(text):
            return (text.replace("PREFER: A,", "PREFER: @@,").replace("PREFER: B,", "PREFER: A,")
                    .replace("PREFER: @@,", "PREFER: B,"))

        for k in (1, 2, 3, 4, 5, 6):
            first.edit(os.path.join("reads", "c1", str(k), "REPLY.txt"), swap)
        self.freeze_ok(second)
        result = second.run()
        self.assertEqual(result.exit_code, 0, result.error)
        self.assertIn("hypothesis h1 replicate: first run skills-top 0 of 3 paired picks, this "
                      "run 3 of 3; "
                      "Fisher exact p = 0.1000 two-sided", result.text.splitlines())

    def test_one_replicate_line_per_hypothesis(self):
        first, second = self.pair(hypotheses=[SIX, THREE], fake_reader=[PREFER_GLANCE])
        self.freeze_ok(second)
        result = second.run()
        self.assertEqual(result.exit_code, 0, result.error)
        lines = result.text.splitlines()
        for name in ("h1", "h2"):
            self.assertIn("hypothesis %s replicate: first run skills-top 6 of 6 paired picks, "
                          "this run 6 of 6; Fisher exact p = 1.0000 two-sided" % name, lines)

    def test_a_changed_line_is_refused(self):
        first, second = self.pair(run_first=False)
        text = first.read("plan.txt").replace("noise-threshold: 1/2", "noise-threshold: 2/3")
        second.write("plan.txt", text + "replicate-of: %s\n" % self.rel(first, "plan.txt.freeze"))
        self.assertIn(REPL_ERR, self.freeze_error(second))

    def test_a_blank_or_comment_line_is_refused(self):
        for extra in ("\n", "# a note\n"):
            with self.subTest(extra=extra):
                first, second = self.pair(run_first=False)
                second.write("plan.txt", first.read("plan.txt") + extra + "replicate-of: %s\n"
                             % self.rel(first, "plan.txt.freeze"))
                self.assertIn(REPL_ERR, self.freeze_error(second))

    def test_the_line_may_sit_anywhere_with_any_line_ending(self):
        def inserted(text, line, ending):
            parts = text.split(ending)
            return ending.join(parts[:2] + [line] + parts[2:])

        with self.subTest(form="a"):
            first, second = self.pair(run_first=False)
            line = "replicate-of: %s" % self.rel(first, "plan.txt.freeze")
            second.write("plan.txt", inserted(first.read("plan.txt"), line, "\n"))
            self.freeze_ok(second)
        with self.subTest(form="b"):
            first = Setup(self, hypotheses=[SIX])
            first.write("plan.txt", first.read("plan.txt").replace("\n", "\r\n"))
            self.freeze_ok(first)
            second = Setup(self, hypotheses=[SIX])
            line = "replicate-of: %s" % self.rel(first, "plan.txt.freeze")
            second.write("plan.txt", inserted(first.read("plan.txt"), line, "\r\n"))
            self.freeze_ok(second)
        with self.subTest(form="c"):
            first, second = self.pair(run_first=False)
            second.write("plan.txt", first.read("plan.txt")
                         + "replicate-of: %s" % self.rel(first, "plan.txt.freeze"))
            self.freeze_ok(second)

    def test_the_line_may_be_the_first_line_with_crlf(self):
        first = Setup(self, hypotheses=[SIX])
        first.write("plan.txt", first.read("plan.txt").replace("\n", "\r\n"))
        self.freeze_ok(first)
        second = Setup(self, hypotheses=[SIX])
        second.write("plan.txt", "replicate-of: %s\r\n" % self.rel(first, "plan.txt.freeze")
                     + first.read("plan.txt"))
        self.freeze_ok(second)

    def test_a_first_freeze_in_this_folder_is_named_once(self):
        first = Setup(self, hypotheses=[SIX])
        self.freeze_ok(first)
        second = Setup(self, hypotheses=[SIX], replicate_of="first.freeze")
        shutil.copyfile(first.path("plan.txt.freeze"), second.path("first.freeze"))
        self.assertEqual(self.freeze_error(second),
                         ["a freeze file already exists: first.freeze (one plan per "
                          "folder, so put plan.txt in its own folder)"])

    def test_a_changed_input_is_refused(self):
        for name in ("skills-top.txt", "posting.txt"):
            with self.subTest(name=name):
                first, second = self.pair(run_first=False)
                second.edit(name, lambda text: text + "one more line\n")
                self.assertIn("changed since the first freeze: %s" % name,
                              self.freeze_error(second))

    def test_the_first_freeze_must_exist_outside_this_folder(self):
        first = Setup(self, hypotheses=[SIX])
        self.freeze_ok(first)
        with self.subTest(form="a"):
            second = Setup(self, hypotheses=[SIX],
                           replicate_of=self.rel(first, "nope.freeze"))
            self.assertIn("missing input: %s" % self.rel(first, "nope.freeze"),
                          self.freeze_error(second))
        with self.subTest(form="b"):
            second = Setup(self, hypotheses=[SIX], replicate_of="first.freeze")
            shutil.copyfile(first.path("plan.txt.freeze"), second.path("first.freeze"))
            self.assertIn("a freeze file already exists: first.freeze (one plan per "
                          "folder, so put plan.txt in its own folder)",
                          self.freeze_error(second))

    def test_replicate_of_names_a_freeze_file(self):
        first = Setup(self, hypotheses=[SIX])
        self.freeze_ok(first)
        s = Setup(self, hypotheses=[SIX], replicate_of=self.rel(first, "plan.txt"))
        self.assertIn("plan line %d: replicate-of must name a .freeze file"
                      % s.line_of("replicate-of"), self.freeze_error(s))

    def test_an_unreadable_first_freeze_is_refused(self):
        third = Setup(self, hypotheses=[SIX])
        with open(third.path("bad.freeze"), "wb") as handle:
            handle.write(b"\xff\xfe\n")
        s = Setup(self, hypotheses=[SIX], replicate_of=self.rel(third, "bad.freeze"))
        self.assertIn("cannot read the freeze file: %s" % self.rel(third, "bad.freeze"),
                      self.freeze_error(s))

    def test_the_first_plan_must_be_there_and_unchanged(self):
        with self.subTest(form="a"):
            first = Setup(self, hypotheses=[SIX])
            self.freeze_ok(first)
            third = Setup(self, hypotheses=[SIX])
            shutil.copyfile(first.path("plan.txt.freeze"), third.path("plan.txt.freeze"))
            os.remove(third.path("plan.txt"))
            s = Setup(self, hypotheses=[SIX])
            s.write("plan.txt", first.read("plan.txt")
                    + "replicate-of: %s\n" % self.rel(third, "plan.txt.freeze"))
            self.assertIn("the first plan is missing: %s" % self.rel(third, "plan.txt"),
                          self.freeze_error(s))
        with self.subTest(form="b"):
            first, second = self.pair(run_first=False)
            first.edit("plan.txt", lambda text: text + "# changed\n")
            self.assertIn("changed since the freeze: %s" % self.rel(first, "plan.txt"),
                          self.freeze_error(second))

    def zero_and_amended(self):
        zero = Setup(self, hypotheses=[SIX])
        self.freeze_ok(zero)
        first = Setup(self, hypotheses=[SIX], amends=self.rel(zero, "plan.txt.freeze"))
        self.freeze_ok(first)
        return zero, first

    def test_the_first_run_may_not_be_a_replicate_or_an_amendment(self):
        with self.subTest(form="a"):
            first, middle = self.pair(run_first=False)
            self.freeze_ok(middle)
            last = Setup(self, hypotheses=[SIX])
            last.write("plan.txt", first.read("plan.txt")
                       + "replicate-of: %s\n" % self.rel(middle, "plan.txt.freeze"))
            self.assertIn("replicate-of must name a first run, not a replicate: %s" % self.rel(middle, "plan.txt"),
                          self.freeze_error(last))
        with self.subTest(form="b"):
            zero, first = self.zero_and_amended()
            s = Setup(self, hypotheses=[SIX])
            text = "".join(x for x in first.read("plan.txt").splitlines(True)
                           if not x.startswith("amends:"))
            s.write("plan.txt", text + "replicate-of: %s\n" % self.rel(first, "plan.txt.freeze"))
            self.assertIn("replicate-of must name a first run, not an amendment: %s" % self.rel(first, "plan.txt"),
                          self.freeze_error(s))

    def test_a_replicate_may_not_also_amend(self):
        first = Setup(self, hypotheses=[SIX])
        self.freeze_ok(first)
        zero = Setup(self, hypotheses=[SIX])
        self.freeze_ok(zero)
        second = Setup(self, hypotheses=[SIX],
                       replicate_of=self.rel(first, "plan.txt.freeze"),
                       amends=self.rel(zero, "plan.txt.freeze"))
        self.assertIn("plan line %d: a plan may not carry both replicate-of and amends"
                      % second.line_of("replicate-of"), self.freeze_error(second))

    def test_run_waits_for_the_first_run(self):
        first, second = self.pair(run_first=False, fake_reader=[PREFER_GLANCE])
        self.freeze_ok(second)
        result = second.run()
        self.assertEqual(result.exit_code, 2)
        self.assertIn("the first run has not been run yet: %s" % os.path.dirname(self.rel(first, "plan.txt")),
                      result.error.splitlines())
        self.assertFalse(second.exists(ab.KEY_FILE))
        self.assertFalse(second.exists(ab.READS_DIR))

    def test_score_needs_the_first_runs_key(self):
        first, second = self.pair(fake_reader=[PREFER_GLANCE])
        self.freeze_ok(second)
        self.assertEqual(second.run().exit_code, 0)
        os.rename(first.path("key.txt"), first.path("key-moved.txt"))
        result = second.score()
        self.assertEqual(result.exit_code, 2)
        self.assertIn("the first run has not been run yet: %s" % os.path.dirname(self.rel(first, "plan.txt")),
                      result.error.splitlines())
        self.assertFalse(second.exists("result-2.txt"))


if __name__ == "__main__":
    unittest.main()
