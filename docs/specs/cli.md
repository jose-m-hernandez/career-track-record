# Command line: behaviour spec

Status: accepted; signed by the owner on 2026-12-22 (sha256 85466b89a2ceac4a8fac982c95d28954b45f21a927751b5f9207f1a74812ead7, of the file as it then read; the status words changed after are not in it). Signed by the owner on 2026-12-22 (sha256 880ba2505ecbd359c742c20e43a5198315be13c2f8f16f3930a79129c874dad4, of the file as it then read; the status words changed after are not in it). Revision 29 signed by the owner on 2026-12-22 (sha256 906164252a1dbb1599e9314496e8ad1e5001dbbe207116d21844abe3ba801316, of the file as it then read marked draft; the status words changed after are not in it). Revision 30 signed by the owner on 2026-12-22 (sha256 8076ed1abe2661ed0fca32ea68400a47fc478b5e8f2a4ace0956ca31a873abbd, of the file as it then read marked draft; the status words changed after are not in it). Revision 31 signed by the owner on 2026-12-22 (sha256 3536eda3d1798b0f80c5b1e7fdd38adfd7c34c6aab09a027fc0ca3331a3f0371, of the file as it then read marked draft; the status words changed after are not in it). Revision 34 signed by the owner on 2026-12-23 (sha256 f318aa627670b647442873fda7583c04767361b167c36a982bf64f8e50744935, of the file as it then read marked draft; the status words changed after are not in it). Revision 35 signed by the owner on 2026-12-24 (sha256 207cefcbc05561e603dfd71e2df914f8663ec0887470ddd3dd6b9c0cbcfaa745, of the file as it then read marked draft; the status words changed after are not in it). Revision 36 signed by the owner on 2026-12-24 (sha256 5e28245440c70758d547204140b43ebe887b5e96de12ecb552f8ff9ed074bfe7 and a0c439013d96d87e8cdf0e1616fef0b7bacef645896b50ac2de4ca6ed7ba0f33, of the two drafts of the wording as he signed them, which are not in this repository).
Date: 2026-12-15.
Revision: 37. Revision 37 added `<cli> gather add` and the fixed help text it shares with `gather` (sections 2, 4 and 5) (signed 2026-12-25). Revision 36. Says that `change-page` takes `--left-out-reasons FILE` and that `answers form` accepts `-h` and `--help` (the section at the end; signed 2026-12-24). Revision 35. Says that `approve` also writes a trail row when the proposals file is in an application folder (the section at the end; signed 2026-12-24). Revision 34. Says what `claims` checks of a statement (the section at the end; signed 2026-12-23). Revision 33. Names `drafts after-send` in section 2 (the section at the end; signed 2026-12-22). Revision 32. Says that `parse` and `wrapped-compounds` take `--source` (the section 'Revision 32'). Revision 31. Adds the three-part job line and the `build` options `--title-hash`, `--font`, `--font-bold` and `--bold`, with the font path rules (section 2) and their behaviour (the section 'Revision 31'; signed 2026-12-22). Revision 30. Says how `record` treats `CTR_DEBUG` and lists `roles` as writing role facts and checking a pasted page (the section 'Revision 30'; signed 2026-12-22). Revision 29. Adds `roles`, which runs under roles.md: the list of specs in section 1, a line in section 2, and in section 4 the `-h` list, the help list and its count of thirty-five (signed 2026-12-22). Revision 28. Says that `record --ingest` runs under record-ingest.md (sections 1 and 2), and takes `--added-claims-reviewed` off the `polish compare` line, as keyword-polish-checks.md revision 9 does (signed 2026-12-22). Revision 27. Names the `drafts sends` subcommand in section 2. Revision 26. Added `<cli> note`, `<cli> trail`, `<cli> report`, `<cli> answers` and `<cli> save-posting` (sections 1, 2 and 4), and says that `claims --placement` runs under claims-placement.md (section 2). Revision 25. Names the `drafts journey` subcommand in section 2, and gives the claims list and the approval record by their file names in both layouts. Revision 24. Added `<cli> keyword-count` and `<cli> polish` (sections 1, 2 and 4). Revision 23 says that `<cli> gather authors` writes one notice line to standard error (section 2). Revision 21 added `<cli> try` (sections 1, 2 and 4). Revision 20 added `<cli> build` (sections 1, 2 and 4). Revision 19 added `<cli> packet`, with its fixed help text (sections 1, 2, 4 and 5). Revision 18 added `<cli> gather evidence` and its fixed help text, which it shares with `gather` (sections 2, 4 and 5). Revision 17 added `<cli> gather mine` and the fixed help text it shares with `gather` (sections 2, 4 and 5). Revision 16 added `<cli> change-page` (sections 1, 2, 4 and 5). Revision 15 added `<cli> gather inventory` and `<cli> page-budget`, with their fixed help text (sections 1, 2, 4 and 5). Revision 14 added `<cli> approve` (sections 1, 2, 4 and 5). Revision 13 added `<cli> ready` (sections 1, 2, 4 and 5). Revision 12 added `<cli> absence`, with its fixed help text (sections 1, 2, 4 and 5). Revision 11. Notes that `<cli> claims` takes `--require-local-sources` and lists it in its fixed help text (sections 2 and 5). Revision 10 added `<cli> parse`, with its fixed help text (sections 1, 2, 4 and 5). Revision 9 lists `setup` in the help list and fixes the command count (sections 1, 2, 4 and 5). Revision 8 added `<cli> wrapped-compounds`, with its fixed help text (sections 1, 2, 4 and 5). Revision 7 added `<cli> drafts` and its subcommands `check` and `extract`, with its fixed help text (sections 1, 2, 4 and 5). Revision 6 added `<cli> record`, with its fixed help text (sections 1, 2, 4 and 5). Revision 5 noted that `<cli> claims` takes `--check-sources` and lists it in its fixed help text (sections 2 and 5). Revision 4 added `<cli> panel`, with its fixed help text (sections 2, 4 and 5). Revision 3 added `<cli> claims`.

