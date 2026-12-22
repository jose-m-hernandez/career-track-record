"""Page budget check: pages in a PDF and lines per bullet, against limits you give.

The behaviour is stated in docs/guides/page-budget.md. In short: read where each word
stands on the page (``pdftotext -bbox-layout``), group the words into visual lines, refuse
a layout where text stands side by side, then count pages, lines and the lines of each
bullet. Lines are built from positions and not from pdftotext's own reading order, because
that order puts a right-aligned date in a block of its own.

The layout test is a list of the shapes that are accepted, not a search for columns: a
shape it does not know is DEAD, so most wrong guesses are refused; the guide's known limits
list those that can still pass. ``run`` reads the files and prints the status lines; hit
lines quote the first words of the user's own bullet.
"""

import html.parser
import re
import statistics
import typing

from career_track_record import barred, pdf_text, wrapped_compounds

# A bullet glyph from a symbol font can read as a private-use character, which is not in
# this list: --mark names it.
DEFAULT_MARKS = (chr(0x2022), chr(0x25E6), chr(0x25AA), "-", "*")

# Distances are multiples of a line's height, so they hold at any font size; widths are
# shares of the text width.
_SAME_LINE = 0.5       # words share a line when they overlap vertically by more than this
_SIDE_BY_SIDE = 0.25   # two separate lines that overlap by more than this stand side by side
_WIDE_GAP = 1.5        # a gap wider than this splits a line into two pieces
_BLANK_GAP = 1.0       # a space taller than this between two lines ends a bullet
_NEAR = 0.3            # how close two x positions are to count as the same
_SIZE_CHANGE = 1.15    # a line this much taller or shorter than its bullet is a heading
_LEFT_ZONE = 0.25      # a line starts at the left when it starts within this share
_NOTE_WIDTH = 0.4      # a right-aligned date or place is no wider than this share
_PAGE_NUMBER = re.compile(r"(page )?\d+( ?(of|/) ?\d+)?\Z", re.IGNORECASE)
_WHOLE_NUMBER = re.compile(r"[1-9][0-9]{0,8}\Z")


class Word(typing.NamedTuple):
    x0: float
    y0: float
    x1: float
    y1: float
    text: str


class Line(typing.NamedTuple):
    """One visual line. ``pieces`` is the words split at wide gaps, left to right."""

    y0: float
    y1: float
    pieces: tuple

    @property
    def words(self):
        return [word for piece in self.pieces for word in piece]

    @property
    def x0(self):
        return self.pieces[0][0].x0

    @property
    def x1(self):
        return self.pieces[-1][-1].x1

    @property
    def height(self):
        return statistics.median(w.y1 - w.y0 for w in self.words)

    @property
    def text(self):
        return " ".join(w.text for w in self.words)


class Page(typing.NamedTuple):
    width: float
    lines: list


class Bullet(typing.NamedTuple):
    page: int
    first_words: str
    lines: int
    last: Line  # its final line, so a line at a page foot can be told from a bullet's


class Dead(Exception):
    """The file cannot be checked. ``reason`` is the words after ``DEAD  <path>: ``."""

    def __init__(self, reason):
        Exception.__init__(self, reason)
        self.reason = reason


# ---------------------------------------------------------------- word positions

class _Positions(html.parser.HTMLParser):
    """The pages and words of ``pdftotext -bbox-layout`` output. Its blocks and flows are
    ignored on purpose: see the module docstring."""

    def __init__(self):
        html.parser.HTMLParser.__init__(self, convert_charrefs=True)
        self.pages = []
        self._box = None
        self._text = []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == "page":
            self.pages.append((float(values["width"]), []))
        elif tag == "word":
            self._box = tuple(float(values[k]) for k in ("xmin", "ymin", "xmax", "ymax"))
            self._text = []

    def handle_data(self, data):
        if self._box is not None:
            self._text.append(data)

    def handle_endtag(self, tag):
        if tag == "word" and self._box is not None:
            text = wrapped_compounds._normalise("".join(self._text)).strip()
            if text:
                self.pages[-1][1].append(Word(*self._box, text))
            self._box = None


