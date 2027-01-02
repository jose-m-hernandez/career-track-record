# `track-record change-page`

You give your AI app your old résumés and a job posting. Your app proposes sentences from the old résumés, you approve the ones you will stand behind, and your app writes a draft for the posting. `change-page` then writes one page for you to read before you use the draft:

- the sentences in the draft that are changed or added, so not approved by you;
- which searched terms from your saved postings the draft does not say, or says only in sentences you have not approved;
- these choices made for you on the way: the terms searched, any placeholder your app used, how your old lines were split into separate claims, and what was approved.

It also shows what the draft leaves out. It does not show why your app ordered the draft as it did.

Apart from **What this draft leaves out**, the page holds only what `claims`, `keywords report`, your claims list, `approvals.tsv` and your app's placeholder list already say. In a record folder made by this version, where this guide says `claims-list.txt` and `approvals.tsv`, the files are `record/claims.csv` and `record/approvals.csv`, and the page names `approvals.csv`. That section also reads the files under `sources/` that your approved sentences quote, and your app's reasons file if you give one. The page adds no check of its own, and it never says whether a sentence is true.

## Start it from your AI app

Paste this sentence into your AI app, with the repository open:

    Follow docs/guides/change-page.md in career-track-record: use my old résumés in sources/ and the posting I saved in postings/, have me approve each proposed sentence, write the draft from my approved sentences, and give me the change page.

The steps below are what your app does after that. You say yes or no at step 3, and you read the page at the end.

## The steps

All of these files sit in your record folder ([setup](setup.md) chooses it). The invented example under `examples/first-release/` holds one of each.

1. **Old résumés.** Your old résumés go in `sources/` as text files. Put in only what your app may see ([approve](approve.md) says why).
2. **Proposals.** Your app writes `proposals.txt`: one sentence per claim, each with the old text it comes from, word for word. One old line can become two or more sentences; the page shows each old line with the sentences made from it. The duties your app must follow are in [the approve guide](approve.md).
3. **Your yes or no.** Your app runs `track-record approve --proposals proposals.txt` and shows you the whole listing. You say yes or no to each sentence, and your app records exactly that with `--shown`, `--yes` and `--no`. That writes your claims list and `approvals.tsv`.
4. **The posting and the terms.** Your app saves the posting in `postings/` with its hash ([keywords](keywords.md) shows the sidecar), and writes a term table, `terms.tsv`, of the terms to search for in the posting. At least one family is marked `must-find`. The terms are your app's choice or yours, so the page lists every pattern searched.

   The table is tab-separated, or comma-separated when its name ends `.csv` in any letter case. Its first line is a header and is not read as a term. Each later line has three columns, read by position, in this order: `family`, the name of the skill; `pattern`, a regular expression, matched without regard to case; and `note`, which may be empty. `family` and `pattern` are needed. The `note` `must-find` marks a skill your postings use: the run stops when none of the marked skills is found in any posting. An invented table, with tabs between the columns:

        family	pattern	note
        help-desk	help desk	must-find
5. **The draft.** Your app writes the draft as a text file. Each header line, such as your name line or a job title line, ends with a period, like `Dana Example, Oakland, California.` Without it, `claims` reads two header lines that follow each other as one sentence, and when that sentence is not approved the page lists the two lines as one. The final period does not stop a header line from matching your approved sentence. Where it needs a fact you have not given, such as a number, it writes a placeholder like `[number]` and lists each placeholder it used, one per line, in `placeholders.txt`. An empty file means it used none.
6. **The page.** Your app runs this command from your record folder. Every path in it is relative to that folder, so it does not find your files from anywhere else:

        track-record change-page --list claims-list.txt --control "Your Name" --postings postings --terms terms.tsv --placeholders placeholders.txt --out change-page.md draft.txt

    and gives you `change-page.md`. In a record folder made by this version, the list is `record/claims.csv` and the term table your app writes can be `record/terms.csv`.

## Options

