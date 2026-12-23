"""``track-record drafts sends [APP ...]``: is each sent file still the file that was made?

The behaviour is stated in docs/specs/drafts-sends.md. In short: each send section of an
application's resume.md and letter.md is matched to the row ``finish`` added to versions.csv
for that version, and the PDF the row names is hashed again. It reads only, writes nothing,
and prints no version's text and no change note.
"""

import hashlib
import ntpath
import os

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
    record = application.default_folder(environ)[0]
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
    """(PDF path as the row has it, check) of one send."""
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
        return "", "NOFINISH"
    near = [(day, row) for day, row in dated if (day - sent).days <= 1]
    if not near:
        return "", "LATER"
    chosen_day, chosen = near[-1]
    hashes = set(row["pdf-sha256"] for day, row in dated
                 if day == chosen_day or (day - sent).days in (0, 1))
    if len(hashes) > 1:
        return "", "AMBIGUOUS"
    named = chosen["pdf"]
    pdf = _pdf_path(app, named)
    if pdf is None or not os.path.isfile(pdf):
        return named, "NOFILE"
    with open(pdf, "rb") as handle:
        digest = hashlib.sha256(handle.read()).hexdigest()
    return named, "OK" if digest == chosen["pdf-sha256"] else "CHANGED"


def _sends(app):
    """(versions files read, [output row per send]) of one application."""
    rows = _rows(app)
    files, out = 0, []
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
                pdf, check = "", "SECOND"
            else:
                sent = record_check.real_date(written)
                if sent is None:
                    raise _Stop("%s:%d: the send date is not a date"
                                % (printed_path(path), line))
                identity = storage.version_id(app, document, ident, texts[ident])
                pdf, check = _check(app, rows, document, identity, sent)
            out.append([printed_path(cell) for cell in
                        (os.path.basename(app), document, ident, written, pdf, check)])
    return files, out


def run(apps, environ):
    """Check the sends of ``apps`` (names or folders; none means every application). Never
    raises."""
    try:
        return _run(apps, environ)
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
        read, sent = _sends(app)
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
