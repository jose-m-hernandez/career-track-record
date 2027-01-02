"""Command line for track-record: ``track-record keywords ...``."""

import argparse
import os
from pathlib import Path
import re
import shlex
import sys

from career_track_record import (ab, absence, answers, application, approve, authorship, barred,
                                 build,
                                 change_page, claims, config, drafts, drafts_journey, drafts_sends,
                                 find_lines,
                                 gather_add,
                                 gather_authors, gather_evidence, gather_fleet, gather_inventory,
                                 gather_mine, keyword_count, keywords, page_budget, packet,
                                 panel, parse, placement, polish, reader_harness, ready,
                                 posting_file, record_check,
                                 record_ingest, roles, save_posting, setup_cmd, storage,
                                 tables, tone, trail, trail_report, try_cmd, write_guard,
                                 wrapped_compounds)
from career_track_record import __version__


class _MissingRequired(Exception):
    """A required argument was absent; ``parser.error`` was asked to say so."""

    def __init__(self, parser, message):
        Exception.__init__(self, message)
        self.parser = parser
        self.message = message


_CATCH_REQUIRED = [False]


class _Parser(argparse.ArgumentParser):
    """Help goes out through _out, so help that cannot be written exits 2 like any output."""

    def print_help(self, file=None):
        if file is None:
            _out(self.format_help())
        else:
            argparse.ArgumentParser.print_help(self, file)

    def error(self, message):
        """A usage error goes out through _err, as argparse's own would, and exits 2 even
        when standard error is closed or cannot be written. While keywords arguments are
        being parsed for config defaults, a missing required argument is raised instead, so
        the caller may fill it from the config and say the same words if it cannot."""
        if _CATCH_REQUIRED[0] and message.startswith("the following arguments are required: "):
            raise _MissingRequired(self, message)
        self.say(message)

    def say(self, message):
        _err(self.format_usage())
        _err("%s: error: %s\n" % (self.prog, message))
        raise SystemExit(2)


class _Version(argparse.Action):
    """--version goes out through _out, so a version that cannot be written exits 2."""

    def __init__(self, option_strings, dest=argparse.SUPPRESS, default=argparse.SUPPRESS,
                 help="show program's version number and exit"):
        argparse.Action.__init__(self, option_strings=option_strings, dest=dest,
                                 default=default, nargs=0, help=help)

    def __call__(self, parser, namespace, values, option_string=None):
        _out("%s %s\n" % (parser.prog, __version__))
        parser.exit()


def _build_parser():
    parser = _Parser(prog="track-record")
    parser.add_argument("--version", action=_Version)
    top = parser.add_subparsers(dest="command", metavar="command")
    top.required = True
    kw = top.add_parser("keywords", help="scan saved job postings for terms")
    modes = kw.add_subparsers(dest="mode", metavar="mode")
    modes.required = True

    demand = modes.add_parser("demand", help="which terms the postings ask for")
    demand.add_argument("--postings", required=True, metavar="DIR")
    demand.add_argument("--terms", required=True, metavar="FILE",
                        help=keywords.TERMS_HELP)
    demand.add_argument("--out", metavar="FILE")

    coverage = modes.add_parser("coverage", help="which terms your copy files use")
    coverage.add_argument("--terms", required=True, metavar="FILE",
                          help=keywords.TERMS_HELP)
    coverage.add_argument("--keep-notes", action="store_true")
    coverage.add_argument("files", nargs="+", metavar="FILE", help=keywords.COPY_HELP)

    report = modes.add_parser("report", help="demand against your copy, with gaps")
    report.add_argument("--postings", required=True, metavar="DIR")
    report.add_argument("--terms", required=True, metavar="FILE",
                        help=keywords.TERMS_HELP)
    report.add_argument("--keep-notes", action="store_true")
    report.add_argument("--copy", required=True, nargs="+", metavar="FILE",
                        help=keywords.COPY_HELP)
    # Listed for --help only: main() hands "barred" to its own parser (_parse_barred).
    top.add_parser("barred", help="report wording from your own barred list",
                   add_help=False)
    # Listed for --help only: main() hands "tone" to its own parser (_parse_tone).
    top.add_parser("tone", help="flag hype, hedges and filler in your copy",
                   add_help=False)
    # Listed for --help only: main() hands "ab" to its own parser (_parse_plan_command).
    top.add_parser("ab", help="compare two versions of your copy with test readers",
                   add_help=False)
    # Listed for --help only: main() hands "approve" to its own parser (_parse_approve).
    top.add_parser("approve", help="approve or refuse proposed claims", add_help=False)
    # Listed for --help only: main() hands "claims" to its own parser (_parse_claims).
    top.add_parser("claims", help="fail on sentences your claims list hasn't approved",
                   add_help=False)
    # Listed for --help only: main() hands "panel" to its own parser (_parse_plan_command).
    top.add_parser("panel", help="read one version blind through named lenses",
                   add_help=False)
    # Listed for --help only: main() hands "packet" to its own parser (_parse_plan_command).
    top.add_parser("packet", help="read a whole packet of documents through named lenses",
                   add_help=False)
    top.add_parser("try", help="prepare and test a résumé against a saved posting",
                   add_help=False)
    # Listed for --help only: main() hands "record" to its own parser (_parse_record).
    top.add_parser("record", help="check your record's tables against rules you declare",
                   add_help=False)
    # Listed for --help only: main() hands "absence" to its own parser (_parse_absence).
    top.add_parser("absence",
                   help="show that your listed terms appear nowhere in the files you declare",
                   add_help=False)
    # Listed for --help only: main() hands "drafts" to its own parser (_parse_drafts).
    top.add_parser("drafts", help="check a file of a document's versions, or extract one",
                   add_help=False)
    # Listed for --help only: main() hands "wrapped-compounds" to its own parser
    # (_parse_wrapped).
    top.add_parser("wrapped-compounds",
                   help="find hyphenated words split across two lines in a PDF",
                   add_help=False)
    # Listed for --help only: main() hands "parse" to its own parser (_parse_options).
    top.add_parser("parse", help="check what a text extractor gets from your r\u00e9sum\u00e9 PDF",
                   add_help=False)
    # Listed for --help only: main() hands "ready" to its own parser (_parse_ready).
    top.add_parser("ready", help="check that each pre-send check is recorded or skipped",
                   add_help=False)
    # Listed for --help only: main() hands "gather" to its own parser (_parse_gather).
    top.add_parser("gather", help="count and list the files in folders you name",
                   add_help=False)
    top.add_parser("authorship", help="count commits and lines by Git author address",
                   add_help=False)
    # Listed for --help only: main() hands "page-budget" to its own parser
    # (_parse_page_budget).
    top.add_parser("page-budget", help="check a PDF's pages and bullet lengths against limits",
                   add_help=False)
    # Listed for --help only: main() hands "change-page" to its own parser
    # (_parse_change_page).
    top.add_parser("change-page",
                   help="write one page of a draft's changes, gaps and choices",
                   add_help=False)
    # Listed for --help only: main() hands "build" to its own parser (_main_build).
    top.add_parser("build", help="build and check a PDF from one Markdown source",
                   add_help=False)
    # Listed for --help only: main() hands each of these to _main_application.
    top.add_parser("start", help="begin an application from your résumé and a posting",
                   add_help=False)
    top.add_parser("status", help="show what is done and what is left for an application",
                   add_help=False)
    top.add_parser("version", help="add a version of an application's résumé or letter",
                   add_help=False)
    top.add_parser("finish", help="make and check the résumé and letter files to send",
                   add_help=False)
    top.add_parser("take-back", help="bring your own edit of a finished file back",
                   add_help=False)
    top.add_parser("upgrade", help="move an earlier record folder to the current layout",
                   add_help=False)
    # Listed for --help only: main() hands these two to _main_keyword_count and _main_polish.
    top.add_parser("keyword-count",
                   help="check your keyword table against one r\u00e9sum\u00e9 and one posting",
                   add_help=False)
    top.add_parser("polish", help="lock a finished text and check one polish pass against it",
                   add_help=False)
    top.add_parser("note", help="add one row to an application's decision trail",
                   add_help=False)
    top.add_parser("trail", help="show a decision trail, or confirm someone's exact words",
                   add_help=False)
    top.add_parser("report", help="write one HTML page of an application's decision trail",
                   add_help=False)
    top.add_parser("answers", help="check your table of standing answers",
                   add_help=False)
    top.add_parser("save-posting",
                   help="write the sidecar for a saved posting, so keywords can read it",
                   add_help=False)
    # Listed for --help only: main() hands "roles" to _main_roles.
    top.add_parser("roles", help="write role facts for forms and check a pasted page",
                   add_help=False)
    # Listed for --help only: main() hands "setup" to its own parser (_parse_setup).
    top.add_parser("setup", help="choose your record folder", add_help=False)
    return parser


def _write(stream, text):
    buffer = getattr(stream, "buffer", None)
    if buffer is not None:
        stream.flush()
        buffer.write(text.encode("utf-8", errors="backslashreplace"))
        buffer.flush()
    else:
        stream.write(text)
        stream.flush()


class _OutputError(Exception):
    """Standard output could not be written."""


def _silence(stream):
    """After a failed write, point the stream's descriptor at the null device, so that
    the interpreter's own final flush has nothing left to fail on."""
    try:
        fd = stream.fileno()
        null = os.open(os.devnull, os.O_WRONLY)
        try:
            os.dup2(null, fd)
        finally:
            os.close(null)
    except Exception:
        pass


def _out(text):
    stream = sys.stdout
    if stream is None:
        raise _OutputError()
    try:
        _write(stream, text)
    except (OSError, ValueError):
        _silence(stream)
        raise _OutputError()


def _err(text):
    """Write to standard error; a closed or failing stream changes nothing."""
    stream = sys.stderr
    if stream is None:
        return
    try:
        _write(stream, text)
    except Exception:
        _silence(stream)


class _OptionError(Exception):
    """An option problem; the message is one line and never holds a value for --list."""


def _config_paths(environ, names):
    """The config's default path for each of ``names`` (file or folder names under the
    record folder), each announced by one ``using`` line on standard error. Returns
    ({name: path}, False): empty when there is no config file. A config that is not usable,
    or a record folder that is missing, writes the "track-record config is not usable" line (naming the reason, not the
    folder) and returns (None, True)."""
    try:
        defaults = config.load_defaults(environ)
    except config.ConfigError as exc:
        _err(exc.line() + "\n")
        return None, True
    if defaults is None:
        return {}, False
    found = {}
    for name in names:
        found[name] = defaults.path(name)
        _err(defaults.using(name) + "\n")
    return found, False


def _newer_given(*paths, start="cannot run"):
    """True after the one line that refuses a command given a file or folder that lies in a
    record folder with a newer layout (storage.refuse_newer_holding). Each command passes
    here the values it will open or write as paths, and no other words; None is an option that
    was not given."""
    for path in paths:
        if path is None or path == "":
            continue
        try:
            storage.refuse_newer_holding(str(path))
        except storage.NewerLayoutError as exc:
            _err("%s: %s\n" % (start, exc))
            return True
    return False


def _write_refused(targets, environ):
    """None when a write to ``targets`` (complete output paths) may go ahead. Otherwise the
    refusal's one line is on standard error and the result is the exit code to end with."""
    try:
        write_guard.recheck(targets, environ)
    except write_guard.Refusal as refusal:
        _err(refusal.line + "\n")
        return refusal.code
    return None


_BARRED_VALUE_OPTIONS = ("--list", "--control", "--min-chars")
_BARRED_OPTIONS = _BARRED_VALUE_OPTIONS + ("--strip-comments", "--links-required")
_CLAIMS_VALUE_OPTIONS = ("--list", "--control")
_CLAIMS_OPTIONS = _CLAIMS_VALUE_OPTIONS + ("--stale-check", "--check-sources",
                                                  "--require-local-sources",
                                                  "--require-approval-record")
_TONE_OPTIONS = ("--rules", "--warn-only", "--stale-check", "--print-defaults")
_TONE_RULES = "tone-rules.json"

_BARRED_HELP = """\
usage: track-record barred [--list FILE] [--control TEXT]... [--strip-comments]
    [--min-chars N] [--links-required] FILE...

Report wording from your own barred list, by entry number only.

  --list FILE       the list file (default: $BARRED_STRINGS_PATH, else your record folder)
  --control TEXT    a string each file must hold (repeatable, any one counts)
  --strip-comments  strip comments and note values before matching
  --min-chars N     the minimum length of each file (default 500)
  --links-required  a PDF whose link addresses were not read is DEAD
  -h, --help        show this summary and exit

exit: 0 all clean, 1 barred wording found, 2 a DEAD file or cannot run
"""

_WRAPPED_HELP = """\
usage: track-record wrapped-compounds --control TEXT [--control TEXT]... [--source FILE] FILE...

Checks a PDF for hyphenated words (such as well-known) that are split across
two lines. Some programs that read a PDF's text join the two halves into one
word ("wellknown"), so a text search misses it even though the page looks right.

Run it on the final PDF, after your last edit. Exit 0 means no split hyphenated
word needs a fix. It checks nothing else about the file.

  --control TEXT  text that must appear in the file, such as your name;
                  repeatable; if none appears the file is reported DEAD
                  (it could not be checked), never OK
  --source FILE   the UTF-8 text the PDF was made from; a split word that
                  stands in it, with or without the hyphen, is not a finding
  -h, --help      show this summary and exit

exit: 0 no finding, 1 a finding, 2 no verdict (a file is DEAD, or the command
      could not run); 2 is not a pass
"""

_PAGE_BUDGET_HELP = """\
usage: track-record page-budget --control TEXT [--control TEXT]...
    [--max-pages N] [--max-bullet-lines N] [--warn-bullet-lines N]
    [--mark CHAR]... FILE...

Counts a PDF's pages and the lines of each bullet, and compares them with the
limits you give. There is no default limit: give at least one of the three.
Line counts come from pdftotext's word positions and can differ from what the
eye sees. It never changes the file.

A file is DEAD when its layout cannot be judged, as with two columns, or when a
bullet may go on past a header, a wide space or a piece at the right edge. It
can still miss a few such shapes; docs/guides/page-budget.md lists them.

  --control TEXT         text that must appear in the file, such as your name;
                         letter case is ignored; repeatable; if none appears
                         the file is reported DEAD (it could not be checked),
                         never OK
  --max-pages N          more pages than N is a finding
  --max-bullet-lines N   a bullet of more than N lines is a finding
  --warn-bullet-lines N  list a bullet of N lines or more that is not a
                         finding; the exit code does not change
  --mark CHAR            a character that begins a bullet; repeatable; any
                         --mark replaces the defaults, which are the bullet,
                         white bullet and small square characters, - and *
  -h, --help             show this summary and exit

exit: 0 within the limits, 1 over a limit, 2 no verdict (a file is DEAD, or
      the command could not run); 2 is not a pass
"""

_PARSE_HELP = """\
usage: track-record parse --name TEXT [--contact TEXT]... [--sections LIST]
                          [--min-page-chars N] [--source FILE] FILE...

Shows what a program that reads a PDF's text gets from your résumé: whether
there is text on every page, whether your name and contact details are on
page 1, which common English section headings (such as Experience or Skills)
it can see, how many date formats your date ranges use, and whether a
hyphenated word is split across two lines.

It cannot tell what any particular hiring system will accept. A file can
pass here and still be misread by one.

  --name TEXT          your name as it appears in the PDF (required); if it is
                       not found the file is reported DEAD (it could not be
                       checked)
  --contact TEXT       an email, phone number or link, written as it appears
                       in the PDF, that should be on page 1; repeatable
  --sections LIST      section families that must appear, separated by commas
                       (default: experience,skills); families: experience,
                       education, skills, summary, projects, certifications
  --min-page-chars N   a page with fewer letters or digits than this is
                       reported as having little or no text (default 20)
  --source FILE        the UTF-8 text the PDF was made from; a split word that
                       stands in it, with or without the hyphen, is not a finding
  -h, --help           show this summary and exit

exit: 0 no finding, 1 a finding, 2 no verdict (a file is DEAD, or the command
      could not run); 2 is not a pass
"""

_READY_HELP = """\
usage: track-record ready [--control TEXT]... SHEET.md

Check that each required pre-send check has a recorded result or a stated skip
in the sheet's "## Checks" section: Claims, Wording, Keywords and Fresh reader,
or the names in ready-checks.txt in your record folder. A failed result is not
ready, and a Resume or Attachment line outside "## Checks" is not ready. It also
checks the Resume and Attachment files the section names.

It records nothing, writes nothing, and cannot judge whether a check was done well.

  --control TEXT  a string the sheet and each named file must hold (repeatable,
                  any one counts); needed when a barred list is configured
  -h, --help      show this summary and exit

exit: 0 ready, 1 not ready, 2 cannot judge; 2 is not a pass
"""

