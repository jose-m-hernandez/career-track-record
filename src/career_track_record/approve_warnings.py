"""The warning lines of a ``track-record approve`` listing (docs/specs/approve.md, R6.2).

Fixed English word lists and no network. A word printed is always a listed one, never other text
from a file."""

import bisect
import collections
import unicodedata

from career_track_record import claims

QUALIFIER = "dropped qualifier: "
SUBJECT = "shifted subject: "
ABSOLUTE = "absolute word not in your source: "
REASON = "reason not in your source: "

_Word = collections.namedtuple("_Word", "text start end")


def _set(text):
    """The entries of a comma-separated list, each a word or a phrase."""
    return tuple(item.strip() for item in text.split(",") if item.strip())


def _words(text):
    """The words of folded text: runs of letters, digits, apostrophes and hyphens that hold at
    least one letter or digit."""
    found = []
    start = None
    real = False
    for index, ch in enumerate(text + " "):
        kind = unicodedata.category(ch)[0]
        if kind in "LNM" or ch in "'-":
            if start is None:
                start, real = index, False
            real = real or kind in "LN"
            continue
        if start is not None and real:
            found.append(_Word(text[start:index], start, index))
        start = None
    return found


class _Text:
    """One sentence, folded, with its words."""

    def __init__(self, text):
        self.text = text
        self.words = _words(text)
        self.names = [word.text for word in self.words]
        self.have = set(self.names)

    def at(self, phrase):
        """The word numbers where ``phrase`` starts, matched as whole words in order."""
        parts = phrase.split()
        size = len(parts)
        return [i for i in range(len(self.names) - size + 1)
                if self.names[i] == parts[0] and self.names[i:i + size] == parts]

    def word(self, index):
        return self.names[index] if 0 <= index < len(self.names) else ""

    def holds(self, entries):
        """True when one of ``entries`` is here. ``draft*`` is any word that starts so."""
        for entry in entries:
            if entry.endswith("*"):
                if any(name.startswith(entry[:-1]) for name in self.names):
                    return True
            elif " " in entry:
                if self.at(entry):
                    return True
            elif entry in self.have:
                return True
        return False


_PAST = frozenset(_set(
    "beat, began, bought, brought, built, chose, cut, did, drew, drove, found, gave, got, grew, "
    "held, hit, kept, led, made, met, put, ran, rebuilt, rewrote, sent, set, shut, sold, spoke, "
    "taught, took, won, wrote"))
_NUMBERS = frozenset(_set(
    "two, three, four, five, six, seven, eight, nine, ten, eleven, twelve, fifteen, twenty, "
    "thirty, forty, fifty, sixty, seventy, eighty, ninety, hundred, thousand, million, dozen, "
    "half"))


def _is_past(word):
    return word in _PAST or (len(word) >= 4 and word.endswith("ed"))


def _is_number(word):
    return word in _NUMBERS or unicodedata.category(word[:1] or " ") == "Nd"


# ---------------------------------------------------------------- dropped qualifier

_PEOPLE = frozenset(_set(
    "customers, clients, patients, guests, visitors, students, pupils, callers, shoppers, "
    "residents, tenants, members, patrons, passengers, diners, donors, users, people, children, "
    "families, seniors"))
_LEADERS = frozenset(_set("i, we, and, also, then, included, including"))
_TITLES = frozenset(_set(
    "manager, supervisor, director, lead, leader, head, chief, coordinator, principal, chair, "
    "editor, treasurer, secretary, president, officer"))


def _lead(text, i, size):
    """Q1: the word leads its part and is not serving people. ``text`` is the source sentence."""
    word = text.names[i]
    after = text.word(i + size)
    if word == "help" and after in ("desk", "center", "centre", "line", "page"):
        return False
    if word in ("helped", "assisted") and after == "by":
        return False
    next_one = i + size
    while text.word(next_one) in ("the", "our") or _is_number(text.word(next_one)):
        next_one += 1
    return text.word(next_one) not in _PEOPLE


def _rough(text, proposed, i, size):
    after = text.word(i + size)
    if text.names[i] in ("nearly", "almost") and after in ("all", "every", "always"):
        return after in proposed.have
    if after == "a":
        after = text.word(i + size + 1)
    return _is_number(after) and after in proposed.have


def _limit(text, proposed, i, size):
    after = text.word(i + size)
    return _is_number(after) and after in proposed.have


def _portion(text, proposed, i, size):
    two = text.names[i + size:i + size + 2]
    if len(two) < 2 or not proposed.at(" ".join(two)):
        return False
    return text.names[i] not in ("part", "parts") or _is_past(text.word(i - 1))


