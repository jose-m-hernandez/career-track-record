"""List proposed claims with the old text they quote, and record a yes or a no
(``track-record approve``).

The behaviour is stated in docs/specs/approve.md. A listing (``--proposals``) writes nothing. A
proposal is offered when its source is a file under the record folder's ``sources/`` folder, its
quote is found there, its sentence is not in the claims list and both are at least three words
long, or it is a title line of the source, which is offered at any length. The listing ends
with ``shown: H``, a hash of the two list files, the offered entries and the source lines
printed for them. Deciding (``--shown H --yes LIST --no LIST``) builds the listing again, goes
on only when H is unchanged, and appends to the claims list and to ``approvals.tsv``.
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
import collections
import datetime
import errno
import hashlib
import os
import stat
import unicodedata

from career_track_record import (application, barred, claims, quote_check, record_check, storage,
                                 tables, write_guard)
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
_CHANGED = "the proposals, your claims list or a source changed since they were shown; list " \
    "them again"
# The refusal for a --shown value that is not this listing (spec section 5): it was copied wrong,
# or the files changed since the listing.
_SHOWN_WRONG = "the --shown value does not match this listing: it was copied wrong, or the " \
    "proposals, your claims list or a source changed; list them again and copy the value on the " \
    "shown: line"
_NOTHING_CHANGED = "cannot write the record; nothing was changed"
_CHECK_FILES = "cannot write the record; check %s and %s"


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

_Offered = collections.namedtuple("_Offered", "prepared sentence source quote")
# text: the listing as printed; shown: H; offered: _Offered in offered-number order;
# listed: the prepared sentences of the claims list; list_data: the bytes they came from,
# None when there was no list.
_Listed = collections.namedtuple("_Listed", "text shown offered listed list_data")


class _Refused(Exception):
    """The run cannot go ahead. The message is the reason on the ``cannot run:`` line."""


def run(*, proposals, folder):
    """The listing of ``proposals`` against the record folder ``folder``."""
    return _result(lambda: _listing(proposals, folder).text)


def decide(*, proposals, folder, shown, yes, no, environ):
    """Record the decisions. ``shown`` is the --shown value and ``yes`` and ``no`` the lists of
    number strings, each None when its option was not given; ``environ`` is what the write
    guard reads the config with."""
    return _result(lambda: _decide(proposals, folder, shown, yes, no, environ))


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
    """(entry number, whether it is a quote line, fields) for each line of a list the reader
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
        is_quote = fields[0].strip().lower() == "quote"
        if not is_quote:
            entry += 1
        yield entry, is_quote, fields


def _extra_fields(data):
    """(entries with a note field, entries whose quote line has a third field), as numbers."""
    noted = set()
    long_quotes = set()
    for entry, is_quote, fields in _rows(data):
        if is_quote and len(fields) > 2:
            long_quotes.add(entry)
        elif not is_quote and len(fields) > 3:
            noted.add(entry)
    return noted, long_quotes


def _read_proposals(folder, path):
    """(entries as (number, prepared sentence, sentence, source, quote), the file's bytes),
    after the reader's refusals and then those of spec section 2, entry by entry."""
    try:
        data = _read_contained(folder, path, folder)
    except (OSError, ValueError):
        raise _Refused(_UNREAD_PROPOSALS)
    entries, quotes, unsourced, sentences = claims._parse_list(data)[:4]
    noted, long_quotes = _extra_fields(data)
    quoted = dict((number, (source, quote)) for number, _status, source, quote in quotes)
    no_source = set(number for number, _status, _line in unsourced)
    found = []
    for number, status, prepared in entries:
        if status != "proposed":
            raise _Refused("entry #%d is not proposed" % number)
        if number in noted:
            raise _Refused("entry #%d has a note field" % number)
        if number in long_quotes:
            raise _Refused("entry #%d has a quote line with a third field" % number)
        if number not in quoted:
            raise _Refused("entry #%d has no %s"
                           % (number, "source" if number in no_source else "quote"))
        found.append((number, prepared, sentences[number]) + quoted[number])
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
        return [], [], {}, {}, None
    text = claims.csv_list_bytes(data) if _is_csv(_list_path(folder)) else data
    entries, quotes, _unsourced, sentences, sources = claims._parse_list(text)
    return entries, quotes, sentences, sources, data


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


def _source_path(folder, source):
    """Spec section 3, condition 1: (resolved source, resolved ``sources/``), or None. Nothing
    is opened: links are followed by name only, ``sources/`` must be a folder inside the
    record folder, and the source a regular file below it."""
    if os.path.isabs(source):
        return None
    try:
        root = os.path.realpath(os.path.join(folder, "sources"))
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


def _source_lines(lines, runs):
    """The ``line`` lines for the runs: every non-blank line of each run, with the nearest
    non-blank line on each side of it, each line once and in file order (spec section 4)."""
    filled = [number for number, line in enumerate(lines, 1) if line.strip() != ""]
    shown = set()
    for first, last in runs:
        low = bisect.bisect_left(filled, first)
        high = bisect.bisect_right(filled, last)
        shown.update(filled[max(low - 1, 0):high + 1])
    return ["    line %d: %s" % (number, printed_path(lines[number - 1].replace("\f", "")))
            for number in sorted(shown)]


