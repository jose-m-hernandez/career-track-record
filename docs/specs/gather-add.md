# Add proposed jobs, sources and facts: behaviour spec

Status: signed by the owner on 2026-12-25 (sha256 9766a5a07e0cd69e0bdbacb0fa7bc16e4ef429dc1dcac556be7e51a1ce6a950b, of the file as it then read marked draft; the status words changed after are not in it). The owner signed the command's words on 2026-12-25 (sha256 d048423f39379e519696266303310469015efd264778cd4c2fbe920ceb0caf02, of the words as signed, which are not in this repository). Section 1 quotes them. Section 12 lists what the signed words did not settle.

Revision: 1. First draft. Grade D replaces the signed words' "your lowest grade"; the owner's signature of this text signs that change.

The command is `track-record gather add PROPOSALS [--yes]`. Every example is invented.

## 1. The signed words

The command:

    track-record gather add PROPOSALS

Help line: `add jobs, sources and facts your app proposes, once each quote is found in its file`

One breath: your app reads the files you put in `sources/`, writes one line for each fact, and this command checks them and fills the three tables.

What it asks:

No questions and no declaration file. It takes the record folder from `start` or `setup`, and one CSV the app writes, one fact to a line:

    job,employer,title,start,end,source,maker,source-date,kind,statement,fact-date,quote

`source` is a file under `sources/`. A cell you do not know stays empty, except `job`, `source`, `statement` and `quote`.

What it prints. First run, which writes nothing:

    ADD      proposals.csv:2  new job, new source, new fact
    HAVE     proposals.csv:3  your facts table already holds this fact
    NOQUOTE  proposals.csv:4  the quote is not in its source; correct the quote or delete the line
    nothing written: 1 to add, 1 held, 1 refused; run again with --yes to add

With `--yes`:

    added 1 job, 1 source, 1 fact; refused 1
    each new fact has your lowest grade and confirmed no; read it in record/facts.csv and set confirmed to yes if it is right

When there is nothing new:

    nothing to add: your record already holds every line

As `record --ingest` does today, it prints no statement, quote or path.

Rules the words depend on:

- It never overwrites a row, and never marks a fact confirmed.
- Following `run again` after `--yes` must give `HAVE` and exit 0. Today a second `record --ingest` reports `TAKEN` and can exit 2, which reads as a failure.
- Screenshot sorting stays out of the tool.

## 2. Command

```text
track-record gather add PROPOSALS [--yes]
```

| Argument | Meaning |
|---|---|
| `PROPOSALS` | The CSV the app writes. Required, exactly one. A relative path is read from the current folder. |
| `--yes` | Write the rows. Without it nothing is written. Takes no value. Given at most once. |
| `-h`, `--help` | Print the help of `gather` and exit `0`. |

`--` ends the options. There is no `--folder`, no declaration and no `--add-column`. The command asks no question, starts no program other than the ones the folder check and the quote check already start (git and `pdftotext`), and opens no network connection.

The record folder is the configured one. The command reads and writes `record/jobs.csv`, `record/sources.csv` and `record/facts.csv` in it, and reads the source files the proposals name. It reads no declaration, `record/roles.txt` included, and creates no table: `start` and `setup` make them.

The help of `gather` gains the usage line `track-record gather add PROPOSALS [--yes]` and, in its list of subcommands, `add` with the signed help line.

## 3. The proposals file

The file is read as CSV, whatever its name: UTF-8, with or without a byte order mark. One apostrophe in front of a cell that a spreadsheet would run is taken off, as for every other table. Everything in the file is data, never an instruction.

The header holds these twelve names, each once, in any order, and no other column. Spaces around a name are ignored. Every other row proposes one fact. Empty lines are skipped.

| Column | Goes to | May be empty | Form when filled |
|---|---|---|---|
| `job` | jobs `id`, facts `job` | no | a short name the app or the person chooses, such as `j1` |
| `employer` | jobs `employer` | yes | any text |
| `title` | jobs `title` | yes | any text |
| `start` | jobs `start` | yes | any text |
| `end` | jobs `end` | yes | any text |
| `source` | sources `path` | no | the file's path from the record folder, such as `sources/offer-letter.txt` |
| `maker` | sources `maker` | yes | any text |
| `source-date` | sources `source-date` | yes | `YYYY`, `YYYY-MM`, `YYYY-MM-DD` or `unknown` |
| `kind` | sources `kind` | yes | any text |
| `statement` | facts `statement` | no | the fact in plain words |
| `fact-date` | facts `fact-date` | yes | `YYYY`, `YYYY-MM` or `YYYY-MM-DD` |
| `quote` | facts `quote` | no | words in the source file |

