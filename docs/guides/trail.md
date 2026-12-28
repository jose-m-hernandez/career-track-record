# The decision trail

Each application keeps a decision trail: `trail.csv` in the application's own folder. A row says what was done or decided, when, by whom, why and on what evidence. Rows are only added, never changed, so the trail shows how an application got where it is. No command sends it anywhere. `report` writes a page of it, in the same folder unless you name another place with `--out`; words still waiting for confirmation are withheld.

The behaviour is in [the decision trail spec](../specs/decision-trail.md). Its revision 1 is signed (sha256 beginning `73b0ba104f7c`), and the Revision 2 section appended after it was signed by the owner on 2026-12-22, and its revisions 3 and 4 on 2026-12-24. `track-record --help` lists these commands, and each has its own `--help`.

## What adds a row

**The trail is not complete.** `approve` and `build` add a row only when the file they are given is directly in the application folder, and a withdrawal adds none. The report page says so in a line of its own. `take-back` adds no row either, though it can add a version.

- `start`, `version` and `finish` add one row each, once they have succeeded (`version` only when it adds a version), written by the tool itself. A run that stops adds none, and what they print does not change.
- `build` adds one row when it writes a PDF from a page directly in the application folder, holding file names only, and prints one line saying so.
- `track-record note` adds a row you or your AI app write.
- `track-record trail confirm` adds the row that confirms someone's own words.

`approve` adds one row when its proposals file is directly in the application folder. To keep any other approval, or a withdrawal, in the trail, add it yourself with `note`.

If `trail.csv` is a link, `note` and `trail confirm` write nothing. A run of `note` or `trail confirm` that would have added a row exits `2`, and so does one that has to read a link that leads to no file. `version`, when it adds a version, `finish`, when every check passes, and `approve` and `build`, when they have a row to add, do their step and warn that the row was not added.

## An invented example

