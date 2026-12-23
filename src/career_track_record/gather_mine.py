"""Files that hold your names and addresses: ``track-record gather mine``.

The behaviour is stated in docs/guides/gather.md. In short: it reads the list ``gather
inventory`` wrote, opens only the files that list shows as hashed and that are still safe to
open, and says which of them hold which declared item, named by its key and position. It
prints no item, control phrase or file text, and writes nothing. A candidate is not a finding
of authorship: a file that names you may be somebody else's.
"""

import csv
import errno
import hashlib
import os
import re
import stat

from career_track_record import (absence, barred, gather_inventory, record_check, tables,
                                 write_guard)

# Openings of files that are not text this command can search: a zip (which .docx, .xlsx and
# .pptx are), a gzip, and a PDF not named .pdf. A NUL byte says the same of other formats.
# Without this the bytes would decode to noise and the file would count as searched.
_NOT_TEXT = (b"PK\x03\x04", b"\x1f\x8b", b"%PDF")
# What barred.printed_path and the list's backslashreplace write, and nothing else.
_ESCAPE = r"\\(\\|n|r|t|x[0-9a-f]{2}|u[0-9a-f]{4}|U[0-9a-f]{8})"
_ESCAPED_PATH = re.compile(r"(?:[^\\]|" + _ESCAPE + r")*\Z")
_PLAIN = {"\\": "\\", "n": "\n", "r": "\r", "t": "\t"}
_BUCKET_NAMES = tuple(bucket for bucket, _name in gather_inventory._BUCKETS)
# (where a row of the list ends up, as standard output counts it)
_TERMS = (("searched", "searched"), ("unsearched", "not searched"), ("link", "links"),
          ("credential", "credential"), ("placeholder", "placeholder"), ("special", "special"))


def _cannot(*lines):
    return barred.Result(2, False, text="",
                         error="\n".join("cannot run: " + line for line in lines))


def _unescape(shown):
    """The path a list row was written from, or None when the row was not written so."""
    if not _ESCAPED_PATH.match(shown):
        return None

    def plain(match):
        code = match.group(1)
        return _PLAIN[code] if code in _PLAIN else chr(int(code[1:], 16))

    try:
        return re.sub(_ESCAPE, plain, shown)
    except (OverflowError, ValueError):
        return None


def _csv_cells(line):
    """The cells of one CSV line with the formula guard taken off, or [] when the line is not
    one whole row."""
    if "\r" in line or "\n" in line:
        return []
    try:
        rows = list(csv.reader([line], strict=True))
    except csv.Error:
        return []
    return [tables.unguard(cell) for cell in rows[0]] if len(rows) == 1 else []


def _list_rows(data):
    """[(bucket, path)] of a list file, or None when ``gather inventory`` did not write it. The
    header line says whether it is CSV or tabs, never the file's name."""
    as_csv = False
    body = data[len(gather_inventory._BOM):] if data.startswith(gather_inventory._BOM) else data
    if body.split(b"\r\n", 1)[0] == ",".join(gather_inventory._HEADER).encode("ascii"):
        as_csv, data = True, body
    try:
        lines = data.decode("utf-8").split("\r\n" if as_csv else "\n")
    except UnicodeDecodeError:
        return None
    # The last line's end is required, so that a list cut short does not pass for a whole one.
    header = ("," if as_csv else "\t").join(gather_inventory._HEADER)
    if lines[0] != header or lines[-1] != "":
        return None
    rows = []
    for line in lines[1:-1]:
        cells = _csv_cells(line) if as_csv else line.split("\t")
        if len(cells) != len(gather_inventory._HEADER) or cells[0] not in _BUCKET_NAMES:
            return None
        path = _unescape(cells[1])
        if path is None:
            return None
        rows.append((cells[0], path))
    return rows


def _under(path, folders):
    """True when ``path`` is written as inventory writes a path found in one of ``folders``."""
    for written in folders:
        prefix = written.rstrip("/") + "/"
        if path.startswith(prefix) and not {"", ".", ".."} & set(path[len(prefix):].split("/")):
            return True
    return False


