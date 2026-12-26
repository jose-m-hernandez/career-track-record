#!/usr/bin/env python3
"""Barred-strings scanner (list format v1).

Reads a list of barred strings, one per line, and reports every place a
repository or a set of files uses one of them: file contents and file names,
commit messages, author and committer identities and the branch name. Matching
ignores case, Unicode compatibility forms, invisible format characters and the
length of whitespace runs, and it sees through a word hyphenated across a line
break. It prints only an entry's number and a location, never an entry, a note
or the list's path, and it proves its matcher works on every run before it
scans. Exit status: 0 clean, 1 hit, 2 could not run (DEAD).
A repository scan also reads a private allow list, which can approve one entry in
one blob or commit; file names and the branch name can never be approved.
A repository scan counts the blobs that are not UTF-8 as not read as text; with
--require-utf8 the first such blob is DEAD and the file is named.
A limit of both modes: a listed word can be missed in wide text. That is UTF-16
with neither a NUL byte nor a byte-order mark (no character below U+0100, not
even a space or newline, anywhere in the file) and, for a word with a letter
above U+00FF, UTF-32 without a mark and UTF-16 that starts at an odd byte offset
behind other text. --require-utf8 stops such a blob only when its bytes are not
also valid UTF-8, and those of Russian text are.
Canonical copy kept privately; do not edit in place; re-vendor and update the pin.
"""

import collections
import hashlib
import itertools
import json
import os
import re
import stat
import subprocess
import sys
import tempfile
import unicodedata

ENTRY_FIELDS = "number written full raw word"
Entry = collections.namedtuple("Entry", ENTRY_FIELDS)

FORMS = ("raw", "joined", "rejoined")
TOGGLES = frozenset(
    ("cap", "nfkc1", "casefold", "nfkc2", "cf", "collapse", "raw", "joined",
     "rejoined", "rejoin_plus")
)

CAP_RUN = 30
LINE_CAP = 1000000  # temporary belt, raised from 10000 on 2026-10-30; lifted once the linear matching has run clean in use
PDFTOTEXT_PATHS = ("/opt/homebrew/bin/pdftotext", "/usr/local/bin/pdftotext", "/usr/bin/pdftotext")
CANARY_RE = re.compile(r"barred-strings-canary-[a-z0-9]{8,}")
USAGE = (
    "usage: barred_strings.py [repo [--repo PATH] [--require-utf8]] | "
    "paths [--names] [--strip-comments] [--control TEXT]... [--min-chars N] PATH... | "
    "check-list; all but check-list take [--porcelain]; all take [--list FILE]"
)

_WS_RUN = re.compile(r"\s+")
_LINE_BREAK = re.compile(r"\r\n|\r|\n")
_LONE_CR = re.compile(r"\r(?!\n)")
_CTRL = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f\u2028\u2029]")
_INLINE = re.compile(r"\s#")
_SHY = re.compile("\xad")
_REJOIN_PLUS = re.compile("(?<![-\u2010\xad])[-\u2010\xad]+[ \t]*(?:\n|\u2028|\u2029|\u0085)\\s*")
_REJOIN_PLAIN = re.compile("(?<!-)-+[ \t]*\n\\s*")


class ListError(Exception):
    """The list is unusable. Carries a rule name, never an entry."""

    def __init__(self, rule, line=None, entry=None):
        Exception.__init__(self, rule)
        self.rule = rule
        self.line = line
        self.entry = entry

    def reason(self):
        text = "list: " + self.rule
        if self.line is not None:
            text += " at list line %d" % self.line
        if self.entry is not None:
            text += " (entry %d)" % self.entry
        return text


class Dead(Exception):
    """A run that cannot proceed. The message is safe to print."""


class PdfFailed(Dead):
    """pdftotext was found but gave no text. A missing tool is a plain Dead, which nothing may excuse."""


class PdfRefused(PdfFailed):
    """pdftotext ran to the end and exited non-zero; a timeout or an OS error is not this."""


def _first_long_line(text):
    """Number of the first line longer than LINE_CAP code points, or 0. Never truncates."""
    for number, line in enumerate(_LINE_BREAK.split(text), 1):
        if len(line) > LINE_CAP:
            return number
    return 0


def check_cap(text, kind):
    """Refuse (DEAD) any text with a line over the cap; the text is never cut or skipped."""
    if _first_long_line(text):
        raise Dead("line over the %d-character limit (temporary) in %s" % (LINE_CAP, kind))


# ---------------------------------------------------------------- folding

def _is_mark(ch):
    return unicodedata.category(ch)[0] == "M" or ch in "\uff9e\uff9f"


def _cap(text):
    """Keep the first CAP_RUN characters of every run of combining marks."""
    marks = [ch for ch in set(text) if _is_mark(ch)]
    if not marks:
        return text
    run = re.compile("(?:[%s]){%d,}" % ("".join(re.escape(m) for m in marks), CAP_RUN + 1))
    return run.sub(lambda m: m.group(0)[:CAP_RUN], text)


def _drop_cf(text, keep=""):
    cf = [ch for ch in set(text) if unicodedata.category(ch) == "Cf" and ch not in keep]
    if not cf:
        return text
    return text.translate(dict((ord(ch), None) for ch in cf))


def fold(text, disabled=frozenset(), keep=""):
    """Cap combining runs, NFKC, casefold, NFKC, drop format characters (Cf)."""
    if not disabled and text.isascii():
        return text.lower()
    if "cap" not in disabled and not text.isascii():
        text = _cap(text)
    if "nfkc1" not in disabled:
        text = unicodedata.normalize("NFKC", text)
    if "casefold" not in disabled:
        text = text.casefold()
    if "nfkc2" not in disabled:
        text = unicodedata.normalize("NFKC", text)
    if "cf" not in disabled and not text.isascii():
        text = _drop_cf(text, keep)
    return text


def prepare(text):
    """The full preparation of an entry, control or name: fold, collapse, trim."""
    return _WS_RUN.sub(" ", fold(text)).strip()


def prepare_raw(text):
    """The raw preparation of an entry: casefold only, collapse, trim."""
    return _WS_RUN.sub(" ", text.casefold()).strip()


# ------------------------------------------------------ the three text forms

