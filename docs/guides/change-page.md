# `track-record change-page`

You give your AI app your old résumés and a job posting. Your app proposes sentences from the old résumés, you approve the ones you will stand behind, and your app writes a draft for the posting. `change-page` then writes one page for you to read before you use the draft:

- the sentences in the draft that are changed or added, so not approved by you;
- what the posting asks for that the draft does not say;
- every choice made for you on the way: the terms searched, any placeholder your app used, how your old lines were split into separate claims, and what was approved.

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
5. **The draft.** Your app writes the draft as a text file. Where it needs a fact you have not given, such as a number, it writes a placeholder like `[number]` and lists each placeholder it used, one per line, in `placeholders.txt`. An empty file means it used none.
6. **The page.** Your app runs:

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
- **What the posting asks for that the draft does not say** comes from `keywords report`: each term family found in at least 30% of the postings and nowhere in the draft.
- **Terms searched** are the patterns `keywords report` prints from your term table.
- **Placeholders** are your app's list, each marked as found in the draft or not.
- **How old résumé lines were split into claims** comes from your claims list: each quote, with the sentences whose entries carry it.
- **What was approved** comes from `approvals.tsv`, each row matched to its entry on your claims list.

## Exit codes

Exit 0 means the page is written and every sentence in the draft is approved. Exit 1 means the page is written and the claims check found a problem, such as a sentence that is not approved. Exit 2 means no page is written: the draft is DEAD, a source cannot be read, the output already exists, or an input cannot be used. Run `track-record claims --require-local-sources --require-approval-record` on the draft to see which file or source stopped it.

## Known limits

- The page never says which approved entry covers a line that passes. `claims` does not print it.
- A refused entry is written to your claims list without its source and quote, so the page cannot say which refused entry a refused row of `approvals.tsv` belongs to, or which old line it was split from.
- The keyword scan counts only the terms in your term table. A requirement of the posting that the table has no term for is not on the page.
- The page cannot tell whether your app's placeholder list is complete.
- A row in `approvals.tsv` shows that a yes or no was written down, not who gave it.
