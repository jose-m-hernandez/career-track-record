# Reader panel: behaviour spec

Status: accepted.
Date: 2026-11-18.
Revision: 4. The signed spec (sha256 2f1c3091058ff6086f91a78fd78115329c146ad27a3c918b2a932a4a3224dc71) is reproduced below verbatim. Its owner signed it on 2026-11-14. It revises revision 3's signed text (sha256 81e6106c69e18c4fc96edf59bea0f758d654e085a7a7cabbb9099795683f21cf) with the headroom check, criterion scores the tool sums, who wrote each anchor, an optional calibration run, the author-edited disclosure, a default of 2 anchor reads per reader, amendments and extensions of the sample size, and the refusal of plans frozen under an earlier revision. The build interpretations of revision 3 are restated in the build interpretations of revision 4, at the end of this file.

## Signed spec

<!-- signed spec begins: sha256 2f1c3091058ff6086f91a78fd78115329c146ad27a3c918b2a932a4a3224dc71 -->
# Reader panel: behaviour spec

Status: revision 4, drafted on 2026-11-14 for the owner's signature, after revision 3. Revision 1 is draft 0.2 as its owner signed it on 2026-11-05, which settled every decision in § 9.
Date: 2026-11-14.
Revision: 4. Adds the headroom check, which makes a higher-score PASS INCONCLUSIVE when the strong anchor does not score above the version, or when there are too few strong-anchor reads to tell; criterion scores that the tool sums; a record of who wrote each anchor; an optional anchors-only calibration run that fixes the lens before any version is read; a per-lens disclosure of whether the rubric's author wrote or edited the version; a default of 2 anchor reads per reader, up from 1; and the follow-up that may change the sample size, never a threshold (sections 2, 3.1, 3.2, 5.4, 6, 6.1, 7, 8, 9 and 10). **Revision 4 changes verdicts**: a PASS with no headroom, or with headroom not assessed, becomes INCONCLUSIVE; a lens that failed a named calibration is not counted; and a plan that leaves `anchor-reads-per-reader` out now makes twice the anchor reads, each of which can fail the gate. It changes an exit status at freeze: a plan without the new required fields, and an amendment that changes a threshold or restates a count at another share, froze under revision 3 and now exit `2`. It changes an exit status at run and at score: a plan frozen under an earlier revision now exits `2` there, and is never rescored under revision 4. It changes the prompt for a lens that names criteria, whose reply carries criterion fields in place of `SCORE`; a lens without criteria gets revision 3's prompt, byte for byte. Revision 3 adds replicate runs and an optional read floor, keeps reads from not-blind readers out of every verdict and gate, and lets a settled completion lift an INCONCLUSIVE when the plan sets a read floor (sections 2, 3.1, 3.2, 5.5, 6, 6.1, 7, 8, 9 and 10). **Revision 3 changes verdicts** of plans with a not-blind reader, and adds verdict changes a plan opts into (a read floor). It changes no exit status and no prompt. Revision 2 put the evidence beside each verdict. Revision 0.2: Draft 1, amended after review (the lens owns its scale; freeze rejects an unreachable pass bar; the `none` sentence is frozen). A revision below 1 is a draft; revision 1 is the spec the owner signs, reproduced verbatim with its hash, as docs/specs/reader-ab.md is.

The command is `track-record panel`.

Every example in this file and in the tool's fixtures is invented. None of it comes from a real person's résumés, postings, employers, prompts or results.

## 1. Purpose

Read one version of a career document through several named lenses, each a model reader in a stated role such as recruiter, hiring manager or peer, and report whether it passes a condition written before the first read, without letting the person running the test move the goalposts after seeing the answer, and without counting a lens that cannot tell a strong document from a weak one.

`track-record ab` compares two versions and asks which reads better. This command is the single-version cold read that docs/specs/reader-ab.md § 2 lists as out of scope and § 9.4 plans. It follows rule 6 of the method ("Test before you trust"): every lens carries its own control, so a lens that shows nothing also shows whether it was able to see something. Known limit: a lens that passes its anchor gate can tell the strong anchor from the weak one; that does not show it could see a difference as small as one between this version and another.

## 2. Scope

In scope:

- blind reads: a reader in a given role sees one posting, one lens file and one document, and scores the document alone;
- lenses: each is a plain-text prompt file the user writes, named in the plan and frozen with it;
- the anchored rubric: two planted documents the user supplies, a deliberately strong one and a deliberately weak one, read through every lens in every run;
- the anchor gate: a lens that does not put the strong anchor at or above one threshold and the weak anchor at or below another has its reads of the version reported INCONCLUSIVE and not counted;
- the headroom check: whether the instrument can score above the version, from the strong anchor's scores against the version's over several reads (revision 4);
- calibration: an optional anchors-only run that fixes a lens before any version is read (revision 4);
- preregistration: the pass conditions, per lens and overall, frozen by hash before the first read;
- replicate runs: the same frozen plan run again in a new folder, compared with the first run;
- scoring the replies against the frozen rules, and writing a result;
- the evidence beside each verdict: an interval for each clause count, an exact p-value when a rule names a share to test against, the reads that are missing, and what the scores can and cannot show (§ 6.1).

Out of scope:

- writing or rewriting copy (readers may suggest rewrites; the tool never applies one);
- deciding what is true (a reader's doubt is a lead; the user's own record decides);
- comparing two versions (that is `ab`);
- recall tests (which of several versions a reader remembers), version ledgers, and any change to `claims`, `barred`, `tone` or `keywords`;
- supplying anchors: the tool ships invented anchors as test fixtures only, and a user writes their own, for their own posting;
- any network call from the test suite.

## 3. Inputs

### 3.1 The plan file

The plan is a plain-text file in the syntax of `ab` (reader-ab.md § 3.1 and its build interpretations): each line is `key: value`; a list value is one item per indented line under its key, with fields separated by ` | `; blank lines and lines starting with `#` are ignored; an unknown key, a repeated key or a field that holds ` | ` is an error (exit `2`). The plan names:

- `posting`: the posting file;
- `version`: the one document under test;
- `anchors`: two items, `strong | <file>` and `weak | <file>`, each exactly once. From revision 4, each also says who wrote it, required, as `| written-by <who>`, and may then add `| note <text>`, free text. The note is the item's last field, and its text runs to the end of the line, ` | ` included, an exception to the rule above. `<who>` is one of: `user`, when no model wrote or edited a word of it; `model <family>`, naming every model family that wrote or edited any of its wording, not only the last editor, with more than one written as a comma list (`model <family>, model <family>`); `third-party`, a person other than the user; or `unknown`. The result header prints both;
- `lenses`: each lens's name and its prompt file (§ 3.3), `<name> | <file>`, and optionally `max <n>`, the top of the lens's own scale, a whole number at or above `anchor-strong-at-least` (§ 6.1). Names are letters, digits and `-`, unique, and not one of the words `all`, `overall`, `strong`, `weak` or `version`. The result names lenses `l1`, `l2` and so on in plan order. From revision 4, each lens also carries `author-edited-version yes` or `author-edited-version no`, required: `yes` when whoever wrote the lens's rubric, a person or a model, also wrote or edited the version under test. It is about the version only, not every document in the plan; who wrote the anchors is recorded by `written-by`. It is a disclosure: the result prints it, and it changes no verdict. A lens may also carry `criteria <A>,<B>,...`, the names of the criteria its rubric scores (§ 5.4, § 6);
- `readers`: each reader's name and command, and optionally `not-blind`, `cost <n>` and `reader-group <name>`, exactly as in `ab` (§ 5.1, § 5.5);
- `min-valid-reads` (optional): the read floor, a whole number, 1 or more. A rule that counts fewer valid reads from blind readers is INCONCLUSIVE (§ 6);
- `replicate-of` (optional): the freeze file of a first run of this same plan (§ 3.2);
- `reads-per-reader`: reads of the version per lens for each reader (default 3);
- `anchor-reads-per-reader`: reads of each anchor per lens for each reader (default 2 from revision 4; it was 1). Two readers then give 4 reads of each anchor per lens. The headroom check needs at least 3 valid reads of the strong anchor on a lens (§ 6). So the default run makes twice the anchor reads it did, and the anchor gate, which fails on one read on the wrong side, has twice the reads that can fail it. With one blind reader, the default gives 2 reads of the strong anchor, so headroom is not assessed: such a plan must set `anchor-reads-per-reader` to 3 or more;
- `calibration-only` (optional): `yes` makes the run read the anchors through every lens and read no version (§ 6, Calibration);
- `calibration` (optional): the freeze file of a calibration run of this plan's lenses (§ 6, Calibration). A run that reads the version and names none reports its scores as uncalibrated;
- `extends` (optional): the freeze file of a first run whose sample size this plan extends (§ 3.2);
- `anchor-strong-at-least` and `anchor-weak-at-most`: the gate's thresholds, whole numbers of any sign, both required, with the first greater than the second (§ 6);
- `rules`: each a pass condition for one lens or for the panel, `<lens> | <rule>` or `overall | <rule>`, in the clause language of § 6, and optionally `| null-share <n>/<d>`, the share of reads expected to pass each of its tests by chance, strictly between 0 and 1 and written as a fraction in no other form (§ 6.1). For example, `recruiter | PASS if score at least 7 in 5 of 6; FAIL if score at most 4 in 2 or more; otherwise INCONCLUSIVE`;
- `sidedness` (optional): `two`, `greater` or `less`, the side of the exact test against a rule's `null-share` (default `two`);
- `spend-ceiling`: the run's limit, in the plan's one spend unit (absent means no ceiling);
- `read-timeout`: seconds per live read (default 600);
- `fake-reader` (optional): the fake reader's rules (§ 5.3);
- `amends` (optional): the freeze file of the plan this one replaces (§ 3.2).

### 3.2 Freeze

`track-record panel freeze PLAN` hashes the plan and every input it names (sha256): the posting, the version, both anchors, every lens file and any amended freeze, plus the built-in prompt in each form the plan's lenses use (§ 5.4). It writes the hashes to a freeze file beside the plan and exits `0`. The rules of reader-ab.md § 3.2 hold unchanged: it refuses (exit `2`) a missing input, an existing freeze file or a run folder that already holds a reply; a run checks every hash first and exits `2`, naming the file, if any one differs, the plan and the lens files included; the run folder is the folder that holds the plan; an amendment is a new plan in a new run folder whose `amends` names the earlier freeze file, and the earlier folder is never edited. A replicate follows the rules of reader-ab.md § 3.2 for replicates: a new run folder whose `replicate-of` names a first run's freeze file, a plan byte-identical to the first apart from that line, every input (the lens files included) at the hash the first freeze recorded, and the first folder read, never written. An extension follows reader-ab.md § 3.2 for extensions, from revision 4: a new run folder whose `extends` names a first run's freeze; it may change the sample size only (`reads-per-reader`, `anchor-reads-per-reader` and the number of readers of the models that already read); every decision rule, threshold (`anchor-strong-at-least`, `anchor-weak-at-most`, each rule's bars and `null-share`), `sidedness`, `min-valid-reads`, document, lens and prompt must be as the first plan has them, and `freeze` refuses any other difference with exit `2`, naming the changed setting. Its verdicts pool the first run's reads with its own. On pooled reads, each count in a rule is read at its share of the planned reads. With P the number of pooled version reads the rule would count when every planned read is valid, and N the number the first plan's rule would count, `<k> of <m>` holds when exactly P reads are counted and at least k/m of P pass the test, and `<k> or more` holds when at least k/N of P pass it, however many are counted. So `6 of 6` is all of them, and `4 or more` of 6 planned is two thirds or more: a `<k> or more` rule does not get easier because more reads were pooled. `freeze` refuses the extension (exit `2`, naming the rule) when a count read at its share of P is not a whole number. Its result names the first freeze, says that the sample size changed after a result was seen, and prints the first run's verdict beside the pooled one. A first run can be extended once.

