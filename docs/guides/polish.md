# `track-record polish lock` and `polish compare`

You have a finished résumé text and every fact in it is settled. Now it gets one last pass for wording. These two commands check that no locked claim or fact changed in that pass: `polish lock` ties the text to the claims list and the facts table it was made from, and `polish compare` checks the reworded text against that lock. A deleted bullet or reordered lines are not findings by themselves: `compare` only lists them as changed passages.

**They do not check meaning.** A sentence can pass every check here and still say more than you did. `compare` prints what changed so that you read it, and its last line says so each time.

## Before you run it

Unset both of these variables first, in the terminal you will use:

    unset CTR_CONFIG_DIR XDG_CONFIG_HOME

`polish` reads your record folder's place only from the config that `track-record setup` writes under your home folder, and it refuses to run while either variable is set, even to nothing. If you ran `setup` with one of them set, run it again without. Your home folder comes from the system's user database and not from `HOME`. `polish` does not run on Windows, which has no such database.

You need:

- an extract of the factual lines of your finished text, in a plain UTF-8 file (the next section shows one);
- your claims list, with every sentence of the extract approved through [`approve`](approve.md), and a source inside your record folder for each;
- your facts table, whose first column is `id` ([gather](gather.md#gather-evidence)).

### What is in the three files

`polish` reads two files you name, `--claims` and `--facts`, and the approval table beside the claims list.

- **Claims list**, `record/claims.csv`: the columns `status,sentence,source,quote,note,id,facts,own-statement,statement-file`. `status` and `sentence` must be there; the rest are read when present, and the last two only when the header has both ([claims spec, revision 6](../specs/claims.md#revision-6-signed-2026-12-22) and [revision 11](../specs/claims.md#revision-11-signed-2026-12-23)).
- **Facts table**, `record/facts.csv`: `setup` writes `id,job,statement,fact-date,cites,grade,recorded-date,confirmed,note,corrects,quote`. `polish` needs `id` first and at least one more column, and reads it as tabs when the name ends `.tsv` and as CSV otherwise. It hashes every column, with the header ([spec § 3.1](../specs/keyword-polish-checks.md#31-command-shape)).
- **Approval table**, `record/approvals.csv`, found beside a `.csv` claims list: `date,decision,key,shown`.

[`approve`](approve.md) writes each approval row. Its `key` is the SHA-256 of the sentence, the source and the quote, prepared as [the approve spec](../specs/approve.md#8-approvalstsv) says, so a value you type in by hand does not match the entry: the claims check reports `no approval record` for it, and a `key` that is not 64 lower-case hex characters stops the run with `cannot read approvals.csv`. Change what a sentence says, its source or its quote, and the old row no longer matches either.

**Where a quote row goes.** `approve` puts the quoted words in the `quote` cell of the entry's own row. A row of its own is also read: put it directly below the entry, with `quote` as its `status` and the words in its `sentence` cell. It takes no entry number.

Run every command on this page from your record folder, the one that holds `record/claims.csv`, and keep the files named here in it. `track-record setup --show` prints where it is.

## Make the extract

`approve` offers a line of fewer than three words in two cases only: a `Title:` line that a file under `sources/` holds, and a whole line of a file under `sources/answers/`, given on a statement line ([approve](approve.md#your-own-words-or-confirmed-wording)). A résumé that holds a short line neither case covers, such as a name line that is in no file under `sources/answers/`, cannot be locked through `approve`. A two-word entry you add to the claims list by hand, with an approval row, is not refused. Run the check on an extract of the factual lines, including job headings that give an employer, title or dates, and confirm your name, contact details and plain section labels yourself. An invented résumé, `resume.txt`:

    Alex Rivera
    Summary: Records clerk, six years of filing.
    - Provided assistance with the indexing of 40 folders.
    - Handled filing for three county offices.
    Skills: scheduling, front desk

Its extract, `claim-lines.txt`, is the same file without the name line. A bulleted line keeps its `- ` here; the sentence you put through `approve` leaves it out, since the claims check reads a bullet mark as the start of a line and not as part of the sentence, and a listed sentence that begins with `- ` does not match:

    Summary: Records clerk, six years of filing.
    - Provided assistance with the indexing of 40 folders.
    - Handled filing for three county offices.
    Skills: scheduling, front desk

Reword a copy of the extract, `claim-lines-polished.txt`, not the résumé or `claim-lines.txt`, and copy the new wording back once `compare` exits `0`. For a cover letter, run `compare` without `--keyword-table` and `--posting`, since the keyword table counts the résumé: it then exits `1` because the recount was not run, and you copy the new wording back when it prints `findings: 0`.

## Lock the text

    track-record polish lock claim-lines.txt --claims record/claims.csv --facts record/facts.csv \
        --control "front desk" --out resume.lock

It runs [`claims`](claims.md) on the text with `--require-local-sources` and `--require-approval-record`, and writes the lock only when that is clean. `--control` is a phrase you know is in the text; give one that the polish will not change. Each one you give must be there.

The statement file of an entry with a statement is opened too, under the same rule. A source is read only when it is inside your record folder, with every symbolic link followed. One outside is reported as `source unverified`, whether or not it is there, and is not opened. So is one whose path does not exist as you cited it, such as a path through a missing folder. So is a cited path, or a link's target, that goes through a symbolic link outside your record folder, even when it ends inside. So is a path that runs into a loop of symbolic links, and in `compare` a `source unverified` on an approved entry is a finding that uses up the lock. A source file that another program swaps between the check and the reading is not detected.

The lock holds hashes, the claim numbers, the fact identifiers, how many there are of each and the day, and a lock made with `--supersedes` also holds your reason as you typed it. It holds no claim, fact or line of your text, but someone who guesses a short claim or fact can confirm the guess from its hash, so keep the lock beside your record and out of anything shared or synced.

A lock made by 0.36.0 to 0.39.0 from a list with a quote row (or a first data row whose status is only U+FEFF, or U+FEFF then `#`) must be made again: with such a lock, `compare` can report a claim as changed when it is not, and can still miss a change.

## Polish once, then compare

Keep this order:

1. Make the lock, as above.
2. Reword `claim-lines-polished.txt`.
3. Put each reworded sentence through [`approve`](approve.md) and say yes to it. If `compare` runs before that, its claims recheck fails, and the failed pass uses up the lock.
4. Update your keyword table for the new wording, as described below the command, and run [`keyword-count`](keyword-count.md) on `claim-lines-polished.txt`. A wrong count or a missing decision is a finding in `compare`, and uses up the lock.
5. Run `compare`, and read what it prints.

`compare` reports a claim as added only when it is not in the lock. A claim approved before the lock was made is already in it, so with a lock made after you approve the reworded sentence `compare` prints `0 added`, though the changed line still shows. Make the lock before you approve the new sentence, so that it is listed as added.

### A new sentence needs your reading

A reworded sentence goes through `approve`, so it is a new entry on your claims list. Approving it does not show that it says the same thing. `compare` prints `claim 5 added` for it, with the entry number that `approve` printed when you said yes, and prints the changed line. Read that line against the facts it rests on.

Nothing checks that you did. You type nothing for it, and the run that prints the difference has already written the pass record, and exits `0` when there is no finding. If a new line says more than your facts do, do not use the reworded text.

### Run `compare`

`compare` prints every changed line of both texts, which is text of your résumé. When you run it in a terminal, the lines are on that screen and in its scrollback. When an AI app runs it, they go into the app's transcript or log, and to whatever that app sends or keeps. To keep them out of an app, **run it yourself, in your own terminal**.

    track-record polish compare resume.lock claim-lines.txt claim-lines-polished.txt \
        --claims record/claims.csv --facts record/facts.csv --decision changed \
        --tells tells.txt --control "front desk" \
        --keyword-table keywords.tsv --posting posting.txt

- `--decision` is `changed`, or `no-change` when the pass left the text as it was.
- `--tells` is a file that says what your check for tells found. "None found" is an answer; an empty file is not.
- `--keyword-table` and `--posting` run [`keyword-count`](keyword-count.md) on the new text. Without them the exit status is `1`, because the recount was not run, and such a run also uses up the lock.

After you reword a line, your keyword table may need new `variants` or `final` values before you run `compare`. If "indexing" became "index", add `index` to that row's variants, and set `final` to the count in the reworded extract. A `required` or `distinctive` term that is now there only as a variant also needs a `decision`. A wrong count or a missing decision in the table is a finding, and a finding uses up the lock, so run `keyword-count` on the reworded extract first.

### What it prints

The changed passages come first: how many there are, then for each the line numbers in both texts and the lines themselves, marked `PARENT` (the locked text) and `RESULT` (the reworded one). Every changed line is printed whole, however many there are. Control and format characters are printed as codes such as `\u0009`. An unchanged line is not printed. A difference in line endings or in the final line feed alone shows as `changed passages: 0`.

Then come one `claim <n> added` line for each claim not in the lock, the claims and facts that changed, were added or removed, and the results of the claims check and the keyword recount. No fact text is printed. With a keyword table, its terms and flag cells are printed, with your `--control` phrases and, only for a term whose exact wording matched nowhere, the variants that matched. The barred check and the build are listed as not run: run them after this exits `0`, or, for a cover letter run without the keyword table, after it exits `1` with `findings: 0`.

`--show-text` is still accepted, so that an older command runs, and it changes nothing.

### One pass for each lock

`compare` writes a pass record, `resume.lock.pass`, whether the pass was clean or had findings, and a lock with a pass record cannot be used again. So a failed pass cannot be tried until it goes green. A run that exits `2` writes nothing and leaves the lock unspent.

Each `compare` run that exits `0` or `1` therefore needs a lock of its own: four such runs need four locks, each written to a new `--out` name. After a failed pass, make the next lock only as below, with `--supersedes` and your reason.

After you correct a fact, you can allow a fresh pass with a new lock that names the old one and gives your reason, on one line of at most 80 characters:

    track-record polish lock claim-lines.txt --claims record/claims.csv --facts record/facts.csv \
        --control "front desk" --out resume-2.lock \
        --supersedes resume.lock --authorized-by "Alex Rivera, 2026-12-20, fact f1 corrected"

That is your decision, not your AI app's. The command keeps the reason and cannot know who wrote it. It also cannot see a lock it is not given, so it does not notice a second lock made without `--supersedes`.

A sentence you approved before this new lock is held by it, so `compare` does not report it as added. If your reworded text uses it, the changed line still shows. Read that sentence against its facts yourself.

## Exit status

- `lock`: `0` when the lock was written, `2` for anything else.
- `compare`: `0` when every check ran clean, `1` when there is a finding or the keyword recount was not run, `2` when it cannot run.

It stops with `2` when a file is missing, when the text you give is not the one the lock was made from, when a text holds a format character or a control character other than a tab or a line ending, when a control phrase is not found, or when no record folder is set up. It also stops when a lock is damaged, is a symbolic link or has a second hard link, when the facts table has no column but `id`, and when a row of the facts table has more or fewer cells than its header. A record folder that is `/`, your home folder or a folder above it is refused as too broad.

## What it does not do

It does not judge meaning, approve anything, change your text, or send anything. It also has five limits:

- A lock that you rename or copy after its pass is not seen as spent.
- A file that is changed and put back while `compare` runs is not noticed.
- A cited path, and the `--claims` path it starts from, must spell your record folder and the folders above it in the letter case `track-record setup --show` prints, even on a disk that ignores case.
- `lock` refuses when any entry marked `approved` on your claims list has no approval row, even an entry the text does not use.

The full rules are in [the spec](../specs/keyword-polish-checks.md), section 3.
