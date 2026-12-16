"""Packet read: blind lens reads of several documents sent together, gated by a weak packet.

The behaviour is stated in docs/specs/packet.md (revision 2). In short: freeze a plan and its
inputs by hash; for each lens read the control packets (a weak one for each tested part, and
one that plainly repeats material) and the packet itself; count a lens for a rule only when the
controls that rule needs fired; and score the packet's reads against the frozen rules.

The plan syntax, the lens, rule and fake-reader items and the earlier-plan lookup are
``panel``'s; the freeze file, the run folder and the live readers are ``reader_harness``'s.
This module starts no program.
"""

import difflib
import hashlib
import os
import stat

from career_track_record import panel, pdf_text, series
from career_track_record import reader_harness as harness

Result = harness.Result
PlanError = harness.PlanError
Unreadable = harness.Unreadable
RunFolderError = harness.RunFolderError
FREEZE_SUFFIX = harness.FREEZE_SUFFIX
MANIFEST = "manifest.tsv"
PROMPT_LABEL = harness.PROMPT_LABEL
_show = harness.show
_short = harness.short
_NAME = harness.NAME

# The line a freeze file holds to say which revision of the spec froze it.
REVISION_LINE = "revision: 2"
READ_LENS = panel.READ_LENS

# The kinds of packet a lens reads. The controls are read first, so that a run cut by the
# spend ceiling still has them.
WEAK = panel.WEAK
REPEAT = "repeat"
PACKET = "packet"
CONTROLS = (WEAK, REPEAT)
DOCUMENTS = CONTROLS + (PACKET,)
# Words a lens may not be named, because the plan's fake-reader and rules items use them.
RESERVED = ("all", "overall") + DOCUMENTS
# The field every part's score is read from, with the part's role after it.
SCORE = "SCORE-"
# The packet-level free-text field: what two parts say over again.
REPEATS = "REPEATS"
FREE_TEXT_FIELDS = panel.FREE_TEXT_FIELDS + (REPEATS,)

_CLAUSE = panel.clause_pattern(r"score-(?P<role>[A-Za-z0-9-]+)")
_LIST_KEYS = ("parts", "control", "lenses", "readers", "rules", "fake-reader")
_SCALAR_KEYS = ("posting", "packet", "stage", "control-at-most", "reads-per-reader",
                "control-reads-per-reader", "spend-ceiling", "read-timeout", "min-valid-reads",
                "follows", "series", "series-note", "author")

# The built-in prompt, word for word as docs/specs/packet.md section 2 gives it.
PROMPT = """Read LENS.txt for your role and score scale, then POSTING.txt and all
PART-*.txt files. The role of each part is its filename without PART- or .txt.
Judge these parts together against the posting from the perspective in
LENS.txt. Use only the supplied files.

Answer on standard output with each field starting a line as FIELD: value.
A value may continue until the next field. Fields may appear in any order.
Include READ, PRIOR, one SCORE-<role> for each part, and REPEATS.
The other fields are optional. Use each field at most once.

READ: any value
PRIOR: what you knew about the candidate before this read, or exactly nothing
SCORE-<role>: a whole-number score for this part on the scale in LENS.txt
STRENGTHS: what works for the role
DOUBTS: what raises doubts
UNDERSOLD: what the candidate could make more of
OVEREXPLAINED: what uses more space than it earns
OWNED: what the candidate clearly did or led
FLAG-FIXES: changes you suggest
REPEATS: which parts repeat the same substantive material, and what they repeat

Replace the SCORE-<role> template with one field per PART-<role>.txt,
using the exact role spelling from each filename.
For REPEATS, write exactly none if the parts do not repeat substantive material.
"""


def part_file(role):
    """The name a part has in a read folder."""
    return "PART-%s.txt" % role


# ------------------------------------------------------------------ the plan model

class Part(object):
    """One document of the packet: its role, its file and who drafted it."""

    def __init__(self, role, path, drafted_by):
        self.role = role
        self.path = path
        self.drafted_by = drafted_by


class Control(object):
    """A control packet: the part ``role`` swapped for the file ``path``. ``kind`` is
    ``weak`` or ``repeat``."""

    def __init__(self, kind, role, path, written_by):
        self.kind = kind
        self.role = role
        self.path = path
        self.written_by = written_by


class FakeRule(panel.FakeRule):
    """A panel fake rule over a packet's two documents and its reply fields."""

    FIELDS = ("READ", "PRIOR") + FREE_TEXT_FIELDS
    FIELD_PREFIXES = (SCORE,)
    DOCUMENT_NAMES = DOCUMENTS


class Plan(object):
    """The plan as an object. Relative paths are relative to the folder that holds it."""

    # What the harness asks of a plan that this command never sets.
    prompt = None
    replicate_of = None
    amends = None
    extends = None
    # The side of the test a rule's null share is checked against.
    sidedness = "two"

    def __init__(self, posting, name, stage, parts, controls, control_at_most, lenses, readers,
                 reads_per_reader=3, control_reads_per_reader=2, rules=(), fake_rules=(),
                 spend_ceiling=None, read_timeout=harness.DEFAULT_READ_TIMEOUT,
                 min_valid_reads=None, follows=None, series=None, series_note=None,
                 series_line=None, author=None):
        self.author = author
        self.posting = posting
        self.name = name
        self.stage = stage
        self.parts = list(parts)
        self.controls = list(controls)
        self.control_at_most = control_at_most
        self.lenses = list(lenses)
        self.readers = list(readers)
        self.reads_per_reader = reads_per_reader
        self.control_reads_per_reader = control_reads_per_reader
        self.rules = list(rules)
        self.fake_rules = list(fake_rules)
        self.spend_ceiling = spend_ceiling
        self.read_timeout = read_timeout
        self.min_valid_reads = min_valid_reads
        self.follows = follows
        self.series = series
        self.series_note = series_note
        self.series_line = series_line

    def roles(self):
        return [part.role for part in self.parts]

    def reads_of(self, document):
        """How many reads of one packet of the kind ``document`` each reader makes through
        each lens."""
        return (self.reads_per_reader if document == PACKET else self.control_reads_per_reader)

    def paths_of(self, control=None):
        """(role, file) for each part, in plan order, of the packet or of ``control``'s."""
        return [(part.role, control.path
                 if control is not None and part.role == control.role else part.path)
                for part in self.parts]

    def reads_per_lens(self):
        return len(self.readers) * (self.reads_per_reader
                                    + self.control_reads_per_reader * len(self.controls))

    def lens_of(self, arm):
        for lens in self.lenses:
            if lens.arm == arm:
                return lens
        return None

    def live_readers(self):
        return [r for r in self.readers if r.kind == "live"]