def read_positions(raw):
    """[(page width, words)] from the raw output. Raises Dead when it cannot be read."""
    parser = _Positions()
    try:
        parser.feed(raw)
        parser.close()
    except (AssertionError, IndexError, KeyError, ValueError):
        raise Dead("cannot read the word positions; export the PDF again")
    return parser.pages


def _overlap(a0, a1, b0, b1):
    return min(a1, b1) - max(a0, b0)


def _split(words):
    """Words of one line, sorted by x, split at wide gaps."""
    height = statistics.median(w.y1 - w.y0 for w in words)
    pieces = [[words[0]]]
    for word in words[1:]:
        if word.x0 - pieces[-1][-1].x1 > _WIDE_GAP * height:
            pieces.append([word])
        else:
            pieces[-1].append(word)
    return pieces


def lines_of(words, marks):
    """The visual lines of one page, top to bottom."""
    rows = []
    for word in sorted(words, key=lambda w: (w.y0 + w.y1, w.x0)):
        for row in reversed(rows[-4:]):
            first = row[0]
            least = min(first.y1 - first.y0, word.y1 - word.y0)
            if _overlap(first.y0, first.y1, word.y0, word.y1) > _SAME_LINE * least:
                row.append(word)
                break
        else:
            rows.append([word])
    lines = []
    for row in rows:
        pieces = _split(sorted(row, key=lambda w: w.x0))
        # A hanging indent puts a wide gap after the mark; that is one piece, not two.
        if len(pieces) > 1 and len(pieces[0]) == 1 and pieces[0][0].text in marks:
            pieces[:2] = [pieces[0] + pieces[1]]
        lines.append(Line(min(w.y0 for w in row), max(w.y1 for w in row),
                          tuple(tuple(p) for p in pieces)))
    return sorted(lines, key=lambda line: line.y0)


# ---------------------------------------------------------------- the layout test

class Frame(typing.NamedTuple):
    """The text area of the whole document: its left and right margins, and ``ink``, where
    lines were seen to wrap: the furthest word, until ``wrap_edge`` replaces it."""

    left: float
    right: float
    ink: float

    @property
    def span(self):
        return self.right - self.left


def frame_of(pages):
    """``pages`` is [(page width, words)]. The right margin is at least as far out as the
    left margin is in: taken from the words alone, a second column would set its own margin
    and read as a row of dates."""
    words = [w for _width, page in pages for w in page]
    left = min(w.x0 for w in words)
    ink = max(w.x1 for w in words)
    return Frame(left, max(ink, max(width for width, _p in pages) - left), ink)


def _is_right_note(piece, height, frame):
    """A short piece that ends at the right margin: a date or a place."""
    start, end = piece[0].x0, piece[-1].x1
    # The slack at the margin, the same as a wide gap, allows for a right tab set a little
    # inside it. More slack would let a ragged sidebar through; less refuses real dates.
    return (end >= frame.right - _WIDE_GAP * height
            and start >= frame.left + 0.5 * frame.span
            and end - start <= _NOTE_WIDTH * frame.span)


def wrap_edge(pages, frame):
    """The furthest right that running text reaches. Pieces set flush right are left out:
    a date or a header link says nothing about where lines wrap, and one that reaches past
    the text would make every full line look short. Too near an edge only counts more."""
    ends = [piece[-1].x1 for page in pages for line in page.lines for piece in line.pieces
            if not _is_right_note(piece, line.height, frame)]
    return max(ends, default=frame.left)


def _is_centred(piece, height, width):
    return abs((piece[0].x0 + piece[-1].x1) / 2 - width / 2) <= height


