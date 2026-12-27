# `track-record answers check`

Application forms ask the same questions again and again. Keep the answers you have settled in one table, `record/standing-answers.csv` in your record folder, and `answers check` tells you how many of them could be offered again as they stand and how many you would still be asked. It fills nothing, writes nothing and sends nothing.

    track-record answers check
    track-record answers check path/to/standing-answers.csv
    track-record answers check --today 2027-01-11
    track-record answers check --company example-corp

Without a file, it reads `record/standing-answers.csv` in the record folder that [`track-record setup`](setup.md) chose (the `record/` folder inside it, beside `claims.csv`). `--today` checks the table as it would read on another day, to see what expires next. `--company` names the company you are applying to, so a `per_company` answer for that company can be offered again; without it, every `per_company` row is asked.

The full rules are in [the spec](../specs/standing-answers.md): revision 2, and revisions 3, 4, 5, 6, 7, 8 and 9 after it, signed by its owner.

## The table

One row per question, with these columns:

    key,question_pattern,answer_type,answer,scope,status,approved_by,approved_on,expires_on,source,note

An invented example, for Alex Rivera of Springfield, is `tests/fixtures/standing-answers-example.csv`. Three of its rows:

    legal_name,first and last name,text,Alex Rivera,all,APPROVED,person,2026-12-01,,sources/identity.md,Copy exactly as on the passport
    salary_expectation,salary expectation,choice,,per_application,PERSON,,,,,"Never filled from the table; the person answers each time, and answers are not reused"
    go_experience,experience with Go,text,One small merged change to an open-source tool.,per_claim,CONFIRM,,,,record/claims.csv#c-0042,"States a fact: needs an approved claim id; wording is a claim, so it travels with the claim, not on its own"

- `answer_type` is `text`, `yes_no`, `number`, `date` or `choice`.
- `scope` is `all`, `per_company`, `per_application` or `per_claim`. A `per_claim` answer states a fact, so it names its claim in `source` as `record/claims.csv#<id>`.
- A `per_company` answer holds for one company, so its key names it: `per_company:<name>`, such as `per_company:example-corp`. It is filled only when you run the check with `--company` and that name, letter case ignored. A `per_company` row with any other key, or one naming another company, is asked.
- `status` is `APPROVED` (you approved it: `approved_by` is `person` and `approved_on` is the day), `CONFIRM` (a draft for you to confirm), `OPEN` (nobody knows yet, so there is no answer) or `PERSON` (left blank: you answer it each time).
- `expires_on` is the first day you are asked again. Leave it empty for an answer that never goes stale.

Your AI app may add a row only as `CONFIRM`. A row stays a draft until you change it to `APPROVED` with `person` in `approved_by`.

### Make the file

No command creates this table. Save it yourself, or have your AI app save it, as `record/standing-answers.csv` in your record folder: UTF-8, comma-separated, with the line of column names first and all eleven names on it. Every row has a cell for each column, empty or not, and a cell that holds a comma goes in double quotes. An invented start, two drafts the check accepts and counts as asked:

    key,question_pattern,answer_type,answer,scope,status,approved_by,approved_on,expires_on,source,note
    notice_period,notice period,text,Two weeks,all,CONFIRM,,,,,
    per_company:example-corp,previously employed,yes_no,No,per_company,CONFIRM,,,,,

