# Find approved lines: behaviour spec

Status: signed by the owner on 2026-12-21. Revision 2 signed by the owner on 2026-12-22 (sha256 d6ff6195fec0c1fbfd1286eb3b7a14feade3a14e4f8b41bc16be48fe436d0281, of the file as it then read with the Revision line marked draft; the status words changed after are not in it). Written on 2026-12-21 against release 0.35.0.

Revision: 2. Signed 2026-12-22. When no line is approved, one more line says to approve one (section 6). Revision 1.

The command is `track-record find-lines`. Every example is invented.

## 1. Purpose

A person who has approved many lines needs to find the ones that fit a new posting, and to see where each was used before. Today they open `record/claims.csv` and search by hand. `find-lines` lists the approved lines that hold a word, and the saved versions that used each one.

It lists. It does not rank, suggest, reword or choose. It writes nothing and opens no network connection.

## 2. Command

```text
track-record find-lines --word TEXT [--word TEXT]... [--not-in APPLICATION] [--folder FOLDER]
```

| Option | Meaning |
|---|---|
| `--word TEXT` | A word or phrase to look for. Required. Given more than once, a line that holds any one of them is listed. |
| `--not-in APPLICATION` | The application's path, as `status` takes it. Leave out the lines that the latest résumé version of this application already uses. Given at most once. |
| `--folder FOLDER` | The record folder. Without it, the configured one is used, as `status` does. |
| `-h`, `--help` | Print the help and exit `0`. |

## 3. Which lines are searched

- The entries of the claims list whose status is `approved` and whose approval has not been withdrawn, by the rule `version` uses for its own claim check. `proposed`, `refused` and withdrawn entries are never listed or counted.
- Only the sentence is searched. The source, the quote and the note are neither searched nor printed.

## 4. What counts as a match

- The word and the sentence are folded as [claims.md](claims.md) section 4 folds a sentence, so capital letters, curly quotes and line breaks make no difference.
- A match is a whole word: `import` does not match `importer`. The character on each side of the match is not a letter, a digit or an underscore. An end of the word that is itself a symbol needs no such boundary, so `C++` and `.NET` can be found.
- A `*` at the end means "starts with": `import*` matches `import`, `importer` and `imports`. A `*` anywhere else is an ordinary character. Put a word that ends in `*` in quotation marks, or the shell may read the `*` itself; the help says so.
- A phrase matches as it stands: `design doc` matches only those two words together.
- A word that is empty, or is only `*`, is a usage error.

## 5. Where a line was used

- Every version in `resume.md` and `letter.md` of every application in the record folder is read, not only the latest.
- A version used an entry when the claim check that `version` runs would pass some line of that version because of that entry. A line that holds two approved sentences uses both.
- `--not-in` applies the same rule to the latest version of that application's résumé.

## 6. Output

```text
2 of 4 approved lines hold: import*

#2  Shipped the Example importer in 2021.
    2026-01-10-sample-co-engineer: resume v1
    2026-01-12-other-co-lead: resume v1; letter v1, v2
#4  Built an end-to-end import pipeline.
    not used in a saved version
```

- The first line gives the lines listed, the approved lines searched, and the words as typed, separated by a comma and a space.
- With `--not-in`, a second line follows: `left out, already in <application folder> resume <vN>: <count>`. The lines left out are not in the first line's first number.
- Lines are in claims list order. `#N` is the entry's number in the claims list, the one `approve --withdraw N` takes.
- Under each line, one row for each application that used it, by folder name, with every version that did.
- Text is escaped as `approve` escapes it.
- When nothing matches, the first line reads `0 of 4 approved lines hold: <words>` and nothing follows it, except as the next point says. The count of lines searched shows that the search ran.
- When the claims list holds no approved line, the first line reads `0 of 0 approved lines hold: <words>` and one more line follows: `no line is approved yet: approve one, then search again (docs/guides/approve.md)`.

**A versions file that cannot be read** is never shown as "not used". The lines are still listed, `not used in a saved version` becomes `not used in a version that could be read`, and the output ends with one row for each such file: `could not read: <application folder>/resume.md`. The same holds for one version whose text breaks the page format, named as `<application folder>/resume.md v2`.