def layout_problem(page, frame):
    """None, or (line number, words) of the first line whose place cannot be judged. Known
    shapes: one piece that starts at the left, is centred, or is a right note; or a piece
    that starts at the left followed by a right note."""
    for number, line in enumerate(page.lines, 1):
        height = line.height
        left = line.x0 <= frame.left + _LEFT_ZONE * frame.span
        if any(len(w.text) > 2 and w.y1 - w.y0 > 2 * (w.x1 - w.x0) for w in line.words):
            return number, line.text
        if len(line.pieces) == 1:
            known = (left or _is_centred(line.pieces[0], height, page.width)
                     or _is_right_note(line.pieces[0], height, frame))
        else:
            known = (len(line.pieces) == 2 and left
                     and _is_right_note(line.pieces[1], height, frame))
        if not known:
            return number, line.text
        for other in page.lines[number:number + 3]:
            least = min(height, other.height)
            if (_overlap(line.y0, line.y1, other.y0, other.y1) > _SIDE_BY_SIDE * least
                    and _overlap(line.x0, line.x1, other.x0, other.x1) <= 0):
                return number, line.text
    return None


# ---------------------------------------------------------------- the bullets

def _mark_of(line, marks):
    """The words of a bullet's first line without the mark, or None when it has none. An
    ASCII mark such as "-" must stand alone, so a wrapped "-based" starts no bullet."""
    first = line.words[0].text
    if first in marks:
        return [w.text for w in line.words[1:]]
    if first[0] in marks and not first[0].isascii():
        return [first[1:]] + [w.text for w in line.words[1:]]
    return None


def mid_line_mark(pages, marks, frame):
    """None, or (page, line number, words) of a line with a bullet mark past its start. Two
    columns that share lines read this way, and the second column's bullets would go
    uncounted. An ASCII mark counts only if it also begins some line, since "-" is otherwise
    ordinary punctuation; inside a date at the right edge it is punctuation too."""
    symbols = [m for m in marks if not m.isascii()]
    typed = {line.words[0].text for page in pages for line in page.lines
             if line.words[0].text in marks and line.words[0].text.isascii()}
    for number, page in enumerate(pages, 1):
        for index, line in enumerate(page.lines, 1):
            first = line.words[0]
            found = any(m in w.text for w in line.words[1:] for m in symbols)
            found = found or any(m in first.text[1:] for m in symbols)
            for piece in line.pieces:
                dated = _is_right_note(piece, line.height, frame)
                found = found or any(
                    w.text in typed and w is not first and not (dated and w is not piece[0])
                    for w in piece)
            if found:
                return number, index, line.text
    return None


def _place(line, start, frame, width):
    """Where a line without a mark stands against the bullet that began at ``start``:
    "indented", "flush" with its mark, or None when its shape is not a wrapped line's."""
    height = start.height
    near = _NEAR * height
    if len(line.pieces) > 1 or _is_right_note(line.pieces[0], line.height, frame):
        return None
    if not 1 / _SIZE_CHANGE <= line.height / height <= _SIZE_CHANGE:
        return None
    if line.x0 < start.x0 - near:
        return None
    if line.x0 <= start.x0 + near:
        return "flush"
    if (line.x0 > start.x0 + _LEFT_ZONE * frame.span
            and _is_centred(line.pieces[0], height, width)):
        return None
    return "indented"


def _no_room(previous, line, start, frame):
    """Was ``previous`` too full to take the first word of ``line``?"""
    near = _NEAR * start.height
    first = line.words[0]
    return previous.x1 + near + (first.x1 - first.x0) > frame.ink - near


def _is_gap(previous, line, start):
    return line.y0 - previous.y1 > _BLANK_GAP * start.height


def _continues(line, previous, start, frame, width, same_page):
    """Does ``line``, which has no mark, belong to the bullet that began at ``start``? Where
    the two readings are close, it says yes: a count that is too high shows up as a finding
    the person can look at, and one that is too low passes unseen."""
    place = _place(line, start, frame, width)
    if place is None or (same_page and _is_gap(previous, line, start)):
        return False
    # Flush with the mark: a wrapped line only if its first word did not fit above.
    return place == "indented" or _no_room(previous, line, start, frame)


def _hanging(line):
    """Is the text of this bullet's first line set off from its mark, so that wrapped lines
    are expected to be indented?"""
    words = line.words
    return len(words) > 1 and words[1].x0 - words[0].x1 > 0.5 * line.height


