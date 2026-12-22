"""``track-record save-posting``: write the hash sidecar of a saved posting file.

Spec: docs/specs/save-posting.md (revision 7). The command records only: it makes no network
call, never changes the posting, and writes one file, ``FILE.meta.json``, whole or not at
all. Every refusal is one ``cannot run: ...`` line (exit 2) that holds neither the address
the person typed nor a name from it. The case numbers in the comments are the spec's
section 4 cases.
"""

import datetime
import os
import re
import stat
import unicodedata

from career_track_record import posting_file

MAX_BYTES = 1048576  # case 11
MAX_URL = 2048  # case 7
WARN_QUERY = "This address may carry a login or an identifier."
WARN_PATH = "This address path may name a person."
NO_WRITE = "cannot write output"  # case 10

_TIME_FORM = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z")
_ESCAPES = re.compile(r"(?:%[0-9A-Fa-f]{2})+")
_UUID = re.compile(r"[0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-"
                   r"[0-9A-Fa-f]{12}")
_HEX = re.compile(r"[0-9A-Fa-f]{20,}")
_BASE64 = re.compile(r"[A-Za-z0-9+/=_-]{20,}")
_HOST = re.compile(r"[a-z0-9.-]+")
_LETTER = re.compile(r"[A-Za-z]")
_DIGIT = re.compile(r"[0-9]")
_PORT_DIGITS = frozenset("0123456789")
_TRACKING = ("utm_*", "ref")


class SaveError(Exception):
    """A refusal; the message is one line without the ``cannot run: `` prefix."""


class Result(object):
    def __init__(self, exit_code, error=None, notices=()):
        self.exit_code = exit_code
        self.error = error
        self.notices = list(notices)


# ------------------------------------------------------------------ the address


def _decode_once(text):
    """Percent-decode ``text`` once. A ``%`` not followed by two hexadecimal digits stays as
    typed, and bytes that are not valid UTF-8 become the replacement character."""
    def one(match):
        raw = bytes(int(match.group(0)[i + 1:i + 3], 16)
                    for i in range(0, len(match.group(0)), 3))
        return raw.decode("utf-8", "replace")
    return _ESCAPES.sub(one, text)


def _plural(count):
    return "%d parameter%s" % (count, "" if count == 1 else "s")


def _query_notice(query):
    """The ``dropped query`` line: a count, and only the closed list's entries by name."""
    pieces = [piece for piece in query.split("&") if piece != ""]
    seen = set()
    for piece in pieces:
        name = piece.partition("=")[0].lower()
        if name.startswith("utm_"):
            seen.add("utm_*")
        elif name == "ref":
            seen.add("ref")
    line = "dropped query: " + _plural(len(pieces))
    listed = [entry for entry in _TRACKING if entry in seen]
    if listed:
        line += " (tracking: %s)" % ", ".join(listed)
    return line


def _host(authority, notices):
    """The stored host of ``authority`` and its port text (None when there is no colon);
    case 12. A host that is not ASCII is stored in punycode, with a notice."""
    colon = authority.rfind(":")
    host, port = (authority, None) if colon == -1 else (authority[:colon], authority[colon + 1:])
    if host == "":
        raise SaveError("address has no host")
    if authority.startswith("["):
        raise SaveError("address host is not supported")
    if "%" in host:
        raise SaveError("address host holds an encoded character")
    typed = host
    if any(ord(ch) > 127 for ch in host):
        try:
            host = host.encode("idna").decode("ascii")
        except UnicodeError:
            raise SaveError("address host is not supported")
    host = host.lower()
    if _HOST.fullmatch(host) is None:
        raise SaveError("address host is not valid")
    labels = host.split(".")
    if len(host) > 253 or any(label == "" or len(label) > 63 or label[0] == "-"
                              or label[-1] == "-" for label in labels):
        raise SaveError("address host is not valid")
    if any(ord(ch) > 127 for ch in typed):
        notices.append("host stored as %s (typed as %s)" % (host, typed))
    return host, port


