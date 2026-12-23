"""``track-record record --ingest DECLARATION PROPOSALS``: file proposed facts whose quote is in
their source.

The behaviour is stated in docs/specs/record-ingest.md. A run without ``--yes`` writes nothing.
The only file a run writes is the facts table. A source is found and read, and a quote is
checked, as ``approve`` does it. The proposals are data: the output names the proposals file, a
line number, a result and an id, and never a statement, a quote or a path.
"""

import contextlib
import datetime
import os
import re

from career_track_record import (
    approve, barred, claims, gather_evidence, quote_check, record_check, statements, storage,
    write_guard,
)
from career_track_record import tables as table_files

PROPOSED = ("id", "job", "statement", "fact-date", "source", "quote", "grade")
_FACT_COLUMNS = ("id", "job", "statement", "fact-date", "cites", "grade", "recorded-date",
                 "confirmed")
_REFUSED = ("BADROW", "TAKEN", "NOJOB", "NOSOURCE", "ANSWERS", "UNCHECKED", "NOQUOTE")
# What the ANSWERS result line ends with (record-ingest.md revision 4).
_ANSWERS_SAYS = ": source is under sources/answers/; a fact needs a document source"
# Only an id of this shape is printed: anything else may be a sentence or a path that an app
# put in the wrong cell.
_SHOWN_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,39}\Z")
# A line with its end, split where the table readers split lines.
_LINES = re.compile(r"[^\r\n]*(?:\r\n|\r|\n)|[^\r\n]+")
_NO_COLUMN = ("the facts table has no quote column; run again with --add-column to add it "
              "at the end")
_NOT_WRITTEN = "cannot write the facts table; nothing was changed"
_NOT_CSV = ("the facts table is not a .csv file; a cell could open as a formula, and only a "
            ".csv table can guard it; nothing was changed")


class _Stop(Exception):
    """The run cannot go ahead. The message holds no cell and no path."""


class _Dead(Exception):
    """A DEAD run; the message holds no cell and no path."""


def run(declaration, proposals, *, folder, add_column, yes, environ):
    """Check the proposals and, with ``yes``, file those that pass. ``folder`` is the
    configured record folder. Never raises."""
    try:
        return _run(declaration, proposals, folder, add_column, yes, environ)
    except _Stop as stop:
        return barred._cannot(str(stop))
    except _Dead as dead:
        return barred.Result(2, True, text="DEAD  %s\n" % dead)
    except Exception:
        return barred.internal_error(barred._cannot("internal error"))


def _declaration(path):
    data, code = record_check.read_source(path)
    if code is not None:
        raise _Stop("cannot read the declaration")
    if data.startswith(record_check.BOM):
        data = data[len(record_check.BOM):]
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        raise _Stop("the declaration is not valid UTF-8")
    decl, problems = gather_evidence._parse_declaration(text)
    if problems:
        # A proposals file given in the declaration's place must not be quoted back.
        raise _Stop("\ncannot run: ".join(
            re.sub(r"unknown key .*", "unknown key", line, flags=re.DOTALL)
            for line in problems))
    return decl


def _table(name, data, path, columns):
    """The record_check.Table in ``data``, read by the extension of ``path``, holding each of
    ``columns`` once, with the CSV guard taken off."""
    fmt = table_files.fmt_of(path)
    table = record_check.parse_table(data, fmt)
    if table.reason is not None:
        raise _Dead("the %s table cannot be used: %s" % (name, table.reason))
    if fmt == "csv":
        table = record_check.Table(
            None, [table_files.unguard(cell) for cell in table.header],
            [(number, [table_files.unguard(cell) for cell in fields])
             for number, fields in table.rows])
    for column in columns:
        _index, reason = record_check._column(table, column)
        if reason is not None:
            raise _Dead("the %s table: %s" % (name, reason))
    return table


def _bytes(name, path):
    data, code = record_check.read_source(path)
    if code is not None:
        raise _Dead("the %s table cannot be used: %s" % (name, record_check._FILE_STATE[code]))
    return data


def _by_id(table, column):
    """{id: the cell of ``column``} of the whole rows; the first row of an id wins."""
    at_id, at = table.header.index("id"), table.header.index(column)
    found = {}
    for _number, fields in table.whole:
        found.setdefault(fields[at_id], fields[at])
    return found


