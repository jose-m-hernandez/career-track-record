"""Inventory of the files in named folders: ``track-record gather inventory``.

The behaviour is stated in docs/guides/gather.md. In short: one declaration file names the
folders and the list file to write; every entry found goes in exactly one bucket; a file whose
name suggests a credential, and a cloud file that is not downloaded, are counted and never
opened; the other files are hashed, so that identical copies show. The list file is the only
write. Standard output holds counts, never a path found or anything a file holds.
"""

import errno
import fnmatch
import hashlib
import os
import stat
import time

from career_track_record import (absence, barred, reader_harness, record_check, tables,
                                 write_guard)

# One declaration serves every gather subcommand, so the keys only ``mine`` reads are accepted
# here too and left alone by ``inventory``.
ITEM_KEYS = ("names", "bylines", "addresses", "domains")
_SCALAR_KEYS = ("label", "output", "control")
_LIST_KEYS = ("folders", "credential-patterns") + ITEM_KEYS
_BOM = b"\xef\xbb\xbf"
_CHUNK = 1024 * 1024
# macOS SF_DATALESS: a cloud file whose bytes are not on this disk. Reading it would download
# it. Other systems have no st_flags, or never set this bit.
_DATALESS = 0x40000000
# Matched against the case-folded file name only, never a folder's name. A declaration can
# add patterns and cannot remove these: the cost of a wrong match is one unhashed file, the
# cost of a miss is a key or password file being opened. ``*.asc`` and ``*.gpg`` also match
# signatures and public keys; leaving one of those unhashed is that accepted cost.
_CREDENTIAL_PATTERNS = (".env*", "*.env", "*.pem", "*.key", "*.p12", "*.pfx", "id_*", ".npmrc",
                        ".netrc", "*.kdbx", "*.keychain*", "*.ovpn", "*.p8", "*.ppk", "*.jks",
                        "*.keystore", "*.asc", "*.gpg", ".pgpass", ".htpasswd", "*password*",
                        "*secret*", "*credential*", "*token*")
# The bucket as a list row writes it, and as standard output counts it.
_BUCKETS = (("hashed", "hashed"), ("credential", "credential"), ("placeholder", "placeholder"),
            ("unreadable", "unreadable"), ("link", "links"), ("special", "special"))
_HEADER = ("bucket", "path", "size", "modified", "sha256", "copy-group")


class _State(reader_harness.ParseState):
    """A parse state whose problems say ``declaration line``."""

    def __init__(self):
        reader_harness.ParseState.__init__(self)
        self.numbered = []

    def bad(self, number, message):
        self.numbered.append((number, "declaration line %d: %s" % (number, message)))


class _Declaration(object):
    def __init__(self):
        self.label = None
        self.output = None
        self.folders = []
        self.patterns = []
        self.control = None
        self.items = {}    # an ITEM_KEYS key -> [(declaration line, text)]


class _Row(object):
    """One entry found. ``info`` is its lstat result, or None when it could not be had."""

    def __init__(self, bucket, path, info=None, digest=""):
        self.bucket = bucket
        self.path = path
        self.info = info
        self.digest = digest
        self.group = ""


def _cannot(*lines):
    return barred.Result(2, False, text="",
                         error="\n".join("cannot run: " + line for line in lines))


def _parse_declaration(text):
    """(Declaration, problem lines). A declaration with problems cannot be run."""
    state = _State()
    scalars, lists = reader_harness.structure(state, text, _LIST_KEYS, _SCALAR_KEYS)
    decl = _Declaration()
    if "label" in scalars:
        number, value = scalars["label"]
        if reader_harness.NAME.match(value):
            decl.label = value
        else:
            state.bad(number, "the label holds letters, digits and - only")
    if "output" in scalars:
        decl.output = scalars["output"][1]
    if "control" in scalars:
        decl.control = scalars["control"][1]
    # An item is a whole line: a byline may hold " | ", so it is not split into fields.
    decl.items = dict((key, lists.get(key, [])) for key in ITEM_KEYS)
    for key, into, what in (("folders", decl.folders, "a folders item is one path"),
                            ("credential-patterns", decl.patterns,
                             "a credential-patterns item is one pattern")):
        for number, item in lists.get(key, []):
            parts = state.fields(number, item)
            if parts is None:
                continue
            if len(parts) != 1:
                state.bad(number, what)
                continue
            into.append(parts[0])
    problems = [line for _n, line in sorted(state.numbered, key=lambda p: p[0])]
    if "label" not in scalars:
        problems.append("the declaration has no label")
    if not lists.get("folders"):
        problems.append("the declaration has no folders")
    if "output" not in scalars:
        problems.append("the declaration has no output")
    return decl, problems


