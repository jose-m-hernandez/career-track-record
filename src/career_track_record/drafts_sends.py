"""``track-record drafts sends [APP ...]``: is each sent file still the file that was made?
And ``track-record drafts after-send APP``: what is there to record after a send?

The behaviour is stated in docs/specs/drafts-sends.md. In short: each send section of an
application's resume.md and letter.md is matched to the row ``finish`` added to versions.csv
for that version, and the PDF the row names is hashed again. It reads only, writes nothing,
and prints no version's text and no change note. ``after-send`` prints the same checks for one
application, then the names of the fields to record, with every box empty.
"""

import hashlib
import ntpath
import os
import re

from career_track_record import (
    application, barred, config, drafts, record_check, storage, tables, trail_report,
)
from career_track_record.barred import printed_path

_COLUMNS = ("event", "document", "version", "day", "pdf", "pdf-sha256")
_HEADER = ["Application", "Document", "Version", "Send section added", "PDF", "Check"]
_NOTE = ("OK means the PDF on disk matches the row finish wrote. It is not proof of what was "
         "sent.")
_HOW_TO_SEND = ('To record a send, add a "## send" section with its "version:" and "date:" '
                'lines at the end of resume.md or letter.md (docs/guides/drafts.md).')

_ROWS_FILE = "send-checklist.csv"
_ROWS_COLUMNS = ("row", "fields")
_DEFAULT_ROWS = (
    ("send record", ("role_id", "sent_at", "channel", "resume_version_id", "evidence",
                     "evidence_tier")),
    ("first stage of the application", ("application_id", "at", "stage", "evidence")),
    ("resume version entry", ("state", "recipient", "sent_at", "sent_channel",
                              "sent_receipt_path", "send_copy_path", "pdf_sha256")),
)
_FIELD_NAME = re.compile(r"[a-z][a-z0-9_]*")
_NOT_DONE = ("Not done by track-record: it sent nothing and wrote nothing. It does not read "
             "your tracker, so it cannot tell which of these you have written:")


class _Stop(Exception):
    """The command cannot run. The message holds no version's text and no change note."""


def _applications(apps, environ):
    """(record folder, application folders): the ones named, else every one ``status`` lists."""
    if apps:
        found = []
        for given in apps:
            _record, app = application.application(given, environ)
            if app not in found:
                found.append(app)
        return None, found
    # TODO(missing-folder): the storage spec, revision 19, names drafts after-send and any
    # command given an application by name, not drafts sends with no APP, so this one still
    # looks in my-record when the saved folder is not there. Stop here too once the words are
    # signed for it.
    record = application.default_folder(environ, stop_if_missing=False)[0]
    if os.path.isdir(record):
        storage.layout_version(record)
    folder = os.path.join(record, "applications")
    names = sorted(os.listdir(folder)) if os.path.isdir(folder) else []
    found = [os.path.abspath(os.path.join(folder, name)) for name in names]
    return record, [app for app in found if os.path.isfile(os.path.join(app, "posting.md"))]


def _rows(app):
    """The rows of the application's versions.csv as dicts, in file order."""
    path = os.path.join(app, storage.VERSIONS_CSV)
    if not os.path.lexists(path):
        return []
    header, rows = tables.read(path)
    if any(header.count(column) != 1 for column in _COLUMNS):
        raise _Stop("%s does not have each of these columns once: %s"
                    % (printed_path(path), ", ".join(_COLUMNS)))
    return [dict(zip(header, row)) for row in rows]


def _sections(path):
    """(accepted sections of a versions file, {version id: text}). A file that ``status`` would
    refuse stops the run here."""
    texts = dict((found[0], found[1]) for found in storage.versions(path))
    with open(path, "r", encoding="utf-8-sig", newline="") as handle:
        draft = drafts.read_draft(drafts.split_lines(handle.read()))
    return draft.accepted(), texts