Alex Rivera of Springfield has started an application for an Office Manager role at Example Corp. The record folder is the one that holds your `applications/` folder: `start` prints it when it makes it, `track-record setup --show` prints your saved one, and [the start guide](start.md#1-start) shows the `start` command. From the record folder, after `start` has made the application (its folder is named for the day it ran, so use the name `track-record status` lists in place of `2026-12-20-example-corp-office-manager` below):

    track-record note applications/2026-12-20-example-corp-office-manager --kind decision --what "Apply to the Office Manager role" --why "close to home in Springfield" --actor person

`--kind` is one of `decision`, `fact-given`, `change`, `check`, `approval`, `source`, `correction` and `extra-step`. Use `extra-step` for an extra step you had to take, with the cause in `--what`. `--actor` is `person` or `agent`; without it the row names track-record itself.

When a row holds someone's own words, add `--quote`. The row waits, marked unconfirmed, until the person confirms the exact text. Its words sit in `trail.csv` from the start, since that file is yours and private, but the report page does not show them until the person confirms them:

    track-record note applications/2026-12-20-example-corp-office-manager --kind fact-given --what "I ran the supply room on my own for two years" --quote --actor agent
    track-record trail confirm applications/2026-12-20-example-corp-office-manager T0003 --text "I ran the supply room on my own for two years"

Confirming adds a new row, written as `person` whoever types the command; the quoted row stays as it was written. The first such row holds the confirmed words. A later correction of the quoted row is listed beside it, in `trail show` as `(corrected in T0006)` when row T0006 corrects it and in the report as a "corrected in" badge, and never replaces the confirmed words. Anyone who can use the folder, an AI app included, can run trail confirm, so a confirmed row does not prove that a person typed it. Confirm takes the words as you type them, not as the row first quoted them. If they differ from the quote, the quoted row keeps its original words, the report shows the row as confirmed in the later row, and the later row holds the words that count. Type them exactly as the person said them. To record an approval:

    track-record note applications/2026-12-20-example-corp-office-manager --kind approval --what "Approved the résumé's job line" --refs "c4" --actor person

Without `--why`, a row's why reads `not stated`; track-record never makes up a reason. `--refs` keeps ids of your own, such as a fact or claim id, as plain text; track-record never looks them up. `--evidence FILE` names a file that backs the row, and its sha256 is kept when the file exists. A leading `~` is read as your home folder, also inside quotes. It takes a file's path: an address, such as one starting `https://` or `file:`, is refused and nothing is added. An evidence file outside the application folder is kept as its whole path in `trail.csv`, and `trail show` prints it. `report.html` shows an evidence cell by the first of three rules that fits. A cell that names an existing file inside the record folder shows as that file's path from the application folder. Any other cell with no `/`, `\`, `~` or `$` shows as written. A `--evidence` value that names no file, such as `see the posting page`, is stored with the path of the folder you ran the command from in front, so it shows as the message given in the next sentence. Anything else, a sentence or a web address included, shows as `evidence is not a file inside this record folder; see trail.csv`. The first rule needs the application folder at its real place, `applications/<name>` in a record folder that has its `layout.txt`, `record/claims.csv` and `record/approvals.csv`; otherwise the other two rules apply. Only the Evidence cell is checked this way: what, why, refs, from and to are your own words and show as typed, so read the report before you share it. Known limit: `report` takes the folder two levels above the application folder as your record folder when it holds `layout.txt`, `record/claims.csv`, `record/approvals.csv` and an `applications` folder. An application folder copied or moved into another folder that holds all of these can show the paths of files in that folder. If your record folder is also your home folder, every file in it counts as inside your record, so its path can show. Run `report` on the application folder inside your own record, and read report.html before you share it.

`track-record trail show applications/2026-12-20-example-corp-office-manager` prints one row a line, newest last (your times will differ). A control or format character in a cell prints as an escape, such as `\x1b` or `\u202e`, and so a backslash prints as two:

    T0001 2026-12-20T16:10:02Z tool track-record 0.35.0 source: saved the posting for Office Manager at Example Corp from posting.txt because: not stated evidence: posting.md sha256 52ae3a10105fbb0768b42598fcb542f855c01fb74746b2a2ab7e4ba679a90745
    T0002 2026-12-20T16:10:02Z person decision: Apply to the Office Manager role because: close to home in Springfield
    T0003 2026-12-20T16:10:02Z agent fact-given: I ran the supply room on my own for two years because: not stated (confirmed in T0004)
    T0004 2026-12-20T16:10:02Z person correction: I ran the supply room on my own for two years [corrects T0003] because: the person confirmed the exact words
    T0005 2026-12-20T16:10:02Z person approval: Approved the résumé's job line because: not stated refs: c4

Before T0004 was added, the T0003 row ended with `(unconfirmed)` in place of `(confirmed in T0004)`.

## When it was ready and when you sent it

**To test.** `start`, `version` and `finish` date their own rows. No command adds a row when you decide a draft is ready or when you send it: [`ready`](ready.md) records nothing, and track-record sends nothing. If you want those times in the trail, add a row with `note` when it happens. Run the two lines below from the record folder; from anywhere else they refuse with `cannot run: cannot find the application`:

    track-record note applications/2026-12-20-example-corp-office-manager --kind decision --what "Ready to send" --actor person
    track-record note applications/2026-12-20-example-corp-office-manager --kind decision --what "Sent the resume and letter" --actor person

A row's time is when the row was written, not when the thing happened. If you write it later, say when it happened in `--what`.

## Corrections

A row is never edited. To correct one, add a row of kind `correction` that names it:

    track-record note applications/2026-12-20-example-corp-office-manager --kind correction --what "Applied on the 21st, not the 20th" --corrects T0002 --actor person

A correction cannot be written with `--quote`: put someone's own words in a row of their own. A row still waiting for confirmation can only be settled with `trail confirm`. A row added another way that corrects it, for example by hand, leaves it unconfirmed.

## The report

    track-record report applications/2026-12-20-example-corp-office-manager --html

writes `report.html` in the application folder (`--out FILE` writes it elsewhere, to a path where nothing exists yet: a path that already exists is refused with exit `2` and nothing is written. Only the application's own `report.html` is rewritten). If that `report.html` is a link, live or dangling, nothing is written and the command exits `2`. If the trail has no rows yet, or cannot be read, it writes no page and exits `1`. If the application folder has no `requirement-map.md`, it cannot build the step board, so it writes no page and exits `2`; put the file back in the folder (`start` makes it, and a copy from a backup works), then run `report` again. It is one file with its own styles and a small script, and it works opened from the disk. It has no links and loads nothing: a strict content security policy in the page allows only its own style and script. An address written in a row shows as plain text, not as a link. It shows the steps `status` lists, the steps still open for you, every row of the trail with filters by kind and by actor, the check rows with their sha256, and the changes between any two versions of the résumé and of the letter. A row still waiting for confirmation is shown with an "unconfirmed" badge, and its what, why and refs are withheld until it is confirmed.

## When the trail is damaged

`trail.csv` is a plain file that you own. track-record guards the rows it writes. If the file was changed by hand in a way the rules do not allow, such as a row with a missing cell or an id out of order, `note`, `trail` and `report` refuse it and name the line, and exit `1`. Put the line back as it was. A row it did not expect, such as a hand-made row that corrects a quoted row, is shown as unconfirmed. track-record cannot prove that the file was not edited by hand: an edit that keeps every rule, such as new words in a cell, is not caught.
