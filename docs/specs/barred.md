# Barred-wording check: behaviour spec

Status: accepted; signed by the owner on 2026-12-22 (sha256 313461658b4d6bed5ea245a300cc839487d834514bce7df2d62ac9f91355371b, of the file as it then read; the status words changed after are not in it). Revision 13 signed by the owner on 2026-12-23 (sha256 31c05970068436126c42d21edaa2cb2bcc9f0ed019d5e31af13ca1931499198e, of the file as it then read; the status words changed after are not in it).
Date: 2026-11-14.
Revision: 13. Limits the wait for a list that is a named pipe (the section at the end; signed 2026-12-23). Revision 12. Matches a listed word split by a control character (the section 'Revision 12'). Revision 11. Says when link addresses are NOT READ (the section 'Revision 11'; signed 2026-12-22). Revision 10. Adds the addresses of a PDF's links to the check. Revision 9. Adds the pdftotext fallback sentence (the section 'Revision 9'). Revision 8. The signed spec (sha256 fa6f8d817514531bedb877e3d9913a31ef43e540120be7eecd4d850b0cc2a685) is reproduced below verbatim. Its owner signed it on 2026-11-14. It revises revision 7.1's signed text (sha256 db67afaad259587d96873c90207655a6c385f7a50ce7da5d5454b38de017c262) and adds the soft-hyphen rule: every input file that is not a PDF, and every file name, is also compared after a line-end soft hyphen that follows a word character becomes a hyphen.

## Signed spec

<!-- signed spec begins: sha256 fa6f8d817514531bedb877e3d9913a31ef43e540120be7eecd4d850b0cc2a685 -->
# Barred-wording check: behaviour spec

Status: revision 8, drafted on 2026-11-14 for the owner's signature, after revision 7.1. Revision 7's layout check is a port of a method in the author's private tooling. It was specified from a reading of that tool. The implementation was written from that specification and this repository, under instructions not to read the tool, its lists or any private record, and to use invented test data. Revision 8 compares every input file that is not a PDF, and every file name, both as read and after the layout text's soft-hyphen rule.
Date: 2026-11-14.
Revision: 8. Answers to the build questions are folded in (sections 3 to 7, 9 and 10). Revision 3 collapses whitespace inside entries, controls and file names (section 4). Revision 4 checks file names in both forms and escapes control characters in printed paths (section 6), and caps `--min-chars` at 18 significant digits (section 7, case 7). Revision 5 adds output that cannot be written and a closed standard error (section 7, case 8), with their known answers in 10.5. Revision 6 names the exact set of whitespace characters (section 4), and adds a third text form that keeps a line-end hyphen, so a hyphenated entry wrapped at its hyphen is caught (sections 4, 6 and 9.3), with known answers in 10.9. Revision 6.1 states the PDF limit inside a page (section 3.2), qualifies the hyphen-kept promise for PDFs to page breaks (sections 4 and 9.3), and pins the limit with a known answer in 10.9. Revision 6.2 adds `-h` and `--help`, with a fixed summary (sections 3.0, 3.4 and 7) and known answers in section 10. Revision 6.3 makes every argument after `--` a file name, so `-- --help` checks a file named `--help` (section 3.0). Revision 7 reads each PDF in layout mode too, so a hyphenated entry wrapped at its hyphen inside a page is matched (sections 3.2, 4, 5, 6, 7, 9.3 and 10). Revision 7.1 changes no behaviour and no section: it replaces the sentence in revision 7's status line about where the layout check came from. Revision 8 compares every input file that is not a PDF, and every file name, in six forms, as a PDF is compared: the three forms of its text as read, and the three forms of its text after the soft-hyphen rule that the layout text already has, under which a line-end soft hyphen after a word character becomes a hyphen-minus before folding. An entry's count is the largest of the six, and nothing matched under revision 7 is lost: `syn`, a soft hyphen and a line break, then `ergy`, matches `synergy` and `syn-ergy`, and still matches `syn ergy` (sections 3.2, 4, 5, 6, 9.4, 10.8 and 10.12). **This changes an answer:** such text, or a file name holding it, now fails an unhyphenated entry that it passed under revision 7.

The command is `<cli> barred`.

## 1. Purpose

Report every place a file uses wording from a list the user has barred, without ever printing the barred wording itself, and refuse to call a file clean when the read cannot be trusted.

## 2. Scope

In:
- one list file of barred entries;
- one or more named input files: plain text, Markdown, source files (with comments and note values stripped on request) and PDFs;
- each input file's name, which is checked as well as its text;
- text folding, so that a wrap, a ligature, a case difference or an invisible character cannot hide a match;
- a positive control on every file.

Out:
- rewriting, suggesting or ranking wording;
- fetching files over the network;
- any decision about what belongs on the list. The list is the user's data;
- scanning a whole repository, its history, commit messages, author identities or branch names. The repository's CI scanner keeps that job (section 9, decision 1).

## 3. Inputs

### 3.0 Options

