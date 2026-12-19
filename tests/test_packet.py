"""Tests for the packet read (career_track_record.packet). All data here is invented.

The default plan is the plan of docs/specs/packet.md section 5, and the cases R1 to R12 are
those of its table. Each test builds its round folder in a fresh temporary folder from the
fixtures in tests/fixtures/packet; nothing is ever written into tests/fixtures.
"""

import hashlib
import io
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "src")
FX = os.path.join(ROOT, "tests", "fixtures", "packet")
sys.path.insert(0, SRC)

from career_track_record import ab_reader_command, cli, packet, reader_harness, series  # noqa: E402

PARTS = ["resume | parts/resume.txt | drafted-by user",
         "letter | parts/letter.txt | drafted-by user",
         "answers | parts/answers.txt | drafted-by user"]
RULES = ["recruiter | PASS if score-letter at least 7 in 5 of 6; FAIL if score-letter at most "
         "4 in 2 or more; otherwise INCONCLUSIVE",
         "hiring-manager | FAIL if REPEATS flagged in 3 or more; PASS if REPEATS not flagged "
         "in 5 of 6; otherwise INCONCLUSIVE"]
WEAK = "weak | letter | controls/letter-for-another-posting.txt | written-by user"
REPEAT = "repeat | letter | controls/letter-repeating-resume.txt | written-by user"
# The fake reader of case R1, as the spec writes it.
R1_FAKE = ["score-resume 8", "score-letter 8", "score-answers 8",
           'score-letter containing "Dear Tollgate Ferry crew office," 3',
           'repeat | write "letter repeats the resume\u2019s scheduling claim" in REPEATS']


def default_values():
    """The plan of round 1 as the spec writes it (section 5), with the fake reader of R1."""
    return dict(
        posting="postings/alder-fen-volunteer-coordinator.txt",
        packet="garden-coordinator",
        stage="first-screen",
        parts=list(PARTS),
        control=[WEAK, REPEAT],
        control_at_most="4",
        lenses=["recruiter | lenses/recruiter.lens.txt | author-edited-version no",
                "hiring-manager | lenses/hiring-manager.lens.txt | author-edited-version no"],
        readers=["reader-1 | fake | cost 1 | family m1", "reader-2 | fake | cost 1 | family m2"],
        reads_per_reader="3",
        control_reads_per_reader="2",
        rules=list(RULES),
        spend_ceiling="32",
        fake_reader=list(R1_FAKE),
    )


def plan_text(**changes):
    """The default plan as text, with the named lines changed; a value of None leaves a key
    out and a list is written one item to a line."""
    values = default_values()
    values.update(changes)
    out = []
    for key, value in values.items():
        name = key.replace("_", "-")
        if value is None:
            continue
        if isinstance(value, list):
            out.append("%s:" % name)
            out.extend("  " + item for item in value)
        else:
            out.append("%s: %s" % (name, value))
    return "".join(line + "\n" for line in out)


def sha256_of(path):
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def read(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def write(path, text):
    with open(path, "w", encoding="utf-8", newline="") as handle:
        handle.write(text)


class PacketCase(unittest.TestCase):
    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)

    def round(self, name="round-1", text=None, **changes):
        """A round folder with the fixture files and a plan; returns the plan's path."""
        folder = os.path.join(self.tmp, name)
        shutil.copytree(FX, folder)
        path = os.path.join(folder, "plan.txt")
        write(path, plan_text(**changes) if text is None else text)
        return path

    def frozen(self, name="round-1", **changes):
        path = self.round(name, **changes)
        result = packet.freeze(path)
        self.assertEqual(result.exit_code, 0, result.error)
        return path

    def refused(self, *parts, **changes):
        """Freeze the changed default plan and return the refusal; no freeze is written."""
        path = self.round("refused-%d" % len(os.listdir(self.tmp)), **changes)
        result = packet.freeze(path)
        self.assertEqual((result.exit_code, result.ran), (2, False), result.text)
        self.assertFalse(os.path.exists(path + ".freeze"))
        for part in parts:
            self.assertIn(part, result.error)
        return result.error


