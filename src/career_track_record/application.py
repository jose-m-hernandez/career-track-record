"""One application from a résumé and a posting to two PDFs: start, status, version, finish,
take-back and upgrade. The layout is docs/specs/storage.md; the walk is the skill.

``start`` makes the record folder (or uses the one you chose), keeps your résumé unchanged in
sources/, saves the posting in a new application folder, makes the first résumé version, and
prints a first look at what the posting asks and which of its words your résumé already uses.
``version`` adds a version of the résumé or the letter. ``status`` shows what is done and what
is left. ``finish`` turns the approved versions into the files to send: a Markdown file and a
PDF each, the PDF checked against the Markdown word for word. ``take-back`` adds your own edit
of a finished Markdown file as a new version and runs the claim check on it again.
``upgrade`` moves an earlier record folder to the layout, only with --yes.

Nothing here sends anything anywhere. Every file is written through a new file and a rename.
"""

import contextlib
import functools
import hashlib
import io
import json
import os
import re
import shlex
import shutil
import sys
import tempfile
import unicodedata
from dataclasses import dataclass
from pathlib import Path

from career_track_record import (barred, build, claims, config, docx_text, drafts, linked,
                                 pdf_read, pdf_text, pdf_write, quote_check, record_check, record_folder,
                                 setup_cmd, statements, storage, tables, trail, write_guard)
from career_track_record.storage import StorageError

DOCUMENTS = ("resume", "letter")
TITLE = {"resume": "Resume", "letter": "Letter"}
TABLE_COLUMNS = {
    "jobs.csv": ("id", "employer", "title", "start", "end", "note"),
    "sources.csv": ("id", "path", "maker", "source-date", "kind", "note"),
    "facts.csv": ("id", "job", "statement", "fact-date", "cites", "grade", "recorded-date",
                  "confirmed", "note", "corrects", "quote"),
    "claims.csv": claims.LAYOUT_COLUMNS,
    "approvals.csv": claims.RECORD_COLUMNS,
    "terms.csv": ("family", "pattern", "note"),
}
APPLICATION_FILES = ("posting.md", "research.md", "requirement-map.md", "connections.md")
_READABLE = (".md", ".txt", ".docx", ".pdf", ".text", ".markdown")
_WORK_FILE_WARNING = (
    "Only add your own material. Old work files often hold colleagues' or customers' names "
    "and employer documents; leave those out, or take those parts out first.")
_PRIVACY = (
    "track-record sends nothing anywhere and the project receives nothing. Your AI app sends "
    "what it reads to its model provider.")
_AI_LIMIT = (
    "AI drafting: nothing to type here. Before anything is drafted, check: does this employer "
    "limit the use of AI in writing an application? Then tell your AI app the answer. If yes, or "
    "you are not sure, you write the lines and your AI app only orders, cuts and checks them. "
    "track-record cannot tell who wrote a line.")
_MODEL_READERS = ("Model readers are not hiring outcomes: a test result says how a model read "
                  "the page, not whether a person will call you.")
_STOP = frozenset("""a an and or the of to in for with on at by from as is are be will you your
we our this that it its their they who what into using use able work working years year
experience strong including such other must should can plus etc job role team new skills
skill ability knowledge across within about more than one two three""".split())
# A first-look word: it starts with a letter of any alphabet and may hold digits and + # .
# One or two letters on each side of an "&", with no letter, digit or "&" touching, are one word
# ("R&D", "P&L", "AT&T"); apart they are too short to count. "health&safety" stays two words.
_WORD = re.compile(r"(?<![^\W_])(?<!&)[^\W\d_]{1,2}&[^\W\d_]{1,2}(?![^\W_]|&)"
                   r"|[^\W\d_](?:(?:[^\W_]|[+#.])*(?:[^\W_]|[+#]))?")
_SALUTATION = re.compile(r"(?:Dear|Hello|Hi)\b(?P<to>[^,]*),|To whom it may concern,|"
                         r"To the\b(?P<group>[^,]*) (?:team|committee|manager|panel),")
# The words a greeting may hold besides capitalised ones.
_GREETING_WORDS = frozenset(
    ("there", "all", "everyone", "hiring", "team", "manager", "committee", "the", "and", "or"))
_SIGN_OFF = re.compile(r"(Sincerely|Sincerely yours|Yours sincerely|Yours faithfully|"
                       r"Yours truly|Respectfully|Respectfully yours|Cordially|Best regards|"
                       r"Kind regards|Warm regards|Regards|Thank you|Thanks|With thanks|Best|"
                       r"All the best),?\Z", re.I)
_FORWARD = re.compile(r"\b(I would|I'd|I will|I'll|I plan to|I want to|I aim to|"
                      r"I hope to|my first|in my first)\b", re.I)


# Every character that ends a line for str.splitlines.
_LINE_BREAK = re.compile("[\n\r\x0b\x0c\x1c\x1d\x1e\x85\u2028\u2029]")


class ApplicationError(Exception):
    """A step that cannot go on; the message says, in plain words, what to do next."""


# The signed line (storage spec, revision 19) without its opening: the command line puts
# "Stopped: " or "cannot run: " before it. FOLDER is printed as written.
_SAVED_FOLDER_MISSING = (
    "your record folder is not there: %s. Nothing was written. Connect the drive or restore the "
    "folder, then run this again. To use another folder, run: track-record setup --folder FOLDER")


class SavedFolderMissing(ApplicationError):
    """The command would use the saved record folder, and it is not there. The path is escaped
    here, so a caller prints the message as it is and never escapes it a second time."""

    def __init__(self, folder):
        ApplicationError.__init__(self, _SAVED_FOLDER_MISSING % barred.printed_path(folder))


# ------------------------------------------------------------------ reading what the person gives

def _check_input(path):
    # A file kept online only may have no regular file on this computer at all, only a
    # placeholder, so this is asked before whether the file is there.
    if storage.online_only(path):
        raise ApplicationError("%s is kept online only by your cloud folder; download it to "
                               "this computer first" % path)
    if not os.path.isfile(path):
        raise ApplicationError("cannot find %s; check the name and the folder" % path)


def _word_text(path, source, struck=None):
    try:
        return docx_text.text(source, struck)
    except docx_text.DocxError as error:
        raise ApplicationError("%s: %s" % (os.path.basename(path), error)) from None


def _word_heading_lines(data):
    """The places, counting from 0 the lines of docx_text.text() that are not blank, of the
    paragraphs in a heading style. ``data`` is the bytes of a .docx file that text() has read.
    The text alone cannot tell a heading style from "## words" typed into a Word paragraph.
    This walks the file as text() does: change both together."""
    document = docx_text._parts(io.BytesIO(data), lambda name: name == docx_text._DOCUMENT)
    body = docx_text._root(document[0][1]).find(docx_text._W + "body")
    blocks = [] if body is None else docx_text._blocks(body, docx_text._BODY_NOT_WALKED)
    headings, place = set(), 0
    for block in blocks:
        if block.tag == docx_text._W + "tbl":
            place += len(docx_text._table_lines(block, None))
        elif block.tag == docx_text._W + "p" and docx_text._paragraph_text(block):
            if docx_text._style(block)[0].lower().startswith("heading"):
                headings.add(place)
            place += 1
    return headings


def read_text(path):
    """The text of a résumé or posting file: Markdown or plain text, Word .docx, or PDF."""
    path = str(path)
    _check_input(path)
    extension = os.path.splitext(path)[1].lower()
    if extension == ".docx":
        return _word_text(path, path)
    if extension == ".pdf":
        try:
            return pdf_text.pdf_text(path).replace("\f", "\n")
        except (pdf_text.PdfTextError, OSError):
            raise ApplicationError(
                "cannot read the text of %s; save it as .docx or plain text, or ask your AI "
                "app to copy its text into a .txt file, then try again" % os.path.basename(path))
    if extension not in _READABLE:
        raise ApplicationError(
            "track-record reads .md, .txt, .docx and .pdf files; save %s as one of those, or "
            "ask your AI app to copy its text into a .txt file" % os.path.basename(path))
    with open(path, "rb") as handle:
        data = handle.read()
    if data.startswith(b"\xef\xbb\xbf"):
        data = data[3:]
    try:
        return data.decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")
    except UnicodeDecodeError:
        return data.decode("cp1252", "replace").replace("\r\n", "\n").replace("\r", "\n")


# ------------------------------------------------------------------ the résumé as build Markdown

_SECTION_WORDS = ("experience", "work experience", "professional experience", "employment",
                  "education", "skills", "summary", "profile", "projects", "certifications",
                  "awards", "publications", "volunteer", "volunteering", "languages",
                  "training", "interests", "technical skills", "core skills", "achievements",
                  "key skills", "professional summary", "career summary", "work history",
                  "employment history", "career history", "career highlights",
                  "relevant experience", "selected projects", "education and training",
                  "skills and tools", "volunteer experience", "honors", "honours",
                  "additional information")
# The one rule for a contact line, used by start, the plain-letter reader and the claim check: the
# WHOLE line is contact items, each with an optional label, separated by "|", "·", "•", "◦" or
# commas. The items are an email address with a dotted domain, a web address (a scheme, www. or a
# domain ending in a listed top-level name), a phone number of seven or more digits that is not a
# year range, a place with a postal code, a city and state (one to three capitalised words, a
# comma, a US state code in capitals), and a street address. A line that holds anything else is
# ordinary text and needs approval: exempting a sentence is the dangerous direction, so doubt means
# no.
_EMAIL_ITEM = r"[\w.+%-]+@[\w-]+(?:\.[\w-]+)*\.[A-Za-z]{2,}"
_WEB_ITEM = (r"(?:(?i:https?://(?:www\.)?|www\.)[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+(?::[0-9]+)?"
             r"(?:[/?#][^\s,|·]*)?"
             r"|(?:[A-Za-z0-9-]+\.)+(?:com|org|net|edu|gov|io|dev|me|info|app|ai|tech|co|us|uk|ca|au"
             r"|nz|de)(?:/[^\s,|·]*)?)")
_PHONE_ITEM = (r"(?!(?:19|20)[0-9]{2} ?[-–] ?(?:19|20)[0-9]{2}(?![0-9]))"
               r"(?=(?:[+ ().-]*[0-9]){7})\+?\(?[0-9][0-9 ().-]*[0-9]")
_PLACE = r"(?:[A-Z][A-Za-z'’.-]*(?: [A-Z][A-Za-z'’.-]*){0,3},? )?"
_US_STATE = ("(?:A[KLRZ]|C[AOT]|D[CE]|FL|G[AU]|HI|I[ADLN]|K[SY]|LA|M[ADEINOST]|N[CDEHJMVY]|O[HKR]"
             "|P[AR]|RI|S[CD]|T[NX]|UT|V[AIT]|W[AIVY])")
_POSTAL_ITEM = (_PLACE + r"(?:" + _US_STATE + r",? [0-9]{5}(?:-[0-9]{4})?"
                r"|(?:(?:AB|BC|MB|NB|NL|NS|NT|NU|ON|PE|QC|SK|YT) )?[A-Z][0-9][A-Z] ?[0-9][A-Z][0-9]"
                r"|[A-Z]{1,2}[0-9][A-Z0-9]? ?[0-9][A-Z]{2})")
_CITY_STATE_ITEM = (r"[A-Z][A-Za-z'’.-]*(?: [A-Z][A-Za-z'’.-]*){0,2}, " + _US_STATE)
# A city and a country (storage spec, section 2, revision 17): one to three capitalised words, a
# comma, and one name from this fixed list. It is a contact item only beside an email address or
# a phone number, or after "Location:" or "Address:" (_COUNTRY_CONTEXT, is_contact_line), so it is
# kept out of _DETAIL, which start and the claim check also use to find a detail among words.
# The list is the signed one; a country added later is a signed change, not a new name here.
_COUNTRIES = ("Argentina", "Australia", "Austria", "Belgium", "Brazil", "Canada", "Chile", "China",
              "Colombia", "Czechia", "Denmark", "Egypt", "Finland", "France", "Germany", "Greece",
              "Hungary", "India", "Indonesia", "Ireland", "Israel", "Italy", "Japan", "Kenya",
              "Malaysia", "Mexico", "Netherlands", "New Zealand", "Nigeria", "Norway", "Pakistan",
              "Peru", "Philippines", "Poland", "Portugal", "Romania", "Singapore", "South Africa",
              "South Korea", "Spain", "Sweden", "Switzerland", "Thailand", "Turkey", "Ukraine",
              "United Arab Emirates", "United Kingdom", "United States", "Vietnam", "UK", "USA")
_CITY_COUNTRY_ITEM = (r"[A-Z][A-Za-z'’.-]*(?: [A-Z][A-Za-z'’.-]*){0,2}, (?:%s)(?![A-Za-z])"
                      % "|".join(re.escape(name) for name in
                                 sorted(_COUNTRIES, key=len, reverse=True)))
_UNIT = r"(?:Apt|Apartment|Suite|Ste|Unit|Floor|Fl)\.? #?[0-9]+[A-Za-z]?"
_STREET_ITEM = (r"(?:" + _UNIT + r", )?[0-9]+[A-Za-z]? (?:(?:[A-Z][A-Za-z'’.-]*|[0-9]+(?:st|nd|rd|th))"
                r" ){1,4}(?:St|Street|Ave|Avenue|Rd|Road|Blvd|Boulevard|Ln|Lane|Dr|Drive|Way|Ct|Court|"
                r"Pl|Place|Terrace|Pkwy|Parkway|Hwy|Highway|Sq|Square|Cir|Circle)\.?"
                r"(?: (?:N|S|E|W|NE|NW|SE|SW))?(?:,? " + _UNIT + r")?")
# Any one contact detail. Alone, it finds a detail among other words (start's contact note).
_DETAIL = "|".join((_EMAIL_ITEM, _WEB_ITEM, _PHONE_ITEM, _POSTAL_ITEM, _CITY_STATE_ITEM,
                    _STREET_ITEM))
_LABEL = (r"(?:(?i:contact|e-?mail|phone|tel|telephone|mobile|cell|web|website|portfolio|linkedin|"
          r"github|address|location)(?: ?: ?| ))?")
_ITEM = r"%s(?:%s)" % (_LABEL, _DETAIL)
_CONTACT_LINE = re.compile(r"%s(?: ?[|·•◦,] ?%s)*" % (_ITEM, _ITEM))
# The same line with a city and country item allowed as well. Used only by is_contact_line, which
# then also asks _COUNTRY_CONTEXT for the email, phone or label that makes that item count.
_ITEM_WITH_COUNTRY = r"%s(?:%s|%s)" % (_LABEL, _DETAIL, _CITY_COUNTRY_ITEM)
_CONTACT_LINE_WITH_COUNTRY = re.compile(r"%s(?: ?[|·•◦,] ?%s)*" % (_ITEM_WITH_COUNTRY,
                                                                   _ITEM_WITH_COUNTRY))
_COUNTRY_CONTEXT = re.compile(r"(?i)(?:location|address) ?: ?")
_CONTACT_LABEL = re.compile(r"\Acontact\s*:\s*", re.I)
# Markdown heading marks and the spaces after them, at the start of a contact line's text. A
# contact line that is written "# name email" (the first line of a résumé with --name) or
# "Contact: # name email" would otherwise keep them, and build would refuse the page line
# "Contact: # ...". Only the start is taken off, so the rest of the line is unchanged.
_HEADING_MARKS = re.compile(r"\A#+\s*")
# A line that opens with one of these is laid out as a list item. That alone does not allow the
# mark to be taken off: see _dash_stays.
_BULLET = re.compile(r"[•\-*–·▪►◦]\s*")
# One of _BULLET's marks standing alone, not glued to the text after it like the "-" of "-5%".
_LONE_BULLET = re.compile(r"[•\-*–·▪►◦](?:\s|\Z)")
# The start of an email or web address: a word that may hold digits and still is not a figure.
_ADDRESS_WORD = re.compile(
    r"[^\W\d_][\w.+-]*@[\w-]+\.|(?:[a-z]+://|www\.)|[^\W\d_][\w-]*(?:\.[^\W\d_][\w-]*)+/", re.I)
# A bullet mark in front of the person's own "Contact:" line. A "*" counts only with a space
# after it, so the "**" of a bold label is left alone.
_CONTACT_MARK = re.compile(r"\A(?:\*(?=\s)|[•\-–·▪►◦])\s*")
_UNSUPPORTED = re.compile(r"[\[\]`*\\|_]")
# v1 keeps < > and ~ ("Moved > 40" is a comparison) where build accepts the line with them, and
# where build refuses it with or without them, such as "1. Moved > 40": dropping a sign there
# gains nothing. Otherwise every one on that line becomes a space, so no line that would have
# built is refused for a sign that was kept. The cost: one refused sign, such as a tag's, takes
# the others on its line with it. Revisit if a person needs one kept beside a tag or a "~~".
_SIGNS = re.compile(r"[<>~]")
# A line that opens with < or > keeps none, even where build would take it ("< 2%"), and start
# notes the loss (leading_sign_notes). The note looks behind "~" marks too, and skips a closed
# tag or address, whose bracket is not a comparison sign.
_OPENS_WITH_BRACKET = re.compile(r"(?:- )?[<>]")
_OPENING_BRACKET = re.compile(r"(?:- )?[~\s]*([<>])")
_CLOSED_TAG = re.compile(r"<(?:[A-Za-z/!?]|[^<>\s]+@)[^<>]*>")
# The starts that make build read a line as a heading or a contact line. A sign kept in front of
# one would turn it into body text, and a later "Contact:" line would then be out of place.
_PAGE_MARKERS = ("## ", "Contact: ")
# _UNSUPPORTED without "_": "R&D" and "snake_case" are words, and v1 keeps their & and _ where
# build takes the line with them (_keep).
_OTHER_UNSUPPORTED = re.compile(r"[\[\]`*\\|]")
# A pair of bold, italic or code marks at word edges. v1 holds a line as if it had been typed
# without them, so no space is left where a mark stood ("**Acme**, 2020"). Such a line says
# what it said, so start counts it instead of listing it: a résumé full of bold would bury the
# lines whose meaning changed. An unpaired mark ("5* hotel") or one inside a word is a real
# change. A web address or path with a part such as "/_a_" or "__init__.py" holds a pair by this
# pattern, and taking it off names another page or file, so such a line is listed, not counted
# (_takes_from_address).
_PAIRED = re.compile(
    r"(?<![\w*_])(?:(\*\*|__|\*|_)(?=\S)(.+?)(?<=\S)\1|`([^`]+)`)(?![\w*_])")
# What makes a run of non-space characters look like a web address or a path: a "/", or a "."
# with a letter or digit straight after it, which the "." that ends a sentence does not have.
# It reads the run as written at that step, so "self.__init__", whose "." has a mark after it,
# is not matched; revisit if a person loses a name that way.
_ADDRESS = re.compile(r"/|\.[^\W_]")
# "~~x~~" is struck-through text. v1 drops the "~" marks, so the struck words read as live.
_STRUCK = re.compile(r"~~(?=[^ ])(.+?)(?<=[^ ])~~")


def _typed(text):
    """``text`` with each "&amp;" read as the "&" it stands for. One pass, over the person's
    own text only: text made from it is never read this way a second time."""
    return text.replace("&amp;", "&")


def is_contact_line(line):
    """Whether the whole line is contact items; a sentence that only mentions one is not.
    A city and country item (_CITY_COUNTRY_ITEM) counts only when the line also holds an email
    address or a phone number, or starts with "Location:" or "Address:". Doubt means no: a
    country alone, such as "Toronto, Canada", still needs approval."""
    text = " ".join(line.split()).strip(" |·")
    if _CONTACT_LINE.fullmatch(text):
        return True
    if not _CONTACT_LINE_WITH_COUNTRY.fullmatch(text):
        return False
    return bool(re.search(_EMAIL_ITEM, text) or re.search(_PHONE_ITEM, text)
                or _COUNTRY_CONTEXT.match(text))


def _own_contact(line):
    """Whether this line under the name is the person's own contact line although the contact
    rule does not read it whole: it is labelled "Contact:" and holds a contact detail. v1 then
    holds it as the contact line, not beside the placeholder. The rule is not widened, so the
    claim check still asks for a yes on such a line."""
    said = _without_mark(_without_pairs(line))
    return bool(_CONTACT_LABEL.match(said) and re.search(_DETAIL, " ".join(said.split())))


def _is_figure(char):
    """A digit or other number character ("½"), or a currency sign."""
    return unicodedata.numeric(char, None) is not None or unicodedata.category(char) == "Sc"


# Common currency names can look like the verb opening a compact bullet.
_CURRENCY_WORDS = frozenset(
    "baht birr cedi dinar dirham dollar dong euro forint franc hryvnia koruna krona "
    "krone kroner kronor lira naira peso pound rand real rial ringgit riyal rouble ruble "
    "rupee rupiah shekel shilling sterling taka yen yuan zloty".split())


def _currency_before_figure(words):
    """Whether the word just before the first figure of ``words`` names a currency, as in
    "Swiss francs 500" or "Hong Kong dollars 500". Only the first figure counts, and only among
    the first five words, so a currency word later in a bullet does not keep its dash. The cost:
    "-Cut real 5% cost" keeps its dash too, which leaves the text as typed."""
    for before, word in zip(words, words[1:5]):
        if any(_is_figure(char) for char in word):
            return before.casefold().strip(".,:").removesuffix("s") in _CURRENCY_WORDS
    return False


def _whole_figures(line):
    """``line`` with the marks taken out of each word where they stand between a minus and its
    number, as in "-**$**500" or a Markdown "-\\$500". A page line cannot hold them, and each
    would become a space, leaving the minus as a bullet mark or a lone dash.

    Paired marks that come off cleanly are left for the later steps, which note them. Letters in
    front of the number count only as a currency (a sign, or a code of one to three letters with
    a capital), so a name such as "-__init2__" is left as typed.

    From the number on, a run of "*" and "`" becomes a space where it touches a digit on both
    sides, as in "-\\$40*12" or "-\\$1,2**50**": taken out, it would join the two. Where the
    figure's own punctuation is beside the run, as in "-\\$1**,**000" or "-\\$40**.00**", the
    run is taken out and the figure stays whole."""
    def joined(found):
        word = found.group()
        at = next((i for i, char in enumerate(word)
                   if unicodedata.numeric(char, None) is not None), None)
        if at is None or not _UNSUPPORTED.search(_without_pairs(word).partition(word[at])[0]):
            return word
        between = _UNSUPPORTED.sub("", word[1:at])
        if (any(char.isalpha() for char in between)
                and not any(unicodedata.category(char) == "Sc" for char in between)
                and not (between[:1].isupper() and len(between) <= 3)):
            return word
        # "*" and "`" are never part of a figure, so their closing marks go too. Brackets and
        # "|" after the number stay: taken out, "500[1]" would read 5001.
        tail = word[at:]

        def removed(mark):
            # Only the characters that touch the run: looking past a "," or "." to the next
            # digit would split "1**,**000" into two figures.
            beside = tail[mark.start() - 1] + tail[mark.end():mark.end() + 1]
            apart = len(beside) == 2 and all(
                unicodedata.numeric(char, None) is not None for char in beside)
            return " " if apart else ""

        return word[0] + between + re.sub(r"[*`]+", removed, tail)

    return re.sub(r"(?<!\S)[-–−]\S+", joined, line)


def _dash_stays(line):
    """Whether the "-" or "–" that opens ``line`` is kept: glued to what follows, it may be a
    minus sign, and taking it off would turn a figure into its opposite. Rather than list what a
    figure can look like, this names what a dash may safely be taken off: a word with no number
    and no currency sign in it, or an email or web address. When something other than a word
    follows that word, it must also be capitalised and of three letters or more ("-Cut 12%"), so
    that a currency written as letters ("-USD 12M", "-Rs 500") keeps its dash. Revisit if a
    compact bullet a person means keeps its dash too often."""
    if line[:1] not in ("-", "–") or not line[1:] or line[1].isspace():
        return False
    rest = _without_pairs(line[1:])
    if not any(char.isalnum() for char in rest):
        return False
    words = rest.split()
    word = words[0]
    if not word[0].isalpha():
        return True
    if _ADDRESS_WORD.match(word):
        return False
    if any(_is_figure(char) for char in word):
        return True
    if _currency_before_figure(words):
        return True
    if len(words) == 1 or (words[1][0].isalpha()
                           and not any(unicodedata.category(c) == "Sc" for c in words[1])):
        return False
    if word.casefold().removesuffix("s") in _CURRENCY_WORDS:
        return True
    return not (word[0].isupper() and any(c.islower() for c in word)
                and sum(c.isalpha() for c in word) >= 3)


def _without_mark(line):
    """A line under the name without its bullet mark, if it has one. A dash that may be a minus
    sign is not one (``_dash_stays``)."""
    line = line.strip()
    while line.startswith("-") and not _dash_stays(line):
        line = line[1:].lstrip()
    return line if _dash_stays(line) else _CONTACT_MARK.sub("", line, count=1)


def _collapse(line):
    line = _UNSUPPORTED.sub(" ", line)
    line = re.sub(r"&", "and", line)
    return re.sub(r"\s+", " ", line).strip()