_TONE_HELP = """\
usage: track-record tone [--rules FILE] [--warn-only] [--stale-check] FILE...
       track-record tone --print-defaults

Flag hype, hedges and filler in your copy.

  --rules FILE      the rule file (default: your record folder, else the shipped rules)
  --warn-only       run only warn rules
  --stale-check     check exemptions for staleness
  --print-defaults  write the shipped rule file and exit
  -h, --help        show this summary and exit

exit: 0 no errors, 1 errors found, 2 it cannot run
"""


# The text of approve.md section 14 as revision 11 changes it, byte for byte.
_APPROVE_HELP = """\
usage: track-record approve --proposals FILE [--shown H [--yes LIST] [--no LIST [--reason N TEXT]...]]
       track-record approve --withdraw N

Show proposed claims with the old text or the statement behind them, and record your yes or no.

  --proposals FILE  the proposals to list or decide
  --shown H         the hash the listing ended with
  --yes LIST        entry numbers you approve, separated by commas
  --no LIST         entry numbers you refuse, separated by commas
  --reason N TEXT   your reason for refusing entry N (repeatable)
  --withdraw N      withdraw approved entry N of your claims list
  -h, --help        show this summary and exit

exit: 0 listed or recorded, 2 cannot run
"""

# The --list line names no file: a new record folder holds record/claims.csv and an earlier one
# claims-list.txt, and naming either sends half the users to a file they do not have.
_CLAIMS_HELP = """\
usage: track-record claims --list FILE --control TEXT [--control TEXT]...
    [--stale-check] [--check-sources] [--require-local-sources]
    [--require-approval-record] FILE...
       track-record claims --placement DECLARATION RESUME.md

Fail on any sentence your claims list has not approved.

  --list FILE      the claims list (required unless your record folder holds one)
  --control TEXT   a string each file must hold (repeatable, any one counts)
  --stale-check    also report approved entries no file uses
  --check-sources  also check each quote and statement against the file it cites
  --require-local-sources
                   like --check-sources, and fail an approved quote or statement it could not check
                   or an approved entry with no source and no statement
  --require-approval-record
                   fail an approved entry with no approval record, or with its approval withdrawn
  --placement      with a declaration and a résumé: is each approved sentence
                   under its job's heading
  -h, --help       show this summary and exit

exit: 0 every sentence approved, 1 a sentence not approved, 2 a DEAD file or cannot run;
    with --check-sources, also 1 a quote or statement not found, 2 a file cited that cannot be read;
    with --require-local-sources, also 1 an approved quote or statement unverified
        or an approved entry with no source and no statement;
    with --require-approval-record, also 1 an approved entry with no approval record
        or withdrawn
"""


_RECORD_HELP = """\
usage: track-record record [--report-only] DECLARATION
       track-record record --ingest DECLARATION PROPOSALS [--add-column] [--yes]

Check the tables of your record against the rules you declare.

  --report-only  report findings but exit 0 for them
  --ingest       file each proposed fact whose quote is in its source document;
                 without --yes, only show what would be added
  --add-column   with --ingest: add the quote column to the facts table
  --yes          with --ingest: write the facts table
  -h, --help     show this summary and exit

exit: 0 all checks OK, 1 a check found a problem, 2 a DEAD check or cannot run;
    with --ingest, 0 every row ADD or HAVE, 1 a row refused, 2 DEAD or cannot run
"""


_ABSENCE_HELP = """\
usage: track-record absence DECLARATION

Show that your listed terms appear nowhere in the files you declare.

  -h, --help  show this summary and exit

exit: 0 clean, 1 a term found, 2 DEAD or cannot run
"""


_CHANGE_PAGE_HELP = """\
usage: track-record change-page --list FILE --control TEXT [--control TEXT]...
    --postings DIR --terms FILE --placeholders FILE [--left-out-reasons FILE]
    --out FILE DRAFT

Write one page that shows what a draft changed or added, what the saved posting
asks for that it does not say, and the choices made for you: the terms searched,
your app's placeholders, how old lines were split into claims, and what was
approved. It ends with what the draft leaves out. It runs claims with
--require-local-sources and --require-approval-record, and keywords report. It
writes one new file, the page, and changes nothing else. It never says which
approved entry covers a line that passes.

  --list FILE          your claims list; its approval record beside it is read too
                       (approvals.csv for a CSV list, else approvals.tsv)
  --control TEXT       a string the draft must hold (repeatable, any one counts)
  --postings DIR       the folder of saved postings
  --terms FILE         the term table
  --placeholders FILE  the placeholders your app used, one per line; empty if none
  --left-out-reasons FILE
                       your app's reasons for leaving approved sentences out
  --out FILE           the page to write; it must not exist
  -h, --help           show this summary and exit

exit: 0 page written and every sentence approved, 1 page written and the claims
    check found a problem, 2 cannot run (no page is written)
"""


_GATHER_HELP = """\
usage: track-record gather inventory DECLARATION
       track-record gather mine DECLARATION
       track-record gather evidence DECLARATION
       track-record gather authors DIR [--ext LIST] [--head N]
                                       [--group SUBSTR ...] [--list SUBSTR]
       track-record gather fleet SNAPSHOT --prefix PREFIX [--exclude-repo NAME ...]
                                 [--snapshot-date YYYY-MM-DD] [--list]
       track-record gather add PROPOSALS [--yes]

Find out what is in the folders the declaration names, check your evidence tables, and add the jobs, sources and facts your app proposes.

  inventory   count and list the files and group identical copies; it writes one
              new file, the list, and changes nothing else
  mine        read the listed files and say which hold your declared names,
              bylines, addresses or domains; it writes nothing
  evidence    check the three tables you keep of jobs, sources and facts: that they
              point at each other, and that each fact is confirmed and graded; it
              writes nothing and reads no source

  authors     tally who created files according to @author headers, with
              dates from @created. Repeat --group to combine matching names.
              Use --list for paths, --ext for extensions and --head for characters.

  fleet       count distinct repos declaring a package with a plain string prefix
              in JSON or JSON.gz (shape A reads only node, shape B reads a repo map)
              Repeat --exclude-repo to omit repos. --list shows the sorted names.

  add         add jobs, sources and facts your app proposes, once each quote is
              found in its file

Inventory and mine never open files whose names suggest a credential.
Authors reads every matching regular file. It exits 0 with at least one header,
even if some files could not be read, and 2 with none.

  -h, --help  show this summary and exit

exit: 0 complete, 1 a file was not read, a table has a finding, a proposed line is
      refused, or no declaring repo remains, 2 DEAD or cannot run
"""


# sends and after-send run under drafts-sends.md and take application names, not a draft FILE;
# they are listed here because `drafts sends --help` and `drafts after-send --help` print this
# summary (drafts.md, revisions 4 and 6).
_DRAFTS_HELP = """\
usage: track-record drafts check FILE [--earlier COPY]
       track-record drafts extract FILE ID --out OUT [--earlier COPY] [--facts-only]
       track-record drafts journey FILE --out PAGE [--earlier COPY]
       track-record drafts sends [APP ...]
       track-record drafts after-send APP

Check the file that holds a document's versions, or write out one version.
journey writes one page that shows each change and why it was made.

  --earlier COPY  an earlier copy that must still be the start of FILE
  --out OUT       the new file extract or journey writes; it must not exist
  --facts-only    extract only: leave out headings, the Title: and Contact:
                  lines, blank lines, and in a letter the date, greeting,
                  sign-off and your own name under it
  -h, --help      show this summary and exit

exit: 0 OK, 1 a fault that check reports or extract refuses,
      2 a DEAD check or cannot run
"""


_SETUP_HELP = """\
usage: track-record setup [--folder PATH]
       track-record setup --show

Choose your record folder: ask once, write a small config naming it, and make the
folder and its four layout folders. It runs no check.

  --folder PATH  use PATH as the record folder and ask nothing
  --show         show the config and the folder each command would use
  -h, --help     show this summary and exit

config: $CTR_CONFIG_DIR/config.json, else $XDG_CONFIG_HOME/track-record/config.json,
    else ~/.config/track-record/config.json

exit: 0 done, kept or shown, 1 the folder is refused (git tracks it, or a work tree does
    not ignore it), 2 it cannot run
"""


_AB_SUBCOMMANDS = ("check", "freeze", "run", "score")

_AB_HELP = """\
usage: track-record ab check PLAN --name TEXT [--name TEXT]... [--control-name TEXT] [--live]
       track-record ab freeze PLAN
       track-record ab run PLAN [--live] [--author NAME] [--author-variant TEXT]...
       track-record ab score PLAN

Compare two versions of your copy with test readers, under a plan you freeze first.

  check PLAN         scan for names and optionally probe the readers before freezing
  freeze PLAN        check and hash the plan, its inputs and live reader programs
  run PLAN [--live]  check the hashes, run the readers and write a result
  score PLAN         score the replies again and write a new result
  -h, --help         show this summary and exit

Each subcommand also takes -h.

exit: 0 it completed, 1 a read failed or the run was cut, 2 it cannot run
For check exit codes, see check --help.
"""

_AB_FREEZE_HELP = """\
usage: track-record ab freeze PLAN

Read the plan, check its inputs and write the freeze beside it. Record hashes of live
reader programs and absolute file arguments. A missing program gives a warning.

  -h, --help  show this summary and exit

exit: 0 the freeze was written, 2 it cannot run
"""

_AB_RUN_HELP = """\
usage: track-record ab run PLAN [--live] [--author NAME] [--author-variant TEXT]...

Check the freeze and the versions, run the readers and score their replies. A plan with a
live reader (a command you name) only prints that command and the spend estimate, and
starts nothing, until you add --live.
Check recorded reader programs even for a preview, and again just before each live read.
A change during the run stops it and scores the reads already made.

  --live      start the live readers
  --author NAME          required with --live: send the name to each live reader for a prior knowledge probe
  --author-variant TEXT  also scan for this spelling (repeatable)
  The name scan folds case, accents, width, soft hyphens, control characters, extra spaces and line wraps, including a soft hyphen or hyphen at the end of a line, and refuses any line holding the name or a variant. It does not catch a name split by anything else, such as look-alike letters from another script, letters spaced apart (A d a), markup inside the name or a wrap whose next line starts with a space, or a spelling from another language; add those spellings with --author-variant. A surname alone is not matched: add it with --author-variant.
  A reader that knows the author or gives an unclear answer is labelled not blind.
  -h, --help  show this summary and exit

exit: 0 it completed, 1 a read failed or the run was cut, 2 it cannot run
"""

_AB_SCORE_HELP = """\
usage: track-record ab score PLAN

Check the freeze and score the replies in the run folder again, into a new result file.
Report reader program hashes from the freeze without checking the programs.

  -h, --help  show this summary and exit

exit: 0 it completed, 1 a read failed or the run was cut, 2 it cannot run
"""

_CHECK_HELP = """\
usage: track-record {command} check PLAN --name TEXT [--name TEXT]... [--control-name TEXT]
       [--live]

Scan the posting, documents, any lenses and built-in prompts for names before the freeze.
A prompt file of your own is not scanned.
Live probes send the supplied names to each reader's provider.

  --name TEXT          an author's name as the reader may know it, repeatable
  --control-name TEXT  a name you expect the reader to know
  --live               start the live readers after checking the spend ceiling
  -h, --help           show this summary and exit

exit: {exit_line}
"""

_AB_HELPS = {"ab": _AB_HELP, "check": _CHECK_HELP.format(command="ab", exit_line="0 no findings, 1 findings, 2 it cannot run or live readers were not probed"),
             "freeze": _AB_FREEZE_HELP, "run": _AB_RUN_HELP, "score": _AB_SCORE_HELP}

_PANEL_HELP = """\
usage: track-record panel check PLAN --name TEXT [--name TEXT]... [--control-name TEXT] [--live]
       track-record panel freeze PLAN
       track-record panel run PLAN [--live] [--author NAME] [--author-variant TEXT]...
       track-record panel score PLAN

Read one version of your copy blind through named lenses, each gated by two planted
anchors, under a plan you freeze first.

  check PLAN         scan for names and optionally probe the readers before freezing
  freeze PLAN        check and hash the plan, its inputs and live reader programs
  run PLAN [--live]  check the hashes, run the readers and write a result
  score PLAN         score the replies again and write a new result
  -h, --help         show this summary and exit

Each subcommand also takes -h.

exit: 0 it completed, 1 a read failed or the run was cut, 2 it cannot run
For check exit codes, see check --help.
"""

_PANEL_FREEZE_HELP = """\
usage: track-record panel freeze PLAN

Read the plan, check its inputs and write the freeze beside it. Record hashes of live
reader programs and absolute file arguments. A missing program gives a warning.

  -h, --help  show this summary and exit

exit: 0 the freeze was written, 2 it cannot run
"""

_PANEL_RUN_HELP = """\
usage: track-record panel run PLAN [--live] [--author NAME] [--author-variant TEXT]...

Check the freeze and the documents, run the readers and score their replies. A plan with
a live reader (a command you name) only prints that command and the spend estimate, and
starts nothing, until you add --live.
Check recorded reader programs even for a preview, and again just before each live read.
A change during the run stops it and scores the reads already made.

  --live      start the live readers
  --author NAME          send the name to each live reader for a prior knowledge probe
  --author-variant TEXT  also scan for this spelling (repeatable)
  The name scan folds case, accents, width, soft hyphens, control characters, extra spaces and line wraps, including a soft hyphen or hyphen at the end of a line, and refuses any line holding the name or a variant. It does not catch a name split by anything else, such as look-alike letters from another script, letters spaced apart (A d a), markup inside the name or a wrap whose next line starts with a space, or a spelling from another language; add those spellings with --author-variant. A surname alone is not matched: add it with --author-variant.
  A reader that knows the author or gives an unclear answer is labelled not blind.
  -h, --help  show this summary and exit

exit: 0 it completed, 1 a read failed or the run was cut, 2 it cannot run
"""

_PANEL_SCORE_HELP = """\
usage: track-record panel score PLAN

Check the freeze and score the replies in the run folder again, into a new result file.
Report reader program hashes from the freeze without checking the programs.

  -h, --help  show this summary and exit

exit: 0 it completed, 1 a read failed or the run was cut, 2 it cannot run
"""

_PANEL_HELPS = {"panel": _PANEL_HELP, "check": _CHECK_HELP.format(command="panel", exit_line="0 no findings, 1 findings, 2 it cannot run or live readers were not probed"),
                "freeze": _PANEL_FREEZE_HELP, "run": _PANEL_RUN_HELP, "score": _PANEL_SCORE_HELP}

_PACKET_HELPS = {"packet": """\
usage: track-record packet freeze PLAN
       track-record packet run PLAN [--live] [--author NAME] [--author-variant TEXT]...
       track-record packet score PLAN

Read a packet, the documents you send together for one posting, through lenses you write.
Each lens also reads control packets; it counts for a rule only when the controls that
rule needs fired.

For a fake plan, use a reader line and fake-reader rules like these:

  readers:
    reader-1 | fake | cost 1
  fake-reader:
    score-letter 8
    score-letter containing "Dear Tollgate Ferry crew office," 3
    repeat | write "letter repeats the resume's scheduling claim" in REPEATS

A fake plan runs without --live. See docs/guides/packet.md for the complete example.
With series, a scored round records its verdicts in the named series file.

  freeze PLAN  check the plan and hash it with every file it names
  run PLAN     run the readers, score the replies and write a result
  score PLAN   score the replies in the run folder again

  -h, --help   show this summary and exit
""", "freeze": """\
usage: track-record packet freeze PLAN

Read the plan, check its inputs and write the freeze beside it. Record hashes of live
reader programs and absolute file arguments. A missing program gives a warning. The plan
must have at least one rule.

  -h, --help  show this summary and exit

exit: 0 the freeze was written, 2 it cannot run
""", "run": """\
usage: track-record packet run PLAN [--live] [--author NAME] [--author-variant TEXT]...

Check the freeze, run the readers and score their replies. A plan with a live reader (a
command you name) only prints that command and the spend estimate, says "not run", and
starts and writes nothing, until you add --live. A fake plan runs without --live.
An actual run creates manifest.tsv from the parts it reads.

  --live      start the live readers
  --author NAME          send the name to each live reader for a prior knowledge probe
  --author-variant TEXT  also scan for this spelling (repeatable)
  The name scan folds case, accents, width, soft hyphens, control characters, extra spaces and line wraps, including a soft hyphen or hyphen at the end of a line, and refuses any line holding the name or a variant. It does not catch a name split by anything else, such as look-alike letters from another script, letters spaced apart (A d a), markup inside the name or a wrap whose next line starts with a space, or a spelling from another language; add those spellings with --author-variant. A surname alone is not matched: add it with --author-variant.
  A reader that knows the author or gives an unclear answer is labelled not blind.
  -h, --help  show this summary and exit

exit: 0 it completed or was a preview, 1 a read failed, the run was cut, no read was
valid or a series write failed, 2 it was refused or stopped early
""", "score": """\
usage: track-record packet score PLAN

Check the freeze, run record and manifest.tsv, and score the replies again into a new
result file. A round already recorded in the series file leaves the series as it was.

  -h, --help  show this summary and exit

exit: 0 it completed, 1 a read failed, the run was cut, no read was valid or a series
write failed, 2 it was refused or the run had stopped early
"""}

