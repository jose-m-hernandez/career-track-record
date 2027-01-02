# From a résumé and a posting to two PDFs

This is the one path through the tool for one job posting. Your AI app does most of the steps with you, following the [walk-the-method skill](../../skills/walk-the-method/SKILL.md); these are the commands it runs and what each gives you. The examples use invented people and employers.

To have your app do it, open the downloaded folder in the app, put your résumé and the posting there, and paste this with your own file names:

    Follow skills/walk-the-method/SKILL.md in this folder.
    Start with my old résumé my-old-resume.docx and the job posting posting.txt.
    Ask me to approve each line, and make the résumé and cover letter.

## 1. Start

Save the posting's text in a file (copy it from the page into a `.txt` file, or save the page). Then, from the downloaded folder:

    ./track-record start --resume old-resume.docx --posting posting.txt

(`track-record.cmd` on Windows, or `python3 track-record`.) The résumé can be Word (`.docx`), Markdown, plain text or a PDF; the posting the same. Anything else: ask your AI app to copy its text into a `.txt` file first. `start` reads the company and the role from the first 15 lines of the posting that are not blank, in these shapes (capitals do not matter, and a leading `#` is ignored):

- a line `Company: Quillmark Foods` (or `Employer:`, `Organization:`, `Organisation:`);
- a line `Role: Inventory Analyst` (or `Job title:`, `Title:`, `Position:`);
- a first line that opens like `Quillmark Foods is hiring an Inventory Analyst`: the capitalised words before ` is hiring ` are taken as the company, and the capitalised words after `a` or `an` as the role. The role must end the line, stop at punctuation, or be followed by one of `to`, `for`, `in`, `at`, `who`, `with`, `on` or `based` and then a word without a capital; otherwise the sentence is not read this way. A `Company:` or role line wins over it;
- with no role from those, the first line, if it is 80 characters or fewer: its text up to ` at `, ` @ `, ` - `, ` – ` or ` | ` is taken as the role, so a first line that is not the job title is taken as one;
- with no role from those and no such company line, the words after ` at ` or ` @ ` on that first line, if it is 80 characters or fewer, are taken as the company, as in `Inventory Analyst at Quillmark Foods`. With a role line, the first line is not read for the company.

A first line that is only the company's name, such as `Quillmark Foods`, is read as the role. When the `--company` you give is that same text (capitals do not matter) and you give no `--role`, `start` stops, writes nothing and asks for `--role`.

When it cannot tell one of them, it stops, writes nothing and names the option to add: `--company "Quillmark Foods"`, `--role "Inventory Analyst"`. The options also override what it read, so add them when it reads the wrong words.

`start` needs no setup. It:

