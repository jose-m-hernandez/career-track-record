"""Bind a lock to a finished text, then check that one polish pass changed wording and nothing
the lock holds (``track-record polish lock`` and ``track-record polish compare``). Behaviour:
docs/specs/keyword-polish-checks.md, section 3.

``lock`` and ``compare`` never raise: what cannot run comes back as a ``Result`` with
``exit_code`` 2 and one line in ``error``. A lock and a pass record hold hashes, identifiers, row
counts, the day and a superseding lock's short reason, never a claim, a fact or a line of the
text. Nothing here judges whether a wording kept its meaning, and the output says so every time.

Sources are opened by ``claims`` alone, in ``claims._check_one_source``, which is given the
record root found here and tests each source against it.
"""

import datetime
import difflib
import hashlib
import itertools
import json
import os
import re
import stat
import unicodedata

try:
    import pwd
except ImportError:  # Windows has no user database, so ``polish`` refuses there.
    pwd = None

from career_track_record import change_page, claims, config, keyword_count, tables
from career_track_record.barred import Result, _cannot, printed_path
from career_track_record.keyword_count import Refusal, blank, read_text, split_lines
from career_track_record.record_check import parse_table

DECISIONS = ("changed", "no-change")
CONFIG_VARIABLES = ("CTR_CONFIG_DIR", "XDG_CONFIG_HOME")
AUTHORIZED_BY_MAX = 80
SHOWN_CHARACTERS = 200
SHOWN_LINES = 50
MEANING = ("Meaning: not checked. Matching rows and a clean claims check do not show that the "
           "wording kept the meaning; a reviewer reads each changed passage against its claim.")
NAME_THE_CLAIM = "add the claim to the reviewed-claims file and run again"
PASS_RECORDED = "a pass is already recorded on this lock"
NO_RECORD = "no record folder is set up; run track-record setup"
TOO_BROAD = ("the record folder is too broad: it is /, your home folder or a folder above it")

_CUT = " (cut)"
_HEX = "[0-9a-f]{64}"
_LOCK_HEAD = re.compile(
    r"parent-sha256: (?P<parent>%s)\nclaims-sha256: %s\nfacts-sha256: %s\ngate: clean\n"
    r"lock-day: [0-9]{4}-[0-9]{2}-[0-9]{2}\n"
    r"claims: (?P<claims>[0-9]{1,9})\nfacts: (?P<facts>[0-9]{1,9})\n"
    r"(?:supersedes: %s\nauthorized-by: [^\n]+\n)?" % (_HEX, _HEX, _HEX, _HEX))
_LOCK_ROW = re.compile(r"(claim|fact)\t([^\t]+)\t(%s)\Z" % _HEX)
_CLAIM_NUMBER = re.compile(r"[1-9][0-9]{0,8}\Z")
_ENTRY_PROBLEM = re.compile(r"(?:approved|approval withdrawn), entry #")


def _sha256(data):
    return hashlib.sha256(data).hexdigest()


def _today():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")


# ---------------------------------------------------------------- the record root (section 3.2)

def _refuse_environment(environ):
    """The config is read from its default place only, so a variable that would move it refuses
    the run, whatever its value; the line names the variable and never the value."""
    found = [name for name in CONFIG_VARIABLES if name in environ]
    if found:
        raise Refusal("the config location is set by the environment: %s" % ", ".join(found))


def _home():
    """The real path of the home folder the user database gives this account. ``HOME`` is never
    read. A test replaces ``pwd.getpwuid`` in process; nothing in the command does."""
    if pwd is None:
        raise Refusal("this system has no user database to find your home folder in")
    try:
        home = pwd.getpwuid(os.getuid()).pw_dir
    except KeyError:
        raise Refusal(NO_RECORD)
    if not os.path.isabs(home):
        raise Refusal(NO_RECORD)
    return os.path.realpath(home)


def _above_or_at(home, root):
    """Whether ``root`` is ``home`` or a folder above it, asked of the names and of the file
    system, so that another spelling of the same folder is seen for what it is."""
    here = home
    while True:
        try:
            if here == root or os.path.samefile(here, root):
                return True
        except OSError:
            pass
        parent = os.path.dirname(here)
        if parent == here:
            return False
        here = parent


