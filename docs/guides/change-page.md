# `track-record change-page`

You give your AI app your old résumés and a job posting. Your app proposes sentences from the old résumés, you approve the ones you will stand behind, and your app writes a draft for the posting. `change-page` then writes one page for you to read before you use the draft:

- the sentences in the draft that are changed or added, so not approved by you;
- which searched terms from your saved postings the draft does not say, or says only in sentences you have not approved;
- these choices made for you on the way: the terms searched, any placeholder your app used, how your old lines were split into separate claims, and what was approved.

It does not show what your app left out, or why it ordered the draft as it did.

The page holds only what `claims`, `keywords report`, your claims list, `approvals.tsv` and your app's placeholder list already say. It adds no check of its own, and it never says whether a sentence is true.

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
5. **The draft.** Your app writes the draft as a text file. Each header line, such as your name line or a job title line, ends with a period, like `Dana Example, Oakland, California.` Without it, `claims` reads two header lines that follow each other as one sentence, and when that sentence is not approved the page lists the two lines as one. The final period does not stop a header line from matching your approved sentence. Where it needs a fact you have not given, such as a number, it writes a placeholder like `[number]` and lists each placeholder it used, one per line, in `placeholders.txt`. An empty file means it used none.
6. **The page.** Your app runs this command from your record folder. Every path in it is relative to that folder, so it does not find your files from anywhere else:

        track-record change-page --list claims-list.txt --control "Your Name" --postings postings --terms terms.tsv --placeholders placeholders.txt --out change-page.md draft.txt

    and gives you `change-page.md`.

## Options

- `--list FILE`: your claims list. `approvals.tsv` is read from the same folder.
- `--control TEXT`: text that must be in the draft, such as your name. You can give it more than once; finding any one is enough.
- `--postings DIR`: the folder of saved postings.
- `--terms FILE`: the term table.
- `--placeholders FILE`: the placeholders your app used, one per line. Blank lines and lines starting with `#` are skipped.
- `--out FILE`: the page to write. It must not exist yet; the command never writes over a file.
- `DRAFT`: one text file. A PDF is refused; give the text your app wrote.

## What it prints

    claims: FAIL  draft.txt: 2 of 6 sentences not approved
    keywords: Keywords: reporting (100% of postings, 0 in copy)
    page: change-page.md

The first line is the claims check's own status line, the second is the keyword scan's summary, and the third names the page. The invented example's page, as the command writes it, is `examples/first-release/expected-change-page.md`.

## What the page shows, and where each part comes from

- **Sentences changed or added** come from the lines `claims` prints for sentences that are not approved. A sentence with a close approved sentence is listed as changed, with that closest sentence and how many words differ. A sentence with none close is listed as added. The closest sentence is shown only; it approves nothing.
- **Searched terms the postings use that the draft does not say** lists the gaps. A gap is a term family that `keywords report` found in at least 30% of the postings and that the draft either does not use at all or uses only in sentences you have not approved. The first kind is what `keywords report` prints as a gap. For the second kind, the page counts your term table's patterns in the sentences `claims` prints as not approved, and lists the family when every match in the draft is in one of them, with the line each of those sentences starts on. Such a family is a gap because using the draft as it stands would claim it with wording you have not approved. `keywords report`'s own summary line counts only the first kind, so it can name fewer gaps than the page.
- **Terms searched** are the patterns `keywords report` prints from your term table.
- **Placeholders** are your app's list, each marked as found in the draft or not.
- **How old résumé lines were split into claims** comes from your claims list: each quote, with the sentences whose entries carry it. Entries with a statement are listed under `Statements, not quotes from a document`, each with its label and its words.
- **What was approved** comes from `approvals.tsv`, each row matched to its entry on your claims list.

## Exit codes

Exit 0 means the page is written and every sentence in the draft is approved. Exit 1 means the page is written and the claims check found a problem, such as a sentence that is not approved. Exit 2 means no page is written: the draft is DEAD, a source cannot be read, the output already exists, or an input cannot be used. Run `track-record claims --require-local-sources --require-approval-record` on the draft to see which file or source stopped it.

## Known limits

- The page never says which approved entry covers a line that passes. `claims` does not print it.
- A refused entry is written to your claims list without its source and quote, so the page cannot say which refused entry a refused row of `approvals.tsv` belongs to, or which old line it was split from.
- The keyword scan counts only the terms in your term table. A requirement of the posting that the table has no term for is not on the page.
- A term used only in sentences you have not approved is counted in those sentences as `claims` prints them, with each line break as a space. A match that runs from one sentence into the next is in neither, so its family is not listed as that kind of gap.
- The page cannot tell whether your app's placeholder list is complete.
- A row in `approvals.tsv` shows that a yes or no was written down, not who gave it.