def _read(opened):
    """The bytes of a regular file, or None when what was opened is not one."""
    descriptor = os.open(opened, gather_inventory._READ_FLAGS)
    with os.fdopen(descriptor, "rb") as handle:
        if not stat.S_ISREG(os.fstat(handle.fileno()).st_mode):
            return None
        return handle.read()


def _search(base, path, patterns):
    """(term, detail) of one file the list shows as hashed. For "searched" the detail is the
    text's two sets of forms, for "unsearched" the reason.

    The list is as old as the inventory run, so everything that decides whether a file may be
    opened is asked again here, against the declaration as it is now."""
    if absence._through_link(base, path):
        return "link", None
    opened = os.path.join(base, path)
    try:
        info = os.lstat(opened)
    except FileNotFoundError:
        return "unsearched", "missing"
    except (OSError, ValueError):
        return "unsearched", "cannot read"
    bucket = gather_inventory._never_opened(os.path.basename(path), info, patterns)
    if bucket is not None:
        return bucket, None
    try:
        data = _read(opened)
    except OSError as error:
        if error.errno == errno.EDEADLK:
            return "placeholder", None
        return "unsearched", "cannot read"
    if data is None:
        return "special", None
    pdf = path.lower().endswith(".pdf")
    if not pdf and (b"\0" in data or data.startswith(_NOT_TEXT)):
        return "unsearched", "not a text file"
    try:
        # The captured bytes are what barred reads, so nothing opens the file a second time.
        text = barred._read_text(path, False, {path: data})
        if pdf and not text.strip():
            return "unsearched", "no text in the PDF"
        second = barred._pdf_from_bytes(data, layout=True) if pdf else text
        texts = (text, second) if pdf else (text,)
        split = sum((barred._split_forms(each, barred._is_removed_control) for each in texts), ())
        return "searched", (barred._forms(text),
                            barred._forms(barred._line_end_soft_hyphens(second)), split)
    except barred._Dead as dead:
        return "unsearched", dead.args[0]
    except Exception:
        return "unsearched", "cannot read"


def _holds(entry, forms):
    return any(barred._match(entry, each)[0] > 0 for each in forms)


def _shown(path, number, loose, control):
    """The path as printed, or ``row #<n>`` (its row in the list) when the path itself holds a
    declared item or the control phrase. ``loose`` entries match inside a word too: hiding one
    path too many costs a look at the list, printing an item cannot be taken back. The control
    phrase is hidden the same way, because a path that holds it would print it."""
    # A name that is not UTF-8 is printed as the list writes it; raw, it could not be output.
    printed = barred.printed_path(path).encode("utf-8", "backslashreplace").decode("utf-8")
    hiding = loose if control is None else loose + [control]
    if barred._name_hits(path, hiding) or barred._name_hits(printed, hiding):
        return "row #%d" % number
    return printed


def run(declaration, environ=None):
    """Search the listed files for the declared items. Never raises. ``environ`` is accepted
    so that every gather subcommand is called alike; nothing here reads it."""
    try:
        return _run(declaration)
    except Exception:
        return barred.internal_error(_cannot("internal error"))


