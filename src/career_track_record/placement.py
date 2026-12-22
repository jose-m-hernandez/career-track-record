"""``track-record claims --placement DECLARATION RESUME.md``: is each approved sentence under
the right job?

The behaviour is stated in docs/specs/claims-placement.md. In short: the résumé's headings and
job lines cut it into job stretches, the approved sentences are found as ``claims`` finds them
(on the whole text, then again cut at those lines), and each one's cited facts say which job it
belongs to. It reads only, writes nothing and prints
no sentence or other text of the résumé: findings name a file, a line, a claim and job ids.
"""

import bisect
import collections
import os
import re
import unicodedata

from career_track_record import (
    barred, claims, gather_inventory, reader_harness, record_check,
)
from career_track_record import tables as table_files
from career_track_record.barred import printed_path

_SCALAR_KEYS = ("label", "claims", "facts", "jobs")
_LIST_KEYS = ("neutral-headings",)
_COLUMNS = {"facts": ("id", "job"), "jobs": ("id", "employer", "title", "start", "end")}

_HEADING = re.compile(r"[ \t]{0,3}(#{1,6})(?:[ \t]+|$)(.*)")
_CLOSING_HASHES = re.compile(r"(^|[ \t])#+[ \t]*$")
_UNDERLINE = re.compile(r" {0,3}(=+|-+)[ \t]*$")
_BOLD_LINE = re.compile(r"[ \t]*(\*\*|__)((?:(?!\1).)+)\1[ \t]*$")
_BULLET = re.compile(r"[ \t]*(?:[-*+\u2022]|[0-9]{1,3}[.)])[ \t]+")
_YEAR = re.compile(r"(?<![0-9])(?:19|20)[0-9]{2}(?![0-9])")
# The level of a job that sits inside no heading: any heading ends it.
_NO_HEADING = 6
_OPEN = 9999

_Job = collections.namedtuple("_Job", "ident names titles first last")


class _Stop(Exception):
    """The check cannot run. The message is safe to print: no cell and no résumé text."""


# ---------------------------------------------------------------- reading

def _declaration(path):
    """(label, {key: path as written}, neutral heading texts)."""
    data, code = record_check.read_source(path)
    if code is not None:
        raise _Stop("cannot read the declaration")
    if data.startswith(gather_inventory._BOM):
        data = data[len(gather_inventory._BOM):]
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        raise _Stop("the declaration is not valid UTF-8")
    state = gather_inventory._State()
    scalars, lists = reader_harness.structure(state, text, _LIST_KEYS, _SCALAR_KEYS)
    # A résumé given in the declaration's place must not be quoted back as an unknown key.
    problems = [re.sub(r"unknown key .*", "unknown key", line, flags=re.DOTALL)
                for _number, line in sorted(state.numbered, key=lambda found: found[0])]
    if "label" in scalars and not reader_harness.NAME.match(scalars["label"][1]):
        problems.append("the label holds letters, digits and - only")
    problems.extend("the declaration has no %s" % key for key in _SCALAR_KEYS
                    if key not in scalars)
    if problems:
        raise _Stop("\ncannot run: ".join(problems))
    paths = dict((key, scalars[key][1]) for key in _SCALAR_KEYS if key != "label")
    neutral = set(_plain(item) for _number, item in lists.get("neutral-headings", []))
    return scalars["label"][1], paths, neutral


def _table(name, base, written, optional=()):
    """The rows of one table as [(line, {column: cell})]."""
    table = table_files.load(os.path.join(base, written))
    if table.reason is not None:
        raise _Stop("the %s table cannot be used: %s" % (name, table.reason))
    columns = _COLUMNS[name] + tuple(c for c in optional if c in table.header)
    for column in columns:
        _index, reason = record_check._column(table, column)
        if reason is not None:
            raise _Stop("the %s table: %s" % (name, reason))
    outcome = record_check.check_table(table, "id")
    if outcome.dead is not None:
        raise _Stop("the %s table: %s" % (name, outcome.dead))
    if outcome.findings:
        number, reason = outcome.findings[0]
        raise _Stop("%s:%d: %s" % (printed_path(written), number, reason))
    return [(number, dict((c, fields[table.header.index(c)]) for c in columns))
            for number, fields in table.whole]