def record_root():
    """The real path of the record folder that ``track-record setup`` recorded. Every source
    must be inside it. It never comes from the claims list, an option or a variable."""
    home = _home()
    place = {"CTR_CONFIG_DIR": os.path.join(home, ".config", "track-record")}
    try:
        _path, folder = config.read_config(place)
        if folder is None:
            raise Refusal(NO_RECORD)
        config.require_record_folder(folder)
        root = os.path.realpath(folder)
    except (config.ConfigError, OSError, ValueError):
        raise Refusal(NO_RECORD)
    if _above_or_at(home, root):
        raise Refusal(TOO_BROAD)
    return root


# ---------------------------------------------------------------- the files

class _Inputs(object):
    """The files of one run and the bytes read from each, so that a run can end by checking that
    what ``claims`` and check 1 read for themselves was what was hashed here."""

    def __init__(self):
        self.read = []

    def keep(self, path, what, data):
        self.read.append((path, what, data))
        return data

    def data(self, path, what):
        return self.keep(path, what, keyword_count.read_bytes(path, what))

    def text(self, path, what):
        """(bytes, text) of a UTF-8 file, hidden characters refused."""
        data, text = read_text(path, what)
        return self.keep(path, what, data), text

    def plain(self, path, what):
        """(bytes, text) of a UTF-8 file, whatever characters it holds."""
        data = self.data(path, what)
        return data, keyword_count.decode(data, path, what)

    def recheck(self):
        for path, what, data in self.read:
            if keyword_count.read_bytes(path, what) != data:
                raise Refusal("the %s changed while it was being checked: %s"
                              % (what, printed_path(path)))


def _claim_rows(path, data):
    """[(number, sha256 of the entry)] of the claims list. An entry's content is every field the
    list holds for it, its quote included, as written. ``claims`` decides what a list is."""
    try:
        listed, cells = _list_lines(path, data)
        entries = claims._parse_list(listed)[0]
    except claims.ListError as exc:
        raise Refusal(str(exc))
    content = []
    for line, own in zip(claims._LINE_BREAK.split(listed.decode("utf-8-sig")), cells):
        stripped = line.strip()
        if stripped == "" or stripped[0] == "#":
            continue
        fields = line.split("\t")
        if fields[0].strip().lower() == "quote":
            content[-1][0].append(fields)
            # A quote row's own id and facts are usually blank, and then add nothing.
            if own is not None and any(own):
                content[-1][1].append(own)
        else:
            content.append(([fields], [] if own is None else [own]))
    return [("%d" % entry[0], _digest(fields + own))
            for entry, (fields, own) in zip(entries, content)]


def _list_lines(path, data):
    """(the list in its tab-separated form, one item for each of its lines). That form leaves out
    a CSV row's id and facts cells, so the item is that pair for the line a row was written as,
    and None for the line made from its quote cell and for every line of any other list."""
    if not path.lower().endswith(".csv"):
        return data, itertools.repeat(None)
    listed = claims.csv_list_bytes(data)
    cells = []
    for row in claims._csv_cells(data, claims.LIST_COLUMNS, "claims.csv"):
        cells.append([row["id"], row["facts"]])
        if row["quote"] != "":
            cells.append(None)
    if len(cells) != listed.count(b"\n"):
        raise AssertionError("a claims.csv row was written as another number of lines")
    return listed, cells


def _digest(cells):
    return _sha256(json.dumps(cells, ensure_ascii=True).encode("ascii"))


def _fact_rows(path, data):
    """[(identifier, sha256 of the header and the row, the row's text)] of the facts table. A
    row's identifier is its first cell, and gather.md calls that column ``id``; a table that
    starts any other way is refused, so that one with no header row does not lose its first fact
    in silence, and so is one with no other column. The header is in each row's sha256 because it
    says what the row's cells mean."""
    fmt = tables.fmt_of(path)
    table = parse_table(data, fmt)
    if table.reason is not None:
        raise Refusal("the facts table cannot be used: %s: %s"
                      % (table.reason, printed_path(path)))
    clean = tables.unguard if fmt == "csv" else str
    header = [clean(cell) for cell in table.header]
    if header[0].strip().lower() != "id":
        raise Refusal("the facts table's first column is not id: %s" % printed_path(path))
    # With one column, a line of prose is a row of the right width and would be its identifier.
    if len(header) < 2:
        raise Refusal("the facts table has only the id column: %s" % printed_path(path))
    rows = []
    seen = set()
    for number, cells in table.rows:
        # A sentence on a line of its own would otherwise be read, and kept, as an identifier.
        if len(cells) != len(table.header):
            raise Refusal("facts table line %d does not have the header's number of cells"
                          % number)
        cells = [clean(cell) for cell in cells]
        name = cells[0].strip(" ")
        if name == "" or any(unicodedata.category(ch) == "Cc" for ch in name):
            raise Refusal("facts table line %d has no usable identifier" % number)
        if name in seen:
            raise Refusal("the facts table has two rows with the identifier on line %d" % number)
        seen.add(name)
        rows.append((name, _digest([header, cells]),
                     " | ".join(cell for cell in cells[1:] if cell)))
    return rows


