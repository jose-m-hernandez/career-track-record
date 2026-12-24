# `track-record keyword-count`

You have one posting and one résumé, and a table of the terms the posting asks for. `keyword-count` counts each term in the résumé text itself, and checks that every line of the posting is on a row of your table. It does not judge whether a term is true of you or worth having: your table says that, and it checks the table against the two files.

[`keywords`](keywords.md) is the other scan. It reads a folder of many postings with patterns and shows what the market asks for. `keyword-count` reads one posting with plain words, for one application. The two tables are different files.

    track-record keyword-count keywords.tsv --posting posting.txt --text resume.txt \
        --earlier resume-v1.txt --control "front desk" --out keywords-v1.txt

## The table

The table is tab-separated, or CSV in a file whose name ends `.csv`, in any letter case. Its first line ties it to the posting, by the hash of the posting file as saved; a blank line and a header row follow. A `.csv` file whose header row has tabs is read as tab-separated, so a tab table that loads under that name today still loads. An invented example of a tab-separated table, for the records clerk Alex Rivera, with `|` where the file has a tab:

    posting-sha256: <64 hex characters>

    lines|term|variants|value|initial|evidence|skip|decision|final|flag|limit
    1|||other|||none: the job title||||
    2|filing||required|3|summary, skills|||2|cut: skills entry replaced|
    2|indexing||required|0|the last bullet||accept: skills slot|1||
    3|payroll||distinctive|0||skip: no supporting work|decline: no supporting work|0||

The same table as CSV:

```csv
posting-sha256: <64 hex characters>

lines,term,variants,value,initial,evidence,skip,decision,final,flag,limit
1,,,other,,,none: the job title,,,,
2,filing,,required,3,"summary, skills",,,2,cut: skills entry replaced,
2,indexing,,required,0,the last bullet,,accept: skills slot,1,,
3,payroll,,distinctive,0,,skip: no supporting work,decline: no supporting work,0,,
```

In a CSV table, keep the `posting-sha256:` line first, in the first cell, and put a cell that holds a comma or a double quote in double quotes, such as `"2,3"`, writing a double quote inside it twice, with no space before the opening quote or after the closing one. In a CSV table, each row below the header row that is not blank has as many cells as the header row, so keep the commas for empty cells at the end of a row. In a CSV table, commas with nothing between them are empty cells: a line of only commas counts as blank, and the first line may end in them, but the header row may not. A CSV cell may not hold a tab or a line break, and a table in a file whose name ends `.csv` may start with one byte order mark. In a CSV cell that starts with apostrophes followed by `=`, `+`, `-` or `@`, one apostrophe is taken off. In a table read as tab-separated, commas and quotation marks in a cell stand as you type them.

- `lines`: the posting's line numbers the row answers, separated by commas. Every line that is not blank must be on a row. A line with nothing to look for gets a row with an empty `term` and `none: ` and a reason in `skip`. The six header lines of a posting that a fetch tool saved need no row.
- `term` is the posting's own wording, and `variants` holds other wordings that mean the same thing here, separated by `;`.
- `value` is `required`, `distinctive` or `other`. You or your AI app set it, and it decides which misses need a decision, so read it over.
- `initial` and `final` are your counts before the second read and now. The command counts `final` again in the `--text` file and never takes your number. It counts `initial` again only with `--earlier`; without it, `initial` is not checked and the output says so. On every row with a term, a skipped one included, both cells must hold a whole number, `0` for none.
- `evidence` says where your record supports the term.
- `skip` is `skip: ` and a reason, for a term your résumé will not carry.
- `decision` is `accept: ` or `decline: ` and a reason, for a miss you looked at again. A `required` or `distinctive` term that is absent, or there only as a variant, needs one even when its `skip` cell gives a reason.
- `flag` is `cut: ` or `keep: ` and a reason, for a term that appears more often than the limit.
- `limit` replaces the repeat limit for one term.

Get the posting's hash with `shasum -a 256 posting.txt` on macOS and Linux. The posting's `.meta.json` file, if it has one, is not checked. Nor are the values in a fetched posting's six header lines, its `sha256` line included, so a count covers the text in the file and does not show that it is the real posting.

