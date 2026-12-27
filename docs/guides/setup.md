# `track-record setup`

Choose your record folder once, so the other commands can find your files without a path on every run. `setup` asks for the folder, writes a small config that names it, and makes the folder with the same layout [`start`](start.md) makes. It runs no check.

    track-record setup
    track-record setup --folder PATH
    track-record setup --show

With no option, `setup` asks where the folder should be the first time. On a later run it shows the folder the config names and asks `Keep it? [Y/n]`, and asks for a new place only if you answer no. With `--folder PATH` it uses `PATH` and asks nothing. Run with no terminal and no `--folder`, as from a script, it stops with exit 2:

    cannot run: setup needs --folder when it is not run in a terminal

When it asks, it offers three places: a folder named `career-record` in your home folder, the default; `my-record` in the folder you are standing in, which stays private only while git ignores it; and a path you type. A relative path, typed or given to `--folder`, is taken from the folder you are standing in. [`start`](start.md#where-your-files-live), run before any `setup`, chooses differently.

## What it writes

One config file, which names the record folder, and the folders below. The config is `$CTR_CONFIG_DIR/config.json` if that variable is set, else `$XDG_CONFIG_HOME/track-record/config.json`, else `~/.config/track-record/config.json`. These are the lines a run with `--folder` prints. The folder and config paths here are invented:

    Setup done.
    config: /home/you/.config/track-record/config.json
    record folder: /home/you/my-record
      layout.txt     which layout this record folder uses
      README.md      what every file and column is
      sources/       old résumés, letters and notes you collect here; approve reads them
      record/        your tables: claims.csv, approvals.csv, jobs.csv, sources.csv, facts.csv, terms.csv
      applications/  one folder per job, made by start: the posting, your versions, reader tests and the files to send
    Create these in your record folder when you need them; the commands look for them there:
      postings/         job postings you save to scan together (keywords reads them by default)
      barred-list.txt   your barred wording list (barred)
      tone-rules.json   your tone rules (tone; the shipped rules are used without it)
    made the file that roles and claims --placement read: /home/you/my-record/record/roles.txt
    next: start an application with track-record start (docs/guides/start.md), or list the folders you want to gather from (docs/guides/gather.md)

A run that changes the folder the config names ends with one more line, `The old folder is unchanged: OLD-FOLDER`, where `OLD-FOLDER` is the earlier folder's path. The line that starts `made the file` is printed only when `record/roles.txt` was not there yet.

Besides the config, `setup` writes `layout.txt`, `README.md` and the six tables in `record/`, each with its header row and no other row, and `record/roles.txt`, the file `roles` and `claims --placement` read, and makes the three folders, as `start` does the first time it uses a folder. An existing file or table is not written again. A link to something that is not there, at `layout.txt`, `README.md`, `sources/`, `record/`, `applications/` or one of the six tables `setup` writes in `record/` (`jobs.csv`, `sources.csv`, `facts.csv`, `claims.csv`, `approvals.csv`, `terms.csv`), stops `setup` and `start` before anything is written. The three at the end are the ones you make yourself, in the record folder, when you need them. `start` saves each application's posting in that application's `posting/` folder; `postings/` is for postings you save yourself to scan together with `keywords`.

A folder that already holds things, such as `postings/`, `drafts/` and `plans/` from an earlier `setup`, a `.DS_Store` or files of your own, gains the layout beside them, and nothing there is moved. A record folder from an earlier version, one with `claims-list.txt`, `approvals.tsv` or `terms.tsv` at its top and no `layout.txt`, is left as it is: `setup` still records it, says `Config written; nothing was made in the record folder.` in place of `Setup done.`, and names `track-record upgrade --folder PATH`, which shows what would move. One of the links to nothing named above stops `setup` on such a folder too, before anything is written. A folder at layout 1 keeps working; the same command moves it to layout 2, which holds lines that rest on your word, and after that a copy of track-record 0.43.0 refuses the folder.

After an upgrade, run `track-record status`, then the [claims check](claims.md) on a page you already use, to see that each sentence still passes.

`approve` reads the files in `sources/` when it lists a proposal, so the old résumés and letters you keep there are the ones it quotes. See [the approve guide](approve.md).

One more file is optional and is not in those lines: `ready-checks.txt`, which names the checks [`ready`](ready.md) requires in place of its default four.

## Tab-separated files

These are the files a person may read or edit that can hold tabs. **May be CSV** means the same table may be kept as CSV, with named columns in a header row; the other files say why not.

| File | What reads it | CSV, or why not |
| --- | --- | --- |
| `proposals.txt`, or one written for you such as `resume-v1-proposals.txt` | `approve`; `start`, `version`, `take-back` and `finish` also read an earlier one, so your edits are not written over | Tabs only: your sentences and any words they quote can hold commas and quotation marks, and a tab lets these stand as you type them, without quoting. Put one tab between the parts of each line, as the [approve guide](approve.md) shows. |
| your keyword table, such as `keywords.tsv` | `keyword-count`, `polish compare --keyword-table`, and your AI app when it updates the table | May be CSV: end the name in `.csv`, with the same columns in a header row and the `posting-sha256:` line first ([keyword-count](keyword-count.md#the-table)) |
| `barred-list.txt`, or any list you give `barred` or `absence` | `barred`, `absence`, `ready` | Not a table: one entry per line, and a tab only before the `word` flag ([barred spec § 3.1](../specs/barred.md#31-the-list-file)) |
| claims list, `claims-list.txt` | `claims`, `approve`, and the other commands that check or pick lines from it, such as `build`, `change-page`, `polish`, `find-lines` and `roles` | May be CSV: `record/claims.csv` ([claims](claims.md)) |
| approval table, `approvals.tsv` | `approve`, `claims --require-approval-record`, and every other command that checks or picks lines from your claims list, such as `build`, `change-page`, `polish`, `find-lines` and `roles`, so that a withdrawn yes does not count | May be CSV: `approvals.csv`, beside a `.csv` claims list |
| term table, `terms.tsv` | `keywords`, `change-page` | May be CSV: `record/terms.csv`, the same columns in the same order ([keyword scan spec](../specs/keyword-scan.md#term-table-forms-signed-2026-12-22)) |
| jobs, sources and facts tables | `gather evidence`, `claims --placement`, `roles`, `polish` (facts), `record --ingest` | May be CSV. `record --ingest` adds facts only to a CSV table ([record](record.md#proposed-facts-checked-against-their-source-quote)) |
| proposed facts | `record --ingest` | May be CSV |
| any table your record declaration names | `record` | May be CSV: give its format as `csv` |
| series file | `ab`, `packet` | May be CSV ([ab](ab.md#keep-a-series-of-drafts)) |
| the list `gather inventory` writes | `gather mine` | May be CSV: end the `output` name in `.csv` |
| `manifest.tsv` in a packet round (written for you; do not edit) | `packet score`, and a later round that follows this one in a series | Stays tabs: a signed spec sets one role, one tab and a code computed from the part's contents on each line, and `score` compares the file exactly, so a new form would have to keep reading the old one or rounds already run would be refused ([series spec, parts manifest](../specs/series.md#the-parts-manifest)). |
| `key.txt` in a run folder (written for you; do not edit) | `ab score`, `panel score`, `packet score`, `try` (for its summary), and later runs that build on this one | Stays tabs: it is the tool's own note of which read was which, you never edit it, and run folders you already have are written this way. `score` refuses to score a run whose own `key.txt` has changed. |
| a polish lock, such as `resume.lock` (written for you; do not edit) | `polish compare`, `polish lock --supersedes` | Claim and fact rows stay tabs: you never edit this file, its form is fixed by a signed spec, and locks you already have are written this way ([spec § 3.1](../specs/keyword-polish-checks.md#31-command-shape)). |
| `tests/lens-evals/trials.tsv`, in your copy of the tool, once you grade a batch | your AI app, which looks for a row before a lens reads a real draft ([walk skill](../../skills/walk-the-method/SKILL.md)), and `ci/lens_eval.py`, which adds rows ([lens cases](../../tests/lens-evals/README.md)) | Stays tabs: a script (`ci/lens_eval.py`) writes every row and nobody edits it by hand; do not edit or remove one. |
| `tests/lens-evals/scores.tsv`, in your copy of the tool | history only ([lens cases](../../tests/lens-evals/README.md)) | Stays tabs: no command adds a row to it. |
| `tests/lens-evals/cases.tsv`, in your copy of the tool | `ci/lens_eval.py plan` and `propose`; a person writes `checked_by` ([lens cases](../../tests/lens-evals/README.md)) | Stays tabs: the command reads this exact header and five tab-separated fields. |
| `tests/lens-evals/test-plans.tsv`, in your copy of the tool, once you plan a live test batch | `ci/lens_eval.py plan`; a person removes the lines of a batch never run ([lens cases](../../tests/lens-evals/README.md)) | Stays tabs: the command writes every row. A file written before its `kind`, `lens_sha256` and `effort` columns existed is refused until you add the ones it lacks, last and in that order, and fill each row from its batch's `batch.json`. |
| `tests/lens-evals/candidates.tsv`, in your copy of the tool, once you gate a batch | `ci/lens_eval.py plan` and `gate` ([lens cases](../../tests/lens-evals/README.md)) | Stays tabs: the command writes every row. |

## What it changes for the other commands

Once `setup` has named a folder, `barred`, `claims`, `tone` and `keywords` look for their files there, without a path on the command line. `--show` prints the config it found and the file each command would use. It prints these lines for the invented folder above, run right after `setup` and before you have written any of the files:

    config: /home/you/.config/track-record/config.json (found)
    record folder: /home/you/my-record (not checked)
    barred --list: /home/you/my-record/barred-list.txt (not checked)
    claims --list: /home/you/my-record/record/claims.csv (not checked)
    tone --rules: /home/you/my-record/tone-rules.json (not checked)
    keywords --postings: /home/you/my-record/postings (not checked)
    keywords --terms: /home/you/my-record/record/terms.csv (not checked)

`keywords --postings` is the `postings/` folder you make yourself, as listed above; until `record/terms.csv` has a row, `keywords` refuses with `term table has no rows`; then, until `postings/` holds a `.txt` posting, it refuses with `postings folder has no .txt files`. To scan one application's posting instead, give `--postings` that application's `posting/` folder.

For `barred`, which lists its default as `$BARRED_STRINGS_PATH`, else your record folder, see [the barred guide](barred.md).

## Exit codes

- 0: done, kept or shown.
- 1: the folder is refused, because git tracks it, or because it is in a work tree that does not ignore it.
- 2: `setup` cannot run.