def _next_kept(text, proposed, i, size):
    return text.word(i + size) in proposed.have


def _always(_text, _proposed, _i, _size):
    return True


def _stand_in(text, proposed, i, size):
    for after in (text.word(i + size), text.word(i + size + 1)):
        if after in _TITLES and after in proposed.have:
            return True
    return False


def _usual(text, proposed, i, size):
    return i == 0 or text.word(i - 1) in ("i", "we") or text.word(i + size) in proposed.have


_Q4_KEPT = _set("some, most, mostly, many, much, half, several, few, part, parts, partly, "
                "partially, portion, portions, section, sections, majority")
_Q4 = _set("some of, most of, many of, much of, half of, several of, parts of, part of")

# (listed words, counts when, also kept by), in the order of the table. Q1 is read by part.
_Q1 = (_set("helped, helps, helping, help, assisted, assists, assisting, assist, "
            "contributed to, contributes to, contributing to"), _lead,
       _set("contribut*, supported, supporting, in support of, participat*, collaborat*, "
            "took part, part of, member of, worked with, working with, alongside, jointly, "
            "with the team, with a team, with my team, on the team, on a team, co-*"))
_QUALIFIERS = (
    (_set("about, around, approximately, roughly, nearly, almost, close to, just under"), _rough,
     _set("some, approx, estimated, or so")),
    (_set("up to, as many as"), _limit, _set("maximum, at most, no more than")),
    (_Q4, _portion, _Q4_KEPT),
    (_set("partly, partially"), _next_kept, _Q4 + _Q4_KEPT),
    (_set("draft of, first draft, rough draft"), _always,
     _set("draft*, first version, initial, outline*")),
    (_set("pilot program, pilot programme, pilot project, pilot test, pilot of, prototype of"),
     _always, _set("pilot*, prototyp*, trial*, test*, mock-up")),
    (_set("attempted to, tried to, planned to"), _always,
     _set("attempt*, try, trying, tried, planned, plan, plans, sought, aimed, effort, efforts")),
    (_set("acting, interim, temporary"), _stand_in,
     _set("temporarily, covered, covering, filled in, filling in, stood in, standing in")),
    (_set("usually, often, typically"), _usual,
     _set("regularly, frequent*, normally, generally, mostly, most, sometimes, occasional*")),
    (_set("sometimes, occasionally"), _usual,
     _set("occasional, at times, from time to time, now and then, periodically, as needed, "
          "when needed")),
)
_CO_KEPT = _set("jointly, joint, together, alongside, shared, helped, co-*")


def _parts(text):
    """Q1's cut of the source sentence, as (start, end) offsets: before ``and``, or after a
    comma, when the next word (past an ``and`` that follows the comma) is a past word."""
    cuts = set()
    starts = [word.start for word in text.words]
    for i, word in enumerate(text.words):
        if word.text == "and" and _is_past(text.word(i + 1)):
            cuts.add(word.start)
    for place, ch in enumerate(text.text):
        if ch == ",":
            i = bisect.bisect_right(starts, place)
            if text.word(i) == "and":
                i += 1
            if _is_past(text.word(i)):
                cuts.add(place + 1)
    edges = [0] + sorted(cuts) + [len(text.text)]
    return list(zip(edges, edges[1:]))


def _helped(text, proposed):
    """Each Q1 word of the source sentence that counts, as (listed word, its part)."""
    listed, counts, kept = _Q1
    if proposed.holds(listed + kept):
        return []
    found = []
    for start, end in _parts(text):
        for phrase in listed:
            for i in text.at(phrase):
                size = len(phrase.split())
                first, last = text.words[i], text.words[i + size - 1]
                if first.start < start or last.end > end:
                    continue
                before = text.text[start:first.start].rstrip()
                leads = (not before or not before[-1].isalnum()
                         or text.word(i - 1) in _LEADERS)
                if leads and counts(text, i, size):
                    found.append((phrase, (start, end)))
    return found


def _other_qualifiers(text, proposed):
    found = set()
    for listed, counts, kept in _QUALIFIERS:
        if proposed.holds(listed + kept):
            continue
        for phrase in listed:
            size = len(phrase.split())
            if any(counts(text, proposed, i, size) for i in text.at(phrase)):
                found.add(phrase)
    if not proposed.holds(_CO_KEPT):
        if any(name.startswith("co-") and name[3:] in proposed.have for name in text.names):
            found.add("co-")
    return found


_QUALIFIER_ORDER = _Q1[0] + tuple(word for row in _QUALIFIERS for word in row[0]) + ("co-",)


