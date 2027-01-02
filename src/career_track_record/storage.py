"""The record folder's layout and safe writes into it: docs/specs/storage.md.

One record folder holds a person's original material (``sources/``), their tables
(``record/``) and one folder per application (``applications/<date>-<company>-<role>/``). A
file named ``layout.txt`` at the top says which layout the folder follows. A folder without it
is an earlier record folder and keeps working as it is; nothing is moved without the person's
yes.

Every write here goes to a new file beside the target first and is then renamed over it, so an
interrupted write leaves the old file or the new one, never half of one. A file the person was
given to send is never written again. Copies that a cloud folder made when two computers
changed one file, and files that a cloud folder keeps online only, are found and reported; one
is never picked in silence.
"""

import contextlib
import datetime
import errno
import hashlib
import os
import re
import shlex
import sys
import tempfile
import unicodedata

from career_track_record import __version__, drafts, linked, series, tables
from career_track_record.barred import printed_path

LAYOUT_FILE = "layout.txt"
LAYOUT_VERSION = 2
LAYOUT_TEXT = ("record folder layout %d\n"
               "Written by track-record. README.md says what every file and column is.\n"
               % LAYOUT_VERSION)
_LAYOUT_LINE = re.compile(r"record folder layout ([0-9]+)\Z")

CLAIMS_CSV = os.path.join("record", "claims.csv")
APPROVALS_CSV = os.path.join("record", "approvals.csv")
LEGACY_CLAIMS = "claims-list.txt"
LEGACY_APPROVALS = "approvals.tsv"

# Copies a sync service makes when two computers change one file. Each pattern is matched
# against the file name without its extension; the first group is the original name.
_CONFLICT_PATTERNS = (
    re.compile(r"(.+) \([^()]*conflicted copy[^()]*\)\Z", re.I),     # Dropbox
    re.compile(r"(.+)\.sync-conflict-[0-9]{8}-[0-9]{6}-[A-Z0-9]+\Z"),  # Syncthing
    re.compile(r"(.+) \((?:[0-9]+|conflict[^()]*)\)\Z", re.I),        # Google Drive, Box
    re.compile(r"(.+)-[A-Za-z0-9][A-Za-z0-9_-]*-conflict\Z", re.I),   # some WebDAV clients
    re.compile(r"(.+) [2-9]\Z"),                                       # iCloud Drive
)
# st_flags bit of a file whose data is not on this computer (macOS File Provider, iCloud).
_SF_DATALESS = 0x40000000
# st_file_attributes bits of a file kept online only (Windows OneDrive and the like).
_WIN_OFFLINE = 0x1000 | 0x40000 | 0x400000


class StorageError(Exception):
    """A record folder or a file in it that cannot be used; the message is plain words and
    names the next step."""


class NewerLayoutError(StorageError):
    """A record folder whose layout number is higher than this version knows."""


# ------------------------------------------------------------------ the layout

def layout_version(folder):
    """The layout number of a record folder, or None for an earlier folder without layout.txt.
    Raises StorageError for a layout.txt this version cannot read."""
    path = os.path.join(folder, LAYOUT_FILE)
    if not os.path.lexists(path):
        return None
    try:
        with open(path, "rb") as handle:
            first = handle.read(200).decode("utf-8", "replace").split("\n")[0].strip()
    except FileNotFoundError:
        return None
    except OSError:
        raise StorageError("cannot read %s; check that the record folder is on this computer"
                           % path)
    match = _LAYOUT_LINE.match(first)
    if not match:
        raise StorageError("%s does not say a layout number; it should start with "
                           "\"record folder layout %d\"" % (path, LAYOUT_VERSION))
    number = int(match.group(1))
    if number > LAYOUT_VERSION:
        raise NewerLayoutError("this record folder uses layout %d, newer than this copy of "
                               "track-record knows; download the latest version" % number)
    return number


def refuse_dangling_layout(folder):
    """Raise StorageError when layout.txt in ``folder`` is a link leading to no file. Such a
    folder is not an earlier one, but layout_version still reads it as one, as every command
    did before; only ``status`` calls this to stop on it."""
    path = os.path.join(folder, LAYOUT_FILE)
    if os.path.islink(path) and not os.path.exists(path):
        raise StorageError("cannot read %s; check that the record folder is on this computer"
                           % path)


