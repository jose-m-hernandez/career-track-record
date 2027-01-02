"""The decision trail: one append-only CSV per application, ``trail.csv`` in its folder.

Each row says who did or decided what, when, why and on what evidence. Rows are only ever
added at the end: a row once written is never changed or removed. A correction is a new row
of kind ``correction`` whose ``corrects`` names an earlier row. A row holding a person's own
words is written ``pending-confirm`` until the person confirms the exact text; confirming adds
a new correction row with ``confirmed`` set to ``yes``, actor ``person`` and the fixed why
CONFIRM_WHY, and the quoted row stays as written. Such a row waits until the earliest of
those confirmation rows; any other row that corrects it is a correction, never its
confirmation. The trail is a plain file the person owns: the reader shows a row it did not
expect as unconfirmed, but it cannot prove that the file was not edited by hand.

The file is a table of the record (docs/specs/storage.md section 4): UTF-8 with a byte order
mark, CRLF line ends, and the formula guard of tables.py on every cell. Nothing here sends or
exports anything; the trail stays in the application folder. Behaviour:
docs/specs/decision-trail.md: revision 1 is signed (sha256 73b0ba104f7c...), and its appended
Revision 2 is the unsigned part.
"""

import datetime
import hashlib
import os
import re
import sys

from career_track_record import __version__, linked, storage, tables
from career_track_record.barred import printed_path

FILE = "trail.csv"
COLUMNS = ("id", "when", "actor", "kind", "what", "why", "evidence", "sha256", "from", "to",
           "refs", "corrects", "confirmed")
KINDS = ("decision", "fact-given", "change", "check", "approval", "source", "correction",
         "extra-step")
CONFIRMED = ("yes", "pending-confirm")
PERSON = "person"
AGENT = "agent"
CONFIRM_WHY = "the person confirmed the exact words"
# The why of a row when none was given: the trail never makes up a reason.
NOT_STATED = "not stated"

# The line breaks str.splitlines splits on; a CRLF pair is one break.
_BREAK = re.compile("\r\n|[\n\r\x0b\x0c\x1c\x1d\x1e\x85\u2028\u2029]")
_ACTOR = re.compile(r"(?:person|agent|tool track-record [^\s]+)")
_ID = re.compile(r"T([0-9]{4,})")
_WHEN = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z")


class TrailError(Exception):
    """The trail refused a row, or cannot be read; the message is plain words for the person."""


def tool_actor():
    """The actor of a row a track-record command writes by itself."""
    return "tool track-record %s" % __version__


def _now():
    return datetime.datetime.now(datetime.timezone.utc)


def when_text(moment):
    """An ISO 8601 UTC time to the second, such as 2026-12-20T15:04:05Z."""
    return moment.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def flatten(cell):
    """The cell on one line: each line break becomes one space."""
    return _BREAK.sub(" ", str(cell))


def ident(number):
    """The id of the row at ``number`` (1 for the first row): T0001, T0002 and so on."""
    return "T%04d" % number


def path_of(folder):
    return os.path.join(folder, FILE)


def _evidence_sha256(folder, evidence):
    """The sha256 of the evidence file when ``evidence`` names a file that exists, else empty.
    A relative path is read from the application folder."""
    if not evidence:
        return ""
    path = evidence if os.path.isabs(evidence) else os.path.join(folder, evidence)
    if not os.path.isfile(path):
        return ""
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 16), b""):
            digest.update(block)
    return digest.hexdigest()


def read(folder):
    """The rows of the folder's trail, oldest first, each a dict of COLUMNS. A missing trail
    is an empty list. A trail that is damaged (not a table, a wrong header, a row with too
    few or too many cells, an id out of order, an unknown kind or confirmed value, a
    correction of a row that is not before it) raises TrailError naming the line."""
    path = path_of(folder)
    if not os.path.lexists(path):
        return []
    table = tables.load(path)
    if table.reason is not None:
        raise TrailError("%s cannot be read: %s" % (FILE, table.reason))
    if list(table.header) != list(COLUMNS):
        raise TrailError("%s line 1: the header is not the %d trail columns in order (%s)"
                         % (FILE, len(COLUMNS), ", ".join(COLUMNS)))
    if table.ragged:
        number, fields = table.ragged[0]
        raise TrailError("%s line %d has %d cells where the header has %d; the file was "
                         "changed by hand, so put the line back as it was"
                         % (FILE, number, len(fields), len(COLUMNS)))
    rows = []
    seen = set()
    for position, (number, fields) in enumerate(table.rows, 1):
        row = dict(zip(COLUMNS, fields))
        problem = _row_problem(row, position, seen)
        if problem:
            raise TrailError("%s line %d: %s; the file was changed by hand, so put the line "
                             "back as it was" % (FILE, number, problem))
        seen.add(row["id"])
        rows.append(row)
    return rows


