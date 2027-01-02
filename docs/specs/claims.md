# Claim gate: behaviour spec

Status: accepted; signed by the owner on 2026-12-22 (sha256 8c93e821212448239900ba1a3d94291d6560540af0e353e815959ec41688f8e7, of the file as it then read; the status words changed after are not in it). Revision 8 signed by the owner on 2026-12-22 (sha256 0531874d97ed168e76f683b8d1a0220601e2d6af1291bf8730fca9a47488cb86, of the file as it then read marked draft; the status words changed after are not in it). Revision 9 signed by the owner on 2026-12-22 (sha256 a3271f85aba5857743f8e6365de9ce0bf7ba949b1c2bfb5acde2a540cea4fe70, of the file as it then read marked draft; the status words changed after are not in it). Revision 10 signed by the owner on 2026-12-23 (sha256 fbe2ca2fd8b3b9fd2146a8f0635c53973c1c62e8ccb2108b55906e5efd8061f5, of the file as it then read marked draft; the status words changed after are not in it). Revision 11 signed by the owner on 2026-12-23 (sha256 1d5940a38119e070a9ed48c7f7a65590804541547496a2def4412e1383b5282c, of the file as it then read marked draft; the status words changed after are not in it). Revision 12 signed by the owner on 2026-12-23 (sha256 813822bf2487d9dc03c375fcdf7f9c1a2e43031e57e41ac9017e26da68e8d941, of the file as it then read marked draft; the status words changed after are not in it). Revision 13 signed by the owner on 2026-12-23 (sha256 4faccb2e3e68b4c82dd0843b53ca718bd28a9ec02185c162905aebe8d3bec185, of the file as it then read marked draft; the status words changed after are not in it).
Date: 2026-12-31.
Revision: 15. Says that a `##` heading typed with a final colon is also refused when the same words without it are a refused entry (the section at the end; signed 2027-01-01). Revision 14. Adds R14.1, the minus boundary, read with section 3.5 after the number boundary bullet (the section at the end; signed 2026-12-30). Revision 13. Says that a CSV claims list not named `claims.csv` is called `the list file` (the section at the end; signed 2026-12-23). Revision 12. Says that a withdrawn entry is not offered as the closest approved sentence under the flag (the section at the end; signed 2026-12-23). Revision 11. Says how `claims` checks a statement and which rows of the approval record count for it (the section at the end; signed 2026-12-23). Revision 10. Says which `claims` form does not read the approval record without the flag (the section at the end; signed 2026-12-23). Revision 9. Adds R9.1: an `approvals.csv` that repeats a column the tool reads is refused (the section at the end; signed 2026-12-22). Revision 8. Adds R8.1: a claims list in CSV that repeats a column the tool reads is refused (the section 'Revision 8'; signed 2026-12-22). Revision 7. Says that `claims --placement` runs under claims-placement.md (the section 'Revision 7'). Revision 6. Adds the CSV claims list `record/claims.csv` and the approval record `approvals.csv` (the section 'Revision 6'). Revision 5. The signed spec (sha256 2bf488738fc0aaa18836905498feedb6ff079535e4c585f3e5be48162ad91a6a) is reproduced below verbatim. The maintainer signed it on 2026-12-10. It is revision 3's signed text (sha256 501ba425adf6270ac0578ab7ff625a87ff2dce6115cf7cd96f1842aa13b54837) with the changes its own Revision line lists. On 2026-12-10 the maintainer also signed the addition of `--control "build"` to row 9.51; the previous signed hash of revision 4 was 718bcc7be098ed39c85c6b501f69010cfac5ff3efb6eace873de4ac0826ce2b7. The whole of this file before this revision has sha256 8cf1bbc15a4b68501538fb27fe2e270819fb87ff11b97b879a7f6069cdf24691. The build readings of revision 1 follow the signed spec and still apply.

## Signed spec

<!-- signed spec begins: sha256 2bf488738fc0aaa18836905498feedb6ff079535e4c585f3e5be48162ad91a6a -->
# Claim gate: behaviour spec

Status: revision 4, drafted on 2026-12-10 for the owner's signature, after revision 3. Revision 4 follows the owner's rulings of 2026-12-10 that where a line breaks must not decide whether a sentence passes, and that a changed sentence should be shown beside the closest approved one. The provenance statement of revision 3 still applies to the quote check.
Date: 2026-12-10.
Revision: 4. A stretch of unlisted sentences that spans line breaks is tried again with each line break as a boundary, and passes when every piece matches an approved entry (section 4, Lines). Each `unlisted` finding is followed by a line naming the closest approved sentence, or saying none is close, and one line per run says how the pair was chosen (section 6). The privacy promise changes: output may now hold the sentence of an approved entry that covered nothing, on a closest line only (section 6, Privacy). **Revision 4 changes output with and without either option**: every run with an `unlisted` finding gains lines, so 9.3, 9.4, 9.5, 9.6, 9.8, 9.11 and 9.26 change, and a file whose lines are each approved can now pass where it failed. It changes no exit status for any revision 3 known answer. Revision 3 added `--require-local-sources` and the no-source report; revision 2 added the quote line, `--check-sources` and the number boundary.

The command is `<cli> claims` (working name; the release names it).

Every example in this file and in the tool's fixtures is invented. None of it comes from a real person's résumés, postings, employers or claims.

## 1. Purpose

Fail when a sentence in your career copy has no matching entry in a claims list you approve. A sentence you changed is a new sentence: it fails until you approve it again. The tool never decides whether a claim is true. Approving it is yours. Where your copy breaks its lines does not decide anything: an approved line passes on its own line or wrapped across lines. When a sentence fails as unlisted, the output shows the closest approved sentence beside it, so you can see what changed. That pairing never approves anything.

## 2. Scope

In:
- one claims list file;
- one or more named input files: plain text, Markdown read as text, and PDFs;
- folding, so that case, a ligature, an invisible character, a curly quote or a non-breaking hyphen cannot make an approved sentence fail, or an unapproved one pass;
- a positive control on every file;
- on request, a report of approved entries that no input file uses;
- on request, a quote check: each quote written under an entry is looked for, word for word, in the local file the entry cites as its source (section 3.5).

Out:
- judging whether a claim is true, checking the claim's sentence itself against its source, or fetching anything over the network;
- reading a source that is an Office file, or a git commit subject as a source; both are out of scope for this release and left for a later one;
- suggesting or rewriting wording, or ranking it by quality. Showing the approved sentence with the fewest changed words beside an unlisted one (section 6) is a fixed measure of difference: it suggests nothing, and it changes no result;
- Markdown inline markup: `**`, `_`, backticks and link syntax are ordinary text (section 4, known limits);
- any decision about what belongs on the list. The list is the user's data.

## 3. Inputs

### 3.0 Options

| Option | Meaning |
|---|---|
| `--list FILE` | The claims list. Required, given exactly once. |
| `--control TEXT` | A control string. Required; may be given more than once. A file passes its control when it contains any one of them (section 3.3). |
| `--stale-check` | Also report approved entries that no input file uses (section 6). Repeating it changes nothing. |
| `--check-sources` | Also check each quote against its entry's source (section 3.5). Repeating it changes nothing. |
| `--require-local-sources` | Run every check of `--check-sources`, which it implies, and also fail an approved quote it could not check (unverified) and an approved entry with no source (section 3.5). Repeating it changes nothing, and giving `--check-sources` as well changes nothing. |
| `-h`, `--help` | Write the fixed summary of section 3.4 to standard output and exit `0`, under the same rules as barred.md section 3.0: it reads no list, control or input file, and wins over every other argument; after `--`, every argument is a file name. |

Every other argument is an input file.

### 3.1 The claims list

- UTF-8 text, with the same rules as barred.md section 3.1 for the byte-order mark, line ends, blank lines and `#` comment lines. A file that is not valid UTF-8 cannot be used (section 7).
- One entry per line, in tab-separated fields:
  1. **status**: `approved`, `proposed` or `refused`, in any case;
  2. **sentence**: the text of the claim, one or more sentences as they should appear in the copy;
  3. **source** (optional): where the claim's evidence lives, in any form the user likes (a file path, a URL, a record id). It is the third field trimmed of surrounding whitespace; an entry has no source when it has no third field or that field is empty once trimmed. It is never printed. With `--check-sources`, it is read as a file path relative to the folder of the list file (section 3.5);
  4. anything after a third tab is a note. A note is never matched and never printed.
