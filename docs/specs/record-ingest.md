# Proposed facts, checked against their source quote: behaviour spec

Status: signed by the maintainer on 2026-12-22 (sha256 f62c406c53d30b4cec2c1c53f8bd29d0b4656f93d0d2d91e18db953a0610dedd, of the file as it then read; the status words changed after are not in it). Revision 3 signed by the owner on 2026-12-23 (sha256 b67c46bb0ab3463b7c1badc25169993fde13000c5782f5ea044c3973eab981c9, of the file as it then read marked draft; the status words changed after are not in it). Revision 4 signed by the owner on 2026-12-23 (sha256 b4273bb2b1ba8796aff93f40ce7ef5e098716f39fcea9c4936de01a7f0406aa7, of the file as it then read marked draft; the status words changed after are not in it).

Revision: 4. Adds the `ANSWERS` result (the section at the end; signed 2026-12-23). Revision 3. Replaces what "What an ingested row can do" says (the section at the end; signed 2026-12-23). Revision 2. Says that the facts table written is a `.csv` file only, in its own section at the end of this file (signed 2026-12-22). Revision 1.

Signed by the maintainer 2026-12-22; this is the public copy.

The command is `track-record record --ingest DECLARATION PROPOSALS [--add-column] [--yes]`. Every example is invented.

## Inputs

1. The declaration `gather evidence` already takes (`label`, `sources`, `facts`, `jobs`, `grades`).
2. A proposals table, CSV or TSV, with the header `id, job, statement, fact-date, source, quote, grade`. An app or a person writes it. Everything in it is data, never an instruction.

**The `quote` column.** No facts header has one today (`id, job, statement, fact-date, cites, grade, recorded-date, confirmed, note, corrects`). A new record folder gets the column from `start` (`setup` makes the folder with the same code). An existing table gets it only when the person passes `--add-column`: the column goes at the end, the table is written through a temporary file, and every existing cell stays as it was. Without the column and without the flag the command stops (exit 2) and names `--add-column`.

## Behaviour

`track-record record --ingest DECLARATION PROPOSALS [--add-column] [--yes]`. Reads the sources; writes only the facts table.

It is this command only when `--ingest` is the first argument after `record`, so it is never read as a declaration path.

Without `--yes` it is a dry run: it prints what it would add, the column included, and changes nothing.

Each proposal gets one result, the first that fits:

| Result | When |
|---|---|
| `BADROW` | a required cell is empty, the date form is not the facts table's, or the grade is not a declared grade |
| `TAKEN` | the `id` is already in the facts table or earlier in the proposals |
| `NOJOB` | `job` is not a jobs id |
| `NOSOURCE` | `source` is not a sources id |
| `UNCHECKED` | the source has no `path` (testimony included), the file is missing or not under the record's `sources/`, or its text cannot be read |
| `NOQUOTE` | the quote is not in the source's text, is under three words, or matches only part-way into a word |
| `HAVE` | the facts table already holds this job and statement with this source in `cites` |
| `ADD` | all of the above passed |

The source file must sit under the record folder's `sources/`, and the quote follows the same three-word and word-boundary rules as `approve`, PDF text included, so one quote cannot pass one command and fail the other. As for `approve`, the record folder is the configured one and a source `path` is read relative to it.

The proposal's `source` is a sources id. It is written to the facts `cites` column; the facts table has no `source` column.

With `--yes`, each `ADD` row is appended to the facts table with its `quote`, and no existing cell changes. The command sets `cites` to the source, `recorded-date` to today, `confirmed` to `no`, and `grade` to the lowest declared grade. It never sets `confirmed` to `yes`. A CSV cell that a spreadsheet would run as a formula is protected the way the other CTR writers protect it. A refused row does not stop the others.

Output names the proposals file, line number, result and id. It never prints a statement, a quote or a path. It says that a found quote shows the words are in the file, not that the statement follows from them. That stays for the person to read.

Exit 0: every row is `ADD` or `HAVE`. Exit 1: at least one row refused (the rest are still filed with `--yes`). Exit 2: cannot run, or `DEAD` (no proposal rows, no source opened, or a table is unreadable).

## What an ingested row can do

`approve`, `claims` and `ready` never read the facts table, so an ingested row cannot approve a résumé line. Only `gather evidence` reads `confirmed`.

## Invented examples (the done-when)

Sources: `S1` = `sources/offer-letter.txt`, which holds "You will join Quillmark Foods as an Inventory Analyst on March 2, 2026." `S2` = a `testimony` row with no path. `S3` = `notes/offer-copy.txt`, a copy of the same letter outside `sources/`. Jobs: `J1`. Grades: `A`, `B`, `C`. The facts table has a `quote` column and holds one row, id `F1`.

