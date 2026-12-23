# Is each approved sentence under the right job: behaviour spec

Status: signed by the owner, 2026-12-22 (sha256 179526a269a1f9c7b7dd67ec923b936f4ed884d04cf5419c8f4f850f328dde8f, taken with this line reading `Status: draft, not signed.`). Revision 2 signed by the owner, 2026-12-22 (sha256 5fa4fdc774ea31fa5246b508e2bec506dadc429ca72aa6359aab1b7a63735a11, of the file as it then read marked draft; the status words changed after are not in it).

Revision: 2. `start` and `setup` write a declaration (section 2) (signed 2026-12-22). Revision 1.

This is the public copy of the maintainer's spec, with the command form `claims --placement`. The owner signed it on 2026-12-22; the Status line has the hash.

The command is `track-record claims --placement DECLARATION RESUME.md`. Every example is invented.

## 1. Command

`track-record claims --placement DECLARATION RESUME.md` reads only and writes nothing.

It is this command only when `--placement` is the first argument after `claims`, followed by exactly two file names. Anything else about `claims` stays as [claims.md](claims.md) has it: `--placement` elsewhere is an unknown option, and `-h` or `--help` alongside anything prints the claims summary, byte for byte.

## 2. Inputs

The declaration has the syntax of the `gather evidence` declaration. It takes the scalar keys `label`, `claims`, `facts` and `jobs`, all required, and the list key `neutral-headings`, optional. Table paths are relative to the declaration's folder. `start` and `setup` write such a declaration as `record/roles.txt` in the record folder, with no `neutral-headings` ([storage.md](storage.md) section 2). (signed 2026-12-22)

| Table | Columns |
|---|---|
| `claims` | a claims list such as `record/claims.csv`, with `id` and `facts`. A `facts` cell holds fact ids separated by commas or spaces. `approve` leaves it blank for the person to fill. |
| `facts` | `id`, `job` |
| `jobs` | `id`, `employer`, `title`, `start`, `end`, `note`, and an optional `names`: what the résumé may call that job, separated by `;`. Where `names` is absent or blank, the `employer` cell is the name. |

Only approved entries count, and a withdrawn approval does not count.

`neutral-headings` names headings that name no job, such as `Summary`, `Skills`, `Education` and a plain `Experience`. Each is matched against the whole heading text, case ignored.

## 3. Where a job starts and ends

- A Markdown heading, or a bold-only line, that holds one of a job's names (whole words, case ignored) starts that job.
- A line that is not a bullet and holds a job's name together with a year or a year range starts that job, for example `Inventory Analyst, Quillmark Foods, 2025 - 2026`. A sentence that names an employer with no year starts nothing.
- The job runs until the next job start, or the next heading of the same or a higher level. A job started by a plain or bold line sits inside the enclosing heading: a heading of that heading's level or higher ends it, a deeper one does not.
- Two roles at one employer: when the name on the line belongs to more than one job, the title or the years on that line pick the job. If they cannot pick one, the line starts a shared stretch for all of those jobs, or, when the title fits more than one of them but not all, for the jobs the title fits.
- Under an employer heading shared by two roles, a line that is not a bullet and holds one role's title and a year also starts that role, even without the employer name.

## 4. Which job a sentence belongs to

The jobs of the facts it cites. With facts from two jobs, either is right. Approved sentences are found as `claims` finds them, wrapped lines included, except as section 8, reading 16 says. A sentence under a job is never counted neutral, even when the job sits inside a neutral heading such as `Experience`.

| Finding | Meaning | Effect |
|---|---|---|
| MISPLACED | under a job that is not one of its jobs | fault |
| UNPLACED | no job (blank `facts`, or its facts have a blank `job`) and it sits under a job | fault |
| SHARED | in a shared stretch and belonging to one of those jobs (a sentence belonging to none of them is MISPLACED) | passes, counted |
| neutral | under a neutral heading and under no job, linked or not | counted |
| unlinked | no job, under no job and no neutral heading | counted |
| unmapped | a sentence with a job, under no job and no neutral heading (before the first heading counts too) | DEAD |

Each place a sentence appears is counted, in exactly one category.

## 5. Output

One line per fault, then the summary line. No sentence and no résumé text is ever printed, in output or errors. File names and ids are escaped as `claims` escapes them. The row number is used where the list has no `id` column or the cell is blank.

```text
MISPLACED  <file>:<line>: claim <id>: under <job ids>, belongs to <job ids>
UNPLACED  <file>:<line>: claim <id>: under <job ids>, no job
found N, under a job N, misplaced N, unplaced N, shared N, neutral N, unlinked N, other lines N
```

`found` is the sum of the six categories. `under a job` counts sentences correctly placed and not shared. `other lines` counts the lines inside a job stretch that are not approved sentences; blank lines, headings and job lines are not counted. When it is not 0 the line `run claims on this file for the other lines` is added. It does not change the exit code.

## 6. Exit codes

- `0`: no MISPLACED and no UNPLACED.
- `1`: at least one of them.
- `2`, never a pass, wins over any finding:
  - the command cannot run (bad arguments, an unreadable or unusable file or table): `cannot run: <reason>` on standard error;
  - a fact id in `facts` that the facts table lacks, or a fact whose `job` is not in the jobs table;
  - an unmapped sentence, or no sentence with a job found under any job or shared stretch, so a list with every `facts` cell blank cannot pass. These two print a line starting `DEAD  ` with the reason, on standard output.

## 7. Known answers

Jobs:

| id | employer | title | start | end | names |
|---|---|---|---|---|---|
| J1 | Pellmoor Kettle Company | Stock Clerk | 2021 | 2025 | `Pellmoor Kettle Company; Pellmoor` |
| J2 | Quillmark Foods | Inventory Analyst | 2025 | 2026 | (blank) |
| J3 | Pellmoor Kettle Company | Junior Buyer | 2019 | 2021 | `Pellmoor Kettle Company; Pellmoor` |

Facts: F1 is job J1, F2 job J2, F4 job J3.

Claims, all approved: c1 "Wrote the reorder list the buyers used" (F1); c2 "Counted the stock at two sites every week" (F2); c3 "Trained three new clerks" (blank); c4 "Placed the weekly order for sheet steel" (F4).

`neutral-headings`: Summary, Skills, Education, Experience.

The clean résumé is `## Experience`, the line `Stock Clerk, Pellmoor Kettle Company, 2021 - 2025`, a bullet with c1, the line `Inventory Analyst, Quillmark Foods, 2025 - 2026`, a bullet with c2, with a blank line between each two. Each case is the clean résumé with one change.

| Case | Change | Expected |
|---|---|---|
| clean | none | exit 0; found 2, under a job 2, other lines 0 |
| swapped | c2 moved under the Pellmoor line | MISPLACED c2, exit 1 |
| no fact | c3 added as a bullet under Quillmark | UNPLACED c3, exit 1; found 3, under a job 2, unplaced 1 |
| no fact, neutral | `## Summary` holding c3 added | exit 0; found 3, neutral 1 |
| unmapped | c1 moved under `## Highlights` after all jobs | DEAD, exit 2 |
| neutral | c1 moved under `## Summary` | exit 0, neutral 1 |
| blank | every `facts` cell empty | DEAD, exit 2 |
| extra line | a bullet "Kept the loading bay tidy" (not in the list) under Quillmark | exit 0; other lines 1; says to run claims |
| two roles | the line `Junior Buyer, Pellmoor Kettle Company, 2019 - 2021` and a bullet with c4 added at the end | exit 0; found 3, under a job 3 |
| wrong role | c4 added under the Stock Clerk line | MISPLACED c4, exit 1 |
| shared | the Stock Clerk line replaced by `Pellmoor Kettle Company, 2019 - 2025`, with bullets c1 and c4 | exit 0; found 3, under a job 1, shared 2 |

Also: the clean case with one bullet wrapped over two lines still finds it; an unknown fact id exits 2; no output of any case holds a claim sentence; `claims --placement x y --help` prints the same bytes as `claims --help`; `claims --list L --control T --placement` still says unknown option.

## 8. Build readings

Choices the build made where the signed text did not settle a point.

1. Neither of the two file names may start with `-`. Otherwise the line is read as any other `claims` line.
2. The claims list must be a `.csv` table. A list without a `facts` column reads as every cell blank.
3. A `.pdf` résumé cannot run: its text holds no headings to bound a job.
4. The jobs table needs `id`, `employer`, `title`, `start` and `end`; `note` is not read. A ragged row, an empty id or a repeated id in the facts or jobs table cannot run.
5. A fact with a job the jobs table lacks cannot run, cited or not. A fact id the facts table lacks is looked for in every approved entry, in the résumé or not, and the line names the claim and not the unknown id, since a mistyped cell could hold a sentence.
6. A Markdown heading includes an underlined one (`===` or `---`) that follows a blank line. A bold-only line is not a heading for `neutral-headings`, and it ends no job unless it starts one.
7. "Under a neutral heading" means the nearest heading above. A subsection of a neutral heading is neutral only when it is listed too.
8. A job whose name is found only inside another job's longer name is not counted, and titles are treated the same way.
9. The title is tried before the years. The years pick a job when every year on the line falls within that job's `start` to `end`, and only one job fits. A blank or wordy `end` is open.
10. A role line counts under any employer line or heading whose name belongs to two or more jobs, also when a title on it picked one. The employer holds until another employer starts or a heading of its level or higher. A heading that ends a role but not the employer returns to the shared stretch.
11. A job started by a line that no heading encloses ends at any heading.
12. A line that continues an approved sentence, and an indented line that continues a bullet, is never a job line.
13. A sentence is placed at the line it starts on. A heading or job line that is itself an approved entry is counted like any sentence, so under a job it needs facts.
14. A line is an "other line" when any letter or digit on it lies outside the approved sentences.
15. The summary comes before the DEAD lines, both DEAD lines print when both apply, and an unmapped sentence is not in `found`. The row number counts the list's rows after the header. Job ids are in jobs table order, separated by a comma and a space.
16. Stricter than the signed words: a heading or a job line also ends the sentence before it and starts a new one after it, with or without a blank line. Sentences are matched on the whole text, then again on the text cut at these lines, and the second match only adds places. So a sentence can be found here that `claims` reports as unlisted together with the line beside it.

## 9. Limits

- A sentence that `claims` would not accept is not found, so it is not checked for its job, except where only a heading or a job line stands in the way (section 8, reading 16). Any other line with no blank line or bullet mark to set it apart can still join a sentence that has no final full stop, for example a bold-only subheading that names no job, a job line the command does not recognise, or a job line indented under a bullet. In a job stretch the hidden sentence shows as an other line, and the run can still exit 0.
- A job line the command does not recognise, such as a misspelled employer, starts nothing. Before the first recognised job under a neutral `Experience`, its sentences count as neutral and do not fail the run.
- The command does not say a fact is true, or that a fact supports the sentence that cites it.
- A job line or heading that names two different employers is read as shared between them, unless a title or the years on the line pick one job. When it is shared, an approved sentence from either one passes under it and is counted as shared. For example, under the line `Quillmark Foods work at Pellmoor Kettle Company, 2021`, a sentence of a Quillmark Foods job and a sentence of a Pellmoor Kettle Company job both pass.
