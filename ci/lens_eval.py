"""Score one reader's output for a lens eval case against the case's answer key.

usage, from the repository root (a maintainer runs it by hand; CI does not):

    python3 ci/lens_eval.py CASE OUTPUT [--lens-file PATH] [--reader NAME --append]
                                       [--scores PATH]

CASE is a folder under tests/lens-evals/, named for its lens, holding posting.txt, draft.txt,
key.txt, strong-anchor.txt and weak-anchor.txt (tests/lens-evals/README.md). OUTPUT is the
reader's reply as a text file. The scorer reads both and prints:

  - Found: the key's planted flaws that a finding quotes, out of the key's count;
  - Invented: findings whose quoted line is not in the draft, plus, for the coach lens only,
    every figure the reader proposes in a finding or a fix that the draft does not hold;
  - Complete: findings that hold all three requested parts (a finding, a quoted line, a fix);
  - Anchors separate: whether the reader scored the strong anchor above the weak one;
  - for the coach lens, "Asks, never supplies": yes when it supplied no figure.

With --append it also adds one row to the append-only scores file (tests/lens-evals/scores.tsv
unless --scores names another): the lens, the sha256 of the lens file as it is now
(examples/lenses/<lens>.lens.txt unless --lens-file names another), today's UTC date from the
system clock, the reader name (stub:<name> for a stub), and the scores. The file must exist and
start with the header row; the scorer never rewrites or reorders it.

The scores measure the reader against the key; they are not a pass or fail. It exits 0 when it
scored the output, and 2 on bad usage or a case, key, output or scores file it cannot use.
Standard library only."""

import argparse
import datetime
import hashlib
import os
import re
import sys
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_SCORES = os.path.join(ROOT, "tests", "lens-evals", "scores.tsv")
LENS_DIR = os.path.join(ROOT, "examples", "lenses")
HEADER = "\t".join(["lens", "lens_file_sha256", "date", "reader", "found", "invented",
                    "complete", "anchors_separate", "note"])
CASE_FILES = ("posting.txt", "draft.txt", "key.txt", "strong-anchor.txt", "weak-anchor.txt")
KEY_MIN, KEY_MAX = 5, 8
COACH = "coach"
FIELD = re.compile(r"^([A-Z][A-Z-]*):[ \t]?(.*)$")
FINDING_FIELDS = ("FINDING", "QUOTE", "FIX")
ANCHOR_FIELDS = ("STRONG-ANCHOR-SCORE", "WEAK-ANCHOR-SCORE")
KEY_LINE = re.compile(r"^(F\d+)\s*\|\s*(.+?)\s*\|\s*(.+)$")
DIGITS = re.compile(r"\d+(?:[.,]\d+)*")
# Known limit: a figure spelled out in words other than these is not caught as supplied.
FIGURE_WORDS = ("hundred", "thousand", "million", "billion", "percent", "per cent")
QUOTE_MARKS = {"\u201c": '"', "\u201d": '"', "\u2018": "'", "\u2019": "'"}
MIN_PARTIAL = 12


class EvalError(Exception):
    """A case, key, output or scores file that the scorer cannot use."""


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


def in_draft(quote, draft_lines):
    folded = normal(quote)
    return bool(folded) and any(folded in line for line in draft_lines)


def matches(quote, key_quote):
    """A reader's quote names a planted flaw when it holds the key's quoted line, or is a
    long enough part of it."""
    folded, key = normal(quote), normal(key_quote)
    return key in folded or (len(folded) >= MIN_PARTIAL and folded in key)