# The plan commands share a command line and option parser.
_PLAN_COMMANDS = {"ab": (ab, _AB_HELPS), "panel": (panel, _PANEL_HELPS),
                  "packet": (packet, _PACKET_HELPS)}


def _asks_for_help(args, value_options=(), not_values=()):
    """True when an argument before the end of the options is exactly -h or --help. It wins
    over every other argument, even one standing where an option expects its value. The
    options end at the first ``--`` that is not an option's value; value_options and
    not_values mirror the parser (a value is taken unless it is one of not_values)."""
    i = 0
    while i < len(args):
        arg = args[i]
        i += 1
        if arg in ("-h", "--help"):
            return True
        if arg == "--":
            return False
        if arg in value_options and i < len(args) and args[i] not in not_values:
            if args[i] in ("-h", "--help"):
                return True
            i += 1
    return False


def _parse_setup(args):
    """Parse the options of ``setup``. Raises _OptionError on any problem."""
    if _asks_for_help(args, ("--folder",), ("--folder", "--show")):
        return {"help": True}
    folder = None
    show = False
    i = 0
    while i < len(args):
        arg = args[i]
        i += 1
        if arg == "--" or not arg.startswith("-") or arg == "-":
            extra = args[i:] if arg == "--" else [arg]
            if arg == "--" and not extra:
                break
            raise _OptionError("setup: extra argument %s" % barred.printed_path(extra[0]))
        name, equals, value = arg.partition("=")
        if name == "--show":
            if equals:
                raise _OptionError("setup: --show takes no value")
            if show:
                raise _OptionError("setup: --show given twice")
            show = True
            continue
        if name != "--folder":
            raise _OptionError("setup: unknown option %s" % barred.printed_path(name))
        if folder is not None:
            raise _OptionError("setup: --folder given twice")
        if not equals:
            if i >= len(args) or args[i].startswith("-") or args[i] == "":
                raise _OptionError("setup: --folder needs a value")
            value = args[i]
            i += 1
        elif value == "":
            raise _OptionError("setup: --folder needs a value")
        folder = value
    if show and folder is not None:
        raise _OptionError("setup: --show allows no other option")
    return {"folder": folder, "show": show}


def _main_setup(args, environ):
    try:
        opts = _parse_setup(args)
    except _OptionError as exc:
        _err("cannot run: %s\n" % exc)
        return 2
    if opts.get("help"):
        _out(_SETUP_HELP)
        return 0
    try:
        if opts["show"]:
            return setup_cmd.show(_out, _err, environ)
        return setup_cmd.run(opts["folder"], _out, _err, environ)
    except KeyboardInterrupt:
        _err("cannot run: setup: interrupted\n")
        return 2


def _parse_barred(args):
    """Parse the options of ``barred``. Raises _OptionError on any problem."""
    if _asks_for_help(args, _BARRED_VALUE_OPTIONS, _BARRED_OPTIONS):
        return {"help": True}
    found = {"list": None, "controls": [], "strip": False, "min_chars": 500,
             "links": False}
    seen = set()
    files = []
    i = 0
    while i < len(args):
        arg = args[i]
        i += 1
        if arg == "--":
            files.extend(args[i:])
            break
        if not arg.startswith("-") or arg == "-":
            files.append(arg)
            continue
        name, equals, value = arg.partition("=")
        if name == "--strip-comments":
            if equals:
                raise _OptionError("--strip-comments takes no value")
            found["strip"] = True
            continue
        if name == "--links-required":
            if equals:
                raise _OptionError("--links-required takes no value")
            found["links"] = True
            continue
        if name not in _BARRED_VALUE_OPTIONS:
            raise _OptionError("unknown option")
        if not equals:
            if i >= len(args) or args[i] in _BARRED_OPTIONS:
                raise _OptionError("%s needs a value" % name)
            value = args[i]
            i += 1
        if name in ("--list", "--min-chars"):
            if name in seen:
                raise _OptionError("%s given twice" % name)
            seen.add(name)
        if name == "--list":
            found["list"] = value
        elif name == "--control":
            found["controls"].append(value)
        else:
            if not re.fullmatch(r"[0-9]+", value):
                raise _OptionError("--min-chars must be a whole number, 0 or more")
            significant = value.lstrip("0")
            if len(significant) > 18:
                raise _OptionError("--min-chars is too large (at most 18 digits)")
            found["min_chars"] = int(significant or "0")
    found["files"] = files
    return found


def _main_barred(args, environ):
    try:
        opts = _parse_barred(args)
    except _OptionError as exc:
        _err("cannot run: %s\n" % exc)
        return 2
    if opts.get("help"):
        _out(_BARRED_HELP)
        return 0
    if _newer_given(opts["list"], *opts["files"]):
        return 2
    list_path = opts["list"]
    if list_path is None:
        list_path, refused = _list_from_variable(environ)
        if refused:
            return 2
    if list_path is None:
        found, failed = _config_paths(environ, ("barred-list.txt",))
        if failed:
            return 2
        list_path = found.get("barred-list.txt")
    result = barred.run(list_path=list_path, files=opts["files"],
                        controls=opts["controls"], strip_comments=opts["strip"],
                        min_chars=opts["min_chars"], links_required=opts["links"])
    if not result.ran:
        _err(result.error + "\n")
        return result.exit_code
    _out(result.text)
    return result.exit_code


_WRAPPED_VALUE_OPTIONS = ("--control", "--source")


def _parse_wrapped(args):
    """Parse the options of ``wrapped-compounds`` as ``barred``'s are parsed. Raises
    _OptionError on any problem; an unknown option outranks a missing value, then
    ``--control`` without one, then ``--source`` without one, then a second ``--source``."""
    if _asks_for_help(args, _WRAPPED_VALUE_OPTIONS, _WRAPPED_VALUE_OPTIONS):
        return {"help": True}
    controls = []
    sources = []
    files = []
    missing = set()
    given = 0
    i = 0
    while i < len(args):
        arg = args[i]
        i += 1
        if arg == "--":
            files.extend(args[i:])
            break
        if not arg.startswith("-") or arg == "-":
            files.append(arg)
            continue
        name, equals, value = arg.partition("=")
        if name not in _WRAPPED_VALUE_OPTIONS:
            raise _OptionError("unknown option")
        if name == "--source":
            given += 1
        if not equals:
            if i >= len(args) or args[i] in _WRAPPED_VALUE_OPTIONS:
                missing.add(name)
                continue
            value = args[i]
            i += 1
        (controls if name == "--control" else sources).append(value)
    for name in _WRAPPED_VALUE_OPTIONS:
        if name in missing:
            raise _OptionError("%s needs a value" % name)
    if given > 1:
        raise _OptionError("--source given twice")
    found = {"controls": controls, "files": files}
    if sources:
        found["source"] = sources[0]
    return found


def _main_wrapped(args):
    """No configuration is read: the only inputs are the arguments and the files."""
    try:
        opts = _parse_wrapped(args)
    except _OptionError as exc:
        _err("cannot run: %s\n" % exc)
        return 2
    if opts.get("help"):
        _out(_WRAPPED_HELP)
        return 0
    result = wrapped_compounds.run(files=opts["files"], controls=opts["controls"],
                                   source=opts.get("source"))
    if not result.ran:
        _err(result.error + "\n")
        return result.exit_code
    _out(result.text)
    return result.exit_code


_PAGE_BUDGET_LIMITS = ("--max-pages", "--max-bullet-lines", "--warn-bullet-lines")
_PAGE_BUDGET_VALUE_OPTIONS = ("--control", "--mark") + _PAGE_BUDGET_LIMITS


_AUTHORSHIP_HELP = """\
usage: track-record authorship --email ADDRESS [--email ADDRESS]... REPO...
       track-record authorship --list-identities REPO...

Count commits, lines changed and surviving lines at HEAD in local Git repositories.

  --email ADDRESS    match a whole author address, ignoring case (repeatable)
  --list-identities  list the raw author addresses instead of counting; this prints
                     every address in the history, other people's too, and the
                     output stays in your terminal and any transcript
  -h, --help         show this summary and exit

exit: 0 result, 2 DEAD or cannot run
"""


def _parse_authorship(args):
    if _asks_for_help(args):
        return {"help": True}
    repos = []
    emails = []
    listing = False
    args = iter(args)
    for arg in args:
        if arg == "--":
            repos.extend(args)
            break
        if arg == "--list-identities":
            if listing:
                raise _OptionError("--list-identities given twice")
            listing = True
        elif arg == "--email" or arg.startswith("--email="):
            value = next(args, "") if arg == "--email" else arg.partition("=")[2]
            if value.startswith("-") or not re.fullmatch(r"[^@\s<>]+@[^@\s<>]+", value):
                raise _OptionError("--email needs a whole address")
            emails.append(value.casefold())
        elif arg.startswith("-"):
            raise _OptionError("unknown authorship option")
        else:
            repos.append(arg)
    if not repos or not all(repos):
        raise _OptionError("authorship needs a local repository")
    if listing == bool(emails):
        raise _OptionError("give --email or --list-identities, but not both")
    return dict(repos=repos, emails=emails, listing=listing)


def _main_authorship(args):
    try:
        opts = _parse_authorship(args)
    except _OptionError as exc:
        _err("cannot run: %s\n" % exc)
        return 2
    if opts.get("help"):
        _out(_AUTHORSHIP_HELP)
        return 0
    if _newer_given(*opts["repos"]):
        return 2
    result = authorship.run(**opts)
    if not result.ran:
        _err(result.error + "\n")
    else:
        _out(result.text)
    return result.exit_code


def _parse_page_budget(args):
    """Parse the options of ``page-budget``; a limit given twice is refused, as ``parse``
    refuses a repeated single option. The values are checked by the run. Raises _OptionError
    on any problem."""
    # "-" and "*" are marks, so a value may be a lone "-"; only another option is no value.
    if _asks_for_help(args, _PAGE_BUDGET_VALUE_OPTIONS, _PAGE_BUDGET_VALUE_OPTIONS):
        return {"help": True}
    found = {"controls": [], "marks": [], "files": [], "max_pages": None,
             "max_bullet_lines": None, "warn_bullet_lines": None}
    seen = set()
    i = 0
    while i < len(args):
        arg = args[i]
        i += 1
        if arg == "--":
            found["files"].extend(args[i:])
            break
        if not arg.startswith("-") or arg == "-":
            found["files"].append(arg)
            continue
        name, equals, value = arg.partition("=")
        if name not in _PAGE_BUDGET_VALUE_OPTIONS:
            raise _OptionError("unknown option %s" % barred.printed_path(arg))
        if not equals:
            if i >= len(args) or args[i] in _PAGE_BUDGET_VALUE_OPTIONS:
                raise _OptionError("%s needs a value" % name)
            value = args[i]
            i += 1
        if name in ("--control", "--mark"):
            found[name[2:] + "s"].append(value)
            continue
        if name in seen:
            raise _OptionError("%s given twice" % name)
        seen.add(name)
        found[name[2:].replace("-", "_")] = value
    return found


def _main_page_budget(args):
    """No configuration is read: the only inputs are the arguments and the files."""
    try:
        opts = _parse_page_budget(args)
    except _OptionError as exc:
        _err("cannot run: %s\n" % exc)
        return 2
    if opts.get("help"):
        _out(_PAGE_BUDGET_HELP)
        return 0
    if _newer_given(*opts["files"]):
        return 2
    result = page_budget.run(**opts)
    if not result.ran:
        _err(result.error + "\n")
        return result.exit_code
    _out(result.text)
    return result.exit_code


_SAVE_POSTING_VALUE_OPTIONS = ("--url", "--fetched-at")
_SAVE_POSTING_FLAGS = ("--keep-path", "--keep-query")

_SAVE_POSTING_HELP = """\
usage: track-record save-posting FILE [--url ADDRESS [--keep-path [--keep-query]]]
    [--fetched-at TIME]

Writes FILE.meta.json beside a saved posting FILE, so that keywords can read
it with no hand-made hash. FILE is one existing plain-text file whose name
ends in .txt, no larger than 1 MiB. It makes no network call, never changes
FILE, and never replaces a sidecar that is already there: to accept an edit
on purpose, remove the old sidecar first.

  --url ADDRESS    the https address you got the posting from. By default only
                   the scheme and host are stored (and the port, when it is
                   not 443): the path, the query string and the fragment are
                   dropped, and the output says so by count. Without --url
                   the source is recorded as pasted.
  --keep-path      store the path too. A path can name a person; the checks
                   on a kept path look for tokens and do not detect names.
                   Needs --url.
  --keep-query     keep the query string and the fragment as given; prints
                   one warning. Needs --keep-path.
  --fetched-at TIME
                   when you saved the posting, YYYY-MM-DDTHH:MM:SSZ in UTC.
                   Needs --url. Without it the time of the write is used.

After the sidecar is written, "track-record keywords demand --postings FOLDER
--terms TERMS_FILE" reads every posting in the folder.

Without --help, exit 0 means the sidecar was written; 2 means nothing was written.
"""


def _parse_save_posting(args):
    """Parse the command line of ``save-posting``; raises _OptionError on any problem. An
    argument is never put in a message: ``--url`` can hold a secret."""
    if _asks_for_help(args, _SAVE_POSTING_VALUE_OPTIONS, _SAVE_POSTING_VALUE_OPTIONS):
        return {"help": True}
    found = {"files": [], "url": None, "fetched_at": None, "keep_path": False,
             "keep_query": False}
    seen = set()
    i = 0
    while i < len(args):
        arg = args[i]
        i += 1
        if arg == "--":
            found["files"].extend(args[i:])
            break
        if not arg.startswith("-") or arg == "-":
            found["files"].append(arg)
            continue
        name, equals, value = arg.partition("=")
        if name in _SAVE_POSTING_FLAGS:
            if equals:
                raise _OptionError("%s takes no value" % name)
            if name in seen:
                raise _OptionError("%s given twice" % name)
            seen.add(name)
            found[name[2:].replace("-", "_")] = True
            continue
        if name not in _SAVE_POSTING_VALUE_OPTIONS:
            raise _OptionError("unknown option")
        if not equals:
            if i >= len(args) or args[i] in _SAVE_POSTING_VALUE_OPTIONS:
                raise _OptionError("%s needs a value" % name)
            value = args[i]
            i += 1
        if name in seen:
            raise _OptionError("%s given twice" % name)
        seen.add(name)
        found[name[2:].replace("-", "_")] = value
    if len(found["files"]) != 1:
        raise _OptionError("save-posting takes one FILE")
    return found


def _main_save_posting(args):
    """No configuration is read: the only inputs are the arguments and the posting file."""
    try:
        opts = _parse_save_posting(args)
    except _OptionError as exc:
        _err("cannot run: %s\n" % exc)
        return 2
    if opts.get("help"):
        _out(_SAVE_POSTING_HELP)
        return 0
    result = save_posting.run(opts["files"][0], url=opts["url"], keep_path=opts["keep_path"],
                              keep_query=opts["keep_query"], fetched_at=opts["fetched_at"])
    if result.error is not None:
        _err(result.error + "\n")
        return result.exit_code
    for notice in result.notices:
        _err(notice + "\n")
    return result.exit_code


def _main_build(args, environ):
    parser = _Parser(prog="track-record build", allow_abbrev=False,
                     description=("Build and check a PDF from one Markdown source. build makes a "
                                  "PDF from the Markdown you already have and leaves that file "
                                  "as it is. For an application, finish makes the two files to "
                                  "send, the Markdown and the PDF, and checks one against the "
                                  "other."))
    parser.add_argument("source", metavar="SOURCE.md")
    parser.add_argument("--out", required=True, metavar="FILE.pdf",
                        help="write the PDF to this path")
    parser.add_argument("--max-pages", metavar="N", help="check the PDF against a page limit")
    parser.add_argument("--force", action="store_true", help="allow replacing existing output")
    parser.add_argument("--renderer", choices=("builtin", "chrome"), default="builtin",
                        help="builtin needs nothing installed (default); chrome uses a local "
                             "Chrome or Chromium")
    parser.add_argument("--stylesheet", metavar="FILE",
                        help="apply local CSS with --renderer chrome (UTF-8, up to 64 KiB)")
    parser.add_argument("--title-hash", action="store_true",
                        help="add the first 8 hex digits of the source file's SHA-256 to the "
                             "PDF title")
    parser.add_argument("--font", metavar="FONT",
                        help="with --stylesheet, embed this font as the family ctr-font (.ttf, "
                             ".otf, .woff or .woff2, up to 5 MiB, in the stylesheet's folder or "
                             "below)")
    parser.add_argument("--font-bold", metavar="FONT",
                        help="with --font, the bold weight of ctr-font")
    parser.add_argument("--bold", metavar="LIST",
                        help="with --stylesheet, bold the terms of this .txt file, one a line, "
                             "in bullets and paragraphs")
    try:
        opts = parser.parse_args(args)
    except SystemExit as exc:
        return exc.code
    if _newer_given(opts.source, opts.out, opts.stylesheet):
        return 2
    result = build.run(source=opts.source, out=opts.out, max_pages=opts.max_pages,
                       force=opts.force, environ=environ, renderer=opts.renderer,
                       stylesheet=opts.stylesheet, title_hash=opts.title_hash, font=opts.font,
                       font_bold=opts.font_bold, bold=opts.bold)
    if result.text:
        _out(result.text)
    if result.error:
        _err(result.error + "\n")
    return result.exit_code


