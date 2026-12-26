# Grading a source

Method rule 3 ([METHOD.md](../../METHOD.md)) asks that each fact carry a grade for its source. This guide is about how to choose that grade. It adds no command. The record check, `track-record record` ([guide](record.md)), reads the grade column and holds you to your own list of allowed grades; it doesn't read a source or judge one ([docs/record-model.md](../record-model.md), the example config in "An invented example" and the table in "The check for each").

## What a grade measures

A grade says how well a stranger could re-check the source. It doesn't say how sure you feel. You can be certain of a date and still hold a poor source for it, and a grade that followed your confidence would rise and fall with your mood while the evidence stayed put.

Four questions decide a grade:

1. **Can it be reopened?** Is there a file, a page or a document that the stranger could open today, without asking you?
2. **Can it be quoted?** Is there a phrase in it that supports the fact, so the stranger can find the words rather than take your reading of them?
3. **Can it be dated?** Does it say when it was written or signed, or can that be shown another way?
4. **Is it owned by someone other than you?** An offer letter was written by an employer. A note you made from memory was written by you.

The more of these a source answers with a plain yes, the higher it grades. The questions decide the order of your grades and nothing more. The letters, and what each one means, are your list to write: the record check takes the values you allow (`values: entries | grade | A | B | C | D` in the example config in the section "An invented example" of `docs/record-model.md`) and flags a grade outside them (`docs/record-model.md`, section "The check for each"). The order of your letters is yours to keep, and no command reads it. This guide's examples read it as the example list does, `A` highest; the record check checks only that a grade is on your list (`docs/record-model.md`, section "The check for each"), not that one letter is above another.

Invented example. A fact says a team had six engineers. One source is a signed offer letter that you can reopen, that has a line saying "a group of six engineers", that carries a date and that an employer wrote: four yeses. Another source is your memory of a hallway conversation: none. They differ by a wide margin even if you feel equally sure of both.

## What someone tells you

What a person tells you goes in at a low grade, however much you trust them. A former colleague says your title was "Lead", and nothing you can reopen says so. The fact is worth entering, at the lowest grade your list has for a spoken word.

