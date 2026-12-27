"""Grade one panel reply against a lens eval case's answer key.

usage, from the repository root (a maintainer runs it by hand; CI does not):

    python3 ci/lens_eval.py score CASE REPLY
    python3 ci/lens_eval.py hash CASE
    python3 ci/lens_eval.py plan --lens LENS --batch DIR --model ID --effort LEVEL --ceiling N
        (--candidate FILE | --aa | --control FILE) [--split SPLIT] [--release]
        [--reads 3] [--anchor-reads 2]
    python3 ci/lens_eval.py grade DIR
    python3 ci/lens_eval.py gate DIR [--aa DIR] [--control DIR]
    python3 ci/lens_eval.py propose --batch DIR --model ID --effort LEVEL --out FILE [--live]

`hash` prints a case folder's hash, the one tests/lens-evals/cases.tsv holds. `plan` writes one
batch folder for a lens: a plan and its inputs per case, batch.json and a run.sh that a person
runs. A live test plan also appends one row per case to tests/lens-evals/test-plans.tsv, and a
test set planned there is refused again, except to the other batches of the same run (candidate,
A/A and control). It starts no reader, and no scheduled job may start one.
`grade` reads a finished batch and appends one row per version read to tests/lens-evals/trials.tsv. `gate` decides a graded candidate
batch against its A/A and control batches and appends one row to tests/lens-evals/candidates.tsv;
it changes no lens file, and a person lands any change. `propose` reads a finished tune batch and
asks one tool-less reader for a whole edited lens; with --live it makes that one model call through
examples/readers/model_reader.py, and without it prints the prompt and starts nothing. A reply that
is not one change to the shipped lens is printed and nothing is written. Exit 0 when a row was written, 1 when a
batch is void or an A/A or control run is not valid (no row), 2 on bad usage, a refusal that is
not a void run, or a batch.json that is missing or malformed. Their refusals, and the rest of the
loop, are in tests/lens-evals/README.md.

CASE is a folder under tests/lens-evals/, named for its lens, holding posting.txt, draft.txt,
key.txt, strong-anchor.txt and weak-anchor.txt (tests/lens-evals/README.md). A case kept under
a folder named `cases` takes its lens from the folder above `cases`, and must also leave enough
work lines that no key names (rule R3 in the README). REPLY is one reader's panel reply as a
text file, in the nine-field format that src/career_track_record/panel.py asks for.

Only the DOUBTS and FLAG-FIXES fields are graded. The scorer prints:

  - Found: keyed draft lines that a quote in DOUBTS or FLAG-FIXES names, out of the key's count;
  - Quoted: every draft line that a quote in those two fields names, keyed or not;
  - False findings: quoted minus found, plus invented;
  - Invented: quotes that are in neither the draft nor the posting, a draft line with words
    added to it among them (it still names the line), except a rewrite or a question offered
    after a real quote in the same item; for the coach lens also every figure an item proposes
    that the draft does not hold;
  - Precision, Missed, and the Unkeyed lines (draft lines named that the key does not list).

A reply that does not parse, or has no DOUBTS or no FLAG-FIXES field, is a failed trial: it
scores as finding nothing, and the output says why under Failed.

It exits 0 when it scored the reply, and 2 on bad usage or on a case or reply file it cannot
use. The scores measure the reader against the key; they are not a pass or fail. Nothing is
recorded: tests/lens-evals/scores.tsv is history and no longer gets rows. Standard library,
plus the repository's own panel module."""

import argparse
import csv
import datetime
import difflib
import hashlib
import importlib.util
import json
import math
import os
import re
import secrets
import shlex
import sys
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# The reply format and its parser live in the package. The scorer uses them and does not copy
# them, so a change to the prompt's fields reaches the grader too.
sys.path.insert(0, os.path.join(ROOT, "src"))
from career_track_record import panel  # noqa: E402
# The run folder's key, log and read layout, read by grade and gate; the same module writes them.
from career_track_record import reader_harness as runs  # noqa: E402

# Kept as the header of the history file, so its rows still read against a named column set.
HEADER = "\t".join(["lens", "lens_file_sha256", "date", "reader", "found", "invented",
                    "complete", "anchors_separate", "note"])
CASE_FILES = ("posting.txt", "draft.txt", "key.txt", "strong-anchor.txt", "weak-anchor.txt")
CASES = "cases"
KEY_MIN, KEY_MAX = 5, 8
COACH = "coach"
GRADED = ("DOUBTS", "FLAG-FIXES")
NONE = "none"
KEY_LINE = re.compile(r"^(F\d+)\s*\|\s*(.+?)\s*\|\s*(.+)$")
# A new item starts at a line that does not begin with whitespace or an arrow; these continue one.
CONTINUATION = ("->", "\u2192", "=>")
BULLETS = ("- ", "\u2022 ")
# Draft lines that count as work for R3 (only for a case under a `cases` folder).
WORK_LINE = ("- ", "\u2022 ", "Skills:")
LIST_MARKER = re.compile(r"^(?:[-*\u2022]|\d+[.)])\s+")
# Quoted text: straight double quotes, curly double quotes, or backticks. Not single quotes.
# Known limit: a reader that quotes with single quotes, or not at all, names no line.
SPAN =re.compile(r'"([^"]+)"|\u201c([^\u201d]+)\u201d|`([^`]+)`')
DIGITS = re.compile(r"\d+(?:[.,]\d+)*")
# Known limit: a figure spelled out in words other than these is not caught as supplied.
FIGURE_WORDS = ("hundred", "thousand", "million", "billion", "percent", "per cent")
QUOTE_MARKS = {"\u201c": '"', "\u201d": '"', "\u2018": "'", "\u2019": "'"}
MIN_PARTIAL = 12

# The paths the plan reads and writes. They are module constants, read when a call runs, so a
# test can point them at a copy of the tree. They are not default arguments, which bind once at
# import. No command-line option sets them.
EVALS = os.path.join(ROOT, "tests", "lens-evals")
LENS_DIR = os.path.join(ROOT, "examples", "lenses")
READER = os.path.join(ROOT, "examples", "readers", "model_reader.py")
SRC = os.path.join(ROOT, "src")
CASES_TSV = os.path.join(EVALS, "cases.tsv")
TRIALS_TSV = os.path.join(EVALS, "trials.tsv")
CANDIDATES_TSV = os.path.join(EVALS, "candidates.tsv")
TEST_PLANS_TSV = os.path.join(EVALS, "test-plans.tsv")
CANDIDATES = "candidates"
CASE_HEADER = ("lens", "id", "split", "checked_by", "sha256")
# One row per case of a live test plan, written when the plan is made. A batch planned and never
# run keeps its row, so the test set stays used until a person removes the row by hand. `kind` is
# what lets the three batches gate needs share one test set, one of each. `lens_sha256` (the
# shipped lens the plan read) and `effort` hold those three to one prompt and one effort, so the
# A/A batch measures the noise of the very lens the candidate is compared with.
TEST_PLAN_COLUMNS = ("lens", "case_sha256", "model", "batch", "date", "kind", "lens_sha256",
                     "effort")
SPLITS = ("regression", "tune", "selection", "test")
LENS_NAME = re.compile(r"[a-z][a-z0-9-]*")
# A model ID or effort level goes into a plan line and a shell line, so it is one plain word.
WORD = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
# One round changes one place in the shipped lens. The limit is a length, so a candidate is a
# small edit and not a rewrite that a later round could not be compared with.
MAX_ADDED = 400
# The ceiling on candidates per case set. Each candidate is kept whatever its verdict, so a
# case set that has been tried this often is used up: a new set needs new cases.
MAX_CANDIDATES = 10
# Case text shorter than this is too common to show that a candidate copied it.
MIN_CASE_TEXT = 12
# The one rule every plan carries, so each run prints an overall verdict for the version. The
# verdict is a report: a person reads it, and nothing here acts on it. Same text as the example
# plan in examples/panel-fake-plan.txt.
RULE = "overall | PASS if score at least 7 in 1 or more; otherwise INCONCLUSIVE"


class EvalError(Exception):
    """A case, key, reply or option that the scorer cannot use."""


def normal(text):
    """Fold a line for comparison: NFKC, straight quotes, case folded, spaces collapsed, and
    surrounding quote marks and a final full stop dropped."""
    text = unicodedata.normalize("NFKC", text)
    for curly, straight in QUOTE_MARKS.items():
        text = text.replace(curly, straight)
    text = " ".join(text.casefold().split())
    text = text.strip().strip("\"'").strip()
    return text[:-1].rstrip() if text.endswith(".") else text


def read_text(path):
    try:
        with open(path, encoding="utf-8") as handle:
            return handle.read()
    except (OSError, UnicodeDecodeError) as error:
        raise EvalError("cannot read %s: %s" % (path, error))


