"""Turn a small Markdown source into a PDF and run the existing checks."""

import base64
from dataclasses import dataclass
import errno
import hashlib
from html import escape
import os
from pathlib import Path
import re
import shutil
import stat
import tempfile

from career_track_record import (barred, chrome_print, claims, config, page_budget, parse,
                                 pdf_text, pdf_write, statements, storage, trail, write_guard)
from career_track_record.gather_authors import _CREDENTIAL_WORDS


_MONTH_NAME = r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)"
_DATE = r"(?:[0-9]{4}(?:-(?:0[1-9]|1[0-2]))?|" + _MONTH_NAME + r" [0-9]{4})"
_DATES = _DATE + r"(?:(?: – | - )(?:" + _DATE + r"|Present))?"
_ROLE = re.compile(r"([^|]+) \| (" + _DATES + r")")
# The new page form: employer, dates, title.
_THREE_PART = re.compile(r"([^|]+) \| (" + _DATES + r") \| ([^|]+)")
# A range written with "to" reads as a normal range to a person, so the bare refusal does not
# show them the fault. This only words the refusal of a role line: it accepts nothing. It looks
# at the whole line, not only the date part, so revisit if a title that quotes such a range
# draws a misleading hint.
_TO_RANGE = re.compile(r"(?<!\w)" + _DATE + r" +(?i:to) +(?:" + _DATE + r"|Present)(?!\w)")
_TO_HINT = "; write a date range with \" - \", not \"to\""
# start keeps a "####" job heading as the person wrote it, and a page has no such level, so the
# bare refusal left them nothing to change. This only words the refusal: every line it matches is
# refused further down too. Revisit if the page gains the level.
_DEEP_HEADING = re.compile(r"#{4,} ")
_INLINE = re.compile(r"[\[\]`*\\]|~~|(?<!\w)_{1,2}\S.*?_{1,2}(?!\w)|"
                     r"<(?:[A-Za-z/!?]|[^<>\s]+@[^<>]*>)|&(?:\w+|#\w+);")
_BLOCK = re.compile(r"^(?:[#>+|]|[-=~]{2}|-(?:$| )|\d+[.)](?:$| )|:{2,})")
# A "+" then a digit or "(" opens a phone number, not a list item.
_PHONE_START = re.compile(r"\+[0-9(]")
_CLOSING_HEADING = re.compile(r" +#+$")
# A Contact: value that is one [label](address) and nothing else. _link_parts rules out two.
_LINK = re.compile(r"\[([^\[\]]*)\]\((.*)\)")
_CLAIMS_LIST = "claims-list.txt"
# The p:has(+ ul) rule keeps a group label with its bullets, as pdf_write.layout does for the
# built-in renderer. CSS cannot count lines, so here a longer paragraph above a list is kept
# with it too.
_STYLE = """\
@page { size: letter; margin: 0.65in; }
body { margin: 0; font: 10.5pt/1.43 Helvetica, Arial, sans-serif; color: #222;
       overflow-wrap: anywhere; }
header { break-inside: avoid; break-after: avoid;
         border-bottom: 1pt solid #8a542d; padding-bottom: 7pt; margin-bottom: 12pt; }
h1 { font-size: 22pt; line-height: 26pt; margin: 0 0 6pt; }
header p { font-size: 10pt; line-height: 14pt; color: #555; margin: 0 0 2pt; }
.contacts .contact { display: inline-block; max-width: 100%; }
h2 { font-size: 12pt; line-height: 15pt; color: #8a542d; margin: 16pt 0 6pt; }
header + h2 { margin-top: 0; }
h3 { font-size: 11pt; line-height: 14.3pt; margin: 8pt 0 3pt; }
h2, h3 { break-after: avoid; }
p:has(+ ul) { break-after: avoid; }
p, ul { margin: 0 0 8pt; }
ul { padding-left: 0; list-style: none; }
li { margin: 0 0 2.5pt 0.23in; text-indent: -0.14in; }
@media screen { body { max-width: 7.2in; margin: 0.65in auto; padding: 0 1em; } }
"""
# Added only for a page with a link, and a link looks as the built-in renderer draws it.
_LINK_STYLE = "a { color: inherit; text-decoration: none; }"
# Added only for a page with a title line, so the HTML of every other page stays as it was.
_TITLE_STYLE = ".title { font-size: 11pt; line-height: 14.3pt; color: #222; margin-bottom: 4pt; }"


# Added only for a styled page with a three-part job line, before the person's stylesheet.
_ROLE_TITLE_STYLE = ".role-title { display: block; }"
_CSP = "default-src 'none'; style-src 'unsafe-inline'"
_LIMIT = 64 * 1024
_FONT_LIMIT = 5 * 1024 * 1024
_FONT_SUFFIXES = (".ttf", ".otf", ".woff", ".woff2")
# First bytes, the endings they fit, and the type the data is given in the page.
_FONT_KINDS = ((b"\x00\x01\x00\x00", ".ttf", "font/ttf"), (b"true", ".ttf", "font/ttf"),
               (b"OTTO", ".otf", "font/otf"), (b"wOFF", ".woff", "font/woff"),
               (b"wOF2", ".woff2", "font/woff2"))