`<cli>` is the command name until it is settled. This release names it `track-record`.

## 1. Scope

The top-level command, and the help rule every command shares. Each command's own spec governs everything else: keywords (keyword-scan.md), barred (barred.md), tone (tone-and-tells.md), ab (reader-ab.md), approve (approve.md), claims (claims.md), panel (reader-panel.md), packet (packet.md), record (record-check.md, and record-ingest.md for record --ingest), absence (absence.md), drafts (drafts.md), wrapped-compounds (wrapped-compounds.md), parse (parse.md), ready (ready.md), roles (roles.md), keyword-count and polish (keyword-polish-checks.md). `setup` has no spec of its own. `gather` has one separate spec, gather-add.md, for `gather add`; docs/guides/gather.md states the behaviour of the other subcommands. docs/guides/authorship.md describes `authorship`. `page-budget` has none either; it is described in docs/guides/page-budget.md. `change-page` has none either; docs/guides/change-page.md describes it. docs/guides/build.md describes `build`. docs/guides/try.md describes `try`. docs/specs/storage.md (signed 2026-12-22) and docs/guides/start.md describe `start`, `status`, `version`, `finish`, `take-back` and `upgrade`. decision-trail.md governs `note`, `trail` and `report`, and standing-answers.md governs `answers`. docs/specs/save-posting.md (signed 2026-12-22) and docs/guides/save-posting.md describe `save-posting`.

## 2. Running a command