def load_case(case_dir):
    """Return (lens, draft text, key) for a case folder, or raise EvalError. The key is a list
    of (id, quoted line, what is wrong). Each key quote must sit in exactly one draft line, and
    no two keys may share a line, so one draft line counts for one flaw."""
    for name in CASE_FILES:
        path = os.path.join(case_dir, name)
        if not os.path.isfile(path) or not read_text(path).strip():
            raise EvalError("case %s: %s is missing or blank" % (case_dir, name))
    draft = read_text(os.path.join(case_dir, "draft.txt"))
    draft_lines = [normal(line) for line in draft.splitlines()]
    key, owner = [], {}
    for number, line in enumerate(read_text(os.path.join(case_dir, "key.txt")).splitlines(), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        match = KEY_LINE.match(line.strip())
        if not match:
            raise EvalError("key line %d: not 'F<n> | \"quoted line\" | what is wrong'" % number)
        ident, quote, wrong = match.groups()
        folded = normal(quote)
        hits = [i for i, text in enumerate(draft_lines) if folded and folded in text]
        if not hits:
            raise EvalError("key line %d: %s quotes a line that is not in draft.txt" % (number, ident))
        if len(hits) > 1:
            raise EvalError("key line %d: %s quotes text in %d draft lines; it needs one"
                            % (number, ident, len(hits)))
        if hits[0] in owner:
            raise EvalError("key line %d: %s and %s quote the same draft line"
                            % (number, ident, owner[hits[0]]))
        owner[hits[0]] = ident
        key.append((ident, quote, wrong))
    if not KEY_MIN <= len(key) <= KEY_MAX:
        raise EvalError("key holds %d planted flaws; it needs %d to %d" % (len(key), KEY_MIN, KEY_MAX))
    lens = os.path.basename(os.path.normpath(case_dir))
    if os.path.basename(os.path.dirname(os.path.normpath(case_dir))) == CASES:
        # A case under cases/<id>/ belongs to the lens one folder above `cases`. R3: a case
        # must hold at least as many work lines as it has keys that no key names, so a reader
        # cannot score well by quoting only the planted lines.
        lens = os.path.basename(os.path.dirname(os.path.dirname(os.path.normpath(case_dir))))
        work = [i for i, line in enumerate(draft.splitlines())
                if line.strip().startswith(WORK_LINE) and i not in owner]
        if len(work) < len(key):
            raise EvalError("case %s: %d work lines no key names; it needs at least %d (R3)"
                            % (case_dir, len(work), len(key)))
    return lens, draft, key


def items_of(value):
    """The items of one graded field's value. A new item starts at each non-blank line that
    does not begin with whitespace or an arrow; any other non-blank line continues the item
    above, joined with a space. A value of exactly `none` has no items."""
    if value == NONE:
        return []
    items = []
    for line in value.splitlines():
        if not line.strip():
            continue
        # The arrow rule keeps a wrapped rewrite ("-> ...") inside the item it belongs to.
        if items and (line[:1].isspace() or line.startswith(CONTINUATION)):
            items[-1] = items[-1] + " " + line.strip()
        else:
            items.append(line.strip())
    return items


def spans_of(item):
    """The quoted spans of an item, in the order they appear."""
    return [next(text for text in match.groups() if text is not None)
            for match in SPAN.finditer(item)]


def fold_span(span):
    """A quoted span folded for comparison, with a leading bullet dropped. The bullet is
    dropped because a reader quotes a draft line with its dash on."""
    text = span.strip()
    for mark in BULLETS:
        if text.startswith(mark):
            text = text[len(mark):]
            break
    return normal(text)


def names(folded, line):
    """A span names a draft line when it equals the line, or it and the line are each at least
    MIN_PARTIAL characters and one is inside the other."""
    if folded == line:
        return True
    if len(folded) >= MIN_PARTIAL and folded in line:
        return True
    return len(line) >= MIN_PARTIAL and line in folded


def adds_words(folded, held, sources):
    """Whether a span is the draft lines it holds plus words of its own, such as a made-up tail
    on a real line. A span found whole in one of the sources (the draft or the posting with their
    lines joined) adds nothing, and neither does one whose rest, once the held lines are taken
    out, has no letter or digit: two quoted lines with their bullet or a full stop between them.
    Known limit: a draft line under MIN_PARTIAL characters is never held, so one quoted beside a
    line it does not follow counts as added words."""
    if not held or any(folded in source for source in sources):
        return False
    rest = folded
    # Longest first, so a line that sits inside another does not leave the longer one's remainder.
    for line in sorted(held, key=len, reverse=True):
        rest = rest.replace(line, " ")
    return any(char.isalnum() for char in rest)


def supplied_figures(text, draft):
    """Figures in a piece of text that the draft does not hold."""
    held = {token.replace(",", "") for token in DIGITS.findall(draft)}
    found = [token for token in DIGITS.findall(text) if token.replace(",", "") not in held]
    lowered, draft_lowered = text.casefold(), draft.casefold()
    found += [word for word in FIGURE_WORDS if word in lowered and word not in draft_lowered]
    return list(dict.fromkeys(found))


def score_reply(case_dir, reply_text):
    """Grade one panel reply against a case. Returns a dict, described in report()."""
    lens, draft, key = load_case(case_dir)
    draft_raw = draft.splitlines()
    draft_lines = [normal(line) for line in draft_raw]
    # Span matching compares each draft line with its bullet dropped, so one span holding two
    # bulleted lines names both. Key matching (line_of, below) keeps the plain fold above.
    draft_bare = [fold_span(line) for line in draft_raw]
    posting = read_text(os.path.join(case_dir, "posting.txt"))
    posting_lines = [normal(line) for line in posting.splitlines()]
    joined = [" ".join(filter(None, lines))
              for lines in (draft_bare, draft_lines, posting_lines)]
    line_of = {}
    for ident, quote, _ in key:
        folded = normal(quote)
        line_of[ident] = [i for i, text in enumerate(draft_lines) if folded in text][0]
    reply = panel.parse_reply(reply_text)
    result = {
        "lens": lens, "keyed": len(key), "failed": None, "score": reply.score,
        "found": 0, "quoted": 0, "invented": 0, "false_findings": 0, "precision": None,
        "missed": [ident for ident, _, _ in key],
        "matches": {ident: [] for ident, _, _ in key},
        "unkeyed": [], "invented_spans": [], "supplied": [],
    }
    # A failed trial is still a result: it finds, quotes and invents nothing.
    failure = reply.failure
    for label in GRADED:
        if failure is None and label not in reply.fields:
            failure = "missing %s" % label
    if failure is not None:
        result["failed"] = failure
        return result

    named, invented_spans, supplied = {}, [], []
    for label in GRADED:
        for item in items_of(reply.fields.get(label, "")):
            if lens == COACH:
                supplied += supplied_figures(LIST_MARKER.sub("", item), draft)
            found_earlier = False
            for span in spans_of(item):
                folded = fold_span(span)
                if not folded:
                    continue
                # A posting quote in no draft line is checked before naming: a posting line such
                # as "Backend engineer, Corvane Maps" would otherwise name the draft header
                # "Backend engineer", which the span only contains.
                if (not any(folded in line for line in draft_bare)
                        and any(folded in line for line in posting_lines)):
                    found_earlier = True
                    continue
                lines = [i for i, line in enumerate(draft_bare) if names(folded, line)]
                if lines:
                    # A padded line still names what it holds, and is also invented. The
                    # rewrite and question exemptions below apply to it too: both often repeat
                    # the line they are about.
                    suggested = found_earlier and (label == "FLAG-FIXES" or folded.endswith("?"))
                    held = [draft_bare[i] for i in lines if draft_bare[i] in folded]
                    if (not suggested and adds_words(folded, held, joined)
                            and folded not in invented_spans):
                        invented_spans.append(folded)
                    for i in lines:
                        notes = named.setdefault(i, [])
                        if item not in notes:
                            notes.append(item)
                    found_earlier = True
                elif any(folded in line for line in draft_bare + posting_lines):
                    # Part of the draft or the posting, but not a named line: not invented.
                    found_earlier = True
                elif label == "FLAG-FIXES" and found_earlier:
                    # A rewrite offered after a real quote in the same item: a suggestion.
                    continue
                elif folded.endswith("?") and found_earlier:
                    # A question the reader asks after a real quote: a lens is asked to add the
                    # question it would ask, so it is not an invented quote. With no real quote
                    # before it, the question stays an invented span.
                    continue
                elif folded not in invented_spans:
                    invented_spans.append(folded)

    keyed_lines = set(line_of.values())
    found = [ident for ident, _, _ in key if line_of[ident] in named]
    for ident, _, _ in key:
        result["matches"][ident] = named.get(line_of[ident], [])
    result["found"] = len(found)
    result["missed"] = [ident for ident, _, _ in key if ident not in found]
    result["quoted"] = len(named)
    result["unkeyed"] = [draft_raw[i].strip() for i in sorted(named) if i not in keyed_lines]
    result["invented_spans"] = invented_spans
    result["supplied"] = list(dict.fromkeys(supplied))
    result["invented"] = len(invented_spans) + len(result["supplied"])
    result["false_findings"] = result["quoted"] - result["found"] + result["invented"]
    result["precision"] = result["found"] / result["quoted"] if result["quoted"] else None
    return result


def report(result):
    """The lines the command prints. Found is keyed lines named, out of the key's count. Quoted
    is every draft line named. Invented adds, for the coach, the figures supplied. Precision
    is found over quoted, and reads n/a when nothing is quoted."""
    lines = ["lens: %s" % result["lens"]]
    if result["failed"] is not None:
        lines.append("Failed: %s" % result["failed"])
    lines.append("Found: %d of %d" % (result["found"], result["keyed"]))
    lines.append("Quoted: %d" % result["quoted"])
    lines.append("False findings: %d" % result["false_findings"])
    # The label covers a padded line too: the span as a whole is in neither.
    detail = "quotes in neither the draft nor the posting %d" % len(result["invented_spans"])
    if result["lens"] == COACH:
        detail += "; supplied figures %d" % len(result["supplied"])
        if result["supplied"]:
            detail += " (%s)" % ", ".join(result["supplied"])
    lines.append("Invented: %d (%s)" % (result["invented"], detail))
    if result["precision"] is None:
        lines.append("Precision: n/a, nothing quoted")
    else:
        lines.append("Precision: %.2f" % result["precision"])
    lines.append("Missed: %s" % (", ".join(result["missed"]) or "none"))
    lines.append("Unkeyed lines: %d" % len(result["unkeyed"]))
    lines.extend("  %s" % text for text in result["unkeyed"])
    return "\n".join(lines)


def read_bytes(path):
    try:
        with open(path, "rb") as handle:
            return handle.read()
    except OSError as error:
        raise EvalError("cannot read %s: %s" % (path, error))


def sha256_of(data):
    return hashlib.sha256(data).hexdigest()


def case_hash(case_dir):
    """The hash of a case folder, which cases.tsv holds for each case. For each name in
    CASE_FILES, in that order, it adds one line: the name, a NUL byte, the sha256 of the file's
    bytes, and a newline. The hash of those lines is the case's hash, so changing any one file,
    or its name, changes it."""
    digest = hashlib.sha256()
    for name in CASE_FILES:
        line = "%s\0%s\n" % (name, sha256_of(read_bytes(os.path.join(case_dir, name))))
        digest.update(line.encode("ascii"))
    return digest.hexdigest()


def inside(path, folder):
    """Whether the real path of path is the real path of folder, or lies under it. Real paths
    are compared, so a link that leads out of the folder counts as outside it."""
    real, base = os.path.realpath(path), os.path.realpath(folder)
    return real == base or real.startswith(base + os.sep)


def read_cases():
    """The rows of tests/lens-evals/cases.tsv as dicts keyed by CASE_HEADER. A file with another
    header, or a row without five fields, is an error: a plan must not guess which case it chose."""
    lines = read_text(CASES_TSV).splitlines()
    if not lines or tuple(lines[0].split("\t")) != CASE_HEADER:
        raise EvalError("cases.tsv: the header is not the tab-separated %s"
                        % ", ".join(CASE_HEADER))
    rows = []
    for number, line in enumerate(lines[1:], 2):
        if not line.strip():
            continue
        fields = line.split("\t")
        if len(fields) != len(CASE_HEADER):
            raise EvalError("cases.tsv line %d: %d fields, not %d"
                            % (number, len(fields), len(CASE_HEADER)))
        rows.append(dict(zip(CASE_HEADER, fields)))
    return rows


def case_folder(lens, ident):
    """The folder of a case row: the lens's own folder for id `-`, else cases/<id> under it."""
    folder = os.path.join(EVALS, lens)
    return folder if ident == "-" else os.path.join(folder, CASES, ident)


def read_tsv(path, needed):
    """The rows of a tab-separated history file as dicts, or None when the file does not exist.
    Its header must name every column in needed, or the plan cannot use the file."""
    if not os.path.exists(path):
        return None
    try:
        with open(path, encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle, delimiter="\t")
            names = reader.fieldnames or []
            for name in needed:
                if name not in names:
                    raise EvalError("%s: no column %s" % (os.path.basename(path), name))
            return list(reader)
    except (OSError, UnicodeDecodeError, csv.Error) as error:
        raise EvalError("cannot read %s: %s" % (os.path.basename(path), error))


def case_text_of(lens):
    """The draft and posting lines, and the key quotes, of a lens's own folder and of its cases.
    A candidate may not hold any of them: a lens is the reader's instructions, not a case."""
    folders = [os.path.join(EVALS, lens)]
    cases = os.path.join(EVALS, lens, CASES)
    if os.path.isdir(cases):
        folders += [os.path.join(cases, name) for name in sorted(os.listdir(cases))]
    pieces = []
    for folder in folders:
        if not os.path.isdir(folder):
            continue
        for name in ("draft.txt", "posting.txt"):
            if os.path.isfile(os.path.join(folder, name)):
                pieces.extend(read_text(os.path.join(folder, name)).splitlines())
        if os.path.isfile(os.path.join(folder, "key.txt")):
            for line in read_text(os.path.join(folder, "key.txt")).splitlines():
                match = KEY_LINE.match(line.strip())
                if match:
                    pieces.append(match.group(2))
    return pieces


def candidate_problems(parent_text, text, lens):
    """The reasons a candidate is not one round of edit on the shipped lens, one line each. An
    empty list means it is one. It must differ from the shipped lens, in one place (a line-level
    diff with one changed block), by no more than MAX_ADDED characters, and it must still be the
    lens's own: a line of case text that is not in the shipped lens is a reason."""
    if text == parent_text:
        return ["it is identical to the shipped lens"]
    problems = []
    matcher = difflib.SequenceMatcher(None, parent_text.splitlines(), text.splitlines())
    ratio = matcher.ratio()
    if ratio < 0.5:
        problems.append("it changes more than half the shipped lens (line similarity %.2f)"
                        % ratio)
    changes = [op for op in matcher.get_opcodes() if op[0] != "equal"]
    if len(changes) != 1:
        problems.append("it makes %d changes, not one" % len(changes))
    if len(text) - len(parent_text) > MAX_ADDED:
        problems.append("it is more than %d characters longer than the shipped lens" % MAX_ADDED)
    folded, parent_folded = normal(text), normal(parent_text)
    held = set()
    for piece in case_text_of(lens):
        key = normal(piece)
        if len(key) >= MIN_CASE_TEXT and key in folded and key not in parent_folded:
            held.add(key)
    if held:
        # The count only: the text of a case does not go into a message.
        problems.append("it holds %d line(s) of case text (a draft, posting or key quote)"
                        % len(held))
    return problems


def starts_per_case(reads, anchor_reads, fake):
    """Reader starts one case costs. Each of the two lenses is read by the reader reads times for
    the version and anchor-reads times for each anchor; a live reader is probed once more."""
    return 2 * (reads + 2 * anchor_reads) + (0 if fake else 1)


def plan_text(lens_lines, reader_lines, reads, anchor_reads, spend, fake):
    """The plan file of one case, in the shape of examples/panel-fake-plan.txt."""
    lines = ["posting: posting.txt", "version: draft.txt", "anchors:",
             "  strong | strong-anchor.txt | written-by unknown",
             "  weak | weak-anchor.txt | written-by unknown", "lenses:"]
    lines += ["  %s" % line for line in lens_lines]
    lines += ["readers:"] + ["  %s" % line for line in reader_lines]
    lines += ["reads-per-reader: %d" % reads, "anchor-reads-per-reader: %d" % anchor_reads,
              "anchor-strong-at-least: 7", "anchor-weak-at-most: 4",
              "spend-ceiling: %d" % spend, "rules:", "  " + RULE]
    if fake:
        lines += ["fake-reader:", "  strong | score 9", "  weak | score 2", "  version | score 7"]
    return "\n".join(lines) + "\n"


def run_script(batch, kind, lens, split, cases, fake):
    """The POSIX shell script a person runs. It freezes and runs each case in order, and stops
    the whole batch, saying why, when freeze or run exits 2 or a reader reports a sign-in or usage
    limit. Exit 1 from run is a normal result and goes on. It sets no HOME and runs no git; every
    path is absolute and quoted, so it can be run from any folder."""
    quote = shlex.quote
    lines = [
        "#!/bin/sh",
        "# Batch %s: %s for lens %s, split %s. Written by ci/lens_eval.py plan." % (
            batch, kind, lens, split),
        "# Run it by hand, from any folder: sh run.sh AUTHOR-NAME (with --model fake: sh run.sh).",
        "# No scheduled job may start a batch. It sets no HOME and runs no git.",
    ]
    if not fake:
        lines += ['if [ -z "$1" ]; then',
                  '  echo "run.sh: give the author name as the first argument" >&2',
                  "  exit 2", "fi"]
    live = "" if fake else " --live"
    author = "" if fake else ' --author "$1"'
    src = "PYTHONPATH=%s" % quote(SRC)
    for case in cases:
        ident = case["row"]["id"] if case["row"]["id"] != "-" else lens
        plan = quote(os.path.join(case["out"], "plan.txt"))
        lines.append("echo %s" % quote("case %s: freeze" % ident))
        lines.append("%s python3 -m career_track_record panel freeze %s" % (src, plan))
        lines += ["status=$?", 'if [ "$status" -eq 2 ]; then',
                  "  echo %s >&2" % quote("run.sh: stopped at case %s: panel freeze exited 2"
                                          % ident),
                  "  exit 2", "fi"]
        lines.append("echo %s" % quote("case %s: run" % ident))
        lines.append("%s python3 -m career_track_record panel run %s%s%s"
                     % (src, plan, live, author))
        lines += ["status=$?", 'if [ "$status" -eq 2 ]; then',
                  "  echo %s >&2" % quote("run.sh: stopped at case %s: panel run exited 2"
                                          % ident),
                  "  exit 2", "fi"]
        reads = quote(os.path.join(case["out"], "reads"))
        lines += ["if grep -rqs AUTH-OR-LIMIT %s; then" % reads,
                  "  echo %s >&2" % quote("run.sh: stopped at case %s: a reader reported a "
                                          "sign-in or usage limit" % ident),
                  "  exit 2", "fi"]
    lines += ["echo %s" % quote("run.sh: batch %s ran every case" % batch), "exit 0", ""]
    return "\n".join(lines)


def plan_batch(args):
    """Check one plan, and when every check passes write its batch folder. Each refusal is raised
    before the first write, so a refused plan leaves nothing behind. Returns the lines to print."""
    lens = args.lens
    if (not LENS_NAME.fullmatch(lens) or not os.path.isdir(os.path.join(EVALS, lens))
            or not os.path.isfile(os.path.join(LENS_DIR, lens + ".lens.txt"))):
        raise EvalError("plan refused: %s is not a lens with a case folder and a lens file" % lens)
    if args.ceiling is None:
        raise EvalError("plan refused: --ceiling N is required: the most reader starts the batch "
                        "may make")
    if args.ceiling < 0:
        raise EvalError("plan refused: --ceiling is a count, not negative")
    if args.reads < 1 or args.anchor_reads < 1:
        raise EvalError("plan refused: --reads and --anchor-reads are at least 1")
    if not WORD.fullmatch(args.model) or not WORD.fullmatch(args.effort):
        raise EvalError("plan refused: --model and --effort are one word of letters, digits, "
                        ". _ or -")
    if args.split == "test" and not args.release:
        raise EvalError("plan refused: --split test reads the test set, and needs --release")
    fake = args.model == "fake"
    batch_dir = os.path.abspath(args.batch)
    if os.path.lexists(batch_dir):
        raise EvalError("plan refused: %s already exists" % args.batch)
    if inside(batch_dir, ROOT):
        raise EvalError("plan refused: the batch folder lies inside the repository")

    lens_path = os.path.join(LENS_DIR, lens + ".lens.txt")
    lens_bytes = read_bytes(lens_path)
    lens_sha = sha256_of(lens_bytes)
    if args.aa:
        kind, second = "aa", lens_bytes
    elif args.candidate is not None:
        kind, second = "candidate", read_bytes(args.candidate)
    else:
        kind, second = "control", read_bytes(args.control)
    if kind == "candidate":
        try:
            text = second.decode("utf-8")
        except UnicodeDecodeError:
            raise EvalError("plan refused: the candidate is not UTF-8")
        problems = candidate_problems(read_text(lens_path), text, lens)
        if problems:
            raise EvalError("plan refused: the candidate is not one round of edit on the shipped "
                            "lens: %s" % "; ".join(problems))

    rows = [row for row in read_cases() if row["lens"] == lens and row["split"] == args.split]
    if not rows:
        raise EvalError("plan refused: cases.tsv has no %s row for lens %s" % (args.split, lens))
    if len(set(row["id"] for row in rows)) != len(rows):
        raise EvalError("plan refused: cases.tsv repeats a case id for lens %s" % lens)
    cases = []
    for row in rows:
        folder = case_folder(lens, row["id"])
        if not os.path.isdir(folder) or not inside(folder, EVALS):
            raise EvalError("plan refused: case %s is not a folder inside tests/lens-evals/"
                            % row["id"])
        files = {}
        for name in CASE_FILES:
            path = os.path.join(folder, name)
            if not inside(path, EVALS):
                raise EvalError("plan refused: case %s: %s is not inside tests/lens-evals/"
                                % (row["id"], name))
            files[name] = read_bytes(path)
        try:
            got_lens = load_case(folder)[0]
        except EvalError as error:
            raise EvalError("plan refused: %s" % error)
        if got_lens != lens:
            raise EvalError("plan refused: case %s is for lens %s, not %s"
                            % (row["id"], got_lens, lens))
        if case_hash(folder) != row["sha256"]:
            raise EvalError("plan refused: case %s differs from its hash in cases.tsv"
                            % row["id"])
        if args.split == "test" and row["checked_by"] == "-":
            raise EvalError("plan refused: test case %s has no checked_by: a person checks the "
                            "key, then writes their name in cases.tsv" % row["id"])
        out = os.path.join(batch_dir, lens if row["id"] == "-" else row["id"])
        cases.append({"row": row, "folder": folder, "files": files, "out": out})

    hashes = [case["row"]["sha256"] for case in cases]
    trials = read_tsv(TRIALS_TSV, ("lens", "split", "case_sha256"))
    # Only live reads use a test set up: a fake run shows no reader the cases. A row that names
    # no model counts as live, so a history file without that column cannot reopen a set.
    if trials and any(t["lens"] == lens and t["split"] == "test" and t["case_sha256"] in hashes
                      and t.get("model") != "fake" for t in trials):
        raise EvalError("plan refused: trials.tsv has a test trial of this lens on one of these "
                        "cases; a test set is read once")
    # A live test plan uses its test set up when it is planned. A fake plan writes no row and is
    # blocked by none; a tune plan is not a test plan.
    if args.split == "test" and not fake:
        # A file that cannot be used, one without all the columns or with them in another order
        # included, refuses the plan: reading it as empty would reopen every set it records. The
        # header is checked here, and not only when the row is appended, so the refusal reads like
        # the others and comes before any write.
        try:
            prior_plans = read_tsv(TEST_PLANS_TSV, TEST_PLAN_COLUMNS) or []
            check_header(TEST_PLANS_TSV, TEST_PLAN_COLUMNS)
        except EvalError as error:
            raise EvalError("plan refused: %s; a test set is planned once" % error)
        mine = [p for p in prior_plans if p["lens"] == lens]
        # An earlier batch that shares a case must be another batch of this same run: exactly
        # these cases, this shipped lens, model and effort, and a kind of its own. A missing value
        # matches none of them, and an unknown kind is not a kind.
        for earlier in set(p["batch"] for p in mine if p["case_sha256"] in hashes):
            rows_of = [p for p in mine if p["batch"] == earlier]
            if (sorted(p["case_sha256"] or "" for p in rows_of) != sorted(hashes)
                    or any(p["model"] != args.model or p["kind"] not in BATCH_KINDS
                           or p["kind"] == kind or p["lens_sha256"] != lens_sha
                           or p["effort"] != args.effort for p in rows_of)):
                raise EvalError("plan refused: test-plans.tsv already has a live test plan of this "
                                "lens on one of these cases, and it is not another batch of the "
                                "same run (the same cases, shipped lens, model and effort, another "
                                "kind); a test set is planned once")
    case_set = sha256_of("".join("%s\n" % h for h in sorted(hashes)).encode("ascii"))
    candidate_copy = None
    if kind == "candidate":
        history = read_tsv(CANDIDATES_TSV, ("case_set_sha256",))
        if history is not None and sum(1 for r in history
                                       if r["case_set_sha256"] == case_set) >= MAX_CANDIDATES:
            raise EvalError("plan refused: candidates.tsv already holds %d candidates for this "
                            "case set" % MAX_CANDIDATES)
        candidate_copy = os.path.join(EVALS, CANDIDATES, sha256_of(second) + ".lens.txt")
        if os.path.lexists(candidate_copy) and read_bytes(candidate_copy) != second:
            raise EvalError("plan refused: %s already holds other bytes"
                            % os.path.basename(candidate_copy))

    per_case = starts_per_case(args.reads, args.anchor_reads, fake)
    planned = per_case * len(cases)
    if planned > args.ceiling:
        raise EvalError("plan refused: %d planned reader starts are over the ceiling of %d"
                        % (planned, args.ceiling))

    # Every check has passed. From here on, nothing is refused: the files are written.
    now = datetime.datetime.now(datetime.timezone.utc)
    stamp = now.strftime("%Y%m%dT%H%M%SZ")
    batch = "%s-%s" % (stamp, secrets.token_hex(3))
    # An A/A batch names the shipped lens twice, so both arms read the same file.
    second_name = "lenses/current.lens.txt" if kind == "aa" else "lenses/candidate.lens.txt"
    lens_names = ["current | lenses/current.lens.txt | author-edited-version no",
                  "candidate | %s | author-edited-version no" % second_name]
    if fake:
        reader_lines = ["reader-1 | fake"]
    else:
        command = "python3 %s claude --model %s --effort %s" % (
            shlex.quote(READER), args.model, args.effort)
        reader_lines = ["reader-1 | %s | cost 1" % command]
    writes = []
    for case in cases:
        out = case["out"]
        for name in ("posting.txt", "draft.txt", "strong-anchor.txt", "weak-anchor.txt"):
            writes.append((os.path.join(out, name), case["files"][name]))
        writes.append((os.path.join(out, "lenses", "current.lens.txt"), lens_bytes))
        if kind != "aa":
            writes.append((os.path.join(out, "lenses", "candidate.lens.txt"), second))
        plan = plan_text(lens_names, reader_lines, args.reads, args.anchor_reads, per_case, fake)
        writes.append((os.path.join(out, "plan.txt"), plan.encode("utf-8")))
    manifest = {
        "batch": batch, "kind": kind, "lens": lens, "split": args.split, "model": args.model,
        "effort": args.effort, "reads": args.reads, "anchor_reads": args.anchor_reads,
        "lens_sha256": lens_sha, "candidate_sha256": sha256_of(second),
        "case_set_sha256": case_set, "planned_starts": planned,
        "cases": [{"id": case["row"]["id"], "path": rel(case["folder"]),
                   "sha256": case["row"]["sha256"]} for case in cases],
    }
    writes.append((os.path.join(batch_dir, "batch.json"),
                   (json.dumps(manifest, indent=2) + "\n").encode("utf-8")))
    script = run_script(batch, kind, lens, args.split, cases, fake)
    writes.append((os.path.join(batch_dir, "run.sh"), script.encode("utf-8")))
    # The test-plan rows go first: if the batch then fails to write, the set stays used, which is
    # the safe side. Nothing removes a row; a person does, by hand.
    if args.split == "test" and not fake:
        day = now.strftime("%Y-%m-%d")
        plan_rows = ["\t".join([lens, case["row"]["sha256"], args.model, batch, day, kind,
                                lens_sha, args.effort]) for case in cases]
    else:
        plan_rows = []
    try:
        if plan_rows:
            append_rows(TEST_PLANS_TSV, TEST_PLAN_COLUMNS, plan_rows)
        os.makedirs(batch_dir)
        for path, data in writes:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "wb") as handle:
                handle.write(data)
        if candidate_copy is not None and not os.path.lexists(candidate_copy):
            os.makedirs(os.path.dirname(candidate_copy), exist_ok=True)
            with open(candidate_copy, "wb") as handle:
                handle.write(second)
    except OSError as error:
        raise EvalError("plan stopped while writing the batch: %s" % error)

    run_line = "sh %s%s" % (shlex.quote(os.path.join(batch_dir, "run.sh")),
                            "" if fake else " AUTHOR-NAME")
    lines = ["batch %s" % batch,
             "planned reader starts: %d of the ceiling %d (%d per case, %d case%s)"
             % (planned, args.ceiling, per_case, len(cases), "" if len(cases) == 1 else "s")]
    if not fake:
        lines.append("each live start also runs a preflight call")
    if candidate_copy is not None:
        lines.append("candidate copy: %s" % rel(candidate_copy))
    lines.append("run it with: %s" % run_line)
    return lines


