"""The text of a Word (.docx) file, read with the standard library.

A .docx file is a zip archive; its body is word/document.xml. Each paragraph becomes one line,
a list paragraph starts with "- ", a heading style becomes a Markdown heading, and a table row
becomes one line with its cells joined by " | ". Pictures, text boxes, headers, footers,
footnotes and comments are not read.

Known limit: numbered lists lose their numbers, and a heading is found only by a style named
Heading or Title.
"""

import re
import zipfile
import zlib
import xml.etree.ElementTree as ElementTree

_W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
_MOST_BYTES = 50 * 1024 * 1024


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


def _paragraph_text(paragraph):
    parts = []
    for node in _outside_text_boxes(paragraph):
        if node.tag == _W + "t" and node.text:
            parts.append(node.text)
        elif node.tag == _W + "tab":
            parts.append(" ")
        elif node.tag in (_W + "br", _W + "cr"):
            parts.append(" ")
    return re.sub(r"\s+", " ", "".join(parts)).strip()


def _style(paragraph):
    props = paragraph.find(_W + "pPr")
    if props is None:
        return "", False
    style = props.find(_W + "pStyle")
    name = style.get(_W + "val", "") if style is not None else ""
    listed = props.find(_W + "numPr") is not None
    return name, listed


def text(path):
    """The text of the .docx file at ``path``, one line per paragraph."""
    try:
        with zipfile.ZipFile(path) as archive:
            info = archive.getinfo("word/document.xml")
            if info.file_size > _MOST_BYTES:
                raise DocxError("the Word file's text is over 50 MB")
            data = archive.read(info)
    except RuntimeError:
        raise DocxError("the Word file is protected with a password; open it in Word, remove "
                        "the password, save it and try again")
    except (zipfile.BadZipFile, KeyError, NotImplementedError, EOFError, ValueError,
            zlib.error):
        raise DocxError("this is not a Word .docx file; save it from Word as .docx, or as "
                        "plain text, and try again")
    except OSError:
        raise DocxError("cannot read the Word file")
    try:
        root = ElementTree.fromstring(data)
    except ElementTree.ParseError:
        raise DocxError("the Word file is damaged; open it in Word, save it again and retry")
    body = root.find(_W + "body")
    if body is None:
        return ""
    lines = []
    for block in body:
        if block.tag == _W + "p":
            words = _paragraph_text(block)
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
            for row in block.iter(_W + "tr"):
                cells = [" ".join(filter(None, (_paragraph_text(p) for p in
                                                _outside_text_boxes(cell, _W + "p"))))
                         for cell in row.iter(_W + "tc")]
                if any(cells):
                    lines.append(" | ".join(cells))
    out = []
    for line in lines:
        if line == "" and (not out or out[-1] == ""):
            continue
        out.append(line)
    return "\n".join(out).strip() + "\n"
