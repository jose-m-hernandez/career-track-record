# Packet read: behaviour spec

Status: accepted. The maintainer signed the revision 3 amendment on 2026-12-15: sha256 7f1d48a9861cbae0fc568972f53c56ab34f758ca4bba22febded042213247772 of this file at commit cf4a523, where this line reads "Status: draft revision 3 amendment, not signed." Revision 3 was first signed the same day at sha256 fca30ee7c094f493d7c444e4357bdbd4bc0824f1d82123f5e7469ac3aa9a6f43 (commit 9036a46); the amendment follows the Career Officer's read (ADVANCE parsing, case R28, one known-limits sentence).
Revision 2 was signed on 2026-12-13: sha256 ae7cf2d66843de68a654e41b21ea45e75d7c942670168b23cde6d9fed23f05b4 of this file at commit c72c9f9, where this line reads "Status: draft revision 2, not signed."
Revision 1 was signed on 2026-12-13: sha256 98e6be5591990fd9890142dfda2d82106f0795ba8a02f336743726e8cf0bcaf1 of this file at commit bb38cc6, where this line reads "Status: draft, not signed."
Date: 2026-12-13.
Revision: 3. It adds the optional `advance` field and the per-part `limit` line (section 6 items 5 and 6). It is written in the form of the other specs in this folder. Its inputs are the signed spec of `track-record panel` (docs/specs/reader-panel.md, revision 4), the signed spec of the shared reader harness (docs/specs/reader-ab.md), the series spec (docs/specs/series.md), and the decisions recorded in section 6.

The command is `track-record packet`.

Every example in this file and in the tool's fixtures is invented. None of it comes from a real person's documents, postings, employers, prompts or results.

## 1. Purpose

A person applying for one posting sends several documents together: a résumé, a letter, and short answers to the form's questions. A reader on the other side meets them as one packet, and a packet can fail where each part alone looks fine: the letter repeats the résumé, or the answers contradict the letter.

Today the tool can read one document through lenses (`panel`) or compare two versions of one document (`ab`). To read a whole packet, a person copies a runner script into a new folder for every round, edits the paths in it by hand, writes down by hand what was frozen and what changed since the last round, and writes the result up by hand. The reads themselves take minutes. The copying and writing around them take far longer, and a hand-edited script is where a round quietly stops being comparable with the one before it.

This command reads a whole packet through named lenses, with controls, and writes what the round was and what it said. It follows rule 6 of the method ("Test before you trust"): each rule needs a control that exercises the kind of evidence it uses.

A packet is everything the hiring manager, evaluator or recruiter would see at the stage they are reviewing. So a packet belongs to one review stage, and the plan names that stage (section 2).

## 2. Command shape, inputs and outputs

The command has the same three subcommands `ab` and `panel` have:

```text
track-record packet freeze PLAN
track-record packet run PLAN [--live]
track-record packet score PLAN
```

`freeze` is a separate step: `run` does not freeze a plan, and `freeze` does not read a reply.

`packet run PLAN` is the round. One command checks the plan against its freeze, runs the readers, scores the replies against the rules written in the plan, writes the result, and records the round in the series file. The person writes one plan per round and copies no script.

**Inputs, all named in the plan** (the plain-text plan syntax of `ab` and `panel`):