def _without_signs(line):
    # The line with every < > ~ as a space. It decides what kind of line this is (a section word,
    # a page marker); _clean decides what the page shows.
    return _collapse(_SIGNS.sub(" ", line))


def _builds(text):
    # build's own check of one page line, so this cannot drift from what the parser refuses. It
    # reads a marker such as "- " or "Contact: " the way the page will.
    try:
        build._source_line(0, text)
    except build.BuildError:
        return False
    return True


def _refused_anyway(plain):
    # Checked twice because the page may write this text behind a marker. Bare, "Contact: +1" is
    # read as a contact line and refused; as the bullet "- Contact: +1" build takes it.
    return not _builds(plain) and not _builds("- " + plain)


def _normalise(line):
    """(the text of one line with & read as "and" and "_" as a space, the < or > lost from its
    start or None). v1 holds this text unless _keep can put the & and _ back."""
    kept = _collapse(line)
    plain = _without_signs(line)
    hides_marker = plain.startswith(_PAGE_MARKERS) and not kept.startswith(_PAGE_MARKERS)
    # A line of signs only stays empty, so it makes no bullet and takes no wrapped line.
    may_keep = plain and not hides_marker and not _OPENS_WITH_BRACKET.match(kept)
    if may_keep and (_builds(kept) or _refused_anyway(plain)):
        return kept, None
    opening = _OPENING_BRACKET.match(kept)
    if opening and not _CLOSED_TAG.match(kept, opening.start(1)):
        return plain, opening.group(1)
    return plain, None


def _keep(raw, plain):
    """``plain`` (_normalise's text of ``raw``) with raw's & and _ as written, where build takes
    that line; else ``plain`` itself. A candidate may differ from ``plain`` only in & and _, so
    this never adds or drops any other character. It is tried with raw's < > ~ and then without
    them, so a sign the page refuses does not cost the line its "R&D". An empty line stays
    empty."""
    if not plain:
        return plain
    for signs in (raw, _SIGNS.sub(" ", raw)):
        written = re.sub(r"\s+", " ", _OTHER_UNSUPPORTED.sub(" ", signs)).strip()
        # The same line with a "," where each mark was. In "_**Led**_" the spaces left by "**"
        # would hide from build that the underscores are italic marks, and leave "_ Led _".
        marked = re.sub(r"\s+", " ", _OTHER_UNSUPPORTED.sub(",", signs)).strip()
        # A kept "_" must not change what kind of line it is: "_## Notes" stays the heading
        # that ``plain`` makes of it, or a later line can be out of place on the page, and "##"
        # followed by "__" does not become a heading.
        same_kind = written.startswith(_PAGE_MARKERS) == plain.startswith(_PAGE_MARKERS)
        if (_collapse(written) == plain and same_kind
                and _builds(written) and _builds(marked)):
            return written
    return plain


def _clean(line):
    return _keep(line, _normalise(line)[0])


def _page_kind(line):
    """What build reads this page line as, or None where it refuses it."""
    try:
        return build._source_line(0, line).kind
    except build.BuildError:
        return None


def _or_today(marker, spaced, unmarked):
    """``unmarked``, a line's text as typed without its paired marks, unless that changes what
    build reads the page line as, or makes build refuse it, where ``spaced`` (the text with a
    space for each mark) is taken. "`Contact`: led the team" must not become a contact line,
    nor "`1`. Led" a numbered list."""
    # A space left by an opening mark can turn a minus into a bullet.
    if not marker and spaced.startswith("- ") and _dash_stays(unmarked):
        return unmarked
    kind = _page_kind(marker + spaced)
    return unmarked if kind is None or _page_kind(marker + unmarked) == kind else spaced


def _held(marker, said, unmarked):
    """v1's text for a line that is not a bullet. ``said`` is the person's text for it and
    ``unmarked`` the same without paired marks; they are equal when the line has none."""
    return _or_today(marker, _clean(said), _clean(unmarked))


def _item(first, text):
    """The words of the bullet that opens on the résumé line ``first``, from ``text``, which is
    that bullet with or without its paired marks. A line such as "**Acme**, 2020" is read as a
    bullet because of its first "*". With the pair gone, what it opens with is the person's
    text, so only a mark standing alone is taken off it ("**-** x", not "**-5%**")."""
    if text[:1] != first[:1] and not _LONE_BULLET.match(text):
        return text
    return _unbulleted(text)


def _bullet_text(parts):
    """v1's text for the bullet written on the résumé lines ``parts``."""
    first = parts[0]

    def read(lines):
        item = _item(first, lines[0])
        if len(lines) == 1:
            return _clean(item)
        # A wrapped bullet: the & and _ come back from the lines as written, while ``plain``
        # carries on from the bullet's cleaned text, as _normalise reads it.
        plain = _normalise(item)[0]
        for line in lines[1:]:
            plain = _normalise(plain + " " + line)[0]
        return _keep(_item(first, " ".join(lines)), plain)

    # The joined bullet is the line that holds the pairs. Where taking them off line by line
    # gives another text (a pair that closes on a later line), the joined one is read whole.
    unmarked = [_without_pairs(part) for part in parts]
    whole = _without_pairs(" ".join(parts))
    if " ".join(unmarked) != whole:
        unmarked = [whole]
    return _or_today("- ", read(parts), read(unmarked))


def leading_sign_notes(text, name=None, word_headings=()):
    """A note for each résumé line that loses a < or > from its start (after any bullet mark
    or marks such as "**"): v1 drops that sign, so start tells the person what v1 reads and
    which words to add for "less than" or "more than" in a version. ``name`` and
    ``word_headings`` as in _page."""
    notes = []
    for line in _page(text, name, word_headings)[1]:
        sign, read = _lost_sign(line.first)
        if sign is None:
            continue
        # A wrapped bullet is quoted whole, as v1 holds it, not by its first line.
        if line.held.startswith("- "):
            read = line.held[2:]
        words = "less than" if sign == "<" else "more than"
        notes.append('note: a line of your résumé began with "%s", which a page line cannot '
                     'start with, so v1 reads "%s"; if you meant "%s", add those words with '
                     '"track-record version".' % (sign, barred.printed_path(read), words))
    return notes


def contact_label_notes(text, name=None, word_headings=()):
    """At most one note: v1 put "Contact: " before a contact line of the résumé that did not start
    with it (it had no label, or another one such as "Email:"). version --from stops on that line
    until "Contact: " is in the person's own file. ``name`` and ``word_headings`` as in _page."""
    labelled = [line for line in _page(text, name, word_headings)[1]
                if line.mark == "Contact: " and line.held
                and not _CONTACT_LABEL.match(_without_mark(_without_pairs(line.first)))]
    if not labelled:
        return []
    # The signed wording (card W144, item 5, 2026-12-25). version --from takes a page, not the
    # plain text v1 was made from, so the note gives the way to a page to edit and load back.
    return ['note: v1 has "Contact: " before a contact line of your résumé. version --from takes '
            'a résumé only in the page format (docs/guides/build.md), so edit a page written out '
            'from v1: track-record drafts extract APP/resume.md v1 --out FILE, then run: '
            'track-record version APP resume --from FILE --change "contact line"']


def _lost_sign(line):
    """(the < or > that v1 drops from the start of this résumé line, what v1 reads of the line),
    with None for the sign when there is nothing to note."""
    line = _whole_figures(_typed(line))
    unmarked = _without_pairs(line)
    if _BULLET.match(line):
        unmarked = _item(line, unmarked)
    sign, read = _normalise(unmarked)[1], _clean(unmarked)
    return (sign if read else None), read


def _inside(pair):
    return pair.group(2) or pair.group(3)


def _without_pairs(line):
    # Repeated, so that "***x***" and "**_x_**" come apart.
    found = True
    while found:
        line, found = _PAIRED.subn(_inside, line)
    return line


def _takes_from_address(line):
    """Whether _without_pairs takes a "_" or "__" mark out of a run that _ADDRESS matches. It
    walks the same steps, so a pair that shows only once backticks or "**" are off is seen."""
    while _PAIRED.search(line):
        runs = [run.span() for run in re.finditer(r"\S+", line) if _ADDRESS.search(run.group())]
        for pair in _PAIRED.finditer(line):
            if pair.group(1) in ("_", "__") and any(
                    start <= mark < end for start, end in runs
                    for mark in (pair.start(), pair.end() - 1)):
                return True
        line = _PAIRED.sub(_inside, line)
    return False


def change_notes(text, name=None, word_headings=()):
    """start's note for the résumé lines that v1 holds differently from the person's text: each
    is named once, except those that hold the line as typed without its paired marks, which
    are counted unless a "_" or "__" pair came out of a web address or path. Bullet and "#"
    marks, a heading's capitals and final ":", a "Contact:" or "Title:" label, "|" between
    contact details and runs of spaces or tabs are not changes. A no-break space counts as a
    space: Word and PDF text is full of them, and a listed line would look the same as the
    person's. ``name`` and ``word_headings`` as in _page; a line 1 that is the name, capitals
    aside, is listed as the name v1 holds, since the name is not the person's line as typed."""
    listed, counted = [], 0
    for line in _page(text, name, word_headings)[1]:
        held = line.held[len(line.mark):]

        def reads_as(said):
            said, stored = re.sub(r"\s+", " ", said).strip(), held
            if line.mark == "## ":
                said, stored = (part.rstrip(": ").casefold() for part in (said, stored))
            return said == stored

        if reads_as(line.strip(line.raw)):
            continue
        plain = line.strip(_without_pairs(line.raw))
        # Only the leading sign is gone, and leading_sign_notes has already said so.
        if _lost_sign(line.first)[0] and reads_as(re.sub(r"\A[<>]+", "", plain)):
            continue
        # A line with nothing left is never counted: "***" looks like a pair around "*".
        if line.held and reads_as(plain) and not _takes_from_address(line.raw):
            counted += 1
        elif line.held:
            # "- " is the only marker taken off the quote: the rest is what v1 holds.
            quoted = line.held[2:] if line.held.startswith("- ") else line.held
            listed.append('  v1 reads "%s"' % barred.printed_path(quoted))
        else:
            listed.append('  nothing is left of "%s"' % barred.printed_path(line.raw))
    lines = "1 %sline" if counted == 1 else "%d %%slines" % counted
    if listed:
        more = ["  and %s lost only bold, italic or code marks." % (lines % "more ")]
        return ['note: a page line cannot hold some characters, so v1 changed these lines of '
                'your résumé; if the meaning changed, correct them with "track-record version":'
                ] + listed + (more if counted else [])
    if counted:
        return ["note: %s of your résumé lost only bold, italic or code marks." % (lines % "")]
    return []


def _struck_note(words):
    return ('note: v1 cannot show struck-through text, so "%s" is now ordinary text in your '
            'résumé; if you meant it gone, remove it with "track-record version".'
            % barred.printed_path(words))


def struck_notes(text, name=None, word_headings=()):
    """A note for each struck-through span of a résumé line that v1 holds without its "~~": the
    words stay, so the person has to hear that they now read as live text. ``name`` and
    ``word_headings`` as in _page."""
    return [_struck_note(struck)
            for line in _page(text, name, word_headings)[1]
            if line.held and "~~" not in line.held
            for struck in _STRUCK.findall(line.raw)]


def unread_word_notes(parts):
    """start's note for a Word résumé whose ``parts`` (docx_text.unread_parts) hold words that v1
    does not have: none for no part. The owner signed the wording on 2026-12-25 (ticket
    DEV-20261224-41); the parts are named as the note lists them."""
    if not parts:
        return []
    named = parts[0]
    if len(parts) == 2:
        named = "%s and %s" % tuple(parts)
    elif len(parts) > 2:
        named = "%s and %s" % (", ".join(parts[:-1]), parts[-1])
    return ['note: start does not read the %s of a Word file, so v1 does not hold the words '
            'there. To add any you need, edit a page written out from v1: track-record drafts '
            'extract APP/resume.md v1 --out FILE, then run: track-record version APP resume '
            '--from FILE --change "words start did not read"' % named]


# The contact line v1 holds when no line under the name, or under its title line, is a contact
# line under the contact rule, nor the person's own "Contact:" line (_own_contact)
# (docs/decisions/2026-12-15-a-plain-letter-needs-a-contact-line.md).
CONTACT_PLACEHOLDER = build.CONTACT_PLACEHOLDER

# Stands in for a title line's "|" while the line is cleaned: the cleaning reads "|" as a mark
# to drop, and build takes it in a title line. It is a Unicode noncharacter, which no text is
# meant to hold. Revisit if the cleaning learns which marks each kind of line takes.
_BAR = "\ufdd0"


def _title_text(line):
    """``line``, which starts "Title:", with one space after the label and its bars stood in
    for."""
    return "Title: " + line[len("Title:"):].strip().replace("|", _BAR)


def _title_line(line):
    """v1's title line for ``line``, the résumé line directly after the name, or None where it
    is not one: it must start "Title:" once its paired marks are off, and build must take the
    cleaned line. The whole line is cleaned, not the words alone, so that a "<" which opens the
    words is not read as opening a line. Code marks round the label make it a word the person
    quotes, not a label."""
    unmarked = _without_pairs(line)
    if "`" in line.partition(":")[0] or not unmarked.startswith("Title:"):
        return None
    said = line if line.startswith("Title:") else unmarked
    held = _held("", _title_text(said), _title_text(unmarked)).replace(_BAR, "|")
    return held if _page_kind(held) == "title" else None


# Stands in for a code mark while a source line's paired marks come off, so that only the bold and
# italic ones do (approve.md section 3). Another noncharacter, as _BAR.
_TICK = "\ufdd1"


def source_holds_title(prepared, path, data=None):
    """Whether a line of the source at ``path`` is a title line for the prepared sentence
    ``prepared``: with its paired bold and italic marks off it starts "Title:", and what follows,
    prepared, is exactly ``prepared`` (docs/specs/approve.md section 3). The line is read from
    the text the quote check reads (``data`` as quote_check takes it), without the space round it,
    as start reads a résumé line. approve and start's offer both ask here, so that they cannot
    disagree. A source that cannot be read holds none."""
    text = quote_check._source_text(path, data)[0]
    if text is None:
        return False
    for line in claims._LINE_BREAK.split(text):
        # A pair is only taken off at word edges, so none can put "Title" together: skipping
        # every other line keeps the pattern off most of a long source.
        if "Title" not in line:
            continue
        bare = _without_pairs(line.replace("`", _TICK)).replace(_TICK, "`").strip()
        if bare.startswith("Title:") and claims.prepare(bare[len("Title:"):]) == prepared:
            return True
    return False


def _title_said(line):
    return line[len("Title:"):] if line.startswith("Title:") else line


def _after_title(lines, at):
    """``at``, or the next index when the page line at ``at``, directly under the name, is the
    title line."""
    if at < len(lines) and lines[at].startswith("Title: "):
        return at + 1
    return at


def _untitled_title(text, name=None, word_headings=()):
    """For a résumé with one line, not labelled "Title:", between the name and the contact
    lines: (the title line that line would make, the contact lines under it, the v1 lines that
    hold them all now). None otherwise, and when v1 already reads the line as a contact line, a
    heading or a bullet. With ``name``, the line under the name is line 1 only when line 1 is
    that name; otherwise this advice is not given (its steps build the page from line 1 as the
    name, so they would not match the page)."""
    own = [line.strip() for line in text.split("\n") if line.strip()]
    if len(own) < 3:
        return None
    if name is not None and not _is_name(own[0], name):
        return None
    under = _typed(own[1])
    if (under.startswith("#") or _without_signs(under).rstrip(":").lower() in _SECTION_WORDS
            or _BULLET.match(_without_pairs(under)) or _title_line(under)
            or is_contact_line(under.lstrip("-")) or _own_contact(under)):
        return None
    page = to_build_markdown("\n".join(
        [own[0], "Title: " + _without_pairs(under)] + own[2:]), name, word_headings).split("\n")
    if not page[1].startswith("Title: "):
        return None
    contacts = []
    for line in page[2:]:
        if not line.startswith("Contact: ") or line == CONTACT_PLACEHOLDER:
            break
        contacts.append(line)
    if not contacts:
        return None
    said = _page(text, name, word_headings)[1]
    # A line v1 joined to the one above has no line of its own, so it is not named twice.
    theirs = own[1:2 + len(contacts)]
    return page[1], contacts, [line.held for line in said[1:1 + len(theirs)] if line.first in theirs]


def _title_advice(found, chosen, app, ident):
    """start's note for _untitled_title's ``found``: the steps that give v1 its title line."""
    title, contacts, held = found
    versions = os.path.join(_command_path(app), "resume.md")
    page = "%s-%s.md" % (os.path.splitext(versions)[0], ident)
    words = title[len("Title: "):]
    out = ["note: your résumé has \"%s\" between your name and your contact details. If it is "
           "your job title, do this:" % barred.printed_path(words),
           "  1. write %s out as a page: %s"
           % (ident, storage.extract_command(versions, ident)),
           "  2. in %s:" % barred.printed_path(page)]
    out.extend("      delete the line: %s" % barred.printed_path(line)
               for line in [CONTACT_PLACEHOLDER] + held)
    out.append("      then put these lines directly under your name:")
    out.extend("        %s" % barred.printed_path(line) for line in [title] + contacts)
    step = 3
    # approve takes a shorter line only as a title line that a file under sources/ holds.
    if len(claims.prepare(words).split()) < 3:
        out.append("  3. save a new plain text file in %s that holds the line: %s"
                   % (barred.printed_path(_command_path(os.path.join(chosen, "sources"))),
                      barred.printed_path(title)))
        step = 4
    out.append("  %d. add the page as a new version: track-record version %s resume --from %s "
               "--change \"job title\"" % (step, shlex.quote(_command_path(app)),
                                            shlex.quote(page)))
    out.append("If it is not your job title, make the same edit with your contact lines "
               "directly under your name and that line below them, and add the page as above.")
    out.append("Either edit also takes out the contact placeholder.")
    return out


def _placeholder_line(path, ident):
    """The line number, from 1, of version ``ident``'s contact placeholder in the versions
    file at ``path``: the line after its name line, or after the title line under that. None
    when that line is not the placeholder."""
    with open(path, "r", encoding="utf-8-sig", newline="") as handle:
        lines = handle.read().replace("\r\n", "\n").split("\n")
    inside = False
    for number, line in enumerate(lines, 1):
        if line.startswith("## "):
            inside = line == "## " + ident
        elif inside and line.startswith("# "):
            at = _after_title(lines, number)
            return at + 1 if lines[at:at + 1] == [CONTACT_PLACEHOLDER] else None
    return None


@dataclass
class _Line:
    """One résumé line and what v1 holds for it, so that start can name what it changed."""

    first: str      # the line as the person wrote it
    raw: str        # the same, or a wrapped bullet's lines joined
    held: str       # v1's line, or "" when nothing is left
    mark: str       # the page marker v1 put in front of the text
    strip: object   # takes off the person's text what is not a change


def _unhashed(line):
    return line.lstrip("#").strip()


def _title_words(heading):
    """``heading`` with a capital on each word typed without any. A word that has a capital is
    kept as typed: changing it would damage "NASA", "DevOps" or "iRobot". For a "#" heading
    that is not one of _OWN_HEADING's; those are kept as written."""
    return re.sub(r"\S+", lambda word: word.group().title() if word.group().islower()
                  else word.group(), heading)


# A "##", "###" or "####" line keeps the person's words, capitals and final ":".
# Known section names use "## " without bars, as the page format requires. Other headings
# keep their level and "|", so a line approved earlier is still that line.
# A single "#" is left to the section rules, since a page
# has one "# " line, the name. Marks a page line cannot hold still come out, as on every line.
# The cost: build takes no "####" line, takes "###" only as a role line with dates, and takes a
# "|" only there and in a "Title:" line, so start says such a v1 needs work and offers no
# approval in one step. TODO(page-format): revisit if build takes more of these lines.
_OWN_HEADING = re.compile(r"\A(#{2,4})\s+")


def _is_bold_job_line(line):
    """Whether ``line`` is a job line the person set in bold, which is no bullet although "*" is
    a bullet mark. It opens with a "**" pair, and is either that pair alone on the line, round
    words that start with a letter or digit (a title or an employer on a line of its own), or it
    holds a year and the text after the pair, spaces aside, starts with one of , | ( : - – — or a
    year ("**Stock Lead**, Example Grocers, 2019 - 2021"; "**Stock Lead** 2019 - 2021"). A count
    is no year, so "**Led** 3 engineers in 2021" is a bullet. Any
    other line that opens with a bold word is read as a bullet, so a sentence that continues
    past the bold word ("**Led** the migration in 2021" and then "and trained the team") joins
    its bullet. The cost: "**Stock Lead** at Example Grocers, 2019" is still a bullet.
    TODO(page-format): revisit if a real résumé shows that line as a job line."""
    pair = _PAIRED.match(line)
    if not pair or pair.group(1) != "**":
        return False
    if pair.end() == len(line):
        return bool(_YEAR.search(line)) or pair.group(2)[:1].isalnum()
    after = line[pair.end():].lstrip(" ")
    # A digit alone is not enough: "**Led** 3 engineers in 2021" has a count after the pair, and
    # a count is no year. TODO(page-format): revisit if a real résumé shows a count as a job line.
    return bool(_YEAR.search(line)) and bool(after) and (
        after[0] in ",|(:-\u2013\u2014" or bool(_YEAR.match(after)))


def _held_with_bars(marker, said, unmarked):
    """_held for a heading or a bold job line: each "|" stays where the person wrote it, stood
    in for while the line is cleaned (_BAR)."""
    return _held(marker, said.replace("|", _BAR),
                 unmarked.replace("|", _BAR)).replace(_BAR, "|")


def _contact_text(line):
    """A contact line's details as v1 reads them, before cleaning."""
    # A contact line that already starts "Contact:" keeps one label, not two.
    line = _HEADING_MARKS.sub("", _CONTACT_LABEL.sub("", _without_mark(line), count=1), count=1)
    return _PIPE.sub(" · ", line).strip(" ·")


def _contact_said(line):
    line = _HEADING_MARKS.sub("", _CONTACT_LABEL.sub("", _without_mark(line), count=1), count=1)
    return re.sub(r"\s*\|\s*", " · ", line).strip(" ·")


def _link_labels(rows):
    """(``rows`` with each Contact: line that holds a link written with its label alone, and
    for each row the line as written if it holds a link, else None). Every rule here reads the
    label, as the claim check does. A link stays with its own row, by position: it is never
    found again by its label, which another line can share."""
    said, written = [], []
    for row in rows:
        link = build.contact_link(row)
        said.append("Contact: " + link.text if link else row)
        written.append(row if link else None)
    return said, written


def _with_link(number, held, written):
    """``held``, v1's page line for résumé line ``number``, with the address of the link that
    line was written with, or unchanged when ``written`` is None. Refuses a line that cannot
    hold the link."""
    if written is None:
        return held
    link = build.contact_link(written)
    marker = "Contact: "
    if held.startswith(marker):
        label = held[len(marker):]
        if label.split() == link.text.split():
            return written
        whole = "%s[%s](%s)" % (marker, label, link.link)
        kept = build.contact_link(whole)
        if kept and kept.link == link.link:
            return whole
    raise ApplicationError(
        "line %d of the résumé holds a link that cannot be kept on that line; write it as a "
        "\"Contact:\" line under your name, or take the link out, then run start again" % number)


def to_build_markdown(text, name=None, word_headings=()):
    """Best-effort Markdown in build's form from a résumé's plain text: the first line is the
    name, a "Title:" line directly after it stays there, contact lines follow, known section
    names become "##" headings and marked lines bullets. Other "##" to "####" headings
    are kept as written (_OWN_HEADING), and a job line set in bold is no bullet
    (_is_bold_job_line).
    Another line in capitals is kept as written, so it needs a yes like any line. Paired
    bold, italic and code marks are taken out; what kind a line is, and whether it joins the
    bullet above, is still read with them in. The result is a first draft for the person and
    their AI app to correct, not a finished page. ``name`` is start's --name and
    ``word_headings`` the lines a Word file holds as headings (see _page)."""
    return _page(text, name, word_headings)[0]


def _heading_contact(line):
    """Whether a line set in a heading style is a contact line: wholly contact items, with an
    email address or a phone number. A Word file often holds the email line in a Heading 2; read
    as a heading, its capitals are changed and the contact placeholder stays. A heading of years,
    or of a town alone, stays a heading."""
    if not line.startswith("#"):
        return False
    said = _HEADING_MARKS.sub("", _without_pairs(line))
    return (is_contact_line(said.lstrip("-")) and not _DATE_SPAN.search(said)
            and bool(re.search(_EMAIL_ITEM, said) or re.search(_PHONE_ITEM, said)))


def _is_name(line, name):
    """Whether the résumé line ``line`` is ``name``, its words as typed, capitals aside."""
    said = " ".join(_without_pairs(line).lstrip("#").split())
    return said.casefold() == " ".join(name.split()).casefold()


