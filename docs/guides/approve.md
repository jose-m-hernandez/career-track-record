# `track-record approve`

Your AI app reads your old résumés and proposes sentences for your next one. `approve` shows you each proposed sentence next to the old text it quotes, and records your yes or no. The command records a sentence as approved only when it is given a yes for that exact listing. It cannot tell who gave the yes: you or your app. A no is recorded as refused, so the same sentence fails if it comes back.

Your AI app runs the command for you. You read the listing it shows you, and you say yes or no to it.

`approve` uses the record folder set by `track-record start` or `track-record setup`. Put the proposals file inside that folder and cite files under its `sources/` directory. With the current layout, the command writes `record/claims.csv` and `record/approvals.csv`. In an earlier record folder it uses `claims-list.txt` and `approvals.tsv` at the top level. The `--list` option belongs to `claims`. [Storage layout](../specs/storage.md)

In a new `claims.csv`, `approve` gives each added claim a stable `id` such as `c1` and leaves `facts` blank for you to enter the fact ids separated by spaces. An older five-column CSV keeps its columns and gets no ids; ids appear only when the list has an `id` column (then add `id` and `facts` to every row, blank where you have none, and `approve` gives each new claim the next free id above the highest `c<number>`), and `claims-list.txt` carries no ids.

## Before you start

- Your AI app and the company that runs it receive what this command prints, and they can read the files in `sources/`. Treat the listing as shared with them.
- Put into `sources/` only what your AI app may see. Leave out an employer's confidential material and other people's personal details.
- An approval record shows that a yes was written down. It does not prove that you approved the sentence, and it does not show that you read the listing.

## What your app puts in `proposals.txt`

`proposals.txt` sits in your record folder. Each proposal is two lines. Fields are separated by a tab character, not by spaces:

```text
proposed	Led forty engineers.	sources/resume-2019.txt
quote	Led forty engineers
```

- The first line holds the sentence as it would read on your résumé, and the file in `sources/` that the old text comes from.
- The second line holds the quote: the old text, word for word, from that file.
- For a Word résumé, use the text file under `sources/` that `start` printed.
- Every entry must say `proposed`. A proposals file cannot hold an approval, and the command refuses one that does.
- A line may have no more than three fields. A fourth field, or a third field on the quote line, is refused.

Your app must follow these duties when it writes the file. The command cannot test most of them.

1. **One claim per sentence.** One piece of work under one verb. Keep the qualifiers ("helped", "co-", the team, a date range, "about") in every sentence they belong to. Do not merge sentences.
2. **One quote.** One unbroken passage, word for word from the named source. No ellipses, no joined pieces, no paraphrase. The numbers, titles, dates and leading verb of the sentence should appear inside the quote. Before it offers a sentence, the command refuses one whose source is not a file under `sources/`, whose quote is not found in that source, that is already in the claims list, or whose sentence or quote has fewer than three words (unless both are exactly the words of a `Title:` line in that source). It does not check the rest of the sentence against the source, so it cannot tell whether that is there.
3. **Sources are your own documents.** Earlier résumés, cover letters, profile exports, and what others wrote about you, such as a review or an offer letter. Not job postings, templates, samples, another person's résumé, or an AI draft you never sent. The command cannot tell these apart.

   A note you write fresh yourself, saved as a text file under `sources/`, is a valid source for letter lines. The command cannot tell a fresh note from an older document, so never paste an AI draft into it: the note must be your own words.
4. **An old document is an earlier statement, not proof.** Do not describe a proposal as proven by its source.
5. **No grade.** A proposal carries no grade, in a field or in the sentence text.
6. **Show the whole listing.** Show the whole listing, and give no yes or no the person did not give.

## Listing the proposals

    track-record approve --proposals ~/example/proposals.txt

This writes nothing. For a file with one proposal it prints this, exactly as the command prints it:

```text
offered #1
    sentence: Led forty engineers.
    source: sources/resume-2019.txt
    quote: Led forty engineers
    line 1: Led forty engineers at Example Corp.
shown: 915cf12291d12456d2d264b34f5937c2ee5dc661d48839179ecec3277c0269f9
```

