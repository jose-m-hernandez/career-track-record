"""Prepare and run a redacted panel and an optional résumé A/B comparison."""

import html
from pathlib import Path
import re
import shlex
import sys
import unicodedata

from career_track_record import ab, barred, build, panel, posting_file, storage, write_guard
from career_track_record import reader_harness as harness


LENSES = {
    "recruiter": "Read as a recruiter screening for the posting's requirements.",
    "hiring-manager": "Read as the hiring manager looking for relevant work and evidence of impact.",
}
RUBRIC = (
    "Score from 0 to 10. Use 0–4 for little relevant evidence, 5–6 for partial evidence, "
    "7–8 for clear evidence of fit, and 9–10 for specific evidence across the main requirements. "
    "Quote the text behind a doubt when possible. Note material gaps in DOUBTS.\n"
)
ANCHORS = {
    "strong": (
        "Customer Support Specialist, Pellmoor Kettle Company, remote, three years\n"
        "- Answered about 60 customer questions a day on the help desk and brought the usual "
        "first reply from a day down to under four hours.\n"
        "- Rewrote 40 reply templates, reviewed them every month and cut repeat contacts by "
        "18 percent.\n"
        "- Sent a weekly report on ticket volume, reply time and the most common problems to "
        "the operations lead, who used it to plan staffing.\n"
        "- Ran the booking and ticketing system, set up its queues and tags and trained six "
        "new agents to use it.\n"
    ),
    "weak": (
        "Weekend hobbyist\n"
        "- Tried several activities and enjoyed learning new things.\n"
        "- Interested in opportunities to help out wherever needed.\n"
    ),
}
# Who wrote each built-in anchor, as the plan records it.
ANCHOR_AUTHORS = {"strong": "model claude-sonnet-5-5", "weak": "model gpt-6"}
_CONTACT_LINE = re.compile(
    r"^\s*(?:[#>*•-]+\s*)?(?:contact(?:\s+(?:info(?:rmation)?|details))?"
    r"|e-?mail|phone|mobile|cell|tel(?:ephone)?|address|location|website|portfolio|linkedin|github)"
    r"\s*[:：].*$", re.I | re.M
)
_LINK = re.compile(
    r"\b(?:[a-z][a-z0-9+.-]*://|(?:mailto|tel):|www\.)[^\s<>\[\]()|]+"
    r"|(?<![@\w./])(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+[a-z]{2,63}"
    r"(?![\w-])(?:[/?#][^\s<>\[\]()|]*)?", re.I
)
_EMAIL = re.compile(r"(?<![\w@])[\w.!#$%&'*+/=?^`{|}~-]+@[\w.-]+\.[^\W\d_]{2,}", re.I)
_PHONE = re.compile(
    r"(?<![\w/])(?:\+?\d{1,3}[ .-]?)?(?:\(\d{2,4}\)[ .-]?|\d{2,4}[ .-])?"
    r"\d{3,4}[ .-]\d{4}(?:\s*(?:ext\.?|x|#)\s*\d+)?(?!\w)"
    r"|(?<!\w)\+?\d{7,15}(?:\s*(?:ext\.?|x|#)\s*\d+)?(?!\w)", re.I
)


class TryError(Exception):
    """The run could not be prepared or the reader could not be checked."""


def _normalized(text):
    return "".join(char for char in unicodedata.normalize("NFKC", text)
                   if unicodedata.category(char) != "Cf")


def _literal(values):
    words = [r"\s+".join(re.escape(word) for word in value.split())
             for value in sorted(values, key=len, reverse=True)]
    return re.compile(r"(?<!\w)(?:" + "|".join(words) + r")(?!\w)", re.I)