- `posting`: the saved posting file the packet answers.
- `packet`: a name for this packet (letters, digits and `-`). It is the id the series file uses.
- `stage`: a short name for the review stage the packet is read at, required. It is recorded in the freeze and in the result. A `follows` round must have the same stage.
- `parts`: two or more items, `<role> | <file> | drafted-by <who>`. The role is a short name such as `resume`, `letter`, `answers`. Roles are unique in a plan. A part may be a saved copy of a profile or portfolio page that the reader would open, as well as a document the person sends.
- `control`: up to one `weak | <role> | <file> | written-by <who>` item per role and, when any rule tests `REPEATS`, one required `repeat | <role> | <file> | written-by <who>` item. Each replaces just its named part in a separate packet. Each weak replacement plants a mismatch with the posting. The repeat replacement plainly repeats material in another part. Freeze requires a weak item for every role named in a score clause. At freeze, normalise each replacement and its original part as in reader-panel.md § 4.2, collapsing whitespace within lines, trimming lines and dropping blank lines. Refuse an empty normalised replacement or a pair with no changed line.
- `lenses`, `readers`, `reads-per-reader`, `rules`, `min-valid-reads`, `spend-ceiling`, `read-timeout`, `fake-reader`: as `panel` has them (reader-panel.md § 3.1). A lens line carries `author-edited-version yes` or `author-edited-version no`, as `panel` requires from its revision 4. The rules are written in the clause language of reader-panel.md § 6. Freeze refuses a lens with `criteria`. A reader may also carry `family <token>`, a single token recorded with the reader and shown in the result. Family changes no verdict. Score tests name a role as `score-<role>`. For fake-reader items, `score-<role> <n>` sets that role’s score and `score-<role> containing "<S>" <n>` tests the text of that role’s part before setting the score. Each role starts at 5 and its last matching score item wins. Fake replies default to `PRIOR: nothing` and `REPEATS: none`. The inherited `write` and `omit` address literal reply field names, including `SCORE-<role>` and `REPEATS`. In panel’s `[<lens> |] [<document> |] <rule> [| read <k>]` syntax, `repeat` is a packet document selector and is reserved as a lens name. It matches only reads of the repeat control packet. For example, `repeat | write "letter repeats the resume’s scheduling claim" in REPEATS` flags only that packet. A packet has no strong anchor, so the anchor gate, the headroom check and calibration of that spec do not apply to it.
- `control-reads-per-reader`: reads of each configured control packet per lens for each reader.
- `control-at-most`: the threshold for each weak control’s swapped part on rules with score clauses.
- `follows` (optional): the freeze file of the earlier round of this packet. Only the `parts` block may differ, and `follows` is the only key that may be added to the earlier plan. If the earlier plan already had `follows`, replace its value. Every other plan entry must match byte for byte. Every frozen input hash except the part hashes must match the earlier freeze, including the posting, controls, lenses and built-in prompt. The current plan has its own hash. Freeze refuses a mismatch and names the entry or input. The result then says which parts changed since that round, by hash, so nobody writes that sentence by hand.
- `advance` (optional): `advance yes`. It asks each reader for one more field, `ADVANCE`, whether this packet should go forward at its stage. Without the line, the prompt and the required fields are exactly those of revision 2, so a plan that does not use it hashes and runs as before.
- `limit` (optional, any number): `limit | <role> | <n> words` or `limit | <role> | <n> characters`. `<role>` names a part, at most one `limit` per role, `<n>` a whole number of at least 1. Freeze refuses a limit for an unknown role, a second limit for a role, a non-integer `<n>` and any unit other than `words` or `characters`. The line is part of the plan, so it is frozen with it. The tool counts; it never edits a part and a limit changes no verdict (section 3).
- `series` and `series-note` (optional): the series file of 0.12.0, as docs/specs/series.md describes it.

**What a reader sees.** The read folder holds only `POSTING.txt`, `LENS.txt`, `PROMPT.txt` and one `PART-<role>.txt` per part. Its names expose no packet, stage, round, version or control status. The full built-in `PROMPT.txt` is:

```text
Read LENS.txt for your role and score scale, then POSTING.txt and all
PART-*.txt files. The role of each part is its filename without PART- or .txt.
Judge these parts together against the posting from the perspective in
LENS.txt. Use only the supplied files.

Answer on standard output with each field starting a line as FIELD: value.
A value may continue until the next field. Fields may appear in any order.
Include READ, PRIOR, one SCORE-<role> for each part, and REPEATS.
The other fields are optional. Use each field at most once.

READ: any value
PRIOR: what you knew about the candidate before this read, or exactly nothing
SCORE-<role>: a whole-number score for this part on the scale in LENS.txt
STRENGTHS: what works for the role
DOUBTS: what raises doubts
UNDERSOLD: what the candidate could make more of
OVEREXPLAINED: what uses more space than it earns
OWNED: what the candidate clearly did or led
FLAG-FIXES: changes you suggest
REPEATS: which parts repeat the same substantive material, and what they repeat

Replace the SCORE-<role> template with one field per PART-<role>.txt,
using the exact role spelling from each filename.
For REPEATS, write exactly none if the parts do not repeat substantive material.
```

