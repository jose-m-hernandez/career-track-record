"""Tests for ``track-record ready`` (spec: docs/specs/ready.md). Every run is in process, with
an environment built from nothing and CTR_CONFIG_DIR in a scratch folder, so no real record
folder, config or barred list is read. All data here is invented."""

import hashlib
import io
import json
import os
import re
import signal
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from career_track_record import cli, ready  # noqa: E402

FULL = (
    "# Dana Example, Example Corp.\n"
    "\n"
    "## Checks\n"
    "\n"
    "- Claims: passed\n"
    "- Wording: passed\n"
    "- Keywords: passed\n"
    "- Fresh reader: passed\n"
)
CANARY = "barred-strings-canary-abcd1234"
LIST = CANARY + "\nzebra-word\n"
UNCHECKED = "; barred: NOT CHECKED (no list configured)"
NO_RESUME = "; resume: NOT CHECKED (no Resume line in ## Checks)"
MEANS = "READY means the checks are recorded, not that the sheet may be sent.\n"


def sheet_with(**values):
    """FULL with the value of one or more default checks replaced."""
    text = FULL
    for key, value in values.items():
        name = {"claims": "Claims", "wording": "Wording", "keywords": "Keywords",
                "reader": "Fresh reader"}[key]
        text = text.replace("- %s: passed\n" % name, "- %s: %s\n" % (name, value))
    return text


def digest(data):
    return hashlib.sha256(data).hexdigest()


