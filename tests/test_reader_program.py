"""The signed reader program revision, exercised with invented local stubs."""

import hashlib
import os
from pathlib import Path
import shlex
import sys
import unittest
from unittest import mock

from tests import TEST_HOME, test_ab, test_ab_live, test_panel
from tests.support.cli import run_cli
from tests.support.workspace import Workspace
from career_track_record import reader_harness


ROOT = Path(__file__).resolve().parent.parent


def track(*args, path=os.defpath):
    """Run the command line in this process from the repository root. The environment is
    exactly PATH, HOME and the two Python variables, built from nothing, as the child process
    this replaced was given; the reader commands it starts inherit it."""
    env = {"PATH": path, "HOME": TEST_HOME, "PYTHONPATH": str(ROOT / "src"),
           "PYTHONDONTWRITEBYTECODE": "1"}
    with mock.patch.dict("os.environ", env, clear=True):
        return run_cli(args, cwd=ROOT)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


DISCLOSURE = "preflight: Live probes send the supplied names to each reader's provider.\n"


class ReaderProgramCase(unittest.TestCase):
    def setUp(self):
        tmp = Workspace().__enter__()
        self.addCleanup(tmp.__exit__, None, None, None)
        self.folder = tmp.root.resolve()

    def plan(self, tool, command, **overrides):
        if tool == "ab":
            return test_ab.Setup(self, readers=["reader-1 | " + command + " | family m1",
                                                "fake-1 | fake | family m2"],
                                 reads_per_reader="2", **overrides)
        return test_panel.Setup(self, readers=["reader-2 | " + command
                                              + " | cost 3 | reader-group local",
                                              "fake-1 | fake"],
                                reads_per_reader="2", **overrides)

    def freeze(self, setup):
        result = setup.freeze()
        self.assertTrue((result.exit_code, result.error) == (0, ""), "freeze failed")
        return result

    def records(self, setup):
        return [line for line in setup.read("plan.txt.freeze").splitlines()
                if line.startswith("reader-program:")]

    def name(self, tool):
        return "reader-1" if tool == "ab" else "reader-2"

    def check_refused(self, tool, setup, *words, path=os.defpath):
        before = sorted(os.listdir(setup.folder))
        for args in ((), ("--live",)):
            code, out, err = track(tool, "run", setup.plan_path, *args, path=path)
            expected = "".join(
                "cannot run: changed since the freeze: reader %s program (word %d)\n"
                % (self.name(tool), word) for word in words)
            self.assertTrue((code, out, err) == (2, "", expected), "wrong program refusal")
            self.assertTrue(sorted(os.listdir(setup.folder)) == before,
                            "refused run wrote files")

    @unittest.skipUnless(os.name == "posix", "uses a POSIX executable symlink on PATH")
    def test_path_lookup_follows_link_and_panel_records_only_the_command(self):
        target = self.folder / "my-reader.sh"
        target.write_bytes(b"#!/bin/sh\nexit 0\n")
        target.chmod(0o700)
        program = self.folder / "local-reader"
        program.symlink_to(target)
        for tool in ("ab", "panel"):
            with self.subTest(tool=tool):
                setup = self.plan(tool, "local-reader --model small")
                code, _, err = track(tool, "freeze", setup.plan_path, path=str(self.folder))
                self.assertTrue((code, err) == (0, ""), "freeze did not resolve the program")
                record = "reader-program: %s 1 %s" % (self.name(tool), digest(target))
                self.assertTrue(self.records(setup) == [record], "wrong PATH program record")
                if tool == "panel":
                    self.assertTrue("revision: 4\n" + record + "\n"
                                    in setup.read("plan.txt.freeze"),
                                    "reader record does not follow the panel revision")
                old = target.read_bytes()
                target.write_bytes(old + b"# changed\n")
                self.check_refused(tool, setup, 1, path=str(self.folder))
                target.write_bytes(old)

    @unittest.skipUnless(os.name == "posix", "uses POSIX executable scripts")
    def test_run_hashes_and_launches_the_same_path_entry(self):
        for tool, reply in (("ab", test_ab_live.reply_stub()), ("panel", test_panel.reply_stub())):
            with self.subTest(tool=tool):
                setup = self.plan(tool, "invented-reader")
                relative = self.folder / "relative"
                relative.mkdir(exist_ok=True)
                decoy = self.folder / "invented-reader"
                decoy.write_text("#!/bin/sh\nexit 42\n", encoding="utf-8")
                decoy.chmod(0o700)
                program = relative / "invented-reader"
                program.write_text("#!" + sys.executable + "\n" + reply, encoding="utf-8")
                program.chmod(0o700)
                path = os.pathsep.join((os.path.relpath(relative, ROOT), str(self.folder)))
                code, _, err = track(tool, "freeze", setup.plan_path, path=path)
                self.assertTrue((code, err) == (0, ""), "freeze did not resolve the program")
                self.assertTrue(self.records(setup) == [
                    "reader-program: %s 1 %s" % (self.name(tool), digest(program))
                ], "freeze did not hash the first PATH entry")
                code, _, err = track(tool, "run", setup.plan_path, "--live", "--author", "Ada Quill", path=path)
                self.assertTrue((code, err) == (0, DISCLOSURE), "run did not launch the frozen program")

    @unittest.skipUnless(os.name == "posix", "uses POSIX executable scripts")
    def test_legacy_read_folder_only_path_is_unavailable_to_probe(self):
        for tool, reply in (("ab", test_ab_live.reply_stub()), ("panel", test_panel.reply_stub())):
            with self.subTest(tool=tool):
                setup = self.plan(tool, "invented-reader")
                self.freeze(setup)
                setup.edit("plan.txt.freeze", lambda text: "".join(
                    line for line in text.splitlines(keepends=True)
                    if not line.startswith("reader-program:")))
                program = Path(setup.folder, "invented-reader")
                program.write_text("#!" + sys.executable + "\n" + reply, encoding="utf-8")
                program.chmod(0o700)
                code, out, err = track(tool, "run", setup.plan_path, "--live", "--author", "Ada Quill",
                                       path=os.path.join("..", "..", ".."))
                self.assertTrue((code, out) == (2, ""),
                                "missing command must exit 2 with empty stdout")
                self.assertTrue(f"reader 1 ({self.name(tool)}, command invented-reader) "
                                "unavailable (reader command not found)" in err,
                                "missing command lookup diagnostic")
                self.assertFalse(setup.exists("key.txt"), "missing command wrote a key")

    def test_large_timeout_refuses_before_reads_for_both_tools(self):
        for tool, reply in (("ab", test_ab_live.reply_stub()), ("panel", test_panel.reply_stub())):
            with self.subTest(tool=tool):
                setup = self.plan(tool, test_ab_live.stub_command(self, reply),
                                  read_timeout="1" + "0" * 400)
                self.freeze(setup)
                code, out, err = track(tool, "run", setup.plan_path, "--live", "--author", "Ada Quill")
                self.assertTrue((code, out) == (2, ""),
                                "invalid timeout must exit 2 with empty stdout")
                self.assertTrue(f"reader 1 ({self.name(tool)}, command {sys.executable}) "
                                "unavailable (reader command could not run)" in err,
                                "missing command failure diagnostic")
                self.assertFalse(setup.exists("key.txt"), "invalid timeout wrote a key")

    def test_interpreter_script_and_other_absolute_files_keep_their_word_numbers(self):
        script = self.folder / "ask reader.py"
        script.write_bytes(b"print('invented')\n")
        data = self.folder / "settings.txt"
        data.write_bytes(b"small\n")
        command = " ".join(shlex.quote(str(word)) for word in
                           (sys.executable, script, "--model", "small", "relative.py",
                            self.folder, data))
        setup = self.plan("ab", command)
        self.freeze(setup)
        expected = [
            "reader-program: reader-1 %d %s" % (number, digest(path))
            for number, path in ((1, sys.executable), (2, script), (7, data))
        ]
        self.assertTrue(self.records(setup) == expected, "incorrect command word positions")
        script.write_bytes(b"print('changed')\n")
        self.check_refused("ab", setup, 2)
        data.unlink()
        self.check_refused("ab", setup, 2, 7)
        setup.edit("plan.txt", lambda text: text.replace("--model small", "--model large"))
        code, out, err = track("ab", "run", setup.plan_path)
        self.assertTrue((code, out, err) ==
                        (2, "", "cannot run: changed since the freeze: plan.txt\n"),
                        "changing a model argument must still be a plan change")

    def test_missing_program_warns_and_appearing_program_refuses(self):
        program = self.folder / "my-reader.sh"
        for tool in ("ab", "panel"):
            with self.subTest(tool=tool):
                setup = self.plan(tool, shlex.quote(str(program)) + " --model small")
                self.assertTrue("the program does not exist" in self.freeze(setup).warnings,
                                "freeze did not warn about the missing program")
                self.assertTrue(self.records(setup) == ["reader-program: %s 1 none"
                                                       % self.name(tool)],
                                "missing program did not get a none record")
                self.assertTrue(setup.run().exit_code == 0, "unchanged preview was refused")
                program.write_bytes(b"#!/bin/sh\nexit 0\n")
                self.check_refused(tool, setup, 1)
                program.unlink()

    def test_unreadable_program_warns_and_records_none(self):
        program = self.folder / "reader"
        program.write_bytes(b"invented executable\n")
        program.chmod(0o700)
        setup = self.plan("ab", shlex.quote(str(program)))
        original_hash = reader_harness.sha256_file
        with mock.patch.object(reader_harness, "sha256_file",
                               side_effect=lambda path: None if path == str(program)
                               else original_hash(path)):
            self.assertTrue("the program cannot be read" in self.freeze(setup).warnings,
                            "freeze did not warn about the unreadable program")
        self.assertTrue(self.records(setup) == ["reader-program: reader-1 1 none"],
                        "unreadable program did not get a none record")
        self.check_refused("ab", setup, 1)

    def test_later_absolute_file_appearing_refuses(self):
        added = self.folder / "added.txt"
        setup = self.plan("ab", "%s %s" % (shlex.quote(sys.executable),
                                           shlex.quote(str(added))))
        self.freeze(setup)
        added.write_bytes(b"invented\n")
        self.check_refused("ab", setup, 2)

    def test_later_unreadable_file_warns_and_records_none(self):
        script = self.folder / "ask.py"
        script.write_bytes(b"print('invented')\n")
        setup = self.plan("ab", "%s %s" % (shlex.quote(sys.executable),
                                           shlex.quote(str(script))))
        original_hash = reader_harness.sha256_file
        with mock.patch.object(reader_harness, "sha256_file",
                               side_effect=lambda path: None if path == str(script)
                               else original_hash(path)):
            result = self.freeze(setup)
        self.assertTrue(self.records(setup) == [
            "reader-program: reader-1 1 " + digest(sys.executable),
            "reader-program: reader-1 2 none",
        ], "the unreadable later word did not get a none record")
        self.assertTrue("word 2 cannot be read" in result.warnings,
                        "freeze did not warn about the unreadable argument")
        self.check_refused("ab", setup, 2)

    def test_records_and_results_follow_plan_order_then_word_order(self):
        script = self.folder / "ask.py"
        script.write_text(test_ab_live.reply_stub(), encoding="utf-8")
        command = "%s %s" % (shlex.quote(sys.executable), shlex.quote(str(script)))
        setup = test_ab.Setup(self, readers=["z | %s | family m1" % command,
                                            "a | %s | family m2" % command],
                              reads_per_reader="2")
        self.freeze(setup)
        expected = [(name, number, digest(path)) for name in ("z", "a")
                    for number, path in ((1, sys.executable), (2, script))]
        self.assertTrue(self.records(setup) ==
                        ["reader-program: %s %d %s" % row for row in expected],
                        "freeze records are out of order")
        result = setup.run(live=True)
        self.assertTrue((result.exit_code, result.error) == (0, ""), "live run failed")
        lines = result.text.splitlines()
        at = next(i for i, line in enumerate(lines) if line.startswith("prompt sha256:"))
        self.assertTrue(lines[at + 1:at + 5] ==
                        ["reader-program %s word %d: sha256 %s" % row for row in expected],
                        "results did not put ordered reader records after the prompt")

    def test_a_program_changing_between_live_reads_stops_and_scores_completed_reads(self):
        for tool, reply in (("ab", test_ab_live.reply_stub()), ("panel", test_panel.reply_stub())):
            with self.subTest(tool=tool):
                script = self.folder / "changing.py"
                marker = self.folder / "marker.txt"
                script.write_text(
                    test_ab_live.PASS_PROBE + "from pathlib import Path\n"
                    "with open(%r, 'ab') as marker:\n    marker.write(b'ran\\n')\n"
                    "with Path(__file__).open('ab') as source:\n    source.write(b'# changed\\n')\n"
                    % str(marker) + reply, encoding="utf-8")
                setup = self.plan(tool, "%s %s" % (shlex.quote(sys.executable),
                                                   shlex.quote(str(script))))
                frozen_digest = digest(script)
                self.freeze(setup)
                code, out, err = track(tool, "run", setup.plan_path, "--live", "--author", "Ada Quill")
                reason = ("stopped: changed since the freeze: reader %s program (word 2)"
                          % self.name(tool))
                self.assertTrue((code, err) == (2, DISCLOSURE + "cannot run: " + reason + "\n"),
                                "wrong status or stderr after a reader changed")
                self.assertTrue(reason + "\nexit status: 2\n" in out,
                                "the partial result does not explain the stop")
                self.assertTrue("reader-program %s word 2: sha256 %s\n"
                                % (self.name(tool), frozen_digest) in out,
                                "the partial result did not print the frozen digest")
                self.assertTrue(marker.read_bytes() == b"ran\n",
                                "the changed reader started again")
                self.assertTrue(setup.read("run-log.txt").splitlines()[-1] == reason,
                                "the stop reason was not logged")
                replies = list(Path(setup.folder).glob("reads/*/*/REPLY.txt"))
                self.assertTrue(any("PRIOR: nothing" in path.read_text(encoding="utf-8")
                                    for path in replies), "the completed reply was not kept")
                script.unlink()
                marker.unlink()
                with mock.patch.object(reader_harness, "reader_programs",
                                       side_effect=AssertionError("score inspected programs")):
                    scored = setup.score()
                self.assertTrue((scored.exit_code, scored.text) == (2, out),
                                "rescoring changed the partial result")

    def test_missing_program_refuses_before_run_and_score(self):
        for tool in ("ab", "panel"):
            with self.subTest(tool=tool):
                missing = shlex.quote(str(self.folder / "missing-reader"))
                setup = self.plan(tool, missing)
                self.freeze(setup)
                result = setup.run(live=True)
                code = result.exit_code
                self.assertEqual(code, 2, "missing program must exit 2")
                self.assertTrue(f"reader 1 ({self.name(tool)}, command {self.folder / 'missing-reader'}) "
                                "unavailable (reader command not found)" in result.error,
                                "missing program diagnostic changed")
                self.assertFalse(setup.exists("key.txt"), "missing program wrote a key")
                code = setup.score().exit_code
                self.assertEqual(code, 2, "scoring without a program must exit 2")

    def test_legacy_freeze_skips_checks_and_says_not_recorded_after_panel_criteria(self):
        for tool, reply in (("ab", test_ab_live.reply_stub()),
                            ("panel", test_panel.reply_stub(**{"CRITERION-fit": "7"}))):
            with self.subTest(tool=tool):
                script = self.folder / "legacy.py"
                script.write_text(reply, encoding="utf-8")
                options = ({"lenses": [test_panel.LENSES[0] + " | criteria fit"]}
                           if tool == "panel" else {})
                setup = self.plan(tool, "%s %s" % (shlex.quote(sys.executable),
                                                   shlex.quote(str(script))), **options)
                if tool == "panel":
                    setup.change(readers=setup.values["readers"][:1])
                self.freeze(setup)
                setup.edit("plan.txt.freeze", lambda text: "".join(
                    line for line in text.splitlines(keepends=True)
                    if not line.startswith("reader-program:")))
                script.write_text(reply + "# edited after freeze\n", encoding="utf-8")
                with mock.patch.object(reader_harness, "reader_programs",
                                       side_effect=AssertionError("checked a legacy reader")):
                    result = setup.run(live=True)
                    self.assertTrue((result.exit_code, result.error) == (0, ""),
                                    "the legacy freeze could not run")
                    self.assertTrue(setup.score().text == result.text,
                                    "rescore changed the legacy result")
                lines = result.text.splitlines()
                at = max(i for i, line in enumerate(lines) if line.startswith("prompt sha256"))
                if tool == "panel":
                    self.assertTrue(lines[at].startswith("prompt sha256 (criteria fit): "),
                                    "the last prompt hash was not for the criteria")
                self.assertTrue(lines[at + 1] == "reader-program %s: not recorded"
                                % self.name(tool), "the legacy program status was not reported")

    def test_fake_only_freezes_and_results_have_no_reader_program_lines(self):
        for build in (test_ab.Setup, test_panel.Setup):
            with self.subTest(tool=build.__module__):
                setup = build(self)
                self.freeze(setup)
                self.assertFalse(self.records(setup), "fake readers have program records")
                self.assertFalse("reader-program" in setup.run().text,
                                 "run reported a fake reader program")
                self.assertFalse("reader-program" in setup.score().text,
                                 "score reported a fake reader program")


if __name__ == "__main__":
    unittest.main()
