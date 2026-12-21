"""Ready check: whether each required pre-send check has a recorded result or a stated skip.

The behaviour is stated in docs/specs/ready.md. In short: read the ``## Checks`` section of
one sheet, look for each required name, refuse empty and placeholder values, values that start with
fail, failed, fails, not passed or did not pass, a Fresh reader result that starts with
inconclusive or preview, and skips without a reason, check the Resume and Attachment files the
section names, and run the barred check over the sheet and those files when a
barred list is configured; when none is, the verdict line says the check did not run. A Resume or
Attachment line outside the section is a problem, and its file is not opened. Markdown emphasis
characters are not read when a value is judged. The verdict line also says, without changing the
verdict, when the section has no Resume line, when the sheet's Status says not sent, and how many
Hold lines it holds (draft revision 3). A READY verdict is followed by one line saying what it
means. It records and writes nothing, and it cannot judge whether a check was done well.

Exit 0 is ready, 1 not ready, 2 cannot judge. Nothing is ready by default."""

import collections
import hashlib
import os
import re

from career_track_record import barred
from career_track_record.barred import printed_path

DEFAULT_NAMES = ("Claims", "Wording", "Keywords", "Fresh reader")
NAMES_FILE = "ready-checks.txt"
SUMS_FILE = "SHA256SUMS"
FILE_NAMES = ("resume", "attachment")

_LINE_BREAK = re.compile(r"\r\n|\r|\n")
_FIRST_WORD = re.compile(
    r"(?:tbc|tbd|todo|pending|running|n/a|not\s+(?:run|yet|done|checked))(?!\w)")
_NOT_DONE = re.compile(r"not\s+done(?!\w)")
_PLACEHOLDERS = frozenset(["", "?", "??", "???", chr(0x2026), "-", "na", "none", "xxx"])
_MEANS = "READY means the checks are recorded, not that the sheet may be sent."
_UNCHECKED = "; barred: NOT CHECKED (no list configured)"
_MARKS = str.maketrans("", "", "*_`~")  # removed from the copy of a value that is judged
_ENDS = "*_`~ "  # stripped from the ends only of the skip reason that is printed
_FAILED = re.compile(r"(?:fail|failed|fails|not\s+passed|did\s+not\s+pass)(?!\w)")
_FRESH_READER = "fresh reader"
_NOT_A_PASS = re.compile(r"(?:inconclusive|preview)(?!\w)")  # Fresh reader only (draft rev. 2)
_SKIPPED = re.compile(r"skipped(?!\w)")
_SKIP = re.compile(r"skipped\s*(?::(?P<reason>.*)|[\s.]*)\Z", re.IGNORECASE)
_SUM_LINE = re.compile(r"([0-9a-fA-F]{64}) [ *](.+)")
# Draft revision 3: what the verdict line says besides the verdict. None changes a verdict.
_NO_RESUME = "; resume: NOT CHECKED (no Resume line in ## Checks)"
_NOT_SENT = re.compile(r"not\s+sent(?!\w)")
_STATUS = "status"
_HOLD = "hold"

Entry = collections.namedtuple("Entry", "name key value")


class _Cannot(Exception):
    """No verdict is possible. The message is one line."""


def held(path):
    """True when something is at ``path``, a dangling link included. A place that cannot be
    looked into is not the same as an absent file: it counts as held, so the read fails."""
    try:
        os.lstat(path)
    except (FileNotFoundError, NotADirectoryError):
        return False
    except (OSError, ValueError):
        return True
    return True


def _read_bytes(path):
    """The bytes of a regular file, or None. A pipe or a device is never opened."""
    try:
        if not os.path.isfile(path):
            return None
        with open(path, "rb") as handle:
            return handle.read()
    except (OSError, ValueError):
        return None


def _decoded(data):
    """The lines of UTF-8 bytes, a byte-order mark dropped. Raises UnicodeDecodeError."""
    text = data.decode("utf-8")
    if text.startswith(chr(0xFEFF)):
        text = text[1:]
    return _LINE_BREAK.split(text)


def _read_names(path):
    if path is None:
        return list(DEFAULT_NAMES)
    data = _read_bytes(path)
    if data is None:
        raise _Cannot("ready: cannot read %s" % NAMES_FILE)
    try:
        lines = _decoded(data)
    except UnicodeDecodeError:
        raise _Cannot("ready: %s is not UTF-8" % NAMES_FILE)
    names = collections.OrderedDict()
    for line in lines:
        name = line.strip()
        if name == "" or name.startswith("#"):
            continue
        if name.casefold() in FILE_NAMES:
            raise _Cannot("ready: %s may not name Resume or Attachment" % NAMES_FILE)
        names.setdefault(name.casefold(), name)
    if not names:
        raise _Cannot("ready: %s names no check" % NAMES_FILE)
    return list(names.values())