def _sub(text, lines, regex, repl):
    """Substitute like regex.sub, carrying the source line of every character."""
    if lines is None:
        return regex.sub(repl, text), None
    out = []
    out_lines = []
    pos = 0
    for found in regex.finditer(text):
        start, end = found.span()
        out.append(text[pos:start])
        out_lines.extend(lines[pos:start])
        if repl:
            out.append(repl)
            out_lines.append(lines[start])
        pos = end
    out.append(text[pos:])
    out_lines.extend(lines[pos:])
    return "".join(out), out_lines


def _fold_lines(text, func, track):
    """Apply func to each source line; return (text, line of every character).

    Line breaks (LF, CRLF, CR) become one LF each; nothing else is a break. With
    track false the whole text is folded at once, which gives the same string.
    """
    if not track:
        return func(text.replace("\r\n", "\n").replace("\r", "\n")), None
    parts = _LINE_BREAK.split(text)
    out = []
    lines = []
    last = len(parts) - 1
    for index, part in enumerate(parts):
        folded = func(part)
        out.append(folded)
        lines.extend([index + 1] * len(folded))
        if index != last:
            out.append("\n")
            lines.append(index + 1)
    return "".join(out), lines


def build_form(text, kind, disabled=frozenset(), track=False):
    """One text form as (string, line of each character or None)."""
    if kind == "raw":
        if "casefold" in disabled:
            func = lambda part: part
        else:
            func = lambda part: part.casefold()
        built, lines = _fold_lines(text, func, track)
    elif kind == "joined":
        built, lines = _fold_lines(text, lambda part: fold(part, disabled), track)
    else:
        built, lines = _fold_lines(text, lambda part: fold(part, disabled, "\xad"), track)
        regex = _REJOIN_PLAIN if "rejoin_plus" in disabled else _REJOIN_PLUS
        if "-" in built or (regex is _REJOIN_PLUS and ("\u2010" in built or "\xad" in built)):
            built, lines = _sub(built, lines, regex, "")
        if "cf" not in disabled and "\xad" in built:
            built, lines = _sub(built, lines, _SHY, "")
    if "collapse" not in disabled:
        if track:
            built, lines = _sub(built, lines, _WS_RUN, " ")
        else:
            words = built.split()
            if words:
                leading = " " if built[0].isspace() else ""
                trailing = " " if built[-1].isspace() else ""
                built = leading + " ".join(words) + trailing
            elif built:
                built = " "
    return built, lines


def _is_boundary(ch):
    category = unicodedata.category(ch)
    return not (category.startswith("L") or category == "Nd")


def _search(text, needle, word):
    """Offset of the first match of needle in text, or -1."""
    at = text.find(needle)
    while at != -1:
        if not word:
            return at
        end = at + len(needle)
        if (at == 0 or _is_boundary(text[at - 1])) and (
            end == len(text) or _is_boundary(text[end])
        ):
            return at
        at = text.find(needle, at + 1)
    return -1


def find_hits(text, entries, disabled=frozenset(), want_lines=True, *, joined=None, probes=None):
    """Return {entry number: earliest 1-based source line, or 0} for entries that hit."""
    found = {}
    for kind in FORMS:
        if kind in disabled:
            continue
        if kind == "joined" and joined is not None:
            built = joined
        else:
            built, _ = build_form(text, kind, disabled)
        if probes is not None and not probes[kind].search(built):
            continue
        for entry in entries:
            needle = entry.raw if kind == "raw" else entry.full
            at = _search(built, needle, entry.word)
            if at >= 0:
                found.setdefault(entry.number, {})[kind] = (needle, entry.word)
    if not want_lines:
        return dict((number, 0) for number in found)
    result = {}
    by_kind = {}
    for number, kinds in found.items():
        for kind in kinds:
            by_kind.setdefault(kind, []).append(number)
    for kind, numbers in by_kind.items():
        built, lines = build_form(text, kind, disabled, track=True)
        for number in numbers:
            needle, word = found[number][kind]
            line = lines[_search(built, needle, word)]
            if number not in result or line < result[number]:
                result[number] = line
    return result


# ---------------------------------------------------------------- the list

def _line_of(text, offset):
    return text.count("\n", 0, offset) + 1


def parse_list(data, ci=False):
    """Parse a list (bytes) into entries; raise ListError on any violation."""
    def fail(rule, line=None, entry=None):
        if ci:
            raise ListError(rule)
        raise ListError(rule, line, entry)

    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as err:
        fail("R-UTF8", data.count(b"\n", 0, err.start) + 1)
    if text.startswith("\ufeff"):
        text = text[1:]
    at = text.find("\ufeff")
    if at >= 0:
        fail("R-BOM", _line_of(text, at))
    found = _LONE_CR.search(text)
    if found:
        fail("R-CR", _line_of(text, found.start()))
    found = _CTRL.search(text)
    if found:
        fail("R-CTRL", _line_of(text, found.start()))

    for number, line in enumerate(_LINE_BREAK.split(text), 1):
        if len(line) > LINE_CAP:
            fail("R-LONG", number)

    entries = []
    first_line = 0
    for number, line in enumerate(text.replace("\r\n", "\n").split("\n"), 1):
        stripped = line.lstrip()
        if not stripped or stripped[0] == "#":
            continue
        fields = line.split("\t")
        field1 = fields[0]
        word = False
        if len(fields) > 1:
            flag = fields[1]
            if flag.isascii() and flag.lower() == "word":
                word = True
            elif flag.strip().casefold() == "word":
                fail("R-FLAG", number)
        if _INLINE.search(field1):
            fail("R-INLINE", number)
        full = prepare(field1)
        raw = prepare_raw(field1)
        if not full:
            fail("R-EMPTY", number, len(entries) + 1)
        if len(full) >= 2 and full[0] == full[-1] and full[0] in "\"'":
            fail("R-QUOTE", number)
        if not entries:
            first_line = number
        entries.append(Entry(len(entries) + 1, field1, full, raw, word))
    if not entries:
        fail("R-NONE")
    if not CANARY_RE.fullmatch(entries[0].full):
        fail("R-CANARY", first_line)
    if entries[0].word:
        fail("R-CANARY-FLAG", first_line)
    return entries