# ------------------------------------------------------------------ the plan file

def parse(path):
    """Read a plan file and return a Plan. Raises PlanError, naming each problem with the
    plan line number where there is one."""
    return parse_text(harness.plan_text(path))


def parse_text(text):
    with harness.unlimited_int_digits():
        return _parse_text(text)


def _parse_parts(state, items):
    parts = []
    for number, item in items:
        fields = state.fields(number, item)
        if fields is None:
            continue
        if len(fields) != 3:
            state.bad(number, "a part is written: <role> | <file> | drafted-by <who>")
            continue
        role, path, drafted = fields
        who = panel._written_by(drafted, "drafted-by")
        if not _NAME.match(role):
            state.bad(number, "a name holds letters, digits and - only: %s" % _short(role))
        elif role.lower() in [part.role.lower() for part in parts]:
            # Without regard to case: PART-<role>.txt must be one file on every file system.
            state.bad(number, "the part %s is named twice" % role)
        elif who is None:
            state.bad(number, "drafted-by is user, third-party, unknown or model <family>, "
                      "with more models as a comma list: %s" % _short(drafted))
        else:
            parts.append(Part(role, path, who))
    return parts


def _parse_controls(state, items, roles):
    controls = []
    for number, item in items:
        fields = state.fields(number, item)
        if fields is None:
            continue
        if len(fields) != 4 or fields[0] not in CONTROLS:
            state.bad(number, "a control is written: weak (or repeat) | <role> | <file> | "
                      "written-by <who>")
            continue
        kind, role, path, written = fields
        who = panel._written_by(written)
        if role not in roles:
            state.bad(number, "not a part of the plan: %s" % _short(role))
        elif who is None:
            state.bad(number, "written-by is user, third-party, unknown or model <family>, "
                      "with more models as a comma list: %s" % _short(written))
        elif kind == WEAK and any(c.kind == WEAK and c.role == role for c in controls):
            state.bad(number, "a part has one weak control: %s" % role)
        elif kind == REPEAT and any(c.kind == REPEAT for c in controls):
            state.bad(number, "a plan has one repeat control")
        else:
            controls.append(Control(kind, role, path, who))
    return controls


def _missing_controls(rules, controls):
    """One problem for each control a rule needs that the plan does not name."""
    clauses = [clause for rule in rules for _verdict, clause in rule.clauses]
    weak = [c.role for c in controls if c.kind == WEAK]
    problems = ["a rule tests score-%s, so the plan needs a weak control for %s" % (role, role)
                for role in dict.fromkeys(c.role for c in clauses if c.role is not None)
                if role not in weak]
    if (any(c.field == REPEATS for c in clauses)
            and not any(c.kind == REPEAT for c in controls)):
        problems.append("a rule tests REPEATS, so the plan needs a repeat control")
    return problems


def _parse_text(text):
    state = harness.ParseState()
    scalars, lists = harness.structure(state, text, _LIST_KEYS, _SCALAR_KEYS)

    def scalar(key):
        return scalars[key][1] if key in scalars else None

    def count(key, default, minimum=0):
        if key not in scalars:
            return default
        number, value = scalars[key]
        got = state.integer(number, key, value, minimum=minimum)
        return default if got is None else got

    for key in ("packet", "stage"):
        if key in scalars and not _NAME.match(scalars[key][1]):
            state.bad(scalars[key][0], "%s holds letters, digits and - only: %s"
                      % (key, _short(scalars[key][1])))
    control_at_most = None
    if "control-at-most" in scalars:
        number, value = scalars["control-at-most"]
        control_at_most = state.signed(number, "control-at-most", value)
    follows = scalar("follows")
    if follows is not None and not follows.endswith(FREEZE_SUFFIX):
        state.bad(scalars["follows"][0], "follows must name a .freeze file")
    if "series-note" in scalars and "series" not in scalars:
        state.bad(scalars["series-note"][0],
                  "series-note is set but the plan names no series file; add a series line, "
                  "or remove series-note")
    elif "series-note" in scalars and "\t" in scalars["series-note"][1]:
        state.bad(scalars["series-note"][0], "series-note may not hold a tab")
    reads = count("reads-per-reader", 3, minimum=1)
    control_reads = count("control-reads-per-reader", 2, minimum=1)
    spend_ceiling = count("spend-ceiling", None)
    read_timeout = count("read-timeout", harness.DEFAULT_READ_TIMEOUT)
    min_valid_reads = count("min-valid-reads", None, minimum=1)

    parts = _parse_parts(state, lists.get("parts", []))
    roles = [part.role for part in parts]
    controls = _parse_controls(state, lists.get("control", []), roles)

    for number, item in lists.get("lenses", []):
        extras = [piece.strip() for piece in item.split(" | ")[2:]]
        if any(extra.split(" ", 1)[0] == "criteria" for extra in extras):
            state.bad(number, "a packet lens takes no criteria; it scores each part")
    lenses = panel.parse_lenses(state, lists.get("lenses", []), RESERVED, since="")
    arms = dict((lens.name, lens.arm) for lens in lenses)
    readers = harness.parse_readers(state, lists.get("readers", []), family=True)

    def clauses_of(state, number, rule):
        return panel._rule_clauses(state, number, rule, pattern=_CLAUSE,
                                   free_text=FREE_TEXT_FIELDS, score_word="score-<role>",
                                   roles=roles)

    rules = panel.parse_rules(state, lists.get("rules", []), arms, clauses_of=clauses_of)

    fake_rules, rule_lines = [], []
    for number, item in lists.get("fake-reader", []):
        rule = panel._fake_rule(state, number, item, arms,
                                len(readers) * (reads + control_reads * len(controls)),
                                make=FakeRule, roles=roles)
        if rule is not None:
            fake_rules.append(rule)
            rule_lines.append(number)
    if fake_rules and not any(r.kind == "fake" for r in readers):
        state.bad(rule_lines[0], "fake-reader rules, but the plan has no fake reader")

    for key, what in (("posting", "names no posting"), ("packet", "names no packet"),
                      ("stage", "names no stage")):
        if key not in scalars:
            state.problems.append("the plan %s" % what)
    if "control-at-most" not in scalars and any(c.kind == WEAK for c in controls):
        state.problems.append("the plan sets no control-at-most")
    if len(lists.get("parts", [])) < 2:
        state.problems.append("the plan needs two or more parts")
    if not lenses:
        state.problems.append("the plan names no lens")
    if not lists.get("readers"):
        state.problems.append("the plan has no reader")
    if not lists.get("rules"):
        state.problems.append("the plan has no rule")
    if not state.problems:
        # Only of a plan with no other fault: a bad control line is not also a missing one.
        state.problems.extend(_missing_controls(rules, controls))
    if state.problems:
        raise PlanError(state.problems)
    return Plan(scalar("posting"), scalar("packet"), scalar("stage"), parts, controls,
                control_at_most, lenses, readers, reads_per_reader=reads,
                control_reads_per_reader=control_reads, rules=rules, fake_rules=fake_rules,
                spend_ceiling=spend_ceiling, read_timeout=read_timeout,
                min_valid_reads=min_valid_reads, follows=follows,
                author=scalar("author"), series=scalar("series"), series_note=scalar("series-note"),
                series_line=scalars["series"][0] if "series" in scalars else None)