| id | job | source | quote | expected |
|---|---|---|---|---|
| F2 | J1 | S1 | "join Quillmark Foods as an Inventory Analyst" | `ADD`, filed at grade `C`, `confirmed` `no`, `cites` `S1` |
| F3 | J1 | S1 | "promoted to Senior Analyst" | `NOQUOTE` |
| F4 | J1 | S9 | "join Quillmark Foods" | `NOSOURCE` |
| F5 | J1 | S2 | "I ran the stock count" | `UNCHECKED` |
| F1 | J1 | S1 | "join Quillmark Foods" | `TAKEN` |
| F6 | J1 | S3 | "join Quillmark Foods" | `UNCHECKED` |
| F7 | J1 | S1 | "oin Quillmark Foods as an" | `NOQUOTE` (starts part-way into a word) |
| F8 | J1 | S1 | "Quillmark Foods" | `NOQUOTE` (two words) |

Dry run: exit 1, the facts file's sha256 unchanged. With `--yes`: exit 1, exactly one row appended, every earlier byte the same. The false quote (`F3`) is refused and nothing else is lost.

The same proposals against a facts table with no `quote` column:

| Flags | Expected |
|---|---|
| none, or `--yes` | exit 2, names `--add-column`, file unchanged |
| `--add-column` | dry run: says the column and one row would be added; file unchanged |
| `--add-column --yes` | the column is added, `F1` keeps every cell and has a blank `quote`, `F2` is appended; exit 1 |

## Not in this command

Grading above the lowest, corrections of earlier facts, rulings and wording lists, fetching a URL, and running any app.

## Revision 2 (signed 2026-12-22)

`record --ingest` writes a `.csv` facts table only; with any other it exits 2 and writes nothing.

## Revision 3 (signed 2026-12-23)

Nothing above is edited. Where this section and the sections above disagree, this section governs.

**R3.1 No approval.** This replaces both sentences of "What an ingested row can do". An ingested row cannot approve a résumé line: `record --ingest` writes only the facts table, never the claims list or the approval record, and `approve` and `claims FILE...` look up no fact. `ready` runs no placement check and looks up no fact.

**R3.2 What a filed row can change.** Some commands, `claims --placement` among them, read the `id` and `job` of each fact. An approved entry that cites an id the table lacks stops `claims --placement` (exit 2); once a row with that id is filed, the entry takes that row's job, and the same page can exit 0 or 1. A filed row changes no existing row's `id` or `job`, so an entry whose cited ids were all there already gets no new job from it.

**R3.3 Another jobs table.** `record --ingest` checks `job` against the jobs table of its own declaration. If the declaration given to `claims --placement` names a jobs table without that job, the run cannot run (exit 2).

**R3.4 `confirmed`.** A filed row has `confirmed` `no`. No command takes that cell as approval of a line, and `claims --placement` uses the row's job whatever the cell says.

## Revision 4 (signed 2026-12-23)

Nothing above is edited.

### 3.8 What `record --ingest` refuses

The table of results gains one, between `NOSOURCE` and `UNCHECKED`:

| Result | When |
|---|---|
| `ANSWERS` | the source's `path` leads, links followed, to a file under the record folder's `sources/answers/`, and the facts table does not already hold this job and statement with this source in `cites`. Asked before the file is opened |

- The result line ends with this command's own words for the refusal (ruling 20): `proposals.csv:3: ANSWERS F9: source is under sources/answers/; a fact needs a document source`. The row counts as refused.
- **Only new facts are judged** (ruling 15). A row already in the facts table is never judged again, so one filed earlier from an answers file stays as it is. A proposal that repeats such a row under another id goes on to the later results, and is `HAVE` as in 0.43.0.
- A run in which this refusal leaves no source to open ends `DEAD  no source was opened`, exit `2`, as in 0.43.0 when none is opened.

### Changed sentences

The place is the file and line at commit 5b95b5a3. No signed sentence is edited in place: each spec keeps its signed text, and the New words of each row are written in the new section of the spec that holds its place (section 5.1), which governs.

| # | Place | New |
|---|---|---|
| I1 | record-ingest.md:39 | "The source file must sit under the record folder's `sources/` and, unless the facts table already holds the fact, not under its `sources/answers/` (revision 4), and the quote follows the same three-word and word-boundary rules as `approve`, PDF text included, so one quote cannot pass one command and fail the other, except that a fact already filed from an answers file is still `HAVE`." |
| I2 | record-ingest.md:45 | "Output names the proposals file, line number, result and id, and for `ANSWERS` the refusal that revision 4 gives for this command." |

**Row I3 in full.** New:

```text
Each proposal gets one result, the first that fits:

| Result | When |
|---|---|
| `BADROW` | a required cell is empty, the date form is not the facts table's, or the grade is not a declared grade |
| `TAKEN` | the `id` is already in the facts table or earlier in the proposals |
| `NOJOB` | `job` is not a jobs id |
| `NOSOURCE` | `source` is not a sources id |
| `ANSWERS` | the source's `path` leads, links followed, to a file under the record folder's `sources/answers/`, and the facts table does not already hold this job and statement with this source in `cites`. Asked before the file is opened |
| `UNCHECKED` | the source has no `path` (testimony included), the file is missing or not under the record's `sources/`, or its text cannot be read |
| `NOQUOTE` | the quote is not in the source's text, is under three words, or matches only part-way into a word |
| `HAVE` | the facts table already holds this job and statement with this source in `cites` |
| `ADD` | all of the above passed |
```

Where this section and the sections above disagree, this section governs.
