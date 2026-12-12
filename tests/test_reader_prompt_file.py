"""Frozen custom reader prompts, using invented inputs and the built-in fake readers."""

import hashlib
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tests import test_ab, test_ab_rev5_series, test_panel

from career_track_record import reader_harness


AB_PROMPT = "READ: none\r\nSCORE-A: 4\r\nSCORE-B: 5\r\nPREFER: TIE\r\nRésumé"
PANEL_PROMPT = "READ: none\r\nSCORE: 7\r\nRésumé"
CASES = (
    (test_ab.Setup, AB_PROMPT, "hypothesis h1 verdict: SUPPORTED",
     dict(fake_reader=[test_ab.PREFER_GLANCE], hypotheses=[test_ab.SIX]),
     "567b9bc16d86abfe4af935a844e28a1b6d2d257aa4f93b6ab3de8e97ce1fdd14"),
    (test_panel.Setup, PANEL_PROMPT, "rule r1 (l1) verdict: PASS",
     dict(fake_reader=test_panel.RANK, rules=["recruiter | " + test_panel.SIX_PASS]),
     "79657b05dbea178a019140c4f8bba1fddd1eba4c044d2b191f07dd849579ae1c"),
)


class PromptFileCase(unittest.TestCase):
    def setUp(self):
        parent = tempfile.TemporaryDirectory()
        self.addCleanup(parent.cleanup)
        redirect = patch.object(tempfile, "tempdir", parent.name)
        redirect.start()
        self.addCleanup(redirect.stop)

    def setup_plan(self, setup, data, name="inputs/review.txt", **options):
        plan = setup(self, prompt=name, **options)
        path = Path(plan.path(name))
        path.parent.mkdir()
        if data is not None:
            path.write_bytes(data)
        return plan, path

    def test_builtin_prompt_bytes(self):
        for setup, _text, _verdict, options, digest in CASES:
            with self.subTest(command=setup.__module__):
                plan = setup(self, **options)
                self.assertTrue(plan.freeze().exit_code == 0, "built-in plan must freeze")
                self.assertTrue(plan.run().exit_code == 0, "built-in plan must run")
                paths = list(Path(plan.folder).glob("reads/*/*/PROMPT.txt"))
                self.assertTrue(paths, "the fake run must write prompts")
                for path in paths:
                    self.assertTrue(hashlib.sha256(path.read_bytes()).hexdigest() == digest,
                                    "the built-in prompt bytes must stay the same")

    def test_custom_prompt_bytes_and_fake_verdict(self):
        for setup, text, verdict, options, _digest in CASES:
            with self.subTest(command=setup.__module__):
                data = text.encode("utf-8")
                plan, _path = self.setup_plan(setup, data, **options)
                digest = hashlib.sha256(data).hexdigest()
                self.assertTrue(plan.freeze().exit_code == 0, "custom plan must freeze")
                self.assertTrue(plan.run().exit_code == 0, "custom plan must run")
                paths = list(Path(plan.folder).glob("reads/*/*/PROMPT.txt"))
                self.assertTrue(paths, "the fake run must write prompts")
                for path in paths:
                    self.assertTrue(path.read_bytes() == data, "prompt bytes must match")
                    reply = path.with_name("REPLY.txt")
                    original = reply.read_bytes()
                    reply.write_bytes(b"READ: none\n" + original.split(b"\n", 1)[1])
                self.assertTrue(plan.score().exit_code == 0, "READ: none must score")
                result = "\n".join(plan.result_lines(2))
                self.assertTrue(verdict in result, "scoring must give the expected verdict")
                self.assertTrue("prompt sha256: " + digest in result,
                                "the result must print the custom prompt hash")

    def verify_refusal(self, result, plan, reason):
        self.assertTrue(result.exit_code == 2, "freeze must refuse the prompt")
        self.assertTrue("plan line %d:" % plan.line_of("prompt:") in result.error,
                        "freeze must name the prompt line")
        self.assertTrue(reason in result.error, "freeze must report the specific reason")

    def test_freeze_refuses_missing_empty_and_invalid_utf8(self):
        for setup, _text, _verdict, _options, _digest in CASES:
            for data, reason in ((None, "missing"), (b"", "empty"), (b"\xff", "UTF-8")):
                with self.subTest(command=setup.__module__, reason=reason):
                    plan, _path = self.setup_plan(setup, data)
                    self.verify_refusal(plan.freeze(), plan, reason)

    def test_freeze_refuses_each_missing_reply_field(self):
        for setup, text, _verdict, _options, _digest in CASES:
            for line in text.splitlines()[:-1]:
                field = line.split(":")[0]
                with self.subTest(command=setup.__module__, field=field):
                    plan, _path = self.setup_plan(setup, text.replace(line, "").encode("utf-8"))
                    self.verify_refusal(plan.freeze(), plan, field)

    def test_freeze_refuses_missing_panel_criterion(self):
        lenses = [test_panel.LENSES[0] + " | criteria clarity,evidence", test_panel.LENSES[1]]
        data = (PANEL_PROMPT + "\nCRITERION-clarity: 3").encode("utf-8")
        plan, _path = self.setup_plan(test_panel.Setup, data, lenses=lenses)
        self.verify_refusal(plan.freeze(), plan, "CRITERION-evidence")

    def test_panel_criteria_prompt_can_omit_score(self):
        lenses = [test_panel.LENSES[0] + " | criteria clarity"]
        data = b"READ: none\nCRITERION-clarity: 3"
        plan, _path = self.setup_plan(test_panel.Setup, data, lenses=lenses)
        self.assertTrue(plan.freeze().exit_code == 0, "a criteria-only prompt must freeze")

    def test_freeze_refuses_non_resume_with_custom_ab_prompt(self):
        for document in ("cover letter", "essay", "profile"):
            with self.subTest(document=document):
                plan, _path = self.setup_plan(test_ab.Setup, AB_PROMPT.encode("utf-8"),
                                              document=document)
                self.verify_refusal(plan.freeze(), plan, "résumé")

    def test_run_refuses_changed_or_missing_prompt(self):
        for setup, text, _verdict, _options, _digest in CASES:
            for missing in (False, True):
                with self.subTest(command=setup.__module__, missing=missing):
                    plan, path = self.setup_plan(setup, text.encode("utf-8"))
                    self.assertTrue(plan.freeze().exit_code == 0, "custom plan must freeze")
                    if missing:
                        path.unlink()
                    else:
                        path.write_bytes(path.read_bytes() + b"\n")
                    result = plan.run()
                    self.assertTrue(result.exit_code == 2, "run must refuse the changed input")
                    self.assertTrue("inputs/review.txt" in result.error,
                                    "run must name the prompt file")
                    self.assertFalse(plan.exists("reads"), "run must stop before preparing reads")

    def test_score_refuses_changed_or_missing_prompt(self):
        for setup, text, _verdict, options, _digest in CASES:
            with self.subTest(command=setup.__module__):
                plan, path = self.setup_plan(setup, text.encode("utf-8"), **options)
                self.assertTrue(plan.freeze().exit_code == 0, "custom plan must freeze")
                self.assertTrue(plan.run().exit_code == 0, "custom plan must run")
                path.write_bytes(path.read_bytes() + b"\n")
                changed = plan.score()
                self.assertTrue(changed.exit_code == 2, "score must refuse a changed prompt")
                self.assertTrue("changed since the freeze: inputs/review.txt" in changed.error,
                                "score must name the changed prompt")
                path.unlink()
                missing = plan.score()
                self.assertTrue(missing.exit_code == 2, "score must refuse a missing prompt")
                self.assertTrue("missing input: inputs/review.txt" in missing.error,
                                "score must name the missing prompt")


    def check_linked_prompt(self, key, match):
        for setup, text, _verdict, options, _digest in CASES:
            if key == "aa_pool" and setup is test_panel.Setup:
                continue
            with self.subTest(command=setup.__module__, key=key, match=match):
                data = text.encode("utf-8")
                first, _path = self.setup_plan(setup, data, **options)
                self.assertTrue(first.freeze().exit_code == 0, "first plan must freeze")
                link = os.path.join("..", Path(first.folder).name, "plan.txt.freeze")
                options = dict(options, **{key: [link] if key == "aa_pool" else link})
                name = "inputs/review.txt" if key == "replicate_of" else "inputs/renamed.txt"
                followed, prompt_path = self.setup_plan(
                    setup, data if match else data + b"\n", name=name, **options)
                with patch.object(reader_harness, "sha256_file",
                                  wraps=reader_harness.sha256_file) as hash_file:
                    result = followed.freeze()
                prompt_hashes = [call for call in hash_file.call_args_list
                                 if Path(call.args[0]) == prompt_path]
                expected_hashes = 1 if match or key == "replicate_of" else 0
                self.assertTrue(len(prompt_hashes) == expected_hashes,
                                "freeze must not rehash the prompt for compatibility")
                if match:
                    self.assertTrue(result.exit_code == 0, "matching prompt hashes must freeze")
                else:
                    self.assertTrue(result.exit_code == 2, "different prompt hashes must refuse")
                    self.assertTrue("prompt" in result.error or name in result.error,
                                    "freeze must identify the prompt mismatch")

    def test_extension_compares_prompt_hashes(self):
        for match in (True, False):
            self.check_linked_prompt("extends", match)

    def test_amendment_compares_prompt_hashes(self):
        for match in (True, False):
            self.check_linked_prompt("amends", match)

    def test_replicate_compares_prompt_hashes(self):
        for match in (True, False):
            self.check_linked_prompt("replicate_of", match)

    def test_aa_pool_compares_prompt_hashes(self):
        for match in (True, False):
            self.check_linked_prompt("aa_pool", match)


    @unittest.skipUnless(os.name == "posix", "series requires a POSIX lock")
    def test_series_amendment_compares_prompt_hashes(self):
        root = Path(tempfile.mkdtemp())
        series_path = root / "labs.series.tsv"
        series_path.write_text(test_ab_rev5_series.HEADER + "\n" +
                               test_ab_rev5_series.BASE_ROW + "\n", encoding="utf-8")
        first = test_ab_rev5_series.Round(self, str(root), "first", prompt="review.txt")
        first.write("review.txt", AB_PROMPT)
        self.assertTrue(first.freeze().exit_code == 0, "first series round must freeze")
        self.assertTrue(first.run().exit_code == 0, "first series round must be recorded")
        next_round = test_ab_rev5_series.Round(
            self, str(root), "next", prompt="renamed.txt", amends="../first/plan.txt.freeze")
        next_round.write("renamed.txt", AB_PROMPT + "\n")
        refused = next_round.freeze()
        self.assertTrue(refused.exit_code == 2, "a series amendment must keep the prompt hash")
        self.assertTrue("may not change the prompt" in refused.error,
                        "the series amendment must name the prompt mismatch")
        next_round.write("renamed.txt", AB_PROMPT)
        self.assertTrue(next_round.freeze().exit_code == 0,
                        "a renamed file with the same hash must freeze")
        self.assertTrue(next_round.run().exit_code == 0, "the amendment must be recorded")


if __name__ == "__main__":
    unittest.main()
