# Review: what the README's six stages say is built

Date: 2026-12-17

Updated 2026-12-22: the six numbered stages this review read now stand in [METHOD.md](../METHOD.md), under "What the commands do at each stage", word for word.

Rule: a public README may not show a stage as built when it is not.

Scope: the six numbered stages of README.md § "Six stages", as they stood on `main` at commit 27a087d. Each sentence that says or implies that a command works is checked against three things: the command exists in `src/career_track_record/cli.py`, it has a guide in `docs/guides/`, and it has a test in `tests/`. Sentences that name no command, such as a step your AI app or you take, are listed too, so that none is left unread; their verdict says that no command is claimed.

Verdicts: **built** (command, guide and test all found, and they say what the sentence says), **partly built** (part of the sentence is found and part is not), **planned** (the repository says it is not built yet), **not found** (no command, guide or test says it). A line reference is to the file on `main` at 27a087d.

## Stage 1. Gather

| README line | Sentence | Command | Guide | Test | Verdict |
| --- | --- | --- | --- | --- | --- |
| 25 | "Gather your history. Partly built." | none | docs/guides/walkthrough.md line 62 names what is planned | none | true status statement, kept |
| 25 | "`gather inventory` lists the files in folders you name and shows which are identical copies and which it did not open." | cli.py line 140 (`gather`), line 1853 (`inventory`) | docs/guides/gather.md line 3 | tests/test_gather_inventory.py line 123 (copies are grouped), line 165 (credential names are never opened) | built |
| 25 | "`gather mine` says which of them hold your name or address; these are candidates, and you confirm which words are yours" | cli.py line 1853 (`mine`) | docs/guides/gather.md line 105 | tests/test_gather_mine.py line 172 | built |
| 25 | "`gather evidence` checks three tables you write, of jobs, sources and facts, and says where they break; it reads none of the sources." | cli.py line 1854 (`evidence`) | docs/guides/gather.md line 233 | tests/test_gather_evidence.py line 91, line 199 | built |
| 25 | "Your AI app copies the other files you confirm into `sources/`." | none | docs/guides/gather.md line 183 says "No command does this step." | none | no command claimed; true, but "the other files" is unclear, so reworded to say that no command does it |
| 25 | "`start` saves the résumé you give it and, for Word, saves a text file you can cite." | cli.py line 157; src/career_track_record/application.py line 567 | docs/guides/start.md line 16 | tests/test_storage.py line 716 | built |
| 25 | "`approve` checks quotes against text files and PDFs." | cli.py line 106; src/career_track_record/approve.py line 403 calls quote_check, which reads a PDF through pdftotext | docs/guides/approve.md line 3 covers quotes; no line in the approve guide or docs/specs/approve.md says it reads a PDF | tests/test_approve.py line 496 (a PDF source) | partly built: the text-file part is built; the PDF part has code and a test but no guide |
| 25 | "The rest of this stage is planned." | none | docs/guides/walkthrough.md line 62: "commands that find what you wrote and that build the evidence list" | none | planned, but too wide: `gather authors`, `gather fleet` and `authorship` ship (cli.py lines 1853 to 1855 and line 142) and the sentence reads as if everything unnamed were planned. Reworded to name what the walkthrough names |

## Stage 2. Prove

