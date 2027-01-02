# Record folder and files over time: storage spec

Status: signed by the owner on 2026-12-22 (sha256 cf183b09c4671caa9b12c29cf62fbf0da589a4bf3a237bca2efb7334f6fd3a7a, of the file as it then read; the status words changed after are not in it). Signed by the owner on 2026-12-22 (sha256 c59b6fc54270d9c286d024a088a90575160808a5817395078b63905530b939f2, of the file as it then read; the status words changed after are not in it). Written on 2026-12-14 from the owner's MVP brief of the same day (items 12, 14 and 23). It describes what `start`, `status`, `version`, `finish`, `take-back` and `upgrade` do today. Revision 4 signed by the owner on 2026-12-22 (sha256 c07b442c5486d3d5fbd218ed532f1d8f0f89b0e773ab559b8e6a75468c923cfb, of the file as it then read marked draft; the status words changed after are not in it). Revision 6 signed by the owner on 2026-12-22 (sha256 08946720cc1e36c57e0d85afa0de52e2d805919e54777a92adea3b09af111e3d, of the file as it then read marked draft; the status words changed after are not in it). Revision 8 signed by the owner on 2026-12-22 (sha256 22a471cd3fdf0fad18fae5db2a888646155e5922c7ba8806998c1e13c8cf6c22, of the file as it then read marked draft; the status words changed after are not in it). Revision 9 signed by the owner on 2026-12-22 (sha256 75d9feb832e52c79e3f6292906475b55d0bda35f0b40a15b16b1fa7ec5fff809, of the file as it then read marked draft; the status words changed after are not in it). Revision 10 signed by the owner on 2026-12-23 (sha256 ff92c93fb5aa615afbcabf1b4c7d4632e82ef07d6a8fa933ebf2b006bef3b209, of the file as it then read marked draft; the status words changed after are not in it). Revision 12 signed by the owner on 2026-12-23 (sha256 0255ef4a8931ae924794c9a7b5cc60df09e728611a0636f143de51ae2ac62f8e, of the file as it then read marked draft; the status words changed after are not in it). Revision 13 signed by the owner on 2026-12-24 (sha256 152809d1aaffa54b838fcdaf53e19b9eea59428db8841dd56b7928831eb4cc96, of the file as it then read marked draft; the status words changed after are not in it). Revision 14 signed by the owner on 2026-12-24 (sha256 3b452a961de0da623948ff56e6cd6e38313c630645c170e8c3b78080d7594f39, of the file as it then read marked draft; the status words changed after are not in it). Revision 15 was signed by the owner on 2026-12-24 (sha256 dae9d05663f3628dd6a8e204cb115908fce600ec81ca015dc0364c37f2e9178a, of the wording as he signed it, which is not in this repository). Revision 16 was signed by the owner on 2026-12-25 (sha256 981e814ab7cd5c3f06def53fc63ba45b04c2c302a262032a8e568d86d7da5908, of the wording as he signed it, which is not in this repository).
Revision: 20. Says that `finish APP` does not read a `posting.md`, `resume.md` or `letter.md` that a link takes out of the application folder, stopping with exit `2` (the section at the end; signed 2026-12-26). Revision 19. Says that a saved record folder that is not there is not replaced (the section at the end; signed 2026-12-26). Revision 18. Says which linked files `status APP` and `trail show APP` do not read, stopping with exit `2` (the section at the end; signed 2026-12-25, sha256 42f3b95ee555c381384ddbc3e62e2ab71d8f2c151d38cbf1ffbe068a88abe1d7). Revision 17. Says that a city and a country is a contact item in one case only, and that a contact line's refused sentence is read like a name's (the section at the end; signed 2026-12-25, sha256 42f3b95ee555c381384ddbc3e62e2ab71d8f2c151d38cbf1ffbe068a88abe1d7). Revision 16. Says that `upgrade` brings the README.md line about `layout.txt` to layout 2, and says when it makes no `roles.txt` (the section at the end; signed 2026-12-25). Revision 15. Says when a number from 1900 to 2099 in a name or heading is a figure (the section at the end; signed 2026-12-24). Revision 14. Says that `build` looks for an application folder only to add its trail row, and warns at a linked `trail.csv` (the section at the end; signed 2026-12-24). Revision 13. Says that `approve`, when it has a row to add, warns at a linked `trail.csv` (the section 'Revision 13'; signed 2026-12-24). Revision 12. A command that would lose a link in a record folder stops (except that `setup` or `start` still replaces a linked settings file inside the record folder), and `approve` takes the folder's lock (the section at the end; signed 2026-12-23). Revision 11. `upgrade` refuses a linked `claims.csv` or `README.md` (the section at the end; signed 2026-12-23). Revision 10. Layout 2 holds statements, `upgrade` moves a folder to it, and `finish` counts lines on the person's word (the section at the end; signed 2026-12-23). Revision 9. `version` and `take-back` name the lines of a `take-back` edit that a new version undoes (section 3), and section 2 lists `ai-limit.md` (signed 2026-12-22). Revision 8. `start` and `setup` write `record/roles.txt`; the layout block in section 2 lists it (signed 2026-12-22). Revision 7. Adds the optional `send-checklist.csv` (sections 2 and 4) (signed 2026-12-22). Revision 6. Contact details print on one row, and `build` reads them as `version` and `finish` do, and a PDF already made also passes without the dots (signed 2026-12-22). Section 3's sentence on the PDF read before: 'The Markdown file holds the version's text; the PDF is an output of that version, and its extracted words must equal the Markdown's visible words.' Revision 5. Adds `status --versions` (section 3b) (signed 2026-12-22). Revision 4. Adds `finish --no-letter` (section 3) and the optional `city` column of `jobs.csv` (section 4) (signed 2026-12-22). Revision 3. Section 4 lists the `corrects` and `quote` columns of `facts.csv` (signed 2026-12-22). Revision 2. Section 4 lists the `id` and `facts` columns of `claims.csv` and how `approve` assigns an id; the file names in section 7 stay, because they name the earlier layout. Revision 1 was the first draft; not signed.

## 1. One record folder

A person keeps one record folder. It can be anywhere they choose: a folder in a cloud drive (Dropbox, Google Drive, OneDrive, iCloud Drive), a folder on their computer, or `my-record/` inside the downloaded track-record folder, which git ignores there. `track-record start` makes it the first time, in that last place unless `--folder` names another, and saves the choice in the config file that `track-record setup` writes.

The project receives nothing. track-record sends nothing anywhere: no command opens a network connection unless the person asks for a live reader test. The person's AI app sends what it reads to its own model provider, under that provider's terms.

## 2. Layout

