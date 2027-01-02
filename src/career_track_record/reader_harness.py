"""The harness that the reader commands share: ``track-record ab`` and ``track-record panel``.

Both commands freeze a plain-text plan and its inputs by hash, write a run folder of reads,
run the built-in fake reader inside the tool or a live reader (a command the user names)
through ``ab_reader_command``, and score the replies into a numbered result file. This module
holds the parts that are the same for both: the plan-file syntax, the freeze file and its
checks, the run folder and its errors, the live-reader preview and read, the read loop with
its spend ceiling and run log, the reply-field splitter, and the tail of every result.

What a plan means, how the fake reader answers, and how replies are scored stay in each
command's own module. Nothing here starts a program: that is ``ab_reader_command`` alone.
"""

import collections
import contextlib
import difflib
import hashlib
import os
import re
import shlex
import shutil
import stat
import sys
import tempfile
from fractions import Fraction

from career_track_record import ab_reader_command, barred, pdf_text

# File names inside a read folder, and in the run folder. Every use goes through these.
READ_POSTING = "POSTING.txt"
READ_PROMPT = "PROMPT.txt"
READ_REPLY = "REPLY.txt"
READ_STDERR = "STDERR.txt"
READS_DIR = "reads"
KEY_FILE = "key.txt"
RUN_LOG = "run-log.txt"
RESULT_STEM = "result-"
FREEZE_SUFFIX = ".freeze"
PROMPT_LABEL = "PROMPT.txt (built into the tool)"
FAKE = "fake"
DEFAULT_READ_TIMEOUT = 600

VALIDITY_LINE = ("validity: the readers are models standing in for human screeners, and that "
                 "stand-in has not been checked against human ratings. Reads from one model "
                 "and prompt may not be independent, so each p-value assumes independence "
                 "and may be too small.")

# Everything printed that came from an argument, a file name or a file's contents goes through
# this one function (the one ``tone`` and ``barred`` print paths with), so that no value can
# split a line or hide in an invisible character.
show = barred.printed_path

NAME = re.compile(r"[A-Za-z0-9-]+\Z")
INTEGER = re.compile(r"[0-9]+\Z")
SIGNED = re.compile(r"-?[0-9]+\Z")
READ_K = re.compile(r"read ([0-9]+)\Z")
QUOTED = r'"(.+)"'
LINE_BREAK = re.compile(r"\r\n|\r|\n")
_SPACES = re.compile(r"[ \t]+")
_WHOLE = re.compile(r"-?[0-9]+\Z")
_PROGRAM_LINE = re.compile(r"reader-program: ([A-Za-z0-9-]+) ([1-9][0-9]*) "
                           r"([0-9a-fA-F]{64}|none)\Z")


class Result(object):
    """What a call produced. ``text`` is what the command prints; ``error`` holds the
    problem lines joined with a line feed, without a final one."""

    def __init__(self, exit_code, ran, text="", error="", stopped=None, warnings="",
                 refusal=None):
        self.exit_code = exit_code
        self.ran = ran
        self.text = text
        self.error = error
        # Lines the command writes to standard error although the call succeeded (freeze
        # uses it for a reader whose program cannot be found), each ending in a line feed.
        self.warnings = warnings
        # The escaped reason when the run stopped early (the command writes it to standard
        # error as one ``cannot run: stopped: <reason>`` line), else None.
        self.stopped = stopped
        # One line, without a line feed, that the command prints as it is (it already carries
        # its own ``refused: `` or ``cannot run: ``) instead of the ``cannot run: `` form of
        # ``error``: the record-folder check of the series file. None for every other result.
        self.refusal = refusal

    def __repr__(self):
        return "Result(exit_code=%r, ran=%r, error=%r)" % (
            self.exit_code, self.ran, self.error)


class Reader(object):
    """A reader. ``command`` is the word ``fake`` or the text of a live command."""

    def __init__(self, name, command=FAKE, not_blind=False, cost=1, group=None, family=None):
        self.name = name
        self.command = command
        self.not_blind = not_blind
        self.cost = cost
        self.group = group
        self.family = family

    @property
    def kind(self):
        return "fake" if self.command == FAKE else "live"


# ------------------------------------------------------------------ the plan file

class PlanError(Exception):
    """The plan file cannot be used. ``problems`` is a list of one-line messages."""

    def __init__(self, problems):
        Exception.__init__(self, "; ".join(problems))
        self.problems = list(problems)


class ParseState(object):
    """State of one parse: the problems found so far, each with its plan line number."""

    def __init__(self):
        self.problems = []

    def bad(self, number, message):
        self.problems.append("plan line %d: %s" % (number, message))

    def fields(self, number, text):
        """The trimmed fields of an item line, or None (a problem is recorded) if one is empty."""
        parts = [part.strip() for part in text.split(" | ")]
        if any(not part for part in parts):
            self.bad(number, "an empty field")
            return None
        return parts

    def integer(self, number, key, text, minimum=0):
        if not INTEGER.match(text) or int(text) < minimum:
            what = "a positive whole number" if minimum else "a whole number, 0 or more"
            self.bad(number, "%s must be %s" % (key, what))
            return None
        return int(text)

    def signed(self, number, key, text):
        if not SIGNED.match(text):
            self.bad(number, "%s must be a whole number" % key)
            return None
        return int(text)

    def pattern(self, number, text, flags=0):
        try:
            re.compile(text, flags)
        except re.error:
            self.bad(number, "not a valid pattern: %s" % show(text))
            return False
        return True


def short(text):
    """Text from the plan as it is shown in a message: cut to 40 characters, then escaped."""
    return show(text if len(text) <= 40 else text[:40] + "...")


def plan_text(path):
    """The text of a plan file. Raises PlanError when it cannot be read or is not UTF-8."""
    try:
        with open(path, "rb") as handle:
            data = handle.read()
    except (OSError, ValueError):
        raise PlanError(["cannot read the plan: %s" % show(os.path.basename(path))])
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        raise PlanError(["the plan is not valid UTF-8: %s" % show(os.path.basename(path))])


def structure(state, text, list_keys, scalar_keys):
    """(scalars, lists): scalars maps a key to (line, value), lists a key to [(line, item)].

    Each line is ``key: value``; a list value is one item per indented line under its key.
    Blank lines and lines starting with ``#`` are ignored; an unknown or repeated key is a
    problem."""
    scalars, lists = {}, {}
    seen = set()
    current = None
    for number, raw in enumerate(LINE_BREAK.split(text), 1):
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if raw[0] in " \t":
            if current is None:
                state.bad(number, "an indented line that belongs to no key")
            elif current in scalar_keys:
                state.bad(number, "%s takes one value on its own line, not a list" % current)
            elif current in list_keys:
                lists[current].append((number, stripped))
            continue
        key, colon, value = stripped.partition(":")
        key, value = key.strip(), value.strip()
        if not colon:
            state.bad(number, "not a key: value line")
            current = None
            continue
        if key not in list_keys and key not in scalar_keys:
            state.bad(number, "unknown key %s" % short(key))
            current = "?"
            continue
        if key in seen:
            state.bad(number, "the key %s is given twice" % key)
            current = "?"
            continue
        seen.add(key)
        current = key
        if key in list_keys:
            lists[key] = []
            if value:
                state.bad(number, "%s is a list: write its items on indented lines" % key)
        elif not value:
            state.bad(number, "%s needs a value" % key)
        else:
            scalars[key] = (number, value)
    return scalars, lists