def _checked(folder, path, quote, snapshots):
    """(None, True) when the quote is in the source at ``path``, else (the result, whether the
    source was opened). The source and the quote are held to the rules of ``approve``."""
    if not path:
        return "UNCHECKED", False
    data, _reason = approve._read_source(folder, path, snapshots)
    if data is None or quote_check._source_text(path, data)[0] is None:
        return "UNCHECKED", False
    status, reason = quote_check.check_quote(quote, path, data=data)
    if status == quote_check.NOT_FOUND or reason == "no quote":
        return "NOQUOTE", True
    if status != quote_check.FOUND:
        return "UNCHECKED", True
    if len(claims.prepare(quote).split()) < 3:
        return "NOQUOTE", True
    found, _reason = quote_check.places(quote, path, data=data)
    if found is None:
        return "UNCHECKED", True
    if not found[1]:
        return "NOQUOTE", True
    return None, True


def _from_answers(folder, path):
    """Whether ``path`` leads, links followed, to a file under ``sources/answers/``."""
    found = approve._source_path(folder, path) if path else None
    return found is not None and statements.is_answers(found[0], folder)


def _judge(folder, proposals, jobs, sources, facts, grades, one_line):
    """([(line, result, row)], whether any source was opened). ``row`` is {column: cell}, with
    no key missing. ``one_line`` is true when the facts table cannot hold a tab or a break."""
    job_ids = set(fields[jobs.header.index("id")] for _number, fields in jobs.whole)
    paths = _by_id(sources, "path")
    ids = set()
    held = set()
    at = dict((column, facts.header.index(column)) for column in _FACT_COLUMNS)
    for _number, fields in facts.whole:
        ids.add(fields[at["id"]])
        for cite in record_check.refs_list(fields[at["cites"]], ", "):
            held.add((fields[at["job"]], fields[at["statement"]], cite))
    header = [cell.strip() for cell in proposals.header]
    snapshots = {}
    opened = False
    judged = []
    for number, fields in proposals.rows:
        row = dict((column, "") for column in PROPOSED)
        row.update(zip(header, fields))
        key = (row["job"], row["statement"], row["source"])
        if (len(fields) != len(header)
                or any(not row[column].strip() for column in PROPOSED)
                or not gather_evidence._date_fits(row["fact-date"])
                or row["grade"] not in grades
                or (one_line and any(ch in cell for cell in fields for ch in "\t\r\n"))):
            result = "BADROW"
        elif row["id"] in ids:
            result = "TAKEN"
        elif row["job"] not in job_ids:
            result = "NOJOB"
        elif row["source"] not in paths:
            result = "NOSOURCE"
        elif key not in held and _from_answers(folder, paths[row["source"]]):
            # Only a new fact is judged, and before the file is opened.
            result = "ANSWERS"
        else:
            result, read = _checked(folder, paths[row["source"]], row["quote"], snapshots)
            opened = opened or read
            if result is None:
                result = "HAVE" if key in held else "ADD"
        if result == "ADD":
            held.add(key)
        # A ragged row's first cell may not be its id.
        if len(fields) != len(header):
            row["id"] = ""
        else:
            ids.add(row["id"])
        judged.append((number, result, row))
    return judged, opened


def _with_column(data, fmt):
    """The bytes of a table with an empty ``quote`` column at its end. Only that is added: every
    other byte, quoting and line ends included, stays."""
    text = data.decode("utf-8")
    mark = text[:1] if text.startswith(chr(0xFEFF)) else ""
    text = text[len(mark):]
    lines = _LINES.findall(text)
    if fmt == "csv":
        starts = [number for number, _fields in record_check._csv_rows(text)]
        blank = set(number for number, fields in record_check._csv_rows(text) if not fields)
        # A record ends on the line before the next one starts.
        ends = [start - 1 for start in starts[1:]] + [len(lines)]
        last_lines = [end for start, end in zip(starts, ends) if start not in blank]
        separator = ","
    else:
        last_lines = [number for number, line in enumerate(lines, 1) if line.strip("\r\n")]
        separator = "\t"
    for place, number in enumerate(last_lines):
        line = lines[number - 1]
        body = line.rstrip("\r\n")
        lines[number - 1] = (body + separator + ("quote" if place == 0 else "")
                             + line[len(body):])
    return (mark + "".join(lines)).encode("utf-8")


def _appended(data, fmt, header, rows):
    """``data`` with each of ``rows`` ({column: cell}) added at its end in the order of
    ``header``; a CSV cell is guarded as the other writers guard it."""
    if not rows:
        return data
    if not data.endswith((b"\n", b"\r")):
        data += b"\n"
    cells = [[row.get(column, "") for column in header] for row in rows]
    if fmt == "csv":
        return data + "".join(table_files.row_text(row) for row in cells).encode("utf-8")
    end = "\r\n" if b"\r\n" in data else "\n"
    return data + "".join("\t".join(row) + end for row in cells).encode("utf-8")


