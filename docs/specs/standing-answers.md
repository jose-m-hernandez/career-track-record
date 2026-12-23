# Standing answers table and `<cli> answers check`: spec

Status: revision 2 signed; revision 3 signed by the owner on 2026-12-22 (sha256 789153dcdeabfa6641f470ed616a66f08670abdf55d5e2d14be54c12e5abc5ac, of the file as it then read; the status words changed after are not in it); revision 4 signed by the owner on 2026-12-23 (sha256 2fd5afc978c7c99184fdc3552e6db5784cf467ed0e8900713c46336ab34924b9, of the file as it then read marked draft; the status words changed after are not in it).
Date: 2026-12-21.
Revision: 4. Revision 2's signed spec (sha256 5a75dff494238d98e129b966b2d0e5ca25fe29d08f47cc080aa4365db7d27ed5) is reproduced below verbatim. Its owner signed it on 2026-12-20, as it stood at commit d6b49409 of branch standing-answers-table. Its own Status line says "draft, not signed" because it is the text as it was signed; the signature is recorded here. Revision 3, in its own section after the signed text, was signed by the owner on 2026-12-22 (the Status line has the hash): it adds rule J (a `per_company` row is filled only for the company named with `--company`). Revision 4, in the last section, was signed by the owner on 2026-12-23 (the Status line has the hash): it changes which words rule 5 matches.

A change after the signed text goes in its own section after it, headed "Revision N (draft, not signed)" until the owner signs it, and does not edit the signed text.

## Signed spec

<!-- signed spec begins: sha256 5a75dff494238d98e129b966b2d0e5ca25fe29d08f47cc080aa4365db7d27ed5 -->
# Standing answers table and `<cli> answers check`: spec

Status: draft, not signed. Written on 2026-12-20 from the owner's build order of the same day, and revised the same day after the owner took the Career officer's five recommendations. It describes what `answers check` does on branch standing-answers-table; the owner has not signed it.
Revision: 2. Draft; not signed.
Date: 2026-12-20

## 1. What it is for

An application form asks the same questions again and again: a legal name, whether the person may work in a country, an earliest start date. A standing answer is one the person has approved once, so it can be offered again without asking. Some answers must never be offered again: pay, a referrer, anything about one application, anything nobody knows yet. The table says which is which, and `answers check` counts what the table would fill and what it would still ask.

`answers check` fills nothing and writes nothing. No command in this revision fills a form; the person sends what they send.

## 2. The table

`record/standing-answers.csv`, beside `record/claims.csv`, in the format of every record table ([storage spec](storage.md), section 4): CSV with a header row in UTF-8, read with or without a byte order mark, with the formula guard taken off each cell. The owner ruled that it lives in the same folder as the other record tables.

Columns, each named once; extra columns are allowed:

| column | holds |
| --- | --- |
| `key` | a short name for the question, such as `legal_name` |
| `question_pattern` | words a form's question holds, for the person and their AI app to match |
| `answer_type` | `text`, `yes_no`, `number`, `date` or `choice` |
| `answer` | the answer, or empty |
| `scope` | `all`, `per_company`, `per_application` or `per_claim` |
| `status` | `APPROVED`, `CONFIRM`, `OPEN` or `PERSON` |
| `approved_by` | `person` on an approved row |
| `approved_on` | the day it was approved, `YYYY-MM-DD` |
| `expires_on` | the first day it is asked again, `YYYY-MM-DD`, or empty for never |
| `source` | where the answer comes from; for `per_claim`, `record/claims.csv#<id>` |
| `note` | anything the person wants to keep with it |

The owner ruled that `approved_on` is enough: track-record does not store the exact words of an approval.

## 3. Rules

A row that breaks rule 1, 2, 3 or 6 is refused. A refusal names the row's line and key. A row with an empty `key` is refused. A key is used once: a row whose key an earlier row already uses is refused, and the refusal names both lines.

