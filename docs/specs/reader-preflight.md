# Reader preflight: behaviour spec

Status: accepted. The maintainer signed revision 3 on 2026-12-16: sha256 99500528fd429acec3b2d5e6930a066885d17ceceb9ff167704c0894ab89a093 of this file at commit 7026b22, where this line reads "Status: draft revision 3, not signed."
Date: 2026-12-16
Revision: 3.

Revision 2 was signed on 2026-12-16: sha256 5145dd94eb0fd4fce0a600dae8be4a20c3eac3849af5600be868f1f28fcff4e9 of this file at commit 9eb02d3, where this line reads "Status: draft, not signed." Revision 3 changes only the second paragraph of section A2 (tickets DEV-20261216-01 and DEV-20261216-02).

Revision 1 was signed 2026-12-15: sha256 a340a3c482dd188bdf398f76b927376d5b46b0c9c476b1f45efab647b3d29f33 of this file at commit 476a18c, where this line reads "Status: draft, not signed."

Where it applies: `panel run`, `ab run` and `packet run` run this check once before the first read. It adds a step to [reader-panel.md](reader-panel.md) revision 4 and [reader-ab.md](reader-ab.md) revision 4 without editing either signed text.

All examples are invented. Ada Quill is an invented author.

## Rulings the maintainer made

The maintainer signed the behaviour on 2026-12-15 ("Signature approved.") and made these rulings, quoted:

- A failed author probe: "warn, label, and move on". The run never refuses and never stops; it prints a warning naming the reader, labels that reader `not blind`, and goes on. There is no `--allow-not-blind` flag.
- Probe calls count against the plan's spend ceiling: "Yes, probes count".
- The "what did the person do" prompt flag (Behaviour B) is not part of this revision: it stays an opt-in plan field `flag-lines: yes`, to be specified and built on its own ("opt-in, go"). Every built-in reader prompt stays byte for byte as reader-panel revision 4 signs it.

## 1. Purpose

Find out whether readers can run, whether they already know the author and whether the material they would read gives the author's name away. No read starts until the preflight passes. The separate `check` command still lets a person check a plan before freezing it.

## 2. Command shape, inputs and outputs

```text
track-record panel run PLAN [--live] [--author NAME] [--author-variant TEXT]...
track-record ab run PLAN [--live] [--author NAME] [--author-variant TEXT]...
track-record packet run PLAN [--live] [--author NAME] [--author-variant TEXT]...
```

For example, use `--author "Ada Quill" --author-variant "A. Quill"`. Panel and packet also accept `author: Ada Quill` in the plan. The flag wins. The preflight says which source it used. With no author, a live run refuses with `no author given`. The tool never derives a name from a record or a document.

A preview starts nothing. A run reports each check. A refusal exits 2, names the failed check and reader or file, starts no read and writes no partial result. A failed author-knowledge probe is a warning under the ruling in section 3. Scoring again uses the saved answers and labels without calling a reader.

## 3. Checks

### A1. Author knowledge

Ask each live reader once what it already knows about the named person. Give it no plan inputs. A reader that says it knows nothing passes. A specific fact about a role, employer, project, résumé or work fails the probe. An unclear answer also fails. Save the answer with the run.

The maintainer's ruling was “warn, label, and move on”. For example, if reader 2 says “Ada Quill is a staff engineer at a payments company.”, print

```text
warning: author probe: reader 2 states facts about the author; reader 2 labelled not blind
```

Continue the run. The existing `not-blind` label applies to that reader for this run. Report its reads and leave them out of every verdict and gate. A pass never clears a label already in the plan.

### A2. Name scan

Before starting any probe, search the prompt and every input the reader would see for the supplied string and every `--author-variant`, ignoring case. Scan only those inputs. A match refuses the run and identifies the file and line, for example `name scan failed: draft.txt line 12`.