# ------------------------------------------------------------------ files and hashes

def prompt_sha256():
    return harness.sha256_text(PROMPT)


def _inputs(plan, plan_path):
    """Ordered (label, absolute path) of the plan file and every input it names."""
    folder = harness.folder_of(plan_path)
    named = [plan.posting] + [part.path for part in plan.parts]
    named += [control.path for control in plan.controls]
    named += [lens.path for lens in plan.lenses]
    if plan.follows is not None:
        named.append(plan.follows)
    items = [(os.path.basename(plan_path), os.path.abspath(plan_path))]
    items += [(label, os.path.join(folder, label)) for label in named]
    return harness.unique_inputs(items)


def _manifest_input_problems(plan_path, plan):
    folder = harness.folder_of(plan_path)
    manifest = os.path.join(folder, MANIFEST)
    paths = _inputs(plan, plan_path) + [(os.path.basename(plan_path) + FREEZE_SUFFIX,
                                        plan_path + FREEZE_SUFFIX)]
    if plan.series is not None:
        paths.append((plan.series, os.path.join(folder, plan.series)))
    for reader in plan.live_readers():
        paths.extend((word, word) for word in harness.reader_arguments(reader)
                     if word is not None and os.path.isabs(word))
    for label, path in paths:
        aliases = os.path.realpath(path) == os.path.realpath(manifest)
        if not aliases:
            try:
                aliases = os.path.samefile(path, manifest)
            except (OSError, ValueError):
                pass
        if aliases:
            return ["%s is reserved; input %s names or aliases it" % (MANIFEST, _show(label))]
    return []


def _manifest_bytes(plan, captured):
    return "".join("%s\t%s\n" % (part.role, harness.sha256_text(captured[part.path]))
                   for part in plan.parts).encode("utf-8")


def _read_manifest(folder):
    path = os.path.join(folder, MANIFEST)
    if not stat.S_ISREG(os.lstat(path).st_mode):
        raise OSError("manifest is not a regular file")
    return harness.read_bytes(folder, path)


def _record_matches_manifest(lines, digest):
    return [line for line in lines if line.startswith("manifest sha256:")] == [
        "manifest sha256: %s" % digest]


def _round_matches(freeze_path, freeze_hash, plan_hash, manifest_hash):
    """Match a series entry to the freeze and manifest bound by its original run."""
    folder = harness.folder_of(freeze_path)
    plan_name = os.path.basename(freeze_path)[:-len(FREEZE_SUFFIX)]
    record_path = os.path.join(folder, RUN_RECORD)
    if not os.path.isfile(freeze_path) or not os.path.isfile(record_path):
        return False
    try:
        freeze = harness.read_bytes(folder, freeze_path)
        record = harness.read_bytes(folder, record_path).decode("utf-8")
        manifest = _read_manifest(folder)
        lines = freeze.decode("utf-8").split("\n")
    except (OSError, RunFolderError, UnicodeDecodeError):
        return False
    actual_freeze = hashlib.sha256(freeze).hexdigest()
    return (REVISION_LINE in lines
            and (freeze_hash is None or actual_freeze == freeze_hash)
            and dict(harness._freeze_hashes(lines)).get(plan_name) == plan_hash
            and record.startswith("freeze sha256: %s\n" % actual_freeze)
            and _record_matches_manifest(record.split("\n"), manifest_hash)
            and hashlib.sha256(manifest).hexdigest() == manifest_hash)


def _series_refusal(plan, path, sub, environ):
    refused = series.refusal(plan, path, sub, environ, (RUN_RECORD, MANIFEST))
    if refused is not None:
        return Result(refused[0], False, refusal=refused[1])
    return None


def _series_facts(plan, path, recorded, freeze_hash, manifest_hash, environ):
    return series.packet_facts(plan, path, recorded, freeze_hash, manifest_hash,
                               _round_matches, environ)


def _content_problems(plan_path, plan):
    """The problems the files show before any read: one that cannot be read, a blank lens,
    two parts that are the same, or a control whose replacement is empty or changes no line.
    A file that is not there is reported as a missing input by the hash stage."""
    folder = harness.folder_of(plan_path)
    problems = []

    def lines_of(label, read):
        path = os.path.join(folder, label)
        if not os.path.isfile(path):
            return None
        try:
            return harness.collapsed_lines(read(path))
        except Unreadable as exc:
            problems.append("cannot read %s: %s" % (_show(label), exc))
            return None

    lines_of(plan.posting, harness.read_text)
    for lens in plan.lenses:
        lines_of(lens.path, panel.lens_text)
    parts = [(part.role, lines_of(part.path, harness.read_text)) for part in plan.parts]
    for index, (role, lines) in enumerate(parts):
        for other, theirs in parts[index + 1:]:
            if lines is not None and theirs is not None and not harness.changed_lines(lines,
                                                                                     theirs):
                problems.append("two parts show no changed line: %s and %s" % (role, other))
    for control in plan.controls:
        swapped = lines_of(control.path, harness.read_text)
        original = dict(parts)[control.role]
        if swapped is None:
            continue
        if not swapped:
            problems.append("the %s control for %s is empty: %s"
                            % (control.kind, control.role, _show(control.path)))
        elif original is not None and not harness.changed_lines(original, swapped):
            problems.append("the %s control shows no changed line against the part it "
                            "replaces (%s): %s"
                            % (control.kind, control.role, _show(control.path)))
    return problems