With `advance yes` the built-in prompt also says "Include ADVANCE" in its list of required fields and adds the line `ADVANCE: yes or no as the first word, then one short reason: should this packet go forward at this stage`. Nothing else in the prompt changes.

**What a reader returns.** Use panel’s field parsing with the packet fields above. Require `READ`, `PRIOR`, every `SCORE-<role>` and `REPEATS` once each. Field order and the value of `READ` are unchecked. Other free-text fields may be absent. A missing required field, a blank `REPEATS`, a non-integer role score or a duplicate field makes the reply failed. After trimming surrounding whitespace, only exactly `none` makes `REPEATS` unflagged. The other free-text fields follow panel’s rules. Each role score is evaluated on its own. With `advance yes`, `ADVANCE` is also required once: its first word, meaning the leading run of letters in any letter case, must be exactly `yes` or `no`, so `Yes, clear fit` counts as yes and `Yesterday ...` or `maybe` fails the read, and a missing, duplicate or other-valued `ADVANCE` makes the reply failed. The tool never guesses it. The words after `yes` or `no` are the reason: free text, read by the person and counted by nothing.

**Outputs.**

- A freeze file beside the plan: the sha256 of the plan, of every input it names, of the built-in prompt, and the `stage` it was frozen at.
- A run folder, the plan's own folder: raw replies, a key file, a run record and a numbered result file. Before launching readers, `run` writes the freeze file’s SHA-256 and the full planned slot map to the run record. Each slot identifies its lens, reader, packet or control kind, ordinal and reply path. The record tracks completion, failed and unrun slots, and the SHA-256 of each captured reply. `score` checks the current inputs and built-in prompt against the freeze, verifies the record’s freeze hash and planned slots against the frozen plan, and checks the key and reply files against the record. It refuses a missing or mismatched record or key and any reply whose slot or digest does not match. An absent reply is scored as failed or unrun only when the record accounts for it that way. Nothing is written outside it except the series file.
- The result: one verdict per rule, the stage, a line for each control on each lens, the counts of valid, failed and missing reads, the excluded reads and their reasons, with `follows` the line `changed since <earlier round>: <roles>`, and one line for each part that has a `limit`: `<role>: <count> words against <limit> words` (or `characters`), followed by ` OVER` when the count is greater than the limit. A count equal to the limit is not over.
- One row or one item in the series file when the plan names `series`, under the lock and rules of the series spec.

## 3. What counts as OK, FAIL or DEAD, and the exit codes

- **Verdicts:** `PASS`, `FAIL`, `INCONCLUSIVE`. The clauses use only countable real packet reads, subject to panel’s read floor and clause counts. Verdict words never change the exit status.
- **Countable reads:** a reply must be valid, its reader must lack the declared `not-blind` marker, and its `PRIOR` must say exactly `nothing` after trimming. List exclusions and their reasons separately. Planned blind slots are those assigned to readers without the marker.
- **Counting a limit.** `words` counts maximal runs of characters that are not Unicode whitespace in the part file as the reader gets it. `characters` counts Unicode code points of the decoded file, every character including spaces and inner line breaks, except a single final line break when the file ends with one. The count is made at `score` on the hash-checked file. A limit line changes no verdict and no exit code; an over-limit part is reported, never refused, because the person may be testing a cut.
- **ADVANCE rules.** A clause tests `ADVANCE yes` or `ADVANCE no`, in the clause language of reader-panel.md § 6 (`PASS if ADVANCE yes in 5 of 6`). A rule that tests `ADVANCE` is written only when the plan has `advance yes`; otherwise freeze refuses it. It needs at least one weak control (any role). A lens counts for an `ADVANCE` rule only if every countable weak-control read says `no`, and the other control requirements below hold. A lens that misses this is excluded for the rule with the reason printed and its verdict is `INCONCLUSIVE`. The result gives the count and the verdict per lens as for `REPEATS`, marks the counts checked, and lists each reader's reason text separately, marked judged. Nothing in the tool decides from the reason text.
- **Controls, per rule and lens:** a score clause needs the weak control for its named role and a `REPEATS` clause needs the repeat control. A lens qualifies only if every control required by the rule fires. A rule that tests another free-text field is `INCONCLUSIVE`, with the reason that no control exercises that field. Each required control must have at least one planned blind slot and at least one valid, countable reply. Every planned blind slot for that control must produce a countable reply. On each required weak control, every countable reply’s swapped-part score must be at or below `control-at-most`. On the repeat control, every countable reply must flag `REPEATS`. A lens that misses any of these requirements is excluded for that rule, with the reason printed. Its lens-specific verdict is `INCONCLUSIVE`.
- **Overall:** pool only the real packet reads from lenses that qualified for that rule. The verdict line names the lenses included. If none qualifies, give `INCONCLUSIVE` and the reasons for exclusion.
- **A dead run:** `DEAD: 0 of <N> planned reads are valid` counts every planned slot and checks for any valid reply, including replies excluded for blindness. A run with valid but entirely excluded replies is inconclusive without a `DEAD` line.
- **Exit `0`:** the run completed and was scored, whatever the verdicts, or it was a live preview that printed `not run`.
- **Exit `1`:** at least one read failed, the run was cut by the spend ceiling, the run was dead, or a series write failed after scoring. A higher applicable code wins.
- **Exit `2`:** the command was refused or the run stopped early. Refusals include a hash mismatch, missing input, plan error, unknown key, freeze over an existing freeze or run, invalid `follows`, two parts that are the same file, an empty or unchanged control after whitespace normalisation, or unbound scoring artifacts. A refusal prints one `cannot run: ...` line on standard error and nothing on standard output. After an early stop, record the stop and account for every slot. Score the available replies and write a partial result if possible. A stopped run writes no series entry, including on later rescoring.