```text
<record folder>/
    layout.txt            "record folder layout 1"
    README.md             what every file and column is
    sources/              the person's original material, never changed
    record/               jobs.csv, sources.csv, facts.csv, claims.csv, approvals.csv, terms.csv, roles.txt, and your own send-checklist.csv
    applications/<yyyy-mm-dd>-<company>-<role>/
        posting.md, research.md, requirement-map.md, connections.md
        posting/posting.txt and posting.txt.meta.json   the posting as `keywords` reads it
        resume.md, letter.md      one versions file each, holding every version
        <document>-<id>-proposals.txt  lines of a version offered for approval
        tests/<yyyy-mm-dd>-<nn>/  frozen plan, replies, summary
        final/<First-Last>-Resume-<Company>-<version>.md and .pdf, the same for Letter
```

- `layout.txt` starts with `record folder layout N`. A folder whose number is higher than the running version knows is refused with a message to download the latest version.
- `sources/` holds what the person gave, byte for byte. A file of the same name with other bytes is kept as `<name>-2`, `<name>-3` and so on. For a Word résumé, `start` saves the extracted body text here as UTF-8 and records the original in the text file's `sources.csv` note. Answers the person gives to questions are saved here as dated files before anything uses them.
- `record/` holds the tables as CSV (section 4). `README.md` explains each column.
- `record/roles.txt` is the declaration `roles` and `claims --placement` read ([claims-placement.md](claims-placement.md) section 2). `start` and `setup` write it when nothing is at that name, and say so; a file, folder or link already there is left as it is. It holds two comment lines, `label: record`, `claims: claims.csv`, `facts: facts.csv` and `jobs: jobs.csv`. The label and file names are the program's own; nothing in it is read from the person's files. It has no `neutral-headings`. `upgrade` does not write it, and nothing is made in an earlier folder. (signed 2026-12-22)
- One folder per application, named `<yyyy-mm-dd>-<company>-<role>` from the day it was started, in lower case with hyphens and without accents. If the name is taken, `-2`, `-3` and so on are added. Nothing for one application writes into another's folder.
- The claim check passes a letter's greeting only as its first body line, and only in one of these forms: "Dear", "Hello" or "Hi", then up to five words, then a comma; "To whom it may concern,"; or "To the", up to four words, then "team", "committee", "manager" or "panel" and a comma. Each of those words starts with a capital letter and holds no digit or currency sign, or is one of: there, all, everyone, hiring, team, manager, committee, the, and, or (so `Dear Sir or Madam,` passes). Any other line needs approval like the rest of the letter. Known limit: a first line of one of these forms passes whatever its words say.
- A contact line is a line made wholly of contact items, separated by `|`, `·` or commas, each with an optional label (`Contact`, `Email` or `E-mail`, `Phone`, `Tel`, `Telephone`, `Mobile`, `Cell`, `Web`, `Website`, `Portfolio`, `LinkedIn`, `GitHub`, `Address`, `Location`). The items are: an email address with a dotted domain; a web address (`http://`, `https://`, `www.`, or a domain ending in `.com`, `.org`, `.net`, `.edu`, `.gov`, `.io`, `.dev`, `.me`, `.info`, `.app`, `.ai`, `.tech`, `.co`, `.us`, `.uk`, `.ca`, `.au`, `.nz` or `.de`); a phone number of seven or more digits that is not a year range; a place with a postal code (a US state code and ZIP code, or a Canadian or UK postal code, with up to four capitalised place words before it); a city and state with no postal code (one to three capitalised words, a comma, and a US state code in capitals, such as `Portland, OR`, `San Luis Obispo, CA` or `Washington, DC`); and a street address (a number, one to four capitalised words and a street word such as `St` or `Avenue`, with an optional apartment, suite, unit or floor). A sentence that only mentions one of these is not a contact line. The plain-letter reading of `version` and `take-back`, and the claim check, use this one rule. `start` uses it too, and also takes the first line under the name as the contact line of `v1` when it is labelled `Contact:` (also in bold, or after a bullet mark) and holds, anywhere in it, text the program reads as one of these items, even with words the rule does not read; such a line still needs approval. Known limit: a bare handle, a town with no state or postal code (`Portland`), a phone extension, a note in brackets and a web address under another ending are not contact items, so such a line needs approval or is not read as a contact line; and a capitalised line in the shape of an address or a city and state, such as `5 Years Leading Product Drive` or `Led Teams, OR`, is read as one.
- The claim check reads the name and the section headings only when one holds a figure or a first-person sentence, and reads a contact line only when it is not a contact line by the rule above; then the line needs approval like any other. A figure is a digit, a currency sign (`$`, `€`, `£`, `¥`, `₹`), `%`, or a number word (one to twenty, the tens, hundred, thousand, million, billion, trillion, dozen, percent). A first-person sentence holds `I`, `I'm`, `I've`, `I'd`, `I'll`, `we`, `we're`, `we've`, `we'd` or `we'll` as a word; `my` and `our` alone do not count, so `## My Projects` passes. A year from 1900 to 2099 is taken out before a name or heading is read, so a year or a year range (`## Acme, 2019-2023`, `2019 to 2023`) needs no approval; a count, amount or first-person sentence beside it still does. Known limit: in a name or heading, a figure written in another way (`a few million`, `2x`) or in another language is read only if it holds one of these. `build` reads a contact line by the same rule, judged on a link's label: it compares the line with the claims list only when it is not a contact line by the rule above. (Signed 2026-12-22.)
- Every other line of a version, a job line (title, employer, dates) or a skills line that is not a `##` heading included, needs approval. When a version has lines not approved yet, `start` (for `v1`), `version`, `take-back` and `finish` write `<document>-<id>-proposals.txt` in the application folder, in the proposals format of the approve spec: each such line that is word for word in a file under `sources/`, as it stands, quoting itself, with that file as its source. A line repeated on the page is proposed once. The file starts with two comment lines, one holding a hash of what follows; it is written again when what is offered changes, only while it is as track-record wrote it. A file the person edited is kept, and the offer goes to `<document>-<id>-proposals-2.txt` (then `-3` and so on). They print the `approve` command that lists it. Nothing is approved until the person decides on that listing. A line under three words, or one already in the claims list, is not proposed and is counted instead, except that a `Title:` line directly under the name is proposed at any length when a file under `sources/` holds it as a title line (approve.md section 3). Known limit: a line is offered whole, so a line holding two claims is offered as one.
- `start` refuses a `sources/`, `record/` or `applications/` that is a link leading outside the record folder, and `finish` a `final/` that does; nothing is written there.
- `posting.md` starts with `Company:`, `Role:`, `Saved:`, `Source file:` and, when given, `URL:` lines, then `---`, then the posting as saved. It is written once. Only the lines before `---` are read back as the header, so a posting that starts with its own `Company:` line never replaces the company given to `start`. `start` refuses a company, role, URL, name or posting file name that holds a line break.
- `posting/posting.txt` holds the posting's text alone, with a `posting.txt.meta.json` sidecar in the format of the keywords guide (`source_url` is the `--url` given when it starts with `https://`, else `pasted`), so `keywords report --postings APPLICATION/posting` needs no hand-made file. Both are written once.
- `resume.md` and `letter.md` follow the drafts spec ([drafts.md](drafts.md)): sections `## v1`, `## v2` and so on, each with `parent:`, `date:`, `change:`, `sha256:` and `text:`, only ever added at the end.
- `final/` holds the files the person was given to send. They are never written again.
- `status` marks the reader test done only for a run folder under `tests/` that holds reads (try's `SUMMARY.md`, or a panel or A/B `result-` file) and whose plans name no fake reader (a `fake` reader or a `fake-reader:` rule). A fake reader's replies are invented, so its run is named and the step stays open.
- `ai-limit.md` in an application folder, when present, holds the person's answer about the employer's limit on AI drafting, written by their AI app. No command reads or writes it. `start` prints one line asking the question, whatever the posting says. (signed 2026-12-22)

### Synthesis files

Before the title in `research.md`, `requirement-map.md` and `connections.md`, `start` writes three lines followed by `---` on its own line.

- `Kind:` gives the file name without `.md`.
- `Made from:` lists source ids or file names separated by spaces. Empty tables start with `none`.
- `Made:` gives the creation date as `YYYY-MM-DD`.

Older files without this header remain valid. The tool writes the header by convention and does not yet check it.

## 3. Versions and the files to send

- A version is added, never overwritten. A new version whose text equals the latest adds nothing. `version` and `take-back` refuse a text that does not follow the page format of docs/guides/build.md: they name the line, add nothing and exit 2. Before that check, `version` and `take-back` read a letter that does not follow the page format as a plain letter when it can: the lines before the first blank line are the name and then one contact line each (a leading `Contact:` taken off, each `|` shown as `·`), each later run of lines is one paragraph with its lines joined by a space, and a line that is only a sign-off starts a new paragraph, and it and each line under it in its run are their own paragraphs. The sign-offs are a fixed list: Sincerely, Sincerely yours, Yours sincerely, Yours faithfully, Yours truly, Respectfully, Respectfully yours, Cordially, Best regards, Kind regards, Warm regards, Regards, Thank you, Thanks, With thanks, Best and All the best, each with or without a comma. Every line under the name must be a contact line by the rule in section 2. It says it did so, and the version holds the page format. A text with no contact line, or with another line under the name, or that these rules do not make into the page format, is refused as above. Known limit: an address block or a date above the greeting, with no blank line between its lines, becomes one paragraph.
- Before a version is used or a new one added, the whole file is checked: a version's `sha256:` line, when it has one, must match its text (drafts spec rule 7), and the ids and parent links must follow rules 2 and 3 of the drafts spec. A file that fails stops the command and names the line, so a text changed after it was saved is never sent under the same version id; the message says to put the saved text back and to save a change as a new version. Every file this check stops also fails `drafts check`. Known limit: a version written without a `sha256:` line, as the drafts spec allows, has nothing to check its text against, so a later change to that text is not caught.
- Adding a version locks the application's folder from reading the file to writing it, so two commands at once each add their own version with its own id. Adding a row to `record/sources.csv` does the same. Known limit: a file system that keeps no locks, such as some network folders, is used without one; on Windows the lock is a file named `.track-record.lock` in that folder, and that path is not tested.
- Each version has an id: `<application folder>/<resume|letter>/<vN>/<first 12 hex digits of the version's sha256>`. `finish` writes it into the PDF's metadata (`Subject` and `CTRVersionId`), not on the page, and reads it back.
- `finish` makes `final/<First-Last>-<Resume|Letter>-<Company>.md` and `.pdf` for each document. The Markdown file holds the version's text; the PDF is an output of that version, and its extracted words must equal the Markdown's visible words, with one `·` added after each `Contact:` line that another `Contact:` line directly follows, unless it already ends in `·`. A PDF that was already made also passes when its words equal the Markdown's visible words without those dots. (Signed 2026-12-22.) The files take the version id in their name, from the first one (`…-Company-v1.md`). Files already in `final/` under the plain name stay as they are. A file in `final/` that already holds other text is never replaced. With `--no-letter`, `finish` makes the résumé files only and says so. (The `--no-letter` sentence is signed 2026-12-22.)
- Consecutive `Contact:` lines print on one row, in order, each but the last followed by `·`. A line that does not fit in what is left of the row starts the next row, inside the margin; only a line wider than a whole row is broken. A link covers its own label. `build` prints the same layout. (Signed 2026-12-22.)
- To revise a finished Markdown file, copy it out of `final/` before editing. `take-back` adds the edited copy as a new version and runs the claim check on it again. `finish` checks the new PDF before saving a new pair under unused names. For each `take-back`, a finished version is an earlier one with a `finish` row by then, or with no row in `versions.csv`. The `take-back` removes a line when the version before it and every finished version hold it and the edited copy does not. It adds a line the version before it lacks when no finished version holds it, or when it restores a removed line. With no finished version it does neither. A later `take-back` that holds a removed line, or lacks an added one, ends that. When `version` or `take-back` brings back a line still removed, or drops a line still added, it prints it, saves the version and exits 0. If `versions.csv` is missing or is not that table, it prints that the edits were not checked. Known limit: lines are compared exactly, as sets, so a moved line or one of two equal lines removed is not reported. A removed line that some finished version never held is not counted. An edit that did not come in by `take-back` is not counted. A copy of a text that was never finished may be read wrongly.
- Proposed on 2026-12-17 ([version-metadata-gap-report.md](version-metadata-gap-report.md)) and signed by the owner on 2026-12-22 (sha256 cf183b09c4671caa9b12c29cf62fbf0da589a4bf3a237bca2efb7334f6fd3a7a, of the file as it then read; the status words changed after are not in it): the application folder also holds `versions.csv`, a table under section 4 with the columns `event`, `document`, `version`, `parent`, `day`, `sha256`, `posting`, `tool`, `pdf` and `pdf-sha256`. When `start` (for `v1`), `version` or `take-back` adds a version, one row is added under the same lock: `event` the command's name, `document` `resume` or `letter`, `version` the version id above, `parent` the parent's `vN` or `none`, `day` the UTC day (`date -u +%F`), `sha256` the full sha256 of the version's text (drafts spec section 3.2), `posting` the path of `posting.md` from the record folder, `tool` `track-record` and its version as `--version` prints them, and `pdf` and `pdf-sha256` empty. When `finish` saves a new pair, one row is added for each PDF: `event` `finish`, the version's `document`, `version`, `parent`, `sha256` and `posting`, the `day` and `tool` of the run, `pdf` the PDF's path from the application folder and `pdf-sha256` the sha256 of its bytes. A text equal to the latest version adds no row, and a row is not a send mark. Rows are only added at the end (section 5); a row once written is never changed. The versions file and its `date:` lines are unchanged. Known limit: a version written by hand, or by an earlier release, has no row. Built on branch DEV-20261218-11-versions-csv.

## 3a. Steps before a draft

This section is signed by the owner (2026-12-21); the owner signed the whole file, this section in it, on 2026-12-22 (sha256 cf183b09c4671caa9b12c29cf62fbf0da589a4bf3a237bca2efb7334f6fd3a7a, of the file as it then read; the status words changed after are not in it).

### 1. Purpose

`status` shows which steps of an application are done and which are left. `version`, `take-back` and `finish` say nothing about them, so a person can write several drafts, and make the files to send, before anyone has researched the employer or decided whether to apply. After this change those three commands say so.

The notice informs. It never blocks, asks a question or changes a file.

### 2. The steps it names

Three rows of `status`, in this order, each under the name `status` gives it:

1. `employer research`
2. `requirement map`
3. `apply-or-drop verdict`

These are the steps that come before a draft. A step is named when `status` would show it as `left` at that moment. `status`, `version`, `take-back` and `finish` use one shared rule, so they cannot disagree.

The other rows are not named: the letter, the reader test and the files to send come after a draft, so naming them would put a notice on almost every run.

### 3. The lines

When at least one of the three steps is left, the command ends its standard output with two lines:

```text
not done yet: employer research, requirement map, apply-or-drop verdict
These steps come before a draft. Nothing is blocked. To see every step: track-record status <application>
```

- The first line lists only the steps that are left, separated by a comma and a space.
- `<application>` is the application's path, written as the command's other suggested commands write it.
- When none of the three is left, neither line is printed.
- The two lines come last, after everything the command prints today. No existing line changes.

### 4. When it is printed

- `version` and `take-back`: whenever the command exits `0`, including when the text is the same as the latest version and nothing was added.
- `finish`: whenever it saves files to send.
- A run that is refused prints no notice.
- `start` prints no notice: the three steps are always left at that point, and it already names the next step.

### 5. It never fails the command

The notice is worked out after the command's own work is saved. A missing `research.md` counts as `left`, as `status` counts it. Where `status` itself would stop (`requirement-map.md` is missing, or either file is not UTF-8 text), one line replaces the two:

```text
steps before a draft not checked: requirement-map.md cannot be read
```

The line names the file and none of its text. The version or the files stay saved, and the exit status is what it would have been without the notice.

### 6. Known limits

- The notice knows only what `status` knows. Research counts as done when its table has one row, whatever the row says.
- Asking about connections and asking the person about gaps have no row in `status`, so the notice cannot name them.
- `build` turns any one Markdown file into a PDF and does not know which application it belongs to, so it prints no notice.
- There is no option to turn the notice off. Filling in the step is what removes it.

### 7. Known answers

Each starts from an application just made by `start`, with empty tables and no verdict, unless it says otherwise.

| # | Case | Expected |
|---|---|---|
| 7.1 | `version` adds `v2` | the two lines of section 3, last, naming all three steps; exit as before, `0` |
| 7.2 | `research.md` has one table row, then `version` | the first line is `not done yet: requirement map, apply-or-drop verdict` |
| 7.3 | research and the map each have a row, and the verdict line reads `Verdict: apply`, then `version` | no notice; output is the same, byte for byte, as release 0.35.0 gives |
| 7.4 | `version` with the text of the latest version | `resume v1 is the same text; nothing was added` as today, and the two lines last |
| 7.5 | `version` with a text that breaks the page format | refused as today, exit `2`, no notice |
| 7.6 | `requirement-map.md` is removed, then `version` | `v2` is added; the last line is that of section 5; exit `0` |
| 7.7 | `research.md` is removed, then `version` | the two lines of section 3, naming all three steps; exit `0` |
| 7.8 | `take-back` adds a version | the two lines, last |
| 7.9 | `finish` saves its files with the verdict still undecided and the other two steps done | the first line is `not done yet: apply-or-drop verdict`; the files are saved; exit `0` |
| 7.10 | `finish` stops because a line is not approved | no notice; output and exit status as today |
| 7.11 | for 7.1 to 7.3, `status` is run straight after | the steps it shows as `left`, among the three, are the ones the notice named |
| 7.12 | every file in the record folder is hashed before and after the notice is worked out | no file changed |

### 8. Guide and skill

The walk-the-method skill gains one sentence: when this notice appears, stop drafting, tell the person which steps are left, and do them or get the person's word to go on without them.

## 3b. Listing saved versions

This section is signed 2026-12-22.

`status APPLICATION --versions` lists every saved version of one application's résumé and letter and writes nothing. It prints tab-separated UTF-8 lines, each ending in a line feed: the header `document`, `order`, `id`, `date`, then one line per version, résumé versions first, then letter versions, each in file order. `document` is `resume` or `letter`; `order` counts from 1 within the document; `id` is the version id of section 3; `date` is the version's `date:` line. No version's text or change note is printed.

An application with no versions prints the header alone and exits 0. `--versions` with no application, an application that cannot be found, or a damaged or unreadable file exits 2, prints nothing on standard output and says why on standard error. A file is damaged or unreadable when it is kept online only, cannot be read, is not UTF-8, fails the whole-file check of section 3, has text before its first version header, holds no version, has a version date that is not a real day written `YYYY-MM-DD`, or lacks a version that `versions.csv` records for that document. A `versions.csv` that cannot be read, or an application folder name with a character that is not printable, stops it too.

Known limit: a version with no row in `versions.csv` can be lost without this command seeing it, when the file is cut cleanly before that version or removed, or when the version has no `sha256:` line and the header after it is damaged.

## 4. Tables

- Every table is CSV with a header row: UTF-8 with a byte order mark, CRLF line ends, fields quoted only when needed.
- A cell that starts with `=`, `+`, `-`, `@`, a tab or a carriage return, after any number of apostrophes, is written with one more apostrophe in front, so a spreadsheet does not run it. Reading takes one apostrophe off such a cell, so every cell reads back exactly as written.
- A tab-separated file (`.tsv`) is still read where a table is expected. `upgrade` converts one to CSV and reads the result back; if any cell would change, nothing is converted.
- Columns: `jobs.csv` id, employer, title, start, end, note, and an optional `city` (`city` is signed 2026-12-22). `sources.csv` id, path, maker, source-date (YYYY, YYYY-MM, YYYY-MM-DD or `unknown`), kind, note. `facts.csv` id, job, statement, fact-date, cites, grade, recorded-date, confirmed, note, corrects, quote (`quote` holds the words in a cited source when `record --ingest` filed the row). `claims.csv` status, sentence, source, quote, note, id, facts (`id` is a claim id such as `c1`, assigned by `approve`, which gives each row it adds the number one above the largest `c` number in the column and leaves gaps alone; `facts` holds fact ids separated by spaces; a claims.csv whose header has no `id` column is appended to without one; the claim gate refuses a tab or a line break in either column, makes no other use of them, and still names an entry by its entry number (`claims.md` revision 6), which does not count blank, `#` or quote rows). `approvals.csv` date, decision, key, shown. `terms.csv` family, pattern, note. `send-checklist.csv` row, fields: a file you write and no command changes; `drafts after-send` reads it (drafts-sends.md) (signed 2026-12-22). Extra columns are allowed.
- Known limit: Excel changes a cell that looks like a date into its own date when it opens the file, and writes it in its own form if the file is saved there. Opening the files in Excel was not tried.

## 5. Safe writes

- Every write goes to a new file in the same folder, is flushed to disk, and is then renamed over the target, so an interruption leaves either the old file or the new one. Appending to a table or a versions file writes the whole new file the same way.
- A file that must not be replaced (anything in `sources/` and `final/`, `posting.md`) is written only when nothing is at its name. Known limit: on a volume without hard links, a process killed while such a file is being written can leave an empty file at its name.

## 6. Cloud folders

- A copy made by a sync service when one file was changed in two places (Dropbox's "conflicted copy", Syncthing's `.sync-conflict-`, Google Drive's and Box's ` (1)`, iCloud Drive's ` 2`) is reported by `status` and `start` beside the file it copies. track-record reads only the original name and never picks a copy.
- A file kept online only (an iCloud placeholder `.<name>.icloud`, a macOS file without its data, a Windows file marked offline or recall-on-access) is reported, with the step to keep it on the computer. A résumé or posting kept online only is refused until it is downloaded.
- Known limit: these checks were tried only with invented file names on Linux, not inside a real cloud folder.

## 7. Earlier record folders

- A folder without `layout.txt` keeps working with every command as before: `claims-list.txt`, `approvals.tsv` and `terms.tsv` at its top.
- Such a folder is one without `layout.txt` that holds `claims-list.txt`, `approvals.tsv` or `terms.tsv` at its top. `start` refuses it and names `upgrade`; `setup` records it, makes nothing in it, does not say "Setup done." and names `upgrade`. A folder without `layout.txt` that holds none of those three files is a new record folder, not an earlier one, whatever else is in it: `sources/`, `record/` or `applications/` (a `sources/` folder or link the person put there first, say), the `postings/`, `drafts/` and `plans/` folders that `setup` made before it made this layout, a `.DS_Store` or the person's own files. `start` and `setup` check that none of `sources/`, `record/` and `applications/` is a link leading outside the folder, then make the layout there beside what is there, moving nothing.
- `upgrade` without `--yes` lists what it would do and changes nothing. With `--yes` it adds `layout.txt`, `README.md`, `record/` and `applications/`, and writes CSV copies of `claims-list.txt`, `approvals.tsv` and `terms.tsv` into `record/`. The originals stay where they are. The converted claims list must read back to the same entries, checked before anything is written, or the run stops. Every file to write is checked first too: one already at its name with the same bytes, left by an earlier run that stopped part way, is kept, and one that holds anything else stops the run before it changes anything, so a second run never stops on a file the first one wrote. Comment lines in `claims-list.txt` have no place in the CSV and stay in the original only; the dry run says how many there are.

## Revision 7 (signed 2026-12-22)

Section 2's layout line and section 4's column list now name `send-checklist.csv`. The layout line and the sentence they replace or add to read:

>     record/               jobs.csv, sources.csv, facts.csv, claims.csv, approvals.csv, terms.csv
> `terms.csv` family, pattern, note.

## Revision 10 (signed 2026-12-23)

Nothing above is edited.

### 3.5 What `finish`, `build` and the other commands print

Only when the claim check passes and either count below is not zero:

- `finish`, one per document, before `Each Markdown file matches its PDF.`: `resume v2: on your word, with no document: 2 lines (4, 9), 1 with a figure (4)`
- `start`, `version` and `take-back`, after the `claim check:` line: `on your word, with no document: 2 lines (4, 9), 1 with a figure (4)`
- `build`, after `claims: OK, all source lines approved`: `claims: on your word, with no document: 2 lines (4, 9), 1 with a figure (4)`

**The first count** is the page lines covered by an approved entry with a statement and no quote, and, among them, those with a figure. It covers both labels. A figure is as section 3.2 reads it, dates included, on the page line. One line prints as `1 line (4)`; with no such figure this part ends `0 with a figure`.

**The second count** (ruling 12) comes at the end of the same line, only when it is not zero: `; 1 more with a figure on your word alone (12)`. It is the page lines not in the first count that are covered by an approved entry with both a quote and a statement, whose sentence has a figure that the quote does not hold. The document does not back that figure. When only this count is not zero, the line reads `on your word, with no document: 0 lines, 0 with a figure; 1 more with a figure on your word alone (12)`.

No line is refused for being counted here, and the exit status does not change.

**No label reaches an employer.** Neither label, no count and no file name of a statement is ever put in the Markdown, the PDF or the PDF's metadata. No guide, README or message may suggest that an employer sees a label or is told of one.

- The one-step offer of `start`, `version`, `take-back` and `finish` looks for a line in documents first. If only an answers file holds it, the line is proposed with a `statement` line that has no label, because the tool cannot know which one is true. The command then prints `  2 lines rest on a file under sources/answers/: add its label to each statement line in resume-v2-proposals.txt, then list it.` (`1 line rests` for one). `approve` does not offer such a line until the person's app has added the label the person gives.
- `change-page` lists statements under their own heading, `Statements, not quotes from a document`, each with its label, and takes those with no quote out of `Entries with no quote, so no old line to show:`. It shows the two rows of one withdrawal as one.

### 4.1 A folder made before this spec

**It keeps working, and no command changes it unasked.** A `claims.csv` without the two columns, or with only one, reads as in 0.43.0, with the same entries, numbers, keys and results. In a text list, `statement` was an unknown status, so no text list accepted by 0.43.0 changes meaning. One CSV list can: one whose own extra columns already have both new names would have them read. Two differences are intended: the `quotes from your answers files` line (section 3.4), and that `approve` and `record --ingest` no longer take a new quote from `sources/answers/`.

**The layout number goes to 2.** A new folder says `record folder layout 2`, and its `claims.csv` has both columns.

**`track-record upgrade` moves a layout 1 folder to layout 2.** Without `--yes` it changes nothing and prints:

```text
Upgrading <folder> would:
- add the columns own-statement and statement-file to record/claims.csv, blank in each of its 12 rows
- change layout.txt from layout 1 to layout 2
- add what the two columns hold to the end of README.md
Nothing is moved or deleted. Run again with --yes to do it.
```

With `--yes` it does all three, and prints `upgraded <folder> to layout 2; no approval changed`. The rules:

- The two columns go at the end of the header. Every other cell, the row order and the ids keep their values, which is checked by reading the new table back before anything is written. `approvals.csv` is not opened for writing. No key changes, because an entry without a statement keeps its three-value key.
- A `claims.csv` the reader refuses, or a column already named `own-statement` or `statement-file` with anything in it, stops the run with `nothing was changed`.
- `claims.csv` is written first, then `README.md`, and `layout.txt` last, so a run that stops between them is finished by running it again. What is in `README.md` stays, and the added lines go in once; a missing `README.md` is written whole. So storage.md:31, "`README.md` explains each column", stays true.
- A folder with no `layout.txt` is upgraded as storage.md section 7 says, to layout 2, and its statement lines go into the two columns. A `README.md` it already has is kept, with what the two columns hold added to its end, once.

### Changed sentences

The place is the file and line at commit 5b95b5a3. No signed sentence is edited in place: each spec keeps its signed text, and the New words of each row are written in the new section of the spec that holds its place (section 5.1), which governs.

| # | Place | New |
|---|---|---|
| S1 | storage.md:30 | "Answers the person gives to questions, and wording drafted for them that they confirmed is true and that no document holds, are saved under `sources/answers/` as dated files before anything uses them. `approve` treats every file there as holding statements, never as a document." |
| S2 | storage.md:37 | "When a version has lines not approved yet, `start` (for `v1`), `version`, `take-back` and `finish` write `<document>-<id>-proposals.txt` in the application folder, in the proposals format of the approve spec: each such line that is word for word in a file under `sources/`, as it stands, quoting itself, with that file as its source, or, when only a file under `sources/answers/` holds it, as a statement with no label and with that file as its statement file." |
| S3 | storage.md:37 | "A line under three words, or one already in the claims list, is not proposed and is counted instead, except that a `Title:` line directly under the name is proposed at any length when a file under `sources/` holds it as a title line (approve.md section 3), and a line under three words is proposed when it is a whole line of a file under `sources/answers/` (approve.md revision 8)." |
| S4 | storage.md:165 | "`claims.csv` status, sentence, source, quote, note, id, facts, own-statement, statement-file" |
| S5 | storage.md:16 | `    layout.txt            "record folder layout 2"` |
| S6 | storage.md:18 | `    sources/              the person's original material, never changed, and their statements in answers/` |
| S7 | storage.md:30 | "- `sources/` holds what the person gave, byte for byte, and under `sources/answers/` also wording drafted for them that they confirmed is true." |
| S8 | storage.md:181 | "A folder without `layout.txt` keeps working with every command, with `claims-list.txt`, `approvals.tsv` and `terms.tsv` at its top. Its commands behave as in 0.43.0, except for these changes, which apply to every folder: `approve` and `record --ingest` take no new quote from `sources/answers/`, and what a file there holds goes on a statement line, which `claims-list.txt` can hold; and `claims` with a sources option adds the `quotes from your answers files` line for a quote already filed from there." |
| S9 | storage.md:183 | "Every file to write is checked first too: one already at its name with the same bytes, left by an earlier run that stopped part way, is kept, and one that holds anything else stops the run before it changes anything, so a second run never stops on a file the first one wrote. `README.md` is not held to this: one already there is kept, with what the two columns hold added to its end, once." |

Where this section and the sections above disagree, this section governs.

## Revision 11 (signed 2026-12-23)

Nothing above is edited.

### 7.1 `upgrade` and a linked file

`upgrade`, with or without `--yes`, on a folder that is not already at the current layout, refuses a `record/claims.csv` or a `README.md` that is a symbolic link, wherever it leads, including nowhere, whether or not this run would write it. Nothing is changed. It prints one line to standard error and exits `2`. When the link leads to a file:

    Stopped: <path> is a link, so nothing was changed. Replace the link with a copy of the file it leads to, then run upgrade again

When it leads to no file:

    Stopped: <path> is a link that leads to no file, so nothing was changed. Get that file back (reconnect the drive or let the cloud folder download it), replace the link with a copy of it, then run upgrade again

`<path>` is the link. When both are links, `record/claims.csv` is named. The check comes before the list of what `upgrade` would do and before the first write. On a folder already at the current layout `upgrade` looks at neither link: it prints that there is nothing to do and exits `0`.

| # | Case | Expected |
|---|---|---|
| U1 | layout 1, `record/claims.csv` a link to a file, `upgrade` | the first message, exit `2`, nothing changed |
| U2 | the same, `upgrade --yes` | the first message, exit `2`, the link and the linked file as before, `layout.txt` says layout 1 |
| U3 | layout 1, `README.md` a link, to a file or to nothing, `upgrade` and `upgrade --yes` | the message that fits the link, with its path, exit `2`, `claims.csv`, `layout.txt` and the link as before |
| U4 | folder with no `layout.txt`, with or without `claims-list.txt`, `README.md` a link, `upgrade` and `upgrade --yes` | the message that fits the link, exit `2`, nothing made |
| U5 | neither is a link (plain or missing) | as before this revision |
| U6 | folder with no `layout.txt` and no `claims-list.txt`, `record/claims.csv` a link to a file, `upgrade` and `upgrade --yes` | the first message, exit `2`, the link and the linked file as before, nothing made |
| U7 | the same, the link leads nowhere | the second message, exit `2`, the link as before, no file made |
| U8 | folder with `claims-list.txt`, `record/claims.csv` a link, `upgrade` and `upgrade --yes` | the message that fits the link, exit `2`, nothing made |
| U9 | folder already at the current layout, either file a link, `upgrade` and `upgrade --yes` | nothing to do, exit `0`, nothing changed |

Where this section and the sections above disagree, this section governs.

## Revision 12 (signed 2026-12-23)

Nothing above is edited.

### 7.2 A link that leads nowhere

`start` and `setup` look at the folders `sources/`, `record/` and `applications/`, and at `layout.txt`, `README.md` and the six tables in `record/`, before their first write, the config included, and before they ask whether the folder is from an earlier version. When one of them is a symbolic link that leads nowhere, nothing is written, one line goes to standard error and the exit status is `2`. For `start` and `setup` on a folder that is not from an earlier version, a folder link that leads outside the record folder keeps the message it has today, and they give it before they make or write anything, whether the link leads somewhere or nowhere. On a folder from an earlier version, as an exception to the sentence before this one, such a link that leads somewhere changes nothing in what they do today: `setup` saves the folder choice and names `upgrade`, `start` stops with the earlier-version message, and neither writes anything in the record folder. One that leads nowhere is not part of this exception; the rule above for a symbolic link that leads nowhere applies to it: nothing is written, one line goes to standard error, the exit status is `2`, and the line is the one for a link that leads to no folder. `record/roles.txt` is not among them: a link there is left as it is, as section 2 says. Where `layout.txt` is missing or is a symbolic link that leads nowhere, `upgrade` looks at `layout.txt` and the six tables in `record/` the same way before its first write; `claims.csv` and `README.md` keep the words and the order of 7.1, and `approvals.csv` or `terms.csv` is not looked at when the file it is made from (`approvals.tsv`, `terms.tsv`) is there. There `upgrade` also stops, before its first write, when `claims-list.txt`, `approvals.tsv` or `terms.tsv` is a symbolic link that does not lead to a file. Where `layout.txt` is missing or is a symbolic link that leads nowhere, it stops in the same way when `sources/` or `applications/` is a link that leads nowhere, or `record/` is one that leads nowhere inside the record folder.

### 7.3 A link that would become a plain file

Each command below writes these files by putting a new file at the same name, so when a run would write one that is a symbolic link, wherever it leads, including nowhere, nothing is changed and the exit status is `2`; a run that would not write the file goes on, except `upgrade`, which refuses as 7.1 does. One case falls short of this: when `start` comes to a linked `sources.csv` only as it adds its row (as when two runs of `start` overlap), the link is kept and the exit status is `2`, but files the run has already written stay. For `finish`, having to make a new pair counts as writing `versions.csv`, whether or not the pair then passes its checks. A link that leads to no file, to nothing or to a folder, gets the line that says it leads to no file; a `layout.txt` that is a link to a folder keeps today's "cannot read" line. A versions file that leads to no file stops every `version` and `take-back` run for its document. `note` and `trail confirm` read a `trail.csv` link that leads to a file before they judge it, so a row they refuse today is refused as today; one that leads to no file stops every run that has to read it.

| Command | Files |
|---|---|
| `start` | `record/sources.csv` |
| `version`, `take-back` | the document's versions file, `versions.csv` |
| `finish` | `versions.csv` |
| `note`, `trail confirm` | `trail.csv` |
| `upgrade` | `layout.txt`, with the two files of 7.1 |

When more than one link stops a run, one is named. For `start` and `setup`: a folder first (`sources/`, `record/`, `applications/`); then a link that leads nowhere, in the order `layout.txt`, `README.md`, `jobs.csv`, `sources.csv`, `facts.csv`, `claims.csv`, `approvals.csv`, `terms.csv`; then the links of 7.3. For `upgrade`: first the two files of 7.1, in the order of 7.1 (`record/claims.csv`, then `README.md`); then the folders; then `claims-list.txt`, `approvals.tsv`, `terms.tsv`; then `layout.txt`; then the other tables in the order above. For `version` and `take-back`, the versions file comes before `versions.csv`.

When `finish` stops at a link, it has saved nothing under `final/`. `version`, when it adds a version, and `finish`, when every check passes, still do their step when `trail.csv` is a link: the link and what it leads to are left as they are, line 19 (a link to a file) or line 20 (a link that leads to no file) goes to standard error, and the exit status does not change.

### 7.4 Links that stay

`approve` and `record --ingest` add to the file a link leads to, inside the record folder, and the link stays. A link at a name under `sources/`, at a proposals file, at `report.html` or at a file in `final/` is not written over, as before.

### 5.1 `approve` and the lock

`approve` holds the lock of the folder that holds the claims list from its last read of the list until both files are added to, as `record --ingest` does for `record/` and `upgrade` from layout 1 does for `record/claims.csv`. `upgrade` of a folder from an earlier version takes no lock. Known limit: an editor or another program takes no lock, and a file system that keeps no locks is used without one.

### 7.5 `build --renderer chrome`: the PDF and the temporary folder

When `build --renderer chrome` cannot remove the browser's temporary folder, it prints line 21 to standard output with its report; the PDF, or the saved HTML and its reason, and the exit status are what they would be otherwise. `build --renderer chrome` waits for the browser itself to end, not for its output to be closed, so a program the browser started and left running does not by itself cost the PDF. When the browser ends with status `0`, the PDF is judged as before. When it ends with another status, or has not ended within the time limit, the PDF is kept only when the browser reported that it wrote the whole file; otherwise `build` does what it does today when a print fails.

### 7.6 The lines

The lines printed, with the numbers used in review:

1   Stopped: <path> is a link that leads to no file, so nothing was changed. Get that file back (reconnect the drive or let the cloud folder download it), then run start again
2   cannot run: setup: <path> is a link that leads to no file, so nothing was changed. Get that file back (reconnect the drive or let the cloud folder download it), then run setup again
2a  cannot run: setup: <path> is a link that leads to no file, so nothing was changed. Get that file back (reconnect the drive or let the cloud folder download it), replace the link with a copy of it, then run setup again
3   Stopped: <path> is a link that leads to no folder, so nothing was changed. Get that folder back (reconnect the drive or let the cloud folder download it), then run start again
4   cannot run: setup: <path> is a link that leads to no folder, so nothing was changed. Get that folder back (reconnect the drive or let the cloud folder download it), then run setup again
5   Stopped: <path> is a link, so nothing was changed. Replace the link with a copy of the file it leads to, then run start again
6   Stopped: <path> is a link that leads to no file, so nothing was changed. Get that file back (reconnect the drive or let the cloud folder download it), replace the link with a copy of it, then run start again
7   Stopped: <path> is a link, so nothing was changed. Replace the link with a copy of the file it leads to, then run version again
8   Stopped: <path> is a link that leads to no file, so nothing was changed. Get that file back (reconnect the drive or let the cloud folder download it), replace the link with a copy of it, then run version again
9   Stopped: <path> is a link, so nothing was changed. Replace the link with a copy of the file it leads to, then run take-back again
10  Stopped: <path> is a link that leads to no file, so nothing was changed. Get that file back (reconnect the drive or let the cloud folder download it), replace the link with a copy of it, then run take-back again
11  Stopped: <path> is a link, so nothing was changed. Replace the link with a copy of the file it leads to, then run finish again
12  Stopped: <path> is a link that leads to no file, so nothing was changed. Get that file back (reconnect the drive or let the cloud folder download it), replace the link with a copy of it, then run finish again
13  Stopped: <path> is a link, so nothing was changed. Replace the link with a copy of the file it leads to, then run upgrade again
14  Stopped: <path> is a link that leads to no file, so nothing was changed. Get that file back (reconnect the drive or let the cloud folder download it), replace the link with a copy of it, then run upgrade again
14a Stopped: <path> is a link that leads to no file, so nothing was changed. Get that file back (reconnect the drive or let the cloud folder download it), then run upgrade again
14b Stopped: <path> is a link that leads to no file, so nothing was changed. Get that file back (reconnect the drive or let the cloud folder download it), then run upgrade again
14c Stopped: <path> is a link that leads to no folder, so nothing was changed. Get that folder back (reconnect the drive or let the cloud folder download it), then run upgrade again
14d Stopped: <path> is a link that leads to no file, so nothing was changed. Get that file back (reconnect the drive or let the cloud folder download it), replace the link with a copy of it, then run upgrade again
15  cannot run: <path> is a link, so nothing was changed. Replace the link with a copy of the file it leads to, then run note again
16  cannot run: <path> is a link that leads to no file, so nothing was changed. Get that file back (reconnect the drive or let the cloud folder download it), replace the link with a copy of it, then run note again
17  cannot run: <path> is a link, so nothing was changed. Replace the link with a copy of the file it leads to, then run trail confirm again
18  cannot run: <path> is a link that leads to no file, so nothing was changed. Get that file back (reconnect the drive or let the cloud folder download it), replace the link with a copy of it, then run trail confirm again
19  warning: the step was done, but its row could not be added to trail.csv: <path> is a link
20  warning: the step was done, but its row could not be added to trail.csv: <path> is a link that leads to no file
21  note: the temporary browser profile could not be removed: <folder>

Where this section and the sections above disagree, this section governs.

## Revision 13 (signed 2026-12-24)

The signed text above is left as signed. Where this section and it disagree, this section governs.

**Section 7.3, after the paragraph that begins "When `finish` stops at a link".** A new paragraph:

`approve`, when it has a row to add (approve.md revision 10), does the same when `trail.csv` is a link: it writes the claims list and the approval record, leaves the link and what it leads to as they are, sends line 19 or line 20 to standard error, and its exit status does not change.

## Revision 14 (signed 2026-12-24)

The signed text above, and revision 13 if it is signed, are left as written. Where this section and they disagree, this section governs.

**Section 3a.6, the bullet on `build`.** It reads:

- `build` turns any one Markdown file into a PDF. It looks for an application folder only to add its trail row (decision-trail.md, revision 4), and it prints no notice.

**Section 7.3, after the paragraph that begins "When `finish` stops at a link".** A new paragraph:

`build`, when it has a row to add (decision-trail.md, revision 4), does the same when `trail.csv` is a link: it writes the PDF, leaves the link and what it leads to as they are, sends line 19 or line 20 to standard error, and its exit status does not change.

## Revision 15 (signed 2026-12-24)

The signed text above is left as written. Where this section and it disagree, this section governs.

**Section 2, the claim check on a name or a heading, after the sentence about a year.** A new sentence:

But a number from 1900 to 2099 is a figure, not a year, when a space and a word starting with a lower-case a to z follow it, unless the word is `to`, `through`, `until`, `and`, `or` or `present`. So `## Supported 2000 customers` needs approval, and so does `## Acme, 2019-2023 remote`.

## Revision 16 (signed 2026-12-25)

The signed text above is left as written. Where this section and it disagree, this section governs.

**Revision 10, section 4.1, the sentence that begins "What is in `README.md` stays".** It becomes:

> What is in `README.md` stays, except one line: where the program's own line `` - `layout.txt`: which layout this folder follows (layout 1). `` is there unchanged, its 1 becomes 2. The added lines go in once; a missing `README.md` is written whole.

One more preview line, printed only when that line is there unchanged:

```text
- change README.md's line about layout.txt from layout 1 to layout 2
```

Limit: a folder already upgraded keeps the old line.

**Revision 10, section 4.1, after "prints `upgraded <folder> to layout 2; no approval changed`".** A new sentence: "When nothing is at `record/roles.txt`, a second line follows." The line:

```text
upgrade does not make record/roles.txt, which the roles command and claims --placement read; to make it, run track-record setup --folder <folder>, which also makes <folder> your record folder
```

`<folder>` is printed quoted for the shell.

## Revision 17 (signed 2026-12-25)

Signed by the owner on 2026-12-25 (sha256 42f3b95ee555c381384ddbc3e62e2ab71d8f2c151d38cbf1ffbe068a88abe1d7, of the wording as he signed it, which is not in this repository). The signed text above is left as written. Where this section and it disagree, this section governs.

**Section 2, the contact-line bullet, after the item that begins "a city and state with no postal code".** A new sentence follows that item:

> A city and a country is one to three capitalised words, a comma, and a country from this list, such as `London, United Kingdom` or `Toronto, Canada`. It is a contact item only when the same line holds an email address or a phone number, or when it follows `Location:` or `Address:`. The countries are: Argentina, Australia, Austria, Belgium, Brazil, Canada, Chile, China, Colombia, Czechia, Denmark, Egypt, Finland, France, Germany, Greece, Hungary, India, Indonesia, Ireland, Israel, Italy, Japan, Kenya, Malaysia, Mexico, Netherlands, New Zealand, Nigeria, Norway, Pakistan, Peru, Philippines, Poland, Portugal, Romania, Singapore, South Africa, South Korea, Spain, Sweden, Switzerland, Thailand, Turkey, Ukraine, United Arab Emirates, United Kingdom, United States, Vietnam, UK, USA.

**Section 2, the claim-check bullet, the one that begins "The claim check reads the name and the section headings only when".** A new sentence is added at the end of that bullet, after "(Signed 2026-12-22.)":

> A name, a section heading or a contact line that is, as a whole line, a sentence you said no to on your claims list is read too, and is reported like any other refused line.

## Revision 18 (signed 2026-12-25)

Signed by the owner on 2026-12-25 (sha256 42f3b95ee555c381384ddbc3e62e2ab71d8f2c151d38cbf1ffbe068a88abe1d7, of the wording as he signed it, which is not in this repository). The signed text above is left as written. Where this section and it disagree, this section governs.

### 8. A linked file that `status` and `trail show` do not read

`status APP` and `trail show APP` do not read a file that a link takes out of the application folder. They stop, with exit `2`, and print one line for each such file:

- `Stopped: <path> is a link that leads out of the application folder, so it was not read. Replace the link with a copy of the file it leads to, then run status again`
- `cannot run: <path> is a link that leads out of the application folder, so it was not read. Replace the link with a copy of the file it leads to, then run trail show again`

The first line is for `status`, the second for `trail show`. The two openings follow what each command prints now.

Not part of the signed sentence: the files it covers are `posting.md`, `research.md`, `requirement-map.md`, `resume.md` and `letter.md` for `status APP`, and `trail.csv` for `trail show APP`. Linked folders, such as `tests/`, and a linked `layout.txt` are not covered.

## Revision 19 (signed 2026-12-26)

Signed by the owner on 2026-12-26. The signed text above is left as written. Where this section and it disagree, this section governs.

### 9. A saved record folder that is not there

A saved record folder that is not there is not replaced. `start`, `status`, `upgrade`, `find-lines`, `drafts after-send`, `answers form`, and any command given an application by name, stop with exit `2`, before writing anything, when they would use that folder. `start --folder` uses the folder it is given and leaves the saved choice as it is; `setup --folder` changes it. The line is:

- `Stopped: your record folder is not there: <folder>. Nothing was written. Connect the drive or restore the folder, then run this again. To use another folder, run: track-record setup --folder FOLDER`

`note`, `trail`, `answers form`, `find-lines` and `drafts after-send` print `cannot run:` in place of `Stopped:`. A command that already reports that the track-record config is not usable keeps that line.

## Revision 20 (signed 2026-12-26)

Signed by the owner on 2026-12-26. The signed text above is left as written. Where this section and it disagree, this section governs.

### 10. A linked file that `finish` does not read

`finish APP` does not read a file that a link takes out of the application folder. It stops, with exit `2`, before writing anything, and prints one line for each such file:

- `Stopped: <path> is a link that leads out of the application folder, so it was not read. Replace the link with a copy of the file it leads to, then run finish again`

Not part of the signed sentence: the files it covers are `posting.md`, `resume.md` and `letter.md`, all three also with `--no-letter`. Linked folders and a linked `layout.txt` are not covered by this section.