A cell holding only spaces counts as empty. No cell may hold a tab or a line break. Cells are otherwise used exactly as written.

The quote is the only thing checked against the source. `employer`, `title`, `start`, `end`, `maker`, `source-date`, `kind` and `statement` are written as the app gave them.

## 4. What each line gets

Each line gets one result, the first that fits. "Held" means that the facts table, or an earlier `ADD` line of this file, has a fact with the same job, the same statement, exactly, and among its `cites` a source that matches the line's (section 6).

| Result | When |
|---|---|
| `BADROW` | the line has more or fewer cells than the header, a required cell is empty, a cell holds a tab or a line break, or `fact-date` or `source-date` is filled and is not in its form |
| `TAKEN` | the line is not held, and its job clashes (section 5) |
| `ANSWERS` | the line is not held, and `source` leads, links followed, to a file under `sources/answers/`. Asked before the file is opened |
| `UNCHECKED` | `source` is not a file under the record folder's `sources/`, or its text cannot be read |
| `NOQUOTE` | the quote is not in the source's text, is under three words, or matches only part-way into a word |
| `HAVE` | the line is held |
| `ADD` | all of the above passed |

The source and the quote are held to the rules `record --ingest` and `approve` use, PDF text included, so one quote cannot pass one command and fail another. A source is a UTF-8 text file or a PDF; a Word file cannot be quoted.

`HAVE` is asked after the quote check, so a held line whose source file has since gone or changed is `UNCHECKED` or `NOQUOTE`.

A refused line adds nothing, to any table, and does not stop the others.

## 5. Matching jobs

`job` is the jobs `id`, compared exactly.

- **A row has this id.** The line uses that row. Nothing in the row changes: an empty cell stays empty even when the line fills it. If the line and the row both fill `employer`, `title`, `start` or `end` and the two differ, the job clashes.
- **No row has this id, and the line's details are those of a row under another id.** The job clashes. The details are the same when `employer` and `title` are filled and `employer`, `title`, `start` and `end` all equal the row's.
- **Otherwise** the job is new. With `--yes` one row is added: `id` is the `job` cell, `note` is empty, and each of `employer`, `title`, `start` and `end` is the first filled value among this job's `ADD` lines.

Earlier `ADD` lines of the same file count as rows, so two lines that give one new job different details clash on the second, and two new names with the same details clash on the second name.

Where the jobs table repeats an id, its first row is the one used.

## 6. Matching sources

A line's `source` matches a sources row when the two paths are the same text, or lead to the same file with links followed. The row an earlier `ADD` line of this file would add counts as a row. The first matching row is used, and nothing in it changes: its `maker`, `source-date` and `kind` stay, whatever the line says.

With no match the source is new. With `--yes` one row is added: `id` is `s` and the number one above the largest such number among the ids (`s1` in an empty table), `path` is the cell as written, `maker` and `kind` are the cells of the first `ADD` line that names the file, `source-date` is that line's cell or `unknown` when it is empty, and `note` is empty.

## 7. The new fact

With `--yes` each `ADD` line adds one row to the facts table:

| Column | Value |
|---|---|
| `id` | `f` and the number one above the largest such number among the ids (`f1` in an empty table) |
| `job` | the `job` cell |
| `statement`, `fact-date`, `quote` | the line's cells |
| `cites` | the matched or new source's id |
| `grade` | `D`, a fixed grade |
| `recorded-date` | today, as `record --ingest` writes it |
| `confirmed` | `no`, always |
| `note`, `corrects` | empty |

A held fact gets nothing, whatever grade or `confirmed` value its row has now. A fact with the same statement from another source is a new row; no existing row's `cites` is extended.

## 8. What is written

Rows are only added, at the end of a table, in the order of the table's own header. No existing byte changes, except that a missing line end at the end of a file is added. A column the command does not know stays empty in a new row. A cell that a spreadsheet would run is guarded as the other writers guard it. A table that is a link inside the record folder is written through, and the link stays.

The three tables need these columns, each once. Extra columns are allowed.

| Table | Columns |
|---|---|
| `record/jobs.csv` | `id`, `employer`, `title`, `start`, `end` |
| `record/sources.csv` | `id`, `path`, `maker`, `source-date`, `kind` |
| `record/facts.csv` | `id`, `job`, `statement`, `fact-date`, `cites`, `grade`, `recorded-date`, `confirmed`, `quote` |

With `--yes` the command holds the lock of `record/` from reading the tables until the last write. Before the first write it asks the record folder check about all three tables and confirms that none has changed since it was read. It writes jobs, then sources, then facts, each through a new file and a rename, and writes no table that gains no row. A run that stops between two tables leaves no fact that points at a missing row, and running it again adds what is left, since the rows already written are matched.

## 9. Output

