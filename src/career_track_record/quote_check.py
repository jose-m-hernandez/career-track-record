"""Check that a quoted phrase appears word for word in the source it cites.

This is the engine for rule 5 of METHOD.md: a quoted phrase only counts as verified once a
check has found it, word for word, in the source it cites. ``track-record claims
--check-sources`` calls it for each quote in a claims list.

``check_quote(quote, path)`` returns ``(status, reason)``. The rules, in plain words:

* The quote is prepared the way the claim gate prepares a sentence (``claims.prepare``): folded,
  line-end hyphens joined, whitespace runs turned into one space, trimmed, and one final full
  stop, exclamation mark or question mark (with its closing characters) dropped. A quote with no
  letter or digit is DEAD ("no quote").
* The source is a UTF-8 text file (one leading byte order mark is dropped) or, when the name ends
  in ``.pdf`` in any case, a PDF read with ``pdftotext`` through ``barred._read_text``. It is
  prepared the same way, without the final-stop drop.
* FOUND needs the quote inside the source with a word boundary at each end that is a word
  character, and a combining mark that folding leaves uncomposed counts as a word character for
  this test; an edge that is not a word character needs no boundary there (``.NET`` is found in
  ``ASP.NET``). Otherwise NOT_FOUND.
* The number boundary: when the prepared quote ends in a digit, a match also needs the number to
  stop there, so the next source character is not a digit, and not a full stop followed by a
  digit. ``Version 2.`` (prepared to ``Version 2``) is not found in ``Version 2.5``. Only the end
  after the quote is tested, and only a full stop: ``Version 2`` is found in ``Version 2,5`` and
  ``2 engineers`` in ``1.2 engineers``.
* The minus boundary: when the quote starts with a number (a currency sign, a mark such as "**"
  or a full stop may come first), a match may not leave off a leading minus: ``12%`` is not found
  in ``-12%``, ``-$12``, ``-US$12`` or ``-0.12%``. A dash is read as joining, not as a minus,
  only right after a word, a number, "%" or a closing bracket, as in ``2019-2023``, and between
  two years in order, as in ``2019 -2023``. Anything else is not clear, so it is not found. Known
  limit: a currency written only in letters is not seen, so ``12M`` is found in ``-USD 12M``.
* Anything that cannot be checked is DEAD with a reason: "no quote", "cannot read", "not UTF-8",
  "pdftotext not found", "pdftotext failed", or "cannot check" for an unexpected error.
* It never raises and never prints.
"""

import re
import unicodedata

from career_track_record import barred, claims, pdf_text

FOUND = "found"
NOT_FOUND = "not found"
DEAD = "dead"

# Marks that may stand between a minus and its number, as in "-**12%**".
_WRAPPERS = "*_`~([{"
# The most characters read back from a match to find its minus, which keeps the search linear.
_LOOK_BACK = 64
_YEAR = re.compile(r"(?:19|20)\d\d")
# Marks that group the digits of one figure, as in "1'500": the apostrophe (folding turns the
# curly one into it) and the Arabic thousands separator. Formatting marks may stand beside them or
# beside a grouping space, as in "1 **500**". Brackets are not among those: in "-2 (500 reviews)"
# the 500 is another number.
_GROUP_MARKS = "'" + chr(0x066C)
_EMPHASIS = "*_`"
_GROUP_AHEAD = re.compile(r"[*_`]{0,4}\d")
_THREE_AHEAD = re.compile(r"[*_`]{0,4}\d{3}(?!\d)")


def _is_word(ch):
    """A word character for the boundary: a letter, number or underscore, or a combining mark."""
    return barred._is_word_char(ch) or unicodedata.category(ch).startswith("M")


def _number_goes_on(s, i, total):
    """True when the number that ends at ``s[i]`` goes on past it: the next character is a digit,
    or a full stop followed by a digit (``2`` inside ``2.5``)."""
    if i + 1 < total and unicodedata.category(s[i + 1]) == "Nd":
        return True
    if i + 2 < total and s[i + 1] == "." and unicodedata.category(s[i + 2]) == "Nd":
        return True
    return False


def _is_digit(ch):
    return unicodedata.category(ch) == "Nd"


def _is_currency(ch):
    return unicodedata.category(ch) == "Sc"


def _starts_number(q):
    """True when the quote opens with a figure: digits, after any marks in ``_WRAPPERS``, a
    currency sign (with up to three letters before it, as in "US$") and a point or comma."""
    rest = q.lstrip(_WRAPPERS)
    for index, ch in enumerate(rest[:4]):
        if _is_currency(ch) and all(c.isalpha() for c in rest[:index]):
            rest = rest[index + 1:].lstrip(" " + _WRAPPERS)
            break
    # A quote cut inside "1'500" can open with the mark itself.
    if rest[:1] and rest[:1] in ".," + _GROUP_MARKS:
        rest = rest[1:]
    return bool(rest) and _is_digit(rest[0])


