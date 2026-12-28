"""Claim gate: fail on any sentence your claims list has not approved.

The behaviour is stated in docs/specs/claims.md. In short: read the claims list, cut each
input file into blocks and sentences, and call a sentence approved only when an entry with
the status ``approved`` equals it, exactly, after folding. A file is called clean only when
it was read in full, held a control and held at least one sentence to check.

Where the file breaks its lines does not decide a result: a stretch of unlisted sentences that
holds a line break is tried again with each break as a boundary, and passes when every piece
matches an entry. Each unlisted finding is followed by the approved entry with the fewest
changed words, or by a line saying none is close. That pairing is shown only: it changes no
result and no exit status.

With ``check_sources`` (``--check-sources``), each approved or proposed entry that has a quote
line also has its quote checked, through ``quote_check``, against the source file it cites, a
path relative to the record folder for ``record/claims.csv`` or the list's folder for other
lists. This ports an evidence-check method in which a quote must
appear in the source it cites. ``require_local_sources`` (``--require-local-sources``) implies
it, and also fails an approved quote it could not check and an approved entry with no source.

With ``require_approval_record`` (``--require-approval-record``), an approved entry also fails
unless the approval table beside the list records an approval of it that was not withdrawn.
The file is not read without the flag. A row can be written by hand or by an app, so the flag
shows that a record exists, not who made it.

Output names an entry only by its number. It never holds a source, a resolved source path,
text read from a source, a quote, a note, the list's path or the sentence of a proposed or
refused entry that covered nothing. The sentence of an approved entry is printed only on a
closest line, whether or not that entry covered anything.
"""

import bisect
import collections
import errno
import functools
import hashlib
import itertools
import os
import re
import stat
import unicodedata

from career_track_record import barred, storage
from career_track_record.barred import (
    _Dead, _is_the_list, _keep_hyphen, _read_text, fold, printed_path,
)
from career_track_record.tone import _CLOSERS, _line_starts, _sentence_ends

_STATUSES = ("approved", "proposed", "refused")
_LINE_BREAK = re.compile(r"\r\n|\r|\n")
_MARKER = re.compile(r"[ \t]*(?:[-*+\u2022]|[0-9]{1,3}[.)]|#{1,6})[ \t]+")
_EXTRA_FOLDS = {0x2010: "-", 0x2011: "-", 0x2018: "'", 0x2019: "'",
                0x201C: '"', 0x201D: '"'}

_NONE_CLOSE = ("    closest approved sentence: none (more than half the words differ from every "
               "approved sentence)")
_METHOD = ("closest approved sentence: the approved entry with the fewest changed words, ties to "
           "the lower entry; shown only, it approves nothing")


class ListError(Exception):
    """The list cannot be used. The message is safe to print: no entry text, no path."""


class RepeatedColumn(ListError):
    """A table's header names a column the tool reads more than once."""


def _cannot(message):
    return barred.Result(2, False, text="", error="cannot run: " + message)


# ---------------------------------------------------------------- preparing text

def _fold(text):
    """Barred's folding, then the two further steps of spec section 4."""
    return fold(text).translate(_EXTRA_FOLDS)


def _squash(text):
    """Fold, join line-end hyphens (barred form 3), turn whitespace runs into one space, trim.

    Line breaks of every kind count as one LF before the join looks for them."""
    text = _LINE_BREAK.sub("\n", text)
    folded = _fold(text)
    joined, _ = _keep_hyphen(folded, [0] * len(folded))
    return " ".join(joined.split())


def _drop_final(text):
    """Remove one final ``.``, ``!`` or ``?`` and any closing characters after it."""
    end = len(text)
    while end > 0 and text[end - 1] in _CLOSERS:
        end -= 1
    if end > 0 and text[end - 1] in ".!?":
        return text[:end - 1]
    return text


def prepare(text):
    """The prepared form of a run or of an entry's sentence."""
    return _drop_final(_squash(text))


def prepare_control(text):
    """The prepared form of a control: the same, without the final full stop removed."""
    return _squash(text)


# ---------------------------------------------------------------- the list

def load_list(path):
    """Read the list file; return its entries as (number, status, prepared sentence)."""
    return _read_list(path)[0]


def _read_list(path):
    """The list as (entries, quotes, unsourced, sentences): ``_parse_list`` without the
    sources, which only the approval record needs."""
    return _read_list_and_sources(path)[:4]


def _read_list_and_sources(path):
    """Read the list file and return what ``_parse_list`` returns for its bytes."""
    try:
        storage.refuse_newer_holding(path)
    except storage.NewerLayoutError as exc:
        raise ListError(str(exc))
    try:
        with open(path, "rb") as handle:
            data = handle.read()
    except (OSError, ValueError, TypeError):
        raise ListError("%s cannot be read" % LIST_FILE)
    if str(path).lower().endswith(".csv"):
        data = csv_list_bytes(data, list_name(path))
    return _parse_list(data)


LIST_FILE = "the list file"
STATEMENT_COLUMNS = ("own-statement", "statement-file")
LIST_COLUMNS = ("status", "sentence", "source", "quote", "note", "id", "facts")
# The claims.csv of a folder that can hold a statement (storage spec revision 10).
LAYOUT_COLUMNS = LIST_COLUMNS + STATEMENT_COLUMNS
LABELS = ("your own words: ", "confirmed wording: ")


def split_label(labelled):
    """(label without its colon, the words) of a labelled statement, or (None, the whole)."""
    for label in LABELS:
        if labelled.startswith(label):
            return label[:-2], labelled[len(label):]
    return None, labelled
RECORD_COLUMNS = ("date", "decision", "key", "shown")


