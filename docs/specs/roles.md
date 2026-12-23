# Role facts for application forms: behaviour spec

Status: signed by the owner on 2026-12-22 (sha256 4015317f300cdd25316be5b8db3d9d22c7cad2f3fc020bd3a32e2011732c4dbe, of the file as it then read marked draft; the status words changed after are not in it). Revision 2 signed by the owner on 2026-12-22 (sha256 dc69e310725334aec2f7c5bf55c8faf143d0bba0dce813d4196aec9aba12abd9, of the file as it then read marked draft; the status words changed after are not in it). Revision 3 signed by the owner on 2026-12-22 (sha256 1d97833f317042299308bc2ca3c5e264dd5b5bf15f7e1865c5c0b6ed076e8b98, of the file as it then read marked draft; the status words changed after are not in it). Revision 4 signed by the owner on 2026-12-23 (sha256 7a4bea0f053b3e9a5e54a334787a909a11f06a1cbcf8dc7eb11d3622656e42da, of the file as it then read marked draft; the status words changed after are not in it). Every example is invented.

Revision: 4. Adds `--title-first` to `--check` (section 8; signed 2026-12-23). Revision 3. `start` and `setup` write the declaration (section 1); a blank `employer` or `title` is written `NOT STATED` (sections 2 and 3) (signed 2026-12-22). Revision 2. Adds `--check` (sections 5 to 7; signed 2026-12-22). Revision 1.

## 1. Command (signed 2026-12-22)

`track-record roles DECLARATION --out FILE [--form [--dates STYLE]]`

The declaration is the one `claims --placement` takes ([claims-placement.md](claims-placement.md) section 2): `label`, `claims`, `facts`, `jobs`; its optional `neutral-headings` is accepted and not used. The command reads only, except for the one new file `--out` names, which must not exist. Jobs are listed newest `start` first (a sort this command adds; placement keeps table order). `names` is optional, as in placement. A `start` is `YYYY` or `YYYY-MM`; an `end` is the same or `present`. Code today accepts any text, so another value is this command's own `NOT STATED`. `start` and `setup` write one as `record/roles.txt` in the record folder ([storage.md](storage.md) section 2). (signed 2026-12-22)

## 2. By role (signed 2026-12-22)

With no `--form`: for each job a heading `<title>, <employer>, <start> - <end>`, then its approved sentences as bullets, in claims-list order. A sentence whose facts name two jobs appears under both. A withdrawn approval does not count. Sentences with no job are not written. Last line on standard output: `jobs N, sentences N, unlinked N`.

## 3. Form rows (signed 2026-12-22)

With `--form`: for each job, one line per form box, then a blank line: `employer:`, `title:`, `start:`, `end:`, and `city:` when the cell is filled. **This spec adds `city` to the jobs table as an optional column**; [storage.md](storage.md) section 4, which lists the columns, gains it. No description. `STYLE` is `MM/YYYY` (default), `MMYYYY` or `Mon YYYY`. An `end` of `present` is written `present`. A date with no month is written `MISSING MONTH (<year>)`; a blank date `NOT STATED`. The tool never invents a month.

A blank `employer` or `title` cell is written `NOT STATED` where it would stand, in section 2's heading and in these boxes, and makes the exit `1`. (signed 2026-12-22)

Exit, sections 2 and 3: `0` written; `1` written, with at least one `MISSING MONTH` or `NOT STATED`; `2` cannot run, or (section 2 only) no approved sentence is linked to any job.

## 4. Known answers (signed 2026-12-22)

Jobs: `J1` Pellmoor Kettle Company, Stock Clerk, `2021-03` to `2025-05`; `J2` Quillmark Foods, Inventory Analyst, `2025-06` to `present`.

| Case | Input | Expected |
|---|---|---|
| form, year only | J1 `start` is `2021` | `start: MISSING MONTH (2021)`, exit 1 |

## 5. Check a pasted page (signed 2026-12-22)

`track-record roles DECLARATION --check PASTE.txt`

With `--check`: `PASTE.txt` is the work-history part of the text the person copied from a form's review page, not the whole page. The form's layout is not parsed. `--check` takes none of `--out`, `--form` and `--dates`, and writes no file. (signed 2026-12-22)

- An **entry** starts at a line that is a job's title, alone or after a `label:`, case ignored, except on an **employer-first** page. A page is employer first when one of the three lines above its first title line names a job's employer. On such a page an entry starts at the nearest of the three lines above its title line that names a job's employer, and at the title line when none does, and never at or above the title line before it. An entry runs to the line before the next entry's start. (signed 2026-12-22)
- An entry **belongs** to a job when it holds that title and one of the employer's names (`employer`, or `names`). (signed 2026-12-22)
- A date is read in any of the three styles of section 3, or as `YYYY-MM`. The month of `Mon YYYY` may be written in full (`March 2021`); `Sept` is not read. (signed 2026-12-22)
- `present` is read, case ignored, when it is the last word of a line and it starts the line or follows a colon, a hyphen or dash, a four-digit year, `to`, `until` or `through`. (signed 2026-12-22)

| Finding (signed 2026-12-22) | Meaning |
|---|---|
| `MISSING <job>` | no entry belongs to the job |
| `TWICE <job>: <n> entries` | more than one does |
| `DATE <job> line <n>: start` or `end` | its entry does not show it: a date with a month needs that month and year, a date with no month needs that year, and an `end` of `present` needs the word `present` |
| `SWAPPED <job> line <n>` | the entry shows both, and the end comes before the start; not reported when the two cells are the same |
| `UNMATCHED line <n>` | an entry's title is a job's, but no employer of that job is in it |
| `YEAR line <n>: <year>` | a year before the earliest `start` or after this year |
| `LEFTOVER line <n>: <words>` | a line anywhere on the page holds `MISSING MONTH` or `NOT STATED`, in capitals |

