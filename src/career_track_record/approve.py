"""List proposed claims with the old text they quote, and record a yes or a no
(``track-record approve``).

The behaviour is stated in docs/specs/approve.md. A listing (``--proposals``) writes nothing. A proposal
with a statement is checked as revision 8 of the spec says. Any other
proposal is offered when its source is a file under the record folder's ``sources/`` folder, its
quote is found there, its sentence is not in the claims list and both are at least three words
long, or it is a title line of the source, which is offered at any length. The listing ends
with ``shown: H``, a hash of the two list files, the offered entries and the source lines
printed for them. Deciding (``--shown H --yes LIST --no LIST``) builds the listing again, goes
on only when H is unchanged, and appends to the claims list and to ``approvals.tsv``.
When the proposals file is an application's, a decision also adds one row to that application's
trail (approve.md revision 10).
Withdrawing (``--withdraw N``) appends to ``approvals.tsv`` only. Neither writes when the two
names lead to one file.

Unlike ``claims``, this output holds quotes, source paths and source text: it is the person's
screen for reviewing their own files (spec section 10).

A listing reads each file once, and parses, hashes, checks and shows those same bytes, so what
is shown is what ``shown:`` stands for even when a file is edited during the run. The
proposals file, the claims list and the sources must be inside the record folder, and are
opened so that a link put in their place after their path was checked is not followed to
another file. A decision reads the claims list once more just before it appends, and writes
nothing when the list is no longer the one that was listed.
"""

import bisect
import codecs
import collections
import contextlib
import datetime
import errno
import hashlib
import os
import re
import stat
import unicodedata

from career_track_record import (answers, application, approve_warnings, barred, build, claims,
                                 quote_check, record_check, statements, storage, tables, trail,
                                 write_guard)
from career_track_record.barred import printed_path

_UNREAD = "the list file cannot be read"
# A proposals file gets its own line, naming the option to check. _UNREAD stays for the claims
# list, which no option names here and which --withdraw reads with no proposals file at all.
# The owner signed this wording (spec sections 2 and 9): change it only with his signature.
_UNREAD_PROPOSALS = ("the proposals file cannot be read; check the path after --proposals, then "
                     "run the command again")
# The line before shown: when an entry is not offered, exactly as spec section 4 has it.
_FIX_AND_LIST = "For a line not offered, fix its entry in your proposals file and list again; " \
    "docs/guides/approve.md says what each reason means."
_NOT_A_SOURCE = "source is not a file under sources/"
_NOT_FOUND = "quote not found"
_LISTED = "already in the claims list"
# The refusals of revision 8, for an entry with a statement and for a quote from an answers file.
_ANSWERS_SOURCE = "source is under sources/answers/; put it on a statement line"
_OLD_LAYOUT = "your record folder cannot hold a statement yet; run track-record upgrade"
# upgrade does nothing on a folder at the current layout, so a claims.csv there that lacks a
# column gets the step to take by hand. The owner signed both wordings (spec revision 13).
_NEEDS_COLUMNS = ("your record folder cannot hold a statement yet; record/claims.csv needs the "
                  "columns own-statement and statement-file, so add whichever is missing after "
                  "its last column, blank in every row")
_NOT_AN_ANSWER = "statement file is not a file under sources/answers/"
_STATEMENT_NOT_FOUND = "statement not found"
_FIGURE_UNHELD = "a figure in the sentence is in neither the quote nor the statement"
_QUESTION = ("Are these your own words, or wording you confirmed? If the label on a statement is "
             "wrong, change it in your proposals file and list again; this command cannot tell "
             "who wrote the words.")
_CHANGED = "the proposals, your claims list or a source changed since they were shown; list " \
    "them again"
# The refusal for a --shown value that is not this listing (spec section 5): it was copied wrong,
# or the files changed since the listing.
_SHOWN_WRONG = "the --shown value does not match this listing: it was copied wrong, or the " \
    "proposals, your claims list or a source changed; list them again and copy the value on the " \
    "shown: line"
_NOTHING_CHANGED = "cannot write the record; nothing was changed"
# A saved answers file that is there and cannot be read stops a yes and a no alike.
_STANDING_UNREAD = ("record/standing-answers.csv cannot be read; check that it is a file you can "
                    "open, and run again")
_CHECK_FILES = "cannot write the record; check %s and %s"
# How a saved answer names a claim approve made: the source cell record/claims.csv#c<number>.
# The whole run of digits is taken; _usable_number decides what can be read.
_NAMED_CLAIM = re.compile(rb"record/claims\.csv#c([0-9]+)")
# The same name once a UTF-16 file (byte order mark first) is decoded. Trade-off: a UTF-16 file
# with no byte order mark is still searched as bytes and its names are missed. Revisit if a
# spreadsheet saves one that way.
_NAMED_CLAIM_TEXT = re.compile(r"record/claims\.csv#c([0-9]+)")


def _list_path(folder):
    """The claims list of the record folder: record/claims.csv in a folder with the storage
    layout, else claims-list.txt at its top."""
    return storage.claims_paths(folder)[0]


def _approvals_path(folder):
    return storage.claims_paths(folder)[1]


def _is_csv(path):
    return path.lower().endswith(".csv")