- A **quote line** is a line whose first field, trimmed of whitespace and in any case, is `quote`. Its second field is the **quote**: a phrase that should appear word for word in the entry's source. Anything after a second tab on a quote line is a note, never read and never printed. A quote line belongs to the nearest entry line above it; blank lines and `#` comment lines between them are skipped, as everywhere in the list. A quote line is not an entry and takes no entry number. An entry has at most one quote line.
- Entries are numbered from 1 in file order, counting only entry lines. Output names an entry only by this number.
- The list cannot be used (section 7) when any entry has an unknown status, has no sentence field, or has a sentence that is empty once prepared (section 4), or when two entries have the same prepared sentence, whatever their statuses. The message names both entry numbers and no text.
- The list also cannot be used when a quote line comes before the first entry line; when an entry has two quote lines; when an entry with a quote line has no source; or when a quote line has no second field, or its quote holds no letter or digit once prepared (section 4). These hold with and without `--check-sources`. They are checked in file order as the list is read, alongside the unknown-status and no-sentence checks, and for one quote line in the order just given; the same-sentence check comes after the whole list is read. Each message names the entry number and no text (section 7).

### 3.2 Input files

- A file whose name ends in `.pdf` (any case) is read as the text `pdftotext` writes for it in its default mode, as barred.md section 3.2 says, with the same known limit for wraps inside a page.
- Any other file is read as UTF-8; each invalid byte sequence becomes U+FFFD and is not fatal. A sentence holding one will not match an entry, so it fails rather than passes.
- Line breaks and line numbers follow barred.md section 3.2.

### 3.3 The control

As barred.md section 3.3: prepared as section 4 says and matched as a substring of the file's prepared text. With no usable control, the run cannot go ahead (section 7).

### 3.4 The help summary

The summary is the text below, byte for byte, ending in one line feed.

```text
usage: track-record claims --list FILE --control TEXT [--control TEXT]...
    [--stale-check] [--check-sources] [--require-local-sources] FILE...

Fail on any sentence your claims list has not approved.

  --list FILE      the claims list (required)
  --control TEXT   a string each file must hold (repeatable, any one counts)
  --stale-check    also report approved entries no file uses
  --check-sources  also check each quote against the source file it cites
  --require-local-sources
                   like --check-sources, and fail an approved quote it could not check
                   or an approved entry with no source
  -h, --help       show this summary and exit

exit: 0 every sentence approved, 1 a sentence not approved, 2 a DEAD file or cannot run;
    with --check-sources, also 1 a quote not found, 2 a source that cannot be read;
    with --require-local-sources, also 1 an approved quote unverified
        or an approved entry with no source
```

### 3.5 Quotes and sources

The quote check is a port of an evidence-check method in which a quote must appear in the source it cites. It runs only with `--check-sources` or `--require-local-sources`, and only when the run goes ahead (section 7). Below, "under `--check-sources`" includes `--require-local-sources`.

- **Which entries.** Every `approved` and `proposed` entry that has a quote line is checked, whether or not any input file used it. A `refused` entry is never checked, never printed and never counted. An entry without a quote line is never checked or counted, with one exception from revision 3: an `approved` or `proposed` entry with no source is reported and counted as having no source (section 6). The check does not depend on the input files: it runs even when an input file is DEAD.
- **Resolving the source.** The source is joined to the folder that holds the list file; an absolute source stays absolute. The resulting path is looked up without following a final symbolic link. When the lookup reports that nothing is at the path (no such file, or a part of the path that is not a folder) or that no file can have that name (a name too long, a character the system refuses, including a NUL character), the quote is **unverified**: the source is not a local file (a URL, a record id, a path that does not exist) and nothing is read. Any other failure of the lookup (for example no permission to look, or a loop of symbolic links) makes the source **unreadable**, `cannot read`: a lookup that was refused never looked, so it is not evidence that the source is absent. A dangling symbolic link is something at the path, so the lookup succeeds, following it fails, and it is unreadable, `cannot read`.
- **Formats.** A source whose name ends in `.pdf`, in any case, is read as the text `pdftotext` writes for it, as section 3.2 says. Any other source must be UTF-8 text; one leading byte-order mark is dropped. No other format is read: an Office file is bytes that are not UTF-8 text.
- **Unreadable.** A source that is there but cannot be checked is **unreadable**, with a reason: `not a regular file` (a directory, a FIFO, a device or a socket, or a symbolic link to one; the path is checked before anything opens it), `cannot read` (a path the lookup was refused, for example one inside a folder without permission; a dangling symbolic link; a file that cannot be opened), `not UTF-8`, `pdftotext not found`, `pdftotext failed`, or `cannot check` for any other error.
- **Finding the quote.** The quote is prepared as a run is (section 4), one final `.`, `!` or `?` removed; the source's text is prepared the same way, without that removal. The quote is **found** when its prepared form occurs in the source's prepared text with a word boundary at each end of the quote that is a word character: the source character just outside that end is not a word character, or there is none. A word character is a letter, a number or an underscore, or a combining mark that folding leaves uncomposed. An end that is not a word character needs no boundary, so `.NET` is found in `ASP.NET`. Otherwise the quote is **not found**.
- **The number boundary.** When the prepared quote ends in a digit (Unicode category Nd), a match also needs the number to stop there: the next source character is not a digit, and is not a `.` that is followed by a digit. So `Version 2.`, prepared to `Version 2`, is not found in `Version 2.5`, and is found in `Version 2. Then we rested.` Known limits: only a `.` is tested, so `Version 2` is found in `Version 2,5`; and only the end after the quote is tested, so `2 engineers` is found in `1.2 engineers`.
- **Exit status.** An approved quote that is not found makes the exit status at least `1`. An approved source that is unreadable makes it `2`. **An unverified quote is printed and counted, and does not change the exit status, unless `--require-local-sources` is given, when an unverified approved quote makes the exit status at least `1`.** An approved entry with no source is printed and counted, and makes the exit status at least `1` only under `--require-local-sources`. A proposed entry never changes the exit status, whatever its result or option. Section 6 gives the lines.

## 4. Sentences, folding and matching

**Folding** is barred.md section 4's folding (NFKC, full case folding, NFKC again, removal of every format character), then two further steps: the hyphen (U+2010) and non-breaking hyphen (U+2011) become a hyphen-minus (U+002D); and the curly quotes U+2018 and U+2019 become `'`, and U+201C and U+201D become `"`. The en dash, the em dash and every other dash stay as they are, as in barred.md.

**Line-end hyphens.** Before sentences are found, a line-end hyphen-minus is joined as barred.md section 4, form 3 (hyphen-kept) says: `end-`, a line break, then `to-end` becomes `end-to-end`. No other form is used. A word that layout split with a hyphen (`engi-`, `neers`) becomes `engi-neers` and so fails until fixed or approved; the gate fails closed.

**Blocks.** A blank line (a line holding nothing, or only spaces and tabs) ends a block. A line that starts, after any spaces or tabs, with a **line marker** also starts a new block. The line markers are: `-`, `*`, `+` or `•` (U+2022) followed by a space or tab; one to three digits followed by `.` or `)` and then a space or tab; and one to six `#` followed by a space or tab. The marker and the whitespace after it are not part of any sentence. So each résumé bullet and each Markdown heading is its own block, with or without a final full stop.

**Sentences.** Inside a block, a sentence end is a `.`, `!` or `?`, followed by any closing quotes or brackets (`"`, `'`, `)`, `]`), followed by whitespace or the end of the block. This is tone-and-tells.md's rule, applied after folding. A sentence runs from the start of the block or just after the previous sentence end, up to and including its own end, or to the end of the block. A sentence with no letter or digit in it is skipped: it is never checked and never counted.

**Prepared form.** A run of sentences (one or more consecutive sentences in a block), an entry's sentence field and a control are each prepared by folding, turning every run of whitespace (barred.md's 29 characters, line breaks included) into one space, and trimming. A run is prepared from its whole text, from the start of its first sentence to the end of its last. For a run or an entry, one final `.`, `!` or `?` is then removed, together with any closing quotes or brackets after it. So `Led the team.` and `Led the team` are the same entry. A file's **prepared text**, used for the control, is its whole text after folding and the line-end hyphen join, with every whitespace run turned into one space.

**Matching.** An entry matches a run when the run's prepared form is exactly equal to the entry's prepared sentence. Equality is exact: an entry never matches part of a sentence, and a sentence that contains an entry and more is not matched by it. Runs let one entry cover a claim that the sentence rule splits, such as `Joined Example Corp. in 2019.`, which the rule reads as two sentences.

**Covering.** In each block, from the first sentence on, the tool takes the longest run starting at that sentence that matches an entry, of any status. The run is covered by that entry, and the search goes on after it. A sentence where no run matches is **unlisted**, and the search goes on from the next sentence.

**Lines.** After covering, each **unlisted stretch** (one or more consecutive unlisted sentences in a block) that holds a line break is tried again. Its **pieces** are its text cut at each sentence end and at each line break inside it; a line break removed by the line-end hyphen join is not a line break here. From the first piece on, the tool takes the longest run of consecutive pieces whose prepared form equals an entry, of any status, as section 4 prepares a run; the search goes on after it. When every piece of the stretch is covered this way, the stretch takes this covering, and each run in it is covered by its entry. Otherwise the stretch keeps its result from covering, and each of its sentences stays unlisted. Output does not say whether a run was found across a line break or within a sentence, and the counts in section 6 count sentences as before.