def redact(text, names, contacts=()):
    """Strip common contact forms and supplied literals, returning category counts."""
    text = _normalized(text)
    patterns = {"contact line": _CONTACT_LINE, "email": _EMAIL, "link": _LINK,
                "phone": _PHONE, "name": _literal(names)}
    if contacts:
        patterns["supplied contact"] = _literal(contacts)
    # Count on the original text except where two formats match the same token.
    counted = _EMAIL.sub("", text)
    counts = {label: len(pattern.findall(counted if label == "link" else text))
              for label, pattern in patterns.items()}
    text = _CONTACT_LINE.sub("", text)
    for label, pattern in patterns.items():
        if label != "contact line":
            text = pattern.sub("", text)
    lines = (line.strip().strip(" |,;/–—·•") for line in text.splitlines())
    clean = "\n".join(line if line.strip("#-*[]()<> .") else "" for line in lines).strip()
    if any(pattern.search(clean) for pattern in patterns.values()) or any(
            harness._name_count(barred.prepare(name), barred.prepare(clean)) for name in names):
        raise TryError("a supported name or contact form remains after redaction")
    if not clean:
        raise TryError("redaction left an empty document")
    return clean + "\n", counts


def _text(path):
    with path.open(encoding="utf-8-sig") as handle:
        text = handle.read()
    ident = storage.latest_in_text(text)
    if ident is not None:
        raise TryError(f"{path} holds every version, not one; write out the version to test "
                       f"first, then give try the file it writes: "
                       f"{storage.extract_command(path, ident)}")
    return text


def _resume(path):
    try:
        text = _text(path)
    except UnicodeDecodeError:
        raise TryError(f"{path} is not a text file; try reads a résumé written as Markdown build "
                       "source (.md) or plain text, so save its text as a UTF-8 .txt file "
                       "first") from None
    if path.suffix.lower() == ".md":
        lines = build.parse_source(text)
        return text, lines[0].text
    return text, None


def _posting(path):
    text = _text(path)
    if text.startswith("source_url:") or Path(str(path) + ".meta.json").is_file():
        return posting_file.read_posting(str(path)).body
    return text


def _reader_model_path():
    example = (Path(__file__).resolve().parents[2] / "examples" / "readers" / "model_reader.py")
    if example.is_file():
        return example
    from career_track_record_readers import __file__ as package_file
    return Path(package_file).resolve().with_name("model_reader.py")


def _reader_command(options):
    if options.reader == "fake":
        return "fake"
    if options.reader == "agent":
        # The person's own agent CLI, started isolated by the example reader: no API key.
        return shlex.join([str(Path(sys.executable).resolve()), "-I", str(_reader_model_path()),
                           options.agent])
    return shlex.join([str(Path(sys.executable).resolve()), "-I", str(_reader_model_path()),
                       "openai-api", options.model])


def _panel_plan(reader, fake, author, lens_author):
    plan = f"""posting: posting.txt
version: version.txt
anchors:
  strong | anchor-strong.txt | written-by {author["strong"]}
  weak | anchor-weak.txt | written-by {author["weak"]}
lenses:
  recruiter | recruiter.lens.txt | author-edited-version {lens_author}
  hiring-manager | hiring-manager.lens.txt | author-edited-version {lens_author}
readers:
  reader-1 | {reader}
reads-per-reader: 3
anchor-reads-per-reader: 3
anchor-strong-at-least: 7
anchor-weak-at-most: 4
rules:
"""
    for lens in LENSES:
        plan += (f"  {lens} | PASS if score at least 7 in 3 of 3; "
                 "FAIL if score at most 4 in 2 or more; otherwise INCONCLUSIVE\n")
    if fake:
        plan += ('fake-reader:\n  strong | score 9\n  weak | score 2\n  version | score 7\n'
                 '  version | write "Give an example of training a new volunteer." in DOUBTS\n')
    return plan


def _ab_plan(reader, fake, family):
    plan = f"""posting: posting.txt
versions:
  base | resume.txt | drafted-by unknown
  alternate | alternate.txt | drafted-by unknown
comparisons:
  base vs alternate
readers:
  reader-1 | {reader} | family {family}
reads-per-reader: 6
hypotheses:
  SUPPORTED if alternate preferred in 3 of 3; REFUTED if base preferred in 3 of 3; otherwise INCONCLUSIVE
change-scope:
  ^.+$
"""
    if fake:
        plan += 'fake-reader:\n  tie\n'
    return plan


