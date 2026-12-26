# Exit codes

A command ends with a number that a script, or your AI app, can read. Every tool exits 0, 1 or 2. In general:

- **0**: it ran, and there is nothing to fix.
- **1**: it ran, and it found something to fix or refused something.
- **2**: it gave no answer, because it could not run or could not see enough of a file. **2 is not a pass.**

A file marked DEAD is one that the check could not vouch for: unreadable, too short, or without the control phrase that has to be there. [Why you can trust a result](trust.md) says why that matters.

What each number means for each tool, in the order of [the commands](commands.md):

## One application, start to finish

- `track-record start`: Exit 0 means the application was made, and 2 means it stopped, with a line starting `Stopped:` that says why.
- `track-record status`: Exit 0 means the list or the checklist was printed, and 2 means it stopped. It says what is left in words, not in the exit code.
- `track-record version`: Exit 0 means the version was added, or its text is the latest version's already, and 2 means it stopped and added nothing.
- `track-record finish`: Exit 0 means the files to send are there and every check on them passed. Exit 1 means it is not finished: a line is not approved, the letter lacks a part, or a check on a finished PDF failed. Exit 2 means it stopped.
- `track-record take-back`: Exit 0 means your edit was read back, and 2 means it stopped and added nothing.
- `track-record upgrade`: Exit 0 means it listed what would move or, with `--yes`, made the change, and 2 means it stopped.

## Gather your history

- `track-record gather inventory`: Exit 0 means the list is complete, 1 means it is written but a file or folder is unreadable or not downloaded, and 2 means no list was written.
- `track-record gather mine`: Exit 0 means every listed file to be searched was, 1 means some were not, and 2 means DEAD or the command could not run. 2 is not a pass, and never means "none found".
- `track-record gather evidence`: Exit 0 means no finding, 1 means a finding, and 2 means DEAD or the command could not run. 2 is not a pass. A clean run says the tables hold together, not that a fact is true.
- `track-record gather add`: Exit 0 means every line is one it would add or one you already hold, 1 means at least one line is refused (with `--yes` the others are still added), and 2 means DEAD or the command could not run. Without `--yes` nothing is written, whatever the exit.
- `track-record gather authors`: Exit 0 means at least one header was found, even if some files could not be read, and 2 means no header was found, the control failed or the command could not run.
- `track-record gather fleet`: Exit 0 means at least one declaring repository remains, 1 means packages matched but none remains after your exclusions, and 2 means DEAD, no package matched or the command could not run.
- `track-record authorship`: Exit 0 means a result or an identity listing, and 2 means DEAD or the command could not run.

## Prove what you say

- `track-record approve`: Exit 0 means the listing was shown or your answers were recorded, and 2 means it cannot run. It does not say that a sentence is true.
- `track-record claims`: Exit 0 means every file is OK. Exit 1 means a sentence is not approved, with `--stale-check` an approved entry no file uses, with `--check-sources` an approved quote or statement not found, with `--require-local-sources` an approved quote or statement it could not check or an approved entry with no source and no statement, or with `--require-approval-record` an approved sentence with no approval row or with its approval withdrawn. Exit 2 means a file is DEAD, with `--check-sources` an approved entry's source cannot be read, or the gate couldn't run. With `--placement`, exit 0 means no sentence was found under the wrong job, 1 means at least one was, or its facts name no job, and 2 means DEAD or the check couldn't run.
- `track-record find-lines`: Exit 0 means the search ran, whether or not a line matched, 1 means a versions file or a version could not be read, so "used in" may be incomplete, and 2 means it cannot run.
- `track-record record`: Exit 0 means every check is OK (or, with `--report-only`, none is DEAD), 1 means a check found a problem, and 2 means a check is DEAD or the check couldn't run. With `--ingest`, exit 0 means every proposed row is one to add or one already held, 1 means a row was refused, and 2 means DEAD or the command could not run. A run in which no row gets as far as opening a source is DEAD, even though its rows were refused. With `--yes`, a run that exits 1 still adds the rows that passed.
- `track-record roles`: Exit 0 means the file was written, 1 means it was written with at least one `MISSING MONTH` or `NOT STATED`, and 2 means it cannot run or, without `--form`, no approved sentence is linked to a job.

## Aim at one posting

- `track-record save-posting`: Exit 0 means the sidecar was written (or help was printed), and 2 means the command couldn't run and wrote nothing.
- `track-record keywords`: Exit status for every mode: 0 means the run worked, whether or not it found gaps; 2 means it cannot run. In this version no mode exits 1. Spec: [docs/specs/keyword-scan.md](specs/keyword-scan.md).
- `track-record keyword-count`: Exit 0 means the proof is met, 1 means findings, and 2 means it cannot run.