class FreezeTests(PacketCase):
    def test_the_freeze_of_the_spec_plan_names_ten_hashes_and_the_stage(self):
        path = self.frozen()
        folder = os.path.dirname(path)
        lines = read(path + ".freeze").splitlines()
        hashed = dict(line.split("  ", 1)[::-1] for line in lines if "  " in line)
        labels = ["plan.txt", "postings/alder-fen-volunteer-coordinator.txt",
                  "parts/resume.txt", "parts/letter.txt", "parts/answers.txt",
                  "controls/letter-for-another-posting.txt",
                  "controls/letter-repeating-resume.txt", "lenses/recruiter.lens.txt",
                  "lenses/hiring-manager.lens.txt"]
        self.assertEqual(len(hashed), 10)
        for label in labels:
            self.assertEqual(hashed[label], sha256_of(os.path.join(folder, label)), label)
        self.assertEqual(hashed["PROMPT.txt (built into the tool)"],
                         hashlib.sha256(packet.PROMPT.encode("utf-8")).hexdigest())
        self.assertIn("revision: 2", lines)
        self.assertIn("stage: first-screen", lines)
        self.assertEqual(packet.parse(path).reads_per_lens(), 14)

    def test_the_prompt_is_the_text_the_spec_gives(self):
        spec = read(os.path.join(ROOT, "docs", "specs", "packet.md"))
        block = spec.split("The full built-in `PROMPT.txt` is:\n\n```text\n")[1]
        self.assertEqual(packet.PROMPT, block.split("```")[0])

    def test_a_freeze_over_a_freeze_is_refused(self):
        path = self.frozen()
        result = packet.freeze(path)
        self.assertEqual(result.exit_code, 2)
        self.assertIn("a freeze file already exists", result.error)

    def test_every_plan_error_is_found_by_freeze(self):
        letter = PARTS[1]
        cases = [
            ({"posting": None}, "the plan names no posting"),
            ({"packet": None}, "the plan names no packet"),
            ({"packet": "garden coordinator"}, "packet holds letters, digits and - only"),
            ({"stage": None}, "the plan names no stage"),
            ({"parts": [letter]}, "the plan needs two or more parts"),
            ({"parts": PARTS + ["Letter | parts/resume.txt | drafted-by user"]},
             "the part Letter is named twice"),
            ({"parts": PARTS + ["x/y | parts/resume.txt | drafted-by user"]}, "a name holds"),
            ({"parts": PARTS + ["more | parts/resume.txt"]}, "a part is written"),
            ({"parts": PARTS + ["more | parts/resume.txt | drafted-by me"]}, "drafted-by is"),
            ({"control": None}, "needs a weak control for letter"),
            ({"control": [REPEAT]}, "needs a weak control for letter"),
            ({"control": [WEAK]}, "needs a repeat control"),
            ({"control": [WEAK, WEAK, REPEAT]}, "a part has one weak control: letter"),
            ({"control": [WEAK, REPEAT, REPEAT]}, "a plan has one repeat control"),
            ({"rules": [RULES[0].replace("score-letter", "score-resume")]},
             "needs a weak control for resume"),
            ({"lenses": ["repeat | lenses/recruiter.lens.txt | author-edited-version no"]},
             "a lens may not be named repeat"),
            ({"fake_reader": ['score-cv containing "x" 3']}, "not a part of the plan: cv"),
            ({"control": ["weak | cv | parts/resume.txt | written-by user"]},
             "not a part of the plan: cv"),
            ({"control": ["strong | letter | parts/letter-v2.txt | written-by user"]},
             "a control is written"),
            ({"control_at_most": None}, "sets no control-at-most"),
            ({"control_at_most": "low"}, "control-at-most must be a whole number"),
            ({"lenses": ["weak | lenses/recruiter.lens.txt | author-edited-version no"]},
             "a lens may not be named weak"),
            ({"lenses": ["recruiter | lenses/recruiter.lens.txt | author-edited-version no | "
                         "criteria a,b"]}, "a packet lens takes no criteria"),
            ({"lenses": ["recruiter | lenses/recruiter.lens.txt"]},
             "a lens needs author-edited-version yes or no: recruiter"),
            ({"readers": None}, "the plan has no reader"),
            ({"rules": ["recruiter | PASS if score at least 7 in 5 of 6; otherwise "
                        "INCONCLUSIVE"]}, "score-<role> at least"),
            ({"rules": ["recruiter | PASS if score-cv at least 7 in 5 of 6; otherwise "
                        "INCONCLUSIVE"]}, "not a part of the plan: cv"),
            ({"fake_reader": ["score-cv 3"]}, "not a part of the plan: cv"),
            ({"fake_reader": ["version | score 3"]}, "after the rule comes [| read <k>]"),
            ({"follows": "../round-0/plan.txt"}, "follows must name a .freeze file"),
            ({"series_note": "first"}, "series-note is set but the plan names no series file"),
            ({"sidedness": "two"}, "unknown key sidedness"),
            ({"anchors": ["strong | x | written-by user"]}, "unknown key anchors"),
        ]
        for changes, message in cases:
            with self.subTest(message=message):
                self.refused(message, **changes)

    def test_invalid_optional_counts_refuse_freeze(self):
        for key in ("spend_ceiling", "read_timeout", "min_valid_reads"):
            with self.subTest(key=key):
                self.refused(key.replace("_", "-"), **{key: "typo"})

    def test_freeze_refuses_existing_numbered_result(self):
        path = self.round()
        result_path = os.path.join(os.path.dirname(path), "result-1.txt")
        write(result_path, "earlier result\n")
        result = packet.freeze(path)
        self.assertEqual(result.exit_code, 2)
        self.assertIn("result-1.txt", result.error)
        self.assertFalse(os.path.exists(path + ".freeze"))
        self.assertEqual(read(result_path), "earlier result\n")

    def test_family_is_read_as_ab_reads_it_and_is_optional(self):
        plan = packet.parse_text(plan_text(readers=["a | fake | family M1", "b | fake"]))
        self.assertEqual([r.family for r in plan.readers], ["m1", None])

    def test_r10_an_unchanged_or_empty_control_is_refused(self):
        letter = read(os.path.join(FX, "parts", "letter.txt"))
        spaced = letter.replace(" ", "  ").replace("\n", "\n\n")
        for name, kind in (("letter-for-another-posting.txt", "weak"),
                           ("letter-repeating-resume.txt", "repeat")):
            for text, message in ((letter, "shows no changed line"),
                                  (spaced, "shows no changed line"),
                                  ("\t\n\n \t\n", "is empty")):
                with self.subTest(kind=kind, text=text):
                    path = self.round("r10-%d" % len(os.listdir(self.tmp)))
                    write(os.path.join(os.path.dirname(path), "controls", name), text)
                    result = packet.freeze(path)
                    self.assertEqual(result.exit_code, 2)
                    self.assertIn("the %s control" % kind, result.error)
                    self.assertIn(message, result.error)
                    self.assertFalse(os.path.exists(path + ".freeze"))

    def test_two_parts_that_are_the_same_are_refused(self):
        self.refused("two parts show no changed line: resume and cv",
                     parts=PARTS + ["cv | parts/resume.txt | drafted-by user"])

    def test_a_missing_or_blank_input_is_refused(self):
        self.refused("missing input: parts/nothing.txt",
                     parts=PARTS + ["more | parts/nothing.txt | drafted-by user"])
        path = self.round("blank")
        write(os.path.join(os.path.dirname(path), "lenses", "recruiter.lens.txt"), " \n")
        result = packet.freeze(path)
        self.assertEqual(result.exit_code, 2)
        self.assertIn("the lens file is blank", result.error)