**Results.** A run covered by an `approved` entry passes, whether found by covering or by Lines. A run covered by a `proposed` or `refused` entry is a finding, and so is each unlisted sentence.

**Known limits.**
- Markdown inline markup is text. `**Led** the team` matches an entry `**led** the team`, not `led the team`.
- Table rows, block quotes and other Markdown structures that aren't line markers are read as ordinary text.
- The sentence rule has no abbreviation list. Runs cover most splits it makes (above); an entry written with the split in it always matches.
- Lines are boundaries only where the file breaks a line. Two approved entries written on one line, with no sentence end between them, are one sentence and fail as unlisted (open question Q1).
- Lines take a stretch whole or not at all. When one line of a stretch matches no entry, the whole stretch is reported, joined, as before revision 4 (open question Q2).
- Two approved lines pass together even when, read as one sentence, they say something neither says alone. Each line was approved as written.
- Lines search like covering, longest run first, and do not try every split. A stretch that only some other split would cover stays unlisted.

## 5. A file is DEAD when

- it is missing or cannot be read, or it is a PDF that `pdftotext` cannot read;
- none of the controls is found in it;
- it holds no checked sentence (section 4).

A DEAD file gets no finding lines.

## 6. Output and exit status

Each input file is labelled by its printed path, escaped as in barred.md section 6. One status line per file, in argument order:

- `OK    <label>: <s> sentences, all approved (control found)`, where `<s>` is the number of checked sentences;
- `FAIL  <label>: <k> of <s> sentences not approved`, then one finding line per unapproved run or sentence, in file order: `<label>:<line>: <kind>: <sentence>`. `<kind>` is `unlisted`, `proposed, entry #<N>` or `refused, entry #<N>`. `<line>` is the line where the run's first character stands. `<sentence>` is the run as it appears in the file, not folded, line markers removed, whitespace runs turned into one space and trimmed, escaped as printed paths are. Each `unlisted` finding line is followed directly by one closest line (below); a `proposed` or `refused` finding has none, since it names its entry;
- `DEAD  <label>: <reason>`, naming the case from section 5.

**Closest lines.** For an `unlisted` finding, the tool compares the finding's words with the words of every `approved` entry. A sentence's **words** are the maximal runs of word characters (section 3.5) in its prepared form (section 4); everything else is ignored. The **difference** `<d>` is the fewest words inserted, deleted or replaced to turn one word list into the other, and `<w>` is the word count of the longer list. An entry is **close** when `2 × <d> ≤ <w>`. The **closest approved sentence** is the close approved entry with the smallest `<d>`, ties going to the lower entry number. `proposed` and `refused` entries are never compared and never shown. The line is indented four spaces:

```text
    closest approved sentence, entry #<N> (<d> of <w> words differ): <text>
    closest approved sentence: none (more than half the words differ from every approved sentence)
```

`<text>` is the entry's sentence field as written in the list, whitespace runs turned into one space and trimmed, escaped as printed paths are. `<d>` can be `0` when the two differ only in characters that are not word characters (a dash, a comma). The closest line is shown only; it never covers a run, passes a sentence or changes a count or the exit status.

When a run printed at least one closest line, then after the file lines and before any stale line, one line:

```text
closest approved sentence: the approved entry with the fewest changed words, ties to the lower entry; shown only, it approves nothing
```

With `--stale-check`, after the file lines, one line per approved entry that covered no run in any input file of the run, in entry order: `stale entry #<N>`. Without the flag nothing about staleness is checked, because a run over one file need not use every entry.

With `--check-sources`, after the file lines and after any stale lines, one line for each checked entry (section 3.5) whose quote is not found, unreadable or unverified, in entry order; a found quote prints no line. `<S>` is the entry's status, `approved` or `proposed`, and `<r>` is the reason of section 3.5:

```text
<S>, entry #<N>: quote not found
<S>, entry #<N>: source unreadable (<r>)
<S>, entry #<N>: source unverified
```

From revision 3, after all the quote lines, one line for each approved or proposed entry that has no source, as a group, in entry order within the group. `<L>` is the number of the list file's line that holds the entry, counting every line of the list from 1, comment and blank lines included:

```text
<S>, entry #<N> (list line <L>): no source
```

Then always these four lines, last:

```text
quotes, approved: <a> found, <b> not found, <c> unreadable, <d> unverified
quotes, proposed: <a> found, <b> not found, <c> unreadable, <d> unverified
sources, approved: <e> no source
sources, proposed: <e> no source
```

Counts are printed as numbers, `0` included. Without the flag none of these lines appear.

**Privacy.** Output never contains a source field, a resolved source path, any text read from a source, a quote, a note, the list file's path, or the sentence of a `proposed` or `refused` entry that covered nothing. The sentence of an `approved` entry appears only on a closest line, whether or not that entry covered anything. A source line names the entry only by its number and, for an entry with no source, the number of its line in the list. A finding line prints only text that is in the input file. A test greps the captured output of the known-answer runs for every source and note in the fixtures and finds none. Another greps the captured output of the runs under `--check-sources` for every quote, source field and resolved source path, a string written only inside the source files, every note and the list's path, and finds none. A third greps the captured output of every known-answer run for the sentence of every `proposed` and `refused` entry in the fixtures and finds each only where the input file holds it, and finds each `approved` entry's sentence that is not in the input file only on a closest line.

**Exit status:** `0` when every file is OK and no stale entry is reported; `1` when any file FAILs or any stale entry is reported, and none is DEAD; `2` when any file is DEAD or the run cannot go ahead. With `--check-sources`, an approved quote not found makes it at least `1`, and an approved source unreadable makes it `2`; an unverified quote, an approved entry with no source, and any result of a proposed entry, change nothing (section 3.5). With `--require-local-sources`, an unverified approved quote and an approved entry with no source each make it at least `1` as well. The highest applies.

## 7. When it cannot run

The run exits `2`, writes nothing to standard output and one `cannot run: <reason>` line to standard error, naming no entry text and not the list's path, when: no input file is named; `--list` is missing, given twice, or names a file that is missing, unreadable, not UTF-8, or unusable under section 3.1; no usable `--control` is given; an option is unknown. The four quote-line reasons of section 3.1 are `a quote line comes before the first entry`, `entry #<N> has two quote lines`, `entry #<N> has a quote but no source` and `entry #<N> has an empty quote`, where `<N>` is the entry the quote line belongs to. When the output cannot be written, it follows the rule cli.md section 4 and barred.md state: exit `2`, one line `cannot run: cannot write output`, no traceback. A closed standard error never changes the exit status.

## 8. Decisions, with reasons