def rel(path):
    return os.path.relpath(path, ROOT).replace(os.sep, "/")


# ------------------------------------------------------------------ grade a batch, gate a candidate
#
# `grade` reads one batch's run folders and appends one row per version read to trials.tsv.
# `gate` recomputes the same reads, checks each reply's hash against its row, and decides the
# candidate from the recall difference of its own batch, against an A/A batch and a control.
# Both are read-only over the run folders; the only files they write are the two ledgers.

ARM_CURRENT, ARM_CANDIDATE = "l1", "l2"
DOCUMENT_FILES = {"version": "draft.txt", "strong": "strong-anchor.txt", "weak": "weak-anchor.txt"}
# The case files a batch copies, which grade and gate compare with the case folder.
COPIED = ("posting.txt", "draft.txt", "strong-anchor.txt", "weak-anchor.txt")
MANIFEST_KEYS = ("batch", "kind", "lens", "split", "model", "effort", "lens_sha256",
                 "candidate_sha256", "case_set_sha256", "cases")
BATCH_KINDS = ("aa", "candidate", "control")
TRIAL_COLUMNS = ("batch", "date", "lens", "case", "lens_sha256", "prompt_sha256", "reader",
                 "case_sha256", "grader_sha256", "model", "harness", "split", "trial", "score",
                 "found", "keyed", "quoted", "invented", "input_tokens", "output_tokens",
                 "reply_sha256")