`<cli> keywords`, `<cli> barred`, `<cli> tone`, `<cli> ab`, `<cli> claims`, `<cli> panel`, `<cli> record`, `<cli> absence`, `<cli> drafts`, `<cli> wrapped-compounds`, `<cli> parse` and `<cli> ready` run that command under its own spec. `<cli> claims --placement DECLARATION RESUME.md` runs under claims-placement.md. `<cli> record --ingest DECLARATION PROPOSALS [--add-column] [--yes]` runs under record-ingest.md. `<cli> setup` chooses your record folder; it takes `--folder PATH` or `--show`. `gather` has six subcommands: `<cli> gather inventory DECLARATION` lists the files in the folders the declaration names and writes one new list file, `<cli> gather mine DECLARATION` reads the listed files, says which hold a name, byline, address or domain the declaration declares, and writes nothing, and `<cli> gather evidence DECLARATION` checks the three tables (jobs, sources and facts) the declaration names, writes nothing, and reads no source (docs/guides/gather.md), `<cli> gather add PROPOSALS [--yes]` adds the jobs, sources and facts a proposals file holds once each quote is found in its source, and writes nothing without `--yes` (gather-add.md). `<cli> gather authors DIR [--ext LIST] [--head N] [--group SUBSTR ...] [--list SUBSTR]` tallies authors and dates from file headers (docs/guides/gather-authors.md). Each run that reads the tree also writes one line to standard error, and nothing of it to standard output: `Note: these names were typed by other people into file headers. Read the output before you share it.` The line is written when the tree has no author headers too (exit `2`); a run refused before it reads the tree (`cannot run`) does not write it. `<cli> gather fleet SNAPSHOT --prefix PREFIX [--exclude-repo NAME ...] [--snapshot-date YYYY-MM-DD] [--list]` counts distinct repositories declaring packages with the given prefix (docs/guides/gather-fleet.md). `ab` has four subcommands: `<cli> ab check PLAN --name TEXT [--name TEXT]... [--control-name TEXT] [--live]`, `<cli> ab freeze PLAN`, `<cli> ab run PLAN [--live]` and `<cli> ab score PLAN`. `panel` has the same four: `<cli> panel check PLAN --name TEXT [--name TEXT]... [--control-name TEXT] [--live]`, `<cli> panel freeze PLAN`, `<cli> panel run PLAN [--live]` and `<cli> panel score PLAN`. `packet` has three: `<cli> packet freeze PLAN`, `<cli> packet run PLAN [--live]` and `<cli> packet score PLAN`; it has no `check`, and `--live` belongs to `run` (packet.md). `claims` takes `--check-sources`, which also checks each quote in the claims list against the source its entry cites, and `--require-local-sources`, which runs that check and also fails an approved quote it could not check and an approved entry with no source (claims.md). `drafts` has five subcommands: `<cli> drafts check FILE [--earlier COPY]`, `<cli> drafts extract FILE ID --out OUT [--earlier COPY]`, `<cli> drafts journey FILE --out PAGE [--earlier COPY]`, which writes one page that shows each change and why it was made (drafts.md), `<cli> drafts sends [APP ...]`, which says for each send section whether the PDF on disk still matches the row `finish` added, and writes nothing (drafts-sends.md), and `<cli> drafts after-send APP`, which prints what to record after a send, and writes nothing (drafts-sends.md). (signed 2026-12-22) `wrapped-compounds` takes `--control TEXT` (repeatable) and one or more PDF files, and reads no configuration (wrapped-compounds.md). `parse` takes `--name TEXT`, `--contact TEXT` (repeatable), `--sections LIST`, `--min-page-chars N` and one or more PDF files, and reads no configuration (parse.md). `absence` takes one DECLARATION file, runs as `<cli> absence DECLARATION`, and reads no configuration (absence.md). `ready` takes one SHEET file and `--control TEXT` (repeatable), runs as `<cli> ready [--control TEXT]... SHEET.md`, and writes nothing (ready.md). `<cli> approve` takes `--proposals FILE`, `--shown H`, `--yes LIST`, `--no LIST` and `--withdraw N`, runs under approve.md, reads `proposals.txt` and the files under the record folder's `sources/` folder, reads the claims list and the approval record, and writes only those two files (approve.md section 1). The claims list and the approval record are `record/claims.csv` and `record/approvals.csv` in a record folder with `layout.txt`, or one that holds `record/claims.csv`, and `claims-list.txt` and `approvals.tsv` at the top of an earlier folder without either (approve.md revision 2, storage.md section 7). `<cli> authorship` takes one or more local Git repositories and either one or more `--email ADDRESS` options or `--list-identities`. `page-budget` takes `--control TEXT` (repeatable), `--max-pages N`, `--max-bullet-lines N`, `--warn-bullet-lines N`, `--mark CHAR` (repeatable) and one or more PDF files, and reads no configuration. `change-page` takes `--list FILE`, `--control TEXT` (repeatable), `--postings DIR`, `--terms FILE`, `--placeholders FILE`, `--out FILE` and one DRAFT file, runs `claims --require-local-sources --require-approval-record` and `keywords report` on the draft, and writes one new page file (docs/guides/change-page.md). `<cli> build SOURCE.md --out FILE.pdf [--max-pages N] [--force] [--title-hash] [--renderer chrome [--stylesheet CSS [--font FONT [--font-bold FONT]] [--bold LIST]]]` builds and checks one PDF as described in docs/guides/build.md. A job line may be written `### Employer | Dates | Title`; with `--stylesheet` the three parts are separate elements and the bars are not printed, and otherwise the line prints as written. With `--stylesheet`, `build` compares the words and punctuation `pdftotext` reads with the page's, ignoring case and bullet marks, and a difference in them or their order exits `1`. `--title-hash` adds the first 8 hex digits of the source file's SHA-256 to the PDF title. A font is read only when its path, with every symbolic link followed, is inside the folder that holds the file the stylesheet path leads to, every symbolic link followed (the stylesheet's own among them), or in a folder below it. Its given name and its target's name end `.ttf`, `.otf`, `.woff` or `.woff2` and hold no credential word; it is a regular file of at most 5 MiB; and its first bytes are those of the kind its name says (a TrueType collection is refused). Anything else exits `2` and writes nothing. `build` reads the font itself and places it in the page as data; the browser is given no path and no network address. The stylesheet still may not contain `url(` or `@import`, and the page's policy adds `font-src data:` only when `--font` is given. `<cli> try RESUME POSTING --out DIR` prepares a redacted and frozen reader run. `--live` checks and runs it (docs/guides/try.md).

