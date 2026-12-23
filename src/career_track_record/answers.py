"""Standing answers check: read record/standing-answers.csv and count what it would fill.

The behaviour is stated in docs/specs/standing-answers.md (revision 2, signed, and revisions 3
(signed) and 4 (signed 2026-12-23)). In short: every row is checked against the rules. A row that
breaks one is refused,
naming its line and key; so is a row whose key an earlier row already
uses. Every other row is filled (approved by the person, in date, not
a kind that is never filled, and, for a per_company row, keyed to the application's company),
left open (an OPEN row, which holds no answer) or asked (the
person answers or confirms it); filled, asked, left open and refused add up to the rows.
``expired`` counts, beside them, the APPROVED rows whose expires_on day has come, which read
as CONFIRM again and are among the asked. Each is named on its own line, so an expiry is never
silent.

It reads one file, writes nothing and reads no other part of the record: a per_claim row's
claim id is checked for its form only. Exit 0 when no row is refused, 1 when any row is, 2 when
the file cannot be read."""

import collections
import datetime
import re

from career_track_record import tables
from career_track_record.barred import printed_path

FILE_NAME = "record/standing-answers.csv"
COLUMNS = ("key", "question_pattern", "answer_type", "answer", "scope", "status",
           "approved_by", "approved_on", "expires_on", "source", "note")
ANSWER_TYPES = ("text", "yes_no", "number", "date", "choice")
SCOPES = ("all", "per_company", "per_application", "per_claim")
STATUSES = ("APPROVED", "CONFIRM", "OPEN", "PERSON")
APPROVER = "person"
NEVER_FILLED_WORDS = ("pay", "salary", "salaries", "payroll", "compensation", "referrer",
                      "referral", "referred")
_DAY = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}\Z")
_CLAIM_ID = re.compile(r"record/claims\.csv#[A-Za-z0-9][A-Za-z0-9._-]*\Z")
_WORD = re.compile(r"[^\W\d_]+")
COMPANY_KEY_PREFIX = "per_company:"

Result = collections.namedtuple("Result", "exit_code ran text error")
Row = collections.namedtuple("Row", "line key verdict reason expired_on")


def day(value):
    """The date a YYYY-MM-DD cell names, or None when it names no real day."""
    if not _DAY.match(value):
        return None
    try:
        return datetime.date(int(value[:4]), int(value[5:7]), int(value[8:]))
    except ValueError:
        return None


def _words(cell):
    """The words of a cell (revision 4): its runs of letters in lower case, and the parts of
    each run of the cell as written that is cut between a lower-case and an upper-case letter."""
    words = set(_WORD.findall(cell.lower()))
    for run in _WORD.findall(cell):
        cuts = [i for i in range(1, len(run)) if run[i - 1].islower() and run[i].isupper()]
        words.update(run[a:b].lower() for a, b in zip([0] + cuts, cuts + [len(run)]))
    return words


def _never_filled(cells):
    """True for a row that is never filled from the table (rule 5): anything per_application,
    anything OPEN, and any row whose key or question_pattern holds one of
    NEVER_FILLED_WORDS as a whole word. Words are the runs of letters of the lower-cased
    cell, as before, plus the parts of a run of the cell as written that is cut between a
    lower-case and an upper-case letter: expected_pay and desiredSalary hold a word,
    desiredsalary does not."""
    words = _words(cells["key"]) | _words(cells["question_pattern"])
    return (cells["scope"] == "per_application" or cells["status"] == "OPEN"
            or any(word in words for word in NEVER_FILLED_WORDS))


def _company_matches(cells, company):
    """True for a per_company row that may be filled for the application's ``company``
    (rule J, revision 3): its key is ``per_company:<name>``, and <name>, the part after the
    first colon, equals ``company`` with letter case ignored. A bare per_company key, a key
    naming another company, or no ``company`` at all (None) is False: the row is asked."""
    if company is None or not cells["key"].startswith(COMPANY_KEY_PREFIX):
        return False
    name = cells["key"].split(":", 1)[1]
    return name.casefold() == company.casefold()


def _refusal(cells, today):
    """The reason a row is refused, or None when it is accepted, judged on the day
    ``today``. Rules 1, 2, 3 and 6, and the dates rule 3 and rule 4 need."""
    if cells["key"] == "":
        return "key is empty"
    if cells["answer_type"] not in ANSWER_TYPES:
        return "answer_type %s is not one of %s" % (_shown(cells["answer_type"]),
                                                     ", ".join(ANSWER_TYPES))
    if cells["scope"] not in SCOPES:
        return "scope %s is not one of %s" % (_shown(cells["scope"]), ", ".join(SCOPES))
    if cells["scope"] == "per_claim" and not _CLAIM_ID.match(cells["source"]):
        return ("scope per_claim needs a claim id in source, as record/claims.csv#<id>; "
                "a per_claim answer never travels alone")
    status = cells["status"]
    if status not in STATUSES:
        return "status %s is not one of %s" % (_shown(status), ", ".join(STATUSES))
    if status == "APPROVED":
        if cells["approved_by"] == "":
            return "APPROVED needs approved_by"
        if cells["approved_by"] != APPROVER:
            return ("APPROVED by %s: only a row approved by %s counts as APPROVED; "
                    "an agent may only draft a row as CONFIRM"
                    % (_shown(cells["approved_by"]), APPROVER))
        if cells["approved_on"] == "":
            return "APPROVED needs approved_on"
    if status == "OPEN" and cells["answer"] != "":
        return "OPEN holds no answer; an open answer is never guessed"
    if status == "PERSON" and cells["answer"] != "":
        return "PERSON is left blank for the person each time"
    if cells["approved_on"] != "" and day(cells["approved_on"]) is None:
        return "approved_on %s is not a day as YYYY-MM-DD" % _shown(cells["approved_on"])
    if cells["expires_on"] != "" and day(cells["expires_on"]) is None:
        return "expires_on %s is not a day as YYYY-MM-DD" % _shown(cells["expires_on"])
    if status == "APPROVED" and cells["answer"] == "":
        return "APPROVED needs an answer"
    approved = day(cells["approved_on"]) if cells["approved_on"] else None
    expires = day(cells["expires_on"]) if cells["expires_on"] else None
    if approved is not None and expires is not None and approved > expires:
        return "approved_on %s is after expires_on %s" % (cells["approved_on"],
                                                          cells["expires_on"])
    if approved is not None and approved > today:
        return "approved_on %s is later than today, %s" % (cells["approved_on"],
                                                           today.isoformat())
    return None


