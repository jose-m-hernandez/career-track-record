# `track-record drafts`

A cover letter or a résumé goes through many versions, and which one is current, what changed and why, and what each one earned are easy to lose. Keep them in one plain-text file per document, in the order they were written, and add to it only at the end: a version when you write it, a result when another command has read it, and the send mark when you choose the copy to send. The drafts command checks that file. It never writes to it, and it never prints what a version says, what a change note says or what a result note says: output holds only the file's path, ids, line numbers and counts.

The file is a run of sections, each starting with a header line (`## v2`, `## result` or `## send`). A version holds only what is known when you write it; its text is every line after `text:` up to the next header line. The `sha256:` line and a result's `note:` line are optional. A result names its run folder as a path relative to the draft file's folder. A section's date is the day you added it. Here is the spec's invented example letter in three versions, the file the runs below check:

```text
## v1
parent: none
date: 2026-03-02
change: first draft
text:
Dear Example Corp team,

I would like to apply for the analyst role.

## v2
parent: v1
date: 2026-03-04
change: a shorter opening
text:
Dear Example Corp team,

I am applying for the analyst role.

## result
version: v1
date: 2026-03-05
run: runs/panel-01
note: two readers found the opening slow

## v3
parent: v2
date: 2026-03-06
change: names the team
sha256: e9db1dc84b01be6dbafe216e3dd033b3ecb1c83db3143a2925d3381348bfe6b8
text:
Dear Example Corp data team,

I am applying for the analyst role.

## send
version: v3
date: 2026-03-07
```

There are five commands. `track-record drafts check FILE [--earlier COPY]` checks the file. `track-record drafts extract FILE ID --out OUT [--earlier COPY] [--facts-only]` checks it and then writes version `ID`'s text, and nothing else, to the new file `OUT`, so that you can hand it to `track-record ab`, `panel`, `barred` or `claims`. `--earlier COPY` names a copy of the file from before your latest additions; the check then proves that the copy is still, byte for byte, the start of the file, so nothing already in it was edited. A blank line removed from the part the copy holds is an edit. `track-record drafts journey`, described below, writes the changes between versions to one page. `track-record drafts sends`, described under [Is the sent file still the file that was made?](#is-the-sent-file-still-the-file-that-was-made), says whether each sent PDF is still the file that was made. `track-record drafts after-send APP`, described under [What to record after a send](#what-to-record-after-a-send), prints what to write in your tracker.

From a clone, in a copy of the repository's own test fixtures (`tests/fixtures/drafts/`) made in a folder outside the clone, with the run folder the example cites, the check gives:

    mkdir -p /tmp/drafts-example/runs/panel-01
    cp tests/fixtures/drafts/letter*.txt /tmp/drafts-example
    cd /tmp/drafts-example
    track-record drafts check letter.txt --earlier letter-before.txt
    OK    letter.txt: versions 3, parents resolved 3, results 1, run folders found 1, send entries 1; send copy v3; earlier copy 259 bytes, file 600 bytes

`letter-edited.txt` is the earlier copy with a result written into the middle instead of at the end:

    track-record drafts check letter-edited.txt --earlier letter-before.txt
    FAIL  letter-edited.txt: versions 2, parents resolved 2, results 1, run folders found 1, send entries 0; faults 1; earlier copy 259 bytes, file 359 bytes
    letter-edited.txt:10: differs from the earlier copy

The check reports a section that breaks the form (a key out of order, an unknown key, a version with no text, a line outside any section), a repeated id or one out of order, a parent or a named version that does not exist or comes later, an empty change note, a date that is not a real day or comes before the section just before it, a second send entry, a `sha256:` line that does not match the text, an earlier copy that is no longer the start of the file, and a run folder that does not exist. A version's sha256 is taken over its text lines, once the blank lines at the end are dropped, so the line breaks of the file and the blank lines between sections do not change it; `extract` writes exactly those bytes.

`extract` stops on any fault except a missing run folder: it writes no file, writes the lines `check` would write to standard error, and exits as `check` would. A missing run folder is written to standard error and the version is still written. Without `--earlier`, it says so on standard error. It refuses an `OUT` that already exists, and never deletes a path it did not create.

`--facts-only` writes the same text without its headings, its `Title:` line, its `Contact:` line and its blank lines, and, in a letter, without the date, the greeting, the sign-off and your own name under it, so the claims check can run on the facts with no hand filter. A version that holds a `##` or deeper heading is not read as a letter, and no date, greeting, sign-off or name is left out of it. Bullets are always kept. The line directly under a sign-off is left out only when every word of it is a word of the page's own name, the text of the first `# ` heading line in the version (case, commas and full stops ignored); a title such as `Night Shift Lead` stays. With no `# ` heading, nothing under a sign-off is left out. The left-out lines are not checked by the tool: read them by eye before you rely on the file. The command also prints on standard error how many lines it left out and their line numbers in the drafts file. The file's sha256 is then not the version's sha256. A greeting is left out only when it is in one of the forms the claim check passes (see [the storage spec](../specs/storage.md)); any other greeting line stays in the file and needs approval like the rest of the letter. For example, `Dear Example Corp data team,` stays, because `data` is a lower-case word that is not on that list.