def _real_time(text):
    """Whether ``text`` is a real UTC instant written as when_text writes it, such as
    2026-12-20T15:04:05Z: the right shape, and a month, day and time that exist."""
    if not _WHEN.fullmatch(text):
        return False
    try:
        datetime.datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        return False
    return True


def _row_problem(row, position, seen):
    # A refused cell is by definition not what was expected, so it is printed with its control
    # and format characters escaped: the refusal must not move or reorder the terminal.
    if row["id"] != ident(position):
        return "the id is %s where %s comes next" % (printed_path(row["id"]) or "empty",
                                                     ident(position))
    if not _real_time(row["when"]):
        return "the time is not an ISO 8601 UTC time"
    if not _ACTOR.fullmatch(row["actor"]):
        return "the actor is not person, agent or a track-record tool"
    if row["kind"] not in KINDS:
        return "the kind %s is not one of %s" % (printed_path(row["kind"]) or "(empty)",
                                                 ", ".join(KINDS))
    if not row["what"].strip():
        return "the what cell is empty"
    if row["confirmed"] not in CONFIRMED:
        return ("confirmed is %s, not yes or pending-confirm"
                % (printed_path(row["confirmed"]) or "empty"))
    if row["corrects"] and row["corrects"] not in seen:
        return "it corrects %s, which is not an earlier row" % printed_path(row["corrects"])
    if row["corrects"] and row["kind"] != "correction":
        return "it names a row in corrects but its kind is not correction"
    if any(_BREAK.search(cell) for cell in row.values()):
        return "a cell holds a line break"
    return None


def is_confirmation(row, by_id):
    """Whether ``row`` confirms the row it corrects: kind correction, ``corrects`` names a row
    written pending-confirm, confirmed yes, actor person and why CONFIRM_WHY, as
    ``trail confirm`` writes it."""
    target = by_id.get(row["corrects"])
    return (row["kind"] == "correction" and target is not None
            and target["confirmed"] == "pending-confirm" and row["confirmed"] == "yes"
            and row["actor"] == PERSON and row["why"] == CONFIRM_WHY)


def confirmed_by(rows):
    """{id: the id of its earliest confirmation row}, for rows written pending-confirm that
    a confirmation row (is_confirmation) corrects. A later row, of any actor, never takes
    its place."""
    by_id = dict((row["id"], row) for row in rows)
    found = {}
    for row in rows:
        if is_confirmation(row, by_id) and row["corrects"] not in found:
            found[row["corrects"]] = row["id"]
    return found


def corrected_by(rows):
    """{id: [ids of the later rows that correct it and are not its confirmation]}."""
    confirmations = set(confirmed_by(rows).values())
    found = {}
    for row in rows:
        if row["corrects"] and row["id"] not in confirmations:
            found.setdefault(row["corrects"], []).append(row["id"])
    return found


def states(rows):
    """{id: the row's state}. A row written pending-confirm is yes once a confirmation row
    corrects it and pending-confirm until then, whatever else corrects it. Any other row's
    state is its own confirmed cell: a correction, quoted or not, never changes it."""
    confirmed = confirmed_by(rows)
    found = dict((row["id"], row["confirmed"]) for row in rows)
    for quoted in found:
        if found[quoted] == "pending-confirm" and quoted in confirmed:
            found[quoted] = "yes"
    return found


def append(folder, kind, what, why="", evidence="", from_="", to="", refs="", corrects="",
           confirmed="yes", actor=PERSON, clock=None, evidence_sha256=""):
    """Add one row at the end of the folder's trail and return its id. Raises TrailError, in
    plain words, for an unknown kind, an empty what, a corrects that names no row or a row
    still waiting for confirmation, an unknown actor or confirmed value, a quoted correction,
    or a damaged trail. A line break in any cell is written as one space. Nothing already in
    the file is changed. ``evidence_sha256``, when a command gives it, is the digest of the
    evidence as that command read it and is written in place of one read now: the file may
    have changed since, and the row would then name bytes the command never used."""
    return _add(folder, kind, what, why, evidence, from_, to, refs, corrects, confirmed, actor,
                clock, confirming=False, evidence_sha256=evidence_sha256)