def refuse_newer_holding(path):
    """Raise NewerLayoutError when the nearest layout line at or above ``path``, as written or
    with links followed, says a newer layout. A layout 1 folder inside a newer one keeps
    working. A layout.txt that cannot be read or holds no layout line says nothing about the
    layout, so the search goes on above it."""
    try:
        places = (os.path.abspath(path), os.path.realpath(path))
    except (OSError, ValueError):
        return
    for place in places:
        while True:
            if os.path.isfile(os.path.join(place, LAYOUT_FILE)):
                try:
                    if layout_version(place) is not None:
                        break
                except NewerLayoutError:
                    raise
                except StorageError:
                    pass
            parent = os.path.dirname(place)
            if parent == place:
                break
            place = parent


def claims_paths(folder):
    """(claims list, approval record) paths of a record folder: record/claims.csv and
    record/approvals.csv in a folder with the layout, else the earlier names at its top."""
    try:
        laid_out = layout_version(folder) is not None
    except StorageError:
        laid_out = True
    if laid_out or os.path.isfile(os.path.join(folder, CLAIMS_CSV)):
        return os.path.join(folder, CLAIMS_CSV), os.path.join(folder, APPROVALS_CSV)
    return os.path.join(folder, LEGACY_CLAIMS), os.path.join(folder, LEGACY_APPROVALS)


# Names an earlier record folder keeps at its top, and where a folder with the layout keeps
# the same table.
def resolve(folder, name):
    """The path of a file the config names by its earlier name, in this record folder."""
    if name == LEGACY_CLAIMS:
        return claims_paths(folder)[0]
    if name == LEGACY_APPROVALS:
        return claims_paths(folder)[1]
    if name == "terms.tsv":
        try:
            laid_out = layout_version(folder) is not None
        except StorageError:
            laid_out = True
        if laid_out:
            return os.path.join(folder, "record", "terms.csv")
    return os.path.join(folder, name)


# ------------------------------------------------------------------ safe writes

def write_new_or_replace(path, data, *, new_only=False):
    """Write ``data`` (bytes) at ``path`` through a new file beside it and a rename, so that an
    interruption leaves the old file or the new one. With ``new_only``, refuse a path that is
    already there. The folder is made when missing."""
    if not new_only:
        # A rename over a read-only file succeeds without complaint, so the mode is checked
        # here, before anything is made: the file keeps its bytes and mode. Revisit if a caller
        # must replace a read-only file on purpose.
        refuse_read_only(path)
    folder = os.path.dirname(os.path.abspath(path))
    os.makedirs(folder, exist_ok=True)
    if new_only and os.path.lexists(path):
        raise StorageError("%s is already there and is not written again" % path)
    handle, scratch = tempfile.mkstemp(prefix=".writing-", dir=folder)
    try:
        with os.fdopen(handle, "wb") as out:
            out.write(data)
            out.flush()
            os.fsync(out.fileno())
        if new_only:
            # A link refuses a target made in the meantime; the scratch file is then removed.
            try:
                os.link(scratch, path)
            except FileExistsError:
                raise StorageError("%s is already there and is not written again" % path)
            except OSError:
                _replace_reserved(scratch, path)
        else:
            os.replace(scratch, path)
    finally:
        # A delete that is refused must not end a write that succeeded, or hide why one failed.
        if os.path.lexists(scratch):
            _delete(scratch)


def publish_new(made, path):
    """Give the finished file ``made``, which this run wrote on the same drive, the name
    ``path``, only when nothing is there. No second copy of its bytes is written, so a nearly
    full drive is enough. ``made`` may be gone afterwards; the caller deletes its folder."""
    try:
        os.link(made, path)
    except FileExistsError:
        raise StorageError("%s is already there and is not written again" % path)
    except OSError:
        _replace_reserved(made, path)


def remove_if_unchanged(path, made):
    """Delete the file at ``path`` only while it is still the one whose ``os.lstat`` result is
    ``made``; a file another program has since put or changed there is kept."""
    if _unchanged(path, made):
        _delete(path)