def _parse_ready(args):
    """Parse the options of ``ready``. Raises _OptionError on any problem; an unknown option
    outranks a missing value."""
    if _asks_for_help(args):
        return {"help": True}
    controls = []
    sheets = []
    missing = None
    i = 0
    while i < len(args):
        arg = args[i]
        i += 1
        if arg == "--":
            sheets.extend(args[i:])
            break
        if not arg.startswith("-") or arg == "-":
            sheets.append(arg)
            continue
        name, equals, value = arg.partition("=")
        if name != "--control":
            raise _OptionError("unknown option %s" % barred.printed_path(name))
        if not equals:
            if i >= len(args) or (args[i].startswith("-") and args[i] != "-"):
                missing = missing or _OptionError("--control needs a value")
                continue
            value = args[i]
            i += 1
        controls.append(value)
    if missing is not None:
        raise missing
    if not sheets:
        raise _OptionError("ready needs a SHEET file")
    if len(sheets) > 1:
        raise _OptionError("ready takes one SHEET file, not several")
    return {"controls": controls, "sheet": sheets[0]}


def _main_ready(args, environ):
    try:
        opts = _parse_ready(args)
    except _OptionError as exc:
        _err("cannot run: %s\n" % exc)
        return 2
    if opts.get("help"):
        _out(_READY_HELP)
        return 0
    if _newer_given(opts["sheet"]):
        return 2
    try:
        defaults = config.load_defaults(environ)
    except config.ConfigError as exc:
        _err(exc.line() + "\n")
        return 2
    names = None
    list_path, refused = _list_from_variable(environ)
    if refused:
        return 2
    if defaults is not None:
        if ready.held(defaults.path(ready.NAMES_FILE)):
            names = defaults.path(ready.NAMES_FILE)
            _err(defaults.using(ready.NAMES_FILE) + "\n")
        if list_path is None and ready.held(defaults.path("barred-list.txt")):
            list_path = defaults.path("barred-list.txt")
            _err(defaults.using("barred-list.txt") + "\n")
    result = ready.run(sheet=opts["sheet"], names=names, list_path=list_path,
                       controls=opts["controls"])
    if not result.ran:
        _err(result.error + "\n")
        return result.exit_code
    _out(result.text)
    return result.exit_code


_ANSWERS_HELP = """\
usage: track-record answers check [--today YYYY-MM-DD] [--company NAME] [FILE]

Check a table of standing answers (record/standing-answers.csv) and count what
it would fill: one REFUSED line for each row that breaks a rule, one EXPIRED
line for each approved row whose expires_on day has come, then one count line:
filled, asked, left open, expired and refused. Expired rows are among the asked
rows; left open rows are counted apart. Control and format characters in a cell
are printed as escapes.

FILE is the table; without it, record/standing-answers.csv in the record
folder that setup chose is read.

  --today YYYY-MM-DD  judge expiry on this day instead of today (UTC)
  --company NAME      the application's company: a per_company row is filled
                      only when its key is per_company:NAME (letter case
                      ignored); without --company, every per_company row is
                      asked

It reads one file, writes nothing and fills nothing.

exit status: 0 no row refused, 1 a row refused, 2 cannot run

For one application's form questions: track-record answers form --help
"""

_ANSWERS_FORM_HELP = """\
usage: track-record answers form APPLICATION [--today YYYY-MM-DD]

Show which of a form's questions have a saved answer. Reads
form-questions.txt in the application's folder. Fills and sends nothing.
"""


def _parse_answers_form(args):
    """(APPLICATION, today) of ``answers form``. Raises _OptionError on any problem."""
    positional = []
    today = None
    i = 0
    while i < len(args):
        arg = args[i]
        i += 1
        if arg == "--":
            positional.extend(args[i:])
            break
        if not arg.startswith("-") or arg == "-":
            positional.append(arg)
            continue
        name, equals, value = arg.partition("=")
        if name != "--today":
            raise _OptionError("unknown option %s" % barred.printed_path(name))
        if not equals:
            if i >= len(args):
                raise _OptionError("--today needs a day as YYYY-MM-DD")
            value = args[i]
            i += 1
        today = answers.day(value)
        if today is None:
            raise _OptionError("--today %s is not a day as YYYY-MM-DD"
                               % barred.printed_path(value))
    if not positional:
        raise _OptionError("answers form needs an APPLICATION")
    if len(positional) > 1:
        raise _OptionError("answers form takes one APPLICATION, not several")
    return positional[0], today


def _main_answers_form(args, environ):
    # Help is the form's own help here, and the answers help only for check and bare answers.
    if _asks_for_help(args):
        _out(_ANSWERS_FORM_HELP)
        return 0
    try:
        path, today = _parse_answers_form(args)
    except _OptionError as exc:
        _err("cannot run: %s\n" % exc)
        return 2
    result = answers.form(path, environ, today=today)
    if not result.ran:
        _err(result.error + "\n")
        return result.exit_code
    _out(result.text)
    return result.exit_code


def _parse_answers(args):
    """Parse the command line of ``answers``. Raises _OptionError on any problem."""
    if _asks_for_help(args):
        return {"help": True}
    if not args:
        raise _OptionError("answers needs a subcommand: check or form")
    if args[0] != "check":
        raise _OptionError("unknown subcommand %s; answers has two: check and form"
                           % barred.printed_path(args[0]))
    files = []
    today = None
    company = None
    i = 1
    while i < len(args):
        arg = args[i]
        i += 1
        if arg == "--":
            files.extend(args[i:])
            break
        if not arg.startswith("-") or arg == "-":
            files.append(arg)
            continue
        name, equals, value = arg.partition("=")
        if name not in ("--today", "--company"):
            raise _OptionError("unknown option %s" % barred.printed_path(name))
        if not equals:
            if i >= len(args):
                raise _OptionError("--today needs a day as YYYY-MM-DD" if name == "--today"
                                   else "--company needs a name")
            value = args[i]
            i += 1
        if name == "--company":
            if value == "":
                raise _OptionError("--company needs a name")
            company = value
            continue
        today = answers.day(value)
        if today is None:
            raise _OptionError("--today %s is not a day as YYYY-MM-DD"
                               % barred.printed_path(value))
    if len(files) > 1:
        raise _OptionError("answers check takes one FILE, not several")
    return {"file": files[0] if files else None, "today": today, "company": company}


def _main_answers(args, environ):
    if args[:1] == ["form"]:
        return _main_answers_form(args[1:], environ)
    try:
        opts = _parse_answers(args)
    except _OptionError as exc:
        _err("cannot run: %s\n" % exc)
        return 2
    if opts.get("help"):
        _out(_ANSWERS_HELP)
        return 0
    path = opts["file"]
    if path is None:
        found, failed = _config_paths(environ, [answers.FILE_NAME])
        if failed:
            return 2
        if not found:
            _err("cannot run: answers check needs a FILE, or a record folder chosen with "
                 "track-record setup\n")
            return 2
        path = found[answers.FILE_NAME]
    result = answers.run(path, today=opts["today"], company=opts["company"])
    if not result.ran:
        _err(result.error + "\n")
        return result.exit_code
    _out(result.text)
    return result.exit_code


_PARSE_VALUE_OPTIONS = ("--name", "--contact", "--sections", "--min-page-chars", "--source")


def _parse_options(args):
    """Parse the options of ``parse`` (usage errors 1 to 3 of its spec, left to right). The
    checks of the values are the run's. Raises _OptionError on any problem."""
    if _asks_for_help(args, _PARSE_VALUE_OPTIONS, _PARSE_VALUE_OPTIONS):
        return {"help": True}
    found = {"name": None, "contacts": [], "sections": None, "min_page_chars": None,
             "source": None, "files": []}
    seen = set()
    i = 0
    while i < len(args):
        arg = args[i]
        i += 1
        if arg == "--":
            found["files"].extend(args[i:])
            break
        if not arg.startswith("-") or arg == "-":
            found["files"].append(arg)
            continue
        name, equals, value = arg.partition("=")
        if name not in _PARSE_VALUE_OPTIONS:
            raise _OptionError("unknown option %s" % barred.printed_path(arg))
        if not equals:
            if i >= len(args) or args[i] in _PARSE_VALUE_OPTIONS:
                raise _OptionError("%s needs a value" % name)
            value = args[i]
            i += 1
        if name == "--contact":
            found["contacts"].append(value)
            continue
        if name in seen:
            raise _OptionError("%s given twice" % name)
        seen.add(name)
        found[name[2:].replace("-", "_")] = value
    return found


def _main_parse(args):
    """No configuration is read: the only inputs are the arguments and the files."""
    try:
        opts = _parse_options(args)
    except _OptionError as exc:
        _err("cannot run: %s\n" % exc)
        return 2
    if opts.get("help"):
        _out(_PARSE_HELP)
        return 0
    if _newer_given(opts["source"], *opts["files"]):
        return 2
    result = parse.run(files=opts["files"], name=opts["name"], contacts=opts["contacts"],
                       sections=opts["sections"], min_page_chars=opts["min_page_chars"],
                       source=opts["source"])
    if not result.ran:
        _err(result.error + "\n")
        return result.exit_code
    _out(result.text)
    return result.exit_code


_APPROVE_OPTIONS = ("--proposals", "--shown", "--yes", "--no", "--reason", "--withdraw")
# An entry number as approve.md sections 5 and 6 write it: no sign, space or leading zero.
_APPROVE_NUMBER = re.compile(r"[1-9][0-9]*")


def _parse_approve(args):
    """Parse the options of ``approve``. Raises _OptionError on any problem; an unknown option
    outranks a missing value. Returns {option name without dashes: value or None}, with
    ``yes`` and ``no`` as lists. Whether --shown goes with --yes or --no is not asked here:
    approve.md section 9 ranks that after the files are read.

    A separate token that looks like an option is never a value, so a mistyped option is
    reported instead of being read as a file name; ``--name=value`` takes any value."""
    dashed = [arg for arg in args if arg.startswith("-") and arg != "-"]
    if _asks_for_help(args, _APPROVE_OPTIONS, dashed):
        return {"help": True}
    given = {}
    extra = []
    missing = None
    i = 0
    while i < len(args):
        arg = args[i]
        i += 1
        if arg == "--":
            extra.extend(args[i:])
            break
        if not arg.startswith("-") or arg == "-":
            extra.append(arg)
            continue
        name, equals, value = arg.partition("=")
        if name not in _APPROVE_OPTIONS:
            raise _OptionError("unknown option %s" % barred.printed_path(name))
        if name == "--reason":
            # Two values, N then TEXT; with --reason=N, N is the value and TEXT the next token.
            # As for the other options, a separate token that looks like an option is no value.
            if equals:
                number = value
            elif i < len(args) and not (args[i].startswith("-") and args[i] != "-"):
                number = args[i]
                i += 1
            else:
                missing = missing or _OptionError("--reason needs a value")
                continue
            if i >= len(args) or (args[i].startswith("-") and args[i] != "-"):
                missing = missing or _OptionError("--reason needs a value")
                continue
            given.setdefault(name, []).append((number, args[i]))
            i += 1
            continue
        if not equals:
            if i >= len(args) or (args[i].startswith("-") and args[i] != "-"):
                missing = missing or _OptionError("%s needs a value" % name)
                continue
            value = args[i]
            i += 1
        given.setdefault(name, []).append(value)
    if missing is not None:
        raise missing
    if extra:
        raise _OptionError("approve: extra argument %s" % barred.printed_path(extra[0]))
    if "--withdraw" in given and len(given) > 1:
        raise _OptionError("--withdraw takes no other option")
    if "--withdraw" not in given and "--proposals" not in given:
        raise _OptionError("approve needs --proposals FILE")
    for name in _APPROVE_OPTIONS:
        # --reason may be given many times, once for each number; approve.decide checks them.
        if name != "--reason" and len(given.get(name, ())) > 1:
            raise _OptionError("%s given twice" % name)
    found = dict((name[2:], given[name][0] if name in given else None)
                 for name in _APPROVE_OPTIONS if name != "--reason")
    found["reason"] = given.get("--reason")  # a list of (N, TEXT) pairs in the order given, or None
    for name in ("yes", "no"):
        if found[name] is None:
            continue
        found[name] = found[name].split(",")
        if not all(_APPROVE_NUMBER.fullmatch(number) for number in found[name]):
            raise _OptionError("--%s needs numbers separated by single commas" % name)
    if found["withdraw"] is not None and not _APPROVE_NUMBER.fullmatch(found["withdraw"]):
        raise _OptionError("--withdraw needs one number")
    return found


def _main_approve(args, environ):
    try:
        opts = _parse_approve(args)
    except _OptionError as exc:
        _err("cannot run: %s\n" % exc)
        return 2
    if opts.get("help"):
        _out(_APPROVE_HELP)
        return 0
    if _newer_given(opts["proposals"]):
        return 2
    # No "using" line: a refusal is one line on standard error (approve.md section 9).
    try:
        defaults = config.load_defaults(environ)
    except config.ConfigError as exc:
        _err(exc.line() + "\n")
        return 2
    if defaults is None:
        _err("cannot run: no record folder is set up; %s\n" % config.fix_text())
        return 2
    if opts["withdraw"] is not None:
        result = approve.withdraw(folder=defaults.folder, number=opts["withdraw"],
                                  environ=environ)
    elif all(opts[name] is None for name in ("shown", "yes", "no", "reason")):
        # A reason alone is not a listing: it goes to decide, which refuses it.
        result = approve.run(proposals=opts["proposals"], folder=defaults.folder)
    else:
        result = approve.decide(proposals=opts["proposals"], folder=defaults.folder,
                                shown=opts["shown"], yes=opts["yes"], no=opts["no"],
                                reason=opts["reason"], environ=environ)
    if not result.ran:
        _err(result.error + "\n")
        return result.exit_code
    _out(result.text)
    return result.exit_code


def _parse_claims(args):
    """Parse the options of ``claims``. Raises _OptionError on any problem."""
    if _asks_for_help(args, _CLAIMS_VALUE_OPTIONS, _CLAIMS_OPTIONS):
        return {"help": True}
    found = {"list": None, "controls": [], "stale_check": False, "check_sources": False,
             "require_local_sources": False, "require_approval_record": False, "files": []}
    list_given = False
    i = 0
    while i < len(args):
        arg = args[i]
        i += 1
        if arg == "--":
            found["files"].extend(args[i:])
            break
        if not arg.startswith("-") or arg == "-":
            found["files"].append(arg)
            continue
        name, equals, value = arg.partition("=")
        if name == "--stale-check" and not equals:
            found["stale_check"] = True
            continue
        if name == "--check-sources" and not equals:
            found["check_sources"] = True
            continue
        if name == "--require-local-sources" and not equals:
            found["require_local_sources"] = True
            continue
        if name == "--require-approval-record" and not equals:
            found["require_approval_record"] = True
            continue
        if name not in _CLAIMS_VALUE_OPTIONS:
            raise _OptionError("unknown option %s" % barred.printed_path(arg))
        if not equals:
            if i >= len(args) or args[i] in _CLAIMS_OPTIONS:
                raise _OptionError("%s needs a value" % name)
            value = args[i]
            i += 1
        if name == "--list":
            if list_given:
                raise _OptionError("--list given twice")
            list_given = True
            found["list"] = value
        else:
            found["controls"].append(value)
    return found


def _main_claims(args, environ):
    # ``claims --placement DECLARATION RESUME.md`` and nothing else: a third word that starts
    # with a hyphen, -h and --help included, leaves the line to the parser below.
    if (len(args) == 3 and args[0] == "--placement"
            and not any(arg.startswith("-") for arg in args[1:])):
        if _newer_given(args[1], args[2]):
            return 2
        result = placement.run(args[1], args[2])
        if not result.ran:
            _err(result.error + "\n")
            return result.exit_code
        _out(result.text)
        return result.exit_code
    try:
        opts = _parse_claims(args)
    except _OptionError as exc:
        _err("cannot run: %s\n" % exc)
        return 2
    if opts.get("help"):
        _out(_CLAIMS_HELP)
        return 0
    if _newer_given(opts["list"], *opts["files"]):
        return 2
    list_path = opts["list"]
    if list_path is None:
        found, failed = _config_paths(environ, ("claims-list.txt",))
        if failed:
            return 2
        list_path = found.get("claims-list.txt")
    result = claims.run(list_path=list_path, files=opts["files"],
                        controls=opts["controls"], stale_check=opts["stale_check"],
                        check_sources=opts["check_sources"],
                        require_local_sources=opts["require_local_sources"],
                        require_approval_record=opts["require_approval_record"])
    if not result.ran:
        _err(result.error + "\n")
        return result.exit_code
    _out(result.text)
    return result.exit_code


