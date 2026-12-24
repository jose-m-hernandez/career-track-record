"""Count a person's keyword table in one résumé text and account for every line of one posting
(``track-record keyword-count``). Behaviour: docs/specs/keyword-polish-checks.md, section 2.

``run`` never raises: a case of section 2.6 comes back as a ``Result`` with ``exit_code`` 2 and
one line in ``error``. The counting and the refusal of hidden characters are also used by
``polish``. Nothing here opens a network connection, reads the config or the record folder, or
reads a file the caller did not name, a posting's ``.meta.json`` sidecar included: the table's
``posting-sha256`` line is what ties the table to the posting's bytes.
"""

import hashlib
import os
import re
import unicodedata

from career_track_record import keywords, posting_file, reader_harness, record_check, tables
from career_track_record.barred import Result, _cannot, printed_path

COLUMNS = ("lines", "term", "variants", "value", "initial", "evidence", "skip", "decision",
           "final", "flag", "limit")
VALUES = ("required", "distinctive", "other")
VALUABLE = ("required", "distinctive")
DEFAULT_REPEAT_LIMIT = "2"
WHITE_SPACE = " \t\n\r"
# Sharp s, capital sharp s and capital I with a dot: the characters whose case fold is more than
# one character and is still applied.
KEPT_FOLDS = "\u00df\u1e9e\u0130"
NOT_CHECKED = "initial counts: not checked (no --earlier)"

_SHA_LINE = re.compile(r"posting-sha256: ([0-9a-fA-F]{64})\Z")
_WHITE_RUN = re.compile("[" + WHITE_SPACE + "]+")
_WHOLE = re.compile(r"[0-9]{1,9}\Z")
_TAG = re.compile(r"</?[A-Za-z][A-Za-z0-9-]*(?=[\s/>])")


class Refusal(Exception):
    """The command cannot run. The message holds no text of an input file but a term's."""


# ---------------------------------------------------------------- reading, and what is refused

def read_bytes(path, what):
    """The bytes of the regular file at ``path``; Refusal when it is missing or unreadable."""
    try:
        if not os.path.isfile(path):
            raise Refusal("the %s is missing or is not a file: %s" % (what, printed_path(path)))
        with open(path, "rb") as handle:
            return handle.read()
    except (OSError, ValueError):
        raise Refusal("the %s cannot be read: %s" % (what, printed_path(path)))


def decode(data, path, what):
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        raise Refusal("the %s is not valid UTF-8: %s" % (what, printed_path(path)))


def hidden_line(text):
    """The line number, counted on U+000A only, of the first character that section 2.6, case
    11, refuses, or None: a format character (Cf), a control character (Cc) other than U+0009,
    U+000A and U+000D, or a U+000D that is not followed by U+000A."""
    line = 1
    for index, ch in enumerate(text):
        if ch == "\n":
            line += 1
        elif ch == "\r":
            if text[index + 1:index + 2] != "\n":
                return line
        elif ch != "\t" and not " " <= ch <= "~" and unicodedata.category(ch) in ("Cc", "Cf"):
            return line
    return None


def refuse_hidden(text, path, what):
    """Refusal naming the file and the line number only, never the character."""
    line = hidden_line(text)
    if line is None:
        return
    raise Refusal("the %s holds a hidden or control character: %s line %d%s"
                  % (what, printed_path(path), line,
                     "; re-save the file without a byte order mark"
                     if text.startswith("\ufeff") else ""))


def read_text(path, what):
    """(bytes, text) of a UTF-8 file that holds no refused character."""
    data = read_bytes(path, what)
    text = decode(data, path, what)
    refuse_hidden(text, path, what)
    return data, text


def blank(text):
    """True when ``text`` has no character that is not white space (section 2.3)."""
    return text.strip(WHITE_SPACE) == ""


def split_lines(text):
    """The lines of ``text``, cut on U+000A only, without their line endings. A line feed at
    the end starts no line."""
    lines = text.split("\n")
    if lines[-1] == "":
        lines.pop()
    return [line[:-1] if line.endswith("\r") else line for line in lines]