def _csv_cells(data, columns, what):
    """The rows of a CSV table as dicts of ``columns``, the guard taken off; ListError when
    either of the first two columns is missing or a named cell holds a tab or line break.
    Missing optional columns read as blanks. Ignore columns outside this list."""
    from career_track_record import record_check, tables
    table = record_check.parse_table(data, "csv")
    if table.reason is not None:
        raise ListError("%s cannot be read: %s" % (what, table.reason))
    header = [tables.unguard(cell).strip() for cell in table.header]
    for column in columns[:2]:
        if column not in header:
            raise ListError("%s has no %s column" % (what, column))
    check_repeated(header, columns, what)
    # The statement columns are read only when the header has both (claims.md revision 11).
    unread = () if all(c in header for c in STATEMENT_COLUMNS) else STATEMENT_COLUMNS
    rows = []
    for number, fields in table.rows:
        if len(fields) != len(header):
            raise ListError("%s line %d has %d cells where the header has %d"
                            % (what, number, len(fields), len(header)))
        cells = {name: tables.unguard(cell) for name, cell in zip(header, fields)
                 if name in columns and name not in unread}
        for column in columns:
            value = cells.get(column, "")
            if "\t" in value or "\n" in value or "\r" in value:
                raise ListError("%s line %d: a %s cell holds a tab or a line break"
                                % (what, number, column))
        rows.append(dict((column, cells.get(column, "")) for column in columns))
    return rows


def check_repeated(header, columns, what):
    """RepeatedColumn, naming the first of ``columns`` that ``header`` holds more than once.
    Only one cell of a repeated column is read, so what is in the other would go unseen."""
    for column in columns:
        if header.count(column) > 1:
            raise RepeatedColumn("%s has the %s column more than once" % (what, column))


def list_name(path):
    """What a message calls a CSV claims list: its file name only when that is ``claims.csv``,
    so that no other name of the person's is printed."""
    return "claims.csv" if os.path.basename(path) == "claims.csv" else LIST_FILE


def csv_list_bytes(data, what="claims.csv"):
    """The claims list in its tab-separated form, made from ``claims.csv`` (columns status,
    sentence, source, quote, note, own-statement, statement-file). The id and facts stay in the CSV. Entry
    numbers are the table's rows in order.

    Known limit: a list line number reported for a CSV list counts the lines of that form, not
    the CSV file's lines."""
    out = []
    for row in _csv_cells(data, LAYOUT_COLUMNS, what):
        fields = [row["status"], row["sentence"], row["source"]]
        if row["note"] != "":
            fields.append(row["note"])
        out.append("\t".join(fields))
        if row["quote"] != "":
            out.append("quote\t" + row["quote"])
        if row["own-statement"] != "" or row["statement-file"] != "":
            out.append("statement\t%s\t%s" % (row["own-statement"], row["statement-file"]))
    return "".join(line + "\n" for line in out).encode("utf-8")


def record_path(list_path):
    """The approval record beside a list: approvals.csv beside a CSV list, else approvals.tsv."""
    name = "approvals.csv" if str(list_path).lower().endswith(".csv") else _RECORD_NAME
    return os.path.join(os.path.dirname(str(list_path)), name)


def _source_folder(list_path):
    """The base for paths written by approve, or the folder of a standalone list."""
    path = os.path.normpath(list_path)
    folder, name = os.path.split(path)
    if os.path.join(os.path.basename(folder), name) == storage.CLAIMS_CSV:
        return os.path.dirname(folder)
    return os.path.dirname(list_path)


def _parse_list(data, proposals=False):
    """(entries, quotes, unsourced, sentences, sources, statements) of a list already read, so that a
    caller which also hashes the file or reads more from it can do all of that on the same
    bytes.

    ``entries`` is what ``load_list`` returns. ``quotes`` holds one (number, status, source,
    quote) for each entry with a quote line, in entry order: the source is the entry's third
    field trimmed, the quote the quote line's second field as written. ``unsourced`` holds one
    (number, status, list line) for each entry whose trimmed source is empty, in entry order;
    the list line counts every line of the list from 1, comments and blank lines included.
    ``sentences`` maps each entry number to its sentence field as written, and ``sources`` maps
    each to its trimmed third field, empty when it has none. ``statements`` maps the number of an
    entry with a statement line to (labelled statement as written, statement file trimmed);
    an entry with one is not in ``unsourced``. With ``proposals``, a statement with no label is
    left for ``approve`` to report.

    A quote is a line of its own, ``quote<TAB>text``, under the entry it belongs to, and not a
    fourth field of the entry: anything after an entry's third tab has always been a note, so a
    fourth-field quote would change the meaning of lists that already carry notes. ``quote`` is
    an unknown status to a list reader without quote lines, so no list it accepted changes
    meaning. A quote line takes no entry number."""
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        raise ListError("the list is not valid UTF-8")
    if text.startswith("\ufeff"):
        text = text[1:]
    entries = []
    sources = {}
    quoted = {}
    statements = {}
    where = {}
    sentences = {}
    for line_number, line in enumerate(_LINE_BREAK.split(text), 1):
        stripped = line.strip()
        if stripped == "" or stripped[0] == "#":
            continue
        number = len(entries) + 1
        fields = line.split("\t")
        status = fields[0].strip().lower()
        if status == "quote":
            owner = len(entries)
            if owner == 0:
                raise ListError("a quote line comes before the first entry")
            if owner in quoted:
                raise ListError("entry #%d has two quote lines" % owner)
            if sources.get(owner, "") == "":
                raise ListError("entry #%d has a quote but no source" % owner)
            if len(fields) < 2 or not _has_letter_or_digit(prepare(fields[1])):
                raise ListError("entry #%d has an empty quote" % owner)
            quoted[owner] = fields[1]
            continue
        if status == "statement":
            owner = len(entries)
            if owner == 0:
                raise ListError("a statement line comes before the first entry")
            if owner in statements:
                raise ListError("entry #%d has two statement lines" % owner)
            labelled = fields[1] if len(fields) > 1 else ""
            label, words = split_label(labelled)
            if not _has_letter_or_digit(prepare(words)):
                raise ListError("entry #%d has an empty statement" % owner)
            name = fields[2].strip() if len(fields) > 2 else ""
            if name == "":
                raise ListError("entry #%d has a statement but no statement file" % owner)
            if label is None and not proposals:
                raise ListError("entry #%d has a statement with no label" % owner)
            statements[owner] = (labelled, name)
            continue
        if status not in _STATUSES:
            raise ListError("unknown status in entry #%d" % number)
        prepared = prepare(fields[1]) if len(fields) > 1 else ""
        if prepared == "":
            raise ListError("entry #%d has no sentence" % number)
        entries.append((number, status, prepared))
        sources[number] = fields[2].strip() if len(fields) > 2 else ""
        where[number] = line_number
        sentences[number] = fields[1]
    first = {}
    for number, _status, prepared in entries:
        if prepared in first:
            raise ListError("entries #%d and #%d are the same sentence"
                            % (first[prepared], number))
        first[prepared] = number
    quotes = [(number, status, sources[number], quoted[number])
              for number, status, _prepared in entries if number in quoted]
    unsourced = [(number, status, where[number])
                 for number, status, _prepared in entries
                 if sources[number] == "" and number not in statements]
    return entries, quotes, unsourced, sentences, sources, statements