def _pdf_path(app, named):
    """The file a row's pdf cell names, or None when the cell is empty or leads out of the
    application folder. A leading slash, and a drive, UNC or rooted form in any part between
    slashes, are refused as written, so they are never looked up on any system; the rest is
    the containment test ``report`` uses. The path returned must also resolve to itself:
    at a link loop Python 3.9's realpath leaves the rest of the path unfollowed, and a link
    in that rest would be followed by open."""
    if not named or named.startswith("/") or any(
            ntpath.splitdrive(part)[0] or part.startswith("\\") for part in named.split("/")):
        return None
    try:
        real = trail_report.real_inside(os.path.join(app, *named.split("/")), app)
        if real is None or os.path.realpath(real) != real:
            return None
        return real
    except (OSError, ValueError):
        return None


def _check(app, rows, document, identity, sent):
    """(PDF path as the row has it, check, the PDF's sha256 when the check is OK) of one
    send."""
    dated = []
    for row in rows:
        if (row["event"], row["document"], row["version"]) != ("finish", document, identity):
            continue
        day = record_check.real_date(row["day"])
        if day is None:
            raise _Stop("%s: a finish row's day is not a date"
                        % printed_path(os.path.join(app, storage.VERSIONS_CSV)))
        dated.append((day, row))
    if not dated:
        return "", "NOFINISH", ""
    near = [(day, row) for day, row in dated if (day - sent).days <= 1]
    if not near:
        return "", "LATER", ""
    chosen_day, chosen = near[-1]
    hashes = set(row["pdf-sha256"] for day, row in dated
                 if day == chosen_day or (day - sent).days in (0, 1))
    if len(hashes) > 1:
        return "", "AMBIGUOUS", ""
    named = chosen["pdf"]
    pdf = _pdf_path(app, named)
    if pdf is None or not os.path.isfile(pdf):
        return named, "NOFILE", ""
    with open(pdf, "rb") as handle:
        digest = hashlib.sha256(handle.read()).hexdigest()
    if digest != chosen["pdf-sha256"]:
        return named, "CHANGED", ""
    return named, "OK", digest


def _sends(app):
    """(versions files read, [output row per send], [(version id, PDF sha256) per send]) of one
    application. The id is empty for a ``SECOND`` section, the sha256 unless the check is OK."""
    rows = _rows(app)
    files, out, found = 0, [], []
    for document in application.DOCUMENTS:
        path = os.path.join(app, document + ".md")
        if not os.path.lexists(path):
            continue
        files += 1
        accepted, texts = _sections(path)
        second = set(line for line, _what in drafts.rule_6(accepted))
        for section in accepted:
            if section.kind != "send":
                continue
            ident = section.keys["version"][1]
            line, written = section.keys["date"]
            if section.header in second:
                identity, pdf, check, digest = "", "", "SECOND", ""
            else:
                sent = record_check.real_date(written)
                if sent is None:
                    raise _Stop("%s:%d: the send date is not a date"
                                % (printed_path(path), line))
                identity = storage.version_id(app, document, ident, texts[ident])
                pdf, check, digest = _check(app, rows, document, identity, sent)
            out.append([printed_path(cell) for cell in
                        (os.path.basename(app), document, ident, written, pdf, check)])
            found.append((printed_path(identity), digest))
    return files, out, found


def run(apps, environ):
    """Check the sends of ``apps`` (names or folders; none means every application). Never
    raises."""
    # The storage spec, revision 19, gives "cannot run:" to after-send and does not name this
    # command, so a named application whose saved folder is not there gets "Stopped:".
    return _guarded(_run, apps, environ, missing="Stopped")


def after_send(app, environ):
    """The checklist for one application, named or given as a folder. Never raises."""
    return _guarded(_after_send, app, environ)