def parse_readers(state, items, family=False):
    """The Readers of a plan's ``readers`` items: ``<name> | <command>``, then optionally
    ``not-blind``, ``cost <n>`` and ``reader-group <name>``, once each, in any order. A live command must split into words
    and name an absolute path or a program looked up on PATH. With ``family`` a reader may
    also carry ``family <name>``, once, stored lower-cased."""
    readers, names = [], set()
    for number, item in items:
        parts = state.fields(number, item)
        if parts is None:
            continue
        if len(parts) < 2:
            state.bad(number, "a reader is written: name | command")
            continue
        name, command = parts[0], parts[1]
        if not NAME.match(name):
            state.bad(number, "a name holds letters, digits and - only: %s" % short(name))
            continue
        if name in names:
            state.bad(number, "the reader %s is named twice" % name)
            continue
        not_blind, cost, ok = False, 1, True
        seen_cost = False
        group = None
        kin = None
        for extra in parts[2:]:
            if extra == "not-blind" and not not_blind:
                not_blind = True
            elif extra.startswith("cost ") and not seen_cost:
                seen_cost = True
                got = state.integer(number, "cost", extra[5:].strip())
                if got is None:
                    ok = False
                else:
                    cost = got
            elif extra.startswith("reader-group ") and group is None:
                got = extra[13:].strip()
                if NAME.match(got):
                    group = got
                else:
                    state.bad(number, "a name holds letters, digits and - only: %s"
                              % short(got))
                    ok = False
            elif family and extra.startswith("family ") and kin is None:
                got = extra[7:].strip()
                if NAME.match(got):
                    kin = got.lower()
                else:
                    state.bad(number, "a family is one token of letters, digits and -: %s"
                              % short(got))
                    ok = False
            elif family:
                state.bad(number, "a reader's extra fields may be not-blind, cost <n>, "
                          "reader-group <name> and family <name>, each at most once: %s"
                          % short(extra))
                ok = False
            else:
                state.bad(number, "a reader's extra fields may be not-blind, cost <n> and "
                          "reader-group <name>, each at most once: %s" % short(extra))
                ok = False
        if command != FAKE:
            try:
                words = shlex.split(command)
                if not words:
                    raise ValueError("empty")
            except ValueError:
                state.bad(number, "the reader command cannot be split into words")
                ok = False
            else:
                if "/" in words[0] and not os.path.isabs(words[0]):
                    state.bad(number, "the reader program must be an absolute path or a "
                              "name looked up on PATH: %s" % short(words[0]))
                    ok = False
        if ok:
            names.add(name)
            readers.append(Reader(name, command, not_blind, cost if command != FAKE else 1,
                                  group, kin))
    return readers


def rule_extras(state, number, extras, reads, strengths=()):
    """(strength, read number, ok) from the fields after a fake-reader rule: ``[| strength]
    [| read <k>]`` (``[| read <k>]`` alone when ``strengths`` is empty). Either value is None
    when absent. ``ok`` is False, with a problem recorded, on a field that is neither or a
    read outside 1 to ``reads``."""
    strength, on_read = None, None
    for index, extra in enumerate(extras):
        match = READ_K.match(extra)
        if extra in strengths and strength is None and on_read is None and index == 0:
            strength = extra
        elif match and on_read is None and index == len(extras) - 1:
            on_read = int(match.group(1))
        else:
            what = "come [| strength] [| read <k>]" if strengths else "comes [| read <k>]"
            state.bad(number, "after the rule %s: %s" % (what, short(extra)))
            return None, None, False
    if on_read is not None and not 1 <= on_read <= reads:
        state.bad(number, "read %d is outside the arm's reads (1 to %d)" % (on_read, reads))
        return None, None, False
    return strength, on_read, True


# ------------------------------------------------------------------ files and hashes

class Unreadable(Exception):
    pass


class RunFolderError(Exception):
    """A file in the run folder could not be read or written. ``name`` is relative to the run
    folder and ``line`` is the one line the command prints (after ``cannot run: ``)."""

    def __init__(self, action, name, reason):
        Exception.__init__(self, "cannot %s %s: %s" % (action, name, reason))
        self.action = action
        self.name = name
        self.reason = reason

    @property
    def line(self):
        return "cannot %s %s: %s" % (self.action, show(self.name), show(self.reason))


def reason_of(exc):
    return getattr(exc, "strerror", None) or exc.__class__.__name__


def relative(folder, path):
    return os.path.relpath(path, folder)


# A file a command creates anew is opened so that a link standing at its path is never
# followed: exclusive create, and no following of a link at the last component.
NEW_FILE_FLAGS = (os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0))


def open_new(path, binary, **text_options):
    """Open ``path``, which must not exist, for writing, never following a link at its last
    component. Text is UTF-8 with the line ends left as written. Raises OSError (a name in
    use is a FileExistsError, as ``open(path, "x")`` raised it)."""
    descriptor = os.open(path, NEW_FILE_FLAGS, 0o666)
    try:
        if binary:
            return os.fdopen(descriptor, "wb")
        return os.fdopen(descriptor, "w", **text_options)
    except BaseException:
        os.close(descriptor)
        raise


def write_new(folder, path, data, taken=False):
    """Create ``path`` (which must not exist) holding ``data``, text or bytes. Any OSError is a
    RunFolderError, except that with ``taken`` a name already in use is raised as it is."""
    try:
        if isinstance(data, bytes):
            with open_new(path, True) as handle:
                handle.write(data)
        else:
            with open_new(path, False, encoding="utf-8", newline="") as handle:
                handle.write(data)
    except FileExistsError:
        if taken:
            raise
        raise RunFolderError("write", relative(folder, path), "File exists")
    except OSError as exc:
        raise RunFolderError("write", relative(folder, path), reason_of(exc))


def read_bytes(folder, path):
    try:
        with open(path, "rb") as handle:
            return handle.read()
    except OSError as exc:
        raise RunFolderError("read", relative(folder, path), reason_of(exc))


def listdir(folder, path):
    try:
        return os.listdir(path)
    except OSError as exc:
        raise RunFolderError("read", relative(folder, path), reason_of(exc))


def folder_of(plan_path):
    return os.path.dirname(os.path.abspath(plan_path))


def sha256_file(path):
    try:
        with open(path, "rb") as handle:
            digest = hashlib.sha256()
            for chunk in iter(lambda: handle.read(65536), b""):
                digest.update(chunk)
            return digest.hexdigest()
    except (OSError, ValueError):
        return None


def sha256_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def validate_prompt(plan_path, plan, fields):
    """Return the digest of the validated bytes or raise a plan-line error."""
    if plan.prompt is None:
        return None
    path = os.path.join(folder_of(plan_path), plan.prompt)
    prefix = "plan line %d: prompt file %s" % (plan.prompt_line, show(plan.prompt))
    if not os.path.isfile(path):
        raise PlanError([prefix + " is missing or is not a regular file"])
    try:
        data = read_bytes(folder_of(plan_path), path)
    except RunFolderError as exc:
        raise PlanError([prefix + ": " + exc.line])
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        raise PlanError([prefix + " is not UTF-8"])
    if not text.strip():
        raise PlanError([prefix + " is empty"])
    missing = [field for field in fields
               if not re.search(r"(?<![\w-])" + re.escape(field) + r"(?![\w-])", text)]
    if missing:
        raise PlanError([prefix + " must mention " + ", ".join(missing)])
    return hashlib.sha256(data).hexdigest()


def frozen_prompt_bytes(folder, label, recorded):
    """Use the same checked bytes for every read, including after a concurrent edit."""
    data = read_bytes(folder, os.path.join(folder, label))
    if hashlib.sha256(data).hexdigest() != recorded[label]:
        raise RunFolderError("read", label, "changed since the freeze")
    return data


def unique_inputs(items):
    """The (label, path) pairs with each label kept once, in first-seen order."""
    seen = set()
    unique = []
    for label, path in items:
        if label not in seen:
            seen.add(label)
            unique.append((label, path))
    return unique


def freeze_files(folder):
    return sorted(n for n in listdir(folder, folder) if n.endswith(FREEZE_SUFFIX))


def reply_files(folder):
    """The reply files the run folder holds, as reads/<arm>/<k>/REPLY.txt."""
    found = []
    reads = os.path.join(folder, READS_DIR)
    if os.path.isdir(reads):
        for arm in sorted(listdir(folder, reads)):
            arm_dir = os.path.join(reads, arm)
            if not os.path.isdir(arm_dir):
                continue
            for number in sorted(listdir(folder, arm_dir)):
                if os.path.isfile(os.path.join(arm_dir, number, READ_REPLY)):
                    found.append("%s/%s/%s/%s" % (READS_DIR, arm, number, READ_REPLY))
    return found


def freeze(plan_path, parse, inputs, prompt_digest, prompt_forms=(), record_lines=(),
           file_prompt_digest=None, program_check=None):
    """Read the plan with ``parse``, hash it and every input ``inputs(plan, plan_path)`` names
    (ordered (label, path) pairs), and write the freeze file beside it. Every plan problem is
    found here. ``prompt_digest`` is the sha256 of the command's built-in prompt.
    ``prompt_forms`` are further (label, digest) pairs written after the prompt's own line,
    and ``record_lines`` are lines written after them. Plans with a prompt file use its
    ordinary input hash instead of built-in hashes. ``file_prompt_digest`` is the hash
    of the bytes checked by ``validate_prompt``. An optional ``program_check`` returns
    problems for the reader fingerprints that would be written."""
    try:
        return _freeze(plan_path, parse, inputs, prompt_digest, prompt_forms, record_lines,
                       file_prompt_digest, program_check)
    except RunFolderError as exc:
        return Result(2, False, error=exc.line)