class FollowsTests(PacketCase):
    FOLLOWS = "../round-1/plan.txt.freeze"
    SECOND_LETTER = [PARTS[0], "letter | parts/letter-v2.txt | drafted-by user", PARTS[2]]

    def setUp(self):
        PacketCase.setUp(self)
        self.first = self.frozen()

    def second(self, **changes):
        changes.setdefault("parts", list(self.SECOND_LETTER))
        changes.setdefault("follows", self.FOLLOWS)
        return self.round("round-2", **changes)

    def test_r8_a_round_that_changes_a_part_freezes(self):
        path = self.second()
        result = packet.freeze(path)
        self.assertEqual(result.exit_code, 0, result.error)

    def test_r16_a_changed_prompt_refuses_the_following_freeze(self):
        path = self.second()
        with mock.patch.object(packet, "PROMPT", packet.PROMPT + "\nchanged"):
            self.assert_refused(path, "changed since the earlier round: " + packet.PROMPT_LABEL)

    def line_of(self, path, text):
        return [number for number, line in enumerate(read(path).splitlines(), 1)
                if text in line][0]

    def assert_refused(self, path, *parts):
        result = packet.freeze(path)
        self.assertEqual(result.exit_code, 2)
        self.assertFalse(os.path.exists(path + ".freeze"))
        for part in parts:
            self.assertIn(part, result.error)

    def test_r9_a_changed_rule_is_refused_naming_its_line(self):
        rules = [RULES[0].replace("at least 7", "at least 6"), RULES[1]]
        path = self.second(rules=rules)
        self.assert_refused(path, "plan line %d: a follows round keeps rules"
                            % self.line_of(path, "at least 6"))

    def test_r12_a_changed_stage_is_refused_naming_its_line(self):
        path = self.second(stage="second-screen")
        self.assert_refused(path, "plan line %d: a follows round keeps stage"
                            % self.line_of(path, "stage:"))

    def test_every_other_key_is_held(self):
        for changes, key in (({"reads_per_reader": "4"}, "reads-per-reader"),
                             ({"control_at_most": "5"}, "control-at-most"),
                             ({"spend_ceiling": None}, "spend-ceiling"),
                             ({"min_valid_reads": "3"}, "min-valid-reads"),
                             ({"packet": "other"}, "packet")):
            with self.subTest(key=key):
                path = self.second(**changes)
                self.assert_refused(path, "a follows round keeps %s" % key)
                shutil.rmtree(os.path.dirname(path))

    def test_a_changed_file_is_refused_by_its_hash(self):
        for name in ("lenses/recruiter.lens.txt", "controls/letter-for-another-posting.txt",
                     "controls/letter-repeating-resume.txt",
                     "postings/alder-fen-volunteer-coordinator.txt"):
            with self.subTest(name=name):
                path = self.second()
                target = os.path.join(os.path.dirname(path), name)
                write(target, read(target) + "One more line.\n")
                self.assert_refused(path, "changed since the earlier round: %s" % name)
                shutil.rmtree(os.path.dirname(path))

    def test_follows_refuses_changed_reader_file_argument(self):
        argument = os.path.join(self.tmp, "reader-options.txt")
        write(argument, "original\n")
        readers = ['reader-1 | /usr/bin/false "%s" | cost 1' % argument]
        self.frozen("reader-round-1", readers=readers, fake_reader=None)
        write(argument, "changed\n")
        path = self.second(readers=readers, fake_reader=None,
                           follows="../reader-round-1/plan.txt.freeze")
        self.assert_refused(path, "reader reader-1 program (word 2)")

    def test_a_held_file_is_checked_even_when_a_part_names_it_too(self):
        control = "controls/letter-for-another-posting.txt"
        parts = self.SECOND_LETTER[:2] + ["answers | %s | drafted-by user" % control]
        path = self.second(parts=parts)
        target = os.path.join(os.path.dirname(path), control)
        write(target, read(target) + "One more line.\n")
        self.assert_refused(path, "changed since the earlier round: %s" % control)

    def test_the_parts_block_may_differ_in_any_way_the_rules_allow(self):
        for parts in ([PARTS[1], PARTS[0], PARTS[2]],
                      PARTS + ["cv | parts/letter-v2.txt | drafted-by user"]):
            with self.subTest(parts=parts):
                path = self.second(parts=parts)
                write(path, read(path).replace("parts:\n", "parts:\n  # a note\n"))
                result = packet.freeze(path)
                self.assertEqual(result.exit_code, 0, result.error)
                shutil.rmtree(os.path.dirname(path))

    def test_every_other_byte_of_the_plan_is_held(self):
        for before, after, key in (("stage: ", "stage:  ", "stage"),
                                   ("posting:", "# new note\nposting:", "the opening lines")):
            with self.subTest(after=after):
                path = self.second()
                write(path, read(path).replace(before, after, 1))
                self.assert_refused(path, "a follows round keeps %s" % key)
                shutil.rmtree(os.path.dirname(path))

    def test_r16_a_round_that_already_follows_replaces_the_value(self):
        second = self.second()
        self.assertEqual(packet.freeze(second).exit_code, 0)
        third = self.round("round-3", parts=list(PARTS),
                           follows="../round-2/plan.txt.freeze")
        result = packet.freeze(third)
        self.assertEqual(result.exit_code, 0, result.error)

    def test_the_earlier_plan_must_be_the_one_frozen_under_revision_2(self):
        freeze = self.first + ".freeze"
        kept = read(freeze)
        write(freeze, kept.replace("revision: 2", "revision: 1"))
        path = self.second()
        self.assert_refused(path, "frozen under an earlier revision")
        write(freeze, kept)
        write(self.first, read(self.first) + "# edited\n")
        self.assert_refused(path, "changed since the freeze: ../round-1/plan.txt")

    def test_follows_in_this_folder_is_refused(self):
        path = os.path.join(os.path.dirname(self.first), "again.txt")
        write(path, plan_text(follows="plan.txt.freeze"))
        self.assert_refused(path, "follows names a run in this folder")