The check commands (`barred`, `claims`, `record`) print `OK`, `FAIL` and `DEAD` lines per file. This command prints no per-file lines of that kind, and no `OK` or `FAIL` line prefix. Its only `DEAD` line is the run-level one above, as `panel` prints it. A person who wants one line that says ready or not ready gets it from `ready` (ready.md).

**Recording the fresh read.** In the review sheet’s Checks section, use these exact lines for packet outcomes. A pass requires a completed, scored run that exited `0` with every rule `PASS`.

| Packet outcome | Review sheet line |
| --- | --- |
| Scored, exit `0`, every rule `PASS` | `- Fresh reader: pass` |
| Scored, exit `0`, any rule `FAIL` or `INCONCLUSIVE` | `- Fresh reader: fail (packet rules did not all pass)` |
| Exit `1`, including a scored result with every rule `PASS` | `- Fresh reader: fail (packet exited 1)` |
| Live preview, exit `0` | `- Fresh reader: not run (packet preview)` |
| Stopped, exit `2`, even if a partial result was scored | `- Fresh reader: fail (packet stopped)` |

The `fail` and `not run` prefixes make `ready` report `NOT READY` under ready.md § 5.

**Known limits.** `ADVANCE` is a yes or no and is not calibrated either: it passes the weak control, which says nothing on its own about how steady it is across reads. `characters` counts Unicode code points, while a web form may count a line break as two characters or an emoji as two, so a count near a form's cap is checked in the form itself. Whether a yes or no is steadier than a score on identical text is a hypothesis to test with the A/A method of `ab`, not a property of this tool. Each weak control establishes only the swapped part’s low score. The repeat control exercises repeat flagging. The result marks scores and score-based verdicts `[uncalibrated]`. There is no strong anchor or headroom check. An `overall` verdict covers only the counted lenses shown on its line. The tool reads the files named in the plan and has no independent list of what the stage requires. It checks neither contradictions nor claims approval. Claims approval remains a separate check. Blindness rests on the reader’s declared marker and reported `PRIOR`. The tool cannot establish what a lens divulged or what a reader already knew. The no-network guarantee covers the packet process alone. A launched reader can use outside context.

## 4. What it must never do

