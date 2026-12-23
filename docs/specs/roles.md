# Role facts for application forms: behaviour spec

Status: signed by the owner on 2026-12-22 (sha256 4015317f300cdd25316be5b8db3d9d22c7cad2f3fc020bd3a32e2011732c4dbe, of the file as it then read marked draft; the status words changed after are not in it). Every example is invented.

Revision: 1.

## 1. Command (signed 2026-12-22)

`track-record roles DECLARATION --out FILE [--form [--dates STYLE]]`

The declaration is the one `claims --placement` takes ([claims-placement.md](claims-placement.md) section 2): `label`, `claims`, `facts`, `jobs`; its optional `neutral-headings` is accepted and not used. The command reads only, except for the one new file `--out` names, which must not exist. Jobs are listed newest `start` first (a sort this command adds; placement keeps table order). `names` is optional, as in placement. A `start` is `YYYY` or `YYYY-MM`; an `end` is the same or `present`. Code today accepts any text, so another value is this command's own `NOT STATED`.

## 2. By role (signed 2026-12-22)

With no `--form`: for each job a heading `<title>, <employer>, <start> - <end>`, then its approved sentences as bullets, in claims-list order. A sentence whose facts name two jobs appears under both. A withdrawn approval does not count. Sentences with no job are not written. Last line on standard output: `jobs N, sentences N, unlinked N`.

## 3. Form rows (signed 2026-12-22)

With `--form`: for each job, one line per form box, then a blank line: `employer:`, `title:`, `start:`, `end:`, and `city:` when the cell is filled. **This spec adds `city` to the jobs table as an optional column**; [storage.md](storage.md) section 4, which lists the columns, gains it. No description. `STYLE` is `MM/YYYY` (default), `MMYYYY` or `Mon YYYY`. An `end` of `present` is written `present`. A date with no month is written `MISSING MONTH (<year>)`; a blank date `NOT STATED`. The tool never invents a month.

Exit, sections 2 and 3: `0` written; `1` written, with at least one `MISSING MONTH` or `NOT STATED`; `2` cannot run, or (section 2 only) no approved sentence is linked to any job.

## 4. Known answers (signed 2026-12-22)

Jobs: `J1` Pellmoor Kettle Company, Stock Clerk, `2021-03` to `2025-05`; `J2` Quillmark Foods, Inventory Analyst, `2025-06` to `present`.

| Case | Input | Expected |
|---|---|---|
| form, year only | J1 `start` is `2021` | `start: MISSING MONTH (2021)`, exit 1 |
