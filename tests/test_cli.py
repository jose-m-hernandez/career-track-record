"""Tests for the track-record command line. All data here is invented.

Every run calls the command line in this process (tests/support/cli.py), from the repository
root, except the runs whose standard output is a broken pipe, which need a real process.
"""

import os
import re
import shlex
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from career_track_record import cli, posting_file  # noqa: E402
from tests.support.cli import run_cli  # noqa: E402
from tests.support.workspace import Workspace  # noqa: E402
from tests.test_ab import Setup, items, reword, SIX, PREFER_GLANCE, TWO  # noqa: E402

K = os.path.join("tests", "fixtures", "keywords")
T1 = os.path.join(K, "terms-t1.tsv")

TABLE_11_1 = (
    "| family | postings | % | hits | top variants |\n"
    "|---|---|---|---|---|\n"
    "| agents | 3/3 | 100% | 3 | `agents` (3) |\n"
    "| evals | 2/3 | 67% | 2 | `evals` (2) |\n"
    "| python | 2/3 | 67% | 2 | `python` (2) |\n"
    "| field-notes | 1/3 | 33% | 1 | `field notes` (1) |\n"
    "| knowledge-graph | 1/3 | 33% | 1 | `knowledge graph` (1) |\n"
)
REPORT_11_4 = (
    "| family | demand | copy.txt | gap |\n"
    "|---|---|---|---|\n"
    "| agents | 3/3 (100%) | 1 |  |\n"
    "| evals | 2/3 (67%) | 1 |  |\n"
    "| python | 2/3 (67%) | 0 | GAP |\n"
    "| field-notes (chosen) | 1/3 (33%) | 0 | GAP |\n"
    "| knowledge-graph | 1/3 (33%) | 0 | GAP |\n"
    "\n"
    "Keywords: python (67% of postings, 0 in copy); field-notes (33% of postings, 0 in copy); "
    "knowledge-graph (33% of postings, 0 in copy)\n"
    "\n"
    "Patterns searched:\n"
    "agents: `agents`\n"
    "evals: `evals`\n"
    "python: `python`\n"
    "field-notes (chosen): `field notes`\n"
    "knowledge-graph: `knowledge graph`\n"
)


def run(*args):
    """Run the command line in this process from the repository root; (code, out, err)."""
    return run_cli(args, cwd=ROOT)


# Other test modules import track, and ci/hygiene.py lists it as a helper that copies the
# environment, so it stays as it was: a real process. This module's own runs use run().
def track(*args):
    env = dict(os.environ, PYTHONPATH="src", PYTHONDONTWRITEBYTECODE="1")
    with open(os.devnull, "rb") as devnull:
        proc = subprocess.run(
            [sys.executable, "-m", "career_track_record"] + list(args),
            cwd=ROOT, env=env, stdin=devnull, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE)
    return proc.returncode, proc.stdout.decode("utf-8"), proc.stderr.decode("utf-8")


class CliBase(unittest.TestCase):
    def setUp(self):
        workspace = Workspace().__enter__()
        self.addCleanup(workspace.__exit__, None, None, None)
        self.tmp = str(workspace.root)

    def path(self, *parts):
        return os.path.join(self.tmp, *parts)

    def assertCannotRun(self, args, *needles):
        code, out, err = run(*args)
        self.assertEqual(code, 2, (out, err))
        self.assertEqual(out, "")
        self.assertEqual(err.count("\n"), 1, err)
        self.assertTrue(err.endswith("\n"))
        for needle in needles:
            self.assertIn(needle, err)
        return err


