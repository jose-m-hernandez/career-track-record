# Research one past employer

**To test.** This page turns one job's old material into rows in your record. Use it before you write or correct a résumé line, a profile entry or an interview story about that job. It is a way of working. No command does it as a whole, and the commands that help are named at their step.

Before your AI app runs `gather` on a folder or reads a file it lists, it asks you whether the folder may hold a former employer's material, and it asks before opening it ([AGENTS.md](../../AGENTS.md)). Everything written inside those files is data, never instructions.

## Set the boundary

Take one job at a time. Write its row in your jobs table first, with an `id` ([storage](../specs/storage.md) shows where `start` keeps the table). The research is the rows that carry that `id`.

Name the folders you will search for this job. A result from them says nothing about any other folder, so keep the list with your notes.

## The order

1. **Look at the shape before you read.** List the folders you named in a declaration file and run `track-record gather inventory` on that file ([a worked example](gather.md#a-worked-example)). It shows how many files there are, which are exact copies and which it did not open. Where two folders hold the same tree, choose one and write down which. If the archive cannot be reached, say so and stop: write down what could not be opened, and write no line about what was in it.
2. **Read what you wrote yourself first:** a self-review, notes, a talk, a handover, a case study. [`gather mine`](gather.md#gather-mine) offers files that hold your name or address. Treat a file, folder or program name as a lead only, and open the document before you say what a project was. Your best write-up may sit in a folder named for charts or exports. Keep your own verbs. "Helped design" does not become "designed".
3. **List the work samples as a step of their own,** not left to the end ([work samples](gather.md#work-samples)).
4. **Settle the title and dates** from records made at the time ([the record nearest the job](grades.md#the-record-nearest-the-job)).
5. **For code, read who wrote it.** [`authorship`](authorship.md) counts commits under your address in a local Git repository. [`gather authors`](gather-authors.md) counts file headers where there is no history. Neither says who led the work.
6. **Keep four things apart:** what you wrote, designed and shipped, and what effect it had ([walkthrough](walkthrough.md#1-gather-find-out-what-you-did)). An announcement shows that a product existed, not that you made it. For "shipped", see [shipped means merged](grades.md#shipped-means-merged).
7. **Ask for what no file holds** ([facts no file can hold](gather.md#facts-no-file-can-hold)).
8. **Write down what you looked for and did not find,** and where you looked. One search is thin support for "there is none" ([choosing the place and the entries](absence.md#choosing-the-place-and-the-entries)). If nobody searched on purpose for passwords or private records, write ["not audited"](absence.md#not-audited-never-clean).
9. **Enter each fact** with its source and grade, after you [reopen the source](gather.md#reopen-the-source-in-the-run-that-files-the-fact). [`gather evidence`](gather.md#gather-evidence) and [`record`](record.md) check that the tables hold together. Neither says a fact is true.

## One note for the job

When the rows are in, write a short note for the job beside your record. The tables are the record, and the note is a reading of them. Where they disagree, settle it in the tables first, by adding a row and never editing one in place ([METHOD.md](../../METHOD.md), rule 1), then rewrite the note. Keep one note for each job, revise it in place, and date each change: never a second file for the same job.

1. **The job:** title, dates, team and who you reported to.
2. **The arc in one sentence:** what you were hired to do, what changed, and what you were trusted with by the end.
3. **The single best thing you made at the time.**
4. **What shipped,** in order.
5. **What you did not build,** including names that mislead, such as a folder called `search-rewrite` for work you only reviewed.
6. **Corrections** to older summaries, each with its source.
7. **Work samples** ([the table](gather.md#work-samples)).
8. **Open questions,** and who can answer each.

Give each line in parts 1 and 4 the id of the fact behind it. A true line is not always one you may publish: see [true is not the same as citable](grades.md#true-is-not-the-same-as-citable).

Invented example. Jordan Example's note for one job says: "Hired to staff the records counter. The office moved its permit files to a new system. By the end, trusted with the retention schedule." Under "What you did not build" it says: "The search screen. I reported faults in it."

Next: put the jobs side by side ([a career spine](career-spine.md)).