From revision 4, an amendment may change the read counts, never a threshold or a rule's bars. A rule's count is part of its threshold, as a share. So an amendment that changes the number of version reads a rule counts when every planned read is valid must restate each count in that rule at the same share: `6 of 6` becomes `12 of 12`, and `4 or more` of 6 becomes `8 or more` of 12. `freeze` compares the shares as exact fractions and refuses (exit `2`, naming the rule) when they differ, or when the new read count does not give a whole number. The rule text may change only in that way.

From revision 4, the freeze file records the spec revision it was frozen under, and a freeze file with no such record is treated as frozen under an earlier revision. A plan frozen under an earlier revision is refused at `run` and at `score` (exit `2`), and is never rescored under revision 4.

From revision 4, when the plan names a `calibration`, `freeze` refuses (exit `2`, naming the lens) a plan in which a lens file does not have the hash that the named calibration recorded for the lens of that name, or names a lens the calibration recorded no hash for.

### 3.3 Documents and lens files

The posting, the version and the anchors are UTF-8 text, or PDF read through the same text extraction the barred check uses. A lens file is UTF-8 text that is not blank. It is given to the reader as it is, as `LENS.txt`; the tool reads nothing into it and substitutes nothing in it. File names are free. **The lens owns its scale.** A lens may define its own scale and criteria, for example five criteria each scored 0 to 2 and summed to 0 to 10; the plan's thresholds and rules are written on that scale. The tool fixes no scale: any whole number is a valid `SCORE` (§ 5.4), 0 included.

## 4. Documents and the document check

### 4.1 What a reader sees

Each read is of one document. Within a lens, reads are numbered in the order they run: every reader's reads of the strong anchor, then of the weak anchor, then of the version. The reader sees `DOCUMENT.txt`, never the document's name or role: nothing in its folder says whether it is reading an anchor or the version. The key file, written before any read runs, maps each read to its document.

### 4.2 The document check (before any read)

The three documents are compared line by line after collapsing runs of spaces and dropping blank lines, as in reader-ab.md § 4.2. If any two of them show no changed line, the run stops before reading and exits `2`, naming the pair, because a gate between two copies of one text can tell nothing. A lens file that cannot be read, or is blank, stops the run the same way.

## 5. Readers

### 5.1 Pluggable

As in `ab`: a reader is a command the tool runs once per read; the read folder is its only input and one reply file is its output. The tool ships one reader that needs no network, the fake reader (§ 5.3). Live readers are configured by the user and are never shipped with credentials.

### 5.2 Live runs and run order

The test suite and CI never start a live reader. The `--live` rule of reader-ab.md § 5.2 holds unchanged: for a live run the tool prints the exact commands and the spend estimate, runs them only when the user types `--live`, and without it prints, starts nothing, writes no reply and exits `0`. A plan with any live reader and no `--live` runs nothing, fake reads included; a plan whose readers are all `fake` never needs `--live`.

Lenses run in plan order. Within a lens the anchors run first, strong then weak, and the version last, so that a run cut by the spend ceiling keeps its gate. The ceiling stops the run between reads once the tally of declared costs reaches it; reads already returned are kept, and the result says the run was cut.

### 5.3 The fake reader

The fake reader is a deterministic program for tests, run inside the tool, that applies to every reader whose command is the word `fake`. Its rules are `fake-reader` items, `[<lens> |] [<document> |] <rule> [| read <k>]`, where `<lens>` is a lens name or `all`, `<document>` is `strong`, `weak`, `version` or `all`, and leaving either out means every one. The rules are:

- `score <n>`: the reply's score;
- `score containing "<S>" <n>`: the score, only when the document's text contains S. This lets a test rank the anchors blind, by their text, and not by the key;
- `write "<S>" in <FIELD>`, where FIELD is any reply field;
- `omit <FIELD>`.

The score is 5 unless a score rule fires; when several fire, the last in plan order wins. `PRIOR` is `nothing` unless written. Every free-text field is `none` unless written. `read <k>` makes an item apply only to read k of its lens, numbered as in § 4.1. Each fake read costs 1 spend unit, and a `cost` on a fake reader is ignored.

### 5.4 Reply format

Each reply starts with `READ: <read id>` and carries these fields, one per line or block, in the same form as reader-ab.md § 5.4 and its build interpretations (a field starts a line as `FIELD: value`, case-sensitive, and runs to the next field; text before the first field is ignored; a field that appears twice is a failed read):

- `PRIOR`;
- `SCORE`: one integer, of any size and sign, on the scale the lens gives (§ 3.3);
- `STRENGTHS`, `DOUBTS`, `UNDERSOLD`, `OVEREXPLAINED`, `OWNED` and `FLAG-FIXES`, the free-text fields.

From revision 4, when the lens names `criteria`, the reply carries `CRITERION-<name>: <integer>` for each criterion in place of `SCORE`. The read's score is the sum of its criterion scores, computed by the tool. The tool never reads an overall number from the reply: scores in one reply are not independent evidence. A reply missing a criterion, giving one twice, or giving a value that is not an integer is a failed read. A `SCORE` field in such a reply is ignored: the read stands on its criterion fields, and the result counts the replies that carried one (§ 6.1).

The built-in `PROMPT.txt` fixes only this envelope: the `READ`, `PRIOR` and `SCORE` fields and the free-text fields. It states no scale. It tells the reader, for each free-text field, "write exactly `none` if you have nothing material"; that sentence is part of the frozen prompt, so it is covered by the prompt's hash like the rest of the text, and a field that says anything but `none` is flagged (below). From revision 4, for a lens that names `criteria`, the prompt asks for the `CRITERION-<name>` fields in place of `SCORE`; for a lens without criteria it is revision 3's prompt, byte for byte.

A reply missing `READ` is a failed read, and so is a reply, through a lens without criteria, that is missing `SCORE` or whose `SCORE` is not an integer. Failed reads are counted and reported, never guessed. A free-text field is **flagged** when it is present and its value, trimmed, is anything but exactly `none`. A missing or empty field is not flagged.

### 5.5 Blindness

As in reader-ab.md § 5.5: the prompt tells the reader that it knows nothing about the candidate, and any `PRIOR` other than `nothing` is flagged on that read. From revision 3, a reader marked `not-blind` has its reads reported separately and never counted: no rule, gate or flag count includes them. Every verdict line says how many reads it left out for that reason (§ 6.1). A reader's `reader-group`, when given, is reported with its reads, and the result counts valid reads per reader group; a reader group changes no verdict.

## 6. Scoring

Scoring reads only the replies, the key and the frozen plan; for a replicate or an extension, the first run's replies and key as well; and for a plan that names a calibration, the calibration run's. Failed reads, and reads from readers marked `not-blind`, are left out of every denominator below. A rule that needs N of N valid reads is INCONCLUSIVE when the count of valid reads is not exactly N, unless a settled completion lifts it (§ 6.1).

- **The anchor gate**, per lens. It is evaluated only when every planned anchor read of the lens is valid; otherwise it is "not evaluated". It passes when every valid read of the strong anchor scores at or above `anchor-strong-at-least` and every valid read of the weak anchor scores at or below `anchor-weak-at-most`; one read on the wrong side fails it, and the result names each such read with its score. The anchors check that a lens can tell strong from weak; a passed gate doesn't show it could see this version's difference.
- **Calibration** (revision 4). A plan with `calibration-only: yes` reads the anchors through every lens and reads no version; its key file and reads folder hold no version read. Its result gives each lens's calibration: passed when the median of the strong anchor's valid reads is at or above `anchor-strong-at-least` and the median of the weak anchor's valid reads is at or below `anchor-weak-at-most`, the gate's own thresholds, and failed otherwise. A lens may be revised only while no version has been read through it: a revised lens is a new calibration plan that `amends` the earlier one. After the first version read, the lens is frozen, and a revised lens needs a new plan. Naming a calibration is optional. In a run that reads the version and names a calibration, a lens that passed it is calibrated, and a lens that failed it is not counted (below). A run that reads the version and names no calibration reports every lens's scores as uncalibrated. An uncalibrated lens still counts in rules, and in such a run every rule's verdict line, on a lens or `overall`, ends with a tag that says so (§ 6.1).
- **Counted lenses.** A lens whose gate passed is counted, unless it failed a named calibration. A lens whose gate failed or was not evaluated, or that failed a named calibration, is not counted: every rule on it is INCONCLUSIVE with that reason, and its reads of the version are shown but not counted anywhere. One lens's gate voids that lens only.
- **Rules.** A rule's clauses are `PASS if <test> in <k> of <m>`, `PASS if <test> in <k> or more`, and the same with `FAIL`, separated by `; `, ending with `otherwise INCONCLUSIVE`. A test is `score at least <n>`, `score at most <n>`, `<FIELD> flagged` or `<FIELD> not flagged`, where FIELD is a free-text field. A rule on a lens counts that lens's valid reads of the version; an `overall` rule counts the valid reads of the version across every counted lens, and is INCONCLUSIVE when no lens is counted. `<k> of <m>` holds when exactly `<m>` reads are counted and at least `<k>` of them pass the test; `<k> or more` holds when at least `<k>` pass it, however many are counted. Clauses are tried in order, and the first that holds decides. A version cannot be required to beat a score the gate did not show the lens can give: `freeze` rejects (exit `2`, naming the plan line) any `PASS` clause `score at least <n>` where `<n>` is greater than `anchor-strong-at-least`. A `<n>` equal to or below it is accepted, as is any `FAIL` clause. Prefer `<k> of <m>` with slack to unanimity: a unanimity rule (`6 of 6`) fails on one stray read, so it is brittle. The result names rules `r1`, `r2` and so on in plan order, and shows each clause's count.
- **Headroom** (revision 4). For each counted lens, the result compares the median of the strong anchor's valid reads with the median of the version's valid reads. The check needs at least 3 valid reads of the strong anchor on the lens; with fewer, the lens's headroom is not assessed. A rule on a lens whose verdict would be PASS by a `score at least` clause is INCONCLUSIVE instead when the strong anchor's median is not above the version's median, with the reason no headroom, or when the lens's headroom is not assessed, with that reason and the count. An `overall` rule whose verdict would be PASS by a `score at least` clause is INCONCLUSIVE instead when any counted lens has no headroom or has its headroom not assessed, and the reason names those lenses. When a lens has no headroom, the result names a criterion rubric as the next step. The check does not require the rubric. The median of an even count is the mean of the two middle values, and a median that is not whole is printed with `.5`. The check applies to the verdict the rules give, a lifted one included (§ 6.1): a PASS reached by a lift through a `score at least` clause is INCONCLUSIVE when the lens has no headroom. It is not applied inside the completions, which read the rule alone, without the read floor or the gates.
- **Scores** are reported per lens for each document, and for the version per reader as well, with the lowest and highest beside the mean.
- **Flags.** For each lens and free-text field, the result reports how many valid reads of the version flagged it.
- **Read floor.** When the plan sets `min-valid-reads`, a rule that counts fewer valid reads than the floor is INCONCLUSIVE, with the reason "below the read floor".
- **Replicates.** A replicate's result gives, for each clause of each rule, the first run's and this run's counts (`k` of `n` counted reads passing the test) and the two-sided Fisher exact p-value for the difference. Known limit: each replicate is compared with the first run only.