## 7. Exit status

- `0`: the search ran, whether or not a line matched.
- `1`: the search ran, but a versions file or a version could not be read, so "used in" may be incomplete.
- `2`: cannot run, with one line on standard error and nothing on standard output: a usage error; no record folder; no claims list, or one the claims reader refuses; `--not-in` names something that is not an application in this record folder, or an application whose résumé cannot be read.

## 8. Privacy

The output holds the person's approved sentences and the names of their application folders, which can name employers. The guide says to treat it as private, like the record itself.

## 9. Known limits

- Only versions saved in the record folder are read. A résumé built elsewhere is not counted.
- The claim check does not read the name, plain section headings, contact details, a letter's greeting or its sign-off. An approved line that appears only as one of these shows as not used, and `--not-in` does not leave it out.
- A saved version is not proof that it was sent.
- An older version whose wording has since left the claims list is not shown, because no approved entry matches it.
- It finds the words typed, not their meaning. `find-lines --word billing` does not find a line that says "invoices".

## 10. Known answers

The claims list, in this order: 1 approved `Led a team of six engineers at Example Corp.`; 2 approved `Shipped the Example importer in 2021.`; 3 approved `Joined Example Corp. in 2019.`; 4 approved `Built an end-to-end import pipeline.`; 5 proposed `Cut import times by forty percent.`; 6 refused `Increased revenue tenfold.` No approval is withdrawn. Application A is `2026-01-10-sample-co-engineer`: résumé `v1` uses lines 2 and 4, `v2` uses line 4. Application B is `2026-01-12-other-co-lead`: résumé `v1` uses line 2. There are no letters.

| # | Case | Expected |
|---|---|---|
| 10.1 | `--word "import*"` | `2 of 4 approved lines hold: import*`; #2 with A `resume v1` and B `resume v1`; #4 with A `resume v1, v2`; exit `0` |
| 10.2 | `--word import` | only #4; `1 of 4`; exit `0` |
| 10.3 | `--word IMPORT` | the same lines as 10.2 |
| 10.4 | `--word engineers --word importer` | #1, `not used in a saved version`, then #2; `2 of 4 approved lines hold: engineers, importer` |
| 10.5 | `--word "example corp"` | #1 and #3 |
| 10.6 | `--word revenue` | `0 of 4 approved lines hold: revenue`, nothing after it; exit `0` |
| 10.7 | approval of line 4 withdrawn, then `--word import` | `0 of 3 approved lines hold: import`; exit `0` |
| 10.8 | `--word "import*" --not-in A` | `1 of 4 approved lines hold: import*`, then `left out, already in 2026-01-10-sample-co-engineer resume v2: 1`; only #2 is listed, with A `resume v1` and B `resume v1` |
| 10.9 | one text line of B's saved `v1` is edited by hand, then `--word "import*"` | #2 with A `resume v1`; #4 with A `resume v1, v2`; the output ends `could not read: 2026-01-12-other-co-lead/resume.md`; exit `1` |
| 10.10 | the same, with `--word engineers` | #1, `not used in a version that could be read`, and the same last row; exit `1` |
| 10.11 | B has a `v2` whose one bullet is `Shipped the Example importer in 2021. Built an end-to-end import pipeline.` | both #2 and #4 show B `v2` |
| 10.12 | A has a letter whose `v1` and `v2` both hold `Joined Example Corp. in 2019.`, then `--word joined` | #3 with A `letter v1, v2`; exit `0` |
| 10.13 | `--word ""`, `--word "*"`, or no `--word` | usage error; exit `2` |
| 10.14 | `--not-in` names a folder with no `posting.md` | cannot run; exit `2`; nothing on standard output |
| 10.15 | the claims list is missing | cannot run; exit `2`; nothing on standard output |
| 10.16 | every file in the record folder is hashed before and after 10.1 to 10.15 | no file changed by the command |

## 11. Guide and skill

A short guide page, and one sentence in the walk-the-method skill at step 4.1: before writing a new wording, run `find-lines` for the requirement's words and show the person what is already approved.