1. **Every sentence, no exemptions by length or position.** A three-word sentence can carry a claim ("Led forty engineers"). A gate that skips short lines or contact lines lets the claim through. Lines the user doesn't consider claims (a greeting, a contact line) are approved like any other.
2. **Three statuses.** `proposed` lets a drafter list a sentence for the owner to approve without it passing first. `refused` records a claim the owner turned down, so the same sentence fails with that reason if it comes back.
3. **Exact equality after folding.** Any edit to an approved sentence makes it a new sentence. Folding removes only differences a reader cannot see or that do not change the words (case, invisible characters, ligatures, curly quotes, the U+2010 and U+2011 hyphens, a final full stop).
4. **Hyphens.** U+2010 and U+2011 fold to a hyphen-minus here. Register item K22 notes that barred does not fold them. The owner's recommendation is that barred's next revision adopts the same fold, so both tools agree; that change is barred's, not this spec's.
5. **Sources checked only for a quote, and only on request.** METHOD.md section 5 asks every claim to link back to its source. With `--check-sources`, the gate checks that an entry's quote appears word for word in the local file its source names. It never checks the claim's sentence against the source: the sentence is how the copy puts the claim, and the quote is the evidence for it. Without the flag the source is stored and never read, so a run without it gives what revision 1 gave. From revision 3, an approved or proposed entry without a source is printed and counted under `--check-sources`; an approved one fails the run under `--require-local-sources`, and a proposed one never changes the exit status. The count has its own lines, not a place among the quote counts, because an entry with no source has no quote.
6. **The control and DEAD rules follow barred.** METHOD.md section 6: a run that finds nothing must show it was looking.
7. **A quote line, not a fourth field.** In revision 1 anything after an entry's third tab is a note. A quote in a fourth field would change the meaning of lists that already carry notes, and would make `approved<TAB>sentence<TAB><TAB>note` a list error. A first field of `quote` is an unknown status under revision 1, so no list that revision 1 accepts changes meaning.
8. **An unverified quote does not change the exit status, unless `--require-local-sources` is given, when an unverified approved quote makes the exit status at least 1.** A URL or a record id is a source this tool does not read, since it fetches nothing over the network (section 2). Such a quote was not checked, so it is neither DEAD nor a pass: it is printed and counted, so the user sees how many quotes went unchecked.
9. **Proposed entries are reported but never change the exit status.** A proposed entry already fails wherever the copy uses it (section 4, Results). Its quote result is information for the owner deciding whether to approve it.
10. **The number boundary.** A full stop is not a word character, so without it `Version 2.` would be found in `Version 2.5`, and a quote would be verified by a figure the source does not state.
11. **`--require-local-sources` implies `--check-sources`** (revision 3, by the owner's ruling). The name says what it requires. It implies the check because a strict option that ran no check would be a dead instrument. Proposed entries are untouched: section 3.5 stands, and a proposed entry never changes the exit status. A run with neither option prints nothing new, so no documented default output changes.
12. **Line breaks are layout** (revision 4, by the owner's ruling of 2026-12-10). Adding or removing a line break does not change what the copy says, so it must not decide whether a sentence passes, and the user is not told about it. Lines run only on stretches that already fail, and only take a covering in which every piece matches an entry, so a sentence that passed before still passes, and a stretch holding any unlisted words still fails. Every space as a boundary would let an entry match part of a sentence, which decision 3 rules out; a line break is a boundary the copy itself draws.
13. **The closest approved sentence** (revision 4, by the owner's ruling of 2026-12-10). A failed sentence printed alone leaves the user to find what she changed. Showing the nearest approved sentence makes the tool's decision visible. The measure is word edits because it is fixed, explainable in one line and gives the same pair for the same inputs. It is labelled closest, never source: the tool does not know which entry the user edited. Only approved entries are shown, because a proposed or refused sentence is not copy the user has accepted. The pairing never passes a sentence: approval stays hers (decision 3).

## 9. Known answers

**List L1** (tab-separated; invented):

```text
# invented list
approved	Led a team of six engineers at Example Corp.	notes/offer-letter.txt
approved	Shipped the Example importer in 2021.
approved	Joined Example Corp. in 2019.	notes/start.txt	invented note
approved	Built an end-to-end import pipeline.
proposed	Cut build times by forty percent.	notes/draft.txt
refused	Increased revenue tenfold.
```

Every run below uses `--list L1 --control "example"` unless it says otherwise.

| # | Input file (text) | Expected |
|---|---|---|
| 9.1 | `Led a team of six engineers at Example Corp. Shipped the Example importer in 2021.` | OK, 2 sentences; exit 0 |
| 9.2 | `led a team of six  engineers` / line break / `at EXAMPLE corp` (no final full stop) | OK, 1 sentence; exit 0 |
| 9.3 | `Led a team of seven engineers at Example Corp.` | FAIL, line 1, unlisted, then `    closest approved sentence, entry #1 (1 of 9 words differ): Led a team of six engineers at Example Corp.`; the method line; exit 1 |
| 9.4 | `Led a team of six engineers at Example Corp and Example Two.` | FAIL, unlisted: containing an entry is not matching it; then `    closest approved sentence, entry #1 (3 of 12 words differ): Led a team of six engineers at Example Corp.`; the method line; exit 1 |
| 9.5 | `Example work. Cut build times by forty percent.` | FAIL, 2 findings: `Example work.` unlisted, then `    closest approved sentence: none (more than half the words differ from every approved sentence)`; `Cut build times…` proposed, entry #5, with no closest line; the method line; exit 1 |
| 9.6 | `Example: Increased revenue tenfold.` on line 1, a blank line, then `Increased revenue tenfold.` | FAIL: line 1 unlisted (the whole line is one sentence), then the `none` closest line (refused entry #6 is never compared); line 3 refused, entry #6, with no closest line; the method line; exit 1 |
| 9.7 | `- Led a team of six engineers at Example Corp` / `- Shipped the Example importer in 2021` (two bullet lines, no full stops) | OK, 2 sentences; exit 0 |
| 9.8 | `- Shipped the Example importer in 2021` / `- Mentored interns` | FAIL, line 2, unlisted: `Mentored interns`, then the `none` closest line; the method line; exit 1 |
| 9.9 | `Joined Example Corp. in 2019.` | OK, 1 run of 2 sentences covered by entry #3; exit 0 |
| 9.10 | `Built an end‑to‑end import pipeline.` with U+2011 hyphens, and `--control "pipeline"` | OK, covered by entry #4; exit 0 |
| 9.11 | `Built an end–to–end import pipeline.` with en dashes, and `--control "pipeline"` | FAIL, unlisted: an en dash is not a hyphen; then `    closest approved sentence, entry #4 (0 of 7 words differ): Built an end-to-end import pipeline.`; the method line; exit 1 |
| 9.12 | `Built an end-` / line break / `to-end import pipeline.`, and `--control "pipeline"` | OK: the line-end hyphen joins, covered by entry #4; exit 0 |
| 9.13 | `Led a team of six engineers at Example Corp.` with `--stale-check` | FAIL: `stale entry #2`, `stale entry #3`, `stale entry #4`, in that order; the file line is OK; exit 1 |
| 9.14 | 9.1's file with `--control "zebra"` | DEAD, control not found; no finding lines; exit 2 |
| 9.15 | a file holding only `- * -` and blank lines, with `--control "-"` | DEAD, no checked sentence; exit 2 |
| 9.16 | L1 with a seventh line `approved	led a team of six engineers at example corp` | cannot run: entries #1 and #7 are the same sentence; nothing on standard output; exit 2 |
| 9.17 | L1 with a line `maybe	Example.` | cannot run: unknown status in entry #7; exit 2 |
| 9.18 | the output of 9.1 to 9.13 | the output of 9.1 to 9.13 contains none of `notes/`, `invented note`, or the list's path, and no sentence of a proposed or refused entry except where the input file holds it |
| 9.19 | `--help` alongside any other arguments | the summary of 3.4, byte for byte; exit 0 |

Each case's file holds its control, except 9.14.

**List L2** (tab-separated; invented), saved in the working folder with its sources under it: `evidence/offer.txt` holds `Dana Example will lead a group of six engineers at Example Corp. Ref 555-0199.`, `evidence/review.txt` holds `Dana Example cut build times by a third. Ref 555-0199.`, and `evidence` is the folder that holds them.

```text
# invented list L2
approved	Led a team of six engineers at Example Corp.	evidence/offer.txt
quote	will lead a group of six engineers
approved	Shipped the Example importer in 2021.	evidence/offer.txt
proposed	Cut build times by forty percent.	evidence/review.txt
quote	cut the build time in half
refused	Increased revenue tenfold.	evidence
quote	revenue grew tenfold
```

Every run below uses `--list L2 --control "example" --check-sources` and the input file `Led a team of six engineers at Example Corp.` unless it says otherwise. "OK" is that file's line, `OK    <label>: 1 sentences, all approved (control found)`. The added lines in 9.21 to 9.27 are each two lines, an entry line and its quote line, appended to L2.

| # | Run | Expected |
|---|---|---|
| 9.20 | L2 | OK; `proposed, entry #3: quote not found`; `quotes, approved: 1 found, 0 not found, 0 unreadable, 0 unverified`; `quotes, proposed: 0 found, 1 not found, 0 unreadable, 0 unverified`; exit 0. Entry #1's quote is found and prints no line; entry #2 has a source and no quote and is not counted; refused entry #4 is not checked |
| 9.21 | L2 with `approved	Joined Example Corp. in 2019.	evidence/offer.txt` and `quote	hired forty interns` | OK; entry #3's line; `approved, entry #5: quote not found`; counts approved 1, 1, 0, 0 and proposed 0, 1, 0, 0; exit 1 |
| 9.22 | L2 with `approved	Joined Example Corp. in 2019.	evidence` and `quote	joined the team` | OK; entry #3's line; `approved, entry #5: source unreadable (not a regular file)`; counts approved 1, 0, 1, 0; exit 2 |
| 9.23 | L2 with `approved	Joined Example Corp. in 2019.	https://example.com/records/1` and `quote	joined the team` | OK; entry #3's line; `approved, entry #5: source unverified`; counts approved 1, 0, 0, 1; exit 0 |
| 9.24 | L2 with `proposed	Joined Example Corp. in 2019.	evidence` and `quote	joined the team`, then `proposed	Built an end-to-end import pipeline.	REC-0042` and `quote	built the pipeline` | OK; entry #3's line; `proposed, entry #5: source unreadable (not a regular file)`; `proposed, entry #6: source unverified`; counts approved 1, 0, 0, 0 and proposed 0, 1, 1, 1; exit 0 |
| 9.25 | L2 saved as `lists/L2` with its sources under `lists/evidence/`, given as `--list lists/L2`; the working folder's `evidence/offer.txt` holds other text, without entry #1's quote | the output of 9.20, exit 0: each source is read beside the list. The same with entry #1's source an absolute path to `lists/evidence/offer.txt` |
| 9.26 | (a) 9.22's list with 9.3's file; (b) 9.21's list with `--control "zebra"`; (c) 9.21's list with `proposed	Built an end-to-end import pipeline.	evidence` and `quote	built the pipeline` | (a) the FAIL lines with 9.3's closest line, the method line, entry #3's line, entry #5 unreadable, the counts; exit 2. (b) `DEAD  <label>: control not found`, entry #3's line, entry #5 not found, the counts; exit 2. (c) OK, entry #3's line, entry #5 not found, `proposed, entry #6: source unreadable (not a regular file)`, the counts; exit 1 |
| 9.27 | 9.21's list with `--stale-check`; then the same with `--control "zebra"` | OK, `stale entry #2`, `stale entry #5`, entry #3's line, entry #5's line, the two count lines, in that order; exit 1. With the DEAD file: the DEAD line, no stale line, entry #3's and entry #5's lines and the counts; exit 2 |
| 9.28 | L2 with a first line `quote	will lead a group`; L2 with a last line `quote	a second quote`; L2 with `approved	Joined Example Corp. in 2019.` and `quote	joined the team`; L2 with `approved	Joined Example Corp. in 2019.	evidence/offer.txt` and a line `quote` alone | cannot run, in turn: `a quote line comes before the first entry`; `entry #4 has two quote lines`; `entry #5 has a quote but no source`; `entry #5 has an empty quote`. Nothing on standard output; exit 2; the same without `--check-sources` |
| 9.29 | L2 with the input file `Led a team of six engineers at Example Corp. Cut build times by forty percent.` | FAIL, 1 of 2: line 1, `proposed, entry #3` (a quote line takes no number); entry #3's line; the counts; exit 1 |
| 9.30 | L2 with its first quote line's first field written ` QUOTE ` (in capitals, with spaces) and, after the quote, a tab and `invented quote note` | the output of 9.20, exit 0; the note is never printed |
| 9.31 | L1 with 9.1's file | OK, 2 sentences; `approved, entry #2 (list line 3): no source`; `approved, entry #4 (list line 5): no source`; `quotes, approved: 0 found, 0 not found, 0 unreadable, 0 unverified`; `quotes, proposed: 0 found, 0 not found, 0 unreadable, 0 unverified`; `sources, approved: 2 no source`; `sources, proposed: 0 no source`; exit 0. Changed in revision 3: entries #2 and #4 are approved and have no source, and the list's comment line counts as its line 1; proposed entry #5 has one; refused entry #6 is never reported |
| 9.32 | 9.20 with `--check-sources` given twice; `--check-sources=1`; `--control --check-sources`; `--help` alongside `--check-sources` | the output of 9.20; `cannot run: unknown option --check-sources=1`; `cannot run: --control needs a value`; the summary of 3.4, exit 0 |
| 9.33 | the output of 9.20 to 9.32, and of runs with sources that are not UTF-8, a dangling symbolic link and PDFs | contains no quote, no source field, no resolved source path, no text written only inside a source, no note and not the list's path |
| 9.34 | 9.1 to 9.13 without `--check-sources`, with L1 and with L1 plus a quote line under each entry that has a source | the same standard output, standard error and exit status |
| 9.35 | L2 with `approved	Joined Example Corp. in 2019.	locked/in.txt` and `quote	joined the team`, where `locked` is a folder beside the list at mode 000 and `locked/in.txt` is a file holding the quote; then the same entry as `proposed` | OK; entry #3's line; `approved, entry #5: source unreadable (cannot read)`; counts approved 1, 0, 1, 0; exit 2. As proposed: OK; entry #3's line; `proposed, entry #5: source unreadable (cannot read)`; counts approved 1, 0, 0, 0 and proposed 0, 1, 1, 0; exit 0. The case does not apply when the run has the privileges to read through mode 000 |
| 9.36 | L2 with `approved	Joined Example Corp. in 2019.	<source>` and `quote	joined the team`, where `<source>` is a URL-like string longer than 4096 characters: `https://example.com/records/` followed by `part/` 900 times | OK; entry #3's line; `approved, entry #5: source unverified`; counts approved 1, 0, 0, 1; exit 0. The source is longer than any path the system allows, so no file can have that name |
| 9.37 | 9.23 with `--require-local-sources` in place of `--check-sources` | the output of 9.23; exit 1: an approved quote was not checked |
| 9.38 | 9.37 with `--check-sources` given as well; 9.37 with `--require-local-sources` given twice | the output of 9.37, exit 1, each |
| 9.39 | 9.24 with `--require-local-sources` | the output of 9.24; exit 0: proposed entries never change the exit status |
| 9.40 | 9.31 with `--require-local-sources` | the output of 9.31; exit 1: two approved entries have no source |
| 9.41 | 9.20 with `--require-local-sources` | the output of 9.20; exit 0: every approved quote was found, and every approved entry has a source |
| 9.42 | `--require-local-sources=1`; `--help` alongside `--require-local-sources` | `cannot run: unknown option --require-local-sources=1`, exit 2; the summary of 3.4, exit 0 |
| 9.43 | 9.1 to 9.19 with neither option | 9.1 to 9.19 with neither option: the same standard error and exit status as revision 3 gave, and the same standard output except the closest lines and method line in 9.3, 9.4, 9.5, 9.6, 9.8 and 9.11 |
| 9.44 | 9.41 with `proposed	Mentored two interns.` appended to L2, as entry #5 on list line 9; then the same with `--check-sources` in place of `--require-local-sources` | the output of 9.41, with `proposed, entry #5 (list line 9): no source` after entry #3's line and `sources, proposed: 1 no source` as the last line; exit 0, each: a proposed entry with no source is reported and counted, and never changes the exit status |

9.33's privacy check covers the runs of 9.37 to 9.42, 9.44 and 9.45 to 9.52 as well. From revision 3, every run above under `--check-sources` or `--require-local-sources` also ends with the lines `sources, approved: <e> no source` and `sources, proposed: <e> no source`; with L2, whose approved and proposed entries all have a source, they are `sources, approved: 0 no source` and `sources, proposed: 0 no source`, except in 9.44.

**List L3** (tab-separated; invented):

```text
# invented list L3
approved	Dana Example
approved	Operations Coordinator, Example Corp.
approved	Joined Example Corp. in 2019.
proposed	Mentored two interns.
approved	Operations Planner, Example Corp.
```

Every run below uses `--list L3 --control "example"` unless it says otherwise.

| # | Input file (text) | Expected |
|---|---|---|
| 9.45 | `Dana Example` / line break / `Operations Coordinator, Example Corp.` | OK, 1 sentences; exit 0. Revision 3 printed FAIL, unlisted, `Dana Example Operations Coordinator, Example Corp.` |
| 9.46 | `Dana Example Operations Coordinator, Example Corp.` on one line | FAIL, line 1, unlisted; `    closest approved sentence, entry #2 (2 of 6 words differ): Operations Coordinator, Example Corp.`; the method line; exit 1 (no line break, so Lines do not apply) |
| 9.47 | `Dana Example` / line break / `Joined Example Corp. in 2019.` | OK, 2 sentences; exit 0: entry #1 covers the first line and entry #3 the run of two sentences on the second |
| 9.48 | `Dana Example` / line break / `Mentored two interns.` | FAIL, 1 of 1: line 2, `proposed, entry #4: Mentored two interns.`; no closest line, no method line; exit 1 |
| 9.49 | `Dana Example` / line break / `Operations Analyst, Example Corp.` | FAIL, 1 of 1: line 1, unlisted: `Dana Example Operations Analyst, Example Corp.` (one line matches nothing, so the stretch keeps its covering); `    closest approved sentence, entry #2 (3 of 6 words differ): Operations Coordinator, Example Corp.`; the method line; exit 1 |
| 9.50 | `Operations Analyst, Example Corp.` | FAIL, line 1, unlisted; `    closest approved sentence, entry #2 (1 of 4 words differ): Operations Coordinator, Example Corp.` (entry #5 also differs by 1; the tie goes to the lower entry); the method line; exit 1 |
| 9.51 | with L1 and `--control "build"`: `Cut build times by fifty percent.` | FAIL, line 1, unlisted; the `none` closest line (proposed entry #5 is never compared); the method line; output does not contain `forty`; exit 1 |
| 9.52 | 9.45 with `--stale-check` | OK; `stale entry #3`; `stale entry #5`; exit 1: entries covered by Lines count as used |
| 9.53 | the output of 9.45 to 9.52, and of each with `--check-sources` | as 9.18 and 9.33; and `Mentored two interns` only in 9.48, where the input holds it |

## 10. Command line (cli.md, Revision 5)

cli.md revision 3 added `<cli> claims`: section 2 adds `<cli> claims`, run under this spec. Section 4's help list gains a fifth line, after `ab`:

- claims: fail on sentences your claims list hasn't approved

and section 4's list of levels where `-h` and `--help` are accepted adds `<cli> claims`. Section 5 adds claims to the commands that promise fixed help text (this spec, section 3.4).

cli.md revision 5 notes the quote check: section 2 ends with a sentence saying `claims` takes `--check-sources`, which also checks each quote in the claims list against the source its entry cites, and section 5 says that claims' summary lists `--check-sources` from this spec's revision 2. Section 4's help line for claims does not change. Nothing else in cli.md changes.

From this spec's revision 3, cli.md revision 7 notes `--require-local-sources`. Section 2's sentence on claims becomes: `claims` takes `--check-sources`, which also checks each quote in the claims list against the source its entry cites, and `--require-local-sources`, which runs that check and also fails an approved quote it could not check and an approved entry with no source (claims.md). Section 5 says that claims' summary lists `--require-local-sources` from this spec's revision 3. Nothing else in cli.md changes. README.md's claims section (the exit paragraph) follows in the same change.

Revision 4 adds no option and changes nothing in cli.md or in the help summary of section 3.4.
<!-- signed spec ends -->

## Build readings (maintainer, 2026-11-01)

Revision 1 edits no sentence of the signed spec. It reads points of sections 4 to 7 as stated below, and reading 8 settles a case the signed text leaves open.

1. **The count in a FAIL line.** In `FAIL  <label>: <k> of <s> sentences not approved`, `<k>` counts sentences. It does not count finding lines.
2. **A finding keeps the run as it stands in the file.** The line-end hyphen join of section 4 is for matching only. A finding prints the run as it appears in the file, with each whitespace run turned into one space, so `end-`, a line break and `to-end` print as `end- to-end`.
3. **No stale lines beside a DEAD file.** With `--stale-check`, when any file is DEAD, no `stale entry` line is printed, because a DEAD file's sentences were never checked.
4. **Counts are printed as written.** A count of one prints as `1 sentences`.
5. **DEAD reasons.** `cannot read`, the PDF message the barred check uses, `control not found`, `no checked sentence` and `is the list` (reading 8).
6. **Cannot-run reasons** are one line each, as listed in the build. A list with no entries is not unusable: it runs, and every sentence is unlisted.
7. **The line-end join comes first.** A line ending in `end-` followed by a line starting `1. ` joins into one sentence. Digits in a line marker are tested after folding.
8. **The list given as an input.** § 6's privacy promise makes the list, given as an input, a DEAD file. Section 6 says "Output never contains a source field, a note, the list file's path, or the sentence of an entry that covered nothing" and "A finding prints only text that is in the input file"; when an input is the list, both hold only if the gate refuses it. So an input that is the same file as the list (`os.path.samefile`, which counts `./L` and a symlink) is not read, and pdftotext is not run on it. It prints one line, `DEAD  file #<i>: is the list`, where `<i>` is its 1-based position among the input files, never its path (barred.md § 6, File labels). It counts as DEAD for the exit status and for reading 3. Other files are checked as usual. Known limit: a copy of the list under another name is not the same file, so it is checked like any input, and its findings can print the sources and notes it holds. The check tells files apart by identity, not by content.
9. **The PDF wrap limit is the claim gate's own (2026-11-05).** Section 3.2 reads a PDF in `pdftotext`'s default mode "as barred.md section 3.2 says, with the same known limit for wraps inside a page". Since barred.md revision 7 the barred check reads each PDF a second time with `-layout` and finds a hyphenated entry wrapped inside a page; the claim gate keeps the default read, and so keeps that limit, though the barred check no longer has it.
10. **Section 10's cli.md revision number (2026-11-19).** The signed section 10 says "cli.md revision 7 notes `--require-local-sources`". cli.md's revision 7 added `<cli> drafts`; the revision that carries this note is the next one after the one in the tree when this spec is built, which is revision 11. The signed text is not edited. cli.md's Revision line names revision 11, and its section 2 and section 5 sentences are the ones section 10 gives.
11. **The `--list` help line (2026-11-20).** Section 3.4 gives the line `  --list FILE      the claims list (required)`. Since 0.11.0, when `track-record setup` added record-folder defaults, the command has printed `  --list FILE      the claims list (required unless claims-list.txt is in your record folder)`, and that is the line it prints. The signed text is not edited: the summary is section 3.4's text with that one line changed, byte for byte. That line was later replaced by `  --list FILE      the claims list (required unless your record folder holds one)`.

## Revision 5 (signed 2026-12-11)

The maintainer signed this section on 2026-12-11: sha256 3bd20da0c13045cbe9b6ff1dc07431cfc0b9a0563363c916295b90bccf12d8f9 of this file with the heading reading `## Revision 5 (draft, not signed)` and this paragraph absent.

This draft adds `--require-approval-record`, an opt-in flag, so that an approved entry counts only when `approvals.tsv` holds a matching approval row (approve.md, revision 1). Nothing above is edited. The `Revision:` header stays at 4 until the owner signs this section. Where this section and sections 3 to 9 disagree once it is signed, this section governs the flag only.

**R5.1 The option.** Section 3.0 gains one row:

| Option | Meaning |
|---|---|
| `--require-approval-record` | Also fail an `approved` entry that has no matching row with the decision `approved` or `withdrawn` in `approvals.tsv` beside the list, or whose last such row is `withdrawn` (R5.4). Repeating it changes nothing. Without it, `approvals.tsv` is not read at all. |

**R5.2 The help summary.** Section 3.4's text changes only as below. The `--list` line is the one build reading 11 gives. The wording of the new lines is as R5.3 gives it.

```text
usage: track-record claims --list FILE --control TEXT [--control TEXT]...
    [--stale-check] [--check-sources] [--require-local-sources]
    [--require-approval-record] FILE...

Fail on any sentence your claims list has not approved.

  --list FILE      the claims list (required unless your record folder holds one)
  --control TEXT   a string each file must hold (repeatable, any one counts)
  --stale-check    also report approved entries no file uses
  --check-sources  also check each quote against the source file it cites
  --require-local-sources
                   like --check-sources, and fail an approved quote it could not check
                   or an approved entry with no source
  --require-approval-record
                   fail an approved entry with no approval record, or with its approval withdrawn
  -h, --help       show this summary and exit

exit: 0 every sentence approved, 1 a sentence not approved, 2 a DEAD file or cannot run;
    with --check-sources, also 1 a quote not found, 2 a source that cannot be read;
    with --require-local-sources, also 1 an approved quote unverified
        or an approved entry with no source;
    with --require-approval-record, also 1 an approved entry with no approval record
        or withdrawn
```

**R5.3 Output and exit status.** With the flag, each `approved` entry that fails under R5.4 gains one line, named by its entry number only. Two forms:

```text
approved, entry #<N>: no approval record
approval withdrawn, entry #<N>
```

The second form is the one approve.md section 6 gives. The second form is given when the last matching row that is `approved` or `withdrawn` is `withdrawn`. The first form is given when no matching row is `approved` or `withdrawn`. The lines come in entry order after the stale lines of section 6 and before the quote lines. A failing entry makes the exit `1`, under the rule of section 6 that `2` beats `1`. Without the flag, no line of this kind is printed and the exit status is as before. The lines hold no key, no hash, no path and no sentence.

If `approvals.tsv` exists but cannot be read, is not UTF-8, or holds a line that is not four tab-separated fields with a decision of `approved`, `refused` or `withdrawn`, the run cannot go ahead (section 7): exit `2`, with the line `cannot run: cannot read approvals.tsv`. A missing file is not an error: each approved entry then has no record and fails.

**R5.4 The matching rule.** An entry's `key` is as approve.md section 8 defines it, from the entry's prepared sentence, source field and quote as the reader returns them. Its matching rows are the rows of `approvals.tsv` with that key, and a row with another key never matches. Under the flag an `approved` entry:

- fails when no matching row has the decision `approved` or `withdrawn`, with the first line of R5.3;
- fails when the last matching row that is `approved` or `withdrawn` is `withdrawn`, with the second line of R5.3;
- passes otherwise.

A `refused` row is ignored: it neither makes an approval fail nor undoes one. So `approved` then `refused` passes, and `approved`, `withdrawn`, `refused` fails (R5.10, R5.11). Only a `withdrawn` row undoes an approval.

**R5.5 Known answers.** Invented data: a list L5 of one approved entry, `approved<TAB>Led forty engineers.<TAB>sources/resume-2019.txt`, with `quote<TAB>Led forty engineers` on the next line, and the source holding `Led forty engineers at Example Corp.` The key of that entry is `465d4a9fda95f77d7d5e4d2cde0074f8c83bea4eb49eeb56849dd1a92f366f10`.

| # | Input | Expected |
|---|---|---|
| R5.1 | L5 with `--require-approval-record`, and `approvals.tsv` holding one `approved` row with that key | the output without the flag; exit `0` |
| R5.2 | L5 with the flag and no `approvals.tsv` | `approved, entry #1: no approval record`; exit `1`; no key, hash or path printed |
| R5.3 | L5 with its source field changed to `sources/resume-2020.txt` (that file holds the same line), with the flag, and `approvals.tsv` holding the `approved` row whose key is L5's key | the same as R5.2: no approval record; exit `1`. The key differs from L5's, because the source field is part of it |
| R5.4 | L5 with the flag, `approvals.tsv` holding `approved` then `withdrawn` for the key | `approval withdrawn, entry #1`; exit `1` |
| R5.5 | as R5.4, with a further `approved` row for the key after the `withdrawn` one | exit `0`: the last matching row that is `approved` or `withdrawn` is `approved`. The tool writes this row after the person deletes the claim's lines, proposes the sentence again and says yes (`approve.md` section 6) |
| R5.6 | L5 with the flag and `approvals.tsv` holding one `refused` row for the key | the same as R5.2; exit `1`: no `approved` row exists |
| R5.7 | the known answers of revision 4, section 9, run without the flag | unchanged, to the byte; `approvals.tsv` is not opened |
| R5.8 | R5.2 with `--require-approval-record` given twice | the output of R5.2; exit `1`: repeating the option changes nothing |
| R5.9 | the output of R5.1 to R5.8 | contains none of the key, a `shown` hash, the path of `approvals.tsv` or the sentence of L5's entry, except where the input file holds that sentence |
| R5.10 | L5 with the flag and `approvals.tsv` holding `approved` then `refused` for the key | the output of R5.1; exit `0`: a `refused` row does not undo an `approved` row |
| R5.11 | L5 with the flag and `approvals.tsv` holding `approved`, then `withdrawn`, then `refused` for the key | `approval withdrawn, entry #1`; exit `1`: the `refused` row is ignored, and the last `approved` or `withdrawn` row is `withdrawn` |
| R5.12 | L5 with the flag and `approvals.tsv` holding only one `withdrawn` row for the key | `approval withdrawn, entry #1`; exit `1` |

**R5.6 Limit.** The flag reads `approvals.tsv`, which the owner's own app can write. A row forged by hand or by the app passes. This is the limit stated in approve.md section 11, and it is stated beside R5.5 as well.

## Revision 6 (signed 2026-12-22)

Written on 2026-12-19 from the shipped code (`claims.py`, `storage.py`, `cli.py`), not from a new decision. Nothing above is edited; the signed text keeps the names `claims-list.txt` and `approvals.tsv`. Where this section and the sections above disagree, this section governs.

**R6.1 A claims list in CSV.** A claims list whose path ends `.csv`, in any letter case (the record folder's `record/claims.csv`), is read as a table with a header row. It needs the columns `status` and `sentence`; `source`, `quote`, `note`, `id` and `facts` are read when present and are blank when not. A cell in one of those seven columns that holds a tab or a line break, a row with a different number of cells from the header, or a table that cannot be read is refused as section 7 refuses an unreadable list. A cell in any other column is not looked at. Each row is read as one line of the list of section 3.1, made of its `status`, `sentence`, `source` and `note` cells. A row where those four cells are blank, or where the first of them that is not blank begins with `#`, takes no number. A row whose `status` is `quote` takes no number either: it is the quote line of the entry above, and its `sentence` cell holds the quoted words. Every other row is one entry, and entries are numbered from 1 in the order of those rows, so an entry's number is not its line number in the file. An entry with a `quote` cell has the quote line of section 3.1. The gate makes no other use of the `id` and `facts` columns, and output still names an entry only by its number (section 6). Any other path is read as section 3.1 says.

**R6.2 Which list `--list` omitted finds.** The `--list` help line of build reading 11 and R5.2 names `claims-list.txt`, and that is still what the command prints. When `--list` is not given, the configured claims list is `record/claims.csv` in a record folder with `layout.txt`, or one that holds `record/claims.csv` (storage.md sections 2 and 7), and `claims-list.txt` at the top of an earlier folder without either.

**R6.3 The approval record.** Under `--require-approval-record` the record is `approvals.csv` beside a CSV list, and `approvals.tsv` beside any other list. `approvals.csv` has the header columns `date`, `decision`, `key` and `shown`; each row must have a decision of `approved`, `refused` or `withdrawn` and a key, as R5.3 says of the earlier file. An `approvals.csv` that cannot be read gives `cannot run: cannot read approvals.csv`, as R5.3 gives `cannot read approvals.tsv` for the earlier file. R5.4 and its known answers hold for either file.

**R6.4 The pdftotext fallback.** For the project's own PDFs `pdf_text` falls back to `pdf_read` when `pdftotext` is missing; the exit 2 applies to any other PDF. This qualifies the sentence of section 3.3 that begins "An approved source that is unreadable makes it `2`", and the reasons `pdftotext not found` and `pdftotext failed` in the same section.

## Revision (placement): the job a sentence sits under

`<cli> claims --placement DECLARATION RESUME.md`, with `--placement` as the first argument after `claims` and exactly two file names after it, runs under claims-placement.md and not under this spec. Every other command line is read as before, and `-h` or `--help` alongside any arguments still prints the summary of section 3.4.

The help summary of section 3.4, as revision 5 gives it, changes only as follows. Below the line `    [--require-approval-record] FILE...` comes the line `       track-record claims --placement DECLARATION RESUME.md`. Above the line `  -h, --help       show this summary and exit` come the two lines:

      --placement      with a declaration and a résumé: is each approved sentence
                       under its job's heading

## Revision 8 (signed 2026-12-22)

**R8.1 A repeated column (signed 2026-12-22).** A claims list in CSV whose header names one of the seven columns of R6.1 more than once is refused, and the run cannot go ahead: `cannot run: claims.csv has the <column> column more than once`, naming the column. Header names are compared as they are read, with the surrounding spaces and the formula guard taken off. A column outside those seven may repeat. `approvals.csv` is not covered: a repeated column there is not refused, and of the cells under one name the last is read. (signed 2026-12-22)

## Revision 9 (signed 2026-12-22)

Nothing above is edited. Where this section and the sections above disagree, this section governs. It replaces the last sentence of R8.1, which begins "`approvals.csv` is not covered".

**R9.1 A repeated column in the approval record.** An `approvals.csv` whose header names `date`, `decision`, `key` or `shown` more than once is refused wherever it is read, and the run cannot go ahead: `cannot run: approvals.csv has the <column> column more than once`, naming the column; exit `2`. A command that words a stop its own way gives the same words after its own opening. Header names are compared as R8.1 compares them. When more than one of the four repeats, the first of `date`, `decision`, `key`, `shown` is named. A column outside those four may repeat. A table that cannot be read, or a header with no `date` or no `decision` column, still gives `cannot run: cannot read approvals.csv` (R6.3). A repeated column is named before any fault in a row. `claims` without `--require-approval-record` does not read the file.

## Revision 10 (signed 2026-12-23)

Nothing above is edited. Where this section and the sections above disagree, this section governs.

**R10.1 Which form leaves the record unread.** "Without it, `approvals.tsv` is not read at all." (revision 5) and "`claims` without `--require-approval-record` does not read the file." (R9.1) are about `claims FILE...`. `claims --placement` reads the approval record with no flag and does not count a withdrawn approval.

## Revision 11 (signed 2026-12-23)

Nothing above is edited.

### The list reader

A new line kind, `statement`, under its entry. Fields are separated by a tab:

- A statement line has three fields: `statement`, the labelled statement, and the statement file. The labelled statement is `your own words: ` or `confirmed wording: `, in exactly those letters, then the words. Where this spec says "the statement", the label is not part of it.
- A statement line belongs to the nearest entry above it, takes no entry number, and may come before or after the quote line. An entry has at most one.
- A statement-only entry has no source field and no quote line. An entry with a source still needs its quote.
- New refusals of the list reader, exit `2`: `a statement line comes before the first entry`; `entry #<N> has two statement lines`; `entry #<N> has an empty statement` (no letter or digit once the label is off and the rest is prepared); `entry #<N> has a statement but no statement file`. In a claims list, also `entry #<N> has a statement with no label`. In a proposals file, also `entry #<N> has a statement line with a fourth field`, asked straight after the check of the quote line's third field.

### Which rows of the approval record count

- **Which rows count for an entry with a statement** (ruling 14): the rows with its five-value key, and every `withdrawn` row with its three-value key, whichever version wrote it. The last of these that is `approved` or `withdrawn` decides. An `approved` row with the three-value key never counts for it. `claims --require-approval-record`, `finish`, `build` and every other command that reads the record use this rule.
- **Row order decides.** A yes that stands before the `withdrawn` row does not survive it. A yes for the entry's own five-value key that stands after it does.
- **One withdrawal reaches every entry with the same sentence, source and quote**, with another statement, another label or no statement at all, until that entry has a new yes of its own. Such entries never stand in one list together, because two entries with one sentence refuse the list (claims.md:66). They follow one another: a line is withdrawn and deleted, and the same sentence comes back with other evidence. A yes that evidence got before the withdrawal does not count.

### 3.4 What `claims` prints

With `--check-sources` or `--require-local-sources`, in this order:

- After the quote lines: `<S>, entry #<N>: statement not found`, `<S>, entry #<N>: statement file unreadable (<r>)` and `<S>, entry #<N>: statement file unverified`, with the exit statuses of the quote results. A statement file outside `sources/answers/` is `unverified`.
- After the no-source lines: `<S>, entry #<N>: your own words, no document` or `<S>, entry #<N>: confirmed wording, no document`, for each approved or proposed entry with a statement and no quote. It changes no exit status.
- After the four count lines of 0.43.0, only when the list holds a statement on an approved or proposed entry:

```text
statements, approved: 2 found, 0 not found, 0 unreadable, 0 unverified; 1 with no document
statements, proposed: 0 found, 0 not found, 0 unreadable, 0 unverified; 0 with no document
```

- After those, only when a checked `quote` cites a file under `sources/answers/` (a row approved before this spec): `quotes from your answers files, not documents: approved 3, proposed 0`. Those rows stay in the `quotes` counts and keep their result.

`quotes, …` never counts a statement. An entry with a statement is not `no source`, so `--require-local-sources` passes it when the statement is found. No output prints the statement or its file. The statement file's path is joined as a source's is (claims.md section 3.5), and `sources/answers/` is the one below that same folder.

### Changed sentences

The place is the file and line at commit 5b95b5a3. No signed sentence is edited in place: each spec keeps its signed text, and the New words of each row are written in the new section of the spec that holds its place (section 5.1), which governs.

| # | Place | New |
|---|---|---|
| C1 | claims.md:62 | "It is the third field trimmed of surrounding whitespace; an entry has no source when it has no third field or that field is empty once trimmed. Wherever this spec reports, counts or fails an entry with no source, an entry with a statement line is not one. The refusal of a quote with no source (section 3.1) is unchanged." |
| C2 | claims.md:192 | "Then always these four lines, followed only by the lines of revision 11 that apply: the two statement lines, when the list holds a statement on an approved or proposed entry, and then the line `quotes from your answers files, not documents: approved <A>, proposed <P>`, when a checked quote cites a file under `sources/answers/`:" |
| C3 | claims.md:203 | "Output never contains a source field, a resolved source path, any text read from a source, a quote, a statement, a statement file's path, a note, the list file's path, or the sentence of a `proposed` or `refused` entry that covered nothing. A statement's label is printed as revision 11 says." |
| C4 | claims.md:419 | "An entry's `key` is as approve.md section 8 defines it, from the entry's prepared sentence, source field and quote, and its labelled statement and statement file when it has them, as the reader returns them." |
| C5 | claims.md:450 | "It needs the columns `status` and `sentence`; `source`, `quote`, `note`, `id` and `facts` are read when present and are blank when not. `own-statement` and `statement-file` are read when the header has both, and give the entry the statement line of revision 11." |
| C6 | claims.md:450 | "A cell in one of those nine columns that holds a tab or a line break, a row with a different number of cells from the header, or a table that cannot be read is refused as section 7 refuses an unreadable list." |
| C7 | claims.md:469 | "A claims list in CSV whose header names one of the nine columns of R6.1 (`own-statement` and `statement-file` included) more than once is refused, and the run cannot go ahead: `cannot run: claims.csv has the <column> column more than once`, naming the column." |
| C8 | claims.md:469 | "A column outside those nine may repeat." |
| C9 | claims.md:392 | "  --check-sources  also check each quote and statement against the file it cites" |
| C10 | claims.md:394 | "                   like --check-sources, and fail an approved quote or statement it could not check" |
| C11 | claims.md:401 | "    with --check-sources, also 1 a quote or statement not found, 2 a file cited that cannot be read;" |
| C12 | claims.md:402 | "    with --require-local-sources, also 1 an approved quote or statement unverified" |
| C13 | claims.md:419 | "Its matching rows are the rows of `approvals.tsv` with that key and, for an entry with a statement, the `withdrawn` rows with its three-value key (revision 11); a row with any other key never matches." |
| C14 | claims.md:422 | "- fails when the last matching row that is `approved` or `withdrawn` is `withdrawn`, whichever of the entry's keys that row has, with the second line of R5.3;" |
| C15 | claims.md:50 | "Also check each quote against its entry's source (section 3.5), and each statement against its file (revision 11)." |
| C16 | claims.md:51 | "Run every check of `--check-sources`, which it implies, and also fail an approved quote or statement it could not check (unverified) and an approved entry with no source and no statement (section 3.5)." |
| C17 | claims.md:108 | "An entry with neither a quote line nor a statement line is never checked or counted, with one exception from revision 3: an `approved` or `proposed` entry with no source and no statement is reported and counted as having no source (section 6)." |
| C18 | claims.md:114 | "An approved entry with no source and no statement is printed and counted, and makes the exit status at least `1` only under `--require-local-sources`." |
| C19 | claims.md:186 | "From revision 3, after all the quote lines, one line for each approved or proposed entry that has no source and no statement, as a group, in entry order within the group." |
| C20 | claims.md:205 | "With `--check-sources`, an approved quote or statement not found makes it at least `1`, and an approved source or statement file unreadable makes it `2`; an unverified quote or statement, an approved entry with no source and no statement, and any result of a proposed entry, change nothing (section 3.5)." |
| C21 | claims.md:205 | "With `--require-local-sources`, an unverified approved quote or statement and an approved entry with no source and no statement each make it at least `1` as well." |
| C22 | claims.md:217 | "From revision 3, an approved or proposed entry without a source or a statement is printed and counted under `--check-sources`; an approved one fails the run under `--require-local-sources`, and a proposed one never changes the exit status." |
| C23 | claims.md:347 | "At that revision section 2's sentence on claims became: `claims` takes `--check-sources`, which also checks each quote in the claims list against the source its entry cites, and `--require-local-sources`, which runs that check and also fails an approved quote it could not check and an approved entry with no source (claims.md). From this spec's revision 11 it reads as cli.md revision 34 gives it." |
| C24 | claims.md:395 | "                   or an approved entry with no source and no statement" |
| C25 | claims.md:403 | "        or an approved entry with no source and no statement;" |
| C26 | claims.md:217 | "It never checks the claim's sentence against the source: the sentence is how the copy puts the claim, and its evidence is the quote, the labelled statement of revision 11, or both." |

Where this section and the sections above disagree, this section governs.

## Revision 12 (signed 2026-12-23)

Nothing above is edited. Where this section and the sections above disagree, this section governs.

**R12.1 A withdrawn entry and the closest line.** With `--require-approval-record`, an `approved` entry whose last matching `approved` or `withdrawn` row is `withdrawn` is not compared for a closest line, so it is never shown as the closest approved sentence. Its `approval withdrawn, entry #<N>` line, the file lines, the counts and the exit status are as before. An entry with no approval record is still compared. Without the flag nothing changes.

**R12.2 Known answer.** R5.4's list and record, with the flag, `--control "engineers"` and a file holding `Led fifty engineers.`: FAIL, line 1, unlisted; the `none` closest line; the method line; `approval withdrawn, entry #1`; exit `1`.

## Revision 13 (signed 2026-12-23)

Nothing above is edited. Where this section and the sections above disagree, this section governs.

**R13.1 The name of a CSV list.** A message of the list reader about a claims list in CSV says `claims.csv` only when the file's own name is `claims.csv`. A CSV list with another name is called `the list file`, so no other file name is printed:

- `cannot run: the list file line <n> has <c> cells where the header has <h>`
- `cannot run: the list file has no <column> column`
- `cannot run: the list file has the <column> column more than once` (R8.1)
- `cannot run: the list file cannot be read: <reason>`
- `cannot run: the list file line <n>: a <column> cell holds a tab or a line break`

Exit statuses, and every message about a file named `claims.csv`, are unchanged.

## Revision 14 (signed 2026-12-30)

Nothing above is edited. Where this section and the sections above disagree, this section governs.

**R14.1 The minus boundary.** When the prepared quote opens with a figure (a currency sign, a mark such as `**`, a full stop, a comma, a grouping apostrophe or an Arabic thousands separator may come first), a match that leaves off a minus sign before that figure does not count. An apostrophe or an Arabic thousands separator between digits is part of the figure, so `500` is not found in `-1’500`. A dash there is read as a minus unless it joins. It joins when it comes right after a word, a number, `%`, `‰`, a closing bracket or a currency sign that follows a number, or when it has a space before it and stands between two years in order, as in `2019 -2023` (the minus sign `−` never joins that way). Known limit: a currency written only in letters is not seen, so `12M` is found in `-USD 12M`. R14.1 is read with section 3.5, after the bullet that starts "The number boundary.".

## Revision 15 (signed 2027-01-01)

Nothing above is edited. Where this section and the sections above disagree, this section governs.

**R15.1 A refused heading typed with a colon.** A `##` heading typed with a final colon is also refused when the same words without the colon are a refused entry. R15.1 is read with section 4, after the paragraph that starts "**Matching.**".

R6.2's first sentence no longer holds: the `--list` help line names no file and reads `  --list FILE      the claims list (required unless your record folder holds one)`; the rest of R6.2 stands.