def _refuse_markup(text, path, what):
    """The markup that can hide text from a reader and that a plain-text file can be seen to
    hold: a comment, or an HTML tag with a ``>`` somewhere after it."""
    found = [(text.find("<!--"), "a hidden comment")]
    tag = _TAG.search(text)
    if tag and text.find(">", tag.end()) >= 0:
        found.append((tag.start(), "an HTML tag"))
    found = sorted(item for item in found if item[0] >= 0)
    if found:
        where, name = found[0]
        raise Refusal("the %s holds %s: %s line %d; give the text as a reader sees it"
                      % (what, name, printed_path(path), text.count("\n", 0, where) + 1))


# ---------------------------------------------------------------- counting (section 2.3)

def fold(text):
    """(folded text, the line each of its characters came from): case-folded, with every run of
    white space as one space. A character whose case fold is more than one character stays as it
    is, so that a ligature is not read as its letters, but for KEPT_FOLDS. Nothing else is
    changed."""
    chars = []
    lines = []
    line = 1
    for ch in text:
        if ch in WHITE_SPACE:
            if not chars or chars[-1] != " ":
                chars.append(" ")
                lines.append(line)
            if ch == "\n":
                line += 1
            continue
        folded = ch.casefold()
        if len(folded) > 1 and ch not in KEPT_FOLDS:
            folded = ch
        for item in folded:
            chars.append(item)
            lines.append(line)
    return "".join(chars), lines


def fold_phrase(text):
    return fold(text)[0].strip(" ")


def _letter_or_digit(ch):
    category = unicodedata.category(ch)
    return category[0] == "L" or category == "Nd"


def _whole(text, start, end):
    """Whether text[start:end] stands as a whole term: at each side where it ends in a letter or
    a digit, the character beyond is neither."""
    if start > 0 and _letter_or_digit(text[start]) and _letter_or_digit(text[start - 1]):
        return False
    return not (end < len(text) and _letter_or_digit(text[end - 1])
                and _letter_or_digit(text[end]))


class Count(object):
    """The matches of one group: ``where`` holds the line of each match, in order, and
    ``matched`` each variant that matched, as written, once, in the order first seen."""

    def __init__(self):
        self.exact = 0
        self.equivalent = 0
        self.where = []
        self.matched = []

    @property
    def total(self):
        return self.exact + self.equivalent

    @property
    def status(self):
        if self.exact:
            return "exact"
        return "equivalent" if self.equivalent else "absent"


def count(folded, term, variants=()):
    """Count one group in ``folded`` (what ``fold`` returned): left to right, the longest string
    of the group that matches as a whole term, counted once, then on from its end."""
    text, lines = folded
    group = {}
    for index, phrase in enumerate((term,) + tuple(variants)):
        key = fold_phrase(phrase)
        if key != "":
            group.setdefault(key, (index == 0, phrase))
    ordered = sorted(group, key=len, reverse=True)
    result = Count()
    at = 0
    while at < len(text):
        for key in ordered:
            if text.startswith(key, at) and _whole(text, at, at + len(key)):
                exact, phrase = group[key]
                result.where.append(lines[at])
                if exact:
                    result.exact += 1
                else:
                    result.equivalent += 1
                    if phrase not in result.matched:
                        result.matched.append(phrase)
                at += len(key)
                break
        else:
            at += 1
    return result


def check_controls(controls):
    """Refuse a control phrase that is blank or holds a refused character, by its position."""
    for position, phrase in enumerate(controls, 1):
        if hidden_line(phrase) is not None:
            raise Refusal("--control phrase %d holds a hidden or control character" % position)
        if blank(phrase):
            raise Refusal("--control phrase %d is empty" % position)