def _guarded(command, given, environ, missing="cannot run"):
    try:
        return command(given, environ)
    except application.SavedFolderMissing as stop:
        # Its path is escaped already.
        return barred.Result(2, False, text="", error="%s: %s" % (missing, stop))
    except (_Stop, application.ApplicationError, storage.StorageError, tables.TableError) as stop:
        return barred._cannot(printed_path(str(stop)))
    except config.ConfigError as error:
        return barred._cannot(error.line())
    except OSError as error:
        return barred._cannot("%s: %s" % (printed_path(str(error.filename or "a file")),
                                          error.strerror or "cannot be read"))
    except Exception:
        return barred.internal_error(barred._cannot("internal error"))


def _run(apps, environ):
    record, found = _applications(apps, environ)
    files, rows = 0, []
    for app in found:
        read, sent, _values = _sends(app)
        files += read
        rows.extend(sent)
    faults = sum(1 for row in rows if row[-1] != "OK")
    out = []
    if not found:
        out.append("DEAD  %s: no application found\n" % printed_path(record))
    if rows:
        out.append(application.table_text(_HEADER, rows, whole=range(len(_HEADER))))
        out.append(_NOTE + "\n")
    elif found:
        out.append(_HOW_TO_SEND + "\n")
    out.append("applications %d; versions files %d; sends %d; faults %d\n"
               % (len(found), files, len(rows), faults))
    code = 2 if not found else 1 if faults else 0
    return barred.Result(code, True, text="".join(out))


def _own_rows(record):
    """[(row, field names)] of the person's send-checklist.csv; none when there is no file."""
    path = os.path.join(record, "record", _ROWS_FILE)
    if not os.path.lexists(path):
        return []
    header, rows = tables.read(path)
    if any(header.count(column) != 1 for column in _ROWS_COLUMNS):
        raise _Stop("%s needs each of these columns once: %s"
                    % (_ROWS_FILE, ", ".join(_ROWS_COLUMNS)))
    out = []
    for number, cells in enumerate(rows, 1):
        row, named = (cells[header.index(column)] for column in _ROWS_COLUMNS)
        fields = [field for field in named.split(" ") if field]
        if not (0 < len(row) <= 60 and all(
                char.isalpha() or char in "0123456789 -_" for char in row)):
            wrong = "bad row name"
        elif not fields:
            wrong = "no field names"
        elif not all(_FIELD_NAME.fullmatch(field) for field in fields):
            wrong = "bad field name"
        else:
            out.append((row, fields))
            continue
        raise _Stop("%s row %d: %s" % (_ROWS_FILE, number, wrong))
    return out


def _after_send(given, environ):
    record, app = application.application(given, environ)
    _read, sends, values = _sends(app)
    own = _own_rows(record)
    out = ["After-send checklist for %s" % printed_path(os.path.basename(app)),
           "Found in your record folder:"]
    for document in application.DOCUMENTS:
        of_document = [(row, value) for row, value in zip(sends, values) if row[1] == document]
        if not of_document:
            out.append("  %s: no send section" % document)
        for (_app, _document, ident, day, pdf, check), (identity, digest) in of_document:
            out.append("  %s %s: send section added %s, PDF check %s"
                       % (document, ident, day, check))
            if document != "resume":
                continue
            if check != "SECOND":
                out.append("    resume_version_id: %s" % identity)
            if check == "OK":
                out.append("    send_copy_path: %s" % pdf)
                out.append("    pdf_sha256: %s" % digest)
    out.append(_NOTE if sends else _HOW_TO_SEND)
    out.append(_NOT_DONE)
    for row, fields in _DEFAULT_ROWS:
        out.append("  [ ] %s: %s" % (row, ", ".join(fields)))
    for row, fields in own:
        out.append("  [ ] %s: %s (%s)" % (row, ", ".join(fields), _ROWS_FILE))
    faults = sum(1 for row in sends if row[-1] != "OK")
    out.append("send sections %d; faults %d; rows %d, %d from your file"
               % (len(sends), faults, len(_DEFAULT_ROWS) + len(own), len(own)))
    return barred.Result(0 if sends and not faults else 1, True, text="\n".join(out) + "\n")
