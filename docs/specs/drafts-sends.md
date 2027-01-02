# What was sent, and is the file still that file: behaviour spec

Status: signed by the maintainer on 2026-12-22 (sha256 64615bc0f9a82aa3de47595f681c0c9e21d8cdee595448b58f9573d84a37e83a, of the file as it then read; the status words changed after are not in it).

Revision: 2. Adds `drafts after-send APP`, in the section at the end (signed 2026-12-22). Revision 1.

Signed by the maintainer 2026-12-22; this is the public copy.

The command is `track-record drafts sends [APP ...]`. Every example is invented.

## Behaviour

`track-record drafts sends [APP ...]`. Reads only. With no `APP`, every application in the record folder, found the way `status` finds it.

For each application, read `resume.md` and `letter.md`. For each send section, look in `versions.csv` for rows with `event` `finish`, the same document, and a `version` cell for the same version. That cell reads `<app>/<document>/v1/<hash12>`, and the row's `day` is a date with no time.

The row's day is UTC and the send date is typed by hand, so a `finish` the same evening west of UTC is dated the next day. Use the last such row dated on or before the send date plus one day. If every such row is later than that, the finding is `LATER`. If the rows dated on the send date or the day after, together with the chosen day, have different `pdf-sha256` values, the finding is `AMBIGUOUS`. Otherwise hash the PDF the chosen row names.

One output row per send: application, document, version, send date, PDF path, check. The path is blank when no row was chosen.

| Check | Meaning |
|---|---|
| `OK` | the PDF is there and its sha256 equals the row's `pdf-sha256` |
| `NOFINISH` | no `finish` row for that version, so no file is on record for what went |
| `LATER` | the only `finish` rows for that version are dated more than one day after the send |
| `AMBIGUOUS` | the candidate `finish` rows name different PDF hashes |
| `NOFILE` | the row's PDF is not there, or is not opened because its path is absolute, names a drive or network share, or leads out of the application folder |
| `CHANGED` | the PDF hashes differently |
| `SECOND` | a send section after the first in one file. This is the existing `drafts check` rule, reported here so it is not passed over |

`OK` means the PDF on disk matches the `finish` row. It is not proof of what was sent, and the output says so.

An application with no send section is counted, not listed, and is not a fault. The last line always gives: applications read, versions files read, sends, faults.

Exit 0: every send is `OK` (or there are no sends and the files were read). Exit 1: any other check. Exit 2: cannot run. That covers no application found (`DEAD`, never "no sends"), a versions file that `status` would refuse, and an unreadable `versions.csv`.

It never prints a version's text or a change note. It writes nothing. A send date is the day the section was added, and the output labels it so.

## Invented examples (the done-when)

Record folder with four applications:

1. `2026-03-02-quillmark-foods-inventory-analyst`: `finish` run for resume v1 on 2026-03-02, send v1 dated 2026-03-02. Row: `OK`.
2. `2026-03-04-pellmoor-kettle-records-clerk`: send v2 appended, `finish` never run for v2. Row: `NOFINISH`.
3. `2026-03-05-thistlewick-labs-data-analyst`: finished, sent, then the PDF deleted. Row: `NOFILE`. Put back with one byte changed: `CHANGED`.
4. `2026-03-06-marrowby-press-editor`: no send. Not listed; counted.

Expected last line: `applications 4; versions files 8; sends 3; faults 2`; exit 1. A second run on a folder holding only application 1 exits 0. An empty record folder exits 2 with `DEAD`.

Three more runs, each on a folder holding only a copy of application 1 with one change:

| Change | Expected |
|---|---|
| the send is dated 2026-02-28 | `LATER`, exit 1 |
| the send is dated 2026-03-01, the day before the `finish` row in UTC | `OK`, exit 0 |
| a second `finish` row for v1, same day, another `pdf-sha256`, added by hand | `AMBIGUOUS`, exit 1 |
| the send is dated 2026-03-03, and a `finish` row for v1 dated 2026-03-05 with another `pdf-sha256` is added by hand | the 2026-03-02 row is used; `OK`, exit 0 |