def _parse_record(args):
    """Parse the command line of ``record``. Raises _OptionError on any problem."""
    if _asks_for_help(args):
        return {"help": True}
    report_only = False
    declarations = []
    i = 0
    while i < len(args):
        arg = args[i]
        i += 1
        if arg == "--":
            declarations.extend(args[i:])
            break
        if not arg.startswith("-") or arg == "-":
            declarations.append(arg)
            continue
        name, equals, _value = arg.partition("=")
        if name != "--report-only":
            raise _OptionError("unknown option %s" % barred.printed_path(name))
        if equals:
            raise _OptionError("--report-only takes no value")
        report_only = True
    if not declarations:
        raise _OptionError("record needs a DECLARATION file")
    if len(declarations) > 1:
        raise _OptionError("record takes one DECLARATION file, not several")
    return {"declaration": declarations[0], "report_only": report_only}


def _parse_ingest(args):
    """Parse the words after ``record --ingest``. Raises _OptionError on any problem."""
    paths = []
    flags = set()
    i = 0
    while i < len(args):
        arg = args[i]
        i += 1
        if arg == "--":
            paths.extend(args[i:])
            break
        if not arg.startswith("-") or arg == "-":
            paths.append(arg)
            continue
        name, equals, _value = arg.partition("=")
        if name not in ("--add-column", "--yes"):
            raise _OptionError("unknown option %s" % barred.printed_path(name))
        if equals:
            raise _OptionError("%s takes no value" % name)
        if name in flags:
            raise _OptionError("%s given twice" % name)
        flags.add(name)
    if len(paths) != 2:
        raise _OptionError("record --ingest takes a DECLARATION file and a PROPOSALS file")
    return {"declaration": paths[0], "proposals": paths[1],
            "add_column": "--add-column" in flags, "yes": "--yes" in flags}


def _main_ingest(args, environ):
    try:
        opts = _parse_ingest(args)
    except _OptionError as exc:
        _err("cannot run: %s\n" % exc)
        return 2
    if _newer_given(opts["declaration"], opts["proposals"]):
        return 2
    try:
        defaults = config.load_defaults(environ)
    except config.ConfigError as exc:
        _err(exc.line() + "\n")
        return 2
    if defaults is None:
        _err("cannot run: no record folder is set up; %s\n" % config.fix_text())
        return 2
    result = record_ingest.run(opts["declaration"], opts["proposals"], folder=defaults.folder,
                               add_column=opts["add_column"], yes=opts["yes"],
                               environ=environ)
    if not result.ran:
        _err(result.error + "\n")
        return result.exit_code
    _out(result.text)
    return result.exit_code


def _main_record(args, environ):
    # ``record --ingest`` only when --ingest is the first word, so it is never read as the
    # declaration of the record check (docs/specs/record-ingest.md).
    if args[:1] == ["--ingest"] and not _asks_for_help(args):
        return _main_ingest(args[1:], environ)
    try:
        opts = _parse_record(args)
    except _OptionError as exc:
        _err("cannot run: %s\n" % exc)
        return 2
    if opts.get("help"):
        _out(_RECORD_HELP)
        return 0
    if _newer_given(opts["declaration"]):
        return 2
    result = record_check.run(opts["declaration"], report_only=opts["report_only"])
    if not result.ran:
        _err(result.error + "\n")
        return result.exit_code
    _out(result.text)
    return result.exit_code


def _parse_absence(args):
    """Parse the command line of ``absence``. Raises _OptionError on any problem."""
    if _asks_for_help(args):
        return {"help": True}
    declarations = []
    i = 0
    while i < len(args):
        arg = args[i]
        i += 1
        if arg == "--":
            declarations.extend(args[i:])
            break
        if not arg.startswith("-") or arg == "-":
            declarations.append(arg)
            continue
        raise _OptionError("unknown option %s" % barred.printed_path(arg.partition("=")[0]))
    if not declarations:
        raise _OptionError("absence needs a DECLARATION file")
    if len(declarations) > 1:
        raise _OptionError("absence takes one DECLARATION file, not several")
    return {"declaration": declarations[0]}


def _main_absence(args, environ):
    try:
        opts = _parse_absence(args)
    except _OptionError as exc:
        _err("cannot run: %s\n" % exc)
        return 2
    if opts.get("help"):
        _out(_ABSENCE_HELP)
        return 0
    if _newer_given(opts["declaration"]):
        return 2
    result = absence.run(opts["declaration"], environ)
    if not result.ran:
        _err(result.error + "\n")
        return result.exit_code
    _out(result.text)
    return result.exit_code


_CHANGE_PAGE_SINGLE = ("--list", "--postings", "--terms", "--placeholders", "--out")
# --left-out-reasons is optional and given at most once, so it is not in _CHANGE_PAGE_SINGLE,
# which lists the options that must be given.
_CHANGE_PAGE_VALUE_OPTIONS = ("--control", "--left-out-reasons") + _CHANGE_PAGE_SINGLE


def _parse_change_page(args):
    """Parse the options of ``change-page``. Raises _OptionError on any problem."""
    if _asks_for_help(args, _CHANGE_PAGE_VALUE_OPTIONS, _CHANGE_PAGE_VALUE_OPTIONS):
        return {"help": True}
    found = {"controls": [], "drafts": []}
    i = 0
    while i < len(args):
        arg = args[i]
        i += 1
        if arg == "--":
            found["drafts"].extend(args[i:])
            break
        if not arg.startswith("-") or arg == "-":
            found["drafts"].append(arg)
            continue
        name, equals, value = arg.partition("=")
        if name not in _CHANGE_PAGE_VALUE_OPTIONS:
            raise _OptionError("unknown option %s" % barred.printed_path(arg))
        if not equals:
            if i >= len(args) or args[i] in _CHANGE_PAGE_VALUE_OPTIONS:
                raise _OptionError("%s needs a value" % name)
            value = args[i]
            i += 1
        if name == "--control":
            found["controls"].append(value)
            continue
        if name in found:
            raise _OptionError("%s given twice" % name)
        found[name] = value
    for name in _CHANGE_PAGE_SINGLE:
        if name not in found:
            raise _OptionError("change-page needs %s" % name)
    if not found["controls"]:
        raise _OptionError("change-page needs --control")
    if len(found["drafts"]) != 1:
        raise _OptionError("change-page takes one DRAFT file")
    return found


def _main_change_page(args, environ):
    """The record folder's config is read only to re-check the write of the page."""
    try:
        opts = _parse_change_page(args)
    except _OptionError as exc:
        _err("cannot run: %s\n" % exc)
        return 2
    if opts.get("help"):
        _out(_CHANGE_PAGE_HELP)
        return 0
    reasons = opts.get("--left-out-reasons")
    if _newer_given(*opts["drafts"], reasons, *(opts[name] for name in _CHANGE_PAGE_SINGLE)):
        return 2
    result = change_page.run(
        draft=opts["drafts"][0], list_path=opts["--list"], controls=opts["controls"],
        postings=opts["--postings"], terms=opts["--terms"],
        placeholders=opts["--placeholders"], out=opts["--out"], environ=environ,
        left_out_reasons=reasons)
    if not result.ran:
        _err(result.error + "\n")
        return result.exit_code
    _out(result.text)
    return result.exit_code


def _main_try(args, environ):
    parser = _Parser(prog="track-record try",
                     description="Prepare a redacted reader run. Readers start only with --live.")
    parser.add_argument("resume", type=Path, help="build source (.md) or plain-text résumé")
    parser.add_argument("posting", type=Path, help="saved posting")
    parser.add_argument("--out", required=True, type=Path, help="new run directory")
    parser.add_argument("--letter", type=Path, help="optional cover letter for the panel")
    parser.add_argument("--alternate", type=Path, help="optional second résumé for A/B")
    parser.add_argument("--name", action="append", help="candidate name or alias, repeatable")
    parser.add_argument("--contact", action="append", default=[],
                        help="extra contact text to strip, repeatable")
    parser.add_argument("--control-name", default="Ada Lovelace", help="public name for the probe")
    parser.add_argument("--strong-anchor", type=Path, help="replacement strong anchor text")
    parser.add_argument("--weak-anchor", type=Path, help="replacement weak anchor text")
    parser.add_argument("--lenses", type=Path, help="directory with both replacement lens files")
    parser.add_argument("--lens-author-edited-version", dest="lens_author", choices=("yes", "no"),
                        help="whether a replacement lens author edited the version")
    parser.add_argument("--reader", choices=("agent", "model", "fake"), default="agent",
                        help="your own agent app, isolated (no API key; the default), the "
                             "OpenAI API, or synthetic fake replies")
    parser.add_argument("--agent", choices=("claude", "codex"), default="claude",
                        help="which agent app reads, with --reader agent")
    parser.add_argument("--model", default="gpt-4.1-mini",
                        help="OpenAI API model ID, with --reader model")
    parser.add_argument("--live", action="store_true", help="check, run and score the readers")
    try:
        options = parser.parse_args(args)
    except SystemExit as exc:
        return exc.code
    if _newer_given(options.resume, options.posting, options.out, options.letter,
                    options.alternate, options.strong_anchor, options.weak_anchor,
                    options.lenses):
        return 2
    try:
        return try_cmd.run(options, environ, _out, _err_strict)
    except write_guard.Refusal as exc:
        _err(exc.line + "\n")
        return exc.code
    except reader_harness.RunFolderError as exc:
        _err(exc.line + "\n")
    except (try_cmd.TryError, build.BuildError, posting_file.PostingError,
            reader_harness.PlanError, OSError, UnicodeError) as exc:
        _err("cannot run: %s\n" % exc)
    except KeyboardInterrupt:
        _err("cannot run: stopped: interrupted\n")
    return 2


_FIND_LINES_HELP = """\
usage: track-record find-lines --word TEXT [--word TEXT]...
                               [--not-in APPLICATION] [--folder FOLDER]

List the approved lines that hold a word, and the saved versions that used each
one. It does not rank, suggest or reword, and it writes nothing. The output holds
your approved sentences and application names, so treat it as private.

  --word TEXT           a word or phrase to look for; given more than once, a
                        line holding any one of them is listed. A * at the end
                        means "starts with": put such a word in quotation marks
                        ("import*"), or your shell may read the * itself
  --not-in APPLICATION  leave out the lines the latest résumé version of this
                        application already uses (path or name, as status takes it)
  --folder FOLDER       the record folder, if not the usual one
  -h, --help            show this summary and exit

exit: 0 the search ran, 1 it ran but a versions file or version could not be
read, so "used in" may be incomplete, 2 it cannot run
"""

_FIND_LINES_OPTIONS = ("--word", "--not-in", "--folder")


def _parse_find_lines(args):
    """(words, not_in, folder). Raises _OptionError on any problem."""
    words = []
    once = {}
    i = 0
    while i < len(args):
        arg = args[i]
        i += 1
        name, equals, value = arg.partition("=")
        if name not in _FIND_LINES_OPTIONS:
            raise _OptionError("find-lines takes only --word, --not-in and --folder, not %s"
                               % barred.printed_path(arg))
        if not equals:
            if i >= len(args) or args[i].partition("=")[0] in _FIND_LINES_OPTIONS:
                raise _OptionError("%s needs a value" % name)
            value = args[i]
            i += 1
        if name == "--word":
            words.append(value)
        elif name in once:
            raise _OptionError("%s given twice" % name)
        elif not value:
            raise _OptionError("%s needs a value" % name)
        else:
            once[name] = value
    if not words:
        raise _OptionError("find-lines needs --word")
    return words, once.get("--not-in"), once.get("--folder")


def _main_find_lines(args, environ):
    if _asks_for_help(args, _FIND_LINES_OPTIONS, _FIND_LINES_OPTIONS):
        _out(_FIND_LINES_HELP)
        return 0
    try:
        words, not_in, folder = _parse_find_lines(args)
        code, text = find_lines.run(words, not_in, folder, environ)
    except application.SavedFolderMissing as exc:
        # Its path is escaped already.
        _err("cannot run: %s\n" % exc)
        return 2
    except (_OptionError, find_lines.CannotRun, application.ApplicationError,
            storage.StorageError, tables.TableError, claims.ListError, OSError,
            UnicodeError) as exc:
        _err("cannot run: %s\n" % barred.printed_path(str(exc)))
        return 2
    _out(text)
    return code


_ROLES_HELP = """\
usage: track-record roles DECLARATION --out FILE [--form [--dates STYLE]]
       track-record roles DECLARATION --check PASTE.txt [--title-first]

Role facts for application forms, from the declaration claims --placement takes.
Jobs are listed newest start first.

  --out FILE         a new file: each job's approved sentences under a heading
  --form             with --out: write one line for each form box instead
  --dates STYLE      with --form: MM/YYYY (default), MMYYYY or "Mon YYYY"
  --check PASTE.txt  paste in only the work-history part of the review page;
                     checks each job is there once, with its months and years
  --title-first      with --check: for a page that puts each job title first;
                     each entry starts at its title line
  -h, --help         show this summary and exit

exit, --out: 0 written, 1 written with a MISSING MONTH or NOT STATED, 2 cannot
    run, or (without --form) no approved sentence is linked to a job
exit, --check: 0 no finding, 1 findings, 2 cannot run or no entry found
"""

_ROLES_OPTIONS = ("--out", "--dates", "--check")
_ROLES_FLAGS = ("--form", "--title-first")


def _parse_roles(args):
    """(declaration, {option: value}); a flag maps to True. Raises _OptionError."""
    plain, found = [], {}
    i = 0
    while i < len(args):
        arg = args[i]
        i += 1
        if arg == "--":
            plain.extend(args[i:])
            break
        if not arg.startswith("-") or arg == "-":
            plain.append(arg)
            continue
        name, equals, value = arg.partition("=")
        if name in _ROLES_FLAGS and not equals:
            value = True
        elif name not in _ROLES_OPTIONS:
            raise _OptionError("roles takes no option %s" % barred.printed_path(arg))
        elif not equals:
            if i >= len(args) or args[i].partition("=")[0] in _ROLES_OPTIONS + _ROLES_FLAGS:
                raise _OptionError("%s needs a value" % name)
            value = args[i]
            i += 1
        if name in found:
            raise _OptionError("%s given twice" % name)
        if not value:
            raise _OptionError("%s needs a value" % name)
        found[name] = value
    if len(plain) != 1:
        raise _OptionError("roles needs one DECLARATION")
    if "--check" in found:
        if set(found) - {"--check", "--title-first"}:
            raise _OptionError("--check takes no --out, --form or --dates")
    elif "--title-first" in found:
        raise _OptionError("--title-first goes with --check")
    elif "--out" not in found:
        raise _OptionError("roles needs --out FILE or --check PASTE.txt")
    if "--dates" in found:
        if "--form" not in found:
            raise _OptionError("--dates goes with --form")
        if found["--dates"] not in roles.STYLES:
            raise _OptionError("--dates is MM/YYYY, MMYYYY or Mon YYYY")
    return plain[0], found


def _main_roles(args, environ):
    if _asks_for_help(args, _ROLES_OPTIONS, _ROLES_OPTIONS + _ROLES_FLAGS):
        _out(_ROLES_HELP)
        return 0
    try:
        declaration, found = _parse_roles(args)
    except _OptionError as exc:
        _err("cannot run: %s\n" % exc)
        return 2
    if _newer_given(declaration, found.get("--check"), found.get("--out")):
        return 2
    if "--check" in found:
        return _finish_written(roles.check(declaration, found["--check"],
                                           title_first="--title-first" in found))
    refused = _write_refused([found["--out"]], environ)
    if refused is not None:
        return refused
    return _finish_written(roles.export(declaration, found["--out"], form="--form" in found,
                                        style=found.get("--dates", roles.STYLES[0])))


_APPLICATION_COMMANDS = ("start", "status", "version", "finish", "take-back", "upgrade")