- `--list FILE`: your claims list. Its approval record is read from the same folder: `approvals.csv` beside a CSV list, else `approvals.tsv`.
- `--control TEXT`: text that must be in the draft, such as your name. You can give it more than once; finding any one is enough.
- `--postings DIR`: the folder of saved postings.
- `--terms FILE`: the term table.
- `--placeholders FILE`: the placeholders your app used, one per line. Blank lines and lines starting with `#` are skipped.
- `--left-out-reasons FILE`: your app's reasons for leaving approved sentences out, one per line: the sentence as it stands on your claims list, a tab, the reason. Blank lines and lines starting with `#` are skipped. The page prints each as `your app's reason: <words>`. The command cannot check a reason. Without the option the page gives none.

  A line whose sentence is not an approved sentence this draft leaves out stops the run: `cannot run: <file> line <n>: this is not an approved sentence the draft leaves out; take the line out and run again`. So does a second line for one sentence: `cannot run: <file> line <n>: this sentence already has a reason; keep one and run again`. No page is written.
- `--out FILE`: the page to write. It must not exist yet; the command never writes over a file.
- `DRAFT`: one text file. A PDF is refused; give the text your app wrote.

## What it prints

    claims: FAIL  draft.txt: 2 of 6 sentences not approved
    keywords: Keywords: reporting (100% of postings, 0 in copy)
    left out: 1 approved sentences, 0 old lines, 1 refused
    page: change-page.md

The first line is the claims check's own status line, the second is the keyword scan's summary, the third counts what the draft leaves out (approved sentences it does not use, old lines no approved sentence covers, and sentences you said no to), and the last names the page. The invented example's page, as the command writes it, is `examples/first-release/expected-change-page.md`.

## What the page shows, and where each part comes from

- **Sentences changed or added** come from the lines `claims` prints for sentences that are not approved. A sentence with a close approved sentence is listed as changed, with that closest sentence and how many words differ. A sentence with none close is listed as added. The closest sentence is shown only; it approves nothing. A line listed above that is only your name, a section heading with no figure and no "I" or "we" in it, or a line the tool reads as contact details needs nothing from you: `build` and `finish` do not ask a yes for it. The claims check on this page asks a yes for every line, these included.
- **Searched terms the postings use that the draft does not say** lists the gaps. A gap is a term family that `keywords report` found in at least 30% of the postings and that the draft either does not use at all or uses only in sentences you have not approved. The first kind is what `keywords report` prints as a gap. For the second kind, the page counts your term table's patterns in the sentences `claims` prints as not approved, and lists the family when every match in the draft is in one of them, with the line each of those sentences starts on. Such a family is a gap because using the draft as it stands would claim it with wording you have not approved. `keywords report`'s own summary line counts only the first kind, so it can name fewer gaps than the page.
- **Terms searched** are the patterns `keywords report` prints from your term table.
- **Placeholders** are your app's list, each marked as found in the draft or not.
- **How old résumé lines were split into claims** comes from your claims list: each quote, with the sentences whose entries carry it. Entries with a statement are listed under `Statements, not quotes from a document`, each with its label and its words.
- **What was approved** comes from `approvals.tsv`, each row matched to its entry on your claims list.

**What this draft leaves out** comes last, in three lists.

- **Approved sentences this draft does not use.** Each approved sentence, not withdrawn, that no line of the draft passes on, with its number on your claims list. It uses the rule `find-lines` uses for "used". A sentence that holds a term listed under the gaps comes first, with `holds: <family>`. The rest follow in claims list order.
- **Old lines with no approved sentence.** For each file under `sources/` that an approved sentence quotes: every line of three words or more that no such quote covers, with the file and line number. A line you said no to shows here too, because a no keeps no source.
- **Sentences you said no to.** Each refused sentence on your claims list, with `your reason: <words>` or `no reason recorded`.

An empty list says so in one line: `none: the draft uses every approved sentence`, `none: every line in the quoted files has an approved sentence`, or `none: you have said no to no sentence`.

## Bring something back

- **An approved sentence:** tell your app its number. It adds the sentence to the draft word for word and writes the page again under a new name, so the sentence is checked like any other.
- **An old line:** tell your app the file and line. It proposes a sentence for it, and you say yes or no.
- **A sentence you said no to:** delete its row from your claims list, then have it proposed again. Numbers after that row change. Deleting the row also removes the reason you gave for the no, so copy the reason first if you want to keep it.

## Exit codes

Exit 0 means the page is written and every sentence in the draft is approved. Exit 1 means the page is written and the claims check found a problem, such as a sentence that is not approved. Exit 2 means no page is written: the draft is DEAD, a source cannot be read, the output already exists, or an input cannot be used. Run `track-record claims --require-local-sources --require-approval-record --list claims-list.txt --control "Your Name" draft.txt` on the draft, with your own control phrase in place of "Your Name", to see which file or source stopped it.

## Known limits

- The page never says which approved entry covers a line that passes. `claims` does not print it.
- A refused entry is written to your claims list without its source and quote, so the page cannot say which refused entry a refused row of `approvals.tsv` belongs to, or which old line it was split from.
- The keyword scan counts only the terms in your term table. A requirement of the posting that the table has no term for is not on the page.
- A term used only in sentences you have not approved is counted in those sentences as `claims` prints them, with each line break as a space. A match that runs from one sentence into the next is in neither, so its family is not listed as that kind of gap.
- The page cannot tell whether your app's placeholder list is complete.
- A row in `approvals.tsv` shows that a yes or no was written down, not who gave it.
- The old-lines list reads only files an approved sentence quotes. A résumé nothing was approved from is not listed.
- It lists headings and address lines of three words or more along with real work.
- "Used" is the claim check's match, not meaning: a fact said in other words counts as left out.
