# The review round

**The order below is one to test.** Nothing here is a proven order. Run it on your own drafts and write down where it cost time or missed something.

For the Check stage, after the drafting rules in [writing a line](writing.md) and [putting the page together](composition.md), and before a draft goes anywhere. [Review before you send](../review.md) sets the gate order and the review sheet. This guide does not restate or change that command sequence. It sets out who takes each step of one round on a draft, and whether the step stops the draft or only warns.

| step | who | blocks or warns |
| --- | --- | --- |
| 1 the writer's own read | writer | warns |
| 2 claim check | `track-record claims --list LIST --control PHRASE FILE...` | blocks |
| 3 commitments read, only for pay, level, dates or promises; an edit sends the draft back to step 2 | the person | blocks |
| 4 craft reviewer | a reader who did not write it | warns |
| 5 claim check on every rewrite | `track-record claims --list LIST --control PHRASE FILE...` | blocks |
| 6 one read of the whole surface | writer | warns |
| 7 the person decides; nothing is sent without their yes | the person | blocks |

Step 2 passes only with exit 0: every sentence approved, and the `--control` phrase found in each file. Exit 1 means a sentence is not approved; exit 2 means a file could not be checked or the command could not run. The full list of what `claims` takes and exits with is in [claims](claims.md).

At step 4 the reviewer gets the person's own rules and an invented before-and-after table, pasted as text, and a list of lines already sent that are not to be rewritten. A reviewer that cannot read the rules has not reviewed against them. The table shows the kind of change wanted; it is not a wording to copy.

| before (invented) | after (invented) |
| --- | --- |
| In order to keep the shelves right, I ran the weekly count. | Ran the weekly count to keep the shelves right. |
| It should be noted that I helped write the reply templates. | Helped write the reply templates. |

Every rewrite a reviewer proposes goes to step 5 before it is used, and a rewrite that passes still needs the person's yes at step 7.