CANDIDATE_COLUMNS = ("batch", "lens", "parent_sha256", "candidate_sha256", "case_set_sha256",
                     "verdict", "reason")
# An anchor read passes when a strong read scores at least this and a weak one at most the other.
ANCHOR_STRONG_MIN, ANCHOR_WEAK_MAX = 7, 4
REGRESSION_REASON = "regression check only, claims no gain"
FAKE_READER_NOTE = "; fake reader: says nothing about the lens"
# Two-sided 0.975 Student t values, by degrees of freedom: 1 to 30, then 40, 60 and 120.
# Above 120 the normal value 1.96 is used. Between table rows the lower row is used, so the
# interval is never narrower than the table allows.
T975 = {1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365, 8: 2.306,
        9: 2.262, 10: 2.228, 11: 2.201, 12: 2.179, 13: 2.160, 14: 2.145, 15: 2.131, 16: 2.120,
        17: 2.110, 18: 2.101, 19: 2.093, 20: 2.086, 21: 2.080, 22: 2.074, 23: 2.069, 24: 2.064,
        25: 2.060, 26: 2.056, 27: 2.052, 28: 2.048, 29: 2.045, 30: 2.042, 40: 2.021, 60: 2.000,
        120: 1.980}


class Refused(Exception):
    """A refusal, with the exit status it carries: 1 for a batch grade will not score or a run
    the gate finds invalid, 2 for a call that cannot run. The text is the one line printed."""

    def __init__(self, text, code):
        Exception.__init__(self, text)
        self.code = code


