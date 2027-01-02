"""Write one page that shows what a draft changed or added, which searched terms from the saved
postings the draft does not say, and some of the choices made for the person
(``track-record change-page``).

The page is put together only from what already exists: the unapproved lines that ``claims``
prints (run with --require-local-sources and --require-approval-record) and the closest approved
sentence it prints under each; the gaps and the patterns searched that ``keywords report``
prints, with, as a gap too, a term family that the draft uses only inside the sentences
``claims`` printed as not approved; the claims list and the approval record beside it
(``approvals.csv`` or ``approvals.tsv``); and the placeholder list the person's app wrote. It
never says which approved entry covers a line that passes, because ``claims`` does not say.
What it cannot show, it says it cannot show.

It writes one new file, the page, and changes nothing else. It starts no outside program: the
draft must be UTF-8 text, not a PDF. Behaviour: docs/guides/change-page.md.
"""

import os
import re

from career_track_record import (application, approve, barred, build, claims, keywords,
                                 quote_check, reader_harness, write_guard)
from career_track_record.barred import printed_path

Result = barred.Result

CLAIMS_FLAGS = "--require-local-sources --require-approval-record"
_CHECK_EXITED = ("the claims check exited 2: the draft is DEAD or a source cannot be read; "
                 "run track-record claims %s on the draft to see which" % CLAIMS_FLAGS)
_NONE_CLOSE = ("    closest approved sentence: none (more than half the words differ from every "
               "approved sentence)")
_FINDING = re.compile(r"([0-9]+): (unlisted|(proposed|refused), entry #([0-9]+)): (.*)\Z",
                      re.DOTALL)
_CLOSE = re.compile(r"    closest approved sentence, entry #([0-9]+) "
                    r"\(([0-9]+) of ([0-9]+) words differ\): (.*)\Z", re.DOTALL)
_PATTERNS = "\n\nPatterns searched:\n"
_BOM = b"\xef\xbb\xbf"

DOES_NOT_SHOW = (
    "Which approved entry covers each line that passes. `claims` does not print it, so this "
    "page does not show it.",
    "Whether any sentence is true. No command decides that.",
    "Whether a sentence answers a requirement of the posting. The keyword scan counts the terms "
    "in your term table and nothing else, so a requirement your table has no term for is not "
    "on this page.",
    "Whether your app's placeholder list is complete. No command finds a placeholder your app "
    "did not list.",
    "Who said yes. A row in `approvals.tsv` shows that a yes or no was written down, not who "
    "gave it.",
    "Old lines in a file nothing was approved from, whether your app's reasons are true, or why "
    "it ordered the draft as it did.",
)


def _cannot(message):
    return barred._cannot(message)


def _reason(error):
    """A command's own ``cannot run: X`` line, as X."""
    prefix = "cannot run: "
    return error[len(prefix):] if error.startswith(prefix) else error


def run(*, draft, list_path, controls, postings, terms, placeholders, out, environ=None,
        left_out_reasons=None):
    """Write the page for one draft. Never raises."""
    try:
        return _run(draft, list_path, list(controls), postings, terms, placeholders, out,
                    {} if environ is None else environ, left_out_reasons)
    except Exception:
        return barred.internal_error(_cannot("internal error"))