def fake_with(*extra):
    return list(R1_FAKE) + list(extra)


class RunTests(PacketCase):
    def ran(self, code=0, name="round-1", **changes):
        path = self.frozen(name, **changes)
        result = packet.run(path)
        self.assertEqual(result.exit_code, code, result.error or result.text)
        return path, result.text

    def verdicts(self, text):
        return dict((line.split()[1], line.split()[4]) for line in text.splitlines()
                    if " verdict: " in line)

    def test_r1_both_rules_pass_and_nothing_is_written_outside_the_run_folder(self):
        path = self.frozen()
        before = self.tree()
        result = packet.run(path)
        self.assertEqual(result.exit_code, 0, result.error)
        self.assertEqual(self.verdicts(result.text), {"r1": "PASS", "r2": "PASS"})
        self.assertIn("reads: planned 28, valid 28, failed 0, not run 0", result.text)
        self.assertIn("control l1 weak letter: fired", result.text)
        self.assertIn("control l2 repeat letter: fired", result.text)
        self.assertIn("[uncalibrated]", result.text)
        self.assertIn("reader reader-1: family m1", result.text)
        for new in set(self.tree()) - set(before):
            self.assertTrue(new.startswith("round-1" + os.sep), new)
        again = packet.score(path)
        self.assertEqual((again.exit_code, again.text), (0, result.text), again.error)

    def tree(self):
        return [os.path.relpath(os.path.join(at, name), self.tmp)
                for at, dirs, names in os.walk(self.tmp) for name in dirs + names]

    def test_r11_a_read_folder_holds_the_posting_lens_prompt_and_parts(self):
        path, _text = self.ran()
        reads = os.path.join(os.path.dirname(path), "reads", "l1")
        names = ["LENS.txt", "PART-answers.txt", "PART-letter.txt", "PART-resume.txt",
                 "POSTING.txt", "PROMPT.txt", "REPLY.txt"]
        for number in os.listdir(reads):
            self.assertEqual(sorted(os.listdir(os.path.join(reads, number))), names)
        self.assertIn("Tollgate", read(os.path.join(reads, "1", "PART-letter.txt")))

    def test_r2_a_part_edited_after_the_freeze_stops_the_run(self):
        path = self.frozen()
        write(os.path.join(os.path.dirname(path), "parts", "letter.txt"), "changed\n")
        result = packet.run(path)
        self.assertEqual(result.exit_code, 2)
        self.assertIn("changed since the freeze: parts/letter.txt", result.error)
        self.assertFalse(os.path.exists(os.path.join(os.path.dirname(path), "reads")))

    def test_changed_input_during_capture_refuses_before_any_read(self):
        path = self.frozen()
        letter = os.path.join(os.path.dirname(path), "parts", "letter.txt")
        checked = packet._checked

        def edit_after_verification(plan_path):
            result = checked(plan_path)
            write(letter, "changed\n")
            return result

        with mock.patch.object(packet, "_checked", side_effect=edit_after_verification):
            result = packet.run(path)
        self.assertEqual(result.exit_code, 2)
        self.assertIn("changed since the freeze: parts/letter.txt", result.error)
        self.assertFalse(os.path.exists(os.path.join(os.path.dirname(path), "reads")))

    def test_r2_a_changed_prompt_stops_the_run(self):
        path = self.frozen()
        with mock.patch.object(packet, "PROMPT", packet.PROMPT + "x"):
            result = packet.run(path)
        self.assertEqual(result.exit_code, 2)
        self.assertIn("PROMPT.txt", result.error)

    def test_r3_and_r21_a_missing_score_fails_that_read_only(self):
        # Read 9 is the recruiter's first real read, so five of its six count; read 1 is the
        # hiring manager's first weak read, a control no rule of that lens needs.
        for read_number, lens, first in ((9, "recruiter", "INCONCLUSIVE"),
                                         (1, "hiring-manager", "PASS")):
            with self.subTest(read=read_number):
                _path, text = self.ran(1, "r3-%d" % read_number, fake_reader=fake_with(
                    "%s | omit SCORE-letter | read %d" % (lens, read_number)))
                self.assertIn("missing SCORE-letter", text)
                self.assertEqual(self.verdicts(text), {"r1": first, "r2": "PASS"})

    def test_r4_and_r20_a_weak_control_that_scores_high_excludes_its_lens(self):
        _path, text = self.ran(fake_reader=fake_with("recruiter | weak | score-letter 9"))
        self.assertEqual(self.verdicts(text), {"r1": "INCONCLUSIVE", "r2": "PASS"})
        self.assertIn("rule r1 (l1) reason: l1 excluded: weak control for letter", text)

    def test_r5_every_reply_invalid_is_dead(self):
        _path, text = self.ran(1, fake_reader=fake_with("omit READ"))
        self.assertIn("DEAD: 0 of 28 planned reads are valid", text)

    def test_r13_repeats_left_out_or_blank_fails_the_read(self):
        for index, rule in enumerate(("omit REPEATS | read 9", 'write " " in REPEATS | read 9')):
            with self.subTest(rule=rule):
                _path, text = self.ran(1, "r13-%d" % index,
                                       fake_reader=fake_with("recruiter | " + rule))
                self.assertIn("failed read l1/9", text)

    def test_r14_a_repeat_control_that_does_not_fire(self):
        _path, text = self.ran(fake_reader=R1_FAKE[:-1])
        self.assertEqual(self.verdicts(text), {"r1": "PASS", "r2": "INCONCLUSIVE"})

    def test_r15_no_countable_reader_is_inconclusive_and_not_dead(self):
        for index, changes in enumerate((
                {"readers": ["reader-1 | fake | not-blind", "reader-2 | fake | not-blind"]},
                {"fake_reader": fake_with('write "I know her" in PRIOR')})):
            with self.subTest(changes=changes):
                _path, text = self.ran(0, "r15-%d" % index, **changes)
                self.assertEqual(self.verdicts(text),
                                 {"r1": "INCONCLUSIVE", "r2": "INCONCLUSIVE"})
                self.assertNotIn("DEAD", text)

    def test_r6_a_live_plan_without_live_prints_and_writes_nothing(self):
        live = ["reader-1 | /usr/bin/false | cost 1", "reader-2 | /usr/bin/false | cost 1"]
        path = self.frozen(readers=live, fake_reader=None)
        before = sorted(os.listdir(os.path.dirname(path)))
        with mock.patch.object(ab_reader_command, "run_reader_command") as started:
            result = packet.run(path)
        self.assertEqual((result.exit_code, started.call_count), (0, 0), result.error)
        self.assertIn("estimated spend: 28", result.text)
        self.assertIn("not run", result.text)
        self.assertEqual(sorted(os.listdir(os.path.dirname(path))), before)

    def test_the_spend_ceiling_cuts_the_run(self):
        path, text = self.ran(1, spend_ceiling="5")
        self.assertIn("cut: ran 5 of 28 planned reads at spend ceiling 5", text)
        self.assertEqual(len(os.listdir(os.path.join(os.path.dirname(path), "reads", "l1"))), 5)

    def test_r7_a_second_run_is_refused(self):
        path, _text = self.ran()
        self.assertEqual(packet.run(path).exit_code, 2)

    def test_r8_a_following_round_names_the_changed_part(self):
        self.ran()
        _path, text = self.ran(name="round-2", follows="../round-1/plan.txt.freeze",
                               parts=list(FollowsTests.SECOND_LETTER))
        self.assertIn("changed since round-1: letter", text)

    def test_r17_score_refuses_what_the_record_does_not_vouch_for(self):
        path, _text = self.ran()
        folder = os.path.dirname(path)
        reply = os.path.join(folder, "reads", "l1", "9", "REPLY.txt")
        kept = read(reply)
        write(reply, kept.replace("SCORE-letter: 8", "SCORE-letter: 9"))
        result = packet.score(path)
        self.assertEqual(result.exit_code, 2)
        self.assertIn("a reply does not match the run record: l1/9", result.error)
        write(reply, kept)
        record = os.path.join(folder, "run-record.txt")
        write(record, "freeze sha256: 0\n" + read(record).split("\n", 1)[1])
        self.assertIn("not of this freeze", packet.score(path).error)

    def test_r17_score_refuses_a_changed_prompt(self):
        path, _text = self.ran()
        with mock.patch.object(packet, "PROMPT", packet.PROMPT + "\nchanged"):
            result = packet.score(path)
        self.assertEqual(result.exit_code, 2)
        self.assertIn("changed since the freeze: " + packet.PROMPT_LABEL, result.error)
        self.assertFalse(os.path.exists(os.path.join(os.path.dirname(path), "result-2.txt")))

    def test_score_refuses_reply_left_in_failed_slot(self):
        path, _text = self.ran()
        folder = os.path.dirname(path)
        record = os.path.join(folder, "run-record.txt")
        lines = read(record).splitlines()
        write(record, "\n".join("failed l1/1 failed reader" if line.startswith("done l1/1 ")
                                else line for line in lines) + "\n")
        result = packet.score(path)
        self.assertEqual(result.exit_code, 2)
        self.assertIn("a failed slot holds a reply: l1/1", result.error)
        self.assertFalse(os.path.exists(os.path.join(folder, "result-2.txt")))

    def test_score_refuses_a_cut_log_edited_to_claim_completion(self):
        path, _text = self.ran(1, spend_ceiling="2")
        folder = os.path.dirname(path)
        log = os.path.join(folder, "run-log.txt")
        write(log, read(log).replace("cut: yes", "cut: no"))
        result = packet.score(path)
        self.assertEqual(result.exit_code, 2)
        self.assertIn("the run log does not match the run record", result.error)
        self.assertFalse(os.path.exists(os.path.join(folder, "result-2.txt")))

    def test_r18_a_run_stopped_early_scores_what_it_has_and_exits_2(self):
        path = self.frozen()
        real = packet.fake_reply

        def failing(read_, *rest):
            if read_.number == 4:
                raise reader_harness.RunFolderError("write", "x", "stop")
            return real(read_, *rest)

        with mock.patch.object(packet, "fake_reply", failing):
            result = packet.run(path)
        self.assertEqual(result.exit_code, 2, result.error)
        self.assertIn("stopped: ", result.text)
        self.assertIn("reads: planned 28, valid 3, failed 0, not run 25", result.text)


