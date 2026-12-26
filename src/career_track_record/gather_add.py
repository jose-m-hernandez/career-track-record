"""``track-record gather add PROPOSALS [--yes]``: file the jobs, sources and facts an app
proposes, once each quote is found in its file.

The behaviour is stated in docs/specs/gather-add.md, which wins over this file. A run without
``--yes`` writes nothing. With ``--yes`` new rows are added at the end of the jobs, sources and
facts tables, through a new file and a rename; no existing row changes. A source is read and a
quote is checked as ``approve`` and ``record --ingest`` check them, so one quote cannot pass one
command and fail another. The proposals are data: the output names the proposals file, a line
number, a result and a phrase, and never a statement, a quote or a path.
"""

import contextlib
import datetime
import os
import re

from career_track_record import (
    approve, barred, claims, gather_evidence, quote_check, record_check, record_ingest, storage,
    tables, write_guard,
)

PROPOSAL_COLUMNS = ("job", "employer", "title", "start", "end", "source", "maker", "source-date",
                    "kind", "statement", "fact-date", "quote")
_REQUIRED = ("job", "source", "statement", "quote")
_DETAILS = ("employer", "title", "start", "end")
_JOB_COLUMNS = ("id",) + _DETAILS
_SOURCE_COLUMNS = ("id", "path", "maker", "source-date", "kind")
_FACT_COLUMNS = ("id", "job", "statement", "fact-date", "cites", "grade", "recorded-date",
                 "confirmed", "quote")
# The record tables in the order they are read and written; each name's columns are checked in
# the order section 8 of the spec lists them.
_TABLES = (("jobs", "jobs.csv", _JOB_COLUMNS), ("sources", "sources.csv", _SOURCE_COLUMNS),
           ("facts", "facts.csv", _FACT_COLUMNS))
_REFUSED = ("BADROW", "TAKEN", "ANSWERS", "UNCHECKED", "NOQUOTE")

# The phrases are the spec's, section 9, copied character for character.
_BADROW = "a cell is missing or badly formed; correct the line or delete it"
_TAKEN_DETAILS = ("your jobs table does not agree with this job; check the job name and its "
                  "details there")
_TAKEN_OTHER_ID = ("your jobs table has this job under another id; find it in record/jobs.csv "
                   "and use that id in this line")
_TAKEN_EARLIER_DETAILS = ("an earlier line of this file gives this job different details; make "
                          "the two lines match")
_TAKEN_EARLIER_ID = ("an earlier line of this file gives this job another id; use the same id "
                     "in both lines")
_ANSWERS = "source is under sources/answers/; a fact needs a document source"
_HELD_TABLE = "your facts table already holds this fact"
_HELD_EARLIER = "an earlier line of this file has this fact"
_NOT_IN_SOURCE = "the quote is not in its source; correct the quote or delete the line"
_SHORT_QUOTE = ("the quote is under three words or cuts into a word; use three or more whole "
                "words")
_GRADE_LINE = ("each new fact has grade D and confirmed no; read it in record/facts.csv, set "
               "confirmed to yes if it is right, and raise the grade if the source earns it "
               "(docs/guides/grades.md)")
_NO_QUOTE_COLUMN = ("the facts table has no quote column; add an empty column named quote, with "
                    "a cell in every row, and run again")
_PROPOSAL_HEADER = ("the proposals table: its header is not %s"
                    % ", ".join(PROPOSAL_COLUMNS))
_REFUSED_BY_CHECK = ("cannot write the %s table: the record folder check refused it (run "
                     "track-record setup --show); nothing was changed")
_CHANGED = "the %s table changed during the run; nothing was changed"
_NOT_WRITTEN_FIRST = "cannot write the %s table; nothing was changed"
_NOT_WRITTEN_LATER = ("cannot write the %s table; rows already added to the tables before it "
                      "stay; run again")


class _Stop(Exception):
    """The run cannot go ahead. The message holds no cell and no path."""


class _Dead(Exception):
    """A DEAD run; the message holds no cell and no path."""


def run(proposals, *, folder, yes, environ):
    """Check the proposals and, with ``yes``, file those that pass. ``folder`` is the configured
    record folder. Never raises."""
    try:
        return _run(proposals, folder, yes, environ)
    except _Stop as stop:
        return barred._cannot(str(stop))
    except _Dead as dead:
        return barred.Result(2, True, text="DEAD  %s\n" % dead)
    except Exception:
        return barred.internal_error(barred._cannot("internal error"))