- Each `offered` block is one proposal the command will put in front of you, numbered from 1. Read the whole block. The `line` lines are the old text around the quote, so you see what the old document says beside the sentence.
- A `not offered` line is a proposal the command will not show you. Its source is not a file in `sources/`, or the file cannot be read, its quote is not in that file, the sentence is already on your claims list, or the sentence or the quote has fewer than three words (unless both are exactly the words of a `Title:` line in that source). That line shows no sentence and no quote. If a line of fewer than three words is your job title, keep it: start that line with `Title: ` and put it directly under your name in your version, have the same line in a plain text file under `sources/` (your résumé there if it is plain text, or a note of your own), and give that file as the source, with the title alone as the sentence and as the quote.
- The last line, `shown:`, is a fingerprint of this listing. Your yes or no must carry it.

## Saying yes or no

    track-record approve --proposals ~/example/proposals.txt --shown 915cf12291d12456d2d264b34f5937c2ee5dc661d48839179ecec3277c0269f9 --yes 1

- `--shown` takes the `shown:` value of the listing you just read, copied as it is.
- `--yes` and `--no` take the numbers of offered entries, separated by commas and no spaces, for example `--yes 1,3 --no 2`. You may give one or both, and you need not decide every entry. A number cannot be in both lists.
- A yes writes the sentence, its source and its quote to your claims list as approved. A no writes the sentence as refused. The approval table beside the claims list records each decision in a dated row.
- If the proposals file or your claims list changed after the listing, or a change under `sources/` altered what the listing showed, the command refuses and writes nothing. List the proposals again and decide on the new listing.

A run that records decisions prints one line for each:

```text
approved, offered #1, now entry #1 in your claims list
```

A no prints the same line, starting `refused`.

The number after `now entry #` is the sentence's number in your claims list. You need it to withdraw a yes.

The command cannot tell your own keystrokes from your app's. A yes that your app gives for you is recorded the same way as one you type. If a yes is wrong, withdraw it.

## Withdrawing a yes

    track-record approve --withdraw 1

Use the entry's number in your claims list. The `now entry #` line gave it, but it changes if entry lines above it are added or removed. Check the sentence in the output to see that you withdrew the one you meant. The command prints:

```text
withdrawn, claims list entry #1: Led forty engineers.
still in your claims list; claims fails it only with --require-approval-record
```

- Do not undo a yes by adding a `refused` line for the same sentence. Two entries with one sentence make the whole claims list unusable. Withdraw the yes instead.
- A withdrawn sentence stays in your claims list. The claims check fails it when you run it with `--require-approval-record`.
- To remove it for good, delete its row from `record/claims.csv` or its entry and quote lines from an earlier `claims-list.txt`. Once removed, the sentence can be proposed and approved again.

## Checking a draft afterwards

Run the strict check on an extract of the factual lines, including job headings that give an employer, title or dates. Ask the person to confirm their name, contact details, plain section labels, greeting and sign-off separately. Choose a control phrase from the extracted lines. `claims` uses the configured list by default. To name it explicitly, point `--list` at `record/claims.csv`:

    track-record claims --list ~/example/record/claims.csv --control "forty engineers" --require-local-sources --require-approval-record claim-lines.txt

- `--require-local-sources` fails an approved quote that is not found in its source or cannot be checked (the source is a web address or a record id, for example), and an approved sentence with no source.
- `--require-approval-record` fails an approved sentence that has no approval row in the table beside the list (`approvals.csv` for a CSV list), and one whose latest approval or withdrawal row is a withdrawal.

A draft that passes has only sentences that are on your claims list as approved and have a record. That does not say the sentences are true. See [the claims guide](claims.md) for how the check reads your claims list.

## What the command does not check

- **Whether the sentence goes further than the quote.** "Led" where the old text says "helped" passes the command. Before you say yes, compare the verb with the quote. [The claims guide](claims.md) explains how to read who did the work.
- **Whether the sentence keeps the quote's numbers, titles, dates and qualifiers.** The command does not compare them. You see the old text beside the sentence, and you decide.
- **Whether a source is really your own document, or whether a proposal holds one claim.** The command cannot tell.
- **Qualifiers further from the quote.** The listing shows the lines the quote sits on, and the nearest non-blank line before and after them. A qualifier further away is not shown. Open the source if it matters.
- **Changes that are not shown.** Capitals, spacing, curly quotes, some hyphens, invisible characters and one final full stop, question mark or exclamation mark do not change a sentence. "LED FORTY ENGINEERS?" counts as the approved "Led forty engineers.". Two approved lines together can say something neither says alone.
- **Whether a sentence is true.** No command decides that. Your yes is yours.
- **Whether a record row is genuine.** A row written by hand or by your app passes `--require-approval-record`.
- `approve` does not defend against another program changing your files while it runs.
