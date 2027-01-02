# Changelog

All notable changes to this project are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project
follows [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.54.1] - 2027-01-02

### Changed

- `try` shows who receives the names and redacted material, what each probe and read sends, and the estimated number of requests. The walk shows the preview before asking permission for a live run.
- When `version` adds a version, it reminds you to record a reason for each changed line. The walk includes that step when saving edits for the journey page.
- `drafts --help` lists `drafts sends` and `drafts after-send`.

### Fixed

- When a role comes before the first section and that section is Experience, `start` moves the heading above the role, keeping its capitals and punctuation.
- `start` writes known Markdown section names at the level `version` accepts, keeping your wording and capitals. For example, `#### work HISTORY:` becomes `## work HISTORY:`. A plain `EXPERIENCE` still becomes `## Experience`.
- `version` prints separate commands to extract the facts for `claims` and the full page for `try`. The application asks approval for a name or section heading only when it holds a figure (a year or year range does not count) or a first-person sentence; read the other headings yourself.
- If a reader's probe folder cannot be deleted, the tool names the folder and preserves the reader's reply or failure reason.
- `start --name` no longer reads a job line with a span of years that opens your résumé, such as `### Stock Lead | 2019 - 2021`, as your contact line.
- `start` reads an email or phone line under your name as your contact line when it is set in a heading style, such as a Word Heading 2. It keeps your capitals and adds no placeholder.
- `start` keeps the minus when formatting or a backslash splits a currency figure, as in `-**$**500`, and before a currency named in several words, such as `-Swiss francs 500`.
- `start` can still drop the minus before a currency name it does not know.
- `trail show` says a folder given as evidence is a folder, not that it was not found.
- `change-page --help` names the approval record a new record folder holds, its guide names the claims list file too, and `change-page` names the approval record it could not read.
- `freeze` records a later word of a reader command as unreadable when a folder in its path cannot be entered, where it recorded nothing, and no longer warns that such a script does not exist.
- `claims --help` says `--list` is required unless your record folder holds a claims list; it no longer names `claims-list.txt`, which a new folder does not have.
- The specs of `claims`, `drafts sends`, `status` and the report page say what the tools already do with grouped figures, a PDF path that is not opened, the shared unfinished-steps rule and an evidence value that is not shown.
- The command-line spec lists `ab check` and `panel check`, and the reader spec says what `freeze` records for a later word of a reader command that is an unreadable file or names no file.
- The `claims` and `approve` specs say that a `##` heading typed with a final colon stays refused when you refused the same words without it.
- The quote check no longer finds `500` in `-1’500`: an apostrophe or an Arabic thousands separator between digits is part of the figure, with or without formatting marks beside it.

## [0.54.0] - 2026-12-31

### Changed

- CI no longer runs on macOS. The suite runs on Linux only, on the same two Python versions, so the tests that run only on macOS no longer run in CI.
- The walk guide shows the requirement map before a draft and asks before a requirement counts as a gap. It reads the employer's application form with the posting, and at the form it runs `track-record answers check` and keeps a copy of what was submitted.
- The `peer-engineer` lens eval answer keys: 16 reasons are reworded in the `tune` and `test` cases, and case `t05` has one new draft bullet, which its key now marks in place of an older bullet that stays in the draft. Those cases' hashes in `tests/lens-evals/cases.tsv` change with them. Two bullets of case x08 are reworded so they hold no flaw.

### Fixed

- The A/B guide says that the model reader cannot start from inside Codex, because its sandbox stops the app-server client, and that these commands run in your own terminal instead.
- When every line is approved, `version` and `take-back` suggest the next command. They include `--no-letter` when history shows only a résumé finish and there is no letter version. A letter file with only whitespace or a byte-order mark counts as blank. `build` explains how to turn on a skipped claims check.
- `version` warns while `requirement-map.md` holds no filled row; it stops nothing.
- When a reader program fails during preflight, `panel run`, `ab run` and `packet run` show an excerpt of its error output only when standard error goes to an interactive terminal. Redirected errors still give the exit status.
- A successful `finish` suggests `track-record report` before any notice of unfinished steps. The walk lists the standing answers check separately from judging each answer and ends with the report.
- For a job line such as `Analyst | Example | 2019 - 2021`, `start` removes the bars. `start`, `version`, `take-back` and `finish` show how to propose the edited line using the original as its quote. They look for such quotes among the first ten lines you need to propose yourself, then give the remaining count and the general form.
- `track-record authorship` counts only the changed lines of a file moved or renamed with at least half its content kept, and its surviving lines stay with whoever wrote them; it used to count the whole file as deleted and added, and to credit every line to whoever moved it.
- `start` no longer writes `## Experience` twice when a role line of your résumé comes before your own `Experience` heading and no other `##` heading is between them.
- `start` keeps the minus on amounts such as `-12%`, `-**12%**`, `-**$12M**`, `-US$12M`, `-€ 12M`, `-,5%`, `-½`, `-USD 12M` and `-Yen 500`. `-Won 15 awards` is a bullet again. Other compact bullets can retain their dash when they look like negative figures.
- `start` can still drop the minus when formatting splits a currency figure, as in `-**$**500`.
- `start` can still drop the minus before a multi-word currency name such as `-Swiss francs 500`.
- A posting line such as `-5 years Python` is listed as written among the things the posting asks for.
- The quote check rejects a missing minus in a space-grouped amount (`500` in `-1 500`) or before a formatted amount (`$**12M**` in `-$**12M**`). It still treats the dash in `2019 -2023` as a join and the one in `10% –20%` as a minus. It no longer groups digits across a line break or joins a year range to the next figure. It can miss a minus before a currency written only in letters.
- The quote check can still accept `500` from an apostrophe-grouped amount such as `-1’500`.
- The application list and `status` check the latest PDF’s version and words, including word boundaries. Renamed PDFs, including `.PDF`, can count without their Markdown. Recognized sync conflicts in `final/` are excluded even when the PDF extensions differ in case. The checklist warns about them. With only a résumé finish recorded and no letter version, the résumé PDF suffices.
- `status` handles damaged PDF metadata. The application list skips version files linked outside the application. The checklist refuses them. `status APP --versions` refuses outside links for either document or `versions.csv` before reading any of the three. The next command no longer requires reading the entire checklist. `finish --no-letter` leaves the letter unread, including when it records the run.
- `finish` publishes a PDF without writing a second copy. On drives without hard links the fallback requires file replacement. Another writer’s file can be overwritten if it takes the reserved name between the last identity check and replacement. If replacement fails, the same race during cleanup can delete a file that took the reserved name.
- `finish` refuses a `final/` link outside the application. Before writing the trail it rechecks the approved Markdown and the PDF bytes.
- `finish` can miss a change another program makes after the last file check.
- If writing Markdown fails, `finish` leaves the published PDF in place. Retry to complete a matching half-pair or restore a missing finish row in a writable `versions.csv` with the standard columns. An empty file must be removed first.
- For an existing pair, `finish` recognizes the recorded document, version and PDF path even with reordered or extra columns. If the PDF passes its checks but its digest differs, the run warns and keeps the original row.
- A failure to remove a temporary file after a write now prints its name and lets the run continue.
- `finish` no longer stops with "maximum recursion depth exceeded", or with another error, when a temporary folder it made cannot be deleted. It goes on, keeps the files it made, and prints one line naming the folder.
- Spaces at the end of a line of a page no longer stop `build` or `version`, and a line of only spaces is a blank line. A tab or another control character there is still refused, as is indentation.
- When `build` or `finish` stops on a line that is not in the page format, such as a job line with no dates, the message now says what to run next.
- When `build` writes a PDF and a check does not pass, the line before `Not passed:` now says whether it was the checks of the PDF file or the claims check, and which lines are not approved.
- `version` and `finish` print a warning for each job line with no bullet under it. It stops nothing.
- `finish` now says on which lines the PDF shows an arrow or a check mark as plain characters, such as `->`, as `build` does.

## [0.53.3] - 2026-12-28

### Changed

- More than one date form in a PDF is now a warning, not a finding, in `parse` and `build`; it no longer stops `finish`, and `finish` prints the warning after its check table.

### Fixed

- `start` now keeps a `##`, `###` or `####` heading of your résumé as you wrote it, its level, words, capitals, `|` and final `:`; it used to write each as a `##` heading, capitalize lowercase words and drop the `|`. A known section name is written as before. A line in a Word heading style outside a table is also written as before, as a `##` heading with lowercase words capitalized and `|` and a final `:` dropped, unless it is Heading 2 or deeper and a role line the page format takes, which is kept as a `###` line. A job line in bold that is one bold title or employer on its own line, or that holds a year and has a comma, `|`, `(`, `:`, a hyphen, a dash or a year right after the bold part, is no longer made a bullet; its bold marks still come off. The page format takes no `####` line, takes `###` only as a role line with dates, and takes `|` only in a role or `Title:` line, so for a résumé whose v1 holds another of these `start` says v1 needs work before it can become a PDF, and offers no approval in one step for it.
- When `build` refuses a role line that holds a range written with `to`, such as `2019 to 2023`, the message now ends by saying to write the range with `" - "`. What `build` accepts is unchanged.
- When `build` refuses a line that starts with four or more `#` and a space, the message now says that a page has no `####` heading, and to write a role line as `### Role | dates` or remove the `#` marks. What `build` accepts is unchanged.
- `start` reads the company and role from a posting that opens with a sentence such as "Quillmark Foods is hiring an Inventory Analyst".
- `note --evidence` reads a quoted `~` as your home folder, not as a folder under the one you are in, so the file is found and its sha256 kept.
- The first look that `start` prints shows each posting line whole instead of cutting it at 60 characters.
- The first look no longer lists the lines under a posting's benefits or perks heading as things it asks for. `start` prints them after it, as left out, so you can add back one that does ask something of you.
- `start` adds a `## Experience` heading when a `###` role line would otherwise come before the first section.
- A `##` heading that ends in `:`, whose words you refused, is refused by `claims` and `approve` as by `build`; `approve` knows it is a heading when a file under `sources/` holds it as one.

## [0.53.2] - 2026-12-28

### Changed

- Seven first-run messages and guide lines are plainer: what `start` reads as a contact line, that the AI question needs nothing typed, how to write a missing résumé or letter, what to do with a line under three words, and what stops a plain letter from being read. `docs/guides/start.md` shows an example letter.
- `README.md` and `docs/review.md`: a cold read skipped with a written reason no longer blocks a draft.
- `README.md` says which folder the two files go in; `README.md` and `docs/install.md` say what to do when a folder does not let commands rename or delete files.

## [0.53.1] - 2026-12-27

### Fixed

- `start` now stops, before writing anything, when a folder sits where one of the record's tables belongs.

## [0.53.0] - 2026-12-27

### Changed

- The `gather add` part of `docs/guides/gather.md` says that a reworded statement is added as a second fact, leaving the older row, and lists the command's exit codes, including that exit 2 can leave some rows written.

### Fixed

- Deciding whether a record folder is safe to use no longer starts a program that the surrounding repository configures through `core.fsmonitor` or a hook, and now asks git not to fetch missing objects.
- `ci/lens_eval.py plan` now plans all three batches of a live `--split test` run (the candidate, A/A and control batches), so `gate` can decide it. The three must have the same shipped lens, model and effort; plan all three before you run or grade any. `test-plans.tsv` has three new columns, added last: `kind`, `lens_sha256` and `effort`. A file without them is refused until a person adds them.
- `ci/lens_eval.py gate` now refuses an A/A or control batch planned on another shipped lens text or at another effort than the candidate batch.
- The example reader's pinned mode now also refuses `HTTPS_PROXY`, `HTTP_PROXY`, `ALL_PROXY` and their lowercase forms, `CLAUDE_CODE_OAUTH_TOKEN`, `CLAUDE_CONFIG_DIR`, `ANTHROPIC_CUSTOM_HEADERS`, `ANTHROPIC_SMALL_FAST_MODEL`, `CLAUDE_CODE_EFFORT_LEVEL`, `CLAUDE_CODE_EXTRA_BODY`, `ANTHROPIC_BETAS`, `CLAUDE_CODE_OAUTH_REFRESH_TOKEN`, `CLAUDE_CODE_OAUTH_TOKEN_FILE_DESCRIPTOR`, `CLAUDE_CODE_API_KEY_FILE_DESCRIPTOR`, `ANTHROPIC_IDENTITY_TOKEN_FILE`, `ANTHROPIC_CONFIG_DIR`, `ANTHROPIC_UNIX_SOCKET`, `CLAUDE_CODE_CUSTOM_OAUTH_URL` and any variable starting `ANTHROPIC_DEFAULT_`: each may change where the call goes or which account or model it uses, add headers to it, or change the effort or the request. A person who needs a proxy cannot use pinned mode.

## [0.52.0] - 2026-12-27

### Added

