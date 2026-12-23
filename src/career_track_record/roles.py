"""``track-record roles DECLARATION``: role facts for application forms (docs/specs/roles.md).

``--out FILE`` writes the approved sentences by job; with ``--form`` it writes one line per form
box. ``--check PASTE.txt`` reads the text copied from a form's review page and reports missing,
doubled or wrong entries by job id, line number and year, never by quoting it. The declaration and
its tables are read as ``claims --placement`` reads them.
"""

import collections
import datetime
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

_MONTH = r"(0[1-9]|1[0-2])"
_YEAR4 = r"((?:19|20)[0-9]{2})"
_SLASH = re.compile(r"(?<![0-9/])%s/%s(?![0-9])" % (_MONTH, _YEAR4))
_SOLID = re.compile(r"(?<![0-9])%s%s(?![0-9])" % (_MONTH, _YEAR4))
_NAMED = re.compile(r"\b(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?"
                    r"|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\s+%s(?![0-9])" % _YEAR4,
                    re.IGNORECASE)
_ISO = re.compile(r"(?<![0-9])%s-%s(?![0-9])" % (_YEAR4, _MONTH))
_YEAR = re.compile(r"(?<![0-9])%s(?![0-9])" % _YEAR4)
# "present" as the end of a job: the last word of a line, at its start or after a colon, a dash,
# a year, "to", "until" or "through". In a sentence it is only a word.
_PRESENT_END = re.compile(
    r"(?:^|:|[0-9]{4}|\b(?:to|until|through)\b|[-" + chr(0x2013) + chr(0x2014) + r"])"
    r"[^\S\n]*(present)\b[^\w\n]*$", re.IGNORECASE | re.MULTILINE)
_LEFTOVERS = ("MISSING MONTH", "NOT STATED")

# A date cell: ``year`` is None when it is blank or not a date, ``month`` None when it has none.
_Date = collections.namedtuple("_Date", "year month present")
_Role = collections.namedtuple("_Role", "ident names title folded start end cells")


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
        roles.append(_Role(job.ident, job.names, cells["title"],
                           job.titles[0] if job.titles else "",
                           _date(cell["start"]), _date(cell["end"], end=True), cells))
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
    """(text, an employer, title or date was NOT STATED)."""
    blocks, missing = [], False
    for role in roles:
        dates = []
        for column, date in (("start", role.start), ("end", role.end)):
            if date.year is None and not date.present:
                dates.append(_NOT_STATED)
                missing = True
            else:
                dates.append(role.cells[column])
        missing = missing or not (role.title and role.cells["employer"])
        lines = ["## %s, %s, %s - %s"
                 % (role.title or _NOT_STATED, role.cells["employer"] or _NOT_STATED,
                    dates[0], dates[1])]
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
    """(text, a box was MISSING MONTH or NOT STATED)."""
    lines, missing = [], False
    for role in roles:
        start, no_start = _boxed(role.start, style)
        end, no_end = _boxed(role.end, style)
        missing = missing or no_start or no_end or not (role.title and role.cells["employer"])
        lines += ["employer: " + (role.cells["employer"] or _NOT_STATED),
                  "title: " + (role.title or _NOT_STATED),
                  "start: " + start, "end: " + end]
        if role.cells.get("city"):
            lines.append("city: " + role.cells["city"])
        lines.append("")
    return "".join(line + "\n" for line in lines), missing


# ---------------------------------------------------------------- the check of a pasted page

def _title_of(line, titles):
    """The job title this line is, alone or after a ``label:``, else None."""
    folded = placement._plain(line)
    for title in sorted(titles, key=len, reverse=True):
        if folded == title or (folded.endswith(title)
                               and folded[:-len(title)].rstrip().endswith(":")):
            return title
    return None


def _starts(titled, holding, title_first=False):
    """The line each entry starts at, given the title lines and, for every line, the jobs
    whose employer it names. A page that names an employer in the three lines above its first
    title line is employer first: there an entry starts at the nearest such line above its
    title, never at or above the title line before it. With ``title_first`` each entry starts at
    its title line."""
    first = titled[0]
    if title_first or not any(holding[max(0, first - 3):first]):
        return list(titled)
    starts = []
    for title, before in zip(titled, [-1] + titled[:-1]):
        above = range(title - 1, max(title - 3, before + 1, 0) - 1, -1)
        starts.append(next((index for index in above if holding[index]), title))
    return starts


def _dates_in(text):
    """((year, month), (from, to)) for each date written in any of the accepted styles."""
    found = [((int(m.group(2)), int(m.group(1))), m.span())
             for pattern in (_SLASH, _SOLID) for m in pattern.finditer(text)]
    names = [month.lower() for month in _MONTHS]
    found += [((int(m.group(2)), names.index(m.group(1)[:3].lower()) + 1), m.span())
              for m in _NAMED.finditer(text)]
    found += [((int(m.group(1)), int(m.group(2))), m.span()) for m in _ISO.finditer(text)]
    return found


def _places(text, date):
    """Where the entry shows this start or end, as (from, to) pairs."""
    if date.present:
        return [m.span(1) for m in _PRESENT_END.finditer(text)]
    if date.year is None:
        return []
    if date.month is not None:
        return [span for found, span in _dates_in(text) if found == (date.year, date.month)]
    return ([m.span() for m in _YEAR.finditer(text) if int(m.group(1)) == date.year]
            + [m.span() for m in _SOLID.finditer(text) if int(m.group(2)) == date.year])


def _year_only(date):
    return date.year is not None and date.month is None


