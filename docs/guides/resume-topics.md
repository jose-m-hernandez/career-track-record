# Résumé topics: fourteen rules to test

For the Write stage, and for the person deciding what goes on a résumé. Each rule below is **to test**: a habit to try on your own drafts and measure, not a proven fact about how employers read. This guide adds no command. Each topic ends with its **Command** line: the shipped command that checks something nearby, or "no command checks this" where none does. The examples are invented.

The method this sits inside is in [the method rules](method-rules.md). The page itself is put together in [putting the page together](composition.md), and each line is written under [writing a line](writing.md). The commands named here are described in [start](start.md), [build](build.md), [parse](parse.md) and [tone](tone.md).

## 1. A general résumé with no posting

**To test.** Keep one base page of approved lines, true for you in general. For each application, choose the lines the posting asks for and make the page from those, rather than rewriting the base for every job. [Tailoring](tailoring.md) starts from a saved posting, so the base is a way of working, not a file a command makes.

**Command:** `start` takes `--posting`, and it saves the posting in an application folder (start.md). No command makes or keeps a base page. No command checks that one exists.

## 2. The summary

**To test.** Write the summary last, from the lines that made it onto the page, and name the proof it rests on ([method rules](method-rules.md), rule 3). Leave it out when no line on the page backs what it would say, rather than keep a sentence the page cannot support.

**Command:** `claims` reads the summary's sentences like any other line, so each one needs an approved claim: the check reads every line except a sign-off, the name under it and a letter's greeting (start.md). No command checks what the summary should hold or whether it should be left out.

## 3. Older roles

**To test.** When the page is over its budget, cut an old role to its title, employer and dates first, and only when its lines answer nothing the posting asks. Write the cut order before you build, so the choice is not made at the last minute ([composition](composition.md), "a build plan before you build").

**Command:** `page-budget` counts lines against the budget you set. It does not choose which role to cut, and no command checks how far back a résumé goes.

## 4. Several titles at one employer

**To test.** Show each title as its own role line, with its own dates, so the promotion reads down the page:

    ### Clerk, Pellmoor Kettle Company | 2019-01 – 2021-06
    ### Senior Clerk, Pellmoor Kettle Company | 2021-07 – Present

**Command:** `build` prints a role line as written, with its pipe and dates ([build](build.md)). Each job line needs approval like any bullet, because it states a title, an employer and dates ([start](start.md)). No command checks whether a promotion is shown this way.

## 5. Time between jobs

**To test.** Write the dates you can confirm from a record made at the time. Where two records disagree, keep both ([walkthrough](walkthrough.md), step 5). If a date is not known, ask the person; do not fill the gap with a plausible month. The nearest rule is the one against estimating a missing number ([method rules](method-rules.md), section 4): it names figures, and this topic applies it to dates.

**Command:** `parse` counts the date formats a file uses and reports more than one ([parse](parse.md)). It does not look for gaps between roles. No command checks employment dates for a gap.

## 6. Contract, agency and freelance work

**To test.** Name the party that engaged you on the role line, and say when the work went through an agency, so a reader can see who the work was for. An invented example: "Freelance Data Analyst, for Harbor Row Logistics, through Tidewater Staffing | 2023-02 – 2023-09".

**Command:** `build` keeps the text before the `|` as you wrote it. Its check asks only for a `|` and a date or date range (build.py), and the page shows that text escaped for HTML, not rewritten (build.py). `approve` records a yes or no for each sentence. Before it offers a sentence, it refuses one whose source is not a file under `sources/`, whose quote is not found in that source, that is already in the claims list, or whose sentence or quote has fewer than three words (a `Title:` line that the source holds as one is the exception). Beyond that it can only warn, for a short list of English words that your sentence drops or adds compared with the source sentence that holds the quote. It does not check that the numbers, titles, dates and leading verb are inside the quote, and no warning does not mean that the rest is there ([approve](approve.md), the duties your app follows, duty 2). No command checks that the right party is named.

## 7. The skills section

**To test.** List only skills you could show from a source. Group them by kind of work, not by a level, and do not write a self-rated level such as "expert". Each item should trace to a file under `sources/`.

**Command:** `start` proposes a skills line only when its words are word for word in a file under `sources/`, and each skills line needs approval like any bullet (start.md). No command checks grouping or levels. `tone` flags only the phrasings in its rule file ([tone](tone.md)), so a level word is caught only if your own file names it.