def _application_parser(command):
    """The parser of one application command (application.py)."""
    if command == "start":
        parser = _Parser(prog="track-record start", description=(
            "Begin an application: keep your résumé, save the posting, make the first résumé "
            "version and show a first look. Needs no setup first."))
        parser.add_argument("--resume", required=True, type=Path,
                            help="your résumé (.docx, .md, .txt or .pdf)")
        parser.add_argument("--posting", required=True, type=Path,
                            help="the job posting saved as a file (.md, .txt, .docx or .pdf)")
        parser.add_argument("--folder", help="your record folder, if not the usual one")
        parser.add_argument("--company", help="the employer, if the posting does not say")
        parser.add_argument("--role", help="the job title, if the posting does not say")
        parser.add_argument("--url", help="where the posting is published, to recheck it")
        parser.add_argument("--name", help="your name as it should appear on the page")
    elif command == "status":
        parser = _Parser(prog="track-record status",
                         description="List your applications, or show one's checklist.")
        parser.add_argument("application", nargs="?", help="application folder or name")
        parser.add_argument("--versions", action="store_true",
                            help="list every saved version of the application's résumé and "
                                 "letter, with its id and date")
    elif command == "version":
        parser = _Parser(prog="track-record version", description=(
            "Add a version of the résumé or letter and check it. Earlier versions stay."))
        parser.add_argument("application", help="application folder or name")
        parser.add_argument("document", choices=("resume", "letter"))
        parser.add_argument("--from", dest="source", required=True, type=Path,
                            help="the file holding the new version (.md, .txt or .docx)")
        parser.add_argument("--change", required=True, help="what changed, in a few words")
    elif command == "finish":
        parser = _Parser(prog="track-record finish", description=(
            "Make the résumé and letter files to send: a Markdown file and a PDF each, "
            "checked. Run it once the person has approved both documents."))
        parser.add_argument(
            "application", metavar="APP_FOLDER_OR_NAME",
            help="the application folder, or its name in your usual record folder "
                 "(track-record setup --show prints it)")
        # Not offered: taken only so that the refusal can say what to give instead.
        parser.add_argument("--folder", help=argparse.SUPPRESS)
        parser.add_argument("--resume-version", help="a résumé version other than the latest")
        letter = parser.add_mutually_exclusive_group()
        letter.add_argument("--letter-version", help="a letter version other than the latest")
        letter.add_argument("--no-letter", action="store_true",
                            help="make the résumé files only; the letter is not read")
        parser.add_argument("--resume-pages", type=_page_limit, default=2,
                            help="most pages for the résumé (default 2)")
        parser.add_argument("--letter-pages", type=_page_limit, default=1,
                            help="most pages for the letter (default 1)")
    elif command == "take-back":
        parser = _Parser(prog="track-record take-back", description=(
            "Bring your own edit of a finished Markdown file back as a new version, and run "
            "the claim check on it. Nothing in final/ is changed."))
        parser.add_argument("application", help="application folder or name")
        parser.add_argument("edited", type=Path, help="the file you edited")
        parser.add_argument("--document", choices=("resume", "letter"))
        parser.add_argument("--change", help="what you changed, in a few words")
    else:
        parser = _Parser(prog="track-record upgrade", description=(
            "Show how an earlier record folder would move to the current layout; with --yes, "
            "do it. Nothing is deleted."))
        parser.add_argument("--folder", help="your record folder, if not the usual one")
        parser.add_argument("--yes", action="store_true", help="make the change")
    return parser


def _page_limit(value):
    """A page limit for finish, checked as build checks --max-pages, so 0 or a negative
    number is refused and never turns the page-budget check off."""
    if not page_budget.valid_limit(value):
        raise argparse.ArgumentTypeError("needs a whole number from 1 to 999999999")
    return int(value)


def _finish_folder_refusal(app, folder):
    """Why finish takes no --folder, and the application path to give instead."""
    wanted = "the application folder's path, FOLDER/applications/NAME"
    for path in (os.path.join(folder, "applications", app), app):
        if os.path.isdir(path):
            wanted = "the application as %s" % barred.printed_path(shlex.quote(path))
            break
    return ("finish takes no --folder: the application folder names its record folder. "
            "Leave --folder out and give %s" % wanted)


def _main_application(command, args, environ):
    parser = _application_parser(command)
    try:
        options = parser.parse_args(args)
        if command == "finish" and options.folder is not None:
            parser.say(_finish_folder_refusal(options.application, options.folder))
        if command == "status" and options.versions and options.application is None:
            parser.say("--versions needs an application")
    except SystemExit as exc:
        return exc.code
    # The application and record folders are checked where application.py resolves them.
    files = {"start": ("resume", "posting"), "version": ("source",), "take-back": ("edited",)}
    if _newer_given(*(getattr(options, name) for name in files.get(command, ())),
                    start="Stopped"):
        return 2
    code = 0
    try:
        if command == "start":
            text = application.start(resume=options.resume, posting=options.posting,
                                     folder=options.folder, company=options.company,
                                     role=options.role, url=options.url, name=options.name,
                                     environ=environ)
        elif command == "status":
            show = application.version_list if options.versions else application.status
            text = show(options.application, environ)
        elif command == "version":
            text = application.add_version(options.application, options.document,
                                           options.source, options.change, environ)
        elif command == "finish":
            code, text = application.finish(
                options.application,
                versions={"resume": options.resume_version, "letter": options.letter_version},
                max_pages={"resume": options.resume_pages, "letter": options.letter_pages},
                environ=environ, no_letter=options.no_letter)
        elif command == "take-back":
            text = application.take_back(options.application, options.edited, options.document,
                                         options.change, environ)
        else:
            code, text = application.upgrade(options.folder, options.yes, environ)
    except (application.ApplicationError, storage.StorageError, tables.TableError,
            claims.ListError, build.BuildError, config.ConfigError) as exc:
        message = exc.line() if isinstance(exc, config.ConfigError) else str(exc)
        _err("Stopped: %s\n" % message)
        return 2
    except OSError as exc:
        _err("Stopped: %s%s\n" % (exc.strerror or "a file could not be read or written",
                                    (": " + exc.filename) if exc.filename else ""))
        return 2
    except KeyboardInterrupt:
        _err("Stopped before finishing. Run the same command again to carry on.\n")
        return 2
    _out(text)
    return code


def _parse_authors(args):
    options = {"--ext": "ext", "--head": "head", "--list": "listing", "--group": "groups"}
    found = {"groups": []}
    folders = []
    i = 0
    while i < len(args):
        arg = args[i]
        i += 1
        if arg == "--":
            folders.extend(args[i:])
            break
        if not arg.startswith("-") or arg == "-":
            folders.append(arg)
            continue
        name, equals, value = arg.partition("=")
        if name not in options:
            raise _OptionError("unknown option %s" % barred.printed_path(name))
        if not equals:
            if i >= len(args) or args[i].startswith("--"):
                raise _OptionError("%s needs a value" % name)
            value = args[i]
            i += 1
        key = options[name]
        if name == "--group":
            found[key].append(value)
        elif key in found:
            raise _OptionError("%s given twice" % name)
        else:
            found[key] = value
    if len(folders) != 1:
        raise _OptionError("gather authors needs one DIR")
    return {"subcommand": "authors", "folder": folders[0], **found}


def _parse_fleet(args):
    given = {}
    excluded = []
    files = []
    i = 0
    while i < len(args):
        arg = args[i]
        i += 1
        if arg == "--":
            files.extend(args[i:])
            break
        if not arg.startswith("-") or arg == "-":
            files.append(arg)
            continue
        name, equals, value = arg.partition("=")
        if name in given:
            raise _OptionError("%s given more than once" % name)
        if name == "--list":
            if equals:
                raise _OptionError("--list takes no value")
            given[name] = True
            continue
        if name not in ("--prefix", "--exclude-repo", "--snapshot-date"):
            raise _OptionError("unknown option %s" % barred.printed_path(name))
        if not equals:
            if i >= len(args) or args[i].startswith("--"):
                raise _OptionError("%s needs a value" % name)
            value = args[i]
            i += 1
        if not value:
            raise _OptionError("%s needs a value" % name)
        if name == "--exclude-repo":
            excluded.append(value)
        else:
            given[name] = value
    if len(files) != 1:
        raise _OptionError("gather fleet needs one SNAPSHOT file")
    if "--prefix" not in given:
        raise _OptionError("gather fleet needs --prefix")
    return {"subcommand": "fleet", "declaration": files[0],
            "options": {"prefix": given["--prefix"], "excluded": excluded,
                        "snapshot_date": given.get("--snapshot-date"),
                        "show_list": given.get("--list", False)}}


def _parse_add(args):
    """Parse the words after ``gather add``. Raises _OptionError on any problem."""
    paths = []
    flags = set()
    i = 0
    while i < len(args):
        arg = args[i]
        i += 1
        if arg == "--":
            paths.extend(args[i:])
            break
        if not arg.startswith("-") or arg == "-":
            paths.append(arg)
            continue
        name, equals, _value = arg.partition("=")
        if name != "--yes":
            raise _OptionError("unknown option %s" % barred.printed_path(name))
        if equals:
            raise _OptionError("--yes takes no value")
        if name in flags:
            raise _OptionError("--yes given twice")
        flags.add(name)
    if len(paths) != 1:
        raise _OptionError("gather add takes one PROPOSALS file")
    return {"subcommand": "add", "proposals": paths[0], "yes": "--yes" in flags}


def _parse_gather(args):
    """Parse the command line of ``gather``. Raises _OptionError on any problem."""
    if _asks_for_help(args):
        return {"help": True}
    if not args:
        raise _OptionError("gather needs a subcommand: inventory, mine, evidence, authors, "
                           "fleet or add")
    if args[0] not in _GATHER_SUBCOMMANDS and args[0] != "add":
        if args[0].startswith("-") and args[0] != "-":
            raise _OptionError("unknown option %s"
                               % barred.printed_path(args[0].partition("=")[0]))
        raise _OptionError("unknown gather subcommand %s" % barred.printed_path(args[0]))
    if args[0] == "add":
        return _parse_add(args[1:])
    if args[0] == "authors":
        return _parse_authors(args[1:])
    if args[0] == "fleet":
        return _parse_fleet(args[1:])
    declarations = []
    i = 1
    while i < len(args):
        arg = args[i]
        i += 1
        if arg == "--":
            declarations.extend(args[i:])
            break
        if not arg.startswith("-") or arg == "-":
            declarations.append(arg)
            continue
        raise _OptionError("unknown option %s" % barred.printed_path(arg.partition("=")[0]))
    if not declarations:
        raise _OptionError("gather %s needs a DECLARATION file" % args[0])
    if len(declarations) > 1:
        raise _OptionError("gather %s takes one DECLARATION file, not several" % args[0])
    return {"subcommand": args[0], "declaration": declarations[0]}


_GATHER_SUBCOMMANDS = {"inventory": gather_inventory, "mine": gather_mine,
                       "evidence": gather_evidence, "authors": gather_authors,
                       "fleet": gather_fleet}


def _main_add(opts, environ):
    if _newer_given(opts["proposals"]):
        return 2
    try:
        defaults = config.load_defaults(environ)
    except config.ConfigError as exc:
        _err(exc.line() + "\n")
        return 2
    if defaults is None:
        _err("cannot run: no record folder is set up; %s\n" % config.fix_text())
        return 2
    try:
        result = gather_add.run(opts["proposals"], folder=defaults.folder, yes=opts["yes"],
                                environ=environ)
    except KeyboardInterrupt:
        _err("cannot run: gather add: interrupted\n")
        return 2
    if not result.ran:
        _err(result.error + "\n")
        return result.exit_code
    _out(result.text)
    return result.exit_code


def _main_gather(args, environ):
    try:
        opts = _parse_gather(args)
    except _OptionError as exc:
        _err("cannot run: %s\n" % exc)
        return 2
    if opts.get("help"):
        _out(_GATHER_HELP)
        return 0
    if opts.get("subcommand") == "add":
        return _main_add(opts, environ)
    command = opts.pop("subcommand")
    if _newer_given(opts["folder"] if command == "authors" else opts["declaration"]):
        return 2
    try:
        module = _GATHER_SUBCOMMANDS[command]
        if command == "authors":
            result = module.run(**opts)
        else:
            result = module.run(opts["declaration"], environ, **opts.get("options", {}))
    except KeyboardInterrupt:
        _err("cannot run: gather %s: interrupted\n" % command)
        return 2
    if not result.ran:
        _err(result.error + "\n")
        return result.exit_code
    if command == "authors":
        _err(gather_authors.NOTICE + "\n")
    _out(result.text)
    return result.exit_code


_DRAFTS_VALUE_OPTIONS = {"check": ("--earlier",), "extract": ("--earlier", "--out"),
                         "journey": ("--earlier", "--out")}
_DRAFTS_FLAG_OPTIONS = {"check": (), "extract": ("--facts-only",), "journey": ()}


def _parse_drafts(args):
    """Parse the command line of ``drafts``. Raises _OptionError on any problem, naming the
    first one in the order the checks run: the subcommand, then the options left to right,
    then the FILE and the arguments after it."""
    if _asks_for_help(args, ("--earlier", "--out"), ("--earlier", "--out")):
        return {"help": True}
    if not args:
        raise _OptionError("drafts needs check or extract")
    sub = args[0]
    if sub not in _DRAFTS_VALUE_OPTIONS:
        raise _OptionError("unknown subcommand %s" % barred.printed_path(sub))
    allowed = _DRAFTS_VALUE_OPTIONS[sub] + _DRAFTS_FLAG_OPTIONS[sub]
    given = {}
    words = []
    i = 1
    while i < len(args):
        arg = args[i]
        i += 1
        if arg == "--":
            words.extend(args[i:])
            break
        if not arg.startswith("-") or arg == "-":
            words.append(arg)
            continue
        name, equals, value = arg.partition("=")
        if name not in allowed:
            raise _OptionError("unknown option %s" % barred.printed_path(name))
        if name in given:
            raise _OptionError("%s given more than once" % name)
        if name in _DRAFTS_FLAG_OPTIONS[sub]:
            if equals:
                raise _OptionError("%s takes no value" % name)
            given[name] = True
            continue
        if not equals:
            if i >= len(args) or args[i] in ("--earlier", "--out"):
                raise _OptionError("%s needs a value" % name)
            value = args[i]
            i += 1
        elif value == "":
            raise _OptionError("%s needs a value" % name)
        given[name] = value
    if not words:
        raise _OptionError("%s needs a FILE" % sub)
    if len(words) > (2 if sub == "extract" else 1):
        raise _OptionError("%s takes one FILE, not several" % sub)
    if sub == "journey" and "--out" not in given:
        raise _OptionError("journey needs --out PAGE")
    if sub == "extract":
        if len(words) < 2:
            raise _OptionError("extract needs a version id")
        if "--out" not in given:
            raise _OptionError("extract needs --out OUT")
    return {"sub": sub, "file": words[0], "id": words[1] if len(words) > 1 else None,
            "earlier": given.get("--earlier"), "out": given.get("--out"),
            "facts_only": bool(given.get("--facts-only"))}


def _err_strict(text):
    """Write to standard error; a closed or failing stream raises OSError."""
    stream = sys.stderr
    if stream is None:
        raise OSError("no standard error")
    try:
        _write(stream, text)
    except (OSError, ValueError):
        _silence(stream)
        raise OSError("standard error cannot be written")


def _main_drafts(args, environ):
    # ``drafts after-send APP`` runs under drafts-sends.md too, with exactly one APP.
    if args[:1] == ["after-send"] and not _asks_for_help(args):
        options = [arg for arg in args[1:] if arg.startswith("-")]
        if options:
            _err("cannot run: unknown option %s\n"
                 % barred.printed_path(options[0].partition("=")[0]))
            return 2
        if len(args) != 2:
            _err("cannot run: drafts after-send takes one APP\n")
            return 2
        result = drafts_sends.after_send(args[1], environ)
        if not result.ran:
            _err(result.error + "\n")
            return result.exit_code
        _out(result.text)
        return result.exit_code
    # ``drafts sends [APP ...]`` runs under drafts-sends.md. It takes no option of its own:
    # -h and --help leave the line to the parser below, which writes the drafts summary.
    if args[:1] == ["sends"] and not _asks_for_help(args):
        options = [arg for arg in args[1:] if arg.startswith("-")]
        if options:
            _err("cannot run: unknown option %s\n"
                 % barred.printed_path(options[0].partition("=")[0]))
            return 2
        result = drafts_sends.run(args[1:], environ)
        if not result.ran:
            _err(result.error + "\n")
            return result.exit_code
        _out(result.text)
        return result.exit_code
    try:
        opts = _parse_drafts(args)
    except _OptionError as exc:
        _err("cannot run: %s\n" % exc)
        return 2
    if opts.get("help"):
        _out(_DRAFTS_HELP)
        return 0
    if _newer_given(opts["file"], opts["earlier"], opts["out"]):
        return 2
    if opts["sub"] == "check":
        result = drafts.check(opts["file"], opts["earlier"])
    elif opts["sub"] == "journey":
        refused = _write_refused([opts["out"]], environ)
        if refused is not None:
            return refused
        result = drafts_journey.run(opts["file"], opts["out"], opts["earlier"],
                                    emit=_err_strict)
    else:
        refused = _write_refused([opts["out"]], environ)
        if refused is not None:
            return refused
        result = drafts.extract(opts["file"], opts["id"], opts["out"], opts["earlier"],
                                emit=_err_strict, facts_only=opts["facts_only"])
    if not result.ran:
        _err(result.error + "\n")
        return result.exit_code
    if opts["sub"] == "check":
        _out(result.text)
    return result.exit_code


