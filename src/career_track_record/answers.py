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
the file cannot be read.

``answers form APPLICATION`` (standing-answers.md revision 5, signed 2026-12-24) is the other
subcommand: it reads one application's form-questions.txt and says, question by question, which
has a saved answer. It writes nothing and opens no connection; section ``form`` below holds it."""

import collections
import datetime
import os
import re
import unicodedata

from career_track_record import (application, claims, find_lines, linked, record_check, storage,
                                 tables)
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
    # An answer that shows nothing is refused as an empty one is (rule 3), here so that check
    # and form refuse the same rows. Last, so a row with another fault keeps that reason.
    if status == "APPROVED" and _blank(cells["answer"]):
        return "APPROVED needs an answer"
    return None


def _shown(value):
    """A cell as printed in a line of output: quoted, cut at 40 characters, on one line, so a
    key or cell holding a line break or a long text never breaks the line it is printed in.
    Runs of spaces and line breaks inside it print as one space. A space or line break at its
    start prints as one space inside the quotes, and so does one at its end, unless the cut
    applies, when the "..." stands at the end. A cell of only spaces prints as one space.
    Control and format characters are printed as escapes, so a cell cannot move or reorder
    the terminal. Escaped after the cut, which counts the cell's own characters and can then
    never split an escape in half."""
    body = " ".join(value.split())
    if body == "":
        return '" "' if value else '""'
    lead = " " if value[:1].isspace() else ""
    cut = "..." if len(body) > 40 else ""
    end = " " if cut == "" and value[-1:].isspace() else ""
    return '"%s%s%s%s"' % (lead, printed_path(body[:40]), end, cut)


# Characters that show nothing but are not separators, controls or marks: the Hangul fillers,
# and the braille blank. Listed one by one because their categories (Lo, So) also hold letters
# and symbols, so no category can name them.
_SHOWS_NOTHING = frozenset("\u115f\u1160\u3164\uffa0\u2800")


def _blank(answer):
    """True when an answer shows nothing a person can see: every character is a separator or
    a control or format character (Unicode categories Z and C), a combining mark (Mn, Me) or
    one of _SHOWS_NOTHING. So an empty cell, spaces, a line break, a zero-width space or a
    lone combining mark all count. A letter with a combining mark on it is not blank, because
    the letter is visible. One helper for check and form, so the two never disagree. Trade-off:
    a mark with no letter under it reads as blank; revisit if a visible symbol lands here."""
    for ch in answer:
        category = unicodedata.category(ch)
        if not (category[0] in "CZ" or category in ("Mn", "Me") or ch in _SHOWS_NOTHING):
            return False
    return True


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


# ---------------------------------------------------------------- form (revision 5)

FORM_FILE_NAME = "form-questions.txt"


class FormError(Exception):
    """The form run cannot run; the message is one line and already starts ``cannot run:``."""


def _hyphened(text):
    """A company or key name as rule 6 reads it (revisions 5 and 7): letter case ignored,
    spaces at the start or end dropped, each run of spaces one hyphen. Both sides go through
    it. ``check`` does not read spaces this way, so this is kept apart from
    ``_company_matches``, which check's rule J still uses."""
    return re.sub(" +", "-", text.strip(" ")).casefold()


def _company_keyed(cells, company):
    """True for a per_company row keyed to ``company`` (rule 6). No Company line (None) matches
    nothing, so the row is listed as not saved for this company."""
    if company is None or not cells["key"].startswith(COMPANY_KEY_PREFIX):
        return False
    return _hyphened(cells["key"].split(":", 1)[1]) == _hyphened(company)


def _held(pattern, question):
    """True when the question holds the saved pattern, matched as find-lines matches a word.
    A pattern find-lines refuses to search for (empty, or only the star) is never held: its
    question is listed as not holding the pattern."""
    try:
        matches = find_lines._matcher(pattern)
    except find_lines.CannotRun:
        return False
    return matches(claims.prepare_control(question))


def _list_bytes(list_path):
    """The bytes of the .csv claims list, or the FormError for one that cannot be read."""
    data, code = record_check.read_source(list_path)
    if code is not None:
        raise FormError("cannot run: record/claims.csv cannot be read; check that it is a file "
                        "you can open, and run again")
    return data


