# Method: keeping a career record you can trust

A career record is assembled from sources that disagree: two résumés with different start dates, a title that changed mid-year, a number remembered one way and printed another. The method is how the record stays useful when that happens. It's six rules.

Status: the barred-wording check, the keyword scan, the voice and tone check, the claim gate and the reader panel run rule 6. Reader A/B runs rule 6's fixed cases, and its isolation check runs on every plan. Its reads always carry an A/A control (a read of one draft against itself), which measures how often readers pick a side on identical drafts. A plan may add a control that must be found: a copy of a draft weakened on purpose, which readers should rank below the draft. Each result reports both, and the evidence beside each verdict. A run without that second control that finds no difference does not show the readers could have found one. On request (`--check-sources`), the claim gate checks that each quote on an approved or proposed entry appears word for word in the local file the entry cites; to also fail an approved entry with no source, use `--require-local-sources`. The record check (`track-record record`) checks rules 1 to 4 as far as a table can show them; [docs/record-model.md](docs/record-model.md) says what it checks and what it can't.

## 1. Never overwrite

Every fact (an entry in the record) is appended with its source and the date it was recorded. A correction is a new entry that points at the entry it corrects and says why. Nothing is edited in place, so the history of a fact is always there to read: what was believed, what replaced it, and on what evidence.

How a correction is stored and checked: [docs/record-model.md](docs/record-model.md).

Example (invented): a fact says a role started in March 2019. A later entry corrects it to April 2019, citing the offer letter, and the March entry stays where it was.

## 2. Don't force one answer

When sources disagree, the record holds a resolution: the value it settles on, the basis for it, and how firm it is. Some conflicts settle cleanly. Others don't, and the honest resolution is a range or a coarser value.

Example (invented): one résumé says a job started 2014-03-01, another says June 2014, and a reference letter says "spring 2014". The resolution is "2014, spring", with all three sources attached. A precise date the evidence doesn't support is worse than a coarse one it does.

Keep the argument apart from the answer. The resolution is short and machine-readable; the reasoning behind it lives in its own note.

## 3. Grade every source

A signed offer letter, an old résumé, a colleague's memory and a model's summary aren't equally strong. Each fact carries a grade for its source, and the grade travels with the fact into every output, so that a later tool, or you, can leave out a claim below a chosen grade and list the weakest claims first.

How to choose a grade: [docs/guides/grades.md](docs/guides/grades.md).

## 4. Keep two clocks

A record answers two different questions:

- **What is true?** Apply every correction, whenever it was made.
- **What did the record say on a given date?** Apply only the corrections made by that date.

Both come up. The first is what you publish. The second lets anyone check an earlier report against the record as it stood that day.

## 5. Point every claim to its source

A claim is a fact as it appears on a résumé or a profile. Each claim links back to the facts behind it. A quoted phrase only counts as verified once a check has found it, word for word, in the source it cites. A claim with no link is flagged, not trusted.

How far a claim stands, and what a suggested link is worth: [docs/guides/claims.md](docs/guides/claims.md). Tailoring a draft to a posting from approved claims: [docs/guides/tailoring.md](docs/guides/tailoring.md). Reading a draft for order before editing it, without inventing a fact to fill a gap: [docs/guides/structure-read.md](docs/guides/structure-read.md).

## 6. Test before you trust

Changes to a tool are measured against a fixed set of invented cases with known answers: planted conflicts, missing sources, a quote that doesn't appear in its source. A change that misses a case it used to catch doesn't ship. A check that finds nothing also has to show it was looking: every run includes a control that must be found, so a silent tool can't pass for a clean result.

Testing a reviewer on planted flaws: [docs/guides/testing-a-review.md](docs/guides/testing-a-review.md). How far to trust a reader's score: [docs/guides/scoring.md](docs/guides/scoring.md). Reading a draft through five hiring viewpoints and confirming each flag: [docs/guides/panel.md](docs/guides/panel.md). Memory as a test, of your record and of a reader: [docs/guides/recall.md](docs/guides/recall.md).

## The six stages