def count_controls(folded, controls, path, what):
    """[(phrase, count)], each phrase counted as its own group; Refusal, by position, for one
    that is not in the text."""
    found = []
    for position, phrase in enumerate(controls, 1):
        total = count(folded, phrase).total
        if total == 0:
            raise Refusal("--control phrase %d is not in the %s: %s"
                          % (position, what, printed_path(path)))
        found.append((phrase, total))
    return found


# ---------------------------------------------------------------- the posting and the table

def _header_lines(lines):
    """6 for a headed posting (its first six lines are the header's keys, in order), else 0. A
    header that is not whole is not one, so its lines must be accounted for like any other."""
    keys = posting_file.HEADER_KEYS
    if len(lines) >= len(keys) and all(
            line.startswith(key + ": ") for line, key in zip(lines, keys)):
        return len(keys)
    return 0


class _Row(object):
    def __init__(self, number, cells):
        self.number = number
        for name, cell in zip(COLUMNS, cells):
            setattr(self, name, cell)


def _worded(row, name, words):
    """The reason in a cell that must be empty or ``<word>: <reason>``: (word, reason), or
    ("", "") for an empty cell. A word with no reason gives an empty reason."""
    cell = getattr(row, name)
    if cell == "":
        return "", ""
    for word in words:
        if cell == word + ":":
            return word, ""
        if cell.startswith(word + ": "):
            return word, cell[len(word) + 2:].strip(" ")
    raise Refusal("table line %d: the %s cell does not start with %s"
                  % (row.number, name, " or ".join("'%s: '" % word for word in words)))


# The signed lines of a table that is refused (the spec's section 2.10).
_FIRST_LINE = "the table's first line is not 'posting-sha256: ' and 64 hex characters"
_TABS = (" (this table is read as tab-separated: put a tab between cells, not a comma; a"
         " CSV table needs a name ending .csv and no tab in its header row)")
_STRAY_TAB = (" (this .csv table is read as tab-separated because line %d, its column-name "
              "line, holds a tab: a CSV table has no tab in that line)")
_CSV_FIRST_LINE = ("the table's first line is not 'posting-sha256: ' and 64 hex characters in its "
                   "first cell with every other cell empty")
_CSV_UNREADABLE = "the table is not readable as CSV: %s"
_CSV_BAD_CELL = "table line %d: a cell holds a tab or a line break"


def _named_csv(path):
    return str(path).lower().endswith(".csv")


def read_table(path):
    """(bytes, text) of a keyword table, as ``read_text``, but that the text of a file whose
    name ends .csv is without the one byte order mark it may start with."""
    data = read_bytes(path, "table")
    text = decode(data, path, "table")
    if _named_csv(path) and text.startswith(chr(0xFEFF)):
        text = text[1:]
    refuse_hidden(text, path, "table")
    return data, text


def _header_row(lines):
    """(line number, line) of the line that says which form a .csv table has: the first after
    line 1 with a character other than white space, a comma and a double quote; or (None, "")."""
    for number, line in enumerate(lines[1:], 2):
        if line.strip(WHITE_SPACE + ',"'):
            return number, line
    return None, ""


def _check_columns(header, ending):
    """Refusal when the header's cells are not COLUMNS; ``ending`` follows the refusal of a
    column that is missing or named twice."""
    for name in COLUMNS:
        if header.count(name) != 1:
            raise Refusal("the table %s the column %s%s"
                          % ("lacks" if name not in header else "names twice", name, ending))
    if tuple(header) != COLUMNS:
        raise Refusal("the table's columns are not, in this order: %s" % ", ".join(COLUMNS))


def _too_many_or_few(number, cells):
    return Refusal("table line %d has %d cells where the header has %d"
                   % (number, len(cells), len(COLUMNS)))


