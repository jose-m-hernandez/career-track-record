"""Checks of three tables you keep: ``track-record gather evidence DECLARATION``.

The behaviour is stated in docs/guides/gather.md. In short: one declaration names three
tables (jobs, sources and facts), CSV or tab-separated by their extension, and the grades you
allow, highest first. The
command checks that the tables point at each other, and that each fact is confirmed and graded,
and prints one FAIL line per finding, by file and line. It never reads a source, never prints a
cell, and writes nothing. A clean run says the tables hold together; it does not say a fact is
true.
"""

import hashlib
import os
import re

from career_track_record import barred, gather_inventory, reader_harness, record_check
from career_track_record import tables as table_files

_SCALAR_KEYS = ("label", "sources", "facts", "jobs")
_LIST_KEYS = ("grades",)
# The columns each table must name once. record's table check reads the id column of each table
# and names ragged rows, empty ids and repeated ids. Older facts tables omit corrects.
_TABLES = (
    ("jobs", ("id",)),
    ("sources", ("id", "path", "maker", "source-date", "kind")),
    ("facts", ("id", "job", "statement", "fact-date", "cites", "grade", "recorded-date",
               "confirmed")),
)
_DATE = re.compile(r"[0-9]{4}(?:-[0-9]{2}(?:-[0-9]{2})?)?\Z")
_TESTIMONY = "testimony"


class _Declaration(object):
    def __init__(self):
        self.label = None
        self.paths = {}
        self.grades = []


def _cannot(*lines):
    return barred.Result(2, False, text="",
                         error="\n".join("cannot run: " + line for line in lines))


def _parse_declaration(text):
    """(Declaration, problem lines). A declaration with problems cannot be run."""
    state = gather_inventory._State()
    scalars, lists = reader_harness.structure(state, text, _LIST_KEYS, _SCALAR_KEYS)
    decl = _Declaration()
    if "label" in scalars:
        number, value = scalars["label"]
        if reader_harness.NAME.match(value):
            decl.label = value
        else:
            state.bad(number, "the label holds letters, digits and - only")
    for key in ("sources", "facts", "jobs"):
        if key in scalars:
            decl.paths[key] = scalars[key][1]
    grades = lists.get("grades", [])
    seen = set()
    for number, item in grades:
        if item in seen:
            state.bad(number, "a grade is given twice")
        seen.add(item)
    decl.grades = [item for _number, item in grades]
    problems = [line for _number, line in sorted(state.numbered, key=lambda p: p[0])]
    if "label" not in scalars:
        problems.append("the declaration has no label")
    for key in ("sources", "facts", "jobs"):
        if key not in scalars:
            problems.append("the declaration has no %s" % key)
    if not decl.grades:
        problems.append("the declaration has no grades")
    return decl, problems


def _date_fits(cell):
    return _DATE.match(cell) is not None


def _at(table, column):
    return table.header.index(column)


def _known_ids(table, column="id"):
    """{id: row fields} of the whole rows with a non-empty id; the first row of an id wins."""
    found = {}
    for _number, fields in table.whole:
        value = fields[_at(table, column)]
        if value != "" and value not in found:
            found[value] = fields
    return found


