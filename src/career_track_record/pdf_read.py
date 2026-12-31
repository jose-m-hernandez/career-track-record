"""Read back the text of a PDF that ``pdf_write`` made, with the standard library alone.

pdftotext reads any PDF and stays the first choice. When it is not installed, this module
reads the files this project writes itself (their ``/Producer`` names ``pdf_write``), so a
person without Poppler can still check their own résumé and letter. It is not a general PDF
reader: it follows the page tree, inflates each page's content stream and decodes simple
fonts in WinAnsiEncoding, which is all ``pdf_write`` uses. For any other PDF it raises
ReadError and the caller says pdftotext is needed.

It gives the three shapes pdftotext gives and this project reads: plain lines with a form
feed after each page, a layout mode that keeps the left indent, and the word boxes of
``-bbox-layout``."""

import re
import zlib
from html import escape

from career_track_record import pdf_write

_OBJ = re.compile(rb"(\d+) 0 obj\s(.*?)\sendobj", re.S)
_REF = rb"(\d+) 0 R"
# The most bytes one content stream, and all of a document's streams together, may inflate
# to. A page that pdf_write makes inflates to a few tens of kilobytes; a small file that
# inflates past these is refused rather than read into memory.
_MOST_STREAM_BYTES = 16 * 1024 * 1024
_MOST_DOCUMENT_BYTES = 64 * 1024 * 1024


class ReadError(Exception):
    """The PDF is not one this module can read."""


def is_own(data):
    return b"/Producer (" + pdf_write.PRODUCER.encode("ascii") + b")" in data


def _objects(data):
    return {int(m.group(1)): m.group(2) for m in _OBJ.finditer(data)}


def _ref(body, key):
    found = re.search(rb"/" + key + rb"\s+" + _REF, body)
    if not found:
        raise ReadError("no %s" % key.decode())
    return int(found.group(1))


def _stream(body, budget=None):
    """The stream's bytes, inflated when it is FlateDecode. ``budget`` is a one-item list
    holding the bytes the rest of the document may still inflate to; it is lowered here."""
    start = body.find(b"stream")
    end = body.rfind(b"endstream")
    if start < 0 or end < 0:
        raise ReadError("no stream")
    start += len(b"stream")
    if body[start:start + 2] == b"\r\n":
        start += 2
    elif body[start:start + 1] in (b"\n", b"\r"):
        start += 1
    raw = body[start:end].rstrip(b"\r\n")
    if b"/FlateDecode" in body[:body.find(b"stream")]:
        most = _MOST_STREAM_BYTES
        if budget is not None:
            most = max(0, min(most, budget[0]))
        inflater = zlib.decompressobj()
        try:
            data = inflater.decompress(raw, most + 1)
            if len(data) <= most:
                data += inflater.flush()
        except zlib.error:
            raise ReadError("damaged stream") from None
        if len(data) > most:
            raise ReadError("a stream inflates to more than this reader takes")
        if budget is not None:
            budget[0] -= len(data)
        return data
    return raw


def _pages(objects, number, out, depth=0):
    if depth > 32:
        raise ReadError("page tree too deep")
    body = objects.get(number)
    if body is None:
        raise ReadError("missing object")
    if b"/Type /Pages" in body:
        kids = re.search(rb"/Kids\s*\[([^\]]*)\]", body)
        if not kids:
            raise ReadError("no kids")
        for kid in re.findall(_REF, kids.group(1)):
            _pages(objects, int(kid), out, depth + 1)
    else:
        out.append(body)


def _fonts(objects, page):
    fonts = {}
    found = re.search(rb"/Font\s*<<(.*?)>>", page, re.S)
    if found:
        for name, number in re.findall(rb"/(\w+)\s+" + _REF, found.group(1)):
            body = objects.get(int(number), b"")
            if b"/WinAnsiEncoding" not in body:
                raise ReadError("unsupported font encoding")
            widths = re.search(rb"/Widths\s*\[([^\]]*)\]", body)
            first = re.search(rb"/FirstChar\s+(\d+)", body)
            table = {}
            if widths and first:
                for offset, value in enumerate(widths.group(1).split()):
                    table[int(first.group(1)) + offset] = float(value)
            fonts[name.decode()] = table
    return fonts