## 8. Education and certificates

**To test.** Place education where the person's work record makes it useful; for someone with a long work record it usually comes after the experience. Write unfinished study as what it was, with its dates: "Studied accounting, 2018 – 2019, did not complete."

**Command:** `parse` lists an education heading when it finds one, and reports a missing one as a finding only when you require it with `--sections experience,skills,education`; by default it requires experience and skills ([parse](parse.md)). It does not judge where the section goes or what it says. No command checks whether study was finished.

## 9. Personal details

**To test.** Leave off a photo, a birth date and an identification number. Leave off a street address unless the employer asks for one. What a country expects differs, and nothing in this repository knows those expectations, so check them yourself. The method's writing rules also say to keep off the page a family member's name and health details ([method rules](method-rules.md), section 5, "keep off the page").

**Command:** In a plain letter, `version` and `take-back` read a street address on a contact line as a contact detail, since a street address is one of the items the plain-letter rule reads ([start](start.md), [storage spec](../specs/storage.md)). In the page format, a contact line is checked for searchable text and for its Markdown form (build.py): it cannot hold `|`, so put each detail on its own `Contact:` line. A street address on one is accepted too. `barred` reports wording from your own list, the file `barred-list.txt` in your record folder (cli.py). Setup names that file but does not make it, so create it yourself; without it `barred` exits 2 with "the list file cannot be read". It does not judge personal details. No command decides whether a personal detail belongs on the page. The first exchange with a reader needs no identification number, bank detail or photograph ([outreach](outreach.md)); that is a rule to test, not a check.

## 10. Links

**To test.** Include a link only if a reader can open it signed out and you want it read. Name the page in words beside it.

**Command:** The source format for `build` takes a Markdown link only as the whole of a `Contact:` line; anywhere else a web address is plain text. `build` prints where each link points and does not open or check it ([build](build.md)). `parse --contact` passes a link you name only when it is in the PDF's text on page 1; a link found on a later page is reported with that page number ([parse](parse.md)). No command checks that a link opens signed out.

## 11. Personal, volunteer and open-source work

**To test.** Give it its own heading, such as "## Volunteer and open-source work", and do not present it as a job: no job title, and no leading verb such as "led" unless the record shows you led. Keep the authorship verb matched to who did the work ([method rules](method-rules.md), section 4, "Authorship verb, both ways").

**Command:** The claim check that `start`, `version`, `take-back` and `finish` run, and `build`, ask no approval for a heading unless it holds a figure or a first-person sentence, so "## My Projects" needs none there. `track-record claims`, run on a page file, reads every line and lists such a heading as `unlisted` unless your claims list holds it. Lines under a heading need approval like any other (start.md). Which work to show is a judgement ([tailoring](tailoring.md)); no command makes it.

## 12. Tense and style

**To test.** Write current work in the present tense and finished work in the past. Use one style of end punctuation for every bullet on the page. After any rewrite or reorder, read each verb's tense again, because a finished action can turn into a continuing one ([writing](writing.md)).

**Command:** No command checks tense or end punctuation. `tone` counts a mark, such as a semicolon, only when you write a rule for that one character ([tone](tone.md), "Counting a mark against the parent").

## 13. Proofreading

**To test.** Before you send, check the spelling of each name, product and employer against its source, and read every date in one format. Then read the page once as the person who will open it.

**Command:** `parse --name` finds your name on page 1 as you spell it, and each `--contact` as you write it ([parse](parse.md)). `parse` reports when more than one date format is used. `tone` looks for phrasing, not spelling ([tone](tone.md)). No command in this repository checks spelling.

## 14. Figures and names that are not yours to publish

**To test.** A figure can be true and still confidential: an employer's internal revenue, or a client's name under a contract. Leave such a figure off the page unless the employer has published it or you have permission to use it, and keep the employer's confidential material out of `sources/`. Keep internal tool names off the page too ([method rules](method-rules.md), section 5).

**Command:** `approve` writes down a yes or no for the sentence it lists, and it shows that listing to your AI app, so what is in `sources/` is shared with it ([approve](approve.md)). No command checks whether a figure or name is confidential. The rule about what goes into `sources/` is for you to apply.
