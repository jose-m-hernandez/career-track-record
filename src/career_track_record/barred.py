"""Barred-wording check: where a file uses wording from the user's own barred list.

The behaviour is stated in docs/specs/barred.md. In short: fold the list and each
file's text (and name), compare in three forms, report entry numbers and line numbers
only, and call a file clean only when it was read in full and passed its control. A PDF
is read twice, in pdftotext's default mode and in its layout mode, and compared in the
three forms of each text, while its length, control and line numbers come from the
default-mode text first (spec section 3.2). Neither text holds the address behind a
link, so a PDF's link addresses are then listed with pdfinfo and each is matched as a
file name is (spec section 3.5). Where that listing cannot be trusted, because pdfinfo is
missing or older than the trusted release, the file's own result line says that its link
addresses were NOT READ.

Nothing here prints an entry, a note, matched text, a matching path, a link address or
the list's path.
"""

import collections
import functools
import os
import re
import stat
import sys
import threading
import traceback
import unicodedata

from career_track_record import pdf_links, pdf_read, pdf_text

Entry = collections.namedtuple("Entry", "number folded word")

_LINE_BREAK = re.compile(r"\r\n|\r|\n")
_CANARY = re.compile(r"barred-strings-canary-[a-z0-9]{8,}")

_UTF16_MARKS = {b"\xfe\xff": "utf-16-be", b"\xff\xfe": "utf-16-le"}
_PERCENT = re.compile(rb"%([0-9A-Fa-f]{2})")
# A PDF of ours that holds none of these has nowhere to keep a link (spec section 3.5).
_LINK_MARKS = (b"/Annot", b"/URI", b"/ObjStm", b"/Encrypt")
_LINK_REASONS = {"not found": "pdfinfo not found", "failed": "pdfinfo failed",
                 "not all read": "links not all read"}
# Ends the status line of a PDF whose link addresses were not read (spec section 6).
_NOT_READ = "; link addresses NOT READ"


class ListError(Exception):
    """The list cannot be used. The message is safe to print: no entry, no path."""


class Result(object):
    """What a run produced. ``text`` is exactly stdout; ``error`` is the one stderr line."""

    def __init__(self, exit_code, ran, text="", error=""):
        self.exit_code = exit_code
        self.ran = ran
        self.text = text
        self.error = error

    def __repr__(self):
        return "Result(exit_code=%r, ran=%r, error=%r)" % (
            self.exit_code, self.ran, self.error)


def _cannot(message):
    return Result(2, False, text="", error="cannot run: " + message)


DEBUG_VARIABLE = "CTR_DEBUG"


def internal_error(result):
    """Return ``result``, a command's own ``cannot run: ... internal error`` result, unchanged.

    Every command that turns an unforeseen error into that one line calls this inside the
    ``except`` clause that caught it. With ``CTR_DEBUG=1`` in the environment it first writes the
    caught error's traceback to standard error, never to standard output. By default it writes
    nothing, because a traceback can carry paths, so the output stays what it was. A standard
    error that cannot be written changes nothing."""
    if os.environ.get(DEBUG_VARIABLE) == "1":
        try:
            traceback.print_exc(file=sys.stderr)
            sys.stderr.flush()
        except (OSError, ValueError, AttributeError):
            pass
    return result


# ---------------------------------------------------------------- folding

def fold(text):
    """NFKC, full case folding, NFKC again, then drop every format character (Cf)."""
    text = unicodedata.normalize("NFKC", text)
    text = unicodedata.normalize("NFKC", text.casefold())
    return "".join(ch for ch in text if unicodedata.category(ch) != "Cf")


def prepare(text):
    """Fold, turn every whitespace run into one space, trim (spec section 4)."""
    return " ".join(fold(text).split())