_HYPHENS = ("-", chr(0x2010))
_SHOWN_WORD = 40
# The one line printed when a trail row is added, and the one when the page is under an
# application folder but not directly in it (the row is then not added).
ADDED = "trail: added a row to this application's trail\n"
NOT_DIRECT = "trail: no row added: the page is not directly in its application folder\n"


# The contact line start writes when it can read none from the résumé. It is no contact.
CONTACT_PLACEHOLDER = "Contact: your email and phone"


class BuildError(Exception):
    """The source or output cannot be used."""


@dataclass(frozen=True)
class SourceLine:
    number: int
    kind: str
    text: str  # what the page shows: for a link, its label
    link: str = ""  # a contact line's address


def _link_parts(value):
    """(label, address) when the whole of a Contact: value is one link, else None."""
    found = _LINK.fullmatch(value)
    if not found or "](" in found[2] or ") " in found[2] or found[1] != found[1].strip():
        return None
    return found[1], found[2]


def _check_address(number, address):
    if not address.startswith(("https://", "mailto:")):
        reason = "must start https:// or mailto:"
    elif any(ch in " []()" for ch in address):
        reason = "cannot hold a space, bracket or parenthesis"
    elif not all(32 < ord(ch) < 127 for ch in address):
        reason = "must be printable ASCII"
    else:
        return
    raise BuildError("line %d: a link address %s" % (number, reason))


def contact_link(raw):
    """The line ``build`` reads from ``raw`` when it is a Contact: line holding a link, else
    None."""
    try:
        line = _source_line(0, raw)
    except BuildError:
        return None
    return line if line.link else None


def _source_line(number, raw):
    if raw != raw.strip() or any(ord(ch) < 32 or 127 <= ord(ch) <= 159 for ch in raw):
        raise BuildError("line %d: indentation, trailing space or control character" % number)
    for marker, kind in (("### ", "role"), ("## ", "section"), ("# ", "name"),
                         ("Title: ", "title"), ("Contact: ", "contact"), ("- ", "bullet")):
        if raw.startswith(marker):
            value = raw[len(marker):]
            if value.startswith(" "):
                raise BuildError("line %d: use one space after the marker" % number)
            break
    else:
        kind, value = "paragraph", raw
    # From here a link line is judged by its label, so every rule for a value applies to it.
    address = ""
    parts = _link_parts(value) if kind == "contact" else None
    if parts:
        value, address = parts
        _check_address(number, address)
    # Ahead of the "|" rule, which would otherwise answer for a "####" line that holds a bar and
    # leave its level unnamed.
    if _DEEP_HEADING.match(raw):
        raise BuildError("line %d: unsupported Markdown syntax: a page has no \"####\" heading; "
                         "write a role line as \"### Role | dates\", or remove the leading \"#\" "
                         "marks" % number)
    # A "|" is named as the cause, because the bare "unsupported" message gave no reason a person
    # could act on. Only the bar is named (the line itself is never quoted): a line can hold a bar
    # and another refused character, and this message wins there. Revisit if that reads wrong.
    if "|" in value and kind not in ("role", "title"):
        if kind == "contact":
            raise BuildError("line %d: unsupported Markdown syntax: a Contact: line cannot hold "
                             "\"|\"; put each detail on its own Contact: line" % number)
        raise BuildError("line %d: unsupported Markdown syntax: \"|\" is only allowed in a ### "
                         "role line or a Title: line" % number)
    phone = kind == "contact" and _PHONE_START.match(value)
    if (not value or _INLINE.search(value) or (_BLOCK.match(value) and not phone)
            or raw in ("Contact:", "Title:")):
        raise BuildError("line %d: unsupported Markdown syntax" % number)
    if kind in ("name", "section", "role") and _CLOSING_HEADING.search(value):
        raise BuildError("line %d: omit closing # markers" % number)
    if kind == "role" and not (_ROLE.fullmatch(value) or _THREE_PART.fullmatch(value)):
        hint = _TO_HINT if _TO_RANGE.search(value) else ""
        raise BuildError("line %d: use ### Role | YYYY, YYYY-MM, Mon YYYY or a date range%s"
                         % (number, hint))
    if kind in ("name", "title", "contact") and not barred.prepare(value):
        raise BuildError("line %d: %s needs searchable text" % (number, kind))
    return SourceLine(number, kind, value, address)


_TITLE_HINT = "; a job title directly under the name starts \"Title: \""