# ---------------------------------------------------------------- the approval record

_RECORD_NAME = "approvals.tsv"
_DECISIONS = ("approved", "refused", "withdrawn")
_KEY = re.compile(r"[0-9a-f]{64}")
_NO_RECORD = "cannot read " + _RECORD_NAME


def record_key(prepared, source, quote, statement=None):
    """The key of an entry in ``approvals.tsv`` (approve.md section 8).

    It covers the source and the quote too, so an approval does not carry over to an entry whose
    evidence changed. ``approve`` writes its records with this function; a change to what it
    computes stops every record already written from matching. An entry with a statement adds
    ``statement``, its (labelled statement, statement file): five values in place of three."""
    values = (prepared, source, quote) + tuple(statement or ())
    return hashlib.sha256("\t".join(values).encode("utf-8")).hexdigest()


def _read_record(path):
    """The rows of ``approvals.tsv`` as (decision, key), in file order; none when it is missing.

    Anything else that stops a full read refuses the run: a skipped row could be the one that
    withdraws an approval. A link that leads nowhere is there, so it is not missing. The type is
    checked before the file is opened, so a FIFO cannot hang the run."""
    try:
        os.lstat(path)
    except FileNotFoundError:
        return []
    except (OSError, ValueError):
        raise ListError("cannot read " + os.path.basename(str(path)))
    try:
        if not stat.S_ISREG(os.stat(path).st_mode):
            raise ListError("cannot read " + os.path.basename(str(path)))
        with open(path, "rb") as handle:
            text = handle.read().decode("utf-8")
    except (OSError, ValueError):
        raise ListError("cannot read " + os.path.basename(str(path)))
    if str(path).lower().endswith(".csv"):
        try:
            found = _csv_cells(text.encode("utf-8"), RECORD_COLUMNS, "approvals.csv")
        except RepeatedColumn:
            raise
        except ListError:
            raise ListError("cannot read approvals.csv")
        lines = ["\t".join(row[column] for column in RECORD_COLUMNS) for row in found]
    else:
        lines = _LINE_BREAK.split(text)
        if lines[-1] == "":
            lines.pop()
    rows = []
    for line in lines:
        fields = line.split("\t")
        # A key that is not a lower-case sha256 hex string matches no entry, so the row would be
        # skipped in silence and an approval before it would still pass. It refuses the run as a
        # damaged row does. fullmatch, not $, so that a trailing line feed is not allowed either.
        if len(fields) != 4 or fields[1] not in _DECISIONS or not _KEY.fullmatch(fields[2]):
            raise ListError("cannot read " + os.path.basename(str(path)))
        rows.append((fields[1], fields[2]))
    return rows


def _decider(list_path):
    """A function of (prepared, source, quote, statement) that gives the decision of the approval
    record beside the list: ``approved``, ``withdrawn`` or None. The last ``approved`` or
    ``withdrawn`` row for the entry's key decides; a ``refused`` row decides nothing, because only a
    withdrawal undoes an approval (claims.md, R5.4). For an entry with a statement, a
    ``withdrawn`` row with its three-value key counts too (revision 11)."""
    latest, withdrawn = {}, {}
    for place, (decision, key) in enumerate(_read_record(record_path(list_path))):
        if decision != "refused":
            latest[key] = (place, decision)
        if decision == "withdrawn":
            withdrawn[key] = place

    def decide(prepared, source, quote, statement=None):
        own = latest.get(record_key(prepared, source, quote, statement))
        if statement:
            place = withdrawn.get(record_key(prepared, source, quote))
            if place is not None and (own is None or place > own[0]):
                return "withdrawn"
        return None if own is None else own[1]

    return decide


def current_entries(list_path):
    """``load_list``, with the status ``withdrawn`` for an ``approved`` entry whose approval
    the record says was withdrawn. An entry with no record keeps the list's status."""
    return current_entries_and_sentences(list_path)[0]


def current_entries_and_sentences(list_path):
    """(``current_entries``, {entry number: its sentence as written}), from one read."""
    entries, quotes, _unsourced, sentences, sources, statements = \
        _read_list_and_sources(list_path)
    decide = _decider(list_path)
    quoted = dict((number, quote) for number, _status, _source, quote in quotes)
    found = []
    for number, status, prepared in entries:
        decision = decide(prepared, sources[number], quoted.get(number, ""),
                          statements.get(number))
        if status == "approved" and decision == "withdrawn":
            status = "withdrawn"
        found.append((number, status, prepared))
    return found, sentences


def withdrawn_numbers(list_path, entries, quotes, sources, statements):
    """The numbers of the approved entries whose approval the record says was withdrawn."""
    lines = _unrecorded(list_path, entries, quotes, sources, statements)
    return set(number for number, status, _prepared in entries
               if status == "approved" and "approval withdrawn, entry #%d" % number in lines)


