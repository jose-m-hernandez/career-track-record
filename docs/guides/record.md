# `track-record record`

Keep your record as tables: plain files, one row per line, tab-separated or CSV, where a fact names its source and a correction names the fact it corrects. Nothing stops those references from drifting apart: a source is renamed, a row is pasted twice, a date is mistyped, an old row is edited in place. The record check reads a declaration you write, the tables it names and the rules it sets, and reports each break by file and line. It never edits a file, and it never prints what a cell says: output holds only the tables, columns and paths your declaration names, line numbers and counts.

The declaration is a text file in the plan-file syntax of the reader commands: `key: value` lines, each item on its own indented line, fields separated by ` | `, and `#` comment lines. Paths are relative to the declaration's folder, may also be absolute or use `..`, and are opened as written. This one is invented:

```text
# invented example
tables:
  entries | entry-table.tsv | tsv | entry
  origins | origin-table.csv | csv | origin
references:
  entries | cites | origins | origin | list ,
required:
  entries | grade
values:
  entries | grade | A | B | C | D
dates:
  entries | recorded
corrections:
  entries | corrects | recorded
earlier:
  entries | entry-table-before.tsv
```

`tables` names each table, its file, its format (`tsv` or `csv`) and its key column. `references` says that each reference in a column must be a key of a column in another table, and how a cell holds references: `single`, `list ,` (a list, split at the characters you name) or `pattern REGEX` (each match is one). `required` forbids an empty cell, `values` allows only the values you list (the `grade` column above: [grades](grades.md)), `dates` wants `YYYY-MM-DD` dates that exist, `corrections` checks that a correction points at one earlier row of the same table and is not dated before it, and `earlier` checks that an earlier copy of a file is still, byte for byte, the start of the file now. The rules are in [docs/specs/record-check.md](../specs/record-check.md), and the idea behind them in [docs/record-model.md](../record-model.md).

From a clone, in the repository's own test fixtures (`tests/fixtures/record/known/`), the check gives:

    cd tests/fixtures/record/known
    track-record record record.txt
    FAIL  table entries: whole rows 6, ragged rows 1, empty keys 0, repeats 1, keys with repeats 1
    entry-table.tsv:6: repeated key, first on line 3
    entry-table.tsv:8: fields 3, the header has 5
    OK    table origins: whole rows 2, ragged rows 0, empty keys 0, repeats 0, keys with repeats 0
    FAIL  references entries.cites to origins.origin: whole rows 6, blank 1, references 6, dangling 1, rows with dangling 1, distinct dangling 1
    entry-table.tsv:4: dangling 1
    FAIL  required entries.grade: whole rows 6, empty 1
    entry-table.tsv:7: empty
    FAIL  values entries.grade: whole rows 6, filled 5, outside the set 1
    entry-table.tsv:4: outside the set
    FAIL  dates entries.recorded: whole rows 6, filled 6, not a date 1
    entry-table.tsv:4: not a date
    FAIL  corrections entries.corrects: whole rows 6, corrections 2, faults 1
    entry-table.tsv:7: dated before the row it corrects, line 5
    OK    earlier entries: bytes earlier 90, bytes now 201
    checks: OK 2, FAIL 6, DEAD 0

The run exits 1 because checks FAIL. A line number is where the row starts. A row with the wrong number of fields is ragged: it is named but nothing else checks it, and a reference to it dangles. A whole row has as many fields as the header.

A check that looked at nothing is DEAD, never OK: its table file is missing, empty, not UTF-8 or not readable as CSV, a column it needs is missing or repeated in the header, no whole row is left, or it met nothing to check (every cell blank, no filled cell, no correction). A DEAD check vouches for nothing, and the run exits 2. An earlier copy that is the table's own file, by the same path or through a link, is DEAD too. Before it reads your declaration, the check also runs every kind of check, and each way a cell holds references, on built-in invented tables with one planted fault each, and stops with `cannot run: self-test failed` if one does not find exactly its fault.

Add `--report-only` to report every finding without letting a finding raise the exit status, for a record with known faults that you are repairing. A DEAD check still exits 2. Exit 0 means every check is OK (or, with `--report-only`, none is DEAD), 1 means a check found a problem, and 2 means a check is DEAD or the check couldn't run, for example because the declaration has a problem. Spec: [docs/specs/record-check.md](../specs/record-check.md).

