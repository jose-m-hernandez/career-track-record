# `track-record ready`

Before you send something, `ready` checks that each pre-send check you require has a recorded result, or a skip with a reason. It records nothing, writes nothing, and cannot judge whether a check was done well.

    track-record ready SHEET.md
    track-record ready --control "Your Name" SHEET.md

## The sheet

Keep one sheet per application, as a text or Markdown file with a `## Checks` section. Each result is a line `- Name: value`. By default it asks for `Claims`, `Wording`, `Keywords` and `Fresh reader`. This invented sheet is `sheet.md`:

    # Example Corp., records clerk: Dana Example

    ## Checks

    - Claims: claims exit 0, control found
    - Wording: read aloud, two lines changed
    - Keywords: TBD
    - Fresh reader: skipped: the posting closes today
    - Resume: resume.txt

`resume.txt` sits in the same folder and holds two lines:

    Dana Example
    Records clerk at Example Corp.

With no barred list configured, `track-record ready sheet.md` prints this and exits `1`:

    FAIL  Keywords: the value is empty or a placeholder
    SKIP  Fresh reader: the posting closes today
    barred: not run (no list configured)
    NOT READY  sheet.md: 1 problems; barred: NOT CHECKED (no list configured)

`ready` treats a value as a placeholder if it starts with `tbc`, `tbd`, `todo`, `pending`, `running`, `n/a`, `not run`, `not yet`, `not done` or `not checked`. The next character, if any, must be something other than a letter, digit or underscore. Empty values, `?`, `??`, `???`, `…`, `-`, `na`, `none`, `xxx` and values wholly enclosed in `<...>` or `[...]` are also placeholders. The comparison ignores case, surrounding whitespace and trailing periods. Run the keyword check and write what came of it, or write `skipped:` and why. A result that starts with `fail`, `failed`, `fails`, `not passed` or `did not pass` is a problem too, also in bold or other Markdown emphasis (the characters `*`, `_`, `` ` `` and `~` are not read when a result is judged), and so is a skip written any other way than `skipped: <reason>`, such as `skipped for now`. A `Fresh reader` result that starts with `inconclusive` or `preview` is a problem as well: neither is a pass. When all required checks have an accepted result or a skip with a reason and there are no other problems, the verdict line reads `READY`, with how many were recorded and how many skipped, and one more line follows it: `READY means the checks are recorded, not that the sheet may be sent.` Read the skips: they are printed every time.

## Which command answers each check

| Check | Command |
| --- | --- |
| `Claims` | `track-record claims --list FILE --control TEXT FILE [FILE ...]` |
| `Wording` | `track-record tone FILE [FILE ...]` |
| `Keywords` | `track-record keywords report --postings DIR --terms FILE --copy FILE [FILE ...]` |
| `Fresh reader` | `track-record panel score PLAN` |

The order to run them in is [the review method](../review.md).

## Resume and Attachment

`- Resume: path` and `- Attachment: path` are optional. They belong in the `## Checks` section: anywhere else in the sheet, each such line is a problem and its file is not checked. A path may be absolute, start with `~`, or be relative to the sheet's folder. It is a problem if there is no such file, if the file is in a place whose name contains `superseded`, or if a `SHA256SUMS` file beside it does not list it with its current sha256. If a `SHA256SUMS` beside a named file is unreadable or malformed, the run ends with one `cannot run:` line and exits 2.

## What the verdict line also says

`ready` does not judge three things a sheet may hold, so the verdict line says them instead, before any barred ending, without changing the verdict or the exit status ([spec](../specs/ready.md), revision 3, a draft not yet signed):

- `; resume: NOT CHECKED (no Resume line in ## Checks)` when the Checks section names no résumé file, so a `READY` sheet never hides that no résumé was checked;
- `; status: NOT SENT` when a line such as `Status: NOT SENT` says the draft has not gone out;
- `; on hold (1 Hold line)` for each `- Hold: <reason>` line, inside the section or outside it. The reason is not printed: read it in the sheet.

For example, a sheet that records all four checks, names no `Resume`, and holds `Status: NOT SENT` and one `Hold` line ends with:

    READY  sheet.md: 4 required checks recorded, 0 skipped; resume: NOT CHECKED (no Resume line in ## Checks); status: NOT SENT; on hold (1 Hold line); barred: NOT CHECKED (no list configured)
    READY means the checks are recorded, not that the sheet may be sent.

## Barred wording

You name your barred list with `BARRED_STRINGS_PATH`, or by keeping it as `barred-list.txt` in your record folder. With neither, the barred check does not run, and the verdict line, `READY` or `NOT READY`, ends `; barred: NOT CHECKED (no list configured)`. With either, `ready` also runs the [barred](barred.md) check over the sheet and each named file. Give `--control` a string that every one of them holds, such as your name. With the sheet above, a list named by `BARRED_STRINGS_PATH` and `--control "Dana Example"`, the output is:

    FAIL  Keywords: the value is empty or a placeholder
    SKIP  Fresh reader: the posting closes today
    OK    sheet.md: 0 of 2 entries (control found; 222 chars)
    OK    resume.txt: 0 of 2 entries (control found; 44 chars)
    NOT READY  sheet.md: 1 problems

With a list configured and no `--control`, or with a file the check cannot read or that holds no control, there is no verdict: `ready` prints one `cannot run: ...` line and exits `2`.

## Your own required checks

To require other names, write them in `ready-checks.txt` in your record folder (see [the setup guide](setup.md)), one per line. Blank lines and lines starting `#` are skipped. The file replaces the default four.

## Exit codes

- 0: ready.
- 1: not ready.
- 2: cannot judge, with one `cannot run: ...` line. 2 is not a pass.

## What it cannot tell

`ready` reads your recorded results, checks the named Resume and Attachment files, and runs `barred` when a barred list is configured. For the other checks, it relies on what you recorded. A `## Checks` line inside a code block or a comment is read too.

Spec: [docs/specs/ready.md](../specs/ready.md).
