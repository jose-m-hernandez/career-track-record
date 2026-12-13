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
# An invented cover letter in three drafts, and prompts written for it. No real person,
# employer or posting is in them.
COVER_PLAIN = """Dear hiring team,

I am writing about the platform engineer opening on your team. For six years
I have run the build and release systems for a small product group at Fernhollow
Works, an invented company, and I would like to bring that work to yours.

Last year I moved our nightly builds onto a shared scheduler and wrote the
runbook the on-call rotation now uses. I enjoy the quiet parts of the job:
tidy pipelines, short design notes and handing a system over in good order.

Thank you for reading. I would be glad to talk about the role.

Tamsin Orlo
"""
COVER_IN_SHORT = COVER_PLAIN.replace(
    "Dear hiring team,\n",
    "Dear hiring team,\n\nIn short: six years of build and release work, one scheduler "
    "move, one runbook.\n")
COVER_WEAK = """Dear hiring team,

I saw your posting and I am interested. I have done many things with computers
and I learn fast. Please let me know.

Tamsin Orlo
"""
COVER_AB_PROMPT = ("You are reading a cover letter for a job. Compare A.txt and B.txt against "
                   "POSTING.txt.\nREAD: none\nPRIOR: nothing\nSCORE-A: 1 to 10\n"
                   "SCORE-B: 1 to 10\nPREFER: A, B or TIE\n")
COVER_PANEL_PROMPT = ("You are reading one cover letter for a job, in the role LENS.txt "
                      "gives you.\nREAD: none\nPRIOR: nothing\nSCORE: on the lens's "
                      "scale\n")
COVER_VERSIONS = ["plain | plain.txt | drafted-by user",
                  "in-short | in-short.txt | drafted-by user"]
COVER_SIX = ("SUPPORTED if in-short preferred in 6 of 6; REFUTED if plain preferred in 4 or "
             "more; otherwise INCONCLUSIVE")
PREFER_IN_SHORT = 'prefer containing "In short:"'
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

    def test_custom_ab_prompt_freezes_with_every_document(self):
        for document in ("cover letter", "essay", "profile"):
            with self.subTest(document=document):
                plan, _path = self.setup_plan(test_ab.Setup, AB_PROMPT.encode("utf-8"),
                                              document=document)
                result = plan.freeze()
                self.assertTrue(result.exit_code == 0, "a custom prompt must freeze with "
                                                       "any document")

    def test_ab_prompt_file_reads_cover_letters(self):
        data = COVER_AB_PROMPT.encode("utf-8")
        plan, _path = self.setup_plan(
            test_ab.Setup, data, document="cover letter", fake_reader=[PREFER_IN_SHORT],
            hypotheses=[COVER_SIX], versions=COVER_VERSIONS, comparisons=["plain vs in-short"],
            aa_version="in-short", change_scope=["^In short:"])
        plan.write("plain.txt", COVER_PLAIN)
        plan.write("in-short.txt", COVER_IN_SHORT)
        self.assertTrue(plan.freeze().exit_code == 0, "a cover letter plan must freeze")
        self.assertTrue(plan.run().exit_code == 0, "a cover letter plan must run")
        paths = list(Path(plan.folder).glob("reads/*/*/PROMPT.txt"))
        self.assertTrue(paths, "the fake run must write prompts")
        for path in paths:
            self.assertTrue(path.read_bytes() == data, "every read must get the prompt file")
            slots = path.parent.joinpath("A.txt").read_text(encoding="utf-8")
            self.assertTrue("Dear hiring team" in slots, "the reads must hold the letters")
        result = "\n".join(plan.result_lines(1))
        self.assertTrue("hypothesis h1 verdict: SUPPORTED" in result,
                        "the fake reader must decide the cover letter comparison")
        self.assertTrue("prompt sha256: " + hashlib.sha256(data).hexdigest() in result,
                        "the result must print the prompt file's hash")
        self.assertTrue("document: cover letter" in result,
                        "the result must name the kind of document")

    def test_panel_prompt_file_reads_a_cover_letter(self):
        data = COVER_PANEL_PROMPT.encode("utf-8")
        plan, _path = self.setup_plan(test_panel.Setup, data, fake_reader=test_panel.RANK,
                                      rules=["recruiter | " + test_panel.SIX_PASS])
        plan.write("version.txt", COVER_IN_SHORT)
        plan.write("anchor-strong.txt", COVER_PLAIN)
        plan.write("anchor-weak.txt", COVER_WEAK)
        self.assertTrue(plan.freeze().exit_code == 0, "a cover letter panel must freeze")
        self.assertTrue(plan.run().exit_code == 0, "a cover letter panel must run")
        paths = list(Path(plan.folder).glob("reads/*/*/PROMPT.txt"))
        self.assertTrue(paths, "the fake run must write prompts")
        for path in paths:
            self.assertTrue(path.read_bytes() == data, "every read must get the prompt file")
            document = path.parent.joinpath("DOCUMENT.txt").read_text(encoding="utf-8")
            self.assertTrue("Dear hiring team" in document, "the reads must hold a letter")
        result = "\n".join(plan.result_lines(1))
        self.assertTrue("rule r1 (l1) verdict: PASS" in result,
                        "the fake reader must decide the cover letter rule")
        self.assertTrue("prompt sha256: " + hashlib.sha256(data).hexdigest() in result,
                        "the result must print the prompt file's hash")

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
