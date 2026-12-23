# Keyword scan: behaviour spec

Status: accepted.
Date: 2026-10-22.

`<cli>` is the command name until it is settled.

## 1. Purpose

Show which terms a batch of job postings ask for that the user's own copy never uses, and, from the citation release on, the posting line each one came from.

## 2. Scope

In:
- reading a folder of stored postings;
- reading a term table;
- reading one or more copy files (plain text, Markdown, or TypeScript source holding résumé text);
- three modes: `demand`, `coverage` and `report`;
- the posting file format, which the posting fetch tool writes and this tool reads;
- from the citation release: the posting-line citation, in text and machine-readable output.

Out:
- fetching postings (the posting fetch tool's job);
- rewriting, suggesting or ranking copy;
- any keyword density or score target;
- network access of any kind.

## 3. Releases

- **The parity release.** Reproduces the behaviour in sections 4 to 9 exactly. The known answers in section 11 are its tests. It has no citation output.
- **The citation release (next, after parity passes).** Adds the citation (section 10). The citation is additive: it never changes a line that the parity release prints, or its order. The parity comparison ignores it.

## 4. Inputs

### 4.1 Postings folder

Every file directly in the folder whose name ends in `.txt` is one posting. Sub-folders are not read. The suffix match is case-sensitive, so `.TXT` is not read. A name that starts with a dot is read like any other. Sidecar files (`.meta.json`) are never postings.

Postings are read in file-name order: plain character order by code point, case-sensitive, so `B.txt` comes before `a.txt`. A posting is either a headed file (4.2) or a raw file with a sidecar (4.3).

### 4.2 Headed posting file

A headed posting file has:
1. **Six header lines,** in this order, each written as `key: value` with exactly one colon-space separator and a non-empty value:
   - `source_url`
   - `api_endpoint`
   - `fetched_at`
   - `http_status`
   - `sha256`
   - `bytes`
2. **An optional seventh line**, the control line. A seventh line is a control line when it starts with the letters `control` and contains a colon-space anywhere. `control: x`, `controller: x` and `control: ` with an empty value all qualify. A seventh line that starts with `control` but has no colon-space, such as `control:x`, is body text, and the body's hash then has to cover it. When a control line is present, one blank line may follow it, and that blank line also belongs to the header.
3. **The body:** everything after the header.

The file is read as UTF-8 text, with every line ending translated to a single line feed. The `sha256` value must equal the SHA-256 of the body, encoded as UTF-8, with lines joined by single line feeds and nothing added at the end. The body must contain at least one character that is not whitespace. So a file of exactly seven lines whose seventh is a control line has an empty body (section 8, case 3). The `bytes` value must be present and non-empty, but the parity release does not compare it to the body (section 12, decision 3).

Only the body is searched for terms. Header lines, including the control line and the blank line after it, never count toward hits, even when a value such as a `source_url` slug contains a term.

A file that is not valid UTF-8 cannot be read (section 8, case 8). A headed file that starts with a byte-order mark fails as a malformed header (section 8, case 2), because its first key is then not `source_url`.

Example. The body has no line feed after its last line:

```text
source_url: https://example.com/jobs/example-a
api_endpoint: https://example.com/api/jobs/example-a
fetched_at: 2026-01-15T09:00:00Z
http_status: 200
sha256: 7d2961bb63a0934815529950556722eac09f95910c6c0cf6e0391a6948adac7d
bytes: 114
Senior Engineer, Example A
You will build agents and evals in Python.
Experience with a knowledge graph is a plus.
```

### 4.3 Raw posting with a sidecar

When a file named `<posting>.txt.meta.json` sits beside `<posting>.txt`, the sidecar is used and the posting has no header. The sidecar is a JSON object:
- `format` is exactly `raw-posting-with-sidecar`;
- `source_url` is a string on the secure web scheme;
- `bytes` is an integer;
- `sha256` is a string.

The whole posting file must have exactly `bytes` bytes and that SHA-256, both computed over the file's bytes exactly as stored, with no line-ending translation, so `wc -c` and `shasum -a 256` on the file reproduce them. Its text must contain a character that is not whitespace. The whole file is the body.

### 4.4 Term table

A tab-separated file with a header row and these columns:
- `family`: the name the output prints;
- `pattern`: a pattern in Python's regular-expression syntax, matched without regard to case;
- `note`: may be empty.

A family can have several rows; each row adds one variant. Families keep the order in which they first appear.

Two note values carry meaning:
- `chosen`: the family is a term the user has chosen. The report labels it, and the scan never treats it as something to replace (6.6).
- `must-find`: the family is the run's check that it sees the postings (8, case 4). In the modes that read postings, a table needs at least one `must-find` family.

A note applies to its whole family. A family is `chosen` when any of its rows carries `chosen`, and `must-find` when any of its rows carries `must-find`. When rows of one family carry different notes, each meaning applies on its own, so a family can be both. Any other note value is allowed and has no effect, no label and no error; today's behaviour is unchanged.

Every pattern is compiled when the table is read. A pattern that is not a valid regular expression stops the run (section 8, case 9).

The fixtures use only plain words as patterns.

### 4.5 Copy files

Any text file. A file whose name ends in `.ts` is cleaned before counting, unless `--keep-notes` is given:
1. **Note strings.** Every `note` property whose value is a quoted string (double quote, single quote or backtick; backslash escapes in the first two) is rewritten as `note: ''`.
   - The key is the lower-case word `note` standing alone: `footnote:` and `notes:` don't count, and neither does `Note:`. A key after a non-word character, as in `my-note:`, does count.
   - Any whitespace, line feeds included, may sit on either side of the colon.
2. **Blocks.** Every `/* … */` block is then removed and replaced by nothing, so `aa/* x */bb` becomes `aabb`. A block can span lines.
3. **Comment lines.** Every line whose first non-blank characters are `//` is then removed, together with its line feed, so no blank line is left behind.

The cleanings run in that order, each on the result of the one before:
- a `/*` inside a note string goes with that string;
- a `//` line inside a block goes with the block;
- a `/*` inside a `//` line still opens a block that runs to the next `*/`, even on a later line, and that block is removed before the comment-line step.

`--keep-notes` turns off all three. Files with other names are used as they are.

A copy file is read as UTF-8. One that is not valid UTF-8 stops the run (section 8, case 8). A byte-order mark is read as an ordinary character and doesn't affect counting.

## 5. Counting

- **Hits.** A variant's hits in a text are its non-overlapping matches, found left to right, without regard to case. A family's hits are the sum over its variants. A pattern of plain letters also matches inside longer words: `agent` counts once in `agents`.
- **Demand.** A family's demand is the number of postings in which it has at least one hit, out of all the postings read.
- **Share.** A family's share is its demand divided by the posting count.
- **Percent.** The percent printed is the share times 100, rounded to the nearest whole number, with exact halves rounded to the even neighbour: 12.5 prints as 12.

## 6. Modes and output

Exit status for every mode: **0** means the run worked, whether or not it found gaps; **2** means it cannot run (section 8). In the parity release no mode exits 1 (section 12, decision 1).

### 6.1 `demand`

`<cli> keywords demand --postings DIR --terms FILE` prints a heading line, a blank line, then a table. The heading line is `# Demand, <YYYY-MM-DD> (<N> postings)` with today's date. The table has one row per family:
- **Columns:** family, demand as `n/N`, percent, total hits across postings, and the top three variants.
- **Top variants:** up to three, each written as the variant pattern in backticks with its hit count in brackets, with any `|` in a pattern escaped with a backslash, separated by commas.
  - The variants are ordered by hits, high to low. On a tie, the variant that had a hit first comes first: postings in file-name order, then term-table row order within a posting.
  - A variant with zero hits is never listed. The cell is a dash exactly when no variant of the family has a hit, that is, when its demand is 0.
- **Row order:** demand first (high to low), then total hits (high to low), then family name (A to Z).
- **"A to Z"** everywhere in this spec means plain character order by code point, case-sensitive, so `Zeta` comes before `alpha`. It compares the family name, never the printed label.
- Standard output ends with one blank line after the table.
- `--out FILE` also writes the text to that file, ending with a single line feed after the table, so without that final blank line.

### 6.2 `coverage`

`<cli> keywords coverage --terms FILE [--keep-notes] FILE…` prints a table:
- one column per copy file, headed by the file's base name;
- one row per family, in term-table order;
- each cell is the family's hits in that file.

It reads no postings, so the `must-find` rule (section 8, case 4) never applies to it. A table without a `must-find` family runs normally in `coverage`.

### 6.3 `report`

`<cli> keywords report --postings DIR --terms FILE [--keep-notes] --copy FILE…` prints:
1. **A table.** The columns are family, demand, one column per copy file, and gap.
   - **Family:** a `chosen` family is printed with ` (chosen)` after its name.
   - **Demand:** written `n/N (p%)`.
   - **Copy cells:** the family's hits in that file.
   - **Gap:** `GAP` or empty.
   - **Row order:** demand (high to low), then family name (A to Z).
2. **A blank line.**
3. **One summary line.**
4. **A blank line, then the patterns searched.** `Patterns searched:` and one line per family, in table order: the family name, a colon, and the family's patterns in backticks separated by `, `. A family the table marks `(chosen)` carries the same mark here, so the block loses nothing the table showed. The block is an appended addition to section 6.3's output: it leaves the table and the summary line byte for byte as they were, but it departs from the parity release's "Reproduces the behaviour in sections 4 to 9 exactly" (section 3), because section 6.3 lies inside sections 4 to 9. That departure is the revision this change asks to have signed; until it is signed, the block is not part of any release.

A family is a **gap** when both are true:
- its share is at least 30 percent, compared exactly: 3 of 10 is a gap, 2 of 7 is not;
- it has zero hits across all the copy files given.

The summary line is `Keywords: ` followed by the gaps in table order, separated by `; `. Each gap is written as `<family> (<p>% of postings, 0 in copy)`. With no gaps, the line is `Keywords: none`.

### 6.4 Rules that hold in every mode

- It never edits a copy file, a posting or the term table.
- It never suggests wording, synonyms or replacements, and never prints a score.
- There is no density target and no minimum count beyond the 30 percent gap rule.

### 6.5 Table format

Tables are Markdown pipe tables: a header row, a separator row of `---` cells, then the data rows.

### 6.6 Chosen terms

A `chosen` family is reported like any other family, with its label. The scan never marks a chosen term the user's copy uses as unused, unneeded or replaceable, even when no posting uses it. Test 11.9 pins this.

## 7. Machine-readable output (citation release)

`--json` replaces the text output with a single JSON object containing:
- `mode`;
- `postings` (the count);
- `families`: an array in the text table's order. Each item holds `family`, `chosen` (true or false), `demand`, `percent`, `copy` (an object of file base name to hits), `gap` (true or false), and, for gaps only, `cites` (section 10).

The exit status is unchanged.

## 8. When it cannot run

It exits 2 with one line on standard error. It never prints an empty or all-zero table in place of a result. The cases:

1. The postings folder has no `.txt` files.
2. A header is malformed: wrong key, wrong order, missing separator, empty value, or fewer than seven lines.
3. A body does not match its `sha256`, a raw posting does not match its sidecar's `bytes` or `sha256`, or a body is blank.
4. In `demand` and `report`: every `must-find` family has zero demand across the postings read, which shows the run is not seeing the postings. The same applies when no family is marked `must-find`. `coverage` never checks this.
5. The term table is missing or has no rows.
6. A copy file named on the command line does not exist.
7. From the citation release: the stored posting a citation is about to quote no longer matches its recorded hash (section 9).
8. A posting, copy file or term table is not valid UTF-8.
9. A term pattern cannot be compiled: it is not a valid regular expression, or compiling it fails in any other way. Every such failure is this case, with one line and no traceback.
10. Its output cannot be written: standard output is closed, or a write to it fails (for example, a full disk, or a reader that closed the pipe). The run stops at once, exits `2` and writes one line to standard error, `cannot run: cannot write output`, with no traceback. Lines already written stay written, but the exit status is `2` whatever they said. This includes help: `-h` and `--help`, at every level (`<cli>`, `<cli> keywords`, and each of `demand`, `coverage` and `report`), write through the same output, so a help write that fails exits `2` with the same line.

A closed or failing standard error never changes the exit status. When a message can't be written there, it is dropped, and the run exits exactly as it would have with the message written.

## 9. Verbatim guarantee (citation release)

Every cited line is the posting's own text. The guarantee works in three steps:
- **Check first.** Before printing citations, the tool re-reads each cited posting from disk and re-checks its hash (4.2 or 4.3). A posting that fails is case 7: it exits 2 and cites nothing.
- **Exact text.** A cited line is the exact text of that line in the stored file, after line endings are translated to line feeds as in 4.2. Nothing is trimmed, re-cased or re-encoded.
- **Line numbers.** Line numbers count from 1 at the first line of the file, header included, so a reader can open the file and find the line.

This is the same promise the README makes for every quote the tools show: it can be checked word for word against the saved copy it came from, for as long as the user keeps that copy. Stored postings are covered.

## 10. The posting-line citation (citation release)

For each gap family, `report` cites the postings behind its demand.

**What is cited:** for every posting with a hit in that family, the line holding the first hit, in file-name order. The number of cited postings therefore equals the demand count `n`. When a hit runs across a line feed, every line it touches is cited.

**Text layout:** the citations come after the `Keywords:` line, under a line reading `Posting lines:`. Each gap family starts with a line naming the family, followed by one line per citation:

```text
  <posting file name>:<line number>: <line text>
```

Each family's citations end with a line giving the posting's `sha256`, or one line per posting when there are several.

**JSON layout:** each gap family's `cites` is an array of `{"posting": <file name>, "line": <number>, "text": <line text>, "sha256": <posting sha256>}`.

**Limit:** `--max-cites K` keeps the first K postings per family and prints `(and M more)` when more remain. The default is 3, and `--max-cites 0` cites every posting (section 12, decision 4).

## 11. Acceptance tests (known answers)

The fixtures are invented. They live under `tests/fixtures/keywords/`. The generator writes:
- each posting body exactly as listed, with no line feed after its last line, then the header around it, with `sha256` and `bytes` computed from the body;
- the copy files exactly as listed, each ending with one line feed.

Every posting uses `fetched_at: 2026-01-15T09:00:00Z` and `http_status: 200`. Each `source_url` is `https://example.com/jobs/<slug>`, and each `api_endpoint` is `https://example.com/api/jobs/<slug>`.

**Term table T1** (columns `family`, `pattern`, `note`):

```text
family	pattern	note
agents	agents	must-find
evals	evals
python	python
knowledge-graph	knowledge graph
field-notes	field notes	chosen
```

**Postings P1.** The files are `2026-01-15-example-a.txt`, `-example-b.txt` and `-example-c.txt`. Their bodies:

```text
example-a:
Senior Engineer, Example A
You will build agents and evals in Python.
Experience with a knowledge graph is a plus.

example-b:
Staff Engineer, Example B
We ship agents to customers.
Python is required.

example-c:
Lead Engineer, Example C
Build evals for our agents.
Field notes from customers guide the roadmap.
```

**The copy files:**
- `copy.txt` is the single line `I build agents and write evals.`
- `copy2.ts` is:
  ```text
  // python appears only in this comment line
  export default { text: "Python services in production", note: "knowledge graph" };
  /* field notes appear only in this block */
  ```
- `copy3.txt` is the single line `Field notes shape everything I write. I build agents.`
- `copy4.txt` is the single line `I build agents.`

### 11.1 `demand` on P1 (the date line shows the run date)

```text
| family | postings | % | hits | top variants |
|---|---|---|---|---|
| agents | 3/3 | 100% | 3 | `agents` (3) |
| evals | 2/3 | 67% | 2 | `evals` (2) |
| python | 2/3 | 67% | 2 | `python` (2) |
| field-notes | 1/3 | 33% | 1 | `field notes` (1) |
| knowledge-graph | 1/3 | 33% | 1 | `knowledge graph` (1) |
```

Exit 0.

### 11.2 `coverage copy.txt copy2.ts`

```text
| family | copy.txt | copy2.ts |
|---|---|---|
| agents | 1 | 0 |
| evals | 1 | 0 |
| python | 0 | 1 |
| knowledge-graph | 0 | 0 |
| field-notes | 0 | 0 |
```

Exit 0. The comment line, the `note:` string and the block are not counted.

### 11.3 `coverage --keep-notes copy2.ts`

The rows give: agents 0, evals 0, python 2, knowledge-graph 1, field-notes 1. Exit 0.

### 11.4 `report --copy copy.txt` on P1

```text
| family | demand | copy.txt | gap |
|---|---|---|---|
| agents | 3/3 (100%) | 1 |  |
| evals | 2/3 (67%) | 1 |  |
| python | 2/3 (67%) | 0 | GAP |
| field-notes (chosen) | 1/3 (33%) | 0 | GAP |
| knowledge-graph | 1/3 (33%) | 0 | GAP |

Keywords: python (67% of postings, 0 in copy); field-notes (33% of postings, 0 in copy); knowledge-graph (33% of postings, 0 in copy)

Patterns searched:
agents: `agents`
evals: `evals`
python: `python`
field-notes (chosen): `field notes`
knowledge-graph: `knowledge graph`
```

Exit 0.

### 11.5 `report --copy copy.txt copy2.ts` on P1

The python row is no longer a gap. The summary line reads:

```text
Keywords: field-notes (33% of postings, 0 in copy); knowledge-graph (33% of postings, 0 in copy)

Patterns searched:
agents: `agents`
evals: `evals`
python: `python`
field-notes (chosen): `field notes`
knowledge-graph: `knowledge graph`
```

Exit 0.

### 11.6 The 30 percent edge and rounding

Postings E10, E7 and E8 are generated sets of 10, 7 and 8 postings. Posting `i` has these two body lines:
- `Engineer <i>, Example Edge`
- `We build agents. Python helps.` for the first k postings, and `We build agents. Go helps.` for the rest. k is 3, 2 and 1 respectively.

The file names are `2026-01-15-edge-<ii>.txt`, where `<ii>` is two-digit and the slug is `edge-<ii>`. With `report --copy copy4.txt`:
- E10 gives the python row `3/10 (30%)`, marked GAP, and `Keywords: python (30% of postings, 0 in copy)`.
- E7 gives `2/7 (29%)`, no gap, and `Keywords: none`.
- E8 gives `1/8 (12%)`, no gap, and `Keywords: none`.

### 11.7 Cannot run

Each case exits 2, prints nothing on standard output, and prints one line on standard error that names the problem:
1. an empty postings folder;
2. example-a with `a plus.` changed to `a must.` in the body, so the hash fails;
3. example-b with its key `http_status` changed to `status`;
4. a single posting whose body is `Data Engineer, Example D` and `Python and evals.`, so the `must-find` family has zero demand;
5. `report --copy` naming a file that does not exist;
6. `demand` on example-a with standard output closed, where standard error is exactly `cannot run: cannot write output`;
7. a term table whose only pattern is `(`, so it cannot be compiled.

With standard error closed, case 1 still exits 2, and `demand` on example-a still exits 0.

### 11.8 Posting file round trip

Write a posting with the posting-file writer, then read it back:
- the body is unchanged;
- the recorded `sha256` matches;
- changing one body character makes the read fail (case 3).

### 11.9 A chosen term is never something to replace

Run `report --copy copy3.txt` on example-a and example-b only:
- field-notes is `0/2 (0%)` and labelled ` (chosen)`, with copy hits 1 and no GAP;
- the summary line names only python, evals and knowledge-graph;
- no output anywhere suggests removing, replacing or reconsidering field-notes.

### 11.10 Citation (citation release)

`report --copy copy.txt` on P1 prints, after the summary line:
- under `Posting lines:` for python: `2026-01-15-example-a.txt:8: You will build agents and evals in Python.` and `2026-01-15-example-b.txt:9: Python is required.`;
- for field-notes: `2026-01-15-example-c.txt:9: Field notes from customers guide the roadmap.`;
- for knowledge-graph: `2026-01-15-example-a.txt:9: Experience with a knowledge graph is a plus.`;
- each posting's sha256, as in its header.

In every case the count of cited postings equals the family's demand count. A test re-reads each cited file and asserts that the cited text is exactly that line. With the same output in `--json`, the parsed `cites` arrays hold the same posting, line, text and hash.

### 11.11 Citation against a changed posting (citation release)

Edit example-a on disk after its header is written, without fixing the hash, then run 11.10. It exits 2 (case 7), prints nothing on standard output, and quotes no line.

## 12. Decisions

1. **Exit status.** The parity release exits 0 when it finds gaps, matching today's behaviour, and 2 when it cannot run (section 8). From the citation release, a run that finds gaps exits 1. That change ships as its own dated decision, after the parity release, so no parity comparison spans it.
2. **Note values.** The tool has one vocabulary, `chosen` and `must-find`, with no aliases. A term file that uses other labels is translated before it reaches the tool.
3. **`bytes` in a headed posting.** The posting writer always writes it correctly. The parity release requires it and does not check it. From the citation release it is checked, and a mismatch is section 8 case 3.
4. **`--max-cites`.** The default is 3 cited postings per gap family, followed by `(and M more)` when there are more. `--max-cites 0` cites every posting.
5. **The `demand` report.** It is written to stdout, and to the file named by `--out` when given. There is no default write location.
6. **Copy files that share a base name** in `coverage` and `report` are labelled by the shortest path suffix that tells them apart, and only when names collide. With no collision, output is byte-identical to the base-name form.
   - A **path suffix** is the last k components of the path as given, after `~` expansion and after removing `./` components and repeated slashes, joined by `/`.
   - k is chosen separately for each group of colliding names: the smallest k that makes the labels in that group distinct. Files outside any collision keep their base names.
   - The same path given more than once, after that normalisation, is read once and gets one column, as today.

## Errata (maintainer, 2026-11-17)

**E3. Section 9.** The text reads: "This is the same promise the README makes for every quote the tools show: it can be checked word for word against the saved copy it came from, for as long as the user keeps that copy. Stored postings are covered."

Correction: "Every cited line can be checked word for word against the saved copy of the posting it came from, for as long as the user keeps that copy."

## Revision note (signed 2026-12-11)

Section 4.3 says a sidecar's `source_url` is a string on the secure web scheme. The tool also accepts exactly `pasted`, for posting text the user pasted in and has no web address for. Every other value is refused as before. The text of section 4.3 is unchanged.

## Revision note (signed 2026-12-11): patterns searched

The maintainer signed item 4 of section 6.3's report output, the "Patterns searched" block, on 2026-12-11: sha256 910a4330aef8e630a3d08fb49e55d0a335ebcfefc410f36b37ede76d302016eb of this file as it stood before the 0.17.0 revision note and this note were joined. The condition in that item, that the block is part of no release until signed, is met.

## PDF copy file revision (signed 2026-12-11)

The maintainer signed this section on 2026-12-11: sha256 751c21d5cc02ba3d7d724a54f2e44b09c03660d1cba86666f77050d2f70213c5 of this file at commit `ae2d279`, where the heading reads `## PDF copy file revision (draft, not signed)` and this paragraph is absent. The maintainer took the recommended answer to each open question; those answers were written into the text after that commit.

Date: 2026-12-12

This section adds to the spec and edits none of its text. Nothing here is built. It adds no dependency: `pdftotext` is already how the tools read a PDF. Where it differs from sections 2, 4.5 or 8 (case 8) about a copy file whose name ends in `.pdf`, or one whose first five bytes are `%PDF-`, this section governs.

### What is true today

- A copy file is read as bytes and decoded as UTF-8, whatever its name ends in (`src/career_track_record/keywords.py:57-69`, `src/career_track_record/keywords.py:195-201`).
- So a PDF whose bytes are not valid UTF-8 stops the run with `cannot run: copy file is not valid UTF-8: <path>` (section 8, case 8).
- A PDF whose bytes are all plain ASCII is read as text, its markup included. Measured at 0.16.0 with invented one-page files: the term `Helvetica`, which stands only in the PDF's font object, counts 1 in each, the file with no text included. A count from such a file is not a count of the document.
- The other tools read a PDF through `pdf_text`, which runs `pdftotext FILE -` with a 60-second limit (`src/career_track_record/pdf_text.py:19-30`).
- Postings are the `.txt` files of one folder (`src/career_track_record/keywords.py:206-215`).

### New behaviour

It changes how a copy file is read in `coverage` and `report`.

1. A copy file whose name ends in `.pdf`, in any case of letters, is read through `pdf_text` in its default mode. No other module starts `pdftotext`.
2. In that text, every run of white space, line breaks and page breaks included, becomes one space before terms are counted. So a two-word term is found when the page wraps between the words. White space is folded in PDF text only; folding it in other copy files would change counts that exist today.
3. Terms are then counted as section 5 says, over all pages together.
4. A path that starts with `-` is given to `pdftotext` as `./<path>`, so that it is not read as an option.
5. A PDF from which `pdftotext` gets no letter and no digit stops the run. A file with no text is not a file with zero hits.
6. A `pdftotext` that is missing, fails or runs past its limit stops the run.
7. One PDF that cannot be read stops the whole run, and no table is printed.
8. `--keep-notes` does nothing to a PDF. The column label, the handling of one path given twice and the gap rule are unchanged.
9. Section 8, case 8 does not arise for a PDF copy file. The check is made on the text `pdftotext` gives, which `pdf_text` decodes with replacement characters (`src/career_track_record/pdf_text.py:19` and `:30`), so that decode cannot fail. Case 8 still applies to every other copy file that rule 10 does not stop.
10. A copy file whose name does not end in `.pdf`, in any case of letters, and whose first five bytes are `%PDF-` stops the run, so that markup is never counted.

### Output and exit status

The tables and the `Keywords:` line are those of sections 6.2 and 6.3, and an exit status of `0` means what it means there. The new cases exit `2`, print nothing on standard output and one line on standard error:

```text
cannot run: pdftotext not found: <path>
cannot run: pdftotext failed: <path>
cannot run: copy file holds no text (a scan?): <path>
cannot run: copy file is a PDF without the .pdf ending: <path>
```

A copy file that does not exist keeps its line, `cannot run: copy file does not exist: <path>`.

### Unchanged

Postings, term tables, `demand`, the counting of `.txt`, `.md` and `.ts` copy files that do not start `%PDF-`, byte for byte, and every exit status for them. A `.txt`, `.md` or `.ts` copy file that starts `%PDF-` now stops (rule 10). A file named `.pdf` that is really plain text is read as text today and would now stop with `pdftotext failed`.

### Limits: what this cannot tell

- It counts what `pdftotext` gets out of the file, not what is seen on the page and not what a hiring system reads.
- A word wrapped at a hyphen can lose the hyphen: `knowledge-` at the end of a line and `graph` on the next come out as `knowledgegraph`, which a pattern `knowledge graph` or `knowledge-graph` does not find. `wrapped-compounds` finds such places.
- A page in columns can come out in another order, so a term split across lines there may be missed.
- A letter drawn as a ligature may come out as one character and not match. This was not measured.
- A PDF with text on one page and a picture on another is counted from the text alone, with no warning: this command counts terms and `parse` checks pages, reporting the text on each.
- Text a reader cannot see on the page (white, or very small) is counted.
- Postings saved as PDF are not read: a posting carries a header and a hash of its body (sections 4.2 and 4.3), and a PDF posting needs its own design.
- Only the default mode of `pdftotext` is counted, not the layout mode, in the first build: two counts have no single number for a cell.

### Invented examples

The fixtures are PDFs built in the test run from the lines below by `pages_pdf` in `tests/fixtures/barred/make_fixtures.py`. No binary file is committed. Each list is one page.

```text
copy.pdf, page 1:
Robin Example
I build agents and write evals.
I ran a knowledge
graph for two years.

wrapped.pdf, page 1:
I ran a knowledge-
graph for two years.

two.pdf, page 1:
I build agents.
two.pdf, page 2:
Python in production.

blank.pdf, page 1:
(no line)

notpdf.pdf: not built by pages_pdf; the plain text line "I build agents and write evals."
```

With term table T1 and postings P1 (section 11), `report --copy copy.pdf` prints what follows and exits `0`:

```text
| family | demand | copy.pdf | gap |
|---|---|---|---|
| agents | 3/3 (100%) | 1 |  |
| evals | 2/3 (67%) | 1 |  |
| python | 2/3 (67%) | 0 | GAP |
| field-notes (chosen) | 1/3 (33%) | 0 | GAP |
| knowledge-graph | 1/3 (33%) | 1 |  |

Keywords: python (67% of postings, 0 in copy); field-notes (33% of postings, 0 in copy)
```

`coverage wrapped.pdf` gives 0 for every family of T1. `coverage two.pdf` gives agents 1, python 1 and 0 for the rest. `coverage blank.pdf` exits `2` with `cannot run: copy file holds no text (a scan?): blank.pdf`. `coverage notpdf.pdf` exits `2` with `cannot run: pdftotext failed: notpdf.pdf`. With `report.txt` holding the bytes of `copy.pdf`, `coverage report.txt` exits `2` with `cannot run: copy file is a PDF without the .pdf ending: report.txt`.

The counts for `copy.pdf`, `wrapped.pdf` and `two.pdf` were worked out from the output of `pdftotext` 26.07.0 on those pages with rule 2 applied. The `report` table was printed by today's tool on a text file holding that result.

### Owed before a build

- To confirm: one check on a real résumé PDF that the counts match a text copy of the same résumé. The file and its counts stay outside this repository.
- The keywords guide, the README line on PDFs, the help text of the copy arguments, tests that need `pdftotext` behind the same gate as the `parse` PDF tests, a stand-in `pdftotext` for the failure lines, and the changelog line.

## Revision note (signed 2026-12-21): a refusal names the remedy

**Revision note: a refusal names the remedy.** Section 8, case 2: when the posting has no `.meta.json` sidecar and does not begin with `source_url:`, the line also says that `<cli> save-posting <file>` writes the sidecar. Section 8, case 3: when a raw posting does not match its sidecar's `bytes` or `sha256`, the line also says that to keep the edit, remove `<file>.meta.json` and run `<cli> save-posting <file>` again, giving `--url` again if the posting had an address. The exit status stays 2, the message stays one line and nothing is printed on standard output.

## Addition (signed 2026-12-22)

Written on 2026-12-19 from the shipped code (`pdf_text.py`), not from a new decision. Nothing above is edited. For the project's own PDFs `pdf_text` falls back to `pdf_read` when `pdftotext` is missing; the exit 2 applies to any other PDF.

This sentence qualifies item 6 of the new behaviour in the PDF copy file revision (first words: "A `pdftotext` that is missing, fails").

## Term table forms (signed 2026-12-22)

- keyword-scan.md:86 now: "A tab-separated file with a header row and these columns:"
  New: "A table with a header row and these columns, in this order: CSV when the file's name ends `.csv`, in any letter case, and tab-separated otherwise. The columns are read by position:"
