# The commands

Nineteen checks for the career copy you send, seven tools for gathering evidence, a change page for a draft, a PDF builder, and a setup command. Beside them, six commands carry one application from start to finish, and five keep its decision trail, your standing answers and a saved posting in order.

You can ask your AI app in plain words, and it picks the command. Each question below is one you might ask. `track-record COMMAND --help` prints a command's options, and [exit codes](exit-codes.md) says what each command returns to a script.

## One application, start to finish

| Tool | Question | Guide |
| --- | --- | --- |
| `track-record start` | How do I begin an application from my résumé and a posting? | [start](guides/start.md) |
| `track-record status` | What is done and what is left? | [start](guides/start.md#3-see-where-you-stand) |
| `track-record version` | How do I add a new version of my résumé or letter? | [start](guides/start.md#2-walk-the-method-with-your-ai-app) |
| `track-record finish` | How do I make and check the two files to send? | [start](guides/start.md#4-finish) |
| `track-record take-back` | How do I bring back an edit I made to a finished file? | [start](guides/start.md#5-your-own-edits) |
| `track-record upgrade` | How do I move an earlier record folder to the current layout? | [setup](guides/setup.md#what-it-writes) |

## Gather your history

| Tool | Question | Guide |
| --- | --- | --- |
| `track-record gather inventory` | What is in these folders, which files are identical copies, and which were not opened? | [gather](guides/gather.md) |
| `track-record gather mine` | Which of those files hold my name or address? | [gather mine](guides/gather.md#gather-mine) |
| `track-record gather evidence` | Do my tables of jobs, sources and facts point at each other, and is each fact confirmed and graded? | [gather evidence](guides/gather.md#gather-evidence) |
| `track-record gather add` | Is each proposed fact's quote in its file? With `--yes`, add those that are. | [gather add](guides/gather.md#gather-add) |
| `track-record gather authors` | Who do the headers say created these files, and when? | [gather authors](guides/gather-authors.md) |
| `track-record gather fleet` | How many distinct repositories declare a package with this prefix in one snapshot? | [gather fleet](guides/gather-fleet.md) |
| `track-record authorship` | How much of a local Git repository's history carries my author address? | [authorship](guides/authorship.md) |

## Prove what you say

| Tool | Question | Guide |
| --- | --- | --- |
| `track-record approve` | Which of these old résumé lines do I say yes to? | [approve](guides/approve.md) |
| `track-record claims` | Is every sentence in this file one I approved? | [claims](guides/claims.md) |
| `track-record find-lines` | Which of my approved lines hold this word, and which saved versions used each one? | [find-lines](guides/find-lines.md) |
| `track-record record` | Do the tables of my record still point at each other? With `--ingest`: which proposed facts have their quote in the source they name? Add `--yes` to file those in your facts table. | [record](guides/record.md) |
| `track-record roles` | What goes in each box of a form's work history? | [roles](specs/roles.md) |

The approved list that `claims` reads can come from your old résumés: `approve` shows each sentence it can offer beside the old text it quotes, or the statement in your own words or confirmed wording, and records your yes or no, and `claims --require-local-sources --require-approval-record` then fails an approved sentence with no source, one whose quote's source is not a file, and one with no yes on record.

`claims --placement` answers one more question: is each approved sentence under the heading of the job it happened in? You link your facts to jobs by hand first ([guide](guides/claims.md#is-each-sentence-under-the-right-job)).

## Aim at one posting

| Tool | Question | Guide |
| --- | --- | --- |
| `track-record save-posting` | How do I make a posting I saved readable by `keywords` without writing the sidecar by hand? | [save-posting](guides/save-posting.md) |
| `track-record keywords` | What do the postings I saved ask for that my copy never says? | [keywords](guides/keywords.md) |
| `track-record keyword-count` | Does my résumé text hold the terms my table says, and is every line of the posting accounted for? | [keyword-count](guides/keyword-count.md) |

## Write and polish

| Tool | Question | Guide |
| --- | --- | --- |
| `track-record drafts` | Which version of this letter is the current one, and is the file that keeps them still in order? `drafts sends` asks another: is each PDF I recorded as sent still the file that `finish` made? `drafts after-send APP` prints what to record after a send. | [drafts](guides/drafts.md) |
| `track-record build` | Can I build and check a PDF from one Markdown file? | [build](guides/build.md) |
| `track-record polish lock` | Can I bind this finished text to the claims and facts it was made from? | [polish](guides/polish.md) |
| `track-record polish compare` | What did one polish pass change, and did it change a locked claim or fact? `compare` prints every changed line, so résumé text reaches the terminal, or an app's transcript. It reports a claim as added only when it is not in the lock. Make the lock before you approve the new sentence. | [polish](guides/polish.md) |

## Check before you send

| Tool | Question | Guide |
| --- | --- | --- |
| `track-record change-page` | Which sentences in this draft have I not approved, which searched terms from my saved postings does it not say, and what were some of the choices made for me? | [change-page](guides/change-page.md) |
| `track-record barred` | Did any wording I ruled out get into this file? | [barred](guides/barred.md) |
| `track-record tone` | Does this sound like hype? | [tone](guides/tone.md) |
| `track-record absence` | Does a term I ruled out appear nowhere in these files, and did the search look at all of them? | [absence](guides/absence.md) |
| `track-record parse` | What text comes out of my résumé PDF when a program reads it? | [parse](guides/parse.md) |
| `track-record wrapped-compounds` | Does my PDF split a hyphenated word across two lines, so a text search misses it? | [wrapped-compounds](guides/wrapped-compounds.md) |
| `track-record page-budget` | Is my PDF within the pages and bullet lengths I set? | [page-budget](guides/page-budget.md) |
| `track-record ready` | Does each pre-send check on my sheet have a recorded result or a stated skip? | [ready](guides/ready.md) |

[Review before you send](review.md) sets the order of these checks. `barred` also reads the web address of the links `pdfinfo` lists in a PDF; where a PDF's line ends `link addresses NOT READ` ([barred](guides/barred.md)), read the addresses that `build` and `finish` print ([links](guides/build.md#links)).

## Test on readers

| Tool | Question | Guide |
| --- | --- | --- |
| `track-record try` | How does my redacted résumé read against this saved posting? | [try](guides/try.md) |
| `track-record panel` | How does this one draft read to a recruiter, and to the hiring manager? | [panel](guides/panel.md) |
| `track-record ab` | Which of these two drafts reads better? | [ab](guides/ab.md) |
| `track-record packet` | Do the documents I send together hold up as one packet? | [packet](guides/packet.md) |

A model reads your text only when you add `--live`. [What leaves your computer](trust.md#what-leaves-your-computer) says where it goes.

## Keep track

| Tool | Question | Guide |
| --- | --- | --- |
| `track-record note` | How do I record what was decided or done on this application, and why? | [decision trail](guides/trail.md) |
| `track-record trail` | What does the decision trail say, and which quoted words still wait to be confirmed? | [decision trail](guides/trail.md) |
| `track-record report` | Can I read this application's decision trail as one page? | [the report](guides/trail.md#the-report) |
| `track-record answers check` | Are my standing application answers in order, and how many would I still be asked? | [answers](guides/answers.md) |
| `track-record answers form` | Which of this application's form questions have a saved answer? | [answers](guides/answers.md) |
| `track-record setup` | Where do my files live, so `keywords`, `barred`, `tone` and `claims` find them without a path? It asks in a terminal; without one, give `--folder PATH`. | [setup](guides/setup.md) |