For a date with no month, the year inside the other date does not count, and when `start` and `end` are the same year with no month the entry needs that year twice. Jobs that share a title and employer are told apart by their dates. Findings and the summary hold job ids, line numbers, years and the words above, never pasted text. Summary line: `jobs N, entries N, findings N`. Exit `0` no finding; `1` findings; `2` cannot run, or no entry found at all (`DEAD`). (signed 2026-12-22)

## 6. What the check does not see (signed 2026-12-22)

- An extra entry whose title matches no job. (signed 2026-12-22)
- A form that puts other words on the title line: the job is reported `MISSING`. (signed 2026-12-22)
- Which box a date came from: a date, a year or a closing `present` from another line of the same entry can satisfy `DATE`, or hide a swap. (signed 2026-12-22)
- A current job that the page words another way, such as `Current`: it is reported as a `DATE` end. A page that shows the end above the start is reported `SWAPPED`. (signed 2026-12-22)
- The last entry on the page runs to the end of the text, so a date or `present` below it (a school, for example) can satisfy `DATE` for that job or hide a wrong one. (signed 2026-12-22)
- `YEAR` reads every line, so any year before the earliest `start`, such as a school year, is reported even on a correct page. (signed 2026-12-22)
- `Sept` is not read, so a correct date whose month is written that way is reported. (signed 2026-12-22)
- A month the page shows for a date that has none in the table: any month passes. (signed 2026-12-22)
- A blank date, or a cell that is not a date: nothing is checked for it. (signed 2026-12-22)
- `city` and the sentences under a job are not compared. The size of the file is not compared. (signed 2026-12-22)
- A page that puts the title first but names an employer in the three lines above its first title is read as employer first. (signed 2026-12-22)

## 7. Known answers of the check (signed 2026-12-22)

Jobs as in section 4, with J1 `2021-03` to `2025-05` and J2 `2025-06` to `present` unless the case says otherwise.

| Case (signed 2026-12-22) | Paste | Expected |
|---|---|---|
| clean | both entries, `MM/YYYY` | exit 0; entries 2 |
| school year | both entries, then a school line with `2015` | `YEAR`, exit 1 |
| dropped | J1's entry removed | `MISSING J1`, exit 1 |
| doubled | J2's entry twice | `TWICE J2: 2 entries`, exit 1 |
| bad year | J1's start written `01/1900` | `DATE J1 ...: start`, `YEAR`, exit 1 |
| wrong employer | J1's title over Quillmark | `UNMATCHED`, `MISSING J1`, exit 1 |
| wrong file | a shopping list | `DEAD`, exit 2 |
| form given back | the `--form` output of the two jobs | exit 0; entries 2 |
| form, wrong start | the same, J1's start changed to `01/1900` | `DATE J1 ...: start`, `YEAR`, exit 1 |
| one employer | two jobs with one employer and different titles, employer first, the second's end changed | only the second is reported, exit 1 |
| current job ended | J2's `present` written `08/2026` | `DATE J2 ...: end`, exit 1 |
| swapped | J1 written `05/2025 to 03/2021` | `SWAPPED J1`, exit 1 |
| full month | `March 2021 to May 2025`, `June 2025` | exit 0 |
| year only, right | J1 is `2021` to `2023`, and so is the page | exit 0 |
| year only, wrong | the same, the page starts `2022` | `DATE J1 ...: start`, exit 1 |
| placeholder left | J1 is `2021` to `2023`, the page has `MISSING MONTH (2021)` | `LEFTOVER`, exit 1 |

## 8. Revision 4: `--title-first` (signed 2026-12-23)

`track-record roles DECLARATION --check PASTE.txt [--title-first]`

This adds to sections 5 to 7. With `--title-first`, each entry starts at its title line, whether or not a line above the first title line names an employer, and this governs where section 5's first bullet and section 6's last bullet say otherwise. Nothing else in the check changes, and no printed line suggests the option. Without it, the check reads as sections 5 and 6 say. `--title-first` without `--check` is a usage error, exit `2`.

What the option does not see, added to section 6. The option is for a page that puts each job title first; the tool does not tell which kind a page is.

- A title-first entry runs to the next title line, so an employer's name, a date or `present` in its further lines can answer for one that is wrong or missing. A wrong page that is reported without the option can then report nothing and exit 0, a title-first page included.
- On a page that puts the employer above the title, an entry read this way takes in the next job's employer line, when there is one, and leaves out its own. A correct page can be reported, and a wrong page can report nothing and exit 0, for example with a wrong employer, a missing employer line, a wrong title, or dates swapped between two jobs of the same title.

Known answers, added to section 7 (its jobs). "Head" is `Work history: Quillmark Foods`.

| Case | Paste | Expected |
|---|---|---|
| title first under a heading | head, then for each job title, employer, dates | with: exit 0, entries 2; without: `MISSING J1`, `UNMATCHED line 2`, exit 1 |
| the same, wrong next date | J2 starting `07/2025` | with: `DATE J2 line 5: start`, exit 1 |
| what is lost: a wrong employer | head, `Stock Clerk`, `Acme Orchard`, `03/2021 to 05/2025`, `Pellmoor Kettle Company counter`, `Inventory Analyst`, `Quillmark Foods`, `06/2025 to present`, `Quillmark Foods counter` | with: exit 0; without: `MISSING J1`, `UNMATCHED line 2`, exit 1 |
| employer first given the option | for each job employer, title, dates | with: `MISSING J2`, `MISSING J1`, two `UNMATCHED`, exit 1; without: exit 0 |