def _port(port):
    """Case 13: the port to store (None for the default), or a refusal."""
    if port is None:
        return None
    if port == "" or any(ch not in _PORT_DIGITS for ch in port):
        raise SaveError("address port is not valid")
    if port[0] == "0" or int(port) > 65535:
        raise SaveError("address port is not valid")
    return None if port == "443" else port


def _is_identifier(segment):
    if _UUID.fullmatch(segment) or _HEX.fullmatch(segment):
        return True
    return (_BASE64.fullmatch(segment) is not None and _LETTER.search(segment) is not None
            and _DIGIT.search(segment) is not None)


def _check_path(path):
    """Case 14, on the path that would be stored, as typed and after one decoding."""
    for text in (path, _decode_once(path)):
        if "@" in text:
            raise SaveError("address path holds an @")
        if any(_is_identifier(segment) for segment in text.split("/")):
            raise SaveError("address path holds an identifier")


def stored_address(url, keep_path=False, keep_query=False):
    """(address as stored, notices) for ``--url``; raises SaveError on a refusal. The checks
    run in the spec's order: cases 7, 8, 6, 5, 12, 13, then 14 when the path is kept."""
    if len(url) > MAX_URL:
        raise SaveError("address is longer than %d characters" % MAX_URL)
    for text in (url, _decode_once(url)):
        if any(unicodedata.category(ch)[0] in "CZ" for ch in text):
            raise SaveError("address holds a control, format or space character")
    scheme, colon, rest = url.partition(":")
    if colon == "" or scheme.lower() != "https":
        raise SaveError("address is not https")
    authority, tail = "", ""
    if rest.startswith("//"):
        after = rest[2:]
        end = min([i for i in (after.find(mark) for mark in "/?#") if i != -1] or [len(after)])
        authority, tail = after[:end], after[end:]
        if "@" in authority or "@" in _decode_once(authority):
            raise SaveError("address has userinfo; remove the sign-in details and the @ before "
                            "the host, then run the command again")
    if "\\" in url:
        raise SaveError("address holds a backslash")
    if not rest.startswith("//"):
        raise SaveError("address has no // after https:")
    notices = []
    host, port = _host(authority, notices)
    port = _port(port)
    base = "https://" + host + ("" if port is None else ":" + port)
    before_fragment, hash_mark, _fragment = tail.partition("#")
    path, question, query = before_fragment.partition("?")
    if keep_path:
        segments = path.split("/")
        parameters = sum(1 for segment in segments if ";" in segment)
        path_stored = "/".join(segment.partition(";")[0] for segment in segments)
        _check_path(path_stored)
        if parameters:
            notices.append("dropped path parameters: %d" % parameters)
    else:
        path_stored = ""
        if path not in ("", "/"):
            notices.append("dropped path")
    if keep_query:
        stored = base + path_stored + tail[len(path):]
        notices.append(WARN_QUERY)
    else:
        stored = base + path_stored
        if question:
            notices.append(_query_notice(query))
        if hash_mark:
            notices.append("dropped fragment")
    if keep_path:
        notices.append(WARN_PATH)
    return stored, notices


# ----------------------------------------------------------------------- the time


def _fetched_at(value):
    """Case 9: ``value`` as given when it is a real instant in UTC, else a refusal."""
    if _TIME_FORM.fullmatch(value) is None:
        raise SaveError("--fetched-at is not a time in the form YYYY-MM-DDTHH:MM:SSZ")
    numbers = [int(part) for part in re.split(r"[-T:Z]", value) if part != ""]
    try:
        datetime.datetime(*numbers)
    except ValueError:
        raise SaveError("--fetched-at is not a time that exists")
    return value


def _clock():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ---------------------------------------------------------------------- the files


def _size(fd):
    return os.fstat(fd).st_size


def _read(handle, count):
    return handle.read(count)


