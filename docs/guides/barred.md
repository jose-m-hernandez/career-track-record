# `track-record barred`

Keep a private list of wording that must never appear in what you send: a UTF-8 text file with one entry per line, where a line starting with `#` is a comment. To have an entry match only as a whole word, put a tab character after it and then exactly `word`, in any case, so that a letter or digit directly before or after it rules the match out. For each file that uses an entry, the check reports only the entry's number, so the wording itself never shows up in its output or your logs. In a file's text and name, case, ligatures, invisible characters and a word split across a line break can't hide a match. The check reads each PDF twice with `pdftotext`, in its default mode and in its layout mode, which keeps a hyphen that ends a line. So an entry `zebra-word` wrapped at its hyphen is caught inside a page, across a page break and in text files, and so is a `word`-flagged entry for one half of it, `zebra` or `word` (measured with poppler 26.07.0). One exception remains, in a page set in columns: a wrap with another column's text beside it on the same line is not caught.

A control character can split a listed word where you can't see it, so each text, file name and link address is also compared with such characters removed, and with each turned into a space. In a file's text these are the control characters that are not whitespace, such as byte 01; in a file name, also tabs and line breaks; in a link address, also tabs but not line breaks. A file that uses such a byte as a separator, with the two halves of an entry side by side, fails too. Still missed: a tab or line break inside a word in a file's text (a line-end hyphen aside), control characters that split a word both inside and between two words, and whatever `pdftotext` drops between two words of a PDF page, such as byte 01 or a tab written in the page's text. To catch that last case, list the joined spelling as an entry of its own. This finds words left in by accident; it will not stop someone who sets out to hide one. `ready`, `absence` and `gather mine` compare the same way.

The check also reads the web address of the links `pdfinfo` lists in a PDF, which neither text read holds. Each address is compared as written and percent-decoded, so `turnkey%20synergy` matches the entry `turnkey synergy`. A match prints the file, the entry number and the page, as in `resume.pdf:0: entry #2 (link address, page 1)`, and never the address.

The links count as read only with `pdfinfo` from poppler 26.07.0 or later (`pdfinfo -v` shows the version). With an older `pdfinfo`, another program's, or none, the PDF is still checked on its text and name, and its own line ends `link addresses NOT READ`, for example `OK    resume.pdf: 0 of 5 entries (control found; 812 chars); link addresses NOT READ`. That OK says nothing about the links, and the exit status stays 0. A listed word in an address that an older `pdfinfo` does list still fails the file. `ready` prints the same line. When you need the links checked, add `--links-required`: a PDF whose links were not read is then DEAD, `links not read`, exit 2.

With 26.07.0 or later, links that can't be read make the file DEAD, never OK, with `pdfinfo not found`, `pdfinfo failed` or `links not all read`; a damaged file that `pdftotext` also complains about shows `pdftotext failed`.

A PDF from the tool's own renderer (not `--renderer chrome`) whose bytes hold none of `/Annot`, `/URI`, `/ObjStm` and `/Encrypt` has no link addresses, so with no `pdfinfo` at all its line says nothing about links. With an older `pdfinfo` it says NOT READ like any other PDF. There is a second way to check such a PDF's addresses: they are in the Markdown it was built from, and `barred` on that file reads them as text, as written.

An OK does not mean no link holds a listed word. For example, the address on a form button or a bookmark is not read, and a word encoded twice in an address, or split over two links, is not matched. Section 3.5 of [the spec](../specs/barred.md) lists the known misses; that list gives examples and is not complete.

Every run names a control phrase, such as your own name, that must appear in each file, so a file read as blank or garbled can't pass as clean. A file that is too short, or that lacks the control, is reported DEAD, never OK. So is anything that is not a regular file, such as a named pipe or a device, as `cannot read`: `barred` does not read text passed through a pipe (`<(...)`, or `/dev/stdin` from a pipe): save it to a file first.

    track-record barred --list barred.txt --control "Your Name" resume.pdf letter.md