def _freeze(plan_path, parse, inputs, prompt_digest, prompt_forms, record_lines,
            file_prompt_digest, program_check):
    try:
        plan = parse(plan_path)
    except PlanError as exc:
        return Result(2, False, error="\n".join(exc.problems))
    folder = folder_of(plan_path)
    hashes = input_hashes(inputs(plan, plan_path))
    problems = missing_inputs(hashes)
    prompt = getattr(plan, "prompt", None)
    if prompt is not None and dict(hashes).get(prompt) != file_prompt_digest:
        problems.append("changed while freezing: %s" % show(prompt))
    if getattr(plan, "replicate_of", None) is not None:
        problems += replicate_problems(plan_path, plan, hashes, parse)
    if prompt is None:
        hashes.append((PROMPT_LABEL, prompt_digest))
        hashes.extend(prompt_forms)
    for name in freeze_files(folder):
        problems.append("a freeze file already exists: %s (one plan per folder, so put %s in "
                        "its own folder)" % (show(name), show(os.path.basename(plan_path))))
    for name in reply_files(folder):
        problems.append("the run folder already holds a reply: %s" % show(name))
    if problems and program_check is None:
        return Result(2, False, error="\n".join(problems))
    name = os.path.basename(plan_path) + FREEZE_SUFFIX
    readers = plan.readers
    commands = {reader.name: reader_arguments(reader) for reader in readers
                if reader.kind == "live"}
    programs = {name: reader_programs(args) for name, args in commands.items()}
    if program_check is not None:
        problems = program_check(programs) + problems
    if problems:
        return Result(2, False, error="\n".join(problems))
    write_new(folder, os.path.join(folder, name),
              "".join("%s  %s\n" % (digest, label) for label, digest in hashes)
              + "".join("%s\n" % line for line in record_lines)
              + "".join("reader-program: %s %d %s\n" % (reader, number, digest)
                        for reader, words in programs.items()
                        for number, digest in words.items()))
    return Result(0, True, text="freeze written: %s\n" % show(name),
                  warnings=reader_warnings(readers, commands, programs))


def input_hashes(inputs):
    return [(label, sha256_file(path) if os.path.isfile(path) else None)
            for label, path in inputs]


def missing_inputs(hashes):
    return ["missing input: %s" % show(label) for label, digest in hashes if digest is None]


def reader_arguments(reader):
    """Resolve word 1 to the path used for hashing and launching, or to None."""
    program, *arguments = shlex.split(reader.command)
    if os.path.isabs(program):
        # Keep the executable's spelling for readers that depend on argv[0].
        path = program
    else:
        path = shutil.which(program)
        # Preserve components such as a symlink followed by ".." from the PATH entry.
        if path is not None and not os.path.isabs(path):
            path = os.path.join(os.getcwd(), path)
    return [path, *arguments]


def reader_programs(args):
    """Fingerprints keyed by the 1-based word positions in a live reader's command."""
    program, *arguments = args
    digest = sha256_file(program) if program is not None and os.path.isfile(program) else None
    recorded = {1: digest or "none"}
    for number, word in enumerate(arguments, 2):
        if not os.path.isabs(word):
            continue
        # Not os.path.isfile: it says False both for "no such file" and for a refused look-up,
        # and a script behind a folder that cannot be entered must still get its line, as one
        # that cannot be read does (reader-ab.md, "New behaviour", rule 4). The cost: what is
        # behind such a folder cannot be told apart, so any word there is recorded as "none".
        try:
            mode = os.stat(word).st_mode
        except PermissionError:
            recorded[number] = "none"
        except (OSError, ValueError):
            pass  # no such file, or a word the system cannot look up: it names no file
        else:
            if stat.S_ISREG(mode):
                recorded[number] = sha256_file(word) or "none"
    return recorded


def program_changes(reader, programs, args=None):
    """One refusal reason per changed word, in command order."""
    frozen = programs.get(reader.name)
    if reader.kind == "fake" or not frozen:
        return []
    current = reader_programs(reader_arguments(reader) if args is None else args)
    return ["changed since the freeze: reader %s program (word %d)" % (reader.name, number)
            for number in sorted(frozen.keys() | current.keys())
            if frozen.get(number) != current.get(number)]


def program_result_lines(readers, programs):
    for reader in readers:
        if reader.kind == "fake":
            continue
        words = programs.get(reader.name)
        if not words:
            yield "reader-program %s: not recorded" % reader.name
            continue
        for number, digest in sorted(words.items()):
            description = "not found at freeze" if digest == "none" else "sha256 " + digest
            yield "reader-program %s word %d: %s" % (reader.name, number, description)


def reader_warnings(readers, commands, programs):
    """Warn about unusable programs, missing scripts and unreadable file arguments."""
    lines = []
    for reader in readers:
        if reader.command == FAKE:
            continue
        words = shlex.split(reader.command)
        program, found = words[0], None
        if os.path.isabs(program):
            if not os.path.isfile(program):
                found = "the program does not exist: %s" % show(program)
            elif not os.access(program, os.X_OK):
                found = "the program is not executable: %s" % show(program)
        elif commands[reader.name][0] is None:
            found = "the program is not on PATH: %s" % show(program)
        if found is None and programs[reader.name][1] == "none":
            found = "the program cannot be read: %s" % show(program)
        if found is None:
            for number, word in enumerate(words[1:], 2):
                # A word recorded "none" that isfile cannot see had its look-up refused: it may
                # well exist, and the loop below says it cannot be read.
                if (os.path.isabs(word) and word.endswith(".py") and not os.path.isfile(word)
                        and programs[reader.name].get(number) != "none"):
                    found = "the script does not exist: %s" % show(word)
                    break
        if found is not None:
            lines.append("warning: reader %s: %s; a live run would fail on it\n"
                         % (reader.name, found))
        for number, digest in programs[reader.name].items():
            if number > 1 and digest == "none":
                lines.append("warning: reader %s: word %d cannot be read: %s; "
                             "a live run may fail on it\n"
                             % (reader.name, number, show(words[number - 1])))
    return "".join(lines)


def _without_replicate_line(data):
    """The plan's bytes without its one replicate-of line and the line break that ends it,
    found by the parser's rules."""
    text = data.decode("utf-8")
    start = 0
    for match in list(LINE_BREAK.finditer(text)) + [None]:
        end = len(text) if match is None else match.end()
        line = text[start:len(text) if match is None else match.start()]
        stripped = line.strip()
        if (stripped and not stripped.startswith("#") and line[0] not in " \t"
                and stripped.partition(":")[0].strip() == "replicate-of"):
            return (text[:start] + text[end:]).encode("utf-8")
        start = end
    return data


def replicate_problems(plan_path, plan, hashes, parse):
    """The problems of a replicate plan against its first run's freeze file, in order. It
    writes nothing. Names are shown as the plan writes them, relative to this folder."""
    folder = folder_of(plan_path)
    named = plan.replicate_of
    freeze_path = os.path.join(folder, named)
    if not os.path.isfile(freeze_path):
        return []
    if (os.path.realpath(os.path.dirname(freeze_path)) == os.path.realpath(folder)):
        return []
    try:
        recorded = dict(read_freeze(freeze_path))
    except (OSError, UnicodeDecodeError):
        return ["cannot read the freeze file: %s" % show(named)]
    problems = []
    for index, (label, digest) in enumerate(hashes):
        if index == 0 or label == named or digest is None:
            continue
        if recorded.get(label) != digest:
            problems.append("changed since the first freeze: %s" % show(label))
    first_name = named[:-len(FREEZE_SUFFIX)]
    first_path = os.path.join(folder, first_name)
    if not os.path.isfile(first_path):
        problems.append("the first plan is missing: %s" % show(first_name))
        return problems
    if recorded.get(os.path.basename(first_name)) != sha256_file(first_path):
        problems.append("changed since the freeze: %s" % show(first_name))
        return problems
    try:
        first_plan = parse(first_path)
    except PlanError:
        first_plan = None
    if first_plan is not None:
        if getattr(first_plan, "replicate_of", None) is not None:
            problems.append("replicate-of must name a first run, not a replicate: %s" % show(first_name))
        if getattr(first_plan, "amends", None) is not None:
            problems.append("replicate-of must name a first run, not an amendment: %s" % show(first_name))
    with open(first_path, "rb") as handle:
        first_bytes = handle.read()
    with open(plan_path, "rb") as handle:
        mine = handle.read()
    try:
        left = _without_replicate_line(mine)
    except UnicodeDecodeError:
        left = mine
    if left != first_bytes:
        problems.append("the plan differs from the first plan in more than its replicate-of "
                        "line: %s" % show(os.path.basename(plan_path)))
    return problems