def _tab_rows(lines, stray):
    """(the posting's sha256, the rows) of a table read as tab-separated. ``stray`` is the ending
    of a .csv table whose column-name line holds a tab and a comma, else ""."""
    match = _SHA_LINE.match(lines[0]) if lines else None
    if match is None:
        first = lines[0] if lines else ""
        commas = first.startswith("posting-sha256: ") and "," in first
        raise Refusal(_FIRST_LINE + (stray or (_TABS if commas else "")))
    numbered = [(number, line) for number, line in enumerate(lines[1:], 2)
                if not blank(line)]
    header = [cell.strip(" ") for cell in numbered[0][1].split("\t")] if numbered else []
    commas = any("," in cell for cell in header)
    _check_columns(header, stray or (_TABS if commas else ""))
    rows = []
    for number, line in numbered[1:]:
        cells = [cell.strip(" ") for cell in line.split("\t")]
        if len(cells) > len(COLUMNS):
            raise _too_many_or_few(number, cells)
        # An editor may drop the tabs before empty cells at the end of a line.
        rows.append(_Row(number, cells + [""] * (len(COLUMNS) - len(cells))))
    return match.group(1).lower(), rows


def _csv_table_rows(text, path):
    """(the posting's sha256, the rows) of a table read as CSV."""
    found = record_check._csv_rows(text)
    if found is None:
        raise Refusal(_CSV_UNREADABLE % printed_path(path))
    for number, fields in found:
        if any(ch in cell for cell in fields for ch in "\t\r\n"):
            raise Refusal(_CSV_BAD_CELL % number)
    found = [(number, [tables.unguard(cell).strip(" ") for cell in fields])
             for number, fields in found]
    first = found[0][1] if found else []
    match = _SHA_LINE.match(first[0]) if first else None
    if match is None or any(first[1:]):
        raise Refusal(_CSV_FIRST_LINE)
    filled = [(number, cells) for number, cells in found[1:] if any(cells)]
    _check_columns(filled[0][1] if filled else [], "")
    rows = []
    for number, cells in filled[1:]:
        if len(cells) != len(COLUMNS):
            raise _too_many_or_few(number, cells)
        rows.append(_Row(number, cells))
    return match.group(1).lower(), rows


def _table_rows(text, path):
    """(the posting's sha256, the rows) of the table's text, read as CSV when the file's name
    ends .csv and its column-name line holds no tab, else as tab-separated."""
    lines = split_lines(text)
    if not _named_csv(path):
        return _tab_rows(lines, "")
    number, header = _header_row(lines)
    if "\t" not in header:
        return _csv_table_rows(text, path)
    return _tab_rows(lines, _STRAY_TAB % number if "," in header else "")


def _check_row(row, posting_lines):
    """Turn a row's cells into numbers and reasons; Refusal for section 2.6, cases 3 and 4."""
    row.accounts = []
    for part in row.lines.split(","):
        part = part.strip(" ")
        if not _WHOLE.match(part):
            raise Refusal("table line %d: the lines cell is not a list of whole numbers"
                          % row.number)
        if not 1 <= int(part) <= posting_lines:
            raise Refusal("table line %d names posting line %d, and the posting has %d"
                          % (row.number, int(part), posting_lines))
        row.accounts.append(int(part))
    if row.value not in VALUES:
        raise Refusal("table line %d: the value is not required, distinctive or other"
                      % row.number)
    # A row with no term has nothing to count, so its count cells may be empty.
    for name in ("initial", "final", "limit"):
        cell = getattr(row, name)
        if cell == "" and (name == "limit" or row.term == ""):
            continue
        if not _WHOLE.match(cell):
            raise Refusal("table line %d: the %s cell is not a whole number"
                          % (row.number, name))
    row.skipped = _worded(row, "skip", ("skip",) if row.term else ("none",))
    row.decided = _worded(row, "decision", ("accept", "decline"))
    row.flagged = _worded(row, "flag", ("cut", "keep"))


# ---------------------------------------------------------------- the proof (section 2.4)

class Proof(object):
    """What check 1 found. ``text`` is what it prints, ``findings`` its finding lines."""

    def __init__(self, text, findings):
        self.text = text
        self.findings = findings