def _claims(path):
    """(current entries, {entry number: (name, facts cell)}) of the claims list."""
    if not path.lower().endswith(".csv"):
        raise _Stop("the claims list must be a .csv table, which has the facts column")
    data, code = record_check.read_source(path)
    if code is not None:
        raise _Stop("the list file cannot be read")
    try:
        return claims.current_entries(path), claims.entry_links(data)
    except claims.ListError as exc:
        raise _Stop(str(exc))


def _jobs(rows):
    """The jobs in table order."""
    jobs = []
    for _number, cell in rows:
        given = [name for name in map(_plain, cell.get("names", "").split(";")) if name]
        names = given or [name for name in [_plain(cell["employer"])] if name]
        titles = [title for title in [_plain(cell["title"])] if title]
        first, last = [_YEAR.search(cell[column]) for column in ("start", "end")]
        jobs.append(_Job(cell["id"], names, titles, int(first.group()) if first else 0,
                         int(last.group()) if last else _OPEN))
    return jobs


# ---------------------------------------------------------------- the résumé's structure

def _plain(text):
    """Folded as ``claims`` folds, whitespace runs as one space, outer emphasis taken off."""
    text = " ".join(claims._fold(text).split())
    bold = _BOLD_LINE.match(text)
    return bold.group(2).strip() if bold else text


def _is_word(ch):
    return unicodedata.category(ch)[0] in "LNM"


def _places(line, phrase):
    """The (start, end) of each whole-word place of ``phrase`` in ``line``."""
    found = []
    start = line.find(phrase)
    while start >= 0:
        end = start + len(phrase)
        if ((start == 0 or not _is_word(line[start - 1]))
                and (end == len(line) or not _is_word(line[end]))):
            found.append((start, end))
        start = line.find(phrase, start + 1)
    return found


def _holding(line, jobs, field):
    """The jobs one of whose ``field`` phrases the line holds. A job found only inside another
    job's longer phrase is left out (``Buyer`` inside ``Junior Buyer``)."""
    spans = [[span for phrase in getattr(job, field) for span in _places(line, phrase)]
             for job in jobs]

    def inside(a, b):
        return b[0] <= a[0] and a[1] <= b[1] and a != b

    return [job for job, own, position in zip(jobs, spans, range(len(jobs)))
            if own and not all(any(inside(span, other) for at, theirs in enumerate(spans)
                                   if at != position for other in theirs) for span in own)]


def _pick(line, candidates):
    """The one job the line's title or years pick out of ``candidates``, else all of them."""
    if len(candidates) == 1:
        return candidates
    titled = _holding(line, candidates, "titles")
    if len(titled) == 1:
        return titled
    years = [int(year) for year in _YEAR.findall(line)]
    fitting = [job for job in titled or candidates
               if years and all(job.first <= year <= job.last for year in years)]
    return fitting if len(fitting) == 1 else (titled or candidates)


class _Line(object):
    """Where one line of the résumé sits."""

    def __init__(self, stretch, neutral, structural):
        self.stretch = stretch          # the jobs: none, one, or several (SHARED)
        self.neutral = neutral          # under a neutral heading
        self.structural = structural    # a heading or a job line