def _run(draft, list_path, controls, postings, terms, placeholders, out, environ,
         left_out_reasons=None):
    if draft.lower().endswith(".pdf"):
        return _cannot("the draft is a PDF; give the UTF-8 text extracted from it")
    refusal = _output_refusal(out, environ)
    if refusal is not None:
        return _cannot(refusal)
    listed, problem = _read_placeholders(placeholders)
    if problem is not None:
        return _cannot(problem)
    reasons = []
    if left_out_reasons is not None:
        reasons, problem = _read_reasons(left_out_reasons)
        if problem is not None:
            return _cannot(problem)

    checked = claims.run(list_path=list_path, files=[draft], controls=controls,
                         require_local_sources=True, require_approval_record=True)
    if not checked.ran:
        return _cannot("claims: " + _reason(checked.error))
    if checked.exit_code == 2:
        return _cannot(_CHECK_EXITED)
    try:
        rows = keywords.load_terms(terms)
    except keywords.KeywordError as exc:
        return _cannot("keywords: " + str(exc))
    scanned = keywords.run("report", terms=rows, postings=postings, copy=[draft])
    if not scanned.ran:
        return _cannot("keywords: " + _reason(scanned.error))
    try:
        entries, quotes, _unsourced, sentences, sources, stated = \
            claims._read_list_and_sources(list_path)
        live, _live_sentences = claims.current_entries_and_sentences(list_path)
        record = _read_record(claims.record_path(list_path))
        withdrawn = claims.withdrawn_numbers(list_path, entries, quotes, sources, stated)
    except claims.ListError as exc:
        return _cannot(str(exc))
    try:
        with open(list_path, "rb") as handle:
            list_data = handle.read()
    except OSError:
        return _cannot("the claims list cannot be read")
    with open(draft, "rb") as handle:
        # Line ends and the byte order mark as build reads a page: the page parser takes neither,
        # and a draft it refuses is matched as plain text, where a "Title:" line keeps its label.
        data = handle.read().replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    draft_text = data.decode("utf-8-sig", errors="replace")

    status, findings, other = _parse_claims(checked.text, printed_path(draft))
    unapproved_only = _unapproved_only(scanned, rows, postings, findings, draft_text)
    left_out, counts, problem = _left_out(
        list_path=list_path, list_data=list_data, reasons_path=left_out_reasons,
        reasons=reasons, live=live, sentences=sentences, quotes=quotes,
        used=_used(live, draft_text), scanned=scanned, rows=rows,
        unapproved_only=unapproved_only)
    if problem is not None:
        return _cannot(problem)
    page = _page(
        paths=(draft, list_path, postings, terms, placeholders),
        claims_status=status, findings=findings, other=other,
        scanned=scanned, listed=listed, draft_text=draft_text,
        unapproved_only=unapproved_only,
        entries=entries, quotes=quotes, sentences=sentences, sources=sources, record=record,
        stated=stated, withdrawn=withdrawn, left_out=left_out)
    if not _write(out, page.encode("utf-8")):
        return _cannot("cannot write the page")
    summary = scanned.text.split(_PATTERNS, 1)[0].rsplit("\n", 1)[-1]
    text = ("claims: %s\nkeywords: %s\nleft out: %d approved sentences, %d old lines, "
            "%d refused\npage: %s\n"
            % (status, summary, counts[0], counts[1], counts[2], printed_path(out)))
    return Result(checked.exit_code, True, text=text)


# ---------------------------------------------------------------- inputs

def _output_refusal(out, environ):
    if os.path.islink(out):
        return "the output is a link"
    if os.path.lexists(out):
        return "the output already exists"
    try:
        write_guard.recheck([out], environ)
    except write_guard.Refusal as refusal:
        return refusal.line
    return None


def _read_placeholders(path):
    """(the placeholders your app listed, None) or (None, the reason the file cannot be used).
    One placeholder per line, trimmed; blank lines and lines starting with # are skipped."""
    try:
        with open(path, "rb") as handle:
            data = handle.read()
    except (OSError, ValueError, TypeError):
        return None, "the placeholder list cannot be read"
    if data.startswith(_BOM):
        data = data[len(_BOM):]
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return None, "the placeholder list is not valid UTF-8"
    found = []
    for line in claims._LINE_BREAK.split(text):
        line = line.strip()
        if line and not line.startswith("#"):
            found.append(line)
    return found, None


def _read_reasons(path):
    """((line number, sentence, reason) for each kept line, None) or (None, the cannot-run
    message). Read like ``_read_placeholders``: blank lines and lines starting with # are
    skipped. Each kept line is the sentence, a tab, and the reason; the first tab splits it."""
    try:
        with open(path, "rb") as handle:
            data = handle.read()
    except (OSError, ValueError, TypeError):
        return None, "the left-out reasons list cannot be read"
    if data.startswith(_BOM):
        data = data[len(_BOM):]
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return None, "the left-out reasons list is not valid UTF-8"
    found = []
    for number, line in enumerate(claims._LINE_BREAK.split(text), 1):
        stripped = line.strip()
        if stripped == "" or stripped.startswith("#"):
            continue
        sentence, tab, reason = line.partition("\t")
        if not tab or reason.strip() == "":
            return None, ("%s line %d: give the sentence, a tab, and the reason"
                          % (printed_path(path), number))
        found.append((number, sentence, reason.strip()))
    return found, None