def parse_source(text):
    """Validate the source and keep each visible line with its original line number."""
    lines = []
    previous = None
    has_section = False
    has_contact = False
    for number, raw in enumerate(text.split("\n"), 1):
        # Spaces at the end of a line cannot be seen and add nothing to the page, so they stop
        # nothing, and a line of only spaces is a blank one. Spaces alone: a tab or another
        # control character there is still refused below, as is any indentation.
        raw = raw.rstrip(" ")
        if not raw:
            previous = None
            continue
        line = _source_line(number, raw)
        kind = line.kind
        if not lines and kind != "name":
            raise BuildError("line %d: start with # Name" % number)
        if lines and kind == "name":
            raise BuildError("line %d: the name can only appear once at the start" % number)
        if kind == "title":
            if len(lines) != 1:  # lines[0] is the name
                raise BuildError("line %d: put one Title: line directly after the name"
                                 % number)
        elif kind == "contact":
            if lines[-1].kind not in ("name", "title", "contact"):
                # A paragraph above this contact line is often a job title typed bare.
                hint = _TITLE_HINT if any(row.kind == "paragraph" for row in lines) else ""
                raise BuildError("line %d: put contact lines directly after the name%s"
                                 % (number, hint))
            has_contact = True
        elif lines and not has_contact:
            hint = _TITLE_HINT if kind == "paragraph" and len(lines) == 1 else ""
            raise BuildError("line %d: add a Contact: line before the body%s" % (number, hint))
        if kind == "role" and not has_section:
            raise BuildError("line %d: put a ## section before a role" % number)
        if kind == previous == "paragraph":
            raise BuildError("line %d: put a blank line between paragraphs" % number)
        has_section |= kind == "section"
        lines.append(line)
        previous = kind
    if not lines:
        raise BuildError("line 1: start with # Name")
    if lines[-1].kind in ("name", "title", "contact"):
        raise BuildError("line %d: add %s after this line" % (
            lines[-1].number, "a body" if has_contact else "a Contact: line and a body"))
    return lines


def _check_name(path, what, suffixes, needs):
    name = path.name.casefold()
    if not name.endswith(suffixes):
        raise BuildError("%s needs a %s file name" % (what, needs))
    if any(word in name for word in _CREDENTIAL_WORDS):
        raise BuildError("%s name looks like a credential" % what)


def _read_open(resolved, what, limit, shown_limit):
    """Open once, check the open file, and read at most the limit plus one byte. A named pipe
    does not hang."""
    # Each flag is looked up because a platform may lack it. Without O_BINARY, Windows would
    # change line ends and so a font's bytes. Trade-off: where O_NOFOLLOW is absent, a file
    # replaced by a link after its path was resolved is followed.
    fd = os.open(resolved, os.O_RDONLY | getattr(os, "O_NONBLOCK", 0)
                 | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0))
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise BuildError("%s is not a regular file" % what)
        with os.fdopen(fd, "rb", closefd=False) as stream:
            data = stream.read(limit + 1)
    finally:
        os.close(fd)
    if len(data) > limit:
        raise BuildError("%s exceeds %s" % (what, shown_limit))
    return data


def _read_text_file(path, what, suffix):
    try:
        _check_name(path, what, suffix, suffix)
        resolved = Path(os.path.realpath(path))
        _check_name(resolved, what, suffix, suffix)
        return _read_open(resolved, what, _LIMIT, "64 KiB").decode("utf-8-sig")
    except UnicodeDecodeError:
        raise BuildError("%s is not UTF-8" % what) from None
    except OSError as exc:
        raise BuildError("cannot read %s (%s)" % (what, exc.strerror)) from None


def _read_stylesheet(path):
    css = _read_text_file(path, "stylesheet", ".css")
    folded = css.lower()
    for token in ("@import", "url(", "<", "expression(", "\x00"):
        if token in folded:
            raise BuildError("stylesheet contains " + ("NUL" if token == "\x00" else token))
    return css


def _read_bold_list(path):
    """[(line number, term)], each term once, at its first line."""
    terms = {}
    text = _read_text_file(path, "bold list", ".txt")
    for number, raw in enumerate(re.split(r"\r\n|\r|\n", text), 1):
        term = raw.strip()
        if term and not term.startswith("#"):
            terms.setdefault(term, number)
    if not terms:
        raise BuildError("bold list holds no terms")
    return [(number, term) for term, number in terms.items()]


def _stylesheet_folder(stylesheet):
    """The folder of the file the stylesheet path leads to, every symbolic link followed."""
    try:
        # The system's own resolution first: realpath returns unresolved text for a link loop.
        os.stat(stylesheet)
        return os.path.dirname(os.path.realpath(stylesheet))
    except OSError as exc:
        raise BuildError("cannot read stylesheet (%s)" % exc.strerror) from None


def _read_font(path, folder):
    """(type, bytes) of one font inside folder, or below it."""
    needs = ".ttf, .otf, .woff or .woff2"
    try:
        _check_name(path, "font", _FONT_SUFFIXES, needs)
        os.stat(path)
        resolved = Path(os.path.realpath(path))
        _check_name(resolved, "font", _FONT_SUFFIXES, needs)
        if os.path.commonpath([folder, str(resolved)]) != folder:
            raise BuildError("font is outside the stylesheet's folder")
        data = _read_open(resolved, "font", _FONT_LIMIT, "5 MiB")
    except OSError as exc:
        if exc.errno == errno.ENXIO:
            raise BuildError("font is not a regular file") from None
        raise BuildError("cannot read font (%s)" % exc.strerror) from None
    for magic, suffix, mime in _FONT_KINDS:
        if data.startswith(magic):
            if all(name.casefold().endswith(suffix) for name in (path.name, resolved.name)):
                return mime, data
    raise BuildError("font file is not the kind its name says")


def _font_faces(fonts):
    """The @font-face rules for [(weight, type, bytes)]."""
    return "\n".join(
        "@font-face { font-family: ctr-font; font-weight: %d; src: url(data:%s;base64,%s); }"
        % (weight, mime, base64.b64encode(data).decode("ascii"))
        for weight, mime, data in fonts)