### 6.1 Evidence beside the verdicts

Nothing in this section changes a verdict, except the lift (under Missing reads). Each line is reported beside the verdicts above, which come from the frozen rules alone (§ 8).

- **Interval.** For each clause of each rule, `n` is the number of reads the rule counts and `k` the number that pass the clause's test. The result gives the 95% Wilson score interval for `k/n`, with z = 1.959964. When `n` is 0, no interval is computed, and the line says so.
- **Against a declared share.** When a rule names a `null-share` q, each clause also gets an exact p-value from the binomial distribution with `n` trials and chance q: under `greater`, the chance of `k` or more; under `less`, of `k` or fewer; under `two`, twice the smaller of the two, and at most 1. Without a `null-share`, no p-value is printed: a single version has no natural share to test against.
- **Missing reads.** For each lens, the result counts the planned reads of the version that are missing: failed, and not run. For each rule with missing reads among the reads it would count, the rule is evaluated again under every completion of those reads, each missing read taking any score and any set of flagged fields, as if every planned read of the version were valid. The result says whether one verdict holds under every completion (settled) or which verdicts are possible (unsettled). Missing anchor reads are not completed: the gate stays "not evaluated", and a lens that is not counted adds no reads to complete. **The lift.** It changes a verdict in one case only: when the plan sets `min-valid-reads`, the rule counts at least that many valid reads, the rule is INCONCLUSIVE because of its clauses alone (not a gate, no counted lens, the floor, no headroom or headroom not assessed, or a lens that failed its calibration), and one verdict holds under every completion, that verdict replaces INCONCLUSIVE, and the result says it was lifted. Without a read floor nothing is lifted.
- **A dead run.** When no read in the run is valid, the result says so in one line. The exit status is `1`, as for any run with a failed read (§ 7).
- **The top of the scale.** For each lens, the result gives the version's lowest valid score beside the strong anchor's highest valid score, and the version's spread (highest minus lowest). When the version's lowest score is at or above the strong anchor's highest, the lens cannot rank the version above the strong anchor, and the result says so. When every valid read gives the version the same score, the result says so. When the lens names `max`, the result gives the room between the strong anchor's highest score and that maximum.
- **Not-blind reads.** Each rule's verdict line carries the number of reads it left out because their reader is marked `not-blind` (§ 5.5).
- **What the reads stand for.** Every result carries one validity line: the readers are models standing in for human screeners, that stand-in has not been checked against human ratings, and reads from one model and prompt may not be independent, so each p-value assumes independence and may be too small. Each p-value carries a short form of the same caveat on the same line.

#### Printed forms

`<rule>` is the rule's name (`r1`, `r2` and so on), `<arm>` is the lens's arm (`l1`, `l2` and so on), and `<test>` is the clause's test as written. A p-value is printed rounded half up to 4 decimal places, or as `< 0.0001` when it rounds to 0. An interval's lower end is rounded down and its upper end rounded up, to 3 decimal places. `<side>` is `two-sided`, `one-sided greater` or `one-sided less`.

- `rule <rule> evidence: <test>: <k> of <n> counted reads; 95% interval <lo> to <hi>`, one line per clause, or `... <k> of <n> counted reads; interval not computed` when `n` is 0.
- With a `null-share` q, written as the plan wrote it, the same line gains, before the interval: `; p = <p> <side> against <q> (reads may be correlated; may be too small)`.
- `missing <arm> version: <m> of <planned> planned reads (failed <f>, not run <r>)`, one line per lens.
- `rule <rule> completions (missing reads: <m>): settled: <verdict>`, or `... unsettled: <verdicts> possible`, in the order PASS, FAIL, INCONCLUSIVE, separated by `, `. A rule with no missing read among those it would count gets no completions line.
- `DEAD: 0 of <N> planned reads are valid`, where `N` counts every planned read of every lens.
- `scores <arm> version against strong anchor: lowest version score <a>, highest strong-anchor score <b>`, or `... not assessable` when either has no valid read.
- `scores <arm> version spread: <s> (highest <h>, lowest <l>)`, or `scores <arm> version spread: not assessable` with no valid read of the version.
- When `a` is at or above `b`: `scores <arm>: the version scores at or above the strong anchor; this lens cannot rank it higher`.
- When the version has two or more valid reads and its spread is 0: `scores <arm>: every read gives the version the same score`.
- When the lens names `max`: `scores <arm> room above the strong anchor: <max minus b> (scale maximum <max>)`.
- Every rule verdict line carries ` [not blind: <b> reads left out]`. From revision 4, in a run that reads the version and names no calibration, ` [uncalibrated]` follows it and ends the line.
- `rule <rule> reason: below the read floor (<v> counted reads, floor <f>)`.
- After a lift, the verdict line gives the lifted verdict, and the reason line reads `rule <rule> reason: lifted from INCONCLUSIVE: settled under every completion of <m> missing reads; read floor <f> met`.
- In a replicate: `replicate of: <first freeze sha256>`, and per clause `rule <rule> replicate: <test>: first run <k1> of <n1>, this run <k2> of <n2>; Fisher exact p = <p> two-sided`.
- `reader-group <name>: <v> valid reads`, one line per reader group named in the plan, counting its valid reads across every lens.
- From revision 4:
  - in the header: `anchor strong: written by <who>` and `anchor weak: written by <who>`, each followed by `; note: <text>` when the anchor has a note, and, per lens, `<arm> author edited the version: <yes|no>`;
  - `headroom <arm>: strong anchor median <a>, version median <b>`, then `headroom <arm>: none; next step: a criterion rubric` when `a` is not above `b`;
  - `headroom <arm>: not assessed (<v> valid strong-anchor reads, at least 3 needed)`, in place of those lines when the lens has fewer than 3;
  - on a rule on a lens: `rule <rule> reason: no headroom (strong anchor median <a>, version median <b>)`, or `rule <rule> reason: headroom not assessed (<v> valid strong-anchor reads, at least 3 needed)`;
  - on an `overall` rule: `rule <rule> reason: no headroom on <arms>; headroom not assessed on <arms>`, where `<arms>` lists those lenses in plan order, separated by `, `, and either part is left out, with its `; `, when it names no lens;
  - per lens that names `criteria`: `criteria <arm>: <c> replies carried a SCORE field, not read`;
  - in a calibration run, per lens: `calibration <arm>: passed (strong median <a>, weak median <w>)` or `calibration <arm>: failed (strong median <a>, weak median <w>)`, and the line `calibration only: no version read`;
  - in a run that names a calibration: `calibration: <the calibration's freeze sha256>`, and, on a rule on a lens that failed it, `rule <rule> reason: <arm> failed its calibration`;
  - in a run that reads the version and names no calibration: `calibration: none; scores are uncalibrated`;
  - in an extension: `extends: <first freeze sha256>; the sample size changed after a result was seen`, and per rule `rule <rule> extension: first run <verdict>, pooled <verdict>`.
- `validity: the readers are models standing in for human screeners, and that stand-in has not been checked against human ratings. Reads from one model and prompt may not be independent, so each p-value assumes independence and may be too small.`

## 7. Output and exit status

`track-record panel score` writes a result file containing:

- the plan and freeze hashes, any amendment's, the prompt hash, and each lens's name, file and hash;
- the version, the anchors and the thresholds;
- the key;
- one row per read: reader, document, score, flagged fields and flags;
- per lens: its read counts, its anchor gate with the scores or the reads that failed it, whether it is counted, its scores and its flag counts;
- the counted lenses;
- each rule, with its clause counts, its verdict and any reason;
- the spend tally, failed reads and any cut;
- the evidence lines of § 6.1: each clause's interval and any p-value, the missing reads per lens and each rule's completions, the score lines per lens, any `DEAD` line, and the validity line;
- any read-floor or lift reason, the counts per reader group, and, in a replicate, the comparison with the first run;
- from revision 4: who wrote each anchor and each lens's author-edited disclosure in the header, the calibration line, each lens's headroom lines, the count of unread `SCORE` fields per lens that names criteria, and, in an extension, the first run's verdicts beside the pooled ones.

Every run writes a new result; an earlier result is never overwritten.

Exit status, as in `ab`:

- `0`: the run completed and was scored, whatever the verdicts, or it was a print without `--live`.
- `1`: the run completed, but at least one read failed or the run was cut.
- `2`: the run could not run: a hash mismatch, a failed document check, a missing input, a freeze over an existing freeze or run, a plan error, or a run that stopped early.

When causes combine, the higher code wins.

## 8. Rules that hold in every run

- No read before a freeze, and no plan or lens edit after one.
- Every lens reads both anchors in every run, before it reads the version.
- The document check runs before any read.
- A reader never learns which document it is reading.
- Verdicts come from the frozen rules only. The tool has no option to change a rule, a threshold or a lens at scoring time.
- A lens is revised only before any version is read through it (§ 6, Calibration). An extension changes the sample size only, and reads each count at its share of the pooled planned reads; an amendment never changes a threshold, and restates a count only at the same share.
- The evidence of § 6.1 sits beside the verdicts and never changes one, except the lift, which only a plan with a read floor allows.
- Reads from a reader marked `not-blind` are never counted in a rule, a gate or a flag count.
- A reader's suggested rewrite is reported as text and applied to nothing.

## 9. Decisions

Decisions 1 to 10 were settled as written when the owner signed revision 1 on 2026-11-05; each "Default" below is the settled choice. Decisions 11 to 13 were settled on 2026-11-05 for revision 2.