def _term_findings(row, counted, limit, earlier):
    """The findings of conditions 3, 4 and 5 for one row with a term, and its evidence."""
    found = []
    name = row.term
    if row.value in VALUABLE and counted.status != "exact":
        word, reason = row.decided
        if reason == "":
            found.append("%s: %s, status %s, and %s" % (
                name, row.value, counted.status,
                "the decision gives no reason" if word else "no decision"))
    if counted.total > limit:
        word, reason = row.flagged
        over = "%s: total %d is over the limit %d" % (name, counted.total, limit)
        if word == "cut":
            found.append(over + " and the flag says cut")
        elif reason == "":
            found.append(over + (" and the flag gives no reason" if word
                                 else " and no flag explains it"))
    if int(row.final) != counted.total:
        found.append("%s: final says %d, the text has %d"
                     % (name, int(row.final), counted.total))
    if earlier is not None:
        before = count(earlier, row.term, row.variants.split(";")).total
        if int(row.initial) != before:
            found.append("%s: initial says %d, the earlier text has %d"
                         % (name, int(row.initial), before))
    return found


def prove(table, posting, text, controls, repeat_limit=DEFAULT_REPEAT_LIMIT, earlier=None):
    """Run check 1 on the files named and return its Proof; Refusal when it cannot run."""
    if not _WHOLE.match(repeat_limit) or int(repeat_limit) < 1:
        raise Refusal("--repeat-limit is not a whole number of at least 1")
    controls = list(controls)
    check_controls(controls)
    table_text = read_table(table)[1]
    posting_data, posting_text = read_text(posting, "posting")
    resume = read_text(text, "text file")[1]
    before = None if earlier is None else read_text(earlier, "earlier text")[1]

    digest, rows = _table_rows(table_text, table)
    if digest != hashlib.sha256(posting_data).hexdigest():
        raise Refusal("table does not match the posting")
    posting_lines = split_lines(posting_text)
    header = _header_lines(posting_lines)
    # With no line to account for, a table with no term would meet the proof. A headed
    # posting's control line is not text either, though the table still accounts for it.
    body = header
    if header and posting_lines[header:] and posting_file._is_control_line(posting_lines[header]):
        body += 1
    if all(blank(line) for line in posting_lines[body:]):
        raise Refusal("the posting has no text: %s" % printed_path(posting))
    seen = set()
    for row in rows:
        _check_row(row, len(posting_lines))
        if row.term:
            key = fold_phrase(row.term)
            if key in seen:
                raise Refusal("term on two rows: %s" % row.term)
            seen.add(key)
    if blank(resume):
        raise Refusal("the text file has no text: %s" % printed_path(text))
    _refuse_markup(resume, text, "text file")
    if before is not None:
        if blank(before):
            raise Refusal("the earlier text has no text: %s" % printed_path(earlier))
        _refuse_markup(before, earlier, "earlier text")
        before = fold(before)

    folded = fold(resume)
    found_controls = count_controls(folded, controls, text, "text file")
    terms = [row for row in rows if row.term]
    counts = [count(folded, row.term, row.variants.split(";")) for row in terms]
    # A zero in either text is evidence only if a phrase known to be in that text is counted.
    zero_before = before is not None and any(
        count(before, row.term, row.variants.split(";")).total == 0 for row in terms)
    if not controls and (zero_before or any(counted.total == 0 for counted in counts)):
        raise Refusal("a term counts 0 and no --control was given; a zero needs a phrase you "
                      "know is in the text")
    if zero_before and not any(count(before, phrase).total for phrase in controls):
        count_controls(before, controls, earlier, "earlier text")

    # Condition 1: every posting line that is not blank is on a row.
    accounted = set()
    for row in rows:
        if row.term or row.skipped[1]:
            accounted.update(row.accounts)
    findings = ["posting line %d is not accounted for" % number
                for number, line in enumerate(posting_lines, 1)
                if number > header and not blank(line) and number not in accounted]

    # Condition 2: distinct = covered + skipped, or the finding names the term.
    covered = [row for row, counted in zip(terms, counts)
               if counted.total > 0 and row.skip == ""]
    skipped = [row for row, counted in zip(terms, counts)
               if counted.total == 0 and row.skipped[1]]
    table_rows = []
    absent = []
    for row, counted in zip(terms, counts):
        limit = int(row.limit) if row.limit else int(repeat_limit)
        if row not in covered and row not in skipped:
            findings.append(
                "%s: total %d and %s, so it is neither covered nor skipped (%d terms: %d "
                "covered, %d skipped)"
                % (row.term, counted.total,
                   "a skip cell" if counted.total else "no skip reason",
                   len(terms), len(covered), len(skipped)))
        elif row in covered and row.evidence == "":
            findings.append("%s: covered, and its evidence cell is empty" % row.term)
        findings.extend(_term_findings(row, counted, limit, before))
        table_rows.append([keywords._escape_cell_pattern(row.term), str(counted.exact),
                           str(counted.equivalent), str(counted.total), counted.status,
                           ", ".join("%d" % line for line in counted.where), str(limit),
                           keywords._escape_cell_pattern(row.flag)])
        if counted.status == "equivalent":
            absent.append("posting's wording absent: %s (matched: %s)"
                          % (row.term, "; ".join(phrase.strip(" ")
                                                 for phrase in counted.matched)))

    out = [keywords._table(["term", "exact", "equivalent", "total", "status", "where", "limit",
                            "flag"], table_rows), ""]
    out.extend(absent)
    out.extend("finding: " + line for line in findings)
    out.extend("control: %s: %d" % (_WHITE_RUN.sub(" ", phrase).strip(" "), total)
               for phrase, total in found_controls)
    if before is None:
        out.append(NOT_CHECKED)
    if findings:
        out.append("Keywords: proof not met (%d findings)" % len(findings))
    else:
        out.append("Keywords: proof met (%d terms: %d covered, %d skipped)"
                   % (len(terms), len(covered), len(skipped)))
    return Proof("".join(line + "\n" for line in out), findings)