def _fold_with_lines(text):
    """Fold each source line on its own; return (folded text, line of each folded char).

    Line breaks (LF, CRLF, lone CR) become one LF each; nothing else is a break."""
    chars = []
    lines = []
    parts = _LINE_BREAK.split(text)
    last = len(parts) - 1
    for index, part in enumerate(parts):
        number = index + 1
        folded = fold(part)
        chars.append(folded)
        lines.extend([number] * len(folded))
        if index != last:
            chars.append("\n")
            lines.append(number)
    return "".join(chars), lines


def _is_word_char(ch):
    return ch == "_" or unicodedata.category(ch)[0] in ("L", "N")


def _is_boundary(ch):
    category = unicodedata.category(ch)
    return not (category[0] == "L" or category == "Nd")


def _collapse(text, lines):
    out = []
    out_lines = []
    in_space = False
    for ch, number in zip(text, lines):
        if ch.isspace():
            if not in_space:
                out.append(" ")
                out_lines.append(number)
            in_space = True
        else:
            out.append(ch)
            out_lines.append(number)
            in_space = False
    return "".join(out), out_lines


def _rejoin(text, lines):
    """Remove a hyphen-minus that ends a line inside a word, with the whitespace after it."""
    size = len(text)
    out = []
    out_lines = []
    i = 0
    while i < size:
        ch = text[i]
        if ch == "-" and i > 0 and _is_word_char(text[i - 1]):
            j = i + 1
            while j < size and text[j] in " \t":
                j += 1
            if j < size and text[j] == "\n":
                j += 1
                while j < size and text[j].isspace():
                    j += 1
                if j < size and _is_word_char(text[j]):
                    i = j
                    continue
        out.append(ch)
        out_lines.append(lines[i])
        i += 1
    return "".join(out), out_lines


def _keep_hyphen(text, lines):
    """Keep a hyphen-minus that ends a line inside a word; remove the break after it.

    After the hyphen only spaces, tabs or form feeds may come, then one line break, then
    any whitespace, then a word character. The hyphen stays; the rest is removed."""
    size = len(text)
    out = []
    out_lines = []
    i = 0
    while i < size:
        ch = text[i]
        out.append(ch)
        out_lines.append(lines[i])
        if ch == "-" and i > 0 and _is_word_char(text[i - 1]):
            j = i + 1
            while j < size and text[j] in " \t\f":
                j += 1
            if j < size and text[j] == "\n":
                j += 1
                while j < size and text[j].isspace():
                    j += 1
                if j < size and _is_word_char(text[j]):
                    i = j
                    continue
        i += 1
    return "".join(out), out_lines


def _forms(text):
    """The joined, rejoined and hyphen-kept forms of a text, with the line of every character."""
    folded, lines = _fold_with_lines(text)
    joined = _collapse(folded, lines)
    rejoined = _collapse(*_rejoin(folded, lines))
    kept = _collapse(*_keep_hyphen(folded, lines))
    return joined, rejoined, kept


# The preflight name scan only: line breaks as str.splitlines counts them, and the
# hyphens whose wrap at a line end is removed (soft hyphen, hyphen, non-breaking hyphen).
_NAME_LINE_BREAK = re.compile("\r\n|[\n\r\x0b\x0c\x1c\x1d\x1e\x85\u2028\u2029]")
_NAME_WRAP_HYPHENS = "\u00ad\u2010\u2011"


def _is_removed_control(ch):
    """A control character (Cc) that is not whitespace: removed before the name scan."""
    return unicodedata.category(ch) == "Cc" and not ch.isspace()


