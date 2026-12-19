# One module per outside program

Date: 2026-10-27

> **Updated 2026-12-19:** four modules under `src/career_track_record/` now start an outside program, each the only one that starts it: `pdf_text.py` (`pdftotext`), `ab_reader_command.py` (the reader command a user names), `record_folder.py` (`git`) and `chrome_print.py` (Chrome or Chromium). The rule covers the package; the maintainer scripts in `ci/` are not scanned by the test. The rule is unchanged.

## The rule

> **A module that must start an outside program is the only module that starts
> it, makes one call, and is excused in the `ALLOW_LIST` of
> `tests/test_no_network.py` for importing `subprocess` and nothing else.**

## Why

With one module and one call, the no-network test can excuse a single import in
a single file and pin the shape of that call. A second program, or a second
call, fails the test.

The first such module was `pdf_text.py`, which runs `pdftotext`; the update above lists them all.

The test does not track aliases, chains of `getattr` or other lookups, or names
built from strings, and those stay stated limits in the test's docstring.
`getattr` itself is allowed, because the tools use it.
