# Keyword counter and polish comparison: behaviour spec

Status: signed by the owner, 2026-12-21 (sha256 3f31b389c5815f19ca4742a490b0c3db0ba912cf1cc399e383e3c82ce700bfab, taken before this file's status words were changed to say signed). Signed by the owner on 2026-12-22 (sha256 55bcf59bae7830a2524673a9abcf9dfc182ebe69d02210f2c5a5c408fe1f2bc3, of the file as it then read; the status words changed after are not in it). Revision 10 signed by the owner on 2026-12-23 (sha256 c332741234145f7523e793c3a5060b4b6e40276d5ebf96b9969ba1430d0955eb, of the file as it then read marked draft; the status words changed after are not in it). Revision 11 signed by the owner on 2026-12-23 (sha256 f696e0253482bacc9bb71c8a554e3ddc7b47d14f5627ac85a204e7d6941a11d9, of the file as it then read marked draft; the status words changed after are not in it). Revision 12 signed by the owner on 2026-12-23 (sha256 0a18a8fff60d2546f392c725f40e43cf9813b2e653f0e12695242d5a58cb29e4, of the file as it then read marked draft; the status words changed after are not in it). Revision 13 signed by the owner on 2026-12-23 (sha256 0a18a8fff60d2546f392c725f40e43cf9813b2e653f0e12695242d5a58cb29e4, of the file as it then read marked draft; the status words changed after are not in it). Revision 14 signed by the owner on 2026-12-23 (sha256 0a18a8fff60d2546f392c725f40e43cf9813b2e653f0e12695242d5a58cb29e4, of the file as it then read marked draft; the status words changed after are not in it).
Date: 2026-12-20.
Revision: 14. Adds a note for changed claims and facts and marks `compare`'s own findings (the section at the end; signed 2026-12-23). Revision 13. Changes the line for a record folder that is not set up (the section at the end; signed 2026-12-23). Revision 12. Changes the keyword recount mark of the ordered list when no table is given (the section at the end; signed 2026-12-23). Revision 11. The keyword table may be CSV (the section at the end). (signed 2026-12-23) Revision 10. Says what `polish` opens for a statement (the section at the end; signed 2026-12-23). Revision 9. Signed 2026-12-22. Revision 9 changes `polish compare`, on the owner's ruling: it shows the difference by default and first, and the typed reading step is removed (sections 3.1, 3.3 to 3.6, 4, 5 and 6). The `compare` in this tree is built as this revision says.

`track-record` is the command name. All examples are invented: Alex Rivera and Ada Quill are invented people, and the clerk posting and résumé are made up.

## 1. Purpose and truth rule

The method has two passes that an agent does and a person approves: account for every keyword a posting asks for (the keyword pass), then reword the finished text once after the facts are locked (the polish pass). Most of each pass is judgement, so it lives in the method text (section 4). This spec covers the two parts of them that a program can check without judging meaning:

1. a counter that checks the person's keyword table against one résumé text and one posting (section 2);
2. a comparison that checks that one polish pass changed wording and nothing the lock holds (section 3).

**Truth rule.** The commands below are built and have tests in `tests/`. Revision 9 is signed (2026-12-22). This spec records no test run and makes no claim about any release. Every sentence that says what a command does is a proposal until the maintainer signs it, and every test row states an expected result, not a recorded one. The two checks do not judge whether a placement is true, whether a wording keeps the meaning, or whether a keyword is worth having. They report what they counted and compared.

**Relation to the keyword scan.** [keyword-scan.md](keyword-scan.md) (accepted) reads a folder of many saved postings and a term table of regular expressions, and reports which terms the postings ask for that the copy never uses. It is the market view. The counter here reads one posting and one résumé, with literal terms, and checks that every posting line is accounted for. It is the one-application view. Differences, none of which change the scan:

- The scan matches a regular expression anywhere, so `agent` counts inside `agents`. The counter matches whole terms only, so `index` does not count inside `indexing`.
- The scan's term table has the columns `family`, `pattern` and `note`. The counter's table has the columns in section 2.2. The two tables are not interchangeable and the counter never reads a scan term table.
- The scan exits 0 when it finds gaps. The counter exits 1 when its proof conditions are not met, as `claims` does.
- The scan counts hidden text in a PDF (keyword-scan.md, "Limits"). The counter reads a plain-text file only (section 2.1).

The counter may be given the same posting file the scan reads. It reads the posting's lines as saved and never writes it.

## 2. Check 1: the keyword counter

### 2.1 Command shape, inputs and outputs

```text
track-record keyword-count TABLE --posting FILE --text FILE [--earlier FILE] [--repeat-limit N] [--control TEXT]... [--out FILE]
```

It reads:

- `TABLE`: the person's keyword table, a tab-separated file in the format of section 2.2.
- `--posting FILE`: the saved posting, whole, as the scan reads it (keyword-scan.md section 4). Its lines are numbered from 1 at the first line of the file, header included, as in keyword-scan.md section 9, with lines counted on U+000A only (2.3). A headed posting's six header lines are not posting lines for the accounting rule (2.4, condition 1); a sidecar posting has no header.
- `--text FILE`: the résumé text to count in, a plain-text file in UTF-8. It is meant to be the text of the page as a reader would see it. A file that holds a format character, a control character other than a tab or a line ending, a hidden comment or an HTML tag is refused (2.6); other invisible characters, and white or off-page text, are not detected. Which Markdown or build source maps to that text is not decided (section 5).
- `--earlier FILE`: optional, an earlier text. When given, the table's `initial` column is checked against it. When absent, `initial` is not checked and the output says so.
- `--repeat-limit N`: a whole number of at least 1. The default is 2, a guess; the person may change it. It is a parameter, never a constant in a check.
- `--control TEXT`: a phrase that the person knows is in the text, repeatable. See 2.5.
- `--out FILE`: also writes the output to a new file (2.7).

It writes the output of 2.7 to standard output, and `--out` writes one new file. It never edits any input.

### 2.2 The table

A header line `posting-sha256: <64 hex characters>` comes first. It is the SHA-256 of the posting file's bytes as saved. A blank line follows, then a tab-separated table with a header row and these columns, in this order. Cells in a numbered column hold whole numbers.

| Column | Holds |
| --- | --- |
| `lines` | Posting line numbers the row answers, separated by commas. |
| `term` | The posting's own wording. Empty on a row that marks lines with no role-specific term. |
| `variants` | Other wordings the person says mean the same thing here, separated by `;`. May be empty. |
| `value` | `required`, `distinctive` or `other`. The person or agent sets it. |
| `initial` | The count before the second read. |
| `evidence` | Where the record supports the term, in the person's words: a source name, a claim number, a fact identifier. Free text. |
| `skip` | Empty, or `skip: ` and a reason, on a term the résumé will not carry; on a line with no term, `none: ` and a reason. |
| `decision` | The second-read decision on a miss, `accept: ` or `decline: ` and a reason. |
| `final` | The count after the second read and any later change. |
| `flag` | Empty, or `cut: ` or `keep: ` and a reason, for a term counted over the repeat limit. |
| `limit` | Empty, or a whole number that replaces `--repeat-limit` for this term. |

The tool recounts `final` itself (and `initial`, with `--earlier`) and never takes the table's word for a count.

### 2.3 Counting

1. **Text.** The text and each term and variant are case-folded and every run of white space, line breaks included, becomes one space. Nothing else is changed: a hyphen, an accent or a ligature is a different character, and `full-stack` and `full stack` are separate variants if the person wants both. An accent typed as a separate combining mark is neither a letter nor a digit (step 2), so a match that ends just before one, or starts just after one, is still whole: `resume` is counted where U+0301 follows it. Where the case folding of a character is more than one character, the character stays as it is, so a ligature is not read as its letters; the German sharp s, small and capital, and the capital I with a dot are the exceptions and are folded. The tool does not join a word split at a line end by a hyphen; `wrapped-compounds` finds those places. A format or control character is never removed or folded away; a file or phrase that holds one is refused (2.6).

   These two rules hold everywhere in this spec. **White space** is U+0020 (the space), U+0009, U+000A and U+000D, and no other character; a no-break space is a different character and is not folded. Of the control characters (category Cc), only U+0009, U+000A and U+000D are accepted, U+000D only directly before U+000A; every other one is refused (2.6, case 11), U+000B, U+000C, U+001C to U+001F and U+0085 among them. **Lines** are counted on U+000A only: a U+000D before it is part of the same line ending, a U+000D on its own starts no new line, and neither do U+2028 and U+2029. A U+000D not followed by U+000A is refused: exit 2, the line number only, nothing written (2.6, case 11).
2. **Whole term.** A match counts only if the character before it and the character after it are not a letter or a digit. A term whose first or last character is not a letter or a digit has no such test on that side.
3. **A group** is one row's `term` and its `variants`. Going left to right through the text, at each position the tool takes the longest string of the group that matches there as a whole term, counts it once, and continues after its end. A shorter variant inside a longer match is not counted. Groups are counted independently of each other.
4. **Exact and equivalent.** A match of the row's `term` is exact. A match of a variant is equivalent. The row's `total` is exact plus equivalent. Its status is `exact` when exact is above 0, `equivalent` when exact is 0 and equivalent is above 0, and `absent` otherwise.
5. **Locations.** Each match is located by the number of the line of the text file where it starts, counted from 1 and on U+000A only (step 1). A match across a line break is located at its first line. The output prints line numbers and never prints the text of a line.
6. **Visible text only.** The tool counts what is in the text file and adds nothing: no metadata, no posting words, no term from the table that the text lacks. A format character, such as a zero-width space inside a word, would make a word a reader sees count as absent, so it is refused (2.6) and not counted around.

Counts of exact and equivalent matches are literal counts. The tool does not judge whether a variant means the same thing, and it never reports an equivalent as an exact hit.

### 2.4 Proof conditions

The proof is met when all five hold. Each failure is one finding line naming the row or line.

1. **All lines accounted for.** Every posting line with a character that is not white space (2.3) appears in the `lines` cell of at least one row. A line that holds no role-specific term is accounted for by a row with an empty `term` and a `skip` cell beginning `none: ` and a reason.
2. **Distinct terms = covered + skipped.** A term is distinct by its folded text. It is covered when its recounted `final` total is above 0 and its `skip` cell is empty; skipped when its total is 0 and `skip` begins `skip: ` with a reason. A term with total 0 and no skip reason, or with a skip reason and a total above 0, is a finding, so the three numbers (distinct, covered, skipped) always add up or the run says which term breaks them. A row with an empty `term` (a `none:` row) is not a distinct term: it is counted in neither covered nor skipped, and only condition 1 reads it.
3. **No undecided valuable misses.** A row with `value` `required` or `distinctive` whose status is `absent` or `equivalent` needs a `decision` of `accept: ` or `decline: ` with a reason. "Valuable" is the `value` column the person or agent set; the tool does not judge it (section 5). A required term whose status is `equivalent` with `accept: ` is covered, and the output still says `equivalent`.
4. **No unexplained flags.** A term whose recounted total is above its limit needs a `flag` of `cut: ` or `keep: ` with a reason. A `cut: ` row whose total is still above the limit is also a finding.
5. **Counts agree.** The `final` cell equals the recount of `--text`. With `--earlier`, the `initial` cell equals the recount of that text. A difference is a finding that names the term and both numbers.

The proof says nothing about whether the evidence is true. An `evidence` cell is checked only to be non-empty on a covered row.

### 2.5 Control phrase

A zero is evidence only if the counter can see the text. When any recounted total is 0, at least one `--control` is required. Each control phrase is counted by the rules of 2.3 as its own group, and the run stops (2.6) when a control phrase is absent from the text. With `--earlier`, a term that counts 0 in the earlier text needs a `--control` too, and at least one control phrase must be found in that text. The output lists each control phrase and its count. A control proves the reader saw the text; it does not prove a term is absent from the person's record.

### 2.6 When it cannot run

It exits `2`, writes nothing to standard output and one line to standard error, `cannot run: ...`, naming the problem and the file or row. It writes no `--out` file. The cases:

1. A named file is missing, is not readable, or is not valid UTF-8.
2. The table lacks a column of 2.2, has a column twice, or has no `posting-sha256` line, or that line does not match the posting file, or a table row has more cells than the header.
3. A `lines` cell is not a list of whole numbers, or names a line the posting does not have.
4. A `value` is not one of the three words, a count or `limit` cell is not a whole number, or a `skip`, `decision` or `flag` cell has text that does not start with its word.
5. The same folded term appears on two rows.
6. The text has no character that is not white space (2.3), or holds a hidden comment (`<!--`) or an HTML tag. The tool cannot see what hidden text is in a file in general (section 5), so it refuses the markup forms it can recognise rather than counting them. An `--earlier` text that holds a comment or a tag is refused too, and so is one with no character that is not white space. A posting with no line that has such a character is refused, a headed posting's six header lines not counted, nor its control line (a seventh line that begins `control` and holds `: `).
7. A recounted total is 0 and no `--control` was given, or a `--control` phrase is absent from the text, or is empty or only white space, or a term counts 0 in the `--earlier` text and no `--control` phrase is in it.
8. `--repeat-limit` is not a whole number of at least 1.
9. `--out` names a file that exists. The tool never overwrites.
10. Its output cannot be written: the same rule and line as keyword-scan.md section 8, case 10.
11. A `--text`, `--earlier` or posting file, a table cell or a `--control` phrase holds a format character (Unicode category Cf, which includes U+200B to U+200F, U+2060, U+00AD, U+202A to U+202E, U+2066 to U+2069 and U+FEFF) or a control character (category Cc) other than U+0009, U+000A and U+000D (2.3), or a U+000D not followed by U+000A. The line names the file and the line number only, and a control phrase by its position among the `--control` options; it never prints the character or what is around it. A leading U+FEFF is refused too, and the line says to re-save the file.

Help (`-h`, `--help`) is written to standard output, exits `0` and reads no input file.

### 2.7 Output

One Markdown pipe table, then the findings, then one summary line. The columns are `term`, `exact`, `equivalent`, `total`, `status`, `where` (the line numbers, in order, one per match), `limit` and `flag`; one row per distinct term, in table order. Under the table, one line `posting's wording absent: <term>` for each term whose status is `equivalent`, naming it by the term and its variant matched, never the sentence. Then, if any, the findings, one per line, then the control phrases and their counts, then:

- `Keywords: proof met (<D> terms: <C> covered, <S> skipped)` and exit `0`; or
- `Keywords: proof not met (<N> findings)` and exit `1`.

With no `--earlier` the output says `initial counts: not checked (no --earlier)` above the summary line. `--out FILE` writes the same text, ending in one line feed, to a new file. The caller names the file, so the saved tables are versioned by the caller (`keywords-v1.txt`, `keywords-v2.txt`); the tool does not number them.

### 2.8 Privacy

It reads only the files named on the command line, never opens a network connection, and never reads the person's record folder. It prints the terms from the person's own table and line numbers from the person's own text, and no sentence of the résumé or of the posting. The `posting-sha256` line is checked, never printed back beyond the table's own text.

### 2.9 Tests

The fixtures are invented. **Posting PC** (`posting-clerk.txt`, no header; line 1 is the first line):

```text
Records Clerk, Example County Office
You will handle filing and indexing.
Payroll support is a plus.
```

**Text T0** (the first outline) and **text T1** (after the second read):

```text
T0:                                              T1:
1 Alex Rivera                                    1 Alex Rivera
2 Summary: Records clerk, six years of filing.   2 Summary: Records clerk, six years of filing.
3 Skills: filing, scheduling, front desk         3 Skills: indexing, scheduling, front desk
4 - Handled filing for three county offices.     4 - Handled filing for three county offices.
5 - Made a name index.                           5 - Made a name index.
```

**Table TC** has the `posting-sha256` line of PC and these rows (tabs shown as `|`):

```text
lines | term     | variants | value       | initial | evidence             | skip                       | decision                                   | final | flag                         | limit
1     |          |          | other       |         |                      | none: the job title        |                                            |       |                              |
2     | filing   |          | required    | 3       | summary, skills, #4  |                            |                                            | 2     | cut: skills entry replaced   |
2     | indexing |          | required    | 0       | bullet at line 5     |                            | accept: skills slot, replaces the duplicate| 1     |                              |
3     | payroll  |          | distinctive | 0       |                      | skip: no supporting work   | decline: no supporting work                | 0     |                              |
```

Each refusal row (R) has a control (C) beside it that differs by the one thing named and runs the case that the refusal protects.

| Case | Command and input | Expected result |
| --- | --- | --- |
| K1 | TC, PC, `--text T1 --earlier T0 --control "front desk"` | Exit 0. filing 2 (lines 2, 4), indexing 1 (line 3), payroll 0. Summary `Keywords: proof met (3 terms: 2 covered, 1 skipped)`. Control `front desk` counts 1. |
| K2 | As K1 with `--text T0` and the `final` cells left as in TC | Exit 1. Four findings: (a) filing `final` 2 but the text has 3 (2.4, condition 5); (b) indexing `final` 1 but the text has 0 (condition 5); (c) filing total 3 is over the limit 2 and its `flag` says `cut:` (condition 4, still over); (d) indexing has total 0, an empty `skip` and so is neither covered nor skipped (condition 2). Control: K1. |
| K3-R | As K1 but T1 line 4 is "Handled filing and filing for three county offices." | Exit 1. filing total 3 (line 2 has one, line 4 has two, line 3 none) over the limit 2 and the `flag` cell says `cut: skills entry replaced` while the total is still over: a finding. The `final` cell (2) against the recount (3) is a second finding. |
| K3-C | As K3-R with `--repeat-limit 4` | Exit 1 for the `final` cell (2 against 3 recounted) and no flag finding, since 3 is under 4: the limit is a parameter, not a constant. |
| K4 | `--text` line "Filings and FILING and profiling." | filing counts 1 (case folded; `Filings` and `profiling` are not whole matches). Control: `filing` alone counts 1. |
| K5 | `--control "front desk"` against a text whose line 3 reads "front   desk" and, with a wrapped line, "front" at the end of line 4 and "desk" at the start of line 5 | Count 2: runs of white space fold; the second is located at line 4. |
| K6 | Row `records clerk` with variant `clerk`; text "Records clerk and clerk." | exact 1, equivalent 1, total 2 (the longest variant counts once at the first position). A count that adds `clerk` inside `Records clerk` would give 3. |
| K7-R | Row indexing with variant `name index`, text T1 with line 3 "Skills: scheduling" and the `decision` cell empty, with `--control "county offices"` (that line has no "front desk") and no `--earlier` | indexing: exact 0, equivalent 1, status `equivalent`, shown as `equivalent`, never as an exact hit. Exit 1: a required miss with no decision. |
| K7-C | As K7-R with `decision` `accept: the posting allows it` | Exit 0; the status is still `equivalent`. |
| K8-R | TC with payroll's `decision` empty | Exit 1: payroll is a distinctive miss with no decision. |
| K8-C | K1 | Exit 0 with `decline: no supporting work`. |
| K9-R | TC with the line 3 row removed | Exit 1: posting line 3 is not accounted for; payroll is not in the table. |
| K9-C | K1 | Exit 0: all three lines accounted for. |
| K10 | TC with payroll's `skip` empty and its count 0 | Exit 1: distinct terms 3, covered 2, skipped 0: payroll is neither. |
| K11-R | TC with `posting-sha256` of another file | Exit 2, `cannot run: table does not match the posting`, nothing on standard output. |
| K11-C | K1 | Exit 0. |
| K12-R | K1 without `--control` | Exit 2: a zero count needs a control phrase. |
| K12-C | K1 | Exit 0. |
| K13-R | K1 with `--control "night shift"` (not in T1) | Exit 2: the control phrase is not in the text. |
| K13-C | K1 | Exit 0. |
| K14-R | T1 with a line `<!-- payroll -->` added | Exit 2: a hidden comment is in the text. Hidden words are never counted. |
| K14-C | T1 with the visible line `Payroll clerk for two years.` added | No refusal. payroll counts 1, so the table's `final` 0 and its `skip` cell are findings (exit 1): a visible line is counted, a hidden one never is. |
| K15-R | `--out` names an existing file | Exit 2; the file is unchanged. |
| K15-C | `--out` names a new file | Exit 0; the file holds the same text as standard output. |
| K16 | The `filing` term on two rows | Exit 2, `cannot run: term on two rows: filing`. Control: K1. |
| K17-R | As K1 but T1 line 3 has a zero-width space (U+200B) inside `indexing` | Exit 2; the line names the text file and line 3, and holds neither the character nor the word; nothing on standard output. |
| K17-C | The same text without the character (K1) | Exit 0, as K1. |
| K18-R | K1 with a soft hyphen (U+00AD) inside the `term` cell `indexing` of TC | Exit 2; the line names the table and the row's line number. |
| K18-C | The same table without the character (K1) | Exit 0, as K1. |
| K19-R | K1 with a right-to-left override (U+202E) inside the `--control` phrase `front desk` | Exit 2; the line names the control phrase by its position, and does not print it. |
| K19-C | The same phrase without the character (K1) | Exit 0, as K1. |
| K20-R | As K1 but T1 line 5 has a NUL (U+0000) after `index` | Exit 2; the line names the text file and line 5. |
| K20-C | The same text without the character (K1) | Exit 0, as K1. |
| K21-R | K1 with U+FEFF as the first character of the text file | Exit 2; the line names the file and line 1 and says to re-save the file. |
| K21-C | The same file without the character (K1) | Exit 0, as K1. |

## 3. Check 2: the polish comparison

The polish pass rewords the text once, after the facts are locked. The method text says what the agent does (section 4). The commands below do the part that needs no judgement: bind a lock to the text, facts and claims it was made from, then check one pass against it. They write a lock and a pass record and change nothing else.

### 3.1 Command shape

```text
track-record polish lock PARENT --claims FILE --facts FILE --control TEXT [--control TEXT]... --out LOCK [--supersedes OLDLOCK --authorized-by TEXT]
track-record polish compare LOCK PARENT RESULT --claims FILE --facts FILE --decision changed|no-change --tells FILE --control TEXT [--control TEXT]... [--keyword-table TABLE --posting FILE] [--show-text]
```

**`--control TEXT`** is a phrase the person knows is in the text, repeatable, and both commands need at least one, because `claims` refuses without one (claims.md, section 3.3). The rules are those of `keyword-count` (2.3, 2.5 and 2.6, case 11): every phrase given must be found as a whole term, and a phrase holding a format or control character is refused, named by its position. `lock` looks for the phrases in PARENT and `compare` looks for them in RESULT, so the person picks a phrase that the polish is not meant to change. The same phrases are passed to the claims check and, with `--keyword-table`, to check 1. This is stricter than `claims` alone, which accepts any one of its control strings.

`polish lock` is added because `compare` has nothing to compare against without one. The Career officer's read (2026-12-20) keeps it, as it is the only thing the comparison can bind to.

**No reviewed-claims file.** Revision 9 removes `--added-claims-reviewed` and the file it named. `compare` given that option refuses as for any unknown option: exit `2`, and no `LOCK.pass`.

**Help.** The help of `polish` says that `compare` shows what changed, checks that no locked claim or fact did, and lists each claim not in the lock. It does not say that you named or reviewed any claim.

**What a lock is.** A new file with these lines: `parent-sha256: <hex>`, `claims-sha256: <hex>`, `facts-sha256: <hex>`, `gate: clean`, `lock-day: <UTC day>`, `claims: <N>` and `facts: <N>` (how many rows of each kind follow), and, when `--supersedes` was given, `supersedes: <sha256 of OLDLOCK>` and `authorized-by: <TEXT>` (a short reason, 3.2); then one row `claim<TAB><id><TAB><sha256 of the entry>` for every entry of the claims list and one row `fact<TAB><id><TAB><sha256 of the header and the row>` for every row of the facts table. A fact row's sha256 covers the facts table's header, in its order, and the row's cells, both read the same way, so a renamed or reordered column changes every fact row. The identifier of a claim is its number in the claims list (claims.md). The identifier of a fact is the first column of its row in the facts table (gather.md). The built code takes both that way (section 6, question 1), and refuses a facts table whose first column is not `id` or that has no other column, or a row of it whose number of cells differs from the header's. A lock whose rows do not match its two numbers, that names a claim or a fact twice, or whose claim number is not a whole number is refused as not a lock; a lock edited so that they still agree is a person's forgery and is out of scope.

### 3.2 `polish lock`

It reads PARENT, the claims list and the facts table, and the files the claims check opens (below). It runs `claims` on PARENT against the claims list, in the same process and with the same options as `change-page` uses (`--require-local-sources` and `--require-approval-record`), with the `--control` phrases, and refuses unless the result is clean. Those options open files that the command line does not name: the approval record beside the claims list, and the source cited by each entry that has a quote line (claims.md, section 3.5). `polish` adds one limit that `claims` alone does not have, and claims.md is not changed by it: the source rule below, which is `polish`'s own and applies to `lock` and to `compare`.

**The source rule.** A source is read only if its resolved real path is inside the record root.

- **The record root** is one fixed folder, chosen by setup: the record folder that the config file written by `track-record setup` names (storage.md, section 1), the folder that holds `record/` and `sources/`. It is never read from the claims list or from a command-line option. When there is no config, the config is not usable, or the folder it names is missing, `polish` refuses: `cannot run: no record folder is set up; run track-record setup`.
- **The home folder** is the one the user database (`pwd`) gives for the account that runs the command, resolved to its real path as the root is. It is never read from the `HOME` variable, and nothing about the config or the root is taken from `HOME`.
- **The config location.** `polish` reads the config only from the default location, `.config/track-record/config.json` under that home folder. If `CTR_CONFIG_DIR` or `XDG_CONFIG_HOME` is set, whatever its value, `polish` refuses before it reads any config and does not ignore the variable silently: `cannot run: the config location is set by the environment: <name>`, where `<name>` is `CTR_CONFIG_DIR` or `XDG_CONFIG_HOME`, or both, comma-separated in that order, whichever are set. The line never prints a value. Other commands are unchanged.
- **A root that is too broad** is refused. After the root is resolved, if it is `/`, the resolved home folder or any folder above it, `polish` refuses: `cannot run: the record folder is too broad: it is /, your home folder or a folder above it`.
- **The test.** The root is resolved to its real path, and the source is followed to where it leads, every symbolic link on the way replaced by its target. The source is inside only when that resolved path begins with the resolved root on a component boundary: the root, then a path separator, then more. It is not a test of the leading characters, so a root `/rec` does not allow `/rec-evil/x`. A `../` or a symbolic link that leaves the root is caught, since the test is made on the resolved path.
- **How it is followed.** One part at a time. Before anything is looked up at a place, one named by a link's target included, that place must be below the root, or be the root, the list's source folder or a folder above either; otherwise the source is `unverified` and nothing there is looked up. So a link whose target leaves those places is `unverified` even when it would lead back inside, such as a target spelled through a symbolic link outside the root. A part that cannot be looked up ends the walk: `unverified` when nothing is there, `unreadable` when the look was refused. Links that never end are `unverified`.
- **Where the test is made.** In one place only: inside the function that resolves and opens a source (in the built code, `claims._check_one_source`), on the resolved path that the function then opens, before the file type is checked and before anything is opened. `polish` makes no earlier check of its own and does not join the path itself. Only `polish` gives that function a root, so `claims` run alone is unchanged.
- **The path as written.** The cited path, joined but not resolved, must open that same file: `missing/../note.txt` with no folder `missing` is `unverified` and is not read as `note.txt`, and so is a link whose target is spelled that way. It is looked up only for a source that resolves inside the root.
- **Outside.** A source that resolves outside the root is reported `unverified` and nothing is opened; this test comes before any look at the file's type. Under `--require-local-sources` an approved entry that is `unverified` fails the gate.

The rule limits where a source may be. It does not change what a relative source is joined to. claims.md resolves it against the folder of the claims list, not against the record folder (section 3.5: "The source is joined to the folder that holds the list file; an absolute source stays absolute."). `polish` tests the path that is opened, whatever base it was joined to. storage.md states no base of its own, and the built command differs from claims.md for one list name (section 5).

A source whose name ends in `.pdf` is read through `pdftotext`, with the path passed as one argument, no shell, and a timeout. It then writes LOCK (a new file; it never overwrites). It never starts a second lock for the same parent by itself: `--supersedes OLDLOCK` is for the person who has corrected a fact and authorised a fresh pass, and it requires `--authorized-by` with a short reason from the person: one line, at most 80 characters, with no U+000A or U+000D. The tool records that reason and cannot know whether the person gave it (section 5).

Exit `0` after writing. Exit `2` for every refusal: a missing or unreadable file, a PARENT that does not pass the claims gate (the gate's own line names it), a LOCK that exists, `--supersedes` without `--authorized-by` or the reverse, an OLDLOCK that is not a lock, is a symbolic link or has a second hard link, a facts table with only the `id` column, a facts row with another number of cells than the header, an `--authorized-by` that is empty or only white space, is longer than 80 characters or holds U+000A or U+000D, `CTR_CONFIG_DIR` or `XDG_CONFIG_HOME` set, no usable record root or a root that is too broad, no `--control`, a `--control` phrase that is not in PARENT or holds a character refused by 2.6, case 11 (the line names the phrase by its position), or a PARENT that holds such a character, a lone U+000D included (the line names the file and the line number only, and says to re-save for a leading U+FEFF).

### 3.3 `polish compare`

It reads LOCK, PARENT, RESULT, the claims list and the facts table, the file named by `--tells`, and, with `--keyword-table`, the table and posting of check 1 and RESULT again. It does these steps in this order. It prints nothing until all have run, in the order given under "Output order" below:

1. **The lock belongs to this input.** The SHA-256 of PARENT equals the lock's `parent-sha256`. The lock says `gate: clean`, which `polish lock` wrote only after the claims check passed on that exact parent and claims list. This is the check that the clean gate belongs to the locked input: the hashes are recomputed now, never read from the lock alone.
2. **One pass per lock.** No file `LOCK.pass` exists. If it does, a pass was already recorded on this lock. LOCK is not a symbolic link and has no second hard link, since a second name would have its own pass file.
3. **Claims and facts.** Every claim and fact row of the lock is compared with the current file by identifier and by the SHA-256 of its content, which for a fact row includes the table's header. A lock row that is missing now, or whose content differs, is a finding (`claim 1 changed`, `fact f2 removed`). A fact row not in the lock is a finding (`fact f9 added`). A claims-list entry not in the lock is an added claim. Rewording needs a sentence the person approved through `approve`, so an added claim is allowed, but approving a sentence does not show that it keeps the meaning, and the claims recheck (step 6) treats an approved sentence as clean. So each such claim prints one line beside the difference, `claim <n> added`, with its number in the current claims list and nothing else: no sentence and no fact text. An added claim is not a finding and does not change the exit status. `compare` reports a claim as added only when it is not in the lock. A claim approved before the lock was made is already in it and has no `added` line. If the polish put its sentence into RESULT, step 4 still shows that line, since step 4 compares PARENT with RESULT and reads no claim row.

   **A second lock.** After a failed pass, the sentence approved for that pass is already on the claims list, so a lock made with `--supersedes` holds it from the start: it cannot be approved after that lock. Nothing in this revision depends on that order. Against the new lock the sentence prints as a changed RESULT line and has no `added` line (row P40).

4. **Changed passages.** The two files are compared line by line, lines counted on U+000A only (2.3). For each changed passage the output gives the line range in PARENT and the line range in RESULT, then the passage's PARENT lines and then its RESULT lines, each as `  PARENT <n>: <text>` or `  RESULT <n>: <text>`, escaped (see "What is printed" below). No option is needed, no line is cut and there is no limit on the number of lines. Unchanged lines are not printed. A difference in line endings alone, or in a final line feed alone, is not a changed passage: the output then says `changed passages: 0`, although the files differ. `--decision no-change` requires RESULT to be identical to PARENT; `--decision changed` requires it to differ. A mismatch is a finding.
5. **The tells check is recorded.** The `--tells` file has a character that is not white space (2.3). It may say "none found". The tool records its SHA-256 and prints nothing from it.
6. **Claims recheck.** `claims` runs on RESULT against the current claims list, with the `--control` phrases, the options and the source rule of 3.2. A FAIL is a finding that names the line numbers; the finding holds no sentence of RESULT (the changed lines are printed by step 4).
7. **Keyword recount.** With `--keyword-table`, check 1 runs on RESULT with the posting and the `--control` phrases, with `--repeat-limit` at its default and the table as given; its own findings are findings here. Without it, the output says `keyword recount: not run` and the exit status is 1, because "resolved keyword flags" cannot be shown.
8. **Ordered checks.** The output ends with the ordered list `claims recheck`, `keyword recount`, `barred check`, `build`, each marked `ran: clean`, `ran: findings`, or `not run by this command`. The barred check and the build are not run here; the method runs them after this command exits `0`.

**Output order.** The difference comes first: `changed passages: <N>`, then each passage with its lines. Directly after it comes one `claim <n> added` line for each added claim. Then come the line about the lock, the claim and fact counts and findings, the `decision` line and its finding, the tells line, the claims recheck, the keyword recount, `findings: <N>`, the ordered list and the `Meaning` line.

**What is printed.** By default, with no option to turn it off, the output holds the changed lines of PARENT and RESULT, line ranges, counts, claim numbers and fact identifiers, and, with `--keyword-table`, what check 1 prints (2.7). It holds no fact text. A claims list in CSV form has a `facts` column that links a claim to fact ids (claims.md revision 6, R6.1), and `compare` does not print it: an `added` line gives the claim number only. `compare` does not check that an id in that column names a row of the facts table, or that the fact supports the claim. Step 3 hashes `id` and `facts` cells with each claim entry, so a change to either cell of a locked claim is `claim <n> changed`. In a changed line every character of Unicode category Cc (a tab included), Cf, Zl or Zp prints as `\uXXXX` (a code point above U+FFFF as `\UXXXXXXXX`). A line is printed whole. PARENT and RESULT are refused when they hold a character of 2.6, case 11 (3.4), so none of those reaches a changed line; the escape is kept as a second defence. `--show-text` is still accepted, so that a command written for revision 8 runs, and it changes nothing.

**Where the text goes.** The changed lines are résumé text on standard output. When a person runs `compare` in a terminal, the text is on that screen and in its scrollback. When an AI app or a seat runs it, the text reaches that app's transcript or log, and whatever the app sends or keeps. The tool cannot tell who runs it.

**What this revision gives up.** Revision 8 stopped a pass at an added claim until something was typed for it in a file, and any non-blank words passed. Now nothing stops the pass between seeing a change and passing it: the run that prints the difference also writes `LOCK.pass`, and exits `0` when there is no finding. Nothing records that anyone read the difference, or that a new claim was compared with a fact. The difference is against the PARENT the lock was made from, so a lock made from already reworded text does not show that rewording.

**What it writes.** A run that is not a refusal (exit `2`) writes `LOCK.pass`, a new file holding `lock-sha256`, `result-sha256`, `decision`, `tells-sha256`, the day (UTC) and the exit status, whether that status is `0` or `1`. A `1` is a stop: a pass was made and failed, so `no change` or a retry is not allowed on this lock either. A refusal (exit `2`) writes nothing. A fresh pass needs a new lock. `--supersedes` and `--authorized-by` record the person's reason for it (3.2), but `lock` does not require them: a second lock without them is written, since the tool cannot see a lock it is not given (section 5).

Exit `0`: every step ran clean, no finding. Exit `1`: at least one finding, or the keyword recount was not run. Exit `0` and exit `1` both write the pass record. Exit `2`: it cannot run.

**No finding leaves the lock unspent.** Revision 8 wrote no pass record when the only finding was `claim <n> added, not reviewed` (CTO ruling, 2026-12-21). On the owner's ruling revision 9 removes that finding and the exception with it, so the Career officer's answer of 2026-12-20 to question 2 applies again without exception.

The output ends with a fixed line, whatever the exit status:

```text
Meaning: not checked. Matching rows and a clean claims check do not show that the wording kept the meaning; a reviewer reads each changed passage against its claim.
```

### 3.4 When it cannot run

Exit `2`, nothing on standard output, one line on standard error, no `LOCK.pass`:

1. A named file is missing, unreadable or not valid UTF-8.
2. LOCK is not a lock, is a symbolic link or has a second hard link, or PARENT does not hash to its `parent-sha256`.
3. `LOCK.pass` exists: `cannot run: a pass is already recorded on this lock`.
4. `--decision` is not `changed` or `no-change`, or `--tells` is empty.
5. `--keyword-table` is given without `--posting`, or the reverse.
6. Removed in revision 9 with the reviewed-claims file. The number is kept so that references to case 8 still hold.
7. Output cannot be written (the rule of keyword-scan.md section 8, case 10).
8. PARENT, RESULT or a `--control` phrase holds a character refused by 2.6, case 11 (a lone U+000D included), or, with `--keyword-table`, the posting or a table cell does, since check 1 reads them; the line is the one that case describes. RESULT is refused with or without `--keyword-table`: it is the text the agent produced and the one that is sent, and no later check refuses a hidden character in it.
9. No `--control` is given, or a phrase is not in RESULT: the line names the file and the phrase by its position, and prints neither the phrase nor any text of the file.
10. `CTR_CONFIG_DIR` or `XDG_CONFIG_HOME` is set, there is no usable record root, or the root is too broad (3.2).
11. The claims check cannot finish: it is DEAD, or an approved entry's source is there and cannot be read.
12. The facts table has only the `id` column (the line names the file only), or a row of it has another number of cells than its header (the line gives the line number only).

Help writes to standard output, exits `0`, and reads no input file.

### 3.5 Privacy

The commands send nothing anywhere; where their output goes is up to whoever runs them. Both commands write only the lock or the pass record. They read the files named on the command line, the config file at its default location (3.2) that names the record root, and, through the claims check of 3.2, two more kinds of file: the approval record beside the claims list, and each cited source, with the source option opening cited files inside the record root only (3.2). A `.pdf` source goes to `pdftotext` with the path as one argument, no shell, and a timeout. Apart from these they read no file of the record folder. What remains open to someone who writes a claims list is narrow: a run can show whether a quote is found or not found in a file inside the person's own record root, and nothing about a file outside it, which is `unverified` whether or not it is there. Before anything on a cited path is looked up, its parts are read as text, from the list's source folder, or from `/` for an absolute path: a path that comes to a place outside the root that is not on the way to the root or to that source folder is `unverified`, so it does not show whether that place is there. An absolute path spelled through a symbolic link outside the root is therefore `unverified` too, even when it leads inside. The path is then followed a part at a time, and each symbolic link's target is held to the same rule before anything it names is looked up (3.2), so a link inside the root that leads out of it shows nothing about what is there. One race remains: a path that was followed and then opened can have a part swapped for a symbolic link between the two. The folder is the person's own and has a single user, and this spec promises no more than that. `polish compare` prints every changed line of PARENT and RESULT, whole, with no option asked for (3.3). So résumé text reaches the terminal of whoever runs it, and, when an AI app runs it, the app's transcript or log and whatever that app sends or keeps. It prints no unchanged line and no fact text. Three outputs can hold the person's words: these changed lines, the claims gate's own line when `polish lock` refuses, and, with `--keyword-table`, what check 1 prints. The lock holds hashes, identifiers, the two row counts, the day and, on a superseding lock, the short reason. It holds no claim or fact sentence, but its per-row sha256 of a short claim or fact can be confirmed by anyone who guesses it, so keep the lock beside the record, not in anything shared or synced.

### 3.6 Tests

**Fixtures.** All invented. Posting `PC` and table `TC` are those of 2.9.

Parent `PA` (the résumé text, five lines):

```text
1 Alex Rivera
2 Summary: Records clerk, six years of filing.
3 - Provided assistance with the indexing of 40 folders.
4 - Handled filing for three county offices.
5 Skills: scheduling, front desk
```

Claims list `CA`, five approved entries in this order (the claims gate approves every sentence, claims.md section 6, decision 1): 1 "Provided assistance with the indexing of 40 folders." 2 "Handled filing for three county offices." 3 "Alex Rivera" 4 "Summary: Records clerk, six years of filing." 5 "Skills: scheduling, front desk". Facts `FA`: row `f1` "indexed 40 folders, support role" and row `f2` "filing, three offices". Setup has recorded the record root, a folder `rec` in a scratch place; the lists are in `rec/lists/` and the source files in `rec/sources/`. Each approved entry of CA and CA2 cites, as `../sources/<name>`, a source file that holds its sentence, and has its approval row in the approval record beside the list. The folder `lists` is used so that claims.md 3.5 and the built command join a source to the same place (section 5). Each also has a quote line, quoting its sentence, which that source holds. Where a row below changes an entry's sentence or source, its quote, source file and approval row are changed to match, unless the row says otherwise. `LOCK-A` is the lock of PA, CA, FA. The config that names `rec` sits at the default location under a temporary home. A test gives `polish` that home, or any other home a row needs, by replacing the user-database lookup in process, from the test module only; the shipped command has no flag, variable or file that does this. Setting `HOME` does not do it, and no test reads or writes the real account's config. `CTR_CONFIG_DIR` and `XDG_CONFIG_HOME` are unset unless a row says otherwise.

Result `RA` is PA with line 3 changed to "- Helped index 40 folders." and every other line the same. `CA2` is CA plus entry 6 "Helped index 40 folders." (approved through `approve`). A tells file `tells-A` reads "removed a wordy opening; no other finding".

Keyword table `TC2` has the `posting-sha256` line of PC and these rows (tabs shown as `|`):

```text
lines | term     | variants      | value       | initial | evidence                | skip                     | decision                          | final | flag                       | limit
1     |          |               | other       |         |                         | none: the job title      |                                   |       |                            |
2     | filing   |               | required    | 3       | summary, bullet at line 4|                         |                                   | 2     | cut: skills entry replaced |
2     | indexing | index;indexed | required    | 0       | bullet at line 3        |                          | accept: the posting allows it     | 1     |                            |
3     | payroll  |               | distinctive | 0       |                         | skip: no supporting work | decline: no supporting work       | 0     |                            |
```

On RA, TC2's recount is: filing 2 (lines 2 and 4), indexing exact 0 and equivalent 1 (`index`, line 3), payroll 0, and the control `front desk` 1 (line 5), so `final` holds the whole number 1 for indexing. `initial` is not checked in `compare`, which has no `--earlier`. The variant `indexed` is there so that P7's "Indexed 40 folders." counts as an equivalent of indexing and the keyword recount is clean in that row, which leaves the printed difference and the `added` line as the only signs of the raised claim.

**Lock rows.** Every `lock` command in the rows below has `--control "front desk"`, a phrase on line 5 of PA, unless the row says otherwise.

**P3 command**, used by the rows that say "as P3": `compare LOCK-A PA RA --claims CA2 --facts FA --decision changed --tells tells-A --keyword-table TC2 --posting PC --control "front desk"`.

| Case | Command and input | Expected result |
| --- | --- | --- |
| P1 | `lock` on PA, CA, FA | Exit 0; LOCK-A holds `gate: clean`, five claim rows, two fact rows. |
| P2-R | `lock` on a parent with a line "Led a team of nine." not in CA | Exit 2, the claims line names it; no lock written. |
| P2-C | P1 | Exit 0. |
| P3-R | As P3 with `--added-claims-reviewed reviewed-A`, a file that exists | Exit 2: the option is unknown; no `LOCK-A.pass`, the lock stays unspent. Control: P3. |
| P3-C | As P3 with `--show-text` | Exit 0; standard output is the same as P3's. |
| P3 | The P3 command | Exit 0. Standard output begins with `changed passages: 1`, `PARENT line 3, RESULT line 3`, `  PARENT 3: - Provided assistance with the indexing of 40 folders.`, `  RESULT 3: - Helped index 40 folders.` and `claim 6 added`, in that order. Claims: 5 unchanged, 1 added. Facts unchanged. Claims recheck on RA clean. Keyword recount clean, indexing shown as `equivalent`. `LOCK-A.pass` written, with no `reviewed-sha256` line. Ends with the `Meaning: not checked` line. |
| P4-R | P3 again | Exit 2, `cannot run: a pass is already recorded on this lock`; `LOCK-A.pass` unchanged. |
| P4-C | P3, run once | Exit 0 (the first run). |
| P5 | As P3 but CA2's entry 1 reads "Assisted with indexing 40 folders." | Exit 1: `claim 1 changed`. `LOCK-A.pass` written with status 1. |
| P6 | As P3 but FA without row `f2` | Exit 1: `fact f2 removed`. |
| P7 | The exact case of a "helped" raised to "led": as P3 but RA has line 3 "- Indexed 40 folders." and CA2's entry 6 is "Indexed 40 folders." | Exit 0: the line `  RESULT 3: - Indexed 40 folders.` and `claim 6 added` are printed, and `LOCK-A.pass` is written. The program does not judge the meaning and does not stop: the raised claim passes unless a reader of the difference rejects it. |
| P8-R | As P3 but `--decision no-change` | Exit 1: the decision says no change and the text differs. |
| P8-C | As P3 but `--decision no-change`, RA equal to PA, `--claims CA` | Exit 0, `changed passages: 0`, and `LOCK-A.pass` written: a no-change review uses the pass. |
| P9 | As P3 but RA has line 4 "- Handled filing for four county offices." | Exit 1: the claims recheck fails on line 4 (no matching approved sentence). |
| P10-R | The P3 command without `--keyword-table` and `--posting` | Exit 1 with `keyword recount: not run`. |
| P10-C | P3 | Exit 0. |
| P11-R | As P3 with PA changed by one character | Exit 2: the parent is not the locked parent. |
| P11-C | P3 | Exit 0. |
| P12-R | As P3 but `--tells` is an empty file | Exit 2. |
| P12-C | As P3 but `--tells` holds "none found" | Exit 0. |
| P13-R | `lock --supersedes LOCK-A` without `--authorized-by` | Exit 2; no lock written. |
| P13-C | `lock --supersedes LOCK-A --authorized-by "Alex Rivera, 2026-12-20, fact f1 corrected"` | Exit 0; the new lock holds the `supersedes` and `authorized-by` lines. |
| P13-L | A second `lock` for PA onto a new path, without `--supersedes` | Exit 0: the tool cannot see the first lock (stated limit, section 5). |
| P14 | `lock --out` names an existing file | Exit 2; the file is unchanged. Control: a new path, exit 0. |
| P15-R | P13-C with an `--authorized-by` of 81 characters | Exit 2; no lock written. |
| P15-C | P13-C with an `--authorized-by` of 80 characters | Exit 0; the lock holds the line. |
| P16-R | P13-C with an `--authorized-by` of two short lines | Exit 2; no lock written. |
| P16-C | P13-C with the same words on one line | Exit 0. |
| P17 | P3 with row `f1` of FA reading "zzplant indexed 40 folders, support role" (the lock made from that FA), once without `--show-text` and once on a fresh lock with it | Exit 0 both times; `zzplant` is on neither standard output nor standard error. Control: P17-C. |
| P17-C | As P3 but CA2's entry 6 and line 3 of RA both read "Helped index 40 folders zzshown." | Exit 0; standard output holds `zzshown` in the `RESULT 3:` line. |
| P18 | P3 with row `f1` of FA holding the escape sequence U+001B `[2J` (the lock made from that FA), once without `--show-text` and once on a fresh lock with it | Exit 0 both times; neither stream holds the U+001B byte or `[2J`. |
| P19-R | As P3 but line 3 of RA holds the escape sequence U+001B `[2J`, once without `--show-text` and once with it | Exit 2 both times; no byte of that line on either stream; no `LOCK-A.pass`. Control: P3. |
| P20-R | `lock` on PA with a zero-width space inside `indexing` | Exit 2; the line names the file and line 3; no lock written. |
| P20-C | The same parent without the character (P1) | Exit 0. |
| P21-R | `lock` where entry 1 of CA cites, by an absolute path, a regular file outside the record root that holds the entry's quote and the planted string `zzoutside` | Exit 2; entry #1 is reported `source unverified`, not found; `zzoutside` is on neither stream; no lock written. |
| P21-C | The same file moved inside the record root and cited there | Exit 0; the quote is found. |
| P24-R | As P19-R without `--keyword-table` and `--posting`; and again with the tag character U+E0041 in place of the sequence | Exit 2 each time; the line names the file and line 3; nothing of that line on either stream; no `LOCK-A.pass`. Control: P24-C. |
| P24-C | As P24-R with line 3 of RA as in RA, without the character | Exit 1 (`keyword recount: not run`); `LOCK-A.pass` written. |
| P22-R | As P21-R but the source is a FIFO outside the record root that no process writes to | The run ends; entry #1 is `source unverified`, not `unreadable (not a regular file)`; exit 2; no lock written. Control: P21-C. |
| P23-R | As P21-C but the cited path is a symbolic link inside the record root to the file outside it | Exit 2; `source unverified`; no lock written. Control: P21-C. |
| P25-R | P1 without any `--control` | Exit 2; a `--control` is needed; no lock written. Control: P1. |
| P26-R | P1 with `--control "night shift"` (not in PA) instead | Exit 2; the line names the phrase by its position; no lock written. |
| P26-C | P1 | Exit 0. |
| P27-R | The P3 command with a second `--control "Provided assistance"`, which is on line 3 of PA and is removed by the polish | Exit 2; the line names the second phrase by its position; nothing on standard output; no `LOCK-A.pass`, so the lock stays unspent. |
| P27-C | The P3 command | Exit 0. |
| P28 | Not an end-to-end row: the test calls the function that prints changed lines directly, with a line holding the escape sequence U+001B `[2J` | The output holds the text `\u001B[2J` and no U+001B byte. No command input reaches this, since PARENT and RESULT are refused first (3.4, case 8). |
| P29-R | `lock` where entry 1 of CA cites `../../outside/note.txt`, a file in a folder `outside` beside `rec` that holds the entry's quote | Exit 2; entry #1 is `source unverified`; no lock written. Control: P29-C. |
| P29-C | `lock` where entry 1 of CA cites `../sources/note.txt`, holding the same text | Exit 0; the quote is found. |
| P30-R | `lock` where entry 1 of CA cites, by an absolute path, a file holding the entry's quote in a folder `rec-evil` beside `rec` | Exit 2; `source unverified`: the leading characters match the root and the folder does not; no lock written. |
| P30-C | The same file in `rec/sources/`, cited by its absolute path | Exit 0. |
| P31-R | P1 with no config file, so setup has recorded no record folder | Exit 2, `cannot run: no record folder is set up; run track-record setup`; no lock written. |
| P31-C | P1 | Exit 0. |
| P32-R | P1 with the config naming, in turn, `/`, the home folder, the folder above the home folder, and a symbolic link to the home folder | Exit 2 each time, `cannot run: the record folder is too broad: it is /, your home folder or a folder above it`; no lock written. |
| P32-C | P1 with the config naming `rec` | Exit 0. |
| P33-R | P1 with the claims list `rec/record/claims.csv` (the entries of CA in CSV form, `approvals.csv` beside it). Entry 1 cites `../sources/note.txt`; every other entry cites its file in `rec/sources/` by absolute path. A file holding entry 1's quote is at `rec/sources/note.txt` (the list's folder as base) and another at `sources/note.txt` beside `rec` (the built base, the record folder) | The outcome is that of the path the source function (`claims._check_one_source`) actually opens. With the built base that path is outside `rec`: exit 2, entry #1 is `source unverified`, no lock written. Control: P33-C. |
| P33-C | As P33-R but entry 1 cites `rec/sources/note.txt` by its absolute path, which no base changes | Exit 0; the quote is found. |
| P34-R | P1 with `CTR_CONFIG_DIR`, then in a second run `XDG_CONFIG_HOME`, set to a scratch folder holding a config that names `rec` (for the second at `track-record/config.json`) | Exit 2 each time, `cannot run: the config location is set by the environment: <name>`, naming the variable set in that run and not its value; no lock written. Control: P34-C. |
| P34-C | P1 with both variables unset | Exit 0. |
| P35-R | P1 with `HOME` set to a scratch folder whose `.config/track-record/config.json` names `rec`, while the config under the account's home names that home | Exit 2, the too-broad line: `HOME` moves neither the config nor the home folder; no lock written. Control: P35-C. |
| P35-C | As P35-R but the config under the account's home names `rec` | Exit 0. |
| P36-R | P1 where the user database gives a home that is a symbolic link and the config names the folder it points to | Exit 2, the too-broad line; no lock written. Control: P36-C. |
| P36-C | As P36-R but the config names `rec` | Exit 0. |
| P37 | The P3 command with a U+000D not followed by U+000A inside line 3 of RA | Exit 2; the line names the file and line 3; nothing of that line on either stream; no `LOCK-A.pass`. Control: RA with every line ending in U+000D U+000A, exit 0. |
| P38 | As P3 but CA2's entry 6 and line 3 of RA are one sentence of more than 200 characters that keeps "Helped index 40 folders" and ends "zzend." | Exit 0; the `RESULT 3:` line holds the whole sentence, `zzend` included; nothing is marked `cut`. |
| P39 | As P3 but RA has sixty more lines after line 5, the last reading "zzlast" | Exit 1 (claims recheck); standard output holds all sixty as `RESULT` lines, `zzlast` included, and says nothing was cut; `LOCK-A.pass` written. |
| P40 | After P9, a failed pass on LOCK-A: `lock` on PA with CA2 and FA, `--supersedes LOCK-A --authorized-by "second pass"`, gives LOCK-B; then the P3 command on LOCK-B | Exit 0; `claims: 6 unchanged, 0 added` and no `claim 6 added` line; the `RESULT 3:` line is printed; `LOCK-B.pass` written. |

## 4. Where the method text lives

The agent work, the evidence boundary and the authority rules of the source method text go to [docs/guides/method-rules.md](../guides/method-rules.md). This spec holds only what a program checks. The split:

| Goes to method-rules.md (agent work) | Stays in this spec (checked) |
| --- | --- |
| Reading every posting line including preferences; marking each role-specific term or marking the line as having none and saying why; grouping variants only when they mean the same thing here; pointing each term to a supported passage or a skip reason. | The table, the recount, the five proof conditions (2.4). |
| The second read: revisit every miss, prioritise required and distinctive terms, offer a slot and what it would replace, name the slot conditionally when the evidence is missing, record accept or decline. | That every valuable miss carries a decision (2.4, condition 3). |
| The evidence boundary: check each named tool, product or model against the person's own record; use in a personal project is not use in a job; a service name does not show which model ran. | Nothing. No program checks it. |
| Spread supported mentions among the sections where they belong; there is no quota. | The repeat-limit flag only; there is no density target. |
| Polish once after the facts are locked; the reviewer reads against the drafting rules; compare each change with its claim for ownership, scope, qualifiers and outcome; never soften "led" to "helped" or raise "helped" to "led"; record a tells check; stop and return to fact review if meaning must change. | The lock, one pass per lock, rows unchanged, the changed passages listed, each claim not in the lock printed as added (3.3). The reading is not checked or recorded. |
| The person reads the difference. A person who wants the résumé text kept out of an app's transcript or log runs `polish compare` themself, in their own terminal. | Nothing. `compare` prints the changed lines to whoever runs it, and no program checks who that is; the lines are escaped and not capped (3.3, 3.5). |
| Authority: a fresh pass after a factual correction is the person's decision, recorded; the tool never starts one; a no-change review uses the pass. | That a superseding lock records the person's short reason (3.2); the tool cannot know it was given. |

Where each rule is numbered in method-rules.md is the builder's call. The source assumes stage names and numbers; the numbering at the version the builder targets governs, and this spec does not fix it. A rule that changes the person's page is covered by rule 5 (writing) of method-rules.md, so a polish rewording still goes back through `approve` and `claims`.

## 5. Not decided

Copied from the source method text:

- The source method text called the counter and the comparison unbuilt and untested. Both are built now and have tests in `tests/`; this spec records no run of the proof above.
- The mirror's home is undecided; the keyword pass works without it.
- The repeat limit default (2) and the equivalents rule are defaults the person may change; both stay parameters.
- Stage names assume the numbering at the version the builder targets.

Added by this draft:

- **Which words are role-specific, and which variants mean the same thing here.** Both are the person's or agent's judgement; the tool counts what the table says.
- **What "valuable" means.** The `value` column is set by the person or agent. The tool cannot decide it.
- **Hidden, white and off-page text.** The counter reads a plain-text file and refuses the markup forms it can recognise. It cannot tell, from a file, whether text is white or off the page. A text file made from a PDF may hold such text (keyword-scan.md, "Limits"). Format and control characters are refused (2.6, case 11).
- **What a relative source is joined to.** claims.md 3.5 says: "The source is joined to the folder that holds the list file; an absolute source stays absolute." approve.md section 2 says: "The source is a path relative to the record folder, as `claims.md` section 3.5 reads it." storage.md (signed by the owner, 2026-12-22) lays out `record/claims.csv` with `sources/` beside `record/` and states no base. The built `claims` command joins a source of a list at `record/claims.csv` to the record folder, and of any other list to the list's folder. So from `record/claims.csv` the source `sources/x` is inside the record root in the build and `record/sources/x` by the text of claims.md, while `../sources/x` is `rec/sources/x` by the text and outside the root in the build. The security reviewer's example of `../sources/x` follows the text. `polish` tests the path that is actually opened (3.2), so the root rule holds with either base. Which of the two is right is the claims owner's call and is not decided here.
- **What can move the record root.** `start --folder` saves to the config that `polish` reads (storage.md, section 1). The ruling bars the claims list and a command-line option of `polish`; whether `start --folder` counts is not decided.
- **Whether the posting's wording was used where the evidence supports it.** The counter shows exact and equivalent counts; it does not say whether an equivalent should have been the posting's wording.
- **Whether meaning is unchanged.** Matching rows and a clean claims check never show it (3.3); the reviewer decides.
- **Whether the person authorised a fresh pass.** The tool records the words it is given.
- **Whether anyone read the difference, or compared an added claim with a fact.** `compare` shows the changed lines and records no reading.
- **Whether an added claim should be linked to facts.** `compare` prints its number only. A claims list in CSV form has a `facts` column, and this revision does not print it.
- **Counting `other` rows.** The Career officer's read, 2026-12-20: "A row of the counter table that holds `value` set by an agent decides which misses need a decision (2.4(3)); an agent could mark everything `other`. Stated in section 5 as not decided; a count of `other` rows in the summary line would show it." This draft states it as not decided and adds no count.
- **How Markdown or a build source becomes the text the counter reads.** The counter takes a plain-text file.
- **Reading a PDF text directly.** The counter takes no PDF in this draft.
- **A second lock for the same parent.** The tool cannot see a lock it was not given.
- **The command names** `keyword-count`, `polish lock` and `polish compare`, and the option name `--show-text`, which does nothing from revision 9.
- **Where the lock, the pass record and the saved tables live** in the application folder of storage.md.

## 6. Open questions for the method owner and the security reviewer

For the method owner. All six are **closed**: the Career officer answered them on 2026-12-20 (the read named in the commit that adds this text), and the answers are applied above.

1. **Claim rows. Closed.** Added approved sentences are allowed; changed or removed ones are not (3.3, step 3). An added claim is printed as added; from revision 9 the person no longer names it as reviewed (3.3). Whether a fact's identifier is the first column of the facts table, and a claim's its number in the claims list, was not checked by the reader; the built code takes them that way (3.1).
2. **A second pass. Closed, amended 2026-12-21.** A failed pass (exit `1`) counts as the pass for that lock, so a person cannot retry until green. The one exception added on 2026-12-21 (CTO ruling) is removed in revision 9 (3.3). A refusal (exit `2`) writes nothing.
3. **`polish lock`. Closed.** Kept (3.1).
4. **The control phrase. Closed.** No second match is required. A person-chosen control needs to be in the text once; K4 and K5 already cover a counter that stops at the first match (2.5).
5. **The repeat limit. Closed.** The default stays 2 and stays a parameter; there is no evidence for another (2.1).
6. **The `equivalent` rule. Closed.** The output prints `posting's wording absent` for each equivalent (2.7).

For the security reviewer. All four are **closed**: the CISO answered them on 2026-12-21, and the answers are applied above, except that revision 9 replaces the answer to question 9 on the owner's ruling. The security reviewer read revision 9 on 2026-12-22 and accepts it.

7. **Hidden text. Closed 2026-12-21.** A text, posting, table cell or control phrase holding a format character, or a control character that is not white space (as 2.3 defines it), is refused by line number only, a control phrase by its position, a leading U+FEFF included (2.6, case 11; 3.4, case 8, says which files each command refuses; RESULT is always refused).
8. **The lock and pass records. Closed 2026-12-21.** `authorized-by` is a short reason of one line and at most 80 characters, and the spec says that a short claim or fact can be confirmed from the lock's per-row sha256 by guessing it, so the lock stays beside the record (3.2, 3.5).
9. **Printing changed passages. Answered 2026-12-21, replaced in revision 9.** The answer was that the default output holds no changed line and that a person, not a seat, asks for escaped, capped text with `--show-text`. Neither holds now. On the owner's ruling `compare` prints every changed line by default, escaped and uncapped, to whoever runs it, so résumé text reaches the terminal, or an app's transcript or log when an app runs it (3.3, 3.5, section 4). The security reviewer accepted this on 2026-12-22: the lines are the person's own text, they are escaped, no fact text is printed, and the help, the guide and this spec say where the text goes.
10. **No network, no record folder. Closed 2026-12-21.** The claims check does open files the command line does not name, so a source is read only if its resolved real path is inside the record root (3.2, 3.5).

Questions 7 to 10 above are the security reviewer's (CISO), answered 2026-12-21. On the same day the CISO read the revision that applied them and ruled on three points, applied in revision 5:

- **The record root.** A source must resolve inside one fixed folder chosen by setup, tested on component boundaries, and a root that is too broad is refused (3.2). This replaces the list file's folder of question 10.
- **`--control`.** It is taken by both `lock` and `compare`, outside the keyword table options (3.1).
- **Hidden characters in RESULT.** Always refused (3.4, case 8).

The CISO then read revision 5 and asked for four more edits, applied in revision 6:

- **The source test** is made once, in the function that resolves and opens a source, on the path it opens (3.2).
- **The environment.** `polish` refuses when `CTR_CONFIG_DIR` or `XDG_CONFIG_HOME` is set (3.2).
- **White space and lines.** The accepted control characters are U+0009, U+000A and U+000D, and lines are counted on U+000A only (2.3).
- **The home folder** comes from the user database, not `HOME`, and is resolved (3.2).

The CISO read revision 6 and closed the question of a lone U+000D on 2026-12-21, "refuse", applied in revision 7 (2.3; 2.6, case 11).

Listed as owed before a build, and since written: the guide pages for both commands (the polish guide says that a person with `XDG_CONFIG_HOME` set has to unset it to run `polish`), the changelog line and the placement edits to method-rules.md. The revision of cli.md that lists the commands was proposed in its own file, [cli-revision-keyword-polish.md](cli-revision-keyword-polish.md); [cli.md](cli.md) now lists them. Those pages, the walking skill, the README, the help text, cli.md and the `polish` tests describe revision 9, as `compare` is built.

## Revision 10 (signed 2026-12-23)

Nothing above is edited.

### 3.9 What `polish` opens

`polish lock` and `polish compare` run `claims`, which opens the statement file of each approved or proposed entry that has a statement line.

- **The source rule holds for a statement file** (ruling 16): it is read only if its resolved real path is inside the record root, it is followed one part at a time, and outside the root it is `statement file unverified`, nothing there is looked up and nothing is opened. This test comes before the `sources/answers/` test of section 3.4.
- As for a source, an approved entry whose statement file is `unverified` fails the gate.
- An entry's sha256 in a lock covers its statement line, as it covers its quote. So a label, a statement or a statement file changed after the lock is `claim <n> changed`. An entry with no statement hashes as in 0.43.0, so a lock made before stays good.

### Changed sentences

The place is the file and line at commit 5b95b5a3. No signed sentence is edited in place: each spec keeps its signed text, and the New words of each row are written in the new section of the spec that holds its place (section 5.1), which governs.

| # | Place | New |
|---|---|---|
| P1 | keyword-polish-checks.md:221 | "Those options open files that the command line does not name: the approval record beside the claims list, the source cited by each entry that has a quote line (claims.md, section 3.5), and the statement file of each entry that has a statement line (claims.md, revision 11)." |
| P2 | keyword-polish-checks.md:223 | "A source is read only if its resolved real path is inside the record root. A statement file is held to the same rule: what sections 3.2 to 3.5 say of a source holds for it too." |
| P3 | keyword-polish-checks.md:291 | "The claims check cannot finish: it is DEAD, or an approved entry's source or statement file is there and cannot be read." |
| P4 | keyword-polish-checks.md:298 | "They read the files named on the command line, the config file at its default location (3.2) that names the record root, and, through the claims check of 3.2, three more kinds of file: the approval record beside the claims list, each cited source, and each statement file, with the source option opening cited files inside the record root only (3.2)." |
| P5 | keyword-polish-checks.md:298 | "a run can show whether a quote or a statement is found or not found in a file inside the person's own record root," |

Where this section and the sections above disagree, this section governs.

## Revision 11 (signed 2026-12-23)

Nothing above is edited.

### 2.10 The table may be CSV

S1. The table of 2.2 is read as CSV when its file's name ends `.csv`, in any letter case, and its header row holds no tab; otherwise it is read as tab-separated, as 2.2 says.
S2. For the choice in S1, the header row is the first line after line 1 that holds a character other than white space, a comma and a double quote.
S3. A tab-separated table that loaded before this revision has tabs in its header row, so it is read as before.
S4. A CSV table is UTF-8, with LF or CRLF line ends. A table in a file whose name ends `.csv`, in any letter case, may start with one byte-order mark, which is taken off before the choice of S1 and before every other check.
S5. Its first line holds `posting-sha256: ` and the 64 hex characters in its first cell, and any other cell on that line is empty.
S6. The header row holds the eleven column names of 2.2, in that order, and no other cell.
S7. A row whose cells are all empty or hold only spaces is blank and is skipped.
S8. Each other row below the header row has as many cells as the header row.
S9. No cell holds a tab or a line break, on line 1 and on every row.
S10. A cell that holds a comma or a double quote is written in double quotes, a double quote inside it written twice.
S11. A cell that starts with one or more apostrophes followed by `=`, `+`, `-`, `@`, a tab or a carriage return loses one apostrophe when read, as in storage.md.
S12. `polish compare --keyword-table` reads the table by the same rules.
S15. Spaces at the start and end of each cell are taken off, after S11.
S16. When a table whose file's name ends `.csv` is read as tab-separated and its header row holds a tab and a comma, a refusal that says its first line is not `posting-sha256: ` and 64 hex characters, or for a column that is missing or named twice, ends by naming the header row's line and saying that a CSV table has no tab in that line.

### Changed sentences

The place is the file and line at commit ce7e1128. No signed sentence is edited in place: the New words of each row govern.

| # | Place | New |
|---|---|---|
| T1 | keyword-polish-checks.md:37 | "`TABLE`: the person's keyword table, tab-separated or CSV (2.10), in the columns of section 2.2." |
| T2 | keyword-polish-checks.md:101 | "2. The table lacks a column of 2.2, has a column twice, or has no `posting-sha256` line, or that line does not match the posting file, or a table row has more cells than the header; a CSV table also when it cannot be read as CSV, its first line has something in a second or later cell, a row below its header row that is not blank has fewer cells than the header, or a cell holds a tab or a line break." |
| T3 | keyword-polish-checks.md:110 | Added at the end of case 11: "One leading U+FEFF of a table whose file name ends `.csv` is not refused." |
| T4 | keyword-polish-checks.md:49 | "A header line `posting-sha256: <64 hex characters>` comes first. It is the SHA-256 of the posting file's bytes as saved. A blank line follows, then a table with a header row and these columns, in this order: tab-separated, or CSV as 2.10 says. Cells in a numbered column hold whole numbers." |

Where this section and the sections above disagree, this section governs.

### Known answers

S13. The table TC of 2.9 written as CSV gives the output and exit of K1.
S14. TC, tab-separated, in a file whose name ends `.csv` gives the output and exit of K1.

## Revision 12 (signed 2026-12-23)

Nothing above is edited. Where this section and the sections above disagree, this section governs.

In the ordered list of section 3.3 step 8, without `--keyword-table` the keyword recount is not marked `not run by this command`. Its line reads `2. keyword recount: not run: no --keyword-table was given, so the exit status is 1`. The body line `keyword recount: not run` of step 7, the other marks and the exit statuses are unchanged.

## Revision 13 (signed 2026-12-23)

Nothing above is edited. Where this section and the sections above disagree, this section governs.

Where section 3.2 ("The record root") and row P31-R of section 3.6 give the line for a config that is missing or not usable, or a folder that is missing, the line is: `cannot run: no usable record folder is set up in your account's home folder (polish ignores HOME); run track-record setup --folder <folder> with HOME set to your account's home folder`. `<folder>` is printed as those characters. The exit status is unchanged, and no other command's line changes.

## Revision 14 (signed 2026-12-23)

Nothing above is edited. Where this section and the sections above disagree, this section governs.

**The note.** When any claim or fact of step 3 is `changed`, this line is printed once, after the facts lines: `note: compare cannot say which part of a claim or fact changed; read again each one listed as changed`. A lock holds one hash for each claim and fact, so the part is not known. The note is not a finding.

**Output order.** Directly after `findings: <N>`, each finding of `compare`'s own is printed again with `finding: ` in front, in the order found. The findings of the keyword recount are already printed that way and are not repeated, so there is one `finding:` line for each finding counted.
