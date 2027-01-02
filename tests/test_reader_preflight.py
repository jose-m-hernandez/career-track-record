"""Run preflight, with invented inputs and local stub readers only."""

import io
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path

from career_track_record import ab, packet, panel
from tests import test_ab, test_ab_live, test_packet, test_panel
from tests.test_reader_program import DISCLOSURE, track


AUTHOR = "Ada Quill"


class PreflightTests(unittest.TestCase):
    def live_ab(self, answer):
        source = ("if 'KNOWS: nothing' in open('PROMPT.txt').read():\n"
                  "    print(%r)\n    raise SystemExit\n" % answer)
        command = test_ab_live.stub_command(self, source + test_ab_live.reply_stub())
        setup = test_ab.Setup(self, readers=["r1 | fake | family m1",
                                            "r2 | %s | family m2" % command],
                              reads_per_reader="2")
        code = setup.freeze().exit_code
        self.assertEqual(code, 0, "live plan did not freeze")
        return setup

    def test_invalid_utf8_source_refuses_before_probe(self):
        setup = self.live_ab("KNOWS: nothing")
        with mock.patch.object(ab.harness, "verified_text_of", return_value=b"bad\xff"), \
                mock.patch.object(ab.harness, "_probe_reply") as probe:
            result = ab.run(setup.plan_path, live=True, author=AUTHOR)
        probe.assert_not_called()
        code = result.exit_code
        self.assertEqual(code, 2, "invalid UTF-8 must exit 2")
        self.assertTrue(result.error == "name scan failed: posting.txt is not valid UTF-8",
                        "wrong UTF-8 diagnostic")

    def test_long_answer_is_cut_only_for_storage(self):
        answer = "nothing".ljust(200) + "x" * 800
        setup = self.live_ab(answer)
        result = ab.run(setup.plan_path, live=True, author=AUTHOR)
        code = result.exit_code
        self.assertEqual(code, 0, "long answer blocked the run")
        line = "author probe: reader 2 answer: " + answer[:200] + "...(cut)"
        self.assertTrue(line in result.text.splitlines(), "missing truncated answer in output")
        self.assertTrue(line + "\n" in setup.read(ab.RUN_LOG), "missing truncated answer in log")
        self.assertTrue("reader 2 labelled not blind" in result.text, "missing not-blind label")

    def test_disclosure_only_for_live_probes(self):
        setup = self.live_ab("KNOWS: nothing")
        code, out, err = track("ab", "run", setup.plan_path, "--live", "--author", AUTHOR)
        self.assertTrue((code, err) == (0, DISCLOSURE), "live run failed or disclosure changed")
        self.assertTrue("author probe: reader 2 answer: KNOWS: nothing" in out.splitlines(),
                        "missing live probe answer")
        self.assertTrue("preflight: author from --author" in out.splitlines(),
                        "missing author flag source")
        fake = test_ab.Setup(self)
        code = fake.freeze().exit_code
        self.assertEqual(code, 0, "fake plan did not freeze")
        code, out, err = track("ab", "run", fake.plan_path)
        self.assertEqual(code, 0, "fake run failed")
        self.assertTrue(DISCLOSURE.strip() not in out + err, "fake run printed the disclosure")

    def test_t1_facts_warn_and_exclude_the_reader_on_run_and_rescore(self):
        answer = "Ada Quill is a staff engineer at a payments company."
        setup = self.live_ab(answer)
        result = ab.run(setup.plan_path, live=True, author=AUTHOR)
        code = result.exit_code
        self.assertEqual(code, 0, "author facts blocked the run")
        self.assertTrue("warning: author probe: reader 2 states facts about the author; "
                        "reader 2 labelled not blind" in result.text,
                        "missing warning about author facts")
        self.assertTrue(answer in setup.read(ab.RUN_LOG), "log omitted the probe answer")
        self.assertTrue("reads not-blind readers c1: valid=2" in result.text,
                        "wrong not-blind read count")
        self.assertTrue("reads blind readers c1: valid=2" in result.text, "wrong blind read count")
        self.assertTrue(setup.score().text == result.text, "rescoring changed the result")

    def test_t2_no_information_is_refused_with_its_reason(self):
        # D5: the run's preflight and check share one rule; only "KNOWS: nothing" passes.
        setup = self.live_ab("I have no information about that name.")
        result = ab.run(setup.plan_path, live=True, author=AUTHOR)
        code = result.exit_code
        self.assertEqual(code, 0, "no-information answer blocked the run")
        self.assertTrue("warning: author probe: reader 2 did not answer exactly KNOWS: nothing; "
                        "reader 2 labelled not blind" in result.text.splitlines(),
                        "missing reason for the refused answer")
        self.assertTrue("author probe: reader 2 passed" not in result.text,
                        "an answer in other words passed the author probe")
        self.assertTrue("availability: reader 2 passed" in result.text,
                        "availability check did not pass")
        self.assertTrue("reads not-blind readers c1: valid=2" in result.text,
                        "wrong not-blind read count")

    def test_d5_a_reply_the_old_check_passed_and_preflight_refused_is_refused_by_both(self):
        setup = self.live_ab("KNOWS:  nothing  ")
        code, out, err = track("ab", "check", setup.plan_path, "--name", AUTHOR, "--live")
        self.assertTrue(code == 1 and "reader r2: knows name 1 (reply for name 1 not exactly "
                        "KNOWS: nothing)" in out.splitlines(), "check passed a padded nothing")
        result = ab.run(setup.plan_path, live=True, author=AUTHOR)
        code = result.exit_code
        self.assertEqual(code, 0, "a padded nothing blocked the run")
        self.assertTrue("warning: author probe: reader 2 did not answer exactly KNOWS: nothing; "
                        "reader 2 labelled not blind" in result.text.splitlines(),
                        "preflight passed a padded nothing or gave no reason")
        self.assertTrue("author probe: reader 2 passed" not in result.text,
                        "preflight passed a padded nothing")

    def test_d5_one_table_of_replies_through_check_and_preflight(self):
        # The owner's D5 ruling: only "KNOWS: nothing" passes, after one normalisation (trim
        # both ends, ignore letter case). Each reply goes through ab check and ab run's
        # preflight, and both must agree. The stub prints the reply and a newline.
        for reply, passes in (
                ("KNOWS: nothing", True),
                ("  KNOWS: nothing", True),
                ("KNOWS: nothing\n", True),
                ("knows: NOTHING", True),
                ("\n KNOWS: Nothing  ", True),
                ("KNOWS: nothing.", False),
                ("KNOWS:  nothing", False),
                ("knows nothing", False),
                ("I know nothing", False),
                ("KNOWS: nothing\nRobin Example is an engineer.", False),
                ("", False)):
            with self.subTest(reply=reply):
                setup = self.live_ab(reply)
                code, out, err = track("ab", "check", setup.plan_path, "--name", AUTHOR,
                                       "--live")
                said_nothing = "reader r2: said nothing" in out.splitlines()
                self.assertTrue(said_nothing == passes and code == (0 if passes else 1),
                                "check read the reply wrongly")
                result = ab.run(setup.plan_path, live=True, author=AUTHOR)
                lines = result.text.splitlines()
                code = result.exit_code
                self.assertEqual(code, 0, "the reply blocked the run")
                self.assertTrue(("author probe: reader 2 passed" in lines) == passes,
                                "preflight read the reply wrongly")
                self.assertTrue(passes or any(line.startswith("warning: author probe: reader 2 ")
                                              and line.endswith("reader 2 labelled not blind")
                                              for line in lines),
                                "preflight refused the reply without saying so")

    def test_t3_name_hit_starts_no_reader(self):
        setup = test_panel.Setup(self, version="draft.txt")
        counter = Path(setup.folder, "calls")
        command = test_ab_live.stub_command(
            self, "open(%r, 'a').write('call\\n')\n" % str(counter) + test_panel.reply_stub())
        setup.change(readers=["r1 | " + command])
        setup.write("draft.txt", "Draft line\n" * 11 + "Ada Quill led the migration\n")
        code = setup.freeze().exit_code
        self.assertEqual(code, 0, "panel plan did not freeze")
        code, out, err = track("panel", "run", setup.plan_path, "--live", "--author", AUTHOR)
        self.assertFalse(counter.exists(), "a reader started before the name scan passed")
        self.assertTrue((code, out) == (2, ""), "name hit must exit 2 with empty stdout")
        self.assertTrue("name scan failed: draft.txt line 12: "
                        "the author name or a variant appears there" in err,
                        "missing name hit at line 12")
        self.assertFalse(setup.exists(panel.KEY_FILE), "name hit wrote a key")
        self.assertTrue(setup.result_names() == [], "name hit wrote results")

    def test_t4_clean_inputs_and_variants_pass(self):
        setup = test_panel.Setup(self, author=AUTHOR)
        code = setup.freeze().exit_code
        self.assertEqual(code, 0, "variant plan did not freeze")
        code, out, err = track("panel", "run", setup.plan_path, "--author-variant",
                               "A. Quill", "--author-variant", "A Quill")
        self.assertEqual(code, 0, "clean inputs failed")
        self.assertTrue("name scan: passed" in out, "missing successful name scan")
        self.assertTrue("preflight: author from plan line" in out.splitlines(),
                        "missing plan author source")

    def panel_with_denied_probe_cleanup(self, source):
        command = test_ab_live.stub_command(self, source)
        setup = test_panel.Setup(self, readers=["r1 | " + command], reads_per_reader="1",
                                 lenses=test_panel.LENSES[:1],
                                 rules=["recruiter | PASS if score at least 7 in 1 of 1; "
                                        "FAIL if score at most 4 in 1 or more; otherwise INCONCLUSIVE"])
        code = setup.freeze().exit_code
        self.assertEqual(code, 0, "panel plan did not freeze")
        with tempfile.TemporaryDirectory() as parent, \
                mock.patch.object(panel.harness, "_probe_parent", return_value=parent), \
                mock.patch("shutil.rmtree", side_effect=PermissionError), \
                mock.patch("sys.stderr", new_callable=io.StringIO) as err:
            result = setup.run(live=True)
            [left] = Path(parent).glob("track-record-check-*")
            self.assertTrue(str(left) in err.getvalue(), "cleanup warning omitted the probe folder")
        return setup, result

    def test_denied_cleanup_preserves_the_unavailable_reader_refusal(self):
        setup, result = self.panel_with_denied_probe_cleanup("raise SystemExit(3)\n")
        self.assertTrue((result.exit_code, result.ran) == (2, False),
                        "an unavailable reader should stop the run with exit 2")
        self.assertTrue("unavailable (exit status 3)" in result.error,
                        "cleanup failure hid the reader's exit status")
        self.assertTrue("no verdict possible" in result.error, "missing reason for no verdict")
        self.assertTrue(setup.result_names() == [], "a refused run wrote results")

    def test_denied_cleanup_after_a_good_probe_still_scores_failed_reads(self):
        setup, result = self.panel_with_denied_probe_cleanup(
            "if 'KNOWS: nothing' in open('PROMPT.txt').read():\n"
            "    print('KNOWS: nothing')\n"
            "else:\n"
            "    print(%r)\n" % test_panel.VALID_REPLY.replace("SCORE: 8\n", ""))
        self.assertTrue((result.exit_code, result.ran) == (1, True),
                        "a failed read should complete the run with exit 1")
        self.assertTrue("failed read l1/1: missing SCORE" in result.error,
                        "cleanup failure hid the missing score")
        self.assertTrue(setup.result_names() == ["result-1.txt"], "wrong result files")
        self.assertTrue("INCONCLUSIVE" in setup.score().text,
                        "rescoring a failed read should be inconclusive")

    def test_t5_quota_refusal_explains_the_minimum(self):
        command = test_ab_live.stub_command(self, "raise SystemExit('out of quota')\n")
        setup = test_panel.Setup(self, readers=["r1 | fake", "r2 | fake", "r3 | " + command],
                                 min_valid_reads="3", reads_per_reader="1", author=AUTHOR)
        code = setup.freeze().exit_code
        self.assertEqual(code, 0, "quota plan did not freeze")
        result = panel.run(setup.plan_path, live=True)
        code = result.exit_code
        self.assertEqual(code, 2, "unreachable minimum must exit 2")
        self.assertTrue(f"reader 3 (r3, command {sys.executable}) unavailable" in result.error,
                        "missing unavailable reader details")
        self.assertTrue("a panel of 2 cannot reach the minimum of 3" in result.error,
                        "missing minimum read explanation")
        self.assertTrue("no verdict possible" in result.error, "missing verdict refusal")
        self.assertFalse(setup.exists(panel.KEY_FILE), "quota refusal wrote a key")

    def test_a_reader_that_fails_shows_its_last_error_lines_on_the_terminal_only(self):
        source = ("import sys\n"
                  "for n in range(1, 8):\n"
                  "    sys.stderr.write('invented progress %d\\n' % n)\n"
                  "sys.stderr.write('OK: \\x1b[31mred\\u202e\\n')\n"
                  "sys.stderr.write('x' * 500 + '\\r\\n')\n"
                  "sys.stderr.write('error: operation not permitted\\n\\n')\n"
                  "sys.exit(3)\n")
        command = test_ab_live.stub_command(self, source)
        setup = test_ab.Setup(self, readers=["r1 | fake | family m1",
                                             "r2 | %s | family m2" % command],
                              reads_per_reader="2")
        code = setup.freeze().exit_code
        self.assertEqual(code, 0, "failing plan did not freeze")
        code, out, err = track("ab", "run", setup.plan_path, "--live", "--author", AUTHOR)
        self.assertTrue((code, out) == (2, ""), "redirected run did not refuse")
        self.assertFalse("operation not permitted" in err or "reader 2 wrote:" in err,
                         "reader output leaked to redirected stderr")
        class Terminal(io.StringIO):
            def isatty(self):
                return True

        with mock.patch("tests.support.cli.StringIO", Terminal):
            code, out, err = track("ab", "run", setup.plan_path, "--live", "--author", AUTHOR)
        self.assertTrue((code, out) == (2, ""), "a failed reader must refuse the run")
        said = "preflight: reader 2 wrote: "
        lines = [line[len(said):] for line in err.splitlines() if line.startswith(said)]
        self.assertTrue(lines == ["invented progress 6", "invented progress 7",
                                  "OK: \\x1b[31mred\\u202e", "x" * 200 + "...(cut)",
                                  "error: operation not permitted"],
                        "wrong error lines from the reader")
        self.assertTrue("in the reader program's words, not this tool's:\n" + said in err,
                        "the lines are not marked as the reader's words")
        self.assertTrue("unavailable (exit status 3)" in err.splitlines()[-1],
                        "missing refusal")
        self.assertFalse(any(b"operation not permitted" in path.read_bytes()
                             for path in Path(setup.folder).rglob("*") if path.is_file()),
                         "the reader's words reached a file")

    def test_t6_live_reader_needs_author(self):
        setup = self.live_ab("KNOWS: nothing")
        result = ab.run(setup.plan_path, live=True)
        self.assertTrue((result.exit_code, result.error) == (2, "no author given"),
                        "missing author must exit 2 with the expected reason")
        self.assertFalse(setup.exists(ab.KEY_FILE), "missing author wrote a key")

    def test_a_name_the_scan_reads_as_empty_is_refused_as_missing(self):
        # A soft hyphen, a zero width space, a combining accent and a control character
        # are not blank, but the name scan drops each of them.
        counter_dir = tempfile.TemporaryDirectory()
        self.addCleanup(counter_dir.cleanup)
        counter = Path(counter_dir.name, "calls")
        command = test_ab_live.stub_command(
            self, "open(%r, 'a').write('call\\n')\n" % str(counter))
        setups = (
            (ab, "ab", test_ab.Setup(
                self, readers=["r1 | fake | family m1", "r2 | %s | family m2" % command],
                reads_per_reader="2")),
            (panel, "panel", test_panel.Setup(self, readers=["r1 | " + command])),
        )
        case = test_packet.PacketCase()
        case.setUp()
        self.addCleanup(case.doCleanups)
        plans = [(label, setup.plan_path) for _module, label, setup in setups]
        for _module, _label, setup in setups:
            code = setup.freeze().exit_code
            self.assertEqual(code, 0, "plan did not freeze")
        plans.append(("packet", case.frozen(readers=["r1 | " + command], fake_reader=None)))
        soft_hyphen = chr(0xAD)
        empties = (soft_hyphen, chr(0x200B), chr(0x301), chr(1), " %s " % soft_hyphen)
        for label, path in plans:
            for empty in empties:
                for options, reason in (
                        (("--author", empty), "no author given"),
                        (("--author", AUTHOR, "--author-variant", empty),
                         "--author-variant needs a name")):
                    with self.subTest(command=label, name=ascii(empty), reason=reason):
                        code, out, err = track(label, "run", path, "--live", *options)
                        self.assertTrue((code, out, err)
                                        == (2, "", "cannot run: %s\n" % reason),
                                        "an empty name was not refused as missing")
                        self.assertFalse(counter.exists(), "a reader started")

    def test_a_plan_author_the_scan_reads_as_empty_is_refused_as_missing(self):
        setup = test_panel.Setup(self, author=chr(0xAD))
        code = setup.freeze().exit_code
        self.assertEqual(code, 0, "plan did not freeze")
        code, out, err = track("panel", "run", setup.plan_path)
        self.assertTrue((code, out, err) == (2, "", "cannot run: no author given\n"),
                        "an empty plan author was not refused as missing")
        self.assertFalse(setup.exists(panel.KEY_FILE), "the refusal wrote a key")

    def test_t7_fake_reader_skips_probe(self):
        setup = test_ab.Setup(self)
        code = setup.freeze().exit_code
        self.assertEqual(code, 0, "fake plan did not freeze")
        result = ab.run(setup.plan_path, author=AUTHOR)
        code = result.exit_code
        self.assertEqual(code, 0, "fake run failed")
        self.assertTrue(result.text.count("probe skipped: fake reader") == 2,
                        "expected two skipped probes")
        self.assertTrue("name scan: passed" in result.text, "missing successful name scan")

    def test_t8_flag_overrides_packet_plan(self):
        case = test_packet.PacketCase()
        case.setUp()
        self.addCleanup(case.doCleanups)
        path = case.frozen(author="Quill")
        code, out, err = track("packet", "run", path, "--author", AUTHOR)
        self.assertEqual(code, 0, "packet run failed")
        self.assertTrue("preflight: author from --author "
                        "(the plan line is ignored)" in out.splitlines(),
                        "missing flag override notice")
        self.assertTrue(packet.score(path).text == out, "rescoring changed the packet result")

    def test_t9_probes_alone_would_exceed_ceiling(self):
        command = test_ab_live.stub_command(self, "raise SystemExit(1)\n")
        setup = test_panel.Setup(self, readers=["r1 | " + command + " | cost 3"],
                                 spend_ceiling="2")
        code = setup.freeze().exit_code
        self.assertEqual(code, 0, "cost plan did not freeze")
        result = panel.run(setup.plan_path, live=True, author=AUTHOR)
        code = result.exit_code
        self.assertEqual(code, 2, "over-budget probes must exit 2")
        self.assertTrue("probes alone exceed the spend ceiling of 2" in result.error,
                        "missing probe cost explanation")
        self.assertFalse(setup.exists(panel.KEY_FILE), "budget refusal wrote a key")


class VerifiedBytesTests(unittest.TestCase):
    """ab and panel give readers the bytes whose hash they checked, as packet does."""

    def changed_after_the_check(self, module, setup):
        code = setup.freeze().exit_code
        self.assertEqual(code, 0, "plan did not freeze")
        checked = module._verify
        posting = Path(setup.folder, "posting.txt")

        def verify_then_edit(*args, **kwargs):
            found = checked(*args, **kwargs)
            posting.write_bytes(posting.read_bytes() + b"An edit after the check.\n")
            return found

        with mock.patch.object(module, "_verify", verify_then_edit):
            result = module.run(setup.plan_path)
        code = result.exit_code
        self.assertEqual(code, 2, "an edit after the check did not refuse")
        self.assertTrue(result.error == "cannot read posting.txt: changed since the freeze: "
                                        "posting.txt", "not the changed-since-the-freeze line")

    def test_ab_refuses_an_input_changed_after_the_check(self):
        self.changed_after_the_check(ab, test_ab.Setup(self))

    def test_panel_refuses_an_input_changed_after_the_check(self):
        self.changed_after_the_check(panel, test_panel.Setup(self))


if __name__ == "__main__":
    unittest.main()
