# `track-record packet`

Reads the documents you send together for one posting (a résumé, a letter, form answers) as one packet, through lenses you write. The full behaviour is in [the spec](../specs/packet.md).

## A round

Copy the contents of [the invented fixture folder](../../tests/fixtures/packet/) into a new round folder. Save this plan there as `plan.txt`. Freeze requires at least one rule.

```text
posting: postings/alder-fen-volunteer-coordinator.txt
packet: garden-coordinator
stage: first-screen
parts:
  resume | parts/resume.txt | drafted-by user
  letter | parts/letter.txt | drafted-by user
control:
  weak | letter | controls/letter-for-another-posting.txt | written-by user
  repeat | letter | controls/letter-repeating-resume.txt | written-by user
control-at-most: 4
lenses:
  recruiter | lenses/recruiter.lens.txt | author-edited-version no
readers:
  reader-1 | fake | cost 1
reads-per-reader: 3
rules:
  recruiter | PASS if score-letter at least 7 in 3 of 3; otherwise INCONCLUSIVE
  recruiter | PASS if REPEATS not flagged in 3 of 3; otherwise INCONCLUSIVE
spend-ceiling: 8
fake-reader:
  score-letter 8
  score-letter containing "Dear Tollgate Ferry crew office," 3
  repeat | write "letter repeats the resume’s scheduling claim" in REPEATS
```

If track-record is not on your PATH, run `python3 -m career_track_record` from the repo with PYTHONPATH=src instead; the rest of the line is the same.

```text
track-record packet freeze plan.txt
track-record packet run plan.txt
track-record packet score plan.txt
```

A fake plan runs without `--live`. The example runs seven reads, fires both controls, and passes both rules. `score` scores the same replies again.

To use your own reader in a new round folder, give a command that reads the `PART-<role>.txt` files and returns the packet reply fields (see the spec; the example reader does not), remove the `fake-reader` block, and freeze the plan. `run` then previews the commands and spend estimate. Add `--live --author "Ada Quill"` to start the reader.

A round folder takes one `run`: `run` refuses a folder that already holds a run. Pass the author with `--author` in that folder's first `run`, or put `author: Ada Quill` in the plan. The flag wins. Repeat `--author-variant` for other spellings. Remove those names from the prompt and inputs before freezing. A match stops the run. With `--live`, each live reader gets the author’s name in a separate probe that costs one read. The result saves the answer. A reader that knows the author or answers unclearly is labelled `not blind` and its reads are excluded from gates and verdicts. An unavailable reader stops the run before any read.

The name scan folds case, accents, width, soft hyphens, control characters, extra spaces and line wraps, including a soft hyphen or hyphen at the end of a line, and refuses any line holding the name or a variant. It does not catch a name split by anything else, such as look-alike letters from another script, letters spaced apart (A d a), markup inside the name or a wrap whose next line starts with a space, or a spelling from another language; add those spellings with --author-variant. A surname alone is not matched: add it with --author-variant.

The plan takes no separate research file. Your AI app can judge what context matters and add a short, sourced paragraph to the plain-text lens file named under `lenses:` before freeze. Keep the role, scoring instructions and score scale in the lens. Give the source and date for each employer fact and use it as background for judging relevance. Each reader receives that lens as `LENS.txt`, including on the weak and repeat control reads. [How to keep research notes](tailoring.md#learn-about-the-employer-and-team).

## The controls

- A rule that tests `score-<role>` needs a `weak` control for that part: a replacement that does not fit the posting. For that rule, a lens counts only if every blind control read comes back and scores the part at or below `control-at-most`.
- A rule that tests `REPEATS` needs the `repeat` control: a replacement that plainly repeats another part. For that rule, a lens counts only if every blind control read comes back and flags `REPEATS`.
- A rule that tests any other free-text field is always `INCONCLUSIVE`, because no control exercises it.

## Keep the readers blind to you

The tool never edits a part. For a live run, give each part to the reader as a copy without your name and contact line, and say so in that part's `drafted-by` text. A reader who sees your name may already know you, so `PRIOR` is the check: a read counts only when its `PRIOR` says exactly `nothing`.

## Lenses stay separate

A rule is written for one lens and counts only that lens's valid reads. Lenses pool only when you write an `overall` rule, which counts the valid reads of every counted lens together; the tool never averages across lenses for you. When an early lens fails, fix that first (the early lens is the one that reads the packet first, such as a screener before a hiring manager).

## The next round

Make a new folder with the same layout, change only the `parts` block, and set `follows: ../round-1/plan.txt.freeze` (add the line, or replace the earlier one). Every other line must be byte for byte the same, and so must the posting, lenses, controls and the reader programs. The result names the parts that changed. `packet` compares nothing between rounds: call a higher score a change only if the middle scores differ by more than the score gap you wrote down before you saw any score (see [scoring](scoring.md)). `advance yes` and each `limit` line are plan entries, so a later round cannot add or change them: set them in round 1.

## Keep a series of packet rounds

Create a CSV or TSV with the columns below in the folder that holds your round folders ([the forms](ab.md#keep-a-series-of-drafts)). Add
`series: ../garden-coordinator.series.csv` to the first plan. An optional `series-note`
sets the note on the first row. Keep both lines as written in your follow-up plans.

```text
draft,parent,file_sha256,posting_sha256,round,plan_sha256,result,date,note
```

An actual run creates `manifest.tsv` in its round folder, with the role and hash of each
part in plan order. The first scored round records the manifest hash and the rule verdicts
in the series. A scored follow-up appends its own manifest hash and verdicts to that row.
With a series, `follows` must point to a freeze already recorded for this packet.
Rescoring verifies the manifest and writes a new result. The series records each round once.

A stopped round leaves the series untouched. If the series write fails, the command exits
1 and keeps the scored result. Run `score` to retry the series write. A plan that names
`series` needs a POSIX file lock, so it cannot be frozen on Windows.
Do not edit the series file while `run` or `score` is running: the lock only holds back other runs of this tool, so a hand edit made at that moment can be lost without a message.

## What it does not tell you

Scores are uncalibrated: there is no strong anchor. The tool does not check for contradictions between parts or for unapproved claims. It takes your documents only from the files the plan names; a live reader command can use more than that.

## A cap, set before you start

**To test.** Write a cap on builds, letters and confirm runs before the first build. Put it in your notes, and keep it when a result disappoints. No command counts it: the plan's `limit` line counts the words or characters of a part, which is a different thing. A cap raised after a result is a cap on the result.