- Start a live reader without `--live`. Without it the command prints the exact commands and the spend estimate, also prints `not run`, exits `0` and records nothing.
- Send, submit, publish or fetch anything. It reads files already saved and makes no network connection of its own.
- Edit, reflow or trim a part, a lens file or the posting. A reader gets each as it is.
- Run when any hash differs from the freeze, or score a plan frozen under an earlier revision.
- Allow any change outside the `follows` exceptions in section 2.
- Count a read that was not blind toward a verdict, or guess a field a reply left out.
- Count a lens for a rule whose required controls did not fire.
- Show a reader a file name, folder name or line that says which round, which version or which file is the control.
- Write outside the run folder and the series file, or rewrite an earlier result, freeze or series row.
- Count `ADVANCE` for a lens whose weak-control reads did not all say `no`, or turn a reason text into a verdict.
- Refuse, trim or change a verdict because a part is over its `limit`.
- Take a number for a noise band from the plan or from anyone's records. Comparing two versions of one part stays with `ab` and its `aa-band` key. This command makes no comparison between rounds beyond naming which parts changed.

## 5. Invented fixture

Everything here is made up: the person, the garden, the postings, the pool. None of it comes from a real person's documents, postings, employers or results.

**Person.** Priya Vandermolen, `priya@example.com`, 555-0142. She schedules lifeguards at the invented Kestrel Street Community Pool and is applying to the invented Alder Fen Botanical Garden for its Volunteer Coordinator posting.

**Posting** (`postings/alder-fen-volunteer-coordinator.txt`, written for this fixture):

```text
Alder Fen Botanical Garden
Volunteer Coordinator
Recruit, train and schedule the garden's volunteers for weekend and summer programmes,
and keep the volunteer rota current.
Needed: experience recruiting or scheduling volunteers or staff; clear written communication.
```

**Parts (excerpts; the fixture writes the full files).**

```text
resume.txt
  Priya Vandermolen | priya@example.com | 555-0142
  Shift scheduler, Kestrel Street Community Pool
  - Scheduled 45 lifeguards across three pools.
  - Ran the monthly safety briefing for new guards.

letter.txt
  Dear Alder Fen hiring team,
  I would pair new volunteers with experienced garden hosts on their first weekend.
  Priya Vandermolen, priya@example.com

answers.txt
  Q: Why this garden?
  A: I have been a member since the fern house reopened.
  Q: When could you start?
  A: Two weeks after an offer.
  Priya Vandermolen, priya@example.com

letter-for-another-posting.txt   (the control: a weak letter)
  Dear Tollgate Ferry crew office,
  I would like to be considered for the deckhand opening on the morning crossing.
  Priya Vandermolen, priya@example.com

letter-repeating-resume.txt   (the repeat control)
  Dear Alder Fen hiring team,
  Scheduled 45 lifeguards across three pools.
  Priya Vandermolen, priya@example.com
```

**Plan, round 1.**

```text
posting: postings/alder-fen-volunteer-coordinator.txt
packet: garden-coordinator
stage: first-screen
parts:
  resume | parts/resume.txt | drafted-by user
  letter | parts/letter.txt | drafted-by user
  answers | parts/answers.txt | drafted-by user
control:
  weak | letter | controls/letter-for-another-posting.txt | written-by user
  repeat | letter | controls/letter-repeating-resume.txt | written-by user
control-at-most: 4
lenses:
  recruiter | lenses/recruiter.lens.txt | author-edited-version no
  hiring-manager | lenses/hiring-manager.lens.txt | author-edited-version no
readers:
  reader-1 | fake | cost 1 | family m1
  reader-2 | fake | cost 1 | family m2
reads-per-reader: 3
control-reads-per-reader: 2
rules:
  recruiter | PASS if score-letter at least 7 in 5 of 6; FAIL if score-letter at most 4 in 2 or more; otherwise INCONCLUSIVE
  hiring-manager | FAIL if REPEATS flagged in 3 or more; PASS if REPEATS not flagged in 5 of 6; otherwise INCONCLUSIVE
spend-ceiling: 32
series: ../garden-coordinator.series.tsv
series-note: first full packet
fake-reader:
  score-resume 8
  score-letter 8
  score-answers 8
  score-letter containing "Dear Tollgate Ferry crew office," 3
  repeat | write "letter repeats the resume’s scheduling claim" in REPEATS
```

Planned reads: 2 lenses, each with 6 real reads and 4 reads of each of the two controls. There are 28 reads against a ceiling of 32. The freeze names 10 hashes: the plan, posting, three parts, two control letters, two lenses and built-in prompt.

**Cases, in words. The fake reader's exact replies, and so the exact result text, are the builder's to pin.**