| README line | Sentence | Command | Guide | Test | Verdict |
| --- | --- | --- | --- | --- | --- |
| 26 | "Your AI app proposes sentences from your old documents; `approve` shows each one beside the old text it quotes and saves your yes or no." | cli.py line 106 | docs/guides/approve.md line 3 | tests/test_approve.py line 142 | built (the proposing is your app's step, as the guide says) |
| 26 | "`claims` fails a sentence your claims list hasn't approved." | cli.py line 108 | docs/guides/claims.md line 3 | tests/test_claims.py line 202 | built |
| 26 | "`record` checks that the tables of your record still point at each other." | cli.py line 119 | docs/guides/record.md line 3 | tests/test_record_check.py line 156 | built |
| 26 | "No command can tell whether a sentence is true: you judge that." | none | docs/guides/claims.md line 3, docs/guides/walkthrough.md line 115 | none | no command claimed; true limit, kept |

## Stage 3. Aim

| README line | Sentence | Command | Guide | Test | Verdict |
| --- | --- | --- | --- | --- | --- |
| 27 | "Your AI app researches the employer and maps your approved claims to the saved posting." | none | docs/guides/tailoring.md; docs/guides/walkthrough.md line 196 says the command "does not build the map" | none | no command claimed; a judged step, kept |
| 27 | "`keywords` shows which of the terms you list your saved postings ask for and your copy never uses." | cli.py line 73 (`report` at line 89) | docs/guides/keywords.md line 3 | tests/test_keywords.py line 83 | built |
| 27 | "You save the postings and choose the terms." | none | docs/guides/keywords.md line 3 | none | no command claimed; kept |

## Stage 4. Write

| README line | Sentence | Command | Guide | Test | Verdict |
| --- | --- | --- | --- | --- | --- |
| 28 | "You or your AI app draft both for the same posting." | none | docs/guides/walkthrough.md line 215: "No command writes a wording." | none | no command claimed; kept |
| 28 | "Keep a versions file for each." | `drafts` (cli.py line 126) | docs/guides/drafts.md line 3 | tests/test_drafts.py line 128 | built |
| 28 | "`drafts` checks each file and copies out the version you name." | cli.py line 126 | docs/guides/drafts.md line 47 (`check` and `extract`) | tests/test_drafts.py line 128, line 182 (extract) | built |
| 28 | "Use `build` to turn an editable Markdown draft into a PDF and check the result." | cli.py line 154 | docs/guides/build.md line 3 and § "Output and checks" | tests/test_build.py line 30, line 96 | built. docs/guides/walkthrough.md line 221 still lists "building a résumé from one source file" as planned; that guide line, not the README, is out of date |

## Stage 5. Check

| README line | Sentence | Command | Guide | Test | Verdict |
| --- | --- | --- | --- | --- | --- |
| 29 | "`barred` finds wording you ruled out, `tone` flags hype, `claims` finds sentences you haven't approved, and `absence` searches every file you list for a term you ruled out." | cli.py lines 97, 100, 108, 122 | docs/guides/barred.md line 3, tone.md line 3, claims.md line 3, absence.md line 5 (it uses the barred list) | tests/test_barred.py line 124, test_tone.py line 107, test_claims.py line 202, test_absence.py line 130 | built |
| 29 | "For a PDF, `parse` and `wrapped-compounds` check the text a program gets from it." | cli.py lines 134, 130 | docs/guides/parse.md line 3, wrapped-compounds.md line 3 | tests/test_parse.py line 102, test_wrapped_compounds.py line 94 | built |
| 29 | "`page-budget` checks a PDF against the page and bullet-length limits you set." | cli.py line 146 | docs/guides/page-budget.md line 3 | tests/test_page_budget.py line 142, line 151 | built |
| 29 | "`ready` checks that each required check on your review sheet has a recorded result or a stated skip, not that it was done well." | cli.py line 137 | docs/guides/ready.md line 3 | tests/test_ready.py line 136 | built |
| 29 | "`change-page` puts on one page the draft's sentences you haven't approved, which searched terms from your saved postings it doesn't say, and some of the choices made for you on the way." | cli.py line 150 | docs/guides/change-page.md line 3 | tests/test_change_page.py line 70, lines 78 and 88 | built |
| 29 | "The review method sets the order." | none | docs/review.md § "The gate order" | none | no command claimed; kept |
| 29 | "Judging the draft's structure is still yours." | none | docs/guides/structure-read.md | none | no command claimed; kept |

Stage 5 runs to 126 words, over the 120-word aim, so the proposal shortens the `change-page` sentence and keeps every statement.

## Stage 6. Test

| README line | Sentence | Command | Guide | Test | Verdict |
| --- | --- | --- | --- | --- | --- |
| 30 | "`ab` compares two versions, `panel` reads one, and `packet` reads the documents you send together for one posting." | cli.py lines 103, 111, 114 | docs/guides/ab.md, panel.md line 3, packet.md line 3 | tests/test_ab.py line 192, test_panel.py line 183, test_packet.py line 123 | built |
| 30 | "Each uses lenses you write and a plan you freeze first." | cli.py lines 103, 111, 114 | docs/guides/panel.md line 3 and packet.md line 3 name lenses; docs/guides/ab.md line 43 names the freeze and no lens; src/career_track_record/ab.py has no lens at all | tests/test_panel.py line 183 (a lens), test_ab.py line 192 (freeze) | partly built: all three freeze a plan, but only `panel` and `packet` read through lenses. Reworded |
| 30 | "`try` prepares the panel and optional A/B plans and offers a shipped model reader." | cli.py line 116 | docs/guides/try.md line 3 (`--alternate` for A/B), lines 14 and 25 (the example reader) | tests/test_try.py line 49 | built |
| 30 | "Live readers run only with `--live`." | cli.py line 1609 (`try`), lines 2137 to 2140 (`ab`, `panel`, `packet`) | docs/guides/ab.md line 43, panel.md § "Use a live reader", packet.md line 45, try.md line 14 | tests/test_ab_live.py line 70, test_panel.py line 1104, test_packet.py line 498, test_try.py line 49 | built |
| 30 | "A result is what those readers said. An employer may read it differently." | none | docs/guides/walkthrough.md line 356 | none | no command claimed; true limit, kept |

## Not changed and noted

- No sentence conflicts with a signed spec or a decision record: none of `docs/specs/` or `docs/decisions/` governs the wording of this section.
- No real name, employer or Drive path appears in the section.
- The lines of § "Six stages" outside the numbered list (the arrow line, the walking-skill paragraph, the picture and the tailoring line) are outside this review.
- `gather authors`, `gather fleet` and `authorship` ship but stage 1 does not name them. Naming them would add text, so the proposal only stops the stage from calling them planned.

## What the proposal changes

Applied to README.md on branch `career/readme-built-stages`.

- Stage 1: the copy step says plainly that no command does it; `approve` is said to check quotes against text files, and "and PDFs" is dropped; "The rest of this stage is planned" becomes the one clause that names what the walkthrough names as planned; the `gather evidence` sentence is shortened with nothing taken out of what it says.
- Stage 5: the `change-page` sentence is shortened.
- Stage 6: "Each uses lenses you write" becomes a sentence that says all three freeze a plan and only `panel` and `packet` use lenses.
- Stages 2, 3 and 4: unchanged; every command sentence in them is built.

Word counts, before and after: stage 1, 114 and 119; stage 2, 63 and 63; stage 3, 45 and 45; stage 4, 49 and 49; stage 5, 126 and 120; stage 6, 66 and 71.

Dropped from the proposal:

- "and PDFs" from the `approve` sentence in stage 1. `approve` reads a PDF source (code and a test), but neither its guide nor its spec says so, so the sentence is not built as written. Saying it again needs a line in `docs/guides/approve.md` first.
- "on the way", from the `change-page` sentence in stage 5, to bring the stage near 120 words.
