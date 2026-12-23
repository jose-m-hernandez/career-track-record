# The fixed programs CTR starts: `pdftotext`, `pdfinfo` and `git`

Date: 2026-12-22

## The rule

> **Besides the two programs a user may name, CTR starts three fixed programs:
> `pdftotext` (`pdf_text.py`), `pdfinfo` (`pdf_links.py`) and `git`
> (`record_folder.py`). Each is found on the search path by its name, and no option,
> setting or environment variable of CTR names another in its place. Each has one
> launcher module that makes one `subprocess.run` call with an argument list, never a
> shell, and with a timeout, and is excused in the `ALLOW_LIST` of
> `tests/test_no_network.py` for importing `subprocess` and nothing else. A fourth
> fixed program needs a new record.**

## Why

- `pdftotext` reads a PDF's text.
- `pdfinfo` gives the check the web address of the links it lists in a PDF, which
  neither text read holds. It does not list every address
  (`docs/specs/barred.md` section 3.5). It comes with poppler, as `pdftotext` does, so
  it adds no new install for most people. Its one call also asks it for its version
  (`pdfinfo -v`), because an older release cuts an address short and says nothing.
- `git` is asked whether a record folder tracks or ignores a file before a command
  writes there.

`pdfinfo` has its own module, not a second call in `pdf_text.py`, so that the test
pins each program's arguments on their own.

The rule of `2026-12-19-two-outside-programs-a-reader-command-and-chrome-with-renderer-chrome.md`
stands: exactly two outside programs may be named by the user, a reader command and
Chrome or Chromium. Nobody can name `pdftotext`, `pdfinfo` or `git`. With this, five
modules start a program; the 2026-12-19 update note in
`2026-10-27-one-module-per-outside-program.md` lists the four there were before.