def run(declaration, environ=None):
    """Check the three tables one declaration file names. Never raises. ``environ`` is accepted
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
    decl, problems = _parse_declaration(text)
    if problems:
        return _cannot(*problems)

    head = ["declaration sha256 " + digest]

    def dead(reason):
        lines = head + ["DEAD   %s: %s" % (decl.label, reason)]
        return barred.Result(2, True, text="".join(line + "\n" for line in lines))

    base = os.path.dirname(declaration)
    tables = {}
    for name, columns in _TABLES:
        table = table_files.load(os.path.join(base, decl.paths[name]))
        if table.reason is not None:
            return dead("the %s table cannot be used: %s" % (name, table.reason))
        for column in columns:
            _index, reason = record_check._column(table, column)
            if reason is not None:
                return dead("the %s table: %s" % (name, reason))
        outcome = record_check.check_table(table, "id")
        if outcome.dead is not None:
            return dead("the %s table: %s" % (name, outcome.dead))
        tables[name] = (table, outcome)

    # Each finding is (table name, line, reason). Ragged, empty and repeated ids come first.
    findings = []
    for name, _columns in _TABLES:
        for number, reason in tables[name][1].findings:
            findings.append((name, number, reason))

    jobs, _outcome = tables["jobs"]
    sources, _outcome = tables["sources"]
    facts, _outcome = tables["facts"]
    job_ids = _known_ids(jobs)
    source_ids = _known_ids(sources)
    kinds = dict((sid, fields[_at(sources, "kind")]) for sid, fields in source_ids.items())
    grades = decl.grades

    for number, fields in sources.whole:
        cell = dict((column, fields[_at(sources, column)]) for column in
                    ("path", "kind", "source-date"))
        if cell["kind"] != _TESTIMONY and cell["path"] == "":
            findings.append(("sources", number, "path is empty, and kind is not testimony"))
        # "unknown" says plainly that nothing supports even a year (gather.md).
        if cell["source-date"] != "unknown" and not _date_fits(cell["source-date"]):
            findings.append(("sources", number, "source-date is empty or not YYYY, YYYY-MM, "
                             "YYYY-MM-DD or unknown"))

    if "corrects" in facts.header:
        index, reason = record_check._column(facts, "corrects")
        if reason is not None:
            return dead("the facts table: %s" % reason)
        if any(fields[index] for _number, fields in facts.whole):
            outcome = record_check.check_corrections(facts, "id", "corrects", "recorded-date")
            if outcome.dead is not None:
                return dead("the facts table: %s" % outcome.dead)
            for number, reason in outcome.findings:
                findings.append(("facts", number, reason))

    confirmed = 0
    for number, fields in facts.whole:
        cell = dict((column, fields[_at(facts, column)]) for column in
                    ("job", "cites", "grade", "confirmed", "fact-date", "recorded-date"))
        if cell["job"] not in job_ids:
            findings.append(("facts", number, "job is not a jobs id"))
        # Commas or spaces: the README that start writes says spaces, the gather guide commas.
        cites = record_check.refs_list(cell["cites"], ", ")
        if not cites:
            findings.append(("facts", number, "cites holds no source id"))
        for position, cite in enumerate(cites, 1):
            if cite not in source_ids:
                findings.append(("facts", number, "cite %d is not a sources id" % position))
        grade = cell["grade"]
        if grade not in grades:
            findings.append(("facts", number, "grade is not in grades"))
        else:
            # Above the lowest grade, and every cited source that exists is testimony.
            cited_kinds = [kinds[cite] for cite in cites if cite in kinds]
            if (grades.index(grade) < len(grades) - 1 and cited_kinds
                    and all(kind == _TESTIMONY for kind in cited_kinds)):
                findings.append(("facts", number, "grade is above the lowest grade, and every "
                                                  "cited source is testimony"))
        if cell["confirmed"] not in ("yes", "no"):
            findings.append(("facts", number, "confirmed is not yes or no"))
        else:
            confirmed += cell["confirmed"] == "yes"
        for column in ("fact-date", "recorded-date"):
            if not _date_fits(cell[column]):
                findings.append(("facts", number,
                                 "%s is empty or not YYYY, YYYY-MM or YYYY-MM-DD" % column))

    order = dict((name, position) for position, (name, _columns) in enumerate(_TABLES))
    findings.sort(key=lambda found: (order[found[0]], found[1]))
    lines = list(head)
    for name, number, reason in findings:
        lines.append("FAIL  %s:%d: %s" % (barred.printed_path(decl.paths[name]), number, reason))
    lines.append("jobs %d" % len(jobs.whole))
    lines.append("sources %d" % len(sources.whole))
    lines.append("facts %d" % len(facts.whole))
    lines.append("facts confirmed yes %d" % confirmed)
    lines.append("findings %d" % len(findings))
    lines.append("the check does not read the sources and does not say a fact is true")
    return barred.Result(1 if findings else 0, True,
                         text="".join(line + "\n" for line in lines))