1. **Command name.** Default: `track-record panel`, with `freeze`, `run` and `score`, as `ab` has.
2. **How a lens is defined.** Default: a plain-text prompt file per lens, named in the plan, its sha256 frozen with the plan, handed to the reader unchanged as `LENS.txt` beside the built-in `PROMPT.txt`. Alternative considered: lens text written inline in the plan. The file keeps a lens reusable across plans and keeps the plan short.
3. **The anchor thresholds.** Default: two required plan fields, `anchor-strong-at-least` and `anchor-weak-at-most`, whole numbers with the first greater than the second. Every valid anchor read must land on its side; the mean is not used, because a mean can hide one read that got an anchor backwards.
4. **One failed anchor voids what.** Default: that lens only. The other lenses keep their own gates and verdicts; an overall rule counts only counted lenses.
5. **How a pass condition is written.** Default: per-lens and overall rules in `ab`'s clause language, with `PASS` and `FAIL` in place of `SUPPORTED` and `REFUTED`, over scores and flagged fields (§ 6). Alternative considered: keeping `SUPPORTED` and `REFUTED`; `PASS` and `FAIL` were chosen because a single version has a pass condition, not a hypothesis about a difference.
6. **Anchor read counts.** Default: `anchor-reads-per-reader` is its own field, default 1, so that anchors cost one read per reader per lens while the version keeps `reads-per-reader` (default 3). (Superseded in revision 4 by decision 23, which makes the default 2.)
7. **Read order within a lens.** Default: strong anchor, weak anchor, then the version, each reader in turn, so that a cut by the spend ceiling leaves the gate evaluable.
8. **What "flagged" means.** Default: a free-text field is flagged when it says anything but exactly `none`; a missing or empty field is not flagged. No pattern matching over fields in draft 1 (the `mechanisms` of `ab` could be added later as a rule test).
9. **Reserved lens names.** Default: `all`, `overall`, `strong`, `weak` and `version` may not name a lens, because the plan's `rules` and `fake-reader` items use them.
10. **Not-blind readers.** Default: reported as in `ab`, flagged on each read and counted separately on the version; the gate does not treat them apart. No rule can leave them out of `overall` in draft 1 (§ 5.5).
11. **Evidence.** Each clause count gets a Wilson interval. A rule may name a `null-share` at freeze, and then each clause gets an exact p-value against it; without one, no p-value is printed.
12. **Missing reads and the top of the scale.** The completions are reported only; they lift no INCONCLUSIVE (superseded in revision 3 by decision 16, the lift). A dead run keeps exit `1` and gains the `DEAD` line. The score lines report a version at or above the strong anchor, a version with no spread, and, when a lens names its maximum, the room above the strong anchor.
13. **Not-blind reads** still count in revision 2, and every verdict line says how many there are.

Proposed for revision 3, settled when the owner signs it:

14. **Replicates.** A replicate is a new run folder that names the first run's freeze; repeat reads inside one folder are not offered.
15. **Not-blind readers.** From revision 3 their reads are never counted, which changes the verdicts of plans that have one. This replaces decision 10's "no rule can leave them out".
16. **The lift.** A settled completion lifts an INCONCLUSIVE only when the plan sets a read floor and the rule meets it.

Proposed for revision 4, settled when the owner signs it:

17. **Headroom, not reachability.** The anchor gate already keeps the strong anchor above every pass bar. The headroom check asks a different question: does the instrument have room above the version under test? It compares the strong anchor's scores with the version's over several reads, at least 3 of the strong anchor, and it acts: a higher-score PASS with no headroom, or with too few strong-anchor reads to assess it, is INCONCLUSIVE, and the result points to a criterion rubric. An `overall` rule needs headroom on every lens it counts.
18. **Criterion scores are summed by the tool**, never read as an overall number from the reply. A `SCORE` field beside them is ignored and counted: failing the read would throw away a valid set of criterion scores for a habit of the reader. Only a lens with criteria gets a changed prompt; a lens without them gets revision 3's, byte for byte.
19. **Who wrote each anchor** is a required fixed set (`user`, `model`, `third-party`, `unknown`), naming every model family that wrote or edited any of it when it is `model`, and an optional note, last on its line.
20. **Calibration** is an anchors-only run before any version is read, optional in revision 4, because requiring it would refuse every plan written so far. It passes on the gate's own thresholds: a second pair of bars would be a second thing to tune after seeing reads. A lens may be revised only while no version has been read; after that it is frozen and a revised lens is a new plan. No calibrated score is reported unless the calibration passed. A lens with no calibration still counts, its scores labelled uncalibrated; a lens that failed the named calibration is not counted.
21. **The author-edited disclosure** is per lens, required, about the version only, written into the freeze file and printed beside each lens in the result header. It changes no verdict.
22. **Sample size only, never the threshold.** As reader-ab.md decision 24: the sample size is reads per reader, readers of the same models and replicates; everything else is not, and a change to it is refused at freeze. A rule's count is part of its threshold, as a share, so an amendment that changes the read count restates the count at the same share, and an extension reads each count at its share of the pooled planned reads, so that a `<k> or more` rule does not get easier as reads pool. A plan frozen under an earlier revision is never rescored under this one.
23. **Two anchor reads per reader.** `anchor-reads-per-reader` defaults to 2, so that the headroom check has its several reads: two readers give 4 reads of each anchor per lens, which meets the minimum of 3. The default run makes twice the anchor reads it did, and the anchor gate, which fails on one read on the wrong side, has twice the reads that can fail it. A default of 3 was considered and set aside: a lens that misreads 5 percent of anchor reads passes the gate about 66 percent of the time with 8 anchor reads (0.95 to the 8th), and about 54 percent with 12 (0.95 to the 12th), too many false INCONCLUSIVE lenses for what the headroom check needs. The gate rule itself does not change. With one blind reader the default gives 2 strong-anchor reads, headroom is not assessed, and the plan must ask for more.

## 10. Acceptance tests (known answers)

Every test uses the fake reader, except those that name a local stub script, as reader-ab.md's build interpretations read "live" for 10.13 and 10.35 to 10.37. The fixtures are invented: the version and posting are `ab`'s (`base.txt`, an invented résumé at invented companies, and its posting); a strong anchor, a résumé for a second invented engineer that meets the posting plainly with numbers and named systems; a weak anchor, a résumé of adjectives and vague duties; and two lens files, a recruiter and a hiring manager.

Unless a test says otherwise, the plan has two lenses (`recruiter`, `manager`), two fake readers with 3 version reads and 2 anchor reads each, and thresholds 7 and 4. A lens then has 14 reads: 1 to 4 on the strong anchor, 5 to 8 on the weak anchor, 9 to 14 on the version. From revision 4, every anchor carries `written-by user`, every lens carries `author-edited-version no`, and the plan names no calibration, so every rule verdict line ends with ` [uncalibrated]`. "The control lenses" are fake rules that score the strong anchor 9 (or 8), the weak anchor 2 (or 3) and the version 7 through both lenses. Each test below maps to a named test in `tests/test_panel.py`.

- 10.1: The control lenses pass their gates, are counted, and the rule `PASS if score at least 7 in 6 of 6; FAIL if score at most 4 in 2 or more` on the recruiter is PASS. Exit 0. (`test_10_1_a_lens_that_ranks_the_anchors_is_counted_and_its_rule_passes`)
- 10.2: The manager lens scores every document 5. Its gate fails, naming its eight anchor reads; its reads of the version are reported INCONCLUSIVE and not counted. The recruiter lens in the same run is counted and its rule is PASS. (`test_10_2_a_flat_lens_is_inconclusive_and_the_control_lens_is_counted`)
- 10.3: A lens that scores the strong anchor 2 and the weak anchor 9 fails its gate, naming every anchor read. (`test_10_3_a_lens_that_ranks_the_anchors_backwards_fails_the_gate`)
- 10.4: One anchor read made to fail (`manager | omit SCORE | read 1`) leaves the manager gate "not evaluated" and the lens not counted; the recruiter is unaffected. Exit 1. (`test_10_4_a_failed_anchor_read_leaves_the_gate_not_evaluated`)
- 10.5: With both lenses counted, `overall | PASS if score at least 7 in 12 of 12` is PASS. With the manager voided, the same rule counts 6 of 6 and is INCONCLUSIVE, while `6 or more` is PASS. (`test_10_5_overall_rules_count_only_counted_lenses`)
- 10.6: With no lens counted, an overall rule is INCONCLUSIVE with the reason "no lens is counted". (`test_10_6_no_counted_lens_makes_overall_rules_inconclusive`)
- 10.7: `write "too long" in DOUBTS` on 4 of the recruiter's 6 version reads makes `FAIL if DOUBTS flagged in 3 or more` FAIL; a field written `none` is not flagged. (`test_10_7_a_flagged_field_rule_counts_fields_that_say_more_than_none`)
- 10.8: A read folder holds exactly `DOCUMENT.txt`, `LENS.txt`, `POSTING.txt` and `PROMPT.txt` (and the reply); `DOCUMENT.txt` is the anchor or version the key names, and the key has 28 rows in run order. (`test_10_8_a_read_folder_holds_the_document_posting_lens_and_prompt`)
- 10.9: The freeze holds one hash per input, lens files included, and the prompt's; a lens file edited after the freeze makes the run exit 2, naming it, with nothing written. (`test_10_9_freeze_hashes_every_input_and_a_changed_lens_stops_the_run`)
- 10.10: Two anchors that are the same file, or a version that differs from an anchor only in spaces and blank lines, stop the run before any read, exit 2, naming the pair. (`test_10_10_documents_that_do_not_differ_stop_the_run_before_reading`)
- 10.11: With a live reader configured and `--live` absent, the tool prints the commands and the spend estimate, never executes the stub, writes no reply and exits 0. (`test_10_11_live_reader_without_live_flag_only_prints`)
- 10.12: A spend ceiling of 10 cuts the run after the recruiter's anchors and two version reads: its gate is evaluated, its rule INCONCLUSIVE (2 valid reads), the manager's gate is not evaluated, and the result says the run was cut. Exit 1. (`test_10_12_the_spend_ceiling_cuts_between_reads_after_the_anchors`)
- 10.13: Every plan error is found by `freeze`, which names the plan line and writes no freeze file: thresholds that are not whole numbers or not in order, a third anchor, a reserved or repeated lens name, a rule on an unknown lens, a clause in another language, `k of m` with k above m, a field a rule cannot test, a fake rule with a field it cannot name, a read outside the lens's reads, and fake rules with no fake reader. (`test_10_13_every_plan_error_is_found_by_freeze_with_its_line`)
- 10.14: Scoring twice writes two result files, and the first is unchanged. (`test_10_14_scoring_twice_keeps_the_first_result`)
- 10.15: `score containing "<S>" <n>` scores by the document's text, so a fake rule can rank the anchors without the key; a text in no document leaves the score at 5. (`test_10_15_the_fake_reader_can_score_by_the_document_text`)
- 10.16: A reply's `READ` value is not checked; a missing or non-integer `SCORE` is a failed read; a free-text field is flagged unless it is exactly `none`, absent or empty. (`test_10_16_a_good_reply`, `test_10_16_the_read_value_is_not_checked`, `test_10_16_a_missing_or_non_integer_score_is_a_failed_read`, `test_10_16_a_field_is_flagged_unless_it_is_none_or_absent`)
- 10.17: A stub that lists its working folder sees exactly the four files, and the sha256 of `LENS.txt` equals the lens file's in the freeze; a stub that exits nonzero gives a failed read on each of its reads, reported with the status, so the gate is not evaluated. (`test_10_17_a_live_stub_sees_four_files_and_the_frozen_lens`, `test_10_17_a_stub_that_exits_nonzero_is_a_failed_read`)
- 10.18: With one reader, `reads-per-reader: 2` and `anchor-reads-per-reader: 2`, a lens has 6 reads in the order strong, strong, weak, weak, version, version. (`test_10_18_read_counts_follow_the_plan`)
- 10.19: An amendment is frozen and scored; its result names both freezes, and the first run folder stays byte-identical. (`test_10_19_an_amendment_names_both_freezes`)
- 10.20: `-h` and `--help` at `panel` and at each subcommand print fixed text and exit 0; a missing or unknown subcommand, a missing PLAN or an unknown option exits 2 with one line. (`test_10_20_help_at_panel_and_at_each_subcommand`, `test_10_20_usage_errors_exit_2_with_one_line_and_no_output`)
- 10.21: A reader marked `not-blind` has its reads flagged and its version reads reported separately, and from revision 3 never counted (§ 5.5). (`test_10_21_not_blind_reads_are_flagged_and_counted_separately`)
- 10.22: When two clauses hold, the first in the rule decides. (`test_10_22_the_first_clause_that_holds_decides`)
- 10.23: The fake reader starts no program. (`test_10_23_the_fake_reader_starts_no_program`)
- 10.24: A second `run` in a folder that holds a run is refused, and `run` and `score` without a freeze exit 2. (`test_10_24_a_second_run_is_refused_and_a_run_needs_a_freeze`)
- 10.25: The example plan below is read as written. (`test_10_25_the_example_of_the_spec_is_read_as_written`)
- 10.26: A lens whose file defines a 0 to 10 scale is gated and scored on it, and a score of 0 is accepted; the built-in prompt states no scale. (`test_the_lens_owns_its_scale`, `test_the_built_in_prompt_fixes_no_scale`)
- 10.27: `freeze` refuses a `PASS` clause `score at least <n>` with `<n>` above `anchor-strong-at-least`, naming the plan line; equal and below are accepted. (`test_a_pass_bar_above_the_strong_threshold_is_refused_by_freeze`)
- 10.28: The frozen prompt holds the sentence "write exactly `none` if you have nothing material" once per free-text field. (`test_the_frozen_prompt_tells_each_free_text_field_to_write_none`)