def _is_credential(name, patterns):
    folded = name.casefold()
    return any(fnmatch.fnmatchcase(folded, pattern.casefold())
               for pattern in _CREDENTIAL_PATTERNS + tuple(patterns))


# O_NOFOLLOW and the fstat type check after the open cover an entry swapped after its lstat;
# O_NONBLOCK keeps a swapped-in pipe from hanging the run.
_READ_FLAGS = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)


def _hash(path):
    """(bucket, sha256) of a file that lstat showed to be regular."""
    try:
        descriptor = os.open(path, _READ_FLAGS)
        try:
            if not stat.S_ISREG(os.fstat(descriptor).st_mode):
                return "unreadable", ""
            digest = hashlib.sha256()
            while True:
                chunk = os.read(descriptor, _CHUNK)
                if not chunk:
                    return "hashed", digest.hexdigest()
                digest.update(chunk)
        finally:
            os.close(descriptor)
    except OSError as error:
        # macOS answers EDEADLK for a cloud file it will not download.
        return ("placeholder" if error.errno == errno.EDEADLK else "unreadable"), ""


def _never_opened(name, info, patterns):
    """The bucket of an entry that must not be opened, or None for a file that may be read.
    Decided from lstat and the name alone, in this order. Every gather subcommand asks this
    before it opens a file."""
    if stat.S_ISLNK(info.st_mode):
        return "link"
    if not stat.S_ISREG(info.st_mode):
        return "special"
    if _is_credential(name, patterns):
        return "credential"
    if getattr(info, "st_flags", 0) & _DATALESS:
        return "placeholder"
    return None


def _entry(path, name, opened, info, patterns):
    """The row of one entry that is not a folder."""
    bucket = _never_opened(name, info, patterns)
    if bucket is not None:
        return _Row(bucket, path, info)
    bucket, digest = _hash(opened)
    return _Row(bucket, path, info, digest)


def _lstat(path):
    try:
        return os.lstat(path)
    except (OSError, ValueError):
        return None


class _Walk(object):
    """The rows of every named folder. A folder is listed once however it is reached (by its
    device and inode, so another spelling of its name is the same folder), and a path is
    entered once."""

    def __init__(self, patterns):
        self.patterns = patterns
        self.rows = []
        self.seen = set()
        self.listed = set()

    def add(self, key, row):
        if key not in self.seen:
            self.seen.add(key)
            self.rows.append(row)

    def folder(self, written, full):
        """Walk one named folder that is not a link. False when it cannot be listed."""
        stack = [(full, written.rstrip("/"), True)]
        while stack:
            folder, shown, top = stack.pop()
            info = _lstat(folder.rstrip("/") or "/")
            try:
                identity = (info.st_dev, info.st_ino) if info is not None else None
                if identity is not None and identity in self.listed:
                    continue
                with os.scandir(folder) as entries:
                    names = [entry.name for entry in entries]
            except OSError:
                if top:
                    return False
                self.add(absence._norm(folder), _Row("unreadable", shown, info))
                continue
            self.listed.add(identity)
            for name in names:
                opened = os.path.join(folder, name)
                path = shown + "/" + name
                child = _lstat(opened)
                if child is not None and stat.S_ISDIR(child.st_mode):
                    stack.append((opened, path, False))
                    continue
                if child is None:
                    row = _Row("unreadable", path)
                else:
                    row = _entry(path, name, opened, child, self.patterns)
                self.add(absence._norm(opened), row)
        return True


def _modified(info):
    """The modified time in UTC, or nothing for a time the platform cannot write."""
    try:
        return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(info.st_mtime))
    except (OverflowError, OSError, ValueError):
        return ""


def _group(rows):
    """Number the hashes shared by two or more rows, in the order they first appear."""
    counts = {}
    for row in rows:
        if row.digest:
            counts[row.digest] = counts.get(row.digest, 0) + 1
    numbers = {}
    for row in rows:
        if counts.get(row.digest, 0) > 1:
            row.group = str(numbers.setdefault(row.digest, len(numbers) + 1))
    return len(numbers)


def _list_bytes(rows, as_csv):
    """The list's bytes: CSV with a byte-order mark, CRLF and the formula guard when
    ``as_csv``, else tabs."""
    cells = []
    for row in rows:
        size = "" if row.info is None else str(row.info.st_size)
        modified = "" if row.info is None else _modified(row.info)
        # printed_path escapes the tab, line ends and backslash that would break a row, and
        # also the control and format characters that would hide text in a name.
        cells.append((row.bucket, barred.printed_path(row.path), size, modified,
                      row.digest, row.group))
    # A name that is not UTF-8 is written with backslash escapes; a real backslash is
    # already doubled, so the two cannot be confused.
    if as_csv:
        start, text = _BOM, tables.text(_HEADER, cells)
    else:
        start, text = b"", "".join("\t".join(line) + "\n" for line in [_HEADER] + cells)
    return start + text.encode("utf-8", errors="backslashreplace")


