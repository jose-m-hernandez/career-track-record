"""The text of a Word (.docx) file, read with the standard library.

A .docx file is a zip archive; its body is word/document.xml. Each paragraph becomes one line,
a list paragraph starts with "- ", a heading style becomes a Markdown heading, and a table row
becomes one line with its cells joined by " | ", and the rows of a table inside one of its cells
follow it. Content controls and other wrappers around a paragraph, table, row or cell are read
through. Pictures, text boxes, headers, footers, footnotes, endnotes and comments are not read;
unread_parts names the ones that hold words.

Known limit: numbered lists lose their numbers, and a heading is found only by a style named
Heading or Title.
"""

import itertools
import re
import zipfile
import zlib
import xml.etree.ElementTree as ElementTree

_W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
_MC = "{http://schemas.openxmlformats.org/markup-compatibility/2006}"
# What _blocks gives, and what it never looks inside: property elements hold settings, not words,
# and text boxes are not read.
_BLOCK_TAGS = frozenset(_W + name for name in ("p", "tbl", "tr", "tc"))
_NOT_WALKED = frozenset(_W + name for name in
                        ("pPr", "tblPr", "trPr", "tcPr", "sectPr", "txbxContent"))
# Tracked deletions and moved-from text. Around a whole paragraph or table of the body they are
# not entered; around a row or a cell they are, and the paragraph reader then takes whatever is
# stored as ordinary text. The two levels differ so that wrapper support changes neither. Revisit
# if a real file shows deleted words coming through.
_BODY_NOT_WALKED = _NOT_WALKED | {_W + "del", _W + "moveFrom"}
_MOST_BYTES = 50 * 1024 * 1024
_DOCUMENT = "word/document.xml"
# The parts outside the body that text() does not read, in the order unread_parts names them.
# Text boxes are inside the body and are checked apart, in document.xml.
_UNREAD_PARTS = (
    ("header", re.compile(r"word/header\d*\.xml\Z")),
    ("footer", re.compile(r"word/footer\d*\.xml\Z")),
    ("footnotes", re.compile(r"word/footnotes\.xml\Z")),
    ("endnotes", re.compile(r"word/endnotes\.xml\Z")),
)
_NOT_WORD = ("this is not a Word .docx file; save it from Word as .docx, or as plain text, and "
             "try again")


class DocxError(Exception):
    """A file that cannot be read as Word; the message says what to do instead."""


def _outside_text_boxes(node, tag=None):
    """``node`` and the elements under it, in document order, leaving out everything inside
    a text box (``w:txbxContent``), which this module does not read. With ``tag``, only the
    elements with that tag."""
    if node.tag == _W + "txbxContent":
        return
    if tag is None or node.tag == tag:
        yield node
    for child in node:
        for found in _outside_text_boxes(child, tag):
            yield found


def _is_struck(run):
    """Whether the run's own properties strike it through, once or twice. A style's
    strike-through is not looked up."""
    props = run.find(_W + "rPr")
    if props is None:
        return False
    return any(mark is not None and mark.get(_W + "val") not in ("0", "false", "none", "off")
               for mark in (props.find(_W + "strike"), props.find(_W + "dstrike")))


def _one_line(parts):
    return re.sub(r"\s+", " ", "".join(parts)).strip()


def _dropped_hyphens(paragraph):
    """The non-breaking hyphens that go with words this module does not read: those in a tracked
    deletion, and those in moved-from text that is stored as deleted text."""
    gone = list(paragraph.iter(_W + "del"))
    gone += [moved for moved in paragraph.iter(_W + "moveFrom")
             if moved.find(".//" + _W + "delText") is not None]
    return {hyphen for wrapper in gone for hyphen in wrapper.iter(_W + "noBreakHyphen")}