## Write and polish

- `track-record drafts`: Exit 0 means every rule holds, 1 means a fault that `check` reports or `extract` refuses, and 2 means a DEAD check or that the command could not run. With `sends`, exit 0 means every send listed is OK or there is none to list, 1 means at least one send is not OK, and 2 means the command could not run, which includes finding no application (`DEAD`). `drafts after-send` exits 1 also when there is no send section.
- `track-record build` exits 0 when the PDF was written and the checks that ran passed, 1 for findings, and 2 when the build or a check could not run. If the browser cannot print, it saves HTML beside the requested PDF. See the [build guide](guides/build.md).
- `track-record polish lock`: Exit 0 means the lock was written and 2 means anything else.
- `track-record polish compare`: Exit 0 means every check ran clean, 1 means a finding or a keyword recount that was not run, and 2 means it cannot run.

## Check before you send

- `track-record change-page`: Exit 0 means the page is written and every sentence in the draft is approved, 1 means the page is written and the claims check found a problem, and 2 means no page is written. 2 is not a pass.
- `track-record barred`: Exit 0 means every file is OK, 1 means a match, and 2 means the check couldn't vouch for a file, or couldn't run. An OK on a line that ends `link addresses NOT READ` does not cover the web addresses behind the links in that PDF.
- `track-record tone`: Exit 0 means no errors (warnings allowed), 1 means at least one error, and 2 means the check couldn't run.
- `track-record absence`: Exit 0 means CLEAN, 1 means a term was found, and 2 means the search is DEAD or the command could not run. 2 is not a pass. A list entry that occurs inside one of the verdict words (`CLEAN`, `FOUND`, `DEAD`, `control found`) is refused unless it has the `word` flag and does not match there as a whole word.
- `track-record parse`: Exit 0 means every file is OK, 1 means at least one finding and no file is DEAD, and 2 means a file is DEAD or the command could not run. 2 is not a pass.
- `track-record wrapped-compounds`: Exit 0 means no split hyphenated word needs a fix, 1 means at least one finding, and 2 means a file is DEAD or the command could not run. 2 is not a pass.
- `track-record page-budget`: Exit 0 means within the limits you gave, 1 means over a limit, and 2 means a file is DEAD or the command could not run. 2 is not a pass. It reads one column, and can still count wrong for some second columns, for a two-line bullet set with wide spacing, for a bullet whose last line sits at the right edge, and for a heading that reads like a wrapped line; the [known limits](guides/page-budget.md#known-limits) say which.
- `track-record ready`: Exit 0 means ready, 1 means not ready, and 2 means it cannot judge. 2 is not a pass. Ready means each required check has a recorded result or a stated skip, not that a check was done well.

## Test on readers

- `track-record try`: exit 0 means the preview or scored run completed, 1 means a scored run had failed or cut reads or a record-folder write was refused, and 2 means the command was refused or stopped.
- `track-record panel`: The exit codes for `freeze`, `run` and `score` are those of `ab`. For `check`, exit 0 means no findings, 1 means a finding, and 2 means the check was refused or a live reader was left unprobed.
- `track-record ab`: Exit 0 means `freeze` wrote the freeze file, or `run` or `score` completed and scored its replies, whatever the verdicts, or `run` only printed the commands because `--live` was absent. Exit 1 means it finished but a read failed, or the spend ceiling cut it short. Exit 2 means the command was refused or the run stopped early. For `check`, exit 0 means no findings, 1 means a finding, and 2 means the check was refused or a live reader was left unprobed.
- `track-record packet`: exit 0 means the run was scored, whatever the verdicts, or was a live preview; 1 means a read failed, the run was cut, no read was valid or the series write failed; 2 means it was refused or stopped early.

## Keep track

- `track-record note`: Exit 0 means the row was added, 1 means it was refused (a rule, or a damaged trail), and 2 means the command couldn't run.
- `track-record trail`: Exit 0 means done, 1 means it was refused (a rule, or a damaged trail), and 2 means the command couldn't run.
- `track-record report`: Exit 0 means the page was written, 1 means no page is written: the trail has no rows, is damaged or can't be read, or the record folder refuses the write, and 2 means the command couldn't run.
- `track-record answers check`: Exit 0 means no row was refused, 1 means a row was refused, and 2 means the command couldn't run.
- `track-record answers form`: Exit 0 means the run finished, 1 means a line names no row or a refused row, and 2 means the command couldn't run.
- `track-record setup`: Exit 0 means done, kept or shown, 1 means the folder is refused, because git tracks it or a work tree does not ignore it, and 2 means it cannot run.