def _bold_html(text, terms, found):
    """text escaped, with each term wrapped in <b>. Matches the text before escaping; adds the
    line number of each term it bolds to found."""
    spans = []
    for number, term in sorted(terms, key=lambda row: -len(row[1])):  # stable: list order
        start = text.find(term)
        while start >= 0:
            end = start + len(term)
            if (not (start and text[start - 1].isalnum())
                    and not (end < len(text) and text[end].isalnum())
                    and not any(start < other and first < end for first, other in spans)):
                spans.append((start, end))
                found.add(number)
            start = text.find(term, start + 1)
    markup, at = [], 0
    for start, end in sorted(spans):
        markup += [escape(text[at:start]), "<b>", escape(text[start:end]), "</b>"]
        at = end
    return "".join(markup) + escape(text[at:])


def _role_html(text):
    parts = _THREE_PART.fullmatch(text)
    if parts:
        return " ".join('<span class="%s">%s</span>' % (name, escape(part))
                        for name, part in zip(("employer", "date", "role-title"),
                                              parts.groups()))
    _, comma, tail = text.rpartition(",")
    if comma and re.search(r"\b(?:[0-9]{4}|present)\b", tail, re.IGNORECASE):
        date = tail.lstrip()
        return '%s<span class="date">%s</span>' % (escape(text[:-len(date)]), escape(date))
    return escape(text)


def _contact_dots(lines):
    """{line number: what the page shows after a contact line}: a dot after each but the
    last, and none after a line that already ends in one."""
    contacts = [line for line in lines if line.kind == "contact"]
    dot = chr(0xb7)
    return {line.number: "" if line is contacts[-1] or line.text.endswith(dot) else " " + dot
            for line in contacts}


def render_html(lines, stylesheet=None, *, title=None, bold=(), found=None, fonts=()):
    """The page. bold is [(line number, term)] and found collects the numbers of the terms
    bolded; fonts is [(weight, type, bytes)]."""
    found = set() if found is None else found
    tags = {"name": "h1", "title": "p", "contact": "p", "section": "h2",
            "role": "h3", "bullet": "li", "paragraph": "p"}
    style = _STYLE.rstrip()
    if any(line.kind == "title" for line in lines):
        style += "\n" + _TITLE_STYLE
    if any(line.link for line in lines):
        style += "\n" + _LINK_STYLE
    if stylesheet is not None:
        if any(line.kind == "role" and _THREE_PART.fullmatch(line.text) for line in lines):
            style += "\n" + _ROLE_TITLE_STYLE
        if fonts:
            style += "\n" + _font_faces(fonts)
        style += "\n" + stylesheet
    policy = _CSP + ("; font-src data:" if fonts else "")
    markup = ["<!doctype html>", '<html lang="en">', '<meta charset="utf-8">',
              '<meta http-equiv="Content-Security-Policy" '
              'content="%s">' % policy,
              "<title>%s</title>" % escape(title or lines[0].text), "<style>",
              style, "</style>", "<body>", "<header>"]
    previous = None
    skills = False
    dots = _contact_dots(lines)
    for line in lines:
        kind = line.kind
        if previous == "contact" and kind != "contact":
            markup.extend(("</p>", "</header>"))
        if previous == "bullet" and kind != "bullet":
            markup.append("</ul>")
        if kind == "bullet" and previous != "bullet":
            markup.append("<ul>")
        tag = tags[kind]
        # The mark is text, so page-budget and other PDF readers can find each bullet.
        mark = chr(0x2022) + " " if kind == "bullet" else ""
        attrs = ' class="title"' if kind == "title" else ""
        text = escape(line.text)
        if stylesheet is not None:
            if kind == "section":
                skills = line.text.lower() == "skills"
            if kind == "role":
                text = _role_html(line.text)
            extra = " skills" if skills and kind in ("bullet", "paragraph") else ""
            attrs = ' class="%s%s"' % (kind, extra)
            if mark:
                mark = '<span class="mark">%s</span> ' % chr(0x2022)
            if bold and kind in ("bullet", "paragraph"):
                text = _bold_html(line.text, bold, found)
        if line.link:
            text = '<a href="%s">%s</a>' % (escape(line.link), text)
        if kind == "contact":
            # One paragraph holds every contact line, so they share a row as in the PDF.
            if previous != "contact":
                markup.append('<p class="contacts">')
            dot = dots[line.number]
            if dot:  # its own element, so a stylesheet can hide it
                dot = '<span class="contact-dot">%s</span>' % dot
            markup.append('<span class="contact">%s%s</span>' % (text, dot))
            previous = kind
            continue
        markup.append("<%s%s>%s%s</%s>" % (tag, attrs, mark, text, tag))
        previous = kind
    if previous == "bullet":
        markup.append("</ul>")
    return "\n".join(markup + ["</body>", "</html>", ""])


def _read_source(source):
    try:
        if not source.exists():
            raise BuildError("cannot find %s; check the name and the folder"
                             % barred.printed_path(str(source)))
        if not source.is_file():
            raise BuildError("source is not a regular file")
        stored = source.read_bytes()
        data = stored.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
        text = data.decode("utf-8-sig")
        try:
            return parse_source(text), stored
        except BuildError:
            route = _versions_route(source, text)
            if route:
                raise BuildError(route) from None
            raise
    except UnicodeDecodeError as exc:
        number = data[:exc.start + (3 if data.startswith(b"\xef\xbb\xbf") else 0)].count(b"\n") + 1
        raise BuildError("line %d: source is not UTF-8" % number) from None
    except OSError as exc:
        raise BuildError("cannot read source (%s)" % exc.strerror) from None


