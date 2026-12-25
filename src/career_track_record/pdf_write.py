"""Write a résumé or letter PDF with the Python standard library alone.

The page uses the two standard PDF fonts Helvetica and Helvetica-Bold, which every PDF
reader has, so nothing is embedded and no browser or outside program is needed. Text is
encoded in WinAnsiEncoding (Windows-1252), which covers English and most Western European
accented letters; a character outside it cannot be printed and is refused with its line.
Line breaks fall only at spaces, never at a hyphen, so no compound is split across lines.

The file carries a version id in its document information (``/Subject`` and
``/CTRVersionId``), never on the page, and names this module as its ``/Producer`` so that
``pdf_read`` knows it may read the file back without pdftotext."""

import itertools
import json
import os
import zlib

PRODUCER = "career-track-record pdf_write 1"
PAGE_WIDTH = 612.0
PAGE_HEIGHT = 792.0
MARGIN = 46.8
_FONTS = {"regular": "Helvetica", "bold": "Helvetica-Bold"}
_WIDTHS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data",
                            "font-widths.json")
BULLET = "• "

# (font, size, leading, space before, space after) for each kind of source line. A section
# heading's space before is the whole gap above it, the previous line's space after included.
STYLE = {
    "name": ("bold", 22.0, 26.0, 0.0, 6.0),
    "title": ("regular", 11.0, 14.3, 0.0, 4.0),
    "contact": ("regular", 10.0, 14.0, 0.0, 2.0),
    "section": ("bold", 12.0, 15.0, 18.0, 6.0),
    "role": ("bold", 11.0, 14.3, 8.0, 3.0),
    "bullet": ("regular", 10.5, 15.0, 0.0, 2.5),
    "paragraph": ("regular", 10.5, 15.0, 0.0, 8.0),
}
_HEADINGS = ("name", "section", "role")
# Text colour: near black, except quiet contact lines and accent section headings. One
# accent rule runs under the contact lines.
_INK = (0x22, 0x22, 0x22)
_QUIET = (0x55, 0x55, 0x55)
_ACCENT = (0x8A, 0x54, 0x2D)
_COLOURS = {"contact": _QUIET, "section": _ACCENT}


class WriteError(Exception):
    """The text cannot be written with the built-in fonts. ``line`` is its source line."""

    def __init__(self, line, reason):
        Exception.__init__(self, "line %d: %s" % (line, reason))
        self.line = line


def _load_widths():
    with open(_WIDTHS_FILE, encoding="utf-8") as handle:
        data = json.load(handle)
    return {style: {int(code): width for code, width in data[style].items()}
            for style in ("regular", "bold")}


_WIDTHS = None


def widths():
    global _WIDTHS
    if _WIDTHS is None:
        _WIDTHS = _load_widths()
    return _WIDTHS


_FALLBACKS = {"→": "->", "←": "<-", "↔": "<->", "⇒": "=>", "✓": "v"}
_TRANSLATION = str.maketrans(_FALLBACKS)


def printed(text):
    """``text`` as the built-in fonts print it: the five substitutions and no other change."""
    return text.translate(_TRANSLATION)


def replacement_report(lines):
    """Summarize all built-in font substitutions on one line."""
    changes = []
    for number, text in lines:
        for char, replacement in _FALLBACKS.items():
            count = text.count(char)
            if count:
                name = "check mark" if char == "✓" else "arrow"
                changes.append('%d %s%s with "%s" on line %d' %
                               (count, name, "" if count == 1 else "s", replacement, number))
    return "replaced " + ", ".join(changes) + "\n" if changes else ""


def encode(text, number):
    """Encode after the five substitutions, naming the first unsupported character."""
    text = printed(text)
    try:
        data = text.encode("cp1252")
    except UnicodeEncodeError as exc:
        char = text[exc.start]
        raise WriteError(number, "the character %r (U+%04X) cannot be printed with the "
                         "built-in fonts; replace it" % (char, ord(char))) from None
    table = widths()["regular"]
    for byte in data:
        if byte not in table:
            char = bytes([byte]).decode("cp1252")
            raise WriteError(number, "the character %r cannot be printed with the built-in "
                             "fonts; replace it" % char)
    return data


def text_width(data, style, size):
    table = widths()[style]
    return sum(table[byte] for byte in data) * size / 1000.0