# A span of years, as a job line writes it: "2019 - 2021", "Jan 2019 - Mar 2021", "06/2019 to
# present". The phone pattern reads the digits of one as a number ("019 - 2021").
_DATE_SPAN = re.compile(
    r"(?<![0-9])(?:19|20)[0-9]{2}(?:[-./][0-9]{1,2})? ?(?:[-–—]|\bto\b) ?"
    r"(?:(?:[A-Za-z]{3,9}\.? |[0-9]{1,2}[-./])?(?:19|20)[0-9]{2}(?![0-9])|"
    r"(?i:present|current|now)\b)")


def _holds_detail(line):
    """Whether line 1 of a résumé given with --name, which is not that name, holds a contact
    detail, alone or among other words. Such a line is written as a "Contact:" line, and the
    claim check still asks for a yes on it, so the rule is not widened for that check.

    An email address always counts. Without one, a job line (it holds a span of years) never
    does, and a heading does only as a whole contact line or with a phone number: taking either
    as contact details removes a job heading from v1. Known limit: a job line with no span of
    years and no "##", such as "Stock Lead, Austin, TX", is still read as contact."""
    said = " ".join(_without_mark(_without_pairs(line)).split())
    if re.search(_EMAIL_ITEM, said):
        return True
    if _DATE_SPAN.search(said):
        return False
    if _OWN_HEADING.match(line):
        return (is_contact_line(_HEADING_MARKS.sub("", said))
                or bool(re.search(_PHONE_ITEM, said)))
    return bool(re.search(_DETAIL, said))


def _page(text, name=None, word_headings=()):
    """(``to_build_markdown``'s page, a _Line for each résumé line in order). One walk makes
    both, so the notes cannot quote a line the page does not hold.

    ``word_headings`` is _word_heading_lines of a Word résumé. Such a line is written as a "##"
    heading, like any heading that is not the person's own (_OWN_HEADING). Only a Heading 2 or
    deeper, which the text marks "###", keeps its level, and only where the page takes the line
    as a role line.

    ``name`` is what start --name gives: the page's "# " line is that name, and the résumé's
    first line is then read as a line under it. It is dropped only when it is that name; it
    is written as a "Contact:" line when it holds a contact detail; otherwise it is kept as an
    ordinary line. Without ``name`` the first line is the name, as it always was. Nothing else
    about the page depends on it."""
    stripped, written = _link_labels([line.strip() for line in text.split("\n")])
    own = [line for line in stripped if line != ""]
    # (file line number, the line as written if it holds a link) for each line of ``own``.
    links = [(number, link) for number, (line, link) in enumerate(zip(stripped, written), 1)
             if line != ""]
    # v1 is made from ``lines``; a _Line keeps the person's ``own``, so the notes name the line.
    lines = [_whole_figures(_typed(line)) for line in own]
    # The raw lines that follow a blank line: a wrapped bullet's continuation never does.
    after_blank = set()
    count, gap = 0, False
    for line in stripped:
        if line == "":
            gap = True
            continue
        if gap and count:
            after_blank.add(count)
        count, gap = count + 1, False
    out, said = [], []
    if not lines:
        return "", said
    if name is None:
        # What kind each line is comes from the line as written; its text, from the line without
        # its paired marks (_held, _bullet_text).
        first = _held("# ", lines[0].lstrip("#").strip(),
                      _without_pairs(lines[0]).lstrip("#").strip())
        out.append(_with_link(links[0][0], "# " + (first or "Your Name"), links[0][1]))
        said.append(_Line(own[0], own[0], "# " + first if first else "", "# ", _unhashed))
        rest = lines[1:]
    else:
        # The name is the name, whatever line 1 says. A line 1 that is the name and holds no link
        # is dropped, so nothing is lost: the name is on the "# " line. Otherwise line 1 is the
        # first line of the résumé under the name, and the rules below read it as any line.
        first = _held("# ", name, name)
        out.append("# " + (first or "Your Name"))
        if _is_name(lines[0], name) and links[0][1] is None:
            said.append(_Line(own[0], own[0], "# " + first if first else "", "# ", _unhashed))
            rest = lines[1:]
        else:
            rest = lines[:]
    title = _title_line(rest[0]) if rest else None
    if title:
        rest.pop(0)
        out.append(title)
        # The title's own line: line 1 when the name is not dropped, else the line after it.
        said.append(_Line(own[len(said)], own[len(said)], title, "Title: ", _title_said))
    contacts = []
    # A "·" alone is a row of a PDF whose dot found no room beside the detail before it or after
    # it. It holds nothing, and it does not end the contact lines.
    # With ``name``, line 1 (no said entry yet) that holds a contact detail is a contact line:
    # written "Contact: <line>", so the detail is kept under its label, not lost as a body line.
    # A dash is ignored to see whether a line is a contact line; _contact_text keeps it in the
    # text when it may be a minus sign.
    while rest and (is_contact_line(rest[0].lstrip("-"))
                    or _heading_contact(rest[0])
                    or (contacts and rest[0] == chr(0xb7))
                    or (not contacts and _own_contact(rest[0]))
                    or (not said and _holds_detail(rest[0]))):
        line = rest.pop(0)
        unmarked = _contact_text(_without_pairs(line))
        # A label in bold is still the label: without this it could stay, and be said twice.
        hidden = _own_contact(line) and not _CONTACT_LABEL.match(_without_mark(line))
        said_text = unmarked if hidden else _contact_text(line)
        contact = _held("Contact: ", said_text, unmarked)
        number, link = links[len(said)]
        contacts.append(_with_link(number, "Contact: " + contact if contact else "", link))
        said.append(_Line(own[len(said)], own[len(said)],
                          "Contact: " + contact if contact else "", "Contact: ", _contact_said))
    kept = [contact for contact in contacts if contact]
    out.extend(kept)
    if not contacts:
        out.append(CONTACT_PLACEHOLDER)
    offset = len(lines) - len(rest)
    wrapping = False
    bullets = []  # (its index in out, its _Line, the résumé lines it is written on)
    for number, raw in enumerate(rest, offset):
        heading = raw.lstrip("#").strip()
        words = _without_signs(heading).rstrip(":")
        known = words.lower() in _SECTION_WORDS
        if raw.startswith("#") or known:
            wrapping = False
            out.append("")
            unmarked = _without_pairs(raw).lstrip("#").strip()
            level = _OWN_HEADING.match(raw)
            if level and number in word_headings and (
                    level.group(1) != "###" or _page_kind(
                        "### " + _held_with_bars("### ", heading, unmarked)) != "role"):
                level = None
            mark = level.group(1) + " " if level and not known else "## "
            if level:
                hold = _held if known else _held_with_bars
                title = hold(mark, heading, unmarked)
            else:
                # A plain section name is written without signs, so "Experience ~" is that heading.
                if known:
                    heading, unmarked = _SIGNS.sub(" ", heading), _SIGNS.sub(" ", unmarked)
                title = _held(mark, heading, unmarked).rstrip(":")
                title = title.title() if known else _title_words(title)
            out.append(mark + title)
            said.append(_Line(own[number], own[number], mark + title if title else "", mark,
                              _unhashed))
            continue
        if wrapping and number not in after_blank and raw[:1].islower():
            # A wrapped bullet: the next line, with no blank line between, starts in lower
            # case. It joins the bullet with one space (new text only; a stored version
            # is never rewritten).
            said[-1].raw += " " + own[number]
            bullets[-1][2].append(raw)
            continue
        wrapping = False
        bold_job = _is_bold_job_line(raw)
        if _BULLET.match(raw) and not bold_job and not _dash_stays(raw):
            item = _bullet_text([raw])
            said.append(_Line(own[number], own[number], "- " + item if item else "", "- ",
                              functools.partial(_item, raw)))
            if item:
                bullets.append((len(out), said[-1], [raw]))
                out.append("- " + item)
                wrapping = True
            continue
        out.append("")
        hold = _held_with_bars if bold_job else _held
        out.append(hold("", raw, _without_pairs(raw)))
        said.append(_Line(own[number], own[number], out[-1], "", str))
        out[-1] = _with_link(links[number][0], out[-1], links[number][1])
        # A dash kept because it may be a minus sign: the line is text, not a bullet, and a
        # wrapped line still joins it. Not a line with a link, which the join would rewrite.
        if _dash_stays(raw) and not bold_job and out[-1] and links[number][1] is None:
            bullets.append((len(out) - 1, said[-1], [raw]))
            wrapping = True
    # A wrapped bullet's text is made once, from all its lines together.
    for index, line, parts in bullets:
        if len(parts) > 1:
            out[index] = line.held = line.mark + _bullet_text(parts)
    # A "## Experience" is added when the page has no "## " line, or a "### " role line comes before
    # its first one: build refuses a role line with no section above it. A page whose role lines
    # all have a "## " line above them gets nothing new.
    sections = [number for number, line in enumerate(out) if line.startswith("## ")]
    roles = [number for number, line in enumerate(out) if line.startswith("### ")]
    if not sections or (roles and roles[0] < sections[0]):
        # Move the person's own Experience heading intact. Never move it past another
        # section, which would put that section's roles under the wrong heading.
        experience = "## Experience"
        if sections and re.fullmatch(r"## [\W_]*experience[\W_]*", out[sections[0]], re.I):
            experience = out[sections[0]]
            del out[sections[0] - 1:sections[0] + 1]
        # Under the name, the title line if any, and the contact lines or the placeholder.
        at = (2 if title else 1) + (len(kept) or 1)
        out.insert(at, "")
        out.insert(at + 1, experience)
    text = "\n".join(out)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip() + "\n", said


# ------------------------------------------------------------------ the record folder

def default_folder(environ, stop_if_missing=True):
    """The record folder: the configured one, else my-record in the downloaded folder (which
    git ignores there), else my-record in the current folder. A configured folder that is not
    there raises SavedFolderMissing, unless ``stop_if_missing`` is false."""
    try:
        defaults = config.load_defaults(environ)
    except config.NewerFolder as exc:
        raise storage.NewerLayoutError(exc.reason)
    except config.MissingFolder as exc:
        # Going on in my-record would split the person's applications in two, and start would
        # then save that folder over theirs (storage spec, revision 19).
        if stop_if_missing:
            raise SavedFolderMissing(exc.folder)
        defaults = None
    except config.ConfigError:
        defaults = None
    if defaults is not None:
        return defaults.folder, True
    home = Path(__file__).resolve().parents[2]
    if (home / "track-record").is_file():
        chosen = str(home / "my-record")
    else:
        chosen = os.path.abspath("my-record")
    # No config names this folder, so nothing has asked about its layout yet; it may also be
    # a folder that is not there, inside a newer record folder.
    storage.refuse_newer_holding(chosen)
    return chosen, False


# The line of README.md that names the layout. upgrade changes it only where it is as the
# program wrote it, so a line the person has edited stays theirs.
_LAYOUT_LINE = "- `layout.txt`: which layout this folder follows (layout %d)."


def _with_layout_told(data):
    """The bytes of a README.md with that line changed from layout 1 to the current layout, or
    None when the line is not there unchanged. Every other byte stays, its line end too."""
    old = (_LAYOUT_LINE % 1).encode("utf-8")
    lines = data.splitlines(keepends=True)
    for index, line in enumerate(lines):
        if line.rstrip(b"\r\n") == old:
            new = (_LAYOUT_LINE % storage.LAYOUT_VERSION).encode("utf-8")
            lines[index] = new + line[len(old):]
            return b"".join(lines)
    return None


# What the two columns of revision 10 hold, in a new README.md and at the end of one upgraded.
_STATEMENT_GUIDE = {
    "own-statement": "your own words: or confirmed wording:, then the words a line rests on; "
                     "blank if none",
    "statement-file": "the file under sources/answers/ that holds those words"}


def _with_columns_told(data):
    """The bytes of a README.md with what the two columns hold added to its end, once; None when
    it says so already. Every byte there stays."""
    missing = [line for line in ("- `%s`: %s" % item for item in _STATEMENT_GUIDE.items())
               if line.encode("utf-8") not in data]
    if not missing:
        return None
    added = "\n## Columns added to record/claims.csv\n\n%s\n" % "\n".join(missing)
    return data + (b"" if data.endswith(b"\n") else b"\n") + added.encode("utf-8")


def _readme(version=storage.LAYOUT_VERSION):
    lines = ["# Your record folder", "",
             "This folder holds everything track-record keeps for you. It is yours: nothing in "
             "it is sent anywhere by track-record. Your AI app sends what it reads to its "
             "model provider.", "",
             _LAYOUT_LINE % version,
             "- `sources/`: your original material, kept exactly as you gave it. Answers you "
             "give to questions are saved here too, dated, before they are used, and so, under "
             "`sources/answers/`, is wording drafted for you that you confirmed is true.",
             "- `record/`: your tables, as CSV files that a spreadsheet opens. The columns are "
             "below.",
             "- `record/roles.txt`, written by `start` and `setup`: names your tables for the "
             "`roles` and `claims --placement` commands.",
             "- `applications/<date>-<company>-<role>/`: one folder for each job posting. "
             "`posting.md` is the posting as saved, `research.md` what was found about the "
             "employer (context, never credited to you), `requirement-map.md` what the posting "
             "asks and your best evidence, `connections.md` people who might introduce you, "
             "`resume.md` and `letter.md` every version of each document, `tests/` each "
             "reader test, and `final/` the files you were given to send. A file in `final/` "
             "is never changed; a later change makes a new version with a new name.",
             "", "## The columns", ""]
    guide = {
        "jobs.csv": ("A job you held.", {
            "id": "a short name you choose, such as j1", "employer": "who employed you",
            "title": "your job title", "start": "YYYY or YYYY-MM", "end": "YYYY, YYYY-MM or "
            "present", "note": "anything else"}),
        "sources.csv": ("A file or account that backs a fact.", {
            "id": "a short name, such as s1", "path": "the file under sources/, or empty for "
            "something said", "maker": "who wrote or said it", "source-date": "when it was "
            "written: YYYY, YYYY-MM, YYYY-MM-DD, or unknown", "kind": "resume, review, "
            "answer, testimony and the like", "note": "how the date was worked out"}),
        "facts.csv": ("One fact about your work, backed by sources.", {
            "id": "a short name, such as f1", "job": "the jobs.csv id", "statement": "the "
            "fact in plain words", "fact-date": "when it happened", "cites": "source ids, "
            "separated by spaces", "grade": "how strong the backing is", "recorded-date":
            "when it was written down", "confirmed": "yes once you have said it is right",
            "note": "anything else",
            "corrects": "the id of the fact this row corrects, blank if none",
            "quote": "the words in a cited file, when record --ingest filed the row"}),
        "claims.csv": ("A sentence that may go on a page, and whether you approved it.", {
            "status": "proposed, approved or refused", "sentence": "the sentence as it will "
            "appear", "source": "the file under sources/ that backs it", "quote": "the words "
            "in that file that back it", "note": "anything else",
            "id": "a stable name assigned by approve, such as c1",
            "facts": "the fact ids you enter, separated by spaces, blank if none",
            **_STATEMENT_GUIDE}),
        "approvals.csv": ("Each yes or no to a claim, in order. Only add, never change.", {
            "date": "the day", "decision": "approved, refused or withdrawn", "key": "a "
            "fingerprint of the sentence, source and quote", "shown": "a fingerprint of the "
            "list you were shown"}),
        "terms.csv": ("Words a posting may use for one skill, for the keyword scan.", {
            "family": "the skill's name", "pattern": "the words to look for", "note": "why"}),
    }
    for name, columns in TABLE_COLUMNS.items():
        what, explained = guide[name]
        lines.append("### record/%s" % name)
        lines.append("")
        lines.append(what)
        lines.append("")
        for column in columns:
            lines.append("- `%s`: %s" % (column, explained.get(column, "")))
        lines.append("")
    lines += ["## Opening the tables in a spreadsheet", "",
              "The CSV files are UTF-8 with a mark at the start, so accented names show "
              "correctly in Excel. A cell that starts with =, +, - or @ is saved with one "
              "apostrophe in front, so a spreadsheet does not run it as a formula; "
              "track-record takes the apostrophe off when it reads the cell. A spreadsheet may "
              "change a date such as 2026-03-02 into its own form when it saves the file, so "
              "prefer adding rows through your AI app or a text editor, or check the dates "
              "after saving. This was not tried in Excel.", ""]
    return "\n".join(lines)


def _command_path(path):
    """A folder as a command line should name it: relative to the current folder when it is
    inside it, otherwise in full, never as a chain of ../ steps."""
    full = os.path.abspath(path)
    try:
        # Both sides resolved, so a temporary folder reached through a link (/var is
        # /private/var on macOS) still reads as inside the current folder.
        relative = os.path.relpath(os.path.realpath(full), os.path.realpath(os.getcwd()))
    except ValueError:  # another drive on Windows
        return full
    if relative == os.pardir or relative.startswith(os.pardir + os.sep):
        return full
    return relative


def _check_inside(path, record):
    """Refuse a folder of the record that leads, through a link, to a place outside it."""
    if not write_guard.inside(os.path.realpath(path), record):
        raise ApplicationError(
            "%s is a link that leads outside the record folder %s, so nothing is written "
            "there. Make it a plain folder inside the record folder, then try again"
            % (path, record))


# The files an earlier record folder kept at its top, which upgrade copies into record/.
EARLIER_FILES = (storage.LEGACY_CLAIMS, storage.LEGACY_APPROVALS, "terms.tsv")


def earlier_folder(folder):
    """Whether ``folder`` is a record folder from an earlier version: it has no layout.txt and
    holds one of the files such a folder kept at its top (claims-list.txt, approvals.tsv,
    terms.tsv). A folder that holds none of them is not one, whatever else is in it: the
    folders setup made before (postings/, drafts/, plans/), a sources/ the person linked in,
    a .DS_Store or the person's own files. Nothing in it needs upgrading, so the layout is
    made beside what is there and nothing there is moved."""
    if not os.path.isdir(folder) or storage.layout_version(folder) is not None:
        return False
    return any(os.path.lexists(os.path.join(folder, name)) for name in EARLIER_FILES)


def _at(folder, name):
    return os.path.join(folder, *name.split("/"))


def _earlier_if_told(folder):
    """``earlier_folder``, and False for a layout.txt that cannot be read: what reads it next
    says why."""
    try:
        return earlier_folder(folder)
    except storage.StorageError:
        return False


def dead_link_line(folder, command):
    """The signed line for the first link that leads nowhere among the folders and files
    ``start`` and ``setup`` look at, or None (storage spec 7.2). Writes nothing, and is asked
    before either writes anything. A folder link that leads outside the record folder keeps its
    own refusal (ApplicationError), except on an earlier record folder."""
    for part in linked.FOLDERS:
        path = os.path.join(folder, part)
        if not os.path.islink(path):
            continue
        if (not write_guard.inside(os.path.realpath(path), folder)
                and not _earlier_if_told(folder)):
            _check_inside(path, folder)
        if linked.leads_nowhere(path):
            return linked.said("3" if command == "start" else "4", path)
    for name in linked.FILES:
        path = _at(folder, name)
        if linked.leads_nowhere(path):
            if name == "record/sources.csv":
                number = "6" if command == "start" else "2a"
            else:
                number = "1" if command == "start" else "2"
            return linked.said(number, path)
    return None


def _refuse(number, path):
    """Stop with signed line ``number``; the command line prints the "Stopped: " itself."""
    raise ApplicationError(linked.said(number, path, start="Stopped: "))


def _refuse_dead_links_before_upgrade(folder):
    """On a folder whose layout.txt is missing or leads nowhere, stop before the first write
    at a link that leads nowhere (storage spec 7.2). record/claims.csv and README.md are
    looked at by ``_refuse_linked_files`` before this."""
    for part in linked.FOLDERS:
        path = os.path.join(folder, part)
        if part == "record":
            _check_inside(path, folder)
        if linked.leads_nowhere(path):
            _refuse("14c", path)
    for name in EARLIER_FILES:
        path = os.path.join(folder, name)
        if linked.no_file(path):
            _refuse("14b", path)
    path = os.path.join(folder, storage.LAYOUT_FILE)
    if linked.leads_nowhere(path):
        _refuse("14", path)
    for name, old in (("jobs.csv", None), ("sources.csv", None), ("facts.csv", None),
                      ("approvals.csv", storage.LEGACY_APPROVALS), ("terms.csv", "terms.tsv")):
        if old and os.path.isfile(os.path.join(folder, old)):
            continue  # upgrade's own refusal says to move the link out
        path = os.path.join(folder, "record", name)
        if linked.leads_nowhere(path):
            _refuse("14d" if name == "sources.csv" else "14a", path)


# The declaration ``roles`` and ``claims --placement`` read. It names the layout's own tables and
# holds nothing from the person's files.
DECLARATION_TEXT = (
    "# Made by track-record. It names your tables for roles and claims --placement and says "
    "nothing about you.\n"
    "# To treat a heading as naming no job, add a line \"neutral-headings:\" and, indented under "
    "it, one heading per line.\n"
    "label: record\n"
    "claims: claims.csv\n"
    "facts: facts.csv\n"
    "jobs: jobs.csv\n")


def ensure_folder(folder, environ, full_paths=False):
    """Make the record folder with the layout, or check an existing one. Returns lines to
    print. An earlier record folder is left as it is. ``full_paths`` prints the declaration's
    path as ``folder`` gives it, as ``setup`` writes its other paths."""
    verdict = record_folder.decide(os.path.abspath(folder))
    refused = record_folder.refusal(verdict)
    if refused is not None:
        raise ApplicationError(refused[1].split(": ", 1)[-1])
    said = []
    exists = os.path.isdir(folder) and os.listdir(folder)
    version = storage.layout_version(folder) if exists else None
    if earlier_folder(folder):
        raise ApplicationError(
            "%s is a record folder from an earlier version of track-record. Nothing in it is "
            "moved without your yes: run \"track-record upgrade --folder %s\" to see what "
            "would change." % (folder, folder))
    for part in ("sources", "record", "applications"):
        if os.path.lexists(os.path.join(folder, part)):
            _check_inside(os.path.join(folder, part), folder)
    for part in ("sources", "record", "applications"):
        os.makedirs(os.path.join(folder, part), exist_ok=True)
    if version is None and _create(os.path.join(folder, storage.LAYOUT_FILE),
                                   storage.LAYOUT_TEXT.encode("utf-8")):
        said.append("made your record folder: %s" % folder)
    readme = os.path.join(folder, "README.md")
    if not os.path.exists(readme):
        _create(readme, _readme(version or storage.LAYOUT_VERSION).encode("utf-8"))
    for name, columns in TABLE_COLUMNS.items():
        _create_table(os.path.join(folder, "record", name), columns)
    declaration = os.path.join(folder, "record", "roles.txt")
    if not os.path.lexists(declaration):
        storage.write_new_or_replace(declaration, DECLARATION_TEXT.encode("utf-8"),
                                     new_only=True)
        said.append("made the file that roles and claims --placement read: %s"
                    % barred.printed_path(declaration if full_paths
                                         else _command_path(declaration)))
    for part in ("", "record", "sources"):
        said.extend(storage.check_folder(os.path.join(folder, part)))
    return said


def _layout_will_make(folder):
    """The real paths of the files ``ensure_folder`` is about to make. Under a sources/ folder
    that links into the record folder, one of them can take the name the résumé would be kept
    under before it is kept."""
    names = [storage.LAYOUT_FILE, "README.md", os.path.join("record", "roles.txt")]
    names += [os.path.join("record", name) for name in TABLE_COLUMNS]
    paths = [os.path.join(folder, name) for name in names]
    return set(os.path.realpath(path) for path in paths if not os.path.lexists(path))


def _kept_name(folder, name, data, coming=frozenset()):
    """(relative path, not there yet) under sources/ for bytes of this name: an identical file
    is reused, and a different file of the same name gives a suffix (-2, -3 and so on).
    A name whose real path is in ``coming`` is taken. Writes nothing."""
    stem, extension = os.path.splitext(name)
    number = 1
    while True:
        candidate = name if number == 1 else "%s-%d%s" % (stem, number, extension)
        target = os.path.join(folder, "sources", candidate)
        if os.path.realpath(target) in coming:
            number += 1
            continue
        if not os.path.lexists(target):
            return os.path.join("sources", candidate), True
        if not os.path.islink(target) and os.path.isfile(target):
            with open(target, "rb") as handle:
                if handle.read() == data:
                    return os.path.join("sources", candidate), False
        number += 1


def _keep_source(folder, name, data):
    """Save bytes under sources/ and return the relative path, and whether it was saved now."""
    relative, new = _kept_name(folder, name, data)
    if new:
        storage.write_new_or_replace(os.path.join(folder, relative), data, new_only=True)
    return relative, new


def _refuse_folder_at(path):
    """Stop, before anything is saved, at a folder where a table belongs."""
    if os.path.isdir(path):
        raise ApplicationError(NOT_A_FILE % barred.printed_path(path))


def _create(path, data):
    """Write a file found missing, never over one that is there by now: another command, or the
    person, can make it in between. True when this call wrote it."""
    try:
        storage.write_new_or_replace(path, data, new_only=True)
    except storage.StorageError:
        if not os.path.lexists(path):
            raise
        return False
    return True