def _unrecorded(list_path, entries, quotes, sources, statements):
    """One line for each approved entry whose record does not stand, in entry order.

    ``_decider`` says which row decides. A line names the entry by number only."""
    decide = _decider(list_path)
    quoted = dict((number, quote) for number, _status, _source, quote in quotes)
    lines = []
    for number, status, prepared in entries:
        if status != "approved":
            continue
        decision = decide(prepared, sources[number], quoted.get(number, ""),
                          statements.get(number))
        if decision is None:
            lines.append("approved, entry #%d: no approval record" % number)
        elif decision == "withdrawn":
            lines.append("approval withdrawn, entry #%d" % number)
    return lines


# ---------------------------------------------------------------- one file's text

def _working(text):
    """Fold a file's text for finding blocks and sentences.

    Folding is done one character at a time, with the combining marks after it, so that each
    folded character knows the span of the source it came from. Every line break (CRLF, lone
    CR, LF) becomes one LF with the span of the break. Returns (folded text, spans)."""
    chars = []
    spans = []
    size = len(text)
    i = 0
    while i < size:
        ch = text[i]
        if ch == "\r":
            j = i + 2 if text.startswith("\r\n", i) else i + 1
            chars.append("\n")
            spans.append((i, j))
            i = j
            continue
        if ch == "\n":
            chars.append("\n")
            spans.append((i, i + 1))
            i += 1
            continue
        j = i + 1
        while j < size and unicodedata.combining(text[j]) != 0:
            j += 1
        if j == i + 1 and ch.isascii():
            folded = ch.lower()
        else:
            folded = _fold(text[i:j])
        for item in folded:
            chars.append(item)
            spans.append((i, j))
        i = j
    return "".join(chars), spans


def _blocks(text):
    """The (start, end) of each block of the joined text; line markers are left out."""
    blocks = []
    current = None
    size = len(text)
    pos = 0
    while True:
        newline = text.find("\n", pos)
        end = size if newline < 0 else newline
        line = text[pos:end]
        if line.strip(" \t") == "":
            if current is not None:
                blocks.append(tuple(current))
            current = None
        else:
            marker = _MARKER.match(line)
            if marker:
                if current is not None:
                    blocks.append(tuple(current))
                current = [pos + marker.end(), end]
            elif current is None:
                current = [pos, end]
            else:
                current[1] = end
        if newline < 0:
            break
        pos = newline + 1
    if current is not None:
        blocks.append(tuple(current))
    return blocks


def _has_letter_or_digit(text):
    for ch in text:
        category = unicodedata.category(ch)
        if category[0] == "L" or category == "Nd":
            return True
    return False


def _sentences(text, start, end):
    """The checked sentences of one block, as trimmed (start, end) pairs of the joined text."""
    block = text[start:end]
    cuts = _sentence_ends(block)
    if not cuts or cuts[-1] != len(block):
        cuts.append(len(block))
    found = []
    previous = 0
    for cut in cuts:
        a = previous
        b = cut
        previous = cut
        while a < b and block[a].isspace():
            a += 1
        while b > a and block[b - 1].isspace():
            b -= 1
        if a < b and _has_letter_or_digit(block[a:b]):
            found.append((start + a, start + b))
    return found


class _Used(object):
    """What one file produced: sentences checked, sentences not approved, findings, entries used.

    ``unlisted`` maps the index in ``findings`` of each unlisted finding to its prepared form."""

    def __init__(self):
        self.checked = 0
        self.failed = 0
        self.findings = []
        self.used = set()
        self.unlisted = {}


def _longest_run(text, joined_spans, parts, i, stop, by_sentence, longest):
    """The longest run of ``parts[i:stop]`` from ``parts[i]`` whose prepared form is an entry.

    ``parts`` are (start, end) pairs of the joined text: sentences, or the pieces of Lines.
    Returns (index of the run's last part, (number, status)), or None."""
    source_start = joined_spans[parts[i][0]][0]
    covered = None
    for j in range(i, stop):
        source_end = joined_spans[parts[j][1] - 1][1]
        prepared = prepare(text[source_start:source_end])
        if len(prepared) > longest:
            break
        if prepared in by_sentence:
            covered = (j, by_sentence[prepared])
    return covered


def _line_pieces(joined, start, end):
    """The pieces of joined[start:end], cut at each sentence end and at each line break.

    The line break the line-end hyphen join removed is not in the joined text, so it cuts
    nothing. Pieces are trimmed (start, end) pairs of the joined text, none of them empty."""
    chunk = joined[start:end]
    cuts = set(_sentence_ends(chunk))
    cuts.update(index for index, ch in enumerate(chunk) if ch == "\n")
    cuts.add(len(chunk))
    pieces = []
    previous = 0
    for cut in sorted(cuts):
        a = previous
        b = cut
        previous = cut
        while a < b and chunk[a].isspace():
            a += 1
        while b > a and chunk[b - 1].isspace():
            b -= 1
        if a < b:
            pieces.append((start + a, start + b))
    return pieces


def _cover_lines(text, joined, joined_spans, start, end, by_sentence, longest):
    """Lines (spec section 4), for the unlisted stretch joined[start:end].

    Returns the runs that cover every piece of the stretch, each as (start, end, number,
    status) in the joined text, or None: the stretch holds no line break, or a piece is
    covered by no entry."""
    if "\n" not in joined[start:end]:
        return None
    pieces = _line_pieces(joined, start, end)
    runs = []
    i = 0
    while i < len(pieces):
        covered = _longest_run(text, joined_spans, pieces, i, len(pieces), by_sentence, longest)
        if covered is None:
            return None
        j, (number, status) = covered
        runs.append((pieces[i][0], pieces[j][1], number, status))
        i = j + 1
    return runs