_TOKEN = re.compile(rb"\s*(?:(\()|<([0-9A-Fa-f\s]*)>|(/[^\s/\[\]()<>]+)|"
                    rb"([-+]?\d*\.?\d+)|(\[)|(\])|([A-Za-z'\"*]+))")


def _literal(data, start):
    out, depth, i = bytearray(), 1, start
    while i < len(data):
        c = data[i]
        if c == 0x5C:
            i += 1
            nxt = data[i:i + 1]
            simple = {b"n": b"\n", b"r": b"\r", b"t": b"\t", b"b": b"\b", b"f": b"\f"}
            if nxt in simple:
                out += simple[nxt]
            elif nxt.isdigit():
                digits = re.match(rb"[0-7]{1,3}", data[i:]).group(0)
                out.append(int(digits, 8) & 0xFF)
                i += len(digits) - 1
            elif nxt in (b"\n", b"\r"):
                pass
            else:
                out += nxt
        elif c == 0x28:
            depth += 1
            out.append(c)
        elif c == 0x29:
            depth -= 1
            if depth == 0:
                return bytes(out), i + 1
            out.append(c)
        else:
            out.append(c)
        i += 1
    raise ReadError("unterminated string")


def _runs(content, fonts):
    """Each shown string as (font table, size, x, y, bytes)."""
    runs, stack, i = [], [], 0
    font, size = {}, 0.0
    x = y = line_x = line_y = 0.0
    leading = 0.0
    while i < len(content):
        m = _TOKEN.match(content, i)
        if not m or m.end() == i:
            if content[i:].strip() == b"":
                break
            raise ReadError("cannot read the page content")
        i = m.end()
        if m.group(1):
            value, i = _literal(content, i)
            stack.append(value)
        elif m.group(2) is not None:
            stack.append(bytes.fromhex(re.sub(rb"\s", b"", m.group(2)).decode() + (
                "0" if len(re.sub(rb"\s", b"", m.group(2))) % 2 else "")))
        elif m.group(3):
            stack.append(m.group(3)[1:].decode("latin-1"))
        elif m.group(4):
            stack.append(float(m.group(4)))
        elif m.group(5):
            stack.append("[")
        elif m.group(6):
            items = []
            while stack and stack[-1] != "[":
                items.append(stack.pop())
            if stack:
                stack.pop()
            stack.append(list(reversed(items)))
        else:
            op = m.group(7).decode()
            if op == "BT":
                x = y = line_x = line_y = 0.0
            elif op == "Tf" and len(stack) >= 2:
                font, size = fonts.get(stack[-2], {}), float(stack[-1])
            elif op == "TL" and stack:
                leading = float(stack[-1])
            elif op in ("Td", "TD") and len(stack) >= 2:
                line_x += float(stack[-2])
                line_y += float(stack[-1])
                if op == "TD":
                    leading = -float(stack[-1])
                x, y = line_x, line_y
            elif op == "Tm" and len(stack) >= 6:
                line_x, line_y = float(stack[-2]), float(stack[-1])
                x, y = line_x, line_y
            elif op == "T*":
                line_y -= leading
                x, y = line_x, line_y
            elif op in ("Tj", "'", '"') and stack and isinstance(stack[-1], bytes):
                if op != "Tj":
                    line_y -= leading
                    x, y = line_x, line_y
                runs.append((font, size, x, y, stack[-1]))
                x += sum(font.get(b, 500.0) for b in stack[-1]) * size / 1000.0
            elif op == "TJ" and stack and isinstance(stack[-1], list):
                for item in stack[-1]:
                    if isinstance(item, bytes):
                        runs.append((font, size, x, y, item))
                        x += sum(font.get(b, 500.0) for b in item) * size / 1000.0
                    elif isinstance(item, float):
                        x -= item * size / 1000.0
            stack = []
    return runs