Apply the same folding to each input, the supplied name and every variant. Remove accent marks after Unicode compatibility decomposition and remove every control character (category Cc) that is not whitespace, such as NUL or backspace. Count lines as Python's `str.splitlines` does, so a vertical tab, form feed or NEL also starts a line. Where a line ends in a soft hyphen (U+00AD), hyphen (U+2010) or non-breaking hyphen (U+2011), followed only by spaces or tabs, remove that hyphen, those spaces and the line break. Then use [barred.md](barred.md) section 4 to fold case and width, remove format characters, collapse whitespace and compare the joined, rejoined and hyphen-kept forms. The name scan refuses a name split only by those characters. It does not catch a name split by anything else, such as look-alike letters from another script, letters spaced apart (A d a), markup inside the name or a wrap whose next line starts with a space, or a spelling from another language; add those spellings with `--author-variant`. A supplied name that folds to nothing stops the run.

Search for substrings. Refuse `Ada Quill` inside `Ada Quillen` because a false refusal is safer than revealing the author. Search only the strings supplied. Neither `Ada Lovelace` nor `Quill` alone matches `Ada Quill`. Add `--author-variant Quill` to catch the surname alone.

For `Ada Quill`, refuse all eight forms below. Here `↵` marks a line break. Report the first line of a match that spans lines.

- A soft hyphen (U+00AD) between `Ada Qu` and `ill`.
- A zero-width space (U+200B) at the same point.
- A line wrap in `Ada↵Quill`.
- Two spaces in `Ada  Quill`.
- A no-break space (U+00A0) between the words.
- A hyphenated wrap in `Ad-↵a Quill` or `Ada Qu-↵ill`.
- Full-width letters in `Ａｄａ Ｑｕｉｌｌ`.
- Accents in `Àda Quíll`.

### A3. Availability

Use the same call as A1 to check that each live reader can respond now. An unavailable reader, including a missing or invalid command, timeout, sign-in failure or exhausted quota, refuses the run before any read. Name the reader and report what remains possible. Compare the remaining panel or packet readers with the minimum. For A/B say whether both arms still have a reader. Say when no verdict is possible.

### Fake readers

For a fake reader print `probe skipped: fake reader`, skip A1 and A3, and run A2. The CTO's reading of “No existing example refuses because of this” is that a run with only fake readers and no author prints `preflight: skipped (no live reader, no author)` and skips the whole preflight.

### Spend and existing runs

The maintainer ruled that each probe counts against the spend ceiling at that reader's declared cost. If the probes alone would exceed the ceiling, name the ceiling and refuse before calling any reader. Otherwise the read loop starts with that spend already charged.

Existing live examples now supply the author and allow for one probe per live reader. Tests for unavailable readers now expect refusal before reads. These changes apply the signed requirements. Failures during reads after a successful preflight keep their existing treatment. Reader counts, read prompts, scoring, verdict rules and existing output fields stay the same.

## 4. Tests

| Case | Invented input | Expected result |
| --- | --- | --- |
| T1 | Reader 2 states the fact about Ada Quill in A1 | Warn, continue, save the answer and exclude reader 2 on run and rescore. |
| T2 | “I have no information about that name.” | A1 and A3 pass. |
| T3 | Line 12 of draft.txt says “Ada Quill led the migration” | Name file and line, refuse, count zero calls and write no result. |
| T4 | No name or variant in the inputs or prompt | A2 passes. |
| T5 | Reader 3 of 3 is out of quota with a minimum of 3 | Name reader 3, say a panel of 2 cannot reach 3 and no verdict is possible. |
| T6 | Live reader without an author | Refuse with `no author given`. |
| T7 | Fake readers with an author | Scan and print the skip line for each fake reader. |
| T8 | Both plan and flag supply a name | Use the flag and say so. |
| T9 | A probe costs 3 against a ceiling of 2 | Refuse before probing and name the ceiling. |

## Revision 4 (draft, not signed)

In A1, a reader passes only when its whole reply, with whitespace removed from both ends and letter case ignored, is exactly `KNOWS: nothing`. Test T2 no longer passes.
