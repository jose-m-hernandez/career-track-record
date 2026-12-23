"""Lines that rest on the person's word (docs/specs/approve.md revision 8 and claims.md
revision 11): what a figure is, what a whole line of an answers file is, and what ``finish`` and the
commands like it count. ``claims`` owns the list reader and the approval key."""

import collections
import os
import re

from career_track_record import claims

ANSWERS = "sources/answers"
NO_LABEL = ('the statement has no label; start it with "your own words: " or "confirmed '
            'wording: "')

Figure = collections.namedtuple("Figure", "start end text kind year")

_NOT_IN_WORD = r"(?<![^\W_])"
_END = r"(?![^\W_])"
_MONTH = ("(?:january|february|march|april|may|june|july|august|september|october|november|"
          "december|jan|feb|mar|apr|jun|jul|aug|sept|sep|oct|nov|dec)")
_MM = "(?:0[1-9]|1[0-2])"
_DD = "(?:0[1-9]|[12][0-9]|3[01])"
_M = "(?:0?[1-9]|1[0-2])"
_D = "(?:0?[1-9]|[12][0-9]|3[01])"
_DAY = _D + "(?:st|nd|rd|th)?"
_DATES = tuple(re.compile(_NOT_IN_WORD + pattern + _END) for pattern in (
    r"(?P<year>[0-9]{4})-%s-%s" % (_MM, _DD),
    r"(?P<year>[0-9]{4})-%s" % _MM,
    r"(?:%s/%s|%s/%s)/(?P<year>[0-9]{4})" % (_M, _D, _D, _M),
    r"%s/(?P<year>[0-9]{4})" % _M,
    r"(?:%s )?%s\.?(?: %s,?)? (?P<year>[0-9]{4})" % (_DAY, _MONTH, _DAY)))

_ONES = ("one two three four five six seven eight nine ten eleven twelve thirteen fourteen "
         "fifteen sixteen seventeen eighteen nineteen").split()
_TENS = "twenty thirty forty fifty sixty seventy eighty ninety".split()
_BIG = "hundred thousand million billion trillion dozen".split()
# storage.md section 2's number words, singular or plural.
_NUMBER_WORDS = ([word + ("(?:es)?" if word == "six" else "s?") for word in _ONES + _BIG]
                 + [word[:-1] + "(?:y|ies)" for word in _TENS] + ["percents?"])
_ONE_WORD = "(?:%s)%s" % ("|".join(sorted(_NUMBER_WORDS, key=len, reverse=True)), _END)
_WORDS = _NOT_IN_WORD + _ONE_WORD + "(?:[ -]" + _ONE_WORD + ")*"
_CURRENCY = "[%s]" % re.escape("$" + "".join(map(chr, [0xA2, 0xA3, 0xA4, 0xA5, 0x0E3F]
                                                  + list(range(0x20A0, 0x20C1)))))
_DIGITS = (r"(?:%s|%s)[0-9](?:[^\W_]|[.,](?=[^\W_]))*(?:[ -](?:%s)%s)?"
           % (_CURRENCY, _NOT_IN_WORD, "|".join(_BIG), _END))
_NUMBER = re.compile(_DIGITS)
_NUMBER_WORD = re.compile(_WORDS)
_PERCENT = re.compile(r"(?:%s|%s)(?: ?%%| percent%s| per cent%s)" % (_DIGITS, _WORDS, _END, _END))


def figures(prepared):
    """The figures of a prepared text, from left to right: at each place the first that fits of a
    date with a four-digit year, a percentage, a number and number words."""
    found = []
    place = 0
    while place < len(prepared):
        match, kind = None, ""
        for kind, patterns in (("date", _DATES), ("percentage", (_PERCENT,)),
                               ("number", (_NUMBER,)), ("words", (_NUMBER_WORD,))):
            for pattern in patterns:
                match = pattern.match(prepared, place)
                if match:
                    break
            if match:
                break
        if not match:
            place += 1
            continue
        found.append(Figure(match.start(), match.end(), match.group(), kind,
                            match.group("year") if kind == "date" else None))
        place = match.end()
    return found


def unheld(wanted, texts):
    """The figures of ``wanted`` (as ``figures`` returns them) that no prepared text of
    ``texts`` holds: the same figure read by the same rule, or for a four-digit year a date there
    that has the year. Each figure once, in order."""
    held = [figure for text in texts for figure in figures(text)]
    same = set(figure.text for figure in held)
    years = set(figure.year for figure in held if figure.year)
    found = []
    for figure in wanted:
        year = len(figure.text) == 4 and figure.text.isdigit() and figure.text in years
        if figure.text not in same and not year and figure.text not in found:
            found.append(figure.text)
    return found