class PacketSeriesTests(PacketCase):
    def setUp(self):
        super().setUp()
        self.series_path = os.path.join(self.tmp, "garden.series.tsv")
        self.header = series.HEADER + "\n"
        write(self.series_path, self.header)
        self.keys = {"series": "../garden.series.tsv", "series_note": "first full packet"}

    def recorded(self, name="round-1", code=0, **changes):
        path = self.frozen(name, **self.keys, **changes)
        result = packet.run(path)
        self.assertEqual(result.exit_code, code, result.error or result.text)
        return path, result

    def row(self):
        rows = series.parse(read(self.series_path).encode("utf-8"), self.series_path)
        self.assertEqual(len(rows), 1)
        return rows[0]

    def manifest(self, plan_path):
        return os.path.join(os.path.dirname(plan_path), packet.MANIFEST)

    def test_r1_admits_a_packet_with_the_manifest_digest_and_verdicts(self):
        with mock.patch.object(series, "utc_day", return_value="2026-12-13"):
            path, result = self.recorded()
        folder = os.path.dirname(path)
        manifest = self.manifest(path)
        expected = "".join("%s\t%s\n" % (part.role, sha256_of(os.path.join(folder, part.path)))
                           for part in packet.parse(path).parts)
        self.assertEqual(read(manifest), expected)
        plan_digest = sha256_of(path)
        self.assertEqual(read(self.series_path), self.header + "\t".join([
            "garden-coordinator", "", sha256_of(manifest),
            sha256_of(os.path.join(folder, default_values()["posting"])), "round-1", plan_digest,
            "round-1@%s: r1 PASS, r2 PASS" % plan_digest, "2026-12-13",
            "first full packet"]) + "\n")
        self.assertIn("series: added row garden-coordinator", result.text)
        self.assertNotIn("series:", read(os.path.join(folder, "result-1.txt")))

    def test_r5_a_dead_run_records_its_verdicts(self):
        _path, result = self.recorded(code=1, fake_reader=fake_with("omit READ"))
        self.assertIn("DEAD: 0 of 28 planned reads are valid", result.text)
        self.assertTrue(self.row()["result"].endswith(": r1 INCONCLUSIVE, r2 INCONCLUSIVE"))

    def test_manifest_hashes_the_extracted_pdf_text_seen_by_readers(self):
        parts = [PARTS[0].replace("resume.txt", "resume.PDF"), *PARTS[1:]]
        path = self.round(parts=parts, **self.keys)
        folder = os.path.dirname(path)
        pdf = os.path.join(folder, "parts", "resume.PDF")
        write(pdf, "invented PDF bytes")
        extracted = "Extracted text with a final page break\n\f"
        with mock.patch.object(reader_harness.pdf_text, "pdf_text", return_value=extracted):
            self.assertEqual(packet.freeze(path).exit_code, 0)
            self.assertEqual(packet.run(path).exit_code, 0)
            self.assertEqual(packet.score(path).exit_code, 0)
        reader_copy = os.path.join(folder, "reads", "l1", "9", packet.part_file("resume"))
        expected = "resume\t%s" % hashlib.sha256(extracted.encode("utf-8")).hexdigest()
        self.assertEqual(read(self.manifest(path)).splitlines()[0], expected)
        self.assertEqual(sha256_of(reader_copy), expected.split("\t")[1])
        self.assertNotEqual(sha256_of(reader_copy), sha256_of(pdf))

    def test_r8_follow_up_appends_only_one_item_and_can_itself_be_followed(self):
        self.recorded()
        original = read(self.series_path)
        first_result = self.row()["result"]
        path, result = self.recorded("round-2", follows=FollowsTests.FOLLOWS,
                                     parts=FollowsTests.SECOND_LETTER)
        self.assertIn("changed since round-1: letter", result.text)
        item = "; round-2@%s follows %s: r1 PASS, r2 PASS" % (
            sha256_of(path), sha256_of(self.manifest(path)))
        self.assertEqual(read(self.series_path), original.replace(first_result, first_result + item))
        repeated = packet.score(path)
        self.assertIn("series: no change", repeated.text)
        self.assertEqual(read(self.series_path), original.replace(first_result, first_result + item))
        self.recorded("round-3", follows="../round-2/plan.txt.freeze", parts=PARTS)
        self.assertEqual([item[0] for item in self.row()["items"]],
                         ["round-1", "round-2", "round-3"])

    def test_r18_stopped_run_and_rescore_write_no_series_entry(self):
        path = self.frozen(**self.keys)
        fake_reply = packet.fake_reply

        def interrupt(read_, *args):
            if read_.number == 2:
                raise KeyboardInterrupt
            return fake_reply(read_, *args)

        with mock.patch.object(packet, "fake_reply", side_effect=interrupt):
            result = packet.run(path)
        self.assertEqual(result.exit_code, 2, result.error)
        self.assertIn("stopped: interrupted", result.text)
        self.assertEqual(packet.score(path).exit_code, 2)
        self.assertEqual(read(self.series_path), self.header)
        self.assertFalse(os.path.lexists(self.series_path + ".lock"))

    def test_run_refuses_a_preexisting_manifest_file_or_link(self):
        for name in ("file", "link"):
            with self.subTest(name=name):
                path = self.frozen(name, **self.keys)
                manifest = self.manifest(path)
                if name == "file":
                    write(manifest, "kept")
                else:
                    os.symlink("missing", manifest)
                result = packet.run(path)
                self.assertEqual((result.exit_code, result.ran), (2, False))
                self.assertIn(packet.MANIFEST, result.error)
                self.assertFalse(os.path.exists(os.path.join(os.path.dirname(path), "reads")))
                self.assertTrue(os.path.lexists(manifest))
        self.assertEqual(read(self.series_path), self.header)

    def test_freeze_and_run_refuse_manifest_input_aliases(self):
        for name in ("direct", "symlink", "hardlink"):
            with self.subTest(name=name):
                path = self.round(name)
                label = "parts/letter.txt"
                source = os.path.join(os.path.dirname(path), label)
                manifest = self.manifest(path)
                if name == "direct":
                    write(path, read(path).replace(label, packet.MANIFEST))
                else:
                    self.assertEqual(packet.freeze(path).exit_code, 0)
                    (os.symlink if name == "symlink" else os.link)(source, manifest)
                    result = packet.run(path)
                    self.assertEqual(result.exit_code, 2)
                    self.assertIn("reserved", result.error)
                    os.remove(path + ".freeze")
                result = packet.freeze(path)
                self.assertEqual(result.exit_code, 2)
                self.assertIn("reserved", result.error)

    def test_score_refuses_a_missing_or_mismatched_manifest(self):
        path, _result = self.recorded()
        original = read(self.series_path)
        for body in (None, "letter\t" + "0" * 64 + "\n"):
            with self.subTest(body=body):
                if body is None:
                    os.remove(self.manifest(path))
                else:
                    write(self.manifest(path), body)
                result = packet.score(path)
                self.assertEqual(result.exit_code, 2)
                self.assertIn(packet.MANIFEST, result.error)
                self.assertFalse(os.path.exists(os.path.join(os.path.dirname(path), "result-2.txt")))
                self.assertEqual(read(self.series_path), original)

    def test_score_refuses_conflicting_manifest_digests_in_run_record(self):
        path, _ = self.recorded()
        folder = os.path.dirname(path)
        record = os.path.join(folder, packet.RUN_RECORD)
        write(record, read(record) + "manifest sha256: " + "0" * 64 + "\n")
        original = read(self.series_path)
        result = packet.score(path)
        self.assertEqual(result.exit_code, 2)
        self.assertIn("manifest", result.error)
        self.assertFalse(os.path.exists(os.path.join(folder, "result-2.txt")))
        self.assertEqual(read(self.series_path), original)

    def test_freeze_refuses_manifest_used_as_reader_argument(self):
        path = self.round(fake_reader=None)
        manifest = self.manifest(path)
        write(manifest, "existing manifest\n")
        readers = ['reader-1 | /bin/cat "%s" | cost 1' % manifest]
        write(path, plan_text(readers=readers, fake_reader=None))
        result = packet.freeze(path)
        self.assertEqual(result.exit_code, 2)
        self.assertIn("manifest.tsv is reserved", result.error)
        self.assertFalse(os.path.exists(path + ".freeze"))

    def test_rescore_of_admitting_round_writes_a_result_and_leaves_series_bytes(self):
        path, result = self.recorded()
        original = read(self.series_path)
        scored = packet.score(path)
        self.assertEqual(scored.exit_code, 0, scored.error)
        self.assertIn("series: no change", scored.text)
        self.assertNotEqual(scored.text, result.text)
        self.assertTrue(os.path.isfile(os.path.join(os.path.dirname(path), "result-2.txt")))
        self.assertEqual(read(self.series_path), original)

    def test_byte_identical_follow_up_plans_in_two_folders_record_separate_entries(self):
        self.recorded()
        first, _ = self.recorded("round-2", follows=FollowsTests.FOLLOWS)
        second, _ = self.recorded("round-3", follows=FollowsTests.FOLLOWS)
        self.assertEqual(read(first), read(second))
        self.assertEqual(sha256_of(first + ".freeze"), sha256_of(second + ".freeze"))
        self.assertEqual([item[0] for item in self.row()["items"]],
                         ["round-1", "round-2", "round-3"])
        refused = self.round("round-4", **self.keys)
        self.assertEqual(read(refused), read(os.path.join(self.tmp, "round-1", "plan.txt")))
        result = packet.freeze(refused)
        self.assertEqual(result.exit_code, 2)
        self.assertIn("already holds this packet name", result.error)

    def test_follows_refuses_a_freeze_that_does_not_match_the_recorded_entry(self):
        first, _ = self.recorded()
        with open(first + ".freeze", "a", encoding="utf-8") as handle:
            handle.write("# changed\n")
        path = self.round("round-2", follows=FollowsTests.FOLLOWS, **self.keys)
        result = packet.freeze(path)
        self.assertEqual(result.exit_code, 2)
        self.assertIn("follows", result.error)
        self.assertIn("packet row garden-coordinator", result.error)

    def test_following_a_follow_up_checks_the_admitting_manifest_at_freeze_and_run(self):
        first, _ = self.recorded()
        self.recorded("round-2", follows=FollowsTests.FOLLOWS)
        changes = dict(self.keys, follows="../round-2/plan.txt.freeze")
        freeze_path = self.round("freeze-check", **changes)
        run_path = self.frozen("run-check", **changes)
        altered = read(self.series_path).replace(sha256_of(self.manifest(first)), "0" * 64, 1)
        write(self.series_path, altered)
        for check, path in ((packet.freeze, freeze_path), (packet.run, run_path)):
            with self.subTest(check=check.__name__):
                result = check(path)
                self.assertEqual(result.exit_code, 2)
                self.assertIn("follows", result.error)
                self.assertIn("garden-coordinator", result.error)
                self.assertFalse(os.path.exists(os.path.join(os.path.dirname(path), "reads")))
        self.assertFalse(os.path.exists(freeze_path + ".freeze"))
        self.assertEqual(read(self.series_path), altered)

    def test_series_write_failure_keeps_result_and_can_be_retried(self):
        path = self.frozen(**self.keys)
        with mock.patch.object(series, "_replace", side_effect=OSError("write failed")):
            result = packet.run(path)
        self.assertEqual(result.exit_code, 1)
        self.assertIn("series: not written: write failed", result.text)
        result_file = os.path.join(os.path.dirname(path), "result-1.txt")
        self.assertIn("exit status: 0\n", read(result_file))
        self.assertEqual(read(self.series_path), self.header)
        self.assertEqual(packet.score(path).exit_code, 0)
        self.assertEqual(self.row()["draft"], "garden-coordinator")

    def test_series_grammar_keeps_packet_and_ab_verdicts_in_separate_rows(self):
        self.recorded()
        original = read(self.series_path)
        packet_result = self.row()["result"]
        base_row = "\t".join(["base", "", "0" * 64, "", "", "", "", "2026-12-13", ""])
        data = original.replace(self.header, self.header + base_row + "\n")
        for invalid in (data.replace("garden-coordinator\t\t", "garden-coordinator\tbase\t"),
                        data.replace("r2 PASS", "h2 SUPPORTED"),
                        data.replace(packet_result, packet_result + "; round-2@" + "1" * 64
                                     + " follows abc: r1 FAIL"),
                        data.replace("r1 PASS, r2 PASS", "h1 SUPPORTED; round-2@" + "1" * 64
                                     + " follows " + "2" * 64 + ": r1 PASS")):
            with self.subTest(invalid=invalid):
                with self.assertRaises(series.Fault):
                    series.parse(invalid.encode("utf-8"), self.series_path)
        ab_row = "\t".join(["draft", "base", "1" * 64, "2" * 64, "ab-round", "3" * 64,
                            "ab-round@" + "3" * 64 + ": h1 SUPPORTED", "2026-12-13", ""])
        rows = series.parse((data + ab_row + "\n").encode("utf-8"), self.series_path)
        self.assertEqual([row["packet"] for row in rows], [False, True, False])