def _run(declaration):
    data, code = record_check.read_source(declaration)
    if code is not None:
        return _cannot("cannot read the declaration")
    digest = hashlib.sha256(data).hexdigest()
    if data.startswith(gather_inventory._BOM):
        data = data[len(gather_inventory._BOM):]
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return _cannot("the declaration is not valid UTF-8")
    decl, problems = gather_inventory._parse_declaration(text)

    items = []    # (key, position under the key, folded text)
    for key in gather_inventory.ITEM_KEYS:
        for position, (number, written) in enumerate(decl.items[key], 1):
            prepared = barred.prepare(written)
            if not prepared:
                problems.append("declaration line %d: an empty item" % number)
            items.append((key, position, prepared))
    if not items:
        problems.append("the declaration has no names, bylines, addresses or domains")
    control = None
    if decl.control is not None:
        control = barred.Entry(0, barred.prepare(decl.control), False)
        if not control.folded:
            problems.append("the control phrase is empty")
    if problems:
        return _cannot(*problems)

    # A whole word only, so that a short name is not found inside a longer word.
    words = [barred.Entry(n, item[2], True) for n, item in enumerate(items)]
    loose = [barred.Entry(n, item[2], False) for n, item in enumerate(items)]
    if barred._name_hits(decl.label, words):
        return _cannot("the label matches a declared item")

    first = ["declaration sha256 " + digest]

    def dead(reason, above=()):
        lines = first + list(above) + ["DEAD   %s: %s" % (decl.label, reason)]
        return barred.Result(2, True, text="".join(line + "\n" for line in lines))

    base = os.path.dirname(declaration)
    # The declaration holds every item and the control phrase. Searched, it would be a
    # candidate every time and the control would always be found, so the run could not be DEAD.
    for written in decl.folders:
        if not absence._through_link(base, written) and write_guard.inside(
                os.path.realpath(declaration), os.path.join(base, written)):
            return dead("the declaration is inside a searched folder")

    listed, code = record_check.read_source(os.path.join(base, decl.output))
    if code == "missing":
        return dead("the list is missing: run gather inventory first")
    if code is not None:
        return dead("the list cannot be read")
    rows = _list_rows(listed)
    if rows is None:
        return dead("the list is not one gather inventory wrote")
    # Every row is checked before any file is opened.
    for number, (bucket, path) in enumerate(rows, 1):
        if bucket == "hashed" and not _under(path, decl.folders):
            return dead("row #%d of the list is not inside a declared folder" % number)
    first.append("list sha256 " + hashlib.sha256(listed).hexdigest())

    counts = dict((term, 0) for term, _name in _TERMS)
    candidates, unsearched = [], []
    control_found = False
    for number, (bucket, path) in enumerate(rows, 1):
        # Only a hashed row is opened. A row listed as a link, a credential name, a placeholder
        # or special stays unopened even if the file looks ordinary today.
        if bucket == "hashed":
            term, detail = _search(base, path, decl.patterns)
        elif bucket == "unreadable":
            term, detail = "unsearched", "unreadable when the list was made"
        else:
            term, detail = bucket, None
        counts[term] += 1
        if term == "unsearched":
            unsearched.append("not searched %s: %s"
                              % (_shown(path, number, loose, control), detail))
        if term != "searched":
            continue
        # The control is not taken from a split reading (barred.md section 4).
        if control is not None and _holds(control, detail[:2]):
            control_found = True
        matched = ["%s #%d" % (key, position)
                   for (key, position, _text), entry in zip(items, words)
                   if _holds(entry, detail)]
        if matched:
            candidates.append("candidate %s: %s"
                              % (_shown(path, number, loose, control), ", ".join(matched)))

    lines = candidates + unsearched
    lines.extend("%s %d" % (name, counts[term]) for term, name in _TERMS)
    lines.append("rows = %s: %d = %s"
                 % (" + ".join(name for _term, name in _TERMS), len(rows),
                    " + ".join(str(counts[term]) for term, _name in _TERMS)))
    lines.append("candidates %d" % len(candidates))
    lines.append("a candidate is a file that holds a declared item: you confirm which words "
                 "are yours")
    searched = counts["searched"]
    if not candidates:
        # A zero counts only when the same search, over the same files, found something known
        # to be there.
        if not searched:
            return dead("no file searched", lines)
        if control is None:
            return dead("no candidate, and no control is declared to show the search could "
                        "see", lines)
        if not control_found:
            return dead("no candidate, and the control was not found", lines)
        closing = "NONE   %s: no candidate in %d searched files; control found" % (decl.label,
                                                                                 searched)
    else:
        closing = "FOUND  %s: %d candidates in %d searched files" % (decl.label,
                                                                    len(candidates), searched)
    missed = counts["unsearched"] + counts["placeholder"]
    if missed:
        closing += "; %d not searched and %d placeholder" % (counts["unsearched"],
                                                            counts["placeholder"])
    lines.append(closing)
    return barred.Result(1 if missed else 0, True,
                         text="".join(line + "\n" for line in first + lines))
