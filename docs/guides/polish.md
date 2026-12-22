# `track-record polish lock` and `polish compare`

You have a finished résumé text and every fact in it is settled. Now it gets one last pass for wording. These two commands check that no locked claim or fact changed in that pass: `polish lock` ties the text to the claims list and the facts table it was made from, and `polish compare` checks the reworded text against that lock. A deleted bullet or reordered lines are not findings by themselves: `compare` only lists them as changed passages.

**They do not check meaning.** A sentence can pass every check here and still say more than you did. `compare` lists what changed so that you read it, and its last line says so each time.

## Before you run it

Unset both of these variables first, in the terminal you will use:

    unset CTR_CONFIG_DIR XDG_CONFIG_HOME

`polish` reads your record folder's place only from the config that `track-record setup` writes under your home folder, and it refuses to run while either variable is set, even to nothing. If you ran `setup` with one of them set, run it again without. Your home folder comes from the system's user database and not from `HOME`. `polish` does not run on Windows, which has no such database.

You need:

- an extract of the factual lines of your finished text, in a plain UTF-8 file (the next section shows one);
- your claims list, with every sentence of the extract approved through [`approve`](approve.md), and a source inside your record folder for each;
- your facts table, whose first column is `id` ([gather](gather.md#gather-evidence)).

Run every command on this page from your record folder, the one that holds `record/claims.csv`, and keep the files named here in it. `track-record setup --show` prints where it is.

## Make the extract

`approve` does not offer a line of fewer than three words, such as the name line `Alex Rivera` (the exception is a `Title:` line that a file under `sources/` holds), so through `approve` a résumé that holds such a line cannot be locked. A two-word entry you add to the claims list by hand, with an approval row, is not refused. Run the check on an extract of the factual lines, including job headings that give an employer, title or dates, and confirm your name, contact details and plain section labels yourself. An invented résumé, `resume.txt`:

    Alex Rivera
    Summary: Records clerk, six years of filing.
    - Provided assistance with the indexing of 40 folders.
    - Handled filing for three county offices.
    Skills: scheduling, front desk

Its extract, `claim-lines.txt`, is the same file without the name line:

    Summary: Records clerk, six years of filing.
    - Provided assistance with the indexing of 40 folders.
    - Handled filing for three county offices.
    Skills: scheduling, front desk

Reword a copy of the extract, `claim-lines-polished.txt`, not the résumé or `claim-lines.txt`, and copy the new wording back once `compare` exits `0`.

## Lock the text

    track-record polish lock claim-lines.txt --claims record/claims.csv --facts record/facts.csv \
        --control "front desk" --out resume.lock

It runs [`claims`](claims.md) on the text with `--require-local-sources` and `--require-approval-record`, and writes the lock only when that is clean. `--control` is a phrase you know is in the text; give one that the polish will not change. Each one you give must be there.

A source is read only when it is inside your record folder, with every symbolic link followed. One outside is reported as `source unverified`, whether or not it is there, and is not opened. So is one whose path does not exist as you cited it, such as a path through a missing folder. So is a cited path, or a link's target, that goes through a symbolic link outside your record folder, even when it ends inside. So is a path that runs into a loop of symbolic links, and in `compare` a `source unverified` on an approved entry is a finding that uses up the lock. A source file that another program swaps between the check and the reading is not detected.

The lock holds hashes, the claim numbers, the fact identifiers, how many there are of each and the day, and a lock made with `--supersedes` also holds your reason as you typed it. It holds no claim, fact or line of your text, but someone who guesses a short claim or fact can confirm the guess from its hash, so keep the lock beside your record and out of anything shared or synced.

## Polish once, then compare

Keep this order:

1. Make the lock, as above.
2. Reword `claim-lines-polished.txt`.
3. Put each reworded sentence through [`approve`](approve.md) and say yes to it. If `compare` runs before that, its claims recheck fails, and the failed pass uses up the lock.
4. Write your reading of each new claim in the reviewed-claims file, as below.
5. Update your keyword table for the new wording, as described below the command, and run [`keyword-count`](keyword-count.md) on `claim-lines-polished.txt`. A wrong count or a missing decision is a finding in `compare`, and uses up the lock.
6. Run `compare`.

`compare` reports a claim as added only when it is not in the lock. A claim approved before the lock was made is already in it, so with a lock made after you approve the reworded sentence `compare` prints `0 added` and asks for no reviewed-claims entry. Make the lock before you approve the new sentence.

### A new sentence needs your reading

A reworded sentence goes through `approve`, so it is a new entry on your claims list. Approving it does not show that it says the same thing. For each added claim, read the new sentence against the facts it rests on, then write one line in the reviewed-claims file, with a tab between the three parts: the claim's number, the fact identifiers, and your own words.

    5	f1	Alex Rivera, 2026-12-20, read against f1, support role kept

The claim's number is the entry number that `approve` printed when you said yes: `5` for `now entry #5 in your claims list`. Write the number alone. The id in `claims.csv`, such as `c5`, is not accepted, and `compare` stops without using up the lock.

Write it yourself. The command records that the line is there, and cannot know that you read anything.

### Run `compare`

    track-record polish compare resume.lock claim-lines.txt claim-lines-polished.txt \
        --claims record/claims.csv --facts record/facts.csv --decision changed \
        --tells tells.txt --control "front desk" --added-claims-reviewed reviewed.txt \
        --keyword-table keywords.tsv --posting posting.txt

- `--decision` is `changed`, or `no-change` when the pass left the text as it was.
- `--tells` is a file that says what your check for tells found. "None found" is an answer; an empty file is not.
- `--keyword-table` and `--posting` run [`keyword-count`](keyword-count.md) on the new text. Without them the exit status is `1`, because the recount was not run, and such a run also uses up the lock. The one exception is a run whose only finding is an added claim you have not named as reviewed, which leaves the lock unspent.

After you reword a line, your keyword table may need new `variants` or `final` values before you run `compare`. If "indexing" became "index", add `index` to that row's variants, and set `final` to the count in the reworded extract. A `required` or `distinctive` term that is now there only as a variant also needs a `decision`. A wrong count or a missing decision in the table is a finding, and a finding uses up the lock, so run `keyword-count` on the reworded extract first.

It prints which claims and facts changed, which were added or removed, where the text changed, and the results of the claims check and the keyword recount. The barred check and the build are listed as not run: run them after this exits `0`.

### See the text: `--show-text`

By default the output holds line numbers, claim numbers and fact identifiers, and, with a keyword table, its terms and flag cells, your `--control` phrases and, only for a term whose exact wording matched nowhere, the variants that matched. `--show-text` also prints the changed lines of both texts, and beside each added claim the facts you linked to it. **Run it yourself, in your own terminal**, and do not ask an AI app to run it, because what it prints would stay in that app's transcript. Control and format characters are printed as codes such as `\u001B`, a printed line is cut at 200 characters, and at most 50 lines of text are printed.

### One pass for each lock

`compare` writes a pass record, `resume.lock.pass`, whether the pass was clean or had findings, and a lock with a pass record cannot be used again. So a failed pass cannot be tried until it goes green. Two things leave the lock unspent:

- a run that exits `2`, which writes nothing;
- a run whose only finding is an added claim that you have not named as reviewed. Add its line to the reviewed-claims file and run it again.

After you correct a fact, you can allow a fresh pass with a new lock that names the old one and gives your reason, on one line of at most 80 characters:

    track-record polish lock claim-lines.txt --claims record/claims.csv --facts record/facts.csv \
        --control "front desk" --out resume-2.lock \
        --supersedes resume.lock --authorized-by "Alex Rivera, 2026-12-20, fact f1 corrected"

That is your decision, not your AI app's. The command keeps the reason and cannot know who wrote it. It also cannot see a lock it is not given, so it does not notice a second lock made without `--supersedes`.

A sentence you approved before this new lock is held by it, so `compare` does not report it as added and does not ask for your reading. Take its line out of the reviewed-claims file first: a line that names a claim that was not added is a finding, and it uses up the new lock. Read that sentence against its facts yourself.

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
- While your facts table has no rows, `compare` cannot pass a reworded sentence that you approved after making the lock, because its reviewed-claims line has to name a fact in that table.

The full rules are in [the spec](../specs/keyword-polish-checks.md), section 3.