def _claim_ids(list_path):
    """{entry number: id cell} of the claims list, numbered as claims numbers its entries. A
    blank id is left out. ``claims.entry_links`` names a blank id by its row number, and a row
    number is not an id: a per_claim row must never match one. The numbering is copied here
    because entry_links is the only reader of these cells and it carries that fallback.
    A text claims list (not .csv) has no id cells, so it has no ids: {} is returned before
    the list is read, as approve._is_csv decides it.
    TODO(claims-ids): a public reader of the id cell would replace this copy."""
    if not list_path.lower().endswith(".csv"):
        return {}
    data = _list_bytes(list_path)
    found = {}
    number = 0
    for row_number, row in enumerate(claims._csv_cells(data, claims.LAYOUT_COLUMNS,
                                                       "claims.csv"), 1):
        # The same rows entry_links skips: the BOM is dropped from the first line, as
        # _parse_list drops it, and blank, comment and quote or statement rows take no number.
        line = "\t".join((row["status"], row["sentence"], row["source"], row["note"]))
        if row_number == 1 and line.startswith("\ufeff"):
            line = line[1:]
        stripped = line.strip()
        if (stripped == "" or stripped[0] == "#"
                or row["status"].strip().lower() in ("quote", "statement")):
            continue
        number += 1
        if row["id"].strip():
            found[number] = row["id"].strip()
    return found


def _questions(data):
    """[(question, key)] of form-questions.txt, in file order; key is as written, spaces and
    all, and "" when the line gives none or only spaces. ``_row_of`` finds its row.
    Blank lines and lines starting with # are skipped (rule M). Raises FormError for a
    file that is not UTF-8 (a byte order mark is accepted) or a line with a second tab. The
    second tab is checked after the skips, so a comment with two tabs is only a comment."""
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise FormError("cannot run: %s is not UTF-8 text; save it as UTF-8 and run again"
                        % FORM_FILE_NAME)
    questions = []
    for number, line in enumerate(text.split("\n"), 1):
        if line.endswith("\r"):
            line = line[:-1]
        if line.strip() == "" or line.startswith("#"):
            continue
        if line.count("\t") > 1:
            raise FormError("cannot run: %s line %d has more than one tab; keep the question "
                            "and one key, and run again" % (FORM_FILE_NAME, number))
        question, _tab, key = line.partition("\t")
        questions.append((question, key if key.strip() else ""))
    return questions


def _clean_key(key):
    """``key`` without its stray spaces: those around it and, in a per_company key, those
    around the company name, which rule 6 drops too."""
    key = key.strip()
    if key.startswith(COMPANY_KEY_PREFIX):
        return COMPANY_KEY_PREFIX + key[len(COMPANY_KEY_PREFIX):].strip()
    return key


def _row_of(key, rows):
    """The row a line's key finds, or None; ``rows`` maps each key to its first row. Keys are
    paired without their stray spaces (``_clean_key``), so a stray space in the file or the
    table still pairs; one such row is taken. Of several, two count: the exact row, whose key
    is the line's byte for byte, and the clean row, whose key has no stray space. With only one
    of the two, it is taken; with neither, None, since a guess could give the answer of a row
    the person did not mean. With both, the clean row, unless one of them is not APPROVED: that
    one decides. A line spaced unlike both rows has no exact row, so the clean row is taken even
    beside a twin that is not APPROVED.
    Trade-off: when neither is APPROVED, a PERSON or OPEN row, which prints no answer, goes
    before a CONFIRM one, and otherwise the exact row. Revisit if a table needs such twins."""
    if key == "":
        return None
    wanted = _clean_key(key)
    near = [row for name, row in rows.items() if _clean_key(name) == wanted]
    if len(near) == 1:
        return near[0]
    exact, clean = rows.get(key), rows.get(wanted)
    if clean is None:
        return exact
    if exact is None or exact is clean:
        return clean
    held = [row for row in (exact, clean) if row["status"] != "APPROVED"]
    if not held:
        return clean
    silent = [row for row in held if row["status"] in ("PERSON", "OPEN")]
    return (silent or held)[0]