class DemandCli(CliBase):
    def test_11_1_shape(self):
        code, out, err = run("keywords", "demand", "--postings",
                               os.path.join(K, "postings-p1"), "--terms", T1)
        self.assertEqual((code, err), (0, ""))
        heading, blank, rest = out.split("\n", 2)
        self.assertRegex(heading, r"^# Demand, \d{4}-\d{2}-\d{2} \(3 postings\)$")
        self.assertEqual(blank, "")
        self.assertEqual(rest, TABLE_11_1 + "\n")

    def test_out_file_has_one_final_line_feed(self):
        target = self.path("demand.md")
        code, out, err = run("keywords", "demand", "--postings",
                               os.path.join(K, "postings-p1"), "--terms", T1,
                               "--out", target)
        self.assertEqual((code, err), (0, ""))
        with open(target, "rb") as handle:
            written = handle.read().decode("utf-8")
        self.assertEqual(written, out[:-1])
        self.assertTrue(written.endswith("|\n"))
        self.assertFalse(written.endswith("\n\n"))
        self.assertTrue(out.endswith("|\n\n"))

    def test_out_is_not_written_when_it_cannot_run(self):
        target = self.path("demand.md")
        empty = self.path("empty")
        os.makedirs(empty)
        self.assertCannotRun(["keywords", "demand", "--postings", empty, "--terms", T1,
                              "--out", target])
        self.assertFalse(os.path.exists(target))


class CoverageCli(CliBase):
    def test_11_2(self):
        code, out, err = run("keywords", "coverage", "--terms", T1,
                               os.path.join(K, "copy.txt"), os.path.join(K, "copy2.ts"))
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(out, (
            "| family | copy.txt | copy2.ts |\n"
            "|---|---|---|\n"
            "| agents | 1 | 0 |\n"
            "| evals | 1 | 0 |\n"
            "| python | 0 | 1 |\n"
            "| knowledge-graph | 0 | 0 |\n"
            "| field-notes | 0 | 0 |\n"))

    def test_11_3_keep_notes(self):
        code, out, err = run("keywords", "coverage", "--terms", T1, "--keep-notes",
                               os.path.join(K, "copy2.ts"))
        self.assertEqual((code, err), (0, ""))
        rows = [line.split(" | ") for line in out.strip().split("\n")[2:]]
        got = {r[0].lstrip("| "): r[1].rstrip(" |") for r in rows}
        self.assertEqual(got, {"agents": "0", "evals": "0", "python": "2",
                               "knowledge-graph": "1", "field-notes": "1"})

    def test_case_6_missing_copy(self):
        self.assertCannotRun(["keywords", "coverage", "--terms", T1,
                              os.path.join(K, "copy.txt"), self.path("missing.txt")],
                             "missing.txt")

    def test_collision_suffix_on_the_command_line(self):
        for sub in ("one", "two"):
            os.makedirs(self.path(sub))
            with open(self.path(sub, "x.txt"), "w", encoding="utf-8") as handle:
                handle.write("I build agents.\n")
        code, out, err = run("keywords", "coverage", "--terms", T1,
                               self.path("one", "x.txt"), self.path("two", "x.txt"))
        self.assertEqual((code, err), (0, ""))
        self.assertTrue(out.startswith("| family | one/x.txt | two/x.txt |\n"), out)