def wrap(text, style, size, first_width, rest_width, number):
    """The lines of ``text`` broken at spaces to fit, as WinAnsi bytes. A word wider than a
    whole line is broken between letters, the only break that is not at a space."""
    words = text.split(" ")
    lines, current = [], b""
    limit = first_width
    for word in words:
        data = encode(word, number)
        candidate = data if not current else current + b" " + data
        if text_width(candidate, style, size) <= limit:
            current = candidate
            continue
        if current:
            lines.append(current)
            limit = rest_width
        current = _break_word(data, style, size, limit, rest_width, lines)
        if lines:
            limit = rest_width
    lines.append(current)
    return lines


def _break_word(data, style, size, limit, rest_width, lines):
    """Break a word wider than ``limit`` between letters: each piece that fills a line is
    added to ``lines``, and what is left is returned. The widths are added up in
    one pass, in the order ``text_width`` adds them, so the pieces are the ones measuring every
    prefix would give, without measuring the same letters again and again."""
    table = widths()[style]
    start = 0
    while True:
        total, cut = 0, None
        for index in range(start, len(data)):
            total += table[data[index]]
            if total * size / 1000.0 > limit:
                cut = max(index, start + 1)
                break
        if cut is None:
            return data[start:]
        lines.append(data[start:cut])
        limit = rest_width
        start = cut


def _escape(data):
    return data.replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")


def _info_string(text):
    try:
        text.encode("ascii")
        return b"(" + _escape(text.encode("ascii")) + b")"
    except UnicodeEncodeError:
        return b"<FEFF" + text.encode("utf-16-be").hex().upper().encode("ascii") + b">"


_DOT = bytes([0xB7])  # the middle dot, in WinAnsi


def _contact_pieces(text, number, separated, usable):
    """One contact item as its printed pieces, how many bytes at the end of the last piece are
    the dot after it and its space, and whether that dot is left to start the next row: an item
    that fits a row, but not with its dot, stays whole without it. An item wider than a whole
    row wraps."""
    style, size = STYLE["contact"][:2]
    data = encode(text, number)
    suffix = b" " + _DOT if separated and not data.endswith(_DOT) else b""
    if text_width(data + suffix, style, size) <= usable:
        return [data + suffix], len(suffix), False
    if text_width(data, style, size) <= usable:
        return [data], 0, True
    pieces = wrap(text, style, size, usable, usable, number)
    if text_width(pieces[-1] + suffix, style, size) <= usable:
        pieces[-1] += suffix
        return pieces, len(suffix), False
    # The end of the item moves down with the dot: its last word, or else its last letter.
    last = pieces.pop()
    head, space, tail = last.rpartition(b" ")
    if not space or text_width(tail + suffix, style, size) > usable:
        head, tail = last[:-1], last[-1:]
    return pieces + [head, tail + suffix], len(suffix), False


def _contact_rows(items, links, usable):
    """The rows of consecutive contact lines, each (offset, bytes, spans). An item goes on the
    current row when it and its dot fit inside the margins, and is never split to fill one.
    A dot left over by the item above starts the next row, alone when the item does not fit
    after it. Each span is (address, bytes before the label on its row, label bytes), so a link covers
    its own label only."""
    style, size = STYLE["contact"][:2]
    rows = []
    carried = False
    for index, (number, text) in enumerate(items):
        pieces, tail, carry = _contact_pieces(text, number, index + 1 < len(items), usable)
        address = links.get(number)
        for offset, piece in enumerate(pieces):
            label = piece[:len(piece) - tail] if offset + 1 == len(pieces) else piece
            joined = rows[-1][1] + b" " + piece if rows else piece
            # A wrapped item starts its own row, and so does each of its later pieces.
            if carried and not offset:
                before = _DOT + b" "
                if text_width(before + piece, style, size) > usable:
                    rows.append([0.0, _DOT, []])
                    before = b""
                rows.append([0.0, before + piece, []])
            elif rows and len(pieces) == 1 and text_width(joined, style, size) <= usable:
                before = rows[-1][1] + b" "
                rows[-1][1] = joined
            else:
                before = b""
                rows.append([0.0, piece, []])
            if address:
                rows[-1][2].append((address, before, label))
        carried = carry
    return rows


