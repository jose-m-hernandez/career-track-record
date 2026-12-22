"""Tests for live readers in Reader A/B (career_track_record.ab). All data here is invented.

A "live" reader is any reader whose command is not the word ``fake``. These tests never start
a reader that reaches a network or uses credentials. Each one writes a small stub script
into its own temporary folder and names it as the command, as
``<this Python> <the stub's path>``; the only program started is this Python running that
stub. The tests that start it pass ``--live``, as the real command line requires.
"""

import os
import shlex
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from career_track_record import ab  # noqa: E402
from tests.test_ab import Setup, sha256_of  # noqa: E402

VALID_REPLY = ("READ: anything\nPRIOR: nothing\nSCORE-A: 6\nSCORE-B: 4\n"
               "PREFER: A, slightly\nDROVE-IT: x\nDOUBTS: y\nUNDERSOLD: z\n"
               "OVEREXPLAINED: w\nOWNED: v\nFLAG-FIXES: u\n")


def stub_command(case, source, extra=""):
    """Write ``source`` as a Python script in a fresh temporary folder and return the
    command that runs it: this Python, then the script's path, then ``extra``."""
    tmp = tempfile.TemporaryDirectory()
    case.addCleanup(tmp.cleanup)
    path = os.path.join(tmp.name, "stub.py")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(source)
    command = shlex.quote(sys.executable) + " " + shlex.quote(path)
    return command + (" " + extra if extra else "")


# A read-specific failure must happen after a successful preflight.
PASS_PROBE = ("if 'KNOWS: nothing' in open('PROMPT.txt', encoding='utf-8').read():\n"
              "    print('KNOWS: nothing')\n"
              "    raise SystemExit\n")


def read_stub_command(case, source, extra=""):
    return stub_command(case, PASS_PROBE + source, extra)


def reply_stub(**fields):
    """Source of a stub that prints a valid reply, with some fields replaced."""
    text = VALID_REPLY
    for label, value in fields.items():
        lines = [line for line in text.splitlines() if not line.startswith(label + ":")]
        text = "".join(line + "\n" for line in lines) + "%s: %s\n" % (label, value)
    return "import sys\nsys.stdout.write(%r)\n" % text