class _Open:
    """A bullet being read, and what has been seen since a line ended it."""

    def __init__(self, page, words, line):
        self.page, self.words, self.count = page, words, 1
        self.start, self.last, self.last_page = line, line, page
        self.hanging = _hanging(line)
        self.ended = False
        self.since = 0       # lines read since the one that ended it, that one included
        self.gapped = False  # it was ended across a blank space
        self.aside = False   # it was ended by a piece set at the right edge
        self.run = 0         # indented lines in a row below the blank space

    def add(self, line, page):
        self.words = self.words + [w.text for w in line.words]
        self.count += 1
        self.last, self.last_page = line, page
        self.hanging = self.hanging or line.x0 > self.start.x0 + _NEAR * self.start.height

    def first_words(self):
        return " ".join([w for w in self.words if w][:5])


def _may_go_on(bullet, line, page, frame, width):
    """``line`` comes after the bullet ended and before the next mark. Might the bullet go
    on in it all the same? Then its count is not known."""
    place = _place(line, bullet.start, frame, width)
    # Flush with the mark, a line looks like any other: only a full line above, under a mark
    # with no hanging indent, makes it a likely wrap.
    wrapped = (place == "flush" and not bullet.hanging
               and _no_room(bullet.last, line, bullet.start, frame))
    bullet.since += 1
    if page != bullet.last_page:  # a running header or footer may stand between
        return place == "indented" or wrapped
    if bullet.since == 1:
        indented = line.x0 > bullet.start.x0 + _NEAR * bullet.start.height
        note = len(line.pieces) > 1 or _is_right_note(line.pieces[0], line.height, frame)
        bullet.gapped = _is_gap(bullet.last, line, bullet.start)
        bullet.aside = indented and note
        if bullet.gapped and wrapped:
            return True
    elif bullet.aside and place == "indented":
        return True
    if not bullet.gapped or place != "indented" or bullet.run != bullet.since - 1:
        return False
    # One indented line after a space can be a note. Two, or one that could not have fitted
    # on the line above, read as a bullet set with wide line spacing.
    bullet.run += 1
    return bullet.run > 1 or _no_room(bullet.last, line, bullet.start, frame)


def _unsure(bullet):
    raise Dead('cannot tell where the bullet "%s" on page %d ends: a header, a wide space or '
               "a piece set at the right edge stands where it may go on"
               % (barred.printed_path(bullet.first_words()), bullet.page))


def _is_page_number(line, index, count):
    return index in (0, count - 1) and _PAGE_NUMBER.match(line.text) is not None


def bullets_of(pages, marks, frame):
    """Every bullet, in order. One that runs over a page break is one bullet. A page number
    at the top or foot of a page is stepped over, unless it stands where the bullet's next
    line would. Raises Dead when a bullet may go on past the line that seems to end it."""
    found = []
    bullet = None
    for number, page in enumerate(pages, 1):
        for index, line in enumerate(page.lines):
            words = _mark_of(line, marks)
            if words is not None:
                # A lone piece at the right edge between a bullet and the next one, with no
                # space, is as likely the end of the first as a date.
                if bullet and bullet.aside and bullet.since == 1 and not bullet.gapped:
                    _unsure(bullet)
                bullet = _Open(number, words, line)
                found.append(bullet)
                continue
            if bullet and not bullet.ended and _continues(
                    line, bullet.last, bullet.start, frame, page.width,
                    bullet.last_page == number):
                bullet.add(line, number)
                continue
            if _is_page_number(line, index, len(page.lines)) and not (
                    bullet and _place(line, bullet.start, frame, page.width) == "indented"):
                continue
            if bullet:
                bullet.ended = True
                if _may_go_on(bullet, line, number, frame, page.width):
                    _unsure(bullet)
    return [Bullet(one.page, one.first_words(), one.count, one.last) for one in found]