- The example reader (`examples/readers/model_reader.py`) has a pinned mode, `claude --model <full-model-id> --effort <level>`: the model and effort go to the preflight and the real call, the call refuses `ANTHROPIC_API_KEY`, `ANTHROPIC_AUTH_TOKEN`, `ANTHROPIC_BASE_URL`, `ANTHROPIC_MODEL`, `CI`, `GITHUB_ACTIONS` and any variable starting `CLAUDE_CODE_USE_`, every served model must be the pinned one, and each read writes `READER.json` (model, effort, Claude Code version, input and output tokens) beside its reply. A failed call is searched for a sign-in or usage-limit message and exits 1 with one fixed line. Without the two flags the reader is unchanged. The pinned mode is covered by `tests/test_reader_pin.py`.
- `ci/lens_eval.py plan` plans one lens eval batch (a plan folder per case, `batch.json` and a `run.sh` a person runs) for a candidate lens edit, an A/A check or a control, with refusals for a bad case, an over-large edit, a test set read twice, and a ceiling on reader starts; a live `--split test` plan is recorded in a new `tests/lens-evals/test-plans.tsv` when it is made, so a second live plan of the same set is refused, and a batch planned but never run blocks too; `hash` prints a case folder's hash, which `tests/lens-evals/cases.tsv` holds. It starts no reader. The rules are in `tests/lens-evals/README.md`.
- The peer-engineer lens's 34 invented case folders are in three splits (8 tune, 18 selection, 8 test), each hashed in `tests/lens-evals/cases.tsv`; every `checked_by` is `-` until a person checks a key.
- `ci/lens_eval.py grade` appends a finished batch's version reads to `tests/lens-evals/trials.tsv`, and `gate` decides a graded candidate batch against its graded A/A and control batches, printing the matches and appending one row to `tests/lens-evals/candidates.tsv`; the commands, exit codes and accept rules are in `tests/lens-evals/README.md`.
- `ci/lens_eval.py propose` asks one tool-less reader, through the pinned claude call in `examples/readers/model_reader.py`, for one whole edit of a lens from a finished tune batch, and writes it to a new file only when it is exactly one change to the shipped lens; without `--live` it prints the prompt and starts nothing. The rules are in `tests/lens-evals/README.md`.
- In the same lens eval commands: `gate` rejects a failed trial or a failed anchor read (a read of a case's strong or weak sample document that is missing or does not parse) on either arm of the candidate batch and writes no row when a trial or anchor read of the A/A or control batch failed; a quote that adds words to a real draft line counts as invented as well as naming the line; a verdict from the fake reader says it tells nothing about the lens; `propose` refuses a `--model` or `--effort` of more than one word, quotes the path in the command it prints, and says on stderr when it was a dry run; and the refusal of an unchecked test case says what a person does next.

### Changed

- The lens eval grader (`ci/lens_eval.py`, now `score CASE REPLY`) grades a real panel reply, its DOUBTS and FLAG-FIXES quotes, against each case's key and draft, instead of a made-up FINDING/QUOTE/FIX reply; `--append` and the anchor scores are gone, and `tests/lens-evals/scores.tsv` is history that gets no rows.
- The setup guide's file table and the walking skill's check before a lens reads a real draft now name `tests/lens-evals/trials.tsv`, where graded batches go, with the same model rather than the same reader; `tests/lens-evals/scores.tsv` is listed as history only.
- The passed claim-check line that `status`, `version` and `take-back` print now says that contact-only lines, and your name or section headings with no figure other than a year, "I" or "we", are read only for sentences you refused, instead of listing them as not read.
- A line you refused, as a whole line, is no longer counted with the lines you could propose with a quote: `start`, `version`, `take-back` and `finish` count and list it apart and say to reword or remove it.
- The `Next:` line of `build` and `finish` says to reword or remove each sentence you refused; it names `approve` only when a line not approved holds something you have not refused.
- `finish` stops with exit `2` when `posting.md`, `resume.md` or `letter.md` in the application folder is a link to a file outside that folder. It names each such file, reads none of them and writes nothing; this holds with `--no-letter` too ([storage](docs/specs/storage.md)).
- `gather --help` names what `gather add` does, and its exit lines say that a refused proposed line exits `1`.
- The README says that a few lines are not asked about, and lists them under "What it can't do".
- `CONTRIBUTING.md` names the runner CI uses, `ci/run_shards.py`.

### Fixed

- Guides: fixed what a read-through of 0.51.0 found false or hard to follow, in the start, setup, build, trail, answers, gather, change-page, fleet, employer-research and résumé-topics guides.
- A series file marked read only is no longer replaced when `ab` or `packet` scores a round: the file keeps its bytes and mode, as the other files marked read only do, and the run stops with `series: not written: Permission denied` and exit `1` ([series](docs/specs/series.md)).
- A saved record folder that is not there, such as on a drive that is not connected, is no longer replaced. `start`, `status`, `upgrade`, `find-lines`, `drafts after-send`, `answers form` and any command given an application by name stop with exit `2` when they would use it, and `start --folder` leaves the saved choice as it is ([storage](docs/specs/storage.md)).
- A `setup` that fails after making a new record folder, such as on a full disk, removes that folder. A folder that was there before the run is never removed or emptied, and folders made above the record folder stay.
- A Word file's content controls are read, and the words of a table inside a table are read once.
- `barred`, and `build` with a stylesheet, font or bold list, no longer need the file flags that only Unix has.
- `finish` and `status` on a `posting.md` that is not UTF-8 text say to save it as UTF-8 and stop, instead of printing a traceback.

## [0.51.0] - 2026-12-26

### Added

- `gather add`: add jobs, sources and facts your app proposes, once each quote is found in its file ([docs/specs/gather-add.md](docs/specs/gather-add.md), DEV-20261225-07).

### Changed

- The maintainer barred-strings scan (`ci/barred_strings.py`) is now a byte-for-byte copy of the maintainer's canonical scanner: a file in history that is not UTF-8 is read leniently and counted instead of stopping the scan (`--require-utf8` stops there), PDF text is read, an archive still stops the scan, the list rules are stricter and the messages differ. A listed word in UTF-16 text with neither a NUL byte nor a byte-order mark can still be missed. The check that its fold and word-edge rule give the same answer as `track-record barred` for each assigned character outside the private-use planes is now in `tests/test_fold_agreement.py` (DEV-20261218-29).
- `start` names each part of a Word résumé that holds words it does not read (the header, footer, footnotes, endnotes or text boxes) and gives the way to add those words with `drafts extract` and `version --from`; a part with no words is not named; a part with seven or more digits (a phone number) counts, and a damaged part outside the body is named rather than stopping `start` (DEV-20261224-41).
- The gather guide's rule for meeting notes and transcripts, not named here when it was added in 0.30.1 and not changed now: read the passage line by line with the speaker cue confirmed, and never grade a transcript highly on a quote cut short (`docs/guides/gather.md`).
- A city and a country, such as `London, United Kingdom` or `Toronto, Canada`, is a contact item when the same line holds an email address or a phone number, or when it follows `Location:` or `Address:`. The country must be on the list in the storage spec, section 2 ([storage](docs/specs/storage.md)).
- A name, a section heading or a contact line that is, as a whole line, one of your refused sentences is now reported by `build`, `start`, `status`, `version`, `take-back`, `finish` and `report --html`, as a refused line in the body is. A line refused as a whole is not offered for your yes in one step. When only one of its sentences is refused, the line is reported too, and `start`, `version`, `take-back` and `finish` can offer the whole line for your yes, as they do a body line.
- `start`'s note that v1 put `Contact: ` before a contact line of your résumé now says how to edit the page and load it back with `version --from`.
- `change-page` says that a listed line which is only your name, a section heading with no figure and no "I" or "we", or a contact line needs no yes from you, because `build` and `finish` ask none for it. The claims check on that page still asks for every line ([change-page](docs/guides/change-page.md)).

### Fixed

- `setup` checks that it can write its config before it makes the record folder; when the config folder could not be written, it used to make the record folder, stop, and leave it behind.
- `answers check` prints a refused value with the space at its start or end inside the quotes; it used to drop it, so a status of `APPROVED` with a space after it was reported as not one of `APPROVED` and the other three words.
- A file marked read only is no longer replaced by `note`, `trail confirm`, `version`, `take-back`, `finish`, `start`, `upgrade`, `report --html`, `record --ingest` or `setup`: the file keeps its bytes and mode, and the command stops with the system's permission error, or with the existing `cannot write the config` (`setup`) or `cannot write the facts table` (`record --ingest`) line. A read-only `versions.csv` stops `version` and `take-back` before the version file is written, and `finish`, `start`, `upgrade` and `setup` stop on a read-only file they would change before they change or make anything else, except that `finish` does not stop for a read-only `trail.csv`: it warns and still saves its other files. A trail row that cannot be added after a step is done, and a folder choice that `start` cannot save, are still warnings.
- `build` no longer asks for approval of a heading such as `## Acme,2019-2023`, which has no space after the comma: a year after a comma is a year, as it is with a space. A number such as `1,2019` is still compared as a figure.
- `change-page` names the approval record it read: `approvals.csv` beside a CSV claims list, where it used to name `approvals.tsv` on the whole page.
- `change-page` no longer lists an approved sentence as unused when its paragraph or bullet also holds a sentence you have not approved, in a plain-text draft or a page-format draft; the approved one counts as used, and the unapproved one is still listed as changed or added.
- `build` and `finish` name the statement line as the next step for an unapproved line in any record folder that can hold one, even when no unapproved line has under three words; they used to say that a line under three words cannot be proposed, which was not true there.
- The walking skill now passes the page limits you agreed to `finish`; it used to leave `finish` at its own limits of 2 pages for the résumé and 1 for the letter.
- A contact line written with Markdown heading marks, such as `# Name, email` (the first line of a résumé with `--name`) or `Contact: # ...`, drops the marks; `build` used to refuse the page line `Contact: # ...` that it made.
- `status` stops with exit `2` when `posting.md`, `research.md`, `requirement-map.md`, `resume.md` or `letter.md` in the application folder is a link to a file outside that folder. It names each such file and reads none of them.
- `trail show` stops with exit `2` when `trail.csv` in the application folder is a link to a file outside that folder, and reads none of it.
- `answers form` stops with a `cannot run: layout.txt cannot be read` line when the application's `layout.txt` is a link to a file outside the application folder.

## [0.50.0] - 2026-12-25

### Added

- A guide for one review round on a draft: who takes each step, and whether the step stops the draft or only warns. The order is one to test, and [review before you send](docs/review.md) still sets the gate order ([docs/guides/review-round.md](docs/guides/review-round.md)).

### Changed

- When `upgrade` moves a layout 1 folder and finds nothing at `record/roles.txt`, it now says that it does not make that file, which `roles` and `claims --placement` read, and gives the `setup` command that does.
- Writing guides, rules to test: give no negative about your experience without a source, set no result beside a count of your own errors, describe an internal tool by what it does and give a colleague the title on record ([writing](docs/guides/writing.md)); a pitch, an essay and an outreach note do not end on the thesis, and a summary or linking line names no earlier employer, the shape is complexity, insight and result, each where it fits, and each "it" or "the agent" has its noun earlier ([composition](docs/guides/composition.md)); gaps and negatives stay out of a first message ([outreach](docs/guides/outreach.md)); cut a sentence that answers an objection the reader did not make ([tone](docs/guides/tone.md)); and shares of one thing add up to about 100% ([number questions](docs/guides/number-questions.md)).
- The writing guide now says, as a rule to test, that a how-sure hedge does not go into the sentence and the doubt stays in the record ([writing](docs/guides/writing.md)). The method rules also rule out the passive "it is documented" inside a sentence ([method rules](docs/guides/method-rules.md)).
- Evidence guides: rules to test on a disputed claim ([claims](docs/guides/claims.md)) and on reading the history against a claim ([authorship](docs/guides/authorship.md)). A later copy of a page you wrote about yourself does not raise a grade, and a number is graded by how it was measured, apart from the claim around it ([grades](docs/guides/grades.md)). The career spine guide says that a later job does not show that the earlier one caused it ([career spine](docs/guides/career-spine.md)).
- The employer research guide says to stop when an archive cannot be reached, to open a document before you say what a project was, to list the work samples as a step of their own and to keep one note for each job, revised in place ([research one employer](docs/guides/research-employer.md)).
- Rules to test on variant rounds, among them a placebo arm in every round and no threshold moved after you have seen data ([panel](docs/guides/panel.md), [ab](docs/guides/ab.md)), and a cap on builds, letters and confirm runs written before the first build ([packet](docs/guides/packet.md)).
- Rules to test before and after a draft: search your record for the company's name first and put the gap list to the person before the build plan ([tailoring](docs/guides/tailoring.md)); practise the hard questions a test reader raised, with each answer beside what the record says ([interview answers](docs/guides/interview-answers.md)).
- The drafts guide says which greetings `--facts-only` leaves out ([drafts](docs/guides/drafts.md)), and the absence guide's example declaration now starts with a comment line ([absence](docs/guides/absence.md)).
- Five guides now say what a second read-through found the tools do: `ready` stops with `cannot run:` and exit `2` when it has no verdict on your barred list ([ready](docs/guides/ready.md)); the `ANSWERS` line of `record --ingest` names the folder `sources/answers/` ([record](docs/guides/record.md)); `keywords demand` needs a term table with a `must-find` term, which `save-posting` does not make ([save-posting](docs/guides/save-posting.md)); `--facts-only` belongs to `drafts extract`, and `claims` needs `--control` ([start](docs/guides/start.md)); and the shipped example PDF has no bullet marks, so a bullet limit on it is `DEAD` ([page-budget](docs/guides/page-budget.md)).

### Fixed

- `answers check` refuses an approved saved answer that shows nothing, such as spaces or a tab, as it refuses an empty one; it used to count it as filled. `answers form` says of such a row that it breaks a rule and exits `1`; it used to exit `0`, saying for a row of spaces or tabs that no answer is saved, and for some other characters that show nothing that one was found. A `CONFIRM` row holding only a character that shows nothing, such as a combining mark, now says that no answer is saved; it used to say `to confirm`.
- `answers form` no longer gives one record's saved answers to another record's questions through a symbolic link: it refuses an `applications` folder linked into another record, reads `record/standing-answers.csv` only where it stays inside the record folder, and reads `posting.md` or `form-questions.txt` only where it stays inside the application folder. So a `record/` folder or a saved answers table that is a link to somewhere outside the record folder is now refused, even when it does not lead into another record.
- When a question's key has a stray space and two saved rows differ only by it, `answers form` no longer always takes the row written the same way: when both rows are `APPROVED` it gives the answer of the row with the clean key, and a row that is not `APPROVED` decides over one that is.
- `approve` reads the claim ids a `record/standing-answers.csv` saved as UTF-16 with a byte order mark still names, so it does not give one of them to a new claim. A UTF-16 file that cannot be decoded now refuses the run; it used to go on.
- On newer versions of Python, `approve` no longer stops with an internal error when a saved answer names a claim with a number thousands of digits long (more than 4,300); it passes that number over.
- The first look that `start` prints no longer counts `stores` as `storeroom`: a word of five letters or fewer now matches a longer word only when that word is the short one with a plural, verb or doer ending. So `React` no longer matches `React.js`, `drive` no longer matches `driven`, and `prove` no longer matches `proven`. It still only counts shared words.
- `upgrade` of a layout 1 folder now changes the line in your record folder's `README.md` that says which layout the folder follows from 1 to 2, where that line is still as the program wrote it, and the preview says so. A folder upgraded before keeps the old line.
- When `approve` cannot offer a statement because `record/claims.csv` in an up-to-date folder lacks a column, it now says to add whichever of `own-statement` and `statement-file` is missing. It used to say to run `upgrade`, which had nothing to do there.
- `answers form` now finds a company's saved answer when the company name has a space at its start or end in the saved key, such as `per_company:Acme ` with a trailing space, or has one after `per_company:` on the form line. `answers check` is unchanged.
- In the built-in PDF, a paragraph that follows a bulleted list, in a résumé or a letter, now has the same space above it as one plain paragraph has above the next.

## [0.49.0] - 2026-12-25

`answers form` is new: for one application it shows which form questions
have a saved answer. A no in `approve` can now carry your reason, and
`change-page` ends with what the draft leaves out. `build` no longer reports
your name or a plain heading as unlisted. It also does not report a count it
reads as a year, such as `2000+ customers`; 0.48.0 did.

### Added

- `answers form` says, for one application, which of a form's questions have a saved answer, which to confirm and which need you. It fills and sends nothing. An application folder that is a link out of this record folder is refused. It lists an answer made only of spaces, line breaks or control and format characters (a zero-width space, for example) as needing you.
- With `--no`, `approve` now takes `--reason N TEXT`. Your reason for refusing an entry is kept in the `note` cell of its row in your claims list, and is shown when the same sentence is proposed again and its source and quote are found.
- `change-page` now ends with what the draft leaves out: approved sentences it does not use, old lines with no approved sentence, and sentences you said no to. `--left-out-reasons FILE` adds your app's reasons. Known limit: in a plain-text draft, lines with no blank line or bullet between them count as one, so an approved sentence beside an unapproved one can be listed as unused.

### Changed

- `find-lines` now says what to do when your record folder has no claims list.
- `build`, on a page under an application folder, now prints `trail: added a row to this application's trail`, or `trail: no row added: the page is not directly in its application folder` (since 0.48.0).
- When `trail.csv` is a link and `approve` or `build` has a row to add, it leaves the link and what it leads to as they are and says so on standard error; its exit status does not change (since 0.48.0).
- The report page now says that `approve` and `build` add a row only when the file they are given is directly in that application's folder, and that withdrawals are not recorded (since 0.48.0).
- `build` no longer reports your name or a section heading as unlisted when it finds no figure and no first-person sentence in it. Known limit: it can read a count from 1900 to 2099 as a year, as in `2000+ customers`, `2000 SQL queries` or `Led a 2000-person team`, and then does not report that heading; 0.48.0 did.
- `build`, `version` and `finish` now read a number from 1900 to 2099 followed by a lower-case word, as in `2000 customers`, as a figure that needs approval, unless the word is `to`, `through`, `until`, `and`, `or` or `present`. `version` and `finish` passed such a heading in 0.48.0.

### Fixed

- `approve` no longer gives a new claim an id that a saved answer in `record/standing-answers.csv` still names, so an old saved answer cannot pass as approved for a different claim. If that file is there and cannot be read, a yes or no on a CSV claims list with an `id` column stops and names it.
- A yes or no that runs at the same time as `approve --withdraw` no longer leaves a second header row in `approvals.csv`, which `claims` could not read.
- The trail row `build` adds now holds the sha256 of the page as it was rendered, so a page edited while Chrome prints is no longer recorded as the one in the PDF.

## [0.48.0] - 2026-12-24

`approve` and `build` now add rows to an application's decision trail. The trail is still not complete: withdrawals, `take-back`, `ready` and `panel` add no row.

### Added

- `approve` adds a row to an application's decision trail when it records your yes or no on a proposals file directly in that application's folder.
- `build` adds a row to an application's decision trail when it writes a PDF from a page directly in the application folder.

### Changed

- The `start` note about the `Contact: ` label no longer says the line had no label: a line can start with another one, such as `Email:`.

### Fixed

- `upgrade` of an earlier record folder now stops, and writes nothing, when a folder sits where one of the tables in `record/` belongs, instead of reporting success.
- `setup`, `start` and `upgrade` no longer write over a `layout.txt` or `README.md` that appears while they are making the folder.
- `start` no longer stops at a linked `record/sources.csv` when the name it keeps your résumé under is already listed there.

## [0.47.0] - 2026-12-24

### Changed

- `start`, `setup` and `upgrade` now stop, and write nothing, at a link in the record folder that leads nowhere and would have had a fresh file put over it (storage spec revision 12).
- `start`, `version`, `take-back`, `finish` and `upgrade` now stop, and change nothing, when a run would put a plain file in the record folder where you have a link (except that `setup` or `start` still replaces a linked settings file inside the record folder). A run that would not write that file goes on as before, apart from `upgrade`, and apart from `finish`, which stops at a linked `versions.csv` whenever it would make a new pair. In unusual cases, such as two `start` runs at once, `start` stops at a linked `record/sources.csv` only after it has written other files.
- `note` and `trail confirm` write nothing when `trail.csv` is a link. `version` and `finish` do their step and warn that the row was not added.
- `approve` now holds the lock of the folder that holds the claims list while it adds to the list and the approval record.
- `keyword-count` and `polish compare --keyword-table` now read the keyword table as CSV when its name ends `.csv` and its header row has no tab; a tab-separated table that loaded before loads as before.
- A message about a CSV claims list that is not named `claims.csv` now calls it `the list file`.
- `polish lock` and `polish compare` no longer count or print the information lines that end `, no document`, and a lock refused for more than one problem now says to fix the line shown and run it again.
- `polish compare` run without `--keyword-table` now says in its ordered list that the keyword recount did not run for that reason, and that the exit status is 1.
- When `polish` finds no usable record folder, it now says that it looks in your account's home folder and ignores `HOME`, and how to run `setup` there.
- `polish compare` now marks each of its findings with `finding:` after the count, and notes that it cannot say which part of a changed claim or fact changed.
- Without `--earlier`, `drafts extract` and `drafts journey` now say what was not checked and which option checks it.
- `start` now says that v1, not your own file, follows the page format.

### Fixed

- `upgrade` of an earlier record folder no longer makes an empty table, and reports success, when `claims-list.txt`, `approvals.tsv` or `terms.tsv` is a link that leads to no file.
- `build --renderer chrome` no longer loses the PDF just because a program the browser started is still running; it also keeps a PDF the browser reported as wholly written when the browser then does not close in time, and it says when the browser's temporary folder could not be removed.
- `setup` now stops, and writes nothing, when a folder sits where one of its files belongs, instead of ending "Setup done."; at `record/roles.txt`, whatever is already there is left as it is.
- `find-lines` now names a `resume.md` that is empty under `could not read:` and exits 1, instead of passing over it in silence.
- `setup` and `upgrade` make a missing table only where none has appeared meanwhile, so a row added by a command running at the same time is not lost.
- `version` and `take-back` now change nothing, and `finish` saves no new pair, when a folder sits at the application's `versions.csv`.
- `start` now stops before it copies your résumé when a folder sits at `record/sources.csv`.
- `build --renderer chrome` reads only the last 1 MiB of the browser's error text instead of holding all of it; a report of the PDF followed by more than that is not seen, and the PDF is then treated as failed.

## [0.46.0] - 2026-12-23

### Fixed

- `build --renderer chrome` now keeps the PDF when Chrome exits with a non-zero status after writing all of it (it can hang while closing). The PDF is kept only if Chrome's error text reports the byte count for this run's file, the file has exactly that size, and it starts with `%PDF-` and ends with `%%EOF`; the usual checks then run on it. When Chrome does fail, the `exited with status` message now ends with the last line of Chrome's error text (DEV-20261223-17).

### Changed

- `start` now says when it added the `Contact:` label to a contact line that had none.
- With `--stylesheet`, the `·` after a contact line is its own element, `.contact-dot`, so a stylesheet can hide it, and the order check does not require it. A `·` you typed is still looked for. A rule that makes every `span` inline-block or block now reaches the dot too, moving it, which can fail the order check: narrow such a rule to the classes you mean.
- The setup guide says why six files are tab-separated.

## [0.45.0] - 2026-12-23

### Changed

- `upgrade`, with or without `--yes`, now refuses a linked `record/claims.csv` or `README.md` in a folder it would upgrade, and changes nothing (DEV-20261223-09).
- `approve --proposals` now prints its warnings for an entry with a quote also when the entry has a statement line (DEV-20261223-09).

### Fixed

- `upgrade` now refuses a `record/` folder that leads outside the record folder also when there is no `claims.csv` in it, and `upgrade --yes` reads `claims.csv` again just before it writes it, so a row added meanwhile is kept. A write that lands between that last read and the write itself can still be lost (DEV-20261223-09).

## [0.44.0] - 2026-12-23

### Added

- With `--require-approval-record`, `claims` no longer offers a withdrawn sentence as the closest approved sentence, and `change-page` calls such an entry withdrawn (DEV-20261221-54).
- A line can rest on your own word: a `statement` line, labelled `your own words` or `confirmed wording`, naming a file under `sources/answers/`, with or without a quote; `claims` checks it, and `finish` and `build` count such lines. Record folders move to layout 2 with `track-record upgrade`. `approve` and `record --ingest` take no new quote from `sources/answers/`. After you run `track-record upgrade`, update track-record on every computer you use with this record folder. A copy of 0.43.0 refuses an upgraded folder. A copy of 0.42.0 or earlier refuses finish there, but its build, claims and approve commands still run there, so it can still make a page to send, with no labels. A yes you withdraw with such a copy is withdrawn in this version too, and the line needs a new yes. After that new yes, the older copy still stops at the line (DEV-20261211-47).
- `approve --proposals` can now warn under an offered line that drops a listed qualifier or team word, or adds a listed absolute word or reason. A warning only (DEV-20261222-106).
- `roles --check --title-first`, for a page that puts each job title first: each entry starts at its title line. With it some wrong pages reported today pass, and a correct employer-first page can be reported (docs/specs/roles.md section 8). Without it nothing changes (DEV-20261222-95).

### Changed

- The approve guide and the walk skill now say that an entry with a statement line gets no warning, even when it also has a quote, and the guide says that `beside the document` does not mean that the document supports the line (DEV-20261211-47).
- The approve and claims specs no longer say or imply that only `--require-approval-record` reads the approval record: other commands read it with no flag. No behaviour changes (DEV-20261221-54).
- The record-ingest spec no longer says an ingested fact is unread: it approves nothing, but it can change what `claims --placement` and `roles` report. No behaviour changes (DEV-20261221-54).
- `answers check` never fills a row whose key or question holds `salaries` or `payroll`, and reads `desiredSalary` as holding `salary` (DEV-20261221-54).
- `keyword-count` and `polish compare --keyword-table` now say that the keyword table is tab-separated when it has commas where the tabs should be (DEV-20261222-105).
- **This changes an answer:** `barred` and `absence` now wait at most 60 seconds for a writer on a list that is a named pipe, then exit `2` with `cannot run: the list file cannot be read`; before, they waited for good, so a list whose writer came later was read. A list from `<(command)` or `/dev/stdin` is read as before ([spec](docs/specs/barred.md), revision 13).
- Guides: [setup](docs/guides/setup.md#tab-separated-files) lists every tab-separated file, what reads it and whether it may be CSV; the examples in the packet, gather and walkthrough guides, and the tables in `examples/gather-evidence/`, are now CSV; [polish](docs/guides/polish.md) says what its claims, facts and approval files hold. No command changed (DEV-20261222-105, DEV-20261221-54).
- The build guide states a known limit: with `--renderer chrome` (which `--stylesheet` needs), `build` can report a timeout and keep no PDF if a browser child process stays running after Chrome exits (DEV-20261222-90).
- The decision trail guide now says that if your record folder is also your home folder, every file in it counts as inside your record, so its path can show (DEV-20261222-103).
- The walkthrough's stage 1 tables now have the columns `gather evidence` reads, and the guide runs it on them (DEV-20261221-54).
- Walk step 4.11i: the sentence on exit `2` now says that running it again is for every message but `a pass is already recorded on this lock` (DEV-20261221-54).
- The rows the walkthrough's stage 4 adds to its copies of `claims.csv` now have the seven cells of a list `setup` makes, so `claims` reads them (DEV-20261221-54).
- The start guide's `Contact:` examples are now ones `build` accepts, and it says which commands need no approval for a contact line (DEV-20261221-54).

### Fixed

- In 0.43.0, `build --stylesheet` with two or more `Contact:` lines failed its own page-order check on the `·` that the tool itself puts between them: the PDF was written, but the run said `order: FAIL` and not to send it. The check now expects that dot. A `·` you typed is still looked for, and words that are out of order still fail. `build` without `--stylesheet`, `version` and `finish` were not affected (DEV-20261222-90).

## [0.43.0] - 2026-12-22

### Added

- `track-record status APPLICATION --versions` lists every saved version of an application's résumé and letter, with its id and date, and writes nothing. A damaged or unreadable file stops it and no part of the list is printed (DEV-20261222-93).
- `build` takes a job line written `### Employer | Dates | Title` (with `--stylesheet` three separate elements and no bars), new options `--title-hash`, `--font`, `--font-bold` and `--bold`, and wraps each bullet mark so it can be sized; a `--stylesheet` run now checks that `pdftotext` reads the words in page order (DEV-20261222-90).
- `parse` and `wrapped-compounds` take `--source FILE`, the text the PDF was made from: a split word that stands in it, with or without its hyphen, is not a finding; without the option nothing changes (DEV-20261222-97).
- `drafts after-send APP` prints what to record in your tracker after a send: the checks of `drafts sends` for one application and the field names, with every box empty. It sends and writes nothing, and takes your own rows from `record/send-checklist.csv` ([drafts](docs/guides/drafts.md#what-to-record-after-a-send)) (DEV-20261222-100).

### Changed

- The section headings in docs/specs/absence.md, keyword-scan.md, parse.md, tone-and-tells.md and wrapped-compounds.md no longer say "draft, not signed": the owner signed those sections on 2026-12-22. No rule changes (DEV-20261222-71).
- `page-budget`: its help and guide now say that `--control` ignores letter case. The command is unchanged.
- `build` and `finish`: consecutive `Contact:` lines print on one row with `·` between them, and `build` no longer asks approval for a contact line made wholly of contact details, linked or not (DEV-20261222-99). `finish` also passes a PDF it made earlier that has the contact details without the dots.
- `start` and `setup` write `record/roles.txt`, the file that `roles` and `claims --placement` read, and `roles` writes `NOT STATED` for a blank employer or title and exits 1 (DEV-20261222-102).
- A series file may be CSV, and an inventory list is CSV when `output` ends `.csv`. Existing tab files are read as before and are not converted. The guides now say the term table may be CSV.
- `version` and `take-back` now name lines of a `take-back` edit that a new version undoes (limits in docs/specs/storage.md).
- `start` now asks whether the employer limits AI drafting; the walk skill then leaves the wording to the person (DEV-20261222-106).

### Fixed

- `status` prints application folder names, and the Detail column of one application's steps, whole, so long folder and file names can be copied.
- `build --renderer chrome` waits up to 300 seconds for the print, not 30, so a slow print on a loaded machine no longer fails the build; a print that hangs still ends, and the message says how long it waited (DEV-20261222-98).
- `report`: a folder that holds only `layout.txt` and `applications/`, such as a home folder, is no longer taken for your record folder, so an application folder copied or moved there does not show paths of files around it. It also needs `record/claims.csv` and `record/approvals.csv`; without them a cell naming a file shows the fixed line.
- `barred`, `ready`, `absence` and `gather mine` now match most listed words split by a control character: by a hidden control byte in text, names and links, by a tab in names and links, and by a line break in file names. **This changes an answer:** such a file, name or link was OK and now FAILs, and a data file that uses a control byte as a separator may newly fail; tabs and line breaks inside a word in file text, and what `pdftotext` drops between words, stay missed (DEV-20261222-104).
- A record folder with a newer layout than this version knows is now refused by every command that reaches it, with a message to download the latest version; before, `build`, `claims`, `approve` and others went on, and `setup --folder` ended in a traceback. `save-posting`, `keyword-count`, `wrapped-compounds` and `answers check FILE` read only the files they are given and do not look for it.
- An `approvals.csv` whose header has `date`, `decision`, `key` or `shown` more than once is refused and the column is named, and `approve` writes nothing to it; before, the last cell under the name was read without a word. `report` on an approval record it cannot use stops with a line instead of a traceback (DEV-20261222-96).

## [0.42.0] - 2026-12-22

### Added

- `track-record roles DECLARATION --check PASTE.txt` checks the work-history part of the text copied from a form's review page: a missing or doubled job, a missing or wrong date, start and end swapped, a current job shown with an end date, and a leftover `MISSING MONTH` or `NOT STATED`. It prints job ids, line numbers, years and fixed words, never pasted text. It reads a month written in full. What it does not see is in docs/specs/roles.md, section 6 (DEV-20261215-45).

### Changed

- `build`: when the PDF is written but a check does not pass or cannot run, the last line now says so, says not to send the file, and says how to run the command again (DEV-20261218-19).
- `finish`: the help and usage line now say that it takes an application folder or a name in your usual record folder, and `--folder` is refused with what to give instead (DEV-20261218-19).
- `drafts sends`, when it counts no send, prints one more line that says how to record one ([drafts](docs/guides/drafts.md)).
- `barred`, and so `ready`'s barred pass, now also reads the web address of the links `pdfinfo` lists in a PDF, so a PDF where a listed word stands only in such an address was OK and now FAILs. The links count as read only with `pdfinfo` from poppler 26.07.0 or later. With an older one, or none, the PDF's line ends `link addresses NOT READ` and the exit status is unchanged; with 26.07.0 or later, links that cannot be read make the file DEAD. New option `--links-required` makes a PDF whose links were not read DEAD, exit 2 ([barred](docs/guides/barred.md)).
- `barred` no longer hangs on a named pipe given as an input file. Anything that is not a regular file is now DEAD, `cannot read`, so text passed through a pipe (process substitution, or `/dev/stdin` from a pipe) is no longer read: save it to a file first.

### Fixed

- `start`: when the `--company` you give is the text it guessed as the role, as with a posting whose first line is only the company, it stops, writes nothing and asks for `--role`.
- Walkthrough guide: the first `--shown` command takes a placeholder `H`, not a fixed hash; the three PDF checks say they need Poppler; and the page says where `start`, `version` and `finish` make the files.
- `build` on a file that does not exist says `cannot find <name>; check the name and the folder`, as `start` does.
- `build` no longer reports the contact placeholder line, `Contact: your email and phone`, as a contact it found.
- The `--terms` help of `keywords` says the table is comma-separated when its name ends `.csv`.
- The polish guide says that a lock made by 0.36.0 to 0.39.0 from a claims list with a quote row must be made again.
- A `claims.csv` that has one of its read columns twice, such as two `facts` headers, is refused and the column is named; before, `polish compare` did not report an edit in the first copy.

## [0.41.0] - 2026-12-22

### Added

- `track-record finish APPLICATION --no-letter` makes the résumé files only and prints `letter: none, by --no-letter`. Without the option a missing, empty or unapproved letter still stops the run. When the application has no letter version, `status` then leaves the letter steps out and counts `files to send` as done once the résumé's files are there; a letter version added later brings the letter steps back. When a letter version already exists, drafted or approved, `status` keeps the letter steps and lists `files to send` as left ([start](docs/guides/start.md)).
- `track-record roles DECLARATION --out FILE [--form [--dates STYLE]]` writes your approved sentences by job, or one line for each box of an application form. It takes the declaration `claims --placement` takes, and an optional `city` column in the jobs table. It follows docs/specs/roles.md, signed by the owner on 2026-12-22 (DEV-20261215-45).

### Changed

- `track-record find-lines` says what to do when no line is approved: the first line reads `0 of 0 approved lines hold: <words>`, and one more line says to approve one, then search again ([find-lines.md](docs/specs/find-lines.md) revision 2).
- `track-record authorship` with several repositories no longer stops counting a repository that lacks one of your addresses: it says which by position and counts the others. A repository with none of them says so and shows no share. The run is DEAD (exit 2) only when an address matches no repository in the whole run, and then prints no count for any repository (DEV-20261222-47).

### Fixed

- When `start` writes the contact placeholder, a second note says to replace it in an edited copy and add that with `track-record version`, not in `resume.md`.

## [0.40.0] - 2026-12-22

### Added

- `track-record drafts sends [APP ...]`: for each send section in an application's `resume.md` and `letter.md`, say whether the PDF on disk still matches the row `finish` wrote for that version. It reads only. OK is not proof of what was sent ([drafts](docs/guides/drafts.md#is-the-sent-file-still-the-file-that-was-made)).
- `track-record record --ingest DECLARATION PROPOSALS [--add-column] [--yes]`: file proposed facts whose quote is found in their source under the record folder's `sources/`, at your lowest grade and `confirmed` `no`. Without `--yes` it changes nothing. A found quote shows the words are in the file, not that the statement follows from them. A new record folder's `facts.csv` has a `quote` column; `--add-column` adds it to an older table ([record](docs/guides/record.md#proposed-facts-checked-against-their-source-quote), DEV-20261222-09).
- `track-record record` reads three more declaration keys (DEV-20261222-19; record-check.md, Revision 2). `repeats` counts a table's repeated keys without failing them. `latest` also takes the last row of each key as the current one: a fault in references, required cells, allowed values or dates on an earlier row is counted as `superseded-invalid`, not printed, and does not change the exit status. `superseded` accepts a value outside the allowed set when a list table gives the row's key a successor that is in the table.

### Changed

- Walk skill and guides: say what to do for a job heading or a line under three words that cannot be approved, and when `start` needs `--company` and `--role`; name the posting shapes `start` reads; say how to record a send. The term-file refusal no longer tells a `.csv` file it is tab-separated.
- The record guide says to make a `polish` lock again after `record --ingest --add-column`, because the new column marks every fact row as changed against an older lock ([record](docs/guides/record.md#proposed-facts-checked-against-their-source-quote), DEV-20261222-09).
- `record --ingest` refuses a facts table that is not a `.csv` file (exit 2), because a proposed cell could open as a formula in a table that cannot guard it (DEV-20261222-09).
- `record --help` and cli.md now name `record --ingest`, and storage.md lists the `corrects` and `quote` columns of `facts.csv` (DEV-20261222-09).
- `drafts extract --facts-only` reads a letter's lines once for each version, not once for each line, so a long version is written faster: 2000 invented lines took about 7.1 s and now take about 0.3 s. Its output and the left-out line are unchanged.
- `polish compare` now prints every changed line of the parent and the result by default, first and whole, so résumé text reaches the terminal of whoever runs it, or an app's transcript or log. A claim not in the lock is printed as `claim <n> added` and is no longer a finding. `--added-claims-reviewed` and the reviewed-claims file are removed: giving the option exits 2. So every run that exits 0 or 1 uses the lock, and the pass record has no `reviewed-sha256` line. `--show-text` is still accepted and changes nothing (keyword-polish-checks.md revision 9; DEV-20261221-108).

### Fixed

- `report --html` no longer looks up a network (UNC) path written in a `trail.csv` evidence cell, one that starts with two slashes of either kind, as written or once `~` is expanded. On Windows that lookup reached the server the cell names. The page shows such a cell as not a file inside the record folder.
- `polish compare` reports a change to a locked claim's `id` or `facts` cell under the right claim number when `claims.csv` has a quote row (a row whose status is `quote`). Before, the claims after a quote row were locked with the `id` and `facts` of the row above, so a change could be reported under the next claim's number or not at all. Locks made with 0.36.0 to 0.39.0 from a list with a quote row (or a first data row whose status is only U+FEFF, or U+FEFF then `#`) must be made again: with such a lock, `compare` can report a claim as changed when it is not, and can still miss a change.
- `tone` with `CTR_DEBUG=1` now prints the Python traceback to standard error when it stops with `cannot run: the check failed unexpectedly`; without it the output is unchanged. `record` now meets an unforeseen error with one line, `cannot run: internal error`, and exit 2 instead of a traceback from the check itself, even with `CTR_DEBUG=1`; `record --ingest` still prints the traceback when `CTR_DEBUG=1` is set.

## [0.39.0] - 2026-12-22

### Added

- `finish` now prints, for each Markdown file and PDF in `final/` that it lists, the size in bytes and KiB and the sha256 (DEV-20261215-45).
- A `Contact:` line may be one link, `[label](address)`, with an `https://` or `mailto:` address. The PDF shows the label and makes it clickable with either renderer, `build` prints each label with its address, and `finish` does too, naming the résumé or the letter. `build`, `finish`, `start` and `version` judge a link line by its label; `claims` run directly on the Markdown file reads the link as written and lists it as not approved ([build](docs/guides/build.md#links)).
- `track-record claims --placement DECLARATION RESUME.md`: for a Markdown résumé, check that each approved sentence it finds under a job sits under a job named by the facts its claim cites; you link claims to facts and facts to jobs by hand first. It exits 1 when a sentence sits under the wrong job, or under a job when its facts name none. It exits 2, never a pass, when it cannot run, when a sentence with a job sits under no job and no neutral heading, or when no sentence with a job is found under any job. It writes nothing and prints no sentence of the résumé. It does not read a PDF, check the lines that are not approved sentences (it counts those inside a job), or say that a fact is true or supports its sentence. A sentence under a neutral heading and under no job passes, and a job line it does not recognise, such as a misspelled employer, starts no job, so read the summary's counts even on exit 0 ([claims](docs/guides/claims.md)).
- A guide for résumé topics: fourteen rules to test, from a general base page and the summary to older roles, titles, time between jobs, contract work, skills, education, personal details, links, tense and figures you may not publish. Each topic says which command checks something nearby, or that no command does ([docs/guides/resume-topics.md](docs/guides/resume-topics.md)). It is a way of working to test; no command does it as a whole.
- The page format of `build`, `version` and `finish` (DEV-20261213-55) takes one optional `Title: ` line directly after `# Name`, which may hold a pipe. `finish` asks for a yes on every title line, as for a summary paragraph. `drafts extract --facts-only` leaves out headings, the `Title:` and `Contact:` lines, blank lines, and in a letter the date, greeting, sign-off and the name under it. A line that starts with `Title: ` anywhere else, which was read as an ordinary paragraph before, is now refused. `start` keeps a `Title:` line directly under your name, where the page format can take it, as the title line of the first version, a `|` in it included.
- A role date may also be written `Mon YYYY`, with `Jan` to `Dec` spelled exactly so, on either side of a range ([docs/guides/build.md](docs/guides/build.md)).
- A signed spec for the fields of a person's own work-search records (`docs/specs/work-search-fields.md`, DEV-20261218-10). No command reads or writes these fields.

### Changed

- `barred` does not check the web address behind a link in a PDF, as in 0.38.0. The new contact links put addresses into résumés and letters: a listed word that stands only in an address is not found, so read the addresses `build` and `finish` print ([build](docs/guides/build.md#links)).
- `finish` now puts the version id in each file name from the first one, such as `-v1.md`. Files already in `final/` under the plain name stay as they are (DEV-20261215-45).
- The build guide now says that `build` compares your Markdown with `record/claims.csv`, or with `claims-list.txt` in an earlier folder; the command already did (DEV-20261215-45).
- The walking skill now says when the keyword and polish passes run: a first keyword read after the term list (step 3.9a), a second read of every miss after the sketch (step 4.1a), and one polish pass after the claim check on the locked lines (step 4.11a on), with approval and the claim check again on reworded lines. A refused rewording needs its line in the reviewed-claims file too (DEV-20261221-41).
- `status` (and the report) now says `every line it reads is approved` where it said `every line approved`, and `status` names below the table the kinds of line the claim check does not read (DEV-20261221-54).
- `approve --proposals` now ends a listing that has a `not offered` line by saying what to do: fix the entry in your proposals file and list again, with [the approve guide](docs/guides/approve.md) for what each reason means. The `shown:` value is unchanged (DEV-20261221-54).
- Two `approve` refusals now say what to do next: `--yes` or `--no` without `--shown` says to list the proposals and run the command again with the value the listing ends with, and a proposals file that cannot be read says to check the path after `--proposals`. What is refused and the exit status are unchanged, and a claims list that cannot be read keeps its old message (DEV-20261221-54).
- `--help`, the README and cli.md now name note, trail, report, answers and save-posting.

### Fixed

- A `Title:` line of one or two words can now be approved, so `finish` no longer stops on it for good: `approve` and the offered proposals take it at any length when a file under `sources/` holds it as a `Title:` line ([approve](docs/guides/approve.md)). Every other line still needs three words, and the message that counts shorter lines now says how to keep a job title typed without the label (DEV-20261213-55).
- `ab run`, `panel run` and `packet run` given an author name or variant that the name scan reads as empty, such as one that is only a soft hyphen, no longer print a traceback: they refuse with `no author given` or `--author-variant needs a name`, exit 2, before any reader starts (DEV-20261221-86).
- `status` on a `research.md` or `requirement-map.md` that is not UTF-8 text no longer prints a traceback: it names the file, says to save it as UTF-8 and exits 2. `report` on the same file now writes the page, and the step says the file cannot be read (DEV-20261221-54).
- `track-record drafts extract --facts-only` now leaves out a letter's date-only lines above its greeting, the greeting, its sign-off, and a line under a sign-off when every word of that line is in the page's own name (the first `# ` heading of the version). Before, these stayed in the extract, so the claims check listed them as unlisted sentences. With no `# ` heading, a line under a sign-off stays; a title under a name stays ([docs/guides/drafts.md](docs/guides/drafts.md)). A version that holds a `##` or deeper heading is not read as a letter, and no date, greeting, sign-off or name is left out of it. It also says on standard error how many lines it left out and their line numbers in the drafts file.
- `approve` no longer takes a quote from a PDF for which `pdftotext` writes anything to standard error, even when it exits 0 (a warning counts too). Such an entry is listed as not offered, with the reason `source unreadable (pdftotext failed)`.

## [0.38.0] - 2026-12-22

### Added

- `track-record find-lines`: list the approved lines that hold a word and the saved versions that used each one; it exits 1 when a versions file or a version could not be read ([find-lines](docs/guides/find-lines.md)).
- The review method adds a table of who does each gate and what a failure does, and a short section on asking a second reader to review wording ([docs/review.md](docs/review.md)). The structure read guide adds a last read of each whole surface after the line edits ([docs/guides/structure-read.md](docs/guides/structure-read.md)). The wording review and the last read are advisory rules to test: no command does them, neither is a review sheet key, and what "ready" means is unchanged.
- Three guides gain rules to test, none checked by a command: a low grade does not put a hedge in the sentence ([docs/guides/grades.md](docs/guides/grades.md)); which figures to leave out of a sentence, and how to write the ones you keep ([docs/guides/number-questions.md](docs/guides/number-questions.md)); and how to keep your own wording rulings so a settled question is not argued again ([docs/guides/writing.md](docs/guides/writing.md)).
- A guide for researching one past employer's material into your record: set the boundary, the order to read in, and one note for each job ([docs/guides/research-employer.md](docs/guides/research-employer.md)). It is a way of working to test; no command does it as a whole.
- A guide for a career spine: what each role adds, how neighbouring roles hand off and what a section should not repeat ([docs/guides/career-spine.md](docs/guides/career-spine.md)). It is a way of working to test; no command reads it.
- The decision trail guide says how to note, as a rule to test, when a draft was ready and when you sent it. No command does it.
- The drafts guide says, as a rule to test, to compare the numbers and amount words that change between two versions. No command lists them.
- The claims guide says, as a rule to test, to check that each sentence sits under the job it happened in. The claim gate does not check this, and no command does.
- The gather guide says, as a way of working to test, to mark each listed file's kind after `inventory` and to leave pay, tax, health and legal papers out of `sources/`. No command does it.
- `track-record version` and `take-back` when they succeed, and `finish` when it saves files to send, now end by naming any of the employer research, requirement map and apply-or-drop verdict still left, or by saying they could not be checked; the notice blocks nothing and changes no exit status.
- `examples/lens-pass-plan.txt` is a ready `panel` plan for seven of the shipped lenses (all but `coach`, and `site` and `crawler`, which read a web page), starting with a calibration run by the `fake` reader. The panel guide says when to run it, how to go live, what caps the spend and how to read the result, lens by lens. `tests/test_lens_pass.py` runs both runs on the invented inputs. No command changes.
- A sample tone rule pack, `examples/tone/general-writing.json`, for general writing faults, named in `docs/guides/tone.md`.
- Invented before and after lines, `examples/tone/before.txt` and `after.txt`, showing what that pack flags.
- Two example lens files for a page on your own site, `site` (a visitor who reads it cold) and `crawler` (an AI search agent), each with an eval case in `tests/lens-evals/`. Both read page text only.
- A guide for checking an answer about pay, level or a commitment before you send it ([docs/guides/pay-answer.md](docs/guides/pay-answer.md)). It is a way of working to test; no command does it, and it is not legal or tax advice.

### Changed

- Wording rules to test, in three guides: no wording that shows the looking-up, and where AI helped you stay the one acting ([method-rules](docs/guides/method-rules.md)); no apology and no hint of spare time after a gap ([outreach](docs/guides/outreach.md)); a starting list of tells for the read after `tone` ([tone](docs/guides/tone.md)). No command changes.
- `track-record keywords demand` says how to fix two posting refusals: for a file with no header and no `.meta.json` sidecar (unless it begins `source_url:`) it names `save-posting`, and for a file that no longer matches its `.meta.json` sidecar it says how to keep the edit. An edited file that carries its own header is still refused with no how-to. `save-posting --help` names `keywords demand`.
- `ab run` without `--live`, for a plan with live readers, now says what `--live` would refuse on the author's name: a missing `--author`, or a file that holds the name. It covers only the name checks (DEV-20261221-86).
- Specs: the CSV claims list and approval record, the `pdftotext` fallback and related draft text are written into ten specs from the shipped code, signed by the owner on 2026-12-22. The status words inside those files still say draft and are updated in the next release.
- The polish guide names two more limits: of `lock` with an approved entry that has no approval row, and of `compare` with a facts table that has no rows.
- `try` given a résumé that is not a text file, such as a PDF, now says so and says to save its text as a UTF-8 `.txt` file first.
- A first `start` now says how to choose another record folder: `track-record setup --folder FOLDER`.
- `version` (and `take-back`) no longer says `every line is approved`: it says every line it reads is approved and names the kinds of line it does not read (DEV-20261221-54).
- `start`'s first look now says when it shows only the first 20 lines of a longer posting whose lines are not bulleted, too (DEV-20261219-22).

### Fixed

- `start` no longer puts the contact placeholder beside a `Contact:` line directly under your name that holds a contact detail. A line there that is labelled `Contact:` (also in bold, or after a bullet mark such as `•`, `*` or `–`) and holds a contact detail is now v1's contact line, even with words the contact rule does not read, such as `Remote` or a full state name. The rule is unchanged, so the claim check still asks for your yes on such a line.
- `start` keeps your capitals in a heading: a word typed with a capital stays as typed, so `NASA`, `DevOps` and `iExample` are no longer rewritten. A word typed all in lower case still gets a capital, and a known section name is written as before.
- A non-breaking hyphen typed in Word in a `.docx` file now comes through as `-`; before, it was dropped, so `-5%` was read as `5%` with no note.
- `start` reads `&amp;` as `&`, counts words such as `R&D` in the First look, and says when struck-through words are now ordinary text: words between `~~` marks on one line, or words struck through, once or twice, in a `.docx` résumé (strike-through that comes from a Word style is not noticed).
- `build` keeps a one-line label, and the headings above it, with the first bullet under it. `page-budget` warns, without failing the check, when a page ends with a line that is not a bullet and the next page starts with one. Known limit: with the built-in renderer, when the headings, a label and its first bullet together are taller than one page, they are split: a heading can be left on a page of its own, and with a long enough bullet the label is parted from the bullet as well.
- `start` escapes control characters in the résumé line it quotes when it drops a leading `<` or `>`.
- `barred`, `claims`, `absence`, `ready`'s barred pass, `claims --check-sources` and `gather mine` no longer accept a PDF that `pdftotext` could not read in full: when it writes any message to standard error, the file counts as unreadable.
- The journey page's count line no longer counts a change as having a reason when its card says `Reason not stated`.
- `report --html` writes the page when `resume.md` or `letter.md` cannot be read, such as one that is not UTF-8 or a folder in its place: it names the file and compares nothing for it. Before, it exited `2` and wrote no page.
- `build` takes a `Contact:` line whose value opens with a phone number's `+`, such as `Contact: +1 503 555 0100`; before, it refused the line.
- The Evidence cell of `report.html` shows the path of a file in your record only when the application folder is at its real place, `applications/<name>` in a record folder that has its `layout.txt`. Reached through a link from elsewhere, or copied or moved out of its record folder (unless it lands in another folder of that shape), a cell with `/`, `\`, `~` or `$` shows `evidence is not a file inside this record folder; see trail.csv`, files in the record included. A record folder kept behind a link shows relative paths as before. The other columns show as typed.
- Known limit: `report` takes the folder two levels above the application folder as your record folder when it holds `layout.txt` and an `applications` folder. An application folder copied or moved into another folder of that shape (your home folder, if it has both) can show the names of folders inside it. Run `report` on the application folder inside your own record, and read report.html before you share it.

## [0.37.0] - 2026-12-22

### Changed

- `panel check` without `--live` now exits `2` with `cannot run: live readers were not probed (add --live)` when the plan has a live reader and is within its spend ceiling, after printing its name scan; it used to exit `0` or `1` and say the readers were not probed. To probe them, add `--live`: it runs each live reader once for each `--name` and `--control-name`, which sends that name to the reader's provider and can cost money.
- `report --out FILE` now refuses a path that already exists, exits `2` and writes nothing; it used to replace the file. Name a path that does not exist, or remove the old file first. Only the application's own `report.html` is rewritten, and if that is a link nothing is written.
- `report.html` shows an evidence cell only when it can tell it is safe: a cell that names a file inside the record folder shows that file's path from the application folder, a cell with no `/`, `\`, `~` or `$` shows as written, and anything else, a sentence or a web address included, shows as `evidence is not a file inside this record folder; see trail.csv`. Known limit: `report` takes your record folder to be two levels above the application folder you give it. If that folder is not at its real place in your record (a link to it, or a copy or move of it), report.html can show the names of folders outside your record. Run `report` on the application folder inside the record, and read report.html before you share it. Only the Evidence cell is checked: what, why, refs, from and to show as typed. `trail.csv` and `trail show` still hold the path as written.
- `note --evidence` refuses an address that starts with `file:` or with a scheme and `://`, such as `https://example.com/posting`, and adds nothing; give it a file's path.
- `start` keeps `&`, `_`, `<`, `>` and `~` in the first version of the résumé where the page format takes the line with them, so `R&D` stays `R&D`; before, `&` became `and` and the other signs became spaces. A `<` or `>` that opens a line is still dropped.
- `start` leaves fewer stray spaces where it takes paired bold, italic and code marks out of the first version.
- `start` names résumé lines it had to change, or counts them, and says when a `<` or `>` was dropped from the start of a line.
- `trail` help and the trail guide now say that anyone who can use the folder, an AI app included, can run `trail confirm`, so a confirmed row does not prove that a person typed it.
- The `save-posting` guide, spec and help are clearer, with no change to what the command does: give `--fetched-at` with the time you saved the posting (without it `fetched_at` records when the command ran), read the stored address in the `.meta.json` file, which characters an address may not hold, help also exits `0`, and a successful run prints no address apart from a non-ASCII host.

### Added

- A case study you can rebuild (DEV-20261215-42): `python3 scripts/make_showcase.py` builds an invented application into `examples/showcase/pat-example/`, and [docs/showcase.md](docs/showcase.md) points at three things to check in it.

### Fixed

- `start`'s first look shows whole words instead of their first five letters, counts words with letters outside a to z, such as `résumé`, and does not cut the words column. Words in scripts that write vowels as marks, such as Hindi, Thai or Bengali, can still be split or missed.
- `start`'s first look says when it shows only the first 20 bulleted lines of a longer posting.
- A posting's duty that opens with a bold or italic `ensure`, `make sure`, `check`, `confirm` or `verify`, such as `**Ensure** the flyer says students are welcome`, is read as a duty and not as a notice about who may apply.
- A refused `|` now says why: it is only allowed in a `###` role line, and a `Contact:` line cannot hold one.
- The FAIL report of the claim check that `build` runs ends with a `Next:` line saying how to approve a line, or to reword or drop a line under three words.
- `answers check` prints control and format characters in a cell as escapes.
- `trail show` and the damaged-trail refusals print control and format characters in a cell as escapes.

## [0.36.0] - 2026-12-22

### Added

- `track-record keyword-count`, `polish lock` and `polish compare`: the first counts a keyword table in one résumé text and checks that every line of one posting is accounted for; the other two lock a finished text and check that one polish pass changed no locked claim or fact and that each claim not in the lock was named as reviewed ([keyword-count](docs/guides/keyword-count.md), [polish](docs/guides/polish.md)).
- `compare` reports a claim as added only when it is not in the lock. A claim approved before the lock was made is already in it, so with a lock made after you approve the reworded sentence `compare` prints `0 added` and asks for no reviewed-claims entry. Make the lock before you approve the new sentence.
- `track-record polish` reports a cited source as `source unverified` when its path goes through a symbolic link outside your record folder, such as an absolute path under `/tmp` on macOS, even if it leads inside. Cite the file by a relative path or by its real path.
- For `keyword-count` and `polish`, an internal error prints no traceback, even with `CTR_DEBUG=1`.

## [0.35.0] - 2026-12-21

### Added

- `track-record save-posting FILE` (DEV-20261218-24) writes `FILE.meta.json` beside a `.txt` posting you saved, so `keywords` can read it without a hash made by hand. With `--url`, only the scheme, the host and a port other than 443 are stored unless you ask for more with `--keep-path` and `--keep-query`. It makes no network call, never changes the posting and never replaces a sidecar. It is not in the top-level help list; `track-record save-posting --help` and [docs/guides/save-posting.md](docs/guides/save-posting.md) describe it.
- A decision trail for each application, kept in `trail.csv` in its folder: `start`, `version` and `finish` add a row once they succeed (`version` only when it adds a version), `track-record note` adds a row you write, `trail confirm` confirms someone's own words, `trail show` lists the rows and `report APP --html` writes one self-contained page. `approve`, `build` and `take-back` are not recorded yet, so the trail is not complete ([docs/guides/trail.md](docs/guides/trail.md)).
- `track-record answers check` reads a table of settled application-form answers, `record/standing-answers.csv`, and counts how many could be offered again and how many you would still be asked. A row that breaks a rule is refused with exit 1, and a row whose key or question holds the word pay, salary, compensation, referrer, referral or referred is never filled. It fills, writes and sends nothing ([docs/guides/answers.md](docs/guides/answers.md)).
- `CTR_DEBUG=1`: a command that stops with `cannot run: internal error` first prints the Python traceback to standard error. Without it the output is unchanged. A traceback can show paths on your machine.
- A guide for writing to a person you have not met: a first message, a reply to a recruiter, a check on who is writing, and what to read for before a message states pay or terms ([docs/guides/outreach.md](docs/guides/outreach.md)). It is a list of rules to test; no command writes or sends a message.
- A guide for answering an interview question: a headline first, two or three proofs from approved sentences, what it means for the team, a plain answer to a gap, and a practice pass against your approved sentences ([docs/guides/interview-answers.md](docs/guides/interview-answers.md)). It is a list of rules to test; no command writes or hears an answer.

### Changed

- `gather authors` (DEV-20261221-09): every run that reads a tree prints one line on standard error saying the names were typed by other people into file headers, so read the output before you share it; standard output is unchanged. `docs/guides/gather-authors.md` adds a sentence on pointing it only at code you may lawfully read and keep.
- The knowledge probe that `check` and a run's preflight send to a reader now passes only a reply that is exactly `KNOWS: nothing`, after trimming both ends and ignoring letter case. Replies once taken as knowing nothing, such as `I know nothing` or a `KNOWS: nothing` line beside other text, no longer pass.
- `start` (DEV-20261218-20): a posting line it takes for an eligibility notice is left out of the requirements, and each line left out this way is printed, whole, under a heading that says to add it to `requirement-map.md` if it is a duty. Left out: a line or sentence saying that a group such as graduates, students, applicants, candidates, veterans, everyone or you is welcome to apply; an invitation to recent graduates, new grads or students; a line saying recent graduates or new grads are eligible to apply; and a statement that the employer is an equal opportunity employer or is committed to equal opportunity; also any line saying students are welcome or encouraged, any line holding "we encourage ... to apply", and a line opening "we value/provide/offer/support equal opportunity" that stops there or goes on with punctuation, 'for' or 'to'. A line whose first word, after a bullet mark such as `-`, `*` or `•`, is ensure, make sure, check, confirm or verify is never left out. A duty worded like one of these is left out too, so read the printed lines. A notice worded another way may still be listed. Posting lines that `start` prints show control characters as escapes such as `\x1b` (a tab as a space, a backslash doubled).
- The built-in PDF renderer (DEV-20261218-20) writes `→ ← ↔ ⇒ ✓` as `->`, `<-`, `<->`, `=>` and `v`, and `build` prints which lines it changed. `finish` applies the same five replacements when it checks that the PDF matches the Markdown. One of these characters in the name or contact line still fails `finish`'s parse check, and a PDF line that wraps just after a hyphen, which the `<-` printed for `←` ends in, can still fail the match.
- `start`, `version`, `finish` and `take-back` (DEV-20261218-19): the note about lines not offered for approval now lists them with their page line numbers (the first 10, then a count), and says you may write a note of your own under `sources/`. `docs/guides/approve.md` says such a note, in your own words, is a valid source for letter lines.
- `status APP`, and the new `report APP --html` (DEV-20261218-19): when `requirement-map.md` is missing from the application folder, the one line names the file and says to put it back or make an empty one, then run the same command again, in place of the system's own error.
- `start`, `version`, `finish` and `take-back` (DEV-20261218-19): the contact placeholder `Contact: your email and phone` is no longer treated as a claim to approve. The note and `finish` say to replace it with your contact details. `finish` does not pass while it is there, also when its words have been approved.
- When you are inside a record folder that `start` made (DEV-20261218-19), the refusal from `approve` with no setup, and from `approve`, `claims` and `answers check` with a setup file that cannot be used, names the `setup --folder` command with that folder filled in.
- Running the test suite (DEV-20261221-13): two gaps through which a test could read your own track-record config are closed. A test that empties its environment now gets an empty home folder, and on Python 3.9 the real home is no longer left in place for the modules after the sandbox profile tests. The tool itself does not change.

## [0.34.2] - 2026-12-19

### Changed

- `start` (DEV-20261219-01): when a posting has no bulleted line, the first look reads its plain duty lines instead: the lines under a heading such as `Responsibilities:` up to the next heading, or, with no such heading, the lines after the first line, leaving out `Label: value` header lines, at most 20 in file order. A posting with any bulleted line reads only those, as before. `docs/guides/start.md` says so.
- `start` (DEV-20261219-02): a bullet in the new v1 whose next line, with no blank line between, starts in lower case is joined to it as one line. A line that is a section name is never joined, and a stored version is never changed.
- The new decision `docs/decisions/2026-12-19-panel-is-packets-base-for-now.md` records that `packet` may call `panel`'s private helpers for now (DEV-20261219-05).

## [0.34.1] - 2026-12-18

### Added

- `tests/test_barred_strings.py` checks that the fold and the word-edge rule in the maintainer barred-strings scan match those of `track-record barred` for every assigned code point, since the scan keeps its own copies so that it runs alone.

### Changed

- `try` preview (DEV-20261218-26): under each plan's count of planned reads and live probes, the preview says what they are for: how many reads score the version (for the default panel, 6, 3 for each of 2 lenses), how many read the strong and weak anchors to check that the reader can tell them apart (12), and what the probes ask (one for each name and one for the public control before any read, and one more for the name when the run starts). The counts, the default plan and the estimate are unchanged.
- `build` and `finish` (DEV-20261218-26): `track-record build --help`, the build guide and the start guide say that `build` makes a PDF from the Markdown you already have, and that for an application `finish` makes the two files to send, the Markdown and the PDF, and checks one against the other. Neither command changes.
- `start` (DEV-20261218-26): when no line after the name is a contact line, so v1 holds the placeholder `Contact: your email and phone`, `start` now says that no contact line was found and names the versions file and line that hold the placeholder to replace. When the placeholder is written is unchanged.
- The one-module-per-outside-program decision, the no-network test and two module notes now name all four modules that start a program (`pdf_text`, `ab_reader_command`, `record_folder` and `chrome_print`) instead of saying that `pdf_text` is the only one.
- `docs/review.md` cites the current code lines for the barred length and control check, the `pdftotext` call, the keyword report's exit 0 and the no-network test's opening; the old numbers pointed at other code.

### Fixed

- First-use messages (DEV-20261218-26): `start`'s one-step approval line now names its part of the same count of lines not approved that `status`, `version` and `finish` print, and every count counts a line once however many of its sentences are not approved; `build` on a versions file (first line `## v1`) names the `drafts extract` command that writes a version out as a page, instead of "start with # Name"; a second `start` for the same company and role says a folder for that application already exists, names it, and says it made a second one, which `status` lists as its own application; and `finish`, when it refuses a line not approved, names the next step: `track-record approve --proposals`, and for a line under three words, reword it or drop it and add the edited file with `track-record version`.
- Every PDF read guards a relative file name that starts with a dash in one place, `pdf_text`, so the reader harness and the application commands no longer pass such a name to `pdftotext` as an option.
- `track-record gather evidence` reads a fact's `cites` as source ids separated by commas or spaces. The README that `start` writes into the record folder says spaces, and a fact filled in that way was reported as citing no known source.
- `track-record approve` starts a new `claims.csv` or `approvals.csv` with the byte order mark that every other table the tool writes has, so a spreadsheet shows accented names in it correctly.
- `ab run` and `panel run` give readers the text of the very bytes whose hash they checked against the freeze, as `packet run` already did, so a version, document or posting edited after the check is refused as changed since the freeze instead of reaching the readers. The shared read is `reader_harness.verified_text_of`.
- The example reader in `examples/readers/model_reader.py` refuses a packet read folder by name. It took a folder holding `LENS.txt` and `PART-<role>.txt` files for a panel folder and failed on a missing `DOCUMENT.txt`.

## [0.34.0] - 2026-12-18

### Added

- `versions.csv` in each application folder: one row for each version `start`, `version` and `take-back` add, written under the same lock as the version, and one row for each PDF `finish` saves, with `event`, `document`, `version`, `parent`, `day` (the UTC day), `sha256`, `posting`, `tool`, `pdf` and `pdf-sha256`. Rows are only added; the versions file and its `date:` lines are unchanged.
- Eight generic reader lens files in `examples/lenses/` (screener, recruiter, hiring manager, peer engineer, product or executive, machine reader, skeptic and coach), written for invented people, and a testing step in the method rules: run the lenses on a finalist, report each lens on its own, and run the coach on drafts.
- A lens eval case per lens in `tests/lens-evals/` (an invented posting, a draft with planted flaws, an answer key, a strong and a weak anchor, and three stub reader outputs), an append-only `tests/lens-evals/scores.tsv`, and `ci/lens_eval.py`, which scores a reader's output for Found, Invented, Complete and anchor separation, with an extra "asks, never supplies" score for the coach. The walking skill names the finalist step and the eval check.
- `docs/specs/version-metadata-gap-report.md` says, by file and line, which fields `start`, `version`, `take-back` and `finish` record for a version, and the storage spec gains a proposed, unsigned `versions.csv` for the missing ones. `tests/test_spec_revisions.py` lists the report as having no `Revision:` line. No behaviour changes.

### Changed

- README § "Six stages" now says only what is built: stage 1 names what is planned and no longer says `approve` reads PDFs, stage 6 says only `panel` and `packet` use lenses, and stage 5 is shorter. `docs/review-readme-built-stages.md` holds the audit behind it.

## [0.33.1] - 2026-12-16

### Changed

- The test suite now maps modules to pipelines in `tests/pipelines.json`. Two modules use the shared helpers in `tests/support/`.
- `ci/run_shards.py` takes `--pipeline NAME`, `--changed` and `--quick` to run only the test modules a pipeline holds or a change against `origin/main` reaches. A quick run is not the gate; the full run is.
- Five more test modules use the shared helpers in `tests/support/` and run the command line in the test process, so they finish in a fraction of the time.
- Six more test modules use the shared helpers in `tests/support/` and run the command line in the test process, so they finish in a fraction of the time.
- Seven more test modules use the shared helpers in `tests/support/`, among them the barred name scan tests and the tests of the maintainer barred-strings scan, and six of them run the command line in the test process.
- Eight reader test modules (batch 4) use the shared helpers in `tests/support/`, and the ones that ran the command line in a new process now run it in the test process.
- Seven PDF and parse test modules (batch 5) use the shared helpers in `tests/support/`, and the ones that ran the command line in a new process now run it in the test process. `tests/test_build.py` now runs on its own with `python3 -m unittest`.
- Seven record and input test modules (batch 6) use the shared helpers in `tests/support/`, and `test_keywords` now runs the command line in the test process.
- `run_cli_subprocess` in `tests/support/` starts its child with an environment built from nothing: the search path, a temporary home folder, `PYTHONPATH` at `src`, and one fixed UTF-8 locale. `tests/test_support.py` checks it.

### Fixed

- The preflight name scan in `panel run`, `ab run` and `packet run` now refuses a name wrapped at a soft hyphen or hyphen at the end of a line, or split by a control character such as NUL, and counts line numbers as Python's `str.splitlines` does (DEV-20261216-01, DEV-20261216-02). The reader preflight spec is now an unsigned draft of revision 3.

## [0.33.0] - 2026-12-16

### Changed

- The preflight name scan in `panel run`, `ab run` and `packet run` now catches accents, full-width letters, hidden format characters, extra spaces and wrapped names.

## [0.32.0] - 2026-12-15

### Added

- `panel run`, `ab run` and `packet run` scan for the author’s name, check reader availability and exclude readers with prior knowledge from verdicts and gates.
- A runnable panel example uses two fake readers and two lenses.

### Changed

- Reader guides and run help explain name scan limits. The guides show how to run from source, and preflight identifies unavailable commands, announces live probes and caps saved answers.

## [0.31.3] - 2026-12-15

### Changed

- The CI test runner refuses to run when unittest discover would find a test file its pattern misses (a test*.py file outside test_*.py, or a test file in a tests/ subfolder package), so no test is skipped silently.

## [0.31.2] - 2026-12-15

### Changed

- CI runs the test suite in four parallel lanes in each job (`python3 ci/run_shards.py --shards 4`), which shortens the wait on a pull request; the same 3,559 tests run.

## [0.31.1] - 2026-12-15

### Added

- `track-record build --renderer chrome --stylesheet FILE` applies local CSS after the built-in styles.
- `track-record start` adds a header for the kind, sources and creation date to new research, requirement map and connections files.
- New `facts.csv` tables include `corrects`. `track-record gather evidence` checks that each correction points to an earlier fact and was recorded no earlier than that fact.
- New `claims.csv` tables include `id` and `facts`. `track-record approve` assigns claim ids and leaves the fact ids for you to fill in.

### Changed

- `track-record gather authors` does not open a file whose name contains a credential-like word (`credential`, `secret`, `token`, `password`, `private`, `.env` and the like) and counts those files instead. `track-record authorship` refuses a bare repository.

## [0.30.1] - 2026-12-15

### Added

- `track-record authorship` shows your share of non-merge commits, lines added and lines still attributed to your author addresses in local Git repositories.
- `track-record gather authors` tallies names and created dates from file headers in a source folder without Git history.
- `gather fleet` counts distinct repositories declaring a package family in a dependency snapshot and gives a claim with the file, date, prefix and exclusions.
- `ci/run_shards.py` runs the test suite in parallel lanes, one process per test module, and prints one merged result (`python3 ci/run_shards.py --shards 4`). It is a contributor tool; `track-record` is unchanged.

### Changed

- The method guides say more about drafting and checking: a sell pass before any reader reads, counts with their scope and the nearest record, a build plan before the build, cuts made by readers' flags, lenses in hiring order on finalists, five ways a search undercounts, a column for what you may publish, and that shipped means merged. The packet guide sets the advance and limit lines in round 1 and says what a round-to-round change needs.
- The packet spec is at revision 3: an optional ADVANCE field and a per-part limit line. The spec is signed; the commands do not read these yet.

## [0.29.0] - 2026-12-14

### Fixed

- `start` no longer writes `Contact: Contact: …` for a résumé whose contact line already starts with `Contact:`. The doubled label reached the finished Markdown and the PDF that `finish` makes; the résumé's first version now carries the label once.
- `version` and `take-back` refuse a file that does not follow the page format and exit 2, with nothing added. They used to add it as a version, print `page format: …` and exit 0.
- `version` takes a cover letter written as plain text: the name on the first line, contact details under it (a `|` between them is fine), a blank line, then the letter, with the name under the sign-off on its own line. It used to refuse such a letter until it had a `# Name` line, a `Contact:` line without `|` and a blank line before the closing name. The start guide now says what each form needs.
- `status` no longer marks the reader test done for a run with `--reader fake`, whose replies are invented, or for a preview that read nothing. It names that run and leaves the step open until a run with a real reader has read the page.
- `try` given an application's `resume.md` or `letter.md`, which holds every version, stops with the exact `track-record drafts extract` command that writes the latest version out, instead of saying the file should start with `# Name`. `version` ends with the same command for the version it added, so the page `claims` and `try` read is one command away. `claims` itself is unchanged.
- The start guide said headings are left out of the claim check, and read as if job headings were, while every job line (`Role, Employer, dates`) and skills line in the résumé `start` makes needs approval. The guide now says those lines need a yes. `start`, `version`, `take-back` and `finish` write a proposals file of the lines not approved yet that are word for word in your files under `sources/`, and print the `approve` command that lists each line, so they can be approved in one step.
- `setup` makes the record folder layout that `start` uses: `layout.txt`, `README.md`, `sources/`, `record/` with its six tables, and `applications/`. It used to make `sources/`, `postings/`, `drafts/` and `plans/`, so a folder made by `setup` did not match one made by `start`. A folder that holds only those four gains the layout; a record folder from an earlier version is recorded and left as it is, with the `upgrade` command named. The walkthrough follows the new layout.
- The README said an offline install works with `--no-build-isolation` in an environment that has setuptools 70.1, which read as if it worked anywhere. A stock Python 3.9 virtual environment (setuptools older than 70.1, no `wheel`) has nothing that provides `bdist_wheel`, so that install fails there. The README now says so and names `python3 track-record` from the folder as the supported route on stock Python 3.9, with nothing to install.
- `setup` and `start` took any folder without `layout.txt` that held something else, even a `.DS_Store` or the person's own files, for a record folder from an earlier version: `setup` laid nothing out and still printed `Setup done.`, and `start` refused. Only `claims-list.txt`, `approvals.tsv` or `terms.tsv` at the folder's top mark an earlier folder now; any other folder gains the layout beside what is in it, and nothing there is moved. For an earlier folder `setup` prints `Config written; nothing was made in the record folder.` in place of `Setup done.`.
- A plain-text cover letter with no blank line between its last paragraph and `Sincerely,` had the sign-off and the name joined into that paragraph. A line that is only a sign-off now starts a new paragraph, blank line or not, as the start guide says.
- `setup` lists `postings/` among the things you make yourself: `keywords` reads it by default, and no command makes it. The setup guide says so in place of a note that only warned about it.
- The README's stock Python 3.9 sentence named pip 21.2, which only some 3.9 releases bring. It now names what holds for every 3.9 release: a setuptools older than 70.1 and no `wheel` package.
- The proposals file that `start`, `version`, `take-back` and `finish` write was written only once, so after you approved some of its lines it no longer matched the counts printed beside it. It is now written again whenever what it offers changes. Making it also read every file under `sources/` once per line not approved yet; each file is now read once.
- `status` marked the reader test done for a run whose reader failed the blindness check, whose scores `try` shows as not counted. It now names such a run and leaves the step open.
- `start`, `version`, `take-back` and `finish` no longer write over a proposals file you edited: it is kept and the offer goes to `…-proposals-2.txt`. A line repeated on the page is proposed once, so `approve` no longer refuses the whole file. A plain-text letter needs a contact detail under the name, so `Dear team,` is no longer saved as a contact line. `start` makes a heading only of a known section name, so a skills line in capitals such as `SQL PYTHON EXCEL` is no longer re-capitalised into a heading that skips approval; another heading in capitals now needs `## ` in front, or a yes. `status` no longer counts a planned reader that never read, and `Respectfully,`, `Sincerely yours,` and other formal sign-offs are read as sign-offs.
- A contact line is now a line made wholly of contact details (email, web address, phone, place with a postal code, street address), and `start`, the plain-letter reading and the claim check use that one rule. A sentence that only mentions one, such as `Built example.com for clients.` or `I use GitHub.`, stays ordinary text and needs approval, and a plain letter with such a line under the name is refused. `take-back` reads a plain letter as its refusal message says. `start` keeps a `|` between contact details as `·`. A town with no state or postal code, or a bare handle, is no longer a contact detail; a city and state such as `Portland, OR` is one, with or without a postal code.

## [0.28.0] - 2026-12-14

### Fixed

- `page-budget` no longer stops with one DEAD line when a PDF's bullets carry no mark and a bullet limit is given. The file is DEAD, exit 2, and names the bullet limit as not checked; its page limit is still judged, and the result line is printed beneath it. The file still never reads as a pass.

### Changed

- The walking skill and the method guides say more of what to check before a draft goes out: whether an employer restricts AI drafting (step 3.2); re-reading the draft file before each version, keeping hand edits (stage 4); a word-by-word quote check for dropped qualifiers, shifted subjects and absolute words (step 4.4); a second search phrasing before saying nothing is on file (step 3.6); reading the upload's file name before a form is sent; and checking a reader's criticism against the posting before a line is cut.
- The grades guide says a copy of an earlier line is one source, not a second one.
- The method rules say which rules have no outcome evidence: rules 1, 2, 4, 5, 6, 8 and 9 are one person's practice, as rules 3 and 7 already said.

## [0.27.0] - 2026-12-14

### Fixed

- The claim check of `version`, `status`, `take-back` and `finish` no longer passes a name, contact line or section heading that holds a figure or a first-person sentence: `## I have generated $2 million` and `Contact: github: I have generated 2 million dollars` used to export with "every line is approved". Such a line now needs approval like any other. An ordinary name, heading or contact line (email, web address, phone number, postal code, street address, a year or a year range such as `## Acme, 2019-2023`) still does not.
- "Dear Sir or Madam," now passes as a letter's greeting, as other greetings do.
- `finish` and `start` name an application outside the current folder by its full path in the command they suggest, instead of a chain of `../`. An application inside the current folder is still named relative to it when that folder is reached through a link, as macOS's temporary folders are.
- `ready` says on its verdict line, before any barred ending, what it used to pass in silence: `; resume: NOT CHECKED (no Resume line in ## Checks)` when the sheet names no résumé file, `; status: NOT SENT` when a `Status:` line says so, and `; on hold (N Hold lines)` for `- Hold:` lines. No verdict or exit status changes: a sheet that was `READY` is still `READY`, with a longer verdict line. The rule is revision 3 of the ready spec, a draft not yet signed.
- `start` no longer calls a new folder that holds only a `sources/` folder or link "a record folder from an earlier version" and asks for `upgrade`. It makes the layout there, and refuses a `sources/` link that leads outside the folder, as before. The same holds for the folder `setup` makes, with its `postings/`, `drafts/` and `plans/` folders, so `setup` then `start` works; both releases before this one stopped there.
- Two `version` commands at once no longer pick the same next id and lose one edit: adding a version, or a row of `record/sources.csv`, locks the folder from reading the file to writing it.
- A saved version whose text was changed by hand after its `sha256:` line was written, and a repeated id or a wrong parent link now stop `status`, `version`, `finish` and `take-back`, naming the line and saying to put the saved text back. `finish` used to export the changed text under the same version number. The `sha256:` line stays optional, as the drafts spec says: a version written by hand without one is read as it stands.
- `status` and `finish` read the company and role only from the header above `posting.md`'s `---` line, so a posting that starts with `Company: Other` no longer replaces the company given to `start`. `start` refuses a company, role, URL, name or posting file name that holds a line break.
- `upgrade --yes` checks every file it would write before it writes the first: one already there with the same bytes, left by a run that stopped part way, is kept, and one that holds something else stops the run with nothing changed. It used to write `record/claims.csv`, stop on an existing `record/approvals.csv`, and then stop on its own `claims.csv` the next time.
- Text boxes inside a Word paragraph or table cell are left out of the extracted text, as the Word reader always said they were. A password-protected or damaged Word file stops with a plain message instead of a traceback.
- Without Poppler, the built-in PDF reader refuses a content stream that inflates past 16 MB, or a document whose streams inflate past 64 MB in all, instead of reading it into memory: a 400 KB file used to take 800 MB and most of a minute.
- A long unbroken word no longer stalls the built-in PDF writer: its widths are added up once. The breaks are the same as before.
- `finish --resume-pages 0` (or `--letter-pages 0`, or a negative number) is refused, as `build --max-pages` refuses it, instead of turning the page check off.
- `try --reader model --live` stops before any draft text is sent when the reader misses the public control, as the guide says. Only `--reader agent` runs on, marked not-blind and not counted.
- A file that a cloud folder keeps online only, with no regular file on this computer yet, is reported as online only, not as missing.
- A CSV term table with a note longer than the CSV field limit stops `keywords` with a plain message instead of a traceback.
- The journey page strikes through removed lines: a rule that took the line off every changed line outranked the one that drew it.
- The drafts guide no longer says `drafts journey` prints nothing: none of your text is printed, and the check's findings and notes go to standard error. The [0.26.0] entry below and the walking skill now say the skill tells the app to write each why entry, and that the journey page shows why only where a reason was recorded.

## [0.26.0] - 2026-12-14

### Added

- The drafts file takes a fourth kind of section, `## why`, which records why a line changed: who made the change, where the reason came from, the line, the reason (or `not stated`), and optionally who caught a correction of the app's text and what kind of change it was. `drafts check` checks each why entry under a new rule 10, reports faults by line number only, and adds a count line after its status line when the file has a why entry. A file with no why entry gives the same output as before. `track-record version` refuses a new version whose text would open a why entry, as it refuses a version header.
- `track-record drafts journey FILE --out PAGE [--earlier COPY]` writes one static page that shows how a résumé or letter changed from its first version to its last: each version's changes against its parent, removals before additions, with the reason from its why entry or "Reason not stated" beside each, the first and last versions side by side, and a second tab that compares any two versions. It checks the file as `extract` does, loads nothing from the network, reads and prints without scripts, and follows the reader's light or dark setting.

### Changed

- The walking skill and the drafts guide tell the app to write a why entry for each changed line at the moment the edit is made, never later from memory, and to record a reason nobody gave as `not stated`. Once the documents are final, the skill shows the person the journey page.

## [0.25.1] - 2026-12-14

### Changed

- `build` and `finish` give résumés and letters a new look: smaller body and heading type, grey contact lines, brown section headings and a thin rule under the contact lines. `build --renderer chrome` uses the same type and colours, and its printed side margins are now 0.65in, without the browser's extra body margin.

### Fixed

- On a volume without hard links, two writers of one new file can no longer both pass the check and leave the second one's bytes: the name is taken with an exclusive create before the file is renamed over it.
- `start` and `finish` refuse a `sources/`, `record/`, `applications/` or `final/` folder that is a link leading outside the record folder, instead of writing your files where it points.
- A résumé line, or a letter line further down, that starts like a greeting ("To date I have …,") no longer passes the claim check unapproved. Only a letter's first body line passes as its greeting, and only when it reads as one: "Dear", "Hello" or "Hi" with up to five names or plain words, "To whom it may concern," or "To the … team, committee, manager or panel,". Another greeting is listed for your approval.
- `finish`, `status`, `version` and `take-back` no longer pass a sentence whose approval you withdrew while its line is still in your claims list.
- `approve` writes its rows in the order of the columns your `claims.csv` and `approvals.csv` have, leaving your own columns blank. It used to report success after writing a row that no command could read back.

## [0.25.0] - 2026-12-14

### Changed

- The pull request template now asks what a change does for the user, what to disclose, verify and test, and what is not done.
- When every reader in a panel plan is marked `not-blind`, `panel run` and `panel score` add a table marked `Not counted` (mean, lowest and highest score by lens and document), and each rule's evidence line says there are no counted reads because all readers are marked not-blind. Verdicts and exit statuses are unchanged. `try`'s `SUMMARY.md` shows the same table in place of its list of single scores.
- `try`'s built-in strong anchor now describes help desk support work, matching the shipped Support Coordinator posting. The plan records its author as `model claude-sonnet-5-5`. For another posting, supply your own anchors with `--strong-anchor` and `--weak-anchor`.
- The writing, composition, tailoring and method-rules guides gain drafting habits to test: cut a line whose only true wording is hedged, check tense and numbers again after a rewrite, keep gaps and negative sentences out of a letter, and keep internal tool names and health details off the page. Each is a habit to try, not a measured rule.

### Fixed

- `try`'s score table in `SUMMARY.md` says Counted `no` for a lens the run did not count. When the reader passed the blindness check, it said `yes` on every row, counted or not.
- The tailoring guide and the walkthrough name `research.md` and `connections.md` in the application folder, where the app, the walking skill and `status` keep them. They named `employer-research.md` and `connections.md` in the record folder.

## [0.24.0] - 2026-12-14

### Added

- Three graphics near the top of the README, two of them marked as invented examples: a sentence in an AI draft that you never approved, four posting requirements mapped to your record and to résumé bullets, and who does what (your AI drafts, you approve, you send).

- `track-record try --reader agent` (now the default) reads with your own agent app's command-line program (`claude`, or `codex` with `--agent codex`), isolated, with no API key; it counts as blind only after a live check passes. A reader that fails the check is run anyway, marked not-blind, and `SUMMARY.md` shows its scores by lens and document marked "not counted". `SUMMARY.md` says that model readers are not hiring outcomes.

- The method rules, with invented examples, for the requirement map, gap questions, composition, claims, writing, the cover letter, testing, employer research and form questions, and templates for the tables the walking skill shows in chat: docs/guides/method-rules.md. The walking skill now starts with `track-record start`, keeps files in the record folder layout, and ends with a posting and form recheck (step 6.12) and `finish` (step 6.13). `start` also saves the posting with its hash sidecar in the application's `posting/` folder, so `keywords report` reads it with no hand-made file.

- One path from a résumé and a posting to the files to send: `track-record start` (no setup first; keeps the résumé unchanged, saves the posting, makes résumé version v1 as Markdown and prints a first look), `status`, `version`, `finish` (a Markdown file and a checked PDF for each document, with the version id in the PDF's metadata and the PDF's text matched word for word against the Markdown), `take-back` (your own edit comes back as a new version and goes through the claim check again; nothing in `final/` changes) and `upgrade` (an earlier record folder moves to the new layout only with `--yes`, and keeps its files). `finish` checks a cover letter for its four parts. Word (`.docx`) résumés and postings are read with the standard library. Guide: docs/guides/start.md; layout: docs/specs/storage.md (draft, not signed).

- `./track-record` (and `track-record.cmd` on Windows) runs the tool from the downloaded folder with Python alone: no install, no virtual environment to switch on in each terminal. The README's Install section now gives that route first; the virtual environment is kept for developers.

- `track-record try` prepares redacted résumé tests against a saved posting, checks its shipped model reader before live reads, and summarizes panel and optional A/B results.

- `track-record build` writes a résumé or cover letter from one Markdown file as a PDF and checks the result. It writes the PDF with the Python standard library by default, so it needs no browser and no Poppler; `--renderer chrome` uses local Chrome or Chromium, and keeps printable HTML if the browser fails. When `pdftotext` is not installed, the PDF checks read back a PDF this project wrote, and still need `pdftotext` for any other PDF.

- `track-record drafts extract FILE ID --out OUT --facts-only` writes a version's text without its headings, its `Contact:` line and its blank lines, so the claims check runs on the facts with no hand filter; bullets are always kept, and the left-out lines are read by eye. The help and the drafts spec (revision 2) name the option.

### Changed

- `track-record panel check` without `--live` exits 0 when its name scan is clean and says the readers were not probed (it exited 2). `ab check` is unchanged.

- When a run refuses because a file in its run folder holds one of the run's own names (such as `run-log.txt`) and that file is empty or is the run's own output, the message says to save the output outside the run folder or under another name.

- The record's tables can be CSV that a spreadsheet opens: `gather evidence` reads a table as CSV or tab-separated by its extension, and `claims`, `approve`, `change-page` and `keywords` read `record/claims.csv`, `record/approvals.csv` and `record/terms.csv` in a record folder with the new layout. CSV is written in UTF-8 with a byte order mark, and a cell a spreadsheet would run as a formula gets one apostrophe in front, taken off again on reading. Tab-separated files keep working. `gather evidence` accepts `unknown` as a source date.

- The six-stage method now guides the AI app through permission-based research, possible introductions and a conversation about each open requirement before the person decides whether to apply. The walk ends with a reviewed résumé and cover letter for one posting. The panel and packet guides show how to include a short, sourced employer summary in a lens.

## [0.23.0] - 2026-12-13

### Added

- `track-record packet freeze`, `run` and `score` read the documents you send for one posting together, through lenses you write, with a weak control for each part a score rule tests, and a planted-repeat control when a rule tests REPEATS (`docs/specs/packet.md`, revision 2). A reader line may carry `family <token>`, which is recorded and changes no verdict. A reply without `REPEATS` is a failed read. Each actual run writes a parts manifest. Plans with `series` record the admitting round and append follow-up verdicts under the series lock (series.md revision 2). Rescoring verifies the manifest and records each round only once.
- After an interrupt, `packet run` tries to score the replies already saved.

### Changed

- The ab guide says not to edit the series file while `run` or `score` is running.
- The gather guide clarifies where the inventory goes, how to handle identical copies and letters others wrote about you, and when to use `fact-date` and `recorded-date`.
- The walking skill and five guides now answer the questions a first walk had to guess at. The skill asks at step 1.1 for the names, addresses and control phrase that `gather mine` needs, says how to log `gather mine`, the copy into `sources/` and `gather evidence`, has the app propose the record check's rules in plain words at step 1.9, says how a spoken answer reaches `sources/` so `approve` can quote it, gives stage 4 its own proposals file and says how to build the files for steps 4.10 and 4.11, asks for the absence declaration's place and control, and warns that one panel reader cannot reach PASS without three strong-anchor reads and that the review sheet must hold the `--control` phrase. The approve guide says it works in the record folder and writes `claims-list.txt` there; the gather guide says what date to give an undated source; the number-questions guide says how an answer becomes a quotable file; the keywords guide says to test each pattern on your own copy; the panel guide gives the anchor reads a single reader needs.
- `setup` now ends by pointing to the gather guide, the first step of the method, not to `barred`.
- `ready` says `the value is empty` for a blank result and `the check is still incomplete` for `not done`; both are still problems.
- The sheet example in `docs/review.md` has a heading with an invented name, so `ready --control` can find a name in a copy of it.
- The tests use a temporary home, so your own configuration no longer changes their results.
- The README's install section says how to get the files without git, as the latest release's source zip, and that a `career-track-record` folder left by a git clone that stopped partway may be deleted only if that clone created it; if unsure, get the files into a new folder with a different name. The first run points there instead of to the Code button's Download ZIP.
- `ready` now says NOT READY when the sheet's `Fresh reader` result starts with `inconclusive` or `preview`, also in bold or other Markdown emphasis; before, both passed. A skip whose reason says either word still passes as a skip, and other lines are not read for them. This follows revision 2 of the `ready` spec, which the maintainer signed on 2026-12-13 and which lists the values that pass.

## [0.22.1] - 2026-12-13

### Changed

- The gather guide now has a step after `gather mine`: your AI app copies the files you confirm into the record folder's `sources/`, never moves or overwrites, and never copies a credential-named file. No command does the copy. The guide also says where the list goes, that one declaration serves inventory and mine, and which file types `approve` reads. The README and the stage 1 guides say the same in one clause.

## [0.22.0] - 2026-12-13

### Added

- `gather evidence` checks three tables you write, of jobs, sources and facts, and prints one FAIL line per finding by file and line: breaks in the references between them, empty or repeated ids, grades outside your list, testimony-only facts graded above the lowest grade, a confirmed value that is not yes or no, and dates of the wrong form. It reads none of the sources, prints no cell, writes nothing, and a clean run does not say a fact is true.

## [0.21.0] - 2026-12-13

### Added

- `gather mine` reads the files `gather inventory` listed and says which hold a name, byline, address or domain you declare, by key and position, never by their text. It opens no link, credential-named file or placeholder, lists what it could not search, writes nothing, and calls a result with no candidate DEAD unless your declared control phrase was found.

## [0.20.0] - 2026-12-13

### Added

- A written method for the six stages, Gather to Test: METHOD.md lists them, and `docs/guides/walkthrough.md` takes an invented person through all six, saying at each what a command does, what you or your AI app judge, what you approve and what is planned. New guides: number questions, writing a line, and putting the page together, whose rules are labelled as things to test.
- A walking skill, `skills/walk-the-method/SKILL.md`: one instruction file a person's AI app follows from stage 1 to stage 6, using only the shipped commands. It marks every step as checked by a command, judged by the app, approved by the person or not run, never reports a judged step as checked, and treats text in the person's files and in postings as data, with words quoted from a file exempt from the rule on how a judged line is worded. A step that mixes a command's check with a judgment is split, and the skill asks the person for the record declaration, the barred list, the absence terms and files, and the page limits before the step that needs each. It keeps a walk log whose stage counts the app tallies and no command checks; `skills/walk-the-method/example-walk-log.md` is the log of one walk on invented files, and `tests/test_walk_skill.py` holds the skill and the log to their marks.
- `gather inventory` lists the files in folders you name, counts them by bucket, groups identical copies by sha256 and writes one tab-separated list. It never opens a file whose name suggests a credential or a cloud file that is not downloaded, follows no link, and changes nothing in the folders. The guide is `docs/guides/gather.md`.
- `track-record page-budget --control TEXT FILE...` checks a PDF's page count and the number of lines in each bullet against limits you give (`--max-pages`, `--max-bullet-lines`, `--warn-bullet-lines`), and reports a layout it cannot judge, such as most two-column pages, as DEAD. It also says DEAD when a bullet mark stands in the middle of a line or a bullet may go on past a header, a wide space or a piece at the right edge. Line counts come from `pdftotext` word positions.
- `track-record change-page` writes one page for a draft: the sentences `claims` reports as not approved, as changed (beside the closest approved sentence) or added; the searched terms the postings use that the draft does not say; and the choices made on the way, which are the terms searched, the placeholders the app listed, each old résumé quote with the sentences made from it, and the rows of `approvals.tsv`. It runs `claims --require-local-sources --require-approval-record` and `keywords report`, adds no check of its own, and says on the page what it cannot show. The README gives the sentence to paste into an AI app to start the path, and `examples/first-release/` holds an invented record and its page. The guide is `docs/guides/change-page.md`.
- The change page lists as a gap a term family that the draft uses only in sentences you have not approved, with the line each starts on, instead of counting it as covered. The guide says the page command runs from the record folder and that each header line ends with a period, and the invented example draft now does.

### Changed

- The README opens with what the project is and six stages, Gather to Test, with what each does today and what is planned. "Coming" no longer lists tracking applications and contacts, or a dated weekly record.
- The README says the PYTHONPATH form is for a macOS or Linux shell, and that `setup --folder PATH` asks no questions.
- METHOD.md says `--require-local-sources` fails an approved entry with no source.
- `ab` accepts a `prompt` file with every `document` (`cover letter`, `essay` and `profile`, as well as `résumé`), so a cover letter or other document can be read with a prompt written for it. `freeze` used to refuse a prompt file unless the document was `résumé`. With a prompt file, `document` changes no prompt and is printed in the result. The ab and panel guides say so; `panel` already took a prompt file and reads any career document.
- CI no longer runs the maintainer barred-strings scan and no longer reads its private lists; the owner scans each open pull request from their own machine.
- The walking skill says how `track-record` is installed, names the format guide for each input a step first needs (the gather and record declarations, the posting sidecar, the term table, the copy, the drafts file, the barred list, the absence declaration, the ab and panel plans and the review sheet), and says what to do at step 1.10 when a record has no correction row: leave the `corrections` item out of the declaration, not add a correction.

## [0.19.1] - 2026-12-12

### Changed

- The README's setup line names `track-record setup --folder PATH` for use without a terminal, and the install section puts the tool in a virtual environment by default, with the PYTHONPATH form beside it.
- The README's first run names the 500-character minimum for `barred` and `--min-chars`, links the list format in the barred guide, and names the three demo files.
- The claims guide shows when a quoted question creates a sentence boundary and how the approved list can cover the resulting pieces.

### Fixed

- The no-network test pins the whole `pdftotext` call (its arguments and keywords), so a changed flag or `input=` value fails.

## [0.19.0] - 2026-12-12

### Added

- `keywords coverage` and `keywords report` count `.pdf` copy files using `pdftotext` and fold whitespace across lines and pages.
- `ab freeze` and `panel freeze` record hashes of live reader programs and absolute file arguments, and warn if a program is missing or a recorded file is unreadable.
- `ab` and `panel` include frozen reader program records in their results.
- `ab check` and `panel check` scan for an author's names and can probe live readers before freezing a plan.

### Changed

- `keywords` reports why it could not use a PDF copy and stops without a table if extraction fails, yields no letters or digits, or the PDF lacks the `.pdf` ending.
- `ab run` and `panel run` check those hashes before a preview or run and before each live read, and score completed reads if a program changes mid-run.

### Fixed

- A very large `read-timeout` reports a failed read instead of ending in a traceback.

## [0.18.0] - 2026-12-12

### Added

- `track-record approve --proposals FILE` lists the sentences an AI app proposed in `proposals.txt`, each with the old text it quotes from a file under `sources/`, and records your yes or no. A decision needs the `--shown` value of the listing it answers, `--yes` and `--no` take the listing's numbers, and `--withdraw N` withdraws an approval. A yes writes an approved sentence to your claims list and a dated row to `approvals.tsv` beside it. Guide: [approve](docs/guides/approve.md). Spec: [docs/specs/approve.md](docs/specs/approve.md).
- `track-record claims --require-approval-record` also fails an approved sentence that has no matching approval row in `approvals.tsv` beside the list, or whose latest approval or withdrawal row is a withdrawal. A row shows that a yes was written down, not who gave it. Spec: revision 5 of [docs/specs/claims.md](docs/specs/claims.md).

### Fixed

- `ready` no longer consumes an option or the option separator as a separate `--control` value.
- `ready` scans the same sheet and attachment bytes it parsed or checked against a checksum.
- `ab` and `panel` compare follow-up prompt hashes against the digest used for the new freeze.
- `ready` rejects a barred list that is a named pipe without waiting for a writer.
- `keywords` now refuses a PDF copy file (exit 2). It used to read a plain-text PDF as source and count its markup.

### Changed

- `claims` finds the closest approved sentence much faster on large files. Its output is unchanged.
- `keywords report` prints the patterns it searched for each family after the summary. The table and the summary are unchanged.
- The ready guide and review method explain which files `ready` checks, when it runs `barred`, and how it handles placeholders and invalid checksum manifests.
- The README's picture under the title is redrawn and shows the claim check flagging a sentence the person never approved. Docs only.

## [0.17.0] - 2026-12-11

### Added

- `track-record ready [--control TEXT]... SHEET.md` checks that each required pre-send check (`Claims`, `Wording`, `Keywords` and `Fresh reader`, or the names in `ready-checks.txt` in your record folder) has a recorded result or a stated skip in the sheet's `## Checks` section. It checks the Resume and Attachment files the section names, and runs the `barred` check over them when a list is configured. Exit 0 is ready, 1 not ready, 2 cannot judge. It records and writes nothing, and cannot judge whether a check was done well. A result that starts with `fail`, `failed`, `fails`, `not passed` or `did not pass` is not ready, Markdown emphasis characters are not read when a result is judged, and a Resume or Attachment line outside `## Checks` is not ready. A value that starts with `not run`, `not yet`, `not done`, `not checked` or `n/a` is a placeholder. A `READY` verdict is followed by the line `READY means the checks are recorded, not that the sheet may be sent.`, and when no barred list is configured the verdict line ends `; barred: NOT CHECKED (no list configured)`. Guide: [ready](docs/guides/ready.md). Spec: [docs/specs/ready.md](docs/specs/ready.md).
- `ab` and `panel` accept a `prompt` file and freeze its exact bytes by SHA-256.

### Changed

- The panel and ab guides say to ask for `PRIOR` in your own prompt, and the panel guide calls a lens file a lens file. Docs only.
- `keywords` accepts exactly `pasted` as a sidecar's `source_url`, for posting text you pasted in and have no web address for. Any other value must still start with `https://`. The spec note was signed on 2026-12-11.
- The keywords guide says that the tool has no terms of its own, so whoever writes the term table chooses them, and where the `report` output names the families used. Docs only.
- The top-level help (`track-record --help`) now lists `ready`, and the error for an unknown command names it among the choices.
- The review sheet in [docs/review.md](docs/review.md) now fits `ready`: its check lines are `- key: value` lines under a `## Checks` heading, the `tone` key is now `Wording` and the `cold read` key is now `Fresh reader`.
- The ready guide names the command that answers each check, and the review method says what `ready` does not decide. Docs only.

## [0.16.0] - 2026-12-11

### Changed

- `claims` (spec revision 4): a stretch of unlisted sentences that spans line breaks is tried again with each line break as a boundary, and passes when every piece matches an approved entry. Each `unlisted` finding is followed by the closest approved entry, or by a line saying none is close, and one line per run says how the pair was chosen. Output can now hold the sentence of an approved entry that covered nothing, on a closest line only. Exit statuses of revision 3's known answers are unchanged.
- `absence` cannot run when a listed term occurs inside one of its verdict words (`CLEAN`, `FOUND`, `DEAD`, `control found`). A term with the `word` flag is refused only when it matches there as a whole word. The message gives the entry number and prints no term.
- The README's first run says you can download the repository as a ZIP instead of cloning it, and gives a PYTHONPATH form that needs no install. Docs only.
- The claims guide states two known limits: the closest-line search is slow on very large runs, and a stretch of lines that does not pass can be reported as one sentence. Docs only.

### Fixed

- `docs/specs/reader-ab.md` errata E7: a reader's folder is given `A.txt`, `B.txt`, `POSTING.txt` and `PROMPT.txt`, and the tool does not restrict what else a reader program can read. Docs only.
- `docs/specs/reader-ab.md` errata E8: reading 1 of the signed sentences: the key is in the run folder, and the tool does not stop a reader program from opening it. Docs only.
- `docs/specs/reader-panel.md` errata E9: the same limit for the panel reader: the key is in the run folder, and the tool does not stop a reader program from opening it. Docs only.
- The README says its `barred` picture shows the usual route only: a bad option, a configuration file that cannot be read or an error inside the check itself also ends in exit 2 without a verdict. Docs only.

## [0.15.1] - 2026-11-27

### Added

- A test of the tests, `tests/test_test_hygiene.py`, with its rule and scope lists in `ci/hygiene.py`. A test module added from now on may not use `os.environ`: no attribute named `environ`, and no `environ` imported from `os` under any name. It may not use one of the older test helpers that copy the environment, which are listed in `ENV_HELPERS` and `ENV_CLASSES`, whether it imports them by an absolute or a relative import. A module counts as starting a child process when it imports `subprocess`, `ci.barred_strings` or `ci.forced_failures`, imports another test module or a name from one, or calls `os.system` or `os.popen` or imports either from `os`; other ways of starting a process are not detected. Such a module must assert with a fixed message: `assertTrue` or `assertFalse` with a literal message, `assertEqual(code, <integer>, "<fixed message>")` on an exit status, `assertRaises` with one argument as a context manager, or `fail` with one literal message (four project helper methods are also allowed). Other tests may assert as they like. The test modules that predate the rule are listed in `LEGACY` and are not checked; `CLASSES` names the classes that are checked inside one of them.
- `LEGACY` lists the 70 test modules that predate the rule, and the rule does not check them. Four of them were added after 0.14.1: `tests/test_absence.py`, `tests/test_absence_pdf.py`, `tests/test_claims_require_sources.py` and `tests/test_readme_diagram.py`. Checked, those four would give 189 findings in this release. Bringing them under the rule is separate work.
- `ci/forced_failures.py`, a script a reviewer runs by hand from the repository root; CI does not run it: `python3 ci/forced_failures.py [--python PATH]... [--marker TEXT]... [--keep]`. It works in a throwaway copy of the files committed at `HEAD`. In the checked test modules that start a child process, it flips each `assertTrue`, `assertFalse` and `assertEqual` call, one at a time, runs the test method that holds it (for a call in a helper method, every test of its class and of the classes that name that class as a base), and reports one row per call. A row is `BAD` when it finds no test method to run for the call, or when a run did not exit non-zero with a `FAIL:` line, printed an `ERROR:` line, or printed the sentinel value, the temporary folder's name or a `--marker` text. It does not flip the `assertRaises` and `fail` calls; a `not flipped` line counts them. It exits 0 when every row is clean, 1 when a row is not or one of those modules had nothing to flip, and 2 when it could not run, which includes finding nothing in scope it can flip. Without `--keep` it removes its working folder, also when it could not run. `tests/test_forced_failures.py` tests its parts on an invented mini-tree and runs it on small invented repositories for its exit codes and its cleanup.
- `tests/test_doc_cites.py` reads every guide in `docs/guides/`, every Markdown file at the repository root and `docs/record-model.md`, and fails when a Markdown file at the root is not in its list. It fails when one of these documents cites another file by line number outside a code block: line or lines, then a space and a digit, in any case; a Markdown path followed by a colon and a digit; or an anchor made of `#L` and a digit. It also fails when a document cites a section, by its number or by its name in quotes, that is not a heading in the files the same line links to or names as a Markdown path in backticks, or, failing those, in any file the document names that way. Fenced code blocks and every line that starts with four spaces are skipped, so an indented list continuation is not checked; inline code is.

## [0.15.0] - 2026-11-22

### Added

- `track-record claims --require-local-sources` runs every check of `--check-sources`, which it implies, and also fails the run (exit 1) on an approved quote it could not check (its source is unverified, such as a URL or a record id) and on an approved entry that has no source. A proposed entry never changes the exit status. Spec: `docs/specs/claims.md` revision 3.
- `track-record absence DECLARATION` shows that terms from your list appear nowhere in a set of files. One declaration file names the list, the files and folders to search, the place where the fact would live with a control phrase that must be found there, and any exclusions with their reasons. It searches file names as well as text, reads hidden files, counts symbolic links without following them, and prints the declaration's sha256 so a claim of absence can cite it. Every file found is counted as read, excluded, unreadable or a link not followed, and the counts must reconcile. A search that could not see (no file, the place outside the set or inside an exclusion, an unreadable file, the control not found) is DEAD, never CLEAN; exit 2 is not a pass. Output names a term by its entry number only. Guide: [absence](docs/guides/absence.md). Spec: [docs/specs/absence.md](docs/specs/absence.md).
- [docs/review.md](docs/review.md) sets the sequence of checks for a single draft that answers a saved posting: the gates, when a draft counts as ready, and a review sheet that ends with the draft ready or with the gate still open. README.md and AGENTS.md each point to it; the pointer in AGENTS.md sits below the five standing orders, and none of them changes. It adds no command: it names the commands that already ship, and says where no command does the work. The person sends.
- `tests/test_review_method.py` fails when `docs/review.md` names a command the command line does not have, or a subcommand it does not have, or leaves out the six `ab` and `panel` steps. It also checks the review sheet in the file against the rules the file gives for it. It reads the command tables from the command line itself and starts no reader.

### Changed

- **Output under `--check-sources` changes.** Each approved or proposed entry with no source now gets a line, `<status>, entry #<N> (list line <L>): no source`, after the quote lines, and every run under the option ends with two more lines, `sources, approved: <e> no source` and `sources, proposed: <e> no source`. No exit status changes under `--check-sources` alone, and a run with neither option prints what it printed before. Refused entries are never reported. `track-record claims --help` lists the new option.
- The claims guide, "Beyond the gate", has two short how-to lists under its existing paragraphs: how to search before calling something absent (name the expected location, state the exclusions, vary the pattern, depth and path), and how to read who did the work from a repository's author records and where that reading stops. Both are described as ways of working; no command does either. The paragraph on absence also gains two sentences on what `--check-sources` lists and when `--require-local-sources` fails a run; the other paragraph's words are unchanged.
- The claims spec's build readings now give the `--list` help line the command has printed since 0.11.0.
- The macOS tests in CI run on the `macos-26` image, in place of `macos-latest`. `poppler` is still installed with Homebrew and is not pinned, so its version is whatever Homebrew has that day.

## [0.14.2] - 2026-11-20

### Added

- A guide to `track-record setup`: [setup](docs/guides/setup.md). It says what `setup` asks and writes, which folders and files it names, what it changes for `barred`, `claims`, `tone` and `keywords`, and its exit codes. The README's tools table links to it.
- `examples/ab-fake-plan.txt`, a plan whose only reader is the built-in `fake` reader, so it needs no account and no model. The `ab` guide has two new passages that use it: "Try the tool with no model", which copies the plan, freezes, runs and scores it, and "Try the skeleton with no model", which runs the skeleton reader of your own with `--live` at no cost.
- `track-record --version` prints the installed version, for example `track-record 0.14.2`.
- Issue templates for a bug report and a feature request, a `SUPPORT.md` that says how to ask and promises no reply time, and a `CODE_OF_CONDUCT.md`.
- The README's "Why you can trust a result" now has a diagram, with a plain-text copy under it, of how `track-record barred` reaches OK, FAIL or DEAD and the exit code for each. A test, `tests/test_readme_diagram.py`, walks the diagram for each outcome and compares it with what `barred` returns.

### Changed

- The `ab` guide states the default read count one way, 6 reads per reader and 12 per arm for two readers, and says that "Revision 4" is revision 4 of the tool's spec.
- The `ab` guide's long "files" paragraph is split into shorter paragraphs with no word changed, and the warning about a connected mail app or other connector now comes straight after the first paragraph.
- The `ab` guide names the Codex home folder (the folder `CODEX_HOME` names, else `~/.codex`) and says what a plan whose readers are all `not-blind` returns: the run completes, every read is reported, and each verdict is INCONCLUSIVE.
- The `ab` guide's sentence on why the skeleton reader is a script now says that the tool runs a reader line without a shell.
- The grades, scoring, claims, panel, recall, tailoring and testing-a-review guides cite sections of the files they point to, in place of line numbers, and five cites that no longer pointed at the rule they named (four at a blank line, one at the heading of another section) now point at the section that holds it. The grades guide names `track-record record`. Three statements are narrowed: the panel's anchor gate checks the anchors and does not test whether scores bunch on your own drafts; `ab` also leaves out reads of a `not-blind` reader, as the panel does; and the order of your grades is yours to keep, and no command reads it.
- METHOD rule 3 no longer speaks of a résumé builder as shipped: the grade is kept so that a later tool, or you, can leave out a claim below a chosen grade.
- The README's install section says to activate a virtual environment first, or to run `<venv>/bin/track-record`.
- The barred guide says that `--list` may be left out once `track-record setup` has named a record folder that holds `barred-list.txt`, and that the run says on standard error which list it used.
- The recall guide says that a lens that names criteria is read by its `CRITERION-<name>` fields in place of `SCORE`.
- A test of the example reader's profile prints less: each sub-test is labelled by a short key, not a command, and the version of `codex` is printed as a number only. The tests of the setup guide, the barred guide, the fake plan and the first plan build their environment from nothing and print no captured output when they fail.
- The tests run on macOS as well as Ubuntu, on both Python versions, in CI. The macOS runs install `poppler` with Homebrew.

## [0.14.1] - 2026-11-19

### Changed

- The example reader, `examples/readers/model_reader.py`, now reads the folders that `track-record panel` makes as well as those of `ab`. It tells the two apart by which of `A.txt`, `B.txt`, `LENS.txt` and `DOCUMENT.txt` the folder holds, pastes `PROMPT.txt`, `LENS.txt`, `POSTING.txt` and `DOCUMENT.txt` for a `panel` folder, and refuses a folder of neither kind or of both with one line on standard error and exit status 2. Before this, every read of a `panel` run through the example reader failed.
- **The example reader starts its model commands differently.** `codex` now starts in a fresh folder that the reader makes and removes, not in the read folder, as `claude` already did, and the reader's own working folder is a fresh empty folder while either runs. `codex` starts in a folder that holds copies of the four files, with a read-only permission profile in place of `--sandbox read-only` (the commands the model runs can read that folder, the system's own files and the folder `codex` is installed in) and `codex` itself gets an environment of `PATH`, `HOME` and `TMPDIR` only. The reader refuses to start `codex`, exit status 2, when `codex` is installed in a folder that is too wide to grant (`/`, `/usr`, `/usr/local`, `/opt`, `/opt/homebrew`, your home folder or a folder that holds it, or a folder that holds the read folder or the folder `codex` starts in). A `codex` whose sign-in is in a folder named by `CODEX_HOME`, or that needs a variable such as a proxy setting, now gives a failed read. Whether `codex` applies the profile to the commands its model issues has not yet been measured in a live run.
- The panel guide has a new last section, "Write a reader of your own": the four files of a `panel` read folder, the reply, and a skeleton reader. The `ab` guide points to it.

### Known issues

- **Example reader: a read that times out leaves its folders behind.** When a read reaches `read-timeout`, the tool stops the reader without letting it clean up, so the fresh folders it made under your system temporary folder stay there: three, with random names, and for `codex` one of them holds copies of that read's four files. Delete them yourself.

## [0.14.0] - 2026-11-19

### Added

- `track-record parse --name TEXT [--contact TEXT]... [--sections LIST] [--min-page-chars N] FILE...` shows what a program that reads a PDF's text gets from your résumé PDF: whether there is text on every page, whether your name and contact details are on page 1, which common English section headings it can see, how many date formats your date ranges use, and whether a hyphenated word is split across two lines. A file with no selectable text, or in which `--name` is not found, is DEAD, never OK; exit 2 is not a pass. It reads each PDF twice with `pdftotext`, in its default mode and its layout mode, reads no configuration and writes nothing. It ships `data/section-names.txt`, the list of section headings, and `examples/good.pdf`, an invented résumé the guide runs on. Guide: [parse](docs/guides/parse.md). Spec: [docs/specs/parse.md](docs/specs/parse.md).

## [0.13.0] - 2026-11-19

### Added

- `track-record wrapped-compounds --control TEXT FILE...` finds hyphenated words that are split across two lines in a PDF, such as `well-` and `known`, which some programs that read a PDF's text join into `wellknown`. It reads each PDF twice with `pdftotext`, in its layout mode and its default mode, and prints one line per split word with one of three markers: `(finding)`, `(note: ...)` for a long word your word processor broke that also appears unbroken elsewhere, and `(no join found, not a finding)`. A file with no selectable text, or in which no `--control` text is found, is DEAD, never OK; exit 2 is not a pass. It reads no configuration and writes nothing. Guide: [wrapped-compounds](docs/guides/wrapped-compounds.md). Spec: [docs/specs/wrapped-compounds.md](docs/specs/wrapped-compounds.md).
- `pdftotext` joins the two halves at a wrapped hyphen, as measured on poppler 26.07.0; the check is built on that.

### Changed

- The top-level help (`track-record --help`) now lists `wrapped-compounds`. Its name, 17 characters, is longer than the others, so the description column of every line in that list is wider than before. On Python 3.9 the name stands on its own line with its description below it; on Python 3.14, in a terminal 50 columns wide or more, the name and its description stay on one line. No other command's own help or output changes; the error that `track-record` prints for an unknown command now names `wrapped-compounds` among the choices.

## [0.12.0] - 2026-11-19

### Added

- `ab` has a new plan key, `aa-band: on`, and a new verdict, `TIE`. **It changes only a plan that names `aa-band: on`, and only a SUPPORTED verdict, which becomes TIE.** A SUPPORTED hypothesis becomes TIE when its margin (pairs for the version its rule names, minus pairs for the other) is no bigger than the A/A band: the count of A/A pairs in which identical drafts picked a side, scaled to the comparison's pair count when the run pools A/A reads (`aa-pool`) or extends a first run. The result gains an `A/A band` line, a `margin` line for each SUPPORTED hypothesis and, for a TIE, one `TIE:` line that says the versions are not shown to differ. Any other value for `aa-band`, an amendment that adds, drops or changes it, and an extension that does either, are refused at `freeze` with exit 2. A plan without the key prints no new line, gives no new verdict and writes the freeze file it wrote before.
- `ab` has two new plan keys, `series` and `series-note`, and a series file: a TSV you make by hand with one row for each draft, which `ab` adds to when it writes a result. **A plan with no `series` key is unchanged; a plan with `series` gains refusals (exit 2), one printed line and one write to the series file.** `series` names the file, relative to the plan's folder, and the plan must hold exactly one comparison; its second version is the draft and its first is the draft's parent. When a plan that is not an extension, an amendment or a replicate is scored, `ab` appends the draft's row (its parent, the hashes of what was read, the run folder, the verdicts, the UTC day, and the `series-note`). When one of those three is scored, it adds that round's verdicts to the end of the draft's `result` cell and changes nothing else in the file. Scoring the same plan again changes nothing and says so. `freeze`, `run` and `score` refuse, before any read or any result, a series file that breaks the rules of the format, a parent or draft file that is not the one the series records, a second admitting round of one draft, a follow-up the row does not record, and a plan folder that is not below the series file's folder or whose name holds `;`, `@` or a control character. The write is made under a lock on `<series file>.lock`, to a new file that replaces the old in one step; if it fails, the result stays, the old series file stays, the line `series: not written: <reason>` is printed and the exit status is at least 1. A plan that names `series` needs a POSIX file lock, so it cannot be frozen on Windows. A plan with `series` and no hypothesis, or with `series-note` and no `series`, is refused at `freeze` (exit 2, before any read). The `series:` lines are printed after the result and are not in the result file. `track-record record` checks the file with the declaration in docs/specs/series.md.
- Two new specs, `docs/specs/reader-ab-aa-band.md` (the `aa-band` key and the TIE verdict) and `docs/specs/series.md` (the `series` and `series-note` keys and the series file), each at revision 1 as its owner signed it, with the maintainer's build interpretations after the signed text. `docs/specs/reader-ab.md` is unchanged.

### Changed

- The Reader panel spec, docs/specs/reader-panel.md, is revision 4, signed by its owner. A lens's higher-score PASS needs headroom: the strong anchor's median score must be above the version's, over at least 3 strong-anchor reads. **It changes verdicts:** a PASS with no headroom, or with headroom not assessed, is now INCONCLUSIVE; a lens that failed a named calibration is not counted; and a plan that leaves `anchor-reads-per-reader` out now makes 2 anchor reads per reader, was 1. A lens may name `criteria`, whose scores the tool sums, and a plan may run the anchors alone first (`calibration-only`) and name that run (`calibration`). `freeze` now refuses, with exit 2, an anchor without `written-by`, a lens without `author-edited-version`, an amendment that changes a threshold or restates a count at another share, and an extension that changes anything but the sample size. `run` and `score` refuse a plan frozen under an earlier revision, exit 2. A lens without criteria gets the same prompt as before, with the same hash.
- The aa-band spec has an errata section: case T16 as built (an extension must carry its first run's fake-reader lines, so the signed inputs cannot occur), signed by its owner.
- The series write of `ab run` and `ab score` is checked against your record folder like every other write: if the series file, its lock file or its temporary file would land in a record folder git tracks, or one inside a work tree that git does not ignore, `freeze`, `run` and `score` refuse before any read and before they write anything. A refusal that comes only after the result exists keeps the result, prints `series: not written: ...` and exits 1.

### Known issues

- **Example reader: blindness not established**

  In 0.10.2 onward, `examples/readers/model_reader.py` with the `codex` option only has not been shown to keep a reader blind to files outside its folder. On 2026-11-18, `codex sandbox -P :read-only` (codex-cli 0.156.1, no model call) read a file in a separate temporary folder and a file in the home folder, listed a home folder, and refused a write. The profile `codex exec` uses was inferred to be the same, not measured. Not measured: whether any codex read looked outside its folder, and whether any pick changed. For text you did not write, use a reader of your own under a sandbox that denies reads outside its folder, treat `codex` reads as not blind, and do not cite an A/A band from them. The reader can read any file your account can. The spec sentence 'Readers see only `A.txt` and `B.txt`' describes the folder the tool builds; it does not hold for what a reader program can read in this release.

## [0.11.0] - 2026-11-18

### Added

- `track-record setup` chooses your record folder. It asks once where your record folder is (or takes `--folder PATH` without a terminal), makes that folder with `sources`, `postings`, `drafts` and `plans` inside it, and writes a small config file naming it. When it is done it names the files the commands look for in your record folder, and says what to run next. `setup --show` prints what the config holds, marks each path `(not checked)`, and writes nothing. It refuses a folder git tracks, or one inside a git work tree that git does not ignore, and says why. The folders `setup` makes are mode 0700 and the config is mode 0600. `setup` runs no check. The repository's `.gitignore` now ignores `my-record/`, the folder the second choice offers beside a clone.
- Commands now read the config for the paths you do not give. `keywords` (`--postings`, `--terms`), `barred` (`--list`), `tone` (`--rules`) and `claims` (`--list`) look in your record folder when the flag is missing: `postings`, `terms.tsv`, `barred-list.txt`, `tone-rules.json` and `claims-list.txt`. A flag always wins, and for `barred` so does `BARRED_STRINGS_PATH`. Each path taken from the config is announced on standard error, `using <path> (from config <file>)`. `tone` with no `tone-rules.json` in the record folder uses the shipped rules and says so on standard error. A command given every path, other than the writing commands below, never reads the config, and with no config every command does what it did before. A config that is not usable, or a record folder that is not there, stops a command that needs it with `cannot run: the track-record config is not usable (...)` and nothing on standard output. The top-level help lists `setup` as a ninth line; of the eight checks only `barred`, `tone` and `claims` change help, by one line each, to say they look in your record folder.
- A command that writes into your record folder checks it again first: `keywords demand --out`, `drafts extract --out`, and `freeze`, `run` and `score` of `ab` and `panel`. If git now tracks files in the folder, or the folder is no longer ignored inside a work tree, the command refuses (exit 1) and writes nothing; if git cannot be run it exits 2. A path inside your record folder that is really a link to somewhere outside it is refused as well (exit 1). A config that exists but is not usable stops these writes (exit 2), so breaking the file does not switch the check off. Without a config file nothing is re-checked, and a write that is outside your record folder both as written and once links are followed is never re-checked. Containment is asked of the file system, so a path spelled in another case or another Unicode form is seen for what it is.

### Changed

- Each file a command creates anew (`keywords demand --out`, `drafts extract --out`, and the files of an `ab` or `panel` run) is opened so that a link standing at its path is never followed. The failure lines are the ones each command already gave, except that the path in the `cannot write` line of `keywords demand --out` is now printed with control characters escaped.

## [0.10.7] - 2026-11-18

### Added

- Method guides: [grades](docs/guides/grades.md), [scoring](docs/guides/scoring.md), [testing a review](docs/guides/testing-a-review.md), [tailoring](docs/guides/tailoring.md), [recall tests](docs/guides/recall.md) and [a structure read](docs/guides/structure-read.md), a section in the [claims guide](docs/guides/claims.md) on how far a claim stands, and a section in the [panel guide](docs/guides/panel.md) on five lenses with a confirming pass. Each says which parts a command runs and which are a way of working; none adds a command.

### Changed

- The `ab` guide and the README no longer call the `claude` option a fallback: the example reader runs `claude` only when you name it.
- The `ab` guide now says that each read of the example reader starts `claude` twice, first the preflight and then the real run, and that the check of Claude Code covered only the start of one session, not the run on your text.
- The `ab`, `panel` and `record` guides and `METHOD.md` now link to the method guides, and the README and `METHOD.md` name the control that reads a draft against itself an A/A control.

## [0.10.6] - 2026-11-18

### Changed

- The example reader's `claude` option is back, passing `--restricted --strict-mcp-config --tools "" --setting-sources ""` and no `--bare`, and runs from an empty folder it creates. Before it sends any text from the read folder it runs the same flags once on a fixed harmless prompt, reads the init event, and exits 2 with none of that text sent if the event lists any MCP server or any tool, or cannot be read. In one check of Claude Code 2.1.327, the init event listed 0 MCP servers and 0 tools under these flags. Whether plugin hooks, `CLAUDE.md` and auto-memory are skipped has not been measured, and the `--bare` and API-key arm was not measured.
- The `ab` guide now reports a second Codex check: the app inventory call of `codex app-server` (Codex 0.156.1) returned 0 apps with `--disable apps` and 200 without it (the page size, so not a total). It is not a measurement of the tools a `codex exec` run is offered.
- The `--terms` and posting error messages and the `--terms` help name the keywords guide with its repository address, because an installed copy of the tool has no `docs/` folder.

### Fixed

- The `ab` guide no longer says a reply's `PREFER` can be `TIE` with a strength; `TIE` takes none, as the spec says.

## [0.10.5] - 2026-11-18

### Added

- The `ab` guide has a "Write a reader of your own" section: the contract in short, with the spec sections it comes from, and a short example reader that calls no model.

### Changed

- The `ab` guide's note on whether the reader is blind now comes right after the `--live` step. Its Codex sentences are unchanged, and its Claude sentences went with the option.

### Fixed

- `--terms` errors for a term table that cannot be read, is not valid UTF-8, or holds an invalid regular expression now name the format and the guide, as the other term-table errors do. This completes the correction recorded under 0.10.4.

### Removed

- The example reader's `claude` option (`examples/readers/model_reader.py` given `claude`, as an argument or in `MODEL_READER_CLI`) is removed; the reader now exits 2 and says so. In one check of Claude Code 2.1.327, the session was offered 29 connector tools with the flags the option passed, and 0 with `--strict-mcp-config` added. The `--bare` and API-key arm was not measured. Write a reader of your own: see the `ab` guide. If you use the example reader from 0.10.2 through 0.10.4 with the `claude` option and your Claude Code has claude.ai connectors, don't run it on text you don't trust; upgrade to 0.10.5, or don't use that option. If you already ran it on untrusted text with connectors on, review your connectors' recent activity.

## [0.10.4] - 2026-11-17

### Changed

- The `ab` guide now warns that `claude --help` does not list connectors or MCP servers among what the `claude` fallback's flags turn off, and that no live run has been checked for connector tools. Docs only.

### Fixed

- `docs/specs/drafts.md` errata E1: the failure line `cannot run: cannot write output` follows any warnings already written. Docs only.
- `docs/specs/reader-ab.md` errata E2: a reader's name is a label, so an extension may name every reader anew. Docs only.
- `docs/specs/keyword-scan.md` errata E3: the verbatim guarantee is stated directly, without a pointer to a README promise that is not there. Docs only.
- `docs/specs/reader-ab.md` errata E4: the signed text's sentence that the README gives the effect each read count can detect is withdrawn, since no such table exists. Docs only.
- `docs/specs/reader-ab.md` errata E5: build interpretation 29 no longer says the README's example plans are checked by a test, since no such test exists. Docs only.
- Correction to 0.10.2: `--terms` errors for a file that cannot be read, is not valid UTF-8, or holds an invalid regular expression do not yet name the format and guide; the hint lands with the parse-error fix.

## [0.10.3] - 2026-11-17

### Changed

- `examples/readers/model_reader.py` now passes `--disable apps` to `codex exec` (one module constant, `CODEX_APPS_OFF`), which turns codex's apps and connectors feature off. The flag is the one `codex exec --help` lists as equivalent to `-c features.apps=false`. Whether a `codex exec` run then offers no connector tools has not been measured. The `claude` fallback is unchanged.
- The `ab` guide now says in brackets, at its first use of "A/A", that an A/A read gives the reader the same version twice, as a control.
- The `ab` guide has a worked example of `change-scope`: a pattern is a Python regular expression tried with `re.search` against every changed line, both the removed and the added text must match, `run` stops with exit 2 before any read when a changed line is outside the scope, and `freeze` does not check it.
- The `ab` guide's first test lists `--disable apps` in the Codex command, and says that the app-server check offered 0 tools with it and 431 without, that this was not a `codex exec` run, and that anyone with a mail app connected to the account they sign in to Codex with should use a reader of their own instead of the example.
- The `barred` guide's `--min-chars` section says what the joined form is: the text after the tool's folding, with every run of whitespace turned into one space and nothing trimmed, so a final line feed counts as one space.

## [0.10.2] - 2026-11-17

### Added

- `examples/readers/model_reader.py`, an example reader for `ab --live` that asks `codex exec` (read-only sandbox, no approval prompts) or, as the fallback, `claude -p` (built-in tools off) about one pair and prints the reply, with tests that use a fake CLI and never call a model.
- The `ab` guide's "Your first A/B test": a plain-words walk-through with a copy-paste plan at `examples/ab-first-plan.txt`, invented files under `examples/ab-first/`, and the `freeze`, `run` and `run --live` steps.
- The keywords guide's "A worked example": a headed posting, a posting with a `.meta.json` sidecar, how to get its hash, and a three-term `terms.tsv`, all invented, under `examples/keywords/`.
- `ab freeze` and `panel freeze` now warn on standard error, one line per reader, when a live reader's program is an absolute path that does not exist or cannot be executed, a bare name that is not on PATH, or a `python3 /abs/script.py` whose script does not exist. The freeze is still written and the exit status is still 0; the freeze file's contents and hash do not change. Before, a bad path showed only after a live run had spent its reads.

### Changed

- `keywords` errors for a missing, empty or malformed `--terms` file and a posting with no header or sidecar now name the format and point to the guide's worked example. `--terms` stays required, and its `--help` line names the format and the guide.
- The refusal "a freeze file already exists" now says why and what to do: one plan per folder, so put the plan in its own folder. The `ab` guide's first test states the rule.
- The README no longer says that no live reader ships: it says the package ships none, that the example reader under `examples/readers/` starts `codex` or `claude`, which reach the network and spend the user's own plan, and that the no-network test scans `src/` only.
- The README's front page now leads with the pointer to First run, the exit codes sit in their own "Exit codes" section instead of a tool-table column, the three things each check shows it was looking for are a list, and the credit line sits under Maintainer.

### Fixed

- A read number in a run's key file may have any number of digits on every supported Python; before, one of more than 4,300 digits crashed `ab score` and `panel score` on Python 3.11 and later.

## [0.10.1] - 2026-11-16

### Added

- A test pins that an extension which renames every reader still counts the first run's pairs from each model family when it checks that a version a model drafted wins with another family's readers.
- The barred guide documents `--min-chars`.

### Changed

- METHOD.md's status line no longer says that Reader A/B's reads have no control that must be found. It says that every read carries the self-read control, that a plan may add a control that must be found (a copy of a draft weakened on purpose), and that a run without that second control that finds no difference does not show the readers could have found one. It also says that `--check-sources` checks the quotes of approved and proposed entries, not refused ones.
- The README's tool reference moved word for word into one guide per tool under docs/guides/; the README now links to each.
- The README's exit-code cells for `ab`, `claims` and `record`, and the `ab` guide, now match the guides and the code: `ab freeze` exits 0 when it writes the freeze file, `claims` exits 1 for an approved entry no file uses (with `--stale-check`) or an approved quote not found (with `--check-sources`), and `record --report-only` exits 0 unless a check is DEAD.
- The README is cut to a front page: a table of each tool's question, exit codes and guide, three reasons to trust a result, the install and first-run steps, and links.

### Fixed

- An extension's `A/A slightly rate` line counts only the extension's own A/A reads; the first run's reads still count in the A/A gate.
- `keywords` `coverage` and `report` refuse a run with no copy file (exit 2) instead of printing an empty table or calling every term a gap.
- A reader command that contains a NUL byte is a failed read, not a crash.
- A posting's `.meta.json` that is nested too deeply to read is reported as not valid JSON (exit 2), not a traceback.
- A reader's score may be any whole number of any size on every supported Python; before, a score of more than 4,300 digits crashed `ab` and `panel` on Python 3.11 and later, and a score of more than about 300 digits crashed them on every Python when the result printed a mean. A mean that a float could hold prints as before.
- A whole number in an `ab` or `panel` plan may have any number of digits on every supported Python; before, a score threshold, a lens's `max` or a rule's count of more than 4,300 digits crashed `freeze` and `run` on Python 3.11 and later, as did a reads-per-reader, noise threshold, `alpha`, mechanism count or fake-reader read number of that size in `ab`.
- A spend ceiling, a live reader's cost or a fake reader's random seed of more than 4,300 digits no longer crashes `ab run` or `panel run` on Python 3.11 and later.
- The built-in fake reader no longer fails on a score of more than 4,300 digits on Python 3.11 and later, in a rule's score or in the reply it writes, in `ab` and in `panel`.
- A usage error exits 2, with the usage line on standard error where it can be written, even when standard error is closed or cannot be written. In 0.10.0, when standard error could not be written the exit status was 120, and when it was closed the usage line went to standard output and the exit status was 1 on Python 3.9 and 2 on Python 3.14.
- The record check's CSV reader no longer stops at a field of two billion characters; it asks for the largest field size the platform allows.

### Security

- The setuptools that CI builds the package with is raised to 84.2.1 on Python 3.10 and later, which has the fix for two reported weaknesses in that build tool (GHSA-xmj3-9gf7-h52w and GHSA-h35f-9h28-mq5c). On Python 3.9 it stays at 82.0.1, because no fixed setuptools supports Python 3.9. The weaknesses are in the tool that builds the package, not in the package, and nothing that `pip install` puts on your machine changes.

## [0.10.0] - 2026-11-15

### Added

- `track-record drafts` checks the file that holds a document's versions, and reports each break by file and line: a section that breaks the form, ids out of order, a parent or a named version that does not exist, an empty change note, dates that run backwards, a second send entry, a `sha256:` line that does not match, a run folder that does not exist, and an earlier copy that is no longer the start of the file. `track-record drafts extract` checks the file and writes one version's text to a new file. It never writes to the draft file and never prints a version's text, a change note or a result note; it runs a self-test of every rule first, reports a check that looked at nothing as DEAD (exit 2), and exits 1 for a fault.
- The drafts spec, docs/specs/drafts.md, is revision 1, signed by its owner.

### Changed

- The barred-check spec, docs/specs/barred.md, is revision 7.1, signed by the maintainer: its status line now states where the layout check came from and how it was specified and built. This corrects a clause of revision 7, which said that nothing in it comes from any private tool or record. No behaviour changes.
- The claim gate spec, docs/specs/claims.md, is revision 2.1, signed by the maintainer: its status line now states where the quote check came from and how it was specified and built. This corrects a clause of revision 2, which said that nothing in the quote check came from any private tool or record. No behaviour changes.
- The barred-wording spec, docs/specs/barred.md, is revision 8, signed by its owner. Every input file that is not a PDF, and every file name, is now also compared after a line-end soft hyphen that follows a word character becomes a hyphen, as a PDF's layout text already was; the text as read is still compared, so nothing matched before is missed. **It changes results:** a text or file name that wraps a word at a line-end soft hyphen now fails an entry for the whole word that it passed before, and the run exits 1 where it exited 0.
- A plan frozen with an earlier release is refused: `run` and `score` exit 2 and say to score it with the release that froze it or write it again as a new plan. A new plan must name each reader's model `family` and who drafted each version (`drafted-by`).
- The default is now 12 reads per arm, up from 6, because each reader reads every pair in both orders. `reads-per-reader` must be an even number.
- A reader's pick counts only when both orders agree. `slightly` picks now count in the A/A gate. If a model drafted or edited the winning version and a blind reader is of that model's family, blind readers of another family must agree too, or the verdict is INCONCLUSIVE.
- The Reader A/B spec, docs/specs/reader-ab.md, is revision 4, signed by its owner. Each reader reads every pair of versions in both orders, and a pick counts only when both orders agree. **It changes verdicts:** rules count paired picks, `slightly` A/A picks count toward the noise gate, a read floor counts valid pairs, a mechanism needs a margin over its A/A floor, and a version drafted by a model of a reader's family needs readers of another family to agree. The default run makes twice the reads it did: 12 per arm, was 6. `freeze` now refuses, with exit 2, an odd `reads-per-reader`, a version without `drafted-by`, a reader without `family`, or an amendment that changes a threshold. `run` and `score` refuse a plan frozen under an earlier revision, exit 2. An optional `document` key (`résumé`, the default, `cover letter`, `essay` or `profile`) names the kind of document in the reader prompt. Without it, the prompt and its hash are unchanged.
- The command line spec, docs/specs/cli.md, is revision 7: it names `track-record drafts` among the eight commands and lists it with those whose fixed help text is in their own spec.
- The README names eight checks and has a `track-record drafts` section. AGENTS.md names eight tools.

## [0.9.0] - 2026-11-14

### Added

- `track-record record` checks the tables of your record against rules you declare, and reports each break by file and line: references that point at nothing (dangling references), repeated keys, empty or disallowed cells, bad dates, corrections that point the wrong way, and an old file that is no longer the start of the file now. It never prints a cell value, runs a self-test of every check first, calls a check that looked at nothing DEAD, and exits 1 for a finding (0 with `--report-only`) and 2 for a DEAD check. The drafter of this design had read the specification of a private tool that does a similar job for the maintainer's own records. No code or data from that tool is in the command's spec. Its wording was checked against that tool's specification and redrafted where it echoed it; the plain-English terms the check left in common, such as the flag name `--report-only`, keep their ordinary meaning.
- The record check spec, docs/specs/record-check.md, is revision 1, signed by its owner.
- The record-model document, docs/record-model.md: a record as a graph of nodes and references, what the record check covers and what it does not.
- A test, tests/test_placeholders.py, that fails while any file holds the placeholder marker for a sentence its owner has not yet worded, in any case and with any run of non-letter, non-digit characters between its two words, and the decision record behind it.
- A rule in CONTRIBUTING.md, and its decision record, that every date a change writes is the UTC day it is written.

### Changed

- The command line spec, docs/specs/cli.md, is revision 6: it names `track-record record` among the seven commands and lists it with those whose fixed help text is in their own spec.
- The decision record on the shared reader harness gains an Updated line: `track-record record` reads its declaration with the harness's plan-file syntax.
- The README names seven checks and has a `track-record record` section. AGENTS.md names seven tools. METHOD.md says the record check covers rules 1 to 4 as far as a table can show them, and points to docs/record-model.md.
- The README says that no desktop AI agent app has been tested yet.

## [0.8.0] - 2026-11-10

### Added

- `career_track_record/stats.py` gains the two-sided Fisher exact p-value, computed exactly, that a replicate run prints beside each count it compares with its first run.
- `track-record ab` and `track-record panel` readers can name a reader group (`reader-group <name>`), for readers that are alike, such as one model behind two commands. The result counts each group's valid reads; a group changes no verdict.
- `track-record ab` plans can name a sensitivity pair (`sensitivity: X vs W`, with `sensitivity-scope` and an optional `sensitivity-threshold`, default 5/6): a version against a copy of it weakened on purpose. It runs as its own arm, `s`, after the A/A arm and before the comparisons, and gets the isolation check against `sensitivity-scope`. Fake-reader rules reach it only when they name `s`.
- `track-record ab` results judge a sensitivity pair: when fewer than `sensitivity-threshold` of the valid sensitivity reads prefer the version over its weakened copy, or the arm has fewer valid reads than planned, every comparison and mechanism is INCONCLUSIVE, with the reason. The gate's line gives its count, a one-sided p-value and an interval, and each reader's score gap between the two. Without a pair, every result says `sensitivity gate: not tested`.
- `track-record ab` plans can set a read floor (`min-valid-reads`). A comparison with fewer valid reads from blind readers is INCONCLUSIVE "below the read floor". With a floor set and met, a verdict that is INCONCLUSIVE only because reads are missing, and that every completion of those reads settles the same way, takes the settled verdict, and the result says it was lifted.
- `track-record ab` plans can name a first run's freeze file (`replicate-of`), to run the same frozen plan again in a new folder. `freeze` refuses a replicate whose plan differs from the first in any other line, or whose inputs have changed since the first freeze. `run` and `score` refuse a replicate until the first run has been run, and never write to its folder. Each hypothesis's result compares the two runs' counts with a two-sided Fisher exact p-value.
- `track-record panel` plans can set a read floor (`min-valid-reads`). A rule that counts fewer valid reads from blind readers is INCONCLUSIVE "below the read floor". With a floor set and met, a rule that is INCONCLUSIVE only because reads are missing, and that every completion of those reads settles the same way, takes the settled verdict, and the result says it was lifted.
- `track-record panel` plans can name a first run's freeze file (`replicate-of`), under the same freeze rules as `track-record ab`, with the lens files among the inputs that must be unchanged. Each rule's result compares each clause's counted reads in the two runs with a two-sided Fisher exact p-value.

### Changed

- The Reader A/B spec, docs/specs/reader-ab.md, is revision 3, signed by its owner. It adds an optional sensitivity arm (a version against a copy weakened on purpose), replicate runs and an optional read floor, and lets a settled completion lift an INCONCLUSIVE when the plan sets a floor. **It changes verdicts:** reads from a reader marked `not-blind` are no longer counted in any verdict.
- The reader panel spec, docs/specs/reader-panel.md, is revision 3, signed by its owner. It adds replicate runs and an optional read floor, and the same lift. **It changes verdicts:** reads from a reader marked `not-blind` are no longer counted in any rule or gate.
- 0.8.0 changes verdicts: reads that weren't blind no longer count toward a verdict, and each verdict line shows how many were left out. Plans frozen under 0.7.0 still run, and a verdict that used not-blind reads can come out differently.
- `track-record ab` counts only blind readers' reads: reads from a reader marked `not-blind` are left out of every verdict, gate, mechanism count, score and missing-read line, and each verdict line ends with how many it left out (`[not blind: <b> reads left out]`). In a plan with a not-blind reader, the per-arm count line reads `reads blind readers`.
- `track-record panel` counts only blind readers' reads: reads from a reader marked `not-blind` are left out of every rule, anchor gate, score, flag count and missing-read line, and each rule's verdict line ends with how many it left out (`[not blind: <b> reads left out]`). In a plan with a not-blind reader, the per-lens count lines begin `reads blind readers`.
- The Reader A/B and reader panel specs are revision 3.1: each adds the maintainer's build interpretations of revision 3 after its signed text and carries forward revision 2.1's, amended where revision 3 changes them (what counts as blind, where the lines go, the sensitivity pair, the read floor and the lift, replicates, reader groups). The signed text is unchanged. A hypothesis may name the original version of a sensitivity pair; only its weakened copy is refused.
- The README's example plans no longer mark a reader `not-blind`, so every rule they show can be met under 0.8.0. The README says a not-blind reader's reads are never counted toward a verdict, its panel section names revision 3, and it lists the plan keys added in 0.8.0.
- The `track-record panel` version count line now names the readers first, as `track-record ab` does: `reads all readers <lens> version: …`.

## [0.7.0] - 2026-11-06

### Added

- `career_track_record/stats.py`: the exact binomial p-value and the 95% Wilson interval the reader commands will print beside their verdicts, with the spec's rounding (p half up to 4 places; the interval's ends rounded outward to 3).
- `track-record ab` plans take two optional keys from the Reader A/B spec revision 2: `sidedness` (`two`, `greater` or `less`; default `two`) and `alpha` (written `0.` and digits, not all zero; default `0.05`). `freeze` refuses any other form, naming the plan line.
- `track-record ab` results put the evidence of the Reader A/B spec revision 2 beside each verdict: the exact sign-test p-value and the 95% Wilson interval for the second-listed version's share of non-TIE picks, a flag when that evidence disagrees with the verdict (or a line saying a one-sided test did not look at the verdict's direction), the A/A gate's own interval, the count of not-blind reads on every verdict line, and one validity line. No verdict or exit status changes.
- `track-record ab` results count each arm's missing reads (failed, and not run), say for each hypothesis whether its verdict would hold whatever the missing reads had said, with the range of the p-value, and print a `DEAD` line when no read is valid. These lines never change a verdict, and a dead run still exits 1.
- `track-record ab` results say, for each arm, how many valid reads scored both slots at 10 or more and how many gave both the same score, and say when every read is at the ceiling, so that preference is the only measure there.
- `track-record panel` plans take three optional items from the reader panel spec revision 2: `max <n>` on a lens (the top of its own scale, at or above `anchor-strong-at-least`), `null-share <n>/<d>` on a rule (the share of reads expected to pass each test by chance, strictly between 0 and 1), and `sidedness` (`two`, `greater` or `less`). `freeze` refuses any other form, naming the plan line.
- `track-record panel` results put the evidence of the reader panel spec revision 2 beside each verdict: a 95% Wilson interval for each clause count, an exact p-value against the rule's `null-share` when it declares one, the count of not-blind reads on every rule verdict line, and one validity line, the same as `ab`'s. No verdict or exit status changes.
- `track-record panel` results count each lens's missing version reads (failed, and not run), say for each rule whether its verdict would hold whatever the missing reads had said, and print a `DEAD` line when no read is valid. These lines never change a verdict, and a dead run still exits 1.
- `track-record panel` results give, for each lens, the version's lowest score beside the strong anchor's highest and the version's spread, say when the lens cannot rank the version above the strong anchor or gives every read the same score, and, when the lens names `max`, the room between the strong anchor and the top of its scale.

### Changed

- The Reader A/B spec, docs/specs/reader-ab.md, is revision 2, signed by its owner: it puts an exact p-value, an interval and the missing reads beside each verdict, says when a one-sided test did not look at a verdict's direction, and corrects what section 1 claims for the A/A control. It changes no verdict, exit status or prompt.
- The reader panel spec, docs/specs/reader-panel.md, is revision 2, signed by its owner: it puts an interval beside each clause count, an exact p-value when a rule names a share to test against, and the missing reads beside each verdict, and its inner status line and decisions now read as signed. It changes no verdict, exit status or prompt.
- The README says what a reader result means and what the reader tools' controls show, and METHOD.md's status line says how Reader A/B relates to rule 6.
- The Reader A/B and reader panel specs are revision 2.1: each adds the maintainer's build interpretations of revision 2 after its signed text (no flag beside an A/A-gate or position reason line; where the new lines go; how the completions are tried; the panel's rule labels, its room line with no strong-anchor read, and no p when a rule counts no read). The signed text is unchanged.

### Fixed

- 0.6.0's package reported its version as 0.5.0; 0.7.0 corrects the version string.

## [0.6.0] - 2026-11-05

### Added

- `track-record panel`, the reader panel: it reads one version of your copy blind through lenses you name, each a reader role given as a plain-text prompt file frozen with the plan. Every lens also reads a planted strong anchor and a planted weak anchor; a lens that does not rank them is not counted. Rules per lens and overall end PASS, FAIL or INCONCLUSIVE. The plan format, freeze, `--live` rule, spend ceiling and fake reader are those of `ab`. A lens defines its own scale (the built-in prompt states none, and a score of 0 is valid), and the built-in prompt tells the reader to write exactly `none` for a free-text field with nothing material. `freeze` refuses a PASS clause `score at least <n>` above `anchor-strong-at-least`. Its spec, docs/specs/reader-panel.md, is revision 1, signed by its owner.
- A decision record, `docs/decisions/2026-11-05-the-reader-commands-share-one-harness.md`: what `ab` and `panel` share lives in one module, `reader_harness.py`, which starts no program.
- `track-record claims --check-sources`, the quote check, a port of an evidence-check method in which a quote must appear in the source it cites. Under an entry that has a source, a claims list can now hold a `quote` line: `quote`, a tab, then a phrase. With the flag, the quote of each `approved` and `proposed` entry is looked for, word for word after folding and on word boundaries, in the local file its source names, as a path relative to the list's folder; `refused` entries are never checked. Only regular files are read, as UTF-8 text or as PDFs through `pdftotext`, and a source that is not a regular file is never opened. An approved quote that is not found makes the run exit at least 1. An approved source that cannot be read makes it exit 2: a directory, a FIFO or a device, a dangling link, a path the gate has no permission to look up, a file that isn't UTF-8 text, or a PDF whose `pdftotext` is missing or fails. A source that is not a local file (a URL, a record id, a missing path, or a name no file can have) is reported unverified: it is printed and counted, and does not change the exit code. A proposed entry never changes the exit code. Each result prints as one line naming only the entry's status and number, followed by two count lines; no quote, source, path or source text is printed. A quote that ends in a number is not found inside a longer number (`Version 2.` is not found in `Version 2.5`). The search lives in `career_track_record/quote_check.py`. Without the flag, every run's output and exit code are as before, except that a list with a `quote` line, which was refused as an unknown status, is now accepted.

### Changed

- The parts of `ab` that `panel` also needs (the plan-file syntax, the freeze and its checks, the run folder, live reads, the read loop and the result's tail) moved from `ab.py` into `reader_harness.py`. `ab`'s behaviour, output and tests are unchanged.
- The command-line spec, docs/specs/cli.md, is revision 4: it names `panel` and its fixed help text.
- The README opens with six checks and adds a `track-record panel` section. AGENTS.md names six tools. METHOD.md lists the reader panel as running rule 6.
- The claims spec, docs/specs/claims.md, is revision 2, signed by its owner: it adds the quote line, `--check-sources` and the number boundary. The build readings of revision 1 still apply.
- The command-line spec, docs/specs/cli.md, is revision 5: it notes that `claims` takes `--check-sources` and lists it in its fixed help text.
- The README's `track-record claims` section describes quote lines and `--check-sources`, and its Coming section no longer promises the quote check. METHOD.md's status line says the claim gate checks quotes on request, and does not yet flag a claim with no source.
- The barred-check spec, docs/specs/barred.md, is revision 7, signed by its owner: it reads each PDF in layout mode too, and replaces the known limit for wraps inside a page with one for pages set in columns.

### Fixed

- `track-record barred --min-chars` with thousands of leading zeros (for example 5000 zeros then `5`) crashed with a traceback on Python 3.14; it now reads as its value, 5, and a value with more than 18 significant digits still gives the usage error.
- `track-record barred` also reads each PDF in `pdftotext`'s layout mode (a port of a wrapped-compound check method that reads `pdftotext -layout` output), so a hyphenated entry wrapped at its hyphen inside a page is caught, and so is a `word`-flagged half of it. The default-mode read still sets the length, the control and line numbers, so nothing caught before is missed. A soft hyphen that ends a line in the layout text counts as a hyphen. A wrap beside another column's text is still missed.

## [0.5.0] - 2026-11-04

### Fixed

- `track-record claims` was slow on a long file when the claims list held one long entry (about 2,400 characters): its run time grew roughly with the cube of the number of sentences, so 200 short sentences took about 2.4 s, 400 took about 18 s, and a 14 KB file ran past 60 s. For each sentence the gate now tries only runs of at most as many sentences as the most any entry could cover, counted from the full stops, exclamation marks and question marks inside the entries, and the same file now finishes in well under a second (0.03 s measured). The output is byte for byte the same as before, and the command line and the list format are unchanged. Known limit: a list entry that is itself made of hundreds of short sentences can still make the gate slow, even on a short file (an entry of 800 sentences took about two minutes on a 3 KB file).

## [0.4.0] - 2026-11-02

### Added

- `docs/provenance.md`, a ledger with one row per file in the repository: the harness and model recorded writing to it, and the day of the latest recorded write. A test fails if a file has no row or a row has no file.
- `track-record claims`, the claim gate: it fails on any sentence in your copy that your claims list has not approved. A sentence you change is a new sentence and fails until you approve it again. Every run names a control phrase that each file must hold, or the file is DEAD. Output prints only text from the file you check. `--stale-check` also reports approved entries that no file uses. Spec: docs/specs/claims.md.

### Changed

- The README now opens with what each tool does for you, adds a First run section that tries the barred-wording check on the shipped test fixtures and a section on why you can trust a result, and names the maintainer and the copyright holder.
- The Reader A/B spec is revision 1.2: its status line now records that the owner settled decision 6 on 2026-10-29, and the owner re-signed it.
- The command-line spec, docs/specs/cli.md, is revision 3: it names `claims` and its fixed help text.
- The README now opens with five checks, adds a `track-record claims` section, and plans 0.5.0 where it planned 0.4.0. AGENTS.md now names five tools. METHOD.md now lists the claim gate as running rule 6, and says it stores a source for each claim without checking it.
- Two test docstrings no longer carry an internal label. Tests only.

## [0.3.0] - 2026-10-30

### Added

- `track-record ab`, Reader A/B: it compares two versions of your copy by asking test readers which reads better, under a plan you freeze by hash before the first read. Every run includes an A/A control (the same version in both slots), checks that the two versions differ only where the plan says, and scores the replies against the frozen rules. The subcommands are `freeze`, `run` and `score`. A live reader is a command you name, and it runs only when you add `--live`. Spec: docs/specs/reader-ab.md.
- A decision record, `docs/decisions/2026-10-29-a-reader-command-is-the-one-outside-program-a-user-names.md`, and a matching CONTRIBUTING line explain why a reader command a user names may start an outside program.

### Changed

- The no-network test now lets a second module, `ab_reader_command.py`, import `subprocess`, and checks that it makes exactly one `subprocess.run` call, with an argument list and no shell. The only keyword it adds to `pdf_text.py`'s call is `cwd`.
- CI installs `poppler-utils`, so the test that reads a PDF version with the real `pdftotext` runs there.
- The command-line spec, docs/specs/cli.md, is revision 2: it names `ab` and its fixed help text.
- The README's statement that the tools cannot send anything now names the reader command as the one exception.

### Fixed

- An offline install on a stock Python 3.9 failed with `invalid command 'bdist_wheel'`. The package now asks for setuptools 70.1 or later to build, and the README says how to install offline.
- The packaging test failed, rather than skipping, on a Python without `bdist_wheel`.

## [0.2.2] - 2026-10-27

### Added

- `track-record barred` and `track-record tone` accept `-h` and `--help`: each prints its fixed help text and exits 0, without reading any file. The new command spec, docs/specs/cli.md, states the help rule that `track-record keywords`, `barred` and `tone` share.

### Changed

- The barred-wording check's behaviour spec, revision 6.1, lists exactly which characters count as whitespace and adds a third way of comparing text, one that keeps a plain hyphen at the end of a line. It describes how a hyphenated entry wrapped at its hyphen is caught, and states a known limit: inside a PDF page, that wrap is still missed. This change is documentation only.
- The test sources write invisible characters and the no-break space as escapes, and a test fails if one appears raw in any Python file under `tests/`. More tests pin rules of the voice and tone check that its spec states.
- More tests pin how the PDF reader behaves: the time-limit test now runs a program that really waits, so it fails unless the limit stops it, and new tests check that the voice and tone check prints an unreadable PDF's name escaped and that `pdftotext` is started with no standard input. Tests only.
- The no-network test now also fails if a tool starts a program through `os.exec*`, `os.spawn*`, `os.fork` or a similar call (the one `pdftotext` call in `pdf_text.py` stays allowed), imports another network module (`_socket`, `_ssl`, `socketserver`, `wsgiref`, `nntplib`), imports `email`, or imports `runpy` or `code`, which run code from a string or file, or looks up names by string through `globals`, `vars`, `locals`, `__dict__` or `sys.modules`. It still checks names as written, not aliases, chains of lookups or names built from strings.
- A new decision record says `AGENTS.md` is the only instruction file and the repository has no `CLAUDE.md`. It supersedes the 2026-10-19 record that kept a one-line `CLAUDE.md`, which was removed in 0.2.1. Documentation only.
- CONTRIBUTING.md states four more rules, each with its decision record: known limits, starting an outside program, UTF-8 files, and where a test module's main guard goes.

### Fixed

- `track-record barred` now catches an entry with a plain hyphen, wrapped at that hyphen, such as `zebra-word` written as `zebra-` at the end of one line and `word` at the start of the next, in a text file, in a file name and across a PDF page break. Inside a PDF page it is still missed, because `pdftotext` removes the hyphen there.

## [0.2.1] - 2026-10-26

### Added

- The maintainer barred-strings scan can accept an intentional use of a barred entry, in one file's contents or one commit, that the maintainer has approved privately; every other use still fails, and a file or branch name is never accepted.
- `track-record tone` reads PDFs: a file whose name ends in `.pdf` (any case) is checked as the text `pdftotext` extracts from it, the same extraction `track-record barred` uses. Tone checks that text as written, without folding, so case-sensitive rules still apply.

### Changed

- In CI, the maintainer barred-strings scan prints only the number of hits, and a malformed list fails without naming the entry. Local runs still print each hit's entry number and where it was found, and name the malformed entry.
- The documentation calls the tone check the voice and tone check. The command is still `track-record tone`.
- The behaviour specs for the barred-wording check, the keyword scan and the voice and tone check now say what happens when output can't be written or standard error is closed. The voice and tone check's spec also says how it prints file names and which options may be repeated. This entry changes documentation only.
- In CI, the maintainer barred-strings scan's messages for a repository state it can't scan (a submodule, or a file or commit that isn't UTF-8 text) no longer print the ID of the commit or file involved; run the scan locally to see which.
- CONTRIBUTING.md now says how to name the maintainer barred-strings scan and a barred entry.

### Fixed

- The test suite no longer hangs when it runs with standard input left open.
- Every `track-record` command exits 2 with one line, `cannot run: cannot write output`, when its output cannot be written (a closed or broken pipe, or a full disk), instead of a traceback; a closed standard error no longer changes the exit status.
- `track-record keywords` treats a term pattern too large or too deeply nested to compile as an invalid pattern (exit 2, one line), instead of a traceback.
- `track-record tone` escapes control and format characters in the file names it prints, as `barred` does, so a file name can no longer forge an output line.
- `track-record tone` stops at the first stage of a run that fails (for example, the rule file is read and its rules proven against their own examples before any input file is opened) and reports every problem in that stage.
- The maintainer barred-strings scan now refuses a list or allow file inside the repository even when its path is spelled with different letter case, as on a case-insensitive disk.
- The maintainer barred-strings scan now refuses a list or allow file that has more than one hard link, because a link outside the repository could point at a file inside it.

## [0.2.0] - 2026-10-21

### Added

- `track-record barred`: reports where a file's text or name uses wording from your own barred list, by entry number only, and refuses to call a file clean when it could not read it in full. A file name hyphenated across a line break still matches, and the paths it prints are escaped, so no file name can forge an output line.
- The barred-wording check's behaviour spec, `docs/specs/barred.md`.
- The no-network test now lets one module start one program: `pdf_text.py` may run `pdftotext`, and nothing else.
- `track-record tone`: flags hype, hedges and filler in résumé and profile copy, names the sentence and the reason, and fails only on rules you set as errors.
- A default rule set for the tone check, each rule proven against its own examples before any file is checked.
- The tone check's behaviour spec, `docs/specs/tone-and-tells.md`.
- METHOD.md: the six rules these tools are being built to.

### Changed

- README and AGENTS.md now name the three tools that ship. The README also covers how to install them and what's coming. AGENTS.md says the repository serves anyone managing their own career, not only a job search.
- The keyword scan's spec now names its releases in words: the parity release, which ships, and the citation release, which comes next.

## [0.1.0] - 2026-10-20

### Added

- README, AGENTS.md (the instructions your AI agent reads) and this changelog.
- The AGPL-3.0 licence text.
- Contributing and security policies, code owners and a pull request template.
- The first two decision records: the CLAUDE.md bridge and this changelog's format.
- A CI scan that fails a push or pull request if any entry from a private list appears in its history, author or committer names and emails, or branch name. It never prints the match.
- Package metadata in setup.cfg, and a test that the package builds offline on Python 3.9.
- CI installs setuptools from a hash-pinned requirement on both test legs, and the offline build test fails in CI instead of skipping when setuptools is missing.
- A placeholder commercial-licence notice.
- A decision record of the one read of career-ops's source and how its findings reached this project.
- `track-record keywords`: a keyword scan of saved job postings, with three modes (`demand`, `coverage`, `report`), that shows which terms the postings ask for and your own copy never uses.
- A reader and writer for the saved-posting file format, which checks each posting against its recorded SHA-256 and refuses one that does not match.
- The keyword scan's behaviour spec, `docs/specs/keyword-scan.md`.
- A test that no tool module imports a network or mail capability.

### Changed

- SECURITY.md now promises a best-effort reply to a private report, not a guaranteed one.
- CONTRIBUTING.md now states that every change is reviewed independently before it lands.