Before gathering or researching with an AI app, follow the [access rule in the walking skill](skills/walk-the-method/SKILL.md#3-ask-before-accessing-outside-sources).

The six rules hold at every stage. The stages take you from your own material to an approved, reviewed résumé and cover letter for one job. [The walkthrough](docs/guides/walkthrough.md) shows what a command does, what you or your AI app judge, and what you approve.

| Stage | What you do | Commands | Guides |
| --- | --- | --- | --- |
| Gather | find what you did in your files and other sources you allow, then confirm what belongs in the record | `gather inventory`, `gather mine` (its hits are candidates you confirm), `gather evidence` (it checks your tables, not your sources), `record` | [gather](docs/guides/gather.md), [grades](docs/guides/grades.md) |
| Prove | keep what you can stand behind | `approve`, `claims` | [number questions](docs/guides/number-questions.md), [approve](docs/guides/approve.md) |
| Aim | research the employer, look for a connection and work through open requirements before deciding whether to apply | `keywords` | [tailoring](docs/guides/tailoring.md), [keywords](docs/guides/keywords.md) |
| Write | draft a résumé and cover letter for the same posting, using approved claims | `approve`, `claims`, `drafts` | [writing](docs/guides/writing.md), [composition](docs/guides/composition.md), [résumé topics](docs/guides/resume-topics.md) |
| Check | check the draft before a reader does | `barred`, `tone`, `claims`, `keywords`, `absence`, `parse`, `wrapped-compounds`, `page-budget` | [review](docs/review.md) |
| Test | see what readers take from the drafts and approve the final versions yourself | `ab`, `panel`, `packet`, `ready` | [structure read](docs/guides/structure-read.md), [ab](docs/guides/ab.md), [panel](docs/guides/panel.md), [packet](docs/guides/packet.md) |

### What the commands do at each stage

For a résumé and cover letter for one job, ask your AI app to follow [the walking skill](skills/walk-the-method/SKILL.md). Your app judges what it finds in the sources you allow, looks for possible introductions and asks about each open requirement before recommending whether to apply. You decide whether to proceed, approve the final documents and send them yourself.

1. **Gather** your history. Partly built. `gather inventory` lists the files in folders you name and shows which are identical copies and which it did not open. `gather mine` says which of them hold your name or address; these are candidates, and you confirm which words are yours ([guide](docs/guides/gather.md)). `gather evidence` checks the jobs, sources and facts tables you write and says where they break; it reads no source. You or your AI app copy the files you confirm into `sources/`; no command does. `start` saves the résumé you give it and, for Word, saves a text file you can cite. `approve` checks quotes against text files. Commands that find what you wrote and build the evidence list are planned.
2. **Prove** what you say. Your AI app proposes sentences from your old documents; `approve` shows each one beside the old text it quotes and saves your yes or no. `claims` fails a sentence your claims list hasn't approved. `record` checks that the tables of your record still point at each other. No command can tell whether a sentence is true: you judge that.
3. **Aim** at a role. Your AI app researches the employer and maps your approved claims to the saved posting. `keywords` shows which of the terms you list your saved postings ask for and your copy never uses. You save the postings and choose the terms.
4. **Write** the résumé and cover letter. You or your AI app draft both for the same posting. Keep a versions file for each. `drafts` checks each file and copies out the version you name. Use `build` to turn an editable Markdown draft into a PDF and check the result.
5. **Check** the draft. `barred` finds wording you ruled out, `tone` flags hype, `claims` finds sentences you haven't approved, and `absence` searches every file you list for a term you ruled out. For a PDF, `parse` and `wrapped-compounds` check the text a program gets from it. `page-budget` checks a PDF against the page and bullet-length limits you set. `ready` checks that each required check on your review sheet has a recorded result or a stated skip, not that it was done well. `change-page` puts on one page the draft's unapproved sentences, the searched terms from your saved postings that it doesn't say, and some choices made for you. [The review method](docs/review.md) sets the order. Judging the draft's structure is still yours.
6. **Test** it on readers. `ab` compares two versions, `panel` reads one, and `packet` reads the documents you send together for one posting. Each runs a plan you freeze first, and `panel` and `packet` read through lenses you write. `try` prepares the panel and optional A/B plans and offers a shipped model reader. Live readers run only with `--live`. A result is what those readers said. An employer may read it differently.

![Your agent drafts from an invented résumé and job posting; one line she never approved is flagged for her to approve or cut, then two versions are read side by side.](docs/readme-visual.svg)

### What stays yours

A command covers only part of a stage. The rest is judged by you or your AI app, and a judged step should never be reported as checked. [The walking skill](skills/walk-the-method/SKILL.md) is one instruction file your AI app can follow through all six stages; it marks each step as checked, judged, approved or not run.

## What this method doesn't do

It doesn't decide for you. When the evidence won't settle a conflict, the record says so and shows each candidate with its sources. Picking one is yours.

You write and send any outreach yourself, and you send the application.