| Case | Set-up | Expected |
| --- | --- | --- |
| R1 | Run the plan above. The fake reader scores every real part 8, scores the weak letter 3, and uses the `repeat` selector to flag `REPEATS` only on the repeat packet | The required control fires for each rule. Both rules `PASS`. A result file in the run folder, one new series row. Exit `0`. Record `Fresh reader: pass`. |
| R2 | `letter.txt` is edited after the freeze | Exit `2`, naming the letter. No reply written, no series row. A second case: the built-in prompt differs from its frozen hash, same result, naming the prompt. |
| R3 | One reply through `recruiter` omits `SCORE-letter` | That read is failed and counted, never guessed. The verdict follows `panel`'s rule for missing reads. Exit `1`. |
| R4 | The fake reader scores the weak letter 9 through `recruiter` only | `recruiter` is not counted and its rule is `INCONCLUSIVE` with the reason. `hiring-manager` is unaffected. Exit `0`. |
| R5 | Every reply is invalid | `DEAD: 0 of 28 planned reads are valid`. Exit `1`. The series records the round with the verdicts it gave. Record `Fresh reader: fail (packet exited 1)`. |
| R6 | Replace both `fake` reader commands with live commands, keep `cost 1` for each, remove the `fake-reader` block, and run without `--live` | The preview prints the commands, the estimate (28 units against 32) and `not run`. Nothing starts and no files are written. Exit `0`. Record `Fresh reader: not run (packet preview)`. |
| R7 | `packet run` on a plan whose folder already holds replies and a result | Refused, exit `2`. A new round is a new plan in a new folder. |
| R8 | Round 2: a new plan with `follows` naming round 1's freeze file and `letter` pointing at `parts/letter-v2.txt` | Runs. The result holds `changed since round-1: letter`. The series row for the round is written once. |
| R9 | Round 2 as R8, but the `recruiter` rule now reads `at least 6` | Refused at freeze, exit `2`, naming the rule line. |
| R10 | Either control letter differs from `letter.txt` only in blank lines or runs of spaces, or contains only tabs and blank lines | Freeze refuses the unchanged or empty normalised replacement, exit `2`. |
| R11 | Any read's folder is listed | It holds `POSTING.txt`, `LENS.txt`, `PROMPT.txt` and one `PART-<role>.txt` per part, and no other file. No name contains `weak`, `control`, `v2`, the packet name or the round. Either control’s read folder has the same names, with its replacement under `PART-letter.txt`. |
| R12 | Round 2 as R8, but its plan names `stage: second-screen` | Refused at freeze, exit `2`, naming the `stage` line: a `follows` round must have the same stage. |
| R13 | Omit `REPEATS` in a real reply or set it to whitespace only | Failed read in both cases, excluded from all counts used by rules. Exit `1`. |
| R14 | Every repeat-control reply says `REPEATS: none`; weak scores stay low | The hiring-manager rule is `INCONCLUSIVE` and the recruiter rule still passes. Exit `0`. Record `Fresh reader: fail (packet rules did not all pass)`. Omitting the repeat item from the plan instead is a freeze refusal, exit `2`. |
| R15 | Mark both readers `not-blind`, or leave them unmarked and have their valid replies report prior knowledge | No lens counts and both rules are `INCONCLUSIVE`, with the applicable reason. No `DEAD` line. Exit `0`. |
| R16 | In R8, change the posting or a lens in place, or change the built-in prompt | Refused at freeze, exit `2`, naming the changed input. |
| R17 | Copy a prior run record and replies into a different freeze, replace one reply under a valid run record, or change the built-in prompt after a run | `score` refuses each case, exit `2`. |
| R18 | Stop early after some valid replies, before a read failure or spend cut | Exit `2`. The partial result records the stop if scoring succeeds. No series entry. Record `Fresh reader: fail (packet stopped)`. |
| R19 | Change the recruiter rule to test `score-resume` and keep the weak letter as the only weak control | Freeze refuses, exit `2`, naming the missing weak control for `resume`. |
| R20 | Add a `score-resume` clause to the recruiter rule and add a weak résumé. All weak letter replies score at or below 4, but a countable weak résumé reply scores 5 | The recruiter lens is excluded for that rule and its verdict is `INCONCLUSIVE`. The hiring-manager repeat rule is unaffected. Exit `0`. |
| R21 | Omit `SCORE-letter` on one hiring-manager weak letter read, with all other replies as in R1 | Both rules `PASS` because neither uses that control on that lens. A failed read still makes the exit `1`. Record `Fresh reader: fail (packet exited 1)`. |
| R22 | `advance yes`; the fake reader answers `ADVANCE: yes` for the real packet and `ADVANCE: no` for the weak letter; a rule `PASS if ADVANCE yes in 5 of 6` on the hiring-manager lens | The lens counts, the rule `PASS`, the count is printed. Exit `0`. |
| R23 | As R22, but the fake reader also answers `ADVANCE: yes` for the weak letter | The lens does not count for the rule (the weak control did not say `no`); verdict `INCONCLUSIVE` with the reason. Exit `0`. |
| R24 | As R22, with one real-packet reply carrying no `ADVANCE` field | That reply is failed and uncounted, never guessed; exit `1`. |
| R25 | A rule on `ADVANCE` in a plan without `advance yes` | Freeze refuses, exit `2`, naming the rule. A plan without the key hashes and runs as in revision 2. |
| R26 | `limit | answers | 10 words` with a 22-word `answers.txt` | The result prints `answers: 22 words against 10 words OVER`. Every verdict is as without the limit. Exit `0`. |
| R27 | `limit | answers | 200 words` on the same file; and `limit | answers | 10 words` twice; and `limit | nonesuch | 10 words` | The first prints `answers: 22 words against 200 words` with no `OVER`. The other two are refused at freeze, exit `2`. |
| R28 | A part `x.txt` holding the two lines `a  b` and `c —`; `limit | x | 4 words`, then `limit | x | 3 words`, then `limit | x | 8 characters` | Four words (`a`, `b`, `c` and the dash alone) and eight characters (the final line break not counted): `x: 4 words against 4 words` with no `OVER`; `x: 4 words against 3 words OVER`; `x: 8 characters against 8 characters` with no `OVER`. Also: reply `ADVANCE: Yes, clear fit` counts as yes; `ADVANCE: Yesterday ...` and `ADVANCE: maybe` each fail the read (exit `1`). |