def _run(proposals, folder, yes, environ):
    record = os.path.join(folder, "record")
    # The lock is held from the first read to the last write, as record --ingest holds it.
    # storage.locked makes its folder when missing, so it is taken only when the folder is there.
    lock = (storage.locked(record) if yes and os.path.isdir(record)
            else contextlib.nullcontext())
    with lock:
        return _locked_run(proposals, folder, record, yes, environ)


def _locked_run(proposals, folder, record, yes, environ):
    read = _record_tables(record)
    table = _proposal_table(proposals)
    book = _Record(read, datetime.date.today().isoformat())
    snapshots = {}
    results = _judge_all(folder, book, table, snapshots)
    name = barred.printed_path(os.path.basename(proposals))
    if not book.opened:
        lines = [_line(word, name, number, phrase) for number, word, phrase in results]
        return barred.Result(2, True, text=_text(lines + ["DEAD  no source was opened"]))
    words = [word for _number, word, _phrase in results]
    if all(word == "HAVE" for word in words):
        return barred.Result(0, True, text="nothing to add: your record already holds every "
                                           "line\n")
    added = words.count("ADD")
    refused = sum(words.count(word) for word in _REFUSED)
    if not yes:
        lines = [_line(word, name, number, phrase) for number, word, phrase in results]
        summary = ("nothing written: %d to add, %d held, %d refused"
                   % (added, words.count("HAVE"), refused))
        if added:
            summary += "; run again with --yes to add"
        return barred.Result(1 if refused else 0, True, text=_text(lines + [summary]))
    if added:
        _write(read, book, environ)
    lines = [_line(word, name, number, phrase) for number, word, phrase in results
             if word in _REFUSED]
    lines.append("added %s, %s, %s; refused %d" % (
        _count(len(book.planned_jobs), "job"), _count(len(book.planned_sources), "source"),
        _count(len(book.planned_facts), "fact"), refused))
    if book.planned_facts:
        lines.append(_GRADE_LINE)
    return barred.Result(1 if refused else 0, True, text=_text(lines))


def _text(lines):
    return "".join(line + "\n" for line in lines)


def _count(number, word):
    return "%d %s%s" % (number, word, "" if number == 1 else "s")


def _line(word, name, number, phrase):
    """A result line: the word padded to nine characters, the file and line, two spaces and
    the phrase. ``UNCHECKED`` is the one word of nine letters, so it keeps one space after."""
    shown = word.ljust(9) if len(word) < 9 else word + " "
    return "%s%s:%d  %s" % (shown, name, number, phrase)


def _bytes(name, path):
    data, code = record_check.read_source(path)
    if code is not None:
        raise _Dead("the %s table cannot be used: %s" % (name, record_check._FILE_STATE[code]))
    return data


def _unguarded(table):
    """The Table with the CSV guard taken off every header and row cell."""
    return record_check.Table(
        None, [tables.unguard(cell) for cell in table.header],
        [(number, [tables.unguard(cell) for cell in fields]) for number, fields in table.rows])


def _record_tables(record):
    """{name: (path, bytes, Table)} for the three record tables. A table is read, then each of
    its columns is checked; the ragged rows are checked after all three."""
    read = {}
    for name, filename, columns in _TABLES:
        path = os.path.join(record, filename)
        data = _bytes(name, path)
        parsed = record_check.parse_table(data, "csv")
        if parsed.reason is not None:
            raise _Dead("the %s table cannot be used: %s" % (name, parsed.reason))
        table = _unguarded(parsed)
        for column in columns:
            _index, reason = record_check._column(table, column)
            if reason is None:
                continue
            if name == "facts" and column == "quote" and table.header.count("quote") == 0:
                raise _Stop(_NO_QUOTE_COLUMN)
            raise _Dead("the %s table: %s" % (name, reason))
        read[name] = (path, data, table)
    for name, _filename, _columns in _TABLES:
        if read[name][2].ragged:
            raise _Dead("the %s table: a row has more or fewer cells than the header" % name)
    return read


def _proposal_table(proposals):
    parsed = record_check.parse_table(_bytes("proposals", proposals), "csv")
    if parsed.reason is not None:
        raise _Dead("the proposals table cannot be used: %s" % parsed.reason)
    table = _unguarded(parsed)
    if sorted(cell.strip(" ") for cell in table.header) != sorted(PROPOSAL_COLUMNS):
        raise _Dead(_PROPOSAL_HEADER)
    if not table.rows:
        raise _Dead("no proposal rows")
    return table


def _filled(value):
    return value.strip(" ") != ""


def _norm(value):
    """A cell that is only spaces counts as empty."""
    return value if _filled(value) else ""


def _cell(raw):
    """A proposal cell with spaces alone made empty. It does not unguard: _proposal_table has
    already taken the CSV guard off every cell through _unguarded, so a second unguard would take
    a second apostrophe off a cell such as ''=x, where the spec (section 3) takes off one."""
    return _norm(raw)