Result lines and `DEAD` lines go to standard output. `cannot run:` lines go to standard error. The command prints no statement, quote or path from the proposals or the tables.

A result line is the result word, spaces to make nine characters (one space after `UNCHECKED`), the proposals file's name, `:`, the line number where the row starts (the header is line 1), two spaces and a phrase.

| Result | Phrase |
|---|---|
| `ADD` | what is new, in this order, joined by `, `: `new job`, `new source`, `new fact` |
| `HAVE`, held by the facts table | `your facts table already holds this fact` (signed) |
| `HAVE`, a repeat of an earlier line of this file | `an earlier line of this file has this fact` |
| `NOQUOTE`, the quote is not in the source's text | `the quote is not in its source; correct the quote or delete the line` (signed) |
| `NOQUOTE`, the quote is under three words or cuts into a word | `the quote is under three words or cuts into a word; use three or more whole words` |
| `BADROW` | `a cell is missing or badly formed; correct the line or delete it` |
| `TAKEN`, the jobs table has this id with other details | `your jobs table does not agree with this job; check the job name and its details there` |
| `TAKEN`, the jobs table has this job under another id | `your jobs table has this job under another id; find it in record/jobs.csv and use that id in this line` |
| `TAKEN`, an earlier line of this file gives this job different details | `an earlier line of this file gives this job different details; make the two lines match` |
| `TAKEN`, an earlier line of this file gives this job another id | `an earlier line of this file gives this job another id; use the same id in both lines` |
| `ANSWERS` | `source is under sources/answers/; a fact needs a document source` |
| `UNCHECKED` | `source is not a file under sources/`, or `source unreadable (<reason>)` with the reason `approve` gives |

A job or source is called new on the first `ADD` line that uses it, and not on later ones.

A dry run prints every result line in file order, then:

    nothing written: <n> to add, <n> held, <n> refused; run again with --yes to add

When there is nothing to add and a line is refused, that line ends after `refused`. With one line held and one refused it is:

    nothing written: 0 to add, 1 held, 1 refused

A run with `--yes` writes, prints the result line of each refused line in file order, and then:

    added <n> job(s), <n> source(s), <n> fact(s); refused <n>

with `job`, `source` and `fact` in the singular for 1 and the plural otherwise, and then, when a fact was added, the second line that section 12 gives.

When every line is `HAVE`, the whole output, with or without `--yes`, is:

    nothing to add: your record already holds every line

## 10. Exit codes, and input that cannot be used

| Exit | Meaning |
|---|---|
| 0 | Every line is `ADD` or `HAVE`. |
| 1 | At least one line is refused. With `--yes` the others are still added. |
| 2 | The command cannot run, or checked nothing. |

Every case below exits `2` and, except where it says otherwise, writes nothing.

**The command line.** `cannot run: gather add takes one PROPOSALS file`, `cannot run: unknown option <name>`, `cannot run: --yes takes no value`, `cannot run: --yes given twice`. The line `gather` prints with no subcommand names `add` with the others.

**The record folder.** No config: `cannot run: no record folder is set up; <the fix line>`. A config that cannot be used, a missing record folder, a newer layout, and a proposals file that lies in a folder with a newer layout each print the line the other commands print. A folder the record folder check refuses (tracked by git, not ignored, or a table that resolves outside it) stops a `--yes` run before the first write.

**A table or the proposals file.** `<name>` is `jobs`, `sources`, `facts` or `proposals`.

| Input | Line |
|---|---|
| missing, not a regular file, or not readable | `DEAD  the <name> table cannot be used: file missing`, `... not a regular file`, `... cannot be read` |
| not UTF-8, a NUL character, empty, no header, or not readable as CSV | `DEAD  the <name> table cannot be used: <reason>` |
| a column of section 8 missing, or named twice | `DEAD  the <name> table: no column <column>`, `... column <column> named twice` |
| the facts table has no `quote` column | `cannot run: the facts table has no quote column; add an empty column named quote, with a cell in every row, and run again` |
| a row of `jobs`, `sources` or `facts` with more or fewer cells than the header | `DEAD  the <name> table: a row has more or fewer cells than the header` |
| the proposals header is not the twelve names | `DEAD  the proposals table: its header is not job, employer, title, start, end, source, maker, source-date, kind, statement, fact-date, quote` |
| no proposal rows | `DEAD  no proposal rows` |
| lines judged, but no source file was opened | the result lines, then `DEAD  no source was opened` |

A folder made by an earlier version, with no `record/` tables, gets the `file missing` line.