class LinkedError(Exception):
    """trail.csv is a link that a new row would replace, or one that leads to no file. The
    message is the end of the warning a command that had already done its step prints."""

    def __init__(self, path, dead):
        start = "warning: the step was done, but its row could not be added to %s: " % FILE
        Exception.__init__(self, linked.said("20" if dead else "19", path, start=start))
        self.path = path
        self.dead = dead

    def line(self, command):
        """The line ``note`` or ``trail confirm`` prints."""
        numbers = {"note": ("15", "16"), "trail confirm": ("17", "18")}[command]
        return linked.said(numbers[1 if self.dead else 0], self.path)


class LinkedOutError(Exception):
    """trail.csv is a link whose end lies outside the application folder, so show does not read
    it (storage spec, revision 18). The message is the signed ``trail show`` line."""

    def __init__(self, path):
        Exception.__init__(self, linked.said("22", path))
        self.path = path

    def line(self):
        return str(self)


def refuse_leaving_link(folder):
    """Raise LinkedOutError when the trail file in ``folder`` is a link out of it."""
    path = os.path.join(folder, FILE)
    if linked.leads_out_of(path, folder):
        raise LinkedOutError(path)


def confirm(folder, row_id, text, clock=None):
    """Confirm the exact words of a row written pending-confirm: add a correction row whose
    what is ``text``, confirmed yes, actor person and why CONFIRM_WHY: confirming is the
    person's act, whoever types the command. The quoted row stays as written. Raises
    TrailError when ``row_id`` is not a row or is not waiting for confirmation."""
    return _add(folder, "correction", text, CONFIRM_WHY, "", "", "", "", row_id, "yes",
                PERSON, clock, confirming=True)


def _add(folder, kind, what, why, evidence, from_, to, refs, corrects, confirmed, actor, clock,
         confirming, evidence_sha256=""):
    """The one writer of a row. Every check that depends on the rows already in the trail
    (the corrected row exists; it waits for confirmation exactly when this row confirms it)
    is made after reading the trail under the folder's lock, so two commands at once cannot
    both pass it."""
    kind, what, why = flatten(kind), flatten(what).strip(), flatten(why)
    if not why.strip():
        why = NOT_STATED
    evidence, from_, to = flatten(evidence), flatten(from_), flatten(to)
    refs, corrects, confirmed, actor = (flatten(refs), flatten(corrects).strip(),
                                        flatten(confirmed), flatten(actor))
    if kind not in KINDS:
        raise TrailError("the kind %s is not one of %s" % (kind or "(empty)", ", ".join(KINDS)))
    if not what:
        raise TrailError("what is empty; say in one line what was done or decided")
    if confirmed not in CONFIRMED:
        raise TrailError("confirmed is %s; it is yes or pending-confirm" % (confirmed or "empty"))
    if not _ACTOR.fullmatch(actor):
        raise TrailError("the actor %s is not person, agent or a track-record tool"
                         % (actor or "(empty)"))
    if corrects and kind != "correction":
        raise TrailError("--corrects goes with the kind correction, not %s" % kind)
    if kind == "correction" and not corrects and not confirming:
        raise TrailError("a correction names the row it corrects: add --corrects with that "
                         "row's id, for example --corrects T0002 (trail show lists the ids)")
    if kind == "correction" and confirmed == "pending-confirm":
        raise TrailError("a correction is not quoted: add the person's words as their own row "
                         "with --quote, then correct the row with a plain correction")
    moment = (clock or _now)()
    path = path_of(folder)
    with storage.locked(folder):
        if linked.no_file(path):
            raise LinkedError(path, dead=True)
        rows = read(folder)
        state = states(rows)
        if confirming and corrects not in state:
            raise TrailError("%s is not a row of this trail" % (corrects or "(empty)"))
        if confirming and state[corrects] != "pending-confirm":
            raise TrailError("%s is not waiting for confirmation, so there is nothing to "
                             "confirm" % corrects)
        if corrects and corrects not in state:
            raise TrailError("%s is not a row of this trail, so it cannot be corrected"
                             % corrects)
        if not confirming and corrects and state[corrects] == "pending-confirm":
            raise TrailError("%s waits for the person to confirm its words; run track-record "
                             "trail confirm with the exact words instead" % corrects)
        new = ident(len(rows) + 1)
        cells = [new, when_text(moment), actor, kind, what, why, evidence,
                 evidence_sha256 or _evidence_sha256(folder, evidence), from_, to, refs, corrects,
                 confirmed]
        if os.path.islink(path):
            raise LinkedError(path, dead=False)
        if os.path.lexists(path):
            storage.append_text(path, tables.row_text(cells))
        else:
            storage.write_new_or_replace(path, tables.data(list(COLUMNS), [cells]),
                                         new_only=True)
    return new