Tests 10.29 to 10.38 are new in revision 2. They use the defaults above and the control lenses unless they say otherwise.

- 10.29: 10.1's rule on the recruiter gives `rule r1 evidence: score at least 7: 6 of 6 counted reads; 95% interval 0.609 to 1.000` and `rule r1 evidence: score at most 4: 0 of 6 counted reads; 95% interval 0.000 to 0.391`, no p-value, and the verdict line `rule r1 verdict: PASS [not blind: 0 reads left out] [uncalibrated]`.
- 10.30: The same rule with `| null-share 1/2` prints `; p = 0.0313 two-sided against 1/2 (reads may be correlated; may be too small)` on both clause lines. With `| null-share 3/4` the first clause prints `p = 0.3560 two-sided against 3/4` and the second `p = 0.0005 two-sided against 3/4`. With `sidedness: greater` and `null-share 1/2`, the first clause prints `p = 0.0156 one-sided greater against 1/2`. The verdict is PASS in every case.
- 10.31: With the control lenses scoring the strong anchor 9 through both lenses (10.32 assumes the same), each lens has `scores <arm> version against strong anchor: lowest version score 7, highest strong-anchor score 9`, `scores <arm> version spread: 0 (highest 7, lowest 7)` and `scores <arm>: every read gives the version the same score`, and no "at or above the strong anchor" line. With `version | score 9` in place of 7, each lens also has `scores <arm>: the version scores at or above the strong anchor; this lens cannot rank it higher`.
- 10.32: `recruiter | recruiter.lens.txt | max 10` gives `scores l1 room above the strong anchor: 1 (scale maximum 10)`, and the manager lens has no such line. `max 6` (below `anchor-strong-at-least`, 7) is refused by `freeze`, naming the plan line.
- 10.33: `recruiter | version | omit SCORE | read 9` leaves the recruiter 5 valid reads of the version, so 10.1's rule is INCONCLUSIVE. The result has `missing l1 version: 1 of 6 planned reads (failed 1, not run 0)`, `missing l2 version: 0 of 6 planned reads (failed 0, not run 0)` and `rule r1 completions (missing reads: 1): unsettled: PASS, INCONCLUSIVE possible`. Exit 1.
- 10.34: `omit SCORE` on every read makes every read fail: `DEAD: 0 of 28 planned reads are valid`, both gates "not evaluated", every rule INCONCLUSIVE, exit 1.
- 10.35: With reader-2 marked `not-blind`, the recruiter rule's verdict line ends ` [not blind: 3 reads left out] [uncalibrated]`, and `overall | PASS if score at least 7 in 12 of 12` ends ` [not blind: 6 reads left out] [uncalibrated]`.
- 10.36: Every result has exactly one validity line, with the text in § 6.1, including those of 10.2 and 10.34.
- 10.37: `freeze` refuses each of `null-share 0/4`, `null-share 4/4`, `null-share 0.5`, `max x`, `max 7.5` and `sidedness: both`, naming the plan line, and writes no freeze file.
- 10.38: Revision 2 changes no prompt: the built-in prompt's sha256 equals the one the previous release recorded, so under revision 2 a plan frozen before it without the new fields still ran. From revision 4 such a plan is refused at run and at score (10.62).

Tests 10.39 to 10.44 are new in revision 3.

- 10.39: With reader-2 marked `not-blind`, the recruiter counts 3 version reads, so 10.1's rule (`6 of 6`) is INCONCLUSIVE (it was PASS under revision 2), and its verdict line ends ` [not blind: 3 reads left out] [uncalibrated]`. The gates count reader-1's anchor reads only, and pass.
- 10.40: 10.33's plan (5 valid recruiter reads of the version) with `min-valid-reads: 6`: the rule's reason is `below the read floor (5 counted reads, floor 6)`.
- 10.41: The rule `recruiter | PASS if score at least 7 in 5 of 6; otherwise INCONCLUSIVE` with `recruiter | version | omit SCORE | read 9`: five counted reads, all 7, so the rule gives INCONCLUSIVE, and every completion gives PASS. Without a read floor it stays INCONCLUSIVE, with `completions (missing reads: 1): settled: PASS`. With `min-valid-reads: 5` the verdict is PASS, with the reason `lifted from INCONCLUSIVE: settled under every completion of 1 missing reads; read floor 5 met`.
- 10.42: 10.41's plan with `min-valid-reads: 5` and the recruiter's gate failed (as in 10.3): the rule stays INCONCLUSIVE with the gate's reason; nothing is lifted.
- 10.43: A replicate of 10.1 gives `replicate of: <the first freeze's sha256>` and `rule r1 replicate: score at least 7: first run 6 of 6, this run 6 of 6; Fisher exact p = 1.0000 two-sided`, and the first run folder stays byte-identical. A replicate whose lens file changed since the first freeze is refused by `freeze`, naming the file.
- 10.44: Readers `reader-1 | fake | reader-group f1` and `reader-2 | fake | reader-group f2`: the result has `reader-group f1: 14 valid reads` and `reader-group f2: 14 valid reads`, and every verdict is as in 10.1.

Tests 10.45 to 10.64 are new in revision 4. They use the defaults above and the control lenses unless they say otherwise.

- 10.45: The control lenses with the version scored 6, and the rule `recruiter | PASS if score at least 6 in 6 of 6; otherwise INCONCLUSIVE`: `headroom l1: strong anchor median 9, version median 6`, and the verdict line `rule r1 verdict: PASS [not blind: 0 reads left out] [uncalibrated]`. (`test_10_45_headroom_line_with_room`)
- 10.46: The control lenses with the version scored 9, and 10.1's rule: all 6 recruiter reads of the version pass `score at least 7`, but the result has `headroom l1: strong anchor median 9, version median 9`, `headroom l1: none; next step: a criterion rubric`, `rule r1 reason: no headroom (strong anchor median 9, version median 9)` and `rule r1 verdict: INCONCLUSIVE [not blind: 0 reads left out] [uncalibrated]`. (`test_10_46_no_headroom_makes_a_higher_score_pass_inconclusive`)
- 10.47: 10.46's scores with the rule `recruiter | FAIL if DOUBTS flagged in 3 or more; PASS if score at least 7 in 6 of 6; otherwise INCONCLUSIVE` and `recruiter | version | write "too long" in DOUBTS`: the verdict is FAIL, with no headroom reason, and the headroom lines are as in 10.46. (`test_10_47_headroom_leaves_a_fail_alone`)
- 10.48: With `anchor-reads-per-reader: 1`, each lens has 2 valid strong-anchor reads: `headroom l1: not assessed (2 valid strong-anchor reads, at least 3 needed)`, and 10.1's rule is INCONCLUSIVE with `rule r1 reason: headroom not assessed (2 valid strong-anchor reads, at least 3 needed)`. With the default, 2, each lens has 4, and 10.1's rule is PASS. With one reader and the default, the recruiter has 2 and its headroom is not assessed; with one reader and `anchor-reads-per-reader: 3` it has 3, and the result has `headroom l1: strong anchor median 9, version median 7`. (`test_10_48_too_few_strong_anchor_reads_leave_headroom_not_assessed`)
- 10.49: With `manager | version | score 9` after the control rules, `overall | PASS if score at least 7 in 12 of 12; otherwise INCONCLUSIVE` counts 12 reads that pass the test, and is INCONCLUSIVE with `rule r1 reason: no headroom on l2`. With the control lenses and `anchor-reads-per-reader: 1` instead, it is INCONCLUSIVE with `rule r1 reason: headroom not assessed on l1, l2`. (`test_10_49_an_overall_rule_needs_headroom_on_every_counted_lens`)
- 10.50: An anchor without `written-by` is refused at freeze, exit 2, naming the plan line; `written-by model` without a family likewise. `strong | anchor-strong.txt | written-by model fam-a, model fam-b | note edited from a template` freezes, and the header prints `anchor strong: written by model fam-a, model fam-b; note: edited from a template`. (`test_10_50_written_by_is_required`)
- 10.51: The lens `recruiter | recruiter.lens.txt | author-edited-version no | criteria a,b,c` with `recruiter | write "2" in CRITERION-a`, `recruiter | write "1" in CRITERION-b` and `recruiter | write "2" in CRITERION-c`: every recruiter read scores 5, the sum, whatever its `SCORE` field says, and the result has `criteria l1: 14 replies carried a SCORE field, not read`. With `recruiter | omit SCORE` added, the scores are the same and the line reads `criteria l1: 0 replies carried a SCORE field, not read`. `recruiter | omit CRITERION-b | read 9` makes read `l1/9` a failed read, and so does `recruiter | write "two" in CRITERION-a | read 9`. The manager lens has no `criteria` line. (`test_10_51_criteria_are_summed_by_the_tool`)
- 10.52: For a lens without criteria, the built-in prompt's sha256 equals the one the previous release recorded, so 10.1's plan freezes the same prompt hash as under revision 3. For 10.51's recruiter lens, the prompt asks for `CRITERION-a`, `CRITERION-b` and `CRITERION-c` and does not ask for `SCORE`, and the freeze holds that form's hash beside the other's. (`test_10_52_the_prompt_changes_only_for_a_lens_with_criteria`)
- 10.53: `calibration-only: yes` writes no version read: its reads folder and key hold 16 anchor reads (8 per lens) and nothing else, a fake rule on `version` writes nothing, and the result has `calibration only: no version read`. (`test_10_53_a_calibration_run_reads_no_version`)
- 10.54: A calibration run with 10.2's flat manager lens gives `calibration l1: passed (strong median 9, weak median 2)` and `calibration l2: failed (strong median 5, weak median 5)`. (`test_10_54_a_flat_lens_fails_calibration`)
- 10.55: A calibration plan amended with a revised manager lens before any version read freezes, and both lenses pass. A run that names it prints `calibration: <its freeze's sha256>`, and 10.1's verdict line is `rule r1 verdict: PASS [not blind: 0 reads left out]`, with no uncalibrated tag. (`test_10_55_revise_before_any_version_read`)
- 10.56: A run that names 10.54's calibration, with a second rule on the manager: the manager is not counted, its rule is INCONCLUSIVE with `rule r2 reason: l2 failed its calibration`, and the recruiter is counted. A plan whose manager lens file differs from the one 10.54's calibration recorded is refused by `freeze`, exit 2, naming the lens. (`test_10_56_a_failed_calibration_voids_its_lens`)
- 10.57: A run that names no calibration prints `calibration: none; scores are uncalibrated`, and every rule verdict line, `overall` rules included, ends with ` [uncalibrated]`, as in 10.29. (`test_10_57_without_a_calibration_scores_are_uncalibrated`)
- 10.58: A lens without `author-edited-version` is refused at freeze, naming the plan line. With `author-edited-version yes` on the recruiter, the header prints `l1 author edited the version: yes`, and every verdict is as with `no`. (`test_10_58_the_author_edited_disclosure`)
- 10.59: An extension of 10.1's plan that changes only `reads-per-reader`, to 6, freezes and pools the first run's reads: the recruiter has 6 + 12 = 18 planned version reads, 10.1's rule is read as `18 of 18` for PASS and `6 or more` for FAIL (two sixths of 18), and with every pooled read scoring 7 the result has `rule r1 extension: first run PASS, pooled PASS`. With `reads-per-reader: 4` instead (6 + 8 = 14), `freeze` refuses it, naming the rule, because two sixths of 14 is not a whole number. An extension that changes `anchor-strong-at-least`, a rule's bar or a lens file is refused, exit 2, naming the setting. (`test_10_59_an_extension_changes_the_sample_size_only`)
- 10.60: An amendment that changes a rule's bar or a threshold is refused, exit 2, naming the setting. An amendment of 10.1's plan with `reads-per-reader: 6` freezes when 10.1's rule reads `PASS if score at least 7 in 12 of 12; FAIL if score at most 4 in 4 or more`, and is refused, naming the rule, when it keeps `6 of 6`. With `reads-per-reader: 4`, 8 counted reads, a rule written `5 of 6` is refused, because five sixths of 8 is not a whole number. (`test_10_60_an_amendment_restates_a_count_at_the_same_share`)
- 10.61: Every earlier acceptance test, on the default plan above with the two required fields added, gives the result stated there: revision 3's result, plus the headroom lines, the line `calibration: none; scores are uncalibrated` and the ` [uncalibrated]` tag, and with the counts restated for 2 anchor reads per reader (10.2, 10.8, 10.12, 10.33, 10.34, 10.41 and 10.44). 10.18's plan, and the plans of 10.35 and 10.39 with their one blind reader, have 2 strong-anchor reads per lens, so their headroom is not assessed; none of those tests states a PASS. (`test_10_61_earlier_answers_hold`)
- 10.62: The freeze file of 10.1's plan records revision 4. A freeze file that records revision 3, and one that records no revision, are each refused by `run` and by `score`, exit 2, and nothing is read or scored. (`test_10_62_a_plan_frozen_under_an_earlier_revision_is_refused`)
- 10.63: The control lenses with the strong anchor scored 7, then `recruiter | strong | score 8 | read 3` and `recruiter | strong | score 8 | read 4`: the recruiter's strong-anchor reads are 7, 7, 8 and 8, so `headroom l1: strong anchor median 7.5, version median 7`, and 10.1's rule is PASS. Without the two `read` items, the reads are 7, 7, 7 and 7: `headroom l1: none; next step: a criterion rubric`, and 10.1's rule is INCONCLUSIVE with `rule r1 reason: no headroom (strong anchor median 7, version median 7)`. (`test_10_63_an_even_median_is_the_mean_of_the_two_middle_values`)
- 10.64: 10.41's plan with `min-valid-reads: 5` and the version scored 9: the completions give `rule r1 completions (missing reads: 1): settled: PASS`, the lift gives PASS, and headroom then makes the verdict INCONCLUSIVE with `rule r1 reason: no headroom (strong anchor median 9, version median 9)`. (`test_10_64_headroom_applies_to_a_lifted_verdict`)