def _name_forms(text):
    """The three forms for preflight only: accents and non-space controls removed, lines
    counted as str.splitlines counts them, and a soft hyphen, hyphen or non-breaking hyphen
    that ends a line (spaces or tabs may follow it) removed together with the line break."""
    decomposed = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in decomposed
                   if unicodedata.category(ch) != "Mn" and not _is_removed_control(ch))
    parts = _NAME_LINE_BREAK.split(text)
    last = len(parts) - 1
    chars = []
    lines = []
    for index, part in enumerate(parts):
        number = index + 1
        wrapped = False
        if index != last:
            body = part.rstrip(" \t")
            if body and body[-1] in _NAME_WRAP_HYPHENS:
                part = body[:-1]
                wrapped = True
        folded = fold(part)
        chars.append(folded)
        lines.extend([number] * len(folded))
        if index != last and not wrapped:
            chars.append("\n")
            lines.append(number)
    folded = "".join(chars)
    return (_collapse(folded, lines), _collapse(*_rejoin(folded, lines)),
            _collapse(*_keep_hyphen(folded, lines)))


def name_needles(name):
    """The non-empty strings the name scan looks for; none for a name it reads as empty."""
    return {value.strip() for value, _ in _name_forms(name)} - {""}


def first_name_line(text, names):
    """Earliest source line of any supplied substring, including wrapped names.

    A supplied name that folds to nothing raises ValueError, so the run stops."""
    forms = _name_forms(text)
    needles = set()
    for name in names:
        values = name_needles(name)
        if not values:
            raise ValueError("a supplied name is empty after folding")
        needles |= values
    return min((lines[at] for value, lines in forms for needle in needles
                if needle and (at := value.find(needle)) >= 0), default=None)


def _count(entry, form):
    """(count, line of the earliest match or None) of one entry in one form."""
    text, lines = form
    needle = entry.folded
    size = len(needle)
    count = 0
    first = None
    pos = 0
    while True:
        at = text.find(needle, pos)
        if at < 0:
            break
        if entry.word:
            before = at == 0 or _is_boundary(text[at - 1])
            end = at + size
            after = end >= len(text) or _is_boundary(text[end])
            if not (before and after):
                pos = at + 1
                continue
        if first is None:
            first = lines[at]
        count += 1
        pos = at + size
    return count, first


def _match(entry, forms):
    """(count, line) over all three forms: the larger count, the earlier line."""
    best = 0
    line = None
    for form in forms:
        count, first = _count(entry, form)
        best = max(best, count)
        if first is not None and (line is None or first < line):
            line = first
    return best, line


# ---------------------------------------------------------------- the list

# How long a named-pipe list is waited for until a writer opens it (spec, revision 13). There is
# deliberately no option or variable for it: only the tests shorten it, in their own process.
_PIPE_WAIT_SECONDS = 60


def _open_list(path):
    """The list file, open for reading bytes.

    Opening a named pipe blocks until a writer opens it, so that one open is made in a thread
    and given up after _PIPE_WAIT_SECONDS; the read that follows is not limited. The pipe behind
    ``<(command)`` or ``/dev/stdin`` already has its two ends and opens at once. A non-blocking
    open cannot stand in: it cannot tell "no writer yet" from a writer that came and left.

    A thread that was given up stays blocked until the process ends. Revisit that if a
    long-running process ever reads lists."""
    if not stat.S_ISFIFO(os.stat(path).st_mode):
        return open(path, "rb")
    opened = []

    def wait_for_writer():
        try:
            opened.append((open(path, "rb"), None))
        except Exception as error:
            opened.append((None, error))

    waiting = threading.Thread(target=wait_for_writer, daemon=True)
    waiting.start()
    waiting.join(_PIPE_WAIT_SECONDS)
    if not opened:
        raise ListError("the list file cannot be read")
    handle, error = opened[0]
    if error is not None:
        raise error
    return handle


