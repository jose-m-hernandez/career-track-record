# Writing a line

For the Write stage. Each rule below is something to test on your own drafts, not a proven rule. No command writes a wording, and none checks a wording against these rules ([`tone`](tone.md) flags some phrasings, which is a narrower thing).

For a message to a person rather than a line on a page, see [writing to a person you have not met](outreach.md).

## What goes in

- The posting.
- Your approved sentences, each with the quote it came from.
- One sentence from you for each line you mean to write: what you want that line to do.
- Your own rules for your voice, and your [past rulings](#keep-your-rulings), if you have them.

## What comes out

Two or three wordings for each line, each from the same source and quote, each written as a `proposed` row for [approve](approve.md). You pick at most one. A wording with its words reordered is a new sentence and needs its own yes. Before the draft goes anywhere, run `claims` with `--require-approval-record` on its sentence lines ([walkthrough](walkthrough.md)).

## Rules to test

- **To test: outcome or stake first, then proof.** Say what changed, or what was at stake, before how.
- **To test: a named thing over a category.** "Reply templates" over "support materials".
- **To test: one status signal to a line.** A line that shows rank, scale and praise at once shows none of them well.
- **To test: the verb matches who did the work, checked both ways.** Read the record before you weaken "built" to "helped", and before you strengthen "helped" to "led" ([claims](claims.md), "Beyond the gate").
- **To test: no shrinking qualifier.** Cut words that only make your own part sound smaller. Keep every word that says who did the work, such as "helped" or the team, and "about" where a number is approximate: those are part of the claim. A how-sure hedge does not go into the sentence; the doubt stays in the record.
- **To test: a hedged-only line is cut.** If the only true wording of a line is hedged, cut the line rather than keep it softened. Write the claim at the strength the evidence allows, and keep the doubt in the record. An accurate `helped`, a team credit or `about` is not a hedge.
- **To test: check again after any rewrite or reorder.** Read each verb's tense and whether its action is complete, and count the numbers again. "Replacing" is not "replaced".
- **To test: a reader's overreading tightens the line.** When a test reader restates a line as claiming more than you did ("led" for "helped", a team result for your part), tighten the line to what you did; do not argue with the reader. Check that the tightened line is still word for word true.
- **To test: no negative about the person's experience without a source.** A sentence such as "never led a team" is a claim too. One with no source stays off the line.
- **To test: no result beside its own error count.** Do not set a result next to a count of your own errors in reaching it. The line states the result, and the count stays in the record.
- **To test: describe an internal tool by what it does.** "The stock-count tool, which flags a shelf whose count differs from the system" over the tool's name alone; a reader outside the team cannot judge a name.
- **To test: give a colleague the title on record.** Not a title rounded up or down: if the record says "shift lead", write "shift lead", not "manager".

## A sell pass, before any reader reads

The claim check proves a line is true. It does not ask whether the line is the strongest true way to say it. Readers choose between versions, and none of them asks whether a line sells, so a rough line can survive several rounds. This is a step to test on your top lines (the summary, the headline and the first bullets of any new wording). It adds no command.

1. **Say what the line sells, and to whom.** Say it in one sentence. Your AI app may draft a guess for you to correct. It never writes your intent for you unasked, because a guess you did not correct is the app's intent, not yours.
2. **Look first for credit the line leaves out.** Before you tighten a number or a verb, ask what the line misses: work you did with others, work you were asked for, later uses of what you built. A denominator or qualifier that only shrinks the claim is a hedge ([rules above](#rules-to-test)). Keep a word that says who did the work. Anything you add is a fact for the record first: it goes through [approve](approve.md) with its quote, like any other line.
3. **Draft two or three wordings** from the same source and quote, as "What comes out" says.
4. **Run the fact gate on each wording.** Each is kept, reworded or out against the record. A wording that reads better and says more than the record is out.
5. **You pick one.** The pick goes through the normal checks. Keep your own words from step 1 with the pick, in the notes for the round.

Invented example. A records clerk's bullet reads "Answered counter questions". Step 1: it sells reliability at the counter to a hiring manager. Step 2 finds credit left out: the clerk also wrote the one-page guide the other clerks used. That is a new fact, so it goes through `approve` with its source before any wording uses it. Step 4 puts out the wording "ran the counter team", because the record says the clerk staffed the counter, not that they ran a team.

## Keep your rulings

**To test.** When you settle a question of wording, write it down, so the next draft does not argue it again. It might be a word you will not use, what you call a piece of work or a form you prefer. No command reads this file. Keep it in your record folder, for example as `wording-rulings.md`, and have your AI app read it before it proposes wordings.

For each ruling, write:

- the date;
- your decision, in your own words;
- what it covers: this line, this application or every draft;
- your reason, if you gave one. If not, write "not stated": your app does not supply one;
- the earlier ruling it replaces, if any.

Add new entries at the end. To change your mind, add an entry that names the one it replaces, and leave the old one where it is ([method rule 1](../../METHOD.md#1-never-overwrite)). A ruling about wording does not make a claim true. A new sentence it shapes still needs your yes in [approve](approve.md).

Some decisions are already kept elsewhere. A no on one sentence is recorded by `approve` as refused, so that sentence fails the claim gate if it comes back ([claims](claims.md)). Why a line changed goes in a `## why` entry in the versions file ([drafts](drafts.md)). A word or phrasing you never want can also be a rule in your own [tone](tone.md) file or an entry on your [barred list](barred.md), where a command can catch it.

Invented example. "2026-03-02. Say 'front desk', not 'reception'. Covers every draft. Reason: not stated."

## How to test a rule

Keep two versions that differ only in the rule, and compare them with [ab](ab.md) under a plan you freeze first. A result is what those readers said. An employer may read it differently.