## How it counts

- Letter case is ignored, and any run of spaces, tabs and line breaks counts as one space.
- Only whole terms count: `index` is not found inside `indexing`. Hyphens, accents and ligatures must match, so list `full-stack` and `full stack` both if you want both. One exception: an accent typed as a separate combining mark just before or after a term does not count as a difference, so `resume` is counted in a `resumé` typed that way.
- Where several wordings of one row fit at one place, the longest is counted, once.
- A match of your `term` is exact. A match of a variant is `equivalent`, and the output says that the posting's own wording is absent.

## What it prints

For the example, on a résumé text that says filing twice and indexing once, it exits `0` and prints:

    | term | exact | equivalent | total | status | where | limit | flag |
    |---|---|---|---|---|---|---|---|
    | filing | 2 | 0 | 2 | exact | 2, 4 | 2 | cut: skills entry replaced |
    | indexing | 1 | 0 | 1 | exact | 3 | 2 |  |
    | payroll | 0 | 0 | 0 | absent |  | 2 |  |

    control: front desk: 1
    Keywords: proof met (3 terms: 2 covered, 1 skipped)

`where` holds the line numbers in your résumé text. It prints your table's terms, your `--control` phrases, line numbers and, only for a term whose exact wording matched nowhere, the variants that matched. It prints no sentence of the résumé or the posting. The `flag` column prints your whole flag cell, the reason included, so keep that reason free of anything you would not want in the output.

It exits `1` and prints one `finding:` line for each of these:

- a posting line that is on no row;
- a term that is neither covered (counted, with an empty `skip`) nor skipped (not counted, with a reason), or a covered term with an empty `evidence` cell;
- a `required` or `distinctive` term that is absent, or there only as a variant, with no decision;
- a term over the repeat limit with no reason, or marked `cut` and still over it;
- a `final` count that is not what the text holds, or, with `--earlier`, an `initial` count that is not what the earlier text held.

`--repeat-limit N` sets how often a term may appear before it needs a reason. The default, 2, is a guess and not a rule about résumés.

## A zero needs a control

A count of 0 means something only if the command could see the text. So when any term counts 0, give `--control` with a phrase you know is in the résumé. A control that is not found stops the run. You can give several, and each must be found. With `--earlier`, a term that counts 0 in the earlier text needs a control too, and at least one of your phrases must be in that text.

## When it stops

It exits `2`, with one `cannot run:` line and no output, when a file is missing or not UTF-8, when the table does not match the posting, when a cell breaks its form, when a term is on two rows, or when `--out` names a file that exists. It does the same when the résumé text, the earlier text or the posting holds only white space; a fetched posting's six header lines do not count.

It also exits `2` when a CSV table cannot be read as CSV, when its first line has anything in a second or later cell, when a row below its header row that is not blank has too few or too many cells, or when one of its cells holds a tab or a line break.

It also stops when a file, a table cell or a control phrase holds a format character, such as a zero-width space, a control character other than a tab or a line ending, or a carriage return that does not end a line, and when the résumé text holds an HTML tag or a hidden comment. The one exception: a table in a file whose name ends `.csv` may start with one byte order mark. HTML tags and hidden comments are refused in the `--earlier` text too. The line names the file and the line, or a `--control` phrase by its position, and does not show the character. If it says to re-save the file without a byte order mark, save it as plain UTF-8. Other invisible characters are not detected.

## What it cannot do

- It reads a plain-text file and does not check whether a file is a PDF, so convert a PDF to text first. `pdftotext -nopgbrk resume.pdf resume.txt` does that; without `-nopgbrk` the page-break character it adds is refused as a hidden character. A text made that way can still hold words that are white or off the page, and the command cannot tell.
- It does not join a word that a PDF split across two lines; [`wrapped-compounds`](wrapped-compounds.md) finds those.
- It does not say whether a variant means the same thing, whether the evidence is true, or whether a keyword helps.

The full rules are in [the spec](../specs/keyword-polish-checks.md), section 2.