| Option | Meaning |
|---|---|
| `--list FILE` | The list file. Given at most once. |
| `--control TEXT` | A control string. May be given more than once (section 3.3). |
| `--strip-comments` | Strip comments and note values before matching (section 3.2). |
| `--min-chars N` | The minimum length (section 5). `N` is a whole number, 0 or more, with at most 18 significant digits (leading zeros don't count). Default 500. |
| `-h`, `--help` | Write the fixed summary of section 3.4 to standard output and exit `0`. It reads no list (neither `--list` nor `BARRED_STRINGS_PATH`), no control and no input file, and it wins over every other argument. An argument that is exactly `-h` or `--help` counts wherever it stands, even in the place of another option's value. After `--`, every argument is a file name, so `-- --help` checks a file named `--help`. The summary is fixed text, never built from the list. |

Every other argument is an input file. When `--list` is absent, the list is the file named by the environment variable `BARRED_STRINGS_PATH`. An unset or empty variable counts as absent. With neither, the run cannot go ahead (section 7, case 3).

### 3.1 The list file

- UTF-8 text. A byte-order mark at the very start of the file is dropped before anything else. A file that is not valid UTF-8 cannot be used (section 7, case 3).
- One entry per line. LF, CRLF and a lone CR each end a line. A CR is never part of an entry.
- A line that is blank, or whose first character that is not whitespace is `#`, is ignored. So an indented `#` line is a comment.
- An entry ends at the line's first tab. The text after that tab, up to the next tab or the end of the line, is the **flag field**. If the flag field is exactly `word`, in any case, the entry matches only as a whole word (section 4). Anything else after the first tab is a note. A note is never matched and never printed.
- An entry is prepared as section 4 says (folded, whitespace runs collapsed, trimmed). An entry that is empty after that cannot be used (section 7, case 3). This covers an entry made only of spaces, and an entry made only of characters that folding removes, such as a lone zero-width space.
- Entries are numbered from 1 in file order, counting only lines that are entries. Output names an entry only by this number.
- **The canary.** Entry 1 is a canary when, folded, it is `barred-strings-canary-` followed by at least 8 characters, each `a` to `z` or `0` to `9`, and nothing else. A canary is recognised but not required. It is entry 1 and is matched against input files like any other entry. A canary that carries the `word` flag cannot be used (section 7, case 3). A later entry that happens to start with the same prefix is an ordinary entry.

### 3.2 Input files

- **A PDF is read twice.** A file whose name ends in `.pdf` (any case) is read twice: once as the text that `pdftotext` writes for it in its default (non-layout) mode, the **default text**, and once as the text it writes with `-layout`, the **layout text**. The default text is the text revision 6.3 read, and it keeps every job it had then, so nothing matched before is missed. Both reads name the file the same way: a path that starts with `-` is passed as `./` followed by the path. The default read runs first. If either read cannot start or fails, the file is DEAD (section 7, case 6), with the reason `pdftotext not found` or `pdftotext failed`. Both reads happen before the length and control checks. A file that is not a PDF is read once.
- **Length and control.** A PDF's length (section 5) and its control (section 3.3) are taken from its default text only. So a PDF's OK line prints the same length as under revision 6.3.
- **Six forms.** The layout text is compared in the same three forms as any text (section 4: joined, rejoined and hyphen-kept), after the soft-hyphen rule below. So a PDF is compared in six forms, three of each text, and an entry's count in a PDF is the largest of its counts in the six.
- **Soft hyphens in the layout text.** Before folding, the layout text is split into lines at each line break (LF, CRLF or a lone CR). In each line, if the last character other than trailing spaces and tabs is a soft hyphen (U+00AD), and the character just before it is a word character (section 4), that one soft hyphen becomes a hyphen-minus (U+002D). Every line break is kept as it was, so no line number moves. Nothing else changes: a soft hyphen anywhere else is removed by folding, as before. The default text never gets this rule.
- **Line numbers in a PDF.** If an entry matches in any form of the default text, its line is the earliest line on which a match begins in the default text's forms, as before. Only if it matches in no form of the default text is its line the earliest line on which a match begins in the layout text's forms, counted in the layout text. The two texts can count lines differently: a line on a later page is numbered one lower in the layout text for each page before it, because default mode writes one more line at the end of each page (measured on poppler 26.07.0).
- **What layout mode changes.** In layout mode `pdftotext` keeps a line-end hyphen and the line break after it. So `zebra-`, a line break, then `word` reaches the hyphen-kept form as written, and an entry `zebra-word` wrapped at its hyphen inside a page is matched, as is a `word`-flagged entry that is one half of it (`zebra` or `word`) (10.11). A wrap kept this way makes the layout text 2 characters longer than the default text in the joined form: the hyphen, and the space that the kept line break becomes (`hyphmid.pdf` is 1193 characters in default mode and 1195 in layout mode). Layout mode also pads lines with spaces to keep their place on the page; whitespace runs collapse to one space in every form, so the padding changes no match. Neither change reaches the length or the control, which come from the default text.
- **Known limit: columns.** In layout mode `pdftotext` writes the lines of side-by-side columns on one line. So a wrap at a hyphen inside a column that has another column's text beside it is still missed: the layout line holds `a zebra-`, spaces, then the other column's text, so the hyphen does not end a line. And an entry can match across the gap between two columns, running from the end of a line in one column into the line beside it. The default text still finds everything it found before (10.11). This is a stated limit, not a deliberate difference.
- **Versions.** Measured on poppler 26.07.0. `-layout` is an option in poppler 0.62.0 and every later release, and in 0.62.0 layout mode keeps a line-end hyphen too (read in its source, not run). The check uses no option added after that release.
- Any other file is read as UTF-8. Each invalid byte sequence is replaced by U+FFFD and is not fatal. A replacement character is an ordinary character: it is counted in the length and it breaks a match that runs across it.
- **Six forms for a file that is not a PDF** (revision 8). A file that is not a PDF is compared as a PDF is, in six forms: the three forms of section 4 of its **text as read** (after any stripping), and the same three forms of its **text after the rule**. The text after the rule is the text as read with the layout text's soft-hyphen rule above applied before folding: the text is split into lines at each line break (LF, CRLF or a lone CR); in each line, if the last character other than trailing spaces and tabs is a soft hyphen (U+00AD), and the character just before it is a word character (section 4), that one soft hyphen becomes a hyphen-minus (U+002D). Spaces and tabs after the soft hyphen still count as the line end. Every line break is kept as it was, so no line number moves, and the two texts number their lines the same way. A soft hyphen anywhere else is removed by folding, as before. An entry's count in the file is the largest of its counts in the six forms. So `syn`, a soft hyphen and a line break, then `ergy`, matches `synergy` (the rejoined form of the text after the rule), `syn-ergy` (its hyphen-kept form) and `syn ergy` (the joined form of the text as read, as under revision 7).
- **What comes from which text.** A file's length (section 5) and its control (section 3.3) are taken from its text as read only. If an entry matches in any form of the text as read, its line is the earliest line on which a match begins in those forms. Only if it matches in no form of the text as read is its line the earliest line on which a match begins in the forms of the text after the rule.
- **Where the rule applies.** With `--strip-comments`, the rule applies after the comments are removed, so a soft hyphen followed on its line only by a comment is at the line end. Every file name gets the rule too, as section 6 says. List entries and `--control` strings do not: folding removes a soft hyphen in them, as before.
- **Line breaks.** Everywhere in this spec, for input files and PDF text alike, LF, CRLF and a lone CR each count as one line break. A form feed, which `pdftotext` writes between pages in both of its modes, is whitespace and not a line break. So are U+2028 and U+2029. No other character is a line break: the vertical tab, U+001C to U+001E and U+0085 are whitespace only, in input files and in the list file alike.
- Lines are numbered from 1. A byte-order mark is not a line break, so it never changes a line number.
- `--strip-comments` applies to every input file that is not a PDF, whatever its extension. It never applies to a PDF's text. It removes, in this order:
  1. every block comment, from `/*` to the next `*/`, across lines. This is a text rule, not a parser: a `/*` inside a string still opens a block. A `/*` with no later `*/` removes nothing;
  2. every line comment: `//` at the start of the file or after a whitespace character, through the end of that line. So the `//` in `"https://…"` does not start a comment;
  3. every `note:` field's string value. `note` must be at the start of the text or follow a character that is not a letter, digit or underscore, so `footnote:` and `my_note:` do not count. There is no whitespace before the colon. After the colon, any whitespace, line breaks included, may come before the value. The value is one or more double-quoted strings, honouring backslash escapes, joined by `+` with any whitespace around it. Single-quoted and backtick strings are not removed, and so are still checked.

  Text in other fields (a `value:` or `description:` string, for example) is still checked. Every removed character that is not part of a line break becomes a space, and line breaks are kept, so line numbers in the output still match the file on disk.

### 3.3 The control

- `--control TEXT` names a control string. It may be given more than once. A file passes its control when it contains any one of them.
- A control is prepared as section 4 says (folded, whitespace runs collapsed, trimmed) and matched as a substring of the file's joined form, never with the `word` rule. A control that is empty after that is not a control: if no usable control remains, the run cannot go ahead (section 7, case 2).
- With no `--control`, the run cannot go ahead (section 7, case 2). Control strings the user always wants can live in a config that the user's own wrapper passes in.

### 3.4 The help summary

The summary is the text below, byte for byte, ending in one line feed. `track-record` is the release's command name: if the name changes, the summary changes with it.

```text
usage: track-record barred [--list FILE] [--control TEXT]... [--strip-comments]
    [--min-chars N] FILE...

Report wording from your own barred list, by entry number only.

  --list FILE       the list file (default: $BARRED_STRINGS_PATH)
  --control TEXT    a string each file must hold (repeatable, any one counts)
  --strip-comments  strip comments and note values before matching
  --min-chars N     the minimum length of each file (default 500)
  -h, --help        show this summary and exit

exit: 0 all clean, 1 barred wording found, 2 a DEAD file or cannot run
```

## 4. Folding and matching

**Folding** a text means, in order: Unicode NFKC normalisation, which folds ligatures such as "fi" into two letters and a no-break space into a space; full Unicode case folding, so that `ß` folds to `ss`; NFKC again; and removal of every format character (Unicode category Cf). That category includes the soft hyphen, the zero-width space, joiner and non-joiner, the word joiner, the byte-order mark and the direction marks. Entries, controls and file names are folded in the same way as text. Each is then **prepared**: every run of whitespace inside it becomes one space, and leading and trailing whitespace is removed. So an entry written with a double space matches text with a single space or a line break, as the CI scanner does.

**Whitespace**, everywhere in this spec, means exactly the characters for which Python's `str.isspace()` is true. There are 29 of them (measured on Python 3.9 and 3.14): U+0009 to U+000D, U+001C to U+001F, U+0020, U+0085, U+00A0, U+1680, U+2000 to U+200A, U+2028, U+2029, U+202F, U+205F and U+3000. This includes some characters a reader might not expect: the vertical tab, the information separators U+001C to U+001F and the next-line character U+0085. A control character that is not on this list, such as U+0001, is not whitespace. The list is fixed by this spec, so a later Unicode version changes it only by a new revision. Where a rule names spaces or tabs, it means U+0020 and U+0009 only.

Each text is compared in three forms, listed below. Every input file has two texts (section 3.2): a PDF its default text and its layout text, and any other file its text as read and its text after the soft-hyphen rule. So every file is compared in six forms, three of each text, and so is every file name (section 6). The three forms:
1. **Joined:** the folded text, with every run of whitespace, line breaks included, turned into one space. Nothing is trimmed from its ends.
2. **Rejoined:** the folded text, in which a hyphen-minus (U+002D, and no other dash) is removed whenever all of the following hold: the character before it is a word character; after it come only spaces or tabs, then one line break, then any whitespace; and the next character after that is a word character. The hyphen is removed together with all that whitespace. Then whitespace runs collapse as in the joined form. A word split across lines by hyphenation is matched whole. A **word character** is a letter, a number (any Unicode category starting with L or N) or the underscore.
3. **Hyphen-kept:** the folded text, in which a line-end hyphen-minus (U+002D, and no other dash) is kept and the whitespace after it is removed, whenever all of the following hold: the character before it is a word character; after it come only spaces, tabs or form feeds, then one line break, then any whitespace; and the next character after that is a word character. Then whitespace runs collapse as in the joined form. So `zebra-`, a line break, then `word` becomes `zebra-word`, and a hyphenated entry wrapped at its hyphen is matched whole (in a PDF, a wrap inside a page is matched through its layout text, section 3.2, except where the known limit for columns there applies). A form feed on either side of the line break (a page break, as `pdftotext` writes it) is removed in the same way. The joined and rejoined forms are unchanged by this form.

Matching rules:
- An entry matches wherever it occurs as a literal substring of any of the three forms. It is not limited to whole words: an entry `moonshot` also matches inside `moonshots`.
- An entry with the `word` flag matches only where the character before it and the character after it are each either absent (the start or end of the text) or a **boundary character**. A boundary character is anything that is not a letter (any Unicode category starting with L) and not a decimal digit (category Nd). So the underscore and punctuation are boundaries. This deliberately follows the repository's CI scanner, so one list means the same thing to both. It differs from the phrase boundary in the tone-and-tells check.
- Matches are counted left to right, without overlap. A candidate that fails the `word` rule does not use up any text, and the search goes on from the next character.
- A hyphen that is not at a line end is kept. `end-to-end` stays hyphenated and does not match an entry `end to end`.
- An en dash is a different character from an em dash. Barring one does not bar the other.
- The count for an entry in a file is the largest of its match counts in the six forms of its two texts (section 3.2).

## 5. The minimum length

`<c>`, a file's length, is the number of Unicode code points in its joined form (section 4, form 1), after any stripping. A PDF's length is that of its default text, and any other file's that of its text as read (section 3.2). Nothing is trimmed, so a final line feed counts as one space. A file whose length is less than the minimum fails its read (section 7, case 4). A short text proves nothing: a zero from it looks the same as a real zero. The minimum is 500 unless `--min-chars N` sets it. `--min-chars 0` is allowed; the control check still applies.

## 6. Output and exit status

**File labels.** Each input file is named in the output by its **printed path**, unless its path matches any entry. A path matches when its folded path, in any of the three forms of section 4 (joined, rejoined or hyphen-kept), matches an entry under section 4's rules, `word` flag included. So does a path that matches in any of the three forms of the path after the soft-hyphen rule of section 3.2 (revision 8). It also matches when its printed path, folded, matches an entry. Such a file is labelled `file #<i>` instead, where `<i>` is its 1-based position among the input files. Its path is never printed. The same rule keeps the list file's path out of every message. A finding from the name alone is reported on the `(file name)` line, whichever form matched.

**The printed path** is the path as given, with these characters escaped:
- the backslash, as `\\`;
- line feed, carriage return and tab, as `\n`, `\r` and `\t`;
- every other control character (U+0000 to U+001F, U+007F, U+0080 to U+009F), as `\x` and two lowercase hex digits;
- the line separator and paragraph separator (U+2028, U+2029) and every format character (Unicode category Cf, including the direction overrides), as `\u` and four lowercase hex digits. Format characters above U+FFFF take `\U` and eight lowercase hex digits. The next-line character U+0085 is a C1 control, so it takes the `\x85` form above.

A path with none of these characters is printed exactly as given. Escaping exists so that no file name can forge or reorder an output line. It changes only what is printed: matching (section 4) always uses the path as given.

One status line per input file, in argument order:
- `OK    <label>: 0 of <n> entries (control found; <c> chars)`, where `<n>` is the number of entries and `<c>` the length (section 5);
- `FAIL  <label>: <k> entries`, where `<k>` is the number of distinct entries matched in the file's name or text. Next come the finding lines. First, one line per entry matched in the name, in entry order: `<label>:0: entry #<N> (file name)`. Then one line per entry matched in the text, in entry order: `<label>:<line>: entry #<N> (<count> x)`. An entry matched in both appears once in each group;
- `DEAD  <label>: <reason>`, where the reason names the case from section 7, never an entry. A DEAD file gets no finding lines, even when its name matches.

**The line number** of a text finding is the line on which that entry's earliest match begins, taking the earliest across all three forms. A match begins at the character in the file (or in the PDF's text) from which its first folded character came. For a match that runs across a line break, that is the line where it starts. For every file, section 3.2 says which of its two texts the line is counted in. The count beside the line is the entry's count in the whole file (section 4), so it can include matches that begin on other lines, or that only the file's other text holds: a finding can show `(2 x)` on a line where only one match begins.