class _Lock(object):
    def __init__(self, path, data):
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            text = ""
        refusal = Refusal("this is not a lock: %s" % printed_path(path))
        head = _LOCK_HEAD.match(text)
        rows = [_LOCK_ROW.match(line) for line in text[head.end():].split("\n")[:-1]
                ] if head and text.endswith("\n") else [None]
        if None in rows:
            raise refusal
        self.parent = head.group("parent")
        self.claims, self.facts = {}, {}
        for row in rows:
            kind, name, digest = row.groups()
            held = self.claims if kind == "claim" else self.facts
            # A second row for a name would hide the first, and a claim number is printed.
            if name in held or (kind == "claim" and not _CLAIM_NUMBER.match(name)):
                raise refusal
            held[name] = digest
        if (len(self.claims), len(self.facts)) != (int(head.group("claims")),
                                                   int(head.group("facts"))):
            raise refusal


def _refuse_second_name(path, what):
    """The pass record is named for the lock, so a lock reached by a second name would take a
    second pass. A path that cannot be looked up is left for the read to report."""
    try:
        found = os.lstat(path)
    except (OSError, ValueError):
        return
    if stat.S_ISLNK(found.st_mode) or (stat.S_ISREG(found.st_mode) and found.st_nlink > 1):
        raise Refusal("the %s is a symbolic link or has a second hard link: %s"
                      % (what, printed_path(path)))


def _reviewed_lines(text):
    """{claim number: [fact identifiers]} of the reviewed-claims file. The person's words are
    checked to be there, and are neither kept nor printed."""
    found = {}
    for number, line in enumerate(split_lines(text), 1):
        fields = line.split("\t")
        if len(fields) != 3:
            raise Refusal("reviewed-claims line %d does not have three tab-separated fields"
                          % number)
        claim = fields[0].strip(" ")
        facts = [name.strip(" ") for name in fields[1].split(",")]
        if not re.match(r"[0-9]{1,9}\Z", claim):
            raise Refusal("reviewed-claims line %d: the claim number is not a whole number"
                          % number)
        if any(blank(name) for name in facts):
            raise Refusal("reviewed-claims line %d: a fact identifier is empty" % number)
        if not fields[2].strip():
            raise Refusal("reviewed-claims line %d: the words are empty" % number)
        claim = "%d" % int(claim)
        if claim in found:
            raise Refusal("reviewed-claims line %d names a claim an earlier line names" % number)
        found[claim] = facts
    return found


# ---------------------------------------------------------------- the claims check

def _claims_check(path, list_path, controls, root):
    """(clean, findings by line, other problem lines) of ``claims`` on ``path``, run as
    ``change-page`` runs it, with the source rule added. Refusal when it cannot run."""
    result = claims.run(list_path=list_path, files=[path], controls=controls,
                        require_local_sources=True, require_approval_record=True,
                        source_root=root)
    if not result.ran:
        raise Refusal("the claims check: " + result.error[len("cannot run: "):])
    status, findings, other = change_page._parse_claims(result.text, printed_path(path))
    problems = [line for line in other if _ENTRY_PROBLEM.match(line)]
    if result.exit_code == 2:
        # DEAD, or an approved entry's source that is there and cannot be read.
        unreadable = [line for line in problems if ": source unreadable" in line]
        raise Refusal("the claims check could not finish: %s"
                      % (status if status.startswith("DEAD") else unreadable[0]))
    return result.exit_code == 0, findings, problems


# ---------------------------------------------------------------- polish lock (section 3.2)

def lock(*, parent, list_path, facts, controls, out, supersedes=None, authorized_by=None,
         environ=None):
    """Write a lock for ``parent``. ``wrote`` on the Result names it."""
    return _guarded(lambda: _lock(parent, list_path, facts, list(controls), out, supersedes,
                                  authorized_by, environ or {}))


