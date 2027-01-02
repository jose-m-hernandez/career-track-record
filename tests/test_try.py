"""Redaction, preview and a complete fake-reader run with invented data."""

from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from career_track_record import barred, cli, try_cmd


ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "packet"


def invoke(*args):
    out, err = StringIO(), StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = cli.main([str(arg) for arg in args], environ={})
    return code, out.getvalue(), err.getvalue()


class TryCase(unittest.TestCase):
    def test_redaction_strips_contact_patterns_and_preserves_work(self):
        text = (
            "# Robin Example\n"
            "Contact: Robin@example.invalid | 212-555-0142\n"
            "E-MAIL: robin.old@example.invalid\n"
            "  Portfolio: cases.example.invalid/robin\n"
            "[Website](https://example.invalid/robin) | (+44)\n"
            "Volunteer Lead | RObin\tExample | (415) 555-0123\n"
            "Wrote the onboarding guide. robin@work.invalid\n"
            "10 Sparrow Road\n"
            "Signed\nRobin\nExample\n"
        )
        # Known limit: unlabelled postal addresses need an explicit --contact value.
        clean, counts = try_cmd.redact(text, ["Robin Example"], ["10 Sparrow Road"])
        self.assertIn("Wrote the onboarding guide.", clean)
        self.assertIn("Volunteer Lead", clean)
        for identity in ("robin", "555", "sparrow", "example.invalid", "work.invalid"):
            self.assertNotIn(identity, clean.casefold())
        self.assertEqual(counts["name"], 3)
        self.assertEqual(counts["contact line"], 3)
        self.assertGreaterEqual(counts["email"], 3)
        self.assertGreaterEqual(counts["link"], 2)
        self.assertGreaterEqual(counts["phone"], 2)

    def test_preview_discloses_the_live_run_without_starting_a_reader(self):
        posting = FIXTURE / "postings" / "alder-fen-volunteer-coordinator.txt"
        for reader, recipient in (("model", "OpenAI API"), ("agent", "claude"),
                                  ("fake", "local simulation")):
            with self.subTest(reader=reader), tempfile.TemporaryDirectory() as tmp:
                folder = Path(tmp) / "application" / "tests" / "2026-12-14-01"
                with patch.object(try_cmd.panel, "run") as run, patch.object(try_cmd.panel, "check") as check:
                    code, out, err = invoke("try", ROOT / "examples" / "build" / "resume.md",
                                            posting, "--out", folder, "--reader", reader)
                    run.assert_not_called()
                    check.assert_not_called()
                self.assertEqual((code, err), (0, ""))
                self.assertIn("Recipient: " + recipient, out)
                if reader == "fake":
                    self.assertIn("Nothing leaves this machine", out)
                    self.assertIn("Estimated model requests: 0", out)
                else:
                    self.assertIn("candidate names and the public control name unredacted", out)
                    self.assertIn("redacted résumé, posting, lenses and anchors", out)
                    self.assertIn("Estimated model requests: 21", out)
                # DEV-20261218-26: the preview says what each part of the total is for.
                self.assertIn("panel: 18 planned reads, %d live probes.\n"
                              % (0 if reader == "fake" else 3), out)
                self.assertIn("  6 reads score your version (3 for each of 2 lenses).\n", out)
                self.assertIn("  12 read the strong and the weak anchor, to check that the "
                              "reader can tell them apart", out)
                self.assertEqual("  3 probes: before any read, the check asks the reader "
                                 "whether it knows your name and a public control name" in out,
                                 reader != "fake")
                self.assertNotIn("Mira Tern", out)
                self.assertTrue((folder / "panel" / "plan.txt.freeze").is_file())
                plan = (folder / "panel" / "plan.txt").read_text(encoding="utf-8")
                self.assertEqual("not-blind" in plan, reader != "fake")
                self.assertFalse((folder / "panel" / "reads").exists())
                self.assertFalse((folder / "SUMMARY.md").exists())
                code, _, err = invoke("try", ROOT / "examples" / "build" / "resume.md",
                                      posting, "--out", folder, "--reader", reader)
                self.assertEqual(code, 2)
                self.assertIn("Give --out a new name", err)
                self.assertEqual((folder / "panel" / "plan.txt").read_text(encoding="utf-8"),
                                 plan)

    def test_live_disclosure_covers_both_plans_before_the_first_probe(self):
        resume = FIXTURE / "parts" / "resume.txt"
        posting = FIXTURE / "postings" / "alder-fen-volunteer-coordinator.txt"
        with tempfile.TemporaryDirectory() as tmp, \
                patch.object(try_cmd.panel, "check", side_effect=try_cmd.TryError("stop")) as check:
            code, out, err = invoke("try", resume, posting, "--alternate", resume,
                                    "--letter", FIXTURE / "parts" / "letter.txt",
                                    "--name", "Candidate", "--agent", "codex",
                                    "--live", "--out", Path(tmp) / "run")
            check.assert_called_once()
            self.assertEqual(code, 2, err)
            self.assertIn("Recipient: codex", out)
            self.assertIn("cover letter", out)
            self.assertIn("alternate résumé", out)
            self.assertIn("Estimated model requests: 36", out)

    def test_a_resume_that_is_not_text_says_what_to_give_instead(self):
        posting = FIXTURE / "postings" / "alder-fen-volunteer-coordinator.txt"
        with tempfile.TemporaryDirectory() as tmp:
            resume = Path(tmp) / "resume.pdf"
            resume.write_bytes(b"%PDF-1.4\n\xff\xfe\x81\n")
            folder = Path(tmp) / "run"
            code, _, err = invoke("try", resume, posting, "--out", folder, "--reader", "fake")
            self.assertEqual(code, 2)
            self.assertEqual(err, f"cannot run: {resume} is not a text file; try reads a résumé "
                                  "written as Markdown build source (.md) or plain text, so save "
                                  "its text as a UTF-8 .txt file first\n")
            self.assertFalse(folder.exists())

    def test_score_table_counts_only_the_lenses_the_gate_counted(self):
        author = {"strong": "unknown", "weak": "unknown"}
        with tempfile.TemporaryDirectory() as tmp:
            plan = Path(tmp) / "plan.txt"
            plan.write_text(try_cmd._panel_plan("cat", False, author, "no"), encoding="utf-8")
            table = try_cmd._score_table(plan, (
                "lens l1: recruiter (recruiter.lens.txt, sha256 0)\n"
                "lens l2: hiring-manager (hiring-manager.lens.txt, sha256 0)\n"
                "read l1/1: reader=reader-1 document=strong score=8 flagged=none flags=none\n"
                "read l2/1: reader=reader-1 document=strong score=4 flagged=none flags=none\n"
                "lens l1: counted\n"
                "lens l2: not counted (the anchor gate failed on l2)\n"
            ))
        rows = [[cell.strip() for cell in line.split("|")[1:-1]] for line in table[-2:]]
        self.assertEqual(rows, [["recruiter", "strong", "8", "yes"],
                                ["hiring-manager", "strong", "4", "no"]])

    def test_fake_run_scores_both_plans_and_deduplicates_doubts(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "run"
            alternate = Path(tmp) / "alternate.txt"
            alternate.write_text("Priya Vandermolen\n- Trained and scheduled 45 lifeguards.\n",
                                 encoding="utf-8")
            code, out, err = invoke(
                "try", FIXTURE / "parts" / "resume.txt",
                FIXTURE / "postings" / "alder-fen-volunteer-coordinator.txt",
                "--letter", FIXTURE / "parts" / "letter.txt", "--alternate", alternate,
                "--name", "Priya Vandermolen", "--out", folder, "--reader", "fake", "--live",
            )
            self.assertEqual((code, err), (0, ""), out)
            summary = (folder / "SUMMARY.md").read_text(encoding="utf-8")
            self.assertIn("rule r1 (l1) verdict: PASS", summary)
            self.assertIn("rule r2 (l2) verdict: PASS", summary)
            self.assertIn("hypothesis h1 verdict: INCONCLUSIVE", summary)
            self.assertIn("scores l1 version:", summary)
            self.assertEqual(summary.count("Give an example of training a new volunteer."), 1)
            panel_copy = (folder / "panel" / "version.txt").read_text(encoding="utf-8")
            self.assertIn("COVER LETTER", panel_copy)
            self.assertNotIn("Priya", panel_copy)
            self.assertNotIn("555-0142", panel_copy)
            for name in ("panel", "ab"):
                self.assertTrue((folder / name / "plan.txt.freeze").is_file())
                self.assertTrue((folder / name / "result-1.txt").is_file())


    def test_a_model_reader_that_misses_the_control_reads_no_draft(self):
        # Known limit: the live check itself is replaced here; no reader program is started.
        def missed_control(path, names, control, live, report, disclose, require_unknown=True):
            report("finding: control: the reader did not know the public control\n")
            return barred.Result(1, True, text="")

        for reader, reads in (("model", False), ("agent", True)):
            with self.subTest(reader=reader), tempfile.TemporaryDirectory() as tmp:
                done = barred.Result(0, True, text="")
                with patch.object(try_cmd.panel, "check", side_effect=missed_control), \
                        patch.object(try_cmd.ab, "check", side_effect=missed_control), \
                        patch.object(try_cmd.panel, "run", return_value=done) as panel_run, \
                        patch.object(try_cmd.ab, "run", return_value=done) as ab_run, \
                        patch.object(try_cmd, "_summary", return_value="summary\n"), \
                        redirect_stdout(StringIO()), redirect_stderr(StringIO()):
                    code = cli.main([
                        "try", str(FIXTURE / "parts" / "resume.txt"),
                        str(FIXTURE / "postings" / "alder-fen-volunteer-coordinator.txt"),
                        "--name", "Priya Vandermolen", "--out", str(Path(tmp) / "run"),
                        "--reader", reader, "--live"], environ={"OPENAI_API_KEY": "invented"})
                self.assertTrue((panel_run.called or ab_run.called) == reads,
                                "draft reads started, or did not, against the guide")
                self.assertTrue((code == 2) != reads, "the exit status is not the expected one")


if __name__ == "__main__":
    unittest.main()