def _used(live, draft_text):
    """The numbers of the approved entries the draft uses.

    A page-format draft is parsed as a page, and each of its lines uses the approved entries the
    claim check covered on it, whether or not that line also holds an unapproved sentence. A
    plain-text draft has no such lines, so each block (a bullet or a paragraph, its wrapped lines
    joined) is one line: it uses the approved entry whose sentence it is, or else the entries the
    claim check covered on it, again whether or not it holds an unapproved sentence. In both
    forms an approved sentence sharing a line with an unapproved one still counts as used; the
    unapproved sentence is the claim check's finding, shown on the page."""
    try:
        lines = build.parse_source(draft_text)
    except build.BuildError:
        lines = None
    if lines is not None:
        # Counted with findings present, as the plain-text branch below does: the unapproved
        # sentence on a bullet is the finding, and the approved one on it still counts as used.
        used = set()
        for _number, _findings, covered in application.line_checks(live, lines, "resume"):
            used |= covered
        return used
    text = claims._LINE_BREAK.sub("\n", draft_text)
    approved = dict((prepared, number) for number, status, prepared in live
                    if status == "approved")
    used = set()
    for start, end in claims._blocks(text):
        block = text[start:end]
        if claims.prepare(block) in approved:
            used.add(approved[claims.prepare(block)])
            continue
        # Counted even when the block has findings: covered holds only approved entry numbers,
        # and an unapproved sentence beside one must not take the approved one's use away.
        for _number, _findings, covered in claims.check_lines(live, [(1, block)]):
            used |= covered
    return used


def _read_record(path):
    """The rows of the approval record (``approvals.csv`` or ``approvals.tsv``) as (date,
    decision, key), in file order; none when the file is missing. ``claims
    --require-approval-record`` has already read and accepted it."""
    if not os.path.lexists(path):
        return []
    try:
        with open(path, "rb") as handle:
            text = handle.read().decode("utf-8")
    except (OSError, ValueError):
        raise claims.ListError("cannot read " + os.path.basename(path))
    rows = []
    if path.lower().endswith(".csv"):
        cells = claims._csv_cells(text.encode("utf-8"), claims.RECORD_COLUMNS, "approvals.csv")
        return [(row["date"], row["decision"], row["key"]) for row in cells]
    for line in claims._LINE_BREAK.split(text):
        if line == "":
            continue
        fields = line.split("\t")
        if len(fields) != 4:
            raise claims.ListError("cannot read " + os.path.basename(path))
        rows.append((fields[0], fields[1], fields[2]))
    return rows


def _parse_claims(text, label):
    """(status line, findings, other lines) from what ``claims`` printed for one file.

    A finding is (line, kind, entry number or None, sentence, closest), where kind is
    ``unlisted``, ``proposed`` or ``refused`` and closest is (entry, d, w, sentence), ``none``
    or None. Other lines are the lines after the findings, as printed, without the line that
    says how the closest sentence was chosen."""
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    status = lines[0]
    findings = []
    other = []
    prefix = label + ":"
    in_findings = status.startswith("FAIL")
    for line in lines[1:]:
        if in_findings and findings and line == _NONE_CLOSE:
            findings[-1][4] = "none"
            continue
        close = _CLOSE.match(line) if in_findings and findings else None
        if close:
            findings[-1][4] = (int(close.group(1)), int(close.group(2)), int(close.group(3)),
                               close.group(4))
            continue
        found = (_FINDING.match(line[len(prefix):])
                 if in_findings and line.startswith(prefix) else None)
        if found:
            kind = "unlisted" if found.group(3) is None else found.group(3)
            entry = None if found.group(4) is None else int(found.group(4))
            findings.append([int(found.group(1)), kind, entry, found.group(5), None])
            continue
        in_findings = False
        if line != claims._METHOD:
            other.append(line)
    return status, findings, other


def _squashed(text):
    return " ".join(text.split())


