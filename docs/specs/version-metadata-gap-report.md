# What a version records: gap report

Status: report, not a spec. Written on 2026-12-17 from the code on `main` at commit 27a087d. It changes no behaviour. The one change it proposes is in [storage.md](storage.md) section 3, marked "proposed, unsigned"; the owner has not signed it.

Every example is invented: the author is Ada Quill and the employer Acme Widgets.

## 1. What was read

Only these files: docs/specs/storage.md (sections 2 and 3), docs/specs/drafts.md (sections 3.1, 3.2 and 4, rules 2, 3 and 7, and revision 3's why entry), docs/specs/cli.md, docs/decisions/2026-11-14-every-date-a-change-writes-is-the-utc-day.md, src/career_track_record/application.py, storage.py, drafts_journey.py, cli.py, tests/test_storage.py, tests/test_cli.py, docs/guides/start.md and docs/guides/drafts.md, with AGENTS.md and CONTRIBUTING.md for the repository's rules. Line numbers are those of commit 27a087d. `src/career_track_record/__init__.py` was also opened to see the version string that cli.py line 16 imports; nothing below rests on it.

## 2. Where a version is written

- `start` writes résumé `v1` through `storage.add_version` (application.py lines 605 to 607).
- `version` writes the next version of the résumé or the letter through the same function (application.py line 1011).
- `take-back` writes the edited copy as the next version through the same function (application.py lines 1438 to 1439).
- `finish` writes no version. It reads the latest or the chosen version (application.py line 1328), makes the version id (application.py line 1356), and writes it into the PDF it makes (application.py line 1304), then reads it back (application.py line 1389).

So for `start`, `version` and `take-back` the answer for each field is the same: what `storage._add_version` writes into the versions file (storage.py lines 394 to 416). The only key lines it writes are `parent:`, `date:`, `change:`, `sha256:` and `text:` (storage.py lines 412 to 414), the version section of the signed drafts spec (drafts.md lines 61 to 71).

drafts_journey.py records nothing: it reads the versions file and writes a page (drafts_journey.py lines 232 to 237 show the date and the parent it reads).

## 3. Field by field

| Field | `start` (v1), `version`, `take-back` | `finish` |
| --- | --- | --- |
| Version id | Recorded as `vN` in the header `## vN` (storage.py lines 409 and 412). The longer id of storage.md line 59 is not written here. | Recorded: the id `<application folder>/<document>/<vN>/<12 hex digits>` (storage.py lines 419 to 424) is passed to `pdf_write.render` as `version_id` (application.py line 1304; build.py lines 268 to 269) and read back as `CTRVersionId` (application.py line 1389). `pdf_write.render` writes it twice in the PDF's document information, as `/Subject` and as `/CTRVersionId` (pdf_write.py lines 246 to 247), so storage.md line 59 holds. Nothing outside the PDF records it. |
| Parent version id | Recorded in `parent:`: always the latest version, or `none` for the first (storage.py lines 410 and 412). `start` always writes v1 with `none`, since its application folder is new (application.py lines 578 to 579). | Not recorded. The PDF and the files in `final/` do not name the parent. |
| Document kind | Not a field. It is known only from the file the version is in, `resume.md` or `letter.md` (application.py lines 605, 1011 and 1438). | Recorded in the version id's second part (storage.py line 423) and in the file name, `Resume` or `Letter` (application.py lines 1274 to 1275). |
| UTC day it was written | A day is recorded in `date:` (storage.py line 413), but it is the computer's local day, not the UTC day: `storage.today()` is `datetime.date.today()` (storage.py lines 313 to 314). No test pins it: the one test that sets the day patches `storage.today` (tests/test_storage.py line 843). | Not recorded. `finish` writes no date into `final/` or the PDF in application.py. |
| sha256 of its text | Recorded in full in `sha256:` (storage.py lines 411 and 413), over the bytes of drafts.md section 3.2 (drafts.md line 114); checked on every read (storage.py lines 349 to 351, rule 7). A version written by hand may leave it out (drafts.md line 73), and storage.py reads it as it stands (storage.py lines 331 to 332). | Only the first 12 hex digits, inside the version id (storage.py line 422). |
| sha256 of the PDF `finish` makes | Not applicable: these commands make no PDF. | Not recorded. The PDF's bytes are checked (application.py lines 1382 to 1408) but their hash is not kept anywhere. |
| Path of that PDF | Not applicable. | Not recorded. The name follows a fixed rule (application.py lines 1273 to 1277), and only the file name is printed (application.py line 1366); no file links the version to its PDF. |
| Posting it was written against | Not a field. The version sits in one application folder, which holds one `posting.md`, written once by `start` (application.py lines 583 to 585) with the original file's name on its `Source file:` line (application.py lines 580 to 582). | Recorded by place only: the version id starts with the application folder's name (storage.py line 423). |
| Tool name and version | Not recorded: no key line names the tool (storage.py lines 412 to 414). The tool knows its version (cli.py line 16, printed at line 64). | Name recorded, version not. `pdf_write.render` writes a fixed `/Creator (career-track-record)` and `/Producer` set to `PRODUCER`, which is `career-track-record pdf_write 1` (pdf_write.py lines 17 and 248 to 249). That names the tool and a PDF format number, not the release: pdf_write.py imports only `json`, `os` and `zlib` (lines 13 to 15), not `__version__`, and `build.render_pdf` passes no version (build.py lines 263 to 269). |

## 4. Items not determined

1. Tool name and version in the PDF `finish` makes. Settled in round 3 (2026-12-17, pdf_write.py read on the owner's word): the tool name is recorded and its version is not. `pdf_write.render` (pdf_write.py line 218) writes `/Creator (career-track-record)` and `/Producer (career-track-record pdf_write 1)`, the second from the constant `PRODUCER` (pdf_write.py lines 17 and 248 to 249). The `1` there is the module's own format number, which lets `pdf_read` know it may read the file back (pdf_write.py lines 9 to 11), not the release that `--version` prints. The module never imports `__version__` (pdf_write.py lines 13 to 15) and build.py passes none (build.py lines 263 to 271). So the proposed `tool` column is still needed for a PDF, and the proposed text is unchanged.
2. Whether the PDF's `Subject` holds the version id, as storage.md line 59 says. Settled in round 3: it does. `pdf_write.render` writes the `version_id` it is given as both `/Subject` and `/CTRVersionId` (pdf_write.py lines 246 to 247), the id that build.py passes (build.py line 269) and that `finish` reads back as `CTRVersionId` (application.py line 1389). The proposed text is unchanged.
3. Whether the UTC day decision covers a date in a record folder. Its rule names a provenance row, a CHANGELOG release heading, a decision record's date and a spec's `Date:` line (the decision, lines 7 to 9). It does not name a version's `date:` line, so this report does not call the local day a breach of it; the owner decides.

## 5. What the proposal leaves alone, and why

- **No new key in the versions file.** The signed drafts spec fixes the key lines of a version (drafts.md lines 61 to 71 and 102), and rule 1 reports any other key as `unknown key` (drafts.md line 142; decision 10 at line 222). Adding a key there would change signed behaviour, so the missing fields go in a CSV beside it, which the drafts spec does not read.
- **The `date:` line is not changed to the UTC day.** Rule 5 refuses a date earlier than the section before it (drafts.md line 152). A file that holds local days and then a UTC day could break that rule near midnight, so only the new table carries the UTC day.
- **No send mark, outcome, tracker or dashboard; no new command.** A `finish` row says a PDF was made, not that it was sent.

## 6. The proposal

The text is in [storage.md](storage.md) section 3, as its last bullet, marked "proposed, unsigned". It adds `versions.csv` to each application folder: one row per version added by `start`, `version` or `take-back`, and one row per PDF `finish` makes, with named columns, under section 4's table rules, rows only added and never changed. For example, Ada Quill's first résumé for Acme Widgets would get a row whose `version` is `2026-12-17-acme-widgets-buyer/resume/v1/<12 hex digits>`, `parent` `none`, and `tool` `track-record 0.33.1`.