def _create_table(path, columns):
    """A missing table with its header row only, never over a file that is there by now."""
    if not os.path.exists(path):
        _create(path, tables.data(list(columns), []))


def _refuse_folder_at_a_table(folder):
    """Stop, before start writes anything, at a folder, or a link to one, where a table
    belongs: a table is made only where nothing is, so the folder would be passed over.
    record/sources.csv is ``_refuse_linked_source_list``'s, as a link there has a line of its
    own. An earlier record folder keeps its own message."""
    if earlier_folder(folder):
        return
    for name in TABLE_COLUMNS:
        if name != "sources.csv":
            _refuse_folder_at(os.path.join(folder, "record", name))


def _refuse_linked_source_list(folder, resume, resume_data, resume_text):
    """Stop, before start writes anything, when a folder sits at record/sources.csv, or it
    is a link and this run would add a row to it, or it leads to no file. A list that already names what this run
    keeps is not written. An earlier record folder keeps its own message."""
    path = os.path.join(folder, "record", "sources.csv")
    if earlier_folder(folder):
        return
    if not os.path.islink(path):
        _refuse_folder_at(path)
        return
    if not os.path.isfile(path):
        _refuse("6", path)
    if _adds_a_source_row(folder, path, resume, resume_data, resume_text):
        _refuse("5", path)


def _adds_a_source_row(folder, path, resume, resume_data, resume_text):
    """Whether this run of start would add a row to the source list at ``path``: a file it
    keeps is not named there yet. Writes nothing."""
    header, rows = tables.read(path)
    # The column the row is added by: the last of that name (_add_source_row_locked).
    at = dict((column, index) for index, column in enumerate(header))
    listed = set()
    if "path" in at:
        listed = set(row[at["path"]] for row in rows)
    coming = _layout_will_make(folder)
    kept, _new = _kept_name(folder, os.path.basename(resume), resume_data, coming)
    wanted = [kept]
    if os.path.splitext(resume)[1].lower() == ".docx":
        extract = os.path.splitext(os.path.basename(kept))[0] + "-text.txt"
        wanted.append(_kept_name(folder, extract, resume_text.encode("utf-8"), coming)[0])
    return any(one.replace(os.sep, "/") not in listed for one in wanted)


def _refuse_read_only_source_list(folder, resume, resume_data, resume_text):
    """Stop, before start writes anything, when record/sources.csv is read only and this run
    would add a row to it. A list that already names what this run keeps does not stop it. An
    earlier record folder keeps its own message."""
    path = os.path.join(folder, "record", "sources.csv")
    storage.refuse_read_only(path, lambda: not earlier_folder(folder) and _adds_a_source_row(
        folder, path, resume, resume_data, resume_text))


def _add_source_row(folder, relative, maker, kind,
                    note="date not given; added by track-record start"):
    path = os.path.join(folder, "record", "sources.csv")
    with storage.locked(os.path.dirname(path)):
        return _add_source_row_locked(path, relative, maker, kind, note)


def _add_source_row_locked(path, relative, maker, kind, note):
    header, rows = tables.read(path)
    at = dict((column, index) for index, column in enumerate(header))
    for row in rows:
        if "path" in at and row[at["path"]] == relative.replace(os.sep, "/"):
            return row[at["id"]] if "id" in at else ""
    if os.path.islink(path):
        _refuse("5", path)
    ident = "s%d" % (len(rows) + 1)
    values = {"id": ident, "path": relative.replace(os.sep, "/"), "maker": maker,
              "source-date": "unknown", "kind": kind,
              "note": note}
    storage.append_text(path, tables.row_text([values.get(column, "") for column in header]))
    return ident


# ------------------------------------------------------------------ the posting

def _posting_meta(text):
    """The header ``start`` wrote above the posting: its lines up to the ``---`` line. The
    posting's own text after that line is never read as the header."""
    meta = {}
    for line in text.split("\n")[:12]:
        if line.rstrip("\r") == "---":
            break
        match = re.match(r"(Company|Role|Saved|Source file|URL|Address): (.*)\Z", line)
        if match:
            meta[match.group(1).lower()] = match.group(2).strip()
    return meta


# One capitalised word of a company's name, and one of a job title, for _HIRING_SENTENCE. A
# wrong guess is saved in the folder's name and the posting's header, so these take less rather
# than more: a name written any other way is not read, and start asks for --company.
_NAME_WORD = r"(?:(?:Inc|Co|Corp|Ltd)\.|[A-Z0-9À-ÖØ-Þ](?:[\w&+'’\-]|\.(?=\w))*)"
_TITLE_WORD = r"(?:(?:Sr|Jr)\.|[A-Z0-9À-ÖØ-Þ][\w&/+'’\-]*)"
# A posting that opens in prose: "Quillmark Foods is hiring an Inventory Analyst". The title
# must stop at the line's end, at punctuation or at a word that plainly starts the rest of the
# sentence, so that "a Senior analyst" is not read as "Senior". The two look-behinds keep "Sr."
# from being read as a title of "Sr". An opening such as "We" or "Our" names no company.
# A stop word followed by a capitalised word ("Software Engineer in Test") is part of the title,
# so the sentence is not read at all and start asks for the role. A stop word followed by a
# lower-case word ("in our Portland office") is read as the end of the title, as before. The
# cost: "a Buyer at Example Grocers" is not read either, since "at" is followed by a capital.
_HIRING_SENTENCE = re.compile(
    r"(?!(?:Our|We|This|It|Now|Who|Your|My|Their|Everyone|Someone)\b)"
    r"(?P<company>%(name)s(?: (?:(?:and|of|&) )?%(name)s){0,5}) is hiring an? "
    r"(?P<role>%(title)s(?: (?:(?:and|of|&) )?%(title)s){0,7})(?<!\bSr)(?<!\bJr)"
    r"(?!\s+(?:to|for|in|at|who|with|on|based)\s+[A-ZÀ-ÖØ-Þ])"
    r"(?=\s*(?:\Z|\.(?=\s|\Z)|[,;:!?(|–—]|-\s)|\s+(?:to|for|in|at|who|with|on|based)\b)"
    % {"name": _NAME_WORD, "title": _TITLE_WORD})


def guess_role_and_company(text):
    """(role, company) guessed from a posting's first lines; either may be empty."""
    lines = [line.strip().lstrip("#").strip() for line in text.split("\n") if line.strip()]
    role = company = ""
    for line in lines[:15]:
        match = re.match(r"(?:company|employer|organi[sz]ation)\s*:\s*(.+)", line, re.I)
        if match and not company:
            company = match.group(1).strip()
        match = re.match(r"(?:job title|title|role|position)\s*:\s*(.+)", line, re.I)
        if match and not role:
            role = match.group(1).strip()
    # Before the whole-first-line guess below, which would take the sentence as the title. It
    # is read at any length, and a labelled line above still wins.
    hiring = _HIRING_SENTENCE.match(lines[0]) if lines else None
    if hiring:
        role = role or hiring.group("role")
        company = company or hiring.group("company")
    if lines and not role and len(lines[0]) <= 80:
        role = re.split(r"\s+(?:at|@|-|–|\|)\s+", lines[0])[0].strip()
        match = re.search(r"\s(?:at|@)\s+(.+)\Z", lines[0])
        if match and not company:
            company = match.group(1).strip()
    return role, company


_DUTY_HEADING = re.compile(r"(?:key |main |core |your |the )?(?:responsibilit(?:y|ies)|duties|"
                           r"what you(?:'ll| will) do|day[- ]to[- ]day|the role|about the role|"
                           r"in this role)\s*:?\Z", re.I)
_PLAIN_CAP = 20


def _plain_duty_lines(text, notices, cap):
    """The plain duty lines of a posting that has no bulleted line, at most ``cap`` (all of them
    when it is None), in file order: the lines under its duties heading up to the next heading,
    or, with no such heading, the lines after its first line, leaving out its "Label: value"
    header lines. A heading is a line ending in a colon. A line skipped as an eligibility notice
    is added to ``notices``."""
    lines = [line.strip() for line in text.split("\n") if line.strip()]
    start = None
    for number, line in enumerate(lines):
        if _DUTY_HEADING.match(line):
            start = number + 1
            break
    found = []
    for line in (lines[start:] if start is not None else lines[1:]):
        if line.endswith(":"):
            if start is not None:
                break
            continue
        if start is None and re.match(r"[A-Za-z][A-Za-z ]{0,24}:\s", line):
            continue
        if _ELIGIBILITY_NOTICE.search(line):
            notices.append(line)
            continue
        found.append(line)
        if len(found) == cap:
            break
    return found


# A notice says who may apply, or what kind of employer is hiring. The phrases "recent
# graduates" and "equal opportunity" alone do not make one: a duty can hold either, so each
# is matched only in the form a notice takes, on the line without its bullet. A line that
# opens with an instruction to check something is a duty even when it quotes a notice. Emphasis
# marks before the word are skipped (** and __ would otherwise hide it), and the word must not be
# followed by a letter or digit: "_" is a word character, so \b would miss "__Ensure__".
_ELIGIBILITY_NOTICE = re.compile(
    r"^(?![*_]*(?:ensure|make\s+sure|check|confirm|verify)(?![^\W_])).*?(?:"
    r"\bstudents? (?:are|is) (?:welcome|encouraged)\b|\bwe encourage .* to apply\b"
    # "Welcome to apply" counts only when who may apply opens the line or a sentence in it.
    r"|(?:^|(?<=[.!?] ))(?:all|everyone|anyone"
    r"|(?:(?:all|any|our|new|recent|internal|external|qualified|interested|career) ){0,3}"
    r"(?:graduates?|grads?|students?|applicants?|candidates?|people|veterans?|women|men"
    r"|minorities|changers))\b[^.:;!?]{0,60}?\b(?:(?:is|are) )?(?:also )?welcome to apply\b"
    r"|\byou(?: are|['’]re) (?:also )?welcome to apply\b"
    r"|^(?:recent graduates?|new grads?)\b[^.:;!?]{0,60}?\b(?:is|are) (?:also )?"
    r"eligible to apply\b"
    r"|^(?:recent graduates?|new grads?)(?: are| is)?(?: also)? (?:welcome|encouraged)"
    r"(?: to apply)?\W*\Z"
    r"|\bwe (?:also )?welcome applications from (?:recent graduates?|new grads?)\b"
    r"|(?:\b(?:is|are|we['’]re)(?: proud to be)?|\bproud to be) an? equal[- ]opportunity\b"
    r"[^.:;]{0,40}?\bemployer\b"
    r"|^(?:eeo:\s*)?(?:an )?equal[- ]opportunity\b[^.:;]{0,40}?\bemployer\b"
    r"(?=\s*(?:[.,;!(|/]|[mf]/|\Z))"
    r"|, an equal[- ]opportunity\b[^.:;]{0,40}?\bemployer,"
    r"|\b(?:we are|is) committed to (?:providing )?equal[- ]opportunit(?:y|ies)\b"
    r"|^we (?:value|provide|offer|support) equal[- ]opportunit(?:y|ies)\b"
    r"(?=\s*(?:[.,;!]|\Z)|\s+(?:for|to)\b))", re.I)


# A heading over what the employer gives. Only the whole line counts, so a duty such as
# "Benefits administration" opens nothing.
_PERK_HEADING = re.compile(
    r"(?:(?:our|the|your|employee) )?(?:(?:compensation|salary|pay) (?:and|&) )?"
    r"(?:benefits|perks)(?: (?:and|&) (?:benefits|perks))?|(?:what )?we offer(?: you)?", re.I)
# Headings that postings often write with no colon; each ends a list of perks.
_NEXT_HEADING = re.compile(
    r"(?:(?:minimum|preferred|basic|required|desired) )?(?:requirements|qualifications|skills|"
    r"experience)|what you(?:['’]ll)? (?:bring|need)|what we(?:['’]re| are) looking for|"
    r"who you are|about (?:you|us)|nice to have|how to apply", re.I)


def _without_perk_lines(text):
    """(``text`` without the lines under a benefits or perks heading, the lines taken out: in
    file order, without bullet marks, the perk heading not among them). A bulleted list there
    ends at the first line with no bullet. Plain lines there end at the next heading, or at a
    bullet unless they were sentences leading in to a list. Where this cannot tell, it keeps
    the line: a perk in the table is easy to skip, and a requirement taken out has to be picked
    from the list ``start`` prints. That list is there because a heading this does not know
    can take requirements out. Perk words under no such heading are kept."""
    kept, removed = [], []
    under = None  # below a perk heading: "heading" (no line yet), "bullets" or "plain"
    intro = True  # whether every plain line below it so far ends as a sentence does
    for raw in text.split("\n"):
        line = raw.strip()
        if line:
            # "**" opens a bold heading or bold words, not a bullet, for this purpose.
            bullet = bool(_BULLET.match(line)) and not line.startswith("**")
            words = line.strip("#*_ ").rstrip(":").strip("*_ ")
            if not bullet and _PERK_HEADING.fullmatch(words):
                under, intro = "heading", True
                # A heading with a colon stays: the plain reading stops at it.
                if line.endswith(":"):
                    kept.append(raw)
                continue
            if under and bullet:
                if under == "plain" and not intro:
                    under = None
                else:
                    under = "bullets"
                    said = _unbulleted(line)
                    if said:  # a mark alone on its line says nothing to list
                        removed.append(said)
                    continue
            elif under:
                heading = (line.endswith(":") or line.startswith("#")
                           or (line.startswith("**") and line.endswith("**"))
                           or _DUTY_HEADING.match(words) or _NEXT_HEADING.fullmatch(words))
                if under == "bullets" or heading:
                    under = None
                else:
                    under, intro = "plain", intro and line.endswith((".", "!"))
                    # Not unbulleted: a bullet took the branch above, so a mark here is
                    # the "**" of bold words.
                    removed.append(line)
                    continue
        kept.append(raw)
    return "\n".join(kept), removed


def requirement_lines(text):
    """The posting's bullet lines, which most often hold what it asks for. A posting with no
    bullet line gives its plain duty lines instead (``_plain_duty_lines``). Lines under a
    benefits or perks heading count as neither (``_without_perk_lines``)."""
    return _requirement_lines_and_notices(text)[0]


def _unbulleted(line):
    found = _BULLET.match(line)
    if not found or _dash_stays(line):
        return line
    return line[found.end():].strip()


def _requirement_lines_and_notices(text, cap=_PLAIN_CAP):
    """(``requirement_lines``, the lines it left out as eligibility notices). ``cap`` is where the
    reading of a plain-line posting stops; None reads to the end, to count its lines."""
    found, notices = [], []
    text = _without_perk_lines(text)[0]
    for line in text.split("\n"):
        stripped = line.strip()
        if _BULLET.match(stripped) and len(stripped) > 3:
            said = _unbulleted(stripped)
            (notices if _ELIGIBILITY_NOTICE.search(said) else found).append(said)
    if not found:
        skipped = []
        found = _plain_duty_lines(text, skipped, cap)
        # The plain reading sees the bulleted lines again, with their bullets: count each
        # notice once, and do not call a line left out that this reading lists.
        notices += [line for line in map(_unbulleted, skipped) if line not in notices]
        listed = set(map(_unbulleted, found))
        notices = [line for line in notices if line not in listed]
    return found, notices


def _counted(text):
    """The words that count, in the order written. A letter is any Unicode letter, composed
    first so that an accent typed apart stays in its word."""
    return [word for word in _WORD.findall(_typed(unicodedata.normalize("NFC", text).lower()))
            if word not in _STOP and len(word) > 2]


def _words(text):
    """The words that count, as {first five letters: the first whole word with them}. These
    keys are what a line of a posting is counted out of."""
    found = {}
    for word in _counted(text):
        found.setdefault(word[:5], word)
    return found


def _without_plural(word):
    """``word`` without a plural (or "he files") ending, as near as spelling alone can tell."""
    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"
    if word.endswith(("sses", "ches", "shes", "xes", "zzes")):
        return word[:-2]
    if len(word) > 3 and word.endswith("s") and not word.endswith(("ss", "us", "is")):
        return word[:-1]
    return word


def _forms(word):
    """``word`` with a plural, verb or doer ending added. Two spellings that words sharing
    five letters need are taken too: a doubled last letter ("equipped") and "y" to "ie"
    ("carried")."""
    stems = [word]
    if word[-1] not in "aeiouwxy":
        stems.append(word + word[-1])
    forms = {stem + ending for stem in stems for ending in ("ed", "ing", "er", "or")}
    forms |= {word + ending for ending in ("s", "es", "d", "r")}
    if word.endswith("y"):
        forms |= {word[:-1] + "ied", word[:-1] + "ier"}
    return forms


def _same_word(one, other):
    """Whether two counted words are one word for the first look: their first five letters
    agree, and where either, without its plural, is five letters or fewer, one is the other
    or one of its ``_forms``. So "stores" meets "store" and not "storeroom". The second test
    only takes matches away. Known limits: longer words meet on five letters alone
    ("contract", "contrast"), and an ending can spell another word ("quart", "quarter").
    Telling those apart takes a word list; weigh one if they show up in real postings."""
    if one[:5] != other[:5]:
        return False
    base_one, base_other = _without_plural(one), _without_plural(other)
    if min(len(base_one), len(base_other)) > 5:
        return True
    return any(a == b or a in _forms(b) or b in _forms(a)
               for a in (one, base_one) for b in (other, base_other))


def first_look(posting, resume):
    """Rows (posting line, words your résumé shares, share) for a quick first look. The words
    are the posting line's own. It counts shared words only; it says nothing about whether you
    meet the requirement."""
    have = set(_counted(resume))
    rows = []
    for line in requirement_lines(posting)[:20]:
        wanted = _words(line)
        # Every word of the line is tried, so their order does not change the count. A key
        # still counts once, and shows the first of its words that matched.
        met = {}
        for word in _counted(line):
            if any(_same_word(word, held) for held in have):
                met.setdefault(word[:5], word)
        rows.append((line, sorted(met.values()),
                     "%d of %d" % (len(met), len(wanted)) if wanted else "-"))
    return rows


def _posting_text_shown(line):
    """A posting line as it is safe to print: control characters are written as escapes."""
    return barred.printed_path(line.replace("\t", " "))


def table_text(header, rows, widths=None, whole=()):
    """A Markdown table that also reads as aligned text where tables do not render. A cell
    over 60 characters is cut, except in the columns numbered in ``whole``."""
    rows = [[str(cell).replace("|", "/") for cell in row] for row in rows]
    widths = widths or [max([len(header[i])] + [len(row[i]) for row in rows])
                        for i in range(len(header))]
    widths = [width if i in whole else min(width, 60) for i, width in enumerate(widths)]

    def cut(cell, width):
        return cell if len(cell) <= width else cell[:width - 1] + "…"

    def line(cells):
        return "| " + " | ".join(cut(c, w).ljust(w) for c, w in zip(cells, widths)) + " |"
    out = [line(header), "| " + " | ".join("-" * w for w in widths) + " |"]
    out.extend(line(row) for row in rows)
    return "\n".join(out) + "\n"


# ------------------------------------------------------------------ start