def left_at_the_foot(pages, bullets, marks):
    """[(page number, its last line)] where that line belongs to no bullet and the next page
    starts with one: a group label or a heading parted from its list. Only marks and places
    are known here, so the last line of a paragraph before a list reads the same."""
    found = []
    for number in range(1, len(pages)):
        here, after = pages[number - 1].lines, pages[number].lines
        if here and _is_page_number(here[-1], len(here) - 1, len(here)):
            here = here[:-1]
        if after and _is_page_number(after[0], 0, len(after)):
            after = after[1:]
        if not here or not after:
            continue
        foot, top = here[-1], after[0]
        if (_mark_of(foot, marks) is None and _mark_of(top, marks) is not None
                # By identity: two lines with the same words and places compare equal.
                and not any(one.last is foot for one in bullets)
                and top.x0 >= foot.x0 - _NEAR * foot.height):
            found.append((number, foot))
    return found


# ---------------------------------------------------------------- one file

class Limits(typing.NamedTuple):
    max_pages: typing.Optional[int]
    max_bullet: typing.Optional[int]
    warn: typing.Optional[int]


def _read(path, **mode):
    try:
        with open(path, "rb"):
            pass
    except (OSError, ValueError):
        raise Dead("cannot read")
    target = "./" + path if path.startswith("-") else path
    try:
        return pdf_text.pdf_text(target, **mode)
    except pdf_text.PdfTextError as exc:
        raise Dead("pdftotext " + exc.reason)


def _unplaced(page, line, text, why):
    return Dead('cannot judge the layout at page %d line %d ("%s"): %s'
                % (page, line, barred.printed_path(" ".join(text.split()[:5])), why))


def measure(default_raw, bbox_raw, marks):
    """(pages, bullets) from the two raw readings. Raises Dead."""
    default = wrapped_compounds._normalise(default_raw)
    if not wrapped_compounds._has_letter_or_digit(default):
        raise Dead("no text; the PDF holds no selectable text (a scan?), so export it "
                   "again from the document")
    positions = read_positions(bbox_raw)
    text_pages = len(wrapped_compounds._pages(default))
    if not any(words for _width, words in positions):
        raise Dead("cannot read the word positions; export the PDF again")
    if len(positions) != text_pages:
        raise Dead("page counts differ (text %d, positions %d); export the PDF again"
                   % (text_pages, len(positions)))
    # A box with no height cannot be placed on a line, and every distance here is in heights.
    if any(w.y1 <= w.y0 for _width, words in positions for w in words):
        raise Dead("a word has no height, so its line cannot be placed; export the PDF again")
    frame = frame_of(positions)
    pages = [Page(width, lines_of(words, marks)) for width, words in positions]
    for number, page in enumerate(pages, 1):
        problem = layout_problem(page, frame)
        if problem is not None:
            line, text = problem
            raise _unplaced(number, line, text, "text stands where this check cannot place "
                            "it, as in two columns, a sidebar or a table")
    stray = mid_line_mark(pages, marks, frame)
    if stray is not None:
        raise _unplaced(*stray, "a bullet mark stands in the middle of the line, as where two "
                        "columns share lines or a mark separates items")
    return pages, bullets_of(pages, marks, frame._replace(ink=wrap_edge(pages, frame)))


def report(shown, pages, bullets, limits, marks, unchecked=None):
    """(kind, output lines) for a file that could be measured. ``unchecked`` names a bullet
    limit that could not be checked: the file is then DEAD, and the page limit is still judged
    and shown under that reason."""
    body = []
    findings = 0
    total = len(pages)
    head = "  page budget: %d page(s)" % total
    if limits.max_pages is None:
        body.append(head)
    elif total > limits.max_pages:
        findings += 1
        body.append("%s, over the maximum of %d (finding)" % (head, limits.max_pages))
    else:
        body.append("%s, within the maximum of %d" % (head, limits.max_pages))
    for number, page in enumerate(pages, 1):
        body.append("  page budget: page %d: %d line(s)%s"
                    % (number, len(page.lines), " (last page)" if number == total else ""))
    # A warning only: no limit was broken, and a paragraph's end can look the same.
    for number, line in left_at_the_foot(pages, bullets, marks):
        body.append('  page budget: page %d ends with "%s" and the list after it starts on '
                    "page %d (warning, not a finding)"
                    % (number, barred.printed_path(" ".join(line.text.split()[:5])),
                       number + 1))
    for bullet in bullets:
        said = '  page budget: page %d bullet "%s": %d line(s)' % (
            bullet.page, barred.printed_path(bullet.first_words), bullet.lines)
        if limits.max_bullet is not None and bullet.lines > limits.max_bullet:
            findings += 1
            body.append("%s, over the maximum of %d (finding)" % (said, limits.max_bullet))
        elif limits.warn is not None and bullet.lines >= limits.warn:
            body.append("%s, at or above the warning count of %d (warning, not a finding)"
                        % (said, limits.warn))
    if unchecked is not None:
        return "DEAD", ["DEAD  %s: %s" % (shown, unchecked)] + body
    head = "%s: %d bullet(s) looked at, %d finding(s) (control found)" % (
        shown, len(bullets), findings)
    return ("FAIL", ["FAIL  " + head] + body) if findings else ("OK", ["OK    " + head] + body)