1. `answer_type` is one of `text`, `yes_no`, `number`, `date`, `choice`. Anything else is refused.
2. `scope` is one of `all`, `per_company`, `per_application`, `per_claim`. A `per_claim` row travels with a claim id in `source`, written exactly `record/claims.csv#<id>`, and never alone: a `per_claim` row without one is refused. The id starts with a letter or digit and holds only letters, digits, `.`, `_` and `-`, so `record/claims.csv#` with nothing after it, an id with a space and `record/claims.csv#a#b` are refused.
3. `status` is one of these, and anything else is refused:
   - `APPROVED`: needs `approved_by` and `approved_on`;
   - `CONFIRM`: a draft for the person to confirm;
   - `OPEN`: no answer, never guessed; an `OPEN` row that holds an answer is refused;
   - `PERSON`: left blank for the person each time; a `PERSON` row that holds an answer is refused.
   An `approved_on` or `expires_on` that is not a real day written `YYYY-MM-DD` is refused, since the expiry in rule 4 cannot be judged without one.
   Also refused: an `APPROVED` row with an empty `answer`; an `approved_on` after the row's `expires_on`; an `approved_on` later than today.
4. `expires_on` is the first day a row is asked again: a row whose `expires_on` is today or earlier reads as `CONFIRM` again and counts as expired. Its answer is never counted as filled. The check names it on its own `EXPIRED` line. The owner ruled that expiry is a visible change of status: not an error, and not silent. Today is the UTC day.
5. Never filled from the table, and counted as asked (or left open, for an `OPEN` row): anything `per_application`, anything `OPEN`, and any row whose `key` or `question_pattern` holds one of the words `pay`, `salary`, `compensation`, `referrer`, `referral` or `referred`. Words are whole words, split at every character that is not a letter and compared without case: `expected_pay` and `who referred you` hold one, `payroll_system` does not.
6. An agent may only draft a row as `CONFIRM`. Only a row whose `approved_by` is exactly `person` counts as `APPROVED`; an `APPROVED` row with any other approver is refused.

## 4. `<cli> answers check [--today YYYY-MM-DD] [FILE]`

Reads `FILE`, or, without it, `record/standing-answers.csv` in the record folder the config names, announced by one `using ... (from config ...)` line on standard error. It reads no other file: a claim id is checked for its form only, and `record/claims.csv` is not opened.

`--today YYYY-MM-DD` (or `--today=YYYY-MM-DD`) judges every rule that compares a day with today on that day instead of the UTC day. A value that is not a real day, or a missing value, cannot run. With it or without it, the check fills nothing and writes nothing. The owner ruled that the command keeps the name `answers` and that there is no `fill` command in this revision.

Each row is counted once, as one of four:

- filled: `APPROVED`, in date, and not a row rule 5 names;
- asked: every other accepted row that is not `OPEN`: the person answers or confirms it;
- left open: an accepted `OPEN` row;
- refused: a row that breaks a rule.

Filled, asked, left open and refused add up to the rows. `expired` is counted beside them: the `APPROVED` rows whose `expires_on` day has come (rule 4), all of them among the asked. A `CONFIRM` row past its `expires_on` is already a draft and is not counted as expired.

Standard output holds one `REFUSED line <n> "<key>": <reason>` line for each refused row, then one `EXPIRED "<key>": ...` line for each expired row, then the count line. A key is printed in double quotes, on one line (a line break or run of spaces in it is printed as one space) and cut at 40 characters with `...`, so no key can break or forge a line of output:

    answers <file>: filled <n>, asked <n>, left open <n>, expired <n>, refused <n>

Exit status: `0` when no row is refused, `1` when any row is, `2` when it cannot run (no file and no config, a file that cannot be read, a ragged row, a column missing or named twice, an unknown option or subcommand, a `--today` that is not a day, more than one `FILE`). A run that cannot go on writes one `cannot run: ...` line to standard error and nothing to standard output. `-h` and `--help` print the command's help and exit `0`.

## 5. Known limits

