# `track-record tone`

Run the voice and tone check over your copy to find hype, hedges and filler:

    track-record tone resume.md letter.md

It checks each file against a rule file of phrasings to avoid, each set as an `error` or a `warn`; without `--rules`, the shipped default rules run. Every finding names the sentence and the rule's reason, and only `error` rules fail a run. The check never edits a file or suggests a replacement. A file whose name ends in `.pdf` (any case) is checked as the text `pdftotext` extracts from it, as written, so case-sensitive rules still apply.

To make your own rules, start from the defaults:

    track-record tone --print-defaults > tone-rules.json
    track-record tone --rules tone-rules.json resume.md letter.md

Before any file is read, each rule is tested against its own examples, so a broken rule stops the run instead of passing everything. An exemption lets one `error` rule pass a piece of wording you quote exactly, and the same wording anywhere else still fails.

Add `--warn-only` to run only the `warn` rules, and `--stale-check` to report exemptions whose wording appears in none of the files you name; a stale exemption counts as an error. Exit 0 means no errors (warnings allowed), 1 means at least one error, and 2 means the check couldn't run. Spec: [docs/specs/tone-and-tells.md](../specs/tone-and-tells.md).

## A sample pack for general writing faults

[`examples/tone/general-writing.json`](../../examples/tone/general-writing.json) is a small rule file to start from: openings that announce a point, defences nobody asked for, wording that sounds like a file being quoted, and a few habits of machine-written text. Each rule has wording it must flag and wording it must not. It does not repeat the default rules, and `--rules` replaces them for that run, so run `tone` once with the pack and once without it:

    track-record tone --rules examples/tone/general-writing.json resume.md letter.md

The levels and the list are a starting guess: copy the file and change them.

To see what the pack catches, compare [`examples/tone/before.txt`](../../examples/tone/before.txt) with [`examples/tone/after.txt`](../../examples/tone/after.txt): the same lines about an invented person, before and after rewriting. Each line of the first gets at least one finding and no line of the second gets any. A clean result only means these rules found nothing.

## Counting a mark against the parent

**To test.** A rebuild that adds clauses to fill a page tends to add semicolon chains. To see it, count the semicolons and em dashes in the rendered text of a draft, and in its parent, with rules of your own. A rule of kind `char` at level `warn` matches one character, so write one for `;` and one for the em dash, with an example each must flag and one it must not. Each match prints as its own warning, so count the lines for each rule id, parent and child side by side. Warnings do not change the exit code. The rules count the marks and do not judge them: you set the numbers that worry you.

## A read for the tells no rule can match

**To test.** A rule finds a phrasing. It cannot find a pattern that depends on meaning. After `tone` passes, read the draft once, sentence by sentence, as a reader would, for the tells that no rule matches. Write "N found, N fixed" only after that read has run: skimming your own draft does not count. This step is optional, and the list of tells is yours.

A list to start from, if you have none:

- A sentence turned back to front, so the reader waits to learn who did what.
- A sentence that only says what the next one will say.
- Three items given for the rhythm, where the facts hold two or four.
- "Not this, but that", where only the second half is news.
- An idea doing the action a person did: "The reorganisation improved the counts" for "I reorganised the shelves, and counting got faster".
- A colon, or a hyphen with a space on each side, standing where a dash would go.
- A technical name with no plain words beside it. Keep the proper name where it is accurate, and explain it once, where it first appears: "a cron job (a task the computer runs on a timer)".

## A named thing to cut

**To test: defending a point nobody raised.** A sentence that answers an objection the reader did not make is a thing to cut. The sample pack flags some phrasings of this; finding the rest is a read.

## Coming

Later: more default rules for the voice and tone check.