## Build notes (draft 1)

### The plan file

This example is invented:

```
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
  reader-2 | /path/to/my-reader.sh --model small | cost 3
reads-per-reader: 3
anchor-reads-per-reader: 2
anchor-strong-at-least: 7
anchor-weak-at-most: 4
rules:
  recruiter | PASS if score at least 7 in 5 of 6; FAIL if score at most 4 in 2 or more; otherwise INCONCLUSIVE
  hiring-manager | FAIL if DOUBTS flagged in 3 or more; PASS if score at least 7 in 5 of 6; otherwise INCONCLUSIVE
  overall | PASS if score at least 7 in 10 or more; otherwise INCONCLUSIVE
spend-ceiling: 56
fake-reader:
  strong | score 9
  weak | score 2
  version | score 7
  hiring-manager | version | write "no numbers" in DOUBTS | read 9
```

- **Readers, scalars and paths** follow reader-ab.md's build interpretations: `cost`, `spend-ceiling` and `read-timeout` are whole numbers, 0 or more; `reads-per-reader` and `anchor-reads-per-reader` are 1 or more; a live command is split by POSIX shell-word rules and its program is an absolute path or a name on `PATH`; file paths are relative to the plan's folder.
- **Rules** always start with their lens or `overall`, even with one lens.
- **Where errors are found.** Every plan error is found by `freeze`, which names the plan line number where there is one and writes no freeze file. `run` re-checks the hashes, compares the built-in prompt's sha256 with the frozen one, and runs the document check, before any read.
- **One run to a folder, the run log, the key's hash, errors on files in the run folder, a stopped run, an interrupt and escaped output** all follow reader-ab.md's build interpretations and other rulings, unchanged. The key file has three tab-separated fields: the read id, the reader and the document.

### Live readers

As in reader-ab.md's build interpretations, with the read folder holding exactly `DOCUMENT.txt`, `LENS.txt`, `POSTING.txt` and `PROMPT.txt` when the command starts. Read k of a lens is at `reads/<arm>/<k>/`, where `<arm>` is `l1`, `l2` and so on. Results name a read as `<arm>/<k>`, for example `l2/5`. The prompt is built into the tool and fixed per tool version; it is not the `ab` prompt, and its sha256 goes into the freeze file and the result.

### Known limits

- The known limits of `ab`'s live readers hold here: a reader's standard output and standard error are held in memory with no size limit, and a timeout stops the reader's own process only.
- A lens is handed to the reader as text. Whether the reader takes the role is up to the reader; the gate measures only whether it ranked the anchors.
- Two anchors fix two points on a scale. A lens that ranks them correctly can still be wrong about the version; the gate rules out a lens that cannot see, not one that sees badly. More anchors, or anchors closer to the version, are a change for a later revision.
- Set the strong threshold at or above the score the version must reach.
- The ceiling stops reads once the tally reaches it, so one costly read can overshoot it, the same as in `ab`.
<!-- signed spec ends -->

## Build interpretations of revision 4 (maintainer, 2026-11-18)

Revision 4.1 completes signed revision 4 and does not edit it. It restates revision 3.1's thirteen readings, each as unchanged or as amended with a clause that says why, and reads these further points, which the signed text leaves open:

1. **A rule's name in its lines.** Amended: revision 4's new rule lines keep the label too. The printed forms write `rule <rule>`. Every rule line keeps the label the tool printed before revision 2: the rule's name and its lens's arm, or `overall`, as in `rule r1 (l1) verdict: PASS [not blind: 0 reads left out] [uncalibrated]` and `rule r2 (overall) evidence: …`. So the known answers of § 10 are read with the label put in, as `rule r1 (l1) reason: no headroom (strong anchor median 9, version median 9)`, `rule r1 (overall) reason: no headroom on l2` and `rule r2 (l2) reason: l2 failed its calibration`, and the pooled and extension lines are `rule r1 (l1) at the pooled reads: …` and `rule r1 (l1) extension: …`. The replicate lines keep the label too, as in `rule r1 (l1) replicate: …`.
2. **Room with no strong-anchor read.** Unchanged. A lens that names `max` but has no valid read of the strong anchor prints `scores <arm> room above the strong anchor: not assessable (scale maximum <max>)`.
3. **No p when nothing is counted.** Unchanged. A clause whose rule names a `null-share` but counts no read prints no p-value: its line is `… 0 of 0 counted reads; interval not computed`, as it is without a `null-share`.
4. **The completions.** Amended: headroom is not applied inside them. One missing read has one score, and that score decides every score clause of the rule at once. So the completions try whole reads: every score that falls on a different side of some threshold in the rule, combined with every set of the flag fields the rule tests. A completion fills in blind readers' missing reads only, and counts every planned version read of blind readers in the counted lenses as valid. A rule that headroom makes INCONCLUSIVE still prints `settled: PASS` when every completion passes (10.64).
5. **The score lines.** Unchanged, and in a calibration-only run they are the anchor lines only. They are printed for every lens, whether it is counted or not.
6. **Where the lines go.** Amended: the revision 4 lines are placed as point 21 says. Each lens's score lines follow its flag counts. The `missing` lines and any `DEAD` line follow the `counted lenses` line. For each rule, the evidence lines (one per clause, in clause order) and any completions line follow its verdict and reason lines, and the clause `replicate` lines follow those, in clause order. `replicate of: …` follows `prompt sha256:`. The `reader-group` lines come just before the validity line, and the validity line is the last line before the result's tail.
7. **What counts as blind.** Amended: the headroom and calibration medians and the `criteria` count of unread `SCORE` fields count blind readers' reads only, as every count does. In § 6 and § 6.1 every count counts blind readers only: valid, failed, not-run and planned reads alike. That covers the rules (the lenses and `overall`), the anchor gates, the scores and top-of-scale lines, the flag counts, the evidence, the completions and `missing`. `DEAD` is the exception: it is defined by the run ("no read in the run is valid"), not by a count, so it counts every reader's reads. A plan whose readers are all not-blind gets INCONCLUSIVE verdicts and no counted lens, but no `DEAD` line while its reads are valid. The key, the per-read rows, the `not-blind readers` lines and the `reader-group` lines are reporting, and stay unchanged.
8. **The per-lens count lines and the suffix.** Unchanged. The reader scope comes first, as in `track-record ab`. In a plan with a not-blind reader, the version line prints as `reads blind readers <arm> version: …` and each anchor line as `reads blind readers <arm> <anchor>: …`, both counting the blind readers' reads only, and the not-blind line prints as `reads not-blind readers <arm> version: …`. Without a not-blind reader, the anchor lines are as 0.7.0 printed them, `reads <arm> <anchor>: …`, and the version line prints as `reads all readers <arm> version: …`, where 0.7.0 printed `reads <arm> version all readers: …`. A not-blind reader gets no per-reader score line (no `scores <arm> reader <name> version` line). The suffix `[not blind: <b> reads left out]` counts the valid not-blind version reads in the lenses the rule covers: its own lens, whether or not that lens is counted, for a lens rule, and every lens for an `overall` rule. With every reader not-blind, the result therefore says why nothing was counted.
9. **The read floor.** Unchanged. A rule's `<v>` counts the valid blind reads that the rule counts, TIEs included, and a `v` equal to the floor is not below it. In the panel, a lens that is not counted gives its rule 0 counted reads, so the floor's reason also prints for that rule, after the gate's.
10. **The lift.** Amended: headroom is applied after it. The lift needs a completions line (at least one missing read) and a settled PASS or FAIL. A settled INCONCLUSIVE lifts nothing and prints no lift reason. When headroom turns a lifted PASS into INCONCLUSIVE, the headroom reason is the rule's one reason line, and the lift's reason line is not printed, because the printed verdict was not lifted.
11. **Replicates.** Amended: the plan of a replicate, which is byte-identical to the first plan apart from its `replicate-of` line, carries the revision 4 fields, and its freeze records `revision: 4`. A panel replicate follows the freeze rules of reader-ab.md: `replicate-of`, the first plan, the refusals and their printed forms, `the first run has not been run yet: …`, and the rule that nothing under the first folder is written. The lens files are among the inputs whose hashes are checked against the first freeze. The first run's counts use the counted lenses of that run, taken from the first run's own anchor gates over its blind anchor reads. A lens the first run did not count therefore gives `n` = 0 for the first run, and the line still prints.
12. **Fisher exact p.** Unchanged. The replicate line's p is two-sided: it sums the hypergeometric probability of every table with the observed margins whose probability is at most the observed table's, computed exactly with `Fraction` and capped at 1. It is printed like every p. A side with n = 0 gives 1.0000, and the line still prints.
13. **Reader groups.** Amended: at 2 anchor reads per reader a reader has 14 valid reads, so 10.44 counts 14 per reader. `reader-group <name>` follows the rules of reader-ab.md. Each group's line counts all readers' valid reads across every lens and document, anchors included.
14. **Who wrote an anchor.** An anchor item is `strong | <file> | written-by <who>`, or `weak`, optionally followed by the note (point 15). `<who>` is `user`, `third-party`, `unknown`, or one or more `model <family>` joined by a comma and one space exactly: `model fam-a,model fam-b`, a list that mixes `user` with a model, and `model` alone are refused. A family is one token of letters, digits and `-`, stored lower-cased, and a family named twice in one list is kept once. An item with two fields gives `an anchor needs written-by (revision 4): <strong or weak>`, and a third field that is not one of those forms gives `written-by is user, third-party, unknown or model <family>, with more models as a comma list: <text>`. An item whose first field is not `strong` or `weak`, or with fewer than two fields, keeps revision 3's message. The header prints `anchor strong: written by <who>` and `anchor weak: written by <who>`, with the families as stored.
15. **The anchor's note.** The anchor item is split at ` | `. The first three pieces are fields, trimmed and none empty. From the fourth piece on, the pieces joined back with ` | ` are the note field, which must be exactly `note` or start with `note `; the text after it, trimmed at both ends, is the note. A note with no text gives `a note needs text: <strong or weak>`, and a fourth piece that does not start with `note` gives `an anchor's last field may be note <text>: <text>`. An empty piece inside a note is part of its text, not an empty field. The note is printed after the anchor's header line as `; note: <text>`, escaped as the result escapes file names.
16. **A lens's extra fields.** After `<name> | <file>`, the fields `max <n>`, `author-edited-version yes` or `no`, and `criteria <names>` may come each at most once, in any order. Any other extra field, a repeated one, or `author-edited-version` with another value gives `a lens's extra fields may be max <n>, author-edited-version yes or no, and criteria <names>, each at most once: <text>`. A lens without `author-edited-version` gives `a lens needs author-edited-version yes or no (revision 4): <name>`. Revision 3's `max` messages are unchanged. The header prints `<arm> author edited the version: yes` (or `no`) directly after that lens's own header line.
17. **Criteria.** The names are split at `,`, each trimmed, of letters, digits and `-`, at least one and none twice, else `criteria are names of letters, digits and -, separated by commas, each once: <text>`. The reply field is `CRITERION-<name>`, with the name as written. A criterion value is an integer of any size and sign. For a lens with criteria the reply's fields are `READ`, `PRIOR`, `SCORE`, each `CRITERION-<name>`, then the free-text fields; `SCORE` is parsed as a field so that it never runs into another field's value, and is never read as a score, whatever it holds. The fake reader's reply for such a lens carries `SCORE` as for any lens, then each `CRITERION-<name>` field that a `write` rule wrote, in the lens's criteria order, so a criterion no rule wrote is absent and the read fails; `omit CRITERION-<name>` removes one. A fake rule naming a `CRITERION-` field must name one lens whose `criteria` include that name, else revision 3's `not a reply field: <text>`, and a plan rule cannot test a `CRITERION-` field. A reply to a lens without criteria is parsed exactly as in revision 3.
18. **The prompt for a lens with criteria.** The criteria form is the built-in prompt with two changes: `Write these nine fields, in this order` becomes `Write these <N> fields, in this order`, with `<N>` in digits, 8 plus the number of criteria; and the line for `SCORE` is replaced by one line per criterion, in the lens's criteria order, `CRITERION-<name>: a whole number, as digits only, for the criterion <name>, on the scale LENS.txt gives`. It states no scale. The freeze file always records revision 3's prompt under its existing label with its existing hash, and each distinct criteria list, in lens order, adds the line `<sha256>  PROMPT.txt (built into the tool, criteria <A>,<B>,...)` directly after it. `run` and `score` compare every recorded form. The result keeps `prompt sha256: <hash>` and adds `prompt sha256 (criteria <A>,<B>,...): <hash>` after it, one per form. A read folder's `PROMPT.txt` is its lens's form.
19. **The revision record.** `freeze` writes the line `revision: 4` after the hash lines. The freeze reader ignores a line without two spaces, so the line changes no recorded hash. `run` and `score` read the freeze file first: when it is missing or cannot be read, revision 3's messages stand; when it does not hold exactly one line `revision: 4` (a line `revision: 3`, any other value, two such lines, or none), the only line printed is `frozen under an earlier revision: <freeze file>; score it with the release that froze it, or rewrite it as a new plan`, exit 2, before any hash check, read or result. At `freeze`, a freeze file that `amends`, `replicate-of`, `calibration` or `extends` names is checked the same way, and refused with `frozen under an earlier revision: <the name as the plan writes it>`, nothing written.
20. **Headroom.** Headroom lines are printed for each counted lens only, from the valid reads of blind readers. With fewer than 3 valid strong-anchor reads the lens prints `headroom <arm>: not assessed (<v> valid strong-anchor reads, at least 3 needed)`. With 3 or more and no valid version read it prints `headroom <arm>: not assessed (no valid version read)`, and a rule it would touch gets `rule <rule> (<arm>) reason: headroom not assessed (no valid version read)`; an `overall` rule lists that lens under "headroom not assessed on". Otherwise it prints the two medians, compared exactly, and `headroom <arm>: none; next step: a criterion rubric` when the strong anchor's median is not greater. A median is printed as a whole number, or with `.5`, for example `7.5` or `-2.5`. Headroom changes a verdict only when the verdict is PASS and the clause that decided it is a `PASS if score at least …` clause; a PASS through a flagged-field clause, and every FAIL and INCONCLUSIVE, are left alone. A rule on a lens that is not counted keeps its revision 3 reason and gets no headroom reason.
21. **Where the revision 4 lines go.** After `prompt sha256:` come the criteria prompt lines, `replicate of: …`, `extends: <first freeze sha256>; the sample size changed after a result was seen`, then `calibration: <sha256>` or `calibration: none; scores are uncalibrated`; a calibration-only run prints neither calibration line. The two `anchor … written by` lines follow the lines that name the anchors, and each `<arm> author edited the version` line follows its lens's header line. Per lens, after its score lines: the `criteria <arm>` line, then its headroom lines, then, in a calibration-only run, its `calibration <arm>` line. `calibration only: no version read` follows the `counted lenses` line. Per rule: the verdict line, its reason line, then, in an extension, `rule <rule> (<label>) at the pooled reads: …` and `rule <rule> (<label>) extension: …`, then the evidence, completions and replicate lines as in revision 3.1. Every verdict line ends ` [not blind: <b> reads left out]`, then ` [uncalibrated]` when the run reads the version and names no calibration.
22. **A calibration-only plan.** `calibration-only` takes `yes` only, else `calibration-only is yes, or left out`. A calibration-only plan still names `version`, which is hashed and enters the document check, so the check guards it as before. It may not carry `rules` (`a calibration-only plan reads no version, so it takes no rules`), nor `calibration`, `extends` or `replicate-of` (`a calibration-only plan may not carry calibration, extends or replicate-of`). Its planned reads are the anchor reads only, `reads-per-reader` plans nothing, and a fake rule on `version` fires on no read. Its result prints the header, the key, the per-read rows, each lens's anchor gate, anchor score lines and `calibration <arm>` line, the `calibration only: no version read` line, the spend tally and the validity line; it prints no version score, flag, `missing`, headroom, rule or `[uncalibrated]` line, no `reads … version` line and no `calibration:` header line. A lens's calibration medians are over the valid blind reads of each anchor; an anchor with no such read prints `not assessable` in place of its median and the lens has failed, as in `calibration l2: failed (strong median not assessable, weak median 2)`. The exit status is that of any run. An amendment keeps `calibration-only` as the plan it amends has it, else `an amendment keeps calibration-only as the plan it amends has it`; a calibration-only amendment may change lens files, which is how a lens is revised before any version read.
23. **A run that names a calibration.** `calibration` names a `.freeze` file, relative to the plan's folder, in another folder (`calibration must name a .freeze file`, `calibration names a run in this folder: …`). Its plan is the freeze's name without `.freeze`; it must exist, be the file its freeze recorded, have been frozen under revision 4, read under revision 4 and be a calibration-only plan (`the calibration plan is missing: …`, `changed since the freeze: …`, `the calibration plan cannot be read under revision 4: …`, `calibration must name a calibration-only run: …`). Lenses are matched by name, so a lens's arm may differ between the two plans: `the calibration recorded no hash for the lens: <name>`, `the lens file differs from the calibration's: <name>`. The calibration freeze is one of the plan's inputs, hashed as an amended freeze is. `run` and `score` stop with `the calibration run has not been run yet: …` when the calibration's folder holds no key, and write nothing there. At `score`, a lens's calibration is computed from the calibration run's own replies and its own thresholds, so it is the verdict that run's own result gives. A lens that failed it is not counted, and each rule on it gets `rule <rule> (<arm>) reason: <arm> failed its calibration`, with this run's arm. A failed calibration is the reason a lens is not counted even when its anchor gate failed too, and the line `lens <arm>: not counted (<arm> failed its calibration)` says so.
24. **An amendment.** The amended plan is the amended freeze's name without `.freeze`, in that freeze's folder; it must exist, be the file its freeze recorded, have been frozen under revision 4 and read under revision 4 (`the amended plan is missing: …`, `changed since the freeze: …`, `the amended plan cannot be read under revision 4: …`). `anchor-strong-at-least` and `anchor-weak-at-most` must keep their values (`an amendment may not change <setting> from the plan it amends`). Rules are matched in order: the same number of rules, each on the lens of the same name or on `overall`, with the same clauses (verdict word, test and form) in the same order and the same `null-share`. Only counts may differ: with N the reads the rule counts when every planned read is valid (blind readers times `reads-per-reader`, times the number of lenses for `overall`) and N' the same under the new plan, each count of a clause (`<k>`, and the `<m>` of `<k> of <m>`) must equal the old count times N'/N, compared as exact fractions. Any other difference, or a share with no whole number, gives `an amendment may restate a rule's counts at the same share, and change nothing else: <rule name>`. Lens files, readers, `sidedness`, `min-valid-reads`, the documents and the other keys may change, as in revision 3.
25. **An extension.** The first plan is the extended freeze's name without `.freeze`. Every plan key other than `reads-per-reader`, `anchor-reads-per-reader`, `readers` and `extends` must be written exactly as in the first plan, scalars by text and lists item by item, `calibration`, `fake-reader`, `spend-ceiling`, `read-timeout`, `min-valid-reads` and `sidedness` included. A reader's model is its command and options (`not-blind`, `cost` and `reader-group`) without its name, except that a fake reader's `cost` is never kept, because the tool ignores it, so an extension may change it; the extension's set of models must equal the first plan's, and a reader name both plans use must name the same model. Every input the first freeze recorded must have that hash now. Refusals: `an extension may change only reads-per-reader, anchor-reads-per-reader and the number of readers of each model: <setting>`, `changed since the first freeze: <file>`, `the first plan is missing: …`, `extends must name a first run, not an amendment, a replicate, an extension or a calibration: …`, `extends must name a .freeze file`, `a plan may not carry extends with amends or replicate-of`, and `the first run already has an extension: <folder>`, found by looking beside the extension's own folder. Each count of each rule (`<k>`, and `<m>`) is multiplied by the pooled planned counted reads over the first plan's; a result that is not whole gives, at `freeze`, `an extension's pooled reads give no whole number for <rule name>`. The result prints `rule <rule> (<label>) at the pooled reads: <the rule with its counts restated>` and `rule <rule> (<label>) extension: first run <verdict>, pooled <verdict>`, where the first run's verdict is the one its own result gives. Gates, calibration, headroom, rules, completions and the read floor read the pooled blind reads, and the verdict line counts the not-blind reads of both runs; the key, the per-read rows, the `reads` lines, the `missing` lines, the score lines, the flag counts and the `criteria` line show this run's reads. `run` and `score` stop with `the first run has not been run yet: …` when the first folder holds no key, and write nothing there.
26. **The earlier answers.** The goldens of release 0.7.0 are rewritten as revision 4 results of their plans, with the two required fields added and their anchor read count unchanged. A verdict they held that headroom changes is a PASS made INCONCLUSIVE with a headroom reason, and no other difference is accepted.
27. **The count of unread `SCORE` fields.** The `criteria <arm>` line counts every reply of a blind reader's read of that lens, every document, valid or failed, that holds a `SCORE` field. A read with no reply, not run or written by a reader that wrote nothing, is not a reply.
28. **A `SCORE` field twice.** The repeated-field rule is general: any field that appears twice, `SCORE` included, makes the read a failed read (`SCORE appears twice`), so a criteria reply with `SCORE` twice loses its criterion fields. It cannot overstate a result and loses one read at most. The reply still holds a `SCORE` field, so point 27 counts it.
29. **Headroom and a lifted PASS reached through more than one clause.** A lifted PASS is settled by every completion of the missing reads, and different completions may reach PASS through different clauses. The verdict is made INCONCLUSIVE by a headroom reason when at least one completion that reaches PASS does so through a `PASS if score at least` clause; a lifted PASS that every completion reaches through a flagged-field clause is left alone. This is the reading that cannot overstate a PASS.
30. **Plan-line details.** A lens field `max` with no value gives revision 3's `a lens's max is a whole number:` message with an empty text. A calibration-only plan that carries `rules` is refused on the first rule's line, or on the `calibration-only` line when `rules` has no item. `calibration`, `calibration-only` and `extends` are read when the plan is parsed, and their checks that need the files they name are made by `freeze`, `run` and `score`.
31. **The plan a refusal names.** A refusal about an earlier plan (`the calibration plan is missing: …`, `the amended plan is missing: …`, `the first plan is missing: …`, `changed since the freeze: …`, `calibration must name a calibration-only run: …`, `extends must name a first run, …: …` and the `cannot be read under revision 4` messages) ends with that plan's file as the plan's own line writes it, in the folder the line names and without `.freeze`, for example `../first/plan.txt`, as in `track-record ab`.