def _clean(label, text, names, contacts, emit):
    clean, counts = redact(text, names, contacts)
    removed = ", ".join(f"{kind} {count}" for kind, count in counts.items() if count)
    emit(f"{label}: removed {removed or '0 matching items'}. Redaction check clear.\n")
    return clean


def _prepare(options, emit):
    base, primary = _resume(options.resume)
    alternate, secondary = _resume(options.alternate) if options.alternate else (None, None)
    names = tuple(dict.fromkeys(_normalized(name).strip() for name in
                                [*(options.name or []), primary or "", secondary or ""] if name))
    contacts = tuple(_normalized(contact).strip() for contact in options.contact)
    if not names or not all(barred.prepare(name) for name in names):
        raise TryError("supply at least one candidate --name for a plain-text résumé")
    if not all(barred.prepare(contact) for contact in contacts):
        raise TryError("--contact needs searchable text")
    if barred.prepare(options.control_name) in {barred.prepare(name) for name in names}:
        raise TryError("the public control must differ from the candidate names")

    def cleaned(label, text):
        return _clean(label, text, names, contacts, emit)

    posting = cleaned("posting", _posting(options.posting))
    resume = cleaned("résumé", base)
    letter = cleaned("letter", _text(options.letter)) if options.letter else None
    version = (f"RÉSUMÉ\n\n{resume}\nCOVER LETTER\n\n{letter}" if letter else resume)
    panel_files = {"posting.txt": posting, "version.txt": version}
    if letter:
        panel_files.update({"resume.txt": resume, "letter.txt": letter})
    author = {}
    for kind, default in ANCHORS.items():
        path = getattr(options, kind + "_anchor")
        anchor = _text(path) if path else default
        if letter and not path:
            note = ("I would bring that help desk and ticket reporting experience to your team."
                    if kind == "strong" else "I am looking for an opportunity and hope to hear back.")
            anchor = f"RÉSUMÉ\n\n{anchor}\nCOVER LETTER\n\n{note}\n"
        panel_files[f"anchor-{kind}.txt"] = cleaned(f"{kind} anchor", anchor)
        author[kind] = "unknown" if path else ANCHOR_AUTHORS[kind]
    for lens, role in LENSES.items():
        filename = lens + ".lens.txt"
        text = _text(options.lenses / filename) if options.lenses else f"{role}\n{RUBRIC}"
        panel_files[filename] = cleaned(lens + " lens", text)

    fake = options.reader == "fake"
    command = _reader_command(options)
    # A preview's real reader remains explicitly excluded even in a manual panel or A/B run.
    if any(char in command for char in "|\n\r"):
        raise TryError("the reader command path contains a plan delimiter")
    reader = command + (" | not-blind" if not fake else "")
    rounds = [(panel, panel_files, _panel_plan(reader, fake, author, options.lens_author or "no"))]
    if alternate is not None:
        ab_files = {"posting.txt": posting, "resume.txt": resume,
                    "alternate.txt": cleaned("alternate résumé", alternate)}
        family = "fake" if fake else (options.agent if options.reader == "agent" else options.model)
        rounds.append((ab, ab_files, _ab_plan(reader, fake, family)))
    return names, rounds, command


def _require(result):
    if result.refusal:
        raise TryError(result.refusal)
    if not result.ran:
        raise TryError(result.error)
    return result