# ---------------------------------------------------------------- output

def printable(text):
    """Escape a path so that it cannot forge or reorder an output line."""
    simple = {"\\": "\\\\", "\n": "\\n", "\r": "\\r", "\t": "\\t"}
    out = []
    for ch in text:
        if ch in simple:
            out.append(simple[ch])
            continue
        code = ord(ch)
        category = unicodedata.category(ch)
        if category == "Cc":
            out.append("\\x%02x" % code)
        elif category in ("Cf", "Cs") or code in (0x2028, 0x2029):
            out.append("\\u%04x" % code if code <= 0xFFFF else "\\U%08x" % code)
        else:
            out.append(ch)
    return "".join(out)


WITHHELD = "a withheld path"

Hit = collections.namedtuple("Hit", "entry kind location where line")


class Report(object):
    def __init__(self, ci, porcelain):
        self.ci = ci
        self.porcelain = porcelain
        self.out = []
        self.err = []
        self.lenient = 0
        self.stale_count = 0

    def hit(self, hit):
        if self.ci:
            return
        if self.porcelain:
            self.out.append("hit\t%d\t%s\t%s\t%d" % (hit.entry, hit.kind, hit.location, hit.line))
        else:
            self.out.append("entry %d matched in %s" % (hit.entry, hit.where))

    def stale(self, numbers):
        """Allow lines that approved nothing. CI prints their count only."""
        self.stale_count = len(numbers)
        if self.ci:
            return
        for number in numbers:
            self.out.append(
                "stale\t%d" % number
                if self.porcelain else "barred-strings: allow line %d allowed nothing (stale)" % number
            )

    def done(self, hits, entries, counts):
        if self.lenient > 0:
            # This count goes first: a caller reads the lenient line directly above the summary.
            self.out.append(
                "unread\t%d" % self.lenient
                if self.porcelain else
                "barred-strings: %d blobs not read as text (not UTF-8)" % self.lenient
            )
            self.out.append(
                "lenient\t%d" % self.lenient
                if self.porcelain else
                "barred-strings: %d blob(s) scanned in lenient mode (not UTF-8; invalid bytes replaced)"
                % self.lenient
            )
        if hits or self.stale_count:
            summaries = ["%d hit(s)" % hits] if hits or self.porcelain else []
            if self.stale_count:
                summaries.append("%d stale allow line(s)" % self.stale_count)
            if self.porcelain:
                self.out.append("result\thit\t%d\t%s" % (entries, "; ".join(summaries)))
            else:
                self.out.extend("barred-strings: %s; failing" % summary for summary in summaries)
            return 1
        self.out.append(
            "result\tclean\t%d\t%s" % (entries, counts)
            if self.porcelain else "barred-strings: clean (%d entries; %s)" % (entries, counts)
        )
        return 0

    def dead(self, reason):
        if self.porcelain:
            self.out.append("result\tdead\t0\t" + reason)
        self.err.append("barred-strings: DEAD " + reason)
        return 2


# ---------------------------------------------------------------- list source

def _inside(path, top):
    path = os.path.realpath(path)
    top = os.path.realpath(top)
    return path == top or path.startswith(top.rstrip(os.sep) + os.sep)


def _inside_by_identity(path, top):
    """_inside, then a walk up the parents comparing file identity, so a path spelled
    in another letter case on a case-insensitive disk is still caught."""
    if _inside(path, top):
        return True
    try:
        top_stat = os.stat(top)
    except (OSError, ValueError):
        return False
    current = os.path.realpath(path)
    while True:
        try:
            if os.path.samestat(os.stat(current), top_stat):
                return True
        except (OSError, ValueError):
            pass
        parent = os.path.dirname(current)
        if parent == current:
            return False
        current = parent


def load_list(list_arg, environ, ci, roots):
    """Return the list's bytes. roots are folders the list must not sit in."""
    from_env = environ.get("BARRED_STRINGS") or ""
    from_path = environ.get("BARRED_STRINGS_PATH") or ""
    if ci:
        if from_path or list_arg is not None:
            raise Dead("a list file is not accepted in CI")
        if not from_env:
            raise Dead("no list")
        return from_env.encode("utf-8", "surrogateescape")
    given = [name for name, value in (("env", from_env), ("path", from_path),
                                     ("arg", list_arg)) if value]
    if list_arg is not None and not list_arg:
        raise Dead("list file cannot be read")
    if not given:
        raise Dead("no list")
    if len(given) > 1:
        raise Dead("more than one list source")
    if given[0] == "env":
        return from_env.encode("utf-8", "surrogateescape")
    path = from_path or list_arg
    for root in roots:
        if _inside_by_identity(path, root):
            raise Dead("the list file sits inside the scanned tree")
    try:
        info = os.stat(path)
        if stat.S_ISREG(info.st_mode) and info.st_nlink > 1:
            raise Dead("the list file has more than one hard link")
        with open(path, "rb") as handle:
            return handle.read()
    except (OSError, ValueError):
        raise Dead("list file cannot be read")


# --------------------------------------------------------------- allow list

_OBJECT_ID = re.compile(rb"[0-9a-f]{40}")
_ENTRY_NUMBER = re.compile(rb"[1-9][0-9]*")


def load_allow(environ, ci, top):
    """Return the allow text as bytes; empty means no allow lines."""
    from_env = environ.get("BARRED_ALLOW") or ""
    from_path = environ.get("BARRED_ALLOW_PATH") or ""
    if ci:
        if from_path:
            raise Dead("allow file is not accepted in CI")
    elif from_path:
        if from_env:
            raise Dead("more than one allow source")
        if _inside_by_identity(from_path, top):
            raise Dead("the allow file sits inside the scanned tree")
        try:
            info = os.lstat(from_path)
            if not stat.S_ISREG(info.st_mode):
                raise Dead("allow file cannot be read")
            if info.st_nlink > 1:
                raise Dead("the allow file has more than one hard link")
            with open(from_path, "rb") as handle:
                return handle.read()
        except (OSError, ValueError):
            raise Dead("allow file cannot be read")
    return from_env.encode("utf-8", "surrogateescape")