_VERSION_HEADING = re.compile(r"## (v(?:0|[1-9][0-9]*))")


def _versions_route(source, text):
    """The one-line route for a versions file (its first line is a ``## v1`` heading), which
    holds versions rather than one page, so a first-time user is not left with "start with #
    Name": the drafts extract command that writes the latest version out as a page. None when
    the text is not a versions file."""
    lines = text.split("\n")
    if not _VERSION_HEADING.fullmatch(lines[0]):
        return None
    ids = [match.group(1) for match in map(_VERSION_HEADING.fullmatch, lines) if match]
    return ("%s is a versions file, not a page; write one version out as a page first, then "
            "build that file: %s" % (barred.printed_path(str(source)),
                                      storage.extract_command(str(source), ids[-1])))


def _check_target(target, source, force):
    try:
        mode = target.lstat().st_mode
    except FileNotFoundError:
        return
    if not force:
        raise BuildError("%s already exists (use --force)" % barred.printed_path(str(target)))
    if not stat.S_ISREG(mode):
        raise BuildError("%s is not a regular output file" % barred.printed_path(str(target)))
    if target.samefile(source):
        raise BuildError("%s is the source file" % barred.printed_path(str(target)))


def _publish(staged, target, source, force):
    # Publication needs a same-filesystem temporary file, even when the browser's
    # scratch directory is on a different filesystem from the destination.
    with tempfile.NamedTemporaryFile(dir=target.parent, prefix=".track-record-",
                                     delete=False) as copy:
        temporary = Path(copy.name)
        try:
            with staged.open("rb") as original:
                shutil.copyfileobj(original, copy)
            copy.close()
            _check_target(target, source, force)
            if force:
                os.replace(temporary, target)
            else:
                os.link(temporary, target)
        finally:
            temporary.unlink(missing_ok=True)


def next_step_for(on_statement, reasons):
    """The Next line of build and finish for a line not approved, without its closing words.
    ``reasons`` are the findings' reasons: one that starts "refused" is a sentence you said no
    to, which is never offered for approval, so when every one does the line only says to reword
    or remove it, and when some do it says that first.
    approve takes a proposals file and a line under three words only as a title line or a
    statement (docs/guides/approve.md); ``on_statement`` says the record folder can hold a
    statement, so the line that names the statement is the true one."""
    refused = [reason.startswith("refused") for reason in reasons]
    reword = "Next: reword or remove each sentence you refused"
    if all(refused):
        return reword
    opening = (reword + ". For any other line, approve it with" if any(refused)
               else "Next: approve a line with")
    start = (opening + " track-record approve --proposals FILE, which lists it, "
             "then the same command with --shown and --yes (docs/guides/approve.md); ")
    if on_statement:
        return start + ("a line under three words can be proposed only as your Title: line, when "
                        "a file under sources/ holds it as a Title: line, or on a statement, when "
                        "it is a whole line of a file under sources/answers/, so reword any "
                        "other into a longer line or drop it")
    return start + ("a line under three words cannot be proposed, except your Title: line when "
                    "a file under sources/ holds it as a Title: line, so reword any other into a "
                    "longer line or drop it")


# Two lines: the second says how to turn the check on. Keep the first as it reads, since
# _which_checks and the trail row look for its opening words.
_CLAIMS_SKIPPED = ("claims: skipped (no configured claims list)\n"
                   "  to turn this check on, name your record folder: track-record setup "
                   "--folder YOUR-RECORD-FOLDER\n")