def _offer(folder, listed, prepared, source, quote, snapshots):
    """(the source lines to show, "") for an offered entry, else (None, why it is not). The
    conditions run in the spec's order, and none after the first that fails."""
    data, reason = _read_source(folder, source, snapshots)
    if data is None:
        return None, reason
    status, reason = quote_check.check_quote(quote, source, data=data)
    if status == quote_check.NOT_FOUND:
        return None, _NOT_FOUND
    if status != quote_check.FOUND:
        return None, _unreadable(reason)
    if prepared in listed:
        return None, "already in the claims list"
    quoted = claims.prepare(quote)
    short = ("fewer than three words" if len(prepared.split()) < 3 else
             "quote fewer than three words" if len(quoted.split()) < 3 else None)
    # A title line is offered at any length (spec section 3). The quote must be the sentence
    # itself, so that the person says yes to the title and nothing else.
    if short and not (quoted == prepared
                      and application.source_holds_title(prepared, source, data=data)):
        return None, short
    found, reason = quote_check.places(quote, source, data=data)
    if found is None:
        return None, _unreadable(reason)
    if not found[1]:
        return None, _NOT_FOUND
    return _source_lines(*found), ""


def _listing(proposals, folder):
    """The _Listed for ``proposals``: what a listing prints and what a decision is made on."""
    resolved = os.path.realpath(proposals)
    if not write_guard.inside(resolved, folder):
        raise _Refused("the proposals file is not inside the record folder")
    entries, data = _read_proposals(folder, resolved)
    claim_entries, _quotes, _sentences, _sources, list_data = _claims_list(folder)
    listed = set(prepared for _number, _status, prepared in claim_entries)
    out = []
    refused = []
    hashed = ["%s %s" % (_sha(data), "none" if list_data is None else _sha(list_data))]
    offered = []
    snapshots = {}
    for number, prepared, sentence, source, quote in entries:
        lines, reason = _offer(folder, listed, prepared, source, quote, snapshots)
        if lines is None:
            refused.append("not offered, proposal entry #%d: %s" % (number, reason))
            continue
        offered.append(_Offered(prepared, sentence, source, quote))
        out.append("offered #%d" % len(offered))
        out.append("    sentence: %s" % printed_path(sentence))
        out.append("    source: %s" % printed_path(source))
        out.append("    quote: %s" % printed_path(quote))
        out.extend(lines)
        context = _sha("".join(line + "\n" for line in lines).encode("utf-8"))
        hashed.append("%d %s %s" % (len(offered), claims.record_key(prepared, source, quote),
                                    context))
    out.extend(refused)
    if refused:
        out.append(_FIX_AND_LIST)
    shown = _sha("".join(line + "\n" for line in hashed).encode("utf-8"))
    out.append("shown: %s" % shown)
    return _Listed("".join(line + "\n" for line in out), shown, offered, listed, list_data)


def _decide(proposals, folder, shown, yes, no, environ):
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
    approvals_path = _approvals_path(folder)
    today = datetime.date.today().isoformat()
    claim_lines = []
    rows = []
    claim_cells = []
    next_id = _next_claim_number(listing.list_data) if _is_csv(list_path) else None
    row_cells = []
    out = []
    # The reader refuses a sentence listed twice, so the set holds one item for each entry.
    entry = len(listing.listed)
    # Spec section 5: the sources/ rule and the quote are asked again just before writing, so
    # the sources are read afresh here and not taken from the listing's reads.
    again = {}
    for number in sorted(offered[n] for n in numbers):
        item = listing.offered[number - 1]
        if _offer(folder, listing.listed, item.prepared, item.source, item.quote,
                  again)[0] is None:
            raise _Refused(_CHANGED)
        claim_id = "" if next_id is None else "c%d" % (next_id + len(claim_cells))
        if str(number) in (yes or []):
            decision = "approved"
            claim_lines.append("approved\t%s\t%s\nquote\t%s\n"
                               % (item.sentence, item.source, item.quote))
            claim_cells.append(["approved", item.sentence, item.source, item.quote, "", claim_id, ""])
        else:
            decision = "refused"
            claim_lines.append("refused\t%s\n" % item.sentence)
            claim_cells.append(["refused", item.sentence, "", "", "", claim_id, ""])
        key = claims.record_key(item.prepared, item.source, item.quote)
        rows.append("%s\t%s\t%s\t%s\n" % (today, decision, key, shown))
        row_cells.append([today, decision, key, shown])
        entry += 1
        out.append("%s, offered #%d, now entry #%d in your claims list\n"
                   % (decision, number, entry))

    def list_unchanged():
        # The duplicate check and the entry numbers above stand on the listed bytes; a
        # sentence added twice would make the whole list unusable.
        if _list_bytes(folder) != listing.list_data:
            raise _Refused(_CHANGED)

    if _is_csv(list_path):
        list_text = _csv_rows_text(list_path, claims.LIST_COLUMNS, claim_cells)
        record_text = _csv_rows_text(approvals_path, claims.RECORD_COLUMNS, row_cells)
    else:
        list_text, record_text = "".join(claim_lines), "".join(rows)
    _write(folder, [(list_path, list_text), (approvals_path, record_text)],
           environ, list_unchanged)
    return "".join(out)


def _withdraw(folder, number, environ):
    entries, quotes, sentences, sources, _data = _claims_list(folder)
    found = [(n, prepared) for n, status, prepared in entries
             if str(n) == number and status == "approved"]
    if not found:
        raise _Refused("entry #%s is not an approved entry" % number)
    entry, prepared = found[0]
    source = sources[entry]
    quote = dict((n, text) for n, _status, _source, text in quotes).get(entry, "")
    cells = [datetime.date.today().isoformat(), "withdrawn",
             claims.record_key(prepared, source, quote), "none"]
    approvals_path = _approvals_path(folder)
    if _is_csv(approvals_path):
        row = _csv_rows_text(approvals_path, claims.RECORD_COLUMNS, [cells])
    else:
        row = "\t".join(cells) + "\n"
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