def _write_list(out, data):
    """Create ``out`` (which must not exist) holding ``data``. On a failure the partial file
    this call created is removed, so that no short list passes for a whole one."""
    created = False
    try:
        with reader_harness.open_new(out, True) as handle:
            created = True
            handle.write(data)
        return True
    except (OSError, ValueError):
        if created:
            try:
                os.remove(out)
            except OSError:
                pass
        return False


def _output_refusal(out, folders, environ):
    """Why the list may not be written to ``out``, or None. ``folders`` are the searched
    ones."""
    if os.path.islink(out):
        return "the output is a link"
    if os.path.lexists(out):
        return "the output already exists"
    parent = os.path.realpath(os.path.dirname(out) or ".")
    # write_guard.inside asks the file system, so another spelling of a folder is that folder.
    if any(write_guard.inside(parent, folder) for folder in folders):
        return "the output is inside a searched folder"
    try:
        write_guard.recheck([out], environ)
    except write_guard.Refusal as refusal:
        return refusal.line
    return None


def run(declaration, environ=None):
    """Take the inventory one declaration file names. Never raises."""
    try:
        return _run(declaration, os.environ if environ is None else environ)
    except Exception:
        return barred.internal_error(_cannot("internal error"))


def _run(declaration, environ):
    data, code = record_check.read_source(declaration)
    if code is not None:
        return _cannot("cannot read the declaration")
    digest = hashlib.sha256(data).hexdigest()
    if data.startswith(_BOM):
        data = data[len(_BOM):]
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return _cannot("the declaration is not valid UTF-8")
    decl, problems = _parse_declaration(text)
    if problems:
        return _cannot(*problems)

    def dead(reason):
        lines = ("declaration sha256 " + digest, "DEAD   %s: %s" % (decl.label, reason))
        return barred.Result(2, True, text="".join(line + "\n" for line in lines))

    base = os.path.dirname(declaration)
    linked, searched = [], []
    for position, written in enumerate(decl.folders, 1):
        full = os.path.join(base, written)
        if absence._through_link(base, written):
            linked.append((written, full))
            continue
        if not os.path.isdir(full):
            return dead("folder #%d is missing or is not a folder" % position)
        searched.append((position, written, full))

    out = os.path.join(base, decl.output)
    refusal = _output_refusal(out, [full for _p, _w, full in searched], environ)
    if refusal is not None:
        return dead(refusal)

    walk = _Walk(decl.patterns)
    for written, full in linked:
        walk.add(absence._norm(full), _Row("link", written, _lstat(full.rstrip("/"))))
    for position, written, full in searched:
        if not walk.folder(written, full):
            return dead("folder #%d cannot be listed" % position)

    rows = sorted(walk.rows, key=lambda row: row.path)
    counts = dict((bucket, 0) for bucket, _name in _BUCKETS)
    for row in rows:
        counts[row.bucket] += 1
    seen = len(rows)
    total = sum(counts[bucket] for bucket, _name in _BUCKETS)
    if seen != total:
        return dead("the counts do not reconcile: seen %d, in buckets %d" % (seen, total))
    if seen - counts["link"] - counts["special"] == 0:
        return dead("no file seen")
    groups = _group(rows)
    if not _write_list(out, _list_bytes(rows, decl.output.lower().endswith(".csv"))):
        return dead("the output cannot be written")

    lines = ["declaration sha256 " + digest]
    lines.extend("%s %d" % (name, counts[bucket]) for bucket, name in _BUCKETS)
    lines.append("seen = %s: %d = %s"
                 % (" + ".join(name for _bucket, name in _BUCKETS), seen,
                    " + ".join(str(counts[bucket]) for bucket, _name in _BUCKETS)))
    lines.append("copy groups %d" % groups)
    lines.append("near-copies are not grouped: a copy group holds files with exactly the "
                 "same bytes")
    missed = counts["unreadable"] + counts["placeholder"]
    closing = "LISTED %s: the list is written" % decl.label
    if missed:
        closing += "; %d unreadable and %d placeholder not hashed" % (counts["unreadable"],
                                                                     counts["placeholder"])
    lines.append(closing)
    return barred.Result(1 if missed else 0, True, text="".join(line + "\n" for line in lines))