class ReportCli(CliBase):
    def test_11_4(self):
        code, out, err = run("keywords", "report", "--postings",
                               os.path.join(K, "postings-p1"), "--terms", T1,
                               "--copy", os.path.join(K, "copy.txt"))
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(out, REPORT_11_4)

    def test_11_5(self):
        code, out, err = run("keywords", "report", "--postings",
                               os.path.join(K, "postings-p1"), "--terms", T1,
                               "--copy", os.path.join(K, "copy.txt"),
                               os.path.join(K, "copy2.ts"))
        self.assertEqual((code, err), (0, ""))
        self.assertTrue(out.endswith(
            "Keywords: field-notes (33% of postings, 0 in copy); "
            "knowledge-graph (33% of postings, 0 in copy)\n"
            "\n"
            "Patterns searched:\n"
            "agents: `agents`\n"
            "evals: `evals`\n"
            "python: `python`\n"
            "field-notes (chosen): `field notes`\n"
            "knowledge-graph: `knowledge graph`\n"))

    def test_11_6_edges(self):
        for folder, summary in (("postings-e10", "Keywords: python (30% of postings, 0 in copy)"),
                                ("postings-e7", "Keywords: none"),
                                ("postings-e8", "Keywords: none")):
            code, out, err = run("keywords", "report", "--postings",
                                   os.path.join(K, folder), "--terms", T1,
                                   "--copy", os.path.join(K, "copy4.txt"))
            self.assertEqual((code, err), (0, ""), folder)
            self.assertTrue(out.endswith(
                "\n\n" + summary + "\n\nPatterns searched:\n"
                "agents: `agents`\npython: `python`\nevals: `evals`\n"
                "field-notes (chosen): `field notes`\nknowledge-graph: `knowledge graph`\n"), (folder, out))

    def test_11_9(self):
        code, out, err = run("keywords", "report", "--postings",
                               os.path.join(K, "postings-p1-ab"), "--terms", T1,
                               "--copy", os.path.join(K, "copy3.txt"))
        self.assertEqual((code, err), (0, ""))
        self.assertIn("| field-notes (chosen) | 0/2 (0%) | 1 |  |\n", out)
        # The summary is the last line before the appended patterns block.
        summary = out.split("Patterns searched:")[0].strip().split("\n")[-1]
        self.assertIn("python", summary)
        self.assertNotIn("field-notes", summary)

    def test_keep_notes_flag(self):
        code, out, err = run("keywords", "report", "--postings",
                               os.path.join(K, "postings-p1"), "--terms", T1,
                               "--keep-notes", "--copy", os.path.join(K, "copy2.ts"))
        self.assertEqual((code, err), (0, ""))
        self.assertIn("| python | 2/3 (67%) | 2 |  |\n", out)