- `<cli> keyword-count TABLE --posting FILE --text FILE [--earlier FILE] [--repeat-limit N] [--control TEXT]... [--out FILE]`
- `<cli> polish lock PARENT --claims FILE --facts FILE --control TEXT [--control TEXT]... --out LOCK [--supersedes OLDLOCK --authorized-by TEXT]`
- `<cli> polish compare LOCK PARENT RESULT --claims FILE --facts FILE --decision changed|no-change --tells FILE --control TEXT [--control TEXT]... [--keyword-table TABLE --posting FILE] [--show-text]`

`keyword-count` reads no configuration, and `polish` reads the config only at its default location and refuses when `CTR_CONFIG_DIR` or `XDG_CONFIG_HOME` is set.

`<cli> note`, `<cli> trail` and `<cli> report` run that command under decision-trail.md, `<cli> answers` runs under standing-answers.md, and `<cli> save-posting` runs under save-posting.md. `trail` has two subcommands, `show` and `confirm`; `answers` has one, `check`.

`<cli> roles` runs under roles.md. (This line is signed 2026-12-22.)

## 3. Usage errors

`<cli>` with no command, or with a command it does not know, exits `2`, writes nothing to standard output, and writes a usage message to standard error.

## 4. Help

`-h` and `--help` are accepted at every level: `<cli>`, `<cli> keywords`, each keywords mode, `<cli> barred`, `<cli> tone`, `<cli> ab`, `<cli> approve`, `<cli> claims`, `<cli> panel`, `<cli> packet`, `<cli> record`, `<cli> absence`, `<cli> drafts`, `<cli> wrapped-compounds`, `<cli> parse`, `<cli> ready`, `<cli> gather`, `<cli> gather inventory`, `<cli> gather mine`, `<cli> gather evidence`, `<cli> gather authors`, `<cli> gather fleet`, `<cli> authorship`, `<cli> page-budget`, `<cli> change-page`, `<cli> build`, `<cli> try`, `<cli> keyword-count`, `<cli> polish`, `<cli> polish lock`, `<cli> polish compare`, `<cli> note`, `<cli> trail`, `<cli> trail show`, `<cli> trail confirm`, `<cli> report`, `<cli> answers`, `<cli> answers check`, `<cli> save-posting`, `<cli> roles`, `<cli> setup`, each `drafts` subcommand and each `ab`, `panel` and `packet` subcommand. Help goes to standard output, nothing goes to standard error, and the run exits `0`. Help reads no input file, list or rule file.

`<cli> --help` names the command in its usage line and lists the following commands, thirty-five in all, each with its one-line description:

- keywords: scan saved job postings for terms
- barred: report wording from your own barred list
- tone: flag hype, hedges and filler in your copy
- ab: compare two versions of your copy with test readers
- approve: approve or refuse proposed claims
- claims: fail on sentences your claims list hasn't approved
- panel: read one version blind through named lenses
- packet: read a whole packet of documents through named lenses
- try: prepare and test a résumé against a saved posting
- record: check your record's tables against rules you declare
- absence: show that your listed terms appear nowhere in the files you declare
- drafts: check a file of a document's versions, or extract one
- wrapped-compounds: find hyphenated words split across two lines in a PDF
- parse: check what a text extractor gets from your résumé PDF
- ready: check that each pre-send check is recorded or skipped
- gather: count and list the files in folders you name
- authorship: count commits and lines by Git author address
- page-budget: check a PDF's pages and bullet lengths against limits
- change-page: write one page of a draft's changes, gaps and choices
- build: build and check a PDF from one Markdown source
- start: begin an application from your résumé and a posting
- status: show what is done and what is left for an application
- version: add a version of an application's résumé or letter
- finish: make and check the résumé and letter files to send
- take-back: bring your own edit of a finished file back
- upgrade: move an earlier record folder to the current layout
- keyword-count: check your keyword table against one résumé and one posting
- polish: lock a finished text and check one polish pass against it
- note: add one row to an application's decision trail
- trail: show a decision trail, or confirm someone's exact words
- report: write one HTML page of an application's decision trail
- answers: check your table of standing answers
- save-posting: write the sidecar for a saved posting, so keywords can read it
- roles: write role facts for forms and check a pasted page
- setup: choose your record folder

If help cannot be written (standard output closed, or a write fails), the run stops, exits `2` and writes one line to standard error, `cannot run: cannot write output`, with no traceback. This is the same rule each command's spec states for its own output.

## 5. What this spec does not promise

The exact layout of the help and usage messages from `<cli>` and `<cli> keywords` is not promised. That includes section headings and line wrapping, which come from Python's argument parser and differ between Python versions. Only barred, tone, ab, approve, claims, panel, packet, record, absence, drafts, wrapped-compounds, parse, ready, gather, page-budget and change-page promise fixed help text. `gather`, `gather inventory`, `gather mine`, `gather evidence`, `gather authors` and `gather fleet` write the same text, pinned by the command's tests. Barred, tone, claims, record, absence, drafts, wrapped-compounds and parse state theirs in their own specs; ready's, page-budget's and change-page's are pinned by their tests, and approve's is approve.md section 14. Claims' summary lists `--check-sources` from claims.md revision 2 and `--require-local-sources` from claims.md revision 3. For `ab` and `panel`, the help of the command and of each of its subcommands is fixed text, pinned by the command's tests. For `packet`, the help of the command and of each of its subcommands is fixed text too. For `ab`, `panel` and `packet`, a missing or unknown subcommand, a missing PLAN, an extra argument or an unknown option exits `2` with one `cannot run: ...` line on standard error and nothing on standard output.

## Proposed revision (signed 2026-12-11)

The maintainer signed this section on 2026-12-11: sha256 15458ddda8163bd12351077cb7cc4f236f2c9770148090fe1f79f5223165b938 of this file with the heading reading `## Proposed revision (draft, not signed)` and this paragraph absent.

This draft lists `<cli> approve`, as approve.md (revision 1, draft, not signed) defines it. The `Revision:` line is not edited here; it becomes 14 when the owner signs this section.

- Section 1 gains `approve` in its list of specs: approve (approve.md).
- Section 2 gains a sentence: `<cli> approve` takes `--proposals FILE`, `--shown H`, `--yes LIST`, `--no LIST` and `--withdraw N`, runs under approve.md, reads `proposals.txt` and the files under the record folder's `sources/` folder, reads the claims list and `approvals.tsv`, and writes only the claims list and `approvals.tsv` (approve.md section 1).
- Section 4 lists `approve` among the commands that accept `-h` and `--help`, with the one-line description `approve: approve or refuse proposed claims` in the list of commands. The count of commands in section 4 becomes fourteen.
- Section 5 adds `approve` to the commands that promise fixed help text, whose text is approve.md section 14.

Nothing else in cli.md changes.

## Proposed revision (signed 2026-12-13)