def load_list(path, *, require_regular=False):
    """Read the list file; return its entries. Raises ListError with a safe message."""
    def open_nonblocking(name, flags):
        # Looked up, not named: Windows has no O_NONBLOCK, and the open must still be made.
        return os.open(name, flags | getattr(os, "O_NONBLOCK", 0))

    try:
        with (open(path, "rb", opener=open_nonblocking) if require_regular
              else _open_list(path)) as handle:
            if require_regular and not stat.S_ISREG(os.fstat(handle.fileno()).st_mode):
                raise ListError("the list file cannot be read")
            data = handle.read()
    except (OSError, ValueError, TypeError):
        raise ListError("the list file cannot be read")
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        raise ListError("the list is not valid UTF-8")
    if text.startswith("﻿"):
        text = text[1:]
    entries = []
    for line in _LINE_BREAK.split(text):
        stripped = line.strip()
        if stripped == "" or stripped[0] == "#":
            continue
        number = len(entries) + 1
        fields = line.split("\t")
        flag = fields[1] if len(fields) > 1 else ""
        word = flag.lower() == "word"
        folded = prepare(fields[0])
        if folded == "":
            raise ListError("entry %d is empty" % number)
        if number == 1 and word and _CANARY.fullmatch(folded):
            raise ListError("entry 1 is a canary and cannot carry the word flag")
        entries.append(Entry(number, folded, word))
    if not entries:
        raise ListError("the list has no entries")
    return entries


# ---------------------------------------------------------------- stripping

_BLOCK_COMMENT = re.compile(r"/\*.*?\*/", re.DOTALL)
_LINE_COMMENT = re.compile(r"(?:(?<=\s)|\A)//[^\r\n]*")
_STRING = r'"(?:[^"\\]|\\.)*"'
_NOTE_VALUE = re.compile(
    r"(?<!\w)note:\s*(" + _STRING + r"(?:\s*\+\s*" + _STRING + r")*)", re.DOTALL)


def _blank(span):
    return "".join(ch if ch in "\r\n" else " " for ch in span)


def strip_comments(text):
    text = _BLOCK_COMMENT.sub(lambda m: _blank(m.group(0)), text)
    text = _LINE_COMMENT.sub(lambda m: _blank(m.group(0)), text)

    def note(match):
        whole = match.group(0)
        start = match.start(1) - match.start(0)
        return whole[:start] + _blank(whole[start:])

    return _NOTE_VALUE.sub(note, text)


# ---------------------------------------------------------------- one file

class _Dead(Exception):
    pass


def _open_to_read(path, require_regular):
    """The file at ``path``, open for reading bytes. With ``require_regular``, anything that is
    not a regular file raises _Dead without being waited for: opening a named pipe waits for a
    writer, and a device may never end."""
    def open_nonblocking(name, flags):
        # Looked up, not named: Windows has no O_NONBLOCK, and the open must still be made.
        return os.open(name, flags | getattr(os, "O_NONBLOCK", 0))

    handle = open(path, "rb", opener=open_nonblocking if require_regular else None)
    if require_regular and not stat.S_ISREG(os.fstat(handle.fileno()).st_mode):
        handle.close()
        raise _Dead("cannot read")
    return handle


def _read_text(path, strip, captured=None, *, require_regular=False):
    if captured is not None:
        data = captured[path]
        if data is None:
            raise _Dead("cannot read")
        if path.lower().endswith(".pdf"):
            return _pdf_from_bytes(data)
        text = data.decode("utf-8", errors="replace")
        return strip_comments(text) if strip else text
    if path.lower().endswith(".pdf"):
        try:
            with _open_to_read(path, require_regular):
                pass
        except (OSError, ValueError):
            raise _Dead("cannot read")
        target = "./" + path if path.startswith("-") else path
        try:
            return pdf_text.pdf_text(target, whole=True)
        except pdf_text.PdfTextError as exc:
            raise _Dead("pdftotext " + exc.reason)
    try:
        with _open_to_read(path, require_regular) as handle:
            data = handle.read()
    except (OSError, ValueError):
        raise _Dead("cannot read")
    text = data.decode("utf-8", errors="replace")
    return strip_comments(text) if strip else text


def _pdf_from_bytes(data, layout=False):
    try:
        return pdf_text.pdf_text("-", layout=layout, data=data, whole=True)
    except pdf_text.PdfTextError as exc:
        raise _Dead("pdftotext " + exc.reason)