# ---------------------------------------------------------------- shifted subject

_SHARED_KEPT = _set(
    "we, us, our, team*, crew*, group*, department*, staff, committee*, unit, squad, division, "
    "colleague*, coworker*, together, jointly, alongside, member, part of, co-*, helped, "
    "helping, assisted, assisting, contributed, supported, collaborat*")
_GROUPS = _set("team, crew, group, department, staff, committee, unit, squad, division")
_PLACES = _set("desk, office, store, shop, branch, company")
_OPENERS = frozenset(_set(
    "after, as, at, before, during, each, every, in, last, later, on, that, then, when, while"))
_PREPOSITIONS = frozenset(_set(
    "after, as, at, before, by, during, for, from, in, of, on, to, with"))
_MEMBERSHIPS = tuple(phrase.split() for phrase in _set(
    "member of, part of, one of, worked in, worked on, worked with, served on, sat on, was on, "
    "was in, joined, belonged to"))


def _we(text):
    """S1: the source sentence says ``we`` did it."""
    opened = text.word(0) in _OPENERS
    for i in text.at("we"):
        if i != 0 and not (opened and "i" not in text.names[:i]):
            continue
        if not any(name in ("i", "i'd", "i've") for name in text.names[i + 1:]):
            return True
    return False


def _group(text, proposed, noun):
    """S2: ``noun`` ends a group phrase that did what the proposed sentence says was done."""
    opened = text.word(0) in _OPENERS
    for at in text.at(noun):
        ends = [at]
        if text.word(at + 1) == "of":
            ends += [at + 2, at + 3]
        for first in range(at - 1, max(at - 5, -1), -1):
            if text.names[first] not in ("the", "our", "my", "a", "an"):
                continue
            subject = first == 0 or (opened and "i" not in text.names[:first]
                                     and text.word(first - 1) not in _PREPOSITIONS)
            member = any(text.names[max(first - len(m), 0):first] == m for m in _MEMBERSHIPS)
            for end in ends:
                after = text.word(end + 1)
                if subject and _is_past(after) and after in proposed.have:
                    return True
                did = text.word(end + 2)
                if (member and after in ("that", "who", "which") and _is_past(did)
                        and did in proposed.have):
                    return True
    return False


def _subjects(text, proposed):
    if proposed.holds(_SHARED_KEPT):
        return set()
    found = set()
    if _we(text):
        found.add("we")
    for noun in _GROUPS + _PLACES:
        if noun in _PLACES and proposed.holds((noun, noun + "'s")):
            continue
        if _group(text, proposed, noun):
            found.add(noun)
    return found


_SUBJECT_ORDER = ("we",) + _GROUPS + _PLACES


# ---------------------------------------------------------------- absolute word and reason

_TIMES = frozenset(_set(
    "day, night, morning, afternoon, evening, weekday, weekend, week, month, quarter, season, "
    "spring, summer, fall, autumn, winter, year, hour, minute, monday, tuesday, wednesday, "
    "thursday, friday, saturday, sunday"))
_A1 = _set("all, every, everyone, everything, entire, entirely, completely, always, "
           "without exception")
_A1_KEPT = _set("everybody, each, any, whole, complete, full, fully, both, total, never, no, "
                "none")
_ABSOLUTES = (
    (_A1, _A1_KEPT),
    (_set("consistently"), _set("consistent, regularly, routinely, steadily, reliably, daily, "
                                "weekly, monthly") + _A1 + _A1_KEPT),
    (_set("never, zero, error-free, flawless, flawlessly, perfect, perfectly, guaranteed"),
     _set("no, none, not, without, 0, always, every, all, guarantee*")),
    (_set("the only, sole, solely, single-handed, single-handedly, personally, independently"),
     _set("only, alone, myself, on my own, own, one, independent, unsupervised, individually")),
)

_CAUSE = _set("because, due to, owing to, driven by, prompted by, as a result of, since")
_REASONS = (
    (_CAUSE, _set("caused, prompted")),
    (_set("in response to"), _set("respon*, reply, replies, replied, answer*")),
    (_set("so that, in order to, thereby, thus, resulting in, leading to, which led to"), ()),
    (_set("enabling, allowing, ensuring, to enable, to ensure"),
     _set("enabl*, allow*, ensur*, let, lets, made sure, make sure, making sure")),
    (_set("to reduce, to cut, to lower, to shorten, to minimize, to minimise, to save"),
     _set("reduc*, cut*, lower*, short*, minimi*, sav*, decreas*, drop*, trim*, fewer, less")),
    (_set("to increase, to boost"),
     _set("increas*, boost*, grow*, grew, rais*, rise, rose, more, higher")),
    (_set("to improve, to streamline, to speed"),
     _set("improv*, streamlin*, speed*, better, faster, quick*, simpl*, easier, short*, "
          "reduc*")),
    (_set("to avoid, to prevent"), _set("avoid*, prevent*, stop*, reduc*")),
)
_ANY_REASON = _set(
    "because, since, so, due to, in order to, thereby, thus, after, which, resulted in, "
    "resulting in, led to, leading to") + tuple(p for listed, _kept in _REASONS for p in listed)


