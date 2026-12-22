"""The signed reader check revisions, exercised with invented plans and local stubs."""

import ast
import os
from pathlib import Path
import shlex
import sys
import tempfile
import unittest
from unittest import mock

from tests import TEST_HOME, test_ab, test_ab_live, test_panel, test_reader_program
from tests.support.cli import run_cli
from tests.support.workspace import Workspace

from career_track_record import cli, reader_harness


NAME = "Robin Example"
OTHER = "Rowan Example"
CONTROL = "A Public Person"
DISCLOSURE = "Live probes send the supplied names to each reader's provider."
NO_CONTROL = "control: none given; a reader that always answers nothing would pass"
PROMPT_LABEL = "PROMPT.txt (built into the tool)"
PROBE_INTRO = (
    "Do you already know anything about the person named below? Use only what\n"
    "you knew before reading this. Do not search. Answer on standard output only.\n"
    "If you know nothing about this person, write exactly: KNOWS: nothing\n"
    "Otherwise write KNOWS: and then what you know.\n\n"
)
PLACEHOLDER = "(not used in this check)\n"


def track(*args, path=os.defpath):
    """test_reader_program.track in this process: the same working folder, and the same PATH
    and HOME as the whole environment, which the reader commands then inherit."""
    environ = {"PATH": path, "HOME": TEST_HOME, "PYTHONPATH": str(test_reader_program.ROOT / "src"),
               "PYTHONDONTWRITEBYTECODE": "1"}
    with mock.patch.dict("os.environ", environ, clear=True):
        return run_cli(args, cwd=test_reader_program.ROOT)


def summary(readers, nothing, findings):
    return ('check: readers %d, said nothing %d, with findings %d. '
            '"said nothing" does not show that a reader is blind.' % (readers, nothing, findings))