def _unchanged(path, made):
    try:
        now = os.lstat(path)
    except OSError:
        return False
    return ((now.st_dev, now.st_ino, now.st_size, now.st_mtime_ns)
            == (made.st_dev, made.st_ino, made.st_size, made.st_mtime_ns))


def _delete(path):
    """Delete a file this run made. A sandbox or a drive can refuse; the run goes on and one
    line names the file."""
    try:
        os.remove(path)
    except FileNotFoundError:
        pass
    except OSError:
        if sys.stderr is not None:
            with contextlib.suppress(OSError, ValueError):
                sys.stderr.write("note: could not delete %s; you can delete it yourself\n"
                                 % printed_path(path))


def _replace_reserved(scratch, path):
    """Where hard links cannot be made: take the name with an exclusive create, which only one
    writer can do, then rename the scratch file over the empty file that holds it, once that
    file is seen to be the one just made.

    Known limit: a program that puts its own file at the name between that look and the rename
    loses it. A rename cannot be told to replace one file only."""
    try:
        handle = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL)
    except FileExistsError:
        raise StorageError("%s is already there and is not written again" % path)
    reserved = None
    try:
        try:
            reserved = os.fstat(handle)
            ours = _unchanged(path, reserved)
        finally:
            os.close(handle)  # Windows cannot rename over a file that is open
        if not ours:
            raise StorageError("%s was taken by another program and is not written" % path)
        os.replace(scratch, path)
    except BaseException:
        if reserved is not None:
            remove_if_unchanged(path, reserved)
        raise


def append_text(path, text):
    """Add ``text`` at the end of the file at ``path`` by writing the whole new file and
    renaming it over the old one, so an interruption never leaves half a line."""
    try:
        with open(path, "rb") as handle:
            before = handle.read()
    except FileNotFoundError:
        before = b""
    if before and not before.endswith(b"\n"):
        before += b"\n"
    write_new_or_replace(path, before + text.encode("utf-8"))


# The file a Windows computer locks in a folder; elsewhere the folder itself is locked.
LOCK_FILE = ".track-record.lock"
# Errors that say the file system keeps no locks; the write then goes ahead without one.
_NO_LOCKS = (errno.ENOLCK, errno.EOPNOTSUPP, getattr(errno, "ENOTSUP", errno.EOPNOTSUPP))


@contextlib.contextmanager
def locked(folder):
    """Hold the lock of ``folder`` while the block runs, so that two track-record commands
    that each read a file in it, choose the next id and write the file back take turns and
    neither loses the other's change. The lock ends with the block, or when the program ends.

    Known limit: a file system that keeps no locks (some network and cloud folders) is used
    without one, as before."""
    folder = os.path.abspath(folder)
    os.makedirs(folder, exist_ok=True)
    # fcntl is imported in one place only, lazily (series spec 5a).
    fcntl = series._fcntl()
    if fcntl is not None:
        handle = os.open(folder, os.O_RDONLY)
        try:
            try:
                fcntl.flock(handle, fcntl.LOCK_EX)
            except OSError as error:
                if error.errno not in _NO_LOCKS:
                    raise
            yield
        finally:
            os.close(handle)
        return
    # Known limit: this branch runs on Windows only and is not exercised by the tests.
    import msvcrt
    handle = os.open(os.path.join(folder, LOCK_FILE), os.O_RDWR | os.O_CREAT)
    try:
        while True:
            try:
                msvcrt.locking(handle, msvcrt.LK_LOCK, 1)
                break
            except OSError as error:
                if error.errno != errno.EDEADLK:
                    raise
        try:
            yield
        finally:
            os.lseek(handle, 0, os.SEEK_SET)
            msvcrt.locking(handle, msvcrt.LK_UNLCK, 1)
    finally:
        os.close(handle)


# ------------------------------------------------------------------ cloud folders