def _csv_rows_text(path, columns, rows):
    """CSV rows for appending to the table at ``path``, each in the order of the header that
    is there, with a blank in a column of the person's own. The header for ``columns`` comes
    first when the file is missing or empty. Refuses a table whose header cannot be read or
    has no column for a value, since the row would not read back."""
    try:
        empty = os.path.getsize(path) == 0
    except OSError:
        empty = True
    if empty:
        # A new table starts with the byte order mark that tables.data writes.
        return tables.BOM.decode("utf-8") + tables.text(columns, rows)
    if not os.path.isfile(path):
        # _write refuses a target that is not a regular file, before anything opens it.
        return "".join(tables.row_text(row) for row in rows)
    table = record_check.load_table(path, "csv")
    if table.reason is not None:
        raise _Refused(_NOTHING_CHANGED)
    header = [tables.unguard(cell).strip() for cell in table.header]
    if columns == claims.RECORD_COLUMNS:
        claims.check_repeated(header, columns, "approvals.csv")
    out = []
    for row in rows:
        values = dict(zip(columns, row))
        if any(value != "" and name not in header for name, value in values.items()):
            raise _Refused(_NOTHING_CHANGED)
        out.append(tables.row_text([values.get(name, "") for name in header]))
    return "".join(out)

# True where a file can be opened one folder at a time, each step refusing a link. Elsewhere
# (Windows) it is opened by path and the path is then asked again, which narrows the chance of
# a swap without ruling out one that is undone in between. Tests set this to False.
_DIR_FD = os.open in os.supports_dir_fd and hasattr(os, "O_NOFOLLOW")
# Failures to open that mean there is no plain file to read at the path: nothing, a link, or a
# special file. Any other failure is a file that is there and cannot be read.
_NO_FILE = (errno.ENOENT, errno.ENOTDIR, errno.ELOOP, errno.ENAMETOOLONG, errno.EINVAL,
            errno.ENXIO, errno.EOPNOTSUPP)

# statement: None, or (labelled statement, statement file).
_Offered = collections.namedtuple("_Offered", "prepared sentence source quote statement")
# text: the listing as printed; shown: H; offered: _Offered in offered-number order;
# listed: each prepared sentence of the claims list with its status; list_data: the bytes they
# came from, None when there was no list.
_Listed = collections.namedtuple("_Listed", "text shown offered listed list_data")


class _Refused(Exception):
    """The run cannot go ahead. The message is the reason on the ``cannot run:`` line."""


def run(*, proposals, folder):
    """The listing of ``proposals`` against the record folder ``folder``."""
    return _result(lambda: _listing(proposals, folder).text)


def decide(*, proposals, folder, shown, yes, no, environ, reason=None):
    """Record the decisions. ``shown`` is the --shown value and ``yes`` and ``no`` the lists of
    number strings, each None when its option was not given; ``reason`` is None or a list of
    (number string, text) pairs, one for each refused entry given a reason; ``environ`` is what
    the write guard reads the config with."""
    return _result(lambda: _decide(proposals, folder, shown, yes, no, environ, reason))


def withdraw(*, folder, number, environ):
    """Withdraw the approval of claims list entry ``number`` (a string of digits)."""
    return _result(lambda: _withdraw(folder, number, environ))


def _result(action):
    try:
        return barred.Result(0, True, text=action())
    except (_Refused, claims.ListError) as exc:
        return barred._cannot(str(exc))
    except Exception:
        return barred.internal_error(barred._cannot("internal error"))


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _below(path, root):
    """The names that lead from the folder ``root`` down to the resolved ``path``: empty when
    they are one, None when ``path`` is not inside. The file system is asked, as
    ``write_guard.inside`` asks it, so another spelling of ``root`` is still ``root``."""
    names = []
    here = path
    while True:
        try:
            if os.path.samefile(here, root):
                return names[::-1]
        except (OSError, ValueError):
            pass
        parent, name = os.path.split(here)
        if parent == here:
            return None
        names.append(name)
        here = parent


