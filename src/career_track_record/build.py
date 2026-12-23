"""Turn a small Markdown source into a PDF and run the existing checks."""

from dataclasses import dataclass
from html import escape
import os
from pathlib import Path
import re
import shutil
import stat
import tempfile

from career_track_record import (barred, chrome_print, claims, config, page_budget, parse,
                                 pdf_write, storage, write_guard)
from career_track_record.gather_authors import _CREDENTIAL_WORDS


_MONTH_NAME = r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)"
_DATE = r"(?:[0-9]{4}(?:-(?:0[1-9]|1[0-2]))?|" + _MONTH_NAME + r" [0-9]{4})"
_ROLE = re.compile(r"([^|]+) \| (" + _DATE + r"(?:(?: – | - )(?:" + _DATE + r"|Present))?)")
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
    if kind == "role" and not _ROLE.fullmatch(value):
        raise BuildError("line %d: use ### Role | YYYY, YYYY-MM, Mon YYYY or a date range"
                         % number)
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


def _check_stylesheet_name(path):
    name = path.name.casefold()
    if not name.endswith(".css"):
        raise BuildError("stylesheet needs a .css file name")
    if any(word in name for word in _CREDENTIAL_WORDS):
        raise BuildError("stylesheet name looks like a credential")


def _read_stylesheet(path):
    limit = 64 * 1024
    try:
        _check_stylesheet_name(path)
        resolved = Path(os.path.realpath(path))
        _check_stylesheet_name(resolved)
        fd = os.open(resolved, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
        try:
            if not stat.S_ISREG(os.fstat(fd).st_mode):
                raise BuildError("stylesheet is not a regular file")
            with os.fdopen(fd, "rb", closefd=False) as stream:
                data = stream.read(limit + 1)
        finally:
            os.close(fd)
        if len(data) > limit:
            raise BuildError("stylesheet exceeds 64 KiB")
        css = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise BuildError("stylesheet is not UTF-8") from None
    except OSError as exc:
        raise BuildError("cannot read stylesheet (%s)" % exc.strerror) from None
    folded = css.lower()
    for token in ("@import", "url(", "<", "expression(", "\x00"):
        if token in folded:
            raise BuildError("stylesheet contains " + ("NUL" if token == "\x00" else token))
    return css


def _role_html(text):
    _, comma, tail = text.rpartition(",")
    if comma and re.search(r"\b(?:[0-9]{4}|present)\b", tail, re.IGNORECASE):
        date = tail.lstrip()
        return '%s<span class="date">%s</span>' % (escape(text[:-len(date)]), escape(date))
    return escape(text)


def render_html(lines, stylesheet=None):
    tags = {"name": "h1", "title": "p", "contact": "p", "section": "h2",
            "role": "h3", "bullet": "li", "paragraph": "p"}
    style = _STYLE.rstrip()
    if any(line.kind == "title" for line in lines):
        style += "\n" + _TITLE_STYLE
    if any(line.link for line in lines):
        style += "\n" + _LINK_STYLE
    if stylesheet is not None:
        style += "\n" + stylesheet
    markup = ["<!doctype html>", '<html lang="en">', '<meta charset="utf-8">',
              '<meta http-equiv="Content-Security-Policy" '
              'content="default-src \'none\'; style-src \'unsafe-inline\'">',
              "<title>%s</title>" % escape(lines[0].text), "<style>",
              style, "</style>", "<body>", "<header>"]
    previous = None
    skills = False
    for line in lines:
        kind = line.kind
        if previous == "contact" and kind != "contact":
            markup.append("</header>")
        if previous == "bullet" and kind != "bullet":
            markup.append("</ul>")
        if kind == "bullet" and previous != "bullet":
            markup.append("<ul>")
        tag = tags[kind]
        # The mark is text, so page-budget and other PDF readers can find each bullet.
        mark = "\u2022 " if kind == "bullet" else ""
        attrs = ' class="title"' if kind == "title" else ""
        text = escape(line.text)
        if stylesheet is not None:
            if kind == "section":
                skills = line.text.lower() == "skills"
            if kind == "role":
                text = _role_html(line.text)
            extra = " skills" if skills and kind in ("bullet", "paragraph") else ""
            attrs = ' class="%s%s"' % (kind, extra)
        if line.link:
            text = '<a href="%s">%s</a>' % (escape(line.link), text)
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
        data = source.read_bytes().replace(b"\r\n", b"\n").replace(b"\r", b"\n")
        text = data.decode("utf-8-sig")
        try:
            return parse_source(text)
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


def _check_claims(lines, defaults):
    if defaults is None:
        return 0, "claims: skipped (no configured claims list)\n"
    list_path = Path(defaults.path(_CLAIMS_LIST))
    try:
        list_path.lstat()
    except FileNotFoundError:
        return 0, "claims: skipped (no configured claims list)\n"
    if not list_path.is_file():
        raise claims.ListError("the list file cannot be read")
    findings = claims.check_source_lines(list_path, ((line.number, line.text) for line in lines))
    if not findings:
        return 0, "claims: OK, all source lines approved\n"
    report = ["claims: FAIL, source lines without approval"]
    for number, reason, text in findings:
        report.append("  line %d: %s: %s" % (number, reason, text))
    # The one next step for an unapproved line. approve takes a proposals file, and a line
    # under three words cannot be proposed (docs/guides/approve.md), so it is reworded or
    # dropped; a title line that a file under sources/ holds is the one exception. Keep the
    # wording in step with finish's Next line in application.py.
    report.append("Next: approve a line with track-record approve --proposals FILE, which lists "
                  "it, then the same command with --shown and --yes (docs/guides/approve.md); "
                  "a line under three words cannot be proposed, except your Title: line when a "
                  "file under sources/ holds it as a Title: line, so reword any other into a "
                  "longer line or drop it.")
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


def run(*, source, out, max_pages, force, environ, renderer="builtin", version_id="",
        stylesheet=None):
    """Build once, then report PDF and source checks with their highest exit code.

    The built-in renderer writes the PDF with the standard library; ``chrome`` prints the
    HTML with a local Chrome or Chromium and keeps the HTML if the browser fails."""
    source, out = Path(source), Path(out)
    report = []
    error = ""
    try:
        css = None
        if stylesheet is not None:
            if renderer != "chrome":
                raise BuildError("--stylesheet needs --renderer chrome")
            css = _read_stylesheet(Path(stylesheet))
        if out.suffix.lower() != ".pdf":
            raise BuildError("--out needs a .pdf filename")
        sidecar = out.with_suffix(".html")
        if max_pages is not None and not page_budget.valid_limit(max_pages):
            raise BuildError("--max-pages needs a whole number from 1 to 999999999")
        for target in ((out,) if renderer == "builtin" else (out, sidecar)):
            _check_target(target, source, force)
        lines = _read_source(source)
        defaults = config.load_defaults(environ)
        write_guard.recheck([str(out)] if renderer == "builtin" else [str(out), str(sidecar)],
                            environ)
        with tempfile.TemporaryDirectory(prefix="track-record-build-") as scratch:
            folder = Path(scratch).resolve()
            html_path, pdf_path = folder / "source.html", folder / "printed.pdf"
            html_path.write_text(render_html(lines, css), encoding="utf-8")
            try:
                if renderer == "builtin":
                    pdf_path.write_bytes(render_pdf(lines, version_id=version_id))
                else:
                    chrome_print.print_pdf(html_path, pdf_path, environ)
            except chrome_print.PrintError as exc:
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
    except write_guard.Refusal as exc:
        return barred.Result(2, False, error=exc.line)
    except config.ConfigError as exc:
        return barred.Result(2, False, error=exc.line())
    except (OSError, ValueError, BuildError) as exc:
        reason = exc.strerror if isinstance(exc, OSError) else str(exc)
        errors = "\n".join(filter(None, (error, "cannot run: " + reason)))
        return barred.Result(2, False, error=errors)

    if error:
        code = 2
        report.append("parse: skipped (no PDF written)\n")
        if max_pages is not None:
            report.append("page-budget: skipped (no PDF written)\n")
    else:
        code, pdf_report = _check_pdf(out, lines, max_pages)
        report.append(pdf_report)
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
    # "PDF written" above must not read as success when a check did not pass.
    if worst and not error:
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
