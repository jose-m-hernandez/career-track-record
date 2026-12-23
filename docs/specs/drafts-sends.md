# What was sent, and is the file still that file: behaviour spec

Status: signed by the maintainer on 2026-12-22 (sha256 64615bc0f9a82aa3de47595f681c0c9e21d8cdee595448b58f9573d84a37e83a, of the file as it then read; the status words changed after are not in it).

Revision: 1.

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
| `NOFILE` | the row's PDF is not there |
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