def _unapproved_only(scanned, rows, postings, findings, draft_text):
    """The term families the draft uses only inside sentences that are not approved, as a dict
    of family name to the line numbers ``claims`` printed for those sentences.

    A family counts when the postings use it often enough to be a gap, the keyword scan found
    it in the draft, and every match of the term table's patterns in the draft is inside a
    sentence that ``claims`` printed as not approved. ``claims`` prints a sentence with its
    line breaks and runs of spaces as single spaces, so the draft is counted the same way."""
    if not findings:
        return {}
    total = len(keywords._list_postings(postings))
    patterns = dict((entry["family"], [v["regex"] for v in entry["variants"]])
                    for entry in keywords._build_families(rows))
    whole = _squashed(draft_text)
    found = {}
    for family in scanned.families:
        if family["gap"] or sum(family["copy"].values()) == 0:
            continue
        if not keywords._is_gap(family["demand"], total, 0):
            continue
        regexes = patterns[family["family"]]
        in_draft = sum(keywords._count(regex, whole) for regex in regexes)
        inside = 0
        lines = []
        for line, _kind, _entry, sentence, _close in findings:
            hits = sum(keywords._count(regex, _squashed(sentence)) for regex in regexes)
            if hits:
                inside += hits
                if line not in lines:
                    lines.append(line)
        if inside and inside >= in_draft:
            found[family["family"]] = lines
    return found


def _gaps(scanned, unapproved_only):
    """The term families the page lists under the searched terms the draft does not say."""
    return [f for f in scanned.families if f["gap"] or f["family"] in unapproved_only]


_NONE_LEFT = ("none: the draft uses every approved sentence",
              "none: every line in the quoted files has an approved sentence",
              "none: you have said no to no sentence")
_LEFT_TITLES = ("Approved sentences this draft does not use",
                "Old lines with no approved sentence",
                "Sentences you said no to")


def _holds(sentence, gaps, patterns):
    """The gap families whose patterns count in ``sentence``, in the gap list's order."""
    text = _squashed(sentence)
    return [family["family"] for family in gaps
            if sum(keywords._count(regex, text) for regex in patterns[family["family"]])]


def _left_out(*, list_path, list_data, reasons_path, reasons, live, sentences, quotes, used,
              scanned, rows, unapproved_only):
    """(the lines of the section, (a, b, c) the counts printed, the cannot-run message or None).

    The section comes last on the page, after the checks it reads, because it lists what those
    checks did not use. "Used" is the claim check's match, as ``find-lines`` gives it: a fact
    said in other words is not used, so it counts as left out."""
    gaps = _gaps(scanned, unapproved_only)
    patterns = dict((entry["family"], [v["regex"] for v in entry["variants"]])
                    for entry in keywords._build_families(rows))
    approved = [(number, prepared) for number, status, prepared in live if status == "approved"]
    unused = [(number, prepared) for number, prepared in approved if number not in used]
    held = dict((number, _holds(sentences[number], gaps, patterns)) for number, _p in unused)
    # Sorted on whether a gap term holds, stably: the claims list order is kept inside each group.
    unused = sorted(unused, key=lambda item: not held[item[0]])

    given = {}
    by_sentence = dict((prepared, number) for number, prepared in unused)
    for line_number, sentence, reason in reasons:
        number = by_sentence.get(claims.prepare(sentence))
        if number is None:
            return None, (0, 0, 0), ("%s line %d: this is not an approved sentence the draft "
                                     "leaves out; take the line out and run again"
                                     % (printed_path(reasons_path), line_number))
        if number in given:
            return None, (0, 0, 0), ("%s line %d: this sentence already has a reason; keep one "
                                     "and run again" % (printed_path(reasons_path), line_number))
        given[number] = reason

    approved_numbers = set(number for number, _p in approved)
    cited = {}
    for number, _status, source, quote in quotes:
        if number in approved_numbers:
            cited.setdefault(source, []).append(quote)
    # Resolved, as claims resolves it: approve's source check needs the record folder's real path.
    folder = os.path.realpath(claims._source_folder(list_path))
    # One file can be spelled two ways ("./", a link, or other letter case on a disk that ignores
    # case). Its quotes are gathered by the file itself, under the spelling the claims list gives
    # first: taken apart, each spelling lists the lines the other one covers as old.
    files = {}
    for source, source_quotes in cited.items():
        # Not a file under sources/ (an address, a record id, a path outside it, a missing
        # file) has nothing to read here, so it is skipped.
        found = approve._source_path(folder, source)
        if found is None:
            continue
        info = os.stat(found[0])
        files.setdefault((info.st_dev, info.st_ino), (source, []))[1].extend(source_quotes)
    snapshots = {}
    old = []
    for source, file_quotes in sorted(files.values()):
        # A file that is there but cannot be read gets one "could not read" line and does not
        # stop the page: the page is written from what can be read, and the line is not counted
        # as an old line.
        data, _reason = approve._read_source(folder, source, snapshots)
        covered, whole = _covered_lines(file_quotes, source, data)
        if whole is None:
            old.append((source, None, None))
            continue
        for number, text in enumerate(whole, 1):
            line = text.strip()
            if number not in covered and len(claims._words(claims.prepare(line))) >= 3:
                old.append((source, number, line))

    refused = [(number, prepared) for number, status, prepared in live if status == "refused"]
    notes = approve._refusal_notes(list_path, list_data, live)

    first = [["#%d  %s" % (number, printed_path(sentences[number]))]
             + (["    holds: " + ", ".join(held[number])] if held[number] else [])
             + (["    your app's reason: " + printed_path(given[number])]
                if number in given else [])
             for number, _p in unused]
    second = [["could not read: %s" % printed_path(source)] if number is None
              else ["%s line %d: %s" % (printed_path(source), number, printed_path(line))]
              for source, number, line in old]
    third = []
    for number, prepared in refused:
        note = notes.get(prepared)
        third.append(["#%d  %s" % (number, printed_path(sentences[number])),
                      ("    your reason: " + printed_path(note)) if note
                      else "    no reason recorded"])

    out = ["## What this draft leaves out", ""]
    empty = (not first, not second, not third)
    blocks = (first, second, third)
    for index, (title, items, none) in enumerate(zip(_LEFT_TITLES, blocks, _NONE_LEFT)):
        if index:
            out.append("")
        out.extend(["### " + title, ""])
        if empty[index]:
            out.append(none)
            continue
        body = []
        for item in items:
            if body and index != 1:
                body.append("")
            body.extend(item)
        out.extend(_fence(body))
    # The counts are the old lines only: a "could not read" line is not a line the page lists.
    old_lines = len([1 for _source, number, _line in old if number is not None])
    return out, (len(first), old_lines, len(third)), None