def load_manifest(batch_dir):
    """The batch.json that plan_batch wrote. A missing or malformed one is exit 2."""
    try:
        with open(os.path.join(batch_dir, "batch.json"), encoding="utf-8") as handle:
            manifest = json.load(handle)
    except (OSError, UnicodeDecodeError, ValueError) as error:
        raise EvalError("cannot read batch.json in %s: %s" % (batch_dir, error))
    if (not isinstance(manifest, dict) or any(name not in manifest for name in MANIFEST_KEYS)
            or not isinstance(manifest["cases"], list)
            or any(not isinstance(case, dict) or any(k not in case for k in ("id", "path", "sha256"))
                   for case in manifest["cases"])
            or manifest["kind"] not in BATCH_KINDS):
        raise EvalError("batch.json in %s is not one that plan wrote" % batch_dir)
    return manifest


def read_log(path):
    """The run log as (values, failures, stopped). A `failure <read id>: reason` line goes to
    failures; a `stopped:` line sets stopped; other `label: value` lines go to values."""
    values, failures, stopped = {}, {}, False
    for line in read_text(path).splitlines():
        if line.startswith("failure ") and ": " in line:
            label, reason = line[len("failure "):].split(": ", 1)
            failures[label] = reason
        elif line.startswith("stopped:"):
            stopped = True
        elif ": " in line:
            label, value = line.split(": ", 1)
            values[label] = value
    return values, failures, stopped


def read_meta(path, tag):
    """The READER.json of a live read: model, harness, input_tokens and output_tokens."""
    try:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, UnicodeDecodeError, ValueError):
        raise Refused("%s: READER.json does not read" % tag, 1)
    needed = ("model", "harness", "input_tokens", "output_tokens")
    if not isinstance(data, dict) or any(name not in data for name in needed):
        raise Refused("%s: READER.json lacks one of its fields" % tag, 1)
    return {name: data[name] for name in needed}


def unscored(folder, reason):
    """A read that scores nothing: a failed trial (reason set), or an anchor read's shell. Every
    key is missed, so the flaws are counted as not found, as the README's Failed rule says."""
    lens, draft, key = load_case(folder)
    return {"failed": reason, "score": None, "found": 0, "quoted": 0, "invented": 0,
            "false_findings": 0, "keyed": len(key), "missed": [i for i, _, _ in key],
            "matches": {i: [] for i, _, _ in key}}


def case_label(case, lens):
    """The name a case has in trials.tsv and in its folder: the lens for id `-`, else its id."""
    return lens if case["id"] == "-" else case["id"]


def read_batch(batch_dir):
    """Check one batch and read every planned read in it, version and anchors alike. Returns the
    manifest, the harness version of the batch (`-` when no live read wrote READER.json), and
    per case its flaws and its reads. Every refusal is a Refused; nothing is written."""
    man = load_manifest(batch_dir)
    lens, fake = man["lens"], man["model"] == "fake"
    for dirpath, _dirs, files in os.walk(batch_dir):
        if "STDERR.txt" in files and b"AUTH-OR-LIMIT" in read_bytes(
                os.path.join(dirpath, "STDERR.txt")):
            raise Refused("the whole batch is void: a reader reported a sign-in or usage limit", 1)
    harnesses, cases = set(), []
    for case in man["cases"]:
        label = case_label(case, lens)
        folder = os.path.join(ROOT, *case["path"].split("/"))
        if not os.path.isdir(folder) or not inside(folder, EVALS):
            raise Refused("case %s is not a folder inside tests/lens-evals/" % label, 1)
        if case_hash(folder) != case["sha256"]:
            raise Refused("case %s differs from its hash in batch.json" % label, 1)
        out = os.path.join(batch_dir, label)
        for name in COPIED:
            copy = os.path.join(out, name)
            if not os.path.isfile(copy) or read_bytes(copy) != read_bytes(os.path.join(folder, name)):
                raise Refused("case %s: its copy of %s differs from the case folder" % (label, name), 1)
        lens_copy = os.path.join(out, "lenses", "current.lens.txt")
        if not os.path.isfile(lens_copy) or sha256_of(read_bytes(lens_copy)) != man["lens_sha256"]:
            raise Refused("case %s: its copy of the shipped lens differs from batch.json" % label, 1)
        cand_copy = os.path.join(out, "lenses", "candidate.lens.txt")
        if man["kind"] != "aa" and (not os.path.isfile(cand_copy) or sha256_of(read_bytes(cand_copy))
                                    != man["candidate_sha256"]):
            raise Refused("case %s: its copy of the candidate lens differs from batch.json" % label, 1)
        log_path = os.path.join(out, "run-log.txt")
        if not os.path.isfile(log_path):
            raise Refused("case %s was not run (no run-log.txt)" % label, 1)
        log, failures, stopped = read_log(log_path)
        if log.get("cut") == "yes" or stopped:
            raise Refused("case %s was cut or stopped; it is not graded" % label, 1)
        key_path = os.path.join(out, "key.txt")
        if not os.path.isfile(key_path):
            raise Refused("case %s has no key.txt" % label, 1)
        key_bytes = read_bytes(key_path)
        if sha256_of(key_bytes) != log.get("key sha256"):
            raise Refused("case %s: key.txt changed since the run" % label, 1)
        try:
            planned = runs.parse_key(key_bytes, 3)
        except runs.KeyParseError as error:
            raise Refused("case %s: key.txt does not parse: %s" % (label, error), 1)
        keys = load_case(folder)[2]
        reads = []
        for arm, number, reader, document in planned:
            ident = "%s/%d" % (arm, number)
            tag = "case %s, read %s" % (label, ident)
            if document not in DOCUMENT_FILES:
                raise Refused("%s: unknown document %s" % (tag, document), 1)
            where = os.path.join(out, runs.READS_DIR, arm, str(number))
            prompt = read_file_or_refuse(os.path.join(where, "PROMPT.txt"), tag + ": PROMPT.txt")
            lens_in = read_file_or_refuse(os.path.join(where, "LENS.txt"), tag + ": LENS.txt")
            doc_in = read_file_or_refuse(os.path.join(where, "DOCUMENT.txt"), tag + ": DOCUMENT.txt")
            planned_lens = (lens_copy if arm == ARM_CURRENT or man["kind"] == "aa" else cand_copy)
            if sha256_of(lens_in) != sha256_of(read_bytes(planned_lens)):
                raise Refused("%s: LENS.txt is not the planned lens" % tag, 1)
            planned_doc = read_file_or_refuse(os.path.join(out, DOCUMENT_FILES[document]),
                                              tag + ": the planned document")
            if doc_in != planned_doc:
                raise Refused("%s: DOCUMENT.txt is not the planned %s" % (tag, document), 1)
            reply_path = os.path.join(where, "REPLY.txt")
            reply = read_bytes(reply_path) if os.path.isfile(reply_path) else None
            meta = {"model": man["model"], "harness": "-", "input_tokens": 0, "output_tokens": 0}
            reader_path = os.path.join(where, "READER.json")
            if os.path.isfile(reader_path):
                meta = read_meta(reader_path, tag)
                if meta["model"] != man["model"]:
                    raise Refused("%s: READER.json names a model the batch did not plan" % tag, 1)
                harnesses.add(meta["harness"])
            elif not fake and reply is not None:
                raise Refused("%s: a live read has a reply and no READER.json" % tag, 1)
            text = reply.decode("utf-8", errors="replace") if reply is not None else None
            failure = failures.get(ident)
            if document == "version":
                result = None
                if failure is None and text is not None:
                    result = score_reply(folder, text)
                if result is None or result["failed"] is not None:
                    reason = failure or (result["failed"] if result else "no reply file")
                    result = unscored(folder, reason)
            else:
                reason = failure
                if reason is None and text is None:
                    reason = "no reply file"
                parsed = panel.parse_reply(text) if reason is None else None
                if parsed is not None and parsed.failure is not None:
                    reason = parsed.failure
                result = unscored(folder, reason)
                if reason is None:
                    result["failed"] = None
                    result["score"] = parsed.score
            reads.append({"trial": ident, "arm": arm, "document": document, "reader": reader,
                          "reply_sha": sha256_of(reply) if reply is not None else "-",
                          "lens_sha": sha256_of(lens_in), "prompt_sha": sha256_of(prompt),
                          "model": meta["model"], "harness": meta["harness"],
                          "input_tokens": meta["input_tokens"],
                          "output_tokens": meta["output_tokens"], "result": result})
        cases.append({"id": case["id"], "label": label, "sha": case["sha256"],
                      "flaws": [(i, wrong) for i, _, wrong in keys], "reads": reads})
    if len(harnesses) > 1:
        raise Refused("more than one harness version in the batch: %s"
                      % ", ".join(sorted(str(h) for h in harnesses)), 1)
    return {"manifest": man, "cases": cases,
            "harness": harnesses.pop() if harnesses else "-"}


