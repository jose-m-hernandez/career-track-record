# The decision trail: behaviour spec

Status: revision 1 signed; revision 2 signed by the owner on 2026-12-22 (sha256 0c17518498cf6e832d74eff268b9a5b194080532fb45761e834701f7fcff9a75, of the file as it then read; the status words changed after are not in it). Revision 3 signed by the owner on 2026-12-24 (sha256 17e875afb451f0f94961876ddd6d857aee86e7f26ad2ccbbbf884f0358d7cde0, of the file as it then read marked draft; the status words changed after are not in it). Revision 4 signed by the owner on 2026-12-24 (sha256 d8e19c03e6e9a0009944eea02d7b0f1024e8b660029cdf079cc8539c5f90a9a3, of the file as it then read marked draft; the status words changed after are not in it).
Date: 2026-12-21.
Revision: 4. Adds the `build` row (the section 'Revision 4'; signed 2026-12-24). Revision 3. Adds the `approve` row (the section 'Revision 3'; signed 2026-12-24). Revision 2. The signed spec (sha256 73b0ba104f7cef7d67d6ff35a37e4b727c638353cd4551457de1dec90524744b) is reproduced below verbatim. Its owner signed it on 2026-12-20, as it stood at commit 2aee72f. Revision 2 is recorded in its own section after the signed text, was signed by the owner on 2026-12-22 (the Status line has the hash), and changes the parts of the signed text that the section names. The signed text below is unchanged.

## Signed spec

<!-- signed spec begins: sha256 73b0ba104f7cef7d67d6ff35a37e4b727c638353cd4551457de1dec90524744b -->
# The decision trail: behaviour spec

Status: draft, not signed. Written on 2026-12-20 from the owner's build order of the same day, whose rulings this spec states and does not reopen.
Date: 2026-12-20.
Revision: 1. First draft; not signed.

## 1. Scope

Each application keeps one decision trail: `trail.csv` in the application's own folder (storage spec section 2). A row says what was done or decided, when, by whom, why and on what evidence. The trail is private to the person: no command exports it or sends it anywhere, and nothing outside the application folder is written.

Facts, claim links, the barred list and payroll stay out of the trail. They appear in it only as ids the person typed into `refs`, which are never looked up.

## 2. The file

`trail.csv` is a table of the record (storage spec section 4): UTF-8 with a byte order mark, CRLF line ends, a header row, and the formula guard on every cell, so a cell a spreadsheet would run as a formula is written with one apostrophe in front and read back without it. The columns, in this order:

| Column | Holds |
| --- | --- |
| `id` | `T0001`, `T0002` and so on: the next id is the number of rows plus one. An id is never reused. |
| `when` | ISO 8601 UTC time to the second, such as `2026-12-20T15:04:05Z`, from the clock. |
| `actor` | `person`, `agent`, or `tool track-record <version>` for a row a command writes by itself. |
| `kind` | One of `decision`, `fact-given`, `change`, `check`, `approval`, `source`, `correction`, `parser-iteration`. |
| `what` | One line saying what was done or decided. Never empty. |
| `why` | Free text; may be empty. |
| `evidence` | A path, or empty. A relative path is read from the application folder. |
| `sha256` | The sha256 of the evidence file when one is named and exists when the row is written; otherwise empty. |
| `from`, `to` | For a change of state or version (such as `v1` and `v2`); otherwise empty. |
| `refs` | Ids the person chose to put there, as free text. Never looked up. |
| `corrects` | The id of an earlier row this row corrects, or empty. |
| `confirmed` | `yes` or `pending-confirm`. |

## 3. Rules