def _dicts(table):
    """{column: cell} for each whole row of a record table, cells normalised."""
    return [dict((name, _norm(cell)) for name, cell in zip(table.header, fields))
            for _number, fields in table.whole]


def _details(row):
    return dict((name, row[name]) for name in _DETAILS)


def _clashes(line, known):
    """True when a detail is filled in both and the two differ."""
    return any(_filled(line[name]) and _filled(known[name]) and line[name] != known[name]
               for name in _DETAILS)


def _same_details(line, known):
    """True when the line fills employer and title and all four details equal the row's; an
    empty detail equals an empty one."""
    return (_filled(line["employer"]) and _filled(line["title"])
            and all(line[name] == known[name] for name in _DETAILS))


def _same_file(folder, path, known):
    """Whether a line's source path matches a sources row's path. Stat only: nothing is opened.
    A row with an empty path matches nothing."""
    if known == "":
        return False
    if path == known:
        return True
    try:
        return os.path.samefile(os.path.join(folder, path), os.path.join(folder, known))
    except (OSError, ValueError):
        return False


def _next_id(prefix, ids):
    """``prefix`` and one above the largest number among the ids of that shape, or 1."""
    numbers = [int(known[len(prefix):]) for known in ids
               if re.match(prefix + r"[0-9]+\Z", known)]
    return "%s%d" % (prefix, max(numbers + [0]) + 1)


def _malformed(row):
    return (any(not row[name] for name in _REQUIRED)
            or any(ch in value for value in row.values() for ch in "\t\r\n")
            or (row["fact-date"] != "" and not gather_evidence._date_fits(row["fact-date"]))
            or (row["source-date"] not in ("", "unknown")
                and not gather_evidence._date_fits(row["source-date"])))


def _judge_all(folder, book, table, snapshots):
    """[(line, word, phrase)] in file order. Each line is judged against the tables and the
    earlier lines, so the planned rows grow as the file is read."""
    header = [cell.strip(" ") for cell in table.header]
    results = []
    for number, fields in table.rows:
        if len(fields) != len(header):
            results.append((number, "BADROW", _BADROW))
            continue
        row = dict((name, _cell(cell)) for name, cell in zip(header, fields))
        if _malformed(row):
            results.append((number, "BADROW", _BADROW))
            continue
        word, phrase = book.judge(folder, row, snapshots)
        results.append((number, word, phrase))
    return results