def parse_allow(data, entries, ci=False):
    """Return {(object id, entry number): allow line number}; DEAD at the first bad line.

    Entry 1, the canary, can never be approved.
    """
    check_cap(data.decode("latin-1"), "the allow list")

    def fail(line, reason):
        if ci:
            raise Dead("the allow list is malformed")
        raise Dead("allow list: line %d %s" % (line, reason))

    allow = {}
    for number, line in enumerate(data.split(b"\n"), 1):
        if any(byte >= 0x80 or byte == 0x0D for byte in line):
            fail(number, "is not ASCII text")
        if not line.strip(b" \t") or line.startswith(b"#"):
            continue
        fields = line.split(b"\t")
        if len(fields) != 3:
            fail(number, "is not three tab-separated fields")
        object_id, entry_number, reason = fields
        if not _OBJECT_ID.fullmatch(object_id):
            fail(number, "names an object id that is not 40 lowercase hex characters")
        if not _ENTRY_NUMBER.fullmatch(entry_number) or entry_number == b"1":
            fail(number, "names an entry number that is not a whole number from 2 up")
        # the length test first: int() refuses very long digit strings on newer Pythons
        if len(entry_number) > 18 or int(entry_number) > len(entries):
            fail(number, "names an entry number past the end of the list")
        if not reason or reason.startswith(b" ") or reason.endswith(b" "):
            fail(number, "has an empty reason, or one that starts or ends with a space")
        if any(not 0x20 <= byte <= 0x7E for byte in reason):
            fail(number, "is not ASCII text")
        if find_hits(reason.decode("ascii"), entries, want_lines=False):
            fail(number, "has a reason that uses a barred entry")
        key = (object_id.decode("ascii"), int(entry_number))
        if key in allow:
            fail(number, "repeats line %d" % allow[key])
        allow[key] = number
    return allow


# ---------------------------------------------------------------- self-test

def _decode(data):
    return data.decode("utf-8", errors="replace")