A fourth kind of section, `## why`, records why a line changed. Add one for each changed line at the moment you add the version, never later from memory:

```text
## why
version: v3
date: 2026-01-07
by: person
source: person
line: I designed its data model with two colleagues.
reason: the model was shared work, not mine alone
caught-by: person
kind: overclaim
```

`by` is `person` or `app`; `source` is `person`, `reader`, `posting`, `check` or `not stated`; `line` is the changed sentence or bullet, or a piece of it, found in that version or, for a removed line, its parent. `reason` is one line, and is left out when the source is `not stated`: a reason nobody gave is recorded as not stated, not guessed. `caught-by` (`person`, `check` or `reader`) marks a correction of the app's text, and `kind` is one of `wrong fact`, `overclaim`, `order`, `voice` or `omission`; both are optional. When the file has a why entry, `check` adds one count line after its status line, such as `why   letter-why.txt: why entries 5, reasons not stated 2, corrections 1`, and reports a value it does not know or a `line` it cannot find, by line number only. Such a finding does not stop `extract`. The invented file `tests/fixtures/drafts/letter-why.txt` shows a letter in three versions with its why entries.

To see the whole journey of a document, from its first version to its last, run:

```sh
track-record drafts journey letter.txt --out letter-journey.html
```

It checks the file as `extract` does, then writes one page, which needs no network and prints as it shows. Each version lists its changes against its parent, with the lines removed before the lines added, and beside each change the reason from its why entry, or "Reason not stated". The first and last versions stand side by side at the end, and a second tab compares any two versions. The page holds your text, so keep it where you keep the drafts file. None of your text is printed to the screen; the check's findings and notes go to standard error. The page file you name must not exist yet. Run it once your documents are final, to read the whole path in one place.

**Numbers that change between versions.** To test. A rewrite can drop "about", turn "four" into "several" or move a total into another sentence. After you add a version, list every number and amount word that came or went against its parent, such as "40", "about", "most", "several" and "first", and check each one against your record. The lines removed and added on the journey page are a place to read them from. For example, if "Trained four new clerks." becomes "Trained several new clerks.", "four" went and "several" came. No command lists the numbers. A changed sentence fails [claims](claims.md) until you approve it, but [`approve`](approve.md#what-the-command-does-not-check) does not compare a sentence's numbers with its quote.

A check that looked at nothing is DEAD, never OK: the file is empty or holds no version, or the earlier copy is missing, cannot be read, is empty or is the draft file itself. Before it reads your file, the command runs each of its ten rules on built-in invented files with one planted fault each, and stops with `cannot run: self-test failed: rule N` if one does not find exactly its fault. Exit 0 means every rule holds, 1 means a fault that `check` reports or `extract` refuses, and 2 means a DEAD check or that the command could not run, for example because the draft file cannot be read. Spec: [docs/specs/drafts.md](../specs/drafts.md).

Known limit: a text that holds a complete, well-formed version header or entry cannot be told from a real one.

## Is the sent file still the file that was made?

After you send an application, record it in the file of each document you sent, `resume.md` or `letter.md`. At the end of the file, after a blank line, add these three lines, with the id of the version you sent and today's date:

```text
## send
version: v3
date: 2026-03-07
```

A file takes one send section. Later, ask whether each sent file is still the one `finish` made:

```sh
track-record drafts sends
```

It reads every application in your record folder, or only the ones you name (`track-record drafts sends APP ...`), and writes nothing. For each send section it takes the row `finish` added to `versions.csv` for that version, hashes the PDF the row names, and lists one of `OK`, `NOFINISH`, `LATER`, `AMBIGUOUS`, `NOFILE`, `CHANGED` or `SECOND` (a second send section in one file). `OK` means the PDF on disk matches that row. It is not proof of what was sent. A row whose path is a drive, network or absolute path, or leads out of the application folder, also through a link, is not opened and reads `NOFILE`. The date shown is the one typed in the send section; a row's date is in UTC, so a row dated the next day still counts. Exit 0 means every send is `OK` or there is none, 1 means another result, and 2 means it could not run, for example because it found no application (`DEAD`). Spec: [docs/specs/drafts-sends.md](../specs/drafts-sends.md).

## What to record after a send

```sh
track-record drafts after-send APP
```

`APP` is one application folder, or its name. The command prints a checklist: what it finds for the résumé and the letter, checked as `drafts sends` checks them, then the field names to record. It sends nothing, writes nothing, does not read your tracker, and every box is empty. The date it shows is the day you added the send section, not a time of sending. For a résumé send it also prints the version id, and when the check is `OK` the PDF's path and sha256.

To add rows of your own after the three default ones, make `record/send-checklist.csv` in your record folder with the columns `row` and `fields`; `fields` holds names separated by spaces:

```text
row,fields
follow-up reminder,application_id due_at note
```

A row name is 1 to 60 letters, digits, spaces, `-` or `_`; a field name starts with a letter and holds a to z, 0 to 9 and `_`. Exit 0 means there is at least one send section and every one is `OK`, 1 means there is none or another result (the checklist is still printed), and 2 means it could not run.