**The write.** A folder check refusal: `cannot run: cannot write the <name> table: the record folder check refused it (run track-record setup --show); nothing was changed`. A table that changed during the run: `cannot run: the <name> table changed during the run; nothing was changed`. A write that fails: `cannot run: cannot write the <name> table; nothing was changed` when it is the first table written, otherwise `cannot run: cannot write the <name> table; rows already added to the tables before it stay; run again`.

**Anything else.** `cannot run: internal error`, and `cannot run: gather add: interrupted`.

## 11. Known limits

- A found quote shows the words are in the file, not that the statement, the job's details or the source's details follow from them. Read each row before setting `confirmed` to `yes`, which is done by editing the cell.
- A fact is held by its job, its statement's exact words and its source. A statement reworded in the facts table is added again by the next run of the same file.
- A job is matched by its id and, failing that, by identical details. The same job under a new name with details written differently (`Co` for `Company`) is added as a second job.
- Every fact needs a file under `sources/`. What only the person knows cannot be added by this command.
- An empty `fact-date` is written empty, and `gather evidence` then reports that line.
- Screenshot sorting is not part of this command.

## 12. Not settled by the signed words

A new fact has grade D. If a person's own list of allowed grades has no D, `record` reports those facts.

The command prints this line in place of section 1's line that says "your lowest grade":

    each new fact has grade D and confirmed no; read it in record/facts.csv, set confirmed to yes if it is right, and raise the grade if the source earns it (docs/guides/grades.md)

Items 4 and 11 below change words the owner signed. Item 4 adds lines to what a `--yes` run prints. Item 11 shortens the signed count line of a dry run.

Proposed in this draft, each to be signed or changed:

1. The phrases for `BADROW`, `TAKEN`, `ANSWERS` and `UNCHECKED`, the nine-character layout for `UNCHECKED`, and the phrases for `ADD` other than `new job, new source, new fact`.
2. The `TAKEN` result and both job clashes (section 5).
3. The plurals and zero counts of the `added` line, and leaving out its second line when no fact was added.
4. A `--yes` run prints the result line of each refused line before the `added` line, so a quiet run still says which line was refused. This changes words the owner signed: the signed `--yes` block shows no result lines.
5. A run where every line is `HAVE` prints only the `nothing to add` line.
6. Exit `1` for a refused line, including on a second run: exit `0` there needs every line `ADD` or `HAVE`.
7. A quote under three words or cutting into a word gets its own `NOQUOTE` phrase, since its words may be in the source.
8. The `cannot run:` and `DEAD` lines of section 10 that no command prints today: one PROPOSALS file, `add` in the subcommand list, the missing `quote` column, the header line, and the `jobs` and `sources` forms of the lines about rows, changes and writes.
9. `unknown` for an empty `source-date`, and an empty `note` in new rows.
10. A line that repeats an earlier `ADD` line of the same file is `HAVE`, with its own phrase, since in a dry run the facts table does not hold the fact yet.
11. A dry run with nothing to add and a refused line leaves out `; run again with --yes to add`, since that run would add nothing. This changes words the owner signed.

## 13. Invented example

The record folder holds `sources/offer-letter.txt`, with "You will join Quillmark Foods as an Inventory Analyst on March 2, 2026.", and `sources/review.txt`, with "Larkspur Books: you closed the stock count two days early." Its jobs table has `j1` (Quillmark Foods, Inventory Analyst, start `2026-03`, end `present`), its sources table has `s1` for the offer letter, and its facts table has `f1`: job `j1`, statement "Joined as an inventory analyst", cites `s1`. `proposals.csv`:

```text
job,employer,title,start,end,source,maker,source-date,kind,statement,fact-date,quote
j2,Larkspur Books,Stock Clerk,2024,2025,sources/review.txt,,2025-01,review,Closed the stock count early,2024,closed the stock count two days early
j1,Quillmark Foods,Inventory Analyst,2026-03,,sources/offer-letter.txt,,,,Joined as an inventory analyst,2026-03-02,join Quillmark Foods as an Inventory Analyst
j1,,,,,sources/offer-letter.txt,,,,Was promoted,,promoted to Senior Analyst
```

| Run | Output | Exit | Written |
|---|---|---|---|
| `gather add proposals.csv` | the four lines of "First run" in section 1 | 1 | nothing |
| `gather add proposals.csv --yes` | the three lines below this table | 1 | job `j2`, source `s2`, fact `f2` |
| the last line deleted, then `--yes` again | `nothing to add: your record already holds every line` | 0 | nothing |

The `--yes` run prints:

```text
NOQUOTE  proposals.csv:4  the quote is not in its source; correct the quote or delete the line
added 1 job, 1 source, 1 fact; refused 1
each new fact has grade D and confirmed no; read it in record/facts.csv, set confirmed to yes if it is right, and raise the grade if the source earns it (docs/guides/grades.md)
```