def _read_plan(path):
    try:
        return parse(path)
    except (PlanError, OSError, Unreadable, RunFolderError, UnicodeDecodeError):
        return None


def _revision_problem(freeze_path):
    """None when the freeze file holds exactly one line ``revision: 2``, or when it is missing
    or cannot be read (the harness reports those), else the problem."""
    try:
        with open(freeze_path, encoding="utf-8") as handle:
            lines = handle.read().split("\n")
    except (OSError, UnicodeDecodeError):
        return None
    return None if lines.count(REVISION_LINE) == 1 else "frozen under an earlier revision"


def _earlier_plan(folder, plan):
    """panel's lookup of the plan ``follows`` names, read as a packet plan."""
    return panel._named_plan(folder, plan.follows, "the earlier plan is missing",
                             "the earlier plan cannot be read", read=_read_plan,
                             revision_problem=_revision_problem)


def _held_lines(path):
    """The plan's lines, line ends kept, without its parts block and its follows line: what a
    following round must keep byte for byte. Each is (line number, key, text)."""
    held, key = [], None
    for number, line in enumerate(harness.plan_text(path).splitlines(True), 1):
        stripped = line.strip()
        if stripped and not stripped.startswith("#") and line[0] not in " \t":
            key = stripped.partition(":")[0].strip()
            if key == "follows":
                continue
        if key == "parts" and (line[0] in " \t" or stripped.startswith("parts")):
            continue
        held.append((number, key, line))
    return held


def _entry_differences(plan_path, first_path):
    """The first place the plan differs from the earlier one outside the parts block and the
    follows line, named with this plan's line where it has one."""
    mine, theirs = _held_lines(plan_path), _held_lines(first_path)
    matcher = difflib.SequenceMatcher(None, [x[2] for x in theirs], [x[2] for x in mine],
                                      autojunk=False)
    for tag, i1, _i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            continue
        if j2 > j1:
            number, key, _text = mine[j1]
            where = "plan line %d: " % number
        else:
            key, where = theirs[i1][1], ""
        return ["%sa follows round keeps %s as the earlier plan has it; only the parts may "
                "differ" % (where, _short(key or "the opening lines"))]
    return []


def _follows_problems(plan_path, plan, programs=None):
    """The problems of a round against the one it follows: every entry but the parts is as the
    earlier plan has it, byte for byte, and so is every input but the parts."""
    if plan.follows is None:
        return []
    folder = harness.folder_of(plan_path)
    freeze_path = os.path.join(folder, plan.follows)
    if not os.path.isfile(freeze_path):
        return []
    if os.path.realpath(os.path.dirname(freeze_path)) == os.path.realpath(folder):
        return ["follows names a run in this folder: %s" % _show(plan.follows)]
    first, _path, recorded, problems = _earlier_plan(folder, plan)
    if first is None:
        return problems
    problems = _entry_differences(plan_path, freeze_path[:-len(FREEZE_SUFFIX)])
    if problems:
        return problems
    # Named one by one: a file that is also a part's file is still held.
    held = [plan.posting] + [control.path for control in plan.controls]
    held += [lens.path for lens in plan.lenses]
    for label in dict.fromkeys(held):
        path = os.path.join(folder, label)
        if os.path.isfile(path) and recorded.get(label) != harness.sha256_file(path):
            problems.append("changed since the earlier round: %s" % _show(label))
    if recorded.get(PROMPT_LABEL) != prompt_sha256():
        problems.append("changed since the earlier round: %s" % PROMPT_LABEL)
    if programs:
        data = harness.read_bytes(folder, freeze_path)
        earlier = harness._freeze_programs(data.decode("utf-8").split("\n"))
        for reader, words in programs.items():
            first_words = earlier.get(reader, {})
            for number in sorted(first_words.keys() | words.keys()):
                if first_words.get(number) != words.get(number):
                    problems.append("changed since the earlier round: reader %s program (word %d)"
                                    % (reader, number))
    return problems


def _run_folder_problems(folder):
    problems = harness.run_folder_problems(folder)
    result_prefix = harness.RESULT_STEM
    for name in sorted(harness.listdir(folder, folder)):
        if name == RUN_RECORD or (name.startswith(result_prefix) and name.endswith(".txt")
                                  and name[len(result_prefix):-4].isdecimal()):
            problems.append("the run folder already holds a run: %s%s"
                            % (_show(name), harness.redirect_hint(os.path.join(folder, name))))
    return problems


def freeze(plan_path, environ=None):
    """Read the plan, hash it and every input it names, and write the freeze file beside it.
    Every plan problem is found here."""
    try:
        plan = parse(plan_path)
    except PlanError as exc:
        return Result(2, False, error="\n".join(exc.problems))
    folder = harness.folder_of(plan_path)
    refused = _series_refusal(plan, plan_path, "freeze", environ)
    if refused is not None:
        return refused
    try:
        problems = _run_folder_problems(folder) + _manifest_input_problems(plan_path, plan)
        if not problems:
            problems = _content_problems(plan_path, plan)
        if not problems and plan.series is not None:
            facts = _series_facts(plan, plan_path, None, None, None, environ)
            problems = series.packet_problems(facts, plan.series_line)
    except RunFolderError as exc:
        return Result(2, False, error=exc.line)
    if problems:
        return Result(2, False, error="\n".join(problems))
    with harness.unlimited_int_digits():
        return harness.freeze(
            plan_path, parse, _inputs, prompt_sha256(),
            record_lines=(REVISION_LINE, "stage: %s" % plan.stage),
            program_check=lambda programs: _follows_problems(plan_path, plan, programs))


# ------------------------------------------------------------------ reads and replies

# The record of a run: the freeze it ran under and every planned slot, written before any
# reader is started, then what became of each slot.
RUN_RECORD = "run-record.txt"