def _check_file(path, controls, limits, marks):
    shown = barred.printed_path(path)
    unchecked = None
    try:
        if not path.lower().endswith(".pdf"):
            raise Dead("not a PDF; give the PDF file")
        try:
            default_raw = _read(path)
            bbox_raw = _read(path, bbox=True)
            pages, bullets = measure(default_raw, bbox_raw, marks)
        except Dead:
            raise
        except Exception:
            raise Dead("cannot read")
        joined = " ".join(barred.fold(default_raw).split())
        if not any(control in joined for control in controls):
            raise Dead("control not found; check that the text in the PDF can be selected")
        if not bullets and (limits.max_bullet is not None or limits.warn is not None):
            unchecked = ("bullet limit not checked: no bullet mark found, so no bullet was "
                         "measured; name the mark your bullets use with --mark")
    except Dead as dead:
        return "DEAD", ["DEAD  %s: %s" % (shown, dead.reason)]
    return report(shown, pages, bullets, limits, marks, unchecked)


# ---------------------------------------------------------------- the run

def valid_limit(value):
    return _WHOLE_NUMBER.fullmatch(value) is not None


def run(*, files, controls, max_pages=None, max_bullet_lines=None, warn_bullet_lines=None,
        marks=()):
    """The limits arrive as the strings given on the command line, or None."""
    try:
        return _run(list(files), list(controls),
                    (("--max-pages", max_pages), ("--max-bullet-lines", max_bullet_lines),
                     ("--warn-bullet-lines", warn_bullet_lines)), list(marks))
    except Exception:
        return barred.internal_error(
            barred.Result(2, False, text="", error="cannot run: internal error"))


def _cannot(message):
    return barred.Result(2, False, text="", error="cannot run: " + message)


def _run(files, controls, given, marks):
    if not files:
        return _cannot("no input file")
    if not controls:
        return _cannot("no --control given")
    prepared = [c for c in (barred.prepare(c) for c in controls) if c != ""]
    if not prepared:
        return _cannot("no usable --control given")
    values = []
    for name, value in given:
        if value is not None and not valid_limit(value):
            return _cannot("%s needs a whole number of 1 or more" % name)
        values.append(None if value is None else int(value))
    if values == [None, None, None]:
        return _cannot("no limit given; give --max-pages, --max-bullet-lines or "
                       "--warn-bullet-lines")
    # Words are compared after NFKC, so a mark must still be one character after it: one
    # that becomes nothing, or several, would never match and the run would look clean.
    typed = [wrapped_compounds._normalise(m) for m in marks]
    if any(len(mark) != 1 or len(seen) != 1 or seen.isspace()
           for mark, seen in zip(marks, typed)):
        return _cannot("--mark needs one character")
    limits = Limits(*values)
    chosen = tuple(typed) if marks else DEFAULT_MARKS
    out = []
    kinds = set()
    for path in files:
        kind, lines = _check_file(path, prepared, limits, chosen)
        kinds.add(kind)
        out.extend(lines)
    code = 2 if "DEAD" in kinds else (1 if "FAIL" in kinds else 0)
    return barred.Result(code, True, text="".join(line + "\n" for line in out))