- A claim id is checked for its form only. `record/claims.csv` has no id column today, so the check cannot tell whether the claim exists or is approved.
- `question_pattern` is not matched against any form, and `answer` is not checked against its `answer_type`.
- `answers` is not in the list that `<cli> --help` prints, nor in `cli.md`, which is signed with twenty-seven commands. Adding it there is the owner's change to make.

## 6. Changes in revision 2

The owner took the Career officer's five recommendations on 2026-12-20. Against revision 1:

- A row expires on its own `expires_on` day, not the day after (rule 4).
- The four counts no longer overlap: left open is counted apart from asked, and expired counts only `APPROVED` rows (section 4).
- A second row with a key already used is refused, naming both lines (section 3).
- The never-filled words are pay, salary, compensation, referrer, referral and referred, matched in the key and in `question_pattern` (rule 5).
- `--today` is added; the command keeps the name `answers`, and there is no `fill` command (section 4).
- Also refused: an `APPROVED` row with no answer, an `approved_on` after `expires_on`, and an `approved_on` later than today (rule 3). The empty-key rule and the claim id's form are stated (section 3, rule 2).
- Keys are printed quoted on one line (section 4).
<!-- signed spec ends -->

## Revision 3 (signed 2026-12-22)

Written on 2026-12-21 from the owner's rulings of 2026-12-20. It changes the parts of the signed text named below and no others; the signed text above is unchanged.

### J. `per_company`

In the signed text nothing branches on `per_company`, so an approved, in-date `per_company` row is filled. Revision 3 adds rule J:

- A row whose `scope` is `per_company` is filled only when its key is `per_company:<name>`, where `<name>` is the part of the key after the first colon, and `<name>` equals the application's company, compared with letter case ignored.
- A bare `per_company` row (any key that does not start with `per_company:`), and a row whose `<name>` names another company, is asked, never filled.
- The application's company is given with `--company NAME` (or `--company=NAME`). Without it, every `per_company` row is asked. An empty `NAME`, or `--company` with no value, cannot run.
- Rule J only narrows filled. A `per_company` row that rule J does not fill is counted as asked, and the other rules still apply to it: rule 4 still counts it as expired once its `expires_on` day has come, and rule 5 still names it when its key holds one of rule 5's words.

Section 4 changes to match. The command line is `<cli> answers check [--today YYYY-MM-DD] [--company NAME] [FILE]`. Filled is `APPROVED`, in date, not a row rule 5 names, and, for a `per_company` row, keyed to the application's company by rule J. The help says that without `--company` every `per_company` row is asked. `--company` reads no file and writes nothing.

The invented example, `tests/fixtures/standing-answers-example.csv`, keeps its `per_company` row `prior_employee_of_company`, whose key names no company. On 2026-12-20 the example now counts `filled 7, asked 4, left open 1, expired 0, refused 0`, with `--company` or without it; on 2027-01-11 it counts `filled 7, asked 4, left open 1, expired 1, refused 0`.

From cli.md revision 26 (signed 2026-12-22), `answers` is in `cli.md` and in the top-level help list. This replaces the last point of section 5.

## Revision 4 (signed 2026-12-23)

### K. Never-filled words

This changes rule 5 of the signed text and the point of its section 6 that lists the never-filled words. It replaces rule 5's list of words and its last sentence, which begins `Words are whole words`. The rest of rule 5 stands.

- The words are `pay`, `salary`, `salaries`, `payroll`, `compensation`, `referrer`, `referral` and `referred`.
- A word is a run of letters, ended by any character that is not a letter. The words of a cell are, as before, the runs of the cell in lower case. Added to them are parts of the cell as written: a run in which a lower-case letter is followed by an upper-case one is cut between the two, and each part, in lower case, is a word too. So `desiredSalary` holds `salary`.
- Only a whole word or part matches: `desiredsalary`, `SALARYExpectation`, `salaried` and `referrals` hold none of the words.
- Some rows that are not about the person's pay are asked too: `payroll_software_experience` holds `payroll` and `PayPal` holds `pay`.