def _digits_end(s, end):
    """The index just after the digit that ends before ``s[end]``, with up to four formatting
    marks between, or 0 when no digit is there."""
    head = s[max(0, end - 5):end].rstrip(_EMPHASIS)
    if not head or not _is_digit(head[-1]):
        return 0
    return max(0, end - 5) + len(head)


def _years_in_order(s, dash, start):
    """True for "2019 -2023": a year, a space, the dash, then a year that is not earlier."""
    before = s[max(0, dash - 6):dash - 1]
    left, right = before[-4:], s[start:start + 4]
    if not (_YEAR.fullmatch(left) and _YEAR.fullmatch(right)):
        return False
    ahead = before[:-4][-1:]
    if ahead and (_is_word(ahead) or _is_currency(ahead) or ahead in ".,-"):
        return False
    after = s[start + 4:start + 6]
    if after and (_is_digit(after[0]) or after[0] in ".," and after[1:] and _is_digit(after[1])):
        return False
    return left <= right


def _joins(s, dash, start):
    """True when the dash at ``s[dash]`` joins what is before it to the number after it, as in a
    range or a word. It names what may join; after anything else the dash is a minus."""
    if dash == 0:
        return False
    before = s[dash - 1]
    if before != "_" and _is_word(before) or before in "%‰)]}":
        return True
    if _is_currency(before) and dash > 1 and _is_digit(s[dash - 2]):
        return True
    return (before == " " and s[dash] != "−" and dash + 1 == start
            and _years_in_order(s, dash, start))


def _drops_minus(s, start, where):
    """True when a match of a number starting at ``start`` leaves off a minus sign before it,
    with or without a currency sign, marks or the number's own first digits in between."""
    k = start
    for _step in range(_LOOK_BACK):
        if k <= 0:
            return False
        before = s[k - 1]
        if _is_currency(s[k]) and before.isalpha():  # the letters of "US$"
            first = k
            while first and s[first - 1].isalpha() and k - first < 3:
                first -= 1
            k = first
        elif _is_currency(before) or before in _WRAPPERS or before == "⁄" or _is_digit(before):
            k -= 1
        elif before in ".," and not (k > 1 and s[k - 2] in ".,"):
            k -= 1
        # Preparation folds narrow and nonbreaking spaces to ordinary spaces.
        elif before in _GROUP_MARKS and _GROUP_AHEAD.match(s, k) and _digits_end(s, k - 1):
            k -= 1
        elif before == " " and _digits_end(s, k - 1) and _THREE_AHEAD.match(s, k):
            if where is not None and where[k - 2] != where[k]:
                break
            # In "2018 -2020 500", the year ends a range, not a group of digits.
            end = _digits_end(s, k - 1)
            year = end - 4
            if (year > 0 and _YEAR.fullmatch(s[year:end])
                    and unicodedata.category(s[year - 1]) == "Pd"
                    and _joins(s, year - 1, year)):
                break
            k -= 1
        elif before == " " and k > 1 and (_is_currency(s[k - 2]) or s[k - 2] == "−"):
            k -= 1
        else:
            break
    else:
        return True  # too long a run to judge, so it is not counted as a quote
    if k <= 0 or not (s[k - 1] == "−" or unicodedata.category(s[k - 1]) == "Pd"):
        return False
    return not _joins(s, k - 1, start)


def _search(q, s, where=None):
    """True when ``q`` occurs in ``s`` with the boundaries of rule 4 holding."""
    return next(_match_ends(q, s, where), None) is not None


def _match_ends(q, s, where=None):
    """The index in ``s`` of the last character of each place ``q`` occurs with the boundaries
    of rule 4 holding, in order, overlapping places included.

    One Knuth-Morris-Pratt scan: the prefix function of ``q`` is built once and ``s`` is read
    once, and each full match tests its two boundaries in constant time, so the cost is linear
    in ``len(q) + len(s)`` however densely the occurrences overlap."""
    is_word = _is_word
    need_start = is_word(q[0])
    need_end = is_word(q[-1])
    need_number_end = unicodedata.category(q[-1]) == "Nd"
    number_start = _starts_number(q)
    size = len(q)
    total = len(s)
    fail = [0] * size
    k = 0
    for i in range(1, size):
        while k and q[i] != q[k]:
            k = fail[k - 1]
        if q[i] == q[k]:
            k += 1
        fail[i] = k
    k = 0
    for i in range(total):
        c = s[i]
        while k and c != q[k]:
            k = fail[k - 1]
        if c == q[k]:
            k += 1
        if k == size:
            start = i - size + 1
            if (not need_start) or start == 0 or not is_word(s[start - 1]):
                if (not need_end) or i + 1 == total or not is_word(s[i + 1]):
                    if not (need_number_end and _number_goes_on(s, i, total)
                            or number_start and _drops_minus(s, start, where)):
                        yield i
            k = fail[k - 1]