def _read_layout_text(path, *, require_regular=False):
    """A PDF's text as pdftotext writes it in its layout mode (spec section 3.2)."""
    try:
        with _open_to_read(path, require_regular):
            pass
    except (OSError, ValueError):
        raise _Dead("cannot read")
    target = "./" + path if path.startswith("-") else path
    try:
        return pdf_text.pdf_text(target, layout=True, whole=True)
    except pdf_text.PdfTextError as exc:
        raise _Dead("pdftotext " + exc.reason)


def _own_without_links(path, data):
    """True for a PDF this project wrote that holds no link, so that it can be checked with
    no Poppler, as its text is (``pdf_text``). Any doubt is False. The whole file is
    searched: a mark past a read limit would otherwise pass unseen."""
    try:
        if data is None:
            with open(path, "rb") as handle:
                data = handle.read()
    except (OSError, ValueError):
        return False
    return pdf_read.is_own(data) and not any(mark in data for mark in _LINK_MARKS)


def _read_links(path, captured, new_enough):
    """(whether a PDF's links were read, [(page, address bytes)]) (spec section 3.5), or _Dead.

    ``new_enough()`` says whether pdfinfo's version is trusted. When it is not, the links are
    not read and nothing about the listing makes the file DEAD, but the addresses it did list
    are still returned, so that a match counts. Only ``barred``'s own run calls this.
    ``absence`` and ``claims``' quote check read text through ``_read_text`` and skip link
    addresses, by the owner's ruling for ``absence``."""
    data = None if captured is None else captured[path]
    trusted = new_enough()
    try:
        found = pdf_links.link_addresses(path if captured is None else "-", data=data)
    except pdf_links.PdfLinksError as exc:
        if exc.reason == "not found" and _own_without_links(path, data):
            return True, []
        if trusted:
            raise _Dead(_LINK_REASONS[exc.reason])
        return False, exc.found
    return trusted, found


def _address_text(raw):
    """An address's bytes as text: UTF-16 by its mark, else UTF-8, else Latin-1."""
    encoding = _UTF16_MARKS.get(raw[:2])
    if encoding is not None:
        return raw[2:].decode(encoding, errors="replace")
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("latin-1")


def _percent_decoded(data):
    return _PERCENT.sub(lambda match: bytes([int(match.group(1), 16)]), data)


def _readings(raw):
    """An address as written and percent-decoded once, each also as UTF-8 with replacements."""
    written = _address_text(raw)
    marked = raw[:2] in _UTF16_MARKS
    # In UTF-16 a zero byte stands between "%" and its digits, so those escapes are looked
    # for in the address's text.
    decoded = _percent_decoded(written.encode("utf-8") if marked else raw)
    # One byte that is not UTF-8 makes _address_text read the whole address as Latin-1, and a
    # leading FE FF or FF FE makes it read UTF-16; either garbles a listed word elsewhere in it.
    # Replacing only the bad bytes keeps the word. These are added to the two readings, never
    # put in their place, so no match is lost.
    readings = (written, _address_text(decoded),
                raw.decode("utf-8", "replace"), decoded.decode("utf-8", "replace"))
    if marked:
        # A mark can stand before an address that is not UTF-16. Its text then shows no "%",
        # so the escapes are also looked for in its bytes.
        readings += (_percent_decoded(raw).decode("utf-8", "replace"),)
    return readings


def _link_hits(links, entries):
    """{entry number: lowest page with a matching address}. Each address is matched alone,
    so no match can run from one into another or into the page text."""
    hits = {}
    for page, raw in links:
        for reading in set(_readings(raw)):
            for entry in _name_hits(reading, entries, _is_link_control):
                hits[entry.number] = min(page, hits.get(entry.number, page))
    return hits