def _shown(text, role):
    """(where the start is shown, where the end is). A year-only date is not answered by the
    year inside the other date, and two of the same year need the year twice."""
    start, end = _places(text, role.start), _places(text, role.end)

    def outside(places, others):
        return [p for p in places if not any(p[0] < o[1] and o[0] < p[1] for o in others)]

    if _year_only(role.start) and _year_only(role.end):
        if role.start.year == role.end.year:
            start.sort()
            return start[:1], start[1:]
        return start, end
    if _year_only(role.start):
        return outside(start, end), end
    if _year_only(role.end):
        return start, outside(end, start)
    return start, end


def _checkable(date):
    """A blank cell, or one that is no date, is not checked."""
    return date.present or date.year is not None


def _years_in(line):
    return sorted(set(int(year) for year in _YEAR.findall(line))
                  | set(int(year) for _month, year in _SOLID.findall(line)))


def _alike(candidates):
    """The candidates in groups that share an employer name; their title is already the same."""
    groups = []
    for role in candidates:
        joined = [role]
        for group in [g for g in groups if any(set(role.names) & set(r.names) for r in g)]:
            groups.remove(group)
            joined = group + joined
        groups.append(joined)
    return groups


def _assign(entries, roles):
    """{job id: [entry index]}. Each entry is (title line, title, holders, text). An entry goes to one
    job of each group of jobs that share its title and an employer: the one whose months and
    years it holds, and while the choice is open, one that has no entry yet."""
    def score(index, role):
        return sum(bool(places) for places in _shown(entries[index][3], role))

    given = dict((role.ident, []) for role in roles)
    every = _alike_by_title(roles)
    for group in every:
        mine = [index for index, (_line, title, holders, _text) in enumerate(entries)
                if title == group[0].folded and any(r.ident in holders for r in group)]
        pairs = sorted((-score(index, role), position, index)
                       for index in mine for position, role in enumerate(group))
        placed = set()
        for _score, position, index in pairs:
            if index not in placed and not given[group[position].ident]:
                given[group[position].ident].append(index)
                placed.add(index)
        for index in mine:
            if index not in placed:
                best = min((-score(index, role), position)
                           for position, role in enumerate(group))[1]
                given[group[best].ident].append(index)
    return given


def _alike_by_title(roles):
    """Every group of jobs that share a title and an employer."""
    groups = []
    for title in sorted(set(role.folded for role in roles if role.folded)):
        groups.extend(_alike([role for role in roles if role.folded == title]))
    return groups


def _check(roles, jobs, text, this_year, title_first=False):
    """(output, exit code) for the pasted page. ``jobs`` are the roles as placement reads
    them, which is what finds an employer's name in a line."""
    lines = claims._LINE_BREAK.split(text)
    titles = set(role.folded for role in roles if role.folded)
    starts = [(index, title) for index, title in
              ((index, _title_of(line, titles)) for index, line in enumerate(lines))
              if title is not None]
    if not starts:
        return "DEAD  no entry found: no line is a job's title\n", 2
    holding = [set(job.ident for job in placement._holding(placement._plain(line), jobs, "names"))
               for line in lines]
    entries = []
    begins = _starts([index for index, _title in starts], holding, title_first)
    ends = begins[1:] + [len(lines)]
    for (line, title), first, end in zip(starts, begins, ends):
        entries.append((line + 1, title, set().union(*holding[first:end]),
                        "\n".join(lines[first:end])))
    given = _assign(entries, roles)

    missing, twice, dated, swapped = [], [], [], []
    for role in roles:
        ident, mine = printed_path(role.ident), sorted(given[role.ident])
        if not mine:
            missing.append("MISSING %s" % ident)
        elif len(mine) > 1:
            twice.append("TWICE %s: %d entries" % (ident, len(mine)))
        for index in mine:
            start, end = _shown(entries[index][3], role)
            for column, date, places in (("start", role.start, start), ("end", role.end, end)):
                if _checkable(date) and not places:
                    dated.append("DATE %s line %d: %s" % (ident, entries[index][0], column))
            if start and end and role.start != role.end and min(end) < min(start):
                swapped.append("SWAPPED %s line %d" % (ident, entries[index][0]))
    unmatched = ["UNMATCHED line %d" % line for line, title, holders, _text in entries
                 if not any(role.folded == title and role.ident in holders for role in roles)]
    earliest = min([role.start.year for role in roles if role.start.year is not None],
                   default=None)
    years = ["YEAR line %d: %d" % (number, year)
             for number, line in enumerate(lines, 1) for year in _years_in(line)
             if year > this_year or (earliest is not None and year < earliest)]

    leftover = ["LEFTOVER line %d: %s" % (number, words)
                for number, line in enumerate(lines, 1) for words in _LEFTOVERS if words in line]

    findings = missing + twice + dated + swapped + unmatched + years + leftover
    out = findings + ["jobs %d, entries %d, findings %d"
                      % (len(roles), len(entries), len(findings))]
    return "".join(line + "\n" for line in out), 1 if findings else 0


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


def check(declaration, paste, title_first=False):
    """Check one pasted page. Never raises."""
    return _guarded(lambda: _checked(declaration, paste, title_first))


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


def _checked(declaration, paste, title_first):
    _label, paths, _neutral = placement._declaration(declaration)
    base = os.path.dirname(declaration)
    roles = _roles(base, paths["jobs"])
    jobs = placement._jobs(placement._table("jobs", base, paths["jobs"], optional=("names",)))
    data, code = record_check.read_source(paste)
    if code is not None:
        raise placement._Stop("cannot read the pasted page: %s" % printed_path(paste))
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise placement._Stop("the pasted page is not valid UTF-8")
    out, status = _check(roles, jobs, text, datetime.date.today().year, title_first)
    result = barred.Result(status, True, text=out)
    result.wrote = None
    return result