def _structure(lines, inside_sentence, jobs, neutral):
    """A _Line for each line. ``inside_sentence`` holds the indexes of the lines that continue
    an approved sentence: such a line is no job line, whatever it names."""
    setext = {}
    previous_blank = True
    for index, raw in enumerate(lines):
        below = lines[index + 1] if index + 1 < len(lines) else ""
        underline = _UNDERLINE.match(below)
        if (previous_blank and raw.strip() and underline and not _BULLET.match(raw)
                and not _HEADING.match(raw) and not _UNDERLINE.match(raw)):
            setext[index] = 1 if underline.group(1)[0] == "=" else 2
        previous_blank = not raw.strip() or bool(_HEADING.match(raw))

    stretch, level = (), 0          # the current job stretch and the level that ends it
    employer, employer_level = (), 0    # an employer heading shared by two or more roles
    heading_level, under_neutral = _NO_HEADING, False
    in_bullet = False
    found = []
    for index, raw in enumerate(lines):
        if index - 1 in setext:
            found.append(_Line(stretch, under_neutral, True))
            continue
        atx = _HEADING.match(raw)
        bold = _BOLD_LINE.match(raw)
        if atx:
            title, depth = _CLOSING_HASHES.sub("", atx.group(2)), len(atx.group(1))
        else:
            title, depth = raw, setext.get(index)
        if not raw.strip():
            in_bullet = False
        bullet = depth is None and (bool(_BULLET.match(raw))
                                    or (in_bullet and raw[:1] in (" ", "\t")))
        in_bullet = bullet or (in_bullet and depth is None and not bold and bool(raw.strip()))

        if depth is not None:
            if employer and depth <= employer_level:
                stretch, level, employer = (), 0, ()
            elif stretch and depth <= level:
                stretch, level = employer, employer_level
            heading_level, under_neutral = depth, _plain(title) in neutral

        starts = False
        if index not in inside_sentence and not bullet:
            line = _plain(title)
            years = _YEAR.search(line)
            named = _holding(line, jobs, "names")
            if named and (depth is not None or bold or years):
                stretch, level = tuple(_pick(line, named)), heading_level
                if len(named) > 1:
                    if tuple(named) != employer:
                        employer, employer_level = tuple(named), heading_level
                else:
                    employer = ()
                starts = True
            elif employer and years:
                role = _holding(line, employer, "titles")
                if role:
                    stretch = tuple(_pick(line, role))
                    level = depth if depth is not None else heading_level
                    starts = True
        found.append(_Line(stretch, under_neutral, starts or depth is not None))
    return found


def _rematched(text, starts, places, entries):
    """``claims.approved_spans`` again, on the text cut at headings and job lines, so that none
    of them joins the sentence before it or after it. Each such line is matched alone, the
    lines between two of them together, and both sides of one with it: a wrapped sentence's
    second line can look like a job line."""
    edges = [-1] + [at for at, place in enumerate(places) if place.structural] + [len(places)]
    stretches = set()
    for before, line, after in zip(edges, edges[1:], edges[2:]):
        stretches.update(((before + 1, line), (line, line + 1), (line + 1, after),
                          (before + 1, after)))
    ends = starts + [len(text)]
    return [(ends[first] + start, ends[first] + end, number)
            for first, last in stretches
            for start, end, number in claims.approved_spans(text[ends[first]:ends[last]], entries)]


# ---------------------------------------------------------------- the run

def run(declaration, resume):
    """Check one résumé. Never raises."""
    try:
        return _run(declaration, resume)
    except _Stop as stop:
        return barred._cannot(str(stop))
    except Exception:
        return barred.internal_error(barred._cannot("internal error"))