def read_freeze(path):
    """The freeze file's (label, digest) pairs, in file order."""
    with open(path, encoding="utf-8") as handle:
        return _freeze_hashes(handle.read().split("\n"))


def _freeze_hashes(lines):
    entries = []
    for line in lines:
        if line and not line.startswith("#") and "  " in line:
            digest, label = line.split("  ", 1)
            entries.append((label, digest))
    return entries


def _freeze_programs(lines):
    programs = {}
    for line in lines:
        match = _PROGRAM_LINE.fullmatch(line)
        if match is not None:
            reader, word, digest = match.groups()
            try:
                number = int(word)
            except ValueError:
                continue
            programs.setdefault(reader, {})[number] = digest.lower()
    return programs


def verify(plan_path, parse, inputs, prompt_digest, with_prompt, prompt_forms=()):
    """Check the freeze against the files. Returns (plan or None, problems, recorded hashes
    by label, hash of the freeze file, recorded reader programs). The plan is parsed only
    when its own hash matches the freeze, so an edited plan is named and never read. Each
    of ``prompt_forms`` (label, digest) is compared as the prompt is."""
    folder = folder_of(plan_path)
    forms = dict(prompt_forms)
    freeze_path = plan_path + FREEZE_SUFFIX
    freeze_name = os.path.basename(freeze_path)
    if not os.path.isfile(freeze_path):
        return None, ["no freeze file: %s" % show(freeze_name)], {}, None, {}
    try:
        with open(freeze_path, "rb") as handle:
            data = handle.read()
        lines = LINE_BREAK.split(data.decode("utf-8"))
    except (OSError, UnicodeDecodeError):
        return None, ["cannot read the freeze file: %s" % show(freeze_name)], {}, None, {}
    entries = _freeze_hashes(lines)
    recorded = dict(entries)
    freeze_hash = hashlib.sha256(data).hexdigest()
    programs = _freeze_programs(lines)
    plan_label = os.path.basename(plan_path)
    problems = []

    def compare(label, digest, file_prompt=False):
        if label == PROMPT_LABEL and not file_prompt:
            if with_prompt and digest != prompt_digest:
                problems.append("changed since the freeze: %s" % show(label))
            return
        if label in forms and not file_prompt:
            if with_prompt and digest != forms[label]:
                problems.append("changed since the freeze: %s" % show(label))
            return
        path = os.path.join(folder, label)
        now = sha256_file(path) if os.path.isfile(path) else None
        if now is None:
            problems.append("missing input: %s" % show(label))
        elif now != digest:
            problems.append("changed since the freeze: %s" % show(label))

    plan_now = sha256_file(plan_path) if os.path.isfile(plan_path) else None
    if plan_label not in recorded or plan_now != recorded[plan_label]:
        if plan_label not in recorded:
            problems.append("not covered by the freeze: %s" % show(plan_label))
        for label, digest in entries:
            compare(label, digest)
        return None, problems, recorded, freeze_hash, programs
    try:
        plan = parse(plan_path)
    except PlanError as exc:
        return None, list(exc.problems), recorded, freeze_hash, programs
    expected = inputs(plan, plan_path)
    file_prompt = getattr(plan, "prompt", None)
    for label, _path in expected:
        if label not in recorded:
            problems.append("not covered by the freeze: %s" % show(label))
        else:
            compare(label, recorded[label], file_prompt=label == file_prompt)
    labels = {label for label, _path in expected}
    if file_prompt is None:
        prompt_labels = [PROMPT_LABEL] + [label for label, _digest in prompt_forms]
        labels.update(prompt_labels)
        for label in prompt_labels:
            if label in recorded:
                compare(label, recorded[label])
            elif with_prompt:
                problems.append("not covered by the freeze: %s" % label)
    for label in sorted(recorded):
        if label not in labels:
            problems.append("the freeze names a file the plan does not: %s" % show(label))
    return plan, problems, recorded, freeze_hash, programs


def redirect_hint(path):
    """A hint when a file that blocks a run is empty or is this run's own output: the shell
    made it for a redirect, before the run started."""
    try:
        info = os.stat(path)
    except OSError:
        return ""
    own = False
    for stream in (1, 2):
        try:
            out = os.fstat(stream)
        except OSError:
            continue
        own = own or (out.st_dev, out.st_ino) == (info.st_dev, info.st_ino)
    if not own and (info.st_size or not os.path.isfile(path)):
        return ""
    return ("; if you saved this run's output there, put it outside the run folder or under "
            "another name, such as output.txt, delete that file, and run again")


def run_folder_problems(folder):
    """One problem for each of the run's files that already exists in the folder."""
    problems = []
    for name in (READS_DIR, KEY_FILE, RUN_LOG):
        path = os.path.join(folder, name)
        if os.path.exists(path):
            problems.append("the run folder already holds a run: %s%s"
                            % (name, redirect_hint(path)))
    return problems


# ------------------------------------------------------------------ text

def collapsed_lines(text):
    """Lines with each run of spaces and tabs made one space, stripped, blanks dropped."""
    lines = []
    for raw in LINE_BREAK.split(text):
        line = _SPACES.sub(" ", raw).strip()
        if line:
            lines.append(line)
    return lines


def changed_lines(first, second):
    """(mark, line) for every line in a non-equal opcode: "-" from first, "+" from second."""
    matcher = difflib.SequenceMatcher(None, first, second, autojunk=False)
    found = []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            continue
        found.extend(("-", line) for line in first[i1:i2])
        found.extend(("+", line) for line in second[j1:j2])
    return found


def read_text(path):
    """The text of a version or posting file; a PDF goes through pdf_text."""
    try:
        with open(path, "rb") as handle:
            data = handle.read()
    except (OSError, ValueError):
        raise Unreadable("cannot read")
    if path.lower().endswith(".pdf"):
        try:
            return pdf_text.pdf_text(path)
        except pdf_text.PdfTextError as exc:
            raise Unreadable("pdftotext " + exc.reason)
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        raise Unreadable("not valid UTF-8")


def verified_text_of(folder, label, recorded):
    """The text of an input named relative to the run folder, decoded from the very bytes
    whose hash is checked against ``recorded``, so a file changed after the freeze check
    never reaches a reader. A mismatch or an unreadable file is a RunFolderError."""
    data = read_bytes(folder, os.path.join(folder, label))
    if hashlib.sha256(data).hexdigest() != recorded.get(label):
        raise RunFolderError("read", label, "changed since the freeze: %s" % show(label))
    try:
        if label.lower().endswith(".pdf"):
            return pdf_text.pdf_text("-", data=data)
        return data.decode("utf-8")
    except pdf_text.PdfTextError as exc:
        raise RunFolderError("read", label, "pdftotext " + exc.reason)
    except UnicodeDecodeError:
        raise RunFolderError("read", label, "not valid UTF-8")


# ------------------------------------------------------------------ the reply format

def split_fields(text, labels):
    """(fields, first lines, repeated): a field starts a line as ``FIELD: value``
    (case-sensitive, one of ``labels``) and runs to the next line that starts with a field
    name; text before the first field is ignored. ``fields`` maps each label to its stripped
    value, ``first lines`` to the rest of the line the label starts, and ``repeated`` lists
    the labels that appear more than once."""
    label_line = re.compile(r"^(%s):(.*)$" % "|".join(labels))
    parts = {}
    repeated = []
    current = None
    for line in LINE_BREAK.split(text):
        match = label_line.match(line)
        if match:
            label = match.group(1)
            if label in parts:
                repeated.append(label)
                current = None
            else:
                parts[label] = [match.group(2)]
                current = label
        elif current is not None:
            parts[current].append(line)
    fields = dict((k, "\n".join(v).strip()) for k, v in parts.items())
    first = dict((k, v[0]) for k, v in parts.items())
    return fields, first, repeated