def _parse_tone(args):
    """Parse the options of ``tone``. Returns (options, reasons); reasons is a list of
    one-line option problems, empty when the command line is usable."""
    found = {"rules": None, "warn_only": False, "stale_check": False,
             "print_defaults": False, "files": []}
    if _asks_for_help(args):
        return {"help": True}, []
    reasons = []
    rules_given = False
    i = 0
    while i < len(args):
        arg = args[i]
        i += 1
        if arg == "--":
            found["files"].extend(args[i:])
            break
        if not arg.startswith("-") or arg == "-":
            found["files"].append(arg)
            continue
        name, equals, value = arg.partition("=")
        if name not in _TONE_OPTIONS:
            reasons.append("unknown option %s" % _one_line_name(name))
            continue
        if name != "--rules":
            if equals:
                reasons.append("%s takes no value" % name)
            elif name == "--warn-only":
                found["warn_only"] = True
            elif name == "--stale-check":
                found["stale_check"] = True
            else:
                found["print_defaults"] = True
            continue
        if not equals:
            if i >= len(args) or args[i].startswith("-"):
                reasons.append("--rules needs a value")
                continue
            value = args[i]
            i += 1
        if rules_given:
            reasons.append("--rules given twice")
        else:
            rules_given = True
            found["rules"] = value
    if found["print_defaults"] and args != ["--print-defaults"]:
        reasons.append("--print-defaults allows no other argument")
    return found, reasons


def _one_line_name(name):
    return name.replace("\r", "?").replace("\n", "?")


def _main_tone(args, environ):
    opts, reasons = _parse_tone(args)
    if reasons:
        _err("".join("cannot run: %s\n" % reason for reason in reasons))
        return 2
    if opts.get("help"):
        _out(_TONE_HELP)
        return 0
    if opts["print_defaults"]:
        try:
            text = tone.default_rules_text()
        except tone.ToneError as exc:
            _err("cannot run: %s\n" % exc)
            return 2
        _out(text)
        return 0
    if _newer_given(opts["rules"], *opts["files"]):
        return 2
    rules_path = opts["rules"]
    if rules_path is None:
        try:
            defaults = config.load_defaults(environ)
        except config.ConfigError as exc:
            _err(exc.line() + "\n")
            return 2
        if defaults is not None:
            if os.path.lexists(defaults.path(_TONE_RULES)):
                _err(defaults.using(_TONE_RULES) + "\n")
                rules_path = defaults.path(_TONE_RULES)
            else:
                _err("no %s in %s; using the shipped rules\n"
                     % (_TONE_RULES, barred.printed_path(defaults.folder)))
    result = tone.run(rules_path=rules_path, files=opts["files"],
                      warn_only=opts["warn_only"], stale_check=opts["stale_check"])
    if not result.ran:
        _err(result.error + "\n")
        return result.exit_code
    _out(result.text)
    return result.exit_code


def _parse_plan_command(command, args):
    """Parse the command line of ``ab`` or ``panel`` (``command``). Returns a dict, or raises
    _OptionError with the first problem."""
    # packet has no check
    subcommands = [x for x in _AB_SUBCOMMANDS if command != "packet" or x != "check"]
    listed = "freeze, run or score" if command == "packet" else "check, freeze, run or score"
    sub = args[0] if args and args[0] in subcommands else None
    value_options = {"check": ("--name", "--control-name"),
                     "run": ("--author", "--author-variant")}.get(sub, ())
    if _asks_for_help(args[1:] if sub else args, value_options, ("--",)):
        return {"help": sub or command}
    if not args:
        raise _OptionError("%s needs a subcommand: %s" % (command, listed))
    if sub is None:
        if args[0].startswith("-") and args[0] != "-":
            raise _OptionError("unknown option %s"
                               % barred.printed_path(args[0].partition("=")[0]))
        raise _OptionError("unknown %s subcommand %s" % (command, barred.printed_path(args[0])))
    live = False
    names = []
    control_name = None
    author = None
    variants = []
    plans = []
    rest = args[1:]
    i = 0
    while i < len(rest):
        arg = rest[i]
        i += 1
        if arg == "--":
            plans.extend(rest[i:])
            break
        if not arg.startswith("-") or arg == "-":
            plans.append(arg)
            continue
        name, equals, value = arg.partition("=")
        if name in value_options:
            if not equals:
                if i == len(rest) or rest[i].partition("=")[0] in (*value_options, "--", "--live"):
                    raise _OptionError("%s needs TEXT" % name)
                value = rest[i]
                i += 1
            if name == "--name":
                names.append(value)
            elif name == "--author-variant":
                variants.append(value)
            elif name == "--author":
                if author is not None:
                    raise _OptionError("--author takes one name")
                author = value
            elif control_name is None:
                control_name = value
            else:
                raise _OptionError("--control-name takes one name")
            continue
        if sub == "check" and name != "--live":
            # An invalid option can repeat text supplied as a probe name.
            raise _OptionError("unknown option for check")
        if sub not in ("run", "check") or name != "--live":
            raise _OptionError("unknown option %s" % barred.printed_path(name))
        if equals:
            raise _OptionError("--live takes no value")
        live = True
    if not plans:
        raise _OptionError("%s %s needs a PLAN file" % (command, sub))
    if len(plans) > 1:
        raise _OptionError("%s %s takes one PLAN file, not several" % (command, sub))
    return {"sub": sub, "plan": plans[0], "live": live, "names": names,
            "control_name": control_name, "author": author, "variants": variants}


def _main_plan_command(command, args, environ):
    """Run ``ab`` or ``panel``: the two share a command line and an exit discipline."""
    module, helps = _PLAN_COMMANDS[command]
    try:
        opts = _parse_plan_command(command, args)
    except _OptionError as exc:
        _err("cannot run: %s\n" % exc)
        return 2
    if "help" in opts:
        _out(helps[opts["help"]])
        return 0
    if _newer_given(opts["plan"]):
        return 2
    if opts["sub"] != "check":
        records = (packet.RUN_RECORD, packet.MANIFEST) if command == "packet" else ()
        refused = _write_refused(
            write_guard.plan_targets(opts["sub"], opts["plan"], records), environ)
        if refused is not None:
            return refused
    # The series writers check their paths against the same record-folder configuration.
    extra = {"environ": environ} if command in ("ab", "packet") else {}
    try:
        if opts["sub"] == "check":
            result = module.check(opts["plan"], opts["names"], opts["control_name"],
                                  opts["live"], _out, _err_strict)
        elif opts["sub"] == "freeze":
            result = module.freeze(opts["plan"], **extra)
        elif opts["sub"] == "run":
            result = module.run(opts["plan"], live=opts["live"], author=opts["author"],
                                author_variants=opts["variants"], **extra)
        else:
            result = module.score(opts["plan"], **extra)
    except KeyboardInterrupt:
        # An interrupt ends any ab or panel command with exit 2 and one line, never a
        # traceback. run has already put "stopped: interrupted" at the end of its run log.
        _err("cannot run: stopped: interrupted\n")
        return 2
    if result.refusal is not None:
        _err(result.refusal + "\n")
        return result.exit_code
    if not result.ran:
        reasons = result.error.split("\n")
        if command == "packet":
            reasons = ["; ".join(reasons)]
        _err("".join("cannot run: %s\n" % line for line in reasons))
        return result.exit_code
    if opts["sub"] != "check":
        _out(result.text)
    if result.warnings:
        _err(result.warnings)
    if result.stopped is not None:
        _err("cannot run: stopped: %s\n" % result.stopped)
    return result.exit_code


# ------------------------------------------------------------------ the decision trail

_NOTE_HELP = """\
usage: track-record note APP --kind KIND --what TEXT [--why TEXT] [--evidence PATH]
    [--refs TEXT] [--corrects ID] [--quote] [--actor person|agent]

Add one row to the application's decision trail (trail.csv in its folder). Rows
are only added; a correction is a new row of kind correction that names the
row it corrects. Nothing is sent anywhere.

  APP              the application folder or name, as status lists it
  --kind KIND      decision, fact-given, change, check, approval, source,
                   correction or extra-step
  --what TEXT      what was done or decided, in one line
  --why TEXT       why, in your own words (optional)
  --evidence PATH  a file that backs the row; its sha256 is kept when it exists.
                   A leading ~ is your home folder, also inside quotes.
                   An address, such as https://... or file:..., is refused
  --refs TEXT      ids of your own to keep with the row, such as fact ids
  --corrects ID    the row this correction corrects (with --kind correction)
  --quote          the what holds someone's own words: the row waits for them
                   to confirm the exact text with track-record trail confirm
  --actor WHO      person or agent; without it the row names track-record
                   itself as the actor
  -h, --help       show this summary and exit

exit: 0 added, 1 refused, 2 it cannot run
"""

_TRAIL_HELP = """\
usage: track-record trail show APP
       track-record trail confirm APP ID --text TEXT

Show an application's decision trail, one row a line, newest last, or confirm
the exact words of a row written with --quote. Confirming adds a new row; the
quoted row stays as written. show prints control and format characters in a
cell as escapes.

Anyone who can use the folder, an AI app included, can run trail confirm, so a
confirmed row does not prove that a person typed it.

  APP          the application folder or name, as status lists it
  ID           the row to confirm, such as T0003
  --text TEXT  the exact words the person confirms
  -h, --help   show this summary and exit

exit: 0 done, 1 refused, 2 it cannot run
"""

_NOTE_VALUE_OPTIONS = ("--kind", "--what", "--why", "--evidence", "--refs", "--corrects",
                       "--actor")
_NOTE_FLAGS = ("--quote",)
# An address is not a file's path: kept as one it becomes a path under the current folder
# that names a home folder, so note refuses it. A colon inside a file name is not a scheme.
_ADDRESS = re.compile(r"\s*(?:[a-z][a-z0-9+.-]*://|file:)", re.IGNORECASE)


def _parse_small(args, value_options, flags):
    """(positional arguments, {option without dashes: value}) of a small command line: each
    option at most once, a value after the option or after ``=``, and a token that is one of
    the options never taken as a value. Raises _OptionError on any problem."""
    known = value_options + flags
    found = {}
    plain = []
    i = 0
    while i < len(args):
        arg = args[i]
        i += 1
        if arg == "--":
            plain.extend(args[i:])
            break
        if not arg.startswith("--"):
            plain.append(arg)
            continue
        name, equals, value = arg.partition("=")
        if name not in known:
            raise _OptionError("unknown option %s" % barred.printed_path(name))
        key = name[2:]
        if key in found:
            raise _OptionError("%s given twice" % name)
        if name in flags:
            if equals:
                raise _OptionError("%s takes no value" % name)
            found[key] = True
            continue
        if not equals:
            if i >= len(args) or args[i].partition("=")[0] in known:
                raise _OptionError("%s needs a value" % name)
            value = args[i]
            i += 1
        found[key] = value
    return plain, found


def _trail_application(name, environ, missing="cannot run"):
    """(record folder, application folder) for APP, or None after the cannot-run line.
    ``missing`` opens the line for a saved record folder that is not there: the storage spec,
    revision 19, gives note and trail "cannot run", and report, not named there, "Stopped"."""
    try:
        return application.application(name, environ)
    except application.SavedFolderMissing as exc:
        _err("%s: %s\n" % (missing, exc))
        return None
    except (application.ApplicationError, storage.StorageError, config.ConfigError) as exc:
        _err("cannot run: %s\n" % (exc.line() if isinstance(exc, config.ConfigError)
                                    else exc))
        return None


def _evidence_path(app, given):
    """The evidence path as the trail keeps it: from the application folder when the file is
    inside it, else the whole path."""
    if not given:
        return ""
    full = os.path.abspath(given)
    inside = os.path.relpath(full, app)
    if inside != os.pardir and not inside.startswith(os.pardir + os.sep):
        return inside.replace(os.sep, "/")
    return full


def _main_note(args, environ):
    if _asks_for_help(args, _NOTE_VALUE_OPTIONS, _NOTE_VALUE_OPTIONS + _NOTE_FLAGS):
        _out(_NOTE_HELP)
        return 0
    try:
        plain, found = _parse_small(args, _NOTE_VALUE_OPTIONS, _NOTE_FLAGS)
        if len(plain) != 1:
            raise _OptionError("note needs one APP" if not plain else
                               "note takes one APP, not several")
        for name in ("kind", "what"):
            if name not in found:
                raise _OptionError("note needs --%s" % name)
        if "actor" in found and found["actor"] not in (trail.PERSON, trail.AGENT):
            raise _OptionError("--actor is person or agent")
        if _ADDRESS.match(found.get("evidence", "")):
            raise _OptionError("--evidence takes the path of a file, not an address")
    except _OptionError as exc:
        _err("cannot run: %s\n" % exc)
        return 2
    # A shell leaves "~" as written inside quotes and after "--evidence=". Expanded here, so
    # that the layout check, the kept path and the hash all name the same file.
    evidence = os.path.expanduser(found.get("evidence", ""))
    if _newer_given(evidence):
        return 2
    places = _trail_application(plain[0], environ)
    if places is None:
        return 2
    _record, app = places
    quote = found.get("quote", False)
    try:
        new = trail.append(app, found["kind"], found["what"], why=found.get("why", ""),
                           evidence=_evidence_path(app, evidence),
                           refs=found.get("refs", ""), corrects=found.get("corrects", ""),
                           confirmed="pending-confirm" if quote else "yes",
                           actor=found.get("actor") or trail.tool_actor())
    except trail.LinkedError as exc:
        _err("%s\n" % exc.line("note"))
        return 2
    except trail.TrailError as exc:
        _err("refused: %s\n" % exc)
        return 1
    except (storage.StorageError, tables.TableError, OSError, UnicodeError) as exc:
        _err("cannot run: %s\n" % exc)
        return 2
    text = "added %s to %s\n" % (new, os.path.join(os.path.basename(app), trail.FILE))
    if quote:
        text += ("%s holds someone's own words and stays unconfirmed until they confirm the "
                 "exact text with:\n  track-record trail confirm %s %s --text \"the exact "
                 "words\"\n" % (new, _command_path(app), new))
    _out(text)
    return 0


def _command_path(app):
    return shlex.quote(application._command_path(app))


def _main_trail(args, environ):
    if _asks_for_help(args, ("--text",), ("--text",)):
        _out(_TRAIL_HELP)
        return 0
    try:
        plain, found = _parse_small(args, ("--text",), ())
        if not plain or plain[0] not in ("show", "confirm"):
            raise _OptionError("trail needs show or confirm")
        if plain[0] == "show":
            if found:
                raise _OptionError("trail show takes no option")
            if len(plain) != 2:
                raise _OptionError("trail show needs one APP")
        else:
            if len(plain) != 3:
                raise _OptionError("trail confirm needs APP and ID")
            if "text" not in found:
                raise _OptionError("trail confirm needs --text")
    except _OptionError as exc:
        _err("cannot run: %s\n" % exc)
        return 2
    places = _trail_application(plain[1], environ)
    if places is None:
        return 2
    _record, app = places
    try:
        if plain[0] == "show":
            # A trail.csv link out of the application folder is not read (storage spec, rev. 18).
            trail.refuse_leaving_link(app)
            text = trail.show(app)
        else:
            new = trail.confirm(app, plain[2], found["text"])
            text = "confirmed %s in %s\n" % (plain[2], new)
    except trail.LinkedOutError as exc:
        _err("%s\n" % exc.line())
        return 2
    except trail.LinkedError as exc:
        _err("%s\n" % exc.line("trail confirm"))
        return 2
    except trail.TrailError as exc:
        _err("refused: %s\n" % exc)
        return 1
    except (storage.StorageError, tables.TableError, OSError, UnicodeError) as exc:
        _err("cannot run: %s\n" % exc)
        return 2
    _out(text)
    return 0


_REPORT_HELP = """\
usage: track-record report APP --html [--out FILE]

Write one HTML page of an application's decision trail: the steps status
lists, the steps still open for you, every trail row (filter by kind and by
actor), the check rows with their sha256, and the changes between any two
versions. The page holds its own styles and script, loads nothing and works
opened from the disk. Words still waiting for confirmation are withheld.

  APP         the application folder or name, as status lists it
  --html      write the page as HTML (the only form)
  --out FILE  where to write it (default: report.html in the application folder).
              A path that already exists is refused and nothing is written; only
              the default report.html is rewritten. If that report.html is a
              link, nothing is written and the command exits 2
  -h, --help  show this summary and exit

The Evidence cell shows a file inside the record folder as its path from the
application folder. Text with no /, \\, ~ or $ shows as written. Anything else,
a sentence or a web address included, shows as "evidence is not a file inside
this record folder; see trail.csv". A file's path shows only when APP is at
its real place, applications/NAME in a record folder that has its layout.txt,
record/claims.csv and record/approvals.csv; otherwise the other two rules
apply. The other columns show as typed.
Known limit: a folder holding all of those is taken for your record, so an APP
copied or moved into another record folder can show the paths of files in it.

exit: 0 written, 1 refused (the trail has no rows, is damaged or cannot be
read; no page is written), 2 it cannot run
"""