class PlannedRead(object):
    """One read: of the packet (``control`` None) or of one control's packet."""

    def __init__(self, arm, number, reader, control=None):
        self.arm = arm
        self.number = number
        self.reader = reader
        self.control = control
        self.document = PACKET if control is None else control.kind

    @property
    def id(self):
        return "%s/%d" % (self.arm, self.number)

    @property
    def role(self):
        return "-" if self.control is None else self.control.role

    def reply_path(self):
        return "%s/%s/%d/%s" % (harness.READS_DIR, self.arm, self.number, harness.READ_REPLY)


def _planned_reads(plan):
    """Every read in run order: lens by lens, each control and then the packet, each reader's
    reads in turn, numbered across the lens."""
    reads = []
    for lens in plan.lenses:
        number = 0
        for control in plan.controls + [None]:
            for reader in plan.readers:
                for _ in range(plan.reads_of(PACKET if control is None else control.kind)):
                    number += 1
                    reads.append(PlannedRead(lens.arm, number, reader.name, control))
    return reads


def _key_text(planned):
    return "".join("%s\t%s\t%s\t%s\n" % (r.id, r.reader, r.document, r.role) for r in planned)


def _slot_lines(planned):
    ordinal = {}
    lines = []
    for r in planned:
        group = (r.arm, r.reader, r.document, r.role)
        ordinal[group] = ordinal.get(group, 0) + 1
        lines.append("slot %s %s %s %s %d %s" % (r.id, r.reader, r.document, r.role,
                                                 ordinal[group], r.reply_path()))
    return lines


class Reply(object):
    """A parsed reply. ``failure`` is None for a valid read, else the reason it failed."""

    def __init__(self):
        self.failure = None
        self.scores = {}
        self.flagged = ()
        self.prior_flag = None


def reply_labels(roles):
    return ("READ", "PRIOR") + tuple(SCORE + role for role in roles) + FREE_TEXT_FIELDS


def parse_reply(text, roles):
    """Parse a reply. READ, PRIOR, every part's score and REPEATS are required once each."""
    reply = Reply()
    fields, _first, repeated = harness.split_fields(text, reply_labels(roles))
    reply.prior_flag = harness.prior_flag(fields)
    reply.flagged = tuple(f for f in FREE_TEXT_FIELDS
                          if fields.get(f, "") not in ("", panel.NONE))
    if repeated:
        reply.failure = "%s appears twice" % repeated[0]
        return reply
    for label in ("READ", "PRIOR") + tuple(SCORE + role for role in roles) + (REPEATS,):
        if label not in fields:
            reply.failure = "missing %s" % label
            return reply
    if not fields[REPEATS]:
        reply.failure = "%s is blank" % REPEATS
        return reply
    with harness.unlimited_int_digits():
        for role in roles:
            value = harness.whole_number(fields[SCORE + role])
            if value is None:
                reply.failure = "%s%s is not an integer" % (SCORE, role)
                return reply
            reply.scores[role] = value
    return reply


def fake_reply(read, rules, texts, roles):
    """The fake reader's reply to one read of the parts ``texts`` (by role)."""
    scores = dict((role, 5) for role in roles)
    values = {"READ": read.id, "PRIOR": "nothing", REPEATS: panel.NONE}
    for label in panel.FREE_TEXT_FIELDS:
        values[label] = panel.NONE
    written, omitted = set(), set()
    for rule in rules:
        if not panel._fires(rule, read):
            continue
        if rule.kind in ("score", "score-containing"):
            for role in (roles if rule.role is None else [rule.role]):
                if rule.kind == "score" or rule.text in texts[role]:
                    scores[role] = rule.score
        elif rule.kind == "omit":
            omitted.add(rule.field)
        elif rule.field in written:
            values[rule.field] += " " + rule.text
        else:
            values[rule.field] = rule.text
            written.add(rule.field)
    with harness.unlimited_int_digits():
        for role in roles:
            values.setdefault(SCORE + role, str(scores[role]))
    return "".join("%s: %s\n" % (label, values[label]) for label in reply_labels(roles)
                   if label not in omitted and label in values)


# ------------------------------------------------------------------ run

def _append(folder, lines):
    """Add lines to the run record, never following a link."""
    path = os.path.join(folder, RUN_RECORD)
    try:
        descriptor = os.open(path, os.O_WRONLY | os.O_APPEND | getattr(os, "O_NOFOLLOW", 0))
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="") as handle:
            handle.write("".join("%s\n" % line for line in lines))
    except OSError as exc:
        raise RunFolderError("write", RUN_RECORD, harness.reason_of(exc))


def _checked(plan_path):
    """(refusal or None, plan, recorded, freeze hash, programs): the checks before a run and
    before a score."""
    freeze_path = plan_path + FREEZE_SUFFIX
    if _revision_problem(freeze_path) is not None:
        return (Result(2, False, error="frozen under an earlier revision: %s"
                       % _show(os.path.basename(freeze_path))), None, None, None, None)
    plan, problems, recorded, freeze_hash, programs = harness.verify(
        plan_path, parse, _inputs, prompt_sha256(), True)
    if plan is not None and not problems:
        problems = _manifest_input_problems(plan_path, plan)
        if not problems:
            problems = (_follows_problems(plan_path, plan, programs)
                        + _content_problems(plan_path, plan))
    refusal = Result(2, False, error="\n".join(problems)) if problems else None
    return refusal, plan, recorded, freeze_hash, programs


def run(plan_path, live=False, environ=None, author=None, author_variants=()):
    """Check, key, read and score. Writes the key, the reads, the run log, the run record and
    a result."""
    try:
        with harness.unlimited_int_digits():
            return _run(plan_path, live, environ, author, author_variants)
    except harness.PlanError as exc:
        return Result(2, False, error="\n".join(exc.problems))
    except RunFolderError as exc:
        return Result(2, False, error=exc.line)


def _capture_text(folder, label, recorded):
    """Read the bytes once and give the reader text from those verified bytes."""
    data = harness.read_bytes(folder, os.path.join(folder, label))
    if hashlib.sha256(data).hexdigest() != recorded.get(label):
        raise RunFolderError("read", label, "changed since the freeze: %s" % _show(label))
    try:
        if label.lower().endswith(".pdf"):
            return pdf_text.pdf_text("-", data=data)
        return data.decode("utf-8")
    except pdf_text.PdfTextError as exc:
        raise RunFolderError("read", label, "pdftotext " + exc.reason)
    except UnicodeDecodeError:
        raise RunFolderError("read", label, "not valid UTF-8")