A public page the person wrote about themselves is never evidence for the record, and a later copy of it does not raise a grade ([a copy is one source](#a-copy-is-one-source)).

In this method, a grade rises when a source that can be reopened backs it. The record check doesn't enforce this; it sees only the rows you write. Say the colleague's message later turns up in your email, or a company page lists the title. The rise follows rule 1 ([METHOD.md](../../METHOD.md), "Never overwrite"): you add a new entry, at the higher grade, that points at the old one and says what backed it. The first entry stays where it was, at its low grade, so a reader can see what was believed and when it changed. The record check treats this as it treats any correction: the new row says which row it corrects, and sits after it (`docs/record-model.md`, section "Append-only with corrections").

Invented example. Entry 14 says "title: Lead", grade D, source "a colleague's message, remembered". Entry 31 corrects entry 14. It says "title: Lead", grade B, source "company page, saved 2026-02-01", reason "the page lists the title". Entry 14 is unedited.

## A low grade is not a hedge

**To test.** A grade is a mark in your record, not words in the sentence. For a line that rests only on your own account, decide whether you will stand behind it as written. If you will, say it plainly, with no "reportedly" or "if I remember right" added to show where it came from. If you would only say it softened, leave it off, as for any [hedged-only line](writing.md#rules-to-test). Words that are part of what happened, such as "helped", the team or "about", stay. If you set a lowest grade you will print ([claims](claims.md), "Beyond the gate"), that limit still applies. No command checks a line's wording against its grade.

Invented example. A records clerk remembers setting up the returns shelf, and no file says so. The line goes on the page as "Set up the returns shelf" or not at all. "I believe I set up the returns shelf" is not offered.

## A copy is one source

A later résumé or letter that repeats an earlier line is not a second source for it. Question 4 asks who wrote the source, and a copy was written by the person who copied it, so it carries the grade of the original it came from. Two résumés that say the same thing from the same earlier draft count once. Corroboration needs a source with its own origin: an offer letter, a page you can reopen, a message from someone else that you saved with its date.

Invented example. Entry 22 says "started 2019-03", grade B, source "résumé 2021, the job line". Entry 40 is "résumé 2024, the same job line", copied from the 2021 résumé. Entry 40 does not raise entry 22's grade. The line is still one source at grade B until an offer letter or a payroll page is entered as its own row.

## A number has its own source

A figure inside a fact is a fact of its own. "Cut the backlog by forty percent" holds a claim about what happened and a number, and the number needs a source that shows forty, not a source that shows only that a backlog existed.

A well-sourced sentence doesn't lift a figure that has no source of its own. If the project page you can reopen says the team "cleared the backlog" and says nothing of forty percent, the sentence has a good source and the number has none. Grade the number by what backs it. If that is your own estimate, grade it as your own estimate, and enter it as a separate fact so that its grade shows. A résumé line built from it is only as firm as that weakest part. A number is graded by how it was measured, apart from the claim around it.

## Two counts that land close are not two sources

**To test.** Write each count with its scope and its method: "120 files under one folder, by walking the folder, files only", not "120 files". A bare number has nothing a stranger can re-run. When two counts come out close but not equal, do not read the closeness as agreement: two counts made on different definitions (files or folders, with or without copies, one folder or its subfolders too) can land near each other by accident, and that is an easy way to feel sure and be wrong. Make a third count on a definition different from both before you trust either. Record the count, its scope, its method and the check you ran. No command checks that two counts share a definition.

Invented example. A records clerk's folder is said to hold 120 files by one count and 131 by another. Written out, the first walks one folder and counts files only, and the second counts the subfolders' files too. Once each says so, the two counts reconcile and neither contradicts the other.

## The record nearest the job

**To test.** For a job's title and dates, weigh each source by how near it was written to the job. Papers made at the time (an offer letter, a form from the human-resources office, an org chart, a benefits statement, an email signature, a colleague's contact list, which also shows what team you were on) come first. A résumé written near the job comes next, and one written years later last. Write the kind of each source beside the date or title it gives. A document found wrong about one job is read with suspicion on the others it covers. When two sources of different weight disagree, show all of them to the person with their kind. The app never settles it: the person does, at step 1.9, the step that confirms facts ([walk the method](../../skills/walk-the-method/SKILL.md)). This is a rule to test, not a law, and no command ranks sources.

Invented example. An offer letter says "records clerk". A résumé from the year of the job says "records clerk". A résumé written six years later says "records lead". All three go to the person, each marked with its kind. The later résumé's title is not chosen for them.

## True is not the same as citable

A grade says how well a stranger can re-check a source. It does not say whether the person may publish the fact. Keep a second mark, apart from the grade, with three values and a plain-words reason:

- **Public and citable.** A stranger can open the source today. A "403" from a site that blocks automated readers is not a dead link.
- **Verified but not for publication.** True and checked, but the source is private or internal.
- **Do not publish.** Anything the person hedged in their own words, anything that says "helped" and nothing more, and a sampled figure that understates the real scale.

Never publish the way the fact was checked: a private file path, an internal address, an employment record or a pay figure. That is how it was verified, not how it is cited. Record the mark rather than dropping the claim or publishing the proof. A figure also says which surface it describes: a number about a whole office must never read as the person's own impact. The person confirms each mark, as for a fact ([record](record.md) shows a column the check can hold to the values you allow).

Invented example. A fact says the front desk handled 4,000 visits a year. Its only source is an internal visitor log. The mark is "verified but not for publication", with the reason "the log is internal", and the line says the figure is the office's, not the clerk's.

## Shipped means merged

**To test.** A claim about code that shipped needs a reference that a stranger can reopen on the project's main line, not on a draft branch. A branch can be rewritten or deleted, and it may never have been merged. Write the reference as the merged change on the main line. Check that it resolves, by hand or with your own version-control tool: name the tool and the main branch, which are yours. If the only reference is a branch, grade the fact as a branch, and leave the word "shipped" out of the line until a merged reference exists. This sits beside the four things to keep apart (what you wrote, designed, shipped and what effect it had; [walkthrough](walkthrough.md)): the grade for "shipped" follows this rule, and no command checks it.

## What this guide doesn't do

- It doesn't choose your letters or what they mean.
- No command computes a grade from the four questions. You answer them and enter the result.
- The record check confirms that a grade is present and is one of your allowed values. It doesn't confirm that the grade is right, because it doesn't read the source (`docs/record-model.md`, section "What the model doesn't do").