def _blocks(node, skipped=_NOT_WALKED):
    """The paragraphs, tables, rows and cells nearest under ``node``, in document order, looking
    through every other element except those in ``skipped``. Word wraps whole blocks, rows and
    cells in content controls, tracked changes, smart tags and other elements, so a list of the
    wrappers to enter would drop the words under any it missed. A block is not entered, so that a
    table inside a table is not read a second time as the outer table's own."""
    given = 0

    def one_branch(alternate):
        # The same content written more than once: the first Choice, or, when that holds no
        # block, the Fallback. Never both, which would double the words. The walk below finishes
        # the Choice before asking for the next element, so ``given`` is then up to date.
        before = given
        for name in ("Choice", "Fallback"):
            branch = alternate.find(_MC + name)
            if given == before and branch is not None:
                yield branch

    # A stack of the levels still being read, not recursion: a file can nest wrappers more
    # deeply than Python lets a function call itself.
    levels = [iter(node)]
    while levels:
        child = next(levels[-1], None)
        if child is None:
            levels.pop()
        elif child.tag in _BLOCK_TAGS:
            given += 1
            yield child
        elif child.tag == _MC + "AlternateContent":
            levels.append(one_branch(child))
        elif child.tag not in skipped:
            levels.append(iter(child))


def _table_lines(table, notice):
    """One line for each row of ``table`` with words of its own, its cells joined by " | ". The
    lines of a table inside one of the row's cells follow that row's line."""
    lines = []
    for row in _blocks(table):
        if row.tag != _W + "tr":
            continue
        cells, nested = [], []
        for cell in _blocks(row):
            if cell.tag != _W + "tc":
                continue
            words = []
            for block in _blocks(cell):
                if block.tag == _W + "tbl":
                    nested.extend(_table_lines(block, notice))
                    continue
                words.extend(_paragraph_text(p, notice)
                             for p in _outside_text_boxes(block, _W + "p"))
            cells.append(" ".join(filter(None, words)))
        if any(cells):
            lines.append(" | ".join(cells))
        lines.extend(nested)
    return lines


def _paragraph_text(paragraph, struck=None):
    """The paragraph's words on one line. With ``struck``, a dict, the paragraph's struck-through
    spans are put in it under the paragraph, so that one read twice is counted once."""
    parts, marks, mark = [], [], False
    dropped = _dropped_hyphens(paragraph)
    for node in _outside_text_boxes(paragraph):
        if node.tag == _W + "r":
            mark = _is_struck(node)
            continue
        if node.tag == _W + "t" and node.text:
            parts.append(node.text)
        elif node.tag == _W + "noBreakHyphen" and node not in dropped:
            parts.append("-")
        elif node.tag == _W + "tab":
            parts.append(" ")
        elif node.tag in (_W + "br", _W + "cr"):
            parts.append(" ")
        else:
            continue
        marks.append(mark)
    if struck is not None:
        # Struck runs that follow one another are one span.
        spans = (_one_line(part for part, _mark in group)
                 for marked, group in itertools.groupby(zip(parts, marks), lambda pair: pair[1])
                 if marked)
        struck[paragraph] = [span for span in spans if span]  # spaces only: no span
    return _one_line(parts)


def _style(paragraph):
    props = paragraph.find(_W + "pPr")
    if props is None:
        return "", False
    style = props.find(_W + "pStyle")
    name = style.get(_W + "val", "") if style is not None else ""
    listed = props.find(_W + "numPr") is not None
    return name, listed