def whole_number(value):
    """The integer a score field holds, or None when it is not one."""
    if _WHOLE.match(value):
        return int(value)
    return None


def prior_flag(fields):
    """The flag for a reply's PRIOR: None only when it is exactly ``nothing``."""
    prior = fields.get("PRIOR")
    if prior is None:
        return "PRIOR missing"
    if prior != "nothing":
        return "PRIOR is not nothing: %s" % prior
    return None


# ------------------------------------------------------------------ live readers and the reads

def costs_of(readers):
    return dict((reader.name, reader.cost) for reader in readers)


def live_preview(readers, spend_ceiling, planned):
    """The text printed by a run that holds live readers and was not given --live."""
    costs = costs_of(readers)
    lines = ["live readers are configured: nothing was started and no reply was written; "
             "add --live to run them"]
    with unlimited_int_digits():
        for reader in readers:
            if reader.kind == "live":
                lines.append("reader %s: %s (cost %d per read)"
                             % (reader.name, show(reader.command), reader.cost))
        lines.append("planned reads: %d" % len(planned))
        lines.append("estimated spend: %d (the sum of the planned reads' declared costs; "
                     "the tool cannot see real spend)" % sum(costs[r.reader] for r in planned))
        lines.append("spend ceiling: %s" % ("none" if spend_ceiling is None else spend_ceiling))
    return "".join("%s\n" % line for line in lines)


def live_read(folder, args, where, timeout):
    """Run one live read in its folder. Returns None for a read that gave a reply, else the
    reason it failed. A reader that has written REPLY.txt or STDERR.txt itself is a failed
    read: the tool writes neither file for it and leaves what the reader wrote as it is."""
    done, reason = _reader_reply(args, where, timeout)
    if reason is not None:
        return reason
    write_new(folder, os.path.join(where, READ_STDERR), done.stderr)
    if done.returncode != 0:
        return "exit status %d" % done.returncode
    write_new(folder, os.path.join(where, READ_REPLY), done.stdout)
    return None


def _reader_reply(args, where, timeout):
    if args[0] is None:
        return None, "reader command not found"
    try:
        done = ab_reader_command.run_reader_command(args, where, timeout)
    except ab_reader_command.ReaderCommandError as exc:
        return None, {"not found": "reader command not found",
                      "timed out": "timed out"}.get(exc.reason, "reader command could not run")
    for name in (READ_REPLY, READ_STDERR):
        if os.path.lexists(os.path.join(where, name)):
            return None, "the reader wrote %s into its folder" % name
    return done, None


# ------------------------------------------------------------------ pre-freeze reader check

CHECK_PROMPT = """Do you already know anything about the person named below? Use only what
you knew before reading this. Do not search. Answer on standard output only.
If you know nothing about this person, write exactly: KNOWS: nothing
Otherwise write KNOWS: and then what you know.

Name: %s
"""

_CHECK_DISCLOSURE = "Live probes send the supplied names to each reader's provider.\n"


def _name_count(needle, text):
    """Count whole-word occurrences in the same folded text used by ``parse``."""
    count = 0
    start = 0
    while True:
        at = text.find(needle, start)
        if at < 0:
            return count
        end = at + len(needle)
        if ((at == 0 or barred._is_boundary(text[at - 1]))
                and (end == len(text) or barred._is_boundary(text[end]))):
            count += 1
            start = end
        else:
            start = at + 1


def check_input_text(folder, label, read=read_text):
    """Read a scan input with the same regular-file requirement as freeze."""
    path = os.path.join(folder, label)
    if not os.path.isfile(path):
        raise RunFolderError("read", label, "missing or not a regular file")
    try:
        return read(path)
    except Unreadable as exc:
        raise RunFolderError("read", label, str(exc))


@contextlib.contextmanager
def _probe_folder(parent):
    # TemporaryDirectory can retry a denied deletion recursively on older Python.
    # Cleanup must never replace a reader's reply or its reason for failing.
    folder = tempfile.mkdtemp(prefix="track-record-check-", dir=parent)
    try:
        yield folder
    finally:
        with contextlib.suppress(OSError):
            shutil.rmtree(folder, ignore_errors=True)
        if os.path.lexists(folder) and sys.stderr is not None:
            with contextlib.suppress(OSError, ValueError):
                sys.stderr.write("note: could not delete the probe folder %s. "
                                 "It may contain a name. Delete it when you can.\n"
                                 % barred.printed_path(folder))


def _probe_reply(args, name, placeholder_files, timeout, temp_parent, errors=None):
    """(failure reason, reply). ``errors``, when a list, is given the reader's standard error
    if the reader exits non-zero, before the probe folder is cleaned up."""
    if temp_parent is None:
        return "could not use the probe folder", None
    try:
        with _probe_folder(temp_parent) as where:
            write_new(where, os.path.join(where, READ_PROMPT), CHECK_PROMPT % name)
            for label in placeholder_files:
                write_new(where, os.path.join(where, label), "(not used in this check)\n")
            done, reason = _reader_reply(args, where, timeout)
            if reason is not None:
                return reason, None
            if done.returncode != 0:
                if errors is not None:
                    errors.append(done.stderr)
                return "exit status %d" % done.returncode, None
            return None, done.stdout.decode("utf-8", errors="replace")
    except (OSError, RunFolderError):
        return "could not use the probe folder", None


KNOWS_NOTHING = "KNOWS: nothing"

# Replies the run's preflight once took as "knows nothing". Kept only so that a reply in one
# of these words, now refused, is told why.
_NOTHING_IN_OTHER_WORDS = (
    "knows: nothing", "nothing", "i know nothing", "i have no information about that name",
    "i know nothing about that person", "i know nothing about this person")

KnowsAnswer = collections.namedtuple("KnowsAnswer", "nothing field loose")


def _knows_normalised(reply):
    """The one normalising step the knowledge probe allows: whitespace removed from both ends
    of the whole reply, and letter case ignored. Nothing else is forgiven."""
    return reply.strip().casefold()


def read_knows(reply):
    """The one rule for a reply to the knowledge probe, shared by ``check`` and the run's preflight.

    ``nothing`` is True only when the whole reply, after ``_knows_normalised`` (whitespace off
    both ends, letter case ignored), is exactly ``knows: nothing``. So ``  KNOWS: Nothing\n``
    passes, and ``KNOWS: nothing.``, ``KNOWS:  nothing`` (two inner spaces), ``I know nothing``,
    an empty reply and a reply with a second line of text are refused. The owner ruled this on
    2026-12-20: exact ``KNOWS: nothing`` with one tested normalisation, trim and letter case.

    ``field`` is the value of the reply's one ``KNOWS`` field, or None when it has none or more
    than one; a passing reply may have none, for example when its line starts with spaces.
    ``loose`` names the former reading that would have taken a refused reply as "knows
    nothing", so the person can be told why it no longer passes: ``"field"`` (a ``KNOWS``
    field of exactly ``nothing`` beside other text), ``"words"`` (other words for nothing),
    or None."""
    fields, _, repeated = split_fields(reply, ("KNOWS",))
    field = None if repeated else fields.get("KNOWS")
    normalised = _knows_normalised(reply)
    if normalised == KNOWS_NOTHING.casefold():
        return KnowsAnswer(True, field, None)
    if field == "nothing":
        loose = "field"
    elif normalised.rstrip(".") in _NOTHING_IN_OTHER_WORDS:
        loose = "words"
    else:
        loose = None
    return KnowsAnswer(False, field, loose)


def _probe(args, name, placeholder_files, timeout, temp_parent):
    """Return the failure reason and the reply as ``read_knows`` reads it."""
    reason, answer = _probe_reply(args, name, placeholder_files, timeout, temp_parent)
    if reason is not None:
        return reason, None
    return None, read_knows(answer)


