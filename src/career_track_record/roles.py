"""``track-record roles DECLARATION``: role facts for application forms (docs/specs/roles.md).

``--out FILE`` writes the approved sentences by job; with ``--form`` it writes one line per form
box. The declaration and its tables are read as ``claims --placement`` reads them.
"""

import collections
import os
import re

from career_track_record import (
    barred, claims, keyword_count, placement, record_check,
)
from career_track_record.barred import printed_path

STYLES = ("MM/YYYY", "MMYYYY", "Mon YYYY")

_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun",
           "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
_CELL_DATE = re.compile(r"([0-9]{4})(?:-(0[1-9]|1[0-2]))?")
_PRESENT = "present"
_NOT_STATED = "NOT STATED"

# A date cell: ``year`` is None when it is blank or not a date, ``month`` None when it has none.
_Date = collections.namedtuple("_Date", "year month present")
_Role = collections.namedtuple("_Role", "ident title start end cells")


# ---------------------------------------------------------------- reading

def _date(cell, end=False):
    cell = cell.strip()
    if end and cell == _PRESENT:
        return _Date(None, None, True)
    found = _CELL_DATE.fullmatch(cell)
    if not found:
        return _Date(None, None, False)
    month = found.group(2)
    return _Date(int(found.group(1)), int(month) if month else None, False)


def _newest_first(role):
    """Newest start first; a start that is no date stands last, in table order."""
    return (-(role.start.year or -1), -(role.start.month or 0))


def _roles(base, written):
    """The jobs table, newest start first."""
    rows = placement._table("jobs", base, written, optional=("names", "city"))
    roles = []
    for job, (_number, cell) in zip(placement._jobs(rows), rows):
        cells = dict((name, " ".join(value.split())) for name, value in cell.items())
        roles.append(_Role(job.ident, cells["title"], _date(cell["start"]),
                           _date(cell["end"], end=True), cells))
    return sorted(roles, key=_newest_first)


def _sentences(base, paths, roles):
    """([(sentence as written, its job ids)] for each approved entry, in list order)."""
    known = set(role.ident for role in roles)
    fact_jobs = {}
    for number, cell in placement._table("facts", base, paths["facts"]):
        if cell["job"] != "" and cell["job"] not in known:
            raise placement._Stop("%s:%d: job is not a jobs id"
                                  % (printed_path(paths["facts"]), number))
        fact_jobs[cell["id"]] = cell["job"]
    path = os.path.join(base, paths["claims"])
    if not path.lower().endswith(".csv"):
        raise placement._Stop("the claims list must be a .csv table, which has the facts column")
    data, code = record_check.read_source(path)
    if code is not None:
        raise placement._Stop("the list file cannot be read")
    try:
        entries, written = claims.current_entries_and_sentences(path)
        links = claims.entry_links(data)
    except claims.ListError as exc:
        raise placement._Stop(str(exc))
    found = []
    for number, status, _prepared in entries:
        if status != "approved":
            continue
        name, cell = links[number]
        cited = record_check.refs_list(cell, ", ")
        if any(fact not in fact_jobs for fact in cited):
            raise placement._Stop("claim %s: facts names an id the facts table lacks"
                                  % printed_path(name))
        jobs = set(fact_jobs[fact] for fact in cited) - set([""])
        found.append((" ".join(written[number].split()), jobs))
    return found


# ---------------------------------------------------------------- writing the two pages

def _by_role(roles, sentences):
    """(text, a date was NOT STATED)."""
    blocks, missing = [], False
    for role in roles:
        dates = []
        for column, date in (("start", role.start), ("end", role.end)):
            if date.year is None and not date.present:
                dates.append(_NOT_STATED)
                missing = True
            else:
                dates.append(role.cells[column])
        lines = ["## %s, %s, %s - %s"
                 % (role.title, role.cells["employer"], dates[0], dates[1])]
        bullets = ["- " + sentence for sentence, jobs in sentences if role.ident in jobs]
        blocks.append("\n".join(lines + ([""] + bullets if bullets else [])) + "\n")
    return "\n".join(blocks), missing


def _boxed(date, style):
    """(the text of one date box, it lacks something)."""
    if date.present:
        return _PRESENT, False
    if date.year is None:
        return _NOT_STATED, True
    if date.month is None:
        return "MISSING MONTH (%04d)" % date.year, True
    if style == "MMYYYY":
        return "%02d%04d" % (date.month, date.year), False
    if style == "Mon YYYY":
        return "%s %04d" % (_MONTHS[date.month - 1], date.year), False
    return "%02d/%04d" % (date.month, date.year), False


def _form(roles, style):
    """(text, a date box was MISSING MONTH or NOT STATED)."""
    lines, missing = [], False
    for role in roles:
        start, no_start = _boxed(role.start, style)
        end, no_end = _boxed(role.end, style)
        missing = missing or no_start or no_end
        lines += ["employer: " + role.cells["employer"], "title: " + role.title,
                  "start: " + start, "end: " + end]
        if role.cells.get("city"):
            lines.append("city: " + role.cells["city"])
        lines.append("")
    return "".join(line + "\n" for line in lines), missing


# ---------------------------------------------------------------- the runs

def _guarded(work):
    try:
        return work()
    except placement._Stop as stop:
        return barred._cannot(str(stop))
    except Exception:
        return barred.internal_error(barred._cannot("internal error"))


def export(declaration, out, form=False, style=STYLES[0]):
    """Write one new file. Never raises. The Result's ``wrote`` names the file when written."""
    return _guarded(lambda: _export(declaration, out, form, style))


def _export(declaration, out, form, style):
    _label, paths, _neutral = placement._declaration(declaration)
    base = os.path.dirname(declaration)
    taken = "--out exists and is never overwritten: %s" % printed_path(out)
    if os.path.lexists(out):
        raise placement._Stop(taken)
    roles = _roles(base, paths["jobs"])
    summary, code = "", 0
    if form:
        page, missing = _form(roles, style)
    else:
        sentences = _sentences(base, paths, roles)
        linked = sum(1 for _sentence, jobs in sentences if jobs)
        summary = "jobs %d, sentences %d, unlinked %d\n" % (len(roles), linked,
                                                            len(sentences) - linked)
        if not linked:
            result = barred.Result(2, True, text="DEAD  no approved sentence is linked to a "
                                                 "job; nothing written\n" + summary)
            result.wrote = None
            return result
        page, missing = _by_role(roles, sentences)
    code = 1 if missing else 0
    try:
        keyword_count.write_new(out, page.encode("utf-8"))
    except FileExistsError:
        raise placement._Stop(taken)
    except (OSError, ValueError):
        raise placement._Stop("cannot write %s" % printed_path(out))
    result = barred.Result(code, True, text=summary)
    result.wrote = out
    return result