# ---------------------------------------------------------------- the command

def write_new(path, data):
    """Create ``path`` holding ``data``. It never overwrites or follows a link, and a file that
    could not be written whole is removed. Raises OSError, FileExistsError for a name in use."""
    handle = reader_harness.open_new(path, True)
    try:
        with handle:
            handle.write(data)
    except OSError:
        remove(path)
        raise


def remove(path):
    try:
        os.unlink(path)
    except OSError:
        pass


def refuse_existing(path, what):
    try:
        taken = os.path.lexists(path)
    except (OSError, ValueError):
        taken = False
    if taken:
        raise Refusal("%s exists and is never overwritten: %s" % (what, printed_path(path)))


def create(path, data, what):
    """``write_new``, with a Refusal in place of an OSError."""
    refuse_existing(path, what)
    try:
        write_new(path, data)
    except FileExistsError:
        raise Refusal("%s exists and is never overwritten: %s" % (what, printed_path(path)))
    except (OSError, ValueError):
        raise Refusal("cannot write %s" % printed_path(path))


def run(*, table, posting, text, controls=(), repeat_limit=DEFAULT_REPEAT_LIMIT, earlier=None,
        out=None):
    """Run the command. Never raises. When it wrote ``out``, the Result's ``wrote`` names it, so
    that a caller who then cannot print the result can take the file away again."""
    try:
        if out is not None:
            refuse_existing(out, "the --out file")
        proof = prove(table, posting, text, controls, repeat_limit, earlier)
        if out is not None:
            create(out, proof.text.encode("utf-8", errors="backslashreplace"),
                   "the --out file")
    except Refusal as refusal:
        return _cannot(str(refusal))
    except Exception:
        # No traceback here, even with CTR_DEBUG: it could hold a line of the person's text.
        return _cannot("internal error")
    result = Result(1 if proof.findings else 0, True, text=proof.text)
    result.wrote = out
    return result