def _shown(value):
    """A cell as printed in a line of output: quoted, cut at 40 characters, on one line, so a
    key or cell holding a line break or a long text never breaks the line it is printed in.
    Control and format characters are printed as escapes, so a cell cannot move or reorder
    the terminal. Escaped after the cut, which counts the cell's own characters and can then
    never split an escape in half."""
    one_line = " ".join(value.split())
    cut = "..." if len(one_line) > 40 else ""
    return '"%s%s"' % (printed_path(one_line[:40]), cut)


def judge(cells, today, company=None):
    """(verdict, reason, expired day) of one row's cells. The verdict is refused, filled,
    asked or open (an accepted OPEN row); the four never overlap. The expired day is set for
    an APPROVED row whose expires_on is ``today`` or earlier: expires_on is the first day the
    row is asked again, so such a row is asked, and counted as expired beside the four.
    ``company`` is the application's company, or None; a per_company row is filled only when
    its key names that company (rule J)."""
    reason = _refusal(cells, today)
    if reason is not None:
        return "refused", reason, None
    if cells["status"] == "OPEN":
        return "open", None, None
    expires = day(cells["expires_on"]) if cells["expires_on"] else None
    expired = (cells["expires_on"] if cells["status"] == "APPROVED" and expires is not None
               and expires <= today else None)
    if (cells["status"] == "APPROVED" and expired is None and not _never_filled(cells)
            and (cells["scope"] != "per_company" or _company_matches(cells, company))):
        return "filled", None, None
    return "asked", None, expired


def rows_of(path):
    """(header, [(line, cells)]) of the table at ``path``; raises tables.TableError in plain
    words when it cannot be read or a column is missing."""
    table = tables.load(path)
    name = printed_path(path)
    if table.reason is not None:
        raise tables.TableError("%s cannot be read: %s" % (name, table.reason))
    if table.ragged:
        number, fields = table.ragged[0]
        raise tables.TableError("%s line %d has %d cells where the header has %d"
                                % (name, number, len(fields), len(table.header)))
    for column in COLUMNS:
        count = table.header.count(column)
        if count != 1:
            raise tables.TableError("%s %s column %s" % (
                name, "has no" if count == 0 else "names twice the", column))
    found = []
    for number, fields in table.rows:
        cells = dict((column, fields[table.header.index(column)]) for column in COLUMNS)
        found.append((number, cells))
    return table.header, found


def _today():
    """The UTC day, which an expiry is judged against. Tests fix it."""
    return datetime.datetime.now(datetime.timezone.utc).date()


def run(path, today=None, company=None):
    """Check the standing answers table at ``path`` on the day ``today`` (a datetime.date;
    the UTC day when None), for an application to ``company`` (None when no company is
    named, so every per_company row is asked). Returns a Result; ``text`` ends with the count
    line."""
    if today is None:
        today = _today()
    try:
        _header, found = rows_of(path)
    except tables.TableError as exc:
        return Result(2, False, "", "cannot run: %s" % " ".join(str(exc).split()))
    rows = []
    first_line = {}
    for number, cells in found:
        key = cells["key"]
        if key != "" and key in first_line:
            rows.append(Row(number, key, "refused", "key %s is already on line %d; a key is "
                            "used once" % (_shown(key), first_line[key]), None))
            continue
        if key != "":
            first_line[key] = number
        verdict, reason, expired = judge(cells, today, company)
        rows.append(Row(number, key, verdict, reason, expired))
    lines = []
    for row in rows:
        if row.verdict == "refused":
            lines.append("REFUSED line %d %s: %s" % (row.line, _shown(row.key), row.reason))
    for row in rows:
        if row.expired_on is not None:
            lines.append("EXPIRED %s: expires_on %s has come; it reads as CONFIRM again and "
                         "is asked, not filled" % (_shown(row.key), row.expired_on))
    counts = (len([r for r in rows if r.verdict == "filled"]),
              len([r for r in rows if r.verdict == "asked"]),
              len([r for r in rows if r.verdict == "open"]),
              len([r for r in rows if r.expired_on is not None]),
              len([r for r in rows if r.verdict == "refused"]))
    lines.append("answers %s: filled %d, asked %d, left open %d, expired %d, refused %d"
                 % ((printed_path(path),) + counts))
    return Result(1 if counts[4] else 0, True, "\n".join(lines) + "\n", None)