def _check_text(text, by_sentence, longest, most_stops, refused_heading=None):
    """``refused_heading``, given for a file read with its marks, is
    application.colon_hidden_refusal with the list's entries."""
    work, spans = _working(text)
    joined, joined_spans = _keep_hyphen(work, spans)
    starts = _line_starts(text)
    result = _Used()

    def line_of(start):
        return bisect.bisect_right(starts, joined_spans[start][0])

    def shown(start, end):
        return _shown(text, joined_spans[start][0], joined_spans[end - 1][1])

    def found(start, end, number, status):
        """Record a run an entry covers; True when it is a finding."""
        if status == "approved":
            result.used.add(number)
            return False
        result.findings.append(
            (line_of(start), "%s, entry #%d" % (status, number), shown(start, end)))
        return True

    for block_start, block_end in _blocks(joined):
        if refused_heading is not None and block_start < block_end:
            number = line_of(block_start)
            if text.startswith("## ", starts[number - 1]):
                newline = joined.find("\n", block_start, block_end)
                stop = block_end if newline < 0 else newline
                words = text[joined_spans[block_start][0]:joined_spans[stop - 1][1]].strip()
                hidden = refused_heading(number, words)
                if hidden is not None:
                    finding, used = hidden
                    result.findings.append(finding)
                    result.used |= used
                    result.checked += 1
                    result.failed += 1
                    # The lines directly under the heading are still read.
                    block_start = block_end if newline < 0 else newline + 1
        sentences = _sentences(joined, block_start, block_end)
        result.checked += len(sentences)
        # Covering: (first sentence, last sentence, (number, status) or None if unlisted).
        covering = []
        i = 0
        while i < len(sentences):
            # A run of k + 1 sentences holds at least k of the characters . ! and ?,
            # so no entry covers a longer run.
            stop = min(len(sentences), i + most_stops + 1)
            covered = _longest_run(text, joined_spans, sentences, i, stop, by_sentence, longest)
            j, entry = covered if covered is not None else (i, None)
            covering.append((i, j, entry))
            i = j + 1
        for unlisted, group in itertools.groupby(covering, lambda item: item[2] is None):
            group = list(group)
            if not unlisted:
                for i, j, (number, status) in group:
                    if found(sentences[i][0], sentences[j][1], number, status):
                        result.failed += j - i + 1
                continue
            stretch = sentences[group[0][0]:group[-1][1] + 1]
            runs = _cover_lines(text, joined, joined_spans, stretch[0][0], stretch[-1][1],
                                by_sentence, longest)
            if runs is None:
                for a, b in stretch:
                    result.failed += 1
                    result.unlisted[len(result.findings)] = prepare(
                        text[joined_spans[a][0]:joined_spans[b - 1][1]])
                    result.findings.append((line_of(a), "unlisted", shown(a, b)))
                continue
            unapproved = [(a, b) for a, b, number, status in runs if found(a, b, number, status)]
            # The count is of sentences, so two runs inside one sentence count it once.
            result.failed += sum(1 for a, b in stretch
                                 if any(a < end and start < b for start, end in unapproved))
    return result


def approved_spans(text, entries):
    """(start, end, entry number) in ``text`` for each place an approved entry covers, in file
    order. Sentences, runs and line pieces are matched as ``_check_text`` matches them, so a
    place counted here is one ``claims`` accepts. ``placement`` needs the positions."""
    by_sentence, longest, most_stops = _match_index(entries)
    work, spans = _working(text)
    joined, joined_spans = _keep_hyphen(work, spans)
    runs = []
    for block_start, block_end in _blocks(joined):
        sentences = _sentences(joined, block_start, block_end)
        covering = []
        i = 0
        while i < len(sentences):
            stop = min(len(sentences), i + most_stops + 1)
            covered = _longest_run(text, joined_spans, sentences, i, stop, by_sentence, longest)
            j, entry = covered if covered is not None else (i, None)
            covering.append((i, j, entry))
            i = j + 1
        for unlisted, group in itertools.groupby(covering, lambda item: item[2] is None):
            group = list(group)
            if not unlisted:
                runs.extend((sentences[i][0], sentences[j][1], number, status)
                            for i, j, (number, status) in group)
                continue
            runs.extend(_cover_lines(text, joined, joined_spans, sentences[group[0][0]][0],
                                     sentences[group[-1][1]][1], by_sentence, longest) or [])
    return [(joined_spans[start][0], joined_spans[end - 1][1], number)
            for start, end, number, status in runs if status == "approved"]


def entry_links(data):
    """{entry number: (name, facts cell)} of a ``claims.csv`` already read. The name is the
    ``id`` cell, or the row number where the list has no ``id`` column or the cell is blank."""
    found = {}
    number = 0
    for row_number, row in enumerate(_csv_cells(data, LAYOUT_COLUMNS, "claims.csv"), 1):
        # The rows ``_parse_list`` passes over take no entry number.
        line = "\t".join((row["status"], row["sentence"], row["source"], row["note"]))
        if row_number == 1 and line.startswith("\ufeff"):
            line = line[1:]  # the one BOM ``_parse_list`` drops: the listed text's first
        stripped = line.strip()
        if (stripped == "" or stripped[0] == "#"
                or row["status"].strip().lower() in ("quote", "statement")):
            continue
        number += 1
        found[number] = (row["id"].strip() or str(row_number), row["facts"])
    return found


def _match_index(entries):
    by_sentence = dict((prepared, (number, status)) for number, status, prepared in entries)
    longest = max([len(prepared) for _n, _s, prepared in entries] or [0])
    most_stops = max([sum(prepared.count(c) for c in ".!?") for _n, _s, prepared in entries]
                     or [0])
    return by_sentence, longest, most_stops


def check_source_lines(list_path, numbered_lines):
    """Return claims findings for each visible source line, keeping its source number. A
    withdrawn approval does not count."""
    return [finding
            for _number, findings, _used in check_lines(current_entries(list_path),
                                                        numbered_lines)
            for finding in findings]


def check_lines(entries, numbered_lines):
    """For each source line: (its number, its claims findings, the numbers of the approved
    entries that covered something on it). A line passes when it has no finding."""
    by_sentence, longest, most_stops = _match_index(entries)
    for number, text in numbered_lines:
        result = _check_text(text, by_sentence, longest, most_stops)
        findings = [(number, reason, shown) for _, reason, shown in result.findings]
        if result.checked == 0:
            key = prepare(text)
            entry = by_sentence.get(key)
            if entry is None:
                findings.append((number, "unlisted", printed_path(text)))
            elif entry[1] != "approved":
                findings.append((number, "%s, entry #%d" % (entry[1], entry[0]),
                                 printed_path(text)))
        yield number, findings, result.used