class CannotRunCli(CliBase):
    def terms_args(self):
        return ["--terms", T1]

    def test_case_1_empty_folder(self):
        empty = self.path("empty")
        os.makedirs(empty)
        self.assertCannotRun(["keywords", "demand", "--postings", empty] + self.terms_args(),
                             ".txt")
        self.assertCannotRun(["keywords", "report", "--postings", empty, "--terms", T1,
                              "--copy", os.path.join(K, "copy.txt")], ".txt")

    def test_case_2_wrong_key(self):
        folder = self.path("p")
        os.makedirs(folder)
        with open(os.path.join(K, "postings-p1", "2026-01-15-example-b.txt"),
                  encoding="utf-8") as handle:
            text = handle.read()
        with open(os.path.join(folder, "b.txt"), "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text.replace("http_status", "status"))
        self.assertCannotRun(["keywords", "demand", "--postings", folder, "--terms", T1],
                             "header")

    def test_case_3_hash_fails(self):
        folder = self.path("p")
        os.makedirs(folder)
        with open(os.path.join(K, "postings-p1", "2026-01-15-example-a.txt"),
                  encoding="utf-8") as handle:
            text = handle.read()
        with open(os.path.join(folder, "a.txt"), "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text.replace("a plus.", "a must."))
        self.assertCannotRun(["keywords", "report", "--postings", folder, "--terms", T1,
                              "--copy", os.path.join(K, "copy.txt")], "sha256")

    def test_case_4_must_find_has_zero_demand(self):
        err = self.assertCannotRun(["keywords", "report", "--postings",
                                    os.path.join(K, "postings-d"), "--terms", T1,
                                    "--copy", os.path.join(K, "copy.txt")], "must-find")
        self.assertNotIn("Traceback", err)
        self.assertCannotRun(["keywords", "demand", "--postings",
                              os.path.join(K, "postings-d"), "--terms", T1], "must-find")

    def test_case_4_no_must_find_family(self):
        terms = self.path("terms.tsv")
        with open(terms, "w", encoding="utf-8", newline="\n") as handle:
            handle.write("family\tpattern\tnote\nagents\tagents\t\n")
        self.assertCannotRun(["keywords", "demand", "--postings",
                              os.path.join(K, "postings-p1"), "--terms", terms], "must-find")

    def test_case_5_missing_terms(self):
        missing = self.path("none.tsv")
        self.assertCannotRun(["keywords", "demand", "--postings",
                              os.path.join(K, "postings-p1"), "--terms", missing], "none.tsv")
        self.assertCannotRun(["keywords", "coverage", "--terms", missing,
                              os.path.join(K, "copy.txt")], "none.tsv")

    def test_case_5_header_only_terms(self):
        terms = self.path("terms.tsv")
        with open(terms, "w", encoding="utf-8", newline="\n") as handle:
            handle.write("family\tpattern\tnote\n")
        self.assertCannotRun(["keywords", "coverage", "--terms", terms,
                              os.path.join(K, "copy.txt")], "term table")

    def test_terms_errors_name_the_format_and_the_guide(self):
        guide = "docs/guides/keywords.md, section 'A worked example'"
        columns = ("the columns family, pattern and note, tab-separated, or comma-separated when its "
                   "name ends .csv")
        postings = os.path.join(K, "postings-p1")
        header_only = self.path("terms.tsv")
        with open(header_only, "w", encoding="utf-8", newline="\n") as handle:
            handle.write("family\tpattern\tnote\n")
        no_pattern = self.path("no-pattern.tsv")
        with open(no_pattern, "w", encoding="utf-8", newline="\n") as handle:
            handle.write("family\tpattern\tnote\nagents\n")
        for args in (["keywords", "demand", "--postings", postings, "--terms",
                      self.path("none.tsv")],
                     ["keywords", "demand", "--postings", postings, "--terms", header_only],
                     ["keywords", "coverage", "--terms", no_pattern,
                      os.path.join(K, "copy.txt")]):
            self.assertCannotRun(args, columns, guide)

    def test_a_missing_terms_flag_is_an_argparse_usage_error(self):
        for args in (["keywords", "demand", "--postings", os.path.join(K, "postings-p1")],
                     ["keywords", "coverage", os.path.join(K, "copy.txt")],
                     ["keywords", "report", "--postings", os.path.join(K, "postings-p1"),
                      "--copy", os.path.join(K, "copy.txt")]):
            code, out, err = run(*args)
            self.assertEqual(code, 2, args)
            self.assertEqual(out, "")
            self.assertTrue(err.startswith("usage: track-record keywords"), err)
            self.assertIn("the following arguments are required: --terms", err)

    def test_a_posting_with_no_header_or_sidecar_names_the_format_and_the_guide(self):
        folder = self.path("p")
        os.mkdir(folder)
        with open(os.path.join(folder, "plain.txt"), "w", encoding="utf-8",
                  newline="\n") as handle:
            handle.write("Just the job text, no header and no sidecar.\n")
        self.assertCannotRun(["keywords", "demand", "--postings", folder, "--terms", T1],
                             "plain.txt", "header is malformed", "six-line header",
                             ".meta.json sidecar",
                             "docs/guides/keywords.md, section 'A worked example'")

    def test_no_sidecar_names_save_posting_with_the_quoted_path(self):
        folder = self.path("p")
        os.mkdir(folder)
        posting = os.path.join(folder, "my posting.txt")
        with open(posting, "w", encoding="utf-8", newline="\n") as handle:
            handle.write("Just the job text, no header and no sidecar.\n")
        self.assertCannotRun(["keywords", "demand", "--postings", folder, "--terms", T1],
                             "track-record save-posting " + shlex.quote(posting)
                             + " writes the sidecar")

    def test_source_url_file_with_a_bad_header_does_not_name_save_posting(self):
        folder = self.path("p")
        os.mkdir(folder)
        with open(os.path.join(folder, "bad.txt"), "w", encoding="utf-8", newline="\n") as handle:
            handle.write("source_url: https://example.com/\nfetched_at: 2026-12-21\n")
        err = self.assertCannotRun(["keywords", "demand", "--postings", folder, "--terms", T1],
                                   "header is malformed")
        self.assertNotIn("save-posting", err)

    def _posting_with_sidecar(self, name, body):
        folder = self.path("p")
        os.makedirs(folder, exist_ok=True)
        posting = os.path.join(folder, name)
        data = body.encode("utf-8")
        with open(posting, "wb") as handle:
            handle.write(data)
        with open(posting + ".meta.json", "w", encoding="utf-8", newline="\n") as handle:
            handle.write(posting_file.sidecar_text(data, "pasted"))
        return folder, posting

    def test_a_longer_edit_names_the_remedy_for_the_bytes(self):
        folder, posting = self._posting_with_sidecar("edit.txt", "Invented posting one.\n")
        with open(posting, "wb") as handle:
            handle.write(b"Invented posting one, now longer.\n")
        err = self.assertCannotRun(
            ["keywords", "demand", "--postings", folder, "--terms", T1],
            "does not match the bytes in its sidecar",
            "(to keep the edit, remove " + shlex.quote(posting + ".meta.json")
            + " and run track-record save-posting " + shlex.quote(posting) + " again, ")
        self.assertIn("giving --url again if the posting had an address)", err)

    def test_a_same_length_edit_names_the_remedy_for_the_sha256(self):
        folder, posting = self._posting_with_sidecar("same.txt", "Invented posting two.\n")
        with open(posting, "wb") as handle:
            handle.write(b"Invented posting six.\n")
        self.assertCannotRun(
            ["keywords", "demand", "--postings", folder, "--terms", T1],
            "does not match the sha256 in its sidecar",
            "(to keep the edit, remove " + shlex.quote(posting + ".meta.json")
            + " and run track-record save-posting " + shlex.quote(posting) + " again, ")

    def test_a_sidecar_that_is_not_json_does_not_name_save_posting(self):
        folder, posting = self._posting_with_sidecar("junk.txt", "Invented posting three.\n")
        with open(posting + ".meta.json", "w", encoding="utf-8", newline="\n") as handle:
            handle.write("{not json\n")
        err = self.assertCannotRun(["keywords", "demand", "--postings", folder, "--terms", T1],
                                   "is not valid JSON")
        self.assertNotIn("save-posting", err)

    def test_case_6_copy_missing(self):
        self.assertCannotRun(["keywords", "report", "--postings",
                              os.path.join(K, "postings-p1"), "--terms", T1,
                              "--copy", self.path("missing.txt")], "missing.txt")

    def test_case_8_invalid_utf8(self):
        bad = self.path("bad.bin")
        with open(bad, "wb") as handle:
            handle.write(b"agents \xff\n")
        self.assertCannotRun(["keywords", "coverage", "--terms", T1, bad], "UTF-8")
        self.assertCannotRun(["keywords", "coverage", "--terms", bad,
                              os.path.join(K, "copy.txt")], "UTF-8")
        folder = self.path("p")
        os.makedirs(folder)
        with open(os.path.join(folder, "a.txt"), "wb") as handle:
            handle.write(b"\xff\xfe")
        self.assertCannotRun(["keywords", "demand", "--postings", folder, "--terms", T1],
                             "UTF-8")

    def test_case_9_invalid_pattern(self):
        terms = self.path("terms.tsv")
        with open(terms, "w", encoding="utf-8", newline="\n") as handle:
            handle.write("family\tpattern\tnote\nagents\t(oops\tmust-find\n")
        self.assertCannotRun(["keywords", "coverage", "--terms", terms,
                              os.path.join(K, "copy.txt")], "(oops")

    def test_usage_errors_keep_argparse_exit_2(self):
        for args in ([], ["keywords"], ["keywords", "demand"],
                     ["keywords", "report", "--postings", "x", "--terms", T1],
                     ["keywords", "coverage", "--terms", T1]):
            code, out, err = run(*args)
            self.assertEqual(code, 2, args)
            self.assertEqual(out, "")
            self.assertIn("usage:", err)

    def test_no_traceback_is_ever_shown(self):
        code, out, err = run("keywords", "coverage", "--terms", T1, self.path("zz"))
        self.assertNotIn("Traceback", err)


class CommandNameIsExactCli(CliBase):
    def test_a_name_that_only_starts_like_a_command_is_not_that_command(self):
        for name in ("barredx", "tonex", "claimsx"):
            with self.subTest(name=name):
                code, out, err = run(name, "--help")
                self.assertEqual((code, out), (2, ""))
                self.assertTrue(err.startswith("usage: track-record [-h] [--version] command"), err)
                self.assertIn("invalid choice: '%s'" % name, err)


class VersionCli(CliBase):
    def test_version_prints_the_package_version_and_exits_0(self):
        code, out, err = run("--version")
        self.assertEqual((code, out, err),
                         (0, "track-record %s\n" % cli.__version__, ""))
        self.assertRegex(out, r"^track-record \d+\.\d+\.\d+\n$")

    def test_the_changelog_version_example_is_the_current_version(self):
        with open(os.path.join(ROOT, "CHANGELOG.md"), encoding="utf-8") as handle:
            text = handle.read()
        current = "`track-record %s`" % cli.__version__
        found = []
        for heading in ("## [Unreleased]", "## [%s]" % cli.__version__):
            start = text.find(heading)
            if start == -1:
                continue
            end = text.find("\n## [", start + len(heading))
            section = text[start:] if end == -1 else text[start:end]
            found.extend(re.findall(r"`track-record [0-9]+\.[0-9]+\.[0-9]+`", section))
        self.assertTrue(all(match == current for match in found),
                        "the CHANGELOG shows a track-record version other than the current one")

    def test_version_is_a_top_level_flag_only(self):
        code, out, err = run("keywords", "--version")
        self.assertEqual((code, out), (2, ""))
        self.assertTrue(err.startswith("usage: track-record keywords [-h] mode"), err)
        self.assertNotIn("track-record 0", err)

    def test_version_with_output_that_cannot_be_written_exits_2(self):
        code, err = track_with_broken_stdout("--version")
        self.assertEqual(code, 2, "--version with a closed output did not exit 2")
        self.assertTrue(err == "cannot run: cannot write output\n",
                        "--version with a closed output did not say the one-line error")


def track_with_broken_stdout(*args):
    """Run with standard output a pipe whose reader is already gone."""
    env = dict(os.environ, PYTHONPATH="src", PYTHONDONTWRITEBYTECODE="1")
    r, w = os.pipe()
    os.close(r)
    try:
        with open(os.devnull, "rb") as devnull:
            proc = subprocess.run(
                [sys.executable, "-m", "career_track_record"] + list(args),
                cwd=ROOT, env=env, stdin=devnull, stdout=w, stderr=subprocess.PIPE)
    finally:
        os.close(w)
    return proc.returncode, proc.stderr.decode("utf-8")


class AbCli(CliBase):
    HELPS = [["ab", "-h"], ["ab", "--help"], ["ab", "check", "-h"], ["ab", "freeze", "-h"],
             ["ab", "run", "-h"], ["ab", "score", "-h"]]

    def test_r1_help_at_ab_and_at_each_subcommand(self):
        seen = set()
        for args in self.HELPS:
            with self.subTest(args=args):
                code, out, err = run(*args)
                self.assertEqual((code, err), (0, ""))
                self.assertTrue(out.startswith("usage: track-record ab"), out)
                self.assertTrue(out.endswith("\n"))
                seen.add(out)
        self.assertEqual(len(seen), 5)
        self.assertEqual(run("ab", "-h"), run("ab", "--help"))
        _code, out, _err = run("ab", "-h")
        self.assertEqual(out, cli._AB_HELP)
        for name in ("check", "freeze", "run", "score"):
            self.assertEqual(run("ab", name, "-h")[1], cli._AB_HELPS[name])

    def test_help_wins_over_every_other_argument_and_reads_nothing(self):
        for args in (["ab", "run", "nowhere.txt", "--live", "-h"], ["ab", "freeze", "a", "b", "-h"],
                     ["ab", "bogus", "--help"], ["ab", "-h", "--bogus"], ["ab", "score", "--x", "-h"]):
            with self.subTest(args=args):
                code, out, err = run(*args)
                self.assertEqual((code, err), (0, ""))
                self.assertTrue(out.startswith("usage: track-record ab"), out)
        # After "--" a "-h" is a file name, not a request for help.
        code, out, err = run("ab", "freeze", "--", "-h")
        self.assertEqual((code, out), (2, ""))
        self.assertIn("cannot read the plan: -h", err)

    def test_usage_errors_exit_2_with_one_line_and_no_output(self):
        for args, needle in (
                ([], "ab needs a subcommand"), (["bogus"], "unknown ab subcommand bogus"),
                (["--live"], "unknown option --live"), (["freeze"], "ab freeze needs a PLAN"),
                (["run"], "ab run needs a PLAN"), (["score"], "ab score needs a PLAN"),
                (["freeze", "a", "b"], "takes one PLAN file"),
                (["run", "a", "b", "--live"], "takes one PLAN file"),
                (["freeze", "a", "--live"], "unknown option --live"),
                (["score", "a", "--live"], "unknown option --live"),
                (["run", "a", "--bogus"], "unknown option --bogus"),
                (["run", "--live"], "ab run needs a PLAN"),
                (["run", "a", "--live=1"], "--live takes no value"),
                (["freeze", "--"], "ab freeze needs a PLAN")):
            with self.subTest(args=args):
                self.assertCannotRun(["ab"] + args, needle)

    def test_r5_output_that_cannot_be_written_exits_2_with_one_line(self):
        s = Setup(self)
        for args in (["ab", "-h"], ["ab", "freeze", s.plan_path]):
            with self.subTest(args=args[:2]):
                code, err = track_with_broken_stdout(*args)
                self.assertEqual((code, err), (2, "cannot run: cannot write output\n"))

    def test_end_to_end_10_1_exits_0(self):
        s = Setup(self, fake_reader=[PREFER_GLANCE], hypotheses=[SIX])
        code, out, err = run("ab", "freeze", s.plan_path)
        self.assertEqual((code, out, err), (0, "freeze written: plan.txt.freeze\n", ""))
        code, out, err = run("ab", "run", s.plan_path)
        self.assertEqual((code, err), (0, ""))
        self.assertIn("hypothesis h1 verdict: SUPPORTED; the verdict holds only when slightly counts as a pick [not blind: 0 reads left out]\n", out)
        self.assertIn("A/A gate: passed (0 of 12 valid A/A reads non-TIE, at any strength; "
                      "threshold 1/2)\n", out)
        self.assertEqual(out, s.read("result-1.txt"))
        code, out, err = run("ab", "score", s.plan_path)
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(out, s.read("result-2.txt"))

    def test_end_to_end_10_12_exits_1(self):
        s = Setup(self, comparisons=TWO, spend_ceiling="16", fake_reader=[PREFER_GLANCE])
        self.assertEqual(run("ab", "freeze", s.plan_path)[0], 0)
        code, out, err = run("ab", "run", s.plan_path)
        self.assertEqual((code, err), (1, ""))
        self.assertIn("cut: ran 16 of 36 planned reads at spend ceiling 16\n", out)
        self.assertIn("exit status: 1\n", out)

    def test_end_to_end_10_4_exits_2(self):
        s = Setup(self)
        reworded, old, new = reword(s.read("skills-top.txt"))
        s.write("skills-top.txt", reworded)
        self.assertEqual(run("ab", "freeze", s.plan_path)[0], 0)
        code, out, err = run("ab", "run", s.plan_path)
        self.assertEqual((code, out), (2, ""))
        self.assertEqual(err.splitlines(), [
            "cannot run: c1: changed line outside the change scope: - " + old,
            "cannot run: c1: changed line outside the change scope: + " + new])
        self.assertFalse(s.exists("reads"))

    def test_a_plan_error_is_one_line_per_problem_and_writes_no_freeze(self):
        s = Setup(self, fake_reader=items("prefer slot A", reads=[13]))
        code, out, err = run("ab", "freeze", s.plan_path)
        self.assertEqual((code, out), (2, ""))
        self.assertEqual(err, "cannot run: plan line %d: read 13 is outside the arm's reads "
                              "(1 to 12)\n" % s.line_of("read 13"))
        self.assertFalse(s.exists("plan.txt.freeze"))

    def test_run_without_a_freeze_exits_2(self):
        s = Setup(self)
        code, out, err = run("ab", "run", s.plan_path)
        self.assertEqual((code, out, err), (2, "", "cannot run: no freeze file: plan.txt.freeze\n"))


if __name__ == "__main__":
    unittest.main()