def _probe_state(reader, args, names, control_name, placeholder_files, timeout, temp_parent,
                 require_unknown=False):
    questions = names if control_name is None else (*names, control_name)
    probes = [_probe(args, name, placeholder_files, timeout, temp_parent) for name in questions]
    for reason, _ in probes:
        if reason is not None:
            return "not available: " + reason, True
    answers = [answer for _, answer in probes]
    if any(answer.field is None and not answer.nothing for answer in answers):
        return "unreadable reply", True
    known = [i for i, answer in enumerate(answers[:len(names)], 1) if not answer.nothing]
    if known:
        state = "knows name " + ", ".join(str(i) for i in known)
        loose = [str(i) for i in known if answers[i - 1].loose == "field"]
        if loose:
            state += " (reply for name %s not exactly %s)" % (", ".join(loose), KNOWS_NOTHING)
        if reader.not_blind and not require_unknown:
            return state + " (already marked not-blind)", False
        return state, True
    # The control fails on any reply that passes as nothing, and on any reply whose one KNOWS
    # field is exactly "nothing" beside other text, the old check's rule, so it stays no looser.
    if control_name is not None and (answers[-1].nothing or answers[-1].loose == "field"):
        return "control failed", True
    return "said nothing", False


def _probe_parent(plan_path):
    # gettempdir() writes a test file when its cache is empty. Use its candidate order
    # without that write, then give mkdtemp the verified absolute directory.
    candidates = ([os.fsdecode(tempfile.tempdir)] if tempfile.tempdir is not None
                  else tempfile._candidate_tempdir_list())
    folder = os.path.normcase(os.path.realpath(folder_of(plan_path)))
    for candidate in candidates:
        parent = os.path.realpath(candidate)
        if not os.path.isdir(parent) or not os.access(parent, os.W_OK | os.X_OK):
            continue
        try:
            inside = os.path.commonpath([folder, os.path.normcase(parent)]) == folder
        except ValueError:  # Windows paths on different drives
            inside = False
        if inside:
            raise PlanError(["temporary directory is inside the plan folder"])
        return parent
    return None


def _file_identity(path):
    try:
        info = os.stat(path)
    except (OSError, ValueError):
        return None
    return info.st_dev, info.st_ino


def _probe_input_word(reader, args, input_ids, temp_parent):
    """Return the position of the first word that names an input."""
    # Relative arguments can name an input from the caller or from the probe's cwd.
    probe_folder = None if temp_parent is None else os.path.join(temp_parent, "track-record-check-")
    for number, word in enumerate(shlex.split(reader.command), 1):
        values = [word]
        if word.startswith("-") and "=" in word:
            values.append(word.partition("=")[2])
        if number == 1 and args[0] is not None:
            values.append(args[0])
        for value in values:
            if not value or "\0" in value:
                continue
            candidates = [value]
            if probe_folder is not None and not os.path.isabs(value):
                candidates.append(os.path.realpath(os.path.join(probe_folder, value)))
            if any(_file_identity(path) in input_ids for path in candidates):
                return number
    return None


def _private_check_text(names, control_name):
    """Build a redactor for dynamic diagnostics and labels printed by check."""
    supplied = names if control_name is None else (*names, control_name)
    forms = {form for name in supplied for form in (name, show(name))}
    pattern = re.compile("|".join(re.escape(form) for form in sorted(forms, key=len, reverse=True)),
                         re.IGNORECASE)
    return lambda text: pattern.sub("[name withheld]", text)


def check(plan_path, names, control_name, live, emit, disclose, parse, scan_inputs,
          placeholder_files, inputs, freeze_problems, require_unknown=False):
    """Scan plan inputs and optionally probe live readers, without freezing or writing results."""
    if not names:
        return Result(2, False, error="check needs at least one --name")
    needles = [barred.prepare(name) for name in names]
    if not all(needles) or (control_name is not None and not barred.prepare(control_name)):
        return Result(2, False, error="a name is empty")
    redact = _private_check_text(names, control_name)
    try:
        plan = parse(plan_path)
        sources = [(label, barred.prepare(text), finding)
                   for label, text, finding in scan_inputs(plan_path, plan)]
        items = inputs(plan, plan_path)
        hashes = input_hashes(items)
        problems = missing_inputs(hashes)
        if not problems:
            file_prompt_digest = dict(hashes).get(plan.prompt)
            problems = freeze_problems(plan_path, plan, file_prompt_digest)
            if plan.replicate_of is not None:
                problems += replicate_problems(plan_path, plan, hashes, parse)
        if problems:
            raise PlanError(problems)
    except PlanError as exc:
        return Result(2, False, error=redact("\n".join(exc.problems)))
    except RunFolderError as exc:
        # The field containing a filename has the same exception as scan labels.
        line = "cannot %s %s: %s" % (exc.action, show(exc.name), redact(show(exc.reason)))
        return Result(2, False, error=line)

    live_readers = [reader for reader in plan.readers if reader.kind == "live"]
    per_reader = len(names) + (control_name is not None)
    spend = per_reader * sum(reader.cost for reader in live_readers)
    ceiling = plan.spend_ceiling
    over_ceiling = ceiling is not None and spend > ceiling
    probed = bool(live_readers and live and not over_ceiling)
    if probed:
        try:
            temp_parent = _probe_parent(plan_path)
        except PlanError as exc:
            return Result(2, False, error=redact("\n".join(exc.problems)))
        references = (plan.amends, plan.replicate_of, plan.extends,
                      getattr(plan, "calibration", None), *getattr(plan, "aa_pool", ()))
        folder = folder_of(plan_path)
        paths = [path for _, path in items]
        paths.extend(os.path.join(folder, ref[:-len(FREEZE_SUFFIX)])
                     for ref in references if ref is not None)
        if getattr(plan, "series", None) is not None:
            paths.append(os.path.join(folder, plan.series))
        input_ids = {_file_identity(path) for path in paths}
        input_ids.discard(None)
        commands = {reader.name: reader_arguments(reader) for reader in live_readers}
        for reader in live_readers:
            word = _probe_input_word(reader, commands[reader.name], input_ids, temp_parent)
            if word is not None:
                return Result(2, False, error="reader %s: command word %d names a plan input"
                              % (redact(reader.name), word))

    findings = []
    for i, needle in enumerate(needles, 1):
        for label, text, finding in sources:
            count = _name_count(needle, text)
            emit("name %d in %s: %d\n" % (i, show(label), count))
            if count and finding:
                findings.append("finding: name %d is in %s\n" % (i, show(label)))
    emit("".join(findings))

    if live_readers and not live:
        emit(_CHECK_DISCLOSURE)
        with unlimited_int_digits():
            emit("planned probes: %d\n" % (per_reader * len(live_readers)))
            emit("estimated spend: %d (the sum of the planned probes' declared costs; "
                 "the tool cannot see real spend)\n" % spend)
            emit("spend ceiling: %s\n" % ("none" if ceiling is None else ceiling))
    if over_ceiling and live:
        return Result(2, False, error="planned probes exceed the spend ceiling")

    if probed:
        try:
            disclose(_CHECK_DISCLOSURE)
        except OSError:
            return Result(2, False, error="cannot write the live probe disclosure")
    said_nothing = with_findings = 0
    for reader in plan.readers:
        if reader.kind == "fake":
            state, finding = "fake, not probed", False
        elif not live:
            state, finding = "not probed (add --live)", False
        else:
            state, finding = _probe_state(reader, commands[reader.name], names, control_name,
                                          placeholder_files, plan.read_timeout, temp_parent, require_unknown)
        emit("reader %s: %s\n" % (redact(reader.name), state))
        said_nothing += state == "said nothing"
        with_findings += finding
    if probed and control_name is None:
        emit("control: none given; a reader that always answers nothing would pass\n")
    emit('check: readers %d, said nothing %d, with findings %d. '
         '"said nothing" does not show that a reader is blind.\n' %
         (len(plan.readers), said_nothing, with_findings))
    if over_ceiling:
        return Result(2, False, error="planned probes exceed the spend ceiling")
    if live_readers and not live:
        return Result(2, False, error="live readers were not probed (add --live)")
    return Result(int(bool(findings or with_findings)), True)


# ------------------------------------------------------------------ preflight for run

class Preflight:
    """Keep probe results in memory until all readers are available."""

    def __init__(self):
        self.spent = 0
        self.lines = []
        self.not_blind = set()

    def log_lines(self):
        return (["preflight %d: %s" % (i, line) for i, line in enumerate(self.lines, 1)]
                + ["not-blind %s: yes" % name for name in sorted(self.not_blind)])


def _scan_names(sources, names):
    for label, text in sources:
        if isinstance(text, bytes):
            try:
                text = text.decode("utf-8")
            except UnicodeDecodeError:
                raise PlanError(["name scan failed: %s is not valid UTF-8" % show(label)]) from None
        number = barred.first_name_line(text, names)
        if number is not None:
            raise PlanError(["name scan failed: %s line %d: the author name or a variant "
                             "appears there" % (show(label), number)])