class CommandTests(PacketCase):
    def command(self, *args):
        """(exit code, stdout, stderr) of the command line, run here with an empty home."""
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(sys, "stdout", out), mock.patch.object(sys, "stderr", err):
            code = cli.main(list(args), {"HOME": self.tmp})
        return code, out.getvalue(), err.getvalue()

    def test_the_command_freezes_runs_and_scores(self):
        path = self.round(series="../garden-coordinator.series.tsv")
        series_path = os.path.join(self.tmp, "garden-coordinator.series.tsv")
        write(series_path, series.HEADER + "\n")
        for sub in ("freeze", "run", "score"):
            code, out, err = self.command("packet", sub, path)
            self.assertEqual((code, err), (0, ""), out)
        self.assertIn("rule r2 (l2) verdict: PASS", out)
        self.assertIn("series: no change", out)
        self.assertIn("garden-coordinator\t", read(series_path))

    def test_interrupt_records_stop_and_scores_partial_result(self):
        path = self.frozen()
        folder = os.path.dirname(path)
        reply = packet.fake_reply

        def interrupt(read_, *args):
            if read_.number == 2:
                raise KeyboardInterrupt
            return reply(read_, *args)

        with mock.patch.object(packet, "fake_reply", side_effect=interrupt):
            code, out, err = self.command("packet", "run", path)
        self.assertEqual((code, err), (2, "cannot run: stopped: interrupted\n"))
        self.assertIn("reads: planned 28, valid 1, failed 0, not run 27", out)
        self.assertIn("stopped: interrupted", read(os.path.join(folder, "run-record.txt")))
        self.assertEqual(read(os.path.join(folder, "result-1.txt")), out)
        self.assertEqual(self.command("packet", "score", path), (code, out, err))

    def test_interrupt_while_recording_a_saved_reply_scores_partial_result(self):
        for append_first in (False, True):
            with self.subTest(append_first=append_first):
                path = self.frozen("interrupt-%s" % append_first)
                folder = os.path.dirname(path)
                append = packet._append
                done = []

                def interrupt(where, lines):
                    done.extend(line for line in lines if line.startswith("done "))
                    if len(done) == 2 and lines == done[-1:]:
                        if append_first:
                            append(where, lines)
                        raise KeyboardInterrupt
                    append(where, lines)

                with mock.patch.object(packet, "_append", side_effect=interrupt):
                    code, out, err = self.command("packet", "run", path)
                self.assertEqual((code, err), (2, "cannot run: stopped: interrupted\n"))
                self.assertIn("reads: planned 28, valid 2, failed 0, not run 26", out)
                self.assertEqual(read(os.path.join(folder, "result-1.txt")), out)
                self.assertEqual(self.command("packet", "score", path), (code, out, err))

    def test_packet_refusal_prints_one_line_for_multiple_plan_errors(self):
        path = self.round(text="bad: 1\n")
        code, out, err = self.command("packet", "freeze", path)
        self.assertEqual((code, out), (2, ""))
        self.assertEqual(len(err.splitlines()), 1)
        self.assertTrue(err.startswith("cannot run: "))
        self.assertIn("unknown key bad", err)

    def test_packet_freeze_refuses_a_plan_with_no_rules(self):
        for index, (rules, named_series) in enumerate(((None, None), ([], "../garden.series.tsv"))):
            with self.subTest(rules=rules, series=named_series):
                path = self.round("no-rules-%d" % index, rules=rules, series=named_series)
                code, out, err = self.command("packet", "freeze", path)
                self.assertEqual((code, out, err), (2, "", "cannot run: the plan has no rule\n"))
                self.assertFalse(os.path.exists(path + ".freeze"))

    def test_packet_has_no_check_subcommand(self):
        code, _out, err = self.command("packet", "check", "plan.txt")
        self.assertEqual(code, 2)
        self.assertIn("unknown packet subcommand check", err)


if __name__ == "__main__":
    unittest.main()