def _placed(number, kind, text, address, usable):
    """The printed rows of one source line, each (offset, bytes, spans) as in
    ``_contact_rows``."""
    style, size = STYLE[kind][:2]
    if kind == "bullet":
        indent = 6.5
        hang = text_width(encode(BULLET, number), style, size)
        pieces = wrap(BULLET + text, style, size, usable - indent, usable - indent - hang,
                      number)
        offsets = [indent] + [indent + hang] * (len(pieces) - 1)
    else:
        pieces = wrap(text, style, size, usable, usable, number)
        offsets = [0.0] * len(pieces)
    return [(offset, piece, [(address, b"", piece)] if address else [])
            for offset, piece in zip(offsets, pieces)]


def _is_label(blocks, index):
    """Is ``blocks[index]`` a group label: a paragraph that printed as one line, with a bullet
    straight after it? The source has no mark for a label, so shape is all there is to go by.
    A longer paragraph reads on its own and may end a page above its list."""
    return (index + 1 < len(blocks) and blocks[index][0] == "paragraph"
            and len(blocks[index][6]) == 1 and blocks[index + 1][0] == "bullet")


def _space_before(blocks, index):
    """The space above ``blocks[index]``, which depends on what stands above it."""
    kind, before = blocks[index][0], blocks[index][4]
    if not index:
        return before
    above, above_after = blocks[index - 1][0], blocks[index - 1][5]
    if kind == "section":
        return before - above_after
    if kind == "role" and above == "section":
        return 0.0
    if kind != "contact" and above == "contact":
        # The body starts below the rule; a letter's salutation sits lower still.
        return max(before, 19.0 if kind == "paragraph" else 11.0)
    if kind == "paragraph" and above == "bullet":
        # A job's plain line after its last bullet: the bullet leaves 2.5pt, so this makes
        # 8pt, as after a paragraph and as the HTML does (build.py _STYLE).
        return before + 5.5
    return before


def _room(blocks, first, last):
    """The room from the first line of ``blocks[first]`` to the last of ``blocks[last]`` on
    one page, every printed line and the spaces between them included."""
    room = 0.0
    for index in range(first, last + 1):
        _kind, _style, _size, leading, _before, _after, placed = blocks[index]
        if index > first:
            room += blocks[index - 1][5] + _space_before(blocks, index)
        room += leading * len(placed)
    return room


def layout(lines, links=None, areas=None):
    """Place each source line. ``lines`` are (number, kind, text) in page order. Returns the
    pages, each a list of (kind, x, baseline y, bytes) drawn from the top. ``links`` maps a
    line number to its address; each printed piece of such a line is added to ``areas`` as
    (page index, address, kind, x, baseline y, bytes). Two or more contact lines in a row
    share printed rows, a dot after each but the last."""
    usable = PAGE_WIDTH - 2 * MARGIN
    bottom = MARGIN
    pages = [[]]
    y = PAGE_HEIGHT - MARGIN
    first = True
    blocks = []
    links = links or {}
    for kind, group in itertools.groupby(lines, key=lambda line: line[1]):
        group = list(group)
        style, size, leading, before, after = STYLE[kind]
        if kind == "contact" and len(group) > 1:
            rows = _contact_rows([(number, text) for number, _kind, text in group], links,
                                 usable)
            blocks.append((kind, style, size, leading, before, after, rows))
            continue
        for number, _kind, text in group:
            blocks.append((kind, style, size, leading, before, after,
                           _placed(number, kind, text, links.get(number), usable)))
    for index, (kind, style, size, leading, before, after, placed) in enumerate(blocks):
        if not first:
            y -= _space_before(blocks, index)
        need = leading * len(placed) if kind not in _HEADINGS else leading
        # ``under`` is the first block from here down that is not a heading.
        under = index
        while under < len(blocks) and blocks[under][0] in _HEADINGS:
            under += 1
        # A label, and every heading directly above it, must have room down through the
        # whole first bullet, or a name is left behind at a page foot. The whole bullet,
        # because one that does not fit moves to the next page unsplit.
        if _is_label(blocks, under):
            need = _room(blocks, index, under + 1)
        elif kind in _HEADINGS and index + 1 < len(blocks):
            need += blocks[index + 1][3]
        if not first and y - need < bottom:
            pages.append([])
            y = PAGE_HEIGHT - MARGIN
        for offset, piece, spans in placed:
            if y - leading < bottom and pages[-1]:
                pages.append([])
                y = PAGE_HEIGHT - MARGIN
            baseline = y - size
            pages[-1].append((kind, MARGIN + offset, baseline, piece))
            for address, lead, label in spans:
                areas.append((len(pages) - 1, address, kind,
                              MARGIN + offset + text_width(lead, style, size), baseline, label))
            y -= leading
        y -= after
        first = False
    return pages