def _guarded(work):
    try:
        return work()
    except Refusal as refusal:
        return _cannot(str(refusal))
    except Exception:
        # No traceback here, even with CTR_DEBUG: it could hold a line of the person's text.
        return _cannot("internal error")


def _check_reason(supersedes, authorized_by):
    if (supersedes is None) != (authorized_by is None):
        raise Refusal("--supersedes and --authorized-by go together")
    if authorized_by is None:
        return
    if not authorized_by.strip():
        raise Refusal("--authorized-by is empty")
    if "\n" in authorized_by or "\r" in authorized_by:
        raise Refusal("--authorized-by is more than one line")
    if len(authorized_by) > AUTHORIZED_BY_MAX:
        raise Refusal("--authorized-by is longer than %d characters" % AUTHORIZED_BY_MAX)
    try:
        authorized_by.encode("utf-8")
    except UnicodeEncodeError:
        raise Refusal("--authorized-by is not valid UTF-8")


def _need_controls(controls):
    if not controls:
        raise Refusal("a --control phrase is needed: one you know is in the text")
    keyword_count.check_controls(controls)


def _lock(parent, list_path, facts, controls, out, supersedes, authorized_by, environ):
    _refuse_environment(environ)
    _need_controls(controls)
    _check_reason(supersedes, authorized_by)
    keyword_count.refuse_existing(out, "the lock")
    inputs = _Inputs()
    parent_data, parent_text = inputs.text(parent, "parent")
    keyword_count.count_controls(keyword_count.fold(parent_text), controls, parent, "parent")
    list_data = inputs.data(list_path, "claims list")
    claim_rows = _claim_rows(list_path, list_data)
    facts_data = inputs.data(facts, "facts table")
    fact_rows = _fact_rows(facts, facts_data)
    head = ["parent-sha256: " + _sha256(parent_data), "claims-sha256: " + _sha256(list_data),
            "facts-sha256: " + _sha256(facts_data), "gate: clean", "lock-day: " + _today(),
            "claims: %d" % len(claim_rows), "facts: %d" % len(fact_rows)]
    if supersedes is not None:
        _refuse_second_name(supersedes, "superseded lock")
        old = inputs.data(supersedes, "superseded lock")
        _Lock(supersedes, old)
        head += ["supersedes: " + _sha256(old), "authorized-by: " + authorized_by]

    clean, findings, problems = _claims_check(parent, list_path, controls, record_root())
    if not clean:
        lines = ["%s:%d: %s%s: %s" % (printed_path(parent), line, kind,
                                      "" if entry is None else ", entry #%d" % entry, sentence)
                 for line, kind, entry, sentence, _close in findings] + problems
        raise Refusal("the claims check is not clean: %s%s"
                      % (lines[0], "" if len(lines) == 1 else
                         " (and %d more; track-record claims lists them)" % (len(lines) - 1)))
    inputs.recheck()
    rows = (["claim\t%s\t%s" % row for row in claim_rows]
            + ["fact\t%s\t%s" % row[:2] for row in fact_rows])
    keyword_count.create(out, "".join(line + "\n" for line in head + rows).encode("utf-8"),
                         "the lock")
    result = Result(0, True, text="locked: %d claim rows and %d fact rows, written to %s\n"
                    % (len(claim_rows), len(fact_rows), printed_path(out)))
    result.wrote = out
    return result


# ---------------------------------------------------------------- text on request (section 3.3)

def escaped(text, most=SHOWN_CHARACTERS):
    """``text`` with every control and format character, and U+2028 and U+2029, written as its
    code point, cut to ``most`` characters and marked when it is longer."""
    out = []
    length = 0
    for ch in text:
        if unicodedata.category(ch) in ("Cc", "Cf", "Zl", "Zp"):
            ch = "\\u%04X" % ord(ch) if ord(ch) <= 0xFFFF else "\\U%08X" % ord(ch)
        out.append(ch)
        length += len(ch)
        if length > most:
            while out and length > most - len(_CUT):
                length -= len(out.pop())
            return "".join(out) + _CUT
    return "".join(out)


class _Budget(object):
    """At most SHOWN_LINES lines of text in one run."""

    def __init__(self):
        self.left = SHOWN_LINES
        self.cut = False

    def take(self):
        if self.left == 0:
            self.cut = True
            return False
        self.left -= 1
        return True