You can leave out `--list` once `track-record setup` has named a record folder that holds `barred-list.txt`; a `$BARRED_STRINGS_PATH` in your environment is used before the record folder. The run then says on standard error which list it used, for example, with invented paths, `using /home/you/my-record/barred-list.txt (from config /home/you/.config/track-record/config.json)`. See [the setup guide](setup.md).

## Try it on invented files

The download holds invented files to try the check on (`tests/fixtures/barred/`). You do not need git to get them. From the top of the folder:

    cd tests/fixtures/barred
    track-record barred --list list-l1.txt --control Example\ Corp clean.txt two.txt nocontrol.txt
    OK    clean.txt: 0 of 5 entries (control found; 1209 chars)
    FAIL  two.txt: 2 entries
    two.txt:13: entry #1 (2 x)
    two.txt:13: entry #2 (1 x)
    DEAD  nocontrol.txt: control not found

`clean.txt` passes. `two.txt` uses two of the five entries on the list, so it fails. `nocontrol.txt` lacks the control phrase, so the check says DEAD and does not vouch for it: a file read as blank or garbled cannot pass as clean. The run exits 2 because of that one DEAD file.

If `track-record` is not found, you have not installed it as a command. Type `../../../track-record` in its place from `tests/fixtures/barred`, or on Windows `..\..\..\track-record.cmd`. The run also reads the list `list-l1.txt`; the remaining files in that folder are for the repository's own tests.

Then point it at your own files: `track-record barred --list your-list.txt --control "Your Name" your-file.md`.

Exit 0 means every file is OK, 1 means a match, and 2 means the check couldn't vouch for a file, or couldn't run. Spec: [docs/specs/barred.md](../specs/barred.md).

## `--min-chars`

`--min-chars N` sets the minimum length of each file. The default is 500. `N` is a whole number, 0 or more, with at most 18 significant digits. The joined form of a file is its text after the tool's folding (which evens out case and ligatures and drops invisible characters), with every run of whitespace, line breaks included, turned into one space and nothing trimmed, so a final line feed counts as one space. A joined form of exactly 499 characters is DEAD, and one of exactly 500 is OK. `--min-chars -1`, `--min-chars x` and a value of 19 digits each exit 2 before any file is read. Spec: [docs/specs/barred.md](../specs/barred.md).

## How a run reaches OK, FAIL or DEAD

How `track-record barred` reaches OK, FAIL or DEAD, and the exit code for each. The claim gate follows the same control and DEAD rules but has no minimum length, so this picture is `barred`'s alone. The picture shows the usual route only; a bad option such as an invalid `--min-chars`, a configuration file that cannot be read, or an error inside the check itself also ends in a message on standard error and exit 2, without a verdict.

```mermaid
flowchart TD
  start["track-record barred: a list, a control, your files"] --> pre{"A file named, a usable control, a usable list?"}
  pre -- no --> cannot["cannot run: one line on standard error, exit 2"]
  pre -- yes --> read{"Can the file be read?"}
  read -- no --> dead["DEAD: the check does not vouch for the file"]
  read -- yes --> len{"At least the minimum length? 500 characters unless you set it"}
  len -- no --> dead
  len -- yes --> ctl{"Is any control string found in it?"}
  ctl -- no --> dead
  ctl -- yes --> hit{"Does any list entry match the text or the file name?"}
  hit -- yes --> fail["FAIL: findings name an entry by number only"]
  hit -- no --> ok["OK: control found"]
  dead --> x2["Any file DEAD: exit 2"]
  fail --> x1["A FAIL and no DEAD: exit 1"]
  ok --> x0["Every file OK: exit 0"]
```

The same picture in plain text, for a viewer that does not draw it:

```text
track-record barred: a list, a control, your files
  no file named, no usable control or no usable list --> cannot run: one line on standard error, exit 2
  each file, in this order:
    cannot be read                                   --> DEAD: the check does not vouch for the file
    shorter than the minimum (500 unless you set it) --> DEAD
    no control string found in it                    --> DEAD
    a list entry matches its text or its file name   --> FAIL: findings name an entry by number only
    none of these                                    --> OK: control found
  any file DEAD        --> exit 2
  a FAIL and no DEAD   --> exit 1
  every file OK        --> exit 0
```