def _read_posting(path):
    """The posting's bytes: at most MAX_BYTES, read through one descriptor opened without
    following a link, and never more than the cap plus one byte (cases 1 and 11)."""
    if not os.path.basename(path).endswith(".txt"):
        raise SaveError("the file is missing, is not a regular file or does not end in .txt")
    try:
        before = os.lstat(path)
    except OSError:
        raise SaveError("the file is missing, is not a regular file or does not end in .txt")
    if not stat.S_ISREG(before.st_mode):
        raise SaveError("the file is missing, is not a regular file or does not end in .txt")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    try:
        fd = os.open(path, flags)
    except OSError:
        raise SaveError("the file cannot be read")
    with os.fdopen(fd, "rb") as handle:
        if not stat.S_ISREG(os.fstat(handle.fileno()).st_mode):
            raise SaveError("the file is missing, is not a regular file or does not end in .txt")
        if _size(handle.fileno()) > MAX_BYTES:
            raise SaveError("the file is larger than %d bytes" % MAX_BYTES)
        try:
            data = _read(handle, MAX_BYTES + 1)
        except OSError:
            raise SaveError("the file cannot be read")
    if len(data) > MAX_BYTES:
        raise SaveError("the file is larger than %d bytes" % MAX_BYTES)
    return data


def _write_temp(fd, content):
    """Write all of ``content`` to the open descriptor ``fd`` and close it."""
    with os.fdopen(fd, "wb") as handle:
        handle.write(content)
        handle.flush()
        os.fsync(handle.fileno())


def _link(source, destination):
    os.link(source, destination)


def _remove(path):
    try:
        os.unlink(path)
    except OSError:
        pass


def _write_whole(sidecar, content):
    """Create ``sidecar`` with ``content``, whole or not at all and never over anything: the
    bytes go to a new temporary name in the same folder (created exclusively and without
    following a link), which is then linked to the final name and removed. A link fails when
    anything, a dangling symbolic link included, is at the final name. There is no fallback
    to a rename. Returns "exists" when the final name was taken, else "ok"; raises OSError
    when the write or the link fails. A stop that is not an ``Exception`` (a kill) leaves the
    temporary file in place and nothing at the final name."""
    folder = os.path.dirname(sidecar) or "."
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
    for _attempt in range(100):
        temp = os.path.join(folder, ".save-posting-" + os.urandom(8).hex() + ".tmp")
        try:
            fd = os.open(temp, flags, 0o666)
            break
        except FileExistsError:
            continue
    else:
        raise OSError("no free temporary name")
    try:
        _write_temp(fd, content)
        _link(temp, sidecar)
    except FileExistsError:
        _remove(temp)
        return "exists"
    except Exception:
        _remove(temp)
        raise
    _remove(temp)
    return "ok"


# ------------------------------------------------------------------------ the run


def run(path, url=None, keep_path=False, keep_query=False, fetched_at=None):
    """Save the sidecar of ``path``; a Result with exit 0 or 2."""
    try:
        return _run(path, url, keep_path, keep_query, fetched_at)
    except SaveError as exc:
        return Result(2, "cannot run: %s" % exc)


def _run(path, url, keep_path, keep_query, fetched_at):
    if url is None and (keep_path or keep_query or fetched_at is not None):
        raise SaveError("--keep-path, --keep-query and --fetched-at need --url")
    if keep_query and not keep_path:
        raise SaveError("--keep-query needs --keep-path")
    if fetched_at is not None:
        fetched_at = _fetched_at(fetched_at)
    notices = []
    source = "pasted"
    if url is not None:
        source, notices = stored_address(url, keep_path, keep_query)
        if fetched_at is None:
            fetched_at = _clock()
    data = _read_posting(path)
    sidecar = path + ".meta.json"
    if os.path.lexists(sidecar):
        raise SaveError("a sidecar is already there; remove it first to save again")
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        raise SaveError("the file is not valid UTF-8 or holds only whitespace")
    if text.strip() == "":
        raise SaveError("the file is not valid UTF-8 or holds only whitespace")
    if data.startswith(b"source_url:"):
        raise SaveError("the file begins with source_url: and needs no sidecar")
    content = posting_file.sidecar_text(data, source, fetched_at).encode("utf-8")
    try:
        outcome = _write_whole(sidecar, content)
    except OSError:
        raise SaveError(NO_WRITE)
    if outcome == "exists":
        raise SaveError("a sidecar is already there; remove it first to save again")
    return Result(0, notices=notices)