def changed_text(name, lines, start, end, budget):
    """The changed lines lines[start:end] of the file called ``name``, as they are printed."""
    out = []
    for number in range(start, end):
        if not budget.take():
            break
        out.append(escaped("  %s %d: %s" % (name, number + 1, lines[number])))
    return out


def _added_line(number, names, reviewed, texts, budget):
    """The line for one added claim. ``texts`` maps a fact's identifier to its row text when the
    text was asked for; each fact's text gets an equal share of what the line has left, and the
    whole line is then at most SHOWN_CHARACTERS, its review status kept."""
    start = "claim %s added; linked facts: " % number
    end = "; reviewed: %s" % ("yes" if reviewed else "no")
    left = SHOWN_CHARACTERS - len(start) - len(end)
    shown = [escaped(name) for name in names]
    held = [name for name in names if texts and name in texts]
    if held and budget.take():
        room = (left - len(", ".join(shown))) // len(held) - 3
        shown = ["%s (%s)" % (item, escaped(texts[name], max(room, len(_CUT))).strip(" "))
                 if name in texts else item for name, item in zip(names, shown)]
    linked = ", ".join(shown) or "none named"
    if texts is not None and len(linked) > left:
        linked = linked[:left - len(_CUT)] + _CUT
    return start + linked + end


# ---------------------------------------------------------------- polish compare (section 3.3)

def compare(*, lock_path, parent, result, list_path, facts, decision, tells, controls,
            reviewed=None, table=None, posting=None, show_text=False, environ=None):
    """Check one polish pass. ``wrote`` on the Result names the pass record, or is None."""
    return _guarded(lambda: _compare(lock_path, parent, result, list_path, facts, decision,
                                     tells, list(controls), reviewed, table, posting, show_text,
                                     environ or {}))


def _span(name, start, end):
    if start == end:
        return "%s no line (after line %d)" % (name, start)
    if end - start == 1:
        return "%s line %d" % (name, end)
    return "%s lines %d to %d" % (name, start + 1, end)


def _row_changes(kind, locked, now):
    """The findings for lock rows that changed or are gone, in the lock's order."""
    found = []
    for name, digest in locked.items():
        if name not in now:
            found.append("%s %s removed" % (kind, escaped(name)))
        elif now[name] != digest:
            found.append("%s %s changed" % (kind, escaped(name)))
    return found