def online_only(path):
    """True when the file's data is kept online only by a cloud folder and reading it would
    start a download, or fail when this computer is offline."""
    folder, name = os.path.split(path)
    if os.path.exists(os.path.join(folder, "." + name + ".icloud")):
        return True
    try:
        info = os.stat(path)
    except OSError:
        return False
    if getattr(info, "st_flags", 0) & _SF_DATALESS:
        return True
    if getattr(info, "st_file_attributes", 0) & _WIN_OFFLINE:
        return True
    return False


def conflict_copies(folder):
    """[(copy name, original name)] of the copies in ``folder`` that a cloud folder made when a
    file was changed in two places, sorted by name."""
    try:
        names = sorted(os.listdir(folder))
    except OSError:
        return []
    present = set(names)
    # Status accepts any case of .pdf. Keep the original spelling for the warning.
    pdfs = {name[:-4]: name for name in names if name.lower().endswith(".pdf")}
    found = []
    for name in names:
        stem, dot, extension = name.rpartition(".")
        if not dot:
            stem, extension = name, ""
        for pattern in _CONFLICT_PATTERNS:
            match = pattern.fullmatch(stem)
            if match:
                original = match.group(1) + ("." + extension if extension else "")
                if original not in present and extension.lower() == "pdf":
                    original = pdfs.get(match.group(1), original)
                if original in present and original != name:
                    found.append((name, original))
                    break
    return found


def check_folder(folder):
    """Lines that warn about one folder of the record: sync conflict copies and files kept
    online only. An empty list means nothing to report."""
    lines = []
    for copy, original in conflict_copies(folder):
        lines.append("sync conflict: %s is a second copy of %s made by your cloud folder; "
                     "compare them, keep the right one under the name %s, and remove the "
                     "other. track-record reads only %s." % (copy, original, original, original))
    try:
        names = sorted(os.listdir(folder))
    except OSError:
        names = []
    for name in names:
        if name.endswith(".icloud") and name.startswith("."):
            lines.append("online only: %s is not on this computer yet; open it once in "
                         "Finder, or choose \"Download Now\", then try again" % name[1:-7])
        elif online_only(os.path.join(folder, name)):
            lines.append("online only: %s is kept online by your cloud folder; choose "
                         "\"Always keep on this device\" for the record folder, then try again"
                         % name)
    return lines


# ------------------------------------------------------------------ names

def slug(text):
    """Lower case letters, digits and hyphens: accents dropped, everything else a hyphen."""
    folded = unicodedata.normalize("NFKD", text)
    folded = "".join(ch for ch in folded if not unicodedata.combining(ch))
    folded = re.sub(r"[^a-z0-9]+", "-", folded.lower()).strip("-")
    return folded or "untitled"


def file_word(text):
    """A name for a file name: each word capitalised, joined by hyphens, accents dropped."""
    folded = unicodedata.normalize("NFKD", text)
    folded = "".join(ch for ch in folded if not unicodedata.combining(ch))
    words = re.findall(r"[A-Za-z0-9]+", folded)
    return "-".join(word[:1].upper() + word[1:] for word in words) or "Untitled"


def application_name(day, company, role):
    """The folder name of one application: <yyyy-mm-dd>-<company>-<role>."""
    return "%s-%s-%s" % (day, slug(company), slug(role))


def today():
    return datetime.date.today().isoformat()


# ------------------------------------------------------------------ versions files

# Correcting the sha256 line would pass the changed text under the id it was approved as, so
# the message says to put the text back and save a changed text as a new version.
_CHANGED_TEXT = ("sha256 does not match the text, so the text changed after it was saved; put "
                 "back the text this version was saved with, then save any change as a new "
                 "version with \"track-record version\"")