def _run(declaration, proposals, folder, add_column, yes, environ):
    decl = _declaration(declaration)
    base = os.path.dirname(declaration)
    facts_path = os.path.join(base, decl.paths["facts"])
    if not facts_path.lower().endswith(".csv"):
        raise _Stop(_NOT_CSV)
    # Two runs that write take turns, so neither loses the other's rows.
    directory = os.path.dirname(os.path.abspath(facts_path))
    lock = (storage.locked(directory) if yes and os.path.isdir(directory)
            else contextlib.nullcontext())
    with lock:
        return _locked_run(decl, base, facts_path, proposals, folder, add_column, yes, environ)


def _locked_run(decl, base, facts_path, proposals, folder, add_column, yes, environ):
    tables = {}
    for name, columns in (("jobs", ("id",)), ("sources", ("id", "path"))):
        path = os.path.join(base, decl.paths[name])
        tables[name] = _table(name, _bytes(name, path), path, columns)
    data = _bytes("facts", facts_path)
    fmt = table_files.fmt_of(facts_path)
    facts = _table("facts", data, facts_path, _FACT_COLUMNS)
    if facts.ragged:
        raise _Dead("the facts table: a row has more or fewer cells than the header")
    adding = "quote" not in facts.header
    if adding and not add_column:
        raise _Stop(_NO_COLUMN)
    if not adding:
        _index, reason = record_check._column(facts, "quote")
        if reason is not None:
            raise _Dead("the facts table: %s" % reason)

    proposed = _table("proposals", _bytes("proposals", proposals), proposals, ())
    if sorted(cell.strip() for cell in proposed.header) != sorted(PROPOSED):
        raise _Dead("the proposals table: its header is not %s" % ", ".join(PROPOSED))
    if not proposed.rows:
        raise _Dead("no proposal rows")

    judged, opened = _judge(folder, proposed, tables["jobs"], tables["sources"], facts,
                            decl.grades, fmt == "tsv")
    name = barred.printed_path(os.path.basename(proposals))
    lines = ["%s:%d: %s %s%s" % (name, number, result,
                                 row["id"] if _SHOWN_ID.match(row["id"]) else "?",
                                 _ANSWERS_SAYS if result == "ANSWERS" else "")
             for number, result, row in judged]
    if not opened:
        lines.append("DEAD  no source was opened")
        return barred.Result(2, True, text="".join(line + "\n" for line in lines))

    today = datetime.date.today().isoformat()
    rows = [{"id": row["id"], "job": row["job"], "statement": row["statement"],
             "fact-date": row["fact-date"], "cites": row["source"], "grade": decl.grades[-1],
             "recorded-date": today, "confirmed": "no", "quote": row["quote"]}
            for _number, result, row in judged if result == "ADD"]
    if yes and (adding or rows):
        header = facts.header + (["quote"] if adding else [])
        new = _with_column(data, fmt) if adding else data
        _write(facts_path, data, _appended(new, fmt, header, rows), environ)

    results = [result for _number, result, _row in judged]
    refused = sum(results.count(result) for result in _REFUSED)
    lines.append("rows %d: ADD %d, HAVE %d, refused %d"
                 % (len(results), len(rows), results.count("HAVE"), refused))
    verb = "added" if yes else "would add"
    if adding:
        lines.append("%s the quote column" % verb)
    lines.append("%s %d row%s" % (verb, len(rows), "" if len(rows) == 1 else "s"))
    lines.append("a found quote shows the words are in the file, not that the statement "
                 "follows from them; read each one yourself")
    if not yes:
        lines.append("nothing was changed; run again with --yes to write")
    return barred.Result(1 if refused else 0, True,
                         text="".join(line + "\n" for line in lines))


def _write(path, before, after, environ):
    """Replace the facts table through a new file beside it, when it still holds ``before``."""
    try:
        write_guard.recheck([path], environ)
    except write_guard.Refusal:
        # The guard's line names the folder, which this command does not print.
        raise _Stop("cannot write the facts table: the record folder check refused it "
                    "(run track-record setup --show); nothing was changed")
    if record_check.read_source(path)[0] != before:
        raise _Stop("the facts table changed during the run; nothing was changed")
    try:
        # The resolved path, so that a linked table stays a link.
        storage.write_new_or_replace(os.path.realpath(path), after)
    except (OSError, storage.StorageError):
        raise _Stop(_NOT_WRITTEN)
