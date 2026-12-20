# The decision trail

Each application keeps a decision trail: `trail.csv` in the application's own folder. A row says what was done or decided, when, by whom, why and on what evidence. Rows are only added, never changed, so the trail shows how an application got where it is. It stays in your folder: nothing exports it or sends it anywhere.

The behaviour is in [the decision trail spec](../specs/decision-trail.md), revision 1, which is not signed yet. These commands are not in the top-level help list; each has its own `--help`.

## What adds a row

- `start`, `version` and `finish` add one row each, once they have succeeded, written by the tool itself. A run that stops adds none, and what they print does not change.
- `track-record note` adds a row you or your AI app write.
- `track-record trail confirm` adds the row that confirms someone's own words.

`approve` adds no row: its signed spec says it writes only the claims list and the approval record. To keep an approval in the trail, add it yourself with `note --kind approval`.

## An invented example

Alex Rivera of Springfield has started an application for an Office Manager role at Example Corp. From the record folder:

    track-record note applications/2026-12-20-example-corp-office-manager --kind decision --what "Apply to the Office Manager role" --why "close to home in Springfield" --actor person

`--kind` is one of `decision`, `fact-given`, `change`, `check`, `approval`, `source`, `correction` and `parser-iteration`. `--actor` is `person` or `agent`; without it the row names track-record itself.

When a row holds someone's own words, add `--quote`. The row waits, marked unconfirmed, until the person confirms the exact text:

    track-record note applications/2026-12-20-example-corp-office-manager --kind fact-given --what "I ran the supply room on my own for two years" --quote --actor agent
    track-record trail confirm applications/2026-12-20-example-corp-office-manager T0003 --text "I ran the supply room on my own for two years"

Confirming adds a new row; the quoted row stays as it was written. To record an approval:

    track-record note applications/2026-12-20-example-corp-office-manager --kind approval --what "Approved the résumé's job line" --refs "c4" --actor person

`--refs` keeps ids of your own, such as a fact or claim id, as plain text; track-record never looks them up. `--evidence FILE` names a file that backs the row, and its sha256 is kept when the file exists.

`track-record trail show applications/2026-12-20-example-corp-office-manager` prints one row a line, newest last (your times will differ):

    T0001 2026-12-20T16:10:02Z tool track-record 0.34.2 source: saved the posting for Office Manager at Example Corp from posting.txt evidence: posting.md sha256 52ae3a10105fbb0768b42598fcb542f855c01fb74746b2a2ab7e4ba679a90745
    T0002 2026-12-20T16:10:02Z person decision: Apply to the Office Manager role because: close to home in Springfield
    T0003 2026-12-20T16:10:02Z agent fact-given: I ran the supply room on my own for two years
    T0004 2026-12-20T16:10:02Z person correction: I ran the supply room on my own for two years [corrects T0003] because: the person confirmed the exact words
    T0005 2026-12-20T16:10:02Z person approval: Approved the résumé's job line refs: c4

Before T0004 was added, the T0003 row ended with `(unconfirmed)`.

## Corrections

A row is never edited. To correct one, add a row of kind `correction` that names it:

    track-record note applications/2026-12-20-example-corp-office-manager --kind correction --what "Applied on the 21st, not the 20th" --corrects T0002 --actor person

A row still waiting for confirmation can only be settled with `trail confirm`.

## The report

    track-record report applications/2026-12-20-example-corp-office-manager --html

writes `report.html` in the application folder (`--out FILE` writes it elsewhere). It is one file with its own styles and a small script; it loads nothing and works opened from the disk. It shows the steps `status` lists, the steps still open for you, every row of the trail with filters by kind and by actor, the check rows with their sha256, and the changes between any two versions of the résumé and of the letter. Words still waiting for confirmation are shown with an "unconfirmed" badge and are withheld until they are confirmed.

## When the trail is damaged

If `trail.csv` was changed by hand in a way the rules do not allow, such as a row with a missing cell or an id out of order, `note`, `trail` and `report` refuse it and name the line, and exit `1`. Put the line back as it was. A hand edit that keeps every rule, such as new words in a cell, is not caught.