# ---------------------------------------------------------------- the closest approved sentence

def _words(prepared):
    """The words of a prepared sentence: its maximal runs of word characters (section 3.5)."""
    def is_word(ch):
        return barred._is_word_char(ch) or unicodedata.category(ch).startswith("M")

    return ["".join(group) for word, group in itertools.groupby(prepared, is_word) if word]


def _difference(first, second, limit=None):
    """The fewest words inserted, deleted or replaced to turn one word list into the other.

    With ``limit``, a result above ``limit`` may be any value above it: the table stops as
    soon as a whole row is above ``limit``, because a path's cost never falls. Without
    ``limit`` the result is always exact."""
    previous = list(range(len(second) + 1))
    for i, word in enumerate(first, 1):
        current = [i]
        for j, other in enumerate(second, 1):
            current.append(min(previous[j] + 1, current[j - 1] + 1,
                               previous[j - 1] + (word != other)))
        if limit is not None and min(current) > limit:
            return min(current)
        previous = current
    return previous[-1]


# The word counts of each approved entry, kept for the approved list last searched, so a
# search over many unlisted sentences counts each entry's words once, not once per sentence.
_BAGS = {"approved": None, "counts": {}}


def _counts(other, approved):
    """The count of each word in an approved entry's word list, made once per approved list."""
    if _BAGS["approved"] is not approved:
        _BAGS["approved"], _BAGS["counts"] = approved, {}
    held = _BAGS["counts"].get(id(other))
    if held is None or held[0] is not other:
        held = _BAGS["counts"][id(other)] = (other, collections.Counter(other))
    return held[1]


def _closest_line(words, approved):
    """The closest line for an unlisted finding's words.

    ``approved`` holds (number, words, printed sentence) for each approved entry, in entry
    order, so that a tie stays with the lower number."""
    mine = collections.Counter(words)
    best = None
    for number, other, sentence in approved:
        longer = max(len(words), len(other))
        # The difference is at least the difference in length, so such a pair cannot be close.
        if 2 * abs(len(words) - len(other)) > longer:
            continue
        # Only a distance of longer // 2 or less is close, and once a best exists only a
        # strictly smaller one replaces it (a tie keeps the lower entry), so a pair above
        # this limit never changes the answer.
        limit = longer // 2 if best is None else min(longer // 2, best[0] - 1)
        # Every word the lists do not share costs a change, so the difference is at least
        # the longer length minus the words they have in common, counted as often as both
        # have them. Past the limit, the table is not worth building.
        theirs = _counts(other, approved)
        common = sum(min(count, theirs[word]) for word, count in mine.items() if word in theirs)
        if longer - common > limit:
            continue
        differ = _difference(words, other, limit)
        if 2 * differ <= longer and (best is None or differ < best[0]):
            best = (differ, longer, number, sentence)
    if best is None:
        return _NONE_CLOSE
    differ, longer, number, sentence = best
    return ("    closest approved sentence, entry #%d (%d of %d words differ): %s"
            % (number, differ, longer, sentence))


def _shown(text, start, end):
    """A run as it stands in the file: whitespace runs as one space, escaped like a path."""
    return printed_path(" ".join(text[start:end].split()))


# ---------------------------------------------------------------- the run

def _check_file(path, by_sentence, longest, controls, most_stops, approved, refused_heading):
    """(kind, output lines, entries used, whether a closest line was printed) for one file."""
    label = printed_path(path)
    try:
        text = _read_text(path, False)
        found = _check_text(text, by_sentence, longest, most_stops, refused_heading)
    except _Dead as dead:
        return "DEAD", ["DEAD  %s: %s" % (label, dead.args[0])], set(), False
    except Exception:
        return "DEAD", ["DEAD  %s: cannot read" % label], set(), False
    prepared_text = _squash(text)
    if not any(control in prepared_text for control in controls):
        return "DEAD", ["DEAD  %s: control not found" % label], set(), False
    if found.checked == 0:
        return "DEAD", ["DEAD  %s: no checked sentence" % label], set(), False
    if not found.findings:
        return "OK", ["OK    %s: %d sentences, all approved (control found)"
                      % (label, found.checked)], found.used, False
    out = ["FAIL  %s: %d of %d sentences not approved" % (label, found.failed, found.checked)]
    for index, (line, kind, shown) in enumerate(found.findings):
        out.append("%s:%d: %s: %s" % (label, line, kind, shown))
        if index in found.unlisted:
            out.append(_closest_line(_words(found.unlisted[index]), approved))
    return "FAIL", out, found.used, bool(found.unlisted)


def run(*, list_path, files, controls, stale_check=False, check_sources=False,
        require_local_sources=False, require_approval_record=False, source_root=None):
    """Run the check. Only ``polish`` gives a ``source_root``, a folder already resolved to its
    real path: a source outside it is unverified and is not opened (_check_one_source)."""
    try:
        return _run(list_path, list(files), list(controls), stale_check,
                    check_sources or require_local_sources, require_local_sources,
                    require_approval_record, source_root)
    except Exception:
        result = _cannot("internal error")
        # ``polish`` prints no traceback, even with CTR_DEBUG=1.
        return result if source_root is not None else barred.internal_error(result)


_QUOTE_FOUND = "found"
_QUOTE_NOT_FOUND = "not found"
_QUOTE_UNREADABLE = "unreadable"
_QUOTE_UNVERIFIED = "unverified"


def _permitted(place, folder, root):
    """Whether ``place`` is below ``root``, or is ``root`` or ``folder`` or a folder above either,
    all compared as text."""
    place = os.path.join(place, "")
    inside = os.path.join(root, "")
    return place.startswith(inside) or any(
        end.startswith(place) for end in (inside, os.path.join(folder, "")))


