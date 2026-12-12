# `track-record ready`: behaviour spec

Status: accepted. The maintainer signed it on 2026-12-11.
Date: 2026-12-11.
Revision: 1.

`<cli>` is the command name until it is settled. This release names it `track-record`.

## 1. Scope

`<cli> ready [--control TEXT]... SHEET.md` checks that each required pre-send check has a recorded result or a stated skip in one sheet. It records nothing, writes nothing, and cannot judge whether a check was done well. A recorded result is whatever the person wrote: `ready` does not run the check it names, and reads a result for whether it passed no further than its first words (section 5).

## 2. Running it

It takes exactly one sheet. `--control TEXT` may be repeated and is used by the barred check of section 7. An unknown option, a `--control` with no value, no sheet or more than one sheet is "cannot judge" (section 9). `--` ends the options.

## 3. The sheet

The sheet is UTF-8 text; a byte-order mark at its start is dropped. The Checks section starts at a line `## Checks` (spaces after it are ignored; the case must match) and ends at the next line starting `# ` or `## `. Several `## Checks` sections are read as one.

In the section, a result line is `- Name: value`: it starts with a hyphen and a space at the left margin, and the name ends at the first colon. Names compare after trimming, ignoring case. Every other line is ignored, including an indented line and a line with no colon or no name. Outside the section, a line of the same shape named `Resume` or `Attachment` is a problem (section 5); every other line there is ignored.

## 4. Required names

The default names are `Claims`, `Wording`, `Keywords` and `Fresh reader`.

If the config names a record folder and that folder holds `ready-checks.txt`, the file replaces the default: one name per line, blank lines and lines starting `#` skipped, a name written twice counted once. A file with no name, one that cannot be read, one that is not UTF-8, or one naming `Resume` or `Attachment` is "cannot judge". A config that is not usable is "cannot judge", as for other commands. A file taken from the record folder is announced on standard error with a `using ...` line.

## 5. Problems

Each of these is one problem:

- a required name with no result line;
- any name on two or more result lines in the section, required or not (`Resume` and `Attachment` may each appear once);
- a value that is empty or a placeholder, on any result line of the section;
- a value that says the check failed;
- a skip with no reason;
- a problem with a Resume or Attachment file (section 6);
- each Resume or Attachment line outside the Checks section, wherever it is in the sheet, also in a sheet with no such section: `<name>: this line is outside ## Checks; move it into that section`. The file it names is not opened;
- barred wording found (section 7).

### How a value is read

A value is judged (placeholder, failed, not passed, skipped) on a copy with every `*`, `_`, `` ` `` and `~` removed, wherever it stands, and then trimmed, so `_fail_ (one line)` is read as `fail (one line)` and `**skipped: no reader**` as `skipped: no reader`. A skip's reason is tested on the same copy. The `SKIP` line prints the reason as written, with those characters and spaces stripped from its two ends only, so `skipped: the file_name check` prints `the file_name check`. `Resume` and `Attachment` values are paths and are never altered.

### Placeholders

The value is trimmed, its case is ignored and trailing `.` are removed. It is a placeholder when it is then empty; starts with the word `tbc`, `tbd`, `todo`, `pending`, `running` or `n/a`, or with the words `not run`, `not yet`, `not done` or `not checked` (whole words, so `not run yet, will do later` is one and `not needed here` is not); equals `?`, `??`, `???`, the one-character ellipsis (U+2026), `-`, `na`, `none` or `xxx` (and so `...`, which is empty once its dots are removed); or is wholly inside `<` `>` or `[` `]`.

### Failed results

A value that starts with the word `fail`, `failed` or `fails`, or with the words `not passed` or `did not pass` (case ignored, whole words), says the check failed. A skip's reason is not read for these words. `Resume` and `Attachment` values are paths and are not read for them, or as skips.

### Skips

`skipped: <reason>` (case ignored) passes only when the reason is neither empty nor a placeholder. Every other value whose first word is `skipped` is a problem: `skipped` alone, `skipped:` with nothing, and a value that goes on without a colon, such as `skipped for now` or `skipped - reason`. Every passing skip is printed, ready or not.

## 6. Resume and Attachment

The section may hold `- Resume: path` and `- Attachment: path`. A path is absolute, `~`-expanded, or relative to the sheet's folder. A placeholder or empty path is the one problem of its line. Otherwise it is a problem if:

- it is not an existing regular file;
- any part of its resolved (real) path contains `superseded`, ignoring case;
- a file `SHA256SUMS` sits in the same folder and does not list the file's name with its current sha256. A line is `<hex>  <name>` or `<hex> *<name>`; blank lines are skipped; the name must be exactly the file's name. When the path is a link, the folder of the link (with the link's name) and the folder of its target (with the target's name) are both checked.

A `SHA256SUMS` that cannot be read or holds any other line is "cannot judge", as is a file that cannot be read to compute its hash.

## 7. The barred check

A barred list is configured when `BARRED_STRINGS_PATH` is not empty, or else when the record folder holds `barred-list.txt` (announced with a `using ...` line). When one is configured, the check of [barred.md](barred.md) runs with a minimum length of 1 over the sheet and each existing Resume and Attachment file, with the `--control` values, and its lines are printed. Its exit 1 is a problem. Its exit 2, no `--control`, or a list that cannot be read is "cannot judge". Each file must hold at least one control. When no list is configured, the line is `barred: not run (no list configured)`, and the verdict line of section 8, `READY` or `NOT READY`, ends `; barred: NOT CHECKED (no list configured)`. The exit status is the same as it would otherwise be.

## 8. Output

Standard output holds, in this order:

- one `FAIL  <name>: <what>` line per problem;
- one `SKIP  <name>: <reason>` line per passing skip;
- the barred lines of section 7;
- one verdict line, `READY  <sheet>: <n> required checks recorded, <k> skipped` or `NOT READY  <sheet>: <m> problems`, with the ending of section 7 when no barred list is configured;
- after a `READY` verdict line only, one more line, the last: `READY means the checks are recorded, not that the sheet may be sent.`

`<n>` counts the required checks with a recorded result and `<k>` the required checks skipped, so a skip of a name that is not required is printed and not counted. The wording is the same for one. Names and paths are printed with the escapes of [barred.md](barred.md). The value of a result line is never printed, except a skip's reason.

## 9. Exit

- `0`: ready.
- `1`: not ready.
- `2`: cannot judge, including any unexpected error and an interrupt. One `cannot run: <reason>` line goes to standard error and nothing to standard output. A `using ...` line may precede it.

Nothing is ready by default: a sheet with no `## Checks` section is missing every required name (exit `1`). If output cannot be written, the run exits `2`, as [cli.md](cli.md) says for every command.

## 10. Known limits

- `ready` cannot judge whether a check was done well, or done at all: past its first words, a written result is taken as written.
- A failure is seen only when the value starts with `fail`, `failed`, `fails`, `not passed` or `did not pass`. `exit 1, not approved` reads as a result.
- A `## Checks` line inside a fenced code block or a comment is read like any other, and so are the lines under it. A `- Resume:` or `- Attachment:` line in a code block or a comment outside the section is a problem like any other.
- Only the placeholder forms listed in section 5 are refused.