def _fill(colour):
    return b"%.3f %.3f %.3f rg" % tuple(part / 255 for part in colour)


def _content(page):
    out, contacts = [], []
    for kind, x, baseline, data in page:
        style, size = STYLE[kind][:2]
        font = "F1" if style == "regular" else "F2"
        if kind == "contact":
            contacts.append(baseline)
        out.append(b"%s BT /%s %.2f Tf 1 0 0 1 %.2f %.2f Tm (%s) Tj ET" % (
            _fill(_COLOURS.get(kind, _INK)), font.encode(), size, x, baseline, _escape(data)))
    if contacts:
        out.append(b"%s %.2f %.2f %.2f 1.00 re f" % (
            _fill(_ACCENT), MARGIN, min(contacts) - 8.0, PAGE_WIDTH - 2 * MARGIN))
    return b"\n".join(out) + b"\n"


def _link_annotation(address, kind, x, baseline, data):
    """A borderless link over one printed piece, from below its descenders to its capitals."""
    style, size = STYLE[kind][:2]
    return (b"<< /Type /Annot /Subtype /Link /Rect [%.2f %.2f %.2f %.2f] /Border [0 0 0] "
            b"/A << /S /URI /URI (%s) >> >>"
            % (x, baseline - 0.25 * size, x + text_width(data, style, size),
               baseline + 0.9 * size, _escape(address.encode("ascii"))))


def render(lines, *, title, author, version_id, links=None):
    """The bytes of a PDF holding ``lines`` ((number, kind, text) tuples). ``links`` maps a
    line number to the address its text opens."""
    areas = []
    pages = layout(lines, links, areas)
    objects = {}
    font_ids = {"regular": 3, "bold": 4}
    next_id = 5
    page_ids = []
    for index, page in enumerate(pages):
        stream = zlib.compress(_content(page), 9)
        content_id, page_id = next_id, next_id + 1
        next_id += 2
        objects[content_id] = (b"<< /Length %d /Filter /FlateDecode >>\nstream\n" % len(stream)
                               + stream + b"\nendstream")
        objects[page_id] = (b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 %d %d] "
                            b"/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> "
                            b"/Contents %d 0 R >>" % (PAGE_WIDTH, PAGE_HEIGHT, content_id))
        page_ids.append(page_id)
        annotations = []
        for area in areas:
            if area[0] == index:
                objects[next_id] = _link_annotation(*area[1:])
                annotations.append(b"%d 0 R" % next_id)
                next_id += 1
        if annotations:  # a page without a link is written as before
            objects[page_id] = (objects[page_id][:-len(b" >>")]
                                + b" /Annots [%s] >>" % b" ".join(annotations))
    for style, number in font_ids.items():
        table = widths()[style]
        row = b" ".join(b"%d" % table.get(code, 0) for code in range(32, 256))
        objects[number] = (b"<< /Type /Font /Subtype /Type1 /BaseFont /%s "
                           b"/Encoding /WinAnsiEncoding /FirstChar 32 /LastChar 255 "
                           b"/Widths [%s] >>" % (_FONTS[style].encode(), row))
    objects[1] = b"<< /Type /Catalog /Pages 2 0 R >>"
    objects[2] = (b"<< /Type /Pages /Kids [%s] /Count %d >>"
                  % (b" ".join(b"%d 0 R" % p for p in page_ids), len(page_ids)))
    info_id = next_id
    objects[info_id] = (b"<< /Title " + _info_string(title) + b" /Author " + _info_string(author)
                        + b" /Subject " + _info_string(version_id)
                        + b" /CTRVersionId " + _info_string(version_id)
                        + b" /Creator (career-track-record) /Producer ("
                        + PRODUCER.encode("ascii") + b") >>")
    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = {}
    for number in sorted(objects):
        offsets[number] = len(out)
        out += b"%d 0 obj\n" % number + objects[number] + b"\nendobj\n"
    xref = len(out)
    count = max(objects) + 1
    out += b"xref\n0 %d\n0000000000 65535 f \n" % count
    for number in range(1, count):
        out += b"%010d 00000 n \n" % offsets[number]
    out += (b"trailer\n<< /Size %d /Root 1 0 R /Info %d 0 R >>\nstartxref\n%d\n%%%%EOF\n"
            % (count, info_id, xref))
    return bytes(out)
