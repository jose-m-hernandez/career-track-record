"""List the approved lines that hold a word, and the saved versions that used each one.

The behaviour is stated in docs/specs/find-lines.md. Nothing here writes a file or opens a
connection. Which entries count is claims.current_entries; which entries a version used is
application.line_checks, the claim check that ``version`` runs.
"""

import os
import unicodedata

from career_track_record import application, barred, build, claims, storage
from career_track_record.barred import printed_path


class CannotRun(Exception):
    """The search cannot run; the message is one line."""


def _is_word(ch):
    return barred._is_word_char(ch) or unicodedata.category(ch).startswith("M")


def _matcher(word):
    """A test of one folded sentence for ``word`` (spec section 4)."""
    wanted = claims.prepare_control(word)
    starts_with = wanted.endswith("*")
    if starts_with:
        wanted = wanted[:-1]
    if not wanted:
        raise CannotRun("--word needs a word or phrase, not an empty one or only *")
    before = _is_word(wanted[0])
    after = not starts_with and _is_word(wanted[-1])

    def matches(sentence):
        at = sentence.find(wanted)
        while at >= 0:
            end = at + len(wanted)
            if not (before and at > 0 and _is_word(sentence[at - 1])
                    or after and end < len(sentence) and _is_word(sentence[end])):
                return True
            at = sentence.find(wanted, at + 1)
        return False

    return matches


def _versions(path):
    """[(id, text)] of a versions file, [] when there is none, None when it cannot be read."""
    if not os.path.lexists(path):
        return []
    # Checked before the file is opened, so a FIFO cannot hang the run.
    if not os.path.isfile(path):
        return None
    try:
        found = storage.versions(path)
        if not found:
            # start writes v1 into resume.md, so one with no version has lost it, empty or not.
            if os.path.basename(path) == "resume.md":
                return None
            # Text that holds no version is not a versions file.
            with open(path, "rb") as handle:
                if handle.read().decode("utf-8-sig").strip():
                    return None
    except (storage.StorageError, OSError, ValueError):
        return None
    return [(ident, text) for ident, text, _change, _date in found]


def _passed(entries, text, document):
    """The numbers of the entries because of which some line of this text passes the claim
    check, or None when the text breaks the page format."""
    try:
        lines = build.parse_source(text)
    except build.BuildError:
        return None
    used = set()
    for _number, findings, covered in application.line_checks(entries, lines, document):
        if not findings:
            used |= covered
    return used


def _scan(folder, entries):
    """(uses, unread): {entry number: {application: {document: [ids]}}} over every saved
    version, and the files and versions that could not be read."""
    uses = {}
    unread = []
    top = os.path.join(folder, "applications")
    names = sorted(os.listdir(top)) if os.path.lexists(top) else []
    for name in names:
        app = os.path.join(top, name)
        if os.path.isdir(app):
            try:
                os.listdir(app)
            except OSError:
                unread.extend("%s/%s.md" % (name, document)
                              for document in application.DOCUMENTS)
                continue
        if not os.path.isfile(os.path.join(app, "posting.md")):
            continue
        for document in application.DOCUMENTS:
            found = _versions(os.path.join(app, document + ".md"))
            if found is None:
                unread.append("%s/%s.md" % (name, document))
                continue
            for ident, text in found:
                used = _passed(entries, text, document)
                if used is None:
                    unread.append("%s/%s.md %s" % (name, document, ident))
                    continue
                for number in used:
                    uses.setdefault(number, {}).setdefault(name, {}).setdefault(
                        document, []).append(ident)
    return uses, unread


def _left_out(not_in, folder, environ, entries):
    """(application name, résumé version id, entries it uses) for ``--not-in``."""
    record, app = application.application(not_in, environ, folder)
    top = os.path.join(folder, "applications")
    if os.path.realpath(os.path.dirname(app)) != os.path.realpath(top):
        raise CannotRun("%s is not an application in this record folder" % not_in)
    name = os.path.basename(app)
    found = _versions(os.path.join(app, "resume.md"))
    if not found:
        raise CannotRun("the résumé of %s cannot be read" % name)
    ident, text = found[-1]
    used = _passed(entries, text, "resume")
    if used is None:
        raise CannotRun("the résumé of %s cannot be read: %s breaks the page format"
                        % (name, ident))
    return name, ident, used


def run(words, not_in, folder, environ):
    """(exit status, standard output). ``not_in`` and ``folder`` may be None."""
    matchers = [_matcher(word) for word in words]
    if folder is None:
        folder = application.default_folder(environ)[0]
    storage.refuse_newer_holding(folder)
    if not os.path.isdir(folder):
        raise CannotRun("there is no record folder at %s" % folder)
    storage.layout_version(folder)
    list_path = storage.claims_paths(folder)[0]
    if not os.path.isfile(list_path):
        raise CannotRun("there is no claims list in the record folder %s; have your AI app "
                        "propose sentences, approve them with track-record approve, then run "
                        "again" % folder)
    entries, sentences = claims.current_entries_and_sentences(list_path)
    approved = [number for number, status, _prepared in entries if status == "approved"]
    held = []
    for number in approved:
        sentence = claims.prepare_control(sentences[number])
        if any(matches(sentence) for matches in matchers):
            held.append(number)
    left = _left_out(not_in, folder, environ, entries) if not_in is not None else None
    uses, unread = _scan(folder, entries)
    listed = [number for number in held if left is None or number not in left[2]]
    out = ["%d of %d approved lines hold: %s"
           % (len(listed), len(approved), ", ".join(printed_path(word) for word in words))]
    if not approved:
        out.append("no line is approved yet: approve one, then search again "
                   "(docs/guides/approve.md)")
    if held and left is not None:
        out.append("left out, already in %s resume %s: %d"
                   % (printed_path(left[0]), left[1], len(held) - len(listed)))
    if listed:
        out.append("")
    for number in listed:
        out.append("#%d  %s" % (number, printed_path(sentences[number])))
        for name, documents in sorted(uses.get(number, {}).items()):
            out.append("    %s: %s" % (printed_path(name), "; ".join(
                "%s %s" % (document, ", ".join(documents[document]))
                for document in application.DOCUMENTS if document in documents)))
        if number not in uses:
            out.append("    not used in a version that could be read" if unread
                       else "    not used in a saved version")
    out.extend("could not read: %s" % printed_path(item) for item in unread)
    return (1 if unread else 0), "".join(line + "\n" for line in out)
