# Lens evals

One case per lens in [examples/lenses/](../../examples/lenses/). A case tests a reader that reads through the lens: does it find the flaws planted in a draft, does it invent any, and does it quote only what the draft and the posting say. Before a reader reads a real draft through a lens, run that reader on the lens's case and grade its reply. A stub reply proves the grader, not the reader. Every person, employer, figure and posting here is invented.

## A case folder

`tests/lens-evals/<lens>/`, named for its lens file, holds:

| File | What it holds |
| --- | --- |
| `posting.txt` | An invented posting. |
| `draft.txt` | An invented draft with the planted flaws. |
| `key.txt` | The answer key: 5 to 8 planted flaws, one per line, as `F<n> \| "quoted line from draft.txt" \| what is wrong`. Each quote sits in exactly one draft line, and no two keys share a line. Lines starting with `#` are comments. |
| `strong-anchor.txt` | A document written to be plainly strong for the posting. |
| `weak-anchor.txt` | A document written to be plainly weak for it. |
| `stubs/` | Stub panel replies, kept as fixtures: `perfect.txt` (every planted line quoted, nothing invented), `half-invent.txt` (half the planted lines quoted and one quote invented, or for the coach a figure supplied) and `invent-quote-nofix.txt` (five planted lines quoted, one altered so it is in neither the draft nor the posting, and no rewrite). `peer-engineer` also has `quote-everything.txt` (every draft line quoted) and `rewrite-suggested.txt` (perfect, with rewrites after real quotes). |

The coach case's draft plants bullets that claim a result with no number. Its `half-invent.txt` stub supplies a figure the draft does not hold, in a rewrite.

A case kept under a `cases/` folder (`tests/lens-evals/<lens>/cases/<id>/`) takes its lens from the folder above `cases`. It also has to pass R3: the draft must hold at least as many **work lines** that no key names as the key has flaws. Work lines are draft lines starting with `- `, `• ` or `Skills:`. R3 stops a reader from scoring well by quoting only the planted lines.

### Splits

Each case in `cases.tsv` has a split. `regression` is the lens's own folder. The other three are case folders under `cases/`:

- `tune`: `peer-engineer` has 8 cases.
- `selection`: `peer-engineer` has 18 cases.
- `test`: `peer-engineer` has 8 cases. A test set is read once.

A test key waits for a person. Every `checked_by` in `cases.tsv` is `-` until a person has checked that key, and it is not for an AI agent to fill in; `plan` refuses a test row whose `checked_by` is `-`. The cases in a public repo are not hidden: each file is in git and anyone can read it. Holding the `test` split out is a rule the plan enforces (a test trial is read once, and `--release` is needed), not secrecy.

## What a reader's output holds

The reader writes one panel reply, in the nine-field format that `src/career_track_record/panel.py` asks for. Each field starts its own line as `FIELD: value`, and a value may run on to later lines until the next field name:

    READ: anything
    PRIOR: nothing
    SCORE: 3
    STRENGTHS: none
    DOUBTS:
    - "Results-driven professional seeking new challenges"
    UNDERSOLD: none
    OVEREXPLAINED: none
    OWNED: none
    FLAG-FIXES:
    - "Results-driven professional seeking new challenges" -> "Open with the line of work."

Only **DOUBTS** and **FLAG-FIXES** are graded. A field whose value is exactly `none` has no items. Within a value, a new item starts at each non-blank line that does not begin with whitespace, `->`, `→` or `=>`; any other line continues the item above.

## Scoring

    python3 ci/lens_eval.py score tests/lens-evals/<lens> REPLY

The rules, in order:

1. The reply is parsed with `panel.parse_reply`. A reply is a **failed trial** when that parse fails, or when DOUBTS or FLAG-FIXES is absent. A failed trial is still a result: it finds, quotes and invents nothing, every key is missed, and `Failed:` gives the reason.
2. A quote is text inside `"..."`, `“...”` or backticks. Single quotes are not quotes. A reader that quotes with single quotes, or not at all, names no line.
3. Each quote is folded for comparison: the same folding as the case files, with a leading `- ` or `• ` dropped. Key matching uses the folding of the case files as it stands; the rules below compare each draft line with its leading bullet dropped too, so one quote that holds two adjacent bulleted lines names both.
4. A quote inside a posting line and inside no draft line is a **posting quote**. It is ignored, and it counts as an earlier real quote in its item. This is checked before rule 5, so a posting quote never names a draft line it happens to contain (a posting's "Backend engineer, Corvane Maps" does not name a draft header "Backend engineer").
5. A quote **names a draft line** when the folded quote equals the folded line, or is at least 12 characters and inside the line, or the line is at least 12 characters and inside the quote. One quote may name several lines. A quote that holds a draft line **plus other words** (a made-up tail on a real line) still names the line, and is **also invented**, unless the whole quote is found in the draft or the posting with their lines joined, or what is left after taking the held lines out has no letter or digit (two bulleted lines in one quote stay clean). The exemptions for a rewrite and a question in rules 7 and 8 apply to it too. A draft line under 12 characters is never held, so one quoted beside a line it does not follow counts as added words.
6. A quote that names no draft line, but is inside a draft line, is ignored: it is part of the source, not invented.
7. A quote ending in `?`, found nowhere, after an earlier quote in the same item that was found in the draft or the posting, is the reader's question and is ignored. A lens is asked to add the question it would ask. A question with no real quote before it in its item is **invented** like any other quote.
8. Any other quote that names no line is in neither. In FLAG-FIXES, when an earlier quote in the same item was found in the draft or the posting, it is a suggested rewrite and is ignored. Otherwise it is **invented**. Invented quotes are counted once each, by their folded text.
9. **Quoted** is the number of distinct draft lines named, over both fields. **Found** is the number of keyed lines named. A line counts once, for one flaw, however many items name it.
10. For the coach lens only, each item's text, after a leading list marker (`-`, `*`, `•`, `1.` or `1)`) is removed, is checked for figures the draft does not hold. Each distinct figure adds one to **Invented**.
11. **False findings** is quoted minus found, plus invented. **Precision** is found over quoted, and is n/a when nothing is quoted.

The command prints the lens, `Failed:` only for a failed trial, **Found** (out of the key's count), **Quoted**, **False findings**, **Invented** (with its supplied figures for the coach), **Precision**, **Missed** (the key ids) and **Unkeyed lines** (draft lines named that the key does not list, with their text). It exits 0 when it scored the reply, and 2 on bad usage or on a case or reply file it cannot read.

The scores measure the reader against the key; they are not a pass or fail. A figure spelled out in words is caught only for hundred, thousand, million, billion and percent.

`tests/lens-evals/scores.tsv` is history. It keeps the rows written before this grader, and no command adds a row to it. Its header is the `HEADER` constant in `ci/lens_eval.py`, which stays the same.

No model is run here. The stubs prove the grader and the case files. A live reader's reply is graded the same way, and the grade is about that reader under that lens, not about any employer.

## Planning a batch

`python3 ci/lens_eval.py plan` writes one batch of reads for a lens: a `track-record panel` plan folder for each case, a `batch.json` that records what was planned, and a `run.sh` that a person runs. It starts no reader. No scheduled job may start a batch.

    python3 ci/lens_eval.py plan --lens LENS --batch DIR --model ID --effort LEVEL --ceiling N
        (--candidate FILE | --aa | --control FILE) [--split regression|tune|selection|test]
        [--release] [--reads 3] [--anchor-reads 2]

- `--candidate FILE` is one edited copy of `examples/lenses/<LENS>.lens.txt`; `--aa` reads the shipped lens against itself, to measure the noise; `--control FILE` reads another lens file as it is.
- `--model fake` plans with the synthetic reader, for a check of the loop. Any other ID plans live reads, each pinned to that model and effort, and each live start also runs a preflight call.
- `--ceiling N` is required. It is the most reader starts the whole batch may plan. One case costs 2 x (reads + 2 x anchor-reads) starts, plus one preflight call for a live reader.
- The cases come from `cases.tsv`, one row per case: lens, id (`-` for the lens's own folder), split, `checked_by` (`-` until a person signs) and the case hash. `python3 ci/lens_eval.py hash CASE` prints a case folder's hash.
- `DIR` must not exist and must lie outside the repository. Its run is `sh DIR/run.sh AUTHOR-NAME`, run by hand from any folder; the name is the one a live reader's prior-knowledge probe uses. With `--model fake`, run `sh DIR/run.sh` with no name.

Every refusal exits 2 with one line and writes nothing:

1. A case folder, or one of its five files, lies outside `tests/lens-evals/` (a link out counts); a case's hash differs from its row; a case does not load (its key, draft or work lines are wrong, rule R3 included).
2. No `--ceiling`, or the planned starts for the batch are more than it.
3. A `--candidate` that is not one round of edit on the shipped lens: identical to it; changing more than half its lines; making other than one change; adding more than 400 characters; or holding a line of a case's draft, posting or key.
4. `--split test` without `--release`; a test row with `checked_by` `-`; or a live test trial of this lens on one of these cases already in `trials.tsv`. A test set is read once; the rows of a `--model fake` run do not count.
5. A `--candidate` whose case set already has 10 rows in `candidates.tsv`. A case set that has been tried that often needs new cases.
6. `DIR` that already exists, or lies inside the repository.
7. A live `--split test` plan (a `--model` other than `fake`) of this lens on a case that `test-plans.tsv` already names for it, unless every earlier batch that shares a case with the plan is another batch of the same run: exactly the same cases, the same shipped lens, model and effort, and a different kind (`candidate`, `aa` or `control`). A test set is planned once: one candidate, one `--aa` and one `--control` batch. A row on a shared case with no `kind`, `lens_sha256` or `effort` refuses the plan, and so does a file that lacks one of those columns or has its columns in another order. Plan all three batches before you run or grade any of them, with the same shipped lens, model and effort. The command cannot see a run that is not graded yet, so not running one before all three are planned is yours to keep. Once one is graded it is in `trials.tsv`, item 4 refuses the rest, and `gate` cannot decide that run. A batch planned and never run holds its kind. A `--model fake` plan, and a `--split tune` plan, are blocked by no row here.

A live `--split test` plan writes one row per case to `tests/lens-evals/test-plans.tsv`, with the columns `lens`, `case_sha256`, `model`, `batch`, `date` (UTC, `YYYY-MM-DD`), `kind`, `lens_sha256` (the shipped lens that plan read) and `effort`, in that order. A file written before `kind`, `lens_sha256` and `effort` existed is refused until a person adds the ones it lacks, last and in that order, and fills each row from its batch's `batch.json`, which holds them under the same names. The file is created with its header on the first such plan. The row is written before the batch folder, so a plan that stops while writing its batch leaves its rows behind: the set stays used. Nothing in the code removes a row. To clear the row of a batch that was never run, a person deletes that batch's lines from `test-plans.tsv` by hand. A refused plan writes no row.

A `--candidate` is also kept as `candidates/<sha256>.lens.txt`, whatever its verdict. Apart from `DIR`, that copy and, for a live test plan, `test-plans.tsv`, `plan` writes nothing, and runs no `git`.

`run.sh` runs each case in order: `panel freeze`, then `panel run --live --author NAME` (or without `--live` and `--author` for the fake). It stops the whole batch, and says why, when a freeze or a run exits 2, or when a reader's output reports a sign-in or usage limit. Exit 1 from a run means a read failed or the run was cut short by its ceiling; that is an ordinary result, and the batch goes on. The script sets no `HOME` and runs no `git`.

## Grading and gating a batch

Two commands follow a batch that a person has run by hand. Neither starts a reader.

    python3 ci/lens_eval.py grade DIR
    python3 ci/lens_eval.py gate DIR [--aa DIR] [--control DIR]

Recall in both counts the key lines a reader's quotes name, as `score` does. It does not check that the reader's reason for a flaw was right. A person reads the printed matches before a lens is landed.

### grade

`grade DIR` reads a finished batch's run folders and scores each version read against its case key, by the rules under Scoring. It appends one row per version read to `tests/lens-evals/trials.tsv`, with its header written on the first grade. Anchor reads are not written; the gate uses them. A batch is graded once: a batch name already in `trials.tsv` is refused.

Exit codes:

- 0: the rows were written.
- 1: the batch is void or not run, and no row is written. Causes: a sign-in or usage limit in any `STDERR.txt`; a case with no `run-log.txt`, or one that was cut or stopped; a case folder or file that differs from the hash or copy the plan recorded; a key that changed since the run; a read whose lens or document differs from the plan; a live read with a reply and no `READER.json`; a `READER.json` that does not read, lacks a field or names another model; reads on more than one harness version; the batch already graded.
- 2: `batch.json` is missing or malformed, or a history file has a header this command cannot use. Nothing is written.

### gate

`gate DIR` decides one graded candidate batch. The candidate's rows are checked against `trials.tsv`, so a reply that changed since grading is refused. For `selection` and `test`, `--aa` and `--control` name graded A/A and control batches of the same lens, split, case set, shipped lens text, model, effort and harness version. (For a live test run, plan all three batches before you run or grade any, with the same shipped lens, model and effort. The command cannot see a run that is not graded yet, so that part is yours to keep: see Planning a batch, item 7.) A batch that differs in any of these is refused with exit 2.

- For `selection` and `test`, the gate prints each batch's recall difference (l2 minus l1, the current lens against the candidate) as a mean across cases, with a 95% interval: the mean plus or minus t times the sample standard deviation over the square root of the case count. It needs at least 2 cases.
- The **A/A** batch reads the shipped lens against itself, so its interval should include 0: that is the noise. The **control** batch reads a lens file that is expected to do worse, so its interval should lie wholly below 0: that is proof the measure can see a known loss. If either does not hold, the run is not valid, exit 1, and no row is written.
- A failed trial on either arm of the A/A or control batch also makes the run not valid, exit 1, no row, and the message names the batch: a control whose reads all failed would otherwise count as caught.
- For `regression`, neither option is taken. The gate prints the mean difference with no interval, and its verdict says the check claims no gain.

Then the five accept rules. The verdict is `accept` only when none fails:

- **(a)** The candidate's interval lies wholly above 0. Selection and test only.
- **(b)** Mean false findings per trial for l2 are not above l1's. Selection and test only.
- **(c)** No trial of the candidate batch failed, on either arm; the reason names the arm. A failed l1 read lowers the current lens's recall, which would count for the candidate. An anchor read that is missing or does not parse is a failed read too, here and in the A/A and control batches, while a score outside the anchor bounds is not and is left to rule (d).
- **(d)** Every case that the current lens passes the anchor gate on, the candidate also passes. The anchor gate: every strong-anchor read of the arm scores at least 7, and every weak-anchor read scores at most 4.
- **(e)** No key flaw that the current lens found in every trial of a case is missed by the candidate in more than half its trials of that case.

A regression check applies rules (c), (d) and (e) only, and its reason says it claims no gain.

When the batch's model is `fake`, the printed verdict and the reason in `candidates.tsv` end with `; fake reader: says nothing about the lens`. The row still counts toward the candidate cap.

The gate prints, for each case, each key flaw with what each candidate trial matched or missed. Then it appends one row to `tests/lens-evals/candidates.tsv`, whatever the verdict, and exits 0. Its refusals, each exit 2 with no row: a `tune` batch, since no verdict comes from tuning data; a batch already gated; a case set that already has 10 gated candidates; a selection or test run without both `--aa` and `--control`; a regression run with either; the batch or its baseline not graded; a hash that differs from its row. The gate changes no lens file.

## Proposing one lens edit

    python3 ci/lens_eval.py propose --batch DIR --model ID --effort LEVEL --out FILE [--live]

`propose` reads a finished **tune** batch and asks one reader, with no tools, for a whole edited lens. The prompt is a fixed instruction (edit the lens so a reader catches what it missed and stops quoting lines that are fine; make one change in one place; add at most 400 characters; quote no line from the examples; reply with the whole lens text and nothing else), the current lens, then for each case only its missed key flaws (the key's quoted line and reason) and its false findings (an unkeyed draft line or an invented quote). No posting, anchor, whole draft or reply text is in it.

Without `--live` it prints the prompt on stdout, says `dry run: no call made, nothing written; add --live to call the model` on stderr, and starts no process. `--model` and `--effort` are one word of letters, digits, `.`, `_` or `-`, as for `plan`. With `--live` it makes one call through the pinned claude call in `examples/readers/model_reader.py`, so that call's refusals apply: one of `ANTHROPIC_API_KEY`, `ANTHROPIC_AUTH_TOKEN`, `ANTHROPIC_BASE_URL`, `ANTHROPIC_MODEL`, `ANTHROPIC_SMALL_FAST_MODEL`, `ANTHROPIC_CUSTOM_HEADERS`, `CLAUDE_CODE_OAUTH_TOKEN`, `CLAUDE_CONFIG_DIR`, `HTTPS_PROXY`, `HTTP_PROXY`, `ALL_PROXY` or their lowercase forms, `CI`, `GITHUB_ACTIONS`, `CLAUDE_CODE_EFFORT_LEVEL`, `CLAUDE_CODE_EXTRA_BODY`, `ANTHROPIC_BETAS`, `CLAUDE_CODE_OAUTH_REFRESH_TOKEN`, `CLAUDE_CODE_OAUTH_TOKEN_FILE_DESCRIPTOR`, `CLAUDE_CODE_API_KEY_FILE_DESCRIPTOR`, `ANTHROPIC_IDENTITY_TOKEN_FILE`, `ANTHROPIC_CONFIG_DIR`, `ANTHROPIC_UNIX_SOCKET`, `CLAUDE_CODE_CUSTOM_OAUTH_URL` or a name starting `ANTHROPIC_DEFAULT_` or `CLAUDE_CODE_USE_` in the environment, a tool or MCP server listed in the init event, and a served model other than the pinned one. Each of those variables marks a CI run, or may change where the call goes or which account or model it uses, add headers to it, or change the effort or the request. `NO_PROXY` is not refused. A person who needs a proxy to reach the model cannot use pinned mode.

- Exit 2, nothing started: `--model` or `--effort` is not one word; `--out` lies inside the repository or already exists; `batch.json` is missing or not one plan wrote; the batch is not `tune`; a case is not a `tune` row of `cases.tsv` with the same hash, or its folder does not hash to that row.
- Exit 1, nothing written: the batch is void or not run, by the same checks `grade` makes (a sign-in or usage-limit line, a cut or stopped case, a case, key or copy that differs from its plan, a read whose lens or document differs). The message is the one `grade` prints.
- Exit 1, nothing written: the reply is not one edit of the shipped lens. The check is `candidate_problems`, the one `plan --candidate` makes: it differs, changes one place only, adds at most 400 characters, and holds no line of case text. Each problem is printed on its own line.
- Exit 0: the reply is written to `FILE`, opened with mode `x`, so an existing file is never replaced, and the `plan --candidate FILE` command for it is printed, with the path quoted for a shell.

`propose` runs no `git` and writes nothing but `FILE`. It does not grade the proposal: a proposed lens is a candidate, and it is measured the usual way, by planning and running it on a selection split and gating it against the A/A and control batches.