_BLOB_KINDS = (
    ("zip", (b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08")),
    ("gzip", (b"\x1f\x8b\x08",)),
    # bzip2: block magic (pi) or end-of-stream magic (sqrt pi: a stream that begins with an empty member).
    ("bzip2", tuple(b"BZh" + bytes([d]) + m
                    for d in range(0x31, 0x3A)
                    for m in (b"\x31\x41\x59\x26\x53\x59", b"\x17\x72\x45\x38\x50\x90"))),
    ("xz", (b"\xfd7zXZ\x00",)),
    ("7z", (b"7z\xbc\xaf\x27\x1c",)),
    # zstd: the frame magic, or a skippable frame (50 2A 4D 18 through 5F 2A 4D 18) before it.
    ("zstd", (b"\x28\xb5\x2f\xfd",) + tuple(bytes([n]) + b"\x2a\x4d\x18" for n in range(0x50, 0x60))),
    ("lz4", (b"\x04\x22\x4d\x18", b"\x02\x21\x4c\x18")),  # modern frame, then the legacy frame
    ("lzip", (b"LZIP",)),
    ("rar", (b"Rar!\x1a\x07\x00", b"Rar!\x1a\x07\x01\x00")),
    ("pdf", (b"%PDF-",)),
)
PDF_WINDOW = 1024  # a PDF reader accepts the %PDF- header anywhere in the first 1,024 bytes
# A blob that pdftotext refuses (exits non-zero) is text, not PDF, when it decodes as strict UTF-8 and the word
# "obj" (no letter right before or after it) is nowhere in it; its path plays no part.
_PDF_OBJECT_WORD = re.compile(rb"(?<![A-Za-z])obj(?![A-Za-z])")
# Blobs a person opened and found to be text, not PDF, which the rule above does not cover: their source spells the
# PDF header inside the window above, so a repository holding one in history could never finish a scan. For these ids
# only, and only when the blob decodes as UTF-8 (so its text has been scanned), any failure of a pdftotext that was
# found is not fatal. History cannot be edited; for a new file, change its bytes so it no longer looks like a PDF and
# do not add it here. An id whose blob has no header inside the window does nothing, so check for the header (with
# its hyphen) before listing one.
TEXT_NOT_PDF = frozenset((
    "80bbbd54220db1e37e71bd7fe457d802916a9508",  # a test module's blob, in history
    "9654524b1ab4ee2eb98a1e9e313a03b24a453e44",  # a test module's blob, in history
    "e96c321311b039d0e21c522dea2390441a5267fc",  # a test module's blob, in history
    "7a02c644cdb3007f27fe543152a35c3bc5985744",  # a test module's blob, in history
))
_DEAD_KINDS = frozenset(name for name, _ in _BLOB_KINDS if name != "pdf")
_BOMS = (
    (b"\xff\xfe\x00\x00", "utf-32-le"),
    (b"\x00\x00\xfe\xff", "utf-32-be"),
    (b"\xff\xfe", "utf-16-le"),
    (b"\xfe\xff", "utf-16-be"),
)


def _blob_kind(data):
    for name, magics in _BLOB_KINDS:
        if data.startswith(magics):
            return name
    if b"%PDF-" in data[:PDF_WINDOW]:
        return "pdf"
    return None


def _lenient_texts(data):
    """The decodes of a blob that is not UTF-8, one at a time (L0 to L5)."""
    has_nul = b"\x00" in data
    yield _decode(data)
    if has_nul:
        yield _decode(data.replace(b"\x00", b""))
    yield data.decode("latin-1")
    if has_nul:
        yield data.replace(b"\x00", b"").decode("latin-1")
    for bom, codec in _BOMS:
        if data.startswith(bom):
            yield data[len(bom):].decode(codec, errors="replace")
            break
    yield data.decode("utf-8", "ignore")


def _find_blob_hits(data, entries, want_lines=False, probes=None):
    """Return hits in the raw decodes and whether lenient decoding was needed."""
    try:
        texts = [data.decode("utf-8")]
        lenient = False
    except UnicodeDecodeError:
        texts = _lenient_texts(data)
        lenient = True
    found = {}
    for text in texts:
        check_cap(text, "a blob")
        for number, line in find_hits(text, entries, want_lines=want_lines, probes=probes).items():
            found.setdefault(number, line)
    return found, lenient


def _pdf_blob_text(data):
    fd, path = tempfile.mkstemp(suffix=".pdf")
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
        return _pdf_text(path)
    finally:
        try:
            os.unlink(path)
        except OSError:
            pass


def self_test(first, roots, disabled=frozenset()):
    """Prove the matcher finds entry 1 in each form, and the word rule works."""
    fd, path = tempfile.mkstemp()
    try:
        for root in roots:
            if _inside(path, root):
                raise Dead("self-test failed")
        with os.fdopen(fd, "wb") as handle:
            handle.write(("self-test line: " + first.written + "\n").encode("utf-8"))
        with open(path, "rb") as handle:
            back = _decode(handle.read())
        for kind in FORMS:
            only = frozenset(disabled) | (frozenset(FORMS) - frozenset((kind,)))
            if first.number not in find_hits(back, [first], only, False):
                raise Dead("self-test failed")
        probe = Entry(first.number, first.full, first.full, first.full, True)
        if first.number not in find_hits(" " + first.full + " ", [probe], disabled, False):
            raise Dead("self-test failed")
        if first.number in find_hits("x" + first.full + "x", [probe], disabled, False):
            raise Dead("self-test failed")
    finally:
        try:
            os.unlink(path)
        except OSError:
            pass


# ---------------------------------------------------------------- repo mode

def _git(repo, args, data=None, check=True):
    # A local replace ref would otherwise swap a clean object in for the one scanned,
    # and a graft file (in the repository or named by the caller) could cut a parent off.
    env = dict(os.environ, GIT_NO_REPLACE_OBJECTS="1", GIT_GRAFT_FILE=os.devnull)
    try:
        proc = subprocess.run(
            ["git", "-C", repo] + list(args), input=data, env=env,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
    except OSError:
        raise Dead("git cannot run")
    if check and proc.returncode != 0:
        raise Dead("a git call failed")
    return proc


def _read_blobs(repo, shas):
    shas = sorted(set(shas))
    if not shas:
        return {}
    out = _git(repo, ["cat-file", "--batch"], ("\n".join(shas) + "\n").encode("ascii")).stdout
    blobs = {}
    pos = 0
    for sha in shas:
        newline = out.index(b"\n", pos)
        header = out[pos:newline].split(b" ")
        if len(header) != 3 or header[0].decode("ascii") != sha:
            raise Dead("a git call failed")
        size = int(header[2])
        blobs[sha] = out[newline + 1:newline + 1 + size]
        pos = newline + 1 + size + 1
    return blobs


def _tree_records(repo, commit):
    tree = _git(repo, ["ls-tree", "-r", "-z", "--full-tree", commit]).stdout
    records = []
    for raw in tree.split(b"\0"):
        if not raw:
            continue
        meta, _, raw_path = raw.partition(b"\t")
        mode, _, sha = meta.decode("ascii").split(" ")
        try:
            records.append((mode, sha, raw_path.decode("utf-8")))
        except UnicodeDecodeError:
            raise Dead("a path is not UTF-8")
    return records


def _toplevel(repo):
    out = _git(repo, ["rev-parse", "--show-toplevel"]).stdout
    return out.decode("utf-8", "replace").rstrip("\n")


def _check_fork(environ):
    if environ.get("GITHUB_EVENT_NAME") != "pull_request":
        return
    try:
        with open(environ.get("GITHUB_EVENT_PATH"), encoding="utf-8") as handle:
            event = json.load(handle)
        head = ((event.get("pull_request") or {}).get("head") or {}).get("repo")
        same = bool(head) and head.get("full_name") == environ.get("GITHUB_REPOSITORY")
    except (OSError, ValueError, TypeError, AttributeError):
        same = False
    if not same:
        raise Dead("pull request from a fork; secrets are not available")


def _branch_name(environ, ci, repo):
    if ci:
        if environ.get("GITHUB_EVENT_NAME") == "pull_request":
            name = environ.get("GITHUB_HEAD_REF") or ""
        else:
            name = environ.get("GITHUB_REF_NAME") or ""
    else:
        proc = _git(repo, ["symbolic-ref", "--short", "-q", "HEAD"], check=False)
        name = proc.stdout.decode("utf-8", "replace").strip() if proc.returncode == 0 else ""
    if not name:
        raise Dead("cannot determine the branch name")
    return name


def _naming_the_file(reason, at, sha, commit, ci):
    """A DEAD reason that names the file; CI output carries no object id."""
    if ci:
        return "%s: %s" % (reason, at)
    return "%s: %s (blob %s in commit %s)" % (reason, at, sha[:12], commit[:12])


def scan_repo(repo, entries, branch, report, allow=None, require_utf8=False):
    """Scan every blob, path, commit field and the branch. Returns (hits, counts)."""
    shallow = _git(repo, ["rev-parse", "--is-shallow-repository"]).stdout.strip()
    if shallow == b"true":
        raise Dead("repository is shallow; fetch full history")
    head = _git(repo, ["rev-parse", "--verify", "-q", "HEAD^{commit}"], check=False)
    if head.returncode != 0:
        raise Dead("no commit at HEAD")

    shas = _git(repo, ["rev-list", "--reverse", "HEAD"]).stdout.decode("ascii").split()
    newest_first = _git(repo, ["rev-list", "HEAD"]).stdout.decode("ascii").split()
    if sorted(newest_first) != sorted(shas):
        raise Dead("a git call failed")
    blob_first = {}
    path_first = {}
    for commit in shas:
        in_commit = {}
        for mode, sha, path in _tree_records(repo, commit):
            if mode == "160000":
                if report.ci:
                    raise Dead("a submodule entry is in history")
                raise Dead("a submodule entry first seen in %s" % commit[:12])
            path_first.setdefault(path, commit)
            in_commit.setdefault(sha, set()).add(path)
        for sha, paths in in_commit.items():
            if sha not in blob_first:
                blob_first[sha] = (commit, sorted(paths))

    hits = set()
    path_hit = {}
    for path, commit in path_first.items():
        check_cap(path, "a path name")
        found = find_hits(path, entries, want_lines=False)
        path_hit[path] = bool(found)
        for number in found:
            where = "a file name (first seen in %s)" % commit[:12]
            hits.add((0, number, "path", "first seen in %s" % commit[:12], where, "", 0))

    blobs = _read_blobs(repo, list(blob_first))
    lenient = 0
    for sha, (commit, paths) in blob_first.items():
        data = blobs[sha]
        shown = [path for path in paths if not path_hit[path]]
        at = printable(shown[0]) if shown else WITHHELD
        kind = _blob_kind(data)
        if kind in _DEAD_KINDS:
            reason = "a blob is %s data the scanner cannot read" % kind
            if require_utf8:
                reason = _naming_the_file(reason, at, sha, commit, report.ci)
            raise Dead(reason)
        found, used_lenient = _find_blob_hits(data, entries)
        if used_lenient and require_utf8:
            raise Dead(_naming_the_file("a blob is not UTF-8 text", at, sha, commit, report.ci))
        lenient += used_lenient
        if kind == "pdf":
            try:
                found.update(find_hits(_pdf_blob_text(data), entries, want_lines=False))
            except PdfFailed as err:
                # A failed pdftotext counts as read only for UTF-8 text (read above) that is either refused
                # with no "obj" word in it, and then read as wide text too, or listed in TEXT_NOT_PDF.
                if not used_lenient and isinstance(err, PdfRefused) and not _PDF_OBJECT_WORD.search(data):
                    _add_wide_hits(found, data, entries, want_lines=False)
                elif used_lenient or sha not in TEXT_NOT_PDF:
                    if require_utf8:
                        raise Dead(_naming_the_file("pdftotext failed", at, sha, commit, report.ci))
                    raise
        else:
            _add_wide_hits(found, data, entries, want_lines=False)
        if not found:
            continue
        location = "%s (first seen at %s in %s)" % (sha[:12], at, commit[:12])
        for number in found:
            hits.add((0, number, "blob", location, "blob " + location, sha, 0))
    report.lenient = lenient

    log = _git(
        repo,
        ["log", "-z", "--no-mailmap",
         "--format=%H%x00%an%x00%ae%x00%cn%x00%ce%x00%B", "HEAD"],
    ).stdout
    fields = log.split(b"\0")
    if fields and fields[-1].strip() == b"":
        fields.pop()
    if len(fields) != 6 * len(shas):
        raise Dead("a git call failed")
    order = {}
    for index in range(len(shas)):
        chunk = fields[6 * index:6 * index + 6]
        sha = chunk[0].decode("ascii").strip()
        if sha != newest_first[index]:
            raise Dead("a git call failed")
        order[sha] = index
        try:
            parts = [part.decode("utf-8") for part in (chunk[5],) + tuple(chunk[1:5])]
        except UnicodeDecodeError:
            raise Dead("a commit is not UTF-8 text")
        for part in parts:
            check_cap(part, "a commit")
            for number in find_hits(part, entries, want_lines=False):
                hits.add((1, number, "commit", sha, "commit " + sha, sha, 0))
    check_cap(branch, "the branch name")
    for number in find_hits(branch, entries, want_lines=False):
        hits.add((2, number, "branch", "branch", "branch", "", 0))

    allow = allow or {}
    used = set()
    for item in list(hits):
        _, number, kind, _, _, sha, _ = item
        if kind in ("blob", "commit") and (sha, number) in allow:
            used.add((sha, number))
            hits.discard(item)

    def sort_key(hit):
        kind, number, _, _, where, sha, _ = hit
        return (kind, order.get(sha, 0) if kind == 1 else 0, number, where)

    for item in sorted(hits, key=sort_key):
        _, number, kind, _, where, _, line = item
        report.hit(Hit(number, kind, where, where, line))
    report.stale(sorted(line for key, line in allow.items() if key not in used))
    counts = "%d blobs; %d paths; %d commits; branch checked" % (
        len(blob_first), len(path_first), len(shas))
    return len(hits), counts


# --------------------------------------------------------------- paths mode

_LINE_COMMENT = re.compile(r"(?:(?<=\s)|\A)//[^\r\n]*")
_STRING = r'"(?:[^"\\]|\\.)*"'
_NOTE_VALUE = re.compile(
    r"(?<!\w)note:\s*(" + _STRING + r"(?:\s*\+\s*" + _STRING + r")*)", re.DOTALL)


def _blank(span):
    return "".join(ch if ch in "\r\n" else " " for ch in span)


def _strip_blocks(text):
    """Blank every block comment in one left-to-right pass, in linear time."""
    out = []
    pos = 0
    while True:
        start = text.find("/*", pos)
        if start < 0:
            break
        end = text.find("*/", start + 2)
        if end < 0:
            break
        out.append(text[pos:start])
        out.append(_blank(text[start:end + 2]))
        pos = end + 2
    out.append(text[pos:])
    return "".join(out)


def strip_comments(text):
    """Blank block comments, line comments and note string values, keeping line breaks."""
    text = _strip_blocks(text)
    text = _LINE_COMMENT.sub(lambda m: _blank(m.group(0)), text)

    def note(match):
        whole = match.group(0)
        start = match.start(1) - match.start(0)
        return whole[:start] + _blank(whole[start:])

    return _NOTE_VALUE.sub(note, text)


def _walk(paths):
    """Yield (file path, name to match) for every file under the given paths."""
    for top in paths:
        if os.path.isdir(top):
            def onerror(err):
                raise Dead("a folder cannot be listed")
            for folder, dirs, files in os.walk(top, onerror=onerror):
                dirs[:] = sorted(d for d in dirs if d != ".git")
                for name in sorted(files):
                    full = os.path.join(folder, name)
                    yield full, os.path.relpath(full, top)
        else:
            yield top, os.path.basename(top)


def find_pdftotext(candidates=None):
    if candidates is None:
        candidates = PDFTOTEXT_PATHS
    for c in candidates:
        if os.path.isfile(c) and os.access(c, os.X_OK):
            return c
    return None


def _pdf_text(path):
    tool = find_pdftotext()
    if tool is None:
        raise Dead("pdftotext not found at " + ", ".join(PDFTOTEXT_PATHS))
    try:
        done = subprocess.run(
            [tool, "./" + path if path.startswith("-") else path, "-"],
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            timeout=120,
        )
    except FileNotFoundError:
        raise Dead("pdftotext not found at " + ", ".join(PDFTOTEXT_PATHS))
    except (OSError, subprocess.TimeoutExpired):
        raise PdfFailed("pdftotext failed")
    if done.returncode != 0:
        raise PdfRefused("pdftotext failed")
    text = _decode(done.stdout)
    check_cap(text, "a PDF's text")
    return text


def _read_bytes(path):
    try:
        if not stat.S_ISREG(os.stat(path).st_mode):
            raise Dead("an input cannot be read")
        with open(path, "rb") as handle:
            return handle.read()
    except (OSError, ValueError):
        raise Dead("an input cannot be read")


def _file_text(path, data, strip):
    """Return the file text and, for PDFs, the bytes used for extraction."""
    if path.lower().endswith(".pdf"):
        return _pdf_blob_text(data), data
    text = _decode(data)
    check_cap(text, "a file")
    return (strip_comments(text) if strip else text), None


def _read_file(path, strip):
    """Return the file text and, for PDFs, the bytes used for extraction."""
    return _file_text(path, _read_bytes(path), strip)


def _wide_texts(data):
    """The wide readings of a file that holds NUL bytes or starts with a byte-order mark. An ASCII
    term in UTF-16 is valid UTF-8 (every other byte is NUL), so the UTF-8 reading of the file never joins its letters.
    Every reading is yielded, never only the one a byte-order mark names (a mislabelled BOM, or a leading NUL
    char that makes the UTF-32 BOM match first, must not hide the term): the BOM's own codec after the BOM, both UTF-16
    byte orders on the whole bytes and, when the file starts with a BOM, after 2 and after 4 bytes, and, when the file
    holds a NUL, the bytes with the NULs removed. Only ever extra readings: a hit found in any of them is added to the
    hits of the UTF-8 reading, never taken from it. The module docstring says what they still miss."""
    has_nul = b"\x00" in data
    # A marked file is read without a NUL too: Cyrillic with no space or newline has no zero byte in UTF-16.
    if not has_nul and not data.startswith(tuple(bom for bom, _ in _BOMS)):
        return
    starts = [0]
    for bom, codec in _BOMS:
        if data.startswith(bom):
            yield data[len(bom):].decode(codec, errors="replace")
            starts = [0, 2, 4]
            break
    for start in starts:
        body = data[start:]
        even = body[: len(body) - len(body) % 2]
        yield even.decode("utf-16-le", errors="replace")
        yield even.decode("utf-16-be", errors="replace")
    if has_nul:
        # Finds what the codecs above cut at the wrong byte: UTF-16 text behind a plain header of odd length (a
        # Windows ">>" onto a plain log), and UTF-32 with no mark, for letters below U+0100. Latin-1 is read as
        # well because an accented letter is then one byte that is not UTF-8. Kept last, so a hit an earlier
        # reading found keeps the line number that reading gave it.
        bare = data.replace(b"\x00", b"")
        yield _decode(bare)
        if not bare.isascii():
            yield bare.decode("latin-1")


def _add_wide_hits(found, data, entries, strip=False, want_lines=True, probes=None):
    """Add the hits in the _wide_texts readings of data to found; paths and repo mode both use this."""
    for wide in _wide_texts(data):
        try:
            check_cap(wide, "a file")
        except Dead:
            continue                      # a reading that cannot be checked adds nothing, and blocks nothing
        for number, line in find_hits(strip_comments(wide) if strip else wide, entries,
                                      want_lines=want_lines, probes=probes).items():
            found.setdefault(number, line)


def _common_prefix(strings):
    """The longest run of characters every string starts with: by character, not by path component, because these are
    search strings. Written here because newer Python warns, on stderr, about the standard library helper in os.path
    that did this."""
    # What the smallest and the largest share, every string sorted between them shares too.
    first, last = min(strings), max(strings)
    for index, char in enumerate(first):
        if char != last[index]:
            return first[:index]
    return first


def _literal_alternatives(needles, depth=8):
    """Factor common prefixes in a regex that checks only for literal presence."""
    prefix = _common_prefix(needles)
    if prefix == needles[0]:
        # Every longer alternative contains the shortest one at the same offset.
        return re.escape(prefix)
    suffixes = [needle[len(prefix):] for needle in needles]
    if depth:
        groups = itertools.groupby(suffixes, key=lambda needle: needle[0])
        alternatives = [_literal_alternatives(list(group), depth - 1) for _, group in groups]
    else:
        alternatives = [re.escape(needle) for needle in suffixes]
    return re.escape(prefix) + "(?:" + "|".join(alternatives) + ")"


def scan_paths(paths, entries, opts, report):
    """Scan files; returns (hit count, counts text)."""
    controls = []
    for control in opts["controls"]:
        check_cap(control, "a control")
        prepared = prepare(control)
        if not prepared:
            raise Dead("a control is empty")
        controls.append(prepared)
    # Use a literal search to reject forms with no candidates in one pass.
    # The ordinary matcher still handles overlapping entries and word boundaries.
    probes = None
    try:
        # Long needles can make the regex much slower than the ordinary matcher.
        if entries and all(len(entry.raw) <= 256 and len(entry.full) <= 256 for entry in entries):
            full_probe = re.compile(_literal_alternatives(sorted({entry.full for entry in entries})))
            raw_probe = re.compile(_literal_alternatives(sorted({entry.raw for entry in entries})))
            probes = {"raw": raw_probe, "joined": full_probe, "rejoined": full_probe}
    except Exception:
        # Probe setup is optional. Leave the ordinary matcher enabled.
        pass
    hits = 0
    joined_all = []
    chars = 0
    ends_in_space = False
    files = 0
    for path, name in _walk(paths):
        files += 1
        data = _read_bytes(path)
        text, pdf_bytes = _file_text(path, data, opts["strip"])
        joined = build_form(text, "joined")[0]
        if controls:
            joined_all.append(joined)
        chars += len(joined)
        if files > 1:
            # Adjacent files add one separator, which merges with either edge space.
            chars += 1 - ends_in_space - joined.startswith(" ")
        ends_in_space = joined.endswith(" ") or (files > 1 and not joined)
        shown = printable(path)
        withheld = find_hits(path, entries, want_lines=False, probes=probes) or (
            shown != path and find_hits(shown, entries, want_lines=False, probes=probes))
        label = WITHHELD if withheld else shown
        if opts["names"]:
            check_cap(name, "a path name")
            for number in sorted(find_hits(name, entries, want_lines=False, probes=probes)):
                report.hit(Hit(number, "name", label, label + " (file name)", 0))
                hits += 1
        found = find_hits(text, entries, joined=joined, probes=probes)
        if pdf_bytes is None:
            _add_wide_hits(found, data, entries, strip=opts["strip"], probes=probes)
        if pdf_bytes is not None:
            raw_hits, _ = _find_blob_hits(pdf_bytes, entries, want_lines=True, probes=probes)
            for number, line in raw_hits.items():
                found.setdefault(number, line)
        for number, line in sorted(found.items()):
            report.hit(Hit(number, "file", label, "%s:%d" % (label, line), line))
            hits += 1
    if controls:
        combined = _WS_RUN.sub(" ", " ".join(joined_all))
        if any(control not in combined for control in controls):
            raise Dead("control not found")
    if opts["min_chars"] is not None and chars < opts["min_chars"]:
        raise Dead("too short (%d chars; minimum %d)" % (chars, opts["min_chars"]))
    return hits, "%d files; %d chars" % (files, chars)


# ---------------------------------------------------------------- command line

def _parse_args(argv):
    """Return (mode, options). Raises Dead on a usage error."""
    args = list(argv)
    mode = "repo"
    if args and args[0] in ("repo", "paths", "check-list"):
        mode = args.pop(0)
    opts = {"repo": ".", "porcelain": False, "list": None, "names": False,
            "strip": False, "require_utf8": False, "controls": [], "min_chars": None, "paths": []}
    allowed = {
        "repo": ("--repo", "--porcelain", "--list", "--require-utf8"),
        "paths": ("--names", "--strip-comments", "--control", "--min-chars",
                  "--porcelain", "--list"),
        "check-list": ("--list",),
    }[mode]
    seen = set()
    index = 0
    while index < len(args):
        arg = args[index]
        index += 1
        if arg == "--":
            opts["paths"].extend(args[index:])
            break
        if arg.startswith("-") and arg != "-":
            if arg not in allowed:
                raise Dead("usage: " + USAGE)
            if arg in ("--names", "--strip-comments", "--porcelain", "--require-utf8"):
                key = {"--names": "names", "--strip-comments": "strip",
                       "--porcelain": "porcelain", "--require-utf8": "require_utf8"}[arg]
                opts[key] = True
                continue
            if index >= len(args):
                raise Dead("usage: " + USAGE)
            value = args[index]
            index += 1
            if arg == "--control":
                opts["controls"].append(value)
                continue
            if arg in seen:
                raise Dead("usage: " + USAGE)
            seen.add(arg)
            if arg == "--repo":
                opts["repo"] = value
            elif arg == "--list":
                opts["list"] = value
            else:
                if not re.fullmatch(r"[0-9]+", value) or len(value.lstrip("0")) > 18:
                    raise Dead("usage: --min-chars takes a whole number of at most 18 digits")
                opts["min_chars"] = int(value)
        else:
            opts["paths"].append(arg)
    if mode == "paths" and not opts["paths"]:
        raise Dead("usage: " + USAGE)
    if mode != "paths" and opts["paths"]:
        raise Dead("usage: " + USAGE)
    return mode, opts


def _run(argv, environ, report_holder):
    ci = environ.get("GITHUB_ACTIONS") == "true"
    mode, opts = _parse_args(argv)
    report = Report(ci, opts["porcelain"])
    report_holder.append(report)
    if mode == "check-list":
        data = load_list(opts["list"], environ, ci, [])
        entries = parse_list(data, ci)
        report.out.append(
            "barred-strings: list ok (%d entries; canary ok; sha256 %s)"
            % (len(entries), hashlib.sha256(data).hexdigest()[:12]))
        return 0, report
    if mode == "repo":
        top = _toplevel(opts["repo"])
        if ci:
            _check_fork(environ)
        roots = [top]
    else:
        for path in opts["paths"]:
            if not os.path.exists(path):
                raise Dead("an input cannot be read")
        roots = list(opts["paths"])
    data = load_list(opts["list"], environ, ci, roots)
    entries = parse_list(data, ci)
    self_test(entries[0], roots)
    if mode == "repo":
        allow = parse_allow(load_allow(environ, ci, top), entries, ci)
        branch = _branch_name(environ, ci, opts["repo"])
        hits, counts = scan_repo(opts["repo"], entries, branch, report, allow, opts["require_utf8"])
    else:
        hits, counts = scan_paths(opts["paths"], entries, opts, report)
    return report.done(hits, len(entries), counts), report


def _emit(stream_name, text):
    stream = getattr(sys, stream_name)
    buffer = getattr(stream, "buffer", None)
    if buffer is not None:
        buffer.write(text.encode("utf-8", "replace"))
        buffer.flush()
    else:
        stream.write(text)
        stream.flush()


def _fallback_report(argv, environ):
    """A report for a run that failed before its options were read."""
    return Report(environ.get("GITHUB_ACTIONS") == "true", "--porcelain" in argv)


def _mute_stdout():
    """After a failed write, send the rest of stdout to nowhere so exit stays 2."""
    try:
        fd = os.open(os.devnull, os.O_WRONLY)
        os.dup2(fd, sys.stdout.fileno())
        os.close(fd)
    except Exception:
        pass


def main(argv, environ):
    holder = []
    try:
        code, report = _run(argv, environ, holder)
    except (Dead, ListError) as err:
        reason = err.reason() if isinstance(err, ListError) else str(err)
        report = holder[0] if holder else _fallback_report(argv, environ)
        report.out[:] = []
        code = report.dead(reason)
    except Exception as err:
        report = holder[0] if holder else _fallback_report(argv, environ)
        report.out[:] = []
        code = report.dead("internal error (%s)" % type(err).__name__)
    if report.out:
        try:
            _emit("stdout", "\n".join(report.out) + "\n")
        except Exception:
            code = 2
            _mute_stdout()
            report.err.append("barred-strings: DEAD cannot write output")
    if report.err:
        try:
            _emit("stderr", "\n".join(report.err) + "\n")
        except Exception:
            pass
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:], os.environ))
