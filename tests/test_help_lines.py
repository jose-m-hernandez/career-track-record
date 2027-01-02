"""Help text changes against the captured output from before setup.

The expected texts of the other commands are the help the code printed before the config
existed (tests/fixtures/resolution/base-help.json, captured once from that code on each
interpreter, because argparse words its own help differently from Python 3.10). All data here
is invented."""

import json
import os
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "src")
BASE_HELP = os.path.join(ROOT, "tests", "fixtures", "resolution", "base-help.json")
sys.path.insert(0, SRC)

OLD = {
    "barred": "  --list FILE       the list file (default: $BARRED_STRINGS_PATH)\n",
    "tone": "  --rules FILE      the rule file (default: the shipped rules)\n",
    "claims": "  --list FILE      the claims list (required)\n",
}
NEW = {
    "barred": "  --list FILE       the list file (default: $BARRED_STRINGS_PATH, else your "
              "record folder)\n",
    "tone": "  --rules FILE      the rule file (default: your record folder, else the shipped "
            "rules)\n",
    "claims": "  --list FILE      the claims list (required unless your record folder holds "
              "one)\n",
}
# What barred.md revision 11 and claims.md revisions 5 and 7 added to the help after the
# base was captured, as (base text, text now). The base file stays as captured.
ADDED = {
    # barred.md revision 11 added --links-required.
    "barred": (
        ("    [--min-chars N] FILE...\n", "    [--min-chars N] [--links-required] FILE...\n"),
        ("  -h, --help        show",
         "  --links-required  a PDF whose link addresses were not read is DEAD\n"
         "  -h, --help        show"),
    ),
    "claims": (
        ("[--require-local-sources] FILE...\n",
         "[--require-local-sources]\n    [--require-approval-record] FILE...\n"
         "       track-record claims --placement DECLARATION RESUME.md\n"),
        ("  -h, --help       show",
         "  --require-approval-record\n"
         "                   fail an approved entry with no approval record, or with its "
         "approval withdrawn\n"
         "  --placement      with a declaration and a résumé: is each approved sentence\n"
         "                   under its job's heading\n"
         "  -h, --help       show"),
        ("unverified\n        or an approved entry with no source\n",
         "unverified\n        or an approved entry with no source;\n"
         "    with --require-approval-record, also 1 an approved entry with no approval record\n"
         "        or withdrawn\n"),
        # claims.md revision 11 names the statement in these lines.
        ("also check each quote against the source file it cites\n",
         "also check each quote and statement against the file it cites\n"),
        ("fail an approved quote it could not check\n"
         "                   or an approved entry with no source\n",
         "fail an approved quote or statement it could not check\n"
         "                   or an approved entry with no source and no statement\n"),
        ("also 1 a quote not found, 2 a source that cannot be read;\n",
         "also 1 a quote or statement not found, 2 a file cited that cannot be read;\n"),
        ("also 1 an approved quote unverified\n        or an approved entry with no source;\n",
         "also 1 an approved quote or statement unverified\n"
         "        or an approved entry with no source and no statement;\n"),
    ),
}
_TOP_HEAD = "usage: track-record [-h] [--version] command ...\n\npositional arguments:\n  command\n"
_TOP_ROWS = (
    ("keywords", "scan saved job postings for terms"),
    ("barred", "report wording from your own barred list"),
    ("tone", "flag hype, hedges and filler in your copy"),
    ("ab", "compare two versions of your copy with test readers"),
    ("approve", "approve or refuse proposed claims"),
    ("claims", "fail on sentences your claims list hasn't approved"),
    ("panel", "read one version blind through named lenses"),
    ("packet", "read a whole packet of documents through named lenses"),
    ("try", "prepare and test a résumé against a saved posting"),
    ("record", "check your record's tables against rules you declare"),
)
_DRAFTS = ("drafts", "check a file of a document's versions, or extract one")
_ABSENCE = "show that your listed terms appear nowhere in the files you declare"
# argparse wraps the description of absence onto a second line on both interpreters.
_ABSENCE_LINES = ("show that your listed terms appear nowhere in the files", "you declare")
_WRAPPED = "find hyphenated words split across two lines in a PDF"
_PARSE = "check what a text extractor gets from your résumé PDF"
_READY = "check that each pre-send check is recorded or skipped"
_GATHER = "count and list the files in folders you name"
_AUTHORSHIP = "count commits and lines by Git author address"
_PAGE_BUDGET = "check a PDF's pages and bullet lengths against limits"
_CHANGE_PAGE = "write one page of a draft's changes, gaps and choices"
_BUILD = "build and check a PDF from one Markdown source"
_KEYWORD_COUNT = "check your keyword table against one résumé and one posting"
# argparse wraps this one onto a second line on both interpreters.
_KEYWORD_COUNT_LINES = ("check your keyword table against one résumé and one", "posting")
_POLISH = "lock a finished text and check one polish pass against it"
# cli.md revision 25: these five stand between polish and setup.
_RECORD_KEEPING_ROWS = (
    ("note", "add one row to an application's decision trail"),
    ("trail", "show a decision trail, or confirm someone's exact words"),
    ("report", "write one HTML page of an application's decision trail"),
    ("answers", "check your table of standing answers"),
)
_SAVE_POSTING = "write the sidecar for a saved posting, so keywords can read it"
# argparse wraps this one onto a second line on both interpreters.
_SAVE_POSTING_LINES = ("write the sidecar for a saved posting, so keywords can", "read it")
# roles (roles.md, a draft) stands before setup.
_ROLES = "write role facts for forms and check a pasted page"
# The application commands stand between build and setup (owner's MVP brief, 2026-12-14).
_APPLICATION_ROWS = (
    ("start", "begin an application from your résumé and a posting"),
    ("status", "show what is done and what is left for an application"),
    ("version", "add a version of an application's résumé or letter"),
    ("finish", "make and check the résumé and letter files to send"),
    ("take-back", "bring your own edit of a finished file back"),
    ("upgrade", "move an earlier record folder to the current layout"),
)