A record folder from an earlier version, one with `claims-list.txt`, `approvals.tsv` or `terms.tsv` at its top and no `layout.txt`, has no `record/` folder yet. Run `track-record upgrade --folder PATH` to read what it would change, then run it again with `--yes` ([setup](setup.md#what-it-writes)).

## What it prints

For the invented example, run on 20 December 2026, it prints one line and exits `0`:

    answers tests/fixtures/standing-answers-example.csv: filled 7, asked 4, left open 1, expired 0, refused 0

- **filled:** approved by you, in date, of a kind that may be offered again, and, for a `per_company` row, keyed to the company you named with `--company`.
- **asked:** everything else that you answer or confirm: drafts, blanks, expired answers, anything for one application, any `per_company` row not keyed to the company you named, and any row whose key or question holds the word pay, salary, salaries, payroll, compensation, referrer, referral or referred. Where a lower-case letter is followed by a capital, each part also counts as a word, beside the whole, so `desiredSalary` holds salary.
- **left open:** rows marked `OPEN`, which hold no answer until a source settles it.
- **refused:** rows that break a rule. Each gets a `REFUSED line <n> "<key>": <reason>` line, and the run exits `1`. Fix the row and run it again.

Filled, asked, left open and refused add up to the rows in the table: 7, 4, 1 and 0 make the example's 12. The example's `prior_employee_of_company` row is a `per_company` row with a key that names no company, so it is asked, with `--company` or without it.

**expired** is counted beside them: the approved rows whose `expires_on` day has come, which are now among the asked. Each one also gets its own line, so an expiry is never silent.

- `expired` counts only `APPROVED` rows that have lapsed. A `CONFIRM` draft past its `expires_on` is not counted, since it is asked anyway.
- `--today` is for tests, and the day is never read from the table itself. It also sets the day for the refusal of an `approved_on` later than today.

Run on 11 January 2027 (`--today 2027-01-11`), the example prints:

      EXPIRED "prior_employee_of_company": expires_on 2027-01-10 has come; it reads as CONFIRM again and is asked, not filled
      answers tests/fixtures/standing-answers-example.csv: filled 7, asked 4, left open 1, expired 1, refused 0

Look at that answer again, and if it still holds, approve it with a new `approved_on` and `expires_on`.

A row is refused for an unknown `answer_type`, `scope` or `status`; a `per_claim` row without a claim id; an `APPROVED` row without `person`, a day, or an answer; an `OPEN` or `PERSON` row that holds an answer; a day that is not a real `YYYY-MM-DD`; an `approved_on` after `expires_on` or later than today; an empty key; or a key an earlier row already uses.

It exits `2`, with one `cannot run:` line, when it cannot read the table.

## What it does not do

It does not fill a form, send anything, or check an answer against its type. `answers form` looks for a saved pattern inside a form's question; it does not judge what the question means. `answers check` checks a claim id's form, not whether that claim is in your claims list. `answers form` shows a `per_claim` answer only when that claim is approved on your list and not withdrawn.

Before you send an answer about pay, level or a commitment, read it against [the pay answer checks](pay-answer.md).

## For one application

Paste the form's questions to your AI app. It saves them in `form-questions.txt` in the application's folder and runs:

    track-record answers form APPLICATION

`APPLICATION` is the application folder's name, as `track-record status` lists it, or its path ([the start guide](start.md#1-start) shows how one is made). Read each question beside its answer before you use it, the found ones too.

Each line of `form-questions.txt` is one question, in the form's own words. To pair a question with a saved answer, put one tab after it, then that answer's `key` from your table. A line with no tab is listed as `needs you`. Blank lines and lines starting with `#` are skipped, and a second tab on a line stops the run. The application's folder is the one `track-record start` made for that posting. `answers form` follows links, and reads an application folder only if it ends up in this record folder's `applications/`. An application folder that links anywhere else is refused.

`answers form` has no `--company` option. It reads the company from the `Company:` line of the application's `posting.md`, which `start` wrote, and compares it with the name in a `per_company` key with letter case ignored and each run of spaces read as one hyphen, so `per_company:example-corp` matches `Company: Example Corp`.

It exits `0` when the run finishes, `1` when a line names a key that no row has, or a row that breaks a rule (that question is listed as `needs you`), and `2` when it cannot run.

Your app must follow these duties:

1. **Copy each question whole**, as the form words it. A shortened question can lose the country, the date or the word "salary".
2. **Pair a key only when its answer answers that question.** When unsure, pair none.

Unlike `answers check`, this prints saved answers, so your app and the company that runs it receive them.

## Known limits

- A saved pattern can sit inside a different question: "authorized to work" is also in a question about another country. Read the question.
- The command cannot see the form. A question nobody pasted is not listed.
- A `per_claim` answer's words are not compared with its claim's sentence.
- It records nothing. The `form questions` line of the review method (`docs/review.md`) is still yours to write.