def _leaves_the_root(source, folder, root):
    """Whether ``source``, walked part by part from ``folder`` (from ``/`` when absolute), comes to
    a place that is not permitted (``_permitted``), with ``folder`` and ``root`` real paths. It
    works on the text alone and looks nothing up."""
    here = os.sep if os.path.isabs(source) else folder
    for name in source.split(os.sep):
        if name in ("", os.curdir):
            continue
        here = os.path.dirname(here) if name == os.pardir else os.path.join(here, name)
        if not _permitted(here, folder, root):
            return True
    return False


# More than the system follows in one path, so links that never end stop the walk.
_MOST_LINKS = 40


def _follow(source, folder, root):
    """Where ``source`` leads from ``folder`` (from ``/`` when absolute), every symbolic link
    replaced by its target, or None. Each place, those of a link's target included, is tested
    (``_permitted``) before it is looked up. None when one is not permitted or the links do not
    end. OSError or ValueError for a part that cannot be looked up, and nothing after it is."""
    here = os.sep if os.path.isabs(source) else folder
    ahead = source.split(os.sep)[::-1]
    links = 0
    while ahead:
        name = ahead.pop()
        if name in ("", os.curdir):
            continue
        if name == os.pardir:
            # ``here`` holds no link, so its parent by name is its parent.
            here = os.path.dirname(here)
            continue
        place = os.path.join(here, name)
        if not _permitted(place, folder, root):
            return None
        if not stat.S_ISLNK(os.lstat(place).st_mode):
            here = place
            continue
        links += 1
        if links > _MOST_LINKS:
            return None
        target = os.readlink(place)
        if os.path.isabs(target):
            here = os.sep
        ahead.extend(target.split(os.sep)[::-1])
    return here


def _check_one_source(list_path, source, quote, root=None, answers=False):
    """(result, reason) for one quote: found, not found, unreadable with a reason, or unverified.

    The source is a path relative to the source base folder, looked up without following a final
    symbolic link. When the lookup reports that nothing is at the path (no such file, or a part
    of the path that is not a folder: a URL, a record id, a missing path), or that no file can
    have that name (a name too long, a character the system refuses, including a NUL character),
    the quote is unverified and nothing is read. Any other failure of the lookup (no permission
    to look, a loop of symbolic links) makes the source unreadable, because a lookup that was
    refused never looked. A source that is there but is not a regular
    file (a directory, a FIFO, a device, a socket, or a symbolic link to one) is unreadable, and
    its type is checked before anything opens it, so it cannot hang the run. A dangling symbolic
    link is there, so the lookup succeeds, following it fails, and it cannot be read.

    With ``root``, a real path (docs/specs/keyword-polish-checks.md section 3.2), the cited path
    is first walked as text (``_leaves_the_root``): one that leaves the root by its own parts is
    unverified before anything on it is looked up. Then it is followed a part at a time
    (``_follow``), each symbolic link's target tested the same way before it is looked up, so a
    run says nothing about a file outside, not even whether it is there. Where that ends is what
    is looked up and opened; unless it is below the root, on a component boundary, the quote is
    unverified. The path as written must open that same file, since a source that cannot be
    opened as cited is not a source.

    With ``answers``, ``source`` is a statement file: one that does not lead below
    ``sources/answers/`` is unverified. The root test above comes first."""
    # quote_check imports this module, so it is imported here, when a run needs it.
    from career_track_record import quote_check
    written = resolved = os.path.join(_source_folder(list_path), source)
    if root is not None:
        try:
            folder = os.path.realpath(_source_folder(list_path))
            if _leaves_the_root(source, folder, root):
                return _QUOTE_UNVERIFIED, ""
        except (OSError, ValueError):
            return _QUOTE_UNVERIFIED, ""
    try:
        if root is not None:
            resolved = _follow(source, folder, root)
            if resolved is None or not resolved.startswith(os.path.join(root, "")):
                return _QUOTE_UNVERIFIED, ""
            # The walk takes ``..`` by name, so the system is asked about the path as written.
            if not os.path.samestat(os.stat(written), os.stat(resolved)):
                return _QUOTE_UNVERIFIED, ""
        os.lstat(resolved)
    except OSError as error:
        if error.errno in (errno.ENOENT, errno.ENOTDIR, errno.ENAMETOOLONG, errno.EINVAL):
            return _QUOTE_UNVERIFIED, ""
        return _QUOTE_UNREADABLE, "cannot read"
    except ValueError:
        return _QUOTE_UNVERIFIED, ""
    if answers:
        from career_track_record import statements
        if not statements.is_answers(resolved, _source_folder(list_path)):
            return _QUOTE_UNVERIFIED, ""
    try:
        st = os.stat(resolved)
    except (OSError, ValueError):
        return _QUOTE_UNREADABLE, "cannot read"
    if not stat.S_ISREG(st.st_mode):
        return _QUOTE_UNREADABLE, "not a regular file"
    status, reason = quote_check.check_quote(quote, resolved)
    if status == quote_check.FOUND:
        return _QUOTE_FOUND, ""
    if status == quote_check.NOT_FOUND:
        return _QUOTE_NOT_FOUND, ""
    return _QUOTE_UNREADABLE, reason