def start(*, resume, posting, folder, company, role, url, name, environ):
    """Run ``start`` and return the text to print."""
    chosen, configured = (folder, False) if folder else default_folder(environ)
    chosen = os.path.abspath(chosen)
    storage.refuse_newer_holding(chosen)
    out = [_WORK_FILE_WARNING, ""]
    word_resume = os.path.splitext(resume)[1].lower() == ".docx"
    word_struck = []  # words struck through by Word itself, which the text does not mark
    word_headings = set()  # the lines in a heading style (_page)
    if word_resume:
        _check_input(resume)
        resume_data = Path(resume).read_bytes()
        resume_text = _word_text(resume, io.BytesIO(resume_data), word_struck)
        word_headings = _word_heading_lines(resume_data)
    else:
        resume_text = read_text(resume)
        resume_data = Path(resume).read_bytes()
    posting_text = read_text(posting)
    if not resume_text.strip():
        raise ApplicationError("%s holds no text that can be read; save it as plain text and "
                               "try again" % resume)
    if not posting_text.strip():
        raise ApplicationError("%s holds no text; copy the posting's text into a .txt file "
                               "and try again" % posting)
    guessed_role, guessed_company = guess_role_and_company(posting_text)
    # A first line that is only the company's name is guessed as the role: never save that.
    if (not role and company
            and company.strip().casefold() == guessed_role.strip().casefold()):
        guessed_role = ""
    role = role or guessed_role
    company = company or guessed_company
    for label, value in (("--company", company), ("--role", role), ("--url", url),
                         ("--name", name), ("the posting's file name",
                                            os.path.basename(str(posting)))):
        if value and _LINE_BREAK.search(value):
            raise ApplicationError("%s holds a line break; give it on one line" % label)
    if not company or not role:
        raise ApplicationError(
            "cannot tell the %s from the posting; run start again with %s"
            % ("company and role" if not company and not role else
               "company" if not company else "role",
               " ".join(part for part in (
                   '--company "Company Name"' if not company else "",
                   '--role "Job Title"' if not role else "") if part)))
    # --name is the page's name line (_page). Blank means not given, as without the flag.
    page_name = " ".join((name or "").split()) or None
    # Made before anything is written: it refuses a link it cannot keep.
    draft = to_build_markdown(resume_text, page_name, word_headings)
    line = dead_link_line(chosen, "start")
    if line is not None:
        raise ApplicationError(line[len("Stopped: "):])
    _refuse_folder_at_a_table(chosen)
    _refuse_linked_source_list(chosen, resume, resume_data, resume_text)
    # The one file that start changes rather than makes: a config it cannot save is a warning,
    # and everything else is new.
    _refuse_read_only_source_list(chosen, resume, resume_data, resume_text)
    out.extend(ensure_folder(chosen, environ))
    try:
        current = config.load_defaults(environ)
        usual = None if current is None else current.folder
    except config.NewerFolder as exc:
        # The usual folder is another one, with a newer layout: it stays the usual one.
        usual = exc.defaults.folder
    except config.MissingFolder as exc:
        # Without --folder, default_folder stopped before this. With it, a saved folder that
        # is not there stays saved (storage spec, revision 19).
        usual = exc.folder
    except config.ConfigError:
        usual = None
    if usual is None:
        try:
            config.write_config(chosen, environ)
            out.append("later commands will use this record folder without asking; to choose "
                       'another, run "track-record setup --folder FOLDER"')
        except config.ConfigWriteError:
            out.append("could not save the folder choice; give --folder %s next time" % chosen)
    elif os.path.abspath(usual) != chosen:
        out.append("note: your usual record folder is %s; this application is in %s. Run "
                   "\"track-record setup --folder %s\" to make it the usual one."
                   % (usual, chosen, chosen))
    kept, new = _keep_source(chosen, os.path.basename(resume), resume_data)
    person = name or draft.split("\n")[0][2:]
    _add_source_row(chosen, kept, person, "resume")
    out.append(("kept your résumé unchanged as %s" if new else "your résumé is already kept "
                "as %s") % kept)
    if word_resume:
        extract_name = os.path.splitext(os.path.basename(kept))[0] + "-text.txt"
        extract, _new = _keep_source(chosen, extract_name, resume_text.encode("utf-8"))
        _add_source_row(chosen, extract, person, "resume",
                        "text extracted by track-record start from " + kept.replace(os.sep, "/"))
        out.append("use %s to quote your Word résumé with approve" % extract.replace(os.sep, "/"))
    applications = os.path.join(chosen, "applications")
    base = storage.application_name(storage.today(), company, role)
    number, folder_name = 1, base
    while os.path.exists(os.path.join(applications, folder_name)):
        number += 1
        folder_name = "%s-%d" % (base, number)
    app = os.path.join(applications, folder_name)
    os.makedirs(app)
    header = ("Company: %s\nRole: %s\nSaved: %s\nSource file: %s\n%s\n"
              % (company, role, storage.today(), os.path.basename(str(posting)),
                 ("URL: %s\n" % url) if url else ""))
    storage.write_new_or_replace(os.path.join(app, "posting.md"),
                                 (header + "---\n\n" + posting_text.strip() + "\n")
                                 .encode("utf-8"), new_only=True)
    _keyword_posting(app, posting_text, url)
    templates = {
        "research.md": "# What was found about %s\n\nContext only: none of this is credited "
                       "to you. Each line names its source and the day it was read.\n\n"
                       "| Finding | Source | Read on |\n| --- | --- | --- |\n" % company,
        "requirement-map.md": "# What %s asks for the %s role\n\n| Must-have (the posting's "
                              "words) | Best evidence | Marked |\n| --- | --- | --- |\n\n"
                              "Marks: on record, your account, adjacent, gap. Gaps stay off "
                              "the page.\n\nVerdict: not decided yet\n" % (company, role),
        "connections.md": "# People who might introduce you at %s\n\n| Who | How you know "
                          "them | Asked? |\n| --- | --- | --- |\n" % company,
    }
    made = storage.today()
    for file_name, text in templates.items():
        kind = os.path.splitext(file_name)[0]
        header = "Kind: %s\nMade from: none\nMade: %s\n---\n\n" % (kind, made)
        storage.write_new_or_replace(os.path.join(app, file_name),
                                     (header + text).encode("utf-8"), new_only=True)
    first = storage.add_version(os.path.join(app, "resume.md"), draft,
                                "your résumé as it was, turned into Markdown by track-record "
                                "start", event="start", record=chosen)
    try:
        build.parse_source(draft)
        shape = "v1 follows the page format"
    except build.BuildError as error:
        shape = "it needs work before it can become a PDF (%s)" % error
    untitled = _untitled_title(resume_text, page_name, word_headings)
    hint = 'a job title directly under the name starts "Title: "'
    if untitled and hint not in shape:
        shape += "; " + hint
    out.append("saved the posting in %s" % os.path.relpath(app, chosen))
    if number > 1:
        out.append("note: a folder for this application already exists, %s, so this start "
                   "made %s one, %s; \"track-record status\" with no application lists "
                   "both as their own applications." % (
                       os.path.join("applications", base),
                       "a second" if number == 2 else "another",
                       os.path.join("applications", folder_name)))
    out.append("made résumé version v1 from your résumé; %s" % shape)
    page = draft.split("\n")
    at = _after_title(page, 1)
    if untitled:
        out.extend(_title_advice(untitled, chosen, app, first))
    if page[at:at + 1] == [CONTACT_PLACEHOLDER]:
        versions = os.path.join(app, "resume.md")
        line = _placeholder_line(versions, first)
        if line is not None:
            # A line the person labelled "Contact:" is there, so "none was found" reads as
            # wrong: the note says what that line lacks instead. Not when any labelled line
            # holds any contact detail anywhere in it, alone or among other words: the note
            # would be false. A false match only gives the plain note, which is the safe side.
            rows = _link_labels([row.strip() for row in resume_text.split("\n")])[0]
            labelled = [row for row in rows
                        if _CONTACT_LABEL.match(_without_mark(row))]
            # Empty means the first case: no contact line directly under the name was read.
            why = ""
            # Runs of spaces and tabs are one space, as is_contact_line reads a line.
            if labelled and not any(re.search(_DETAIL, " ".join(row.split()))
                                    for row in labelled):
                why = ("the line \"%s\" in your résumé holds no contact detail that start can "
                       "read (such as an email address or a phone number)"
                       % barred.printed_path(labelled[0]))
            if why:
                out.append("note: %s, so v1 holds a placeholder to replace with your own contact "
                           "details: \"%s\" at %s line %d."
                           % (why, CONTACT_PLACEHOLDER, os.path.relpath(versions, chosen), line))
            else:
                out.append("note: start read no contact line directly under your name, so v1 "
                           "holds a placeholder to replace with your own contact details: \"%s\" "
                           "at %s line %d. A line like \"ana@example.com | 555-0142 | Portland, "
                           "OR\" directly under your name is read; a town name on its own, such "
                           "as Portland, is not. If your details also show up lower down in v1, "
                           "delete the lower copy."
                           % (CONTACT_PLACEHOLDER, os.path.relpath(versions, chosen), line))
            # The line above says where it is; this one keeps resume.md from being edited.
            out.append("note: %s in an edited copy, then add it with: track-record version "
                       "%s resume --from FILE --change \"what changed\""
                       % (_REPLACE_PLACEHOLDER, shlex.quote(_command_path(app))))
    out.extend(contact_label_notes(resume_text, page_name, word_headings))
    out.extend(leading_sign_notes(resume_text, page_name, word_headings))
    out.extend(struck_notes(resume_text, page_name, word_headings))
    out.extend(map(_struck_note, word_struck))
    if word_resume:
        out.extend(unread_word_notes(docx_text.unread_parts(io.BytesIO(resume_data))))
    out.extend(change_notes(resume_text, page_name, word_headings))
    offer = approval_offer(chosen, app, "resume", first, draft)
    if offer:
        out.append("Every line of the résumé needs your yes before finish, job lines (title, "
                   "employer, dates) and skills lines included; a plain section heading does "
                   "not.")
        out.extend(offer)
    out.append("")
    rows = first_look(posting_text, resume_text)
    if rows:
        out.append("First look: the posting's listed lines, and the words your résumé already "
                   "shares with each. This counts words only; it does not say whether you "
                   "meet a requirement.")
        out.append("")
        # Neither text column is cut: the person judges the whole requirement, and a cut would
        # end the words in part of a word. One long line widens every row of the table.
        out.append(table_text(["Posting asks", "Words your résumé shares", "Shared"],
                              [(_posting_text_shown(line), ", ".join(shared) or "none", share)
                               for line, shared, share in rows], whole=(0, 1)).rstrip("\n"))
        total = len(_requirement_lines_and_notices(posting_text, cap=None)[0])
        if total > 20:
            out.append("First look shows the first 20 of %d lines in the posting." % total)
    else:
        out.append("First look: the posting has no bulleted lines to compare; your AI app "
                   "can read it with you instead.")
    notices = _requirement_lines_and_notices(posting_text)[1]
    if notices:
        out.append("")
        out.append("Left out as eligibility notices. If one is a duty, add it to %s:"
                   % os.path.relpath(os.path.join(app, "requirement-map.md"), chosen))
        out.extend("  " + _posting_text_shown(line) for line in notices)
    # A line printed above is not repeated. Rows past the first 20 are not printed, so a
    # line that matches one of those is still listed here.
    listed = {line for line, _shared, _share in rows} | set(notices)
    perks = [line for line in _without_perk_lines(posting_text)[1] if line not in listed]
    if perks:
        out.append("")
        out.append("Left out as benefits or perks. If one asks something of you, add it to %s:"
                   % os.path.relpath(os.path.join(app, "requirement-map.md"), chosen))
        out.extend("  " + _posting_text_shown(line) for line in perks)
    out.append("")
    out.append(_AI_LIMIT)
    out.append("Next: ask your AI app to walk the method with this application (skill: "
               "walk-the-method). Check where things stand any time with: track-record "
               "status %s" % _command_path(app))
    out.append(_PRIVACY)
    trail.record_after(app, kind="source", evidence="posting.md",
                       what="saved the posting for %s at %s from %s"
                       % (role, company, os.path.basename(str(posting))))
    return "\n".join(out) + "\n"