def _covered_lines(quotes, source, data):
    """(the line numbers that the approved quotes of one source cover, the lines of the file)
    for a source whose bytes are ``data``, or (set(), None) when no lines can be given: the
    file is unread (``data`` is None), or ``quote_check.matches`` cannot give its lines. The
    caller prints one "could not read" line for such a file and goes on with the page. The
    reason is not printed: the claims check already refuses an approved source it cannot read,
    so a file reaching this point is one it read, and a second wording would only confuse."""
    if data is None:
        return set(), None
    covered = set()
    for quote in quotes:
        found, why = approve._lines_of(quote, source, data)
        if found is None and why:
            return set(), None
        if found is not None:
            for start, end in found[3]:
                covered.update(range(found[2][start], found[2][end - 1] + 1))
    whole, _why = quote_check.matches(quotes[0], source, data=data)
    if whole is None:
        return set(), None
    return covered, whole[0]


def _lines_named(lines):
    if len(lines) == 1:
        return "line %d, a sentence" % lines[0]
    named = ", ".join("%d" % line for line in lines[:-1]) + " and %d" % lines[-1]
    return "lines %s, sentences" % named


def _write(out, data):
    """Create ``out`` (which must not exist) holding ``data``; on a failure remove the partial
    file this call created, so that no short page passes for a whole one."""
    created = False
    try:
        with reader_harness.open_new(out, True) as handle:
            created = True
            handle.write(data)
        return True
    except (OSError, ValueError):
        if created:
            try:
                os.remove(out)
            except OSError:
                pass
        return False


# ---------------------------------------------------------------- the page

def _one_line(text):
    return printed_path(" ".join(text.split()))


def _fence(lines):
    """Lines inside a text fence one backtick longer than the longest run of backticks in
    them, so a printed line cannot close it early."""
    longest = 0
    for line in lines:
        for run in re.findall("`+", line):
            longest = max(longest, len(run))
    mark = "`" * max(3, longest + 1)
    return [mark + "text"] + list(lines) + [mark]


def _code(text):
    """``text`` as one Markdown code span, so that no character in it is read as markup."""
    longest = max([len(run) for run in re.findall(r"`+", text)] or [0])
    fence = "`" * (longest + 1)
    pad = " " if (text.startswith("`") or text.endswith("`") or text == "") else ""
    return fence + pad + text + pad + fence


