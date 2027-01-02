# `track-record try`

Prepare a résumé reader run for a saved posting. Give it UTF-8 plain text or a [build source](build.md) ending in `.md`. A saved posting can be plain UTF-8 text or use the [keyword scan's saved-posting format](../specs/keyword-scan.md). Add `--letter FILE` to have the panel read the résumé and cover letter together. Add `--alternate FILE` to compare the two résumés under A/B.

An application's `resume.md` or `letter.md` holds every version, so `try` does not read it: it stops with the exact `track-record drafts extract` command that writes the latest version out beside it, and you give `try` the file that command writes. `track-record version` prints the same command for each version it adds.

```sh
track-record try examples/build/resume.md examples/first-release/postings/support-coordinator.txt --out preview
```

Use `--name "Full Name"` for plain text. A build source supplies its name automatically. Repeat `--name` for spellings, short forms and aliases. Repeat `--contact` for other text to strip, such as an unlabeled mailing address. The command reports counts for name matches, labeled contact lines, emails, common phone formats, and web and contact links. It scans the resulting copies for those patterns again. It checks the copied posting, anchors and lenses too. Review the copies for any identification that needs a human read, such as rare job titles, unlisted initials, obfuscated addresses or a phone number formatted in an uncommon way.

The new output directory holds the redacted files and a frozen plan for each test. Before you decide whether to run it, check the recipient, reader command and estimated request count, including probes. The preview says which materials the reader will receive. Live probes send candidate names from résumé headers and `--name`, plus the public control name, without redaction. The documents for the reads are redacted separately. Preview starts no reader, even with `--reader fake`. The model reader in a preview plan is marked `not-blind`.

## Run the check

Review the default recruiter and hiring-manager lenses and both invented anchors in `panel/`. The strong anchor describes help desk support work and matches the invented [Support Coordinator posting](../../examples/first-release/postings/support-coordinator.txt). For a different posting, edit copies of the anchors to show clearly strong and weak evidence for that job. If you include a letter, each anchor should show the résumé and letter together. Supply the edited files using `--strong-anchor` and `--weak-anchor`. To supply edited lenses, pass `--lenses DIR` with `recruiter.lens.txt` and `hiring-manager.lens.txt`. Supply `--lens-author-edited-version yes` if an author of either replacement lens edited the version, or `no` otherwise.

For a live model reader, repeat your command with `--live --name "Ada Quill"` and a new `--out` directory. Substitute your name even when a build source supplies it for redaction.

For live runs, `try` passes the first explicit `--name` to `panel run` and `ab run` as `--author` and the others as repeated `--author-variant` values. After the separate reader check, each run probes the author once more and saves the answer. A reader that knows the author or answers unclearly is labelled `not blind`. Its scores do not count.

## Which reader

By default (`--reader agent`) the reader is your own agent app's command-line program, `claude` (or `codex` with `--agent codex`), started by the example reader with no tools, no saved session and an empty working folder, as the comments at the top of `examples/readers/model_reader.py` describe. It needs no API key: the reads count against your agent app's plan. The preview says how many requests a live run makes: the default panel is 18 reads and 3 probes for one name, kept small on purpose. Your agent app is signed in as you, and its settings may tell it who you are, so the plan marks it `not-blind` until a live check passes: it must say it knows nothing of your names and must know the public control. If it fails that check, `try` runs it anyway, marks it `not-blind`, and `SUMMARY.md` shows its scores in a table by lens and document marked "not counted". A name found in the redacted files still stops the run before any read. Tried live with `--reader agent --agent claude` on the shipped invented résumé and posting: the reader passed the check and both lenses were counted. Not tried live: `--agent codex`, and the not-counted table of a reader that fails the check, which was tried with the fake reader and saved replies only.

With `--reader model`, the installed example reader uses `OPENAI_API_KEY` from the environment and defaults to `gpt-4.1-mini`. Choose a different API model with `--model ID`. Each read sends a fresh, tool-free Responses API request with response storage disabled, no conversation or previous response, and only the current read's text. The reader starts no logged-in agent CLI. Live probes send the supplied candidate names and a public control name to the provider. The control defaults to Ada Lovelace and can be changed with `--control-name`.

The live plan counts that reader only after a check reports no prior knowledge of any supplied candidate name and recognizes the public control. A failed check stops the workflow before draft reads. This tests for prior knowledge by name. The reader can still recognize clues in the redacted writing.

To exercise the full file workflow locally with synthetic replies, add `--reader fake --live` instead. Fake scores and doubts are invented.

## Read the result

Model readers are not hiring outcomes: a score says what that reader said under that plan, not whether an employer will reply. `SUMMARY.md` says so too. Open `SUMMARY.md` for the existing panel and A/B verdicts, panel scores by lens, and candidate-read doubts to review as possible edits. Identical doubts with different capitalization, whitespace or terminal punctuation appear once. Full results, checks and replies stay in the run directory. The command changes no source documents.

The default panel requires all three scored version reads for a lens to reach seven for PASS, or at least two to score four or lower for FAIL. Its [anchor and headroom gates](panel.md) still apply. A/B allows any text difference and requires all three paired picks for one version to support or refute the default hypothesis. A result for an unrestricted comparison describes the readers' preference across the versions as a whole. [How to interpret A/B results](ab.md).

Exit 0 means a preview was prepared or the readers ran and their replies were scored. Exit 1 means a scored run had failed or cut reads, or a record-folder write was refused. Exit 2 means the command was refused or stopped. A verdict does not set the exit code.