def _read_sheet(path):
    """(the result lines of every ``## Checks`` section, the names of the Resume and Attachment
    lines outside them, the captured sheet bytes, the notes the verdict line carries)."""
    data = _read_bytes(path)
    if data is None:
        raise _Cannot("ready: cannot read the sheet: %s" % printed_path(path))
    try:
        lines = _decoded(data)
    except UnicodeDecodeError:
        raise _Cannot("ready: the sheet is not UTF-8: %s" % printed_path(path))
    entries = []
    outside = []
    inside = False
    not_sent = False
    holds = 0
    for line in lines:
        if line.rstrip() == "## Checks":
            inside = True
        elif line.startswith("# ") or line.startswith("## "):
            inside = False
        elif line.startswith("- "):
            name, colon, value = line[2:].partition(":")
            name = name.strip()
            if not (colon and name):
                continue
            label = name.translate(_MARKS).strip().casefold()
            holds += label == _HOLD
            not_sent |= label == _STATUS and _says_not_sent(value)
            if inside:
                entries.append(Entry(name, name.casefold(), value.strip()))
            elif name.casefold() in FILE_NAMES:
                outside.append(name)
        else:
            name, colon, value = line.partition(":")
            not_sent |= bool(colon) and name.translate(_MARKS).strip().casefold() == _STATUS \
                and _says_not_sent(value)
    return entries, outside, data, (not_sent, holds)


def _says_not_sent(value):
    """True when a Status value starts with the words "not sent", read as a result is."""
    plain = value.translate(_MARKS).strip().casefold().rstrip(".").strip()
    return _NOT_SENT.match(plain) is not None


def _wholly_inside(value, opening, closing):
    """True when the first character opens a bracket that the last character closes."""
    if not (value.startswith(opening) and value.endswith(closing)):
        return False
    depth = 0
    for position, char in enumerate(value):
        if char == opening:
            depth += 1
        elif char == closing:
            depth -= 1
            if depth == 0:
                return position == len(value) - 1
    return False


def is_placeholder(value):
    """True for an empty value and for each placeholder form of the spec."""
    plain = value.strip().casefold().rstrip(".").strip()
    return (plain in _PLACEHOLDERS or _FIRST_WORD.match(plain) is not None
            or _wholly_inside(plain, "<", ">") or _wholly_inside(plain, "[", "]"))


def _sums_agree(label, folder, name, digest):
    """True when ``folder`` has no SHA256SUMS or it lists ``name`` with ``digest``."""
    sums = os.path.join(folder, SUMS_FILE)
    if not held(sums):
        return True
    broken = _Cannot("ready: %s beside the %s file is unreadable or malformed"
                     % (SUMS_FILE, label))
    data = _read_bytes(sums)
    if data is None:
        raise broken
    try:
        lines = _decoded(data)
    except UnicodeDecodeError:
        raise broken
    listed = False
    for line in lines:
        if line.strip() == "":
            continue
        match = _SUM_LINE.fullmatch(line)
        if match is None:
            raise broken
        if match.group(2) == name and match.group(1).lower() == digest:
            listed = True
    return listed


def _file_problems(label, path, captured):
    """The problems of one existing regular file."""
    problems = []
    real = os.path.realpath(path)
    if any("superseded" in part.casefold() for part in real.split(os.sep)):
        problems.append("%s: the file is in a superseded location" % label)
    # The folder the sheet names and the folder the file is really in; one and the same
    # unless the path is a link.
    places = [(os.path.dirname(path) or os.curdir, os.path.basename(path)),
              (os.path.dirname(real), os.path.basename(real))]
    if not any(held(os.path.join(folder, SUMS_FILE)) for folder, _name in places):
        return problems
    if path not in captured:
        captured[path] = _read_bytes(path)
    data = captured[path]
    if data is None:
        raise _Cannot("ready: cannot read the %s file" % label)
    digest = hashlib.sha256(data).hexdigest()
    if not all([_sums_agree(label, folder, name, digest) for folder, name in places]):
        problems.append("%s: %s beside the file does not list it with its current sha256"
                        % (label, SUMS_FILE))
    return problems