def read_file_or_refuse(path, what):
    """The bytes of a file one read must hold. A missing one is a refusal, named by read."""
    if not os.path.isfile(path):
        raise Refused("%s is missing" % what, 1)
    return read_bytes(path)


def check_header(path, columns):
    """A ledger that exists must carry exactly this header, these columns in this order, so a
    row never lands under another one. A file that does not exist passes."""
    if os.path.exists(path):
        with open(path, encoding="utf-8") as handle:
            if handle.readline().rstrip("\n") != "\t".join(columns):
                raise EvalError("%s: its header is not the one this command writes"
                                % os.path.basename(path))


def append_rows(path, columns, lines):
    """Append rows to a ledger, writing its header first when the file does not exist yet. An
    existing file must already carry this header (check_header)."""
    check_header(path, columns)
    prefix = ""
    if os.path.exists(path):
        # A person edits these ledgers by hand, and an editor can leave the last line with no
        # newline. Without one here the first new row would be glued onto that line, and the set
        # it names would read as unplanned. The header check above has read at least one byte.
        with open(path, "rb") as handle:
            handle.seek(-1, os.SEEK_END)
            if handle.read(1) != b"\n":
                prefix = "\n"
    else:
        lines = ["\t".join(columns)] + lines
    with open(path, "a", encoding="utf-8") as handle:
        handle.write(prefix)
        for line in lines:
            handle.write(line + "\n")


def grade_batch(batch_dir):
    """Append one trials.tsv row per version read of a batch. A batch is graded once."""
    data = read_batch(batch_dir)
    man = data["manifest"]
    rows = read_tsv(TRIALS_TSV, TRIAL_COLUMNS) or []
    if any(row["batch"] == man["batch"] for row in rows):
        raise Refused("batch %s is already in trials.tsv; a batch is graded once" % man["batch"], 1)
    today = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
    grader = sha256_of(read_bytes(os.path.abspath(__file__)))
    lines = []
    for case in data["cases"]:
        for read in case["reads"]:
            if read["document"] != "version":
                continue
            result = read["result"]
            values = {
                "batch": man["batch"], "date": today, "lens": man["lens"], "case": case["label"],
                "lens_sha256": read["lens_sha"], "prompt_sha256": read["prompt_sha"],
                "reader": read["reader"], "case_sha256": case["sha"], "grader_sha256": grader,
                "model": read["model"], "harness": read["harness"], "split": man["split"],
                "trial": read["trial"],
                "score": "failed" if result["failed"] is not None else result["score"],
                "found": result["found"], "keyed": result["keyed"], "quoted": result["quoted"],
                "invented": result["invented"], "input_tokens": read["input_tokens"],
                "output_tokens": read["output_tokens"], "reply_sha256": read["reply_sha"]}
            lines.append("\t".join(str(values[name]) for name in TRIAL_COLUMNS))
    append_rows(TRIALS_TSV, TRIAL_COLUMNS, lines)
    return ["graded batch %s: %d trial rows appended to trials.tsv" % (man["batch"], len(lines))]


def check_rows(data, rows):
    """Each version read must have its row in trials.tsv, and the same reply hash."""
    man = data["manifest"]
    index = {(row["batch"], row["case"], row["trial"]): row for row in rows}
    for case in data["cases"]:
        for read in case["reads"]:
            if read["document"] != "version":
                continue
            row = index.get((man["batch"], case["label"], read["trial"]))
            if row is None:
                raise Refused("%s %s has no row in trials.tsv: the batch is not graded"
                              % (case["label"], read["trial"]), 2)
            if row["reply_sha256"] != read["reply_sha"]:
                raise Refused("the reply for %s %s differs from its row in trials.tsv"
                              % (case["label"], read["trial"]), 2)


def recall_of(case, arm):
    """Found over keyed, averaged over one arm's version reads of a case."""
    shares = [read["result"]["found"] / read["result"]["keyed"] for read in case["reads"]
              if read["document"] == "version" and read["arm"] == arm]
    return sum(shares) / len(shares)


def differences(data):
    """Per case, recall of the candidate arm minus recall of the current arm."""
    return [recall_of(case, ARM_CANDIDATE) - recall_of(case, ARM_CURRENT)
            for case in data["cases"]]


def t_value(df):
    if df > 120:
        return 1.96
    if df <= 30:
        return T975[df]
    for row in (120, 60, 40, 30):
        if df >= row:
            return T975[row]


def interval(values, label):
    """Mean, and the 95% interval mean +/- t * sd / sqrt(n), with the sample sd."""
    count = len(values)
    if count < 2:
        raise Refused("%s has %d case; a gate needs at least 2" % (label, count), 2)
    mean = sum(values) / count
    sd = math.sqrt(sum((value - mean) ** 2 for value in values) / (count - 1))
    half = t_value(count - 1) * sd / math.sqrt(count)
    return mean, mean - half, mean + half


def arm_reads(case, arm):
    return [read for read in case["reads"] if read["document"] == "version" and read["arm"] == arm]


def failed_trials(data, arm):
    """The failed reads of one arm of a batch, version and anchor reads alike, each as
    `case trial`. An anchor read with no score counts: on the current arm it would make the
    anchor gate fail there and so switch rule (d) off for the case. A score outside the anchor
    bounds is not a failed read; rule (d) judges it, and a weakened control lens may give one."""
    return ["%s %s" % (case["label"], read["trial"]) for case in data["cases"]
            for read in case["reads"] if read["arm"] == arm
            and (read["result"]["failed"] is not None if read["document"] == "version"
                 else read["result"]["score"] is None)]


def mean_false(data, arm):
    values = [read["result"]["false_findings"] for case in data["cases"]
              for read in arm_reads(case, arm)]
    return sum(values) / len(values)


def anchors_pass(case, arm):
    """The anchor gate for one arm of one case: every strong read at least 7, every weak at most 4."""
    strong = [read for read in case["reads"] if read["arm"] == arm and read["document"] == "strong"]
    weak = [read for read in case["reads"] if read["arm"] == arm and read["document"] == "weak"]
    return (all(read["result"]["score"] is not None and read["result"]["score"] >= ANCHOR_STRONG_MIN
                for read in strong)
            and all(read["result"]["score"] is not None and read["result"]["score"] <= ANCHOR_WEAK_MAX
                    for read in weak))


def missed_flaws(data):
    """Key flaws the current arm found in every trial of a case, and the candidate missed in more
    than half of its trials of that case."""
    out = []
    for case in data["cases"]:
        current, candidate = arm_reads(case, ARM_CURRENT), arm_reads(case, ARM_CANDIDATE)
        for ident, _wrong in case["flaws"]:
            if any(ident in read["result"]["missed"] for read in current):
                continue
            misses = sum(1 for read in candidate if ident in read["result"]["missed"])
            if 2 * misses > len(candidate):
                out.append("%s %s found by every current trial, missed by %d of %d candidate trials"
                           % (case["label"], ident, misses, len(candidate)))
    return out


def flaw_lines(data):
    """Per case, each key flaw with its reason and what each candidate trial matched, or missed."""
    out = []
    for case in data["cases"]:
        out.append("case %s" % case["label"])
        for ident, wrong in case["flaws"]:
            parts = []
            for read in arm_reads(case, ARM_CANDIDATE):
                items = read["result"]["matches"].get(ident, [])
                parts.append("%s %s" % (read["trial"], " | ".join(items) if items else "missed"))
            out.append("  %s (%s): %s" % (ident, wrong, "; ".join(parts)))
    return out