The maintainer signed this section on 2026-12-13: sha256 764827367e816b77ee6318d42926289f67b3525109ab7e709949978cc737472d of this file at commit 7f82153, where the heading reads ## Proposed revision (draft, not signed) and this paragraph is absent.

This draft lists `<cli> change-page`, which docs/guides/change-page.md describes. The body of this file already carries the edits listed here, because the help-list test reads the body; the `Revision:` line is not edited, and becomes 16 when the owner signs this section.

- Section 1 says that `change-page` has no spec of its own and that docs/guides/change-page.md describes it.
- Section 2 gains a sentence: `change-page` takes `--list FILE`, `--control TEXT` (repeatable), `--postings DIR`, `--terms FILE`, `--placeholders FILE`, `--out FILE` and one DRAFT file, runs `claims --require-local-sources --require-approval-record` and `keywords report` on the draft, and writes one new page file.
- Section 4 lists `change-page` among the commands that accept `-h` and `--help`, with the one-line description `change-page: write one page of a draft's changes, gaps and choices` in the list of commands. The count of commands in section 4 becomes seventeen.
- Section 5 adds `change-page` to the commands that promise fixed help text, pinned by its tests.

Nothing else in cli.md changes.

## Revision 19 (not signed)

This lists `<cli> packet`, which docs/specs/packet.md specifies. It was released without a signature, on the maintainer's direction of 2026-12-13.

- Section 1 names packet.md as the spec that governs `packet`.
- Section 2 lists `<cli> packet`, with `freeze`, `run` and `score` and no `check`; `--live` belongs to `run`.
- Section 4 lists `packet` and each `packet` subcommand among what accepts `-h` and `--help`, with the one-line description `packet: read a whole packet of documents through named lenses`. The list in section 4 has eighteen commands, including setup.
- Section 5 adds `packet` to the commands that promise fixed help text.

The packet help describes the standalone `manifest.tsv` and optional series recording.
An actual run creates the manifest. `score` checks it and writes a new numbered result. A round
already recorded in the series adds no duplicate entry. A failed series write keeps the
result and exits 1.

## Revision 22 (signed 2026-12-22)

This section lists `<cli> start`, `<cli> status`, `<cli> version`, `<cli> finish`, `<cli> take-back` and `<cli> upgrade`, which docs/specs/storage.md (signed 2026-12-22) and docs/guides/start.md describe. The body of this file already carries the edits listed here, because the help-list test reads the body; the `Revision:` line is not edited, and the owner signed this section on 2026-12-22 (sha256 85466b89a2ceac4a8fac982c95d28954b45f21a927751b5f9207f1a74812ead7, of the file as it then read; the status words changed after are not in it).

- Section 1 names storage.md and start.md as what describes the six commands.
- Section 4 lists the six among the commands that accept `-h` and `--help`, each with its one-line description. The list in section 4 has twenty-seven commands, including setup.
- Section 5 is unchanged: none of the six promises fixed help text.

Nothing else in cli.md changes.

## Revision 23 (signed by the owner, 2026-12-21)

This records the notice that `<cli> gather authors` has written since 0.35.0 (docs/guides/gather-authors.md). The body of this file already carries the edit listed here; the `Revision:` line names it as Revision 23 and its number stays 24, the later revision.

- Section 2 says that each run of `<cli> gather authors` that reads the tree writes one notice line to standard error, including when the tree has no author headers (exit `2`).

Nothing else in cli.md changes.

## Revision 26 (signed 2026-12-22)

The owner signed the wording of the second and third points below on 2026-12-21, of the first with revision 25 and save-posting.md marked "(draft, not signed)", and of the section 2 placement sentence on 2026-12-22. He signed this file on 2026-12-22 (sha256 85466b89a2ceac4a8fac982c95d28954b45f21a927751b5f9207f1a74812ead7, of the file as it then read; the status words changed after are not in it).