class _Record(object):
    """The three tables as read, and the rows this file's ADD lines plan. A row that exists
    never changes; planned rows are only added at the end of their tables."""

    def __init__(self, read, today):
        self.today = today
        self.opened = False
        jobs = _dicts(read["jobs"][2])
        self.jobs_all = jobs
        self.jobs_by_id = {}
        for row in jobs:
            self.jobs_by_id.setdefault(row["id"], row)
        self.planned_jobs = {}
        sources = _dicts(read["sources"][2])
        self.source_rows = [(row["id"], row["path"]) for row in sources]
        self.source_ids = set(row["id"] for row in sources)
        self.planned_sources = []
        facts = _dicts(read["facts"][2])
        self.fact_ids = set(row["id"] for row in facts)
        # (job, statement, cited source id) for each fact the tables hold, and for each fact this
        # file plans; a line is held when one of them matches it.
        self.table_held = set()
        for row in facts:
            for cite in record_check.refs_list(row["cites"], ", "):
                self.table_held.add((row["job"], row["statement"], cite))
        self.planned_facts = []
        self.planned_held = set()

    def judge(self, folder, row, snapshots):
        """(word, phrase) for a line whose cells are well formed: the first result that fits."""
        matches = [sid for sid, known in self.source_rows
                   if _same_file(folder, row["source"], known)]
        held = None
        if any((row["job"], row["statement"], sid) in self.table_held for sid in matches):
            held = _HELD_TABLE
        elif any((row["job"], row["statement"], sid) in self.planned_held for sid in matches):
            held = _HELD_EARLIER
        if held is None:
            refusal = self._job_refusal(row["job"], _details(row))
            if refusal is not None:
                return "TAKEN", refusal
            if record_ingest._from_answers(folder, row["source"]):
                return "ANSWERS", _ANSWERS
        refusal = self._check_source(folder, row, snapshots)
        if refusal is not None:
            return refusal
        if held is not None:
            return "HAVE", held
        return "ADD", self._add(row, matches)

    def _job_refusal(self, job, details):
        """The TAKEN phrase when this job clashes with a job already known, else None."""
        known = self.jobs_by_id.get(job)
        if known is not None:
            return _TAKEN_DETAILS if _clashes(details, known) else None
        planned = self.planned_jobs.get(job)
        if planned is not None:
            return _TAKEN_EARLIER_DETAILS if _clashes(details, planned) else None
        if any(_same_details(details, row) for row in self.jobs_all):
            return _TAKEN_OTHER_ID
        if any(_same_details(details, known) for known in self.planned_jobs.values()):
            return _TAKEN_EARLIER_ID
        return None

    def _check_source(self, folder, row, snapshots):
        """(word, phrase) when the source or the quote refuses the line, else None. The source and
        the quote are held to the rules approve and record --ingest use."""
        source, quote = row["source"], row["quote"]
        data, why = approve._read_source(folder, source, snapshots)
        if data is None:
            return "UNCHECKED", why
        text, reason = quote_check._source_text(source, data)
        if text is None:
            return "UNCHECKED", approve._unreadable(reason)
        self.opened = True
        status, reason = quote_check.check_quote(quote, source, data=data)
        if status == quote_check.NOT_FOUND:
            # The words may be in the source with a word cut: that is said apart from a quote
            # that is not there at all.
            prepared = claims.prepare(quote)
            if prepared and prepared in claims._squash(text):
                return "NOQUOTE", _SHORT_QUOTE
            return "NOQUOTE", _NOT_IN_SOURCE
        if status == quote_check.DEAD:
            if reason == "no quote":
                return "NOQUOTE", _SHORT_QUOTE
            return "UNCHECKED", approve._unreadable(reason)
        if len(claims.prepare(quote).split()) < 3:
            return "NOQUOTE", _SHORT_QUOTE
        found, reason = quote_check.places(quote, source, data=data)
        if found is None:
            return "UNCHECKED", approve._unreadable(reason)
        if not found[1]:
            return "NOQUOTE", _SHORT_QUOTE
        return None

    def _add(self, row, matches):
        """Plan the rows for an ADD line and return the phrase of what is new."""
        job, details = row["job"], _details(row)
        phrases = []
        if job not in self.jobs_by_id:
            known = self.planned_jobs.get(job)
            if known is None:
                self.planned_jobs[job] = dict(details)
                phrases.append("new job")
            else:
                # The first filled value of each detail, over this job's ADD lines, is kept.
                for name in _DETAILS:
                    if not _filled(known[name]) and _filled(details[name]):
                        known[name] = details[name]
        if matches:
            source_id = matches[0]
        else:
            source_id = _next_id("s", self.source_ids)
            self.source_ids.add(source_id)
            self.source_rows.append((source_id, row["source"]))
            self.planned_sources.append({
                "id": source_id, "path": row["source"], "maker": row["maker"],
                "source-date": row["source-date"] or "unknown", "kind": row["kind"], "note": "",
            })
            phrases.append("new source")
        fact_id = _next_id("f", self.fact_ids)
        self.fact_ids.add(fact_id)
        # grade D and confirmed no are fixed: the command never grades a fact or confirms it.
        self.planned_facts.append({
            "id": fact_id, "job": job, "statement": row["statement"],
            "fact-date": row["fact-date"], "cites": source_id, "grade": "D",
            "recorded-date": self.today, "confirmed": "no", "quote": row["quote"],
            "note": "", "corrects": "",
        })
        self.planned_held.add((job, row["statement"], source_id))
        phrases.append("new fact")
        return ", ".join(phrases)


def _write(read, book, environ):
    """Add the planned rows to the jobs, sources and facts tables, in that order, after the
    checks that keep a run from writing over a change it did not read."""
    planned = {
        "jobs": [dict(details, id=job, note="") for job, details in book.planned_jobs.items()],
        "sources": book.planned_sources,
        "facts": book.planned_facts,
    }
    for name in ("jobs", "sources", "facts"):
        try:
            write_guard.recheck([read[name][0]], environ)
        except write_guard.Refusal:
            # The guard's own line names the folder, which this command does not print.
            raise _Stop(_REFUSED_BY_CHECK % name)
    for name in ("jobs", "sources", "facts"):
        if record_check.read_source(read[name][0])[0] != read[name][1]:
            raise _Stop(_CHANGED % name)
    written = 0
    for name in ("jobs", "sources", "facts"):
        if not planned[name]:
            continue
        path, data, table = read[name]
        after = record_ingest._appended(data, "csv", table.header, planned[name])
        try:
            # The resolved path, so that a table that is a link inside the record folder stays one.
            storage.write_new_or_replace(os.path.realpath(path), after)
        except (OSError, storage.StorageError):
            raise _Stop((_NOT_WRITTEN_LATER if written else _NOT_WRITTEN_FIRST) % name)
        written += 1