def _top_help(column, wrap, options):
    rows = "".join(("    " + name).ljust(column) + text + "\n" for name, text in _TOP_ROWS)
    rows += ("    absence").ljust(column) + _ABSENCE_LINES[0] + "\n"
    rows += " " * column + _ABSENCE_LINES[1] + "\n"
    rows += ("    " + _DRAFTS[0]).ljust(column) + _DRAFTS[1] + "\n"
    if wrap:
        rows += "    wrapped-compounds\n" + " " * column + _WRAPPED + "\n"
    else:
        rows += ("    wrapped-compounds").ljust(column) + _WRAPPED + "\n"
    rows += "    parse".ljust(column) + _PARSE + "\n"
    rows += "    ready".ljust(column) + _READY + "\n"
    rows += "    gather".ljust(column) + _GATHER + "\n"
    rows += "    authorship".ljust(column) + _AUTHORSHIP + "\n"
    rows += "    page-budget".ljust(column) + _PAGE_BUDGET + "\n"
    rows += "    change-page".ljust(column) + _CHANGE_PAGE + "\n"
    rows += "    build".ljust(column) + _BUILD + "\n"
    rows += "".join(("    " + name).ljust(column) + text + "\n" for name, text in _APPLICATION_ROWS)
    # keyword-count and polish (cli-revision-keyword-polish.md) stand before setup.
    rows += "    keyword-count".ljust(column) + _KEYWORD_COUNT_LINES[0] + "\n"
    rows += " " * column + _KEYWORD_COUNT_LINES[1] + "\n"
    if wrap:
        rows += "    polish".ljust(column) + _POLISH + "\n"
    else:
        rows += "    polish".ljust(column) + _POLISH[:-len(" it")] + "\n" + " " * column + "it\n"
    rows += "".join(("    " + name).ljust(column) + text + "\n"
                    for name, text in _RECORD_KEEPING_ROWS)
    rows += "    save-posting".ljust(column) + _SAVE_POSTING_LINES[0] + "\n"
    rows += " " * column + _SAVE_POSTING_LINES[1] + "\n"
    rows += "    roles".ljust(column) + _ROLES + "\n"
    rows += "    setup".ljust(column) + "choose your record folder\n"
    return (_TOP_HEAD + rows + "\n" + options + ":\n" + "  -h, --help".ljust(column) +
            "show this help message and exit\n" + "  --version".ljust(column) +
            "show program's version number and exit\n")


# argparse's own layout, captured once on each interpreter the base help was captured on:
# 3.9 puts the descriptions in column 21 and wraps the long name onto its own line; 3.14
# puts them in column 23 and keeps it on one line.
TOP_HELP = {
    "3.9": _top_help(21, True, "optional arguments"),
    "3.14": _top_help(23, False, "options"),
}