def _check_claims(lines, defaults):
    if defaults is None:
        return 0, _CLAIMS_SKIPPED
    list_path = Path(defaults.path(_CLAIMS_LIST))
    try:
        list_path.lstat()
    except FileNotFoundError:
        return 0, _CLAIMS_SKIPPED
    if not list_path.is_file():
        raise claims.ListError("the list file cannot be read")
    # Imported here because application imports this module. Which contact lines, names and
    # section headings go unchecked is decided by the code version and finish use, so there is
    # one rule for what a year is (docs/specs/storage.md, section 2 and revision 15). The cost:
    # a count from 1900 to 2099 with no lower-case word after it ("2000+ customers") is read as
    # a year and not reported. Revisit by changing the signed year rule and holds_claim, not by
    # adding a second test here. Contact lines made wholly of contact items are not read; a
    # greeting and a sign-off stay checked, since build is not told whether the page is a letter
    # or a résumé.
    from career_track_record.application import (holds_claim, is_colon_heading, is_contact_line,
                                                 heading_refusal_texts, merge_refusals)
    # A name or heading that holds no claim is not read for approval, but a refused phrase in it
    # is: a refused sentence is refused wherever it sits. A contact line of contact items is the
    # same: not read for approval, but a refused phrase that is the whole line is reported
    # (storage spec, section 2, revision 17). Only refused findings are kept from ``headings``, so
    # no contact line adds a yes to ask. A heading is refused as written and without its colon
    # (heading_refusal_texts); merge_refusals keeps one finding per line. Its approval still reads
    # the line as written.
    plain = [line for line in lines
             if not (line.kind == "contact" and is_contact_line(line.text))]
    checked = [(line.number, line.text) for line in plain
               if not (line.kind in ("name", "section") and not holds_claim(line))]
    headings = [(line.number, text) for line in plain
                if line.kind in ("name", "section") and not holds_claim(line)
                for text in heading_refusal_texts(line)]
    headings += [(line.number, line.text) for line in lines
                 if line.kind == "contact" and is_contact_line(line.text)]
    colon = [(line.number, text) for line in plain
             if is_colon_heading(line) and holds_claim(line)
             for text in heading_refusal_texts(line)]
    findings = claims.check_source_lines(list_path, checked)
    findings = merge_refusals(findings, [finding for finding in
                                         claims.check_source_lines(list_path, headings)
                                         if finding[1].startswith("refused")])
    findings = merge_refusals(findings, [finding for finding in
                                         claims.check_source_lines(list_path, colon)
                                         if finding[1].startswith("refused")])
    if not findings:
        noted = statements.on_your_word(list_path, checked)
        return 0, "claims: OK, all source lines approved\n" + (
            "claims: %s\n" % noted if noted else "")
    report = ["claims: FAIL, source lines without approval"]
    for number, reason, text in findings:
        report.append("  line %d: %s: %s" % (number, reason, text))
    # The one next step for an unapproved line.
    on_statement = statements.can_hold(list_path)
    report.append(next_step_for(on_statement, [reason for _number, reason, _text in findings])
                  + ".")
    return 1, "\n".join(report) + "\n"


def render_pdf(lines, *, version_id="", title=None):
    """The bytes of the built-in PDF for ``lines``. Raises BuildError for a character the
    built-in fonts cannot print."""
    name = lines[0].text
    try:
        return pdf_write.render([(line.number, line.kind, line.text) for line in lines],
                                title=title or name, author=name, version_id=version_id,
                                links={line.number: line.link for line in lines if line.link})
    except pdf_write.WriteError as exc:
        raise BuildError(str(exc)) from None


def _page_words(lines):
    """[(word, whether the PDF may lack it)] for every word of the page, in page order, a
    three-part job line as employer, dates, title. Only the dot the page puts after a contact
    line may be lacking, since a stylesheet can hide it; a dot the person typed may not."""
    shown = []
    dots = _contact_dots(lines)
    for line in lines:
        parts = _THREE_PART.fullmatch(line.text) if line.kind == "role" else None
        for text in parts.groups() if parts else (line.text,):
            shown.extend((word, False) for word in _words(text))
        shown.extend((word, True) for word in _words(dots.get(line.number, "")))
    return shown


def _words(text):
    return [word for word in (part.replace(chr(0x2022), "") for part in text.split()) if word]


def _pdf_words(text):
    """[(word, whether it ends its line)]."""
    found = []
    for line in text.split("\n"):
        words = _words(line)
        found.extend((word, at == len(words) - 1) for at, word in enumerate(words))
    return found


def _occurrences(words, joined):
    """[(index, head)] of each place words read joined, in text order: as one word (head is
    None), or split as head at a line end after a hyphen and the rest in the next word."""
    found = []
    for at, (word, last) in enumerate(words):
        word = word.casefold()
        if word == joined:
            found.append((at, None))
        elif (last and word.endswith(_HYPHENS) and at + 1 < len(words)
                and word[:-1] + words[at + 1][0].casefold() == joined):
            found.append((at, word))
    return found


def _dehyphenated(expected, words, at, layout):
    """Whether the word at at is expected less a hyphen at which the PDF split it there.
    pdftotext's default mode joins such a word and drops the hyphen, so the split shows only in
    the layout text, where the same occurrence, counted in text order, must be split."""
    wanted, word = expected.casefold(), words[at][0].casefold()
    for cut, ch in enumerate(wanted):
        if ch in _HYPHENS and word == wanted[:cut] + wanted[cut + 1:]:
            here = [index for index, _head in _occurrences(words, word)]
            there = _occurrences(layout(), word)
            if len(here) == len(there) and there[here.index(at)][1] == wanted[:cut + 1]:
                return True
    return False


def _taken(expected, words, at, layout):
    """How many of the PDF's words from at stand for the page's word, or 0. layout gives the
    words of the layout text and is called only for a word the default text may have joined."""
    wanted = expected.casefold()
    word, last = words[at]
    if word.casefold() == wanted:
        return 1
    if any(ch in wanted for ch in _HYPHENS) and _dehyphenated(expected, words, at, layout):
        return 1
    # A word split at a line end after a hyphen, with or without that hyphen.
    joined, used = [word], 1
    while last and word.endswith(_HYPHENS) and at + used < len(words):
        word, last = words[at + used]
        used += 1
        # Only starts of the wanted word are kept, each once, or the list doubles at every break.
        joined = list(dict.fromkeys(
            start + word for head in joined for start in (head, head[:-1])
            if (start is head or head.endswith(_HYPHENS))
            and wanted.startswith(start.casefold())))
        if any(candidate.casefold() == wanted for candidate in joined):
            return used
    return 0