# Known limit: a reader's standard output and standard error are held in memory with no size limit; read-timeout bounds time only, so no test covers a reader that prints without end.
class LiveReaderCase(unittest.TestCase):
    def live(self, source, extra="", cost=None, **overrides):
        """A setup with a fake reader first and the stub second (one pair each per arm: the
        stub's reads are 3 and 4, and read 4 has skills-top in slot A)."""
        reader = "r2 | " + read_stub_command(self, source, extra)
        if cost is not None:
            reader += " | cost %d" % cost
        reader += " | family m2"
        overrides.setdefault("reads_per_reader", "2")
        return Setup(self, readers=["r1 | fake | family m1", reader], **overrides)

    def test_10_13_live_reader_without_live_flag_only_prints(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        marker = os.path.join(tmp.name, "marker.txt")
        source = "open(%r, 'w').write('ran')\n" % marker + reply_stub()
        s = self.live(source, cost=3)
        self.assertEqual(s.freeze().exit_code, 0)
        result = s.run()
        self.assertEqual((result.exit_code, result.ran, result.error), (0, True, ""))
        self.assertFalse(os.path.exists(marker))
        self.assertIn(shlex.quote(sys.executable), result.text)
        self.assertIn("reader r2: ", result.text)
        self.assertIn("(cost 3 per read)", result.text)
        self.assertIn("planned reads: 8\n", result.text)
        self.assertIn("estimated spend: 16 (the sum of the planned reads' declared costs; "
                      "the tool cannot see real spend)\n", result.text)
        self.assertIn("nothing was started and no reply was written", result.text)
        # Nothing was written: no key, no read folder, no run log, no result.
        self.assertEqual(sorted(os.listdir(s.folder)),
                         sorted(["plan.txt", "plan.txt.freeze", "posting.txt", "base.txt",
                                 "skills-top.txt", "skills-top-short.txt"]))
        # The same plan, run again with the flag, does start the reader.
        ran = s.run(live=True)
        self.assertEqual((ran.exit_code, ran.error), (0, ""))
        self.assertTrue(os.path.exists(marker))

    def preview_setup(self):
        """A frozen plan with a live reader, and the folder listing before the preview."""
        s = self.live(reply_stub())
        self.assertEqual(s.freeze().exit_code, 0)
        return s, sorted(os.listdir(s.folder))

    def preview_notes(self, s, before, **arguments):
        """Run without --live: exit 0, no error, nothing written. Return the note lines."""
        result = ab.run(s.plan_path, **arguments)
        self.assertEqual((result.exit_code, result.ran, result.error), (0, True, ""))
        self.assertEqual(sorted(os.listdir(s.folder)), before)
        return result.text, [x for x in result.text.splitlines() if x.startswith("note:")]

    def test_the_preview_without_an_author_says_live_needs_one(self):
        s, before = self.preview_setup()
        line = ("note: a run with --live needs --author NAME; add it to this command to have "
                "the name checked now: the run stops if a file holds the name, such as a "
                "résumé's own name line.")
        for author in (None, "", "  ", "\xad"):
            text, notes = self.preview_notes(s, before, author=author,
                                             author_variants=("Quill",))
            self.assertEqual(notes, [line])
            self.assertTrue(text.endswith(line + "\n"), text)

    def test_the_preview_names_each_file_that_holds_the_author_by_its_place(self):
        s, before = self.preview_setup()
        text, notes = self.preview_notes(s, before, author="Marlow Quenby",
                                         author_variants=("", "Velvetquarry"))
        line = ("note: a run with --live will stop: %s holds the author name or a variant; "
                "take that line out of a copy of the file and freeze the plan in a new folder "
                "(a folder holds one freeze).")
        self.assertEqual(notes, [line % place for place in
                                 ("the posting line 2", "version 1 line 1",
                                  "version 2 line 1", "version 3 line 1")])
        for hidden in ("Marlow", "Quenby", "Velvetquarry"):
            self.assertNotIn(hidden.casefold(), text.casefold())

    def test_the_preview_names_a_prompt_that_holds_the_author(self):
        s, before = self.preview_setup()
        _, notes = self.preview_notes(s, before, author="POSTING.txt")
        self.assertEqual(len(notes), 1, notes)
        self.assertIn("will stop: the prompt line ", notes[0])

    def test_the_preview_of_clean_files_with_an_author_adds_no_note(self):
        s, before = self.preview_setup()
        _, notes = self.preview_notes(s, before, author="Ada Quill",
                                      author_variants=("A. Quill", " ", "\xad"))
        self.assertEqual(notes, [])

    def test_a_plan_of_fake_readers_only_needs_no_live_flag(self):
        s = Setup(self)
        self.assertEqual(s.freeze().exit_code, 0)
        self.assertEqual(s.run(live=False).exit_code, 0)
        self.assertEqual(s.reply_count("c1"), 12)

    def test_the_preview_still_checks_the_freeze(self):
        s = self.live(reply_stub())
        self.assertEqual(s.freeze().exit_code, 0)
        s.edit("base.txt", lambda text: text + " \n")
        result = s.run()
        self.assertEqual(result.exit_code, 2)
        self.assertEqual(result.error.splitlines(), ["changed since the freeze: base.txt"])

    def test_10_35_stub_nonzero_exit_is_a_failed_read(self):
        source = ("import sys\n"
                  "sys.stdout.write(%r)\n"
                  "sys.stderr.write('stub failed\\n')\n"
                  "sys.exit(3)\n" % VALID_REPLY)
        s = self.live(source)
        result = s.frozen_run(live=True)
        self.assertEqual(result.exit_code, 1)
        self.assertEqual(result.error.splitlines(), [
            "failed read aa/3: exit status 3", "failed read aa/4: exit status 3",
            "failed read c1/3: exit status 3", "failed read c1/4: exit status 3"])
        lines = s.result_lines()
        self.assertIn("failed reads: 4", lines)
        self.assertIn("read c1/4: reader=r2 A=skills-top B=base FAILED (exit status 3)", lines)
        # The stub's standard output is not scored: only the fake reader's reads are valid.
        self.assertIn("reads all readers c1: valid=2 base=0 skills-top=0 tie=2", lines)
        self.assertFalse(s.exists(ab.READS_DIR, "c1", "4", ab.READ_REPLY))
        self.assertEqual(s.read(ab.READS_DIR, "c1", "4", ab.READ_STDERR), "stub failed\n")
        self.assertEqual(s.reply_count("c1"), 2)
        self.assertIn("exit status: 1", lines)

    def test_a_score_of_any_size_is_read_and_reported(self):
        before = (sys.get_int_max_str_digits() if hasattr(sys, "get_int_max_str_digits")
                  else None)
        s = self.live(reply_stub(**{"SCORE-A": "9" * 5000}))
        result = s.frozen_run(live=True)
        self.assertEqual((result.exit_code, result.error), (0, ""))
        lines = s.result_lines()
        self.assertTrue([x for x in lines if "scores=" in x and "9" * 5000 in x], lines[:5])
        if before is not None:
            self.assertEqual(sys.get_int_max_str_digits(), before)

    def test_a_null_byte_in_a_reader_command_refuses_before_reads(self):
        # shlex keeps the NUL in the argument, and a plan file can hold one.
        s = self.live(reply_stub(), extra="a" + chr(0) + "b")
        result = s.frozen_run(live=True)
        self.assertEqual(result.exit_code, 2)
        self.assertIn(f"reader 2 (r2, command {sys.executable}) unavailable (reader command could not run)", result.error)
        self.assertIn("both arms still have a reader", result.error)
        self.assertFalse(s.exists(ab.KEY_FILE))
        self.assertFalse(s.exists(ab.RUN_LOG))

    # Known limit: the tool stops the reader's own process on a timeout, not processes the
    # reader started. This test uses a stub that starts none.
    def test_10_36_stub_past_timeout_is_stopped(self):
        source = "import time\ntime.sleep(5)\nprint('too late')\n"
        s = Setup(self, readers=["r1 | fake | family m1",
                                 "r2 | " + stub_command(self, source) + " | cost 3 | family m2"],
                  reads_per_reader="2", read_timeout="1")
        result = s.frozen_run(live=True)
        self.assertEqual(result.exit_code, 2)
        self.assertIn(f"reader 2 (r2, command {sys.executable}) unavailable (timed out)", result.error)
        self.assertIn("both arms still have a reader", result.error)
        self.assertFalse(s.exists(ab.KEY_FILE))
        self.assertFalse(s.exists(ab.RUN_LOG))

    def test_10_37_stub_sees_exactly_four_files(self):
        source = (
            "import hashlib, os, sys\n"
            "names = sorted(os.listdir('.'))\n"
            "def digest(name):\n"
            "    with open(name, 'rb') as handle:\n"
            "        return hashlib.sha256(handle.read()).hexdigest()\n"
            "doubts = 'files=' + ','.join(names) + ' prompt=' + digest('PROMPT.txt')\n"
            "doubts += ' a=' + digest('A.txt') + ' b=' + digest('B.txt')\n"
            "doubts += ' posting=' + digest('POSTING.txt') + ' argv=' + repr(sys.argv[1:])\n"
            "sys.stdout.write('READ: anything\\nPRIOR: nothing\\nSCORE-A: 6\\n"
            "SCORE-B: 4\\nPREFER: A, slightly\\nDOUBTS: ' + doubts + '\\n')\n")
        s = self.live(source)
        self.assertEqual(s.freeze().exit_code, 0)
        result = s.run(live=True)
        self.assertEqual((result.exit_code, result.error), (0, ""))
        reply = ab.parse_reply(s.read(ab.READS_DIR, "c1", "4", ab.READ_REPLY))
        self.assertIsNone(reply.failure)
        doubts = dict(part.split("=", 1) for part in reply.fields["DOUBTS"].split(" "))
        self.assertEqual(doubts["files"], "A.txt,B.txt,POSTING.txt,PROMPT.txt")
        frozen = [line.split("  ", 1)[0] for line in s.read("plan.txt.freeze").splitlines()
                  if line.endswith("  " + ab.PROMPT_LABEL)]
        self.assertEqual(frozen, [doubts["prompt"]])
        # Read 4 of c1 (the stub's second) has skills-top in slot A and base in slot B.
        self.assertEqual(doubts["a"], sha256_of(s.path("skills-top.txt")))
        self.assertEqual(doubts["b"], sha256_of(s.path("base.txt")))
        self.assertEqual(doubts["posting"], sha256_of(s.path("posting.txt")))
        self.assertEqual(doubts["argv"], "[]")
        # After the read the folder also holds the reply and the log of standard error.
        self.assertEqual(sorted(os.listdir(s.read_folder("c1", 4))),
                         ["A.txt", "B.txt", "POSTING.txt", "PROMPT.txt", "REPLY.txt",
                          "STDERR.txt"])
        self.assertIn("reads all readers c1: valid=4 base=1 skills-top=1 tie=2",
                      s.result_lines())

    def test_the_command_is_split_into_words_and_run_without_a_shell(self):
        source = ("import sys\n"
                  "sys.stdout.write('READ: x\\nPRIOR: nothing\\nSCORE-A: 1\\nSCORE-B: 2\\n"
                  "PREFER: TIE\\nDOUBTS: ' + repr(sys.argv[1:]) + '\\n')\n")
        s = self.live(source, extra="--flag 'a b' \"$HOME\" '|' '*'")
        self.assertEqual(s.frozen_run(live=True).exit_code, 0)
        reply = ab.parse_reply(s.read(ab.READS_DIR, "aa", "4", ab.READ_REPLY))
        self.assertEqual(reply.fields["DOUBTS"], repr(["--flag", "a b", "$HOME", "|", "*"]))

    def test_standard_error_is_saved_and_never_scored(self):
        source = ("import sys\nsys.stdout.write(%r)\n"
                  "sys.stderr.write('PREFER: B, strongly\\nDOUBTS: from the log\\n')\n"
                  % VALID_REPLY)
        s = self.live(source, mechanisms=["from the log | default | supported at 1 or more"])
        result = s.frozen_run(live=True)
        self.assertEqual((result.exit_code, result.error), (0, ""))
        self.assertEqual(s.read(ab.READS_DIR, "c1", "4", ab.READ_STDERR),
                         "PREFER: B, strongly\nDOUBTS: from the log\n")
        self.assertIn("mechanism from the log in c1 count: 0 of 4 valid reads",
                      s.result_lines())
        self.assertIn("read c1/4: reader=r2 A=skills-top B=base scores=6/4 prefer=A, "
                      "slightly flags=none", s.result_lines())

    def test_a_command_that_is_not_found_refuses_before_reads(self):
        s = Setup(self, readers=["r1 | fake | family m1", "r2 | /no/such/reader-program | family m2"],
                  reads_per_reader="2")
        result = s.frozen_run(live=True)
        self.assertEqual(result.exit_code, 2)
        self.assertIn("reader 2 (r2, command /no/such/reader-program) unavailable (reader command not found)", result.error)
        self.assertIn("both arms still have a reader", result.error)
        self.assertFalse(s.exists(ab.KEY_FILE))
        self.assertFalse(s.exists(ab.RUN_LOG))

    def test_the_spend_ceiling_is_a_tally_of_declared_costs(self):
        # The probe and three reads cost 12. The last read cannot start.
        s = Setup(self, readers=["r1 | " + read_stub_command(self, reply_stub()) + " | cost 3 | family m1"],
                  reads_per_reader="2", spend_ceiling="10")
        result = s.frozen_run(live=True)
        self.assertEqual(result.exit_code, 1)
        self.assertEqual(s.read(ab.RUN_LOG).splitlines()[:6], [
            "planned reads: 4", "reads run: 3", "spend: 12", "spend ceiling: 10", "cut: yes",
            "key sha256: " + sha256_of(s.path(ab.KEY_FILE))])
        lines = s.result_lines()
        self.assertIn("spend tally: 12 (a tally of declared costs, not measured spend); "
                      "ceiling: 10", lines)
        self.assertIn("cut: ran 3 of 4 planned reads at spend ceiling 10", lines)
        self.assertFalse(s.exists(ab.READS_DIR, "c1", "2"))

    def test_a_live_reply_is_scored_like_any_other(self):
        s = self.live(reply_stub(PREFER="B, clearly"), hypotheses=[
            "SUPPORTED if skills-top preferred in 1 or more; otherwise INCONCLUSIVE"])
        result = s.frozen_run(live=True)
        self.assertEqual((result.exit_code, result.error), (0, ""))
        self.assertIn("read c1/4: reader=r2 A=skills-top B=base scores=6/4 prefer=B, clearly "
                      "flags=none", s.result_lines())
        self.assertIn("A/A gate: tripped (2 of 4 valid A/A reads non-TIE, at any strength, "
                      "50%; threshold 1/2)", s.result_lines())

    def test_a_second_run_in_the_folder_of_a_live_run_is_refused(self):
        s = self.live(reply_stub())
        self.assertEqual(s.frozen_run(live=True).exit_code, 0)
        again = s.run(live=True)
        self.assertEqual(again.exit_code, 2)
        self.assertIn("the run folder already holds a run: reads", again.error.splitlines())


if __name__ == "__main__":
    unittest.main()