## Errata (maintainer, 2026-12-08)

**E9. Section 4.1.** The signed text reads: "The reader sees `DOCUMENT.txt`, never the document's name or role: nothing in its folder says whether it is reading an anchor or the version."

Correction: The tool gives the document to the reader as `DOCUMENT.txt` and puts neither its name nor its role in the read folder. The key file is in the run folder, and the tool does not stop a reader program from opening it. "Blind reads" in section 2 means what the tool puts in the read folder, and no more.

## Prompt file revision (signed 2026-12-11)

Date: 2026-12-11

The optional `prompt: <file>` key resolves like `posting`. The file's bytes become `PROMPT.txt` for every read. Without the key the built-in prompt still applies. Freeze exits 2 and names the plan line if the file is missing, empty, invalid UTF-8 or omits a mention of a required reply field. The prompt must mention `READ` and the score fields required by every lens. Ask for `SCORE` for each lens without criteria and `CRITERION-<name>` for each named criterion. It can ask for `READ: none` because the read's folder identifies it. Freeze records the file's SHA-256, which the result prints. `run` and `score` refuse the file if it changes or goes missing. Prompt checks for extensions and amendments compare hashes. A replicate checks the prompt file's hash as a frozen input. Scoring and verdict rules are unchanged.

## Reader program revision (draft signed 2026-12-11; changed since)

The maintainer signed the draft of this section on 2026-12-11: sha256 d5dbb2f19be0f3e005c05a392526d6d9abf8a207704a73a10f1d0df1b32b19d7 of this file at commit `ae2d279`, where the heading reads `## Reader program revision (draft, not signed)` and this paragraph is absent. The maintainer took the recommended answer to each open question; those answers were written into the text after that commit, and the section as it reads now is not signed.

Date: 2026-12-12

This section adds to revision 4 and edits none of its text. Nothing here is built.

### What is true today

The panel's freeze hashes the plan, the posting, the version, both anchors, the lens files and any earlier freeze it names (`src/career_track_record/panel.py:699-719`), then the prompt forms. A reader's command is covered as plan text; the program it starts is not hashed. `run` checks the hashes before any read (`src/career_track_record/panel.py:1314-1330`), so a replaced program passes. An extension compares reader commands as text (`src/career_track_record/panel.py:939-940`).

### New behaviour

Rules 1 to 9 of the Reader program revision in reader-ab.md apply to `panel freeze`, `panel run` and `panel score` unchanged. The `reader-program` lines sit in the freeze file beside the `revision: 4` line. The answers in the Reader program revision of reader-ab.md hold for both commands, since the two share the harness.

### Output and exit status

The same lines and exit statuses as in reader-ab.md. In the result they follow the prompt hash lines, the criteria prompt lines included.

### Unchanged

The plan format, the prompts, the revision record, the reads, the gates and every verdict.

### Limits: what this cannot tell

The limits listed in reader-ab.md hold here.

### Invented example

With `reader-2 | /opt/example/my-reader.sh --model small | cost 3`, the freeze records word 1. A `cost` or `reader-group` field is not a word of the command and gets no line. If `my-reader.sh` changes after the freeze, `panel run` prints `cannot run: changed since the freeze: reader reader-2 program (word 1)` and exits `2`.

### Owed before a build

The same as in reader-ab.md, with a panel test for each of rules 1, 6 and 7.

## Reader check revision (draft signed 2026-12-11; changed since)

The maintainer signed the draft of this section on 2026-12-11: sha256 d5dbb2f19be0f3e005c05a392526d6d9abf8a207704a73a10f1d0df1b32b19d7 of this file at commit `ae2d279`, where the heading reads `## Reader check revision (draft, not signed)` and this paragraph is absent. The maintainer took the recommended answer to each open question; those answers were written into the text after that commit, and the section as it reads now is not signed.

Date: 2026-12-12

This section adds to revision 4 and edits none of its text. Nothing here is built, and no live reader was called to write it.

### What is true today

As in the Reader check revision of reader-ab.md: nothing asks a reader what it knows about the author before a run, and a `PRIOR` other than `nothing` is flagged only after a read (section 5.5). A lens's anchor gate is evaluated only when every planned anchor read by a blind reader is valid (`src/career_track_record/panel.py:1400-1407`).

### New behaviour

1. `<cli> panel check PLAN --name TEXT [--name TEXT]... [--control-name TEXT] [--live]` follows rules 1 to 11 of reader-ab.md, with these differences.
2. The scan covers the posting, the version, both anchors, every lens file and the built-in prompt in each form the plan uses. A name in the version or an anchor is reported and is not a finding. A name in the posting, a lens file or a prompt is a finding.
3. The probe folder holds `PROMPT.txt` (the probe text) and `POSTING.txt`, `LENS.txt` and `DOCUMENT.txt`, each holding the one line `(not used in this check)`.

The answers in the Reader check revision of reader-ab.md hold for both commands.

### Output and exit status

The lines and exit statuses of reader-ab.md.

### What a verdict can still be said without a reader

- **A planned reader that is not available.** Its anchor reads fail, so no lens has its gate evaluated, no lens is counted, and every rule is INCONCLUSIVE.
- **A new plan without it**, made before any read, can pass or fail a version. With one blind reader and the default of 2 anchor reads, headroom is not assessed, so a PASS through `score at least` becomes INCONCLUSIVE; `anchor-reads-per-reader: 3` or more avoids that (section 3.1).
- **No available blind reader.** No rule can pass or fail. A rule over lenses that are not counted is INCONCLUSIVE.

### Unchanged

`freeze`, `run` and `score`, the plan format, the read prompts, the freeze file, the gates and every verdict.

### Limits: what a pass does NOT prove

Those of reader-ab.md. A lens file that names a role does not make a reader that knows the author forget him.

### Invented example

```text
name 1 in posting.txt: 0
name 1 in resume.txt: 1
name 1 in anchor-strong.txt: 0
name 1 in anchor-weak.txt: 0
name 1 in recruiter.lens.txt: 0
name 1 in PROMPT.txt (built into the tool): 0
reader reader-1: fake, not probed
check: readers 1, said nothing 0, with findings 0. "said nothing" does not show that a reader is blind.
```

It exits `0`: the only reader is the fake one.

### Owed before a build

As in reader-ab.md, with panel tests for the scan of lens files and both anchors.

## Not-counted scores table (draft, not signed)

The maintainer has not signed this section. It adds to revision 4 and edits none of its text.

It applies when every reader in the plan is marked `not-blind`, in `run` and `score`. A plan with at least one blind reader prints what it printed before.

1. Each clause's evidence line is `rule <rule> evidence: <test>: no counted reads (all readers marked not-blind); interval not computed`, with or without a `null-share`.
2. After the `missing` lines and any `DEAD` line, and before the rules, the result prints the line `Not counted` and a table with the columns `Lens`, `Document`, `Mean`, `Lowest` and `Highest`: one row for each lens and each document it was scheduled to read, over this run's valid reads. A row with no valid read says `no valid scores` under `Mean` and `-` in the other two.
3. No verdict, gate, `DEAD` line or exit status changes. The table's scores are counted by none of them.
4. In `try`, `SUMMARY.md` shows this table's rows once, as its table of scores by lens and document.