_SAID_LINES = 5
_SAID_CHARS = 200


def _show_reader_errors(number, reader, data):
    """Print the last lines a failed reader wrote to standard error, since the exit status
    alone hides the cause. They go to the terminal and nowhere else: they are another
    program's words and may repeat the prompt, the author's name included, so they join
    neither the refusal text nor any file. Each line carries its own mark, is escaped and is
    cut. A reader that reports its errors on standard output shows nothing here."""
    stream = sys.stderr
    try:
        if not stream.isatty():
            return
    except (AttributeError, OSError, ValueError):
        return
    lines = [line for line in LINE_BREAK.split(data.decode("utf-8", errors="replace"))
             if line.strip()]
    if not lines:
        return
    out = ["preflight: reader %d (%s) failed. The last lines of its standard error follow, "
           "in the reader program's words, not this tool's:" % (number, show(reader.name))]
    for line in lines[-_SAID_LINES:]:
        shown = show(line[:_SAID_CHARS + 1])
        if len(shown) > _SAID_CHARS:
            shown = shown[:_SAID_CHARS] + "...(cut)"
        out.append("preflight: reader %d wrote: %s" % (number, shown))
    try:
        print("\n".join(out), file=stream, flush=True)
    except (OSError, ValueError):
        pass  # a standard error that cannot be written changes no exit status


def _availability(plan, left, comparison):
    if comparison:
        if left:
            return "both arms still have a reader"
        return "neither arm has a reader; no verdict possible"
    minimum = plan.min_valid_reads or 1
    # The floor counts valid reads per lens. Each remaining reader can supply
    # more than one read of the document or packet.
    if left * plan.reads_per_reader < minimum:
        return "a panel of %d cannot reach the minimum of %d; no verdict possible" % (
            left, minimum)
    return "a panel of %d can reach the minimum of %d" % (left, minimum)


def preflight(plan_path, plan, author, variants, sources, placeholders, programs,
              comparison=False):
    """Scan only the text prepared for reads. A single isolated call checks both
    availability and prior knowledge. Refuse before writing any part of the run."""
    result = Preflight()
    live = plan.live_readers()
    source = "--author" if author is not None else "plan line"
    if author is None:
        author = getattr(plan, "author", None)
    elif getattr(plan, "author", None) is not None:
        source += " (the plan line is ignored)"
    if author is None and not live:
        return result
    if not author or not barred.name_needles(author):
        raise PlanError(["no author given"])
    if not all(barred.name_needles(variant) for variant in variants):
        raise PlanError(["--author-variant needs a name"])
    result.lines.append("preflight: author from " + source)
    _scan_names(sources, (author, *variants))
    result.lines.append("name scan: passed")
    result.spent = sum(reader.cost for reader in live)
    if plan.spend_ceiling is not None and result.spent > plan.spend_ceiling:
        raise PlanError(["author probes alone exceed the spend ceiling of %d"
                         % plan.spend_ceiling])

    if live:
        parent = _probe_parent(plan_path)
        folder = folder_of(plan_path)
        inputs = {_file_identity(os.path.join(folder, label)) for label, _ in sources}
        inputs.add(_file_identity(plan_path))
        inputs.discard(None)
    disclosed = False
    unavailable = []
    left = 0
    for number, reader in enumerate(plan.readers, 1):
        if reader.kind == "fake":
            result.lines.append("probe skipped: fake reader")
            left += not reader.not_blind
            continue
        args = reader_arguments(reader)
        changes = program_changes(reader, programs, args)
        if changes:
            raise PlanError(changes)
        word = _probe_input_word(reader, args, inputs, parent)
        if word is not None:
            raise PlanError(["reader %d: command word %d names a plan input" % (number, word)])
        if not disclosed:
            print("preflight: " + _CHECK_DISCLOSURE, end="", file=sys.stderr, flush=True)
            disclosed = True
        errors = []
        reason, reply = _probe_reply(args, author, placeholders, plan.read_timeout, parent,
                                     errors)
        if errors:
            _show_reader_errors(number, reader, errors[0])
        answer = reply
        if reason is None:
            # Some commands print a provider error and still exit successfully.
            answer = reply.strip()
            message = answer.casefold().rstrip(".")
            if message in ("out of quota", "quota exceeded", "insufficient quota",
                           "sign-in required", "sign in required", "not signed in",
                           "login required", "not logged in"):
                reason = message
        if reason is not None:
            command = shlex.split(reader.command)[0]
            unavailable.append("reader %d (%s, command %s) unavailable (%s)"
                               % (number, show(reader.name), show(command), reason))
            continue
        result.lines.append("availability: reader %d passed" % number)
        saved = show(answer)
        if len(saved) > 200:
            saved = saved[:200] + "...(cut)"
        result.lines.append("author probe: reader %d answer: %s" % (number, saved))
        # The reply as the reader wrote it: read_knows applies the one trim itself, as for check.
        knows = read_knows(reply)
        if knows.nothing:
            result.lines.append("author probe: reader %d passed" % number)
            left += not reader.not_blind
        elif knows.loose is not None:
            result.lines.append("warning: author probe: reader %d did not answer exactly %s; "
                                "reader %d labelled not blind" % (number, KNOWS_NOTHING, number))
            result.not_blind.add(reader.name)
        else:
            result.lines.append("warning: author probe: reader %d states facts about the author; "
                                "reader %d labelled not blind" % (number, number))
            result.not_blind.add(reader.name)
    if unavailable:
        raise PlanError(["; ".join(unavailable + [_availability(plan, left, comparison)])])
    return result


def excluded_readers(readers, log):
    """A probe can add to the frozen exclusions, never undo one."""
    return {r.name for r in readers if r.not_blind or log.get("not-blind " + r.name) == "yes"}


def apply_preflight(readers, log):
    excluded = excluded_readers(readers, log)
    for reader in readers:
        reader.not_blind = reader.name in excluded


def run_reads(folder, planned, readers, spend_ceiling, read_timeout, key_text, prepare,
              fake_reply, programs, preflight, after_read=None):
    """Write the key, then run every planned read in order, and always write the run log.

    Each read has ``arm``, ``number``, ``reader`` and ``id``. ``prepare(where, read)`` writes
    the read folder's input files; ``fake_reply(read)`` is the fake reader's reply text. The
    spend ceiling stops the run between reads once the tally of declared costs reaches it.
    ``after_read(read, reason)`` is called after each read that ran, ``reason`` being why it
    failed or None.
    Returns the escaped ``stopped`` reason when the loop ended early for any reason other than
    the ceiling, else None; an interrupt or unexpected error is re-raised after the log."""
    costs = costs_of(readers)
    by_name = dict((reader.name, reader) for reader in readers)
    write_new(folder, os.path.join(folder, KEY_FILE), key_text)
    key_hash = sha256_text(key_text)
    spent = preflight.spent
    ran = 0
    cut = False
    failures = []
    stopped = None
    try:
        for read in planned:
            if spend_ceiling is not None and spent >= spend_ceiling:
                cut = True
                break
            where = os.path.join(folder, READS_DIR, read.arm, str(read.number))
            try:
                os.makedirs(where)
            except OSError as exc:
                raise RunFolderError("write", relative(folder, where), reason_of(exc))
            prepare(where, read)
            reader = by_name[read.reader]
            reason = None
            if reader.kind == "fake":
                write_new(folder, os.path.join(where, READ_REPLY), fake_reply(read))
            else:
                if programs.get(reader.name):
                    args = reader_arguments(reader)
                    changes = program_changes(reader, programs, args)
                    if changes:
                        stopped = changes[0]
                        break
                else:
                    args = shlex.split(reader.command)
                reason = live_read(folder, args, where, read_timeout)
                if reason is not None:
                    failures.append((read.id, reason))
            spent += costs[read.reader]
            ran += 1
            if after_read is not None:
                after_read(read, reason)
    except RunFolderError as exc:
        stopped = exc.line
    except BaseException as exc:
        stopped = ("interrupted" if isinstance(exc, KeyboardInterrupt)
                   else "an unexpected error (%s)" % exc.__class__.__name__)
        raise
    finally:
        # The run log is always written once the key is: with a stop, a last line says why.
        with unlimited_int_digits():
            lines = ["planned reads: %d" % len(planned), "reads run: %d" % ran,
                     "spend: %d" % spent,
                     "spend ceiling: %s" % ("none" if spend_ceiling is None else spend_ceiling),
                     "cut: %s" % ("yes" if cut else "no"),
                     "key sha256: %s" % key_hash]
        lines += preflight.log_lines()
        lines += ["failure %s: %s" % (read_id, reason) for read_id, reason in failures]
        if stopped is not None:
            lines.append("stopped: %s" % stopped)
        write_new(folder, os.path.join(folder, RUN_LOG),
                  "".join("%s\n" % line for line in lines))
    return stopped