def _run(declaration, resume):
    label, paths, neutral = _declaration(declaration)
    base = os.path.dirname(declaration)
    jobs = _jobs(_table("jobs", base, paths["jobs"], optional=("names",)))
    known_jobs = set(job.ident for job in jobs)
    fact_jobs = {}
    for number, cell in _table("facts", base, paths["facts"]):
        if cell["job"] != "" and cell["job"] not in known_jobs:
            raise _Stop("%s:%d: job is not a jobs id" % (printed_path(paths["facts"]), number))
        fact_jobs[cell["id"]] = cell["job"]
    entries, links = _claims(os.path.join(base, paths["claims"]))

    # For each approved entry, the jobs of the facts it cites.
    belongs = {}
    for number, status, _prepared in entries:
        if status != "approved":
            continue
        name, cell = links[number]
        cited = record_check.refs_list(cell, ", ")
        if any(fact not in fact_jobs for fact in cited):
            raise _Stop("claim %s: facts names an id the facts table lacks" % printed_path(name))
        belongs[number] = set(fact_jobs[fact] for fact in cited) - set([""])

    shown = printed_path(resume)
    if resume.lower().endswith(".pdf"):
        raise _Stop("%s: --placement reads Markdown, and a PDF holds no headings" % shown)
    try:
        text = barred._read_text(resume, False)
    except barred._Dead as dead:
        raise _Stop("%s: %s" % (shown, dead.args[0]))
    if text.startswith("\ufeff"):
        text = text[1:]

    starts = claims._line_starts(text)
    lines = claims._LINE_BREAK.split(text)
    spans = claims.approved_spans(text, entries)

    def index_of(position):
        return bisect.bisect_right(starts, position) - 1

    def structure():
        inside_sentence = set()
        for start, end, _number in spans:
            inside_sentence.update(range(index_of(start) + 1, index_of(end - 1) + 1))
        return _structure(lines, inside_sentence, jobs, neutral)

    # Add the places the cuts uncover, longest first. Nothing found on the whole text is lost.
    covered = set()
    for start, end, _number in spans:
        covered.update(range(start, end))
    for start, end, number in sorted(_rematched(text, starts, structure(), entries),
                                     key=lambda span: (span[0] - span[1], span)):
        if covered.isdisjoint(range(start, end)):
            spans.append((start, end, number))
            covered.update(range(start, end))
    spans.sort()
    places = structure()

    faults = []
    unmapped = []
    counts = collections.Counter()
    order = [job.ident for job in jobs]

    def listed(idents):
        return ", ".join(printed_path(ident) for ident in order if ident in idents)

    for start, _end, number in spans:
        index = index_of(start)
        place = places[index]
        under = set(job.ident for job in place.stretch)
        mine = belongs[number]
        where = "%s:%d: claim %s" % (shown, index + 1, printed_path(links[number][0]))
        if under and not mine:
            counts["unplaced"] += 1
            faults.append("UNPLACED  %s: under %s, no job" % (where, listed(under)))
        elif under and not mine & under:
            counts["misplaced"] += 1
            faults.append("MISPLACED  %s: under %s, belongs to %s"
                          % (where, listed(under), listed(mine)))
        elif under:
            counts["shared" if len(under) > 1 else "under a job"] += 1
        elif place.neutral:
            counts["neutral"] += 1
        elif not mine:
            counts["unlinked"] += 1
        else:
            unmapped.append("DEAD  %s: has a job and sits under no job and no neutral heading"
                            % where)

    other = 0
    for index, place in enumerate(places):
        if not place.stretch or place.structural:
            continue
        marker = _BULLET.match(lines[index])
        first = starts[index] + (marker.end() if marker else 0)
        if any(unicodedata.category(text[at])[0] in "LN" and at not in covered
               for at in range(first, starts[index] + len(lines[index]))):
            other += 1

    names = ("under a job", "misplaced", "unplaced", "shared", "neutral", "unlinked")
    out = faults + ["found %d, %s, other lines %d" % (
        sum(counts[name] for name in names),
        ", ".join("%s %d" % (name, counts[name]) for name in names), other)]
    if other:
        out.append("run claims on this file for the other lines")
    dead = list(unmapped)
    # A sentence with a job, found under a job or a shared stretch, rightly or not.
    if not counts["under a job"] + counts["misplaced"] + counts["shared"]:
        dead.append("DEAD  %s: no sentence with a job was found under a job" % shown)
    out.extend(dead)
    code = 2 if dead else 1 if faults else 0
    return barred.Result(code, True, text="".join(line + "\n" for line in out))