def _shown_word(word):
    if word is None:
        return "nothing"
    return "'%s'" % barred.printed_path(word[:_SHOWN_WORD])


def _check_order(out, lines):
    cache = []

    def layout():
        if not cache:
            cache.append(_pdf_words(pdf_text.pdf_text(str(out), layout=True)))
        return cache[0]

    page = _page_words(lines)
    try:
        words = _pdf_words(pdf_text.pdf_text(str(out)))
        found, failed = _first_difference(page, words, layout)
    except pdf_text.PdfTextError as exc:
        return 2, "order: cannot run: pdftotext %s\n" % exc.reason
    if failed:
        return 1, "order: FAIL, word %d: expected %s, the PDF has %s\n" % (
            failed[0], _shown_word(failed[1]), _shown_word(failed[2]))
    return 0, "order: OK, %d words in page order\n" % found


def _first_difference(page, words, layout):
    """(page words found, (number, page word, PDF word) of the first difference or None). A
    word the PDF may lack is passed over when the PDF does not have it there."""
    at = found = 0
    for index, (expected, may_lack) in enumerate(page):
        used = _taken(expected, words, at, layout) if at < len(words) else 0
        if may_lack:
            # A contact line always follows. When it starts with a typed dot and the PDF has
            # only one dot here, that one is taken as the typed one.
            if (used and page[index + 1][0] == expected
                    and not (at + used < len(words)
                             and _taken(expected, words, at + used, layout))):
                used = 0
            if not used:
                continue
        if not used:
            return found, (found + 1, expected, words[at][0] if at < len(words) else None)
        at += used
        found += 1
    if at < len(words):
        return found, (found + 1, None, words[at][0])
    return found, None


def _profile_note(folder):
    """The report line for a browser profile folder that was left behind, or nothing."""
    if folder is None:
        return ""
    return ("note: the temporary browser profile could not be removed: %s\n"
            % barred.printed_path(folder))


_CHECK_STATES = {0: "passed", 1: "found a problem", 2: "could not run"}


def _which_checks(code, claims_code, claims_report):
    """One line: how the checks of the PDF file did, and how the claims check of its words did,
    with the numbers of the lines that are not approved. The numbers are read back from
    _check_claims' own report; revisit if that report's wording changes."""
    words = _CHECK_STATES[claims_code]
    if claims_report.startswith("claims: skipped"):
        words = "skipped"
    elif claims_code == 1:
        numbers = re.findall(r"^  line (\d+): ", claims_report, re.MULTILINE)
        words = "line%s %s not approved" % ("" if len(numbers) == 1 else "s", ", ".join(numbers))
    return "Checks of the PDF file: %s. Claims check: %s.\n" % (_CHECK_STATES[code], words)


def _record_built(app, source, stored, out, code, claims_report):
    """One trail row for a PDF this run wrote, holding file names only. The row's sha256 is of
    ``stored``, the page as this run read and rendered it, not of the file as it is now: it can
    be edited while Chrome prints. It never fails the build; None when the row could not be
    added."""
    try:
        digest = hashlib.sha256(out.read_bytes()).hexdigest()[:12]
    except OSError:
        digest = "not read"
    result = "a check did not pass" if code else "no check failed"
    # A skipped claims check exits 0, so the row says it did not run.
    if claims_report.startswith("claims: skipped"):
        result += ", claims not checked"
    return trail.record_after(app, kind="change",
                              what="built %s (sha256 %s); %s" % (out.name, digest, result),
                              evidence=os.path.basename(os.path.realpath(source)),
                              evidence_sha256=hashlib.sha256(stored).hexdigest())