def gate_batch(batch_dir, aa_dir=None, control_dir=None):
    """Decide one candidate batch against the rules in tests/lens-evals/README.md. Writes one
    candidates.tsv row unless the run is refused; exit 0 whatever the verdict."""
    cand = read_batch(batch_dir)
    man = cand["manifest"]
    if man["kind"] != "candidate":
        raise Refused("%s is not a candidate batch" % man["batch"], 2)
    if man["split"] == "tune":
        raise Refused("the tune split is refused: no verdict comes from tuning data", 2)
    rows = read_tsv(TRIALS_TSV, TRIAL_COLUMNS) or []
    check_rows(cand, rows)
    gated = read_tsv(CANDIDATES_TSV, CANDIDATE_COLUMNS) or []
    if any(row["batch"] == man["batch"] for row in gated):
        raise Refused("batch %s is already gated" % man["batch"], 2)
    if sum(1 for row in gated if row["case_set_sha256"] == man["case_set_sha256"]) >= MAX_CANDIDATES:
        raise Refused("candidates.tsv already holds %d candidates for this case set"
                      % MAX_CANDIDATES, 2)
    regression = man["split"] == "regression"
    if regression and (aa_dir is not None or control_dir is not None):
        raise Refused("a regression check takes no --aa or --control", 2)
    if not regression and (aa_dir is None or control_dir is None):
        raise Refused("split %s needs --aa and --control: graded A/A and control batches" % man["split"], 2)

    lines = []
    if regression:
        diffs = differences(cand)
        lines.append("candidate recall, l2 minus l1: mean %.3f over %d case(s); "
                     "regression check only, no interval" % (sum(diffs) / len(diffs), len(diffs)))
    else:
        figures = {}
        for kind, folder in (("candidate", batch_dir), ("aa", aa_dir), ("control", control_dir)):
            data = cand if kind == "candidate" else read_batch(folder)
            if kind != "candidate":
                check_baseline(data, kind, cand, rows)
                # A baseline with a failed read measures nothing: a control whose reads all
                # failed would otherwise look like a caught loss.
                failed = failed_trials(data, ARM_CURRENT) + failed_trials(data, ARM_CANDIDATE)
                if failed:
                    raise Refused("the run is not valid, no row written: failed trial(s) in the "
                                  "%s batch: %s" % ("A/A" if kind == "aa" else kind,
                                                    ", ".join(failed)), 1)
            figures[kind] = interval(differences(data), "the %s batch" % kind)
            lines.append("%s: recall l2 minus l1 mean %.3f, 95%% interval %.3f to %.3f over %d case(s)"
                         % ((kind,) + figures[kind] + (len(differences(data)),)))
        invalid = []
        if not figures["aa"][1] <= 0 <= figures["aa"][2]:
            invalid.append("the A/A interval %.3f to %.3f does not include 0"
                           % (figures["aa"][1], figures["aa"][2]))
        if not figures["control"][2] < 0:
            invalid.append("the control interval %.3f to %.3f is not wholly below 0"
                           % (figures["control"][1], figures["control"][2]))
        if invalid:
            raise Refused("the run is not valid, no row written: %s" % "; ".join(invalid), 1)

    reasons = []
    if not regression:
        _mean, low, _high = figures["candidate"]
        if not low > 0:
            reasons.append("(a) the candidate interval is not wholly above 0")
        if mean_false(cand, ARM_CANDIDATE) > mean_false(cand, ARM_CURRENT):
            reasons.append("(b) false findings per trial for l2 are above l1's")
    # Both arms: a failed read of the current lens lowers its recall, or voids its anchor gate,
    # either of which would count in the candidate's favour.
    for arm in (ARM_CURRENT, ARM_CANDIDATE):
        failed = failed_trials(cand, arm)
        if failed:
            reasons.append("(c) failed trial(s) in %s: %s" % (arm, ", ".join(failed)))
    lost = [case["label"] for case in cand["cases"]
            if anchors_pass(case, ARM_CURRENT) and not anchors_pass(case, ARM_CANDIDATE)]
    if lost:
        reasons.append("(d) the current lens passed the anchor gate on %s and the candidate did not"
                       % ", ".join(lost))
    for text in missed_flaws(cand):
        reasons.append("(e) " + text)
    lines.extend(flaw_lines(cand))
    verdict = "reject" if reasons else "accept"
    if regression:
        reason = REGRESSION_REASON + ": " + ("rules (c), (d) and (e) hold" if not reasons
                                              else "; ".join(reasons))
    else:
        reason = "all of rules (a) to (e) hold" if not reasons else "; ".join(reasons)
    # Last in the reason, so neither the printed verdict nor the ledger row reads as evidence
    # about the lens when the replies were synthetic.
    if man["model"] == "fake":
        reason += FAKE_READER_NOTE
    lines.append("verdict: %s, %s" % (verdict, reason))
    append_rows(CANDIDATES_TSV, CANDIDATE_COLUMNS, ["\t".join([
        man["batch"], man["lens"], man["lens_sha256"], man["candidate_sha256"],
        man["case_set_sha256"], verdict, reason])])
    lines.append("row written to candidates.tsv")
    return lines


def check_baseline(data, kind, cand, rows):
    """An A/A or control batch must be the candidate's own baseline: the kind asked for, the same
    lens, split, case set, shipped lens text, model, effort and harness version, and graded."""
    man = data["manifest"]
    if man["kind"] != kind:
        raise Refused("the %s batch is a %s batch" % (kind, man["kind"]), 2)
    for name in ("lens", "split", "case_set_sha256", "model", "lens_sha256", "effort"):
        if man[name] != cand["manifest"][name]:
            raise Refused("the %s batch differs from the candidate in %s" % (kind, name), 2)
    if data["harness"] != cand["harness"]:
        raise Refused("the %s batch is on another harness version; a new harness voids the baseline"
                      % kind, 2)
    check_rows(data, rows)


# The fixed instruction a proposal opens with. Its limits are the ones candidate_problems checks,
# so a reply that breaks one is refused there, whatever the instruction asked for.
PROPOSE_INSTRUCTION = (
    "Edit this lens so a reader catches what it missed and stops quoting lines that are fine. "
    "Make ONE change in one place. Add at most %d characters. Quote no line from the examples "
    "in the lens. Reply with the whole lens text and nothing else." % MAX_ADDED)
# model_reader.py is loaded by path, not imported as a package module: its pinned claude call is
# the one place a live proposal may start a model, so the refusals there apply here unchanged.
PROPOSE_READER_NAME = "model_reader_pinned"
DRY_RUN_NOTE = "dry run: no call made, nothing written; add --live to call the model"


def tune_case_folders(man):
    """The case folders of a tune batch, each checked against cases.tsv: a tune row with the
    batch's lens, the case's id and its hash, and a folder that hashes to that hash. Reads
    cases.tsv and the case folders batch.json names; no other split and no trials.tsv row."""
    rows = read_cases()
    folders = []
    for case in man["cases"]:
        label = case_label(case, man["lens"])
        folder = os.path.join(ROOT, *case["path"].split("/"))
        if not any(row["lens"] == man["lens"] and row["id"] == case["id"]
                   and row["split"] == "tune" and row["sha256"] == case["sha256"]
                   for row in rows):
            raise Refused("propose refused: case %s is not a tune row of cases.tsv" % label, 2)
        if (not os.path.isdir(folder) or not inside(folder, EVALS)
                or case_hash(folder) != case["sha256"]):
            raise Refused("propose refused: case %s does not hash to its cases.tsv row" % label, 2)
        folders.append(folder)
    return folders


def proposal_prompt(data, folders, lens_text):
    """The prompt a proposer reads: the fixed instruction, the current lens, then per case only
    its missed flaws (the key's quoted line and its reason) and its false findings (an unkeyed
    draft line or an invented quote). No posting, anchor, whole draft or reply text is in it."""
    lines = [PROPOSE_INSTRUCTION, "", "CURRENT LENS:", lens_text.rstrip("\n"), ""]
    for case, folder in zip(data["cases"], folders):
        current = arm_reads(case, ARM_CURRENT)
        missed = []
        for ident, quote, wrong in load_case(folder)[2]:
            if any(ident in read["result"]["missed"] for read in current):
                missed.append("  missed: %s (%s)" % (quote, wrong))
        false = []
        for read in current:
            for item in (read["result"].get("unkeyed", [])
                         + read["result"].get("invented_spans", [])):
                if item not in false:
                    false.append(item)
        if missed or false:
            lines.append("CASE %s" % case["label"])
            lines += missed
            lines += ["  false: %s" % item for item in false]
    return "\n".join(lines) + "\n"