1. **Append-only.** The writer only adds a row at the end. A row once written is never changed or removed, and the bytes of the file before a row is added are a prefix of the bytes after. The add is made under the application folder's lock (storage spec section 3) and through the safe write of storage spec section 5.
2. **Kinds.** A kind not in the list is refused, and nothing is written.
3. **What.** An empty `what`, or one of spaces only, is refused.
4. **One line per cell.** A line break in any cell is written as one space; a CRLF pair counts as one break.
5. **Corrections.** A correction is a new row of kind `correction` whose `corrects` names an existing id. A `corrects` that names no row of the trail is refused, and so is a `corrects` on a row of another kind.
6. **A person's own words.** A row holding someone's own words is written with `confirmed` set to `pending-confirm`. Only `trail confirm` settles it: it adds a new row of kind `correction`, `corrects` the quoted row, `confirmed` `yes`, and `what` the exact text the person confirmed. The quoted row stays as written. A plain correction of a row still waiting for confirmation is refused, so that no other row marks words as confirmed.
7. **State.** A row's state is the `confirmed` cell of the latest row that corrects it, or its own when no row corrects it. Confirming a row that is not waiting for confirmation is refused.
8. **Reading.** A missing trail is an empty trail. A trail that cannot be read as a table, whose header is not the columns above in order, or with a row that has too few or too many cells, an id out of order, a time, actor, kind or confirmed value outside this spec, an empty what, a cell holding a line break, or a `corrects` that names no earlier row, is refused with a message naming the line. A damaged line is never skipped.
9. **Private.** Nothing is exported or sent anywhere.

## 4. Commands

These commands are not in the signed `cli.md` and are not in the top-level help list. Each has its own `--help`.

- `track-record note APP --kind KIND --what TEXT [--why TEXT] [--evidence PATH] [--refs TEXT] [--corrects ID] [--quote] [--actor person|agent]` adds one row. APP is an application folder or a name under `applications/`, as `status` and `finish` take it. With `--quote` the row is written `pending-confirm` and the output prints the `trail confirm` command that confirms it. `--actor` takes only `person` or `agent`; without it the row's actor is the tool, `tool track-record <version>`. An evidence file inside the application folder is kept as a path from that folder; any other is kept as a whole path.
- `track-record trail confirm APP ID --text TEXT` adds the confirmation row of rule 6.
- `track-record trail show APP` prints the rows, one line each, oldest first and newest last, marking each row still waiting for confirmation `(unconfirmed)`.

Exit codes: 0 done, 1 refused (a rule above, or a damaged trail), 2 it cannot run (a usage error, an application that cannot be found, a file that cannot be read or written).

## 5. Rows the application commands add

Three application commands add one row each (`version` only when it adds a version), written by the tool (`actor` is `tool track-record <version>`), and only after the command has succeeded. A run that stops adds no row. What the commands print and their exit codes do not change; the only visible change is that `trail.csv` exists afterwards. If the row cannot be added, the command still succeeds and prints one plain warning line on standard error.

- `start` adds a `source` row once the application is made: `what` names the role, the employer and the posting's file name, and `evidence` is `posting.md` with its sha256.
- `version` adds a `change` row when it adds a version: `from` is the latest version before the command (`none` when there was none), `to` the version the command ends on, `why` the `--change` text, and `evidence` the versions file (`resume.md` or `letter.md`). A text equal to the latest version adds nothing to the versions file and adds no row; the command's exit code does not change.
- `finish` adds a `change` row only when it exits 0: `from` and `to` are the application's state as `status` lists it (`in progress` or `finished files made`), and `what` names the versions the files were made from.

Not wired, and why:

- `approve` adds no row. Its signed spec (approve.md section 1) and the signed cli.md say it writes only the claims list and the approvals table, so a row from it needs the owner to change a signed spec. Wiring it is left as a decision for the owner. Until then a person records an approval with `note --kind approval`.
- `take-back` is not in the build order.
- `ready` is not wired: its signed spec (ready.md) says it records nothing and writes nothing.
- `build` and `panel` are not wired: each takes a source or plan path and knows no application folder, so a row from either is not a one-place hook.

## 6. The report

`track-record report APP --html [--out FILE]` writes one HTML file, by default `report.html` in the application folder, through the safe write of storage spec section 5. Like the commands of section 4, it is not in the signed `cli.md` or the top-level help list. It exits 0 when written, 1 when the trail is damaged (rule 8; nothing is written), and 2 when it cannot run. The file:

- holds its styles and a short script inline, names no outside address, loads nothing and works opened from the disk. A content security policy in the file allows nothing but its own inline style and script. Text that holds `://` is written with the two slashes as character references, so no address string appears in the file;
- shows a step board, the steps `status` lists for the application with their state, and under it the steps still open for the person (those `status` does not list as done);
- shows a timeline of every row, oldest first, with a filter by kind and a filter by actor;
- shows a row still waiting for confirmation with an "unconfirmed" badge and withholds its words. Once confirmed, the quoted row shows its words only when they equal the confirmed text; otherwise it points to the confirming row;
- lists the check rows with their sha256, or "no file";
- compares any two versions of the résumé and of the letter, using the comparison `drafts journey` uses (removals and additions, by sentence for prose and by line for bullets and headings); a document with fewer than two versions says so;
- HTML-escapes every piece of text it shows;
- is the same bytes on two runs from the same files with the same clock.

## 7. Known limits

- A person can still edit `trail.csv` by hand. An edit that breaks a rule of section 3 is refused when the trail is next read; an edit that keeps every rule, such as changing the words of a `what` cell, is not caught.
- `sha256` is the hash when the row was written. A later change to the evidence file is not noticed.
- `refs` is never checked: an id typed there may name nothing.
- `approve` writes no row (section 5). An approval is in the trail only when a person adds it with `note --kind approval`, so the trail can miss an approval the approvals table holds.
- `trail confirm` always writes `person` as the actor: confirming is the person's act, whoever types the command.
- The report reads `status` and the versions files as they are when it runs; it is a copy, not kept up to date. A versions file that cannot be read is named in the report and not compared.
- On a file system that keeps no locks (storage spec section 3), two commands adding a row at the same moment can each write the file with only their own new row, so one of the two rows is lost.
<!-- signed spec ends -->

## Revision 2 (signed 2026-12-22)

Written on 2026-12-20 and 2026-12-21 from the owner's build order of 2026-12-20, after a fresh read of the code at the signed commit. It changes these parts of the signed text above, which is left as signed. Each entry gives the part's whole text as revision 2 reads it.

**Section 2, the `when` row.** It reads:

| Column | Holds |
| --- | --- |
| `when` | ISO 8601 UTC time to the second, such as `2026-12-20T15:04:05Z`, from the clock. On read it must be a real instant: a month, day and time that exist. |

**Section 2, the `kind` row.** `parser-iteration` is renamed `extra-step`. The row reads:

| Column | Holds |
| --- | --- |
| `kind` | One of `decision`, `fact-given`, `change`, `check`, `approval`, `source`, `correction`, `extra-step`. `extra-step` is an extra step the person had to take, and its `what` holds the cause. |

**Section 2, the `why` row.** It reads:

| Column | Holds |
| --- | --- |
| `why` | Free text. When none is given, or it is spaces only, the cell is the text `not stated`: the tool never writes a reason nobody gave. |

**Section 3, rule 6.** It reads:

6. **A person's own words.** A row holding someone's own words is written with `confirmed` set to `pending-confirm`. Only `trail confirm` settles it: it adds a new row of kind `correction`, `corrects` the quoted row, `confirmed` `yes`, actor `person`, `why` the fixed text `the person confirmed the exact words`, and `what` the exact text the person confirmed. That row is a confirmation. The quoted row stays as written. A plain correction of a row still waiting for confirmation is refused, so that no other row marks words as confirmed. The writer makes this check, and the check that a row to confirm is still waiting, after reading the trail under the folder's lock, so two commands at once cannot both pass it. A correction is never written as a quote: `note --kind correction --quote` is refused, so `trail confirm` only ever confirms a row that holds quoted words.

**Section 3, rule 7.** It reads:

7. **State.** A row written `pending-confirm` stays waiting until a confirmation row (rule 6: kind `correction`, `corrects` that row, `confirmed` `yes`, actor `person`, the fixed `why`) corrects it; its confirmed words are those of the earliest such row. A later row that corrects it, of any actor, is shown as a correction beside it and never takes the confirmed words' place, in `trail show` or in the report. The reader checks this whenever it reads the trail, so a row that corrects a quoted row but is not a confirmation, such as one added by hand without actor `person`, leaves the quoted row unconfirmed. Any other row's state is its own `confirmed` cell: a correction, quoted or not, never changes it. Confirming a row that is not waiting for confirmation is refused.

**Section 4, `trail show`.** The bullet reads:

- `track-record trail show APP` prints the rows, one line each, oldest first and newest last, marking each row still waiting for confirmation `(unconfirmed)`, each confirmed quote `(confirmed in ID)` with its earliest confirmation row, and each corrected row `(corrected in ID)` with the later rows that correct it.

**Section 5, after the three bullets on `start`, `version` and `finish`.** A new paragraph, before "Not wired, and why":

Because `approve` and `build` add no row, the trail is not complete: it holds the rows of `start`, `version` and `finish` only, with what people add by hand. The guide and the report page each say so in one visible line.

**Section 6, first paragraph.** It reads:

`track-record report APP --html [--out FILE]` writes one HTML file, by default `report.html` in the application folder, through the safe write of storage spec section 5. Like the commands of section 4, it is not in the signed `cli.md` or the top-level help list. It exits 0 when written, 1 when the trail has no rows (a missing trail, or a header only) or is damaged or cannot be read (rule 8), and 2 when it cannot run. On exit 1 no page is written: an empty page is never success. The file:

**Section 6, the first bullet.** It reads:

- holds its styles and a short script inline and works opened from the disk. It has no link, `src` or event attribute, so it loads nothing, and a strict content security policy in the file allows nothing but its own inline style and script. Text that holds `://` is written with the two slashes as character references, so no `://` string appears in the file. Other text that names an address, such as one starting `javascript:`, `mailto:` or `//`, is shown as plain escaped text, which the page does not follow. In the evidence column, a value that holds `/`, `\`, `~` or `$` and names no file inside the record folder shows as `evidence is not a file inside this record folder; see trail.csv`;

**Section 6, the bullet on a row still waiting for confirmation.** It reads:

- shows a row still waiting for confirmation with an "unconfirmed" badge and withholds its words: its `what`, `why` and `refs`, in every section and attribute of the page, since a person's words can be typed into any of the three. One function shows every cell of every row, so no section shows a row's words by itself. Once confirmed, the quoted row shows its words only when they equal the text of its earliest confirmation row; otherwise it points to that row. A later correction is named beside the row in a "corrected in" badge;

**Section 6, a new bullet after it.**

- says in one line of its own, near the top, that `approve` and `build` are not recorded yet, so the trail is not complete;

**Section 7, the first bullet.** It reads:

- The trail is a plain file the person owns, and they can edit it by hand. CTR guards the rows it writes. When it reads the trail it refuses a line that breaks rule 8, and it shows a row it did not expect, such as a correction of a quoted row that is not a confirmation, as unconfirmed. It does not prove that a hand edit did not happen: an edit that keeps every rule of rule 8, such as new words in a `what` cell or a hand-made row shaped exactly like a confirmation, is not caught.

**Section 1 and section 3 rule 9, the trail's privacy.** No command sends the trail anywhere. `report` writes a page of it, in the application folder unless `--out` names another place.

From cli.md revision 26 (signed 2026-12-22), `note`, `trail` and `report` are in `cli.md` and in the top-level help list. This replaces the first sentence of section 4, and the sentence of section 6 that begins "Like the commands of section 4".

## Revision 3 (signed 2026-12-24)

The signed text above is left as signed. Where this section and it disagree, this section governs.

**Section 5, the first sentence.** It reads:

`start`, `version`, `finish` and, as approve.md revision 10 says, `approve` add one row each (`version` only when it adds a version), written by the tool (`actor` is `tool track-record <version>`), and only after the command has succeeded.

**Section 5, what `approve` adds.** `approve` adds an `approval` row when its proposals file lies in an application folder, as approve.md revision 10 says. This replaces the first bullet under "Not wired, and why", which begins "`approve` adds no row".

**Section 5, the paragraph revision 2 added.** It reads:

The trail is not complete. It holds the rows of `start`, `version`, `finish` and of an `approve` run on a proposals file in the application folder, with what people add by hand. `build` adds no row, and a withdrawal is not recorded. The guide and the report page each say so in one visible line.

**Section 6, the line near the top of the report.** It reads exactly:

    This trail is not complete: approve adds a row only when its proposals file is directly in this application's folder, withdrawals are not recorded, and build adds no row yet.

**Section 7, the bullet that begins "`approve` writes no row".** It reads:

- `approve` adds no row for a proposals file kept elsewhere in the record folder, and no row for a withdrawal. A person can record either with `note`.

## Revision 4 (signed 2026-12-24)

The signed text above, and revision 3 if it is signed, are left as written. Where this section and they disagree, this section governs.

**Section 5, the first sentence.** It reads:

`start`, `version`, `finish` and, as approve.md revision 10 says, `approve` add one row each (`version` only when it adds a version), written by the tool (`actor` is `tool track-record <version>`), and only after the command has succeeded. `build` adds one too, as B.1 says, whether or not its checks passed; it prints one line about the trail (B.4), and its exit status does not change. Where the sentences after this say that what the commands print does not change, they are about the other commands.

**Section 5, the row `build` adds.**

**B.1 When.** A `build` run that writes a PDF adds one row to an application's decision trail when the source page, after following links, lies directly in an application folder. It does so whether or not the checks passed. Here an application folder is a folder under `applications/` that holds `posting.md`, in a record folder that holds a readable `layout.txt` and the files `record/claims.csv` and `record/approvals.csv`. No settings file is needed.

**B.2 No row.** `finish` writes a PDF too, but it is not a `build` run: it adds its own row and no `build` row. A run that writes no PDF adds no row and prints nothing about the trail. A page under an application folder but not directly in it adds no row, and `build` says so (B.4). A page anywhere else adds no row and prints nothing about the trail.

**B.3 The row.**

| Column | Holds |
|---|---|
| `actor` | `tool track-record <version>` |
| `kind` | `change` |
| `what` | `built <PDF file name> (sha256 <digest>); <result>` |
| `why` | `not stated` |
| `evidence` | the file name of the source page, after following links |
| `sha256` | that page's sha256 |
| `confirmed` | `yes` |

`<digest>` is the first 12 characters of the PDF's sha256, or `not read` when the PDF cannot be read. `<result>` is `no check failed` when the run exits `0` and `a check did not pass` otherwise, followed by `, claims not checked` when the run skipped the claims check. `what` and `evidence` hold file names only, never a full path. `from`, `to`, `refs` and `corrects` are empty.

**B.4 Printed lines.** When the row is added, `build` prints exactly:

    trail: added a row to this application's trail

When the page is under an application folder but not directly in it, it prints exactly:

    trail: no row added: the page is not directly in its application folder

Either line comes before the `Not passed:` paragraph when there is one. If the row cannot be added, `build` prints the same one-line warning on standard error that the other commands print, in place of the first line. The exit status does not change in any case.

**Section 5, under "Not wired, and why", the bullet on `build` and `panel`.** It reads:

- `panel` is not wired: it takes a plan path and knows no application folder, so a row from it is not a one-place hook.

**Section 5, the paragraph revisions 2 and 3 give.** It reads:

The trail is not complete. It holds the rows of `start`, `version` and `finish`, and of `approve` and `build` runs on a file in the application folder, with what people add by hand. A withdrawal is not recorded. The guide and the report page each say so in one visible line.

**Section 6, the line near the top of the report.** It reads exactly:

    This trail is not complete: approve and build add a row only when the file they are given is directly in this application's folder, and withdrawals are not recorded.

**Section 7, a new bullet.**

- `build` adds no row for a page that is not directly in an application folder. A person can record it with `note`.
