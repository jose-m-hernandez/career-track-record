# Two outside programs a user names: a reader command, and Chrome only with `--renderer chrome`

Date: 2026-12-19

> **Superseded in part.** This record replaces the words "the one outside program a
> user names" in `2026-10-29-a-reader-command-is-the-one-outside-program-a-user-names.md`.
> Everything else in that record stands.

## The rule

> **Exactly two outside programs may be named by the user: a reader command, and
> Chrome or Chromium through the environment variable `CTR_CHROME`. `CTR_CHROME` is
> read only when the command is run with `--renderer chrome`; with the built-in
> renderer, which is the default, the variable is ignored and no browser starts.
> Each program has one launcher module and nothing else starts it:
> `ab_reader_command.py` for the reader command and `chrome_print.py` for Chrome.
> Each makes one `subprocess.run` call with an argument list, never a shell, and is
> excused in the `ALLOW_LIST` of `tests/test_no_network.py` for importing
> `subprocess` and nothing else. A third user-named program needs a new record.**

## Why

The 2026-10-29 record said a reader command is "the one" outside program a user
names. Chrome printing already ships (`--renderer chrome`, in `chrome_print.py`),
and a user can name its executable with `CTR_CHROME`, so the word "one" was no
longer true of the code. A rule that the code already breaks hides which of the two
is the exception, so the rule now says what is true and keeps it small.

What stays as in the earlier records:

- `pdf_text.py` still runs a pinned `pdftotext` and may not take a user-named program
  (`2026-10-27-one-module-per-outside-program.md` is unchanged).
- The reader command's call shape is unchanged: one call, an argument list, `cwd` as
  the one added keyword.
- Chrome's call is pinned in the same way by
  `test_chrome_print_uses_subprocess_in_the_one_known_shape`: a list of arguments, no
  shell, `stdin` closed, output captured, a 30-second timeout, and an isolated profile
  folder with networking, sync, extensions and keychain use turned off.
- The ban on network and mail imports is unchanged. What the program itself does is
  outside what a test can see.

`CTR_CHROME` is checked before use. A bare name is looked up on the search path; a
path is used as that file even when it is not on the search path. Either way the file
must be executable, or the command stops with "CTR_CHROME is not an executable Chrome
or Chromium path". It never runs through a shell.