## 6. Decisions in this revision

1. **Stage (Jose, 2026-12-11).** A packet is everything the hiring manager, evaluator or recruiter would see at the stage they are reviewing. So each packet belongs to one stage, the plan's required `stage:` key, recorded in the freeze and the result, and a `follows` round must share it (sections 2 and 5, case R12).
2. **Command and harness (CTO, 2026-12-13).** The packet command is its own command, `track-record packet`, with the subcommands `freeze`, `run` and `score`, built on the reader harness that `ab` and `panel` share (docs/decisions/2026-11-05-the-reader-commands-share-one-harness.md). `freeze` stays a separate step.
3. **Controls (CTO, 2026-12-13).** A weak control for each tested role gates score rules and a planted repeat gates repeat rules. Section 3 states what each establishes.
4. **Fixture additions (this revision).** The fixture's posting, its `stage:` line and the `author-edited-version` lens fields are written for this revision. The source gave the posting only by reference.

5. **ADVANCE field (revision 3; CTO draft from the Career Officer's clean-room spec, ruled by Jose 2026-12-15, "Draft P1 and P2 together").** An optional `advance yes` plan key adds one required reply field and one rule test, counted like `REPEATS`, gated by a weak control that must read `no`. Optional, so revision 2 plans are untouched. Whether a yes or no is steadier than a score is not claimed here.
6. **Limit line (revision 3, same source and ruling).** An optional per-part `limit` the tool counts and reports, with `OVER` beside a count above the limit. Never edits, refuses or changes a verdict. A character mode is included because forms cap answers either way.

**Accepted by the signer, 2026-12-13.** The series file has one `file_sha256` per row (series.md § 3), and a packet has several parts. The tool writes a manifest of role and sha256 for each part, and records the manifest's hash in the row. That needs a revision of the series spec.

## 7. Provenance

The idea of a packet read, per-part scores and a repeats field comes from a private script. No line of that script, of its prompts or of its results is in this file. The fixture lens files are written fresh for this spec. Every person and employer named here is invented.