def _line_end_soft_hyphens(text):
    """Turn a soft hyphen that ends a line after a word character into a hyphen-minus.

    Spaces and tabs after it still count as the line's end. Every line break is kept,
    so no line number moves. Used on a PDF's layout-mode text, on the text of every other
    input file, and on every file name (spec sections 3.2 and 6)."""
    pieces = []
    start = 0
    breaks = list(_LINE_BREAK.finditer(text))
    for index in range(len(breaks) + 1):
        end = breaks[index].start() if index < len(breaks) else len(text)
        line = text[start:end]
        body = line.rstrip(" \t")
        if len(body) >= 2 and body[-1] == chr(0xAD) and _is_word_char(body[-2]):
            line = body[:-1] + "-" + line[len(body):]
        pieces.append(line)
        if index < len(breaks):
            pieces.append(breaks[index].group(0))
            start = breaks[index].end()
    return "".join(pieces)


def _is_the_list(path, list_path):
    try:
        return os.path.samefile(path, list_path)
    except (OSError, ValueError):
        return False


_SIMPLE_ESCAPES = {"\\": "\\\\", "\n": "\\n", "\r": "\\r", "\t": "\\t"}


def printed_path(path):
    """The path as given, with the characters of spec section 6 escaped in one pass."""
    out = []
    for ch in path:
        if ch in _SIMPLE_ESCAPES:
            out.append(_SIMPLE_ESCAPES[ch])
            continue
        code = ord(ch)
        category = unicodedata.category(ch)
        if category == "Cc":
            out.append("\\x%02x" % code)
        elif category == "Cf" or code in (0x2028, 0x2029):
            out.append("\\u%04x" % code if code <= 0xFFFF else "\\U%08x" % code)
        else:
            out.append(ch)
    return "".join(out)


# ---------------------------------------------------------------- split readings

# Which control characters (Cc) a split reading removes or spaces (spec section 4). A file's
# text uses _is_removed_control, those that are not whitespace; a file name and a link address
# use these.

def _is_name_control(ch):
    return unicodedata.category(ch) == "Cc"


def _is_link_control(ch):
    return ch not in "\r\n" and unicodedata.category(ch) == "Cc"


def _split_forms(text, splits):
    """The forms of the two split readings of a text, the characters ``splits`` accepts removed
    and each turned into one space, both before and after the soft-hyphen rule; none for a text
    that holds no such character. No line number moves."""
    # One LF for each break first, so that removing a character cannot join a CR to an LF.
    text = _LINE_BREAK.sub("\n", text)
    if not any(splits(ch) for ch in text):
        return ()
    removed = "".join(ch for ch in text if not splits(ch))
    spaced = "".join(" " if splits(ch) else ch for ch in text)
    forms = ()
    for reading in (removed, spaced):
        forms += _forms(reading) + _forms(_line_end_soft_hyphens(reading))
    return forms


def _name_hits(name, entries, splits=_is_name_control):
    forms = _forms(name)
    rule_forms = _forms(_line_end_soft_hyphens(name))
    split_forms = _split_forms(name, splits)
    return [e for e in entries
            if _match(e, forms)[0] > 0 or _match(e, rule_forms)[0] > 0
            or _match(e, split_forms)[0] > 0]