def _check_sources(list_path, entries, quotes, unsourced, statements, require, root=None):
    """The source and statement lines, the count lines, and what the sources do to the exit status.

    Lines name an entry only by its number, and for an entry with no source its list line; no
    quote, source or source text is printed. Refused entries are never checked or reported. A
    proposed entry never changes the exit status. An unverified approved quote, and an approved
    entry with no source, change it (to at least 1) only when ``require`` is true."""
    lines = []
    counts = {"approved": [0, 0, 0, 0], "proposed": [0, 0, 0, 0]}
    order = (_QUOTE_FOUND, _QUOTE_NOT_FOUND, _QUOTE_UNREADABLE, _QUOTE_UNVERIFIED)
    least = 0
    from career_track_record.statements import is_answers
    base = _source_folder(list_path)
    answered = {"approved": 0, "proposed": 0}
    for number, status, source, quote in quotes:
        if status not in counts:
            continue
        result, reason = _check_one_source(list_path, source, quote, root)
        counts[status][order.index(result)] += 1
        # An unverified source is not looked at again: nothing outside a root is looked up.
        # Nor, under a root, is one the walk could not follow.
        if (result != _QUOTE_UNVERIFIED and (root is None or result != _QUOTE_UNREADABLE)
                and is_answers(os.path.join(base, source), base)):
            answered[status] += 1
        if result == _QUOTE_NOT_FOUND:
            lines.append("%s, entry #%d: quote not found" % (status, number))
            if status == "approved":
                least = max(least, 1)
        elif result == _QUOTE_UNREADABLE:
            lines.append("%s, entry #%d: source unreadable (%s)" % (status, number, reason))
            if status == "approved":
                least = 2
        elif result == _QUOTE_UNVERIFIED:
            lines.append("%s, entry #%d: source unverified" % (status, number))
            if status == "approved" and require:
                least = max(least, 1)
    stated = {"approved": [0, 0, 0, 0], "proposed": [0, 0, 0, 0]}
    quoted = set(number for number, _status, _source, _quote in quotes)
    alone = {"approved": 0, "proposed": 0}
    no_document = []
    for number, status, _prepared in entries:
        if status not in stated or number not in statements:
            continue
        labelled, name = statements[number]
        label, words = split_label(labelled)
        result, reason = _check_one_source(list_path, name, words, root, answers=True)
        stated[status][order.index(result)] += 1
        if number not in quoted:
            alone[status] += 1
            no_document.append("%s, entry #%d: %s, no document" % (status, number, label))
        if result == _QUOTE_NOT_FOUND:
            lines.append("%s, entry #%d: statement not found" % (status, number))
            if status == "approved":
                least = max(least, 1)
        elif result == _QUOTE_UNREADABLE:
            lines.append("%s, entry #%d: statement file unreadable (%s)"
                         % (status, number, reason))
            if status == "approved":
                least = 2
        elif result == _QUOTE_UNVERIFIED:
            lines.append("%s, entry #%d: statement file unverified" % (status, number))
            if status == "approved" and require:
                least = max(least, 1)
    missing = {"approved": 0, "proposed": 0}
    for number, status, line_number in unsourced:
        if status not in missing:
            continue
        missing[status] += 1
        lines.append("%s, entry #%d (list line %d): no source" % (status, number, line_number))
        if status == "approved" and require:
            least = max(least, 1)
    lines.extend(no_document)
    for status in ("approved", "proposed"):
        lines.append("quotes, %s: %d found, %d not found, %d unreadable, %d unverified"
                     % ((status,) + tuple(counts[status])))
    for status in ("approved", "proposed"):
        lines.append("sources, %s: %d no source" % (status, missing[status]))
    if any(sum(found) for found in stated.values()):
        for status in ("approved", "proposed"):
            lines.append("statements, %s: %d found, %d not found, %d unreadable, %d unverified; "
                         "%d with no document"
                         % ((status,) + tuple(stated[status]) + (alone[status],)))
    if any(answered.values()):
        lines.append("quotes from your answers files, not documents: approved %d, proposed %d"
                     % (answered["approved"], answered["proposed"]))
    return lines, least


def _run(list_path, files, controls, stale_check, check_sources, require_local_sources,
         require_approval_record, source_root):
    if not files:
        return _cannot("no input file")
    if not controls:
        return _cannot("no --control given")
    prepared_controls = [c for c in (prepare_control(c) for c in controls) if c != ""]
    if not prepared_controls:
        return _cannot("no usable --control given")
    if not list_path:
        return _cannot("no list (give --list)")
    try:
        entries, quotes, unsourced, sentences, sources, statements = \
            _read_list_and_sources(list_path)
        # Read before any file is checked, so a record that cannot be read prints nothing.
        unrecorded = (_unrecorded(list_path, entries, quotes, sources, statements)
                      if require_approval_record else [])
        # A withdrawn entry is not offered as the closest approved sentence (revision 12).
        withdrawn = (withdrawn_numbers(list_path, entries, quotes, sources, statements)
                     if require_approval_record else set())
    except ListError as exc:
        return _cannot(str(exc))
    approved = [(number, _words(prepared), printed_path(" ".join(sentences[number].split())))
                for number, status, prepared in entries
                if status == "approved" and number not in withdrawn]
    by_sentence, longest, most_stops = _match_index(entries)
    # application imports this module, so it is imported here, when a run needs it.
    from career_track_record.application import colon_hidden_refusal
    refused_heading = functools.partial(colon_hidden_refusal, entries)
    lines = []
    kinds = set()
    used = set()
    paired = False
    for position, path in enumerate(files, 1):
        if _is_the_list(path, list_path):
            kinds.add("DEAD")
            lines.append("DEAD  file #%d: is the list" % position)
            continue
        kind, out, used_here, paired_here = _check_file(
            path, by_sentence, longest, prepared_controls, most_stops, approved, refused_heading)
        kinds.add(kind)
        lines.extend(out)
        used |= used_here
        paired = paired or paired_here
    if paired:
        lines.append(_METHOD)
    stale = 0
    if stale_check and "DEAD" not in kinds:
        for number, status, _prepared in entries:
            if status == "approved" and number not in used:
                lines.append("stale entry #%d" % number)
                stale += 1
    if "DEAD" in kinds:
        code = 2
    elif "FAIL" in kinds or stale:
        code = 1
    else:
        code = 0
    # After the stale lines and before the quote lines; a DEAD file does not hide them.
    if unrecorded:
        lines.extend(unrecorded)
        code = max(code, 1)
    if check_sources:
        source_lines, least = _check_sources(list_path, entries, quotes, unsourced, statements,
                                             require_local_sources, source_root)
        lines.extend(source_lines)
        code = max(code, least)
    return barred.Result(code, True, text="".join(line + "\n" for line in lines))