def _keyword_posting(app, posting_text, url):
    """The posting as `keywords` reads it: posting/posting.txt with a hash sidecar, so
    `keywords report --postings APP/posting` runs without hand-made files."""
    folder = os.path.join(app, "posting")
    os.makedirs(folder, exist_ok=True)
    data = (posting_text.strip() + "\n").encode("utf-8")
    path = os.path.join(folder, "posting.txt")
    storage.write_new_or_replace(path, data, new_only=True)
    sidecar = {"format": "raw-posting-with-sidecar",
               "source_url": url if url and url.startswith("https://") else "pasted",
               "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
    storage.write_new_or_replace(path + ".meta.json",
                                 (json.dumps(sidecar, indent=2) + "\n").encode("utf-8"),
                                 new_only=True)


# ------------------------------------------------------------------ an application

def application(path, environ, folder=None):
    """(record folder, application folder) for a path the person gave: an application folder,
    or a name under the record folder's applications/. A name is looked up in ``folder`` when
    one is given, else in the usual record folder."""
    path = str(path)
    if not os.path.isdir(path):
        chosen = folder if folder is not None else default_folder(environ)[0]
        candidate = os.path.join(chosen, "applications", path)
        if os.path.isdir(candidate):
            path = candidate
        else:
            raise ApplicationError("cannot find the application %s; run \"track-record "
                                   "status\" to list them" % path)
    app = os.path.abspath(path)
    # With links followed too: applications/NAME may be a link into another record folder.
    storage.refuse_newer_holding(app)
    if not os.path.isfile(os.path.join(app, "posting.md")):
        raise ApplicationError("%s is not an application folder (it has no posting.md)" % path)
    record = os.path.dirname(os.path.dirname(app))
    storage.layout_version(record)
    return record, app


def meta(app):
    return _posting_meta(_step_text(app, "posting.md"))


def latest(app, document, ident=None):
    """(id, text) of a document's chosen or latest version; (None, None) when it has none."""
    found = storage.versions(os.path.join(app, document + ".md"))
    if not found:
        return None, None
    if ident is None:
        return found[-1][0], found[-1][1]
    for version, text, _change, _date in found:
        if version == ident:
            return version, text
    raise ApplicationError("%s has no version %s; it has %s"
                           % (document, ident, ", ".join(v[0] for v in found)))


def _is_greeting(text):
    """Whether a line is only a greeting. Anything else in it could be a claim, so a greeting
    holds a few names or plain words and no figures or money."""
    match = _SALUTATION.fullmatch(text)
    if not match:
        return False
    named = match.group("to")
    words = (named if named is not None else match.group("group") or "").split()
    return len(words) <= (5 if named is not None else 4) and all(
        word in _GREETING_WORDS or (word[0].isupper() and all(
            char in ".'’-" or unicodedata.category(char)[0] in "LM" for char in word))
        for word in words)


# A line that is only a date, such as "December 14, 2026", "14 December 2026" or "2026-12-14", is
# no claim when it sits above a letter's greeting: the letter's date, not a sentence.
_MONTH = (r"(?:January|February|March|April|May|June|July|August|September|October|November|"
          r"December|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sept|Sep|Oct|Nov|Dec)")
_DATE_LINE = re.compile(
    r"(?:" + _MONTH + r"\.? [0-9]{1,2}(?:st|nd|rd|th)?,? [0-9]{4}"
    r"|[0-9]{1,2}(?:st|nd|rd|th)? " + _MONTH + r"\.?,? [0-9]{4}"
    r"|[0-9]{4}-[0-9]{2}-[0-9]{2})")


def _above_greeting(body):
    """(dates, greeting) for a letter's body lines: the date-only paragraphs directly above its
    greeting, which need no yes, and the greeting. ([], None) when no greeting follows them."""
    at = 0
    while (at < len(body) and body[at].kind == "paragraph"
           and _DATE_LINE.fullmatch(body[at].text)):
        at += 1
    if at < len(body) and _is_greeting(body[at].text):
        return body[:at], body[at]
    return [], None


# A name or section heading is read by the claim check for approval only when it holds a figure
# or a first-person sentence; a contact line only when it is not wholly contact items. A refused
# one is reported all the same (_refused_without_approval).
_FIGURE = re.compile(
    r"[0-9$€£¥₹%]|\b(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|"
    r"thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|"
    r"fifty|sixty|seventy|eighty|ninety|hundreds?|thousands?|millions?|billions?|"
    r"trillions?|dozens?|percent|per cent)\b", re.I)
# A year, or a year range such as 2019-2023 or 2019 to 2023, dates a heading and is not a
# claim; a count or an amount beside it still is. A count can look like a year, as in
# "2000 customers", so a number followed by a space and a lower-case word stays a figure,
# unless the word is one that joins or ends a date range, with no hyphen after it. A comma
# refuses a year only after a digit ("1,2019" is a number with a thousands separator); "Acme,2019"
# is still a year. Limits: a count before a capitalised noun ("2000 Customers") or written
# "2000+" is still read as a year.
_YEAR = re.compile(r"(?<![0-9.$€£¥₹])(?<![0-9],)\b(?:19|20)[0-9]{2}\b(?![.,]?[0-9]|\s*%)"
                   r"(?!\s+(?!(?:to|through|until|and|or|present)(?![\w-]))[a-z])")
_FIRST_PERSON = re.compile(r"\b(?:I|I['’](?:m|ve|d|ll)|we|we['’](?:re|ve|d|ll))(?![\w'’])",
                           re.I)


def holds_claim(line):
    """Whether a name, contact line or section heading needs approval like any other line. A name
    or heading does when it holds a figure or a first-person sentence, a year or a year range
    apart. A contact line does unless the whole of it is contact items."""
    if line.kind == "contact":
        return not is_contact_line(line.text)
    text = _YEAR.sub(" ", line.text)
    return bool(_FIGURE.search(text) or _FIRST_PERSON.search(text))


def _claim_lines(lines, document):
    """The lines a claim check reads for approval: everything but a sign-off, the name signed
    under it, a letter's greeting, which is its first body line and nowhere else (a date-only line above it
    is set aside too), the name and section headings that hold no figure and no first-person
    sentence, and contact lines made wholly of contact items. A title line is always read."""
    lines = list(lines)
    header = ("name", "contact", "section")
    body = [line for line in lines if line.kind not in header + ("title",)]
    dated, greeting = _above_greeting(body) if document == "letter" else ([], None)
    dated = {line.number for line in dated}
    for line in lines:
        if line.kind in header:
            if holds_claim(line):
                yield line
            continue
        if line.kind == "paragraph" and (line.number in dated or line is greeting
                                         or _SIGN_OFF.fullmatch(line.text)
                                         or line.text == lines[0].text):
            continue
        yield line


def unapproved_line_count(unapproved):
    """How many page lines hold a sentence not approved yet: the number start, status,
    version and finish all print as "lines not approved". A line with two such sentences
    counts once."""
    return len(set(number for number, _reason, _shown in unapproved))


def claim_check(record, lines, document):
    """[(line number, reason, text)] of lines your claims list has not approved, in page order."""
    list_path = storage.claims_paths(record)[0]
    if not os.path.isfile(list_path):
        return [(line.number, "no claims list yet", line.text)
                for line in _claim_lines(lines, document)]
    entries = claims.current_entries(list_path)
    found = [finding for _number, findings, _used in line_checks(entries, lines, document)
             for finding in findings]
    found = merge_refusals(found, _refused_without_approval(entries, lines))
    return sorted(found, key=lambda finding: finding[0])


def heading_refusal_text(line):
    """The text of a section heading without its final ":" (or " ::"), or the line's text when it
    has none or is colons alone. A refusal is matched against it as well as the line as written
    (heading_refusal_texts), so the colon does not hide a refused heading (DEV-20261213-35).
    Approval reads the line as written, so an approved sentence covers no more than before."""
    stripped = line.text.rstrip(" :") if line.kind == "section" else line.text
    return stripped or line.text


def heading_refusal_texts(line):
    """The texts a refusal is matched against for ``line``: its text as written, and the text
    without the final colons when that differs. A heading refused in either form is refused, so
    "Licensed Civil Engineer:" is refused whether the list holds it with its colon or without.
    Both forms can match one line; merge_refusals keeps one finding for it."""
    text = heading_refusal_text(line)
    return [line.text] if text == line.text else [line.text, text]


def merge_refusals(findings, refused):
    """``findings`` with the refusals in ``refused`` added. A line a refusal names keeps only its
    refusals: its other findings say the same line is unapproved, and the refusal is the reason
    to report it. Still a finding, so nothing here turns a finding into a pass. A line gets one
    refusal from ``refused``, the first: a heading refused as written and again without its colon
    is one line with two matches (heading_refusal_texts), so it is one finding. ``refused`` holds
    names, headings and contact lines only, so no body line loses a second refusal here."""
    numbers = set(number for number, _reason, _text in refused)
    kept = [finding for finding in findings
            if finding[0] not in numbers or finding[1].startswith("refused")]
    held = set(finding[0] for finding in kept if finding[1].startswith("refused"))
    added = []
    for finding in refused:
        if finding in kept or finding[0] in held:
            continue
        held.add(finding[0])
        added.append(finding)
    return kept + added


def _refused_without_approval(entries, lines):
    """[(line number, reason, text)] of each name, section heading and contact line that needs
    no yes but is, or holds, a refused sentence (storage spec, section 2, revision 17).
    Only refusals are kept. A line refused as a whole is not offered for a yes; one that only
    holds a refused sentence can be (approval_offer), as a body line can. A section heading is
    read for refusal as written and without its final colon (heading_refusal_texts).
    build._check_claims applies the same rule to the same lines: change both together."""
    unread = [(line.number, text) for line in lines
              if line.kind in ("name", "contact", "section") and not holds_claim(line)
              for text in heading_refusal_texts(line)]
    unread += [(line.number, text) for line in lines
               if is_colon_heading(line) and holds_claim(line)
               for text in heading_refusal_texts(line)]
    return [finding for _number, findings, _used in claims.check_lines(entries, unread)
            for finding in findings if finding[1].startswith("refused")]


def is_colon_heading(line):
    """Whether ``line`` is a section heading whose refusal text differs from its text: it ends in
    a colon that heading_refusal_text takes off."""
    return line.kind == "section" and heading_refusal_text(line) != line.text


def refused_whole(listed, line):
    """Whether the whole of ``line`` is a sentence you refused: as written or, for a section
    heading, without its final colon. ``listed`` maps each prepared sentence of the claims list
    to its status. approval_offer and approve both ask here, so neither offers what the other
    would not."""
    return any(listed.get(claims.prepare(text)) == "refused"
               for text in heading_refusal_texts(line))


def colon_hidden_refusal(entries, number, text):
    """(finding, entry numbers used) for the "## " heading whose words are ``text`` when only its
    final colon hides a refusal, else None. ``claims`` reads lines with their marks and asks
    here, so that it gives the verdict build and finish give. A heading that a refusal matches as
    written is left to the claim check itself."""
    line = build.SourceLine(number, "section", text)
    if not is_colon_heading(line):
        return None
    _number, written, used = next(claims.check_lines(entries, [(number, text)]))
    if any(finding[1].startswith("refused") for finding in written):
        return None
    hidden = _refused_without_approval(entries, [line])
    return (hidden[0], used) if hidden else None


def source_holds_heading(prepared, path, data):
    """Whether a line of the source at ``path`` is a "##" heading whose words, prepared, are
    exactly ``prepared``: read with its paired marks off, as start reads a résumé line. A source
    that cannot be read holds none."""
    text = quote_check._source_text(path, data)[0]
    if text is None:
        return False
    for line in claims._LINE_BREAK.split(text):
        if "##" not in line:
            continue
        bare = _without_pairs(line).strip()
        mark = _OWN_HEADING.match(bare)
        if mark and mark.group(1) == "##" and claims.prepare(bare[mark.end():]) == prepared:
            return True
    return False


def on_word_note(record, lines, document):
    """The line about page lines that rest on the person's word, or "" (storage.md revision 10).
    Asked only once the claim check has passed."""
    list_path = storage.claims_paths(record)[0]
    if not os.path.isfile(list_path):
        return ""
    return statements.on_your_word(
        list_path, ((line.number, line.text) for line in _claim_lines(lines, document)))


def line_checks(entries, lines, document):
    """For each line the claim check reads: (its number, its findings, the numbers of the
    approved entries that covered something on it). ``claim_check`` and ``find-lines`` share
    this one rule. ``entries`` is ``claims.current_entries`` of the list."""
    # A line approved whole passes as it stands, so a role line such as "Lead, Example Co. |
    # 2021 – 2025" is not split at the full stop of "Co.".
    approved = dict((prepared, number) for number, status, prepared in entries
                    if status == "approved")
    rest = []
    for line in _claim_lines(lines, document):
        number = approved.get(claims.prepare(line.text))
        if number is None:
            rest.append((line.number, line.text))
        else:
            yield line.number, [], {number}
    yield from claims.check_lines(entries, rest)


def letter_parts(lines, company):
    """[(part, found, where)] for the four parts of a cover letter: why them, proof, what I
    would do there, and a close. A paragraph is one body line that is not a greeting or a
    sign-off."""
    paragraphs = [line for line in lines if line.kind == "paragraph"
                  and line.text != lines[0].text]
    dated = {line.number for line in _above_greeting(paragraphs)[0]}
    body = [line for line in paragraphs if line.number not in dated
            and not _is_greeting(line.text) and not _SIGN_OFF.fullmatch(line.text)]
    parts = []
    first = body[0] if body else None
    # The employer counts as named by its full name or by the first word of it.
    called = [company.lower()] + company.lower().split()[:1] if company else []
    names = bool(called) and first is not None and any(
        re.search(r"\b%s\b" % re.escape(name), first.text.lower()) for name in called)
    parts.append(("why them", bool(names),
                  ("paragraph 1 names %s" % company) if names else
                  "the first paragraph should say why this employer, by name (%s)" % company))
    # What I would do there: the first paragraph after the proof that looks forward, never
    # the first paragraph and never the close.
    forward = [i for i, line in enumerate(body) if _FORWARD.search(line.text)
               and 1 < i < len(body) - 1]
    plan = forward[0] if forward else None
    proof = body[1:plan] if plan is not None else body[1:-1]
    parts.append(("proof", bool(proof) and plan != 1,
                  ("paragraph%s %s" % ("s" if len(proof) > 1 else "",
                                       ", ".join(str(body.index(p) + 1) for p in proof)))
                  if proof else "a paragraph of proof should come after why them"))
    parts.append(("what I would do there", plan is not None and plan > 1 and plan < len(body) - 1,
                  ("paragraph %d" % (plan + 1)) if plan is not None else
                  "a paragraph saying what you would do there (\"I would …\") should come "
                  "before the close"))
    close = body[-1] if len(body) >= 4 else None
    sentences = len(re.findall(r"[.!?](?:\s|\Z)", close.text)) if close else 0
    parts.append(("close", close is not None and sentences <= 3,
                  ("paragraph %d, %d sentence%s" % (len(body), sentences,
                                                    "" if sentences == 1 else "s"))
                  if close is not None else "a short closing paragraph should end the letter"))
    return parts


def _visible(lines):
    """The words the PDF must hold: each line's, with the dot printed after each contact line
    that another one directly follows."""
    words = []
    for line, following in zip(lines, list(lines[1:]) + [None]):
        words.append(line.text)
        if (line.kind == "contact" and following is not None and following.kind == "contact"
                and not line.text.endswith(chr(0xb7))):
            words.append(chr(0xb7))
    return " ".join(words)


def _tokens(text):
    return re.findall(r"\w+|[^\w\s•]", text.replace("­", ""))


# ------------------------------------------------------------------ status

def _refuse_leaving_links(app, names, number):
    """Stop, with exit 2, when a file in ``names`` that a command reads from the application
    folder is a link whose end lies outside it: the command must not show or use a file it did
    not read (storage spec, revisions 18 and 20). Each such file gets the signed line
    ``number``, in the order of ``names``. Nothing is read or written when it stops. The CLI
    puts "Stopped: " before the message, so each line after the first carries its own
    "Stopped: " after the newline here."""
    leaking = [os.path.join(app, name) for name in names
               if linked.leads_out_of(os.path.join(app, name), app)]
    if leaking:
        raise ApplicationError("\nStopped: ".join(linked.said(number, path, start="Stopped: ")
                                                 for path in leaking))


# The files status reads, in the order it reads them (storage spec, revision 18). A link that takes
# one of them out of the application folder gets line 21, and every such file is named. The folders
# tests/ and final/ are not here: the signed wording does not cover linked folders. Revisit if
# it ever does.
_STATUS_LINKED_FILES = ("posting.md", "research.md", "requirement-map.md", "resume.md", "letter.md")
# The files finish takes its words from (revision 20). tests/, final/ and layout.txt are not here.
_FINISH_LINKED_FILES = ("posting.md", "resume.md", "letter.md")


def status(app_path, environ):
    if app_path is None:
        chosen, _configured = default_folder(environ)
        apps = os.path.join(chosen, "applications")
        names = sorted(os.listdir(apps)) if os.path.isdir(apps) else []
        if not names:
            return ("No applications yet in %s.\nStart one with: track-record start "
                    "--resume YOUR-RESUME --posting THE-POSTING\n" % chosen)
        rows = []
        for name in names:
            app = os.path.join(apps, name)
            if not linked.leads_out_of(app, apps) and os.path.isfile(os.path.join(app, "posting.md")):
                rows.append((name, _finish_state(app)))
        return "Applications in %s\n\n%s" % (chosen, table_text(["Application", "Where"],
                                                                rows, whole=(0,)))
    record, app = application(app_path, environ)
    _refuse_leaving_links(app, _STATUS_LINKED_FILES, "21")
    storage.refuse_dangling_layout(record)
    info, rows, warnings = status_board(record, app)
    out = ["%s, %s (%s)" % (info.get("role", "?"), info.get("company", "?"),
                            os.path.basename(app)), "",
           table_text(["Step", "State", "Detail"], rows, whole=(2,)).rstrip("\n")]
    # A document whose cell says every line it reads is approved also gets the lines not read.
    not_read = ["%s: %s" % (document, _PASSED_LETTER if document == "letter" else _PASSED_RESUME)
                for document in DOCUMENTS
                if any(step == "%s lines approved" % TITLE[document].lower() and state == "done"
                       for step, state, _detail in rows)]
    if not_read:
        out.append("")
        out.extend(not_read)
    if warnings:
        out.append("")
        out.extend(warnings)
    return "\n".join(out) + "\n"


# ------------------------------------------------------------------ status --versions

_RECORDED_ID = re.compile(r"/(v(?:0|[1-9][0-9]*))/([0-9a-f]{12})\Z")


def _online_only_refusal(path):
    if storage.online_only(path):
        raise ApplicationError("%s is kept online only; download it, then run the same "
                               "command again" % path)


def _recorded_versions(app):
    """[(document, vN, 12 digits)] that the application's versions.csv records for the résumé
    and the letter, in row order; none when there is no such file. No other cell is kept."""
    path = os.path.join(app, storage.VERSIONS_CSV)
    _online_only_refusal(path)
    if not os.path.lexists(path):
        return []
    broken = ApplicationError("%s cannot be read; put the file back from a copy" % path)
    try:
        header, rows = tables.read(path)
        document_at, version_at = header.index("document"), header.index("version")
    except (tables.TableError, OSError, ValueError):
        raise broken
    found = []
    for row in rows:
        document = row[document_at]
        if document not in DOCUMENTS:
            continue
        match = _RECORDED_ID.search(row[version_at])
        if match is None or not row[version_at][:match.start()].endswith("/" + document):
            raise broken
        found.append((document, match.group(1), match.group(2)))
    return found


def _listed_versions(app, document, recorded):
    """[(vN, 12 digits, date)] of one document, oldest first, once nothing about its file says
    that the list could be short or wrong."""
    path = os.path.join(app, document + ".md")
    check = "; run \"track-record drafts check %s\" to see every problem" % shlex.quote(path)
    _online_only_refusal(path)
    found = []
    there = os.path.lexists(path)
    if there:
        data, code = record_check.read_source(path)
        if code is not None:
            raise ApplicationError("cannot read %s" % path)
        if data.startswith(drafts.BOM):
            data = data[len(drafts.BOM):]
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            raise ApplicationError("%s is not UTF-8 text" % path)
        versions = storage.versions(path)
        draft = drafts.read_draft(drafts.split_lines(text))
        if draft.before:
            raise ApplicationError("%s line %d: text before the first version header%s"
                                   % (path, draft.before[0][0], check))
        if not versions:
            raise ApplicationError("%s holds no version%s" % (path, check))
        for section in draft.sections:
            if section.kind == "version":
                line, day = section.keys["date"]
                if record_check.real_date(day) is None:
                    raise ApplicationError("%s line %d: not a date%s" % (path, line, check))
        found = [(ident, hashlib.sha256(body.encode("utf-8")).hexdigest()[:12], day)
                 for ident, body, _change, day in versions]
    held = {(ident, digits) for ident, digits, _day in found}
    for wanted, ident, digits in recorded:
        if wanted == document and (ident, digits) not in held:
            raise ApplicationError("%s does not hold %s (%s), which %s records; put the file "
                                   "back from a copy" % (path, ident, digits,
                                                         os.path.join(app, storage.VERSIONS_CSV)))
    return found


def version_list(app_path, environ):
    """What ``status APPLICATION --versions`` prints (storage spec section 3b): a header and
    one tab-separated line for each saved version. It reads only. The whole list is built
    before it is returned, so a failure prints no part of it."""
    record, app = application(app_path, environ)
    _refuse_leaving_links(app, (storage.VERSIONS_CSV, "resume.md", "letter.md"), "21")
    storage.refuse_dangling_layout(record)
    name = os.path.basename(app)
    if not name.isprintable():
        raise ApplicationError("the application folder's name holds a character that cannot "
                               "be listed; rename the folder")
    recorded = _recorded_versions(app)
    lines = ["document\torder\tid\tdate"]
    for document in DOCUMENTS:
        for order, (ident, digits, day) in enumerate(
                _listed_versions(app, document, recorded), 1):
            lines.append("%s\t%d\t%s/%s/%s/%s\t%s"
                         % (document, order, name, document, ident, digits, day))
    return "\n".join(lines) + "\n"


def _step_text(app, name):
    """posting.md, or one of the files the steps before a draft are read from. A file that is
    not UTF-8 text is refused, with its name on the error for the notice to give."""
    path = os.path.join(app, name)
    try:
        with open(path, encoding="utf-8") as handle:
            return handle.read()
    except UnicodeDecodeError:
        error = ApplicationError("%s is not UTF-8 text; save it as UTF-8, then run the same "
                                 "command again" % _command_path(path))
        error.step_file = name
        raise error


def _steps_before_a_draft(app, unreadable_ok=False):
    """[(step, state, detail)] of the steps that come before a draft. status and the notice
    both take them from here, so they cannot disagree; it raises where status stops. With
    ``unreadable_ok``, a step whose file is not UTF-8 text is left and says so, by the file's
    name only."""
    def step(label, name, template_lines):
        try:
            text = _step_text(app, name)
        except OSError:
            return (label, "left", name)
        except ApplicationError:
            if not unreadable_ok:
                raise
            return (label, "left", "%s cannot be read" % name)
        count = len([line for line in text.split("\n") if line.startswith("| ")
                     and not line.startswith("| ---")])
        return (label, "done" if count > template_lines else "left", name)

    rows = [step("employer research", "research.md", 1),
            step("requirement map", "requirement-map.md", 1)]
    asks = os.path.join(app, "requirement-map.md")
    if not os.path.lexists(asks):
        raise ApplicationError(
            "%s is missing; put the file back (a copy from a backup works) or make an empty file "
            "with that name, then run the same command again" % _command_path(asks))
    try:
        text = _step_text(app, "requirement-map.md")
    except ApplicationError:
        if not unreadable_ok:
            raise
        rows.append(("apply-or-drop verdict", "left", "requirement-map.md cannot be read"))
        return rows
    verdict = [line for line in text.split("\n") if line.startswith("Verdict:")]
    decided = verdict and "not decided" not in verdict[-1]
    rows.append(("apply-or-drop verdict", "done" if decided else "left",
                 verdict[-1][len("Verdict:"):].strip() if verdict else "requirement-map.md"))
    return rows


def _steps_notice(app):
    """The lines version, take-back and finish end with (storage spec section 3a). It reads
    only, and never raises where status would stop."""
    try:
        left = [step for step, state, _detail in _steps_before_a_draft(app) if state == "left"]
    except (ApplicationError, OSError) as error:
        return ["steps before a draft not checked: %s cannot be read"
                % getattr(error, "step_file", "requirement-map.md")]
    if not left:
        return []
    return ["not done yet: %s" % ", ".join(left),
            "These steps come before a draft. Nothing is blocked. To see every step: "
            "track-record status %s" % shlex.quote(_command_path(app))]


def _status_latest(app, document):
    path = os.path.join(app, document + ".md")
    if linked.leads_out_of(path, app):
        raise storage.StorageError("%s leaves the application folder" % path)
    return latest(app, document)


def _letter_missing(app):
    """Only a readable, contained letter with no versions or a missing file counts."""
    try:
        return _status_latest(app, "letter")[0] is None
    except storage.StorageError:
        return False


def _finished_resume_only(app):
    """True when versions.csv has a finish row for the résumé and none for the letter."""
    path = os.path.join(app, storage.VERSIONS_CSV)
    if linked.leads_out_of(path, app) or not os.path.isfile(path):
        return False
    try:
        header, rows = tables.read(path)
        made = {row[header.index("document")] for row in rows
                if row[header.index("event")] == "finish"}
    except (StorageError, tables.TableError, ApplicationError, OSError, ValueError,
            IndexError):
        return False
    return "resume" in made and "letter" not in made


def _no_letter(app):
    """A letter version added after finish --no-letter counts again."""
    return _letter_missing(app) and _finished_resume_only(app)


def status_board(record, app, unreadable_ok=False):
    """(posting header, [(step, state, detail)], warnings) of one application: what
    ``status`` shows for it, and what the trail report's step board shows. A versions file
    that cannot be read raises StorageError, and research.md or requirement-map.md that is not
    UTF-8 text raises ApplicationError, unless ``unreadable_ok``: then its step is left and
    says so, by the file's name only."""
    info = meta(app)
    rows = [("posting saved", "done", info.get("saved", ""))]
    rows.extend(_steps_before_a_draft(app, unreadable_ok))
    skipped = _no_letter(app)
    for document in DOCUMENTS:
        if skipped and document == "letter":
            rows.append(("letter", "done", "none, by --no-letter"))
            continue
        try:
            ident, text = _status_latest(app, document)
        except storage.StorageError:
            if not unreadable_ok:
                raise
            rows.append((TITLE[document].lower(), "left", "%s.md cannot be read" % document))
            continue
        if ident is None:
            rows.append((TITLE[document].lower(), "left",
                         "no version yet: see docs/guides/start.md, section 2"))
            continue
        try:
            lines = build.parse_source(text)
        except build.BuildError as error:
            rows.append((TITLE[document].lower(), "left", "%s: %s" % (ident, error)))
            continue
        unapproved = claim_check(record, lines, document)
        count = unapproved_line_count(unapproved)
        rows.append(("%s lines approved" % TITLE[document].lower(),
                     "done" if not unapproved else "left",
                     "%s: %s" % (ident, _ALL_READ if not unapproved else
                                 "%d line%s not approved" % (count, "" if count == 1
                                                             else "s"))))
        if document == "letter":
            missing = [part for part, ok, _where in letter_parts(lines, info.get("company", ""))
                       if not ok]
            rows.append(("letter structure", "done" if not missing else "left",
                         "all four parts" if not missing else "missing: " + ", ".join(missing)))
    rows.append(_reader_test_row(os.path.join(app, "tests")))
    found = _files_to_send(app)
    made = sorted(name for _document, name in found if name)
    missing = [document for document, name in found if not name]
    detail = "run track-record finish when both are approved"
    if made:
        detail = ", ".join(made)
        if missing:
            detail += "; none yet of the current %s: run track-record finish" % missing[0]
    if linked.leads_out_of(os.path.join(app, "final"), app):
        detail = "final/ is a link that leaves the application folder, so it is not read"
    rows.append(("files to send", "left" if missing else "done", detail))
    warnings = []
    for part in ("", "record", "sources"):
        warnings.extend(storage.check_folder(os.path.join(record, part)))
    warnings.extend(storage.check_folder(app))
    final = os.path.join(app, "final")
    if not linked.leads_out_of(final, app):
        warnings.extend(storage.check_folder(final))
    return info, rows, warnings


def _files_to_send(app):
    """[(document, the name of its current PDF or None)] for each document finish makes for
    this application: the letter is left out after finish --no-letter."""
    skipped = _no_letter(app)
    return [(document, _current_pdf(app, document)) for document in DOCUMENTS
            if not (skipped and document == "letter")]


def _current_pdf(app, document):
    """The name of a PDF in final/ that holds the document's latest version, or None. It is
    known by what it holds, not by its name or by a Markdown file beside it, so a renamed or
    lone PDF still counts and a PDF of an earlier version does not. A link that leaves the
    application folder is not read."""
    final = os.path.join(app, "final")
    try:
        ident, text = _status_latest(app, document)
        if ident is None or linked.leads_out_of(final, app) or not os.path.isdir(final):
            return None
        lines = build.parse_source(text)
        # The application folder's name is left out, so that renaming it loses nothing.
        wanted = storage.version_id(app, document, ident, text).split("/", 1)[1]
        conflicts = {copy for copy, _original in storage.conflict_copies(final)}
        names = sorted(os.listdir(final))
    except (storage.StorageError, build.BuildError, OSError):
        return None
    for name in names:
        path = os.path.join(final, name)
        if (name not in conflicts and name.lower().endswith(".pdf")
                and not linked.leads_out_of(path, app)
                and os.path.isfile(path) and _holds_version(path, lines, wanted)):
            return name
    return None


def _holds_version(path, lines, wanted):
    """Whether the file at ``path`` is a PDF of this project that names the version ``wanted``
    and shows its words. The version id alone is not enough: a damaged file, or one that is
    only the id, can carry it. Use the same reader and word boundaries as finish.
    An unreadable file does not count and never stops status."""
    try:
        data = Path(path).read_bytes()
        if pdf_read.info(data).get("CTRVersionId", "").split("/", 1)[-1] != wanted:
            return False
        want, got = _final_words(path, lines, already_made=True)
        return bool(got) and got == want
    except (OSError, pdf_read.ReadError):
        return False


def _fake_run(run):
    """Whether a run folder under tests/ used the fake reader: a plan in it names the reader
    "fake" or holds a fake-reader: rule. Synthetic replies test the workflow, not the page."""
    for part in sorted(os.listdir(run)):
        plan = os.path.join(run, part, "plan.txt")
        if not os.path.isfile(plan):
            continue
        with open(plan, encoding="utf-8", errors="replace") as handle:
            for line in handle:
                if line.startswith("fake-reader:") or re.fullmatch(
                        r"\s*reader-[0-9]+ \| fake(?: \|.*)?\s*", line):
                    return True
    return False


_READER_LINE = re.compile(r"\s*reader-[0-9]+ \|.*")


def _has_results(folder):
    return os.path.isdir(folder) and any(n.startswith("result-") for n in os.listdir(folder))


def _not_blind_run(run):
    """Whether every reader that read is marked not-blind: the reader did not pass the
    blindness check, so try showed its scores marked "not counted". The plans asked are those
    of the parts that hold results, since a planned reader may never have read; a run with no
    result files is judged by all its plans."""
    readers = []
    parts = sorted(os.listdir(run))
    for part in [p for p in parts if _has_results(os.path.join(run, p))] or parts:
        plan = os.path.join(run, part, "plan.txt")
        if os.path.isfile(plan):
            with open(plan, encoding="utf-8", errors="replace") as handle:
                readers += [line.rstrip() for line in handle if _READER_LINE.fullmatch(
                    line.rstrip("\n"))]
    return bool(readers) and all(line.endswith("| not-blind") for line in readers)


def _read_run(run):
    """Whether a run folder holds reads: the summary try writes after a live run, or a
    result file of a panel or A/B run. A preview that started no reader holds neither."""
    return os.path.isfile(os.path.join(run, "SUMMARY.md")) or any(
        _has_results(os.path.join(run, part)) for part in os.listdir(run))


def _reader_test_row(tests):
    """The status row for the reader test. A run with the fake reader is not a test, and
    neither is a preview that read nothing, nor a run whose readers all failed the blindness
    check, whose scores try marks "not counted": each is named, and the step stays left until a
    run with a real reader has read the page."""
    runs = sorted(name for name in os.listdir(tests)
                  if os.path.isdir(os.path.join(tests, name))) if os.path.isdir(tests) else []
    fake = [name for name in runs if _fake_run(os.path.join(tests, name))]
    unread = [name for name in runs if name not in fake
              and not _read_run(os.path.join(tests, name))]
    not_blind = [name for name in runs if name not in fake and name not in unread
                 and _not_blind_run(os.path.join(tests, name))]
    real = [name for name in runs
            if name not in fake and name not in unread and name not in not_blind]
    if real:
        return ("reader test", "done", real[-1])
    if not_blind:
        return ("reader test", "left", "none yet (%s: failed the blindness check)"
                % not_blind[-1])
    if fake:
        return ("reader test", "left", "none yet (%s: fake reader, not a test)" % fake[-1])
    if unread:
        return ("reader test", "left", "none yet (%s: no reads, a preview)" % unread[-1])
    return ("reader test", "left", "none yet")


# ------------------------------------------------------------------ version

_CHECK_COLUMNS = ("event", "document", "version")


def _version_rows(app):
    """(rows, None) of versions.csv, each row as (event, document, vN), or (None, why the
    table cannot be used)."""
    path = os.path.join(app, storage.VERSIONS_CSV)
    if linked.leads_out_of(path, app):
        return None, "versions.csv leaves the application folder"
    if not os.path.exists(path):
        return None, "versions.csv is missing"
    try:
        header, rows = tables.read(path)
    except tables.TableError as error:
        return None, str(error)
    if any(header.count(column) != 1 for column in _CHECK_COLUMNS):
        return None, ("versions.csv does not have each of these columns once: %s"
                      % ", ".join(_CHECK_COLUMNS))
    at = [header.index(column) for column in _CHECK_COLUMNS]
    found = []
    for row in rows:
        event, document, version = [row[index] for index in at]
        # A version id is folder/document/vN/digest.
        parts = version.split("/")
        found.append((event, document, parts[-2] if len(parts) > 1 else version))
    return found, None


def _page_lines(text):
    """The non-blank lines of a version's text, trimmed, in order."""
    return [line.strip() for line in text.split("\n") if line.strip()]


def _take_back_edits(rows, document, texts):
    """(removed, added) after every take-back of this document: each {line: vN of the last
    take-back that removed or added it}. texts is {vN: text}, oldest first."""
    order = list(texts)
    lines = {ident: set(_page_lines(text)) for ident, text in texts.items()}
    rows = [(event, ident) for event, of, ident in rows if of == document]
    listed = {ident for _event, ident in rows}
    finished, removed, added = set(), {}, {}
    for event, ident in rows:
        if event == "finish":
            finished.add(ident)
        if event != "take-back" or ident not in lines:
            continue
        at = order.index(ident)
        # The row does not say which file was copied, so it may be any of these.
        copyable = [lines[one] for one in order[:at] if one in finished or one not in listed]
        if not copyable:
            continue
        parent, new = lines[order[at - 1]], lines[ident]
        gone = parent.intersection(*copyable) - new
        came = [line for line in new - parent
                if line in removed or not any(line in copy for copy in copyable)]
        removed.update(dict.fromkeys(gone, ident))
        added.update(dict.fromkeys(came, ident))
        removed = {line: by for line, by in removed.items() if line not in new}
        added = {line: by for line, by in added.items() if line in new}
    return removed, added


def _undone_edits(app, document, before, ident, table):
    """The lines that say a new version undoes an edit that came in by take-back (storage spec
    section 3). table is _version_rows(app), read before the version added its row. Nothing is
    refused or changed."""
    if ident == before:
        return []
    rows, reason = table
    if reason is not None:
        return ["take-back edits: not checked: %s" % reason]
    if before is None:
        return []
    texts = {one: text for one, text, _change, _date
             in storage.versions(os.path.join(app, document + ".md"))}
    removed, added = _take_back_edits(rows, document, texts)
    old, new = _page_lines(texts[before]), _page_lines(texts[ident])
    found = ["  back, removed in %s: %s" % (removed[line], barred.printed_path(line))
             for line in dict.fromkeys(new) if line in removed and line not in old]
    found += ["  gone, added in %s: %s" % (added[line], barred.printed_path(line))
              for line in dict.fromkeys(old) if line in added and line not in new]
    if not found:
        return []
    return (["this version undoes an edit that came in by take-back:"] + found
            + ["The version is saved; nothing is blocked. Unless the person asked for this, "
               "add a version that keeps their edit."])


def _unfilled_map_warning(app):
    """A warning while requirement-map.md holds no filled row, by status's own rule: a draft
    written before the posting's asks are matched to evidence gives the person nothing to check
    it against. It stops nothing. A map that cannot be read is left to the steps notice."""
    try:
        left = [step for step, state, _detail in _steps_before_a_draft(app) if state == "left"]
    except (ApplicationError, OSError):
        return []
    if "requirement map" not in left:
        return []
    return ["warning: %s holds no filled row: fill it, and before drafting show the person what "
            "you would add, remove and why"
            % barred.printed_path(os.path.join(_command_path(app), "requirement-map.md"))]


def _next_line(app):
    """An approved draft needs only the letter's presence and the previous finish choice."""
    named = shlex.quote(_command_path(app))
    if _letter_missing(app):
        if _finished_resume_only(app):
            return "next: track-record finish %s --no-letter" % named
        return ('next: track-record version %s letter --from FILE --change "first draft" (with no '
                'letter to send: track-record finish %s --no-letter)' % (named, named))
    return "next: track-record finish %s" % named


def add_version(app_path, document, source, change, environ):
    record, app = application(app_path, environ)
    if document not in DOCUMENTS:
        raise ApplicationError("the document is resume or letter")
    storage.refuse_versions_file_with_no_file(os.path.join(app, document + ".md"), "version")
    text = read_text(source)
    out = []
    if document == "letter":
        text, read_as = plain_letter(text)
        if read_as:
            out.append(read_as % os.path.basename(str(source)))
    _page_format(document, text, source)
    before, _text = latest(app, document)
    table = _version_rows(app)
    ident = storage.add_version(os.path.join(app, document + ".md"), text, change,
                                event="version", record=record)
    if ident == before:
        out.append("%s %s is the same text; nothing was added" % (document, ident))
    else:
        out.append("added %s version %s" % (document, ident))
    out.extend(_undone_edits(app, document, before, ident, table))
    out.extend(_check_report(record, app, document, text))
    # The text passed _page_format above, so it parses.
    out.extend(_bare_heading_warnings(document, ident, build.parse_source(text)))
    offer = approval_offer(record, app, document, ident, text)
    out.extend(offer)
    if ident != before:
        out.append("For the journey page, append one ## why entry to %s.md for each line you "
                   "changed in %s. If no reason was given, use source: not stated and omit the "
                   "reason line. See docs/guides/drafts.md." % (document, ident))
    out.append(_extract_hint(app, document, ident))
    # With lines to approve, the offer already gives the command to type next.
    if not offer:
        out.append(_next_line(app))
    out.extend(_unfilled_map_warning(app))
    if ident != before:
        trail.record_after(app, kind="change", from_=before or "none", to=ident,
                           evidence=document + ".md", why=" ".join(change.split()),
                           what="added %s version %s" % (document, ident))
    out.extend(_steps_notice(app))
    return "\n".join(out) + "\n"


def _extract_hint(app, document, ident):
    """Give claims the facts and try the full page, each in its own file."""
    path = os.path.join(_command_path(app), document + ".md")
    reader = "try --letter" if document == "letter" else "try"
    return ("For claims: %s\n"
            "This extract omits headings. The application asks approval for a name or section "
            "heading only when it holds a figure (a year or year range does not count) or a "
            "first-person sentence; read the other headings yourself.\n"
            "For %s: %s" % (storage.extract_command(path, ident, facts_only=True),
                            reader, storage.extract_command(path, ident)))


_PIPE = re.compile(r"\s*[|•◦]\s*")
_PLAIN_LETTER_HINT = (" A plain letter is read too: your name on line 1, your contact details "
                      "on the lines under it, a blank line, then the letter, with a blank line "
                      "between paragraphs. For that, each line between your name and that blank "
                      "line may hold only contact details, such as an email address, a phone "
                      "number or a town with its state (Portland, OR). A town name on its own, "
                      "or a word such as Remote, does not count: add the state or take it out. "
                      "Marks such as | [ ] or * in a paragraph also stop it.")


def plain_letter(text):
    """(text, note) for a letter written as plain text. A text that already follows the page
    format comes back unchanged with no note. Otherwise it is read by fixed rules, and the
    note says so: the lines before the first blank line are the name, then the contact lines
    (a leading "Contact:" taken off, each "|", "•" or "◦" shown as "·"); each later run of lines
    is one paragraph, its lines joined with a space as Markdown joins them; and a line that is
    only a sign-off such as "Sincerely," starts a new paragraph, blank line before it or not, and it
    and each line under it in its run are a paragraph of their own, so the name signed under
    it stays on its own line. A text these rules cannot read comes back
    unchanged, for the page-format check to refuse with its own message."""
    try:
        build.parse_source(text)
        return text, None
    except build.BuildError:
        pass
    runs, run = [], []
    for line in text.split("\n"):
        line = " ".join(line.split())
        if line:
            run.append(line)
        elif run:
            runs.append(run)
            run = []
    if run:
        runs.append(run)
    if len(runs) < 2 or len(runs[0]) < 2:
        return text, None
    head = runs[0]
    name = head[0][2:] if head[0].startswith("# ") else head[0]
    said, written = _link_labels(head[1:])
    contacts = [_CONTACT_LABEL.sub("", link, count=1) if link
                else _PIPE.sub(" · ", _CONTACT_LABEL.sub("", line, count=1)).strip(" ·")
                for line, link in zip(said, written)]
    if not name or not all(is_contact_line(line) for line in said):
        return text, None
    lines = ["# " + name] + ["Contact: " + contact for contact in contacts]
    for run in runs[1:]:
        # The sign-off may follow the last paragraph with no blank line before it: the lines
        # above it are that paragraph, and it and each line under it stand alone.
        cut = next((at for at, line in enumerate(run) if _SIGN_OFF.fullmatch(line)), len(run))
        if cut:
            lines += ["", " ".join(run[:cut])]
        for line in run[cut:]:
            lines += ["", line]
    page = "\n".join(lines) + "\n"
    if page == text:
        return text, None
    try:
        build.parse_source(page)
    except build.BuildError:
        return text, None
    where = ("line 2 as your contact line" if len(contacts) == 1 else
             "lines 2 to %d as your contact lines" % (len(contacts) + 1))
    return page, ("read %%s as a plain letter: line 1 as your name, %s, each later paragraph "
                  "on one line, and each line from the sign-off on as its own line. The new "
                  "version holds it in the page format." % where)


def _page_format(document, text, source):
    """Refuse a text that cannot become a PDF, before it is added as a version, so a refusal
    adds nothing and the command exits 2."""
    try:
        build.parse_source(text)
    except build.BuildError as error:
        raise ApplicationError(
            "%s does not follow the page format (%s); nothing was added. Fix it and "
            "run the same command again. The page format is in docs/guides/build.md.%s"
            % (os.path.basename(str(source)), error, _PLAIN_LETTER_HINT
               if document == "letter" else "")) from None


# What the claim check says when it has read nothing unapproved. It names the lines it does not
# read, and those it reads only for your refusals, so a reader does not take a passed check for a
# whole page approved.
_ALL_READ = "every line it reads is approved"
_PASSED_RESUME = ("claim check: every line it reads is approved (not read: sign-off and your name "
                  "where it repeats; read only for sentences you refused: contact-only lines, and "
                  "your name or section headings with no figure other than a year, \"I\" or "
                  "\"we\")")
_PASSED_LETTER = ("claim check: every line it reads is approved (not read: the greeting and any "
                  "date above it, sign-off, and your name where it repeats; read only for "
                  "sentences you refused: contact-only lines, and your name or section headings "
                  "with no figure other than a year, \"I\" or \"we\")")


def _bare_heading_warnings(document, ident, lines):
    """One warning for each job heading with no bullet between it and the next job or section
    heading. Only a warning: an earlier job may be listed by its heading alone, and two titles
    over one list of bullets is a common way to show a promotion, where the first one is named
    too. Revisit if that warning is noise there."""
    bare, role, bulleted = [], None, False
    for line in list(lines) + [None]:  # None closes the last job
        if line is None or line.kind in ("role", "section"):
            if role is not None and not bulleted:
                bare.append(role)
            role = line if line is not None and line.kind == "role" else None
            bulleted = False
        elif line.kind == "bullet":
            bulleted = True
    return ["warning: %s %s line %d is a job heading with no bullet under it: %s"
            % (document, ident, line.number, line.text) for line in bare]


def _check_report(record, app, document, text):
    out = []
    try:
        lines = build.parse_source(text)
    except build.BuildError as error:
        return ["page format: %s" % error]
    unapproved = claim_check(record, lines, document)
    placeholders = _placeholder_numbers(lines)
    if unapproved:
        count = unapproved_line_count(unapproved)
        out.append("claim check: %d line%s not approved yet:" % (
            count, "" if count == 1 else "s"))
        for number, reason, shown in unapproved:
            # The note on what to do with it comes with approval_offer, below.
            out.append("  line %d: the contact placeholder, not a claim" % number
                       if number in placeholders
                       else "  line %d (%s): %s" % (number, reason, shown))
    else:
        out.append(_PASSED_LETTER if document == "letter" else _PASSED_RESUME)
        noted = on_word_note(record, lines, document)
        if noted:
            out.append(noted)
    # An approved placeholder is in no list above, and finish still fails on it.
    for number in sorted(placeholders - set(row[0] for row in unapproved)):
        out.append("line %d is the contact placeholder, not a claim: %s, then add the version "
                   "again." % (number, _REPLACE_PLACEHOLDER))
    if document == "letter":
        for part, ok, where in letter_parts(lines, meta(app).get("company", "")):
            out.append("letter %s: %s (%s)" % (part, "found" if ok else "missing", where))
    return out



def _read_bytes(path):
    with open(path, "rb") as handle:
        return handle.read()


def _source_files(record):
    """The files under the record folder's sources/, as (path from the record folder with "/",
    full path), sorted, for proposals that quote the person's own documents."""
    root = os.path.join(record, "sources")
    found = []
    for here, folders, files in os.walk(root):
        folders.sort()
        for name in sorted(files):
            if not name.startswith("."):
                full = os.path.join(here, name)
                found.append((os.path.relpath(full, record).replace(os.sep, "/"), full))
    return found


_STAMP = ("# Written by track-record. An edited copy is never written over.\n"
          "# written: %s\n")


def _stamped(body):
    """A proposals file's bytes: two comment lines, which approve skips, over its entries."""
    return (_STAMP % hashlib.sha256(body).hexdigest()).encode("ascii") + body


def _as_written(data):
    """Whether a proposals file is still byte for byte what track-record wrote."""
    parts = data.split(b"\n", 2)
    return len(parts) == 3 and _stamped(parts[2]) == data


def _write_proposals(app, document, ident, data, pending=None):
    """(path, names kept) after writing ``data`` to the first proposals name that is free,
    already holds it, or is still as track-record wrote it. A file holding anything else is
    the person's and is left as it is. With ``pending``, a list, nothing is written: the write
    is added to it as (path, data, new_only) for the caller to make."""
    number, kept = 1, []
    while True:
        name = "%s-%s-proposals%s.txt" % (document, ident,
                                          "" if number == 1 else "-%d" % number)
        path = os.path.join(app, name)
        if not os.path.lexists(path):
            new_only = True
            break
        if not os.path.islink(path) and os.path.isfile(path):
            found = _read_bytes(path)
            if found == data:
                return path, kept
            if _as_written(found):
                new_only = False
                break
        kept.append(name)
        number += 1
    if pending is None:
        storage.write_new_or_replace(path, data, new_only=new_only)
    else:
        pending.append((path, data, new_only))
    return path, kept


_REPLACE_PLACEHOLDER = ("replace \"%s\" with your own contact details" % CONTACT_PLACEHOLDER)


def _placeholder_numbers(lines):
    """The numbers of the page lines that are still the contact placeholder start wrote."""
    return set(line.number for line in lines
               if line.kind == "contact" and "Contact: " + line.text == CONTACT_PLACEHOLDER)


def approval_offer(record, app, document, ident, text, pending=None):
    """Lines that offer every line not approved yet, which is word for word in a file under
    sources/, for approval in one step: a proposals file beside the versions file, one
    proposal per line with the line as its own quote, and the approve commands to list it and
    decide. A line is offered whole, as it stands on the page; nothing is shortened or split.
    The person still reads each line in the listing and gives the yes. A line under three
    words, or one already in the claims list, cannot be offered (approve.md), and is counted,
    a line you refused as a whole apart from the others. The one exception is the page's title
    line, offered at any length when a file under sources/ holds it as a title line
    (source_holds_title).
    A line repeated on the page is proposed once, because approve refuses a file that holds a
    sentence twice. A proposals file the person edited is never written over.
    Nothing is offered, and nothing is written, when every line is approved. ``pending`` is
    passed to _write_proposals, for a caller that offers lines of more than one document."""
    try:
        lines = build.parse_source(text)
    except build.BuildError:
        return []
    numbers = set(number for number, _reason, _shown in claim_check(record, lines, document))
    if not numbers:
        return []
    list_path = storage.claims_paths(record)[0]
    listed = {prepared: status
              for _n, status, prepared in claims.current_entries(list_path)} \
        if os.path.isfile(list_path) else {}
    sources, answers = [], []
    for shown, full in _source_files(record):
        (answers if statements.is_answers(full, record) else sources).append((shown, full))
    texts = {}  # each source is read and folded once, not once per line
    answer_texts = {}
    entries, short, elsewhere = [], 0, 0
    stated = 0  # lines offered as a statement with no label, from a file under sources/answers/
    named = []  # (page line number, text) of each line counted in elsewhere, in page order
    yours = []  # those of them not in the claims list, which you can propose yourself
    refused = []  # (page line number, text) of each line that is, whole, a sentence you refused
    offered, offered_lines = set(), 0
    placeholders = _placeholder_numbers(lines)
    # Every line in numbers, not only _claim_lines: a refused name, heading or contact line is
    # counted by claim_check. Refused as a whole it is listed with the lines that cannot be
    # offered; one that only holds a refused sentence can be offered, as a body line can.
    for line in lines:
        if line.number not in numbers or line.number in placeholders:
            continue
        prepared = claims.prepare(line.text)
        if prepared in offered:
            offered_lines += 1
            continue
        # A heading is refused as written or without its colon (heading_refusal_texts), so a
        # refused one is never offered, typed with its colon or not.
        if refused_whole(listed, line):
            refused.append((line.number, line.text))
            continue
        if prepared in listed or "\t" in line.text:
            elsewhere += 1
            named.append((line.number, line.text))
            continue
        brief = len(prepared.split()) < 3
        for shown, full in [] if brief and line.kind != "title" else sources:
            # A short title is quoted from a source that approve will take it from: one that
            # holds it as a title line, not merely its words.
            if brief and not source_holds_title(prepared, full):
                continue
            if full not in texts:
                texts[full] = quote_check.searchable(full)
            if quote_check.found_in(line.text, texts[full]):
                entries.append("proposed\t%s\t%s\nquote\t%s\n" % (line.text, shown, line.text))
                offered.add(prepared)
                offered_lines += 1
                break
        else:
            # Documents first. A line that only an answers file holds is offered as a statement
            # with no label, since the tool cannot know which one is true; a line under three
            # words only when it is a whole line of such a file.
            for shown, full in answers:
                if full not in answer_texts:
                    answer_texts[full] = (quote_check.searchable(full),
                                          quote_check._source_text(full, None)[0] or "")
                folded, whole = answer_texts[full]
                if (quote_check.found_in(line.text, folded)
                        and (not brief or statements.whole_line(prepared, whole))):
                    entries.append("proposed\t%s\nstatement\t%s\t%s\n"
                                   % (line.text, line.text, shown))
                    offered.add(prepared)
                    offered_lines += 1
                    stated += 1
                    break
            else:
                if brief:
                    short += 1
                    continue
                elsewhere += 1
                named.append((line.number, line.text))
                yours.append((line.number, line.text))
    out = []
    if entries:
        # Written again whenever what is offered changes (a line approved since, a file added
        # to sources/), so the file named below always holds what the counts say. A listing
        # shown from the old file no longer matches its --shown value, so approve refuses it.
        path, kept = _write_proposals(app, document, ident,
                                      _stamped("".join(entries).encode("utf-8")), pending)
        if kept:
            out.append("%s %s changes of yours, so %s kept as %s; the lines offered now are in "
                       "%s." % (" and ".join(kept), "holds" if len(kept) == 1 else "hold",
                                "it is" if len(kept) == 1 else "they are",
                                "it is" if len(kept) == 1 else "they are",
                                os.path.basename(path)))
        command = "track-record approve --proposals %s" % shlex.quote(
            os.path.join(_command_path(app), os.path.basename(path)))
        # The total is the count status prints; the part offered here is named as a part of
        # it, so the two never read as different counts of the same thing.
        total = len(numbers)
        out.append("approve in one step: %s %d line%s not approved yet %s word for word in "
                   "your own files under sources/, so %s proposed as it stands, quoting "
                   "itself, in %s. List %s with: %s" % (
                       "the" if offered_lines == total else "%d of the" % offered_lines,
                       total, "" if total == 1 else "s",
                       "is" if offered_lines == 1 else "are",
                       "it is" if len(entries) == 1 else "each is", os.path.basename(path),
                       "it" if len(entries) == 1 else "them", command))
        out.append("  It shows each line and where it is found. Read each one, then run the "
                   "same command with --shown and the value it prints, and --yes with the "
                   "numbers you approve (--yes 1,2,3), --no for any you do not.")
        if stated:
            out.append("  %d line%s on a file under sources/answers/: add its label to each "
                       "statement line in %s, then list it."
                       % (stated, " rests" if stated == 1 else "s rest", os.path.basename(path)))
    else:
        out.append("%d line%s not approved yet; none can be proposed in one step:" % (
            len(numbers), "" if len(numbers) == 1 else "s"))
    for number in sorted(placeholders & numbers):
        out.append("  line %d is the contact placeholder, not a claim: %s, then add the version "
                   "again." % (number, _REPLACE_PLACEHOLDER))
    if short:
        # The sentence on a job title is for a title typed with no "Title:" label, which would
        # otherwise be reworded away: it says how to reach the exception that approve.md
        # section 3 makes. A statement is named only where the record folder can hold one.
        plural = "" if short == 1 else "s"
        if statements.can_hold(list_path, record):
            out.append("  %d line%s under three words cannot be proposed, because approve takes "
                       "a line that short only as a Title: line that a file under sources/ "
                       "holds, or on a statement when it is a whole line of a file under "
                       "sources/answers/. For each one, delete it, or save those words as a "
                       "line of their own in a text file under sources/answers/ in your record "
                       "folder." % (short, plural))
            out.append("  If it is your town on a Contact: line, you can instead add its state "
                       "(Portland, OR), which needs no yes. Then add the version again.")
            out.append("  If one is your job title, keep it: start that line with \"Title: \" and "
                       "put it directly under your name in the version, have the same line in a "
                       "plain text file under sources/ (your résumé there if it is plain text, "
                       "or a note of your own), then add the version again.")
        else:
            out.append("  %d line%s under three words cannot be proposed, because approve takes "
                       "three words or more. For each one, delete it, or write it as a line of "
                       "three words or more. If it is your town on a Contact: line, you can "
                       "instead add its state (Portland, OR). Then add the version again. If one "
                       "is your job title, keep it: start that line with \"Title: \" and put it "
                       "directly under your name in the version, have the same line in a plain "
                       "text file under sources/ (your résumé there if it is plain text, or a "
                       "note of your own), then add the version again."
                       % (short, plural))
    if elsewhere:
        out.append("  %d line%s %s not offered: %s not word for word in a file under "
                   "sources/, or %s already in the claims list. Propose %s with a quote as "
                   "docs/guides/approve.md says, or write a note of your own under sources/; "
                   "see docs/guides/approve.md." % (
                       elsewhere, "" if elsewhere == 1 else "s",
                       "is" if elsewhere == 1 else "are", "it is" if elsewhere == 1 else
                       "they are", "it is" if elsewhere == 1 else "they are",
                       "it" if elsewhere == 1 else "them"))
        out.extend(_named_lines(named))
        out.extend(_type_it_yourself(app, yours, sources))
    if refused:
        count = len(refused)
        out.append("  %d line%s %s not offered: you refused %s. Reword or remove %s, then add "
                   "the version again." % (
                       count, "" if count == 1 else "s", "is" if count == 1 else "are",
                       "it" if count == 1 else "them", "it" if count == 1 else "them"))
        out.extend(_named_lines(refused))
    return out


def _own_line(text, sources):
    """(source name, the person's own line) when the only change from that line to the page line
    ``text`` is that each "|" is gone, as start leaves it (a page line cannot hold one outside a
    title or role line). approve takes such a line as the quote of ``text``, so the yes stays on
    words the person wrote. None otherwise. Known limit: a line changed in another way too (bold
    marks, "&") is not matched; widen it only with a signed spec that says which changes may be
    bridged, since a wider match could offer words the person did not write."""
    for name, full in sources:
        held = quote_check._source_text(full)[0]
        for raw in claims._LINE_BREAK.split(held or ""):
            own = _unbulleted(raw.strip())
            if "|" in own and "\t" not in own and " ".join(own.replace("|", " ").split()) == text:
                return name, own
    return None


def _type_it_yourself(app, yours, sources):
    """What to type for the lines ``yours``, (page line number, text) pairs that are not offered
    and not in the claims list: a proposals file of the person's own, which approve takes as it
    takes any. Nothing is written here, since the storage spec says what start's proposals file
    holds."""
    if not yours:
        return []
    path = os.path.join(_command_path(app), "own-lines.txt")
    typed, other = [], False
    for _number, text in yours[:10]:
        found = _own_line(text, sources)
        if found is None:
            other = True
            continue
        name, own = found
        typed.append("    proposed\t%s\t%s" % (barred.printed_path(text),
                                                barred.printed_path(name)))
        typed.append("    quote\t%s" % barred.printed_path(own))
    out = ["  To propose a line yourself, save a new file %s with two lines for it, the parts "
           "separated by a tab, then run: track-record approve --proposals %s"
           % (barred.printed_path(path), shlex.quote(path))]
    if typed:
        out.append("  Your own line, with its \"|\", is the quote for these:")
        out.extend(typed)
    if len(yours) > 10:
        out.append("  %d more beyond the first ten. Use the form below." % (len(yours) - 10))
    if other or len(yours) > 10:
        out.append("  For any other line, the two lines are:")
        out.append("    proposed\tTHE LINE\tsources/FILE")
        out.append("    quote\tTHE WORDS IN THAT FILE THAT BACK IT")
    return out


def _named_lines(named):
    """The list under a "not offered" line: the first ten (number, text) pairs, each long text
    cut, then how many more there are."""
    out = ["    line %d: %s" % (number, text if len(text) <= 80 else text[:80] + "...")
           for number, text in named[:10]]
    if len(named) > 10:
        out.append("    and %d more" % (len(named) - 10))
    return out


# ------------------------------------------------------------------ finish

def _final_name(app, document, person, company, ident, text, identity):
    """(markdown path, pdf path, already made) for a version's files in final/. A file takes
    the version id in its name and nothing is reused. A pair of this version already under
    the plain name is found too, and left as it is."""
    final = os.path.join(app, "final")
    base = "%s-%s-%s" % (storage.file_word(person), TITLE[document],
                         storage.file_word(company))
    plain = os.path.join(final, base + ".md")
    named = os.path.join(final, "%s-%s.md" % (base, ident))
    for markdown in (named, plain):
        pdf = markdown[:-3] + ".pdf"
        if (not os.path.islink(markdown) and not os.path.islink(pdf)
                and os.path.isfile(markdown) and os.path.isfile(pdf)
                and Path(markdown).read_bytes() == text.encode("utf-8")):
            try:
                version = pdf_read.info(Path(pdf).read_bytes()).get("CTRVersionId")
            except pdf_read.ReadError:
                continue
            if version == identity:
                return markdown, pdf, True
    pdf = named[:-3] + ".pdf"
    there = [path for path in (named, pdf) if os.path.lexists(path)]
    if not there or len(there) == 1 and _left_half(there[0], text, identity):
        return named, pdf, False
    if any(os.path.isfile(path) and not os.path.getsize(path) for path in there):
        raise ApplicationError("%s or its PDF is empty, as an interrupted run can leave it. "
                               "Delete the empty file in final/ and run finish again."
                               % os.path.basename(named))
    if named in there:
        _require_approved_markdown(named, text)
    raise ApplicationError("%s or its PDF is already there; finished files are kept. "
                           "Check the files in final/." % os.path.basename(named))


def _left_half(path, text, identity):
    """Whether the file at ``path`` is one half of this version's pair, as an interrupted run
    leaves it: the Markdown with this version's text, or a PDF that names this version. finish
    then writes the other half and leaves this one as it is."""
    if os.path.islink(path) or not os.path.isfile(path):
        return False
    try:
        data = Path(path).read_bytes()
        if path.endswith(".md"):
            return data == text.encode("utf-8")
        return pdf_read.info(data).get("CTRVersionId") == identity
    except (OSError, pdf_read.ReadError):
        return False


def _size_rows(paths):
    """[(name, bytes, KiB, sha256)] of the files to upload, each read back from disk."""
    rows = []
    for path in paths:
        data = Path(path).read_bytes()
        rows.append((os.path.basename(path), len(data), "%.1f" % (len(data) / 1024),
                     hashlib.sha256(data).hexdigest()))
    return rows


def _render_checked(staged_pdf, lines, identity, title, max_pages, notes=None):
    """Return the checks read back from disk and the digest of the rendered PDF."""
    data = build.render_pdf(lines, version_id=identity, title=title)
    storage.write_new_or_replace(staged_pdf, data)
    checks = _check_final(staged_pdf, lines, identity, max_pages, notes=notes)
    return checks, hashlib.sha256(data).hexdigest()


@contextlib.contextmanager
def _temporary_folder(**where):
    """A temporary folder, as tempfile.TemporaryDirectory, except that one which cannot be
    deleted never stops the run: a line on standard error names it. A sandbox or a drive can
    refuse the delete after the files are made, and TemporaryDirectory's own retry then calls
    itself until Python gives up. Its ignore_cleanup_errors needs Python 3.10 and names no
    folder. The line is written here, so a run that goes on to stop says it too."""
    folder = tempfile.mkdtemp(**where)
    try:
        yield folder
    finally:
        shutil.rmtree(folder, ignore_errors=True)
        if os.path.lexists(folder) and sys.stderr is not None:
            # The line must not end the run either.
            with contextlib.suppress(OSError, ValueError):
                sys.stderr.write("note: could not delete the temporary folder %s; you can delete "
                                 "it yourself\n" % barred.printed_path(folder))


def _require_approved_markdown(markdown, text):
    if (os.path.islink(markdown) or not os.path.isfile(markdown)
            or Path(markdown).read_bytes() != text.encode("utf-8")):
        raise ApplicationError("%s in final/ does not match the approved text. "
                               "All finished files are kept. Check the file before retrying."
                               % os.path.basename(markdown))


def _pdf_digest(pdf):
    if os.path.islink(pdf) or not os.path.isfile(pdf):
        raise ApplicationError("The PDF changed in final/. Check %s." % os.path.basename(pdf))
    return hashlib.sha256(Path(pdf).read_bytes()).hexdigest()


def _require_checked_pair(markdown, text, pdf, digest):
    if _pdf_digest(pdf) != digest:
        raise ApplicationError("The PDF changed in final/. Check %s." % os.path.basename(pdf))
    _require_approved_markdown(markdown, text)


def _make_final(markdown, pdf, text, lines, identity, title, max_pages, notes=None):
    """Return the checks and digest of the checked PDF. Write only missing files."""
    final = os.path.dirname(markdown)
    os.makedirs(final, exist_ok=True)
    if os.path.lexists(pdf):
        digest = _pdf_digest(pdf)
        checks = _check_final(pdf, lines, identity, max_pages, already_made=True, notes=notes)
        if all(ok for _name, ok, _detail in checks):
            if os.path.lexists(markdown):
                _require_approved_markdown(markdown, text)
            else:
                storage.write_new_or_replace(markdown, text.encode("utf-8"), new_only=True)
        return checks, digest
    with _temporary_folder(prefix=".finish-", dir=final) as stage:
        staged_pdf = os.path.join(stage, os.path.basename(pdf))
        checks, digest = _render_checked(staged_pdf, lines, identity, title, max_pages, notes=notes)
        if all(ok for _name, ok, _detail in checks):
            existing = os.path.lexists(markdown)
            if existing:
                _require_approved_markdown(markdown, text)
            # Leave a published PDF for the next run if writing the Markdown fails.
            storage.publish_new(staged_pdf, pdf)
            if not existing:
                storage.write_new_or_replace(markdown, text.encode("utf-8"), new_only=True)
        return checks, digest


def _add_pdf_row(record, app, document, ident, pair, made):
    """Record a new pair or repair a missing row. Return a notice if the PDF changed."""
    _markdown, text, pdf, digest = pair
    with storage.locked(app):
        path = os.path.join(app, storage.VERSIONS_CSV)
        if os.path.islink(path) or os.path.isdir(path):
            if made:
                return  # Existing pairs never write through a linked history.
            raise ApplicationError("Cannot record the PDF. Check versions.csv.")
        match = {
            "event": "finish", "document": document,
            "version": storage.version_id(app, document, ident, text),
            "pdf": os.path.relpath(pdf, app).replace(os.sep, "/")}
        if made and os.path.isfile(path):
            try:
                header, rows = tables.read(path)
            except tables.TableError as error:
                raise ApplicationError(str(error))
            if any(header.count(key) != 1 for key in (*match, "pdf-sha256")):
                raise ApplicationError("Cannot record the PDF. Check the columns in versions.csv.")
            expected = [(header.index(key), value) for key, value in match.items()]
            for row in rows:
                if all(row[i] == value for i, value in expected):
                    if row[header.index("pdf-sha256")] != digest:
                        return ("PDF changed since it was recorded: %s. The finish row was "
                                "kept. Check the file before sending." % os.path.basename(pdf))
                    return
            if tuple(header) != storage.VERSIONS_COLUMNS:
                raise ApplicationError("Cannot record the PDF. Check the columns in versions.csv.")
        storage.refuse_read_only(path)
        row = {
            **match,
            "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
            "pdf-sha256": digest,
            "parent": storage.version_parent(os.path.join(app, document + ".md"), ident),
            "day": storage.utc_day(),
            "posting": storage.posting_path(app, record), "tool": storage.tool_name()}
        _require_checked_pair(*pair)
        storage.add_version_row(app, row)


def _refuse_linked_list_before_finishing(app, company, ready):
    """Stop before anything is saved in final/ when versions.csv is a link or a folder and a
    new pair would add a row to it, whether or not that pair then passes its checks."""
    path = os.path.join(app, storage.VERSIONS_CSV)
    if not (os.path.islink(path) or os.path.isdir(path)):
        return
    for document, ident, text, lines in ready:
        identity = storage.version_id(app, document, ident, text)
        _markdown, _pdf, made = _final_name(app, document, lines[0].text, company, ident, text,
                                            identity)
        if not made:
            if not os.path.islink(path):
                _refuse_folder_at(path)
            _refuse("11" if os.path.isfile(path) else "12", path)


def _final_title(person, document, company):
    """The title written into a finished PDF."""
    return "%s %s %s" % (person, TITLE[document], company)


def _refuse_read_only_list_before_finishing(app, company, ready, max_pages):
    """Stop before anything is saved in final/ when versions.csv is read only and this run
    would save a new pair. Check new pairs in a temporary folder in that case. A repair
    of history alone checks writability under the lock before appending."""
    def saves_a_pair():
        for document, ident, text, lines in ready:
            identity = storage.version_id(app, document, ident, text)
            _markdown, pdf, made = _final_name(app, document, lines[0].text, company, ident, text,
                                               identity)
            if made:
                continue
            with _temporary_folder() as trial:
                checks, _digest = _render_checked(
                    os.path.join(trial, os.path.basename(pdf)), lines, identity,
                    _final_title(lines[0].text, document, company),
                    max_pages.get(document) if max_pages else None)
            if all(ok for _name, ok, _detail in checks):
                return True
        return False

    storage.refuse_read_only(os.path.join(app, storage.VERSIONS_CSV), saves_a_pair)


def finish(app_path, *, versions, max_pages, environ, no_letter=False):
    record, app = application(app_path, environ)
    _refuse_leaving_links(app, _FINISH_LINKED_FILES, "23")
    final = os.path.join(app, "final")
    _check_inside(final, record)
    if linked.leads_out_of(final, app):
        raise ApplicationError("final/ is a link that leaves the application folder. "
                               "Make it a folder inside this application and run finish again.")
    before = _finish_state(app, no_letter)
    info = meta(app)
    company = info.get("company", "")
    out = []
    problems = []
    ready = []
    offers = []
    pending = []  # the proposals files to write, once both documents have been looked at
    held = []  # the documents with a line not approved, for the next step below
    reasons = []  # why each of those lines is not approved, for the same next step
    warnings = []  # printed whether or not the run finishes; none of them stops it
    for document in DOCUMENTS:
        if no_letter and document == "letter":
            continue  # the letter is not read at all
        ident, text = latest(app, document, versions.get(document))
        if ident is None:
            problems.append("%s: no version yet; write it (docs/guides/start.md, section 2), then "
                            "add it with: track-record version %s %s --from FILE --change "
                            "\"first draft\"" % (document, shlex.quote(_command_path(app)),
                                                 document))
            continue
        try:
            lines = build.parse_source(text)
        except build.BuildError as error:
            problems.append("%s %s: page format: %s; fix that line in an edited copy, then add "
                            "it with: track-record version %s %s --from FILE --change "
                            "\"what changed\"" % (document, ident, error,
                                                  shlex.quote(_command_path(app)), document))
            continue
        warnings.extend(_bare_heading_warnings(document, ident, lines))
        # The placeholder fails whether or not someone approved its words.
        placeholders = _placeholder_numbers(lines)
        for number in sorted(placeholders):
            problems.append(
                "%s %s line %d is the contact placeholder: %s in an edited copy, then add it "
                "with: track-record version %s %s --from FILE --change \"what changed\""
                % (document, ident, number, _REPLACE_PLACEHOLDER,
                   shlex.quote(_command_path(app)), document))
        unapproved = [row for row in claim_check(record, lines, document)
                      if row[0] not in placeholders]
        for number, reason, shown in unapproved:
            problems.append("%s %s line %d is not approved (%s): %s"
                            % (document, ident, number, reason, shown))
        if unapproved:
            held.append(document)
            reasons.extend(reason for _number, reason, _shown in unapproved)
        offers.extend(approval_offer(record, app, document, ident, text, pending))
        if document == "letter":
            for part, ok, where in letter_parts(lines, company):
                if not ok:
                    problems.append("letter %s: %s missing: %s" % (ident, part, where))
        ready.append((document, ident, text, lines))
    # All are checked before any is written, so a read-only one leaves the others as they were.
    for path, _data, new_only in pending:
        if not new_only:
            storage.refuse_read_only(path)
    for path, data, new_only in pending:
        storage.write_new_or_replace(path, data, new_only=new_only)
    if problems:
        next_step = []
        if held:
            # The one next step for a line not approved.
            on_statement = statements.can_hold(storage.claims_paths(record)[0], record)
            next_step.append(
                build.next_step_for(on_statement, reasons)
                + ", then add the edited file with: track-record version %s %s --from "
                "FILE --change \"what changed\"%s" % (
                    shlex.quote(_command_path(app)), held[0],
                    "" if len(held) == 1 else " (letter in place of resume for the letter)"))
        return 1, ("Not finished: fix these first, then run finish again.\n"
                   + "".join("- %s\n" % line for line in problems)
                   + "".join("%s\n" % line for line in warnings + next_step + offers))
    _refuse_linked_list_before_finishing(app, company, ready)
    _refuse_read_only_list_before_finishing(app, company, ready, max_pages)
    if no_letter:
        out.append("letter: none, by --no-letter")
    rows = []
    upload = []
    links = []  # so a person sees where each label of a listed PDF points
    dates = []  # the dates: line of a PDF with more than one date form, printed after the table
    replaced = []  # the lines whose characters the PDF's fonts cannot show and print otherwise
    code = 0
    saved = False
    pairs = []
    for document, ident, text, lines in ready:
        person = lines[0].text
        identity = storage.version_id(app, document, ident, text)
        markdown, pdf, made = _final_name(app, document, person, company, ident, text, identity)
        page_limit = max_pages.get(document) if max_pages else None
        if made:
            digest = _pdf_digest(pdf)
            checks = _check_final(pdf, lines, identity, page_limit, already_made=True,
                                  notes=dates)
        else:
            title = _final_title(person, document, company)
            checks, digest = _make_final(markdown, pdf, text, lines, identity, title, page_limit,
                                         notes=dates)
        if all(ok for _name, ok, _detail in checks):
            pair = (markdown, text, pdf, digest)
            notice = _add_pdf_row(record, app, document, ident, pair, made)
            if notice:
                warnings.append(notice)
            pairs.append(pair)
            saved = saved or not made
        code = max(code, 0 if all(ok for _name, ok, _detail in checks) else 1)
        # A new pair that failed a check was not saved, so it has no file to list.
        upload.extend(path for path in (markdown, pdf) if os.path.isfile(path))
        if os.path.isfile(pdf):
            # The Markdown keeps the character and the PDF does not, so say on which lines.
            changed = pdf_write.replacement_report((line.number, line.text) for line in lines)
            if changed:
                replaced.append("%s %s in the PDF: %s" % (document, ident, changed.rstrip("\n")))
            links.extend("%s link: %s -> %s" % (document, barred.printed_path(line.text),
                                                barred.printed_path(line.link))
                         for line in lines if line.link)
        for name, ok, detail in checks:
            rows.append((os.path.basename(pdf), name, "OK" if ok else "FAIL", detail))
    out.append(table_text(["File", "Check", "Result", "Detail"], rows).rstrip("\n"))
    out.append("")
    if dates:
        out.extend(dates + [""])
    if warnings:
        out.extend(warnings + [""])
    if replaced:
        out.extend(replaced + [""])
    if upload:
        out.append(table_text(["File", "Bytes", "KiB", "sha256"], _size_rows(upload),
                              whole=(0, 3)).rstrip("\n"))
        out.append("")
    if links:
        out.extend(links + [""])
    for document, ident, _text, lines in ready:
        noted = on_word_note(record, lines, document)
        if noted:
            out.append("%s %s: %s" % (document, ident, noted))
    if code == 0:
        out.append("Each Markdown file matches its PDF. To make an edit, copy the Markdown "
                   "file out of final/, edit the copy, then run: track-record take-back %s FILE"
                   % _command_path(app))
    else:
        out.append("Resolve the failed checks before sending.")
    out.append("Before sending: open the posting's page again and check that it is still "
               "open and unchanged, and read its application form; each form answer is a "
               "claim too.")
    out.append(_MODEL_READERS)
    if code == 0:
        after = _finish_state(app, no_letter)
        for pair in pairs:
            _require_checked_pair(*pair)
        trail.record_after(app, kind="change", from_=before, to=after,
                           what="made the files to send from %s"
                           % ", ".join("%s %s" % (document, ident)
                                       for document, ident, _text, _lines in ready))
        # After the trail row, so the page it writes holds this run. Above the steps notice,
        # which the storage spec puts last.
        out.append("To see what was done and decided, write one page: track-record report %s --html"
                   % shlex.quote(_command_path(app)))
    if saved:
        out.extend(_steps_notice(app))
    return code, "\n".join(out) + "\n"


def _finish_state(app, no_letter=False):
    """The list uses the board's rule. A résumé-only run checks only what it makes."""
    if no_letter:
        made = _current_pdf(app, "resume")
    else:
        made = all(name for _document, name in _files_to_send(app))
    return "finished files made" if made else "in progress"


_DATE_WARNING = "(warning: more than one date form; not a finding)"  # parse._dates_line's text


def _final_words(pdf, lines, already_made):
    """Expected and extracted words, allowing older PDFs without contact separators."""
    try:
        got = _tokens(pdf_text.pdf_text(pdf))
    except (pdf_text.PdfTextError, OSError):
        got = []
    want = _tokens(pdf_write.printed(_visible(lines)))
    if already_made and want != got:
        without = _tokens(pdf_write.printed(" ".join(line.text for line in lines)))
        if without == got or chr(0xb7) not in got:
            want = without
    return want, got


def _check_final(pdf, lines, identity, max_pages, already_made=False, notes=None):
    """[(check, passed, detail)] of a finished PDF read back from disk. A PDF made in this run
    must hold the dots between contact lines; one already made may also be without them.
    When ``notes`` is a list and the PDF passes the parse check with more than one date form,
    the ``dates:`` line with the PDF's name is appended to it, for finish to print. Print only:
    the checks, the exit status and the files do not change (DEV-20261213-35, fix 5)."""
    checks = []
    with open(pdf, "rb") as handle:
        data = handle.read()
    try:
        info = pdf_read.info(data)
        checks.append(("version id in metadata", info.get("CTRVersionId") == identity,
                       identity))
    except pdf_read.ReadError as error:
        checks.append(("version id in metadata", False, str(error)))
    want_tokens, got_tokens = _final_words(pdf, lines, already_made)
    same = want_tokens == got_tokens
    detail = "%d words match" % len(want_tokens) if same else _first_difference(
        want_tokens, got_tokens)
    checks.append(("PDF text matches the Markdown", same, detail))
    code, report = build._check_pdf(pdf, lines, str(max_pages) if max_pages else None)
    if notes is not None and code == 0:
        notes.extend("%s %s" % (os.path.basename(pdf), line.strip())
                     for line in report.split("\n")
                     if line.strip().startswith("dates:") and _DATE_WARNING in line)
    checks.append(("parse%s" % (" and page budget" if max_pages else ""), code == 0,
                   "clean" if code == 0 else " ".join(
                       line.strip() for line in report.split("\n")
                       if "FAIL" in line or "DEAD" in line or "cannot run" in line
                       or line.startswith("  ") and "FAIL" in report)[:200]))
    return checks


def _first_difference(want, got):
    for index, (one, other) in enumerate(zip(want, got)):
        if one != other:
            return "word %d: expected %r, the PDF has %r" % (index + 1, one, other)
    return "the PDF has %d words where the Markdown has %d" % (len(got), len(want))


# ------------------------------------------------------------------ take-back

def take_back(app_path, edited, document, change, environ):
    record, app = application(app_path, environ)
    name = os.path.basename(str(edited))
    if document is None:
        for candidate in DOCUMENTS:
            if "-%s-" % TITLE[candidate] in name or name.lower().startswith(candidate):
                document = candidate
        if document is None:
            raise ApplicationError("cannot tell whether %s is the résumé or the letter; add "
                                   "--document resume or --document letter" % name)
    storage.refuse_versions_file_with_no_file(os.path.join(app, document + ".md"), "take-back")
    text = read_text(edited)
    out = []
    if document == "letter":
        text, read_as = plain_letter(text)
        if read_as:
            out.append(read_as % name)
    _page_format(document, text, edited)
    before, _text = latest(app, document)
    table = _version_rows(app)
    ident = storage.add_version(os.path.join(app, document + ".md"), text,
                                change or "your own edit, taken back from %s" % name,
                                event="take-back", record=record)
    if ident == before:
        out.append("%s is the same as %s %s; nothing was added" % (name, document, ident))
    else:
        out.append("took your edit back as %s version %s; the files in final/ are unchanged"
                   % (document, ident))
    out.extend(_undone_edits(app, document, before, ident, table))
    out.extend(_check_report(record, app, document, text))
    offer = approval_offer(record, app, document, ident, text)
    out.extend(offer)
    out.append("Approve any changed line, then run finish again to make new files to send.")
    if not offer:
        out.append(_next_line(app))
    out.extend(_steps_notice(app))
    return "\n".join(out) + "\n"


# ------------------------------------------------------------------ upgrade

def _legacy_claims_rows(path):
    entries, quotes, _unsourced, sentences, sources, stated = claims._read_list_and_sources(path)
    quoted = dict((number, quote) for number, _status, _source, quote in quotes)
    with open(path, "rb") as handle:
        notes = {}
        number = 0
        for line in claims._LINE_BREAK.split(handle.read().decode("utf-8-sig")):
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            fields = line.split("\t")
            if fields[0].strip().lower() in ("quote", "statement"):
                continue
            number += 1
            if len(fields) > 3:
                notes[number] = "\t".join(fields[3:])
    rows = []
    for number, status, _prepared in entries:
        rows.append([status, sentences[number], sources[number], quoted.get(number, ""),
                     notes.get(number, ""), "", "", *stated.get(number, ("", ""))])
    return rows


def _holds_exactly(path, data):
    """True when ``path`` is a regular file, not a link, whose bytes are ``data``."""
    if os.path.islink(path) or not os.path.isfile(path):
        return False
    try:
        with open(path, "rb") as handle:
            return handle.read() == data
    except OSError:
        return False


def _tell_columns(folder, layout_line=False):
    """README.md written whole when it is missing, else with the two columns told at its end.
    With ``layout_line``, its line about layout.txt is brought to the current layout too."""
    path = os.path.join(folder, "README.md")
    if not os.path.lexists(path) and _create(path, _readme().encode("utf-8")):
        return
    if not os.path.isfile(path):
        return
    with open(path, "rb") as handle:
        held = handle.read()
    data = _readme_told(held, layout_line)
    if data != held:
        storage.write_new_or_replace(path, data)


def _readme_told(held, layout_line):
    """The bytes upgrade writes for a README.md that holds ``held``."""
    data = (_with_layout_told(held) if layout_line else None) or held
    return _with_columns_told(data) or data


def _refuse_read_only_readme(folder, layout_line=False):
    """Stop, before upgrade writes anything, when README.md is read only and _tell_columns
    would change it."""
    path = os.path.join(folder, "README.md")

    def changes():
        with open(path, "rb") as handle:
            held = handle.read()
        return _readme_told(held, layout_line) != held

    storage.refuse_read_only(path, changes)


def _has_layout_line_to_change(folder):
    """Whether README.md holds the line _with_layout_told changes, for the preview. A file that
    cannot be read answers no; the run with --yes reads it again and stops there."""
    path = os.path.join(folder, "README.md")
    if not os.path.isfile(path):
        return False
    try:
        with open(path, "rb") as handle:
            return _with_layout_told(handle.read()) is not None
    except OSError:
        return False


NOT_A_FILE = "%s is not a file; nothing was changed"


def _claims_bytes(path):
    """The bytes of claims.csv, or None when nothing is at ``path``."""
    if not os.path.lexists(path):
        return None
    if not os.path.isfile(path):
        raise ApplicationError(NOT_A_FILE % path)
    try:
        with open(path, "rb") as handle:
            return handle.read()
    except OSError:
        raise ApplicationError("claims.csv cannot be read; nothing was changed")


def _two_columns_added(data):
    """For claims.csv holding ``data``, or None when there is no file: (the bytes to write, with
    the two columns at the end of its header, or None when it has both, and its number of rows).
    Every other cell and the row order stay, which is checked by reading the new table back.
    ApplicationError when nothing can be changed."""
    if data is None:
        return tables.data(list(claims.LAYOUT_COLUMNS), []), 0
    refused = "%s; nothing was changed"
    try:
        before = claims._parse_list(claims.csv_list_bytes(data))
    except claims.ListError as exc:
        raise ApplicationError(refused % exc)
    table = record_check.parse_table(data, "csv")
    header = [tables.unguard(cell) for cell in table.header]
    names = [cell.strip() for cell in header]
    rows = [[tables.unguard(cell) for cell in fields] for _number, fields in table.rows]
    for column in claims.STATEMENT_COLUMNS:
        if column in names and any(row[names.index(column)] != "" for row in rows):
            raise ApplicationError(refused % ("claims.csv already has a %s column with "
                                              "something in it" % column))
    added = [column for column in claims.STATEMENT_COLUMNS if column not in names]
    if not added:
        return None, len(rows)
    new_header = header + added
    new_rows = [row + [""] * len(added) for row in rows]
    out = tables.data(new_header, new_rows)
    back = record_check.parse_table(out, "csv")
    got = ([tables.unguard(cell) for cell in back.header],
           [[tables.unguard(cell) for cell in fields] for _number, fields in back.rows])
    if (back.reason is not None or got != (new_header, new_rows)
            or claims._parse_list(claims.csv_list_bytes(out)) != before):
        raise ApplicationError(refused % "claims.csv did not read back the same")
    return out, len(rows)


def _upgrade_columns(folder, version, yes):
    """From layout 1 to layout 2 (storage spec revision 10). claims.csv is written first, then
    README.md, and layout.txt last, so a run that stops between them is finished by running it
    again. A read-only one of the three that would be written stops the run before the first."""
    path = os.path.join(folder, storage.CLAIMS_CSV)
    _check_inside(os.path.dirname(path), folder)
    if not yes:
        _data, count = _two_columns_added(_claims_bytes(path))
        line = ("- change README.md's line about layout.txt from layout 1 to layout 2\n"
                if _has_layout_line_to_change(folder) else "")
        return 0, ("Upgrading %s would:\n"
                   "- add the columns own-statement and statement-file to record/claims.csv, "
                   "blank in each of its %d row%s\n"
                   "- change layout.txt from layout %d to layout %d\n"
                   "- add what the two columns hold to the end of README.md\n"
                   "%s"
                   "Nothing is moved or deleted. Run again with --yes to do it.\n"
                   % (folder, count, "" if count == 1 else "s", version, storage.LAYOUT_VERSION,
                      line))
    # In the order they are written; the lock below can make record/, so this comes first.
    storage.refuse_read_only(
        path, lambda: _two_columns_added(_claims_bytes(path))[0] is not None)
    _refuse_read_only_readme(folder, layout_line=True)
    storage.refuse_read_only(os.path.join(folder, storage.LAYOUT_FILE))
    with storage.locked(os.path.dirname(path)):
        # approve takes this lock too, but an editor or another program does not, so the file
        # is read again just before the write, and a file that changed or appeared meanwhile
        # is started from again. Still open: a write that lands between that last read and
        # the rename is lost.
        while True:
            read = _claims_bytes(path)
            data, _count = _two_columns_added(read)
            if data is None:
                break
            if _claims_bytes(path) == read:
                storage.write_new_or_replace(path, data)
                break
    _tell_columns(folder, layout_line=True)
    storage.write_new_or_replace(os.path.join(folder, storage.LAYOUT_FILE),
                                 storage.LAYOUT_TEXT.encode("utf-8"))
    said = "upgraded %s to layout %d; no approval changed\n" % (folder, storage.LAYOUT_VERSION)
    # upgrade writes no roles.txt (storage spec section 2), so the person is told the command
    # that does. Anything already at the name, a link or a folder included, is left unsaid.
    if not os.path.lexists(os.path.join(folder, "record", "roles.txt")):
        quoted = shlex.quote(folder)
        said += ("upgrade does not make record/roles.txt, which the roles command and claims "
                 "--placement read; to make it, run track-record setup --folder %s, which also "
                 "makes %s your record folder\n" % (quoted, quoted))
    return 0, said


def _refuse_linked_files(folder):
    """ApplicationError when record/claims.csv or README.md is a symbolic link, wherever it
    leads; claims.csv is looked at first (storage spec 7.1)."""
    for path in (os.path.join(folder, "record", "claims.csv"), os.path.join(folder, "README.md")):
        if not os.path.islink(path):
            continue
        if os.path.isfile(path):
            raise ApplicationError("%s is a link, so nothing was changed. Replace the link with "
                                   "a copy of the file it leads to, then run upgrade again" % path)
        raise ApplicationError("%s is a link that leads to no file, so nothing was changed. Get "
                               "that file back (reconnect the drive or let the cloud folder "
                               "download it), replace the link with a copy of it, then run "
                               "upgrade again" % path)


def upgrade(folder, yes, environ):
    if folder is None:
        folder, _configured = default_folder(environ)
    folder = os.path.abspath(folder)
    if not os.path.isdir(folder):
        raise ApplicationError("cannot find the record folder %s" % folder)
    storage.refuse_newer_holding(folder)
    version = storage.layout_version(folder)
    if version == storage.LAYOUT_VERSION:
        return 0, "%s already follows layout %d; nothing to do\n" % (folder,
                                                                   storage.LAYOUT_VERSION)
    _refuse_linked_files(folder)
    layout = os.path.join(folder, storage.LAYOUT_FILE)
    if version is not None and os.path.islink(layout):
        _refuse("13", layout)
    if version is not None:
        return _upgrade_columns(folder, version, yes)
    _refuse_dead_links_before_upgrade(folder)
    # Before the first write and before the list of what would be done: a table is made only
    # where nothing is, so a folder there would be passed over and the upgrade reported done.
    for name in TABLE_COLUMNS:
        _refuse_folder_at(os.path.join(folder, "record", name))
    plan = [("add", storage.LAYOUT_FILE), ("add", "README.md"), ("add", "record/"),
            ("add", "applications/")]
    converted = []
    for old, new in (("claims-list.txt", "record/claims.csv"),
                     ("approvals.tsv", "record/approvals.csv"),
                     ("terms.tsv", "record/terms.csv")):
        if os.path.isfile(os.path.join(folder, old)):
            plan.append(("copy into", "%s from %s (the original stays)" % (new, old)))
            converted.append((old, new))
            if old == "claims-list.txt":
                with open(os.path.join(folder, old), "rb") as handle:
                    comments = [line for line in handle.read().decode("utf-8", "replace")
                                .splitlines() if line.strip().startswith("#")]
                if comments:
                    plan.append(("leave", "%d comment line%s in claims-list.txt, which the CSV "
                                 "has no place for" % (len(comments),
                                                       "" if len(comments) == 1 else "s")))
    for name in ("postings", "drafts", "plans", "barred-list.txt", "tone-rules.json",
                 "ready-checks.txt"):
        if os.path.exists(os.path.join(folder, name)):
            plan.append(("keep", name))
    if not yes:
        return 0, ("Upgrading %s would:\n%s\nNothing is moved or deleted. Run again with "
                   "--yes to do it.\n" % (folder, "".join("- %s %s\n" % step
                                                         for step in plan)))
    made = {}
    for old, new in converted:
        source = os.path.join(folder, old)
        if old == "claims-list.txt":
            data = tables.data(list(claims.LAYOUT_COLUMNS), _legacy_claims_rows(source))
        elif old == "approvals.tsv":
            with open(source, "rb") as handle:
                raw = handle.read()
            body = raw.decode("utf-8-sig")
            rows = [line.split("\t") for line in claims._LINE_BREAK.split(body) if line]
            if any(len(row) != 4 for row in rows):
                raise ApplicationError("approvals.tsv has a row without four cells; nothing "
                                       "was changed")
            data = tables.data(list(claims.RECORD_COLUMNS), rows)
        else:
            with open(source, "rb") as handle:
                data = tables.convert(handle.read())
        made[new] = data
    if made.get("record/claims.csv") is not None:
        # The converted list must read back to the same entries as the original; this is
        # checked before anything is written.
        old_entries = claims.load_list(os.path.join(folder, "claims-list.txt"))
        new_entries = claims._parse_list(claims.csv_list_bytes(made["record/claims.csv"]))[0]
        if old_entries != new_entries:
            raise ApplicationError("the converted claims list did not read back the same; "
                                   "nothing was changed")
    # Every file to write is checked before the first is written: one that is already there
    # with the same bytes (an earlier attempt that stopped part way) is kept, and one that
    # holds anything else stops the upgrade before it changes anything.
    writes = []
    for new, data in made.items():
        target = os.path.join(folder, new)
        if os.path.lexists(target):
            if not _holds_exactly(target, data):
                raise ApplicationError("%s is already there and holds something else; move it "
                                       "out of the record folder, then run upgrade again; "
                                       "nothing was changed" % target)
            continue
        writes.append((target, data))
    # README.md is the one file here that upgrade changes; every other one is made new.
    _refuse_read_only_readme(folder)
    for part in ("sources", "record", "applications"):
        os.makedirs(os.path.join(folder, part), exist_ok=True)
    for target, data in writes:
        storage.write_new_or_replace(target, data, new_only=True)
    for name, columns in TABLE_COLUMNS.items():
        _create_table(os.path.join(folder, "record", name), columns)
    _tell_columns(folder)
    storage.write_new_or_replace(os.path.join(folder, storage.LAYOUT_FILE),
                                 storage.LAYOUT_TEXT.encode("utf-8"), new_only=True)
    return 0, "upgraded %s to layout %d; the earlier files are still there\n" % (
        folder, storage.LAYOUT_VERSION)
