# Change page

Draft: `draft.txt`. Claims list: `claims-list.txt`. Postings: `postings`. Term table: `terms.tsv`. Placeholder list: `placeholders.txt`.

`track-record change-page` wrote this page from what `claims --require-local-sources --require-approval-record` and `keywords report` printed, from your claims list and `approvals.tsv`, and from the placeholder list your app wrote. It runs no check of its own, and it does not say whether any sentence is true.

## Sentences changed or added

The claims check printed: `FAIL  draft.txt: 2 of 6 sentences not approved`

Changed: an approved sentence is close, and the draft's wording is not approved.

1. Line 6: `Wrote reply templates for common billing questions on the help desk.`
   Closest approved sentence, entry #6, 4 of 11 words differ: `Wrote reply templates for common billing questions.`

Added: no approved sentence is close.

1. Line 7: `Sent a weekly summary of [number] support requests to the clinic manager.`

A line listed above that is only your name, a section heading with no figure and no "I" or "we" in it, or a line the tool reads as contact details needs nothing from you: `build` and `finish` do not ask a yes for it. The claims check on this page asks a yes for every line, these included.

The closest approved sentence is the one with the fewest changed words. It is shown only: it approves nothing.

Other lines the claims check printed:

```text
quotes, approved: 5 found, 0 not found, 0 unreadable, 0 unverified
quotes, proposed: 0 found, 0 not found, 0 unreadable, 0 unverified
sources, approved: 0 no source
sources, proposed: 0 no source
```

## Searched terms the postings use that the draft does not say

The keyword scan printed: `Keywords: reporting (100% of postings, 0 in copy)`

- `help-desk`: in 100% of the postings, and in the draft only in line 6, a sentence you have not approved
- `reply-templates`: in 100% of the postings, and in the draft only in line 6, a sentence you have not approved
- `reporting`: in 100% of the postings, 0 times in the draft

A gap is a term family that the keyword scan found in at least 30% of the postings and that the draft either does not use or uses only in sentences you have not approved. The keyword scan's own line above counts only the first kind.

## Choices made for you

### Terms searched

These are the patterns of your term table, as the keyword scan printed them. The tool chose none of them.

```text
booking-system: `(booking|ticketing) system`
help-desk: `help desk`
reply-templates: `reply templates?`
reporting: `report(ing)?`
```

### Placeholders

Your app listed these placeholders. The page shows whether each text is in the draft; it cannot show whether the list is complete.

- `[number]`: in the draft

### How old résumé lines were split into claims

Each quote from an old file, with the sentences on your claims list that were made from it.

1. `Dana Example, Oakland, California`, in `sources/resume-2023.txt`
   - entry #1, approved: `Dana Example, Oakland, California`
2. `Support Coordinator, Example Health Clinic, 2019 to 2023`, in `sources/resume-2023.txt`
   - entry #2, approved: `Support Coordinator, Example Health Clinic, 2019 to 2023`
3. `Answered patient calls and booked about 40 appointments a day, and kept the front desk schedule`, in `sources/resume-2023.txt`
   - entry #3, approved: `Answered patient calls and booked about 40 appointments a day.`
4. `Trained two new front desk staff on the booking system`, in `sources/resume-2023.txt`
   - entry #5, approved: `Trained two new front desk staff on the booking system.`
5. `Wrote reply templates for common billing questions`, in `sources/resume-2023.txt`
   - entry #6, approved: `Wrote reply templates for common billing questions.`

Entries with no quote, so no old line to show:

- entry #4, refused: `Kept the front desk schedule.`

### What was approved

Each row of `approvals.tsv`, in file order:

- `2026-12-13`, approved, entry #1: `Dana Example, Oakland, California`
- `2026-12-13`, approved, entry #2: `Support Coordinator, Example Health Clinic, 2019 to 2023`
- `2026-12-13`, approved, entry #3: `Answered patient calls and booked about 40 appointments a day.`
- `2026-12-13`, approved, entry #5: `Trained two new front desk staff on the booking system.`
- `2026-12-13`, approved, entry #6: `Wrote reply templates for common billing questions.`
- 1 refused row: a refused entry is written to your claims list without its source and quote, so this page cannot say which refused entry it is

## What this page does not show

- Which approved entry covers each line that passes. `claims` does not print it, so this page does not show it.
- Whether any sentence is true. No command decides that.
- Whether a sentence answers a requirement of the posting. The keyword scan counts the terms in your term table and nothing else, so a requirement your table has no term for is not on this page.
- Whether your app's placeholder list is complete. No command finds a placeholder your app did not list.
- Who said yes. A row in `approvals.tsv` shows that a yes or no was written down, not who gave it.
- Old lines in a file nothing was approved from, whether your app's reasons are true, or why it ordered the draft as it did.

## What this draft leaves out

### Approved sentences this draft does not use

```text
#6  Wrote reply templates for common billing questions.
    holds: reply-templates
```

### Old lines with no approved sentence

none: every line in the quoted files has an approved sentence

### Sentences you said no to

```text
#4  Kept the front desk schedule.
    no reason recorded
```