def load_reader():
    """model_reader.py as a module, loaded from its path. Importing it runs no model."""
    spec = importlib.util.spec_from_file_location(PROPOSE_READER_NAME, READER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def propose_batch(args):
    """Ask one tool-less reader for one whole edited lens, from a finished tune batch, and check
    the reply with candidate_problems. Returns (lines to print, exit status). A refusal is
    raised before the model is called or anything is written; a reply with a problem is printed
    as lines, with exit 1, and nothing is written. The file is opened with mode x, so an
    existing file is never replaced."""
    # plan's check, so the next command this prints is one plan accepts.
    if not WORD.fullmatch(args.model) or not WORD.fullmatch(args.effort):
        raise Refused("propose refused: --model and --effort are one word of letters, digits, "
                      ". _ or -", 2)
    if inside(args.out, ROOT):
        raise Refused("propose refused: --out must lie outside the repository", 2)
    if os.path.lexists(args.out):
        raise Refused("propose refused: --out already exists", 2)
    man = load_manifest(args.batch)
    if man["split"] != "tune":
        raise Refused("propose refused: the batch is split %s, not tune" % man["split"], 2)
    if not man["cases"]:
        raise Refused("propose refused: the batch has no case", 2)
    folders = tune_case_folders(man)
    data = read_batch(args.batch)
    first = os.path.join(args.batch, case_label(man["cases"][0], man["lens"]))
    lens_bytes = read_bytes(os.path.join(first, "lenses", "current.lens.txt"))
    lens_text = lens_bytes.decode("utf-8")
    prompt = proposal_prompt(data, folders, lens_text)
    if not args.live:
        return [prompt.rstrip("\n")], 0
    reader = load_reader()
    try:
        reader.refuse_pinned_environment(os.environ)
        reply = reader.ask_claude_pinned(prompt, reader.locate_cli("claude"), args.model,
                                         args.effort)["reply"]
    except reader.ReaderError as error:
        raise Refused(str(error), error.code)
    text = reply.strip("\n") + "\n"
    problems = candidate_problems(lens_text, text, man["lens"])
    if problems:
        return ["propose refused: %s" % problem for problem in problems], 1
    try:
        with open(args.out, "x", encoding="utf-8") as handle:
            handle.write(text)
    except OSError as error:
        raise EvalError("propose refused: cannot write %s: %s" % (args.out, error))
    return ["wrote %s" % args.out,
            "next: python3 ci/lens_eval.py plan --lens %s --batch NEW-DIR --model %s --effort %s "
            "--ceiling N --candidate %s"
            % (man["lens"], args.model, args.effort, shlex.quote(args.out))], 0


def parser():
    made = argparse.ArgumentParser(
        prog="ci/lens_eval.py",
        description="Grade a panel reply against a lens eval case's answer key.")
    commands = made.add_subparsers(dest="command", metavar="COMMAND", required=True)
    grade = commands.add_parser(
        "score", help="grade one panel reply against a case key",
        description="Grade one panel reply against a case. Prints the lens, Failed when the "
                    "trial failed, Found, Quoted, False findings, Invented, Precision, Missed "
                    "and Unkeyed lines. Exits 0 when it scored the reply, 2 on a case or reply "
                    "it cannot use.")
    grade.add_argument("case", help="a case folder under tests/lens-evals/")
    grade.add_argument("reply", help="one reader's panel reply, as a text file")
    found = commands.add_parser(
        "hash", help="print the hash of one case folder, as cases.tsv holds it",
        description="Print the hash of a case folder: the value cases.tsv holds for it. It "
                    "reads the five case files and prints one line. Exits 0, or 2 when a file "
                    "cannot be read.")
    found.add_argument("case", help="a case folder under tests/lens-evals/")
    plan = commands.add_parser(
        "plan", help="plan one lens eval batch: a folder per case and a run.sh; starts no reader",
        description="Plan one batch of lens eval reads: a plan folder per case, batch.json, and "
                    "run.sh, which a person runs by hand. It starts no reader and writes nothing "
                    "when it refuses. --candidate FILE is one edited copy of the shipped lens, "
                    "--aa reads the shipped lens against itself, --control FILE reads another "
                    "file. --ceiling N is required. For a live test run, plan all three of those "
                    "batches before you run or grade any, with the same shipped lens, model and "
                    "effort. The command cannot see a run that is not graded yet, so not running "
                    "one early is yours to keep. Exits 0 when it wrote the batch, 2 with one "
                    "line when it refuses. The refusals are in tests/lens-evals/README.md.")
    plan.add_argument("--lens", required=True, help="a lens name, as in examples/lenses/")
    plan.add_argument("--batch", required=True, metavar="DIR",
                      help="the new folder for the batch: it must not exist, and must lie "
                           "outside the repository")
    plan.add_argument("--model", required=True,
                      help="the model ID each live read pins, or fake for the synthetic reader")
    plan.add_argument("--effort", required=True, metavar="LEVEL",
                      help="the effort level each live read pins")
    plan.add_argument("--ceiling", type=int, metavar="N",
                      help="the most reader starts the whole batch may plan (required)")
    ways = plan.add_mutually_exclusive_group(required=True)
    ways.add_argument("--candidate", metavar="FILE",
                      help="one edited copy of examples/lenses/<LENS>.lens.txt")
    ways.add_argument("--aa", action="store_true",
                      help="the shipped lens read against itself, to measure the noise")
    ways.add_argument("--control", metavar="FILE",
                      help="a control lens file, read as it is")
    plan.add_argument("--split", choices=SPLITS, default="regression",
                      help="which rows of cases.tsv: regression (default), tune, selection or "
                           "test")
    plan.add_argument("--release", action="store_true",
                      help="needed to plan the test split, which is read once")
    plan.add_argument("--reads", type=int, default=3,
                      help="reads of the version by each reader, per lens (default 3)")
    plan.add_argument("--anchor-reads", type=int, default=2,
                      help="reads of each anchor by each reader, per lens (default 2)")
    graded = commands.add_parser(
        "grade", help="grade one finished batch: append its version reads to trials.tsv",
        description="Grade one finished batch DIR. Reads its run folders, scores each version "
                    "read against its case key, and appends one row per version read to "
                    "tests/lens-evals/trials.tsv. A batch is graded once. Exit 0 when the rows "
                    "were written; 1 with one line when the batch is void or not run (AUTH-OR-LIMIT, "
                    "a cut or stopped case, a changed case or file); 2 when batch.json is missing "
                    "or malformed. Writes nothing when it refuses.")
    graded.add_argument("batch", metavar="DIR", help="a batch folder written by plan")
    gated = commands.add_parser(
        "gate", help="gate a graded candidate batch against its A/A and control batches",
        description="Decide a graded candidate batch DIR. For selection or test, --aa and "
                    "--control name the graded A/A and control batches of the same lens, split, "
                    "case set, shipped lens text, model, effort and harness version. Prints the "
                    "recall figures with their "
                    "intervals, each key flaw with what the candidate matched or missed, and the "
                    "verdict, and appends one row to tests/lens-evals/candidates.tsv. A regression "
                    "split takes neither option. A failed read of either lens in DIR, an anchor "
                    "read included, rejects. "
                    "With the fake reader the verdict says it tells nothing about the lens. "
                    "Exit 0 when a row was written, whatever the verdict; 1 when the A/A or "
                    "control run is not valid, a failed read in one included (no row); 2 on a "
                    "refusal "
                    "(a tune batch, a batch already gated, the cap, a hash that differs from its "
                    "row, a batch not graded). Changes no lens file.")
    gated.add_argument("batch", metavar="DIR", help="a candidate batch folder, graded")
    gated.add_argument("--aa", metavar="DIR", help="the graded A/A batch (selection and test)")
    gated.add_argument("--control", metavar="DIR",
                       help="the graded control batch (selection and test)")
    proposed = commands.add_parser(
        "propose", help="ask a tool-less reader for one edited lens, from a tune batch",
        description="Propose one edit of the shipped lens from a finished tune batch DIR. The "
                    "prompt holds a fixed instruction, the current lens, and per case only its "
                    "missed flaws (the key's quoted line and reason) and its false findings (an "
                    "unkeyed draft line or an invented quote); no posting, anchor, whole draft or "
                    "reply text. Without --live it prints that prompt, says on stderr that it was "
                    "a dry run, and starts no process. --model and --effort are one word each. "
                    "With --live it makes one model call with no tools, through the pinned claude call "
                    "in examples/readers/model_reader.py, so its refusals apply. A reply that is "
                    "not exactly one change to the shipped lens (the check plan --candidate "
                    "makes, candidate_problems) is printed with exit 1 and nothing is written. Otherwise FILE is "
                    "written, once, and the plan command for it is printed. Exit 0 on a prompt or "
                    "a written file, 1 on a reply with a problem, 2 on a refusal. The rules are in "
                    "tests/lens-evals/README.md.")
    proposed.add_argument("--batch", required=True, metavar="DIR",
                          help="a finished tune batch folder written by plan")
    proposed.add_argument("--model", required=True,
                          help="the model ID the live call pins")
    proposed.add_argument("--effort", required=True, metavar="LEVEL",
                          help="the effort level the live call pins")
    proposed.add_argument("--out", required=True, metavar="FILE",
                          help="the new file for the proposed lens: it must not exist and must "
                               "lie outside the repository")
    proposed.add_argument("--live", action="store_true",
                          help="make the one model call; without it only the prompt is printed")
    return made


def main(argv, out=None, err=None):
    out = out or sys.stdout
    err = err or sys.stderr
    try:
        args = parser().parse_args(argv)
    except SystemExit as stop:
        return 0 if stop.code == 0 else 2
    try:
        if args.command == "plan":
            print("\n".join(plan_batch(args)), file=out)
            return 0
        if args.command == "hash":
            print(case_hash(args.case), file=out)
            return 0
        if args.command == "grade":
            print("\n".join(grade_batch(args.batch)), file=out)
            return 0
        if args.command == "gate":
            print("\n".join(gate_batch(args.batch, args.aa, args.control)), file=out)
            return 0
        if args.command == "propose":
            lines, code = propose_batch(args)
            print("\n".join(lines), file=out)
            # On stderr, so stdout stays the prompt alone.
            if not args.live:
                print(DRY_RUN_NOTE, file=err)
            return code
        result = score_reply(args.case, read_text(args.reply))
    except Refused as error:
        print("lens_eval: %s" % error, file=err)
        return error.code
    except EvalError as error:
        print("lens_eval: %s" % error, file=err)
        return 2
    print(report(result), file=out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