def _compare(lock_path, parent, result_path, list_path, facts, decision, tells, controls,
             reviewed, table, posting, show_text, environ):
    _refuse_environment(environ)
    _need_controls(controls)
    if decision not in DECISIONS:
        raise Refusal("--decision is not changed or no-change")
    if (table is None) != (posting is None):
        raise Refusal("--keyword-table and --posting go together")
    inputs = _Inputs()
    _refuse_second_name(lock_path, "lock")
    lock_data = inputs.data(lock_path, "lock")
    locked = _Lock(lock_path, lock_data)
    parent_data, parent_text = inputs.text(parent, "parent")
    if _sha256(parent_data) != locked.parent:
        raise Refusal("the parent is not the one this lock was made from: %s"
                      % printed_path(parent))
    pass_path = lock_path + ".pass"
    if os.path.lexists(pass_path):
        raise Refusal(PASS_RECORDED)
    result_data, result_text = inputs.text(result_path, "result")
    keyword_count.count_controls(keyword_count.fold(result_text), controls, result_path,
                                 "result")
    claims_now = dict(_claim_rows(list_path, inputs.data(list_path, "claims list")))
    fact_rows = _fact_rows(facts, inputs.data(facts, "facts table"))
    facts_now = dict(row[:2] for row in fact_rows)
    tells_data, tells_text = inputs.plain(tells, "tells file")
    if blank(tells_text):
        raise Refusal("the tells file is empty: %s" % printed_path(tells))
    reviewed_data, named = None, {}
    if reviewed is not None:
        reviewed_data, reviewed_text = inputs.plain(reviewed, "reviewed-claims file")
        named = _reviewed_lines(reviewed_text)
    root = record_root()
    clean, by_line, problems = _claims_check(result_path, list_path, controls, root)
    proof = None
    if table is not None:
        # Kept before check 1 reads them, so that the last reread covers them.
        inputs.text(table, "table")
        inputs.text(posting, "posting")
        proof = keyword_count.prove(table, posting, result_path, controls)

    budget = _Budget()
    out = ["lock: made from this parent, and no pass is recorded on it"]
    findings = []

    def found(lines):
        findings.extend(lines)
        out.extend(lines)

    # Step 3. Claims and facts, by identifier and content.
    changed = _row_changes("claim", locked.claims, claims_now)
    added = [name for name in claims_now if name not in locked.claims]
    out.append("claims: %d unchanged, %d added" % (len(locked.claims) - len(changed),
                                                   len(added)))
    found(changed)
    texts = dict((row[0], row[2]) for row in fact_rows) if show_text else None
    for name in added:
        out.append(_added_line(name, named.get(name, ()), name in named, texts, budget))
    unreviewed = ["claim %s added, not reviewed" % name for name in added if name not in named]
    out.extend(unreviewed)
    for name, linked in named.items():
        if name not in added:
            found(["claim %s is in the reviewed-claims file and was not added" % name])
        found(["fact %s is in the reviewed-claims file and not in the facts table"
               % escaped(fact) for fact in linked if fact not in facts_now])
    changed = _row_changes("fact", locked.facts, facts_now)
    out.append("facts: %d unchanged" % (len(locked.facts) - len(changed)))
    found(changed + ["fact %s added" % escaped(name) for name in facts_now
                     if name not in locked.facts])

    # Step 4. Changed passages. Lines are compared without their line endings.
    before, after = split_lines(parent_text), split_lines(result_text)
    passages = [code[1:] for code in
                difflib.SequenceMatcher(None, before, after, autojunk=False).get_opcodes()
                if code[0] != "equal"]
    out.append("changed passages: %d" % len(passages))
    for i, j, k, l in passages:
        out.append("%s, %s" % (_span("PARENT", i, j), _span("RESULT", k, l)))
        if show_text:
            out.extend(changed_text("PARENT", before, i, j, budget))
            out.extend(changed_text("RESULT", after, k, l, budget))
    if budget.cut:
        out.append("the rest of the text was cut: at most %d lines are printed" % SHOWN_LINES)
    same = parent_data == result_data
    out.append("decision: %s" % decision)
    if same != (decision == "no-change"):
        found(["the decision is %s and RESULT is %s PARENT"
               % (decision, "identical to" if same else "not identical to")])

    # Step 5, then the claims recheck and the keyword recount.
    out.append("tells check: recorded")
    out.append("claims recheck: %s" % ("clean" if clean else "FAIL"))
    if not clean:
        found(["claims recheck: RESULT line %d: %s" % (
            line, "no approved sentence matches" if entry is None
            else "%s, entry #%d" % (kind, entry))
            for line, kind, entry, _sentence, _close in by_line]
              + ["claims recheck: " + line for line in problems])
    if proof is None:
        out.append("keyword recount: not run")
    else:
        out.append("keyword recount: %s" % ("findings" if proof.findings else "clean"))
        out.append(proof.text.rstrip("\n"))
        findings.extend(proof.findings)

    # The lone finding that is not a failed pass (section 3.3, the ruling of 2026-12-21).
    unspent = bool(unreviewed) and not findings
    total = len(findings) + len(unreviewed)
    code = 1 if total or proof is None else 0
    out.append("findings: %d" % total)
    if unspent:
        out.append(NAME_THE_CLAIM)
    out.append("ordered checks:")
    unrun = "not run by this command"
    out.append("1. claims recheck: %s" % ("ran: clean" if clean else "ran: findings"))
    out.append("2. keyword recount: %s" % (unrun if proof is None else
                                           "ran: findings" if proof.findings else "ran: clean"))
    out.append("3. barred check: " + unrun)
    out.append("4. build: " + unrun)
    out.append(MEANING)

    inputs.recheck()
    if not unspent:
        record = ["lock-sha256: " + _sha256(lock_data), "result-sha256: " + _sha256(result_data),
                  "decision: " + decision, "tells-sha256: " + _sha256(tells_data),
                  "reviewed-sha256: " + ("none" if reviewed_data is None
                                         else _sha256(reviewed_data)),
                  "pass-day: " + _today(), "exit-status: %d" % code]
        try:
            keyword_count.write_new(pass_path,
                                    "".join(line + "\n" for line in record).encode("ascii"))
        except FileExistsError:
            raise Refusal(PASS_RECORDED)
        except (OSError, ValueError):
            raise Refusal("cannot write %s" % printed_path(pass_path))
    made = Result(code, True, text="".join(line + "\n" for line in out))
    made.wrote = None if unspent else pass_path
    return made