def _judge(question, key, row, today, company, approved_ids):
    """(kind, detail) for one question, in the order of revision 5 rule N: the first rule that
    fits decides. kind is ``found``, ``confirm`` or ``needs``. The detail is the list of
    ``because`` reasons for ``confirm``, the ``why`` reason for ``needs`` and None for
    ``found``. ``row`` is what ``_row_of`` found for ``key``; a key's words are read only when
    its row exists (rule 2)."""
    if key == "":
        return "needs", "no saved answer is paired with it"
    words = set(_words(question))
    if row is not None:
        words |= _words(row["key"]) | _words(row["question_pattern"])
    if words & set(NEVER_FILLED_WORDS):
        return "needs", "a pay or referrer question"
    if row is None:
        return "needs", 'no row has the key "%s"' % printed_path(key.strip())
    if _refusal(row, today) is not None:
        return "needs", "that row breaks a rule; run answers check"
    status = row["status"]
    if status == "PERSON":
        return "needs", "you answer this each time"
    if status == "OPEN":
        return "needs", "nobody knows yet"
    if row["scope"] == "per_application":
        return "needs", "asked for each application"
    if row["scope"] == "per_company" and not _company_keyed(row, company):
        return "needs", "not saved for this company"
    if row["scope"] == "per_claim" and row["source"].split("#", 1)[1] not in approved_ids:
        return "needs", "its claim is not approved"
    # A blank answer is not saved, whatever it shows. Only a CONFIRM row gets here with one:
    # _refusal has already stopped a blank APPROVED row.
    if _blank(row["answer"]):
        return "needs", "no answer is saved"
    because = []
    if not _held(row["question_pattern"], question):
        because.append('the saved pattern "%s" is not in the question'
                       % printed_path(row["question_pattern"]))
    if status == "CONFIRM":
        because.append("the answer is a draft")
    expires = day(row["expires_on"]) if row["expires_on"] else None
    if status == "APPROVED" and expires is not None and expires <= today:
        because.append("the answer expired on %s" % row["expires_on"])
    if because:
        return "confirm", because
    return "found", None


def _within(path, root):
    """True when ``path`` is ``root`` or lies below it. Both must be resolved already
    (os.path.realpath), so no link can make a path look inside a folder it is not in."""
    try:
        return os.path.commonpath([path, root]) == root
    except ValueError:
        # On Windows two drives have no common path, so neither is inside the other.
        return False


def _refuse_leaving_layout(path, folder):
    """Raise FormError when the application's layout.txt is a link whose end lies outside the
    application folder (standing-answers spec, revision 9). application() reads that file, through
    storage.refuse_newer_holding, before any other check, so this runs before it: a higher layout
    number behind such a link gets this line, not the layout message. The application is named
    as application() names it. Trade-off: a layout.txt that leads to nothing inside the folder is
    not refused here, because nothing reads through it."""
    named = str(path)
    if not os.path.isdir(named):
        named = os.path.join(folder, "applications", named)
    app = os.path.abspath(named)
    if linked.leads_out_of(os.path.join(app, storage.LAYOUT_FILE), app):
        raise FormError("cannot run: layout.txt cannot be read; check that it is a file you can "
                        "open, and run again")


