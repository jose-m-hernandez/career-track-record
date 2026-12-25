# `track-record claims`

Keep a claims list: the sentences you have approved for your copy. The claim gate reads each file you name and fails on any sentence the list has not approved. A sentence you change is a new sentence, so it fails until you approve it again. The gate never decides whether a claim is true. Approving it is yours.

In a record folder made by `start`, `approve` writes `record/claims.csv` and `record/approvals.csv`. When `claims` uses that list, it reads paths such as `sources/resume.txt` from the record folder itself. Run `track-record setup --show` to see the configured list, or give `--list` the path to `record/claims.csv`.

Earlier lists are UTF-8 text files with one entry per line. Each entry has tab-separated fields for the status, the sentence and an optional source. The status is `approved`, `proposed` or `refused`. `proposed` lists a sentence you have not decided on, and it does not pass. `refused` records a claim you turned down, so the sentence fails with that reason if it comes back. The source field can hold a file path, a URL or a record id. When checking quotes against a standalone list, the command looks for sources relative to the folder containing that list. Anything after a third tab is a note, which is never matched or printed. A line starting with `#` is a comment. This list is invented, with a tab between fields:

```text
# invented list
approved	Led a team of six engineers at Example Corp.	notes/offer-letter.txt
approved	Shipped the Example importer in 2021.
approved	Joined Example Corp. in 2019.	notes/start.txt	invented note
approved	Built an end-to-end import pipeline.
proposed	Cut build times by forty percent.	notes/draft.txt
refused	Increased revenue tenfold.
```

Every sentence is checked, short ones and contact lines included, because a short sentence can carry a claim. Each bullet and each heading starts a new sentence, with or without a final full stop. A plain line break starts nothing new, yet where sentences that run across line breaks match no entry as joined, the gate tries each line break as a boundary and passes them only if every piece matches an entry. Matching is exact after folding, so case, ligatures, invisible characters, curly quotes, the hyphens U+2010 and U+2011 and one final full stop make no difference. An entry never matches part of a sentence, and a sentence that holds an entry plus more words is not covered by it. Known limit: where lines carry no final full stop and one of them does not match, they are reported together as one sentence, so one wrong line, or a `---` rule between lines, can give a long finding in which you have to look for the cause. In `Her manager asked "Can you lead the team?" and she said yes to the role.`, the closing quote followed by a space creates a sentence boundary. Either one approved entry for the entire line or two approved entries for its pieces can cover that line. A comma immediately after the closing quote prevents that split.

Every run names a control phrase that must appear in each file. Give `--control` more than once and any one counts. A file without the control, or with no sentence to check, is reported DEAD, never OK. If a file you name is the list itself (a pattern such as `*.txt` can pick it up), it is also reported DEAD: the list is never checked as text, and the line names it by its position, such as `file #2`, never by its path.

    track-record claims --list claims.txt --control "Your Name" profile.md letter.md

Add `--stale-check` to also report approved entries that no file uses.

Add `--require-approval-record` to also fail an approved sentence that has no approval row or whose latest approval or withdrawal row is a withdrawal. A CSV list uses `approvals.csv` beside it. A text list uses `approvals.tsv` beside it. The rows come from `approve`, which records each yes, no and withdrawal ([approve guide](approve.md)). A row is a record that a yes was written down. It does not prove who gave the yes, and a row written by hand passes the flag.

For the method's strict check, run both flags on an extract of the factual lines, including job headings and any title that makes a factual claim. Choose a control phrase from the extract. Have the person review their name, contact details, plain section labels, greeting and sign-off separately. Keep those layout lines out of the claims table so it contains the sentences checked against evidence.

Add `--check-sources` to check your evidence too. Under an entry that has a source, write a `quote` line: `quote`, a tab, then a phrase that should appear word for word in that source. This check is a port of an evidence-check method in which a quote must appear in the source it cites. With the flag, each `approved` and `proposed` entry that has a quote is checked against its source, whether or not a file used it; `refused` entries are never checked. The quote is matched after the same folding as a sentence, and must start and end on word boundaries; a quote that ends in a number is not found inside a longer number, so `Version 2.` is not found in `Version 2.5`. Only UTF-8 text files and PDFs (through `pdftotext`) are read. A source that is not a local file at all, such as a URL, a record id, a missing path or a name too long for any file, is reported unverified and nothing is read. This invented entry has a quote, with a tab between fields:

```text
approved	Led a team of six engineers at Example Corp.	evidence/offer.txt
quote	will lead a group of six engineers
```