def _page(*, paths, claims_status, findings, other, scanned, listed, draft_text,
          unapproved_only, entries, quotes, sentences, sources, record, stated, withdrawn,
          left_out):
    draft, list_path, postings, terms, placeholders = paths
    # The approval record is the file beside the list: approvals.csv for a CSV list, else
    # approvals.tsv. The page names the file that was read, so it never names the other one.
    record_name = os.path.basename(claims.record_path(list_path))
    out = []
    add = out.append
    add("# Change page")
    add("")
    add("Draft: %s. Claims list: %s. Postings: %s. Term table: %s. Placeholder list: %s."
        % tuple(_code(printed_path(p)) for p in paths))
    add("")
    add("`track-record change-page` wrote this page from what `claims %s` and "
        "`keywords report` printed, from your claims list and `%s`, and from the "
        "placeholder list your app wrote. It runs no check of its own, and it does not say "
        "whether any sentence is true." % (CLAIMS_FLAGS, record_name))
    add("")

    add("## Sentences changed or added")
    add("")
    add("The claims check printed: %s" % _code(claims_status))
    add("")
    changed = [f for f in findings if f[1] == "unlisted" and isinstance(f[4], tuple)]
    added = [f for f in findings if f[1] == "unlisted" and not isinstance(f[4], tuple)]
    waiting = [f for f in findings if f[1] != "unlisted"]
    if not findings:
        add("No sentence in the draft is changed or added: every sentence is on your claims "
            "list%s." % ("" if withdrawn else " as approved"))
        add("")
    if changed:
        add("Changed: an approved sentence is close, and the draft's wording is not approved.")
        add("")
        for number, (line, _kind, _entry, sentence, close) in enumerate(changed, 1):
            entry, d, w, text = close
            add("%d. Line %d: %s" % (number, line, _code(sentence)))
            add("   Closest approved sentence, entry #%d, %d of %d words differ: %s"
                % (entry, d, w, _code(text)))
        add("")
    if added:
        add("Added: no approved sentence is close.")
        add("")
        for number, (line, _kind, _entry, sentence, _close) in enumerate(added, 1):
            add("%d. Line %d: %s" % (number, line, _code(sentence)))
        add("")
    if waiting:
        add("On your claims list, but not approved:")
        add("")
        for number, (line, kind, entry, sentence, _close) in enumerate(waiting, 1):
            add("%d. Line %d, %s, entry #%d: %s" % (number, line, kind, entry, _code(sentence)))
        add("")
    if findings:
        # Signed wording (card W144, item 3, 2026-12-25). It names no build or finish output
        # beyond what those commands do: they ask no yes for these lines.
        add("A line listed above that is only your name, a section heading with no figure and no "
            "\"I\" or \"we\" in it, or a line the tool reads as contact details needs nothing from "
            "you: `build` and `finish` do not ask a yes for it. The claims check on this page asks "
            "a yes for every line, these included.")
        add("")
        add("The closest approved sentence is the one with the fewest changed words. It is "
            "shown only: it approves nothing.")
        add("")
    if other:
        add("Other lines the claims check printed:")
        add("")
        out.extend(_fence(other))
        add("")

    add("## Searched terms the postings use that the draft does not say")
    add("")
    head, _sep, block = scanned.text.partition(_PATTERNS)
    summary = head.rsplit("\n", 1)[-1]
    add("The keyword scan printed: %s" % _code(summary))
    add("")
    gaps = _gaps(scanned, unapproved_only)
    if gaps:
        for family in gaps:
            name = family["family"] + (" (chosen)" if family["chosen"] else "")
            if family["gap"]:
                add("- %s: in %d%% of the postings, 0 times in the draft"
                    % (_code(name), family["percent"]))
            else:
                add("- %s: in %d%% of the postings, and in the draft only in %s you have not "
                    "approved" % (_code(name), family["percent"],
                                  _lines_named(unapproved_only[family["family"]])))
    else:
        add("No gap: no term family that the postings use is missing from the draft or found "
            "in it only in sentences you have not approved.")
    add("")
    add("A gap is a term family that the keyword scan found in at least %d%% of the postings "
        "and that the draft either does not use or uses only in sentences you have not "
        "approved. The keyword scan's own line above counts only the first kind."
        % keywords.GAP_PERCENT)
    add("")

    add("## Choices made for you")
    add("")
    add("### Terms searched")
    add("")
    add("These are the patterns of your term table, as the keyword scan printed them. The "
        "tool chose none of them.")
    add("")
    out.extend(_fence([line for line in block.split("\n") if line]))
    add("")

    add("### Placeholders")
    add("")
    if listed:
        add("Your app listed these placeholders. The page shows whether each text is in the "
            "draft; it cannot show whether the list is complete.")
        add("")
        for text in listed:
            where = "in the draft" if text in draft_text else "not in the draft"
            add("- %s: %s" % (_code(printed_path(text)), where))
    else:
        add("Your app's placeholder list is empty: it listed no placeholder.")
    add("")

    add("### How old résumé lines were split into claims")
    add("")
    by_entry = dict((number, "withdrawn" if number in withdrawn else status)
                    for number, status, _prepared in entries)
    quoted = dict((number, quote) for number, _status, _source, quote in quotes)
    groups = []
    seen = {}
    for number, _status, source, quote in quotes:
        key = (source, quote)
        if key not in seen:
            seen[key] = []
            groups.append(key)
        seen[key].append(number)
    if groups:
        add("Each quote from an old file, with the sentences on your claims list that were "
            "made from it.")
        add("")
        for number, key in enumerate(groups, 1):
            source, quote = key
            add("%d. %s, in %s" % (number, _code(_one_line(quote)), _code(printed_path(source))))
            for entry in seen[key]:
                add("   - entry #%d, %s: %s"
                    % (entry, by_entry[entry], _code(_one_line(sentences[entry]))))
        add("")
    else:
        add("No entry on your claims list has a quote.")
        add("")
    unquoted = [number for number, _status, _prepared in entries
                if number not in quoted and number not in stated]
    if unquoted:
        add("Entries with no quote, so no old line to show:")
        add("")
        for number in unquoted:
            add("- entry #%d, %s: %s"
                % (number, by_entry[number], _code(_one_line(sentences[number]))))
        add("")

    if stated:
        add("### Statements, not quotes from a document")
        add("")
        for number in sorted(stated):
            label, words = claims.split_label(stated[number][0])
            add("- entry #%d, %s: %s, on %s: %s"
                % (number, by_entry[number], _code(_one_line(sentences[number])), label,
                   _code(_one_line(words))))
        add("")

    add("### What was approved")
    add("")
    keys = {}
    # The two rows of one withdrawal of a statement entry show as one: the second, under the
    # three-value key, is passed over when it follows the first.
    seconds = {}
    for number, _status, prepared in entries:
        source, quote = sources[number], quoted.get(number, "")
        key = claims.record_key(prepared, source, quote, stated.get(number))
        keys[key] = number
        if number in stated:
            seconds[claims.record_key(prepared, source, quote)] = key
    before = None
    shown_rows = []
    for row in record:
        date, decision, key = row
        second = (decision == "withdrawn" and key in seconds
                  and before == (date, decision, seconds[key]))
        before = row
        if not second:
            shown_rows.append(row)
    if record:
        add("Each row of `%s`, in file order:" % record_name)
        add("")
        unmatched = 0
        refused = 0
        for date, decision, key in shown_rows:
            number = keys.get(key)
            if number is None and decision == "withdrawn" and key in seconds:
                number = keys[seconds[key]]
            if number is None:
                if decision == "refused":
                    refused += 1
                else:
                    unmatched += 1
                continue
            add("- %s, %s, entry #%d: %s" % (_code(printed_path(date)), decision, number,
                                              _code(_one_line(sentences[number]))))
        if refused:
            add("- %d refused %s: a refused entry is written to your claims list without its"
                " source and quote, so this page cannot say which refused entry %s"
                % (refused, "row" if refused == 1 else "rows",
                   "it is" if refused == 1 else "each is"))
        if unmatched:
            add("- %d %s for a sentence, source or quote that is not on your claims list now"
                % (unmatched, "row" if unmatched == 1 else "rows"))
        add("")
    else:
        add("`%s` holds no row." % record_name)
        add("")

    add("## What this page does not show")
    add("")
    for line in DOES_NOT_SHOW:
        # The tuple keeps the .tsv name; the page names the record this run read, not the old one.
        add("- " + line.replace("approvals.tsv", record_name))
    # Last on the page: the section reads what the checks above did not use, so it ends the page.
    add("")
    out.extend(left_out)
    return "\n".join(out) + "\n"