def _form(path, environ, today):
    """The Result of ``answers form``, or a FormError. Nothing is written."""
    # The configured record folder, as find_lines._left_out takes it: the application must sit
    # in it, or the check would compare a folder with itself and print another record's answers.
    folder = application.default_folder(environ)[0]
    _refuse_leaving_layout(path, folder)
    _record, app = application.application(path, environ, folder)
    shown = printed_path(str(path))
    # The application folder itself is followed, not only the folder above it:
    # applications/NAME may be a link into another record folder, whose questions would then
    # get this record's answers. The applications folder is followed too, and must still lie
    # inside this record folder: a link there into another record would make the two
    # resolved parents agree. It is judged and read where it resolves, so a link changed
    # after the check is not followed; the lines still name it as ``app``.
    real = os.path.realpath(app)
    record = folder
    record_real = os.path.realpath(record)
    apps_real = os.path.realpath(os.path.join(record_real, "applications"))
    if os.path.dirname(real) != apps_real or not _within(apps_real, record_real):
        raise FormError("cannot run: %s is not an application in this record folder" % shown)
    # A file the run reads from the application folder must resolve inside it. Trade-off: a
    # posting or questions file kept behind a link out of the folder is refused, not read;
    # copy it into the folder to use it. Revisit if a shared questions file has to stay outside.
    if not _within(os.path.realpath(os.path.join(real, "posting.md")), real):
        raise FormError("cannot run: posting.md cannot be read; check that it is a file you can "
                        "open, and run again")
    storage.refuse_newer_holding(record)
    list_path = storage.claims_paths(record)[0]
    if not os.path.isfile(list_path):
        raise FormError("cannot run: there is no claims list in the record folder %s; have your "
                        "AI app propose sentences, approve them with track-record approve, then "
                        "run again" % printed_path(record))
    if not _within(os.path.realpath(os.path.join(real, FORM_FILE_NAME)), real):
        raise FormError("cannot run: %s cannot be read; check that it is a file you can open, "
                        "and run again" % FORM_FILE_NAME)
    data, code = record_check.read_source(os.path.join(real, FORM_FILE_NAME))
    if code == "missing":
        raise FormError("cannot run: no %s in %s; save the form's questions there, one to a "
                        "line, and run again" % (FORM_FILE_NAME, printed_path(app)))
    if code is not None:
        raise FormError("cannot run: %s cannot be read; check that it is a file you can open, "
                        "and run again" % FORM_FILE_NAME)
    questions = _questions(data)
    # Answers are printed from this table, so it must resolve inside this record folder:
    # record/ or the file may be a link into another record. Trade-off: a table kept outside
    # the folder behind a link is refused too. Revisit if one has to be shared that way.
    table = os.path.join(record, FILE_NAME)
    if not _within(os.path.realpath(table), record_real):
        raise FormError("cannot run: %s cannot be read; check that it is a file you can open, "
                        "and run again" % FILE_NAME)
    _header, found = rows_of(table)
    # The claim reader words an unopened list its own way, so a .csv list is tried before it.
    if list_path.lower().endswith(".csv"):
        _list_bytes(list_path)
    entries, _sentences = claims.current_entries_and_sentences(list_path)
    ids = _claim_ids(list_path)
    # Approved and not withdrawn: current_entries gives a withdrawn approval its own status.
    approved_ids = set(ids[number] for number, status, _prepared in entries
                       if status == "approved" and number in ids)
    rows = {}
    for _number, cells in found:
        if cells["key"] != "" and cells["key"] not in rows:
            rows[cells["key"]] = cells
    # The Company line of posting.md, read as status reads it; a missing one is None.
    company = application.meta(real).get("company") or None
    out = []
    counts = {"found": 0, "confirm": 0, "needs": 0}
    bad = False
    for number, (question, key) in enumerate(questions, 1):
        row = _row_of(key, rows)
        kind, detail = _judge(question, key, row, today, company, approved_ids)
        counts[kind] += 1
        # Exit 1 follows the keys the lines give, whatever reason decided the line.
        if key != "" and (row is None or _refusal(row, today) is not None):
            bad = True
        if kind == "found":
            out.append("saved answer found %d: %s" % (number, printed_path(question)))
            out.append("    key: %s" % printed_path(row["key"]))
            out.append("    answer: %s" % printed_path(row["answer"]))
        elif kind == "confirm":
            out.append("to confirm %d: %s" % (number, printed_path(question)))
            out.append("    key: %s" % printed_path(row["key"]))
            out.append("    answer: %s" % printed_path(row["answer"]))
            out.extend("    because: %s" % reason for reason in detail)
        else:
            out.append("needs you %d: %s" % (number, printed_path(question)))
            out.append("    why: %s" % detail)
    if questions:
        out.append("form %s: %d questions: saved answer found %d, to confirm %d, needs you %d"
                   % (printed_path(app), len(questions), counts["found"], counts["confirm"],
                      counts["needs"]))
    else:
        out.append("form %s: 0 questions" % printed_path(app))
    return Result(1 if bad else 0, True, "\n".join(out) + "\n", None)


def form(path, environ, today=None):
    """The Result of ``answers form APPLICATION``: which of the application's form questions
    have a saved answer, which to confirm and which need the person. ``today`` (a datetime.date,
    the UTC day when None) judges expiry, as it does for check."""
    if today is None:
        today = _today()
    try:
        return _form(path, environ, today)
    except FormError as exc:
        return Result(2, False, "", str(exc))
    except application.SavedFolderMissing as exc:
        # Ahead of the general clause, which would escape the folder's path a second time.
        return Result(2, False, "", "cannot run: %s" % exc)
    except tables.TableError as exc:
        # rows_of has already printed the table's path, so it is not escaped a second time.
        return Result(2, False, "", "cannot run: %s" % " ".join(str(exc).split()))
    except (application.ApplicationError, find_lines.CannotRun, storage.StorageError,
            claims.ListError, OSError, UnicodeError) as exc:
        return Result(2, False, "", "cannot run: %s"
                      % printed_path(" ".join(str(exc).split())))