def _run(plan_path, live, environ, author=None, author_variants=()):
    folder = harness.folder_of(plan_path)
    refusal, plan, recorded, freeze_hash, programs = _checked(plan_path)
    if refusal is not None:
        return refusal
    refused = _series_refusal(plan, plan_path, "run", environ)
    if refused is not None:
        return refused
    problems = _run_folder_problems(folder)
    manifest_path = os.path.join(folder, MANIFEST)
    if os.path.lexists(manifest_path):
        problems.append("the run folder already holds %s" % MANIFEST)
    facts = None
    if not problems and plan.series is not None:
        facts = _series_facts(plan, plan_path, recorded, freeze_hash, None, environ)
        problems = series.packet_problems(facts, plan.series_line)
    for reader in plan.readers:
        problems += harness.program_changes(reader, programs)
    if problems:
        return Result(2, False, error="\n".join(problems))
    planned = _planned_reads(plan)
    if plan.live_readers() and not live:
        return Result(0, True, text=harness.live_preview(plan.readers, plan.spend_ceiling,
                                                         planned) + "not run\n")
    prompt = PROMPT
    if harness.sha256_text(prompt) != recorded.get(PROMPT_LABEL):
        return Result(2, False, error="changed since the freeze: %s" % PROMPT_LABEL)
    input_paths = [plan.posting] + [part.path for part in plan.parts]
    input_paths += [control.path for control in plan.controls]
    input_paths += [lens.path for lens in plan.lenses]
    captured = {path: _capture_text(folder, path, recorded) for path in dict.fromkeys(input_paths)}
    lens_texts = {lens.arm: captured[lens.path] for lens in plan.lenses}
    texts = {control: {role: captured[path] for role, path in plan.paths_of(control)}
             for control in plan.controls + [None]}
    checked = harness.preflight(
        plan_path, plan, author, author_variants, [*captured.items(), (PROMPT_LABEL, prompt)],
        (harness.READ_POSTING, READ_LENS, *(part_file(role) for role in plan.roles())), programs)
    manifest = _manifest_bytes(plan, captured)
    manifest_hash = hashlib.sha256(manifest).hexdigest()
    key_text = _key_text(planned)
    harness.write_new(folder, manifest_path, manifest)
    harness.write_new(folder, os.path.join(folder, RUN_RECORD), "".join(
        "%s\n" % line for line in ["freeze sha256: %s" % freeze_hash,
                                   "manifest sha256: %s" % manifest_hash,
                                   "key sha256: %s" % harness.sha256_text(key_text)]
        + _slot_lines(planned)))

    def prepare(where, read):
        for role, text in texts[read.control].items():
            harness.write_new(folder, os.path.join(where, part_file(role)), text)
        harness.write_new(folder, os.path.join(where, harness.READ_POSTING), captured[plan.posting])
        harness.write_new(folder, os.path.join(where, READ_LENS), lens_texts[read.arm])
        harness.write_new(folder, os.path.join(where, harness.READ_PROMPT), prompt)

    accounted = set()
    pending = None

    def outcome(read, reason):
        if reason is None:
            data = harness.read_bytes(folder, os.path.join(folder, read.reply_path()))
            return "done %s %s" % (read.id, hashlib.sha256(data).hexdigest())
        return "failed %s %s" % (read.id, _show(reason))

    def after_read(read, reason):
        nonlocal pending
        pending = (read, reason)
        _append(folder, [outcome(read, reason)])
        accounted.add(read.id)
        pending = None

    def reply_of(read):
        return fake_reply(read, plan.fake_rules, texts[read.control], plan.roles())

    stopped = None
    try:
        stopped = harness.run_reads(folder, planned, plan.readers, plan.spend_ceiling,
                                    plan.read_timeout, key_text, prepare, reply_of, programs,
                                    checked, after_read=after_read)
    except KeyboardInterrupt:
        stopped = "interrupted"
        if pending is not None:
            read, reason = pending
            line = outcome(read, reason)
            record = harness.read_bytes(folder, os.path.join(folder, RUN_RECORD)).decode("utf-8")
            complete, _, tail = record.rpartition("\n")
            if complete.rsplit("\n", 1)[-1] != line and line.startswith(tail):
                _append(folder, [line[len(tail):]])
            accounted.add(read.id)
    finally:
        _append(folder, ["unrun %s" % r.id for r in planned if r.id not in accounted]
                + ([] if stopped is None else ["stopped: %s" % stopped]))
    if facts is not None:
        facts.digests[plan.name] = (manifest_hash, "the parts manifest")
    return harness.scored_after_run(stopped, lambda: _score_and_write(
        plan_path, plan, recorded, freeze_hash, programs, manifest_hash, facts))


# ------------------------------------------------------------------ score

def score(plan_path, environ=None):
    """Score the replies in the run folder again, against the freeze and the run record.
    Writes a new result."""
    try:
        with harness.unlimited_int_digits():
            refusal, plan, recorded, freeze_hash, programs = _checked(plan_path)
            if refusal is not None:
                return refusal
            refused = _series_refusal(plan, plan_path, "score", environ)
            if refused is not None:
                return refused
            folder = harness.folder_of(plan_path)
            captured = {part.path: _capture_text(folder, part.path, recorded)
                        for part in plan.parts}
            expected = _manifest_bytes(plan, captured)
            try:
                manifest = _read_manifest(folder)
            except (OSError, RunFolderError):
                return Result(2, False, error="missing or unreadable %s" % MANIFEST)
            if manifest != expected:
                return Result(2, False, error="%s does not match the frozen parts" % MANIFEST)
            manifest_hash = hashlib.sha256(manifest).hexdigest()
            facts = None
            if plan.series is not None:
                facts = _series_facts(plan, plan_path, recorded, freeze_hash, manifest_hash,
                                      environ)
                problems = series.packet_problems(facts, plan.series_line)
                if problems:
                    return Result(2, False, error="\n".join(problems))
            return _score_and_write(plan_path, plan, recorded, freeze_hash, programs,
                                    manifest_hash, facts)
    except RunFolderError as exc:
        return Result(2, False, error=exc.line)