def _absolute_counts(proposed, i, size, sources):
    word = proposed.names[i]
    after = proposed.word(i + size)
    if word == "every":
        return not (_is_number(after) or after == "other" or after in _TIMES)
    if word == "all":
        if after in ("ages", "kinds", "sorts", "types", "levels"):
            return False
        return not (_is_number(after) and any(after in s.have for s in sources))
    return True


def _absolutes(proposed, sources):
    found = []
    for listed, kept in _ABSOLUTES:
        if any(source.holds(listed + kept) for source in sources):
            continue
        for phrase in listed:
            size = len(phrase.split())
            if any(_absolute_counts(proposed, i, size, sources) for i in proposed.at(phrase)):
                found.append(phrase)
    return found


def _reasons(proposed, sources):
    if any(source.holds(_ANY_REASON) for source in sources):
        return []
    found = []
    for listed, kept in _REASONS:
        if any(source.holds(kept) for source in sources):
            continue
        for phrase in listed:
            places = proposed.at(phrase)
            if phrase == "since":
                places = [i for i in places
                          if proposed.text[:proposed.words[i].start].rstrip().endswith(",")
                          and not _is_number(proposed.word(i + 1))
                          and proposed.word(i + 1) != "then"]
            if places:
                found.append(phrase)
    return found


# ---------------------------------------------------------------- the source sentence


def _starts_lower(line):
    for ch in line:
        if not (ch.isspace() or unicodedata.category(ch) == "Cf"):
            return ch.islower()
    return False


def _cuts(lines, folded, where):
    """The offsets of the spaces in ``folded`` where one piece of the source ends."""
    cuts = []
    for place, ch in enumerate(folded):
        if ch != " ":
            continue
        before, after = where[place - 1], where[place + 1]
        if folded[place - 1] in ".!?;":
            cuts.append(place)
        elif before != after and (not _starts_lower(lines[after - 1])
                                  or any(not lines[n - 1].strip()
                                         for n in range(before + 1, after))):
            cuts.append(place)
    return cuts


def _source_sentences(lines, folded, where, spans, shown):
    """For each place of the quote, (source sentence, (start, end) of the match in it).
    ``spans`` are the matches in ``folded`` and ``shown`` the (first, last) line shown for each."""
    cuts = _cuts(lines, folded, where)
    read = {}
    for (start, end), (low, high) in zip(spans, shown):
        i = bisect.bisect_left(cuts, start)
        left = cuts[i - 1] + 1 if i else 0
        j = bisect.bisect_left(cuts, end)
        right = cuts[j] if j < len(cuts) else len(folded)
        left = max(left, bisect.bisect_left(where, low))
        right = min(right, bisect.bisect_right(where, high))
        if (left, right) not in read:
            read[left, right] = _Text(folded[left:right])
        yield read[left, right], (start - left, end - left)


def warnings(sentence, lines, folded, where, spans, shown):
    """The warnings for an offered entry, without their prefix, in the order they are printed.

    ``lines`` are the source's lines, ``folded`` its folded text and ``where`` the line of each
    character of it; see ``_source_sentences`` for the rest."""
    proposed = _Text(claims.prepare(sentence))
    dropped = set()
    subjects = set()
    helped = {}
    sources = {}
    for source, (start, end) in _source_sentences(lines, folded, where, spans, shown):
        if source not in sources:
            sources[source] = None
            helped[source] = _helped(source, proposed)
            dropped |= _other_qualifiers(source, proposed)
            subjects |= _subjects(source, proposed)
        # Only a part that holds some of the match is read.
        dropped.update(word for word, (low, high) in helped[source] if low < end and start < high)
    sources = list(sources)
    return ([QUALIFIER + word for word in _QUALIFIER_ORDER if word in dropped]
            + [SUBJECT + word for word in _SUBJECT_ORDER if word in subjects]
            + [ABSOLUTE + word for word in _absolutes(proposed, sources)]
            + [REASON + word for word in _reasons(proposed, sources)])