def _word_places(prepared):
    """(start, end, word) for the words of claims.md section 6, in order."""
    place = 0
    found = []
    for word in claims._words(prepared):
        place = prepared.index(word, place)
        found.append((place, place + len(word), word))
        place += len(word)
    return found


def in_neither(prepared, figures_of, texts):
    """The words of the sentence that are part of no figure and a word of none of ``texts``."""
    known = set(word for text in texts for word in claims._words(text))
    found = []
    for start, end, word in _word_places(prepared):
        inside = any(start < figure.end and figure.start < end for figure in figures_of)
        if not inside and word not in known and word not in found:
            found.append(word)
    return found


def whole_line(prepared, text):
    """Whether a line of the answers file's ``text`` is the prepared sentence, once its surrounding
    space, one list marker, its paired bold and italic marks and a leading "Title:" are off."""
    from career_track_record import application
    for line in claims._LINE_BREAK.split(text):
        line = line.strip()
        marker = claims._MARKER.match(line)
        if marker:
            line = line[marker.end():]
        line = application._without_pairs(line.replace("`", application._TICK))
        line = line.replace(application._TICK, "`").strip()
        if line.startswith("Title:"):
            line = line[len("Title:"):]
        if claims.prepare(line) == prepared:
            return True
    return False


def is_answers(path, base):
    """Whether ``path``, links followed, is below the ``sources/answers/`` folder of ``base``."""
    root = os.path.join(base, *ANSWERS.split("/"))
    try:
        if not os.path.isdir(root):
            return False
        here = os.path.realpath(path)
        while True:
            parent = os.path.dirname(here)
            if parent == here:
                return False
            if os.path.samefile(parent, root):
                return True
            here = parent
    except (OSError, ValueError):
        return False


def can_hold(list_path, folder=None):
    """Whether the claims list, and the record folder when given, can hold a statement. A
    layout 1 folder cannot; a text list always can."""
    from career_track_record import record_check, storage, tables
    if folder is not None:
        version = storage.layout_version(folder)
        if version is not None and version < storage.LAYOUT_VERSION:
            return False
    path = str(list_path)
    if not path.lower().endswith(".csv") or not os.path.isfile(path):
        return True
    table = record_check.load_table(path, "csv")
    header = [] if table.reason is not None else [tables.unguard(cell).strip()
                                                  for cell in table.header]
    return all(column in header for column in claims.STATEMENT_COLUMNS)


def any_short(texts):
    """Whether one of the page lines has fewer than three words."""
    return any(len(claims.prepare(text).split()) < 3 for text in texts)


def _named(numbers):
    return "%d line%s%s" % (len(numbers), "" if len(numbers) == 1 else "s",
                            " (%s)" % ", ".join(map(str, numbers)) if numbers else "")


def on_your_word(list_path, numbered_lines):
    """What ``finish``, ``build``, ``start``, ``version`` and ``take-back`` print about page lines that rest
    on the person's word (storage.md revision 10), or "" when there is none.
    ``numbered_lines`` are the (number, text) lines the claim check read."""
    entries, quotes, _unsourced, sentences, _sources, statements = \
        claims._read_list_and_sources(list_path)
    if not statements:
        return ""
    quoted = dict((number, quote) for number, _status, _source, quote in quotes)
    current = claims.current_entries(list_path)
    whole = dict((prepared, number) for number, status, prepared in current
                 if status == "approved")
    prepared_of = dict((number, prepared) for number, _status, prepared in entries)
    alone, figured, beside = [], [], []
    for number, text in numbered_lines:
        entry = whole.get(claims.prepare(text))
        if entry is not None:
            used = {entry}
        else:
            used = set()
            for _line, _findings, covered in claims.check_lines(current, [(number, text)]):
                used |= covered
        stated = [n for n in used if n in statements]
        if any(n not in quoted for n in stated):
            alone.append(number)
            if figures(claims.prepare(text)):
                figured.append(number)
        elif any(unheld(figures(prepared_of[n]), [claims.prepare(quoted[n])]) for n in stated):
            beside.append(number)
    if not alone and not beside:
        return ""
    out = "on your word, with no document: %s, %d with a figure%s" % (
        _named(alone) if alone else "0 lines", len(figured),
        " (%s)" % ", ".join(map(str, figured)) if figured else "")
    if beside:
        out += "; %d more with a figure on your word alone (%s)" % (
            len(beside), ", ".join(map(str, beside)))
    return out
