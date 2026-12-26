# Contributing

**Pull requests from outside contributors are not being accepted yet.** Before any outside code can be
merged, a contributor licence agreement has to be in place, because the project
is offered under the AGPL and under a commercial licence. Until then, please
open an issue to report a bug or suggest a change, except for a security problem
(see [SECURITY.md](SECURITY.md)).

## How changes are made here

- Every change adds a line to `CHANGELOG.md` under `## [Unreleased]`.
- Every change that alters behaviour adds or updates a test.
- A change that sets a rule records it in `docs/decisions/`, one decision per
  file, named `YYYY-MM-DD-<slug>.md`.
- Commit messages read `<area>: <what changed>`, in the imperative.
- Nothing is committed straight to `main`. Every change, the maintainer's included,
  lands through a pull request.
- Every change is reviewed independently before it lands.
- Outside [The barred-strings scan](#the-barred-strings-scan) below, when you mean `ci/barred_strings.py`, write "the maintainer barred-strings scan" at its first mention in a bullet or paragraph; later in that bullet or paragraph "the scan" is enough, and "barred-strings" is never written alone. A "barred entry" is a line in a private list, and "entry" alone is not used for anything else in the same bullet.
- A limit that is accepted rather than fixed gets a one-line `# Known limit:` comment beside the nearest test, not a separate doc file. A limit that a user of a tool can meet is also stated in that tool's spec or the README.
- A module that must start an outside program is the only module that starts it, makes one call, and is excused in the `ALLOW_LIST` of `tests/test_no_network.py` for importing `subprocess` and nothing else.
- A reader command is the one outside program a user names: `ab_reader_command.py` is the only module that starts it, in one `subprocess.run` call with an argument list and never a shell, with `cwd` as the one keyword added to `pdf_text.py`'s call shape.
- Every committed file is valid UTF-8. A test that needs invalid bytes writes them at run time.
- Every committed file has exactly one row in `docs/provenance.md`, whose only columns are `path`, `harness`, `model` and `date`. A change that adds a file adds its row; a change that edits a file adds its harness and model to that row if they are missing and sets the date to the day of the change. `tests/test_provenance.py` checks that every file has a row and every row a file.
- Every date a change writes is the UTC day it is written (`date -u +%F`): a provenance row, a CHANGELOG release heading, a decision record's `Date:` or `Updated` line, and a spec's `Date:` line.
- A test module's `if __name__ == "__main__":` guard is its last statement.

## Running the tests

CI runs the whole suite in one process (`python3 -m unittest discover -s tests -t . -v`), which takes many minutes. To get the same tests faster on your own machine, run `python3 ci/run_shards.py --shards 4`: it runs each test module in its own process, four at a time, largest first, and prints one merged `Ran <n> tests` count with `OK` or `FAILED (failures=<a>, errors=<b>)`; name modules (`test_cli test_tone`) to run only those. It exits 0 when everything passes, 1 on any failure or error, 2 on bad usage. Run the discover command before you ask for a review if you need the exact CI result.

Three flags run fewer modules while you work. None of them is the gate: a quick run can pass while the full run fails, so run the full suite before you ask for a review.

- `--pipeline NAME` runs only the modules that `tests/pipelines.json` assigns to NAME; an unknown NAME exits 2 and lists the valid names. It does not catch a break in another pipeline's modules.
- `--changed` asks `git diff --name-only` for the files that differ from `origin/main` (committed, staged or not). A changed `tests/test_*.py` runs that module; a changed `src/career_track_record/<name>.py` runs every module of each pipeline whose test modules import it by their own import statements. When nothing changed maps to a module, it runs the full suite. It does not catch a module that reaches the changed file only through another source module, a helper in `tests/support/` or a CLI started in a child process, an untracked new file, or a change to docs, `ci/`, `tests/support/`, `tests/pipelines.json` or data files when something else changed too. It needs git and an `origin/main` ref, and exits 2 without them.
- `--quick`, only with `--changed`, also skips the modules listed as slow in the `SLOW` table of `ci/run_shards.py`, so it does not catch what those modules test.

## For the maintainer

- Before merging a pull request from a fork, fetch its head commit, run the maintainer barred-strings scan (`ci/barred_strings.py`) locally with the private list, and merge only if the scan is clean. CI does not run the scan and never holds the private list, because a branch's own script could print it.
- Approve an intentional use of a barred entry only in the private allow list, never in the repository.

## The barred-strings scan

The barred-strings scan, `ci/barred_strings.py` (a maintainer check on this repository's history, not the `barred` tool), is not run by CI, and CI never holds its private list, because a branch's own script could print it. The owner scans each open pull request from their own machine. It checks committed history, not uncommitted edits. To run it locally, keep a list file outside the repository and run:

    BARRED_STRINGS_PATH=/path/to/list python3 ci/barred_strings.py --require-utf8

`barred`, `absence` (when its declaration names no list) and `ready` also read `BARRED_STRINGS_PATH`, so setting it for this scan also changes the list those commands use when you don't name one.

The first entry in the list must be a canary: `barred-strings-canary-` followed by at least 8 letters or digits. The scan prints each hit's entry number and where it was found. It never prints the matched text. Exit 0 means clean, 1 a hit, 2 the scan could not run. With `--require-utf8`, a file in history that is not UTF-8 text stops the run with exit 2.

An intentional use of a barred entry in one file's contents or one commit (a commit that quotes a barred string on purpose, say) can be approved privately by the maintainer; the scan then accepts that entry there and still fails everywhere else. A file name or branch name is never approved.