def show(folder):
    """The trail as text: one line per row, oldest first (newest last), with a row still
    waiting for confirmation marked (unconfirmed), a confirmed quote naming its earliest
    confirmation row and a corrected row naming the rows that correct it."""
    rows = read(folder)
    if not rows:
        return "No trail yet in %s.\n" % os.path.basename(os.path.normpath(folder))
    state = states(rows)
    confirmed = confirmed_by(rows)
    corrected = corrected_by(rows)
    out = []
    for row in rows:
        parts = ["%s %s %s %s:" % (row["id"], row["when"], row["actor"], row["kind"]),
                 row["what"]]
        if row["from"] or row["to"]:
            parts.append("(%s -> %s)" % (row["from"] or "?", row["to"] or "?"))
        if row["corrects"]:
            parts.append("[corrects %s]" % row["corrects"])
        if row["why"]:
            parts.append("because: %s" % row["why"])
        if row["evidence"]:
            # A folder has no sha256, and "not found" would send the person looking for it.
            missing = (" (a folder, not a file)"
                       if os.path.isdir(os.path.join(folder, row["evidence"])) else " (not found)")
            parts.append("evidence: %s%s" % (row["evidence"], (" sha256 " + row["sha256"])
                                             if row["sha256"] else missing))
        if row["refs"]:
            parts.append("refs: %s" % row["refs"])
        if state[row["id"]] == "pending-confirm":
            parts.append("(unconfirmed)")
        if row["id"] in confirmed:
            parts.append("(confirmed in %s)" % confirmed[row["id"]])
        if row["id"] in corrected:
            parts.append("(corrected in %s)" % ", ".join(corrected[row["id"]]))
        # Escaped on the finished line, not cell by cell, so no cell can be missed: the only
        # other text in it is the plain words above. The newline between rows is added after.
        out.append(printed_path(" ".join(parts)))
    return "\n".join(out) + "\n"


def warn_stderr(text):
    """Write one warning line to standard error; a closed or failing stream changes nothing."""
    try:
        sys.stderr.write(text)
        sys.stderr.flush()
    except Exception:
        pass


def record_after(folder, warn=None, **row):
    """Add one row, written by the tool, for a command that has already succeeded. A failure
    to write it never fails the command: one plain line goes to ``warn`` (standard error by
    default) and None is returned."""
    warn = warn or warn_stderr
    try:
        return append(folder, actor=tool_actor(), **row)
    except (TrailError, LinkedError, storage.StorageError, tables.TableError, OSError,
            UnicodeError) as exc:
        warn("warning: the step was done, but its row could not be added to %s: %s\n"
             % (FILE, exc))
        return None


def _is_application(app):
    """Whether the folder proves itself an application folder, so no settings file is needed: it
    holds posting.md, and the record folder above applications/ holds a readable layout.txt, the
    claims list and the approval record. A folder merely named applications/ proves nothing."""
    holder = os.path.dirname(app)
    record = os.path.dirname(holder)
    try:
        if (os.path.basename(holder) != "applications"
                or not os.path.isfile(os.path.join(app, "posting.md"))
                or storage.layout_version(record) is None):
            return False
        return all(os.path.isfile(os.path.join(record, name))
                   for name in (storage.CLAIMS_CSV, storage.APPROVALS_CSV))
    except (OSError, ValueError, storage.StorageError):
        return False


def application_of(source):
    """(application folder, whether the file lies directly in it) for the file ``source``, or
    (None, False). The file's real path decides: links and ".." are resolved first."""
    folder = os.path.dirname(os.path.realpath(source))
    direct = True
    while True:
        if _is_application(folder):
            return folder, direct
        parent = os.path.dirname(folder)
        if parent == folder:
            return None, False
        folder, direct = parent, False