def _bound_records(folder, plan, freeze_hash, manifest_hash, log):
    """(one record per planned read, None) from the run record and the replies it vouches
    for, or (None, the reason the two do not match)."""
    planned = _planned_reads(plan)
    for name in (RUN_RECORD, harness.KEY_FILE):
        if not os.path.isfile(os.path.join(folder, name)):
            return None, "the run folder holds no %s" % name
    lines = harness.read_bytes(folder, os.path.join(folder, RUN_RECORD)).decode(
        "utf-8", errors="replace").split("\n")
    key = harness.read_bytes(folder, os.path.join(folder, harness.KEY_FILE))
    if "freeze sha256: %s" % freeze_hash not in lines[:1]:
        return None, "the run record is not of this freeze"
    if not _record_matches_manifest(lines, manifest_hash):
        return None, "the manifest does not match the run record"
    if [x for x in lines if x.startswith("slot ")] != _slot_lines(planned):
        return None, "the run record's slots are not the plan's"
    digest = hashlib.sha256(key).hexdigest()
    if key != _key_text(planned).encode("utf-8") or "key sha256: %s" % digest not in lines:
        return None, "the key file does not match the run record"
    outcomes = {}
    for line in lines:
        word, _space, rest = line.partition(" ")
        if word in ("done", "failed", "unrun"):
            read_id, _space, detail = rest.partition(" ")
            if read_id in outcomes:
                return None, "the run record accounts twice for read %s" % _show(read_id)
            outcomes[read_id] = (word, detail)
    if set(outcomes) != set(r.id for r in planned):
        return None, "the run record does not account for every slot"
    for found in harness.reply_files(folder):
        if found not in [r.reply_path() for r in planned]:
            return None, "a reply has no slot: %s" % _show(found)
    records = []
    for read in planned:
        word, detail = outcomes[read.id]
        path = os.path.join(folder, read.reply_path())
        if word == "failed":
            if os.path.lexists(path):
                return None, "a failed slot holds a reply: %s" % read.id
            records.append(harness.Record(read, "failed", reason=detail))
            continue
        if word == "unrun":
            if os.path.lexists(path):
                return None, "an unrun slot holds a reply: %s" % read.id
            records.append(harness.Record(read, "not run"))
            continue
        if not os.path.isfile(path):
            return None, "a recorded reply is missing: %s" % read.id
        data = harness.read_bytes(folder, path)
        if hashlib.sha256(data).hexdigest() != detail:
            return None, "a reply does not match the run record: %s" % read.id
        reply = parse_reply(data.decode("utf-8", errors="replace"), plan.roles())
        status = "failed" if reply.failure else "valid"
        records.append(harness.Record(read, status, reply, reply.failure))
    stops = [line[len("stopped: "):] for line in lines if line.startswith("stopped: ")]
    ran = [read for read in planned if outcomes[read.id][0] != "unrun"]
    costs = harness.costs_of(plan.readers)
    spent = sum(costs[read.reader] for read in ran)
    ceiling = plan.spend_ceiling
    cut = not stops and len(ran) < len(planned)
    expected = {"key sha256": digest, "planned reads": str(len(planned)),
                "reads run": str(len(ran)), "spend": str(spent),
                "spend ceiling": "none" if ceiling is None else str(ceiling),
                "cut": "yes" if cut else "no", "stopped": stops[0] if stops else None}
    if (len(stops) > 1 or ran != planned[:len(ran)]
            or (cut and (ceiling is None or spent < ceiling))
            or any(log.get(key) != value for key, value in expected.items())):
        return None, "the run log does not match the run record"
    return records, None


def _excluded(record, not_blind):
    """Why a valid reply counts nowhere, or None when it counts."""
    if record.read.reader in not_blind:
        return "the reader is marked not-blind"
    return record.reply.prior_flag


def _control_problem(plan, control, records, not_blind):
    """Why one control did not fire on one lens, or None when it did. ``records`` are that
    lens's reads of that control."""
    planned = [x for x in records if x.read.reader not in not_blind]
    counted = [x for x in planned if x.status == "valid" and x.reply.prior_flag is None]
    if not planned:
        return "no planned blind read"
    if not counted:
        return "no countable reply"
    if len(counted) < len(planned):
        return "%d of %d planned blind reads are countable" % (len(counted), len(planned))
    if control.kind == REPEAT:
        missed = [x.read.id for x in counted if REPEATS not in x.reply.flagged]
        return "REPEATS not flagged on %s" % ", ".join(missed) if missed else None
    high = [x.read.id for x in counted
            if x.reply.scores[control.role] > plan.control_at_most]
    if high:
        return "score-%s above %d on %s" % (control.role, plan.control_at_most,
                                            ", ".join(high))
    return None


def _required(plan, rule):
    """(the controls ``rule`` needs, a free-text field it tests that no control exercises)."""
    clauses = [clause for _verdict, clause in rule.clauses]
    roles = set(c.role for c in clauses if c.role is not None)
    needs = [c for c in plan.controls
             if (c.kind == WEAK and c.role in roles)
             or (c.kind == REPEAT and any(x.field == REPEATS for x in clauses))]
    other = [c.field for c in clauses if c.field not in (None, REPEATS)]
    return needs, (other[0] if other else None)


def _verdict(plan, rule, counted, missing):
    """(verdict, reason or None) of a rule over its countable packet reads, with the read
    floor and the lift panel has."""
    verdict = "INCONCLUSIVE"
    for kind, clause in rule.clauses:
        if panel._clause_holds(clause, counted)[0]:
            verdict = kind
            break
    floor = plan.min_valid_reads
    if floor is None:
        return verdict, None
    if len(counted) < floor:
        return "INCONCLUSIVE", "below the read floor (%d counted reads, floor %d)" % (
            len(counted), floor)
    if verdict == "INCONCLUSIVE" and missing:
        possible = panel._possible_verdicts(rule, counted, missing)
        if len(possible) == 1 and possible[0] != "INCONCLUSIVE":
            return possible[0], ("lifted from INCONCLUSIVE: settled under every completion "
                                 "of %d missing reads; read floor %d met" % (missing, floor))
    return verdict, None