- Section 1 says that decision-trail.md governs `note`, `trail` and `report`, that standing-answers.md governs `answers`, and that docs/specs/save-posting.md (signed 2026-12-22) and docs/guides/save-posting.md describe `save-posting`.
- Section 2 says that `<cli> note`, `<cli> trail` and `<cli> report` run that command under decision-trail.md, that `<cli> answers` runs under standing-answers.md, and that `<cli> save-posting` runs under save-posting.md. `trail` has two subcommands, `show` and `confirm`; `answers` has one, `check`.
- Section 4 lists the five, and `trail show`, `trail confirm` and `answers check`, among what accepts `-h` and `--help`, with the one-line descriptions of item 1. The count of commands in section 4 becomes thirty-four.
- Section 2's first paragraph says that `<cli> claims --placement DECLARATION RESUME.md` runs under claims-placement.md, wording the owner signed on 2026-12-22.

Nothing else in cli.md changes.

## Proposed revision (signed 2026-12-22)

This adds `<cli> roles`, which roles.md (signed 2026-12-22) defines. The body of this file carries the edits listed here, because the help-list test reads the body; the `Revision:` line says so as Revision 29.

- Section 1 gains `roles` in its list of specs: roles (roles.md). (signed 2026-12-22)
- Section 2 gains one line: `<cli> roles` runs under roles.md. (signed 2026-12-22)
- Section 4 lists `roles` among what accepts `-h` and `--help`. (signed 2026-12-22)
- Section 4 lists `roles: write role facts for application forms` in the list of commands. (signed 2026-12-22)
- The count of commands in section 4 becomes thirty-five. (signed 2026-12-22)

Nothing else in cli.md changes.

## Revision 30 (signed 2026-12-22)

- **`record` and `CTR_DEBUG`.** `<cli> record` without `--ingest` never writes a traceback, with or without `CTR_DEBUG`: an unforeseen error in the check is the one line `cannot run: internal error` on standard error, and the run exits `2`. `<cli> record --ingest` gives the same line and status for an unforeseen error in the ingest run, and when `CTR_DEBUG` is `1` it first writes the traceback to standard error. (signed 2026-12-22)
- **The `roles` line.** In section 4 the line `roles: write role facts for application forms` becomes `roles: write role facts for forms and check a pasted page`, because `roles` takes `--check` (roles.md section 5). The body of this file carries the new line, because the help-list test reads the body; the signed section above is left as it was. (signed 2026-12-22)