def read(data):
    """[(page width, page height, runs)] of a PDF ``pdf_write`` made. Raises ReadError."""
    if not data.startswith(b"%PDF-") or not is_own(data):
        raise ReadError("not a PDF this project wrote")
    objects = _objects(data)
    catalog = re.search(rb"/Root\s+" + _REF, data)
    if not catalog:
        raise ReadError("no catalog")
    pages = []
    _pages(objects, _ref(objects.get(int(catalog.group(1)), b""), b"Pages"), pages)
    out = []
    budget = [_MOST_DOCUMENT_BYTES]
    for page in pages:
        box = re.search(rb"/MediaBox\s*\[\s*([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)", page)
        width, height = (float(box.group(3)), float(box.group(4))) if box else (612.0, 792.0)
        contents = objects.get(_ref(page, b"Contents"))
        if contents is None:
            raise ReadError("missing content")
        out.append((width, height, _runs(_stream(contents, budget), _fonts(objects, page))))
    return out


def _lines(runs):
    rows = {}
    for font, size, x, y, data in runs:
        rows.setdefault(round(y, 1), []).append((x, font, size, data))
    return [(y, sorted(rows[y], key=lambda item: item[0])) for y in sorted(rows, reverse=True)]


def _decode(data):
    return data.decode("cp1252", errors="replace")


def text(data, layout=False):
    """The text, as pdftotext gives it: lines, a form feed after each page."""
    pages = []
    for _width, _height, runs in read(data):
        lines = _lines(runs)
        left = min((row[0][0] for _y, row in lines), default=0.0)
        out = []
        for _y, row in lines:
            line = "".join(_decode(item[3]) for item in row)
            if layout:
                line = " " * int(round((row[0][0] - left) / 5.5)) + line
            out.append(line)
        pages.append("\n".join(out) + "\n\f")
    return "".join(pages)


def bbox(data):
    """The words and their boxes, in the shape of ``pdftotext -bbox-layout``."""
    parts = ['<?xml version="1.0" encoding="UTF-8"?>', "<html><body><doc>"]
    for width, height, runs in read(data):
        parts.append('<page width="%.6f" height="%.6f"><flow><block>' % (width, height))
        for _y, row in _lines(runs):
            parts.append("<line>")
            for x, font, size, data_ in row:
                position = x
                for index, word in enumerate(data_.split(b" ")):
                    if index:
                        position += font.get(32, 278.0) * size / 1000.0
                    word_width = sum(font.get(b, 500.0) for b in word) * size / 1000.0
                    if word:
                        top = height - (_y + size * 0.905)
                        parts.append('<word xMin="%.6f" yMin="%.6f" xMax="%.6f" yMax="%.6f">%s'
                                     '</word>' % (position, top, position + word_width,
                                                  top + size * 1.117, escape(_decode(word))))
                    position += word_width
            parts.append("</line>")
        parts.append("</block></flow></page>")
    parts.append("</doc></body></html>")
    return "\n".join(parts) + "\n"


def info(data):
    """The document information strings of a PDF ``pdf_write`` made, as a dict. Raises
    ReadError for one that is damaged."""
    try:
        return _info(data)
    except (ValueError, AttributeError, LookupError) as error:
        # An odd hex string, a broken UTF-16 one or an escape that is no escape.
        raise ReadError("its information cannot be read") from error


def _info(data):
    found = re.search(rb"/Info\s+" + _REF, data)
    if not found:
        return {}
    body = _objects(data).get(int(found.group(1)), b"")
    out = {}
    for key, raw in re.findall(rb"/(\w+)\s*(\((?:\\.|[^\\)])*\)|<[0-9A-Fa-f]*>)", body):
        if raw.startswith(b"("):
            value, _ = _literal(raw, 1)
            value = value.decode("latin-1")
        else:
            blob = bytes.fromhex(raw[1:-1].decode())
            value = blob[2:].decode("utf-16-be") if blob.startswith(b"\xfe\xff") else \
                blob.decode("latin-1")
        out[key.decode()] = value
    return out