def _source_text(path, data=None):
    """(text, "") for a source that could be read, else (None, the reason it is DEAD).

    With ``data``, the source's bytes as the caller read them, nothing is read from ``path``:
    its name only says whether the bytes are a PDF. A PDF then goes to pdftotext on standard
    input, so that the program cannot be given a different file under the same name. Anything
    pdftotext writes to standard error is a failure, as on the path without bytes."""
    if path.lower().endswith(".pdf"):
        if data is not None:
            try:
                # whole=True: pdftotext can exit 0 after an unread page, saying so only on stderr.
                return (pdf_text.pdf_text("-", errors="replace", data=data, whole=True), "")
            except pdf_text.PdfTextError as error:
                return (None, "pdftotext " + error.reason)
        try:
            return (barred._read_text(path, False), "")
        except barred._Dead as dead:
            return (None, dead.args[0])
    if data is None:
        try:
            with open(path, "rb") as handle:
                data = handle.read()
        except (OSError, ValueError, TypeError):
            return (None, "cannot read")
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return (None, "not UTF-8")
    if text.startswith(chr(0xFEFF)):
        text = text[1:]
    return (text, "")


def _squash_with_lines(text):
    """``claims._squash(text)``, and for each of its characters the source line it came from,
    counted from 1. It folds line by line so that the line numbers survive; a line feed never
    composes with its neighbours, so the text is the same as folding the whole."""
    folded, lines = barred._fold_with_lines(text)
    joined, lines = claims._keep_hyphen(folded.translate(claims._EXTRA_FOLDS), lines)
    chars = []
    where = []
    space = None
    for ch, line in zip(joined, lines):
        if ch.isspace():
            if chars and space is None:
                space = line
            continue
        if space is not None:
            chars.append(" ")
            where.append(space)
            space = None
        chars.append(ch)
        where.append(line)
    return "".join(chars), where


def places(quote, path, data=None):
    """Where ``check_quote`` finds ``quote`` in the source at ``path``, or in ``data`` when
    given (see ``_source_text``).

    Returns ((source lines, runs), "") or (None, the reason the source is DEAD). The lines are
    the source's, without their line breaks; a run is (first line, last line), counted from 1,
    one for each place found, and there are none when the quote is not found. It raises as the
    reading and folding do, and the caller turns that into a refusal."""
    found, reason = matches(quote, path, data)
    if found is None:
        return (None, reason)
    lines, _folded, where, spans = found
    return ((lines, [(where[start], where[end - 1]) for start, end in spans]), "")


def matches(quote, path, data=None):
    """``places`` with the text it searched: ((source lines, folded text, line of each folded
    character, the (start, end) of each place in it), "") or (None, why the source is DEAD)."""
    text, reason = _source_text(path, data)
    if text is None:
        return (None, reason)
    q = claims.prepare(quote)
    s, where = _squash_with_lines(text)
    spans = [(end - len(q) + 1, end + 1) for end in _match_ends(q, s, where)]
    return ((claims._LINE_BREAK.split(text), s, where, spans), "")


def searchable(path):
    """Folded text and its source lines for repeated searches, or None on a read failure."""
    try:
        text, _reason = _source_text(path)
        return None if text is None else _squash_with_lines(text)
    except Exception:
        return None


def found_in(quote, squashed):
    """Whether ``check_quote(quote, path)`` would say FOUND, given ``searchable(path)``."""
    try:
        q = claims.prepare(quote)
        if squashed is None or not claims._has_letter_or_digit(q):
            return False
        if isinstance(squashed, str):
            return _search(q, squashed)
        return _search(q, *squashed)
    except Exception:
        return False


def check_quote(quote, path, data=None):
    """Return (status, reason). reason is "" unless status is DEAD. ``data`` is as for
    ``_source_text``."""
    try:
        if not isinstance(quote, str):
            return (DEAD, "no quote")
        q = claims.prepare(quote)
        if not claims._has_letter_or_digit(q):
            return (DEAD, "no quote")
        if not isinstance(path, str):
            return (DEAD, "cannot read")
        text, reason = _source_text(path, data)
        if text is None:
            return (DEAD, reason)
        if _starts_number(q):
            s, where = _squash_with_lines(text)
        else:
            s, where = claims._squash(text), None
        if _search(q, s, where):
            return (FOUND, "")
        return (NOT_FOUND, "")
    except Exception:
        return (DEAD, "cannot check")