The output never contains a list entry, a note, a matching path, the list file's path, or text quoted from the input. A test greps the captured output for each entry and finds none.

Exit status: `0` when every file is OK; `1` when at least one file FAILs and none is DEAD; `2` when any file is DEAD or the run cannot go ahead. The highest applies.

## 7. When it cannot run

The run exits `2` and says why, on one line, without printing any entry or the list's path, when:
1. No input file is named.
2. No usable control is given (none, or each one empty after preparing).
3. The list cannot be used: no list is named (no `--list` and no `BARRED_STRINGS_PATH`); the file is missing or unreadable; it is not valid UTF-8; it holds no entries once comments and blank lines are removed; an entry is empty after trimming and folding (the message gives its number); or entry 1 is a canary carrying the `word` flag. An empty list cannot prove anything clean.

A single file is DEAD, while the other files are still checked, when:

4. its length is less than the minimum (section 5);
5. none of its control strings is found;
6. it cannot be read, or it is a PDF and `pdftotext` is missing or fails on either of its two reads (section 3.2).

The run also exits `2`, before any file is read, when:

7. an option is unknown (`-h` and `--help` are known options, section 3.0), lacks its value, is given twice where only once is allowed (`--list`, `--min-chars`), or has a value out of range (`--min-chars` that is not a whole number of 0 or more, or that has more than 18 significant digits; leading zeros don't count). The digit cap keeps the parse inside what every supported Python converts without error.

At any point in the run:

8. Its output cannot be written: standard output is closed, or a write to it fails (for example, a full disk, or a reader that closed the pipe). The run stops at once, exits `2` and writes one line to standard error, `cannot run: cannot write output`, with no traceback. Lines already written stay written, but the exit status is `2` whatever they said. This includes the help summary: a help write that fails exits `2` with this line.

A closed or failing standard error never changes the exit status. When a message can't be written there, it is dropped, and the run exits exactly as it would have with the message written.

## 8. Rules that hold in every run

- It never edits an input or the list.
- It never prints an entry, a note, matched text, a matching path or the list's path.
- It never reports a file clean that it did not read in full.
- A closed or failing standard error never changes the exit status (section 7).

## 9. Decisions

1. **One list format; CI keeps its own scanner.** The product reads the CI scanner's list format: the canary as entry 1 and the `word` flag, exactly as section 3.1 states. One list file serves both. The product has no whole-repository mode. The CI scanner checks history, commit messages, identities and branch names, which a current-tree mode could not replace, so the CI scanner stays. Retiring it would need a history-wide mode with its own spec, in a later wave if ever.
2. **Line numbers, new in this release.** The prior tool printed no line. This one does, as stated in section 6, so the parity comparison takes the line from this tool and checks the rest.
3. **Deliberate differences from the prior tool**, which the parity run should expect:
   - No `--control` exits `2`. Before, a built-in set of control strings applied. The user's wrapper now passes them in.
   - An empty list exits `2`. Before, it reported every file OK.
   - A missing list exits `2` with a message. Before, it crashed with exit `1`. A list that is not valid UTF-8 now exits `2` the same way.
   - Entries are folded. Before, an entry written with a ligature or a no-break space could never match.
   - Case folding is full Unicode case folding, so `ß` matches `ss`. Before, matching ignored only simple case.
   - Every format character is removed. Before, six named ones were.
   - Entries are trimmed, an indented `#` line is a comment, a CR at a line end is never part of an entry, a leading byte-order mark is dropped, and the canary and the `word` flag are read. Before, edge spaces and a trailing CR stayed in the entry (so it could not match), an indented `#` line was an entry, and a `word` note was only a note.
   - A file name that matches an entry is a finding, and that name is never printed. Before, names were not checked and every path was printed. Names are checked in all three forms of section 4, so a name hyphenated across a line break is matched whole, with or without its hyphen.
   - A printed path has its backslashes, control characters, line and paragraph separators and format characters escaped (section 6). Before, every path was printed raw, so a line break in a file name could forge an output line.
   - The prior tool's line-break handling, rejoin rule and comment stripping are kept as they were, including the text-rule limit in section 3.2, with one deliberate exception: the hyphen-kept form (section 4, form 3) is new. The prior tool turned `zebra-`, a line break, then `word` into `zebraword` and `zebra- word`, so it missed an entry `zebra-word` wrapped at its hyphen. This tool catches it (10.9). In a PDF this holds inside a page too, through the layout text (section 3.2), except where the known limit for columns applies.
   - A PDF is also read in layout mode (section 3.2), so a hyphenated entry wrapped at its hyphen inside a page is matched, and so is a `word`-flagged half of it. The prior tool read PDFs in default mode only and missed both.
4. **A line-end soft hyphen in a file that is not a PDF** (revision 8, by the owner's ruling). Such a file is compared as a PDF is, in six forms: its text as read, and its text after the soft-hyphen rule of a PDF's layout text, three forms each. One rule serves everything the check reads, and a barred check must fail safe: a renderer may show such a word whole or split at the line end, and a reader can see it either way, so a check that passes it gives a false OK. The text as read is compared as well, so nothing matched under revision 7 is lost: an entry written with a space across the wrap, such as `syn ergy`, still matches. Its length, its control and, where the text as read matches, its line stay those of the text as read, as a PDF's come from its default text. The rule applies after `--strip-comments`: a soft hyphen followed on its line only by a comment is at the line end in what a reader sees, and applying the rule before stripping would miss it. A file name gets the rule, the same as text: a name can hold a line break (10.9), and a check that passes a name a reader can see whole gives a false OK. A list entry and a control string do not: each is what the check looks for, not text someone renders, and turning an entry's last soft hyphen into a hyphen would make the entry match less. **This changes an answer:** text holding `syn`, a soft hyphen and a line break, then `ergy`, now fails an entry `synergy` that it passed under revision 7, where folding removed the soft hyphen and left only `syn ergy`; so does a file name holding the same wrap. A PDF's default text does not get the rule, so 10.11 and its test are unchanged.

## 10. Acceptance tests (known answers)

The fixtures are invented. They live under `tests/fixtures/barred/`, and the generator writes them, except the two that are not valid UTF-8: `badutf8.txt` and the list in section 10.5 that is not valid UTF-8. The tests write those two at run time, because the repository's history scan refuses a file that isn't UTF-8. Every text file except `short.txt` and `nocontrol.txt` is wrapped in padding, the line `Example Corp shipped a reporting tool for teams.` repeated twelve times, before and after the test line, so it passes the length and control checks. The test line is therefore line 13. Every file ends each line with LF unless stated. Every run uses `--control "Example Corp"` and `--list` naming L1 unless stated.

**List L1:**

```text
# an invented list

turnkey synergy	note: entry one
rockstar ninja	note: entry two
—	note: the em dash
moonshot
fix it
```

L1 has five entries: 1 `turnkey synergy`, 2 `rockstar ninja`, 3 the em dash, 4 `moonshot` and 5 `fix it`.

**List L2:**

```text
# a second invented list, in the CI format
barred-strings-canary-example0001
grossweg
   padded phrase   	note: trimmed
fix	WORD
café
```

L2 has five entries: 1 the canary, 2 `grossweg`, 3 `padded phrase`, 4 `fix` with the `word` flag, and 5 `café`, written with a precomposed `é`.

**List L3:**

```text
# a third invented list
zebra-word
```

L3 has one entry: 1 `zebra-word`.

**List L4:**

```text
# a fourth invented list
zebra	word
word	word
```

L4 has two entries: 1 `zebra` and 2 `word`, each with the `word` flag.

### 10.1 Each evasion still matches (exit 1, entry 1, count 1)

| File | Test line |
|---|---|
| `plain.txt` | `We delivered a turnkey synergy for the team.` |
| `case.txt` | `TURNKEY SYNERGY was the pitch.` |
| `wrap.txt` | `turnkey` and `synergy across lines` on two lines |
| `hyph.txt` | `a turnkey syn-` and `ergy plan` on two lines |
| `hyphcrlf.txt` | as `hyph.txt`, with CRLF line endings throughout |
| `hyphcr.txt` | as `hyph.txt`, with a lone CR ending the `syn-` line |
| `hyphsp.txt` | `a turnkey syn-`, two spaces, then a line break and `ergy plan` |
| `soft.txt` | `turnkey syn`, a soft hyphen, then `ergy` |
| `zw.txt` | `turnkey`, a zero-width space, then ` synergy` |
| `nbsp.txt` | `turnkey`, a no-break space, then `synergy` |

Each reports line 13.

`lig.txt`, with the test line `we`, the "fi" ligature, then `x it fast`, matches entry 5 once.
`emdash.txt`, with the test line `fast — and more`, matches entry 3 once.

### 10.2 Must pass (exit 0)

| File | Test line | Why |
|---|---|---|
| `clean.txt` | `We wrote tests for the importer.` | nothing listed |
| `endash.txt` | `from 2017–2026` (an en dash) | an en dash is not the listed em dash |
| `compound.txt` | `end-to-end tests and moon-shot ideas` | a mid-line hyphen is kept, so `moon-shot` is not `moonshot` |
| `note.txt` | `note: entry one` | notes are never matched |
| `nbhyph.txt` | `a turnkey syn`, a non-breaking hyphen (U+2011), then a line break and `ergy plan` | only U+002D is rejoined |
| `badutf8.txt` | `turnkey syn`, the byte 0xFF, then `ergy` | the replacement character breaks the match |

`clean.txt` prints `OK    clean.txt: 0 of 5 entries (control found; <c> chars)`.

### 10.3 Counts, order and line numbers

`two.txt`, with the test line `a turnkey synergy and a rockstar ninja and another turnkey synergy`, prints `FAIL  two.txt: 2 entries`, then `two.txt:13: entry #1 (2 x)` and `two.txt:13: entry #2 (1 x)`, in that order. Exit 1.

`substr.txt`, with the test line `the moonshots were many`, matches entry 4 once, because matching is by substring. Exit 1.

`early.txt` has three test lines: `turnkey syn-`, then `ergy and later turnkey`, then `synergy`. The joined form matches entry 1 once, starting on line 14. The rejoined form matches it twice, the first starting on line 13. It prints `early.txt:13: entry #1 (2 x)`. Exit 1.

`bom.txt` is a byte-order mark followed by `plain.txt`'s content: `bom.txt:13: entry #1 (1 x)`. Exit 1.

### 10.4 Source files (each with `--strip-comments` unless stated)

`src.ts` is the padding, then:

```text
// turnkey synergy in a comment
export default { value: "clean text", note: "rockstar ninja" + "more" };
/* moonshot in a block */
```

then the padding again.
- Without `--strip-comments`: FAIL, with entries 1, 2 and 4, one each, on lines 13, 14 and 15. Exit 1.
- With `--strip-comments`: OK. Exit 0.

The other source fixtures each have one test block between the paddings:

| File | Test block | Result |
|---|---|---|
| `lines.ts` | `/* a block`, then `that spans */`, then `rockstar ninja here` | FAIL, entry 2 on line 15: line numbers survive stripping |
| `nlnote.ts` | `x = { note:`, then `  "moonshot" +`, then `  "more" };` | OK: a line break may follow the colon |
| `url.ts` | `x = "https://moonshot.example";` | FAIL, entry 4: `//` after a quote is not a comment |
| `footnote.ts` | `x = { footnote: "moonshot" };` | FAIL, entry 4: `footnote:` is not `note:` |
| `spcolon.ts` | `x = { note : "moonshot" };` | FAIL, entry 4: no space before the colon |
| `single.ts` | `x = { note: 'moonshot' };` | FAIL, entry 4: only double-quoted values are removed |
| `unterm.ts` | `/* moonshot never closed` | FAIL, entry 4: an unclosed block removes nothing |
| `strblock.ts` | `x = "a/*b"; moonshot; y = "*/";` | OK: the known limit of the text rule in section 3.2 |
| `strip.txt` | `// turnkey synergy` | OK: stripping applies whatever the extension |

A PDF whose text holds `// turnkey synergy` FAILs with `--strip-comments`: stripping never applies to a PDF.

### 10.5 Cannot run, and DEAD files

- `short.txt` is the single line `turnkey synergy here but no anchor word`: DEAD, too short. Exit 2.
- `nocontrol.txt` is `A turnkey synergy line. ` repeated 40 times: DEAD, control not found, never FAIL. Exit 2.
- A joined form of exactly 499 characters is DEAD, and one of exactly 500 is OK. The count includes the space that the file's final line feed becomes: `clean.txt` (25 lines, each ending in LF) counts one more than the same text with no final line feed. With `--min-chars 499`, both are OK.
- `clean.txt plain.txt short.txt` in one run prints OK, FAIL and DEAD lines, in that order, and exits 2.
- A missing input file is DEAD, while the other files still run. Exit 2.
- The control is matched after folding: `--control "EXAMPLE CORP"` passes `clean.txt`.
- No file named: exit 2. No `--control`: exit 2. A list holding only comments and blank lines: exit 2. A missing list: exit 2. A list that is not valid UTF-8: exit 2.
- No `--list`, with `BARRED_STRINGS_PATH` naming L1: the same results as `--list` naming L1. No `--list` and the variable unset, or set but empty: exit 2.
- `--list` given twice, `--min-chars -1`, `--min-chars x`, and an unknown option: each exits 2 before any file is read.
- `clean.txt` with standard output closed: exit 2, and standard error is exactly `cannot run: cannot write output`.
- No file named, with standard error closed: exit 2. `clean.txt` with standard error closed: exit 0.
- `--min-chars 1000000000000000000` (19 digits) exits 2 before any file is read, with a one-line reason naming the 18-digit cap. `--min-chars 999999999999999999` (18 digits) is in range: `clean.txt` is DEAD, too short. Exit 2. `--min-chars 0000000000000000000500` (22 digits, 3 significant) is in range and means 500: `clean.txt` is OK. Exit 0.
- A list whose only entry line is three spaces, a tab and a note: exit 2. A list whose only entry is a zero-width space: exit 2.
- L2 with the flag field `word` added to the canary's line: exit 2.
- A list whose only entry is `turnkey  synergy`, with two spaces, matches `plain.txt` and `wrap.txt` once each. Exit 1.
- `--control "Example  Corp"`, with two spaces, passes `clean.txt`. `--control "   "` as the only control exits 2.
- A PDF with `pdftotext` absent from `PATH`: DEAD. Exit 2.
- A PDF whose text has a form feed between pages: a match on the first line after the form feed reports the line number counted by line breaks alone.

### 10.6 The list format (runs use `--list` naming L2)

| File | Test line | Result |
|---|---|---|
| `fold.txt` | `the Großweg plan` | entry 2, once: full case folding |
| `trim.txt` | `a padded phrase here` | entry 3, once: the entry was trimmed |
| `word.txt` | `we fix bugs; prefix and fixes do not count; fix.` | entry 4, 2 x |
| `word2.txt` | `fix_it and fix2` | entry 4, once: the underscore is a boundary, a digit is not |
| `decomp.txt` | `cafe`, a combining acute accent, then ` menu` | entry 5, once: NFKC composes it |
| `lrm.txt` | `gross`, a left-to-right mark, then `weg` | entry 2, once: every format character is removed |
| `canary.txt` | `barred-strings-canary-example0001` | entry 1, once: the canary is matched like any entry |

`clean.txt` against L2 prints `OK    clean.txt: 0 of 5 entries (control found; <c> chars)`.

L1 written with CRLF line endings, with a byte-order mark before its first line, and with its comment line indented by two spaces, gives the same results on `plain.txt` and `clean.txt` as L1 itself, with five entries.

### 10.7 File names

- `moonshot-notes.txt` holds `clean.txt`'s content. Run alone, it prints `FAIL  file #1: 1 entries`, then `file #1:0: entry #4 (file name)`. Exit 1.
- `clean.txt moonshot-notes.txt` prints the OK line for `clean.txt`, then `FAIL  file #2: 1 entries`. Exit 1.
- `moonshot-plain.txt` holds `substr.txt`'s content. It prints `FAIL  file #1: 1 entries`, then `file #1:0: entry #4 (file name)`, then `file #1:13: entry #4 (1 x)`. Exit 1.
- `moonshot-short.txt` holds `short.txt`'s content. It prints only `DEAD  file #1: ` and the reason. Exit 2.
- `prefix-notes.txt`, run against L2, holding `clean.txt`'s content: OK, because `fix` carries the `word` flag.
- A file named `moon-`, a line feed, then `shot.txt`, holding `clean.txt`'s content: the rejoined form of its name matches. It prints `FAIL  file #1: 1 entries`, then `file #1:0: entry #4 (file name)`. Exit 1.
- A file named `clean`, a line feed, then `OK    forged.txt`, holding `clean.txt`'s content, prints one line: `OK    clean\nOK    forged.txt: 0 of 5 entries (control found; <c> chars)`, with a literal backslash and `n`. Exit 0.
- A file named `a\b.txt` (one backslash), holding `clean.txt`'s content, prints `OK    a\\b.txt: 0 of 5 entries (control found; <c> chars)`. Exit 0.
- A file named `notes`, a right-to-left override (U+202E), then `txt.md`, holding `clean.txt`'s content, prints `OK    notes\u202etxt.md: 0 of 5 entries (control found; <c> chars)`. Exit 0.

### 10.8 Nothing barred is ever printed

Every run in 10.1 to 10.7, 10.9, 10.11 and 10.12 is captured. For each L1, L2, L3 and L4 entry, and for each fixture name that contains an entry, a search of the captured output finds nothing. The search uses section 4's matching rules, so an entry with the `word` flag is searched as a whole word: `prefix-notes.txt` in an OK line is not a hit for `fix`. The same search on the list files finds each entry, which shows the search works.

### 10.9 The hyphen-kept form (runs use `--list` naming L3)

Each file is the padding, the test lines, then the padding again, so the first test line is line 13. LF ends each line unless stated.

| File | Test lines | Result |
|---|---|---|
| `hyphkeep.txt` | `a zebra-`, then a line break and `word here` | FAIL, entry 1 on line 13, once |
| `hyphff1.txt` | `a zebra-`, then a line break, a form feed and `word here` | FAIL, entry 1 on line 13, once: a page break after the line break |
| `hyphff2.txt` | `a zebra-`, then a form feed, a line break and `word here` | FAIL, entry 1 on line 13, once: a page break before the line break |
| `hyphkeepcrlf.txt` | as `hyphkeep.txt`, with CRLF line endings throughout | FAIL, entry 1 on line 13, once |
| `nokeep.txt` | `a zebra -`, then a line break and `word here` | OK: the hyphen must follow a word character |
| `hyphmid.pdf` | an invented PDF, padded to the minimum, whose text wraps `a zebra-` / `word here` inside a page | FAIL, entry 1 on line 13, once: the layout text keeps the wrap (section 3.2). This is the positive control for PDF reading, skipped where `pdftotext` is absent except in the repository's CI, where its absence fails the run. |

`hyphkeep.txt` prints `FAIL  hyphkeep.txt: 1 entries`, then `hyphkeep.txt:13: entry #1 (1 x)`. Exit 1. `hyphff1.txt`, `hyphff2.txt` and `hyphkeepcrlf.txt` print the same two lines with their own names. Exit 1 each.

`nokeep.txt` prints `OK    nokeep.txt: 0 of 1 entries (control found; <c> chars)`. Exit 0.

A file named `zebra-`, a line feed, then `word.txt`, holding `clean.txt`'s content, run against L3: the hyphen-kept form of its name matches. It prints `FAIL  file #1: 1 entries`, then `file #1:0: entry #1 (file name)`. Exit 1.

Against L1, the hyphen-kept form changes no result in 10.1 to 10.7: `hyph.txt` still counts entry 1 once, and `early.txt` still prints `early.txt:13: entry #1 (2 x)`.

### 10.10 Help

- `--help` alone, and `-h` alone: exit 0, standard output is exactly the summary of section 3.4, standard error is empty.
- `--help` with `--list` naming a missing file: exit 0, the summary. This proves no list is read.
- `--help` with no list, no control and no input file: exit 0, the summary.
- `--help` with an unknown option: exit 0, the summary.
- `--list --help`: exit 0, the summary (help in a value's place).
- `--help` with standard output closed: exit 2, and one line on standard error, `cannot run: cannot write output`.

### 10.11 PDFs in layout mode

Each PDF fixture is an invented PDF that the generator writes: Helvetica, 11 points, one line every 13 points, a text block starting 40 points from the left. Its padding is the padding line repeated twelve times, as in the text fixtures. Every run uses `--control "Example Corp"`. The tests that need the real `pdftotext` are skipped where it is absent, except in the repository's CI, where its absence fails the run. Measured on poppler 26.07.0.

| File | Content |
|---|---|
| `twocol.pdf` | one page in two columns. The left column is `Example Corp wrote it.` twelve times, then `a turnkey`, `synergy plan`, `a zebra-` and `word here`, then `Example Corp wrote it.` twelve times. The right column starts 330 points from the left, beside it: `Right column text line 1.` to `Right column text line 28.` |
| `softhyph.pdf` | one page: the padding, `a turnkey syn` and a soft hyphen (the font's encoding maps byte 0xAD to it), then `ergy plan`, then the padding |
| `pagewrap.pdf` | two pages: page 1 is the padding, then `a zebra-`; page 2 is `word here`, then the padding |
| `page3wrap.pdf` | three pages: the padding; the padding; then `a zebra-`, `word here` and the padding |

The committed fixtures:

| Run | Result |
|---|---|
| `hyphmid.pdf`, read by `pdftotext` itself | the default text holds `a zebraword here` and no `zebra-`; the layout text has a line ending `a zebra-`, followed by a line starting `word here`. This shows the positive control of 10.9 is a wrap inside a page |
| `hyphmid.pdf`, L4 | `FAIL  hyphmid.pdf: 2 entries`, then `hyphmid.pdf:13: entry #1 (1 x)` and `hyphmid.pdf:14: entry #2 (1 x)`. Exit 1 |
| `twocol.pdf`, L1 | `FAIL  twocol.pdf: 1 entries`, then `twocol.pdf:13: entry #1 (1 x)`. Exit 1. Found in the default text only: the layout text, with its whitespace collapsed, does not hold `turnkey synergy` |
| `twocol.pdf`, L3 | `OK    twocol.pdf: 0 of 1 entries (control found; <c> chars)`. Exit 0: the known limit for columns (section 3.2) |
| `twocol.pdf`, a list whose only entry is `turnkey right column` | `FAIL  twocol.pdf: 1 entries`, then `twocol.pdf:13: entry #1 (1 x)`. Exit 1: the known limit for columns, a match across the gap |
| `softhyph.pdf`, L1 | `FAIL  softhyph.pdf: 1 entries`, then `softhyph.pdf:13: entry #1 (1 x)`. Exit 1 |
| `pagewrap.pdf`, L3 | `FAIL  pagewrap.pdf: 1 entries`, then `pagewrap.pdf:13: entry #1 (1 x)`. Exit 1 |
| `page3wrap.pdf`, L3 | FAIL, entry 1, once. Exit 1. The line is the line of the layout text that ends `a zebra-` (line 25), not the line of the default text that holds `zebraword` (line 27): the match is in the layout text only. The test takes both numbers from `pdftotext` itself, since another poppler release may count page ends differently |

The layout run of 10.1 to 10.9. For each row below, a one-page PDF is built from the fixture's lines, named after the fixture with `.pdf` for `.txt`, and run with the same list:
- its layout text, saved as the fixture's name, prints exactly what the fixture prints (exit status, standard output and standard error);
- the PDF itself prints what the fixture prints, with `.pdf` for `.txt`, except `nokeep.pdf` against L3, which prints `OK    nokeep.pdf: 0 of 1 entries (control found; 1194 chars)`. Default mode removes that line-end hyphen and the line break, so the length is 2 less than the fixture's 1196.

The rows are, against L1: `plain`, `case`, `wrap`, `hyph`, `hyphcrlf`, `hyphcr`, `hyphsp`, `clean`, `compound`, `note`, `two`, `substr`, `early` and `short`; against L2: `trim`, `word`, `word2`, `canary` and `clean`; against L3: `hyphkeep`, `hyphkeepcrlf`, `nokeep` and `clean`. Left out: the fixtures with characters the generator, which writes ASCII only, cannot carry (`soft`, `zw`, `nbsp`, `lig`, `emdash`, `endash`, `nbhyph`, `decomp`, `lrm`, `fold` and `bom`); `badutf8`, which is not UTF-8; `nocontrol`, whose one line is longer than the page; `hyphff1` and `hyphff2`, whose form feeds are page breaks in a PDF (`pagewrap.pdf` covers that); the source files and `strip.txt`, since stripping never applies to a PDF (10.4); the file-name cases (10.7); and the option and list cases with no text to extract (10.5, and the list-format runs of 10.6).

A stand-in `pdftotext` answers the default read and the layout read with different texts, for a file `x.pdf`, against L1. Below, a block in brackets stands for the padding, the block's lines, then the padding, each line ending in a line feed, so the block's first line is line 13.

| Default read | Layout read | Result |
|---|---|---|
| [`nothing listed`] | exits 1 | `DEAD  x.pdf: pdftotext failed`. Exit 2 |
| exits 1 | [`a turnkey synergy here`] | `DEAD  x.pdf: pdftotext failed`. Exit 2 |
| [`nothing listed`] | [`a turnkey syn-`, `ergy plan`] | `FAIL  x.pdf: 1 entries`, then `x.pdf:13: entry #1 (1 x)`. Exit 1: found in the layout text only |
| [`a turnkey synergy here`] | [`nothing listed`] | `x.pdf:13: entry #1 (1 x)`. Exit 1: found in the default text only |
| [`a turnkey synergy here`] | the padding line four times, `a turnkey synergy here`, then the padding line twenty times | `x.pdf:13: entry #1 (1 x)`. Exit 1: the default text's line wins over the layout text's line 5 |
| [`a turnkey synergy here`] | [`a turnkey synergy and a turnkey synergy`] | `x.pdf:13: entry #1 (2 x)`. Exit 1: the larger count |
| [`a turnkey synergy and a turnkey synergy`] | [`a turnkey synergy here`] | `x.pdf:13: entry #1 (2 x)`. Exit 1: the larger count, here the default text's |
| [`nothing listed`] | [`nothing listed`], or the same with ten more padding lines | the same OK line both times. Exit 0: the length is the default text's |
| [`nothing listed`], padded with `Another firm shipped a reporting tool for teams.` | [`nothing listed`] | `DEAD  x.pdf: control not found`. Exit 2: the control is the default text's |
| [`nothing listed`] | [`a turnkey syn` and a soft hyphen, with or without spaces after it, then `ergy plan`] | `x.pdf:13: entry #1 (1 x)`. Exit 1: a line-end soft hyphen in the layout text is a hyphen |
| [`nothing listed`] | [`a turnkey syn`, a space and a soft hyphen, then `ergy plan`] | OK. Exit 0: the soft hyphen does not follow a word character, so folding removes it, and `syn ergy` is not the entry |
| [`nothing listed`] | [`a turnkey syn`, a space and a soft hyphen, then `ergy plan`] | not against L1 but against a list whose only entry is `syn - ergy`: `OK    x.pdf: 0 of 1 entries (control found; <c> chars)`. Exit 0: that soft hyphen is not turned into a hyphen, so no form holds `syn - ergy` |
| [`a turnkey syn` and a soft hyphen, then `ergy plan`] | [`nothing listed`] | OK. Exit 0: the default text never gets the soft-hyphen rule |
| [`nothing listed`] | [`a turnkey syn-`, `ergy plan`] | for a file named `X.PDF` instead of `x.pdf`: `FAIL  X.PDF: 1 entries`, then `X.PDF:13: entry #1 (1 x)`. Exit 1: the layout read runs whatever the case of `.pdf` |
| [`nothing listed`] | [`a turnkey synergy here`] | for a file named `-x.pdf` instead of `x.pdf`, given after `--`, against a stand-in that fails when its first argument starts with `-`: `FAIL  -x.pdf: 1 entries`, then `-x.pdf:13: entry #1 (1 x)`. Exit 1: the layout read passes the path as `./-x.pdf` |
| [`nothing listed`] | [a soft hyphen alone on its line] | OK. Exit 0: a soft hyphen with nothing before it is not turned into a hyphen |
| [`nothing listed`] | [`x abc1` and a soft hyphen, `def y`, `x ab_` and a soft hyphen, `cd y`] | not against L1 but against a list whose entries are 1 `abc1-def` and 2 `ab_-cd`: `FAIL  x.pdf: 2 entries`, then `x.pdf:13: entry #1 (1 x)` and `x.pdf:15: entry #2 (1 x)`. Exit 1: a digit and an underscore are word characters, so each soft hyphen is a hyphen |
| [`nothing listed`] | [`x a.` and a soft hyphen, then `b y`] | not against L1 but against a list whose only entry is `a.- b`: `OK    x.pdf: 0 of 1 entries (control found; <c> chars)`. Exit 0: a `.` is not a word character, so the soft hyphen is not turned into a hyphen |
| [`nothing listed`] | [`// turnkey synergy here`] | run with `--strip-comments`: `FAIL  x.pdf: 1 entries`, then `x.pdf:13: entry #1 (1 x)`. Exit 1: stripping never applies to the layout text |
| [`nothing listed`] | [`a turnkey syn` and a soft hyphen, then `ergy plan`], each line ending in CRLF, or each in a lone CR | `FAIL  x.pdf: 1 entries`, then `x.pdf:13: entry #1 (1 x)`, both times. Exit 1: the soft-hyphen rule splits lines on CRLF and on a lone CR too |
| [`nothing listed`] | [`a turnkey syn-`, `ergy plan`] | for a file named `doc.PdF` instead of `x.pdf`: `FAIL  doc.PdF: 1 entries`, then `doc.PdF:13: entry #1 (1 x)`. Exit 1: the layout read runs for a mixed-case `.pdf` |
| [`nothing listed`], after which the stand-in removes itself | never reached | with `PATH` holding only the stand-in's folder: `DEAD  x.pdf: pdftotext not found`. Exit 2: the layout read finds no `pdftotext` and gives its own reason |
| [`nothing listed`] | [`a turnkey syn-`, `ergy plan`] | not against L1 but against a list whose only entry is `syn- ergy`: `FAIL  x.pdf: 1 entries`, then `x.pdf:13: entry #1 (1 x)`. Exit 1: only the layout text's joined form holds `syn- ergy` |

One run against that stand-in, logging its arguments, shows exactly two calls, in this order: `x.pdf -`, then `x.pdf - -layout`.

### 10.12 A line-end soft hyphen in a file that is not a PDF (runs use `--list` naming L1 unless stated)

Each file is the padding, the test lines, then the padding again, so the first test line is line 13. LF ends each line unless stated. A soft hyphen is U+00AD.

| File | Test lines | Result |
|---|---|---|
| `shyend.txt` | `a turnkey syn` and a soft hyphen, then a line break and `ergy plan` | FAIL, entry 1 on line 13, once: the rejoined form of the text after the rule holds `turnkey synergy` |
| `shyendsp.txt` | `a turnkey syn`, a soft hyphen, two spaces and a tab, then a line break and `ergy plan` | FAIL, entry 1 on line 13, once: spaces and tabs after the soft hyphen still count as the line end |
| `shyendcrlf.txt` | as `shyend.txt`, with CRLF line endings throughout | FAIL, entry 1 on line 13, once |
| `shyendcr.txt` | as `shyend.txt`, with a lone CR ending the `syn` line | FAIL, entry 1 on line 13, once |
| `shymid.txt` | `a turnkey syn`, a soft hyphen, a space and `x`, then a line break and `ergy plan` | OK: the soft hyphen does not end its line, so folding removes it |
| `shynonword.txt` | `a turnkey syn.` and a soft hyphen, then a line break and `ergy plan` | OK: the character before the soft hyphen is not a word character |
| `shyalone.txt` | a soft hyphen alone on its line, then a line break and `ergy plan` | OK: nothing comes before the soft hyphen |

`shyend.txt` prints `FAIL  shyend.txt: 1 entries`, then `shyend.txt:13: entry #1 (1 x)`. Exit 1. `shyendsp.txt`, `shyendcrlf.txt` and `shyendcr.txt` print the same two lines with their own names. Exit 1 each.

`shymid.txt` prints `OK    shymid.txt: 0 of 5 entries (control found; <c> chars)`. Exit 0. `shynonword.txt` and `shyalone.txt` print the same line with their own names. Exit 0 each.

Against a list whose only entry is `turnkey syn-ergy`, `shyend.txt` prints `FAIL  shyend.txt: 1 entries`, then `shyend.txt:13: entry #1 (1 x)`: the hyphen-kept form of the text after the rule holds it. Exit 1.

Nothing matched under revision 7 is lost. `shyspace.txt` is the padding, then `a blorf` and a soft hyphen, then a line break and `quaxel here`, then the padding. Against a list whose only entry is `blorf quaxel`, it prints `FAIL  shyspace.txt: 1 entries`, then `shyspace.txt:13: entry #1 (1 x)`. Exit 1. The joined form of the text as read holds `blorf quaxel`, as under revision 7; no form of the text after the rule does, since they hold `blorf- quaxel`, `blorfquaxel` and `blorf-quaxel`.

The line comes from the text as read first. `shyline.txt` is the padding, then `a blorf` and a soft hyphen, then a line break and `quaxel plan`, then `blorfquaxel again`, then the padding. Against a list whose only entry is `blorfquaxel`, it prints `FAIL  shyline.txt: 1 entries`, then `shyline.txt:15: entry #1 (2 x)`. Exit 1. The text as read matches once, on line 15; the text after the rule matches twice, first on line 13; the count is the larger and the line is the text as read's.

Against L3, `shyend.txt` prints `OK    shyend.txt: 0 of 1 entries (control found; <c> chars)`, where `<c>` is the same as for the same file with its soft hyphen deleted: the length is the text as read's (section 5).

No line moves: `shyend.txt` with a third test line `fix it` reports entry 1 on line 13 and entry 5 on line 15.

The rule applies after stripping. `shycomment.ts` is the padding, then `a turnkey syn`, a soft hyphen, a space and `// a note`, then a line break and `ergy plan`, then the padding. With `--strip-comments`, it prints `FAIL  shycomment.ts: 1 entries`, then `shycomment.ts:13: entry #1 (1 x)`. Exit 1: once the comment is removed, the soft hyphen is at the line end. Without `--strip-comments`, it prints `OK    shycomment.ts: 0 of 5 entries (control found; <c> chars)`. Exit 0: the comment is text, so the soft hyphen does not end its line.

List entries and controls get no rule. A list whose only entry is `turnkey syn` followed by a soft hyphen matches `plain.txt`: `plain.txt:13: entry #1 (1 x)`. Exit 1: folding removes the entry's soft hyphen. `--control` given `Example Corp` followed by a soft hyphen passes `clean.txt`: its OK line. Exit 0.

Unchanged: `soft.txt` (10.1, a soft hyphen inside a line) still matches entry 1 once on line 13, and every row of 10.11 gives the result it gave before, because a PDF's default text never gets the rule.

A file named `syn`, a soft hyphen, a line feed, then `ergy.txt`, holding `clean.txt`'s content, run against a list whose only entry is `synergy`: file names get the rule, so the rejoined form of the name after the rule holds `synergy`. It prints `FAIL  file #1: 1 entries`, then `file #1:0: entry #1 (file name)`. Exit 1.
<!-- signed spec ends -->

## Revision 9 (signed 2026-12-22): the pdftotext fallback

Written on 2026-12-19 from the shipped code (`pdf_text.py`), not from a new decision. Nothing above is edited. For the project's own PDFs `pdf_text` falls back to `pdf_read` when `pdftotext` is missing; the exit 2 applies to any other PDF.

This sentence qualifies section 7, case 6 (first words: "it cannot be read, or it").

## Revision 10 (signed 2026-12-22): PDF link addresses

Drafted on 2026-12-22 for the owner's signature. It adds the addresses of a PDF's links to the check. It changes these parts of the signed text above, which is left as signed. It is on top of revision 9 and changes nothing in that section. **This changes an answer:** a PDF where the check matches a listed word only in a link address was OK and now FAILs; a PDF whose links cannot be read was OK, or FAIL, and is now DEAD.

### R10.1 Section 2, scope

After this line:

```existing
- each input file's name, which is checked as well as its text;
```

add:

> - the address of each link in a PDF (section 3.5);

### R10.2 Section 3.2, input files

After this sentence:

```existing
Both reads happen before the length and control checks.
```

add:

> A PDF's link addresses are then read, as section 3.5 says, also before those checks.

Replace this:

```existing
The check uses no option added after that release.
```

with:

> The two text reads use no option added after that release. The link read of section 3.5 uses `pdfinfo -url`, which poppler added in release 21.11.0.

### R10.3 New section 3.5

Add directly before this line:

```existing
## 4. Folding and matching
```

> ### 3.5 Link addresses in a PDF
>
> - **What is read.** For each input file whose name ends in `.pdf` (any case), after its two `pdftotext` reads, the check runs `pdfinfo -url` once, naming the file as they do (a path that starts with `-` is passed as `./` followed by the path; bytes already read are passed on standard input, with `-` as the name). Neither `-f` nor `-l` is given, and every page is listed.
> - **A link address** is an address that `pdfinfo -url` lists: the web-address (URI) action of a link on a page. Every kind of address counts, whatever its scheme (`https:`, `mailto:`, `file:`, `javascript:`, `data:`) or with none. A relative address is listed joined to the document's base address when it has one.
> - **The output.** Standard output is the line `Page  Type          URL`, then one line for each address: any spaces, the page number, two spaces, a type of one word, one or more spaces, and the address. Only a line feed ends a line.
> - **Bytes to text.** An address that starts with the bytes FE FF is read as UTF-16BE, and one that starts with FF FE as UTF-16LE, without those two bytes. Any other is read as UTF-8 when all of it is valid UTF-8, and as Latin-1 otherwise.
> - **Two readings.** Each address is compared **as written** and **percent-decoded**. The percent-decoded reading takes the address as written, replaces each `%` that two hexadecimal digits follow with that byte, once, and reads the result by the rule above. A `%` without two such digits stays. A `+` is not turned into a space. Each of the two is also read as UTF-8 with every byte that is not valid UTF-8 replaced by U+FFFD, so a stray byte elsewhere in the address does not hide a listed word. An entry matches an address when it matches any of these readings. In an address that starts with FE FF or FF FE, the `%` escapes are looked for in its text and, separately, in its bytes; the bytes with their escapes replaced are read only as UTF-8 with replacements.
> - **Matching.** Each reading is matched as a file name is (section 6): folded as section 4 says, in its three forms and in the three forms after the soft-hyphen rule, with the `word` flag honoured. An entry matches an address when it matches any reading. Addresses are never joined to each other or to the page text.
> - **Length and control** are not changed: link addresses add nothing to a file's length, and a control is not looked for in them.
> - **Links that cannot be read.** The file is DEAD (section 7, case 6), with one of these reasons, and is never OK: `pdfinfo not found`, when the program cannot be found (except as the next point says); `pdfinfo failed`, when it cannot start, runs longer than 60 seconds or exits with a status other than 0; `links not all read`, when it writes anything to standard error, or its standard output does not have the shape above. The last is needed because, for some damage, `pdfinfo` exits 0, lists no address and says so only on standard error. Nothing that `pdfinfo` writes is printed.
> - **A PDF this tool wrote, without poppler.** When `pdftotext` cannot be found, the check reads the text of a PDF that this tool wrote with the tool's own reader, so section 7, case 6 does not apply to that read. When `pdfinfo` cannot be found, such a PDF (one that carries this tool's `/Producer` mark) has no link addresses if its bytes hold none of `/Annot`, `/URI`, `/ObjStm` and `/Encrypt`. Any other PDF is DEAD, `pdfinfo not found`. The four names are looked for as written: a file changed by hand so that it spells one with a `#` escape (`/Ann#6Fts`) is not noticed.
> - **Known limit: what is not read.** `pdfinfo -url` leaves these out and says nothing, so a listed word in one of them does not fail the file: the address on a form button or on any annotation that is not a link; an action run when the document or a page is opened, or on a mouse event; a bookmark; every action after the first in a chain of actions; a link's previous-address (`/PA`) action; and a link that opens another file, starts a program, runs a script, sends a form or jumps within the document (also when that link carries a web address as well), even where its target is written as a web address. The check also does not read the document's properties, the text of comments, bookmark titles or attached files.
> - **Known limit: what is not matched.** A listed word is missed when the address holds a line break inside a listed word or between two of its words (`pdfinfo` writes `?` for a line break), a tab inside a word, or a control character such as byte 01 inside a word or between two, encodes it twice, writes one of its letters in Latin-1, as a byte or as a `%` escape, in an address that starts with FE FF or FF FE, carries it in an `xn--` domain name, carries it in another encoding, such as base64 in a `data:` address, splits it over two links, or writes `-`, `_` or `+` where the entry has a space. In a UTF-16 address, a character whose code holds the byte 0A or 0D is garbled, and when the document has a base address the whole of a UTF-16 address is. The known limits, this one and the one above, give examples of what is missed; they are not a complete list.
> - **Versions.** Measured on poppler 26.07.0. A `pdfinfo` without `-url`, or one whose output has another shape, makes the file DEAD, never OK.

### R10.4 Section 6, output

Replace this:

```existing
`<k>` is the number of distinct entries matched in the file's name or text.
```

with:

> `<k>` is the number of distinct entries matched in the file's name, text or link addresses.

Replace this:

```existing
An entry matched in both appears once in each group;
```

with:

> Last, for a PDF, one line per entry matched in a link address, in entry order: `<label>:0: entry #<N> (link address, page <p>)`, where `<p>` is the lowest page that has a matching address. Neither the entry nor the address is printed. An entry matched in more than one of the three appears once in each of those groups;

After this sentence:

```existing
The output never contains a list entry, a note, a matching path, the list file's path, or text quoted from the input.
```

add:

> A link address, and anything `pdfinfo` writes, is text from the input.

### R10.5 Section 7, when it cannot run

After this sentence:

```existing
6. it cannot be read, or it is a PDF and `pdftotext` is missing or fails on either of its two reads (section 3.2).
```

add:

> A PDF is also DEAD under this case when its link addresses cannot be read (section 3.5).

The exit statuses of section 6 are unchanged. A link match alone is a FAIL, so exit 1. Links that cannot be read make the file DEAD, so exit 2, and a DEAD file gets no finding lines, even when its text or name matches.

### R10.6 Section 8, rules

After this line:

```existing
- It never reports a file clean that it did not read in full.
```

add:

> - For a PDF's links, "in full" means the addresses section 3.5 reads. A place it lists as not read can hold a listed word in a file reported OK.

### R10.7 Section 9, decisions

After this sentence, the end of decision 4:

```existing
A PDF's default text does not get the rule, so 10.11 and its test are unchanged.
```

add:

> 5. **Link addresses** (revision 10). A link's address goes out with the file, and neither text read holds it, so the check reads the addresses too. It uses `pdfinfo`, which comes with poppler as `pdftotext` does. **This changes an answer,** as section 3.5 says.

### R10.8 Section 10, known answers

Replace this line of 10.5:

```existing
- A PDF with `pdftotext` absent from `PATH`: DEAD. Exit 2.
```

with:

> - A PDF that this tool did not write, with `pdftotext` absent from `PATH`: DEAD. Exit 2.

Replace this, in 10.8:

```existing
Every run in 10.1 to 10.7, 10.9, 10.11 and 10.12 is captured.
```

with:

> Every run in 10.1 to 10.7, 10.9 and 10.11 to 10.13 is captured.

In 10.11, after this sentence:

```existing
Below, a block in brackets stands for the padding, the block's lines, then the padding, each line ending in a line feed, so the block's first line is line 13.
```

add:

> Since revision 10 every run against a stand-in `pdftotext` also has a stand-in `pdfinfo` beside it, which writes the header line of section 3.5 and nothing else, and exits 0.

Add at the end of section 10:

> ### 10.13 PDF link addresses
>
> Each PDF is invented and written by the generator as in 10.11: one page unless stated, holding the padding, the line `see the page`, then the padding, with each address below on a link annotation. Every run uses `--control "Example Corp"`.
>
> | File | Link addresses (and any other content) | List | Result |
> |---|---|---|---|
> | `link.pdf` | `https://example.invalid/moonshot` | L1 | `FAIL  link.pdf: 1 entries`, then `link.pdf:0: entry #4 (link address, page 1)`. Exit 1 |
> | `linkpct.pdf` | `https://example.invalid/turnkey%20synergy` | L1 | FAIL, entry 1, page 1. Exit 1 |
> | `linkmail.pdf` | `mailto:someone@example.invalid?subject=rockstar%20ninja` | L1 | FAIL, entry 2, page 1. Exit 1 |
> | `linkpage.pdf` | three pages; `https://example.invalid/moonshot` on page 3 | L1 | FAIL, entry 4, page 3. Exit 1 |
> | `linktwice.pdf` | two pages; on page 2, `https://example.invalid/about` and `https://example.invalid/moonshot` | L1 | FAIL, entry 4, page 2. Exit 1 |
> | `linktext.pdf` | the test line is `we saw a moonshot`; `https://example.invalid/moonshot` | L1 | `FAIL  linktext.pdf: 1 entries`, then `linktext.pdf:13: entry #4 (1 x)` and `linktext.pdf:0: entry #4 (link address, page 1)`. Exit 1 |
> | `linkutf16.pdf` | `https://example.invalid/Großweg`, written as UTF-16BE | L2 | FAIL, entry 2, page 1. Exit 1 |
> | `linklatin1.pdf` | `https://example.invalid/café`, the `é` as the one byte E9 | L2 | FAIL, entry 5, page 1. Exit 1 |
> | `linkpctcafe.pdf` | `https://example.invalid/caf%C3%A9` | L2 | FAIL, entry 5, page 1. Exit 1 |
> | `linkword2.pdf` | `https://example.invalid/a%20fix` | L2 | FAIL, entry 4, page 1: the `word` flag holds in the percent-decoded reading. Exit 1 |
> | `linkword.pdf` | `https://example.invalid/prefix` | L2 | OK. Exit 0 |
> | `cleanlink.pdf` | `https://example.invalid/about`, `mailto:someone@example.invalid` | L1 | `OK    cleanlink.pdf: 0 of 5 entries (control found; <c> chars)`. Exit 0 |
> | `linkbaduri.pdf` | a link whose address is the number 7 | L1 | `DEAD  linkbaduri.pdf: pdftotext failed`: `pdftotext` warns about the link too and is read first. Exit 2 |
> | `linkbadtext.pdf` | `https://example.invalid/about`, and a link whose address is the number 7 | L1 | DEAD, `pdftotext failed`, as above. Exit 2 |
> | `linkbadlist.pdf` | the page's annotation list is a dictionary, not an array | L1 | DEAD, `pdftotext failed`: `pdftotext` complains about the annotation list and is read first. Exit 2 |
> | `linkdash.pdf` | `https://example.invalid/turnkey-synergy` | L1 | OK: the known limit for spaces. Exit 0 |
> | `linkdouble.pdf` | `https://example.invalid/moon%2573hot` | L1 | OK: decoded once. Exit 0 |
> | `linknl.pdf` | `https://example.invalid/moon`, a line feed, `shot` | L1 | OK: the known limit for line breaks. Exit 0 |
> | `linkbutton.pdf` | `https://example.invalid/moonshot` on a form button, not on a link | L1 | OK: the known limit for what is not read. Exit 0 |
>
> **Stand-ins.** For a file `x.pdf`, against L1, with a stand-in `pdftotext` whose two reads both give [`nothing listed`] unless stated:
>
> | Stand-in `pdfinfo` | Result |
> |---|---|
> | writes a usage message to standard error and exits 99 (a `pdfinfo` without `-url`) | `DEAD  x.pdf: pdfinfo failed`. Exit 2 |
> | absent: `PATH` holds only the `pdftotext` stand-in | `DEAD  x.pdf: pdfinfo not found`. Exit 2 |
> | writes the header line, one line to standard error, and exits 0 | `DEAD  x.pdf: links not all read`, and the output does not hold that line. Exit 2 |
> | writes the header line and then a line of another shape | `DEAD  x.pdf: links not all read`. Exit 2 |
> | writes nothing and exits 0 | `DEAD  x.pdf: links not all read`. Exit 2 |
> | exits 1, while both text reads give [`a turnkey synergy here`] | `DEAD  x.pdf: pdfinfo failed`, and no finding line. Exit 2 |
>
> A run for a file named `-x.pdf`, given after `--`, logging the stand-in `pdfinfo`'s arguments, shows exactly one call: `-url ./-x.pdf`.
>
> **A PDF this tool wrote, with neither program on `PATH`,** runs with `--min-chars 0` and a control its text holds. `own.pdf`, made by `build`, holding nothing listed: OK, exit 0. The same with a listed word in its text: FAIL, exit 1. `own.pdf` with the line `% /Annot` added at its end: `DEAD  own_annot.pdf: pdfinfo not found` (the file is saved as `own_annot.pdf`). Exit 2.

## Revision 11 (signed 2026-12-22): link addresses that were not read

Drafted on 2026-12-22 for the owner's signature, for 0.41.0. It changes parts of section 3.5 and of the lines revision 10 adds; the text above is left as signed. **This changes an answer:** where revision 10 made a PDF DEAD because `pdfinfo` was missing, and where an older `pdfinfo` cut an address short and the file read OK, the file is now checked on its text and name and its line says `link addresses NOT READ`.

### R11.1 Which pdfinfo is trusted

Add to section 3.5:

> - **Which `pdfinfo`.** Once in a run, before the first listing, the check runs `pdfinfo -v`, with the same 60-second limit. The version is **new enough** only when the command starts, ends in time, exits `0`, and the first line it writes to standard error is exactly `pdfinfo version X.Y.Z`, three whole numbers, with `X.Y.Z`, compared number by number, 26.07.0 or later. A missing program, any other line and any other outcome are **not new enough**. An older release cuts an address at its first zero byte and says nothing.
> - **Not new enough.** A PDF's link addresses are **not read**. The check still runs `pdfinfo -url`; every line of its standard output that has the shape above is matched, and an entry that matches one FAILs the file as section 6 says. Such lines are matched even when the program then fails, exits with a status other than 0, writes a line of another shape or writes to standard error, and none of those makes the file DEAD. No match there does not mean there is none.
> - **New enough.** "Links that cannot be read" applies as written above: the file is DEAD. That includes `pdfinfo not found`, when `pdfinfo -v` ran and `pdfinfo -url` then cannot be found.
> - **No `pdfinfo` at all.** A PDF's link addresses are not read; it is not DEAD for that. A PDF this tool wrote whose bytes hold none of the four names has no link addresses, as above, and its line says nothing about links.

This replaces, in "Links that cannot be read", the words "(except as the next point says)" and the sentence "Any other PDF is DEAD, `pdfinfo not found`.", and in "Versions" the sentence "A `pdfinfo` without `-url`, or one whose output has another shape, makes the file DEAD, never OK.", which now holds only for a new enough version.

### R11.2 What the output says

Add to section 6:

> For every PDF whose link addresses were not read and that is not DEAD, its status line on standard output ends `; link addresses NOT READ`: `OK    <label>: 0 of <n> entries (control found; <c> chars); link addresses NOT READ`, or `FAIL  <label>: <k> entries; link addresses NOT READ`. The exit status is the one the file's line would have without those words. `ready` prints these lines as they are; when it cannot judge, it prints its own `cannot run` line and no verdict, as before.

### R11.3 Requiring the links

Add to the options table of section 3.0:

> | `--links-required` | A PDF whose link addresses were not read is DEAD, with the reason `links not read` (section 7, case 6), and gets no finding lines. It may be given more than once. A file that would FAIL on an address an older `pdfinfo` did list is DEAD too: `--links-required` wins. |

In the help summary of section 3.4, the second usage line becomes `    [--min-chars N] [--links-required] FILE...`, and this line is added after the `--min-chars` line:

```text
  --links-required  a PDF whose link addresses were not read is DEAD
```

`ready` does not take this option.

### R11.4 Rules

Add to section 8:

> - A PDF whose link addresses were not read may be reported OK, for its text and its name only, and only with the words of section 6 on its line. This is the one exception to "It never reports a file clean that it did not read in full." and to revision 10's sentence on what "in full" means.

In section 7, the sentences "A PDF is also DEAD under this case when its link addresses cannot be read (section 3.5)." and "Links that cannot be read make the file DEAD, so exit 2, and a DEAD file gets no finding lines, even when its text or name matches." now hold for a new enough `pdfinfo` and for `--links-required`, and for no other case.

### R11.5 Known answers

Every stand-in `pdfinfo` anywhere in section 10, the one revision 10 adds to 10.11 included, also answers `-v` with `pdfinfo version 26.07.0` on standard error unless stated. So the stand-in answers hold as written, with three changes, which replace the text they name:

- The 10.13 row for an absent `pdfinfo` becomes: OK, the line ending `; link addresses NOT READ`. Exit 0.
- "shows exactly one call: `-url ./-x.pdf`" becomes: shows exactly two calls, `-v` and then `-url ./-x.pdf`.
- "`DEAD  own_annot.pdf: pdfinfo not found` (the file is saved as `own_annot.pdf`). Exit 2." becomes: OK, the line ending `; link addresses NOT READ` (the file is saved as `own_annot.pdf`; with `pdftotext` on `PATH` and no `pdfinfo`, and with neither program). Exit 0.

Every answer in section 10 that reads a real PDF assumes a new enough `pdfinfo`. With an older one, each PDF's OK or FAIL line ends `; link addresses NOT READ`, and a link finding appears only where that release lists a matching address.

These are added, each against L1, for a file `x.pdf` whose text holds nothing listed:

| Stand-in `pdfinfo` | Result |
|---|---|
| `-v` says `pdfinfo version 24.02.0`; `-url` lists no address | OK, NOT READ. Exit 0 |
| `-v` says 24.02.0; `-url` lists `https://example.invalid/moonshot` on page 1 | `FAIL  x.pdf: 1 entries; link addresses NOT READ`, then the link finding line. Exit 1 |
| `-v` says 24.02.0; `-url` writes the header and that same line, then exits 1 | the same FAIL, NOT READ. Exit 1 |
| `-v` says 24.02.0; `-url` writes nothing and exits 1 | OK, NOT READ. Exit 0 |
| `-v` says `pdfinfo version 4.05 [www.xpdfreader.com]`; `-url` lists no address | OK, NOT READ. Exit 0 |
| `-v` says 24.02.0, run with `--links-required` | `DEAD  x.pdf: links not read`. Exit 2 |

A `ready` run over a file whose links were not read prints that file's line with the words.

**The version boundary.** Two real PDFs show it: `linkutf16.pdf` of 10.13 (list L2), and `linkzero.pdf`, whose one link address is `https://example.invalid/`, a zero byte, then `moonshot` (list L1). With poppler 26.07.0 each FAILs on its link. With Ubuntu 24.04's poppler (24.02.0) each file's line ends `; link addresses NOT READ`. Both results are run and read by name before release: the first on a machine with 26.07.0 itself, the second in CI.

## Revision 12: a listed word split by a control character

**This changes an answer:** a file, file name or link address where a control character split a listed word was OK and now FAILs, and a file with such a name is printed as `file #<i>`.

Line 65, `an entry's count in a PDF is the largest of its counts in the six.` becomes:
> an entry's count in a PDF is the largest of its counts in the six and in the split readings of section 4.

Line 72, `An entry's count in the file is the largest of its counts in the six forms.` becomes:
> An entry's count in the file is the largest of its counts in the six forms and in the split readings of section 4.

Line 115, `So every file is compared in six forms, three of each text, and so is every file name (section 6).` becomes:
> So every file is compared in six forms, three of each text, and so is every file name (section 6). Each is also compared in the split readings below.

Line 126, `The count for an entry in a file is the largest of its match counts in the six forms of its two texts (section 3.2).` becomes:
> The count for an entry in a file is the largest of its match counts in the six forms of its two texts (section 3.2) and in the same forms of their split readings.

Add before line 128, `## 5. The minimum length`:
> **Split readings.** A control character is a character of Unicode category Cc. Each text, each file name and each reading of a link address is also read twice more: with certain control characters removed, and with each of them turned into one space. Each such reading is compared in the three forms, before and after the soft-hyphen rule. In a file's text (both texts of a PDF) the characters are the control characters that are not whitespace, such as U+0000, U+0001 and U+007F. In a file name they are every control character, line feed and carriage return included; in a link address, every control character except line feed and carriage return; so in both also tab, U+000B, U+000C, U+001C to U+001F and U+0085. List entries and controls get no split reading, and the length and the control are not taken from one.
>
> **Known limit: split words.** A listed word is missed in a file's text when a line break, a tab, U+000B, U+000C, U+001C to U+001F or U+0085 splits it inside a word (a line-end hyphen is handled by forms 2 and 3); when control characters split it both inside a word and between two words; and, in a PDF's page text, when `pdftotext` drops what stood between two words (measured on 26.07.0: bytes 01, 09, 0A, 0B, 0C and 0D in a page's text string). To catch that, list the joined spelling as an entry of its own. In a file name, that two-places case is missed. This check finds listed words left in by accident; someone who sets out to hide a word from it can.

After line 149's sentence `For every file, section 3.2 says which of its two texts the line is counted in.` add:
> A match found only in a split reading never moves a line: if an entry matches without one, its line is as above. Otherwise it is the earliest line on which a match begins in a split reading, for a PDF of the default text if one matches there, else of the layout text.

Line 134, `So does a path that matches in any of the three forms of the path after the soft-hyphen rule of section 3.2 (revision 8).` becomes:
> So does a path that matches in any of the three forms of the path after the soft-hyphen rule of section 3.2 (revision 8), or in a split reading of it (section 4).

Line 565, `folded as section 4 says, in its three forms and in the three forms after the soft-hyphen rule,` becomes:
> folded as section 4 says, in its three forms and in the three forms after the soft-hyphen rule, and in the split readings of section 4,

Line 570, ``A listed word is missed when the address holds a line break inside a listed word or between two of its words (`pdfinfo` writes `?` for a line break), a tab inside a word, or a control character such as byte 01 inside a word or between two, encodes it twice,`` becomes (the rest of the point is unchanged):
> A listed word is missed when the address holds, as a raw byte inside a listed word or between two of its words, a character that `pdfinfo` writes as `?` (measured on 26.07.0: 07, 08, 0A to 0F, 1B and 7F, so line breaks, U+000B and U+000C among them), holds a `%`-escaped line break inside a listed word, holds control characters both inside a listed word and between two of its words, encodes it twice,

### 10.14 Split words

| # | Input | Expected | Fault it catches |
|---|---|---|---|
| 1 | text `quillback\x01harbor` | FAIL, entry 1, line 13 | no spaced reading |
| 2 | text `moss\x01wick` | FAIL, entry 2 | no removed reading |
| 3 | texts `moss\twick`, `moss\nwick`, `moss\x0bwick`, `moss\x0cwick` | OK each | whitespace removed from file text |
| 4 | name `moss<TAB>wick.txt` | `file #1`, `(file name)` | names given only the text set; name printed |
| 5 | name `moss<LF>wick.txt` | `file #1`, `(file name)` | a line break in a name left unread; name printed |
| 6 | real PDF links (`pdfinfo` 26.07.0): raw 01 between, raw 00 inside, `%09` inside, `%0C` inside | FAIL, `link address, page 1` | links not split-read |
| 7 | real PDF links `quillback?harbor=1`, `mailto:a@example.invalid?body=moss%0D%0Awick` | OK | `?` or line break treated as removable |
| 8 | `moss\x01wick` on line 13, `mosswick` on line 15 | `:15: entry #2 (2 x)` | line moved; counts summed |
| 9 | list entry and text both holding `moss\x01wick` | FAIL | split readings replacing today's |
| 10 | `quill\x01back\x01harbor`; PDF page text `quillback\001harbor` | OK | a stated limit changing unnoticed |
| 12 | PDF page text `quillback\001harbor`, with a fourth entry `quillbackharbor` | FAIL, entry 4 | the named way round not working |

## Revision 13 (signed 2026-12-23)

Nothing above is edited. Where this section and the sections above disagree, this section governs.

**This changes an answer:** a named-pipe list whose first writer came after more than 60 seconds was read, and the run now exits `2`.

**R13.1 A list that is a named pipe.** This adds to section 7, case 3. When the list is a named pipe that no program has opened for writing, `barred` waits at most 60 seconds for one. If none has, the run exits `2` with `cannot run: the list file cannot be read`. Once a writer has opened it, reading is not limited. A process substitution, such as `--list <(command)`, is read as before, however long the command takes. `absence`, which reads its list as `barred` does, waits the same way.