UNCHANGED = ("keywords",)

# --terms also says what a .csv table is. The base file stays as captured.
TERMS_HELP_CHANGES = {
    "keywords demand": (
        "pattern and note; see docs/guides/keywords.md, section 'A\n"
        "                  worked example', in the repository at\n"
        "                  https://github.com/jose-m-hernandez/career-track-record\n",
        "pattern and note, or comma-separated when its name ends\n"
        "                  .csv; see docs/guides/keywords.md, section 'A worked\n"
        "                  example', in the repository at https://github.com/jose-m-\n"
        "                  hernandez/career-track-record\n"),
    "keywords coverage": (
        "                and note; see docs/guides/keywords.md, section 'A worked\n"
        "                example', in the repository at https://github.com/jose-m-\n"
        "                hernandez/career-track-record\n",
        "                and note, or comma-separated when its name ends .csv; see\n"
        "                docs/guides/keywords.md, section 'A worked example', in the\n"
        "                repository at https://github.com/jose-m-hernandez/career-\n"
        "                track-record\n"),
    "keywords report": (
        "pattern and note; see docs/guides/keywords.md, section\n"
        "                        'A worked example', in the repository at\n",
        "pattern and note, or comma-separated when its name\n"
        "                        ends .csv; see docs/guides/keywords.md, section 'A\n"
        "                        worked example', in the repository at\n"),
}


def with_terms_help(command, text):
    before, after = TERMS_HELP_CHANGES[command]
    assert text.count(before) == 1, command
    return text.replace(before, after)

READER_HELP_CHANGES = {
    "": ("check the plan and hash it with every file it names",
         "check and hash the plan, its inputs and live reader programs"),
    " freeze": ("Read the plan, check every file it names, and write the freeze file beside it. "
                "Every\nplan problem is found here, and no reader runs.",
                "Read the plan, check its inputs and write the freeze beside it. Record hashes "
                "of live\nreader programs and absolute file arguments. A missing program gives "
                "a warning."),
    " run": ("starts nothing, until you add --live.",
             "starts nothing, until you add --live.\n"
             "Check recorded reader programs even for a preview, and again just before each "
             "live read.\nA change during the run stops it and scores the reads already made."),
    " score": ("Check the freeze and score the replies in the run folder again, into a new "
               "result file.",
               "Check the freeze and score the replies in the run folder again, into a new "
               "result file.\nReport reader program hashes from the freeze without checking "
               "the programs."),
}


def help_of(command):
    env = dict(os.environ, PYTHONPATH=SRC, PYTHONDONTWRITEBYTECODE="1")
    proc = subprocess.run([sys.executable, "-m", "career_track_record"] + command.split()
                          + ["-h"], env=env, stdin=subprocess.DEVNULL, capture_output=True,
                          cwd=ROOT)
    assert proc.returncode == 0 and proc.stderr == b"", command
    return proc.stdout.decode("utf-8")


def base():
    with open(BASE_HELP, encoding="utf-8") as handle:
        every = json.load(handle)
    return every["%d.%d" % sys.version_info[:2]]


class GatherHelp(unittest.TestCase):
    def test_all_gather_commands_share_the_combined_help(self):
        summary = help_of("gather")
        self.assertIn("track-record gather authors DIR [--ext LIST] [--head N]", summary)
        self.assertIn("track-record gather fleet SNAPSHOT --prefix PREFIX", summary)
        self.assertIn("authors     tally who created files", summary)
        self.assertIn("fleet       count distinct repos", summary)
        for name in ("inventory", "mine", "evidence", "authors", "fleet"):
            with self.subTest(name=name):
                self.assertEqual(help_of("gather " + name), summary)