def _parts(path, wanted, tolerant=False):
    """[(name, bytes)] for each part of the .docx at ``path`` (a path or a file object) whose name
    ``wanted`` accepts, in archive order. The errors are the ones text() has always given. With
    ``tolerant``, a part that cannot be read (damaged, or over the size limit) is given as None
    instead of stopping the read."""
    try:
        with zipfile.ZipFile(path) as archive:
            found = []
            for info in archive.infolist():
                if not wanted(info.filename):
                    continue
                if info.file_size > _MOST_BYTES and not tolerant:
                    raise DocxError("the Word file's text is over 50 MB")
                if not tolerant:
                    found.append((info.filename, archive.read(info)))
                    continue
                try:
                    if info.file_size > _MOST_BYTES:
                        raise ValueError("over the size limit")
                    found.append((info.filename, archive.read(info)))
                except (zipfile.BadZipFile, KeyError, NotImplementedError, EOFError,
                        ValueError, RuntimeError, zlib.error):
                    found.append((info.filename, None))
            return found
    except RuntimeError:
        raise DocxError("the Word file is protected with a password; open it in Word, remove "
                        "the password, save it and try again")
    except (zipfile.BadZipFile, KeyError, NotImplementedError, EOFError, ValueError,
            zlib.error):
        raise DocxError(_NOT_WORD)
    except OSError:
        raise DocxError("cannot read the Word file")


def _root(data):
    try:
        return ElementTree.fromstring(data)
    except ElementTree.ParseError:
        raise DocxError("the Word file is damaged; open it in Word, save it again and retry")


def _has_words(root):
    """Whether the text under ``root`` holds a letter, or seven or more digits (a phone number).
    A page number alone does not count: a page number has few digits and no letter."""
    text = "".join(node.text for node in root.iter(_W + "t") if node.text)
    return (any(char.isalpha() for char in text)
            or sum("0" <= char <= "9" for char in text) >= 7)


def _part_holds_words(data):
    """Whether a part outside the body is named: it holds words, or it cannot be read, so its
    words are unknown and it cannot be shown empty."""
    if data is None:
        return True
    try:
        root = ElementTree.fromstring(data)
    except ElementTree.ParseError:
        return True
    return _has_words(root)


def unread_parts(path):
    """The names, in the order header, footer, footnotes, endnotes, text boxes, of the parts of
    the .docx at ``path`` that hold words text() does not read, or that cannot be read. A part
    with no letter and fewer than seven digits in its text, such as an empty footnotes part, is
    not named. ``path`` is a path or a file object. A damaged word/document.xml raises DocxError
    as text() does; a damaged part outside the body does not."""
    document = _parts(path, lambda name: name == _DOCUMENT)
    if not document or document[0][1] is None:
        raise DocxError(_NOT_WORD)
    body = _root(document[0][1])
    notes = _parts(path, lambda name: any(pattern.match(name) for _label, pattern in _UNREAD_PARTS),
                   tolerant=True)
    named = [label for label, pattern in _UNREAD_PARTS
             if any(pattern.match(name) and _part_holds_words(data) for name, data in notes)]
    if any(_has_words(box) for box in body.iter(_W + "txbxContent")):
        named.append("text boxes")
    return named


def text(path, struck=None):
    """The text of the .docx file at ``path``, one line per paragraph. With ``struck``, a list,
    the words of each struck-through span are added to it; the text is the same."""
    found = _parts(path, lambda name: name == _DOCUMENT)
    if not found:
        raise DocxError(_NOT_WORD)
    root = _root(found[0][1])
    body = root.find(_W + "body")
    if body is None:
        return ""
    lines, found = [], {}
    notice = None if struck is None else found
    for block in _blocks(body, _BODY_NOT_WALKED):
        if block.tag == _W + "p":
            words = _paragraph_text(block, notice)
            if not words:
                lines.append("")
                continue
            style, listed = _style(block)
            if style.lower() == "title":
                lines.append("# " + words)
            elif style.lower().startswith("heading"):
                level = style[7:].strip() or "1"
                lines.append(("## " if level == "1" else "### ") + words)
            elif listed or style.lower().startswith("list"):
                lines.append("- " + words)
            else:
                lines.append(words)
        elif block.tag == _W + "tbl":
            lines.extend(_table_lines(block, notice))
    if struck is not None:
        struck.extend(span for spans in found.values() for span in spans)
    out = []
    for line in lines:
        if line == "" and (not out or out[-1] == ""):
            continue
        out.append(line)
    return "\n".join(out).strip() + "\n"
