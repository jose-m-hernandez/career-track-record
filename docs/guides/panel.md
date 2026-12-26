# `track-record panel`

Read one version of a résumé, or any career document, through several lenses: each a reader in a role you name, such as a recruiter or the hiring manager, given as a plain-text lens file you write. A reader is a command you name, or the built-in `fake`, as in `track-record ab`; but a `panel` read folder holds different files from an `ab` one, and [Write a reader of your own](#write-a-reader-of-your-own) says which. The plan is frozen by hash before the first read, lens files included.

Every lens also reads two anchors you supply: a document you wrote to be plainly strong for the posting, and one you wrote to be plainly weak. If a lens does not score the strong anchor at or above `anchor-strong-at-least` and the weak anchor at or below `anchor-weak-at-most`, on every anchor read, that lens's reads of your version are reported INCONCLUSIVE and not counted. The anchors do for the panel what the control read does for `ab`: a lens that shows nothing also shows whether it could see anything.

## Try a panel without a model

Copy the invented files into a new folder from the repository root. Both fake readers return the scores in the plan, so the verdict tests the rules and tells you nothing about the résumé.

If track-record is not on your PATH, run `python3 -m career_track_record` from the repo with PYTHONPATH=src instead; the rest of the line is the same.

    mkdir my-panel
    cp -R examples/panel-first examples/panel-fake-plan.txt my-panel/
    track-record panel freeze my-panel/panel-fake-plan.txt
    track-record panel run my-panel/panel-fake-plan.txt

## Use a live reader

This example plan is not runnable as written. Replace the program path and supply the files it names before freezing.

```
# live reader: replace the path with your own program
posting: posting.txt
version: resume.txt
anchors:
  strong | anchor-strong.txt | written-by user
  weak | anchor-weak.txt | written-by user
lenses:
  recruiter | recruiter.lens.txt | author-edited-version no
  hiring-manager | hiring-manager.lens.txt | author-edited-version no
readers:
  reader-1 | fake
  reader-2 | /path/to/my-reader.sh | cost 3
anchor-reads-per-reader: 2
anchor-strong-at-least: 7
anchor-weak-at-most: 4
rules:
  recruiter | PASS if score at least 7 in 5 of 6; FAIL if score at most 4 in 2 or more; otherwise INCONCLUSIVE
  hiring-manager | FAIL if DOUBTS flagged in 3 or more; PASS if score at least 7 in 5 of 6; otherwise INCONCLUSIVE
  overall | PASS if score at least 7 in 10 or more; otherwise INCONCLUSIVE
fake-reader:
  strong | score 9
  weak | score 2
  version | score 7
```

Each reader reads the version three times per lens and each anchor twice, unless the plan says otherwise. A rule names its lens, or `overall` for every counted lens, and tests scores or flagged fields: a field such as `DOUBTS` is flagged when the reader wrote anything there but `none`. The reader sees the posting, the lens and one document, and nothing says whether that document is an anchor or your version. With a single reader, set `anchor-reads-per-reader: 3` or more: the headroom check ("Plan keys added in revision 4", below) needs three valid strong-anchor reads, and without them a rule's `PASS` through `score at least` is INCONCLUSIVE whatever your version scores. A rule written `5 of 6` also needs six valid version reads per lens, so with one reader set `reads-per-reader: 6`: at the default of 3 that rule has only three reads to count and stays INCONCLUSIVE.

The tool has the same four subcommands as `ab`:

    track-record panel check plan.txt --name "Ada Quill" [--control-name "A Public Person"] [--live]
    track-record panel freeze plan.txt
    track-record panel run plan.txt [--live --author "Ada Quill"]
    track-record panel score plan.txt

Pass `--author "Ada Quill"` to `run` or put `author: Ada Quill` in the plan. The flag wins. Repeat `--author-variant` for other spellings. Remove those names from the prompt and inputs before freezing. A match stops the run. With `--live`, each live reader gets the author’s name in a separate probe that costs one read. The result saves the answer. A reader that knows the author or answers unclearly is labelled `not blind` and its reads are excluded from gates and verdicts. An unavailable reader stops the run before any read.

The name scan folds case, accents, width, soft hyphens, control characters, extra spaces and line wraps, including a soft hyphen or hyphen at the end of a line, and refuses any line holding the name or a variant. It does not catch a name split by anything else, such as look-alike letters from another script, letters spaced apart (A d a), markup inside the name or a wrap whose next line starts with a space, or a spelling from another language; add those spellings with --author-variant. A surname alone is not matched: add it with --author-variant.

The `--live` rule, the spend ceiling, the `fake` reader and the exit codes are those of `ab`, and `run` and `score` also exit 2 for a plan frozen under an earlier revision. The spec is signed (revision 4). How far to trust a score: [scoring](scoring.md). Spec: [docs/specs/reader-panel.md](../specs/reader-panel.md).

When every reader in the plan is marked `not-blind`, no read is counted and every rule is INCONCLUSIVE. `run` and `score` then add a table marked `Not counted`: for each lens and each document it was scheduled to read, the mean, lowest and highest score of the run's valid reads, or `no valid scores`. Each rule's evidence line reads `no counted reads (all readers marked not-blind); interval not computed`.

`check` follows the same [pre-freeze reader check as A/B](ab.md#check-readers-before-freezing). The panel scans its posting, version, both anchors, every lens and each built-in prompt form the lenses use. Hits in the version or either anchor are reported as counts. Hits in the posting, a lens or a built-in prompt are findings. Each live probe gets `PROMPT.txt` with the name and placeholder `POSTING.txt`, `LENS.txt` and `DOCUMENT.txt` files. Like A/B, a panel `check` that leaves a live reader unprobed never exits `0`: without `--live` it exits `2` with `cannot run: live readers were not probed (add --live)`, after printing its name scan.

The panel uses the same [reader program checks as A/B](ab.md#what-the-freeze-records-for-a-live-reader). With `reader-2 | /opt/example/my-reader.sh --model small | cost 3`, the freeze records word 1 beside `revision: 4`. Fields such as `cost` and `reader-group` are outside the command. A changed program stops a preview or live run with exit 2. If it changes between live reads, the result includes the reads already made. Both `run` and `score` print the frozen program records after all prompt hashes, including criteria prompt hashes.

## Five lenses and a confirming pass

This part is a way of using the panel. It adds no command and no plan key: the plan above already takes any number of lenses.

**Five viewpoints, one lens file each.** To read one draft as a hiring process would, write five lens files, name them in the plan under `lenses:`, and let each raise its own flags. A lens file is text you write, handed to the reader as it is ([docs/specs/reader-panel.md](../specs/reader-panel.md), § 3.3, "Documents and lens files"). Give each file the same shape: a role, what that role looks for, and what it must quote when it flags something. This guide invents no roles; choose the five that match the posting. Invented example of the shape, for a records-clerk posting: "You are the person who will train the new hire. You look for evidence the candidate can follow a filing procedure without being reminded. When you doubt something, quote the line that made you doubt it." Have each lens report doubts in a field such as `DOUBTS`; the panel marks a field as flagged when the reader wrote anything there but `none` (the field rule above; spec, § 5.4, "Reply format").

The anchors still apply. Every lens reads your strong and weak anchors, and a lens that fails the anchor gate has its reads of your draft reported INCONCLUSIVE and not counted (spec, § 2, "Scope"). Reads from a reader marked `not-blind` are left out of every verdict (spec, § 5.5, "Blindness"). Five lenses at the default of three reads each make fifteen reads of your draft, plus the anchor reads, so look at the spend estimate before you add `--live`.

To give a reader employer context, have your AI app judge which findings matter and add a short paragraph of plain text to the lens file before freeze. Keep the role, score scale and scoring instructions. An invented addition could read, “Employer background: the team is expanding its permit intake service (public service update, 2026-01-15). Use this to judge relevance. Take facts about the applicant only from the document.” The plan takes no separate research file. The reader gets the same lens text on the draft and both anchor reads. [How to keep research notes](tailoring.md#learn-about-the-employer-and-team).

**The confirming pass.** A flag raised by one read is a suspicion. Take each flag from the five lenses and have a reader look at the draft again, with the flag and nothing else to go on, and answer one of two ways: confirmed, with a line quoted from the draft, or dropped. A confirmation that quotes no line counts as a dropped flag, the rule [scoring](scoring.md) uses for a rubric. Only confirmed flags go on your fix list.

Keep each dropped flag in your notes, with the reason. If the same flag comes up next round, you can see it was looked at and found unsupported, and you don't spend another pass on it.

What a command does here: `panel` runs the five lenses, applies the anchor gate and reports flagged fields. The confirming pass isn't a `panel` feature. Run it by hand, or as a second `panel` plan, which is frozen by hash like any other. Either way it is a choice you make; no command asks for it.

## Lenses in hiring order, on finalists

**To test.** This is more ways of using the panel. It adds no command and no plan key.

- **Order the lenses as a posting moves through hiring.** The first lens is the one that checks the posting's literal requirements. A later lens looks at the level and must-haves in the top third of the page, and a later one at ownership and judgment. Choose the lenses and their order to match your posting. The lens files are yours ([above](#five-lenses-and-a-confirming-pass)).
- **Run them on a finalist.** Run the full set on a draft that has already passed your other checks, not on every draft along the way.
- **Report each lens on its own and never average across lenses.** An average hides the lens that failed. Invented example: a draft passes four lenses and fails the first, which asks for the posting's literal requirements. The report lists the first lens first, and it gives no overall number.
- **Fix an early failure before the later lenses count.** A line that fails an early lens would not reach the later readers, so a later lens's pass says little until the early one passes.

### Run the shipped lenses as a pass

[`examples/lens-pass-plan.txt`](../../examples/lens-pass-plan.txt) is a ready plan for seven of the lenses in [`examples/lenses/`](../../examples/lenses/), in this order: machine reader, screener, recruiter, hiring manager, peer engineer, product or executive, skeptic. `coach` is for drafts you are still editing, so the pass leaves it out, as it does `site` and `crawler`, because they read a web page. Run the pass on a finalist, when you choose to; no command asks for it.

The plan starts with `calibration-only: yes`: each lens reads your strong and weak anchors and no version. Its readers are both `fake`, so this first run calls no model and costs nothing. From the repository root:

    mkdir my-lens-pass
    cp -R examples/panel-first examples/lenses examples/lens-pass-plan.txt my-lens-pass/
    track-record panel freeze my-lens-pass/lens-pass-plan.txt
    track-record panel run my-lens-pass/lens-pass-plan.txt

A fake reader gives the scores written in the plan. So this run shows that the plan works and what the result looks like. It says nothing about your lenses or your anchors.

**Go live in two runs, each in a new folder**, because `freeze` refuses a folder that already holds a freeze or replies.

1. **Calibrate.** Copy the folder's inputs and plan to a new folder, `my-calibration`. Put your own posting, strong anchor and weak anchor in `panel-first/` (the plan still names a version, so put your draft in `resume.txt`; a calibration run doesn't read it), and say who wrote each anchor. Replace the two `fake` readers with [your reader program](#use-a-live-reader), each with `cost <n>`, delete the `fake-reader:` line and the three lines under it, and take your own name out of the documents: a live run stops if it finds it. Set `spend-ceiling` as below. Freeze, then preview with `track-record panel run my-calibration/lens-pass-plan.txt --author "Ada Quill"`: without `--live` it prints the reader commands and the estimated spend and starts nothing. Add `--live` to run it.
2. **Read the version.** Copy the calibration folder's inputs and plan, not its results, to another new folder. In that plan, delete `calibration-only: yes`, add the lines below, and set `spend-ceiling` again. Then freeze, preview and run as before.

The added lines name the calibration's freeze file and give each lens its own rule. There is no `overall` rule. The thresholds are starting values to try.

```
calibration: ../my-calibration/lens-pass-plan.txt.freeze
rules:
  machine-reader | PASS if score at least 7 in 5 of 6; FAIL if score at most 4 in 2 or more; otherwise INCONCLUSIVE
  screener | PASS if score at least 7 in 5 of 6; FAIL if score at most 4 in 2 or more; otherwise INCONCLUSIVE
  recruiter | PASS if score at least 7 in 5 of 6; FAIL if score at most 4 in 2 or more; otherwise INCONCLUSIVE
  hiring-manager | PASS if score at least 7 in 5 of 6; FAIL if score at most 4 in 2 or more; otherwise INCONCLUSIVE
  peer-engineer | PASS if score at least 7 in 5 of 6; FAIL if score at most 4 in 2 or more; otherwise INCONCLUSIVE
  product-or-exec | PASS if score at least 7 in 5 of 6; FAIL if score at most 4 in 2 or more; otherwise INCONCLUSIVE
  skeptic | PASS if score at least 7 in 5 of 6; FAIL if score at most 4 in 2 or more; otherwise INCONCLUSIVE
```

Name a live calibration in a live version run, not the fake one; the tool does not check this. To practise the second run for nothing, keep the `fake` readers, name `../my-lens-pass/lens-pass-plan.txt.freeze` and set `spend-ceiling: 98`.

**What caps the spend.** Nothing live runs without `--live`. With two readers the calibration run plans 56 reads and the version run 98 (each lens reads the version three times and each anchor twice, per reader). `spend-ceiling` adds up the `cost` numbers on your reader lines (1 when a line has none), in a unit you choose. It is not money: the tool cannot see what your provider bills. The author probes count toward it too: one for each live reader, at that reader's cost. The preview's estimate covers the reads and not the probes, and the plan's ceiling of 56 has no room for them. So before each live run, set the ceiling to the estimated reads plus the probes, then freeze: two live readers at `cost 1` need 58 to calibrate and 100 to read the version. A run stops between reads once the total reaches the ceiling, so one costly read can go past it. If reads are left unrun, the result says the run was cut.

**Anchors must suit every lens.** A plan has one strong and one weak anchor for all its lenses, so the weak one has to be weak to each of them. A weak résumé that is cleanly laid out can still parse well and so fail the machine reader's calibration. Give the weak anchor layout faults as well, or take that lens out of both plans. The invented anchors in `panel-first` are a few lines long and are only there to run the mechanics.

**Read the result one lens at a time.** The result names the lenses `l1` to `l7` in plan order. Each lens's `calibration` line is in the calibration run's result. In the version result, look at whether the lens is `counted`, then its rule line; a lens that failed calibration is not counted. `INCONCLUSIVE` is not a pass, and a lens that is not counted says nothing about your draft. Read the lenses in plan order, fix an early `FAIL` before you give weight to later passes, and never average scores or verdicts across lenses. To raise flags from the reads, see [the confirming pass](#five-lenses-and-a-confirming-pass).

## Revising against readers

**To test.** This is a way of working after a read. It adds no command. Every number below is a starting value to try on your own drafts, not a measured setting. Keep each round in a file of its own, say `round-1.md`, with the flags, the variants, each stage's result and the decision.

1. **Tally the flags.** Readers answer two questions on every read: what is undersold, and what is overexplained ([the reply fields](#write-a-reader-of-your-own)). Count how often each item is flagged across the reads. Drop a flag that a ruling of yours already settles, and note the ruling beside it. Before you act on a proposed cut, search the posting for the line: a cut the posting asks for loses. Read each reader's paraphrase both ways, as [the review method](../review.md) says: an overstated paraphrase means tighten the sentence, and an understated one is a framing finding, not a new claim.
2. **One idea per variant.** Build each candidate change alone on the current best version, so one read measures one idea. Name a variant by its idea ("skills at top"), not by the next letter.
3. **Two stages of readers.** Read the variants first with a cheap set of readers, and drop a variant that loses a majority with every reader family. Read the survivors in a second stage with a different set of readers. Ship a change only if it wins a majority in each stage. If you edit a change after the first stage, read it again in the second: never assume it.
4. **Read the combination.** Put the winners together and read the combined version in the last stage. Winners can interfere: page length, proof that now appears twice, or a reference that no longer resolves after a move ([composition](composition.md)).
5. **Set a round budget before round one.** Write down how many rounds you will run and the gain that makes another round worth it. Stop when a round gains less than that, or when the same structural limit holds again. Send the current copy. A starting value to try is two rounds and a gain of one point on your own scale.
6. **Keep the versions.** One parent and one candidate each round. Write a losing candidate's outcome in the versions file as a `## result`, and never delete or edit it ([drafts](drafts.md)).
7. **Harvest the flags.** When two or more readers name the same flag, save it as a note against the claim it concerns, with the round it came from. The next application starts from the note. Treat the note as a lead to check against your record, not a fact: it adds no claim.

How many readers, how many families and which majority to use are your choices; write them into the plan you freeze. A set of three readers of each of two kinds in the first stage, a different set of three of each in the second, and a simple majority are a place to start. They have no evidence behind them. Where these rules come from is in [method rules](method-rules.md#where-these-rules-come-from). Readers are models, so what they say is about these readers, not about an employer ([scoring](scoring.md)).

What a command does here: `panel` and `ab` run the reads, and `drafts` keeps the versions. The tally, the harvest and the decision to ship are yours.

## Plan keys added in revision 4

- `written-by <who>`, a field on each anchor's line: `user`, `third-party`, `unknown`, or `model <family>` (more than one as a comma list, `model fam-a, model fam-b`), required, and it may be followed by `| note <text>`, free text that runs to the end of the line. Spec: [docs/specs/reader-panel.md](../specs/reader-panel.md) § 3.1.
- `author-edited-version yes` or `no`, a field on each lens's line: whether whoever wrote the lens's rubric also wrote or edited the version, required, printed in the result and changing no verdict. Spec: [docs/specs/reader-panel.md](../specs/reader-panel.md) § 3.1.
- `criteria <A>,<B>,...`, a field on a lens's line: the criteria its rubric scores, each read as `CRITERION-<name>` and summed by the tool, which ignores any `SCORE` field in such a reply. Spec: [docs/specs/reader-panel.md](../specs/reader-panel.md) § 3.1 and § 5.4.
- `calibration-only: yes`: reads only the anchors through every lens and no version, so a lens can be fixed before any version is read. Spec: [docs/specs/reader-panel.md](../specs/reader-panel.md) § 3.1 and § 6.
- `calibration: <freeze file>`: names a calibration run of the same lenses, and a lens that failed it is not counted; a run that reads the version and names none reports its scores as uncalibrated. Spec: [docs/specs/reader-panel.md](../specs/reader-panel.md) § 3.1 and § 6.
- `extends: <freeze file>`: a new run of a first run's plan that may change only the sample size, pools the first run's reads with its own and prints the first run's verdict beside the pooled one. Spec: [docs/specs/reader-panel.md](../specs/reader-panel.md) § 3.2.
- The headroom check: a rule's PASS through a `score at least` clause is INCONCLUSIVE when the strong anchor's median score is not above the version's, or when the lens has fewer than 3 valid strong-anchor reads to tell. Spec: [docs/specs/reader-panel.md](../specs/reader-panel.md) § 6.
- `anchor-reads-per-reader` now defaults to 2, where it was 1, so that two readers give the 4 reads of each anchor that the headroom check can use. Spec: [docs/specs/reader-panel.md](../specs/reader-panel.md) § 3.1.

Add `prompt: <file>` to your plan to give every read your own `PROMPT.txt`. Resolve the path as you would the posting path. Ask for the line `READ: none` and the score fields required by every lens. Ask for `PRIOR` too, with `nothing` as the answer from a reader that knows nothing about the person: a reply with no `PRIOR`, or with any other value, is flagged on that read. Ask for `DOUBTS` as well if a rule counts doubts. Use `SCORE` for lenses without criteria and `CRITERION-<name>` for each named criterion. The tool hashes your prompt at freeze. The built-in prompt speaks of one career document, so a panel can read a cover letter as it reads a résumé; a prompt file lets you word the read for the kind of document you give it.

## Rules to test on rounds

**To test.** Every variant round carries a placebo arm: an unchanged copy of the parent, read through the same lenses under a plan of its own. The anchors above are not one: they show whether a lens can tell strong from weak.

- **A new version may rest on its parent's reads only when the change is small.** A change to the summary or the opening lines needs its own cold read, as [review before you send](../review.md) says.
- **Fix before you count.** When the first lenses flag a line, fix that line before the later lenses are counted. A changed line is a new draft under a new plan.

- **Write down what the test does not cover,** next to the plan, before the first read.
- **Never move a threshold after you have seen data.** The plan is frozen first; a changed rule is a new plan.
- **Check that both texts came through the same extractor,** with the same flags. A difference voids the comparison ([review before you send](../review.md), gate 4).
- **Carry a named list of flags from one round to the next,** and see whether each fix closed its flag ([review before you send](../review.md), "Count each flag across rounds").
## Write a reader of your own

A reader is a program that the plan's reader line names. The tool runs it once per read, with the read folder as its working folder and no argument, and whatever it prints on standard output is the reply. The rules that are the same for `ab` and `panel` are in the [`ab` guide](ab.md#write-a-reader-of-your-own); this section is what differs for `panel`. The question of whether the reader may know who you are is the one in "Is the reader blind?" there, and it applies here too.

**The folder.** When your reader starts, a `panel` read folder holds these four files, all text, and nothing else:

| File | What it holds |
| --- | --- |
| `PROMPT.txt` | The tool's instructions. They name the fields the reply must hold, so read them. |
| `LENS.txt` | Your lens file, as you wrote it: the role to read in. `PROMPT.txt` tells the reader to score on the scale this file gives, so the scale belongs in it. |
| `POSTING.txt` | The posting. |
| `DOCUMENT.txt` | The one document to read: a strong anchor, a weak anchor or your version. Nothing in the folder says which. |

An `ab` read folder holds `A.txt`, `B.txt`, `POSTING.txt` and `PROMPT.txt` instead, so a reader written for one cannot read the other as it stands. `examples/readers/model_reader.py` reads both, and tells them apart by the files present.

**The reply.** The reply is a list of fields. Each field starts a line as `FIELD: value`, with the name in capitals as written, and runs to the next line that starts a field. Text before the first field is ignored.

| Field | Value |
| --- | --- |
| `READ` | Anything. Required; the value is not checked. |
| `PRIOR` | `nothing`. Any other value, or no `PRIOR` field, is flagged on that read. |
| `SCORE` | One whole number, on the scale `LENS.txt` gives. Required, unless the lens names `criteria`. |
| `CRITERION-<name>` | Only for a lens that names `criteria`: one whole number for each criterion, in place of `SCORE`. The tool adds them. `PROMPT.txt` lists them. |
| `STRENGTHS`, `DOUBTS`, `UNDERSOLD`, `OVEREXPLAINED`, `OWNED`, `FLAG-FIXES` | Free text. Write exactly `none` when there is nothing material. Any other text there is flagged, and a plan's rules can count flagged fields. |

A reply with no `READ`, with no `SCORE` or a `SCORE` that is not a whole number (for a lens with criteria, a criterion in place of `SCORE`), or with any field twice is a failed read. The result lists it as `failed read <arm>/<k>: <reason>`, for example `failed read l1/2: missing SCORE`, and it counts as no score. A reader that exits with a status other than 0 also gives a failed read, and its output is not scored. Do not write `REPLY.txt` or `STDERR.txt` into the folder: the tool writes both, and a read in which your reader wrote either is a failed read.

**A skeleton.** This placeholder reads the four files, calls no model, opens no network connection and prints a reply in the format above. It follows `PROMPT.txt` as far as telling a lens with criteria from one without. Its score only counts the posting's words that the document repeats; your own judgement goes where the comments say. Save it as `my_panel_reader.py`:

```python
#!/usr/bin/env python3
"""A placeholder panel reader: put your own judgement where the marked lines are."""
import re


def read(name):
    with open(name, encoding="utf-8") as handle:
        return handle.read()


prompt = read("PROMPT.txt")  # the instructions the tool wrote; they name every field to write
if prompt.startswith("Do you already know anything about the person named below?"):
    print("KNOWS: nothing")
    raise SystemExit
lens = read("LENS.txt")  # the role you read in; it gives the scale (this placeholder ignores it)
posting, document = read("POSTING.txt"), read("DOCUMENT.txt")

# Placeholder judgement: count the posting's words that the document repeats.
words = set(re.findall(r"[a-z]+", posting.lower()))
count = len(words & set(re.findall(r"[a-z]+", document.lower())))
score = max(0, min(10, count))  # your lens gives the real scale; change 0 and 10 to match it

print("READ: placeholder")
print("PRIOR: nothing")
criteria = re.findall(r"^(CRITERION-[A-Za-z0-9-]+):", prompt, re.MULTILINE)
for field in criteria or ["SCORE"]:  # a lens with criteria is scored on CRITERION-<name> fields
    print("%s: %d" % (field, score))
for field in ("STRENGTHS", "DOUBTS", "UNDERSOLD", "OVEREXPLAINED", "OWNED", "FLAG-FIXES"):
    print(field + ": none")
```

A `panel` reader line takes `not-blind`, `cost <n>` and `reader-group <name>`, and no `family`:

    reader-1 | python3 /full/path/to/my_panel_reader.py | cost 1

To try a reader before you spend anything, run a plan with only `fake` readers, then run your reader by hand inside one of the folders it made, `reads/l1/1/` in the run folder. It should print a reply that the fields above describe.