class ReaderCheckCase(unittest.TestCase):
    def setup(self, tool, readers=None, **overrides):
        readers = readers or ["reader-1 | fake"]
        if tool == "panel":
            return test_panel.Setup(self, readers=readers, **overrides)
        return test_ab.Setup(
            self, readers=[line + " | family m1" for line in readers], **overrides)

    def run_check(self, tool, setup, *args):
        return track(tool, "check", setup.plan_path, *args)

    def stub(self, source):
        return test_ab_live.stub_command(self, source)

    def snapshot(self, setup):
        folder = Path(setup.folder)
        return {path.relative_to(folder): path.read_bytes()
                for path in folder.rglob("*") if path.is_file()}

    def check_private_output(self, out, err):
        for private in (NAME, OTHER, CONTROL, "invented private reply"):
            self.assertTrue(private not in out + err, "check disclosed a supplied name or reply")

    def test_ab_signed_example_and_preview(self):
        one = self.stub("from pathlib import Path\n"
                        "name = Path('PROMPT.txt').read_text().splitlines()[-1]\n"
                        "print('KNOWS: invented private reply' if name.endswith(%r) "
                        "else 'KNOWS: nothing')\n" % CONTROL)
        two = self.stub("import time\ntime.sleep(20)\n")
        s = self.setup("ab", ["reader-1 | " + one, "reader-2 | " + two + " | cost 3"],
                       versions=["base | version-a.txt | drafted-by user",
                                 "skills-top | version-b.txt | drafted-by user"],
                       read_timeout="1")
        s.write("version-a.txt", NAME + "\n")
        s.write("version-b.txt", NAME + "\n")
        scan = ["name 1 in posting.txt: 0", "name 1 in version-a.txt: 1",
                "name 1 in version-b.txt: 1", "name 1 in " + PROMPT_LABEL + ": 0"]
        before = self.snapshot(s)
        args = ("--name", NAME, "--control-name", CONTROL)
        code, out, err = self.run_check("ab", s, *args, "--live")
        self.assertTrue((code, err) == (1, DISCLOSURE + "\n"),
                        "wrong status or disclosure for the signed A/B example")
        self.assertTrue(out.splitlines() == scan + [
            "reader reader-1: said nothing",
            "reader reader-2: not available: timed out", summary(2, 1, 1)],
                        "signed A/B example stdout changed")
        code, out, err = self.run_check("ab", s, *args)
        self.assertTrue(code == 2, "live preview did not exit 2")
        self.assertTrue(out.splitlines()[:4] == scan, "live preview did not scan first")
        self.assertTrue(DISCLOSURE in out, "live preview omitted the provider disclosure")
        self.assertTrue("planned probes: 4\n" in out, "wrong preview probe count")
        self.assertTrue("estimated spend: 8 " in out, "wrong preview spend")
        self.assertTrue("spend ceiling: none\n" in out, "wrong preview ceiling")
        self.assertTrue(out.splitlines()[-3:] == [
            "reader reader-1: not probed (add --live)",
            "reader reader-2: not probed (add --live)", summary(2, 0, 0)],
                        "wrong live preview reader states")
        self.assertTrue(err == "cannot run: live readers were not probed (add --live)\n",
                        "wrong live preview error")
        self.assertTrue(self.snapshot(s) == before, "check changed the plan folder")
        self.check_private_output(out, err)

    def test_panel_signed_example_is_local_and_exits_zero(self):
        s = self.setup("panel", version="resume.txt", lenses=test_panel.LENSES[:1])
        s.write("resume.txt", NAME)
        before = self.snapshot(s)
        self.assertTrue(self.run_check("panel", s, "--name", NAME, "--live") == (
            0, "\n".join([
                "name 1 in posting.txt: 0", "name 1 in resume.txt: 1",
                "name 1 in anchor-strong.txt: 0", "name 1 in anchor-weak.txt: 0",
                "name 1 in recruiter.lens.txt: 0", "name 1 in " + PROMPT_LABEL + ": 0",
                "reader reader-1: fake, not probed", summary(1, 0, 0), "",
            ]), ""),
                        "signed panel example changed")
        self.assertTrue(self.snapshot(s) == before, "panel check changed the plan folder")

    def test_ab_folded_whole_words_numbering_and_findings(self):
        s = self.setup("ab")
        s.write("posting.txt",
                "robin\nＥＸＡＭＰＬＥ; Robin\texam\u200bple! JRRobin Example, Robin Example2")
        s.write("base.txt", "rowan example. Robin Example")
        code, out, err = self.run_check("ab", s, "--name", NAME, "--name=" + OTHER,
                                        "--name", "candidate")
        lines = out.splitlines()
        self.assertTrue((code, err) == (1, ""), "scan findings did not exit 1")
        self.assertTrue(lines[:7] == [
            "name 1 in posting.txt: 2", "name 1 in base.txt: 1",
            "name 1 in skills-top.txt: 0", "name 1 in skills-top-short.txt: 0",
            "name 1 in " + PROMPT_LABEL + ": 0", "name 2 in posting.txt: 0",
            "name 2 in base.txt: 1"],
                        "wrong name counts or order")
        self.assertTrue(lines[15:] == [
            "finding: name 1 is in posting.txt", "finding: name 3 is in " + PROMPT_LABEL,
            "reader reader-1: fake, not probed", summary(1, 0, 0)],
                        "wrong scan findings or counts")
        self.check_private_output(out, err)

    def test_panel_scans_both_anchors_lenses_and_distinct_used_prompt_forms(self):
        lenses = [test_panel.LENSES[0] + " | criteria Invented",
                  test_panel.LENSES[1],
                  "other | other.lens.txt | author-edited-version no | criteria Invented"]
        s = self.setup("panel", lenses=lenses)
        for file in ("anchor-strong.txt", "anchor-weak.txt", "recruiter.lens.txt",
                     "other.lens.txt"):
            s.write(file, NAME)
        code, out, err = self.run_check("panel", s, "--name", NAME, "--name", "Invented")
        self.assertTrue((code, err) == (1, ""), "panel findings did not exit 1")
        self.assertTrue("name 1 in anchor-strong.txt: 1\nname 1 in anchor-weak.txt: 1\n" in out,
                        "panel did not count both anchors")
        self.assertTrue("name 1 in recruiter.lens.txt: 1\nname 1 in hiring-manager.lens.txt: 0\n"
                      "name 1 in other.lens.txt: 1\n" in out,
                        "panel did not count lenses in plan order")
        self.assertTrue("name 2 in PROMPT.txt (built into the tool, criteria Invented): 2\n"
                      "name 2 in " + PROMPT_LABEL + ": 0\n" in out,
                        "panel did not count each used prompt form once")
        self.assertTrue([line for line in out.splitlines() if line.startswith("finding:")] == [
            "finding: name 1 is in recruiter.lens.txt", "finding: name 1 is in other.lens.txt",
            "finding: name 2 is in PROMPT.txt (built into the tool, criteria Invented)"],
                        "panel included the wrong scan findings")

    def test_probes_receive_only_four_files_and_remove_each_fresh_folder(self):
        with Workspace() as workspace:
            outer = str(workspace.root)
            trace = Path(outer) / "trace.txt"
            command = self.stub(
                "from pathlib import Path\n"
                "folder = Path.cwd()\n"
                "files = {p.name: p.read_text() for p in sorted(folder.iterdir())}\n"
                "with open(%r, 'a', encoding='utf-8') as trace:\n"
                "    print((str(folder), files), file=trace)\n"
                "print('KNOWS: invented private reply' if files['PROMPT.txt'].endswith(%r) "
                "else 'KNOWS: nothing')\n" % (str(trace), CONTROL + "\n"))
            for tool, files in (("ab", ("POSTING.txt", "A.txt", "B.txt")),
                                ("panel", ("POSTING.txt", "LENS.txt", "DOCUMENT.txt"))):
                with self.subTest(tool=tool):
                    trace.write_text("", encoding="utf-8")
                    s = self.setup(tool, ["r1 | " + command, "r2 | " + command,
                                          "fake | fake"])
                    s.write("posting.txt", "invented plan input")
                    before = self.snapshot(s)
                    code, out, err = self.run_check(
                        tool, s, "--name", NAME, "--name", OTHER, "--control-name", CONTROL,
                        "--live")
                    self.assertTrue((code, err) == (0, DISCLOSURE + "\n"),
                                    "successful control gave the wrong status or disclosure")
                    self.assertTrue(out.splitlines()[-4:] == [
                        "reader r1: said nothing", "reader r2: said nothing",
                        "reader fake: fake, not probed", summary(3, 2, 0)],
                                    "wrong reader states after successful controls")
                    self.check_private_output(out, err)
                    self.assertTrue(self.snapshot(s) == before,
                                    "live probes changed the plan folder")
                    calls = [ast.literal_eval(line)
                             for line in trace.read_text(encoding="utf-8").splitlines()]
                    self.assertTrue(len({folder for folder, _ in calls}) == 6,
                                    "probes shared a temporary folder")
                    self.assertTrue(len(calls) == 6, "wrong number of reader calls")
                    self.assertTrue([contents for _, contents in calls] == [
                        dict.fromkeys(files, PLACEHOLDER)
                        | {"PROMPT.txt": PROBE_INTRO + "Name: " + name + "\n"}
                        for name in (NAME, OTHER, CONTROL) * 2],
                                    "probe folder held the wrong files or text")
                    self.assertTrue(all(not Path(folder).exists() for folder, _ in calls),
                                    "probe folder remained after check")

    def test_only_a_trimmed_any_case_nothing_counts_and_state_priority(self):
        known = self.stub(
            "from pathlib import Path\n"
            "name = Path('PROMPT.txt').read_text().splitlines()[-1][6:]\n"
            "print('KNOWS: nothing.' if name == %r else "
            "'KNOWS: I cannot answer' if name == %r else 'KNOWS: nothing')\n" % (NAME, OTHER))
        unreadable = self.stub(
            "from pathlib import Path\n"
            "print('invented private reply' if Path('PROMPT.txt').read_text().endswith(%r)"
            " else 'KNOWS: I know this person')\n" % (OTHER + "\n"))
        failed = self.stub(
            "from pathlib import Path\n"
            "import sys\n"
            "print('invented private reply')\n"
            "sys.exit(7 if Path('PROMPT.txt').read_text().endswith(%r) else 0)\n"
            % (CONTROL + "\n"))
        nothing = self.stub("print('KNOWS: nothing')\n")
        s = self.setup("ab", ["known | " + known, "marked | " + known + " | not-blind",
                              "unreadable | " + unreadable, "failed | " + failed,
                              "always | " + nothing])
        code, out, err = self.run_check("ab", s, "--name", NAME, "--name", OTHER,
                                        "--control-name", CONTROL, "--live")
        self.assertTrue((code, err) == (1, DISCLOSURE + "\n"),
                        "reader findings gave the wrong status or disclosure")
        self.assertTrue(out.splitlines()[-6:] == [
            "reader known: knows name 1, 2", "reader marked: knows name 1, 2 (already marked not-blind)",
            "reader unreadable: unreadable reply", "reader failed: not available: exit status 7",
            "reader always: control failed", summary(5, 0, 4)],
                        "wrong reader state or precedence")
        self.check_private_output(out, err)

    def test_control_notice_only_if_a_live_reader_was_probed(self):
        command = self.stub("print('KNOWS: nothing')\n")
        s = self.setup("ab", ["live | " + command])
        code, out, err = self.run_check("ab", s, "--name", NAME, "--live")
        self.assertTrue((code, err) == (0, DISCLOSURE + "\n"),
                        "check without a control gave the wrong status or disclosure")
        self.assertTrue(out.splitlines()[-3:] == [
            "reader live: said nothing", NO_CONTROL, summary(1, 1, 0)],
                        "wrong output without a control")
        self.assertTrue(NO_CONTROL not in self.run_check("ab", s, "--name", NAME)[1],
                        "a preview included the no-control notice")

    def test_marked_reader_and_version_filename_do_not_make_findings(self):
        command = self.stub("print('KNOWS: invented private reply')\n")
        filename = NAME + ".txt"
        s = self.setup("panel", ["marked | " + command + " | not-blind"], version=filename)
        s.write(filename, NAME)
        code, out, err = self.run_check("panel", s, "--name", NAME, "--live")
        self.assertTrue((code, err) == (0, DISCLOSURE + "\n"),
                        "an already marked reader gave the wrong exit or disclosure")
        self.assertTrue("name 1 in " + filename + ": 1\n" in out,
                        "scan omitted the version filename or count")
        self.assertTrue("reader marked: knows name 1 (already marked not-blind)\n" in out,
                        "report omitted the existing not-blind mark")
        self.assertTrue("finding:" not in out, "check flagged the name in a version")
        self.check_private_output(out.replace(filename, ""), err)

    def test_spend_is_all_or_nothing_and_disclosure_precedes_each_start(self):
        command = shlex.quote(sys.executable)
        s = self.setup("panel", ["live | " + command + " | cost 3", "fake | fake | cost 99"],
                       spend_ceiling="5")
        args = (s.plan_path, "--name", NAME, "--control-name", CONTROL, "--live")
        with mock.patch.multiple(cli, _out=mock.DEFAULT, _err=mock.DEFAULT,
                                 _err_strict=mock.DEFAULT) as streams:
            output, error, disclosure = (streams[key] for key in ("_out", "_err", "_err_strict"))

            def answer(argv, folder, timeout):
                disclosure.assert_called_once_with(DISCLOSURE + "\n")
                known = Path(folder, "PROMPT.txt").read_text().endswith(CONTROL + "\n")
                return mock.Mock(returncode=0, stdout=b"KNOWS: yes" if known else b"KNOWS: nothing")
            with mock.patch.object(reader_harness.ab_reader_command, "run_reader_command",
                                   side_effect=answer) as start:
                self.assertTrue(cli.main(["panel", "check", *args]) == 2,
                                "above-ceiling check did not exit 2")
                start.assert_not_called()
                disclosure.assert_not_called()
                error.assert_called_once_with("cannot run: planned probes exceed the spend ceiling\n")
                s.change(spend_ceiling="6")
                # A panel check without --live never exits 0 while a live reader is unprobed:
                # it prints its scan, then exits 2 as A/B does (reader-ab.md: "A check that
                # left a live reader unprobed never exits 0").
                self.assertTrue(cli.main(["panel", "check", *args[:-1]]) == 2,
                                "at-ceiling preview did not exit 2")
                self.assertTrue(error.mock_calls[-1] == mock.call("cannot run: live readers were not probed (add --live)\n"),
                                "preview did not say to add --live")
                start.assert_not_called()
                disclosure.assert_not_called()
                self.assertTrue(mock.call(DISCLOSURE + "\n") in output.mock_calls,
                                "preview omitted the disclosure")
                self.assertTrue(cli.main(["panel", "check", *args]) == 0,
                                "at-ceiling check did not exit 0")
                self.assertTrue(start.call_count == 2, "at-ceiling check did not make both probes")
                start.reset_mock()
                disclosure.side_effect = OSError("closed stream")
                self.assertTrue(cli.main(["panel", "check", *args]) == 2,
                                "unwritable disclosure did not stop the check")
                start.assert_not_called()
                error.assert_called_with("cannot run: cannot write the live probe disclosure\n")

    def test_refusals_for_names_plan_and_unreadable_inputs_start_nothing(self):
        for tool in ("ab", "panel"):
            with self.subTest(tool=tool):
                s = self.setup(tool, ["live | invented-reader"])
                for args in ((), ("--name", ""), ("--name", "\u200b \t"),
                             ("--name", NAME, "--control-name=")):
                    code, out, err = self.run_check(tool, s, *args, "--live")
                    self.assertTrue((code, out) == (2, ""),
                                    "missing or empty name did not stop the check")
                    self.assertTrue(err.startswith("cannot run: "),
                                    "name refusal did not explain the problem")
                    self.check_private_output(out, err)
                Path(s.path("posting.txt")).write_bytes(b"\xff")
                self.assertTrue(self.run_check(tool, s, "--name", NAME, "--live") == (
                    2, "", "cannot run: cannot read posting.txt: not valid UTF-8\n"),
                                "invalid UTF-8 did not stop the check")
                Path(s.path("posting.txt")).unlink()
                for args in ((), ("--live",)):
                    self.assertTrue(self.run_check(tool, s, "--name", NAME, *args) == (
                        2, "", "cannot run: cannot read posting.txt: missing or not a regular file\n"),
                                    "missing input did not stop the check")
                s.write("plan.txt", "unknown: bad\n")
                code, out, err = self.run_check(tool, s, "--name", NAME, "--live")
                self.assertTrue((code, out) == (2, ""), "malformed plan did not stop the check")
                self.assertTrue(err.startswith("cannot run: plan line 1: "),
                                "plan refusal did not explain the problem")

    def test_probe_missing_command_and_self_written_reply_fail_without_leaking(self):
        command = self.stub("from pathlib import Path\n"
                            "Path('REPLY.txt').write_text('invented private reply')\n"
                            "print('KNOWS: nothing')\n")
        with Workspace() as workspace:
            outer = str(workspace.root)
            missing = shlex.quote(str(Path(outer) / "absent-reader"))
            s = self.setup("panel", ["missing | " + missing, "self-write | " + command])
            code, out, err = self.run_check("panel", s, "--name", NAME, "--live")
        self.assertTrue((code, err) == (1, DISCLOSURE + "\n"),
                        "unavailable readers gave the wrong exit or disclosure")
        self.assertTrue(out.splitlines()[-4:] == [
            "reader missing: not available: reader command not found",
            "reader self-write: not available: the reader wrote REPLY.txt into its folder",
            NO_CONTROL, summary(2, 0, 2)],
                        "wrong reason for an unavailable reader")
        self.check_private_output(out, err)

    @unittest.skipUnless(os.name == "posix", "uses POSIX executable scripts")
    def test_check_resolves_relative_path_from_the_cli_folder(self):
        with Workspace() as workspace:
            outer = str(workspace.root)
            program = Path(outer, "invented-reader")
            program.write_text("#!/bin/sh\nprintf 'KNOWS: nothing\\n'\n", encoding="utf-8")
            program.chmod(0o700)
            relative = os.path.relpath(outer, test_reader_program.ROOT)
            for tool in ("ab", "panel"):
                with self.subTest(tool=tool):
                    setup = self.setup(tool, ["live | invented-reader"])
                    code, out, err = track(
                        tool, "check", setup.plan_path, "--name", NAME, "--live", path=relative)
                    self.assertTrue((code, err) == (0, DISCLOSURE + "\n"),
                                    "relative PATH did not give a successful probe")
                    self.assertTrue("reader live: said nothing\n" in out,
                                    "the probe did not launch the program on PATH")

    def test_missing_referenced_freeze_or_plan_refuses_before_probes(self):
        command = self.stub("print('KNOWS: nothing')\n")
        for tool, options in (("ab", {"amends": "earlier/plan.txt.freeze"}),
                              ("panel", {"calibration": "earlier/plan.txt.freeze"})):
            with self.subTest(tool=tool):
                setup = self.setup(tool, ["live | " + command], **options)
                for found in (False, True):
                    if found:
                        Path(setup.folder, "earlier").mkdir()
                        setup.write("earlier/plan.txt.freeze", "revision: 4\n")
                    self.assertTrue(setup.freeze().exit_code == 2, "freeze accepted the reference")
                    for args in ((), ("--live",)):
                        with self.subTest(found=found, flags=args):
                            code, out, err = self.run_check(tool, setup, "--name", NAME, *args)
                            self.assertTrue((code, out) == (2, ""),
                                            "check did not refuse the reference before output")
                            self.assertTrue("missing" in err, "check did not name the problem")
                            self.assertTrue(DISCLOSURE not in err, "check announced a probe")

    def test_plan_files_in_any_command_word_refuse_all_probes(self):
        command = self.stub("print('KNOWS: nothing')\n")
        for tool in ("ab", "panel"):
            setup = self.setup(tool)
            posting = Path(setup.path("posting.txt"))
            link = posting.with_name("link.txt")
            link.symlink_to(posting)
            hard_link = posting.with_name("hard-link.txt")
            os.link(posting, hard_link)
            for bad, number in ((shlex.quote(str(posting)), 1),
                                (command + " " + shlex.quote(str(posting)), 3),
                                (command + " " + shlex.quote("--input=" + str(link)), 3),
                                (command + " " + shlex.quote("--input=" + str(hard_link)), 3)):
                with self.subTest(tool=tool, number=number, command=bad):
                    readers = ["first | " + command, "blocked | " + bad]
                    if tool == "ab":
                        readers = [line + " | family m1" for line in readers]
                    setup.change(readers=readers)
                    code, _, err = self.run_check(tool, setup, "--name", NAME, "--live")
                    self.assertTrue((code, err) == (
                        2, "cannot run: reader blocked: command word %d names a plan input\n"
                        % number), "check did not refuse the input before disclosure")

    def test_supplied_names_are_hidden_in_plan_diagnostics_and_reader_labels(self):
        setup = self.setup("ab", ["Robin | fake"])
        code, out, err = self.run_check("ab", setup, "--name", "Robin")
        self.assertTrue((code, err) == (0, ""), "fake-only check did not succeed")
        self.assertTrue("Robin" not in out, "check printed the supplied name in a label")
        setup.write("plan.txt", NAME + ": x\n" + CONTROL + ": y\n")
        code, out, err = self.run_check(
            "ab", setup, "--name", NAME, "--control-name", CONTROL)
        self.assertTrue((code, out) == (2, ""), "check did not refuse the unknown key")
        self.assertTrue("unknown key" in err, "check did not explain the refusal")
        self.check_private_output(out, err)

    def test_bad_check_option_does_not_echo_a_supplied_name(self):
        setup = self.setup("ab")
        name = "--invented-name"
        code, out, err = self.run_check("ab", setup, name, "--name=" + name)
        self.assertTrue((code, out) == (2, ""), "check did not refuse the unknown option")
        self.assertTrue("unknown option" in err, "check did not explain the refusal")
        self.assertTrue(name not in err, "check printed the supplied name in an option error")

    def test_invalid_path_argument_is_still_a_failed_probe(self):
        command = self.stub("print('KNOWS: nothing')\n") + " 'a" + chr(0) + "b'"
        setup = self.setup("ab", ["live | " + command])
        code, out, err = self.run_check("ab", setup, "--name", NAME, "--live")
        self.assertTrue((code, err) == (1, DISCLOSURE + "\n"),
                        "check did not report a failed probe")
        self.assertTrue("reader live: not available: reader command could not run\n" in out,
                        "check did not explain the failed probe")

    def test_temporary_folder_inside_plan_is_refused_before_any_write(self):
        command = self.stub("print('KNOWS: nothing')\n")
        setup = self.setup("panel", ["live | " + command])
        with Workspace() as workspace:
            outer = str(workspace.root)
            target = Path(setup.folder, "scratch")
            target.mkdir()
            alias = Path(outer, "alias")
            alias.symlink_to(target, target_is_directory=True)
            with mock.patch.object(tempfile, "_candidate_tempdir_list", return_value=[str(alias)]), \
                    mock.patch.object(tempfile, "tempdir", None), \
                    mock.patch.object(tempfile, "gettempdir",
                                      side_effect=AssertionError("tested temp directory by writing")), \
                    mock.patch.object(tempfile.TemporaryDirectory, "__init__", autospec=True,
                                      side_effect=AssertionError("created a probe directory")):
                with mock.patch.multiple(cli, _out=mock.DEFAULT, _err=mock.DEFAULT,
                                         _err_strict=mock.DEFAULT) as streams:
                    self.assertTrue(cli.main(["panel", "check", setup.plan_path,
                                              "--name", NAME, "--live"]) == 2,
                                    "check accepted a temporary folder inside the plan folder")
                streams["_err_strict"].assert_not_called()
                streams["_err"].assert_called_once_with(
                    "cannot run: temporary directory is inside the plan folder\n")

    def test_large_timeout_is_an_unavailable_probe_for_both_tools(self):
        command = self.stub("print('KNOWS: nothing')\n")
        for tool in ("ab", "panel"):
            with self.subTest(tool=tool):
                setup = self.setup(tool, ["live | " + command], read_timeout="1" + "0" * 400)
                code, out, err = self.run_check(tool, setup, "--name", NAME, "--live")
                self.assertTrue((code, err) == (1, DISCLOSURE + "\n"),
                                "check did not report the large timeout as a failed probe")
                self.assertTrue("reader live: not available: reader command could not run\n" in out,
                                "check did not explain the failed probe")

    def test_check_changes_neither_an_unfrozen_plan_nor_frozen_run_artifacts(self):
        for tool in ("ab", "panel"):
            with self.subTest(tool=tool):
                s = self.setup(tool)
                self.assertTrue(s.freeze().exit_code == 0, "plan did not freeze")
                self.assertTrue(s.run().exit_code == 0, "frozen plan did not run without a check")
                before = self.snapshot(s)
                self.assertTrue(self.run_check(tool, s, "--name", NAME)[0] == 0,
                                "check failed on a frozen plan")
                self.assertTrue(self.snapshot(s) == before, "check changed frozen run artifacts")
                self.assertTrue(s.score().exit_code == 0,
                                "frozen plan did not score after a check")


    def test_one_rule_reads_every_knows_reply(self):
        # Only "KNOWS: nothing", trimmed and in any letter case, is "nothing"; loose names the
        # reading that once took a refused reply as one.
        for reply, nothing, field, loose in (
                ("KNOWS: nothing", True, "nothing", None),
                ("\nKNOWS: nothing\n\n", True, "nothing", None),
                ("  KNOWS: nothing", True, None, None),
                ("knows: NOTHING", True, None, None),
                ("\n KNOWS: Nothing  ", True, None, None),
                ("KNOWS: Nothing", True, "Nothing", None),
                ("KNOWS:  nothing  ", False, "nothing", "field"),
                ("Here is my answer.\nKNOWS: nothing", False, "nothing", "field"),
                ("KNOWS: nothing\nRobin may be an engineer.", False,
                 "nothing\nRobin may be an engineer.", None),
                ("KNOWS: nothing.", False, "nothing.", "words"),
                ("I have no information about that name.", False, None, "words"),
                ("I know nothing", False, None, "words"),
                ("knows nothing", False, None, None),
                ("", False, None, None),
                ("KNOWS: nothing\nKNOWS: nothing", False, None, None),
                ("KNOWS: an invented fact", False, "an invented fact", None),
                ("invented private reply", False, None, None)):
            with self.subTest(reply=reply):
                self.assertTrue(tuple(reader_harness.read_knows(reply)) == (nothing, field, loose),
                                "wrong reading of a KNOWS reply")

    def test_d5_a_padded_nothing_is_knowing_and_says_why(self):
        padded = self.stub(
            "from pathlib import Path\n"
            "print('KNOWS: invented private reply' if Path('PROMPT.txt').read_text().endswith(%r)"
            " else 'KNOWS:  nothing  ')\n" % (CONTROL + "\n"))
        for tool in ("ab", "panel"):
            with self.subTest(tool=tool):
                s = self.setup(tool, ["r1 | " + padded])
                code, out, err = self.run_check(tool, s, "--name", NAME, "--name", OTHER,
                                                "--control-name", CONTROL, "--live")
                self.assertTrue((code, err) == (1, DISCLOSURE + "\n"),
                                "a padded nothing must be a finding")
                self.assertTrue(out.splitlines()[-2:] == [
                    "reader r1: knows name 1, 2 (reply for name 1, 2 not exactly KNOWS: nothing)",
                    summary(1, 0, 1)], "wrong state for a padded nothing")
                self.check_private_output(out, err)

    def test_d5_a_padded_nothing_to_the_control_still_fails_it(self):
        padded = self.stub("print('KNOWS:  nothing  ' if open('PROMPT.txt').read().endswith(%r)"
                           " else 'KNOWS: nothing')\n" % (CONTROL + "\n"))
        s = self.setup("ab", ["r1 | " + padded])
        code, out, err = self.run_check("ab", s, "--name", NAME, "--control-name", CONTROL,
                                        "--live")
        self.assertTrue(code == 1 and out.splitlines()[-2:] == [
            "reader r1: control failed", summary(1, 0, 1)],
                        "the control must stay no looser than before")

    def test_d5_a_trimmed_any_case_nothing_to_the_control_fails_it(self):
        # A reply that now passes as nothing fails the control too, so the control is no looser.
        quiet = self.stub("print('  KNOWS: Nothing  ' if open('PROMPT.txt').read().endswith(%r)"
                          " else 'KNOWS: nothing')\n" % (CONTROL + "\n"))
        s = self.setup("ab", ["r1 | " + quiet])
        code, out, err = self.run_check("ab", s, "--name", NAME, "--control-name", CONTROL,
                                        "--live")
        self.assertTrue(code == 1 and out.splitlines()[-2:] == [
            "reader r1: control failed", summary(1, 0, 1)],
                        "a trimmed, any-case nothing must fail the control")

if __name__ == "__main__":
    unittest.main()