After the file lines and any stale lines, the gate prints one line for each checked quote that is not found (`approved, entry #1: quote not found`), whose source cannot be read (`source unreadable (not UTF-8)`, with the reason), or that is unverified (`source unverified`), then two count lines, one for approved entries and one for proposed ones, such as `quotes, approved: 1 found, 0 not found, 0 unreadable, 0 unverified`. A statement (see [approve](approve.md#your-own-words-or-confirmed-wording)) is checked against its file the same way (`statement not found`, `statement file unreadable (…)`, `statement file unverified`), an entry with no quote prints `your own words, no document` or `confirmed wording, no document`, and two `statements, …` count lines follow when the list holds one. When a checked quote cites a file under `sources/answers/`, a last line counts such quotes. These lines name an entry only by its number and status: they never print a quote, a statement, a source, its path or its text. An approved quote not found makes the run exit at least 1, and an approved source that cannot be read makes it exit 2. An unverified quote is printed and counted but does not change the exit code, and a proposed entry never changes it.

For each file the gate prints one line, OK, FAIL or DEAD. That line is about the file's sentences. A stale entry, a quote, a source or an approval record that fails a run prints its own line further down, so a file can read `OK` in a run that exits 1. After a FAIL line comes one line for each unapproved sentence, or each run of sentences that one entry covers: the file, the line number, the reason (`unlisted`, or `proposed` or `refused` with the entry number) and the sentence as it stands in the file. A stale entry prints as `stale entry #N`. Under each `unlisted` line comes one indented line that names the approved entry with the fewest changed words, with its sentence, or says that none is close; it is shown only and approves nothing. A closest line can quote an approved sentence that is not in your file, so share the output only where you would share the list. Apart from the closest line, the output prints only text from the file you check. It never prints a source, a note, the path of your list or the sentence of a `proposed` or `refused` entry your files never used, and it names an entry only by its number. The gate knows your list by the file itself, not by what it holds: a copy of the list under another name is checked like any file, and its findings can print the sources, quotes and notes it holds. Known limit: finding the closest line compares each unlisted sentence with every approved entry of similar length, so a run with hundreds of entries and about a thousand unlisted sentences can take tens of seconds.

Take the list above and a file `copy.txt` that holds one line, `Led a team of seven engineers at Example Corp.`:

    track-record claims --list claims.txt --control example copy.txt
    FAIL  copy.txt: 1 of 1 sentences not approved
    copy.txt:1: unlisted: Led a team of seven engineers at Example Corp.
        closest approved sentence, entry #1 (1 of 9 words differ): Led a team of six engineers at Example Corp.
    closest approved sentence: the approved entry with the fewest changed words, ties to the lower entry; shown only, it approves nothing

The list approves a team of six, so the changed sentence is a new one and fails. The run exits 1.

Markdown marks such as `**` count as ordinary text. A word that layout split with a hyphen at a line end fails until you fix it or approve it with the hyphen.

Exit 0 means every file is OK and no other check failed. Exit 1 means a sentence is not approved, with `--stale-check` an approved entry no file uses, with `--check-sources` an approved quote not found, with `--require-local-sources` also an approved quote it could not check or an approved entry with no source, or with `--require-approval-record` an approved entry with no approval row (`approved, entry #1: no approval record`) or with its approval withdrawn (`approval withdrawn, entry #1`). Exit 2 means a file is DEAD, with `--check-sources` or `--require-local-sources` an approved entry's source cannot be read, or the gate couldn't run, for example because no file or control was named, or the list has an unknown status, two entries for one sentence, or a quote line it can't use (before the first entry, a second one for an entry, under an entry with no source, or with no quote). Spec: [docs/specs/claims.md](../specs/claims.md).

## Is each sentence under the right job?

**Link your facts to jobs by hand first.** No command fills these in. Put the ids of the facts behind each claim in the `facts` column of your claims list, and the id of a job in the `job` column of your facts table. A first run on a record that is not linked fails: every sentence under a job is reported UNPLACED, and the run is DEAD.

The claim gate does not know which job's heading a sentence sits under. This check does:

    track-record claims --placement placement.txt resume.md

It reads and writes nothing. `placement.txt` names your tables, relative to its own folder, and the headings that name no job (invented):

```text
label: invented
claims: record/claims.csv
facts: record/facts.csv
jobs: record/jobs.csv
neutral-headings:
  Summary
  Skills
  Education
  Experience
```

The tables are CSV files with a header row. The jobs table needs `id`, `employer`, `title`, `start` and `end`, and may add `names`. The facts table needs `id` and `job`. The claims list needs `status` and `sentence`; its `facts` cell holds fact ids separated by commas or spaces. Without an `id` column a finding prints the row number, and without a `facts` column every claim has no job and is reported UNPLACED.

A job starts at a heading or bold line that holds the employer's name, or at a line that is not a bullet and holds the name and a year. If your résumé calls a job something other than the `employer` cell, add a `names` column to the jobs table and separate the names with `;`. This check ends a sentence at a heading or a job line, so it needs no blank line around them. The gate still does: there, a bullet with no full stop that runs straight into a job line is read as one sentence with it. A job line you have approved is a sentence too, so give it a fact of its job, or it is reported UNPLACED.

A finding names the file, the line, the claim's id and the job ids, never the sentence. `MISPLACED` is a sentence under a job that none of its facts name. `UNPLACED` is a sentence under a job whose facts name no job. The summary line also counts sentences that are `shared` (under one employer line that two of your roles share), `neutral` (under a neutral heading), `unlinked` (no job, and under none) and the `other lines` inside a job that the list has not approved. For those, run the gate on the same file.

Exit 0 means no MISPLACED and no UNPLACED. Exit 1 means at least one. Exit 2 is never a pass: the check cannot run (a file or table it cannot use, a fact id your facts table lacks, a `.pdf` résumé), or it prints a `DEAD` line, because a sentence with a job sits under no job and no neutral heading, or because no sentence with a job was found under any job.

Read the summary's counts even on exit 0. A job line the check does not recognise, such as a misspelled employer, starts nothing, and before the first recognised job under a neutral `Experience` its sentences count as `neutral`. Spec: [docs/specs/claims-placement.md](../specs/claims-placement.md).

## Beyond the gate: how far a claim stands

The gate above checks sentences against your list. The rest of this page is method. It says what to ask before you approve a sentence, and where a shipped command stops and your own judgement starts.

**Two layers of status, and one word for each.** A claim has a status in two places, and they answer different questions.

- *The list layer* is what the gate reads: `approved`, `proposed` or `refused` ([docs/specs/claims.md](../specs/claims.md), § 3.1, "The claims list"). It says whether you have decided on the sentence. `proposed` belongs to this layer alone: it means a sentence is waiting for your decision, and it doesn't pass (spec, § 4, "Sentences, folding and matching", under "Results").
- *The link layer* is about the facts behind a claim. A claim that rests on facts in your record (the `claims` table of [docs/record-model.md](../record-model.md) has a `rests_on` column for this) can be described by how firm each link is: `confirmed` (you opened the fact and checked how far it supports the claim; write down how far, since a fact can support a claim only in part), `agent-linked` (a tool suggested the link and you haven't confirmed it), `bullet-level` (the claim is tied to a fact about the whole bullet it sits in, and no one has checked that fact against this sentence) or `unlinked` (nothing is attached).

A claim stands only as high as its weakest link, and only if its best fact meets the grade you chose ([grades](grades.md)). Invented example: "Led a team of six engineers" rests on two facts. One is an offer letter, grade B, `confirmed`. The other is a colleague's memory, grade D, `agent-linked`. If you set B as the lowest grade you will print, the offer letter carries the claim, and the weak link is a thing to fix or drop, not a thing that props the claim up.

What a command does here: the gate reads the list layer. The record check reads the `rests_on` references and reports one that points at nothing (`docs/record-model.md`, section "The check for each"). No command stores or computes the four link statuses, or compares a fact's grade with the grade you chose. This layer is a way of working you keep in your own notes, until a command says otherwise.

**A tool may suggest a link. You make it count.** A language model can read a claim and a list of facts and say which fact looks like its source. Treat that as a lead. A suggestion doesn't raise a grade. A match on shared words is a lead to follow and not support: "led", "team" and "six" can all appear in a fact about a different team. The link counts once you have opened the fact and seen that it says what the claim says. The gate has a place for a suggestion before your decision, and it is the `proposed` status (spec, § 8, "Decisions, with reasons", decision 2); it holds no place for a suggested link.

**A failed check isn't proof of absence.** Suppose you search your files for a quote and find nothing. That may mean the quote isn't there, or that the search couldn't see it: the file was a scan with no text, the name was spelled differently, the path was wrong. To say something is absent, write down the search and show, with a control, that the same search would have found it. The gate does this for the sentences it reads. Each run names a control phrase that must appear in each file, and a file without it is reported DEAD and not OK (spec, § 2, "Scope", and `docs/specs/claims.md`, § 5; guide above). With `--check-sources`, a source that can't be read is reported as such (`docs/specs/claims.md`, § 3.5, "Quotes and sources"), and a quote on a source that isn't a local file is printed and counted as unverified, with the exit status unchanged (spec, § 3.5, "Quotes and sources"). Under `--check-sources`, each approved or proposed entry with no source is also listed as `no source`. `--require-local-sources` runs every check of `--check-sources` and also fails the run (exit 1) on an approved quote it could not check, such as one on a URL, and on an approved entry with no source, so no approved quote passes on a source nobody opened (`docs/specs/claims.md`, § 3.5, "Quotes and sources"). A claim like "no record of an outage on my watch" needs the same discipline from you, and no command runs it.

How to search before you call something absent (a way of working; no command does it):

- *Name the expected location first.* Before you search, write down where the thing would be if it existed: for the outage claim, the incident log for those months, or a ticket queue, or a postmortem folder. A search with no stated place can't be checked later.
- *State the exclusions.* Say what the search did not cover: a quarter with no export, a folder you can't open, a system you lost access to. "Not found" holds only for what was covered.
- *Vary the search before you give up.* Change the pattern (the word "outage", then "incident", "down", "sev"), the depth (the whole archive, not only the top folder) and the path (the second place the thing might be kept). Run each variant, and say which ones found nothing.
- *Then say what you can.* "Searched the incident log for 2021 under four words and found no entry" is a statement about the search. "There was no outage" is a statement about the world, and the search alone doesn't carry it.

**The verb follows who did the work.** "Led", "built", "contributed to", "supported" and "was part of" say different things about who did what. Before you strengthen a verb ("helped build" becomes "built") or soften one, read the record for who did the work. The gate treats a changed verb as a changed sentence, which fails until you approve it again (spec, § 8, decision 3), so a drift in wording shows up as a finding. It can't tell you which verb is true.

How to read who did the work in a code repository (a way of working; no command does it). Version control keeps an author record for each change, and it is the best instrument for this question, but it has limits.

- *Read the author records.* In git, `git log --format='%an %ad %s'` lists who made each change and when. `git shortlog -sn HEAD` counts changes by author, and `git blame` shows who last changed each line. A count of changes is not a measure of the work: one change can be a line, another a rewrite.
- *Squash merges hide the people.* A squash merge folds many changes into one, and the one that remains may carry only the name of whoever merged it. Look at the review thread or the branch before the merge to see who wrote what.
- *Co-authors may be in the message and not the author field.* Some changes list a second person on a `Co-authored-by:` line. Read the full message, not just the author name.
- *Bots and tools write changes too.* A dependency bot is an author in the record. A formatter run by a person is recorded under that person's name, so a reformat counts as their change. Set those changes aside, and say so, before you count.
- *Edits by others overwrite the trail.* `git blame` names the last person to touch a line, so a reformat or a renamed variable can put someone else's name on your work. `git blame -w -C` ignores whitespace and follows lines moved within a file or from another file changed in the same commit; a rewrite by a colleague still shows as theirs.
- *The name can be wrong.* The author name comes from a setting on the writer's machine. One person may appear under two names, and two people under one.

The record says who made a change. It doesn't say who designed it, who directed it, or who was on the hook if it failed; those show, when they show at all, in other records, such as a design document, a review thread or a ticket that names an owner. Choose the verb for the work you can show from any of them, and where none shows it, write what you did and leave the strong verb unused.

**A sentence can sit under the wrong job.** The gate checks each sentence against your list. It does not know which job's heading the sentence sits under, so an approved line moved from one job to another still passes it. For a Markdown résumé whose facts you have linked to jobs, the command under [Is each sentence under the right job?](#is-each-sentence-under-the-right-job) makes that comparison for the sentences it finds. For everything else, read each line under its heading before you send it and ask whether it happened in that job: another file format, a list with no facts linked, and the lines the command counts as `other lines`. If you have entered fact ids in the `facts` column of your claims list ([approve](approve.md)), follow each id to its fact and read the job that fact names ([facts table](gather.md#gather-evidence)). Invented example: "Wrote the filing rules for the records office." is approved from a records coordinator job. Placed under an earlier counter clerk job, it still passes.

**Ids and folding.** The gate folds case, ligatures, invisible characters, curly quotes and some hyphens before it compares a sentence with an entry (spec, § 2, "Scope"), so two spellings of one sentence count as one. If you give claims ids of your own, as a `claims` table key, the ids need not fold that far. An id names one entry and a record can't repeat a key (`docs/record-model.md`, section "The check for each"), and the record check compares keys and references exactly (`docs/specs/record-check.md`, § 3.3, "Cell rules"); two lines that differ only in case may deserve two ids, even though the gate would treat their sentences as the same. The record check finds a repeated key and mints none (`docs/record-model.md`, section "What the model doesn't do"). The gate has no ids: it names a list entry by its number.

## Rules to test on evidence

**To test.** These are about how far a claim stands once someone disputes it. No command runs them.

- **Read the primary source before you cut.** When someone calls a claim contradicted, read the source it rests on, not their summary of it.
- **Reopen the evidence before you discard a claim.** A claim thrown out on a remembered source is one the record never checked.
- **Two readings that nearly agree are not proof.** They may share one origin. Take a third reading, from a source with its own origin.
- **Write "ask the owner", never "unsupported", when only the person can know** ([facts no file can hold](gather.md#facts-no-file-can-hold)).
- **One inflated job makes a reader doubt all of them.** Check every job's title and dates together before the draft goes.
- **Count commits by email address, not by display name.** [authorship](authorship.md) matches whole addresses only, and a display name can belong to two people or one person twice.