def versions(path):
    """[(id, text, change, date)] of the versions in one versions file, oldest first. A file
    that is missing has none. Raises StorageError when the file breaks the drafts form, or when
    a version's text no longer matches its sha256 line, or an id or a parent link is wrong
    (drafts spec rules 2, 3 and 7), so that a changed text is never used under the version id
    it was approved as. The sha256 line is optional, as the drafts spec says: a version
    without one is read as it stands."""
    try:
        with open(path, "rb") as handle:
            data = handle.read()
    except FileNotFoundError:
        return []
    except OSError:
        raise StorageError("cannot read %s" % path)
    if data.startswith(drafts.BOM):
        data = data[len(drafts.BOM):]
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        raise StorageError("%s is not UTF-8 text" % path)
    draft = drafts.read_draft(drafts.split_lines(text))
    problems = [section.fault for section in draft.sections if section.fault is not None]
    if not problems:
        accepted = draft.accepted()
        problems = (drafts.rule_2(accepted) + drafts.rule_3(accepted)
                    + [(line, _CHANGED_TEXT) for line, _what in drafts.rule_7(accepted)])
    if problems:
        line, what = min(problems)
        raise StorageError("%s line %d: %s; run \"track-record drafts check %s\" to see every "
                           "problem" % (path, line, what, path))
    found = []
    for section in draft.sections:
        if section.kind == "version":
            body = drafts.version_bytes(section).decode("utf-8")
            found.append((section.ident, body, section.keys["change"][1],
                          section.keys["date"][1]))
    return found


def latest_in_text(text):
    """The id of the last version in ``text`` when it is a versions file (its first line that
    is not blank opens a version), else None. Nothing is checked beyond that."""
    if text.startswith("\ufeff"):
        text = text[1:]
    draft = drafts.read_draft(drafts.split_lines(text))
    if draft.before or not draft.sections or draft.sections[0].kind != "version":
        return None
    found = [section.ident for section in draft.sections if section.kind == "version"]
    return found[-1]


def extract_command(path, ident, *, facts_only=False):
    """Write out one version as a page or a facts-only text file beside the versions file."""
    path = str(path)
    stem = os.path.splitext(path)[0]
    suffix = "-facts.txt" if facts_only else ".md"
    target = shlex.quote("%s-%s%s" % (stem, ident, suffix))
    return "track-record drafts extract %s %s --out %s%s" % (
        shlex.quote(path), ident, target, " --facts-only" if facts_only else "")


def add_version(path, text, change, day=None, event=None, record=None):
    """Append a new version holding ``text`` to the versions file at ``path`` and return its
    id. Nothing already in the file is changed. A text equal to the latest version adds
    nothing and returns that version's id. The folder is locked from reading the file to
    writing it, so two commands at once each add their own version.

    With ``event`` (the command's name) and ``record`` (the record folder), one row is also
    added to the application folder's versions.csv under the same lock, when a version is
    added (storage spec section 3)."""
    with locked(os.path.dirname(os.path.abspath(path))):
        return _add_version(path, text, change, day, event, record)


# The columns of an application folder's versions.csv, in order (storage spec section 3).
VERSIONS_CSV = "versions.csv"
VERSIONS_COLUMNS = ("event", "document", "version", "parent", "day", "sha256", "posting",
                    "tool", "pdf", "pdf-sha256")


def _now():
    return datetime.datetime.now(datetime.timezone.utc)


def utc_day():
    """The UTC day, as yyyy-mm-dd, whatever the computer's own time zone is."""
    return _now().astimezone(datetime.timezone.utc).date().isoformat()


def tool_name():
    """The tool and its release, as ``--version`` prints them."""
    return "track-record %s" % __version__


def version_parent(path, ident):
    """The ``parent:`` of version ``ident`` in the versions file at ``path``."""
    inside = False
    with open(path, "r", encoding="utf-8-sig", newline="") as handle:
        for line in handle.read().replace("\r\n", "\n").split("\n"):
            if line.startswith("## "):
                inside = line == "## " + ident
            elif inside and line.startswith("parent:"):
                return line[len("parent:"):].strip()
    return "none"


def add_version_row(app, row):
    """Add one row (a dict of VERSIONS_COLUMNS) at the end of the application folder's
    versions.csv, with the header first when the file is new. Rows are only added. The caller
    holds the folder's lock."""
    path = os.path.join(app, VERSIONS_CSV)
    cells = [row.get(column, "") for column in VERSIONS_COLUMNS]
    if os.path.exists(path):
        append_text(path, tables.row_text(cells))
    else:
        write_new_or_replace(path, tables.data(list(VERSIONS_COLUMNS), [cells]), new_only=True)