def _check_file(position, path, entries, controls, strip, min_chars, list_path, captured,
                new_enough, links_required):
    shown = printed_path(path)
    by_path = set(e.number for e in _name_hits(path, entries))
    by_shown = set(e.number for e in _name_hits(shown, entries))
    name_hits = [e for e in entries if e.number in by_path | by_shown]
    label = ("file #%d" % position
             if name_hits or _is_the_list(path, list_path) else shown)
    try:
        try:
            text = _read_text(path, strip, captured, require_regular=True)
            joined, rejoined, kept = _forms(text)
            split_forms = _split_forms(text, _is_removed_control)
            split_layout = ()
            read, links = True, []
            if path.lower().endswith(".pdf"):
                layout = (_read_layout_text(path, require_regular=True) if captured is None
                          else _pdf_from_bytes(captured[path], layout=True))
                extra_forms = _forms(_line_end_soft_hyphens(layout))
                split_layout = _split_forms(layout, _is_removed_control)
                read, links = _read_links(path, captured, new_enough)
                if links_required and not read:
                    raise _Dead("links not read")
            else:
                extra_forms = _forms(_line_end_soft_hyphens(text))
        except _Dead:
            raise
        except Exception:
            raise _Dead("cannot read")
        length = len(joined[0])
        if length < min_chars:
            raise _Dead("too short (%d chars, minimum %d)" % (length, min_chars))
        if not any(c in joined[0] for c in controls):
            raise _Dead("control not found")
    except _Dead as dead:
        return "DEAD", ["DEAD  %s: %s" % (label, dead.args[0])]
    found = []
    for entry in entries:
        count, line = _match(entry, (joined, rejoined, kept))
        extra_count, extra_line = _match(entry, extra_forms)
        count = max(count, extra_count)
        if line is None:
            line = extra_line
        # A split reading never moves a line that was found without one (spec section 4).
        for forms in (split_forms, split_layout):
            split_count, split_line = _match(entry, forms)
            count = max(count, split_count)
            if line is None:
                line = split_line
        if count > 0:
            found.append((entry.number, line, count))
    linked = _link_hits(links, entries)
    ending = "" if read else _NOT_READ
    if not name_hits and not found and not linked:
        return "OK", ["OK    %s: 0 of %d entries (control found; %d chars)%s"
                      % (label, len(entries), length, ending)]
    distinct = len(set(e.number for e in name_hits) | set(n for n, _l, _c in found)
                   | set(linked))
    out = ["FAIL  %s: %d entries%s" % (label, distinct, ending)]
    for entry in name_hits:
        out.append("%s:0: entry #%d (file name)" % (label, entry.number))
    for number, line, count in found:
        out.append("%s:%d: entry #%d (%d x)" % (label, line, number, count))
    for number in sorted(linked):
        out.append("%s:0: entry #%d (link address, page %d)" % (label, number, linked[number]))
    return "FAIL", out


# ---------------------------------------------------------------- the run

def run(*, list_path, files, controls, strip_comments=False, min_chars=500, captured=None,
        require_regular_list=False, links_required=False):
    """Scan each path, using its captured bytes when supplied (None values are unreadable).

    With ``links_required``, a PDF whose link addresses were not read is DEAD."""
    try:
        return _run(list_path, list(files), list(controls), strip_comments, min_chars, captured,
                    require_regular_list, links_required)
    except Exception:
        return internal_error(_cannot("internal error"))


def _run(list_path, files, controls, strip, min_chars, captured, require_regular_list,
         links_required):
    if not files:
        return _cannot("no input file")
    if not controls:
        return _cannot("no --control given")
    if not any(prepare(c) != "" for c in controls):
        return _cannot("no usable --control given")
    if not list_path:
        return _cannot("no list (give --list or set BARRED_STRINGS_PATH)")
    try:
        entries = load_list(list_path, require_regular=require_regular_list)
    except ListError as exc:
        return _cannot(str(exc))
    folded_controls = [c for c in (prepare(c) for c in controls) if c != ""]
    lines = []
    kinds = set()
    # Asked once in a run, before the first listing, and not at all without a PDF.
    new_enough = functools.lru_cache(maxsize=None)(pdf_links.new_enough)
    for position, path in enumerate(files, 1):
        kind, out = _check_file(position, path, entries, folded_controls, strip,
                                min_chars, list_path, captured, new_enough, links_required)
        kinds.add(kind)
        lines.extend(out)
    if "DEAD" in kinds:
        code = 2
    elif "FAIL" in kinds:
        code = 1
    else:
        code = 0
    return Result(code, True, text="".join(line + "\n" for line in lines))