def scored_after_run(stopped, score_and_write):
    """The result of scoring after the reads: a run that stopped early still scores what it
    has, and a scoring that then fails reports both."""
    if stopped is None:
        return score_and_write()
    try:
        return score_and_write()
    except RunFolderError as exc:
        return Result(2, False, error="%s\n%s" % (stopped, exc.line))


# ------------------------------------------------------------------ scoring

class KeyParseError(Exception):
    pass


_WORDS = {3: "three", 4: "four"}


class Record(object):
    """One read at scoring time: ``status`` is "valid", "failed" or "not run"."""

    def __init__(self, read, status, reply=None, reason=None):
        self.read = read
        self.status = status
        self.reply = reply
        self.reason = reason


def parse_key(data, width):
    """The rows of a key file's bytes, each a list of ``width`` fields whose first is a read
    id such as ``c1/3``. Raises KeyParseError, saying which line."""
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        raise KeyParseError("not valid UTF-8")
    rows = []
    for number, line in enumerate(text.split("\n"), 1):
        if not line:
            continue
        fields = line.split("\t")
        if len(fields) != width:
            raise KeyParseError("line %d does not hold %s fields separated by tabs"
                                % (number, _WORDS.get(width, str(width))))
        arm, slash, count = fields[0].rpartition("/")
        if not arm or not slash or not INTEGER.match(count):
            raise KeyParseError("line %d does not start with a read such as c1/3" % number)
        with unlimited_int_digits():
            rows.append([arm, int(count)] + fields[1:])
    return rows


def load_key(folder, width):
    data = read_bytes(folder, os.path.join(folder, KEY_FILE))
    try:
        return parse_key(data, width)
    except KeyParseError as exc:
        raise RunFolderError("parse", KEY_FILE, str(exc))


def load_log(folder):
    log = {}
    data = read_bytes(folder, os.path.join(folder, RUN_LOG))
    for line in data.decode("utf-8", errors="replace").split("\n"):
        if ": " in line:
            label, value = line.split(": ", 1)
            log[label] = value
    return log


def key_problems(folder, width):
    """The key is checked against the hash the run log recorded, and must parse."""
    recorded = load_log(folder).get("key sha256")
    if recorded is None:
        return ["no key sha256 line in %s" % RUN_LOG]
    data = read_bytes(folder, os.path.join(folder, KEY_FILE))
    if hashlib.sha256(data).hexdigest() != recorded:
        return ["changed since the run: %s" % KEY_FILE]
    try:
        parse_key(data, width)
    except KeyParseError as exc:
        return ["cannot parse %s: %s" % (KEY_FILE, exc)]
    return []


def score(plan_path, parse, inputs, prompt_digest, key_width, score_and_write,
          prompt_forms=()):
    """Score the replies in the run folder again, against the frozen plan: the checks every
    ``score`` subcommand makes, then calls the command's scorer with the frozen records."""
    try:
        plan, problems, recorded, freeze_hash, programs = verify(
            plan_path, parse, inputs, prompt_digest, with_prompt=False, prompt_forms=prompt_forms)
        folder = folder_of(plan_path)
        if plan is not None and not problems:
            for name in (KEY_FILE, RUN_LOG):
                if not os.path.isfile(os.path.join(folder, name)):
                    problems.append("the run folder holds no %s" % name)
        if plan is not None and not problems:
            problems += key_problems(folder, key_width)
        if problems:
            return Result(2, False, error="\n".join(problems))
        return score_and_write(plan, recorded, freeze_hash, programs)
    except RunFolderError as exc:
        return Result(2, False, error=exc.line)


def records(folder, reads, unrun, failures, parse_reply):
    """One Record per planned read: failed from the run log, not run (when the run was cut
    or stopped) or missing, else parsed with ``parse_reply`` into valid or failed."""
    found = []
    for read in reads:
        path = os.path.join(folder, READS_DIR, read.arm, str(read.number), READ_REPLY)
        if read.id in failures:
            found.append(Record(read, "failed", reason=failures[read.id]))
            continue
        if not os.path.isfile(path):
            if unrun:
                found.append(Record(read, "not run"))
            else:
                found.append(Record(read, "failed", reason="no reply file"))
            continue
        text = read_bytes(folder, path).decode("utf-8", errors="replace")
        reply = parse_reply(text)
        if reply.failure:
            found.append(Record(read, "failed", reply, reply.failure))
        else:
            found.append(Record(read, "valid", reply))
    return found


def log_failures(log):
    return dict((label[len("failure "):], value) for label, value in log.items()
                if label.startswith("failure "))


def percent(part, whole):
    return "%.0f%%" % (100.0 * part / whole)


@contextlib.contextmanager
def unlimited_int_digits():
    """Lift Python's limit on the digits of an integer's text, for the parse or format calls
    inside the block, and put the earlier limit back afterwards. A score is any whole number
    of any size, and Python 3.11 and later refuse to read or print more than 4300 digits
    unless told otherwise. Python 3.9 has no limit, so there this does nothing."""
    if not hasattr(sys, "set_int_max_str_digits"):
        yield
        return
    before = sys.get_int_max_str_digits()
    sys.set_int_max_str_digits(0)
    try:
        yield
    finally:
        sys.set_int_max_str_digits(before)


def _exact_two_places(quotient):
    """A Fraction as text with two decimals, by integer arithmetic, halves to even. Only runs
    where a float could not hold the value."""
    hundredths = round(quotient * 100)
    with unlimited_int_digits():
        digits = str(abs(hundredths)).rjust(3, "0")
    return "%s%s.%s" % ("-" if hundredths < 0 else "", digits[:-2], digits[-2:])


def fraction_text(quotient):
    """A Fraction as text with two decimals: the float's rounding where the value fits in a
    float, so the output of every value that fitted before is unchanged, else exact."""
    try:
        return "%.2f" % float(quotient)
    except OverflowError:
        return _exact_two_places(quotient)


def mean(total, count):
    try:
        return "%.2f" % (float(total) / count)
    except OverflowError:
        # This path runs only where float could not hold the total.
        return _exact_two_places(Fraction(total, count))


def finish_result(folder, out, found, log, stopped, readers):
    """Append the tail every result ends with (spend, failed reads, the cut, a stop and the
    exit status), write the next numbered result file, and return the Result."""
    problems = []
    cut = log.get("cut") == "yes"
    lines = [value for key, value in log.items() if key.startswith("preflight ")]
    if not lines and all(reader.kind == "fake" for reader in readers):
        lines = ["preflight: skipped (no live reader, no author)"]
    out.extend(lines)
    out.append("spend tally: %s (a tally of declared costs, not measured spend); ceiling: %s"
               % (show(str(log.get("spend"))), show(str(log.get("spend ceiling")))))
    failed = [x for x in found if x.status == "failed"]
    out.append("failed reads: %d" % len(failed))
    for x in failed:
        line = "failed read %s: %s" % (show(x.read.id), show(x.reason))
        out.append(line)
        problems.append(line)
    if cut:
        line = "cut: ran %s of %s planned reads at spend ceiling %s" % (
            show(str(log.get("reads run"))), show(str(log.get("planned reads"))),
            show(str(log.get("spend ceiling"))))
        problems.append(line)
    else:
        line = "cut: no"
    out.append(line)
    if stopped is not None:
        line = "stopped: %s" % show(stopped)
        out.append(line)
        problems.append(line)

    exit_code = 2 if stopped is not None else 1 if (failed or cut) else 0
    out.append("exit status: %d" % exit_code)
    text = "".join(line + "\n" for line in out)
    number = 1
    while True:
        path = os.path.join(folder, "%s%d.txt" % (RESULT_STEM, number))
        try:
            write_new(folder, path, text, taken=True)
            break
        except FileExistsError:
            number += 1
    return Result(exit_code, True, text=text, error="\n".join(problems),
                  stopped=None if stopped is None else show(stopped))