def posting_path(app, record):
    """The path of posting.md from the record folder, with / between its parts."""
    return os.path.relpath(os.path.join(app, "posting.md"), record).replace(os.sep, "/")


def refuse_linked_version_files(path, event):
    """Stop, before the first write of a run that adds a version, when the versions file at
    ``path`` or the versions.csv beside it is a link, or a folder sits at versions.csv; the
    versions file is looked at first."""
    beside = os.path.join(os.path.dirname(os.path.abspath(path)), VERSIONS_CSV)
    for target in (path, beside):
        if os.path.islink(target):
            if os.path.isfile(target):
                number = "7" if event == "version" else "9"
            else:
                number = "8" if event == "version" else "10"
            raise StorageError(linked.said(number, target, start="Stopped: "))
    if os.path.isdir(beside):
        raise StorageError("%s is not a file; nothing was changed" % printed_path(beside))


def refuse_versions_file_with_no_file(path, event):
    """Stop a run of ``version`` or ``take-back`` at a versions file that is a link leading to
    no file, whatever the new text is."""
    if linked.no_file(path):
        number = "8" if event == "version" else "10"
        raise StorageError(linked.said(number, path, start="Stopped: "))


def refuse_read_only(path, writes=None):
    """Stop, with the system's permission error, when the file at ``path`` is there, cannot be
    written and this run would write it. A run that writes several files asks this of each one
    before its first write, so that a refusal leaves nothing half done. ``writes`` says whether
    this run would write the file and is called only when the file cannot be written, so a run
    on writable files does nothing extra; without it the answer is yes. A file that is not
    there is made new and is never refused."""
    if (os.path.isfile(path) and not os.access(path, os.W_OK)
            and (writes is None or writes())):
        raise PermissionError(errno.EACCES, os.strerror(errno.EACCES), path)


def refuse_read_only_versions_csv(path):
    """Stop, before the first write of a run that adds a version, when the versions.csv beside
    the versions file at ``path`` is read only. The versions file is written first, so a
    refusal that waited for versions.csv would leave that file changed."""
    refuse_read_only(os.path.join(os.path.dirname(os.path.abspath(path)), VERSIONS_CSV))


def _add_version(path, text, change, day, event=None, record=None):
    found = versions(path)
    body = "\n".join(line.rstrip() for line in text.replace("\r\n", "\n").replace("\r", "\n")
                     .split("\n")).strip("\n") + "\n"
    if not body.strip():
        raise StorageError("the new version is empty")
    lines = body.split("\n")
    for index, line in enumerate(lines):
        if (re.fullmatch(r"## (v(?:0|[1-9][0-9]*)|result|send)", line)
                or drafts.opens_why(lines, index)):
            raise StorageError("a line of the new version looks like a version header (%s); "
                               "change that line" % line)
    if found and found[-1][1] == body:
        return found[-1][0]
    if event in ("version", "take-back"):
        refuse_linked_version_files(path, event)
        refuse_read_only_versions_csv(path)
    change = " ".join(change.split()) or "edited"
    ident = "v%d" % (int(found[-1][0][1:]) + 1 if found else 1)
    parent = found[-1][0] if found else "none"
    digest = hashlib.sha256(body.encode("utf-8")).hexdigest()
    entry = ("\n" if found else "") + ("## %s\nparent: %s\ndate: %s\nchange: %s\nsha256: %s\n"
                                       "text:\n%s" % (ident, parent, day or today(), change,
                                                      digest, body))
    append_text(path, entry)
    if event:
        app = os.path.dirname(os.path.abspath(path))
        document = os.path.splitext(os.path.basename(path))[0]
        add_version_row(app, {
            "event": event, "document": document,
            "version": version_id(app, document, ident, body), "parent": parent,
            "day": utc_day(), "sha256": digest,
            "posting": posting_path(app, record) if record else "posting.md",
            "tool": tool_name()})
    return ident


def version_id(application, document, ident, text):
    """The id written into a PDF's metadata: application folder, document, version and the
    first 12 hex digits of the version's sha256."""
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]
    return "%s/%s/%s/%s" % (os.path.basename(os.path.normpath(application)), document, ident,
                            digest)