def _judge(sheet, names, list_path, controls):
    """(exit code, standard output)."""
    required = _read_names(names)
    entries, outside, data, (not_sent, holds) = _read_sheet(sheet)
    captured = {sheet: data}
    counts = collections.OrderedDict()
    for entry in entries:
        counts.setdefault(entry.key, [entry.name, 0])[1] += 1

    problems = ["%s: no result line" % printed_path(name)
                for name in required if name.casefold() not in counts]
    problems += ["%s: %d lines in the Checks section" % (printed_path(name), count)
                 for name, count in counts.values() if count > 1]
    problems += ["%s: this line is outside ## Checks; move it into that section"
                 % printed_path(name) for name in outside]
    skips = []
    skipped = set()
    files = []
    for entry in entries:
        shown = printed_path(entry.name)
        words = entry.value.translate(_MARKS).strip()  # a path is used as written, never this
        skip = _SKIP.match(words)
        if entry.key in FILE_NAMES:
            if is_placeholder(entry.value):
                problems.append("%s: the value is empty or a placeholder" % shown)
                continue
            path = os.path.expanduser(entry.value)
            path = os.path.join(os.path.dirname(sheet), path)
            if not os.path.isfile(path):
                problems.append("%s: not an existing regular file" % shown)
                continue
            files.append(path)
            problems += _file_problems(shown, path, captured)
        elif skip is not None:
            reason = (skip.group("reason") or "").strip()
            if is_placeholder(reason):
                problems.append("%s: a skip needs a reason" % shown)
                continue
            # Judged on the copy above; printed from the value, so inner marks stay.
            reason = entry.value.strip(_ENDS).partition(":")[2].strip().strip(_ENDS)
            skips.append("SKIP  %s: %s" % (shown, printed_path(reason)))
            skipped.add(entry.key)
        elif _SKIPPED.match(words.casefold()):
            problems.append("%s: a skip needs a reason" % shown)
        elif _FAILED.match(words.casefold()):
            problems.append("%s: the result says it failed" % shown)
        elif entry.key == _FRESH_READER and _NOT_A_PASS.match(words.casefold()):
            problems.append("%s: the result is inconclusive or a preview, not a pass" % shown)
        elif not words:
            problems.append("%s: the value is empty" % shown)
        elif _NOT_DONE.match(words.casefold()):
            problems.append("%s: the check is still incomplete" % shown)
        elif is_placeholder(words):
            problems.append("%s: the value is empty or a placeholder" % shown)

    unchecked = ""  # ends either verdict line when the barred check did not run
    if list_path is None:
        barred_text = "barred: not run (no list configured)\n"
        unchecked = _UNCHECKED
    else:
        for path in files:
            if path not in captured:
                captured[path] = _read_bytes(path)
        result = barred.run(list_path=list_path, files=[sheet] + files, controls=controls,
                            min_chars=1, captured=captured, require_regular_list=True)
        if not result.ran:
            raise _Cannot(result.error[len("cannot run: "):])
        if result.exit_code not in (0, 1):
            dead = [line for line in result.text.split("\n") if line.startswith("DEAD  ")]
            raise _Cannot("barred: %s" % (dead[0] if dead else "no verdict"))
        barred_text = result.text
        if result.exit_code == 1:
            problems.append("barred: wording from your list was found")

    # What the sheet says that ready does not judge: said before the barred ending, so that
    # ending stays last.
    notes = ""
    if "resume" not in counts:
        notes += _NO_RESUME
    if not_sent:
        notes += "; status: NOT SENT"
    if holds:
        notes += "; on hold (%d Hold line%s)" % (holds, "" if holds == 1 else "s")
    lines = ["FAIL  %s" % problem for problem in problems] + skips
    text = "".join(line + "\n" for line in lines) + barred_text
    if problems:
        return 1, text + "NOT READY  %s: %d problems%s%s\n" % (
            printed_path(sheet), len(problems), notes, unchecked)
    count = sum(1 for name in required if name.casefold() in skipped)
    return 0, text + "READY  %s: %d required checks recorded, %d skipped%s%s\n%s\n" % (
        printed_path(sheet), len(required) - count, count, notes, unchecked, _MEANS)


def run(*, sheet, names, list_path, controls):
    """A barred.Result. ``names`` is the path of the required-names file, or None for the
    default names; ``list_path`` is the barred list, or None when none is configured."""
    try:
        code, text = _judge(sheet, names, list_path, list(controls))
    except _Cannot as reason:
        return barred.Result(2, False, error="cannot run: %s" % reason)
    except KeyboardInterrupt:
        return barred.Result(2, False, error="cannot run: ready: interrupted")
    except Exception:
        return barred.internal_error(
            barred.Result(2, False, error="cannot run: ready: internal error"))
    return barred.Result(code, True, text=text)