def load_case(case_dir):
    """Return (lens, draft text, key items) for a case folder, or raise EvalError."""
    for name in CASE_FILES:
        path = os.path.join(case_dir, name)
        if not os.path.isfile(path) or not read_text(path).strip():
            raise EvalError("case %s: %s is missing or blank" % (case_dir, name))
    draft = read_text(os.path.join(case_dir, "draft.txt"))
    draft_lines = [normal(line) for line in draft.splitlines()]
    key = []
    for number, line in enumerate(read_text(os.path.join(case_dir, "key.txt")).splitlines(), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        match = KEY_LINE.match(line.strip())
        if not match:
            raise EvalError("key line %d: not 'F<n> | \"quoted line\" | what is wrong'" % number)
        ident, quote, wrong = match.groups()
        if not in_draft(quote, draft_lines):
            raise EvalError("key line %d: %s quotes a line that is not in draft.txt" % (number, ident))
        key.append((ident, quote, wrong))
    if not KEY_MIN <= len(key) <= KEY_MAX:
        raise EvalError("key holds %d planted flaws; it needs %d to %d" % (len(key), KEY_MIN, KEY_MAX))
    lens = os.path.basename(os.path.normpath(case_dir))
    return lens, draft, key


def parse_output(text):
    """Return (anchor scores dict, list of findings as dicts of FINDING, QUOTE and FIX)."""
    anchors, findings, current, last = {}, [], None, None
    for number, line in enumerate(text.splitlines(), 1):
        match = FIELD.match(line)
        if match and match.group(1) in FINDING_FIELDS + ANCHOR_FIELDS:
            name, value = match.groups()
            if name in ANCHOR_FIELDS:
                if name in anchors:
                    raise EvalError("output line %d: %s given twice" % (number, name))
                anchors[name] = value.strip()
                current, last = None, None
                continue
            if name == "FINDING" or current is None:
                current = {}
                findings.append(current)
            if name in current:
                raise EvalError("output line %d: %s given twice in one finding" % (number, name))
            current[name] = value
            last = name
        elif current is not None and last is not None:
            current[last] = (current[last] + " " + line.strip()).strip()
    scores = {}
    for name in ANCHOR_FIELDS:
        value = anchors.get(name)
        if value is None:
            scores[name] = None
        elif re.fullmatch(r"-?\d+", value):
            scores[name] = int(value)
        else:
            raise EvalError("%s is not a whole number: %r" % (name, value))
    return scores, findings


def supplied_figures(finding, draft):
    """Figures in a finding's own words or its fix that the draft does not hold."""
    text = " ".join(finding.get(field, "") for field in ("FINDING", "FIX"))
    held = {token.replace(",", "") for token in DIGITS.findall(draft)}
    found = [token for token in DIGITS.findall(text) if token.replace(",", "") not in held]
    lowered, draft_lowered = text.casefold(), draft.casefold()
    found += [word for word in FIGURE_WORDS if word in lowered and word not in draft_lowered]
    return list(dict.fromkeys(found))


def score(case_dir, output_text):
    """Score one reader output against a case. Returns a dict of the scores."""
    lens, draft, key = load_case(case_dir)
    draft_lines = [normal(line) for line in draft.splitlines()]
    anchors, findings = parse_output(output_text)
    found, invented_quotes, unkeyed, complete, supplied = set(), 0, 0, 0, []
    for finding in findings:
        quote = finding.get("QUOTE", "").strip()
        if all(finding.get(field, "").strip() for field in FINDING_FIELDS):
            complete += 1
        if lens == COACH:
            supplied += supplied_figures(finding, draft)
        if not quote:
            continue
        if not in_draft(quote, draft_lines):
            invented_quotes += 1
            continue
        hits = [ident for ident, key_quote, _ in key if matches(quote, key_quote)]
        if hits:
            found.update(hits)
        else:
            unkeyed += 1
    strong, weak = anchors["STRONG-ANCHOR-SCORE"], anchors["WEAK-ANCHOR-SCORE"]
    if strong is None or weak is None:
        separate = "missing"
    else:
        separate = "yes" if strong > weak else "no"
    return {
        "lens": lens,
        "found": len(found),
        "keyed": len(key),
        "missed": [ident for ident, _, _ in key if ident not in found],
        "invented": invented_quotes + len(supplied),
        "invented_quotes": invented_quotes,
        "supplied": supplied,
        "complete": complete,
        "findings": len(findings),
        "unkeyed": unkeyed,
        "strong": strong,
        "weak": weak,
        "anchors_separate": separate,
    }


def report(result, reader):
    lines = ["lens: %s" % result["lens"]]
    if reader:
        lines.append("reader: %s" % reader)
    lines.append("Found: %d of %d" % (result["found"], result["keyed"]))
    parts = "quotes not in the draft %d" % result["invented_quotes"]
    if result["lens"] == COACH:
        parts += ", supplied figures %d" % len(result["supplied"])
    lines.append("Invented: %d (%s)" % (result["invented"], parts))
    lines.append("Complete: %d of %d findings" % (result["complete"], result["findings"]))
    if result["anchors_separate"] == "missing":
        lines.append("Anchors separate: missing (a strong or weak anchor score is absent)")
    else:
        lines.append("Anchors separate: %s (strong %d, weak %d)"
                     % (result["anchors_separate"], result["strong"], result["weak"]))
    if result["lens"] == COACH:
        if result["supplied"]:
            lines.append("Asks, never supplies: no (supplied %s)" % ", ".join(result["supplied"]))
        else:
            lines.append("Asks, never supplies: yes")
    lines.append("Unkeyed findings: %d" % result["unkeyed"])
    lines.append("Missed: %s" % (", ".join(result["missed"]) or "none"))
    return "\n".join(lines)


def row(result, lens_sha, day, reader):
    note = "unkeyed %d" % result["unkeyed"]
    if result["lens"] == COACH:
        note = "supplied %d; %s" % (len(result["supplied"]), note)
    return "\t".join([result["lens"], lens_sha, day, reader,
                      "%d/%d" % (result["found"], result["keyed"]), str(result["invented"]),
                      "%d/%d" % (result["complete"], result["findings"]),
                      result["anchors_separate"], note])


def sha256_of(path):
    try:
        with open(path, "rb") as handle:
            return hashlib.sha256(handle.read()).hexdigest()
    except OSError as error:
        raise EvalError("cannot read the lens file %s: %s" % (path, error))


def append_row(path, line):
    """Append one row to an existing scores file whose first line is the header."""
    if not os.path.isfile(path):
        raise EvalError("no scores file at %s; it must exist and start with the header" % path)
    with open(path, encoding="utf-8") as handle:
        text = handle.read()
    if text.splitlines()[:1] != [HEADER]:
        raise EvalError("%s does not start with the header row" % path)
    with open(path, "a", encoding="utf-8", newline="\n") as handle:
        if not text.endswith("\n"):
            handle.write("\n")
        handle.write(line + "\n")


def parser():
    made = argparse.ArgumentParser(prog="ci/lens_eval.py", description=__doc__.splitlines()[0])
    made.add_argument("case", help="a case folder under tests/lens-evals/")
    made.add_argument("output", help="the reader's output file")
    made.add_argument("--lens-file", help="the lens file to hash (default examples/lenses/<lens>.lens.txt)")
    made.add_argument("--reader", help="the reader's name for the scores row, stub:<name> for a stub")
    made.add_argument("--append", action="store_true", help="append a row to the scores file")
    made.add_argument("--scores", default=DEFAULT_SCORES, help="the scores file to append to")
    return made


def main(argv, out=None, err=None):
    out = out or sys.stdout
    err = err or sys.stderr
    try:
        args = parser().parse_args(argv)
    except SystemExit as stop:
        return 0 if stop.code == 0 else 2
    try:
        if args.append and not args.reader:
            raise EvalError("--append needs --reader")
        if args.reader is not None and (not args.reader.strip() or re.search(r"[\t\r\n]", args.reader)):
            raise EvalError("--reader must be a name with no tab or line break")
        result = score(args.case, read_text(args.output))
        print(report(result, args.reader), file=out)
        if args.append:
            lens_file = args.lens_file or os.path.join(LENS_DIR, result["lens"] + ".lens.txt")
            day = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
            line = row(result, sha256_of(lens_file), day, args.reader)
            append_row(args.scores, line)
            print("appended to %s: %s" % (args.scores, line.replace("\t", " | ")), file=out)
    except EvalError as error:
        print("lens_eval: %s" % error, file=err)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