def run(*, source, out, max_pages, force, environ, renderer="builtin", version_id="",
        stylesheet=None, title_hash=False, font=None, font_bold=None, bold=None):
    """Build once, then report PDF and source checks with their highest exit code.

    The built-in renderer writes the PDF with the standard library; ``chrome`` prints the
    HTML with a local Chrome or Chromium and keeps the HTML if the browser fails."""
    source, out = Path(source), Path(out)
    report = []
    error = ""
    # Kept apart from the report: it is printed even when a later step refuses and the report
    # is dropped.
    note = ""
    try:
        css, terms, fonts, found = None, [], [], set()
        if font is not None and stylesheet is None:
            raise BuildError("--font needs --stylesheet")
        if font_bold is not None and font is None:
            raise BuildError("--font-bold needs --font")
        if bold is not None and stylesheet is None:
            raise BuildError("--bold needs --stylesheet")
        if stylesheet is not None:
            if renderer != "chrome":
                raise BuildError("--stylesheet needs --renderer chrome")
            css = _read_stylesheet(Path(stylesheet))
        if bold is not None:
            terms = _read_bold_list(Path(bold))
        if font is not None:
            folder = _stylesheet_folder(Path(stylesheet))
            for weight, path in ((400, font), (700, font_bold)):
                if path is not None:
                    fonts.append((weight,) + _read_font(Path(path), folder))
        if out.suffix.lower() != ".pdf":
            raise BuildError("--out needs a .pdf filename")
        sidecar = out.with_suffix(".html")
        if max_pages is not None and not page_budget.valid_limit(max_pages):
            raise BuildError("--max-pages needs a whole number from 1 to 999999999")
        for target in ((out,) if renderer == "builtin" else (out, sidecar)):
            _check_target(target, source, force)
        try:
            lines, stored = _read_source(source)
        except BuildError as exc:
            # An error that names a line is one the person can mend, so it says what to do next.
            if not str(exc).startswith("line "):
                raise
            raise BuildError("%s; fix that line in %s, then run the same command again"
                             % (exc, barred.printed_path(str(source)))) from None
        title = None
        if title_hash:
            title = "%s (%s)" % (lines[0].text, hashlib.sha256(stored).hexdigest()[:8])
        defaults = config.load_defaults(environ)
        write_guard.recheck([str(out)] if renderer == "builtin" else [str(out), str(sidecar)],
                            environ)
        with tempfile.TemporaryDirectory(prefix="track-record-build-") as scratch:
            folder = Path(scratch).resolve()
            html_path, pdf_path = folder / "source.html", folder / "printed.pdf"
            html_path.write_text(render_html(lines, css, title=title, bold=terms, found=found,
                                             fonts=fonts), encoding="utf-8")
            try:
                if renderer == "builtin":
                    pdf_path.write_bytes(render_pdf(lines, version_id=version_id, title=title))
                else:
                    note = _profile_note(chrome_print.print_pdf(html_path, pdf_path, environ))
            except chrome_print.PrintError as exc:
                note = _profile_note(exc.leftover)
                error = "cannot run: " + str(exc)
                _publish(html_path, sidecar, source, force)
                report.append("HTML saved: %s\n" % barred.printed_path(str(sidecar)))
            else:
                _publish(pdf_path, out, source, force)
                report.append("PDF written: %s\n" % barred.printed_path(str(out)))
                # So a person sees where each label points.
                report.extend("link: %s -> %s\n" % (barred.printed_path(line.text),
                                                    barred.printed_path(line.link))
                              for line in lines if line.link)
                if renderer == "builtin":
                    report.append(pdf_write.replacement_report(
                        (line.number, line.text) for line in lines))
                if title is not None:
                    report.append("title: %s\n" % barred.printed_path(title))
                if terms:
                    report.append("bold: %d of %d terms found\n" % (len(found), len(terms)))
                    report.extend("bold: line %d of the list matched nothing\n" % number
                                  for number, _term in terms if number not in found)
            report.append(note)
    except write_guard.Refusal as exc:
        return barred.Result(2, False, error=exc.line)
    except config.ConfigError as exc:
        return barred.Result(2, False, error=exc.line())
    except (OSError, ValueError, BuildError) as exc:
        reason = exc.strerror if isinstance(exc, OSError) else str(exc)
        errors = "\n".join(filter(None, (error, "cannot run: " + reason)))
        return barred.Result(2, False, text=note, error=errors)

    if error:
        code = 2
        report.append("parse: skipped (no PDF written)\n")
        if max_pages is not None:
            report.append("page-budget: skipped (no PDF written)\n")
        if stylesheet is not None:
            report.append("order: skipped (no PDF written)\n")
    else:
        code, pdf_report = _check_pdf(out, lines, max_pages)
        report.append(pdf_report)
        if stylesheet is not None:
            order_code, order_report = _check_order(out, lines)
            code = max(code, order_code)
            report.append(order_report)
    try:
        claims_code, claims_report = _check_claims(lines, defaults)
    except claims.ListError as exc:
        claims_code = 2
        claims_report = "claims: cannot run: %s\n" % exc
    except OSError:
        claims_code = 2
        claims_report = "claims: cannot run: the configured list cannot be read\n"
    report.append(claims_report)
    worst = max(code, claims_code)
    if not error:
        app, direct = trail.application_of(source)
        if app is not None and not direct:
            report.append(NOT_DIRECT)
        elif app is not None and _record_built(app, source, stored, out, worst,
                                               claims_report) is not None:
            report.append(ADDED)
    # "PDF written" above must not read as success when a check did not pass.
    if worst and not error:
        # Both kinds of check end the run with the same exit code, so say which one did not pass.
        report.append(_which_checks(code, claims_code, claims_report))
        report.append("Not passed: the PDF was written, but a check above %s, so do not send "
                      "it yet. Fix what it reports, then run the same command %s\n"
                      % ("found a problem" if worst == 1 else "could not run",
                         "again." if force else "with --force, which replaces the PDF."))
    return barred.Result(worst, True, text="".join(report), error=error)


def _check_pdf(out, lines, max_pages):
    name = lines[0].text
    contacts = [line.text for line in lines
                if line.kind == "contact" and "Contact: " + line.text != CONTACT_PLACEHOLDER]
    try:
        status, findings = parse.check_file(str(out), name, contacts, [], 1)
        code = {"OK": 0, "FAIL": 1, "DEAD": 2}[status]
        report = "parse:\n" + "\n".join(findings) + "\n"
    except parse.ListError:
        code = 2
        report = "parse: cannot run: the shipped section list is missing or damaged\n"
    if max_pages is not None:
        result = page_budget.run(files=[str(out)], controls=[name], max_pages=max_pages)
        code = max(code, result.exit_code)
        report += "page-budget:\n" + (result.text if result.ran else result.error + "\n")
    return code, report
