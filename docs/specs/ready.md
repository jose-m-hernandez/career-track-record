# `track-record ready`: behaviour spec

Status: accepted. The maintainer signed revision 1 on 2026-12-11 (sha256 3061742361c7315c60cef666d24f5ef0bcf7fb342af2948efbf5f23f864813b6, taken with this line reading `Status: draft, not signed.`) and revision 2 on 2026-12-13 (see that section). Revision 3, the last section, is not signed.
Date: 2026-12-11.
Revision: 2.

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

## Revision 2 (signed 2026-12-13)

The maintainer signed this section on 2026-12-13: sha256 d9a605ec8c1f88f55476f879f82d28c8059dcf8cbfe275dda97906daa223633c of this file as it reads at commit d6f5407cd7ccc6805ec678d27616941ebf46fdf0, with the heading reading `## Revision 2 (draft, not signed)`, the header reading `Revision: 1.` and this paragraph absent.

Drafted on 2026-12-13 for the maintainer's signature. Nothing above is edited. The `Revision:` header stays at 1 until the maintainer signs this section. Revision 1, as signed, is the whole of this file before this section was added (sha256 0af7b77e3cc92f16463aa88d648fc3cd4edc2f7f1e323387b2e9e31dcd0bdd28). Once it is signed, where this section and sections 5, 8 and 10 disagree, this section governs the `Fresh reader` line only. Until then the code follows this draft, and on the two words of R2.2 it departs from revision 1.

**R2.1 What passes under revision 1.** On any result line other than `Resume` and `Attachment`, a value passes unless it is empty or a placeholder, starts with a failure word, or starts with the word `skipped` without being `skipped: <reason>` with a reason (section 5). Every other value passes, whatever it says, so on the `Fresh reader` line `pass`, `passed`, `ok`, `INCONCLUSIVE`, `inconclusive (exit 0, panel INCONCLUSIVE)`, `preview`, `preview (no reads made)`, `panel FAIL` and `exit 1, not approved` all pass. `skipped: <reason>` with a reason that is not a placeholder passes as a skip.

**R2.2 The rule.** Section 5 gains one problem: on a result line named `Fresh reader` (names compare after trimming, ignoring case), a value whose first word is `inconclusive` or `preview` (case ignored, whole words, judged on the copy that "How a value is read" describes) is not a pass. Its line is `FAIL  <name>: the result is inconclusive or a preview, not a pass`. The rule applies to that line whether or not the required names include it. Other lines are not read for these words. A skip's reason is not read for them, so `skipped: preview only` is a passing skip and is printed. A value is one problem at most: one that starts with a failure word is reported as failed.

**R2.3 What passes under revision 2.** On the `Fresh reader` line, a value passes when it is not empty or a placeholder, does not start with a failure word, does not start with `skipped` unless it is `skipped: <reason>` with a reason, and whose first word is not `inconclusive` or `preview`. These pass: `pass (exit 0, panel PASS, recruiter and hiring-manager lenses)`, the form [docs/review.md](../review.md) gives; `pass`; `passed`; `ok`; and `skipped: the posting closes today`, as a skip. These are now problems: `INCONCLUSIVE`, `inconclusive (exit 0, panel INCONCLUSIVE)`, `**INCONCLUSIVE**`, `preview`, `Preview (no reads made)` and `_preview_`. Every other line is read as revision 1 reads it.

**R2.4 Output and exit.** The new problem is one more `FAIL` line in section 8, in sheet order with the other problems of result values, and it counts toward `<m>`. The value is not printed.

**R2.5 Known limits.** Section 10 gains:

- Only the first word is read: `pass (exit 0, panel INCONCLUSIVE)` and `exit 0, panel INCONCLUSIVE` still pass, and so do `previewed` and `previews`.
- A skip whose reason says inconclusive or preview passes as a skip, and is printed.

**This changes an answer:** a sheet whose `Fresh reader` line starts with `inconclusive` or `preview` was `READY` (exit `0`) under revision 1 and is `NOT READY` (exit `1`) under revision 2. No other sheet changes its answer.

## Revision 3 (draft, not signed)

Drafted on 2026-12-15 on the owner's written instruction of the same day, for the maintainer's signature. Nothing above is edited, and the `Revision:` header stays at 2 until the maintainer signs this section. Until then the code follows this draft. It adds three notes to the verdict line of section 8. None of them is a problem, and none changes a verdict or an exit status.

**R3.1 What revision 2 leaves unsaid.** A sheet with no `Resume` line in its Checks section is `READY` without saying that no résumé file was checked. A line `Status: NOT SENT` and a line `- Hold: <reason>` are read like any other line: outside the section they are ignored, and inside it a `Hold` line is a result line that is not required, so its value passes unless it is empty, a placeholder or a failure.

**R3.2 The notes.** The verdict line, `READY` or `NOT READY`, gains these endings, in this order, before the ending of section 7:

- `; resume: NOT CHECKED (no Resume line in ## Checks)` when the Checks section has no `Resume` result line, also when a `Resume` line stands outside it (which section 5 already makes a problem).
- `; status: NOT SENT` when any line of the sheet is `Status: <value>` or `- Status: <value>` and the value starts with the words `not sent` (case ignored, whole words, judged on the copy that "How a value is read" describes, trailing `.` removed). Markdown emphasis characters around the name are not read, so `**Status:** Not sent.` counts. Another value adds no note.
- `; on hold (<n> Hold line)` or `; on hold (<n> Hold lines)` when the sheet holds `<n>` lines of the form `- Hold: <value>`, inside the Checks section or outside it, the name compared as above. The value is not printed.

**R3.3 Output and exit.** Every other line of section 8 is unchanged, and so are the verdict word and the exit status of every sheet. A configured barred list leaves no ending of section 7, so the notes then end the line.

**R3.4 Known limits.** Section 10 gains:

- Only a `Status` value that starts with `not sent` is said; `Status: draft`, `Status: on hold` or `Status: unsent` add no note.
- An `Attachment` line is not asked for: a letter sheet with no `Attachment` line gets no note for it.
- A `Hold` line is counted, never judged: `- Hold: none` counts as one.

**This changes no answer:** the verdict word and exit status of every sheet are as under revision 2. The verdict line of a sheet with no `Resume` line in its Checks section, or with a `Status` line that says not sent, or with a `Hold` line, is longer.
