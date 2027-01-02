"""The notice that names the steps still left before a draft (docs/specs/storage.md section 3a):
one test for each known answer, 7.1 to 7.12. All data is invented."""

import contextlib
import hashlib
import io
import os
import re
import shlex
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

from career_track_record import application, cli, tables  # noqa: E402

RESUME = """Avery Quintal
Contact: avery.quintal@example.com

EXPERIENCE
Stock Lead, Example Grocers, 2020 - 2024
- Counted 900 shelves each week.
"""
POSTING = """Inventory Clerk at Example Foods
- Count stock each week
"""
LETTER = """# Avery Quintal
Contact: avery.quintal@example.com

Dear hiring team,

I admire Example Foods.

Counted 900 shelves each week.

I would count every aisle.

Thank you for reading.
"""
ALL_THREE = "not done yet: employer research, requirement map, apply-or-drop verdict"


class StepsNotice(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="ctr-steps-")
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.env = {"CTR_CONFIG_DIR": os.path.join(self.dir, "config")}
        self.record = os.path.join(self.dir, "record")
        code, out, err = self.run_cli(
            "start", "--resume", self.write("cv.txt", RESUME), "--posting",
            self.write("posting.txt", POSTING), "--folder", self.record)
        self.assertEqual(code, 0, out + err)
        self.assertNotIn("not done yet", out)
        apps = os.path.join(self.record, "applications")
        self.app = os.path.join(apps, os.listdir(apps)[0])
        self.first = application.latest(self.app, "resume")[1]

    def write(self, name, text):
        path = os.path.join(self.dir, name)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)
        return path

    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = cli.main(list(args), self.env)
        return code, out.getvalue(), err.getvalue()

    def version(self, text=None):
        """Run version with a new text (v2), or with the one given."""
        if text is None:
            text = self.first + "- Trained two new clerks.\n"
        return self.run_cli("version", self.app, "resume", "--from",
                            self.write("draft.md", text), "--change", "a draft")

    def row(self, name):
        with open(os.path.join(self.app, name), "a", encoding="utf-8") as handle:
            handle.write("\n| invented | invented | invented |\n")

    def decide(self):
        path = Path(self.app, "requirement-map.md")
        lines = path.read_text(encoding="utf-8").split("\n")
        path.write_text("\n".join("Verdict: apply" if line.startswith("Verdict:") else line
                                  for line in lines), encoding="utf-8")

    def named(self):
        return "track-record status %s" % shlex.quote(application._command_path(self.app))

    def notice(self, first=ALL_THREE):
        return [first, "These steps come before a draft. Nothing is blocked. To see every "
                       "step: " + self.named()]

    def assert_ends(self, out, lines):
        self.assertEqual(out.split("\n")[-len(lines) - 1:], lines + [""], out)

    def assert_silent(self, out):
        self.assertNotIn("not done yet", out)
        self.assertNotIn("before a draft", out)

    def approve(self):
        listing = Path(self.record, "record", "claims.csv")
        header, rows = tables.read(listing)
        rows.extend(["approved", sentence, "", "", ""] + [""] * (len(header) - 5)
                    for sentence in ("Stock Lead, Example Grocers, 2020 - 2024",
                                     "Counted 900 shelves each week.", "I admire Example Foods.",
                                     "I would count every aisle.", "Thank you for reading."))
        listing.write_bytes(tables.data(header, rows))

    def add_letter(self):
        code, out, err = self.run_cli("version", self.app, "letter", "--from",
                                      self.write("letter.md", LETTER), "--change", "a letter")
        self.assertEqual(code, 0, out + err)

    def status_left(self):
        code, out, err = self.run_cli("status", self.app)
        self.assertEqual(code, 0, out + err)
        return [step for step in ("employer research", "requirement map",
                                  "apply-or-drop verdict")
                if re.search(r"^\W*%s\W+left\b" % re.escape(step), out, re.M)]

    def hashes(self):
        return {str(path): hashlib.sha256(path.read_bytes()).hexdigest()
                for path in Path(self.record).rglob("*") if path.is_file()}

    def test_7_1_a_new_version_names_all_three(self):
        code, out, err = self.version()
        self.assertEqual((code, err), (0, ""), out)
        self.assertIn("added resume version v2\n", out)
        self.assert_ends(out, self.notice())
        self.assertEqual(out.count("not done yet"), 1)

    def test_7_2_research_done_leaves_two(self):
        self.row("research.md")
        code, out, err = self.version()
        self.assertEqual(code, 0, out + err)
        self.assert_ends(out, self.notice("not done yet: requirement map, "
                                          "apply-or-drop verdict"))

    def test_7_3_all_done_prints_what_was_printed_before(self):
        self.row("research.md")
        self.row("requirement-map.md")
        self.decide()
        code, out, err = self.version()
        self.assertEqual((code, err), (0, ""), out)
        expected = (
            "added resume version v2\n"
            "claim check: 3 lines not approved yet:\n"
            "  line 6 (unlisted): Stock Lead, Example Grocers, 2020 - 2024\n"
            "  line 7 (unlisted): Counted 900 shelves each week.\n"
            "  line 8 (unlisted): Trained two new clerks.\n"
            "approve in one step: 2 of the 3 lines not approved yet are word for word in your own "
            "files under sources/, so each is proposed as it stands, quoting itself, in "
            "resume-v2-proposals.txt. List them with: track-record approve --proposals "
            "{app}/resume-v2-proposals.txt\n"
            "  It shows each line and where it is found. Read each one, then run the same command "
            "with --shown and the value it prints, and --yes with the numbers you approve (--yes "
            "1,2,3), --no for any you do not.\n"
            "  1 line is not offered: it is not word for word in a file under sources/, or it is "
            "already in the claims list. Propose it with a quote as docs/guides/approve.md says, "
            "or write a note of your own under sources/; see docs/guides/approve.md.\n"
            "    line 8: Trained two new clerks.\n"
            "  To propose a line yourself, save a new file {app}/own-lines.txt with two lines for it, "
            "the parts separated by a tab, then run: track-record approve --proposals "
            "{app}/own-lines.txt\n"
            "  For any other line, the two lines are:\n"
            "    proposed\tTHE LINE\tsources/FILE\n"
            "    quote\tTHE WORDS IN THAT FILE THAT BACK IT\n"
            "For the journey page, append one ## why entry to resume.md for each line you changed "
            "in v2. If no reason was given, use source: not stated and omit the reason line. "
            "See docs/guides/drafts.md.\n"
            "For claims: track-record drafts extract {app}/resume.md v2 --out "
            "{app}/resume-v2-facts.txt --facts-only\n"
            "This extract omits headings. The application asks approval for a name or section "
            "heading only when it holds a figure (a year or year range does not count) or a "
            "first-person sentence; read the other headings yourself.\n"
            "For try: track-record drafts extract {app}/resume.md v2 --out {app}/resume-v2.md\n"
        ).format(app=application._command_path(self.app))
        self.assertEqual(out, expected)

    def test_7_4_the_same_text_still_gets_the_lines(self):
        code, out, err = self.version(self.first)
        self.assertEqual(code, 0, out + err)
        self.assertIn("resume v1 is the same text; nothing was added\n", out)
        self.assertNotIn("## why", out)
        self.assert_ends(out, self.notice())

    def test_7_5_a_refused_text_gets_no_notice(self):
        code, out, err = self.version("# Avery Quintal\n\nDear hiring team,\n")
        self.assertEqual(code, 2, out + err)
        self.assert_silent(out + err)

    def test_7_6_a_missing_or_unreadable_file_gets_one_line(self):
        asks = Path(self.app, "requirement-map.md")
        research = Path(self.app, "research.md")
        kept = {path: path.read_bytes() for path in (asks, research)}
        cases = (("v2", asks, None), ("v3", asks, b"\xff invented"),
                 ("v4", research, b"\xff invented"))
        for ident, path, data in cases:
            with self.subTest(path=path.name, data=data):
                for other, content in kept.items():
                    other.write_bytes(content)
                if data is None:
                    path.unlink()
                else:
                    path.write_bytes(data)
                code, out, err = self.version(self.first + "- Added for %s.\n" % ident)
                self.assertEqual((code, err), (0, ""), out)
                self.assert_ends(out, ["steps before a draft not checked: %s cannot be read"
                                       % path.name])
                self.assertNotIn("invented", out)
                self.assertNotIn("not done yet", out)
                self.assertEqual(application.latest(self.app, "resume")[0], ident)

    def test_7_7_missing_research_counts_as_left(self):
        os.unlink(os.path.join(self.app, "research.md"))
        code, out, err = self.version()
        self.assertEqual(code, 0, out + err)
        self.assert_ends(out, self.notice())

    def test_status_says_which_lines_its_claim_check_does_not_read(self):
        code, out, err = self.run_cli("status", self.app)
        self.assertEqual((code, err), (0, ""), out)
        self.assertNotIn("every line", out)
        self.assertNotIn("claim check:", out)
        self.approve()
        code, out, err = self.run_cli("status", self.app)
        self.assertEqual((code, err), (0, ""), out)
        self.assertIn("v1: every line it reads is approved", out)
        self.assertIn("\n\nresume: %s\n" % application._PASSED_RESUME, out)
        self.assertNotIn("letter: ", out)
        self.add_letter()
        code, out, err = self.run_cli("status", self.app)
        self.assertEqual((code, err), (0, ""), out)
        self.assertIn("\n\nresume: %s\nletter: %s\n"
                      % (application._PASSED_RESUME, application._PASSED_LETTER), out)

    def test_status_refuses_a_step_file_that_is_not_utf8(self):
        for name in ("research.md", "requirement-map.md"):
            with self.subTest(name):
                path = Path(self.app, name)
                kept = path.read_bytes()
                path.write_bytes(b"\xff invented")
                code, out, err = self.run_cli("status", self.app)
                path.write_bytes(kept)
                self.assertEqual((code, out), (2, ""), err)
                self.assertEqual(err, "Stopped: %s is not UTF-8 text; save it as UTF-8, then "
                                 "run the same command again\n"
                                 % application._command_path(str(path)))

    def test_7_8_take_back_ends_with_the_lines(self):
        edited = self.write("resume-edit.md", self.first + "- Trained two new clerks.\n")
        code, out, err = self.run_cli("take-back", self.app, edited)
        self.assertEqual(code, 0, out + err)
        self.assertIn("took your edit back as resume version v2", out)
        self.assert_ends(out, self.notice())

    def test_7_9_finish_saves_and_names_the_verdict(self):
        self.row("research.md")
        self.row("requirement-map.md")
        self.approve()
        self.add_letter()
        code, out, err = self.run_cli("finish", self.app)
        self.assertEqual(code, 0, out + err)
        self.assert_ends(out, self.notice("not done yet: apply-or-drop verdict"))
        self.assertEqual(len(list(Path(self.app, "final").glob("*.pdf"))), 2)
        # A second run saves nothing, so it has no notice.
        code, out, err = self.run_cli("finish", self.app)
        self.assertEqual(code, 0, out + err)
        self.assert_silent(out)

    def test_version_warns_while_the_requirement_map_holds_no_row(self):
        warning = ("warning: %s holds no filled row: fill it, and before drafting show the "
                   "person what you would add, remove and why\n"
                   % os.path.join(application._command_path(self.app), "requirement-map.md"))
        code, out, err = self.version()
        self.assertEqual(code, 0, out + err)
        self.assertIn(warning, out)
        self.row("requirement-map.md")
        code, out, err = self.version(self.first + "- Trained three new clerks.\n")
        self.assertEqual(code, 0, out + err)
        self.assertNotIn("holds no filled row", out)

    def test_a_version_with_every_line_approved_says_what_to_type_next(self):
        self.approve()
        app = shlex.quote(application._command_path(self.app))
        code, out, err = self.version(self.first)
        self.assertEqual(code, 0, out + err)
        self.assertIn('\nnext: track-record version %s letter --from FILE --change "first draft" '
                      "(with no letter to send: track-record finish %s --no-letter)\n"
                      % (app, app), out)
        self.add_letter()
        code, out, err = self.version(self.first)
        self.assertEqual(code, 0, out + err)
        self.assertIn("\nnext: track-record finish %s\n" % app, out)

    def test_finish_names_the_report_as_the_last_step_before_the_notice(self):
        self.approve()
        self.add_letter()
        code, out, err = self.run_cli("finish", self.app)
        self.assertEqual(code, 0, out + err)
        self.assertEqual(out.split("\n")[-4],
                         "To see what was done and decided, write one page: track-record report %s "
                         "--html"
                         % shlex.quote(application._command_path(self.app)), out)
        code, out, err = self.run_cli("report", self.app, "--html")
        self.assertEqual(code, 0, out + err)

    def test_7_10_finish_stopped_by_an_unapproved_line_gets_no_notice(self):
        self.add_letter()
        code, out, err = self.run_cli("finish", self.app)
        self.assertEqual(code, 1, out + err)
        self.assertIn("is not approved", out)
        self.assert_silent(out + err)

    def test_7_11_status_shows_the_same_steps_as_left(self):
        steps = (lambda: None, lambda: self.row("research.md"),
                 lambda: (self.row("requirement-map.md"), self.decide()))
        for number, step in enumerate(steps, 1):
            with self.subTest(case="7.%d" % number):
                step()
                code, out, err = self.version(self.first + "- Draft %d.\n" % number)
                self.assertEqual(code, 0, out + err)
                named = [line[len("not done yet: "):].split(", ")
                         for line in out.split("\n") if line.startswith("not done yet: ")]
                self.assertEqual(named[0] if named else [], self.status_left())

    def test_7_12_working_out_the_notice_changes_no_file(self):
        asks = Path(self.app, "requirement-map.md")
        for case in ("all left", "map missing"):
            with self.subTest(case=case):
                if case == "map missing":
                    asks.unlink()
                before = self.hashes()
                self.assertTrue(application._steps_notice(self.app))
                self.assertEqual(self.hashes(), before)


if __name__ == "__main__":
    unittest.main()