class Case(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = os.path.realpath(temp.name)
        self.cfg = self.path("cfg")
        self.record = self.path("record")
        os.mkdir(self.cfg)
        self.env = {"CTR_CONFIG_DIR": self.cfg}

    def path(self, *parts):
        return os.path.join(self.dir, *parts)

    def write(self, name, data):
        path = self.path(name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as handle:
            handle.write(data.encode("utf-8") if isinstance(data, str) else data)
        return path

    def configure(self):
        os.makedirs(self.record, exist_ok=True)
        self.write("cfg/config.json",
                   json.dumps({"config-version": 1, "record-folder": self.record}))

    def run_ready(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = cli.main(["ready"] + list(args), environ=self.env)
        return code, out.getvalue(), err.getvalue()

    def sheet(self, text, name="sheet.md"):
        return self.write(name, text)

    def using(self, name):
        return "using %s (from config %s)\n" % (os.path.join(self.record, name),
                                               os.path.join(self.cfg, "config.json"))

    @staticmethod
    def notes(path):
        """The note on an unchecked résumé that a sheet's verdict line ends with: none when a
        Resume line stands in its Checks section. The other notes have their own tests."""
        with open(path, encoding="utf-8-sig") as handle:
            checks = handle.read().partition("## Checks")[2]
        return "" if re.search(r"^- *Resume *:", checks, re.M | re.I) else NO_RESUME

    def ready_out(self, path, recorded=4, skipped=0, extra="", notes=None):
        notes = self.notes(path) if notes is None else notes
        return (extra + "barred: not run (no list configured)\n"
                "READY  %s: %d required checks recorded, %d skipped%s%s\n%s"
                % (path, recorded, skipped, notes, UNCHECKED, MEANS))

    def not_ready_out(self, path, problems, skips="", barred="barred: not run (no list configured)\n",
                      notes=None):
        notes = self.notes(path) if notes is None else notes
        unchecked = UNCHECKED if barred.startswith("barred: not run") else ""
        return ("".join("FAIL  %s\n" % line for line in problems) + skips + barred
                + "NOT READY  %s: %d problems%s%s\n" % (path, len(problems), notes, unchecked))

    def expect_ready(self, path, **counts):
        self.assertEqual(self.run_ready(path), (0, self.ready_out(path, **counts), ""))

    def expect_problems(self, path, problems, skips=""):
        self.assertEqual(self.run_ready(path), (1, self.not_ready_out(path, problems, skips), ""))

    def expect_cannot(self, args, reason, before=""):
        self.assertEqual(self.run_ready(*args), (2, "", before + "cannot run: %s\n" % reason))


MISSING = "%s: no result line"
TWICE = "%s: %d lines in the Checks section"
EMPTY = "%s: the value is empty or a placeholder"
SKIP = "%s: a skip needs a reason"
FAILED = "%s: the result says it failed"


class Sheet(Case):
    # Known limit: past its first word a written result is taken as written, so ``ready`` cannot
    # judge whether a check was done well or done at all (spec section 10).
    # Known limit: a failure is seen only when the first word says so (spec section 10).
    # Known limit: a ``## Checks`` line inside a code block or a comment is read like any
    # other (spec section 10).
    # Known limit: only the placeholder forms of spec section 5 are refused.
    def test_a_complete_sheet_is_ready(self):
        self.expect_ready(self.sheet(FULL))

    def test_a_missing_required_name_is_a_problem(self):
        path = self.sheet(FULL.replace("- Wording: passed\n", ""))
        self.expect_problems(path, [MISSING % "Wording"])

    def test_no_checks_section_means_every_name_is_missing(self):
        path = self.sheet("# Dana Example\n\n- Claims: passed\n")
        self.expect_problems(path, [MISSING % n for n in ready.DEFAULT_NAMES])

    def test_the_default_names(self):
        self.assertEqual(ready.DEFAULT_NAMES, ("Claims", "Wording", "Keywords", "Fresh reader"))

    def test_names_ignore_case_and_outer_space_and_a_bom_is_dropped(self):
        text = FULL.replace("- Claims: passed", "-   CLAIMS  :passed").replace(
            "- Fresh reader: passed", "- fresh Reader: passed")
        self.expect_ready(self.sheet(chr(0xFEFF) + text.replace("\n", "\r\n")))

    def test_a_bom_before_the_heading_is_dropped(self):
        path = self.sheet(chr(0xFEFF) + FULL[FULL.index("## Checks"):])
        self.expect_ready(path)

    def test_the_section_ends_at_the_next_level_one_or_two_heading(self):
        for heading in ("# Notes", "## Notes"):
            with self.subTest(heading=heading):
                path = self.sheet(FULL.replace("- Keywords: passed\n",
                                               heading + "\n- Keywords: passed\n"))
                self.expect_problems(path, [MISSING % "Keywords", MISSING % "Fresh reader"])

    def test_a_deeper_heading_does_not_end_the_section(self):
        path = self.sheet(FULL.replace("- Keywords: passed\n", "### More\n- Keywords: passed\n"))
        self.expect_ready(path)

    def test_several_sections_are_read_as_one(self):
        path = self.sheet("## Checks\n- Claims: ok\n- Wording: ok\n## Other\n- Claims: TBD\n"
                          "## Checks\n- Keywords: ok\n- Fresh reader: ok\n")
        self.expect_ready(path)

    def test_other_lines_are_ignored(self):
        path = self.sheet(FULL + "\nSome prose: TBD\n* Tone: TBD\n  - Tone: TBD\n- no colon\n"
                          "- : TBD\n")
        self.expect_ready(path)

    def test_a_name_twice_is_a_problem_required_or_not(self):
        path = self.sheet(FULL + "- claims: again\n- Extra: a\n- Extra: b\n- Extra: c\n")
        self.expect_problems(path, [TWICE % ("Claims", 2), TWICE % ("Extra", 3)])

    def test_a_name_twice_across_two_sections_is_a_problem(self):
        path = self.sheet(FULL + "## Other\n## Checks\n- Claims: again\n")
        self.expect_problems(path, [TWICE % ("Claims", 2)])

    def test_each_placeholder_form_is_a_problem(self):
        values = (".", "TBD", "tbd.", "TBD, soon", "todo", "ToDo: run it", "pending",
                  "Pending review...", "running", "running now", "?", "-", "...", "n/a", "N/A.",
                  "na", "none", "None .", "xxx", "not run", "Not run.", "not yet", "<result>",
                  "<a <b> c>", "<>", "[result]", "[see [1]]", "[]", "<result>.",
                  "tbc", "TBC.", "Tbc, soon", "??", "???", "??.", chr(0x2026))
        for value in values:
            with self.subTest(value=value):
                self.expect_problems(self.sheet(sheet_with(keywords=value)),
                                     [EMPTY % "Keywords"])
        for value, problem in (("", "the value is empty"),
                               ("   ", "the value is empty"),
                               ("not done", "the check is still incomplete"),
                               ("**Not done.**", "the check is still incomplete")):
            with self.subTest(value=value):
                self.expect_problems(self.sheet(sheet_with(keywords=value)),
                                     ["Keywords: " + problem])

    def test_values_that_only_look_like_placeholders_are_results(self):
        values = ("tbdx", "tbcx", "runningly", "no", "nonexistent", "none found",
                  "????", "--", "<a> and <b>", "[text](url)", "0",
                  "failure modes read", "failsafe checked", "did not fail", "skippedx")
        for value in values:
            with self.subTest(value=value):
                self.expect_ready(self.sheet(sheet_with(keywords=value)))

    def test_a_placeholder_on_a_name_that_is_not_required_is_a_problem(self):
        self.expect_problems(self.sheet(FULL + "- Tone: TBD\n"), [EMPTY % "Tone"])

    def test_a_skip_with_a_reason_passes_and_is_printed(self):
        path = self.sheet(sheet_with(keywords="skipped: no posting saved",
                                     reader="Skipped:  Dana Example read it last week "))
        skips = ("SKIP  Keywords: no posting saved\n"
                 "SKIP  Fresh reader: Dana Example read it last week\n")
        self.assertEqual(self.run_ready(path),
                         (0, self.ready_out(path, recorded=2, skipped=2, extra=skips), ""))

    def test_a_skip_on_a_name_that_is_not_required_is_printed_and_not_counted(self):
        path = self.sheet(FULL + "- Tone: skipped: no rules\n")
        self.assertEqual(self.run_ready(path),
                         (0, self.ready_out(path, extra="SKIP  Tone: no rules\n"), ""))

    def test_each_skip_without_a_reason_is_a_problem(self):
        for value in ("skipped", "Skipped.", "skipped:", "skipped :", "skipped: .",
                      "skipped: TBD", "skipped: n/a", "skipped: <reason>", "skipped: [why]",
                      "skipped: tbc", "skipped: ???", "skipped: " + chr(0x2026),
                      "skipped for now", "Skipped - no posting saved", "SKIPPED, no posting",
                      "skipped (no posting)", "skipped for now: no posting"):
            with self.subTest(value=value):
                self.expect_problems(self.sheet(sheet_with(claims=value)), [SKIP % "Claims"])

    def test_a_result_whose_first_word_says_it_failed_is_a_problem(self):
        for value in ("fail", "Failed.", "FAILS", "fail (exit 1, 1 sentence not approved)",
                      "failed: two lines", "fails, see notes"):
            with self.subTest(value=value):
                self.expect_problems(self.sheet(sheet_with(claims=value)), [FAILED % "Claims"])

    def test_a_failed_result_on_a_name_that_is_not_required_is_a_problem(self):
        self.expect_problems(self.sheet(FULL + "- Tone: failed\n"), [FAILED % "Tone"])

    def test_a_half_written_sheet_is_not_ready(self):
        path = self.sheet(sheet_with(claims="fail (exit 1, 1 sentence not approved)",
                                     wording="skipped for now", keywords="TBC",
                                     reader=chr(0x2026)))
        self.expect_problems(path, [FAILED % "Claims", SKIP % "Wording", EMPTY % "Keywords",
                                    EMPTY % "Fresh reader"])

    def test_passing_skips_are_printed_when_not_ready(self):
        path = self.sheet(sheet_with(claims="skipped: no list yet", wording="TBD"))
        self.expect_problems(path, [EMPTY % "Wording"], skips="SKIP  Claims: no list yet\n")

    def test_values_are_not_printed_and_labels_are_escaped(self):
        path = self.sheet(FULL + "- To\tne: TBD secret-value\n", name="a\tsheet.md")
        shown = path.replace("\t", "\\t")
        self.assertEqual(self.run_ready(path),
                         (1, self.not_ready_out(shown, [EMPTY % "To\\tne"], notes=NO_RESUME), ""))

    def test_nothing_is_written(self):
        path = self.sheet(FULL)
        self.configure()
        before = self.listing()
        self.run_ready(path)
        self.assertEqual(self.listing(), before)

    def listing(self):
        found = []
        for folder, dirs, names in os.walk(self.dir):
            for name in dirs + names:
                full = os.path.join(folder, name)
                found.append((full, os.stat(full).st_mtime_ns))
        return sorted(found)


class Paths(Case):
    NOT_FILE = "%s: not an existing regular file"
    OLD = "%s: the file is in a superseded location"
    SUMS = "%s: SHA256SUMS beside the file does not list it with its current sha256"

    def with_line(self, line):
        return self.sheet(FULL + line + "\n")

    def test_a_relative_an_absolute_and_a_home_path_pass(self):
        self.write("out/resume.txt", "Dana Example")
        self.write("letter.txt", "Dana Example")
        self.expect_ready(self.with_line("- Resume: out/resume.txt\n- Attachment: letter.txt"))
        self.expect_ready(self.with_line("- Resume: " + self.path("out/resume.txt")))
        with mock.patch("os.path.expanduser",
                        lambda value: value.replace("~", self.path("out"), 1)):
            self.expect_ready(self.with_line("- Resume: ~/resume.txt"))

    def test_a_relative_path_is_against_the_sheets_folder_not_the_current_one(self):
        self.write("job/resume.txt", "Dana Example")
        self.expect_ready(self.sheet(FULL + "- Resume: resume.txt\n", name="job/sheet.md"))

    def test_a_path_that_is_not_a_regular_file_is_a_problem(self):
        os.mkdir(self.path("folder"))
        os.symlink(self.path("gone"), self.path("dangling"))
        for value in ("absent.pdf", "folder", "dangling"):
            for label in ("Resume", "Attachment"):
                with self.subTest(label=label, value=value):
                    self.expect_problems(self.with_line("- %s: %s" % (label, value)),
                                         [self.NOT_FILE % label])

    def test_a_path_is_not_read_as_a_result_or_a_skip(self):
        self.write("failed draft.txt", "Dana Example")
        self.write("skipped pages.txt", "Dana Example")
        self.expect_ready(self.with_line("- Resume: failed draft.txt\n"
                                         "- Attachment: skipped pages.txt"))

    def test_an_empty_or_placeholder_path_is_one_problem(self):
        for line, label in (("- Resume:", "Resume"), ("- Attachment: TBD", "Attachment")):
            with self.subTest(line=line):
                self.expect_problems(self.with_line(line), [EMPTY % label])

    def test_two_resume_lines_are_a_problem(self):
        self.write("resume.txt", "Dana Example")
        self.expect_problems(self.with_line("- Resume: resume.txt\n- resume: resume.txt"),
                             [TWICE % ("Resume", 2)])

    def test_superseded_in_any_component_ignoring_case_is_a_problem(self):
        for name in ("superseded/resume.txt", "SuperSeded-2026/resume.txt",
                     "x/resume-SUPERSEDED.txt"):
            with self.subTest(name=name):
                self.write(name, "Dana Example")
                self.expect_problems(self.with_line("- Resume: " + name), [self.OLD % "Resume"])

    def test_a_link_into_a_superseded_folder_is_a_problem(self):
        self.write("superseded/resume.txt", "Dana Example")
        os.symlink(self.path("superseded", "resume.txt"), self.path("current.txt"))
        self.expect_problems(self.with_line("- Resume: current.txt"), [self.OLD % "Resume"])

    def test_sha256sums_listing_the_current_hash_passes_in_both_forms(self):
        self.write("out/resume.txt", "Dana Example")
        good = digest(b"Dana Example")
        for text in ("%s  resume.txt\n" % good, "%s *resume.txt\n" % good,
                     "\n%s  other.txt\n%s  resume.txt\r\n\n" % ("0" * 64, good.upper())):
            with self.subTest(text=text[:20]):
                self.write("out/SHA256SUMS", text)
                self.expect_ready(self.with_line("- Resume: out/resume.txt"))

    def test_sha256sums_that_does_not_list_the_current_hash_is_a_problem(self):
        self.write("out/resume.txt", "Dana Example")
        good = digest(b"Dana Example")
        for text in ("", "%s  resume.txt\n" % digest(b"older"), "%s  other.txt\n" % good,
                     "%s  Resume.txt\n" % good, "%s  ./resume.txt\n" % good):
            with self.subTest(text=text[-20:]):
                self.write("out/SHA256SUMS", text)
                self.expect_problems(self.with_line("- Resume: out/resume.txt"),
                                     [self.SUMS % "Resume"])

    def test_sha256sums_beside_the_link_and_beside_its_target_are_both_read(self):
        self.write("build/resume.txt", "Dana Example")
        os.makedirs(self.path("out"))
        os.symlink(self.path("build", "resume.txt"), self.path("out", "current.txt"))
        good = digest(b"Dana Example")
        line = "- Resume: out/current.txt"
        for folder, name in (("out", "current.txt"), ("build", "resume.txt")):
            with self.subTest(folder=folder):
                sums = self.write(folder + "/SHA256SUMS", "%s  %s\n" % ("0" * 64, name))
                self.expect_problems(self.with_line(line), [self.SUMS % "Resume"])
                self.write(folder + "/SHA256SUMS", "%s  %s\n" % (good, name))
                self.expect_ready(self.with_line(line))
                os.remove(sums)

    def test_a_malformed_sha256sums_cannot_be_judged(self):
        self.write("out/resume.txt", "Dana Example")
        good = digest(b"Dana Example")
        reason = "ready: SHA256SUMS beside the Resume file is unreadable or malformed"
        for data in (b"not a sum line\n", (good + " resume.txt\n").encode(),
                     (good[:-1] + "  resume.txt\n").encode(), b"\xff\xfe\n",
                     (good + "  resume.txt\nbroken\n").encode()):
            with self.subTest(data=data[-20:]):
                self.write("out/SHA256SUMS", data)
                self.expect_cannot([self.with_line("- Resume: out/resume.txt")], reason)

    def test_a_sha256sums_that_is_a_folder_cannot_be_judged(self):
        self.write("out/resume.txt", "Dana Example")
        os.mkdir(self.path("out", "SHA256SUMS"))
        self.expect_cannot([self.with_line("- Attachment: out/resume.txt")],
                           "ready: SHA256SUMS beside the Attachment file is unreadable or "
                           "malformed")


class Names(Case):
    def checks(self, data):
        self.configure()
        return self.write("record/ready-checks.txt", data)

    def test_the_file_replaces_the_default_names(self):
        self.checks("# my checks\n\n  Tone  \nClaims\ntone\n")
        path = self.sheet("## Checks\n- tone: ok\n- Claims: ok\n")
        self.assertEqual(self.run_ready(path), (0, self.ready_out(path, recorded=2),
                                                self.using("ready-checks.txt")))

    def test_a_name_from_the_file_that_is_missing_is_a_problem(self):
        self.checks(chr(0xFEFF) + "Tone\n")
        path = self.sheet(FULL)
        self.assertEqual(self.run_ready(path),
                         (1, self.not_ready_out(path, [MISSING % "Tone"]),
                          self.using("ready-checks.txt")))

    def test_a_record_folder_without_the_file_keeps_the_default(self):
        self.configure()
        self.expect_ready(self.sheet(FULL))

    def test_a_file_that_cannot_give_names_cannot_be_judged(self):
        path = self.sheet(FULL)
        for data, reason in ((b"", "ready: ready-checks.txt names no check"),
                             (b"# only a comment\n\n", "ready: ready-checks.txt names no check"),
                             (b"\xff\n", "ready: ready-checks.txt is not UTF-8"),
                             (b"Claims\nresume\n",
                              "ready: ready-checks.txt may not name Resume or Attachment"),
                             (b"Attachment\n",
                              "ready: ready-checks.txt may not name Resume or Attachment")):
            with self.subTest(data=data):
                self.checks(data)
                self.expect_cannot([path], reason, before=self.using("ready-checks.txt"))

    def test_a_names_file_that_is_a_folder_or_dangling_cannot_be_judged(self):
        self.configure()
        path = self.sheet(FULL)
        held = os.path.join(self.record, "ready-checks.txt")
        for make, remove in ((os.mkdir, os.rmdir),
                             (lambda p: os.symlink(self.path("gone"), p), os.remove)):
            make(held)
            self.expect_cannot([path], "ready: cannot read ready-checks.txt",
                               before=self.using("ready-checks.txt"))
            remove(held)

    def test_a_config_that_is_not_usable_cannot_be_judged(self):
        self.write("cfg/config.json", "not json")
        self.expect_cannot([self.sheet(FULL)],
                           "the track-record config is not usable (cannot read config); run "
                           "track-record setup --folder <folder>")

    def test_a_record_folder_that_is_missing_cannot_be_judged(self):
        self.configure()
        os.rmdir(self.record)
        self.expect_cannot([self.sheet(FULL)],
                           "the track-record config is not usable (the record folder is "
                           "missing); run track-record setup --folder <folder>")


class Barred(Case):
    def barred_list(self, text=LIST):
        return self.write("list.txt", text)

    def use_env_list(self, text=LIST):
        self.env["BARRED_STRINGS_PATH"] = self.barred_list(text)

    def ok_line(self, path):
        with open(path, encoding="utf-8") as handle:
            length = len(re.sub(r"\s+", " ", handle.read()))
        return "OK    %s: 0 of 2 entries (control found; %d chars)\n" % (path, length)

    def test_a_configured_clean_list_is_run_over_the_sheet_and_the_files(self):
        self.use_env_list()
        resume = self.write("resume.txt", "Dana Example")
        letter = self.write("letter.txt", "Dear Dana Example")
        path = self.sheet(FULL + "- Resume: resume.txt\n- Attachment: letter.txt\n")
        out = (self.ok_line(path) + self.ok_line(resume) + self.ok_line(letter)
               + "READY  %s: 4 required checks recorded, 0 skipped\n" % path + MEANS)
        self.assertEqual(self.run_ready("--control", "Dana Example", path), (0, out, ""))

    def test_the_second_control_counts_and_the_equals_form_is_taken(self):
        self.use_env_list()
        path = self.sheet(FULL)
        out = (self.ok_line(path) + "READY  %s: 4 required checks recorded, 0 skipped%s\n"
               % (path, NO_RESUME) + MEANS)
        self.assertEqual(self.run_ready("--control=absent text", path, "--control", "Dana"),
                         (0, out, ""))

    def test_wording_found_is_a_problem(self):
        self.use_env_list()
        self.write("resume.txt", "Dana Example\nzebra-word\n")
        path = self.sheet(FULL + "- Resume: resume.txt\n")
        resume = self.path("resume.txt")
        barred = (self.ok_line(path) + "FAIL  %s: 1 entries\n%s:2: entry #2 (1 x)\n"
                  % (resume, resume))
        self.assertEqual(
            self.run_ready("--control", "Dana", path),
            (1, self.not_ready_out(path, ["barred: wording from your list was found"],
                                   barred=barred), ""))

    def test_the_barred_scan_uses_the_bytes_that_matched_the_manifest(self):
        self.use_env_list()
        original = b"Dana Example\nzebra-word\n"
        resume = self.write("resume.txt", original)
        self.write("SHA256SUMS", digest(original) + "  resume.txt\n")
        path = self.sheet(FULL + "- Resume: resume.txt\n")
        hash_bytes = hashlib.sha256

        def replace_attachment(data):
            self.write("resume.txt", "Dana Example")
            return hash_bytes(data)

        with mock.patch.object(ready.hashlib, "sha256", side_effect=replace_attachment) as sha:
            code, out, err = self.run_ready("--control", "Dana", path)
        sha.assert_called_once_with(original)
        self.assertEqual((code, err), (1, ""))
        self.assertIn("barred: wording from your list was found", out)
        self.assertIn(resume + ":2: entry #2", out)

    @unittest.skipUnless(hasattr(os, "mkfifo") and hasattr(signal, "SIGALRM"),
                         "requires POSIX FIFOs and alarms")
    def test_a_record_folder_fifo_list_cannot_be_read(self):
        self.configure()
        os.mkfifo(self.path("record", "barred-list.txt"))

        def timed_out(_signum, _frame):
            raise TimeoutError("ready blocked opening a FIFO list")

        previous = signal.signal(signal.SIGALRM, timed_out)
        try:
            signal.alarm(2)
            self.expect_cannot(["--control", "Dana", self.sheet(FULL)],
                               "the list file cannot be read",
                               self.using("barred-list.txt"))
        finally:
            signal.alarm(0)
            signal.signal(signal.SIGALRM, previous)

    def test_the_record_folder_list_is_used_and_announced(self):
        self.configure()
        self.write("record/barred-list.txt", LIST)
        path = self.sheet(FULL)
        out = (self.ok_line(path) + "READY  %s: 4 required checks recorded, 0 skipped%s\n"
               % (path, NO_RESUME) + MEANS)
        self.assertEqual(self.run_ready("--control", "Dana", path),
                         (0, out, self.using("barred-list.txt")))

    def test_the_variable_wins_over_the_record_folder(self):
        self.configure()
        self.write("record/barred-list.txt", CANARY + "\nDana\n")
        self.use_env_list()
        path = self.sheet(FULL)
        out = (self.ok_line(path) + "READY  %s: 4 required checks recorded, 0 skipped%s\n"
               % (path, NO_RESUME) + MEANS)
        self.assertEqual(self.run_ready("--control", "Dana", path), (0, out, ""))

    def test_an_empty_variable_and_no_record_list_is_not_configured(self):
        self.env["BARRED_STRINGS_PATH"] = ""
        self.configure()
        self.expect_ready(self.sheet(FULL))

    def test_not_configured_ignores_a_control(self):
        path = self.sheet(FULL)
        self.assertEqual(self.run_ready("--control", "absent", path),
                         (0, self.ready_out(path), ""))

    def test_a_configured_list_with_no_control_cannot_be_judged(self):
        self.use_env_list()
        self.expect_cannot([self.sheet(FULL)], "no --control given")

    def test_a_record_folder_list_with_no_control_cannot_be_judged(self):
        self.configure()
        self.write("record/barred-list.txt", LIST)
        self.expect_cannot([self.sheet(FULL)], "no --control given",
                           before=self.using("barred-list.txt"))

    def test_a_list_that_cannot_be_read_cannot_be_judged(self):
        self.env["BARRED_STRINGS_PATH"] = self.path("absent-list")
        self.expect_cannot(["--control", "Dana", self.sheet(FULL)],
                           "the list file cannot be read")

    def test_a_dangling_record_folder_list_cannot_be_judged(self):
        self.configure()
        os.symlink(self.path("gone"), os.path.join(self.record, "barred-list.txt"))
        self.expect_cannot(["--control", "Dana", self.sheet(FULL)],
                           "the list file cannot be read",
                           before=self.using("barred-list.txt"))

    def test_a_file_the_barred_check_cannot_vouch_for_cannot_be_judged(self):
        self.use_env_list()
        resume = self.write("resume.txt", "someone else")
        path = self.sheet(FULL + "- Resume: resume.txt\n")
        self.expect_cannot(["--control", "Dana", path],
                           "barred: DEAD  %s: control not found" % resume)

    def test_a_missing_file_is_a_problem_and_is_not_handed_to_the_barred_check(self):
        self.use_env_list()
        path = self.sheet(FULL + "- Resume: absent.txt\n")
        self.assertEqual(
            self.run_ready("--control", "Dana", path),
            (1, self.not_ready_out(path, ["Resume: not an existing regular file"],
                                   barred=self.ok_line(path)), ""))


class CannotJudge(Case):
    def test_control_does_not_consume_an_option_or_separator(self):
        path = self.sheet(FULL)
        self.expect_cannot(["--control", "--bogus", path], "unknown option --bogus")
        self.expect_cannot(["--control", "--", path], "--control needs a value")
        for args in (["--control=-x", path], ["--control", "-", path]):
            self.assertEqual(self.run_ready(*args), (0, self.ready_out(path), ""))

    def test_a_missing_sheet(self):
        path = self.path("absent.md")
        self.expect_cannot([path], "ready: cannot read the sheet: " + path)

    def test_a_sheet_that_is_a_folder(self):
        self.expect_cannot([self.dir], "ready: cannot read the sheet: " + self.dir)

    def test_a_sheet_that_is_not_utf_8(self):
        path = self.write("sheet.md", b"## Checks\n\xff\n")
        self.expect_cannot([path], "ready: the sheet is not UTF-8: " + path)

    def test_option_problems(self):
        for args, reason in (
                ([], "ready needs a SHEET file"),
                (["--control", "x"], "ready needs a SHEET file"),
                (["a.md", "b.md"], "ready takes one SHEET file, not several"),
                (["--bogus", "a.md"], "unknown option --bogus"),
                (["--list=x", "a.md"], "unknown option --list"),
                (["a.md", "--control"], "--control needs a value"),
                (["--control", "--control", "a.md"], "--control needs a value")):
            with self.subTest(args=args):
                self.expect_cannot(args, reason)

    def test_a_dash_dash_ends_the_options(self):
        self.expect_cannot(["--", "--bogus"], "ready: cannot read the sheet: --bogus")

    def test_an_unexpected_error_is_2(self):
        with mock.patch.object(ready, "_read_sheet", side_effect=RuntimeError("boom")):
            self.expect_cannot([self.sheet(FULL)], "ready: internal error")

    def test_an_interrupt_is_2(self):
        with mock.patch.object(ready, "_read_sheet", side_effect=KeyboardInterrupt):
            self.expect_cannot([self.sheet(FULL)], "ready: interrupted")


NOT_A_PASS = "Fresh reader: the result is inconclusive or a preview, not a pass"


class FreshReaderNotAPass(Case):
    """Draft revision 2 of docs/specs/ready.md: a Fresh reader result whose first word is
    inconclusive or preview is not a pass."""

    # Known limit: only the first word is read, so `pass (exit 0, panel INCONCLUSIVE)`,
    # `previewed` and `previews` still pass (draft revision 2, R2.5).
    # Known limit: a skip's reason is not read, so `skipped: preview only` passes as a skip.
    def test_an_inconclusive_or_preview_result_is_not_ready(self):
        for value in ("INCONCLUSIVE", "inconclusive", "Inconclusive.", "**INCONCLUSIVE**",
                      "`inconclusive`", "inconclusive (exit 0, panel INCONCLUSIVE)",
                      "INCONCLUSIVE: 2 reads left out", "preview", "PREVIEW", "_preview_",
                      "Preview (no reads made)", "preview: 4 probes, spend 8",
                      "  preview  "):
            with self.subTest(value=value):
                self.expect_problems(self.sheet(sheet_with(reader=value)), [NOT_A_PASS])

    def test_the_name_is_matched_ignoring_case_and_spaces(self):
        path = self.sheet(FULL.replace("- Fresh reader: passed\n",
                                       "-  fresh READER : INCONCLUSIVE\n"))
        self.expect_problems(path, ["fresh READER: the result is inconclusive or a preview, "
                                    "not a pass"])

    def test_the_line_counts_when_ready_checks_txt_does_not_require_it(self):
        self.configure()
        self.write("record/ready-checks.txt", "Claims\n")
        path = self.sheet("## Checks\n- Claims: passed\n- Fresh reader: preview\n")
        self.assertEqual(self.run_ready(path),
                         (1, self.not_ready_out(path, [NOT_A_PASS]),
                          self.using("ready-checks.txt")))

    def test_other_lines_are_not_read_for_these_words(self):
        path = self.sheet(sheet_with(claims="inconclusive at first, then passed",
                                     wording="preview read aloud, two lines changed"))
        self.expect_ready(path)

    def test_the_values_that_passed_before_still_pass(self):
        for value in ("passed", "pass", "PASS", "ok",
                      "pass (exit 0, panel PASS, recruiter and hiring-manager lenses)",
                      "pass (exit 0, panel INCONCLUSIVE)", "previewed", "previews",
                      "exit 0, panel INCONCLUSIVE"):
            with self.subTest(value=value):
                self.expect_ready(self.sheet(sheet_with(reader=value)))

    def test_a_skip_whose_reason_says_preview_still_passes_as_a_skip(self):
        for reason in ("preview only", "INCONCLUSIVE"):
            with self.subTest(reason=reason):
                path = self.sheet(sheet_with(reader="skipped: " + reason))
                self.expect_ready(path, recorded=3, skipped=1,
                                  extra="SKIP  Fresh reader: %s\n" % reason)

    def test_a_failure_word_is_still_reported_as_a_failure(self):
        self.expect_problems(self.sheet(sheet_with(reader="failed, panel INCONCLUSIVE")),
                             [FAILED % "Fresh reader"])

    def test_the_value_is_not_printed(self):
        code, out, err = self.run_ready(self.sheet(sheet_with(reader="INCONCLUSIVE-zebra")))
        self.assertEqual((code, "zebra" in out, err), (1, False, ""))


class Help(Case):
    def test_help_is_fixed_text_and_reads_no_config(self):
        self.write("cfg/config.json", "not json")
        for args in (["-h"], ["--help"], ["--control", "-h"], ["--bogus", "--help"]):
            with self.subTest(args=args):
                self.assertEqual(self.run_ready(*args), (0, cli._READY_HELP, ""))
        self.assertTrue(cli._READY_HELP.startswith(
            "usage: track-record ready [--control TEXT]... SHEET.md\n"))
        self.assertIn("cannot judge whether a check was done well", cli._READY_HELP)

    def test_the_documents_say_what_it_cannot_judge(self):
        for name in ("docs/specs/ready.md", "docs/guides/ready.md"):
            with self.subTest(name=name):
                with open(os.path.join(ROOT, name), encoding="utf-8") as handle:
                    text = handle.read()
                self.assertIn("cannot judge whether a check was done well", text)

    def test_the_top_level_help_names_ready_once_between_parse_and_setup(self):
        out = io.StringIO()
        with redirect_stdout(out), self.assertRaises(SystemExit):
            cli.main(["--help"], environ=self.env)
        words = out.getvalue().split()
        self.assertEqual(words.count("ready"), 1)
        self.assertLess(words.index("parse"), words.index("ready"))
        self.assertLess(words.index("ready"), words.index("setup"))



class VerdictNotes(Case):
    """Draft revision 3: the verdict line says what the sheet holds that ready does not judge.
    No note changes a verdict or an exit status."""

    def test_a_sheet_with_no_resume_line_says_the_resume_was_not_checked(self):
        path = self.sheet(FULL)
        self.assertEqual(self.run_ready(path), (0, (
            "barred: not run (no list configured)\n"
            "READY  %s: 4 required checks recorded, 0 skipped; resume: NOT CHECKED (no Resume "
            "line in ## Checks); barred: NOT CHECKED (no list configured)\n" % path) + MEANS, ""))

    def test_a_resume_line_outside_the_section_leaves_the_resume_unchecked(self):
        self.write("resume.txt", "Dana Example")
        path = self.sheet("- Resume: resume.txt\n" + FULL)
        code, out, _err = self.run_ready(path)
        self.assertEqual(code, 1)
        self.assertIn("NOT READY  %s: 1 problems; resume: NOT CHECKED" % path, out)

    def test_a_resume_line_in_the_section_adds_no_note(self):
        self.write("resume.txt", "Dana Example")
        path = self.sheet(FULL + "- Resume: resume.txt\n")
        code, out, _err = self.run_ready(path)
        self.assertEqual(code, 0)
        self.assertNotIn("resume: NOT CHECKED", out)

    def test_a_status_that_says_not_sent_is_said(self):
        for line in ("Status: NOT SENT", "Status: not sent yet", "**Status:** Not sent.",
                     "- Status: NOT SENT"):
            with self.subTest(line=line):
                path = self.sheet(line + "\n" + FULL)
                self.assertEqual(self.run_ready(path), (0, self.ready_out(
                    path, notes=NO_RESUME + "; status: NOT SENT"), ""))

    def test_another_status_adds_no_note(self):
        for line in ("Status: sent 2026-12-14", "Status: ready", "Status:"):
            with self.subTest(line=line):
                path = self.sheet(line + "\n" + FULL)
                self.assertEqual(self.run_ready(path), (0, self.ready_out(path), ""))

    def test_hold_lines_are_counted_on_the_verdict_line(self):
        path = self.sheet("- Hold: the reference has not answered\n" + FULL
                          + "- Hold: the posting may close\n")
        self.assertEqual(self.run_ready(path), (0, self.ready_out(
            path, notes=NO_RESUME + "; on hold (2 Hold lines)"), ""))
        path = self.sheet(FULL + "- **Hold**: the reference has not answered\n")
        self.assertEqual(self.run_ready(path), (0, self.ready_out(
            path, notes=NO_RESUME + "; on hold (1 Hold line)"), ""))

    def test_the_notes_ride_on_a_not_ready_line_too(self):
        path = self.sheet("Status: NOT SENT\n" + sheet_with(claims="TBD") + "- Hold: wait\n")
        self.assertEqual(self.run_ready(path), (1, self.not_ready_out(
            path, [EMPTY % "Claims"],
            notes=NO_RESUME + "; status: NOT SENT; on hold (1 Hold line)"), ""))

    def test_the_notes_end_the_line_when_a_barred_list_runs(self):
        self.env["BARRED_STRINGS_PATH"] = self.write("barred.txt", LIST)
        path = self.sheet("Status: NOT SENT\n" + FULL)
        code, out, _err = self.run_ready("--control", "Dana", path)
        self.assertEqual(code, 0, out)
        self.assertIn("0 skipped; resume: NOT CHECKED (no Resume line in ## Checks); status: "
                      "NOT SENT\n" + MEANS, out)

if __name__ == "__main__":
    unittest.main()