## Not in this command

Recording a send, outcomes and follow-ups, any change to `status`, and reading mail.

## After a send (signed 2026-12-22)
`track-record drafts after-send APP` prints a checklist for one application. It reads only: it sends nothing, writes nothing, opens no tracker and no network connection.

**Inputs.** `APP`: one application folder, or its name, found as `status` finds it. From it, `resume.md`, `letter.md`, `versions.csv` and the PDF a `finish` row names, matched and checked exactly as `drafts sends` does. No option except `-h`/`--help`, which prints the `drafts` summary.

**Your own rows.** Optional file `<record folder>/record/send-checklist.csv`, where the record folder is two levels above the application folder. CSV with a header row holding `row` and `fields` once each; other columns are ignored. `row`: 1 to 60 letters, digits, spaces, `-` or `_`. `fields`: one or more names separated by spaces, each a to z, 0 to 9 and `_`, starting with a letter. These rows are printed after the three default rows, in file order; they cannot remove or change a default row. No file, or a header alone, adds nothing. Example:
```text
row,fields
follow-up reminder,application_id due_at note
```
**Output,** with the example file above, for an application whose `resume.md` holds one send section for v1 dated 2026-12-22:
```text
After-send checklist for 2026-12-22-quillmark-foods-inventory-analyst
Found in your record folder:
  resume v1: send section added 2026-12-22, PDF check OK
    resume_version_id: 2026-12-22-quillmark-foods-inventory-analyst/resume/v1/63322777b709
    send_copy_path: final/Rowan-Ashby-Resume-Quillmark-Foods-v1.pdf
    pdf_sha256: 8c19d2fb8b3cf65b8560e47f61b88aa7ee4746c44c7c417ae0c3ac222695b6e3
  letter: no send section
OK means the PDF on disk matches the row finish wrote. It is not proof of what was sent.
Not done by track-record: it sent nothing and wrote nothing. It does not read your tracker, so it cannot tell which of these you have written:
  [ ] send record: role_id, sent_at, channel, resume_version_id, evidence, evidence_tier
  [ ] first stage of the application: application_id, at, stage, evidence
  [ ] resume version entry: state, recipient, sent_at, sent_channel, sent_receipt_path, send_copy_path, pdf_sha256
  [ ] follow-up reminder: application_id, due_at, note (send-checklist.csv)
send sections 1; faults 0; rows 4, 1 from your file
```
Rules for the lines:
- The checklist rows hold field names only. Every box is always `[ ]`.
- Under "Found", the résumé comes first, then the letter; one line per send section, or `<document>: no send section`. A check is one of the words of `drafts sends`.
- `resume_version_id` is printed under a résumé send unless its check is `SECOND`. `send_copy_path` (relative to the application folder) and `pdf_sha256` are printed only when the check is `OK`. No values are printed for a letter.
- The date is the day the send section was added. It is never offered as `sent_at`, and no value is offered for `role_id`, `application_id`, `channel`, `state`, `stage`, `recipient` or any evidence field.
- With no send section in either file, the `OK means` line is replaced by the line `drafts sends` prints for that case (`To record a send, add a "## send" section ...`); the rows are still printed.
- No version text or change note is printed.
- In the last line, `faults` counts send sections whose check is not `OK`; a document with no send section is not a fault. With no `send-checklist.csv` that line ends `rows 3, 0 from your file`.

**Exit codes.** `0`: at least one send section, and every one checks `OK`. `1`: no send section, or any check other than `OK`; the checklist is still printed. `2`: cannot run, with nothing on standard output and one `cannot run:` line on standard error:
- `cannot run: drafts after-send takes one APP` (none, or more than one);
- `cannot run: unknown option <option>`;
- `cannot run: send-checklist.csv needs each of these columns once: row, fields`;
- `cannot run: send-checklist.csv row <n>: bad row name`, `... bad field name` or `... no field names` (`<n>` counts data rows from 1);
- a `send-checklist.csv` that cannot be read as a table, or anything that stops `drafts sends` today (no such application, a refused versions file), with that command's wording.