def _main_report(args, environ):
    if _asks_for_help(args, ("--out",), ("--out", "--html")):
        _out(_REPORT_HELP)
        return 0
    try:
        plain, found = _parse_small(args, ("--out",), ("--html",))
        if len(plain) != 1:
            raise _OptionError("report needs one APP" if not plain else
                               "report takes one APP, not several")
        if "html" not in found:
            raise _OptionError("report needs --html")
    except _OptionError as exc:
        _err("cannot run: %s\n" % exc)
        return 2
    if _newer_given(found.get("out")):
        return 2
    places = _trail_application(plain[0], environ, missing="Stopped")
    if places is None:
        return 2
    record, app = places
    target = found.get("out") or os.path.join(app, trail_report.FILE)
    # write() never writes a linked report.html, wherever it leads, and says why. The
    # containment check is not asked first, since it would answer for a link that leaves the
    # record. Revisit if write() ever writes through a link.
    if not trail_report.linked_report(target, app):
        refused = _write_refused([target], environ)
        if refused is not None:
            return refused
    try:
        written = trail_report.write(record, app, target)
    except trail.TrailError as exc:
        _err("refused: %s\n" % exc)
        return 1
    except (storage.StorageError, tables.TableError, application.ApplicationError,
            claims.ListError, OSError, UnicodeError) as exc:
        _err("cannot run: %s\n" % exc)
        return 2
    _out("wrote %s\n" % _command_path(written))
    return 0


# ------------------------------------------------- the keyword counter and the polish checks

# The top-level help lines for ``keyword-count`` and ``polish`` are the signed ones of
# docs/specs/cli-revision-keyword-polish.md.
_KEYWORD_COUNT_HELP = """\
usage: track-record keyword-count TABLE --posting FILE --text FILE
    [--earlier FILE] [--repeat-limit N] [--control TEXT]... [--out FILE]

Count each term of your keyword table in one plain-text r\u00e9sum\u00e9 and check that
every line of one saved posting is accounted for. It counts whole terms only and
does not judge whether a keyword is true or worth having.

  TABLE             your keyword table: tab-separated, or CSV in a file whose
                    name ends .csv (docs/guides/keyword-count.md)
  --posting FILE    the saved posting the table was made from
  --text FILE       the text to count in, UTF-8, as a reader sees it
  --earlier FILE    an earlier text, to check the table's initial counts against
  --repeat-limit N  the most times a term may appear without a reason (default 2)
  --control TEXT    a phrase you know is in the text; repeatable; needed when any
                    term counts 0
  --out FILE        also write the output to this new file
  -h, --help        show this summary and exit

It writes nothing else, and reads only the files named here.

exit: 0 the proof is met, 1 findings, 2 cannot run
"""

_KEYWORD_COUNT_SINGLE = ("--posting", "--text", "--earlier", "--repeat-limit", "--out")


def _parse_files_and_options(command, args, words, single, flags=()):
    """(the plain arguments, one for each of ``words``, {option: value}) for a command whose
    options are ``single`` (once each), ``--control`` (repeatable) and ``flags``."""
    valued = ("--control",) + single
    if _asks_for_help(args, valued, valued + flags):
        return None, None
    plain = []
    found = {"--control": []}
    i = 0
    while i < len(args):
        arg = args[i]
        i += 1
        if arg == "--":
            plain.extend(args[i:])
            break
        if not arg.startswith("-") or arg == "-":
            plain.append(arg)
            continue
        name, equals, value = arg.partition("=")
        if name in found and name != "--control":
            raise _OptionError("%s given twice" % name)
        if name in flags and not equals:
            found[name] = True
            continue
        if name not in valued:
            raise _OptionError("unknown option %s" % barred.printed_path(name))
        if not equals:
            if i >= len(args) or args[i] in valued + flags:
                raise _OptionError("%s needs a value" % name)
            value = args[i]
            i += 1
        if name == "--control":
            found[name].append(value)
        else:
            found[name] = value
    if len(plain) != len(words):
        raise _OptionError("%s takes %s" % (command, " ".join(words)))
    return plain, found


def _need(command, found, names):
    for name in names:
        if name not in found:
            raise _OptionError("%s needs %s" % (command, name))


def _finish_written(result):
    """Print a result that may have written one new file (``wrote``). Exit 2 leaves nothing
    behind, so when the output cannot be written that file is taken away again."""
    if not result.ran:
        _err(result.error + "\n")
        return result.exit_code
    try:
        _out(result.text)
    except _OutputError:
        if result.wrote is not None:
            keyword_count.remove(result.wrote)
        raise
    return result.exit_code


def _main_keyword_count(args):
    try:
        plain, found = _parse_files_and_options("keyword-count", args, ("TABLE",),
                                                _KEYWORD_COUNT_SINGLE)
        if found is None:
            _out(_KEYWORD_COUNT_HELP)
            return 0
        _need("keyword-count", found, ("--posting", "--text"))
    except _OptionError as exc:
        _err("cannot run: %s\n" % exc)
        return 2
    return _finish_written(keyword_count.run(
        table=plain[0], posting=found["--posting"], text=found["--text"],
        controls=found["--control"],
        repeat_limit=found.get("--repeat-limit", keyword_count.DEFAULT_REPEAT_LIMIT),
        earlier=found.get("--earlier"), out=found.get("--out")))


_POLISH_HELP = """\
usage: track-record polish lock PARENT --claims FILE --facts FILE
           --control TEXT [--control TEXT]... --out LOCK
           [--supersedes OLDLOCK --authorized-by TEXT]
       track-record polish compare LOCK PARENT RESULT --claims FILE --facts FILE
           --decision changed|no-change --tells FILE
           --control TEXT [--control TEXT]...
           [--keyword-table TABLE --posting FILE] [--show-text]

lock binds a finished text to the claims list and facts table it was made from,
once the claims check passes on it. compare then checks one polish pass against
that lock: it shows what changed, checks that no locked claim or fact did, and
lists each claim not in the lock. Neither judges whether a wording kept its
meaning.

compare prints every changed line of PARENT and RESULT, whole. That is text of
your r\u00e9sum\u00e9: it reaches this terminal, or the transcript or log of an app
that runs the command. To keep it out of an app, run compare yourself.

  --claims FILE        your claims list
  --facts FILE         your facts table (its first column is id)
  --control TEXT       a phrase you know is in the text (for compare, in RESULT);
                       repeatable, and every one must be there
  --out LOCK           the new lock file
  --supersedes OLDLOCK the lock this one replaces, after you corrected a fact
  --authorized-by TEXT your short reason for that, one line, at most 80 characters
  --decision WORD      changed or no-change
  --tells FILE         what your check for tells found; it may say none found
  --keyword-table TABLE, --posting FILE
                       recount the keywords in RESULT (see keyword-count)
  --show-text          accepted and changes nothing: the changed lines are always
                       printed
  -h, --help           show this summary and exit

Unset CTR_CONFIG_DIR and XDG_CONFIG_HOME first: polish refuses when either is set.
A finished compare writes LOCK.pass, so a lock is good for one pass; an exit 2
leaves the lock unspent.

exit: 0 clean, 1 findings or the keyword recount was not run, 2 cannot run
"""

_LOCK_OPTIONS = ("--claims", "--facts", "--out", "--supersedes", "--authorized-by")
_COMPARE_OPTIONS = ("--claims", "--facts", "--decision", "--tells", "--keyword-table",
                    "--posting")


def _main_polish(args, environ):
    try:
        if _asks_for_help(args[:1]):
            _out(_POLISH_HELP)
            return 0
        if not args or args[0] not in ("lock", "compare"):
            raise _OptionError("polish needs lock or compare")
        locking = args[0] == "lock"
        name = "polish " + args[0]
        plain, found = _parse_files_and_options(
            name, args[1:], ("PARENT",) if locking else ("LOCK", "PARENT", "RESULT"),
            _LOCK_OPTIONS if locking else _COMPARE_OPTIONS,
            () if locking else ("--show-text",))
        if found is None:
            _out(_POLISH_HELP)
            return 0
        _need(name, found, ("--claims", "--facts", "--out") if locking else
              ("--claims", "--facts", "--decision", "--tells"))
    except _OptionError as exc:
        _err("cannot run: %s\n" % exc)
        return 2
    if _newer_given(*plain, *(found.get(option) for option in
                              ("--claims", "--facts", "--out", "--supersedes", "--tells",
                               "--keyword-table", "--posting"))):
        return 2
    shared = {"list_path": found["--claims"], "facts": found["--facts"],
              "controls": found["--control"], "environ": environ}
    if locking:
        return _finish_written(polish.lock(
            parent=plain[0], out=found["--out"], supersedes=found.get("--supersedes"),
            authorized_by=found.get("--authorized-by"), **shared))
    return _finish_written(polish.compare(
        lock_path=plain[0], parent=plain[1], result=plain[2], decision=found["--decision"],
        tells=found["--tells"], table=found.get("--keyword-table"),
        posting=found.get("--posting"), **shared))


def _list_from_variable(environ):
    """(the list BARRED_STRINGS_PATH names, or None; False), or (None, True) after the line
    that refuses a list kept in a record folder with a newer layout."""
    list_path = environ.get("BARRED_STRINGS_PATH") or None
    if list_path is not None:
        try:
            storage.refuse_newer_holding(list_path)
        except storage.NewerLayoutError as exc:
            _err("cannot run: %s\n" % exc)
            return None, True
    return list_path, False


def main(argv=None, environ=None):
    try:
        return _main(argv, environ)
    except _OutputError:
        _err("cannot run: cannot write output\n")
        return 2


def _main(argv, environ):
    if argv is None:
        argv = sys.argv[1:]
    argv = list(argv)
    if argv and argv[0] == "barred":
        return _main_barred(argv[1:], os.environ if environ is None else environ)
    if argv and argv[0] == "tone":
        return _main_tone(argv[1:], os.environ if environ is None else environ)
    if argv and argv[0] in _PLAN_COMMANDS:
        return _main_plan_command(argv[0], argv[1:], os.environ if environ is None else environ)
    if argv and argv[0] == "approve":
        return _main_approve(argv[1:], os.environ if environ is None else environ)
    if argv and argv[0] == "claims":
        return _main_claims(argv[1:], os.environ if environ is None else environ)
    if argv and argv[0] == "record":
        return _main_record(argv[1:], os.environ if environ is None else environ)
    if argv and argv[0] == "absence":
        return _main_absence(argv[1:], os.environ if environ is None else environ)
    if argv and argv[0] == "gather":
        return _main_gather(argv[1:], os.environ if environ is None else environ)
    if argv and argv[0] == "drafts":
        return _main_drafts(argv[1:], os.environ if environ is None else environ)
    if argv and argv[0] == "wrapped-compounds":
        return _main_wrapped(argv[1:])
    if argv and argv[0] == "parse":
        return _main_parse(argv[1:])
    if argv and argv[0] == "authorship":
        return _main_authorship(argv[1:])
    if argv and argv[0] == "page-budget":
        return _main_page_budget(argv[1:])
    if argv and argv[0] == "save-posting":
        return _main_save_posting(argv[1:])
    if argv and argv[0] == "change-page":
        return _main_change_page(argv[1:], os.environ if environ is None else environ)
    # Not in the top-level --help list, for the same reason as save-posting: that list is
    # docs/specs/cli.md section 4.
    if argv and argv[0] == "find-lines":
        return _main_find_lines(argv[1:], os.environ if environ is None else environ)
    if argv and argv[0] == "roles":
        return _main_roles(argv[1:], os.environ if environ is None else environ)
    if argv and argv[0] == "try":
        return _main_try(argv[1:], os.environ if environ is None else environ)
    if argv and argv[0] == "ready":
        return _main_ready(argv[1:], os.environ if environ is None else environ)
    if argv and argv[0] == "build":
        return _main_build(argv[1:], os.environ if environ is None else environ)
    if argv and argv[0] == "setup":
        return _main_setup(argv[1:], os.environ if environ is None else environ)
    if argv and argv[0] == "note":
        return _main_note(argv[1:], os.environ if environ is None else environ)
    if argv and argv[0] == "report":
        return _main_report(argv[1:], os.environ if environ is None else environ)
    if argv and argv[0] == "trail":
        return _main_trail(argv[1:], os.environ if environ is None else environ)
    if argv and argv[0] == "answers":
        return _main_answers(argv[1:], os.environ if environ is None else environ)
    if argv and argv[0] == "keyword-count":
        return _main_keyword_count(argv[1:])
    if argv and argv[0] == "polish":
        return _main_polish(argv[1:], os.environ if environ is None else environ)
    if argv and argv[0] in _APPLICATION_COMMANDS:
        return _main_application(argv[0], argv[1:], os.environ if environ is None else environ)
    return _main_keywords(argv, os.environ if environ is None else environ)


_KEYWORDS_DEFAULTS = (("--postings", "postings"), ("--terms", "terms.tsv"))


def _keywords_args(argv, environ):
    """The parsed keywords command line, with ``--postings`` and ``--terms`` taken from the
    config when the command line lacks them. Returns (args, error code or None, notices). When the
    config cannot supply what is missing, the usage error is argparse's own words, as before
    the config existed; the config is read only when one of those two flags is missing and
    nothing else required is."""
    _CATCH_REQUIRED[0] = True
    try:
        try:
            return _build_parser().parse_args(argv), None, []
        except _MissingRequired as missing:
            first = missing
    finally:
        _CATCH_REQUIRED[0] = False
    names = first.message.split(": ", 1)[1].split(", ")
    flags = dict(_KEYWORDS_DEFAULTS)
    if any(name not in flags for name in names):
        first.parser.say(first.message)
    try:
        defaults = config.load_defaults(environ)
    except config.ConfigError as exc:
        _err(exc.line() + "\n")
        return None, 2, []
    if defaults is None:
        first.parser.say(first.message)
    injected = []
    for flag, name in _KEYWORDS_DEFAULTS:
        if flag in names:
            injected += [flag, defaults.path(name)]
    args = _build_parser().parse_args(argv[:2] + injected + argv[2:])
    notices = [defaults.using(name) + "\n" for flag, name in _KEYWORDS_DEFAULTS if flag in names]
    return args, None, notices


def _target_is_new(path):
    """True when nothing is at ``path`` (a link, even a dangling one, is something)."""
    try:
        return not os.path.lexists(path)
    except (OSError, ValueError):
        return False


def _write_demand(out, text, was_new):
    """Write the demand table to ``out``. A file that was not there when ``was_new`` was
    decided is created exclusively and without following a link at its path, so a link put
    there afterwards makes the open fail; a file that existed is opened to be replaced, as it
    always was."""
    if was_new:
        handle = reader_harness.open_new(out, False, encoding="utf-8", newline="\n")
    else:
        handle = open(out, "w", encoding="utf-8", newline="\n")
    with handle:
        handle.write(text)


def _main_keywords(argv, environ):
    args, failed, notices = _keywords_args(argv, environ)
    if failed:
        return failed
    if _newer_given(args.terms, getattr(args, "postings", None), getattr(args, "out", None),
                    *getattr(args, "copy", ()), *getattr(args, "files", ())):
        return 2
    if args.mode == "demand":
        for notice in notices:
            _err(notice)
    out_was_new = False
    if args.mode == "demand" and args.out:
        out_was_new = _target_is_new(args.out)
        refused = _write_refused([args.out], environ)
        if refused is not None:
            return refused
    try:
        terms = keywords.load_terms(args.terms)
    except keywords.KeywordError as exc:
        result = keywords.Result(2, False, error=keywords._one_line("cannot run: %s" % exc))
    else:
        if args.mode == "demand":
            result = keywords.run("demand", terms=terms, postings=args.postings)
        elif args.mode == "coverage":
            result = keywords.run("coverage", terms=terms, copy=args.files,
                                  keep_notes=args.keep_notes)
        else:
            result = keywords.run("report", terms=terms, postings=args.postings,
                                  copy=args.copy, keep_notes=args.keep_notes)
    if args.mode != "demand" and not result.pdf_copy_error:
        for notice in notices:
            _err(notice)
    if result.ran and args.mode == "demand" and args.out:
        try:
            _write_demand(args.out, result.text[:-1], out_was_new)
        except OSError as exc:
            _err("cannot run: cannot write %s: %s\n"
                 % (barred.printed_path(args.out), exc.strerror or exc))
            return 2
    if not result.ran:
        _err(result.error + "\n")
        return result.exit_code
    _out(result.text)
    return result.exit_code


if __name__ == "__main__":
    sys.exit(main())