def _what_it_buys(module, path, names, fake):
    """The preview's lines on what the planned reads and probes of one plan are for. Wording
    only: the counts are the same planned reads and probes the preview totals."""
    lines = []
    if module is panel:
        plan = panel.parse(str(path))
        reads = panel._planned_reads(plan)
        scored = sum(1 for read in reads if read.document == panel.VERSION)
        lenses = len(plan.lenses)
        lens_word = "lens" if lenses == 1 else "lenses"
        lines.append(f"{scored} reads score your version ({scored // lenses} for each of "
                     f"{lenses} {lens_word}).")
        lines.append(f"{len(reads) - scored} read the strong and the weak anchor, to check that "
                     "the reader can tell them apart; a lens whose reader cannot does not count.")
    if not fake:
        who = "your name" if len(names) == 1 else f"each of your {len(names)} names"
        lines.append(f"{len(names) + 2} probes: before any read, the check asks the reader "
                     f"whether it knows {who} and a public control name, and the run asks "
                     "once more about your name before its first read.")
    return lines


def _disclosure(options, command, total, emit):
    """Describe the whole run before any name or document can leave the machine."""
    emit(f"Reader command: {command}\n")
    if options.reader == "fake":
        emit("Recipient: local simulation. Nothing leaves this machine.\n"
             "Estimated model requests: 0\n")
        return
    if options.reader == "agent":
        recipient = f"{options.agent} and its configured provider"
        cost = "They count against your agent app's plan."
    else:
        recipient = f"OpenAI API ({options.model})"
        cost = "Actual API charges depend on token usage."
    materials = ["résumé", "posting", "lenses", "anchors"]
    if options.letter:
        materials.append("cover letter")
    if options.alternate:
        materials.append("alternate résumé for A/B")
    emit(f"Recipient: {recipient}.\n"
         "Live probes send candidate names and the public control name unredacted. "
         "These come from Markdown résumé headers, --name and --control-name or its default.\n"
         f"Live reads send the redacted {', '.join(materials[:-1])} and {materials[-1]}.\n"
         f"Estimated model requests: {total} (one per live read or probe). {cost}\n")


def _preview(plans, names, counts, probes, fake, emit):
    for (module, path), count in zip(plans, counts):
        label = path.parent.name
        quoted = shlex.quote(str(path))
        if not fake:
            emit(f"  track-record {label} check {quoted} --name NAME --control-name PUBLIC_NAME --live\n")
        emit(f"  track-record {label} run {quoted}{' --live --author NAME' if not fake else ''}\n")
        emit(f"  track-record {label} score {quoted}\n")
        emit(f"{label}: {count} planned reads, {probes} live probes.\n")
        for line in _what_it_buys(module, path, names, fake):
            emit(f"  {line}\n")
    flags = "--live" if fake else "--live --name NAME"
    emit(f"No reader started. Repeat with {flags} and a new --out directory to check and run.\n")


def _records(module, path):
    folder = str(path.parent)
    log = harness.load_log(folder)
    if module is panel:
        _, records = panel._load_records(folder, panel.parse(str(path)), log)
        return (record for record in records if record.read.document == panel.VERSION)
    reads = [ab.PlannedRead(*row) for row in harness.load_key(folder, 4)]
    records = harness.records(folder, reads, log.get("cut") == "yes" or log.get("stopped") is not None,
                              harness.log_failures(log), ab.parse_reply)
    return (record for record in records if record.read.arm != ab.AA)


def _markdown(text):
    return re.sub(r"([\[\]*_`\\])", r"\\\1", html.escape(text))


_READ_ROW = re.compile(r"^read (l\d+)/\d+: reader=(\S+) document=(\S+) score=(\d+)")
_LENS_NAME = re.compile(r"^lens (l\d+): ([^ ]+) \(")
_LENS_COUNTED = re.compile(r"^lens (l\d+): counted$")


