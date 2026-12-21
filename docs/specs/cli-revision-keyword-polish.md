# Proposed revision of cli.md: the keyword counter and the polish checks

Status: draft, not signed.
Date: 2026-12-21.

This file proposes a change to [cli.md](cli.md), for the owner to sign. It edits nothing: cli.md is signed and pinned by its hash, and its body still lists twenty-seven commands. Until the owner signs, the three commands below run and answer `--help`, and `<cli> --help` does not list them.

[keyword-polish-checks.md](keyword-polish-checks.md) (revision 7) is the spec that governs all three.

## The three commands

1. `<cli> keyword-count TABLE --posting FILE --text FILE [--earlier FILE] [--repeat-limit N] [--control TEXT]... [--out FILE]` counts a person's keyword table in one text and checks that every line of one posting is accounted for. It writes one new file, and only with `--out`.
2. `<cli> polish lock PARENT --claims FILE --facts FILE --control TEXT [--control TEXT]... --out LOCK [--supersedes OLDLOCK --authorized-by TEXT]` writes one new lock file for a text that passes the claims check.
3. `<cli> polish compare LOCK PARENT RESULT --claims FILE --facts FILE --decision changed|no-change --tells FILE --control TEXT [--control TEXT]... [--added-claims-reviewed FILE] [--keyword-table TABLE --posting FILE] [--show-text]` checks one polish pass against a lock and writes one new file, `LOCK.pass`.

## What would change in cli.md

- **Section 1** names keyword-polish-checks.md as the spec that governs `keyword-count` and `polish`.
- **Section 2** gains the three command lines above. It says that `keyword-count` reads no configuration, and that `polish` reads the config only at its default location and refuses when `CTR_CONFIG_DIR` or `XDG_CONFIG_HOME` is set.
- **Section 4** lists `<cli> keyword-count`, `<cli> polish`, `<cli> polish lock` and `<cli> polish compare` among what accepts `-h` and `--help`. The help list gains two lines, and its count becomes twenty-nine:
  - keyword-count: check your keyword table against one résumé and one posting
  - polish: lock a finished text and check one polish pass against it
- **Section 5** is unchanged: this draft does not promise the exact help text of either command.

Nothing else in cli.md changes. The change that applies a signed revision also adds the two lines to the help list in the code and to the test that pins it.