class HelpLines(unittest.TestCase):
    def test_cli_module_panel_run_help(self):
        result = subprocess.run(
            [sys.executable, "-m", "career_track_record.cli", "panel", "run", "--help"],
            cwd=ROOT, env=dict(os.environ, PYTHONPATH="src"), capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--author", result.stdout)

    @classmethod
    def setUpClass(cls):
        try:
            cls.base = base()
        except KeyError:
            raise unittest.SkipTest("no captured help for this interpreter")

    def test_s39_every_other_command_s_help_is_byte_identical_to_the_base(self):
        for command in UNCHANGED:
            with self.subTest(command=command):
                self.assertEqual(help_of(command), self.base[command])

    def test_keywords_terms_help_names_the_csv_form(self):
        command = "keywords demand"
        self.assertEqual(help_of(command), with_terms_help(command, self.base[command]))

    def test_drafts_adds_facts_only_and_journey_help(self):
        changes = (
            ("--out OUT [--earlier COPY]\n",
             "--out OUT [--earlier COPY] [--facts-only]\n"
             "       track-record drafts journey FILE --out PAGE [--earlier COPY]\n"
             "       track-record drafts sends [APP ...]\n"
             "       track-record drafts after-send APP\n"),
            ("one version.\n",
             "one version.\njourney writes one page that shows each change and why it was made.\n"),
            ("the new file extract writes", "the new file extract or journey writes"),
            ("  -h, --help      show",
             "  --facts-only    extract only: leave out headings, the Title: and Contact:\n"
             "                  lines, blank lines, and in a letter the date, greeting,\n"
             "                  sign-off and your own name under it\n"
             "  -h, --help      show"),
        )
        expected = self.base["drafts"]
        for before, after in changes:
            self.assertEqual(expected.count(before), 1)
            expected = expected.replace(before, after)
        self.assertEqual(help_of("drafts"), expected)

    def test_keywords_copy_arguments_add_pdf_help(self):
        description = "UTF-8 text or .pdf copy files (PDFs require pdftotext)\n"
        changes = {
            "keywords coverage": ("\n  FILE\n", "\n  FILE          " + description),
            "keywords report": ("\n  --copy FILE [FILE ...]\n",
                                "\n  --copy FILE [FILE ...]\n" + " " * 24 + description),
        }
        for command, (before, after) in changes.items():
            with self.subTest(command=command):
                self.assertEqual(self.base[command].count(before), 1)
                self.assertEqual(help_of(command),
                                 with_terms_help(command, self.base[command]).replace(before, after))

    def test_reader_help_changes_for_programs_check_and_preflight(self):
        for tool in ("ab", "panel"):
            for subcommand, (old, new) in READER_HELP_CHANGES.items():
                command = tool + subcommand
                with self.subTest(command=command):
                    before = self.base[command]
                    self.assertEqual(before.count(old), 1)
                    expected = before.replace(old, new)
                    if not subcommand:
                        check_usage = ("usage: track-record %s check PLAN --name TEXT "
                                       "[--name TEXT]... [--control-name TEXT] [--live]\n" % tool)
                        expected = check_usage + expected.replace("usage:", "      ", 1)
                        expected = expected.replace(
                            "  freeze PLAN", "  check PLAN         scan for names and optionally "
                            "probe the readers before freezing\n  freeze PLAN", 1)
                        expected += "For check exit codes, see check --help.\n"
                    if subcommand in ("", " run"):
                        expected = expected.replace(
                            tool + " run PLAN [--live]", tool + " run PLAN [--live] "
                            "[--author NAME] [--author-variant TEXT]...")
                    if subcommand == " run":
                        required = "required with --live: " if tool == "ab" else ""
                        expected = expected.replace(
                            "  -h, --help",
                            "  --author NAME          " + required +
                            "send the name to each live reader for a "
                            "prior knowledge probe\n"
                            "  --author-variant TEXT  also scan for this spelling (repeatable)\n"
                            "  The name scan folds case, accents, width, soft hyphens, control characters, extra spaces and line wraps, including a soft hyphen or hyphen at the end of a line, and refuses any line holding the name or a variant. It does not catch a name split by anything else, such as look-alike letters from another script, letters spaced apart (A d a), markup inside the name or a wrap whose next line starts with a space, or a spelling from another language; add those spellings with --author-variant. A surname alone is not matched: add it with --author-variant.\n"
                            "  A reader that knows the author or gives an unclear answer is "
                            "labelled not blind.\n  -h, --help")
                    self.assertEqual(help_of(command), expected)

    def test_s39_the_three_new_lines_are_there_and_the_three_old_are_gone(self):
        for command in ("barred", "tone", "claims"):
            with self.subTest(command=command):
                text = help_of(command)
                self.assertEqual(text.count(NEW[command]), 1)
                self.assertNotIn(OLD[command], text)
                self.assertIn(OLD[command], self.base[command])

    def test_s39_the_three_commands_change_only_that_one_line(self):
        """Claims also carries the additions listed in ADDED, each at exactly one place."""
        for command in ("barred", "tone", "claims"):
            with self.subTest(command=command):
                expected = self.base[command].replace(OLD[command], NEW[command])
                for before, after in ADDED.get(command, ()):
                    self.assertEqual(expected.count(before), 1)
                    expected = expected.replace(before, after)
                self.assertEqual(help_of(command), expected)

    def test_s39_the_top_level_help_adds_setup_parse_and_wrapped_compounds_and_nothing_else(self):
        """The base help gains keyword-count, polish, setup, build, change-page, page-budget, gather, ready,
        parse and wrapped-compounds at the end; approve stands above claims. The name wrapped-compounds is longer than any other,
        so argparse widens the description column of every line and, on 3.9, wraps its own
        line: the spaces change, the words do not. The exact text is pinned per interpreter in TOP_HELP, and the
        words alone (spaces collapsed) must be the base's words with the new entries."""
        text = help_of("")
        before = self.base["(top)"]
        eight = [line for line in before.splitlines() if line.startswith("    ")]
        self.assertEqual(len(eight), 8)
        added = ("    wrapped-compounds  find hyphenated words split across two lines in a PDF\n"
                 "    parse     " + _PARSE + "\n"
                 "    ready     " + _READY + "\n"
                 "    gather    " + _GATHER + "\n"
                 "    authorship " + _AUTHORSHIP + "\n"
                 "    page-budget " + _PAGE_BUDGET + "\n"
                 "    change-page " + _CHANGE_PAGE + "\n"
                 "    build     " + _BUILD + "\n"
                 + "".join("    " + name + "  " + text + "\n" for name, text in _APPLICATION_ROWS)
                 + "    keyword-count " + _KEYWORD_COUNT + "\n"
                 + "    polish    " + _POLISH + "\n"
                 + "".join("    " + name + "  " + text + "\n" for name, text in _RECORD_KEEPING_ROWS)
                 + "    save-posting " + _SAVE_POSTING + "\n"
                 + "    roles     " + _ROLES + "\n"
                 + "    setup     choose your record folder\n")
        # absence stands between record and drafts, the seventh and eighth lines of the base.
        absence = "    absence   " + _ABSENCE + "\n"
        expected_words = before.replace(eight[-2] + "\n", eight[-2] + "\n" + absence)
        expected_words = expected_words.replace(eight[-1] + "\n", eight[-1] + "\n" + added)
        # packet stands before record.
        record_line = [line for line in eight if line.startswith("    record ")][0]
        expected_words = expected_words.replace(
            record_line, "    packet    read a whole packet of documents through named lenses\n"
            + "    try       prepare and test a résumé against a saved posting\n"
            + record_line)
        claims_line = [line for line in eight if line.startswith("    claims ")][0]
        expected_words = expected_words.replace(
            claims_line, "    approve   approve or refuse proposed claims\n" + claims_line)
        # The top-level --version flag adds one usage word and one option line.
        expected_words = (expected_words.replace("[-h] command", "[-h] [--version] command")
                          + "  --version  show program's version number and exit\n")
        self.assertEqual(text.split(), expected_words.split())
        self.assertEqual(text, TOP_HELP["%d.%d" % sys.version_info[:2]])

    def test_the_top_level_help_names_wrapped_compounds_once_before_setup(self):
        words = help_of("").split()
        self.assertEqual(words.count("wrapped-compounds"), 1)
        self.assertLess(words.index("drafts"), words.index("wrapped-compounds"))
        self.assertLess(words.index("wrapped-compounds"), words.index("setup"))

    def test_the_top_level_help_names_parse_once_between_wrapped_compounds_and_setup(self):
        words = help_of("").split()
        self.assertEqual(words.count("parse"), 1)
        self.assertLess(words.index("wrapped-compounds"), words.index("parse"))
        self.assertLess(words.index("parse"), words.index("setup"))

    def test_the_top_level_help_names_absence_once_between_record_and_drafts(self):
        words = help_of("").split()
        self.assertEqual(words.count("absence"), 1)
        self.assertLess(words.index("record"), words.index("absence"))
        self.assertLess(words.index("absence"), words.index("drafts"))

    def test_the_new_lines_are_the_ones_the_code_pins(self):
        from career_track_record import cli
        self.assertEqual(NEW["barred"] in cli._BARRED_HELP, True)
        self.assertEqual(NEW["tone"] in cli._TONE_HELP, True)
        self.assertEqual(NEW["claims"] in cli._CLAIMS_HELP, True)


if __name__ == "__main__":
    unittest.main()
