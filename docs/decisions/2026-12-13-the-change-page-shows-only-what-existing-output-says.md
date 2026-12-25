# The change page shows only what existing output says

Date: 2026-12-13

> **Updated 2026-12-13:** the posting gaps also list a term family that the draft uses only in sentences `claims` prints as not approved. The page finds them by counting the term table's patterns in those printed sentences, so they come from the output of both commands; it adds no check. The rule is unchanged.
>
> **Updated 2026-12-24:** the page now ends with "What this draft leaves out". The rule below does not cover its list of old lines with no approved sentence: no other command prints that list, so `change-page` reads the files under `sources/` that an approved sentence quotes and lists each line of three words or more that no such quote covers. With `--left-out-reasons` the page also prints your app's reason under a sentence. It adds no check and changes nothing `claims` prints.

## The rule

> **`track-record change-page` puts on its page only what `claims`, `keywords report`,
> the claims list, `approvals.tsv` and the app's placeholder list already say. Where that
> output cannot show something, the page leaves it out and says so under "What this page
> does not show". The page never changes what `claims` prints.**

## Why

The first-release path ends on one page a person reads before she uses a draft. If the
page said more than the checks behind it, she would read a claim that no command checked.
So the page is assembled, not computed: each part names the output it comes from.

The maintainer chose this over revising the claims spec to print more. In particular:

- **Changed or added** sentences are the lines `claims` reports as not approved. One with a
  close approved sentence is listed as changed, beside that sentence; one with none close is
  listed as added. The closest sentence approves nothing.
- **Terms searched** and **posting gaps** come from `keywords report`. A family that the
  draft uses only in sentences `claims` prints as not approved is a posting gap too.
- **How lines were split** means how old résumé lines were divided into separate claims:
  each quote on the claims list with the sentences whose entries carry it. It does not mean
  how `claims` splits a file's line breaks into sentences, which `claims` does not report.
- **What was approved** comes from the claims list and `approvals.tsv`.
- **Placeholders** are the list the person's app wrote. The page says which of them are in
  the draft and cannot say whether the list is complete.

## What it does not show

- Which approved entry covers a line that passes: `claims` does not print it, and the page
  does not work it out.
- Which refused entry a refused row of `approvals.tsv` belongs to: `approve` writes a
  refused entry without its source and quote, so its record key cannot be rebuilt.
- Whether a sentence is true, whether it answers a requirement the term table has no term
  for, and who gave a yes.