def _rule_result(plan, rule, records, not_blind, problems_of):
    """The lines of one rule: its verdict, its reasons and its evidence."""
    needs, other = _required(plan, rule)
    lenses = [lens for lens in plan.lenses if rule.lens in (None, lens.arm)]
    included, reasons = [], []
    for lens in lenses:
        missed = ["%s control for %s: %s" % (c.kind, c.role, problems_of[lens.arm, c])
                  for c in needs if problems_of[lens.arm, c] is not None]
        if other is not None:
            missed.append("no control exercises the field %s" % other)
        if missed:
            reasons.append("%s excluded: %s" % (lens.arm, "; ".join(missed)))
        else:
            included.append(lens.arm)
    label = "rule %s (%s)" % (rule.name, rule.lens or "overall")
    mine = [x for x in records if x.read.arm in included and x.read.control is None]
    counted = [x for x in mine
               if x.status == "valid" and _excluded(x, not_blind) is None]
    missing = len([x for x in mine
                   if x.status != "valid" and x.read.reader not in not_blind])
    verdict, reason = (_verdict(plan, rule, counted, missing) if included
                       else ("INCONCLUSIVE", None))
    line = "%s verdict: %s" % (label, verdict)
    if rule.lens is None:
        line += " (lenses: %s)" % (", ".join(included) or "none")
    if any(clause.role is not None for _k, clause in rule.clauses):
        line += " [uncalibrated]"
    out = [line]
    out += ["%s reason: %s" % (label, text) for text in reasons + ([reason] if reason else [])]
    for _kind, clause in rule.clauses:
        out.append(panel._evidence_line(label, clause, rule, counted, plan.sidedness))
    return verdict, out


def _changed_parts(plan_path, plan, current):
    """The line naming the parts that differ, by hash, from the round this one follows."""
    folder = harness.folder_of(plan_path)
    first, freeze_path, recorded, problems = _earlier_plan(folder, plan)
    if first is None:
        raise RunFolderError("read", plan.follows, "; ".join(problems) or "not found")
    before = dict((part.role, recorded.get(part.path)) for part in first.parts)
    now = {part.role: current.get(part.path) for part in plan.parts}
    changed = [role for role in dict.fromkeys(plan.roles() + first.roles())
               if before.get(role) != now.get(role)]
    return "changed since %s: %s" % (
        _show(os.path.basename(os.path.dirname(os.path.abspath(freeze_path)))),
        ", ".join(changed) or "none")


def _score_and_write(plan_path, plan, recorded, freeze_hash, programs, manifest_hash, facts):
    folder = harness.folder_of(plan_path)
    if not os.path.isfile(os.path.join(folder, harness.RUN_LOG)):
        return Result(2, False, error="the run folder holds no %s" % harness.RUN_LOG)
    log = harness.load_log(folder)
    records, problem = _bound_records(folder, plan, freeze_hash, manifest_hash, log)
    if problem is not None:
        return Result(2, False, error=problem)
    not_blind = harness.excluded_readers(plan.readers, log)
    out = ["plan sha256: %s" % _show(recorded.get(os.path.basename(plan_path), "unknown")),
           "freeze sha256: %s" % freeze_hash,
           "prompt sha256: %s" % _show(recorded.get(PROMPT_LABEL, "unknown"))]
    out.extend(harness.program_result_lines(plan.readers, programs))
    out.append("packet: %s" % _show(plan.name))
    out.append("stage: %s" % _show(plan.stage))
    if plan.follows is not None:
        out.append(_changed_parts(plan_path, plan, recorded))
    for part in plan.parts:
        out.append("part %s: %s (sha256 %s)" % (part.role, _show(part.path),
                                                _show(recorded.get(part.path, "unknown"))))
    for control in plan.controls:
        out.append("control %s for %s: %s" % (control.kind, control.role, _show(control.path)))
    for lens in plan.lenses:
        out.append("lens %s: %s (%s)" % (lens.arm, _show(lens.name), _show(lens.path)))
        out.append("%s author edited the version: %s" % (lens.arm, lens.author_edited))
    for reader in plan.readers:
        out.append("reader %s: family %s" % (_show(reader.name), _show(reader.family or "none")))
    for x in records:
        out.append("key %s: reader=%s document=%s role=%s"
                   % (x.read.id, _show(x.read.reader), x.read.document, x.read.role))
    valid = [x for x in records if x.status == "valid"]
    out.append("reads: planned %d, valid %d, failed %d, not run %d" % (
        len(records), len(valid), len([x for x in records if x.status == "failed"]),
        len([x for x in records if x.status == "not run"])))
    if not valid:
        out.append("DEAD: 0 of %d planned reads are valid" % len(records))
    for x in valid:
        why = _excluded(x, not_blind)
        if why is not None:
            out.append("excluded read %s: %s" % (x.read.id, _show(why)))
    problems_of = {}
    for lens in plan.lenses:
        for control in plan.controls:
            mine = [x for x in records
                    if x.read.arm == lens.arm and x.read.control is control]
            found = _control_problem(plan, control, mine, not_blind)
            problems_of[lens.arm, control] = found
            out.append("control %s %s %s: %s" % (
                lens.arm, control.kind, control.role,
                "fired" if found is None else "did not fire (%s)" % found))
        for role in plan.roles():
            pairs = [(x.read.reader, x.reply.scores[role]) for x in records
                     if x.read.arm == lens.arm and x.read.control is None
                     and x.status == "valid" and _excluded(x, not_blind) is None]
            line = panel._scores_line("scores %s %s" % (lens.arm, role), pairs)
            if line is not None:
                out.append(line + " [uncalibrated]")
    verdicts = []
    for rule in plan.rules:
        verdict, lines = _rule_result(plan, rule, records, not_blind, problems_of)
        verdicts.append((rule.name, verdict))
        out.extend(lines)
    out.append(harness.VALIDITY_LINE)
    result = harness.finish_result(folder, out, records, log, log.get("stopped"), plan.readers)
    if not valid and result.exit_code == 0:
        result.exit_code = 1
    if facts is not None and result.ran and result.exit_code in (0, 1):
        line, warning, failed = series.packet_after_result(facts, verdicts)
        result.text += line + "\n"
        result.warnings += warning
        if failed:
            result.exit_code = 1
    return result