- makes your record folder the first time (`my-record/` in the downloaded folder, which git ignores, even when you run it from another folder; or `--folder` anywhere you choose, such as a cloud drive), and remembers it ([where your files live](#where-your-files-live));
- keeps your résumé unchanged in `sources/`. For a Word résumé, it also saves extracted body text in a file such as `sources/old-resume-text.txt` and prints the path to cite in `approve`;
- saves the posting in a new folder under `applications/`, named by the date, company and role;
- makes résumé version v1: your résumé turned into Markdown, a first draft to correct, not a finished page. A known section name, such as `EXPERIENCE` or `KEY SKILLS`, becomes a heading. An email or phone line directly under your name, or under your other contact lines, is read as a contact line even in a heading style. Any other line below your name in a Word heading style outside a table becomes a heading too: it is written as a `##` heading with lowercase words capitalized and `|` and a final `:` dropped, except that a Heading 2 or deeper that is a role line the page format takes (`Title | 2019 - 2021`) becomes a `###` line. For another heading of yours, put `## ` in front of it. For a known section name marked with `##`, `###` or `####`, `start` keeps your words, capitals and final colon, uses `##` and drops any `|`. For example, `### SKILLS` becomes `## SKILLS`. Other headings you mark this way keep their level and `|` too. A job line in bold that is one bold title or employer on its own line, or that holds a year and has a comma, `|`, `(`, `:`, a hyphen, a dash or a year right after the bold part, is not made a bullet; its bold marks come off. The page format takes no `####` line, takes `###` only as a role line with dates, and takes `|` only in a role or `Title:` line, so `start` says a v1 holding another of these needs work and offers no approval in one step for it. A bullet whose next line, with no blank line between, starts in lower case is joined to it as one line with one space; this applies to the new v1 only, and a version already stored is never changed. An `&` or `_`, as in `R&D` or `snake_case`, is kept where the page format takes the line with it. `start` names each other line it had to change, except that lines which lost only bold, italic or code marks are counted (one that lost underscores from a web address or file path is named);
- prints a first look: each line the posting lists, and which of its words your résumé already uses. That counts words only; it does not say whether you meet a requirement;
- asks whether the employer limits the use of AI in writing an application. It prints the question and takes no answer: your app asks you, and if the answer is yes or not sure, you write the lines.

Check negative amounts in the first draft against your original. `start` keeps the minus in forms such as `-**$**500` and `-Swiss francs 500`, but it can still drop one before a currency name it does not know, or one with a word between the name and the number.

Check the contact line of v1 too. With `--name`, a first line that names a job and a town but no years, such as `Stock Lead, Austin, TX`, is read as your contact line. So is a line of dates written like `2019-06 - 2021-03` directly under your name.

A posting's listed lines are its bulleted lines. When no line of the posting is bulleted, `start` reads its plain lines as the duties instead: the lines under a heading such as `Responsibilities:` up to the next heading, or, with no such heading, the lines after the first line, leaving out `Label: value` header lines. It reads at most 20, in file order. When any line is bulleted, only the bulleted lines are read.

Lines under a heading such as `Benefits`, `Perks` or `What we offer` are not counted, bulleted or not. A bulleted list there ends at the first line with no bullet. Plain lines there end at the next heading that ends in a colon, starts `#`, is in bold or is a common one such as `Requirements`; after plain lines under a heading that is none of those, lines can be left out too. So `start` prints what it left out this way, without the perk heading, under `Left out as benefits or perks` (a line already in the first look or among the eligibility notices is not repeated). If one of them asks something of you, add it to `requirement-map.md`.

Only add your own material. Old work files often hold colleagues' or customers' names and employer documents; leave those out, or take those parts out first.

## 2. Walk the method with your AI app

Your app follows the skill: employer research (kept as context, sourced and dated, never credited to you), a requirement map, one gap question at a time, an apply-or-drop verdict, the lines you approve, the writing, a reader test, and the checks. It saves what it finds in the application folder: `research.md`, `requirement-map.md`, `connections.md`. Each new file starts with its kind, its sources and the date it was created. As you fill in the table, replace `none` on the `Made from:` line with the source ids or file names, separated by spaces. Your answers are saved, dated, in `sources/` before they are used. Each sentence that goes on a page is one you approved with `track-record approve`.

New versions of the résumé and the letter are added, never written over:

    ./track-record version 2026-12-14-quillmark-foods-inventory-analyst letter --from letter-draft.md --change "first draft"

Here `letter-draft.md` is a letter that you, or you and your app, have written.

A plain letter looks like this (invented details; use your own, and name the employer you are applying to in the first paragraph). It has the four parts in order: why this employer, proof, what you would do there (a paragraph with "I would"), and a close of up to three sentences. Each sentence in its paragraphs then needs your yes; your name, contact line, greeting and sign-off do not.

    Tamsin Vell
    tamsin.vell@example.com | 555-0142 | Portland, OR

    Dear Hiring Team,

    I am applying to Quillmark Foods because your posting puts accurate stock records first, and that is the work I like best.

    At Ostrel Freight I checked the scan logs every morning and caught mistakes before the trucks left.

    I would spend my first weeks walking the stock counts with your team to learn where the records drift.

    I would welcome a short call to talk it through.

    Sincerely,
    Tamsin Vell

A résumé is taken only in the [page format](build.md#source-format): `version` does not read a plain résumé the way it reads a plain letter. The file needs `# Your Name` on the first line, then a `Title: ` line if you have one, then each contact detail on its own line starting `Contact: `. Section headings start `## ` (without it, a heading is read as ordinary text), bullets start `- `, and two lines of ordinary text need a blank line between them. `start` may tell you to put `Contact: ` before a contact line in your own file; that label alone does not make a plain résumé pass. `version` stops at the first line it cannot take and names it, so fix that line and run it again. The shorter way is to write a saved version out with `drafts extract`, as the next paragraph shows, edit that page and add it with `version`.

`version` says which lines are not approved yet and, for a letter, whether it has its four parts: why this employer, proof, what you would do there, and a close. A letter can be the page format or plain text. A plain letter is read by fixed rules: your name on the first line, your contact details on the lines under it (each line made only of email addresses, web addresses, phone numbers, street addresses, places with a postal code or a city and state such as `Portland, OR`, with `|`, `•`, `·` or a comma between them; `|` and `•` show as `·`), then a blank line, then the letter with a blank line between paragraphs. A paragraph's lines are joined into one line. A line that is only a sign-off (the fixed list is in the [storage spec](../specs/storage.md), such as `Sincerely,`, `Respectfully,` or `Best regards,`) starts a new paragraph even with no blank line before it, and from it on each line stays its own line, so the name under it is kept. `version` says when it read a letter this way, and the new version holds the page format. A file that does not follow the [page format](build.md#source-format), and is not a plain letter these rules can read, is refused: `version` names the line, adds nothing and exits 2, and so does `take-back`, which reads a plain letter the same way.

When `version` adds a version, record why each line changed while the edit is fresh. Append one [`## why` entry](drafts.md) per changed line to the versions file. The journey page uses those entries for the reasons beside each change. If nobody gave a reason, use `source: not stated` and leave out the reason line.

`resume.md` and `letter.md` hold every version. For a single version, `version` prints two `drafts extract` commands.

- For `claims`, use the `--facts-only` copy. It leaves out headings, the `Title:` and `Contact:` lines and a letter's date, greeting, sign-off and the name under it. Read those lines yourself. The application asks approval for a name or section heading only when it holds a figure (a year or year range does not count) or a first-person sentence; read the other headings yourself. Choose a `--control` phrase from the extract.
- For `try`, use the full Markdown page. If you give `try` the versions file, it prints the command to extract the latest page. If you give `claims` the versions file, it reads the version headers as sentences too.

For example, with the résumé also written out as `resume-v1.md` and the letter's `--facts-only` copy named `letter-v1-facts.txt`, where `APPLICATION` stands for the application folder's path as `version` printed it:

    ./track-record try APPLICATION/resume-v1.md APPLICATION/posting/posting.txt --letter APPLICATION/letter-v1.md --out APPLICATION/tests/2026-12-14-01
    ./track-record claims --control "permit files" APPLICATION/letter-v1-facts.txt

`try` takes the résumé first and the posting second, so a letter's page goes in `--letter`. That command is a preview and starts no reader ([try](try.md)). In place of `permit files` give words your own file holds. Without `--list`, `claims` reads the claims list in your saved record folder ([claims](claims.md)).

The claim check that `start`, `version`, `take-back` and `finish` run reads every line except a sign-off, the name signed under it and a letter's greeting. Your name and section headings are read too when they hold a figure (a digit, a currency sign, `%` or a number word such as `million`) or a first-person sentence (`I` or `we`): `## I have generated $2 million` needs approval like any other line. An ordinary name, or a heading such as `## Experience`, `## My Projects` or `## Acme, 2019-2023`, needs no approval: a year or a year range there is not a claim. A number from 1900 to 2099 followed by a space and a lower-case word, as in `2000 customers`, counts as a figure, not a year, unless the word is `to`, `through`, `until`, `and`, `or` or `present`. To these commands, a contact line needs no approval only when the whole of it is contact details as above ([storage spec](../specs/storage.md)): `Contact: avery@example.com` passes, and so does `Contact: +1 555 0142`, while `Contact: Built example.com for clients.` and `Contact: Portland` need approval. In the page format, give each detail its own `Contact:` line, because `build` refuses a `|` on one. `build` passes over the same contact lines. It passes over your name or a section heading by the same rule too, so `build`, like `version` and `finish`, accepts a heading such as `## Acme, 2019-2023`. `build` is not told whether the page is a letter, so it still compares a letter's date, greeting, sign-off and the name under it with your claims list. `track-record claims`, run on a page file, reads every line: it lists as `unlisted` an email-only or phone-only `Contact:` line, together with the name above it, and also a plain heading such as `Experience` and a letter's date, greeting, sign-off and the name under it, unless your claims list holds them.

That leaves out headings only, not job lines. `start` makes a job line in your résumé, such as `Inventory Analyst, Pellmoor Kettle Company, 2021 - 2025`, an ordinary line, and so it is with each skills line: both need approval like any bullet, because they state a title, an employer, dates or skills. To approve them in one step, `start` writes `resume-v1-proposals.txt` in the application folder, and writes it again whenever what it offers changes, such as after you approve some of its lines. If you edit that file, it is kept as you left it and the next offer goes to `resume-v1-proposals-2.txt`. It proposes each line not approved yet that is word for word in a file under `sources/`, as it stands, quoting itself. `version`, `take-back` and `finish` do the same for the version they read. Run the `track-record approve --proposals …` command they print: it lists each line with where it is found. Read each one, then run it again with `--shown` and `--yes` for the ones you approve. `approve` takes a line under three words in two cases only: your `Title:` line, when a file under `sources/` holds it as a `Title:` line, and a whole line of a file under `sources/answers/`, given on a statement line ([approve](approve.md#your-own-words-or-confirmed-wording)). A line that is not in your own files word for word needs a proposal of its own ([approve](approve.md)). The same commands look for quotes for the first ten lines you need to propose yourself. If more remain, they print how many and give the general form to fill in. A job line written `Title | Employer | dates` is one: a page line cannot hold the `|`, so `start` takes it out, and the printed quote is your own line as you wrote it. A line that `start` changed in another way too, such as one that also had bold marks, gets only the general form to fill in. Save the printed lines in a new file, such as `own-lines.txt` in the application folder, and list it with the `approve` command shown.

Check the sign in the source before approving a figure. The quote check can miss a minus before a currency written only in letters, such as `12M` in `-USD 12M`.

## 3. See where you stand

    ./track-record status
    ./track-record status 2026-12-14-quillmark-foods-inventory-analyst

The first lists your applications. The second prints one application's checklist: posting saved, research, requirement map, verdict, lines approved for each document, letter structure, reader test, files to send. The reader test is done only when a run folder under the application's `tests/` holds reads by a real reader: a run with `--reader fake` is not a test, and neither is a preview that read nothing, nor a run whose reader failed the blindness check, whose scores `try` marks not counted, so `status` names such a run and leaves the step open.

For `files to send`, both views look for a PDF with the latest version id and matching words for each required document. You can rename it, use `.PDF`, or move its Markdown elsewhere. A recognized cloud conflict copy in `final/` does not count, even if its extension is `.PDF` and the original’s is `.pdf`. The checklist warns you to compare the copies. Neither view reads a version file linked outside the application.

To list every saved version of one application's résumé and letter, with its id and date, add `--versions`: `./track-record status 2026-12-14-quillmark-foods-inventory-analyst --versions`. It prints tab-separated lines and writes nothing. The id is the one written into a finished PDF. If a file that holds versions is damaged or cannot be read, it prints no list and says why. It stops before reading `versions.csv`, `resume.md` or `letter.md` if any of them links outside the application.

## 4. Finish

When you have approved both documents as a whole:

    ./track-record finish 2026-12-14-quillmark-foods-inventory-analyst

`finish` takes no `--folder`. Give the application folder's path, or its name when it is in your usual record folder, which `track-record setup --show` prints.

`finish` refuses while any line is not approved or the letter lacks a part. Otherwise it writes, in the application's `final/` folder, `<First-Last>-Resume-<Company>-<version>.md` and `.pdf`, and the same for the letter. It prints each file's size in bytes and KiB and its sha256, and checks each PDF: the version id is in its metadata, its text matches the Markdown word for word, the name and contact lines read back, and it is within the page limit (`--resume-pages`, default 2; `--letter-pages`, default 1). Within an application the PDF is made only here; every earlier step works on the Markdown. `track-record build` is not this step: it makes a PDF from a Markdown file you already have, while `finish` makes the two files to send, the Markdown and the PDF, and checks one against the other. `version` and `finish` also print a warning for each job line (`###`) with no bullet under it; it stops nothing. The PDF's fonts cannot show `→ ← ↔ ⇒ ✓`, so it prints them as `->`, `<-`, `<->`, `=>` and `v`, and `finish` names the lines where it did. When there is no letter to send, add `--no-letter`: `finish` makes the résumé files only, does not read the letter and prints `letter: none, by --no-letter`. Without it, a missing or unapproved letter still stops the run. When history records a résumé finish and no letter finish, and there is no letter version, `status` marks the letter as skipped and looks only for the current résumé PDF. Whitespace or a byte-order mark alone in `letter.md` counts as no version. If a letter version exists, `status` still looks for its PDF. The trail for a `--no-letter` run reports on the résumé alone.

`finish` stops before writing if `final/` links outside the application. It compares existing Markdown with the approved bytes and rechecks the Markdown and PDF before writing the trail. If it detects a change during the run, it stops. Compare the files before retrying.

Another program can change a file after the last check while `finish` is still running.

A failed Markdown write leaves the published PDF in place. If only one matching file remains, run `finish` again to make its partner. Remove any empty file left by an interrupted write first.

For an existing pair, a retry can restore a missing finish row in a writable `versions.csv` with the standard columns. A link or folder at that path prevents repair. If the PDF passes its checks but differs from the recorded digest, `finish` warns and keeps the original row. Check the PDF before sending.

On drives without hard links, the drive must allow file replacement. Avoid editing or syncing `final/` during a run. If another program takes a reserved name between the last check and replacement, `finish` can overwrite its file. If replacement fails, cleanup can also remove a file put there between the cleanup check and deletion.

Before you send, open the posting's page again: check that it is still open and unchanged, and read its application form. Each answer on a form is a claim too, and a required answer you cannot certify stays open.

## 5. Your own edits

Copy the Markdown file out of `final/` and edit the copy in any text editor. Bring the edited copy back with `take-back`:

    ./track-record take-back 2026-12-14-quillmark-foods-inventory-analyst Rowan-Ilsley-Letter-Quillmark-Foods-v1.md

Your edit becomes a new version, the claim check runs on it again, and nothing in `final/` changes. If a later version brings back a line you removed this way, or drops one you wrote, the command says which, within the limits in the [storage spec](../specs/storage.md). Approve any changed line, then run `finish` again: the new files take the new version in their name, and the files you were given before stay as they were. After `version` or `take-back`, when every line is approved, a `next:` line gives the command to type. It keeps `--no-letter` when history shows only a résumé finish and there is still no letter version. While `requirement-map.md` holds no filled row, `version` also warns: fill it, and show the person what would be added, removed and why before drafting. It stops nothing. After a successful `finish`, the suggestion to run `track-record report` comes before any notice of unfinished steps. The [report](trail.md) puts the work and decisions on one page. Word output is not made yet.

## Where your files live

Without `--folder`, `start` uses your saved record folder. When none is saved, it uses `my-record` in the downloaded folder, wherever you are standing when you run it; a copy installed with `pip install .` uses `my-record` in the folder you are standing in. With `--folder PATH` it uses that folder, taking a relative `PATH` from where you are standing. It saves that folder only when none is saved, and otherwise prints a note with your usual one. If the saved folder cannot be found, such as on a drive that is not connected, `start` without `--folder` stops and writes nothing. `start --folder` never changes a saved folder; `setup --folder` does. `track-record setup --show` prints the saved folder, and `track-record setup --folder PATH` changes it. [`setup`](setup.md) on its own offers other places than `start` does.

The [storage spec](../specs/storage.md) gives the layout. Your record folder can be in a cloud drive: a copy the drive made when one file changed on two computers is reported, never picked, and a file kept online only is named with the step to download it. track-record sends nothing anywhere and the project receives nothing; your AI app sends what it reads to its model provider.

## When something stops

Read the message before retrying. If `finish` stopped, check `final/` and `versions.csv` as described in [section 4](#4-finish).

A command that stops with `cannot run: internal error` (or `cannot run: ready: internal error`) has met a bug in track-record. Run it again with `CTR_DEBUG=1` in front, for example `CTR_DEBUG=1 track-record barred ...`, to print the Python traceback to standard error before that line; nothing else changes. `record` without `--ingest`, `keyword-count` and `polish` print no traceback even then, because it could hold a line of your own text. For the other commands, the traceback can show paths on your machine, so read it before you put it in an issue.

What was tried: every step above was run in a Linux shell with Python 3.13, with invented files, from the downloaded folder. Not tried: macOS, Windows, a real cloud folder, and inside a desktop AI app.

In your record folder, a command that would put a plain file where you have a symbolic link stops instead and changes nothing. There are three exceptions. With `trail.csv`, `version`, `finish`, `approve` and `build` do their step and, when there is a row to add, warn that it was not added. A settings file that is inside your record folder (as when that folder is your home folder) can still be replaced by `setup` or `start`. In unusual cases, such as two `start` runs at once, `start` keeps a linked `record/sources.csv` but stops only after it has written other files, although its message says that nothing was changed. A command that puts a new file where there was a hard link (one file under two names) does not stop or warn for it: the two names become two separate files.