def _score_table(path, text):
    """A table of scores by lens and document. When no reader in the plan passed the
    blindness check, it is the not-counted table of the panel result."""
    if "Not counted" in text.splitlines():
        lines = text.splitlines()
        start = lines.index("Not counted") + 1
        table = []
        for line in lines[start:]:
            if not line.startswith("| "):
                break
            table.append(line)
        return ["", "Scores by lens and document: not counted, because no reader passed the "
                    "blindness check.", ""] + table
    names, scores, counted = {}, {}, set()
    for line in text.splitlines():
        gate = _LENS_COUNTED.match(line)
        if gate:
            counted.add(gate.group(1))
        lens = _LENS_NAME.match(line)
        if lens:
            names[lens.group(1)] = lens.group(2)
        row = _READ_ROW.match(line)
        if row:
            scores.setdefault((row.group(1), row.group(3)), []).append(int(row.group(4)))
    if not scores:
        return []
    rows = [(names.get(lens, lens), document,
             ", ".join(str(score) for score in values), "yes" if lens in counted else "no")
            for (lens, document), values in sorted(scores.items())]
    header = ("Lens", "Document", "Scores", "Counted")
    widths = [max(len(str(cell)) for cell in column) for column in zip(header, *rows)]

    def line(cells):
        return "| " + " | ".join(str(c).ljust(w) for c, w in zip(cells, widths)) + " |"

    out = ["", "Scores by lens and document.", "",
           line(header), "| " + " | ".join("-" * w for w in widths) + " |"]
    return out + [line(row) for row in rows]


def _summary(results, fake):
    lines = ["# Résumé reader test", ""]
    lines.append("Synthetic fake replies exercise the workflow." if fake else
                 "These verdicts describe the reader's replies.")
    lines.append("Model readers are not hiring outcomes: a score says what this reader said "
                 "under this plan, not whether an employer will reply.")
    doubts = {}
    for module, path, result in results:
        label = path.parent.name
        lines += ["", "## " + ("Panel" if module is panel else "A/B"), ""]
        if not result.ran:
            lines.append("Scoring did not complete. See the command output.")
            continue
        for line in result.text.splitlines():
            is_rule = line.startswith(("rule ", "hypothesis ")) and " verdict: " in line
            is_score = bool(re.match(r"scores l\d+ (?:strong|weak|version):|"
                                     r"scores c\d+ version ", line))
            is_gate = bool(re.match(r"lens l\d+: (?:counted|not counted)", line))
            is_lens = bool(re.match(r"lens l\d+: (?:recruiter|hiring-manager) \(", line))
            if is_rule or is_score or is_gate or is_lens:
                lines.append("- " + _markdown(line))
        if result.exit_code:
            lines.append("- The run was incomplete. See the detailed result.")
        if module is panel and not fake:
            lines += _score_table(path, result.text)
        for record in _records(module, path):
            if record.status != "valid" or record.reply.prior_flag:
                continue
            for line in record.reply.fields.get("DOUBTS", "").splitlines():
                doubt = " ".join(re.sub(r"^\s*(?:[-*•]|\d+[.)])\s+", "", line).split())
                key = unicodedata.normalize("NFKC", doubt).casefold().rstrip(".!?")
                if key and key != "none":
                    doubts.setdefault(key, doubt)
    lines += ["", "## Suggested edits to judge", ""]
    lines.extend("- Review this reader doubt: " + _markdown(doubt) for doubt in doubts.values())
    if not doubts:
        lines.append("No doubts reported in valid candidate reads with PRIOR set to nothing.")
    return "\n".join(lines) + "\n"