def _open_by_steps(root, names):
    """A descriptor for ``names`` under ``root``, following no link at any step, so that a
    folder or file replaced by a link since the path was checked fails to open. O_NONBLOCK
    keeps a pipe put there from holding the run."""
    folder_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    fd = os.open(root, folder_flags)
    try:
        for name in names[:-1]:
            deeper = os.open(name, folder_flags, dir_fd=fd)
            os.close(fd)
            fd = deeper
        return os.open(names[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
    finally:
        os.close(fd)


def _open_then_ask(path, under):
    """A descriptor for ``path``, kept only when ``path`` still resolves to a place inside
    ``under`` and that place is the file that was opened."""
    # Without O_BINARY, Windows would change line ends and so the bytes that are hashed.
    flags = os.O_RDONLY | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0)
    fd = os.open(path, flags)
    try:
        again = os.path.realpath(path)
        if not (write_guard.inside(again, under)
                and os.path.samestat(os.stat(again), os.fstat(fd))):
            raise OSError(errno.ELOOP, "moved since it was checked")
    except BaseException:
        os.close(fd)
        raise
    return fd


def _read_contained(folder, path, under):
    """The bytes of the regular file at the resolved ``path``, which the caller has found to
    be inside ``under``, itself the record folder ``folder`` or a folder in it. Raises OSError
    or ValueError."""
    if _DIR_FD:
        root = os.path.realpath(folder)
        names = _below(path, root)
        if not names or ".." in names:
            raise OSError(errno.ENOENT, "not a file below the record folder")
        fd = _open_by_steps(root, names)
    else:
        fd = _open_then_ask(path, under)
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise OSError(errno.ENOENT, "not a regular file")
        handle = os.fdopen(fd, "rb")
    except BaseException:
        os.close(fd)
        raise
    with handle:
        return handle.read()


def _rows(data):
    """(entry number, "entry", "quote" or "statement", fields) for each line of a list the reader
    has accepted, which is why nothing is checked again; lines are told apart as it tells them.

    ``claims._parse_list`` does not return everything that is needed here: it drops a note field
    and a third quote-line field.
    TODO(approve-fields): have the reader report these if its line rules ever change."""
    text = data.decode("utf-8")
    if text.startswith(chr(0xFEFF)):
        text = text[1:]
    entry = 0
    for line in claims._LINE_BREAK.split(text):
        stripped = line.strip()
        if stripped == "" or stripped[0] == "#":
            continue
        fields = line.split("\t")
        kind = fields[0].strip().lower()
        if kind not in ("quote", "statement"):
            kind = "entry"
            entry += 1
        yield entry, kind, fields


def _extra_fields(data):
    """(entries with a note field, entries whose quote line has a third field, entries whose
    statement line has a fourth field), as numbers."""
    noted = set()
    long_quotes = set()
    long_statements = set()
    for entry, kind, fields in _rows(data):
        if kind == "quote" and len(fields) > 2:
            long_quotes.add(entry)
        elif kind == "statement" and len(fields) > 3:
            long_statements.add(entry)
        elif kind == "entry" and len(fields) > 3:
            noted.add(entry)
    return noted, long_quotes, long_statements


def _read_proposals(folder, path):
    """(entries as (number, prepared sentence, sentence, source, quote, statement), the file's bytes),
    after the reader's refusals and then those of spec section 2, entry by entry."""
    try:
        data = _read_contained(folder, path, folder)
    except (OSError, ValueError):
        raise _Refused(_UNREAD_PROPOSALS)
    entries, quotes, _unsourced, sentences, sources, stated = claims._parse_list(
        data, proposals=True)
    noted, long_quotes, long_statements = _extra_fields(data)
    quoted = dict((number, quote) for number, _status, _source, quote in quotes)
    found = []
    for number, status, prepared in entries:
        if status != "proposed":
            raise _Refused("entry #%d is not proposed" % number)
        if number in noted:
            raise _Refused("entry #%d has a note field" % number)
        if number in long_quotes:
            raise _Refused("entry #%d has a quote line with a third field" % number)
        if number in long_statements:
            raise _Refused("entry #%d has a statement line with a fourth field" % number)
        if number not in quoted and (sources[number] != "" or number not in stated):
            raise _Refused("entry #%d has no %s"
                           % (number, "quote" if sources[number] != "" else "source"))
        found.append((number, prepared, sentences[number], sources[number],
                      quoted.get(number, ""), stated.get(number)))
    return found, data


def _list_bytes(folder):
    """The bytes of the claims list in the record folder ``folder``, or None when nothing is
    at its name. It is held to the rule of the other inputs, since its sentences are printed
    and appended to: the name leads to a regular file inside the record folder."""
    path = _list_path(folder)
    try:
        os.lstat(path)
    except FileNotFoundError:
        return None
    except OSError:
        raise _Refused(_UNREAD)
    try:
        resolved = os.path.realpath(path)
        if not write_guard.inside(resolved, folder):
            raise _Refused(_UNREAD)
        data = _read_contained(folder, resolved, folder)
    except (OSError, ValueError):
        raise _Refused(_UNREAD)
    return data


def _claims_list(folder):
    """Read the list once. Keep the original bytes for hashing and checking before append,
    since the text form leaves out claim ids and facts."""
    data = _list_bytes(folder)
    if data is None:
        return [], [], {}, {}, {}, None
    text = claims.csv_list_bytes(data) if _is_csv(_list_path(folder)) else data
    entries, quotes, _unsourced, sentences, sources, stated = claims._parse_list(text)
    return entries, quotes, sentences, sources, stated, data


def _next_claim_number(data):
    """Start above the largest c-number, leaving gaps alone. An old header without id
    stays as it is because approve only appends."""
    if data is None:
        return 1
    table = record_check.parse_table(data, "csv")
    header = [tables.unguard(cell).strip() for cell in table.header]
    if "id" not in header:
        return None
    index = header.index("id")
    largest = 0
    for _number, fields in table.whole:
        name = fields[index].strip()
        if name.startswith("c") and name[1:].isascii() and name[1:].isdigit():
            largest = max(largest, int(name[1:]))
    return largest + 1


def _usable_number(digits):
    """The number ``digits`` spells, or 0 when Python would raise on it or on the number after
    it, which is the next id: newer versions convert no more than 4,300 digits, older ones any
    number of them. Trade-off: an id that long is passed over, so it could be given again."""
    try:
        number = int(digits)
        str(number + 1)
    except ValueError:
        return 0
    return number


def _named_claim_number(folder):
    """The largest c-number that record/standing-answers.csv still names, else 0. A saved
    answer outlives a claim row the person deletes, so that number given again would let the
    answer pass as the new claim's. A UTF-16 file with a byte order mark is decoded and searched
    as text; any other file is searched as bytes, so a table too broken to read still counts. A
    file that is there and cannot be read, or a UTF-16 file that will not decode, refuses the
    run."""
    path = os.path.join(folder, answers.FILE_NAME)
    try:
        os.lstat(path)
    except FileNotFoundError:
        return 0
    except OSError:
        raise _Refused(_STANDING_UNREAD)
    try:
        # Asked before opening: a pipe at the name would hold the run.
        if not stat.S_ISREG(os.stat(path).st_mode):
            raise _Refused(_STANDING_UNREAD)
        with open(path, "rb") as handle:
            data = handle.read()
    except OSError:
        raise _Refused(_STANDING_UNREAD)
    if data[:2] in (codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE):
        # Zero bytes come between the letters of a UTF-16 name, so the bytes search cannot see
        # it; the decoded text can. The decoder reads the byte order mark either way round.
        try:
            text = data.decode("utf-16")
        except UnicodeDecodeError:
            raise _Refused(_STANDING_UNREAD)
        numbers = _NAMED_CLAIM_TEXT.findall(text)
    else:
        numbers = _NAMED_CLAIM.findall(data)
    return max((_usable_number(digits) for digits in numbers), default=0)


def _dots_leave(folder, source, root):
    """True when a ``..`` in ``source`` steps from inside ``root`` (the resolved ``sources/``)
    to outside it, even if a later part comes back. Links are followed as each part is met,
    so ``..`` means the parent of where the path really is."""
    here = os.path.realpath(folder)
    if os.altsep:
        source = source.replace(os.altsep, os.sep)
    for part in source.split(os.sep):
        if part == "..":
            was_inside = write_guard.inside(here, root)
            here = os.path.dirname(here)
            if was_inside and not write_guard.inside(here, root):
                return True
        elif part not in ("", "."):
            here = os.path.realpath(os.path.join(here, part))
    return False


def _source_path(folder, source, under="sources"):
    """Spec section 3, condition 1: (resolved source, resolved ``sources/``), or None. Nothing
    is opened: links are followed by name only, ``sources/`` must be a folder inside the
    record folder, and the source a regular file below it. A statement file is held to the
    same test with ``under`` ``sources/answers`` (revision 8)."""
    if os.path.isabs(source):
        return None
    try:
        root = os.path.realpath(os.path.join(folder, *under.split("/")))
        if not (write_guard.inside(root, folder) and os.path.isdir(root)):
            return None
        if _dots_leave(folder, source, root):
            return None
        path = os.path.join(folder, source)
        resolved = os.path.realpath(path)
        if not _below(resolved, root):
            return None
        # Asked of the path as written: resolving drops a trailing slash and a ``..`` after
        # a name that is not there.
        if not stat.S_ISREG(os.stat(path).st_mode):
            return None
        return resolved, root
    except (OSError, ValueError):
        return None


def _unreadable(reason):
    return "source unreadable (%s)" % reason


def _read_source(folder, source, snapshots):
    """(bytes, "") of a source, else (None, why it is not offered). ``snapshots`` holds what
    was read by resolved path, so that two entries citing one file see one version of it."""
    found = _source_path(folder, source)
    if found is None:
        return None, _NOT_A_SOURCE
    resolved, root = found
    if resolved not in snapshots:
        try:
            snapshots[resolved] = (_read_contained(folder, resolved, root), "")
        except OSError as error:
            snapshots[resolved] = (None, _NOT_A_SOURCE if error.errno in _NO_FILE
                                   else _unreadable("cannot read"))
    return snapshots[resolved]


def _shown_numbers(lines, runs):
    """For each run, the numbers of the lines shown for it: every non-blank line of the run,
    with the nearest non-blank line on each side of it (spec section 4)."""
    filled = [number for number, line in enumerate(lines, 1) if line.strip() != ""]
    shown = []
    for first, last in runs:
        low = bisect.bisect_left(filled, first)
        high = bisect.bisect_right(filled, last)
        shown.append(filled[max(low - 1, 0):high + 1])
    return shown


def _source_lines(lines, shown):
    """The ``line`` lines for what is shown of each run, each line once and in file order."""
    return ["    line %d: %s" % (number, printed_path(lines[number - 1].replace("\f", "")))
            for number in sorted(set().union(*shown))]


def _lines_of(wanted, path, data):
    """(the file's lines, the numbers shown for each run that holds ``wanted``, the rest of what
    ``quote_check.matches`` found) or (None, why the lines cannot be shown)."""
    found, reason = quote_check.matches(wanted, path, data=data)
    if found is None:
        return None, reason
    text_lines, folded, where, spans = found
    if not spans:
        return None, ""
    shown = _shown_numbers(text_lines, [(where[start], where[end - 1]) for start, end in spans])
    return (text_lines, folded, where, spans, shown), ""


def _is_title(prepared, quoted, source, data):
    """A title line is offered at any length (spec section 3). The quote must be the sentence
    itself, so that the person says yes to the title and nothing else."""
    return quoted == prepared and application.source_holds_title(prepared, source, data=data)


def _quoted_from_answers(folder, source):
    """Whether ``source`` is a file under ``sources/`` that is under ``sources/answers/``. Asked
    before the file is opened."""
    found = _source_path(folder, source)
    return found is not None and statements.is_answers(found[0], folder)


def _no_statement_yet(folder):
    """Why the record folder cannot hold a statement yet (revision 8), in the words to print,
    or None when it can. An older layout.txt is asked first: upgrade adds the columns there."""
    try:
        version = storage.layout_version(folder)
    except storage.StorageError as exc:
        raise _Refused(str(exc))
    if version is not None and version < storage.LAYOUT_VERSION:
        return _OLD_LAYOUT
    path = _list_path(folder)
    if _is_csv(path) and os.path.isfile(path):
        table = record_check.load_table(path, "csv")
        header = [] if table.reason is not None else [tables.unguard(cell).strip()
                                                      for cell in table.header]
        if not all(column in header for column in claims.STATEMENT_COLUMNS):
            return _NEEDS_COLUMNS
    return None


def _refused_heading(folder, listed, sentence, snapshots):
    """Whether ``sentence`` is a "##" heading that you refused without its final colon. The
    sentence alone does not say it is a heading, so the files under sources/ are asked, and only
    when reading it as one would refuse it."""
    line = build.SourceLine(0, "section", sentence)
    if not (application.is_colon_heading(line) and application.refused_whole(listed, line)):
        return False
    prepared = claims.prepare(sentence)
    for name, _full in application._source_files(folder):
        data = _read_source(folder, name, snapshots)[0]
        if data is not None and application.source_holds_heading(prepared, name, data):
            return True
    return False


def _offer(folder, listed, prepared, sentence, source, quote, statement, snapshots):
    """((the lines of the block after ``sentence:``/``quote:``, the warnings, how many of the lines
    stand before the warnings), "") for an offered entry, else (None, why it is not). The
    conditions run in the spec's order, and none after the first that fails."""
    if source and _quoted_from_answers(folder, source):
        return None, _ANSWERS_SOURCE
    data = None
    if source:
        data, reason = _read_source(folder, source, snapshots)
        if data is None:
            return None, reason
        status, reason = quote_check.check_quote(quote, source, data=data)
        if status == quote_check.NOT_FOUND:
            return None, _NOT_FOUND
        if status != quote_check.FOUND:
            return None, _unreadable(reason)
    quoted = claims.prepare(quote)
    if statement and source and len(quoted.split()) < 3 \
            and not _is_title(prepared, quoted, source, data):
        return None, "quote fewer than three words"
    # A refused heading is in the list without its final colon, and is refused all the same.
    if prepared in listed or _refused_heading(folder, listed, sentence, snapshots):
        return None, _LISTED
    if statement:
        return _offer_statement(folder, prepared, sentence, source, quote, statement, data,
                                snapshots)
    short = ("fewer than three words" if len(prepared.split()) < 3 else
             "quote fewer than three words" if len(quoted.split()) < 3 else None)
    if short and not _is_title(prepared, quoted, source, data):
        return None, short
    found, reason = _lines_of(quote, source, data)
    if found is None:
        return None, _unreadable(reason) if reason else _NOT_FOUND
    lines = _source_lines(found[0], found[4])
    return (lines, _quote_warnings(sentence, found), len(lines)), ""


def _read_statement(folder, name, snapshots):
    """(bytes, "") of a statement file, else (None, why the entry is not offered)."""
    found = _source_path(folder, name, under=statements.ANSWERS)
    if found is None:
        return None, _NOT_AN_ANSWER
    resolved, root = found
    key = ("statement", resolved)
    if key not in snapshots:
        try:
            snapshots[key] = (_read_contained(folder, resolved, root), "")
        except OSError as error:
            snapshots[key] = (None, _NOT_AN_ANSWER if error.errno in _NO_FILE
                              else "statement file unreadable (cannot read)")
    return snapshots[key]


def _quote_warnings(sentence, found):
    """The warning lines for ``sentence``, given what ``_lines_of`` found for its quote."""
    text_lines, folded, where, spans, shown = found
    return approve_warnings.warnings(
        sentence, text_lines, folded, where, spans, [(n[0], n[-1]) for n in shown])


def _offer_statement(folder, prepared, sentence, source, quote, statement, data, snapshots):
    """``_offer`` from the layout check on, for an entry with a statement. With a quote it gets the
    warning lines of the quote's source sentence; the statement is not compared."""
    refused = _no_statement_yet(folder)
    if refused is not None:
        return None, refused
    labelled, name = statement
    label, words = claims.split_label(labelled)
    if label is None:
        return None, statements.NO_LABEL
    held, reason = _read_statement(folder, name, snapshots)
    if held is None:
        return None, reason
    status, reason = quote_check.check_quote(words, name, data=held)
    if status == quote_check.NOT_FOUND:
        return None, _STATEMENT_NOT_FOUND
    if status != quote_check.FOUND:
        return None, "statement file unreadable (%s)" % reason
    stated = claims.prepare(words)
    text = quote_check._source_text(name, held)[0]
    whole = stated == prepared and statements.whole_line(prepared, text)
    quoted = claims.prepare(quote)
    if not whole:
        if len(prepared.split()) < 3 and not (
                source and _is_title(prepared, quoted, source, data)):
            return None, "fewer than three words"
        if len(stated.split()) < 3:
            return None, "statement fewer than three words"
    figures = statements.figures(prepared)
    if statements.unheld(figures, [quoted, stated]):
        return None, _FIGURE_UNHELD
    lines = []
    warnings = []
    if source:
        found, reason = _lines_of(quote, source, data)
        if found is None:
            return None, _unreadable(reason) if reason else _NOT_FOUND
        lines.extend(_source_lines(found[0], found[4]))
        warnings = _quote_warnings(sentence, found)
    before_warnings = len(lines)
    found, reason = _lines_of(words, name, held)
    if found is None:
        return None, "statement file unreadable (%s)" % reason if reason \
            else _STATEMENT_NOT_FOUND
    lines.append("    %s, %s: %s" % (label, "beside the document" if source else "no document",
                                     printed_path(words)))
    lines.append("    statement file: %s" % printed_path(name))
    lines.extend("    statement " + line.lstrip() for line in _source_lines(found[0], found[4]))
    alone = statements.unheld(figures, [quoted])
    if alone:
        lines.append("    figures on your word alone: %s" % printed_path(", ".join(alone)))
    neither = statements.in_neither(prepared, figures, [quoted, stated])
    if neither:
        lines.append("    in neither: %s" % printed_path(", ".join(neither)))
    if stated == prepared and not source:
        lines.append("    nothing else backs this line: the statement is the sentence itself")
    return (lines, warnings, before_warnings), ""


def _refusal_notes(list_path, list_data, claim_entries):
    """{prepared sentence: note} for each refused entry of a CSV claims list that has a note.
    The note is the person's own reason, shown back when the sentence comes again; it is
    written to no file but the claims list. The note is part of the list's bytes, so editing
    it changes the shown value like any other edit to the list.

    ``list_path`` is the list the caller read, not the record folder's own list: change-page
    may be given a CSV list from another place, and its notes must show whatever folder it
    came from. Whether it is a CSV is asked of that path."""
    if list_data is None or not _is_csv(list_path):
        return {}
    refused = set(prepared for _number, status, prepared in claim_entries if status == "refused")
    notes = {}
    for row in claims._csv_cells(list_data, claims.LAYOUT_COLUMNS, "claims.csv"):
        # A row is matched the way claims reads it: its status without case or spaces, and its
        # sentence prepared. A blank row or a row marked as a comment is no entry, so it never
        # matches, and rows are not paired with entries by position.
        if row["status"].strip().lower() != "refused" or row["note"] == "":
            continue
        prepared = claims.prepare(row["sentence"])
        if prepared in refused:
            notes[prepared] = row["note"]
    return notes


def _listing(proposals, folder):
    """The _Listed for ``proposals``: what a listing prints and what a decision is made on."""
    resolved = os.path.realpath(proposals)
    if not write_guard.inside(resolved, folder):
        raise _Refused("the proposals file is not inside the record folder")
    entries, data = _read_proposals(folder, resolved)
    claim_entries, _quotes, _sentences, _sources, _stated, list_data = _claims_list(folder)
    listed = dict((prepared, status) for _number, status, prepared in claim_entries)
    reasons = _refusal_notes(_list_path(folder), list_data, claim_entries)
    out = []
    refused = []
    hashed = ["%s %s" % (_sha(data), "none" if list_data is None else _sha(list_data))]
    offered = []
    snapshots = {}
    stated = False
    for number, prepared, sentence, source, quote, statement in entries:
        found, reason = _offer(folder, listed, prepared, sentence, source, quote, statement,
                               snapshots)
        if found is None:
            refused.append("not offered, proposal entry #%d: %s" % (number, reason))
            # The your-reason line itself is not hashed. The note is a cell of the claims list,
            # which is hashed, so editing a note changes shown like any other list edit.
            if reason == _LISTED:
                # A refused heading's note is on the words without the final colon.
                key = prepared if prepared in listed else claims.prepare(
                    application.heading_refusal_text(build.SourceLine(0, "section", sentence)))
                if key in reasons:
                    refused.append("    your reason: %s" % printed_path(reasons[key]))
            continue
        offered.append(_Offered(prepared, sentence, source, quote, statement))
        stated = stated or statement is not None
        out.append("offered #%d" % len(offered))
        out.append("    sentence: %s" % printed_path(sentence))
        if source:
            out.append("    source: %s" % printed_path(source))
            out.append("    quote: %s" % printed_path(quote))
        lines, warnings, before_warnings = found
        out.extend(lines[:before_warnings])
        # Not part of the hash below: a warning changes nothing else (spec R6.1).
        out.extend("    warning: %s" % warning for warning in warnings)
        out.extend(lines[before_warnings:])
        context = _sha("".join(line + "\n" for line in lines).encode("utf-8"))
        key = claims.record_key(prepared, source, quote, statement)
        hashed.append("%d %s %s" % (len(offered), key, context))
    out.extend(refused)
    if refused:
        out.append(_FIX_AND_LIST)
    if stated:
        out.append(_QUESTION)
    shown = _sha("".join(line + "\n" for line in hashed).encode("utf-8"))
    out.append("shown: %s" % shown)
    return _Listed("".join(line + "\n" for line in out), shown, offered, listed, list_data)


def _application_of(folder, proposals):
    """The application folder ``proposals`` lies directly in, links followed: a folder that is
    itself directly under the record folder's applications/. Else None."""
    app = os.path.dirname(os.path.realpath(proposals))
    try:
        if os.path.samefile(os.path.dirname(app), os.path.join(folder, "applications")):
            return app
    except OSError:
        pass
    return None


def _trail_row(folder, proposals, approved, refused):
    """The trail row for a decision already written, for an application's proposals file. It
    never fails the run. The row holds entry numbers and the file's name, no sentence."""
    app = _application_of(folder, proposals)
    if app is None:
        return
    said = tuple(", ".join(str(number) for number in numbers) or "none"
                 for numbers in (approved, refused))
    trail.record_after(app, kind="approval",
                       what="approve recorded claims list entries: approved %s; refused %s" % said,
                       evidence=os.path.basename(os.path.realpath(proposals)))


def _reason_notes(reason, no, list_path):
    """{number string: text} for the --reason pairs, after spec R11.1's checks, in the order
    given. The text goes only into the note cell of its refused row, so it needs the CSV."""
    notes = {}
    for number, text in reason or []:
        shown_number = printed_path(number)
        if number not in (no or []):
            raise _Refused("--reason %s: %s is not in --no; add it to --no or drop the reason"
                           % (shown_number, shown_number))
        if number in notes:
            raise _Refused("--reason %s is given twice; give it once" % shown_number)
        if text.strip() == "" or any(unicodedata.category(ch)[0] == "C"
                                     or unicodedata.category(ch) in ("Zl", "Zp")
                                     for ch in text):
            raise _Refused("--reason %s: the reason must be one line of text" % shown_number)
        notes[number] = text
    if notes and not _is_csv(list_path):
        raise _Refused("a reason needs record/claims.csv; run track-record upgrade --yes and "
                       "list the proposals again, or leave the reason out")
    return notes


def _decide(proposals, folder, shown, yes, no, environ, reason=None):
    listing = _listing(proposals, folder)
    # The order of these refusals is spec section 5's.
    if shown is None:
        raise _Refused("--shown is required with --yes or --no; list the proposals, then run "
                       "the command again with --shown and the value the listing ends with")
    if yes is None and no is None:
        raise _Refused("give --yes or --no with --shown")
    if shown != listing.shown:
        raise _Refused(_SHOWN_WRONG)
    numbers = (yes or []) + (no or [])
    # Compared as strings: no number typed by the person is ever converted.
    offered = dict((str(n), n) for n in range(1, len(listing.offered) + 1))
    for number in numbers:
        if number not in offered:
            raise _Refused("%s is not an offered entry" % number)
    for place, number in enumerate(numbers):
        if number in numbers[:place]:
            raise _Refused("%s is given twice" % number)
    list_path = _list_path(folder)
    notes = _reason_notes(reason, no, list_path)
    approvals_path = _approvals_path(folder)
    today = datetime.date.today().isoformat()
    claim_lines = []
    rows = []
    claim_cells = []
    next_id = _next_claim_number(listing.list_data) if _is_csv(list_path) else None
    if next_id is not None:
        next_id = max(next_id, _named_claim_number(folder) + 1)
    row_cells = []
    out = []
    numbers_by_decision = {"approved": [], "refused": []}
    # The reader refuses a sentence listed twice, so the set holds one item for each entry.
    entry = len(listing.listed)
    # Spec section 5: the sources/ rule and the quote are asked again just before writing, so
    # the sources are read afresh here and not taken from the listing's reads.
    again = {}
    for number in sorted(offered[n] for n in numbers):
        item = listing.offered[number - 1]
        if _offer(folder, listing.listed, item.prepared, item.sentence, item.source,
                  item.quote, item.statement, again)[0] is None:
            raise _Refused(_CHANGED)
        claim_id = "" if next_id is None else "c%d" % (next_id + len(claim_cells))
        labelled, name = item.statement or ("", "")
        on = ""
        if str(number) in (yes or []):
            decision = "approved"
            line = "approved\t%s" % item.sentence
            if item.source:
                line += "\t%s\nquote\t%s" % (item.source, item.quote)
            if item.statement:
                line += "\nstatement\t%s\t%s" % (labelled, name)
                label = claims.split_label(labelled)[0]
                on = (", with %s beside the document" if item.source
                      else ", on %s, no document") % label
            claim_lines.append(line + "\n")
            claim_cells.append(["approved", item.sentence, item.source, item.quote, "", claim_id,
                                "", labelled, name])
        else:
            decision = "refused"
            claim_lines.append("refused\t%s\n" % item.sentence)
            claim_cells.append(["refused", item.sentence, "", "", notes.get(str(number), ""),
                                claim_id, "", "", ""])
        key = claims.record_key(item.prepared, item.source, item.quote, item.statement)
        rows.append("%s\t%s\t%s\t%s\n" % (today, decision, key, shown))
        row_cells.append([today, decision, key, shown])
        entry += 1
        numbers_by_decision[decision].append(entry)
        out.append("%s, offered #%d, now entry #%d in your claims list%s\n"
                   % (decision, number, entry, on))

    def list_unchanged():
        # The duplicate check and the entry numbers above stand on the listed bytes; a
        # sentence added twice would make the whole list unusable.
        if _list_bytes(folder) != listing.list_data:
            raise _Refused(_CHANGED)

    with _turn(folder):
        # Built under the lock: a table gets its header row when it is missing, and a
        # withdrawal that had the lock first may just have made approvals.csv.
        if _is_csv(list_path):
            list_text = _csv_rows_text(list_path, claims.LAYOUT_COLUMNS, claim_cells)
            record_text = _csv_rows_text(approvals_path, claims.RECORD_COLUMNS, row_cells)
        else:
            list_text, record_text = "".join(claim_lines), "".join(rows)
        _write(folder, [(list_path, list_text), (approvals_path, record_text)],
               environ, list_unchanged)
    _trail_row(folder, proposals, numbers_by_decision["approved"],
               numbers_by_decision["refused"])
    return "".join(out)


def _turn(folder):
    """The lock of the folder that holds the claims list, which record --ingest and upgrade
    from layout 1 hold too, so their writes and approve's take turns (storage spec 5.1). A
    folder that is not there is not made."""
    directory = os.path.dirname(os.path.abspath(_list_path(folder)))
    if not os.path.isdir(directory):
        return contextlib.nullcontext()
    return storage.locked(directory)


def _withdraw(folder, number, environ):
    with _turn(folder):
        return _withdraw_in_turn(folder, number, environ)


def _withdraw_in_turn(folder, number, environ):
    entries, quotes, sentences, sources, stated, _data = _claims_list(folder)
    found = [(n, prepared) for n, status, prepared in entries
             if str(n) == number and status == "approved"]
    if not found:
        raise _Refused("entry #%s is not an approved entry" % number)
    entry, prepared = found[0]
    source = sources[entry]
    quote = dict((n, text) for n, _status, _source, text in quotes).get(entry, "")
    today = datetime.date.today().isoformat()
    keys = [claims.record_key(prepared, source, quote, stated.get(entry))]
    if entry in stated:
        # A second row under the three-value key, which an older version looks for.
        keys.append(claims.record_key(prepared, source, quote))
    cells = [[today, "withdrawn", key, "none"] for key in keys]
    approvals_path = _approvals_path(folder)
    if _is_csv(approvals_path):
        row = _csv_rows_text(approvals_path, claims.RECORD_COLUMNS, cells)
    else:
        row = "".join("\t".join(one) + "\n" for one in cells)
    _write(folder, [(approvals_path, row)], environ)
    return ("withdrawn, claims list entry #%d: %s\n"
            "still in your claims list; claims fails it only with --require-approval-record\n"
            % (entry, printed_path(sentences[entry])))


def _one_file(first, second):
    """True when the two paths lead to one file, made or still to be made."""
    try:
        if os.path.samefile(first, second):
            return True
    except (OSError, ValueError):
        pass
    # A link may lead to a file not made yet, where there is nothing to ask the file system
    # about. Case and Unicode form are ignored, as macOS and Windows ignore them.
    # TODO(one-file-case): where they count, this also refuses two files that differ only so.
    one, other = [unicodedata.normalize("NFC", os.path.realpath(path)).casefold()
                  for path in (first, second)]
    return one == other


def _write(folder, targets, environ, check=None):
    """Append each text of ``targets``, (path, text) pairs, in order, or change nothing.
    ``check`` is called just before the first append and raises to stop the write."""
    try:
        write_guard.recheck([path for path, _text in targets], environ)
    except write_guard.Refusal as refusal:
        # Spec section 9 gives approve one form of refusal, "cannot run:" and exit 2; the
        # guard's own line may start "refused:" with exit 1.
        line = refusal.line
        for start in ("cannot run: ", "refused: "):
            if line.startswith(start):
                line = line[len(start):]
        raise _Refused(line)
    # Appending to one file twice would damage it, and restoring it would damage it further.
    if _one_file(_list_path(folder), _approvals_path(folder)):
        raise _Refused(_NOTHING_CHANGED)
    before = []
    try:
        for path, text in targets:
            # The resolved path, so that a restore removes the file a run made, not a link.
            path = os.path.realpath(path)
            size = _size(path)
            data = text.encode("utf-8")
            if check is not None and not before:
                check()
            before.append((path, size))
            _append(path, data)
    except OSError:
        raise _Refused(_NOTHING_CHANGED if _restore(before) else _CHECK_FILES % (
            os.path.basename(_list_path(folder)), os.path.basename(_approvals_path(folder))))


def _size(path):
    """The length of the file at ``path``, or None when nothing is there. Anything that is not
    a regular file raises OSError before it can be opened or removed."""
    try:
        status = os.stat(path)
    except FileNotFoundError:
        return None
    if not stat.S_ISREG(status.st_mode):
        raise OSError("not a regular file")
    return status.st_size


def _append(path, data):
    """Add ``data`` after what the file holds, with a line feed first when it does not end in
    one. The file is created when missing."""
    with open(path, "a+b") as handle:
        handle.seek(0, os.SEEK_END)
        if handle.tell():
            handle.seek(-1, os.SEEK_END)
            if handle.read(1) != b"\n":
                data = b"\n" + data
        handle.write(data)


def _restore(before):
    """Put each (path, earlier length or None) back; True when every one is as it was."""
    whole = True
    for path, size in before:
        try:
            if size is None:
                if os.path.lexists(path):
                    os.remove(path)
            elif os.stat(path).st_size != size:
                os.truncate(path, size)
        except OSError:
            whole = False
    return whole