## Revision 31: what `build` adds (signed 2026-12-22)
- **Page elements and title.** A three-part job line is `### Employer | Dates | Title`: employer and title are not empty and hold no bar, dates take today's forms, and any other line with two bars or more is refused as today. The claim check reads the whole line as written. With `--stylesheet`, the parts are `<span class="employer">`, `<span class="date">` and `<span class="role-title">`, in that order, and the built-in style gives `.role-title` a line of its own unless the stylesheet lays the job line out otherwise; each bullet's `•` is alone in `<span class="mark">`, so `font-size` sets its size and `margin-right` its gap. `--title-hash` makes the PDF title `Name (xxxxxxxx)`, from the bytes of SOURCE.md as stored, with either renderer, and prints `title: Name (xxxxxxxx)`. That line and then the `bold:` lines come before `parse:`, after `PDF written:` and the lines that follow it today.
- **Bold.** `--bold LIST` needs `--stylesheet`. LIST is a regular UTF-8 file of at most 64 KiB (a leading byte order mark is dropped) whose given name and target's name end `.txt` (any case) and hold no credential word. Each line, with surrounding white space removed, is one term; empty lines and lines starting `#` are skipped; a repeated term counts once, at its first line. A term matches only in the text of bullets and paragraphs, with the same case, where no letter or digit stands directly before or after it. Longer terms are taken first, equal lengths in list order; a match that overlaps bold text is passed over. Each match is wrapped in `<b>`, and the text does not change. It prints `bold: N of M terms found`, then for each term bolded nowhere `bold: line L of the list matched nothing`, L being its line in LIST. A miss does not change the exit status, and no term is printed.
- **Font and refusals.** `--font FONT` declares the family `ctr-font` at weight 400, and `--font-bold FONT` adds weight 700. Only rules that name the family use it, for example `body { font-family: ctr-font; }`. The path rules of section 2 apply to both files; a relative FONT is read from the current folder. The first bytes are, for `.ttf`, `00 01 00 00` or `true`; `.otf`, `OTTO`; `.woff`, `wOFF`; `.woff2`, `wOF2`; they fit the ending of the given name and of the target's name. `build` does not check that the browser accepted the font. Each refusal exits `2`, writes nothing, holds no path, and is printed as `cannot run: ` plus one of: `--font needs --stylesheet`, `--font-bold needs --font`, `--bold needs --stylesheet`, `bold list needs a .txt file name`, `bold list name looks like a credential`, `bold list is not a regular file`, `bold list exceeds 64 KiB`, `bold list is not UTF-8`, `bold list holds no terms`, `cannot read bold list (REASON)`, `font needs a .ttf, .otf, .woff or .woff2 file name`, `font name looks like a credential`, `font is outside the stylesheet's folder`, `font is not a regular file`, `font exceeds 5 MiB`, `font file is not the kind its name says`, `cannot read font (REASON)`.
- **Order check.** It runs with `--stylesheet`, and prints after the `parse` and `page-budget` reports and before the claims report. The page's text is every line the page shows, in page order, a three-part job line as employer, dates, title. It and the text of `pdftotext FILE -` are each split at white space, every `•` is removed and empty words dropped, and the words are compared one for one, ignoring case. A word the PDF splits at a line end after a hyphen matches the page's word with or without that hyphen. It prints `order: OK, N words in page order`, or for the first difference `order: FAIL, word N: expected 'A', the PDF has 'B'` (a side that has ended is written `nothing`, unquoted; words are escaped as file names are), which counts as a finding (exit `1`). The `order: FAIL` line shows one word of the page and one of the PDF, each cut to 40 characters. When `pdftotext` is missing or fails it prints `order: cannot run: pdftotext not found` or `order: cannot run: pdftotext failed` and exits `2`; a run without `pdftotext` exits `2` today, because `parse` cannot read a Chrome PDF without it. When no PDF was written it prints `order: skipped (no PDF written)`.
- **Known limits.** A font decides what each letter looks like; every check reads the text, not the look, so use only a font you trust. The `url(` refusal reads the stylesheet as typed; an escaped spelling passes it, and the page policy is what stops a load.

## Revision 32 (signed 2026-12-22): `--source`
§ 2 (line 15; present: "`wrapped-compounds` takes `--control TEXT` (repeatable) and one or more PDF files"): "`wrapped-compounds` takes `--control TEXT` (repeatable), `--source FILE` and one or more PDF files".
§ 2 (line 15; present: "`--min-page-chars N` and one or more PDF files, and reads no configuration (parse.md)."): "`--min-page-chars N`, `--source FILE` and one or more PDF files, and reads no configuration (parse.md)."

## Revision 33 (signed 2026-12-22)

Section 2 named four `drafts` subcommands; it now names five, adding `drafts after-send APP`. The sentence it replaces reads:

> `drafts` has four subcommands: `<cli> drafts check FILE [--earlier COPY]`, `<cli> drafts extract FILE ID --out OUT [--earlier COPY]`, `<cli> drafts journey FILE --out PAGE [--earlier COPY]`, which writes one page that shows each change and why it was made (drafts.md), and `<cli> drafts sends [APP ...]`, which says for each send section whether the PDF on disk still matches the row `finish` added, and writes nothing (drafts-sends.md).

## Revision 34 (signed 2026-12-23)

Nothing above is edited.

### Changed sentences

The place is the file and line at commit 5b95b5a3. No signed sentence is edited in place: each spec keeps its signed text, and the New words of each row are written in the new section of the spec that holds its place (section 5.1), which governs.

| # | Place | New |
|---|---|---|
| L1 | cli.md:15 | "`claims` takes `--check-sources`, which also checks each quote and each statement in the claims list against the file its entry cites, and `--require-local-sources`, which runs that check and also fails an approved quote or statement it could not check and an approved entry with no source and no statement (claims.md)." |

Where this section and the sections above disagree, this section governs.

## Revision 35 (signed 2026-12-24)

Section 2, the `approve` sentence: "and writes only those two files (approve.md section 1)" reads "and writes those two files (approve.md section 1) and, when the proposals file is in an application folder, one row of that folder's trail (approve.md revision 10)".

## Revision 36 (signed 2026-12-24)

`change-page` also takes `--left-out-reasons FILE`. Its one-line description in the command list does not change.

"`answers form` accepts `-h` and `--help`".