def run(options, environ, emit, disclose):
    out = options.out.absolute()
    fake = options.reader == "fake"
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", options.model):
        raise TryError("--model must be a model ID made of letters, digits, periods, underscores or hyphens")
    probe_names = () if fake else tuple(options.name or ())
    if options.live and not fake and (not probe_names or not probe_names[0].strip()):
        raise TryError("no author given: use --name for the live author probe")
    if options.live and options.reader == "model" and not environ.get("OPENAI_API_KEY", "").strip():
        raise TryError("the model reader needs OPENAI_API_KEY in the environment; "
                       "use --reader agent to read with your own agent app instead")
    if options.lenses and not options.lens_author:
        raise TryError("--lenses needs --lens-author-edited-version yes or no")
    if options.lens_author and not options.lenses:
        raise TryError("--lens-author-edited-version needs --lenses")
    write_guard.recheck([str(out)], environ)
    names, rounds, command = _prepare(options, emit)
    try:
        out.mkdir(mode=0o700, parents=True)
    except FileExistsError as exc:
        if out.exists() or out.is_symlink():
            raise TryError(f"the run folder already exists: {out}. Give --out a new name.") from None
        raise TryError(f"cannot create the run folder {out}: {exc.strerror}") from None
    except OSError as exc:
        raise TryError(f"cannot create the run folder {out}: {exc.strerror}") from None
    emit(f"Run folder: {out}\n")
    counts = [len(module._planned_reads(module.parse_text(plan))) for module, _, plan in rounds]
    probes = 0 if fake else len(names) + 2  # check, control and run preflight per plan
    total = 0 if fake else sum(counts) + len(rounds) * probes
    _disclosure(options, command, total, emit)
    plans = []
    for module, files, plan in rounds:
        folder = out / module.__name__.rsplit(".", 1)[-1]
        folder.mkdir()
        for filename, text in files.items():
            harness.write_new(str(folder), str(folder / filename), text)
        path = folder / "plan.txt"
        check_path = folder / "check-plan.txt" if options.live and not fake else path
        harness.write_new(str(folder), str(check_path), plan)

        if options.live:
            snapshot = {p: harness.sha256_file(str(p)) for p in folder.iterdir()}
            reader = module.parse(str(check_path)).readers[0]
            program = harness.reader_programs(harness.reader_arguments(reader)) if not fake else {}
            control = options.control_name if not fake else None
            check_lines = []

            def report(line):
                check_lines.append(line)
                emit(line)

            result = module.check(str(check_path), names, control, not fake, report, disclose,
                                  require_unknown=True)
            harness.write_new(str(folder), str(folder / "CHECK.txt"), "".join(check_lines))
            not_blind = False
            if (result.exit_code == 1 and result.ran and options.reader == "agent"
                    and "finding: name" not in "".join(check_lines)):
                # Your own agent app missed the control: keep it marked not-blind and run
                # anyway, so the person sees its scores, marked not counted. The model reader
                # stops here, before any draft text is sent (guides/try.md).
                not_blind = True
                emit(f"{folder.name}: the reader did not pass the blindness check; its scores "
                     "will be shown and not counted.\n")
            elif result.exit_code:
                raise TryError(result.error or f"{folder.name} reader check reported a finding")
            if (any(harness.sha256_file(str(p)) != digest for p, digest in snapshot.items())
                    or (not fake and program !=
                        harness.reader_programs(harness.reader_arguments(reader)))):
                raise TryError("an input or reader program changed during the check")
            if check_path != path and not_blind:
                harness.write_new(str(folder), str(path), plan)
            elif check_path != path:
                checked_plan = plan.replace(f"  reader-1 | {command} | not-blind",
                                            f"  reader-1 | {command}", 1)
                harness.write_new(str(folder), str(path), checked_plan)

        result = _require(module.freeze(str(path)))
        emit(result.text)
        if result.warnings:
            disclose(result.warnings)
        plans.append((module, path))

    if not options.live:
        _preview(plans, names, counts, probes, fake, emit)
        return 0

    results = []
    for module, path in plans:
        result = module.run(str(path), live=True, author=None if fake else probe_names[0],
                            author_variants=probe_names[1:])
        results.append((module, path, result))
        if not result.ran:
            disclose((result.refusal or result.error) + "\n")
        else:
            emit(f"{path.parent.name}: scored with exit {result.exit_code}.\n")
    if any(result.ran for _, _, result in results):
        harness.write_new(str(out), str(out / "SUMMARY.md"), _summary(results, fake))
        emit(f"Summary: {out / 'SUMMARY.md'}\n")
    return max(result.exit_code for _, _, result in results)