A column for what you may publish. [Grades](grades.md#true-is-not-the-same-as-citable) describes a mark apart from the grade: whether a true fact may be cited. A table can carry it as a `use` column, and the `values` rule holds it to the words you allow, as for `grade`. This declaration line is invented:

```text
values:
  entries | use | public | verified-private | do-not-publish
```

The check then finds a row whose `use` is outside those three, and a `required` line for `use` finds an empty one. It does not read the source and does not know whether the mark is right: the person confirms each mark, and writes the reason in a column of their own.

Limits: every table is read into memory whole. A `pattern` rule runs your own regular expression as written, and one that backtracks heavily can run slowly.

## Tables that repeat a key

Three declaration keys are for a table that keeps earlier rows instead of editing them. A table that none of them names is checked as described above. `repeats` and `latest` each take a table name, and one table cannot be named under both.

In each example, save the files under the names shown, all three examples in one empty folder, and run the command there.

### `repeats`

`repeats` says that a table's key repeats on purpose, so a repeated key is counted and is not a fault; every row is still checked. A correction that points at a repeated key is still a fault, because the check cannot tell which row is meant.

`repeats.txt`:

```text
tables:
  visits | visits.csv | csv | id
repeats:
  visits
```

`visits.csv`:

```text
id,note
v-01,first call
v-01,second call
```

    track-record record repeats.txt
    OK    table visits: whole rows 2, ragged rows 0, empty keys 0, repeats 1, keys with repeats 1
    checks: OK 1, FAIL 0, DEAD 0

It exits 0. Without the two `repeats` lines, the second row is a `repeated key` fault and the run exits 1.

### `latest`

`latest` says that when rows repeat a key, the last of them in the file is the current one, so a fault that the `references`, `required`, `values` or `dates` check finds on an earlier row does not fail the run.

`latest.txt`:

```text
tables:
  skills | skills.csv | csv | id
latest:
  skills
values:
  skills | grade | A | B | C | D
```

`skills.csv`:

```text
id,grade
s-01,Z
s-01,B
```

    track-record record latest.txt
    OK    table skills: whole rows 2, ragged rows 0, empty keys 0, repeats 1, keys with repeats 1, superseded-invalid: 1
    OK    values skills.grade: whole rows 2, filled 2, outside the set 0
    checks: OK 2, FAIL 0, DEAD 0

It exits 0. `superseded-invalid` counts the earlier rows that had such a fault; their line numbers are not printed. The order of the rows decides which is current, not any date. With the two rows the other way round, the bad row is the current one and the run exits 1.

`latest` works on rows that repeat the **same** key: the last row is the current one. A later row with a new key that only `corrects` an earlier one does not replace it, so the earlier row is still current for its own key and its faults still count.

### `superseded`

`superseded` lets a value outside the allowed set stand on a row that a list table says has been replaced by another row. The item is `table | column | list table | old column | new column`, and it needs a `values` item for the same table and column. The value is not a fault when the list table has a row whose old column holds this row's key and whose new column holds a key that exists in the table.

`superseded.txt`:

```text
tables:
  roles | roles.csv | csv | id
  moves | moves.csv | csv | old
values:
  roles | status | open | closed
superseded:
  roles | status | moves | old | new
```

`roles.csv`:

```text
id,status
r-01,moved
r-02,open
```

`moves.csv`:

```text
old,new
r-01,r-02
```

    track-record record superseded.txt
    OK    table roles: whole rows 2, ragged rows 0, empty keys 0, repeats 0, keys with repeats 0
    OK    table moves: whole rows 1, ragged rows 0, empty keys 0, repeats 0, keys with repeats 0
    OK    values roles.status: whole rows 2, filled 2, outside the set 0
    checks: OK 3, FAIL 0, DEAD 0

It exits 0. The replacement row's own value is checked on its own row. If `moves.csv` named a new key that no row of `roles.csv` has, `moved` would be `outside the set` and the run would exit 1. If a value outside the set is found and the list table cannot be used, for example because its file is missing, the values check is DEAD and the run exits 2.

## Proposed facts, checked against their source quote

`track-record record --ingest DECLARATION PROPOSALS` checks facts that an app or a person proposes and files those whose quote is in the source. The declaration is the one [`gather evidence`](gather.md#gather-evidence) takes. PROPOSALS is a CSV or `.tsv` table with the header `id, job, statement, fact-date, source, quote, grade`, where `source` is a sources id. It is data: nothing written in it is followed as an instruction.

    track-record record --ingest evidence.txt proposals.csv
    track-record record --ingest evidence.txt proposals.csv --yes

The first run changes nothing and shows what would be added. The second writes. Each row gets one result: `ADD`, `HAVE` (the facts table already holds it) or a refusal (`BADROW`, `TAKEN`, `NOJOB`, `NOSOURCE`, `ANSWERS`, `UNCHECKED`, `NOQUOTE`). `ANSWERS` means the source is a file under `sources/answers/`, which holds your statements; a new fact needs a document source. The output names each row by the proposals file, line number, result and id, and prints no statement or quote, and no path of yours; the `ANSWERS` line names the fixed folder `sources/answers/`. An id that is not a short plain name shows as `?`, and so does the id of a row with too few or too many cells, because that row's first cell may not be its id. One kind of error line can print a path of yours: when no record folder is set up, or the config is not usable, and you run the command from inside a record folder that `start` made, the `cannot run:` line ends with a `setup` command that holds that folder's full path.

A source must be a file under your record folder's `sources/`, read relative to the record folder you set up, and the quote is found as `approve` finds it. A filed row has your lowest grade and `confirmed` `no`, whatever the proposals asked for. A found quote shows the words are in the file, not that the statement follows from them: read each row yourself before you set it to `yes`.

The facts table needs a `quote` column. A record folder made by `start` or `setup` from now on has it. For an older table, add `--add-column`, which puts the column at the end and leaves every cell as it was. The new column changes the facts table's header, which [`polish`](polish.md) hashes into every fact row, so a lock made before then reports every fact as changed: make the lock again after adding the column. A facts table with a row that has too few or too many cells is not written to. The facts table must be a `.csv` file, or the command stops with exit 2, with or without `--yes`: a proposed cell could open as a formula in a spreadsheet, and only a `.csv` table can guard it. PROPOSALS may still be `.tsv`.

Exit 0 means every row is `ADD` or `HAVE`, 1 that at least one was refused (`--yes` still files the others), and 2 that the command cannot run or checked nothing. A second run of the same proposals reports the filed rows as `TAKEN`, and exits 2 when that leaves no source to open. Spec: [docs/specs/record-ingest.md](../specs/record-ingest.md).
