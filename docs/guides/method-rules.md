# Method rules: from a posting to two documents

For the AI app that walks a person through one application with [the walking skill](../../skills/walk-the-method/SKILL.md), and for the person who wants to know what it will do. Each rule has an invented example. Every name, employer and figure below is made up.

The rules hold at every step. Where a rule is marked **to test**, it is a habit to try and measure, not a proven fact about how employers read.

## Where these rules come from

The composition rules (rule 3) and the testing rules (rule 7) come from one person's practice with model readers, and from no hiring outcomes. No employer's decision was measured. A model reader that prefers a version tells you what that model said under that plan. It does not tell you whether a person will be hired. Say this to the person whenever you report a reader result, in these words or close to them: "Model readers are not hiring outcomes."

The other rules have no outcome evidence either: the claim, wording, cover letter, research, form, keyword and polish rules (1, 2, 4, 5, 6, 8, 9, 10 and 11) are one person's practice too. They are kept on judgement; for claims and wording, the reason is that nothing goes on the page that the person cannot stand behind. That is the method's reason for them, not a measured result.

### Public practice, with sources

Where public guidance exists, it is listed here with its source and the date it was read. Nothing below is a measured result of this project.

- **Length, US federal jobs.** The US Office of Personnel Management says: "Starting September 27, 2025, USAJOBS will restrict all resumes to two pages", and that an applicant whose only résumé is longer "is ineligible for further consideration". It recommends a PDF, 0.5-inch margins and a sans-serif font. Source: [OPM, agency guidance on the two-page limit on resume length](https://www.opm.gov/policy-data-oversight/hiring-information/merit-hiring-plan-resources/agency-guidance-on-the-two-page-limit-on-resume-length), read 2026-12-14. This is a rule for US federal jobs only; other employers set their own.
- **Parsing and screening.** The University at Buffalo School of Management career centre advises avoiding tables, columns, images, headers and footers ("Do not use headers, footers, or page numbers"), using a common font, and recommends a PDF. It says applicant tracking systems use "a keyword type of search" and advises using "key phrases and words found in the job description" and tailoring "each résumé to that specific job posting". Source: [University at Buffalo, ATS-friendly résumés](https://management.buffalo.edu/career-resource-center/students/preparation/tools/correspondence/resume/electronic.html), read 2026-12-14. `build` writes one column, no tables, no images and nothing in a page header or footer, and puts the name and contact lines in the body.
- **Tailoring.** The same source also advises including "buzzwords". This method closes a keyword gap only with a true line from the record (rule 1), never by pasting the posting's words.

Advice on file type differs between sources (some career centres prefer Word files); `finish` makes a PDF and keeps the Markdown beside it. No source is given here for anything else, and none is to be added unless someone has read it.

## 1. The requirement map

List the posting's must-haves in the posting's own words. For each, give the best evidence and mark it:

- **on record**: an approved sentence with a quote from the person's sources;
- **the person's account**: their own answer, saved dated in `sources/` (under `sources/answers/` for a statement line) and approved;
- **adjacent**: close but not the same thing, said plainly as such;
- **gap**: nothing yet.

A gap stays off the page. It is not covered by borrowing the posting's words.

Example. Posting: Quillmark Foods, "Inventory Analyst".

| Must-have, in the posting's words | Best evidence | Mark |
| --- | --- | --- |
| "3+ years forecasting demand" | "Built the weekly demand forecast for 40 stores, 2021 to 2024" (resume-2024.txt) | on record |
| "SQL" | "I wrote the stock queries myself" (answers/2026-12-14-sql.md) | the person's account |
| "Experience with cold-chain logistics" | ran dry-goods replenishment, not cold chain | adjacent |
| "Tableau" | none found in resume-2024.txt, notes/, answers/ | gap |

Save it as `requirement-map.md` in the application folder.

## 2. Gap questions

For each gap or adjacent row:

1. First search the whole record by topic (sources, facts, earlier answers) and show what was found, even when it is nothing: "I looked in resume-2024.txt, notes/ and answers/ for Tableau, dashboards and charts. Found: one line, 'shared charts with store managers', no tool named." Then search a second time with another phrasing: a synonym, the posting's other word for the same thing, and the tool's short and full names. Say nothing is on file only after both searches have come up empty.
2. Ask one question at a time. Allow "not sure".
3. Save the answer, dated, in `sources/answers/` before using it.
4. When the person picks an option you offered, mark it as the asker's wording: "Picked from options I offered: 'built dashboards in Tableau'."
5. A correction supersedes the earlier answer, and both are kept. A fact the person thinks may be true but cannot confirm is written as "possible, unconfirmed: do not state, do not deny", and never goes on the page.

Never ask the same question twice: read `sources/answers/` before asking. Stop and resume at any point; the saved answers are the state.

## 3. Composition (to test)

Before building, set the page limit and the cut order with the person. Then:

- order the groups by the weight of the must-haves they answer;
- give a heading only if bullets back it;
- swap a better line in rather than stacking it beside a weaker one on the same point;
- put the clause that answers the posting first;
- write the summary last, naming the proof it rests on.

Example cut order: "1. the 2016 internship line; 2. the second tools line; 3. the volunteer group." [Putting the page together](composition.md) has the same rules as things to test.

## 4. Claims

- **Authorship verb, both ways.** "Led" when the person led; "helped" when they helped. Check it does not overclaim, and that it does not underclaim work they did themselves.
- **Numbers.** A number must be relevant, to scale and defensible. "Cut stock-outs 12%" across 40 stores is to scale; the same figure from one store is not, unless the line says one store.
- **Never estimate a missing number.** Ask. If the person does not know, the line goes without it.
- **Say when a figure is rounded**: "about 300 suppliers", if the source says 287 and the person wants a round figure.
- **Quote check, word by word.** Read each sentence against its quote for a dropped qualifier ("usually", "part of"), a shifted subject (the team did it, not the person), an absolute word ("all", "always") the quote does not give, and a reason the quote does not state.

## 5. Writing

- Offer two or three wordings inside fixed facts; the person picks one.
- Say what was done. No caveats, no record talk ("as confirmed by…", or the passive "it is documented") inside a sentence. The shipped `general-writing` pack already flags "records show", so run it as well, from the repository root: `track-record tone --rules examples/tone/general-writing.json FILE`. A run without `--rules` does not flag it.
- **To test: nothing that shows the looking-up.** Cut wording that tells the reader you searched your files or did research to find a line, such as "going back through my files" or "the clearest example I can find". The reader wants what you did, and the source stays with the claim ([approve](approve.md)). Where writing a record or doing research was the work itself, say so: "Wrote the stock-count instructions for two new clerks."
- A rewrite never says more than its source.
- Every rewrite, including one a reviewer or reader suggests, goes back through the claim check (`approve`, then `version`, which runs the claim check).
- The person approves each new sentence, then the whole document.
- **Employer and AI.** Before drafting, ask the person whether the employer limits the use of AI in writing the application, and read the posting and application page for a limit. If there is one, or the person is not sure, the person writes the lines, and the app and tools only order, cut and check them.
- **To test: where AI helped, you are still the one acting.** Write "I wrote the reorder report with an AI coding assistant", not "An AI assistant produced the reorder report". The sentence still says only what you did: if you checked a draft and did not write it, say you checked it.
- **To test: a "which tools" field gets a list.** Give the names and nothing else, such as "Python, a shared spreadsheet, an AI coding assistant", unless the field asks how you used them.
- **To test: keep off the page** internal tool names, a family member's name, health details, and other applications still in progress.

Example. Source: "Helped move the stock counts from paper to a shared sheet." Wordings: "Helped move weekly stock counts from paper to a shared spreadsheet." / "Helped replace paper stock counts with a shared spreadsheet." Not offered: "Led the digital transformation of inventory", which says more than the source.

## 6. Cover letter

Four parts, in order: **why them** (names the employer and what draws the person there), **proof** (a specific example that adds to the résumé), **what I would do there**, and **a close**. `track-record status` and `track-record finish` look for each part and name any that is missing. That check reads structure only; it does not judge whether a part is good.

Example close: "I would welcome a conversation about the forecasting work at Quillmark."

## 7. Testing (to test)

- Freeze the plan before any reader reads anything.
- Extract both versions the same way.
- Measure noise first: run the readers on two identical copies. Keep a change only if its difference beats that noise.
- Keep the cold read (one document, no comparison) and the side-by-side edit read apart. Neither result feeds the other.
- Keep the default test small, so it does not use up the person's plan.
- Say in every result: model readers are not hiring outcomes.
- Run the lenses on a finalist: run the funnel lenses and the machine reader and the skeptic on the finalist version, report each lens separately, never average them; run the coach lens on drafts during editing. Generic invented lenses to start from are in [examples/lenses/](../../examples/lenses/): the funnel runs screener, recruiter, hiring manager, peer engineer, then product or executive; the machine reader runs first or beside the screener; the skeptic runs last; the coach runs before the funnel, and its to-do list goes to the author only.
- **To test: two lenses for a page on your own site,** not a résumé. The site lens reads it cold, as a visitor. The crawler lens reads it as an AI search agent would before answering a question about you. Both read the page's text only, so neither checks the sitemap, robots file, markup or layout.

## 8. Employer research

Label it as context, give each finding a source and the date it was read, and never credit it to the person. "Quillmark opened a second warehouse in 2026 (company news page, read 2026-12-14)" may shape what the letter emphasises. It never becomes a line about the person.

## 9. Form questions

An application form's questions are claims too. A required answer the person cannot certify stays open, and the person answers it. Before finishing, recheck that the posting is still live and unchanged, and read its form. `finish` prints this reminder; it does not open the posting. Before sending, read the file name the form's upload screen shows: a prefilled form can hold an old upload, so the name must be the send copy's name from `finish`.

## 10. The keyword pass

Account for every keyword the posting asks for, in a table that [`track-record keyword-count`](keyword-count.md) then checks. The table is tab-separated: its first line is `posting-sha256: ` followed by the posting's SHA-256 (`shasum -a 256 FILE` prints it), and its second line names the columns `lines`, `term`, `variants`, `value`, `initial`, `evidence`, `skip`, `decision`, `final`, `flag` and `limit`, separated by tabs; [keyword-count](keyword-count.md) gives the rest. The command counts and compares. Everything in this rule is the app's work and the person's judgement.

- **Read every line of the posting**, the preferences included. Mark each role-specific term, or mark the line as having none and say why.
- **Group variants only when they mean the same thing here.** Point each term to a supported passage, or give a reason to skip it.
- **Read a second time.** Go back to every miss, the required and distinctive terms first. Offer a slot and say what it would replace. When the evidence is missing, name the slot conditionally: "if you did this, it would go in the skills line". Record the person's accept or decline.
- **The evidence boundary.** Check each named tool, product or model against the person's own record. Use in a personal project is not use in a job, and a service's name does not show which model ran. No program checks this.
- **Spread supported mentions** among the sections where they belong. There is no quota and no density target.

Example. Posting: "You will handle filing and indexing." Ada Quill's draft says filing three times and indexing never, though one bullet is about a name index. Offered: "Indexing could take the place of filing in your skills line, on the strength of the name index. Yes or no?" Not offered: a payroll line, because nothing on record supports one; it gets "skip: no supporting work".

## 11. The polish pass

Polish once, after the facts are locked. [`track-record polish`](polish.md) makes the lock and lists what the pass changed; it does not judge meaning.

- **Read against the drafting rules** (rules 4 and 5), and compare each change with its claim for ownership, scope, qualifiers and outcome.
- **Never soften "led" to "helped", or raise "helped" to "led".**
- **Record a check for tells**, even when it finds none.
- **If the meaning must change, stop** and go back to fact review. A reworded sentence still goes through `approve` and the claim check, as rule 5 says.
- **The person reads the difference**, and reads each added claim against the facts it rests on. `polish compare` prints every changed line and records no reading.
- **A person who wants the résumé text kept out of an app's transcript or log runs `polish compare` themself**, in their own terminal, because it prints the changed lines to whoever runs it.
- **A fresh pass after a corrected fact is the person's decision**, and it is recorded. The tool never starts one. A review that ends in no change uses the pass.

Example. Locked: "Provided assistance with the indexing of 40 folders." Offered: "Helped index 40 folders." Not offered: "Indexed 40 folders.", because the fact on record says support role.

## Tables to show the person

Show results in chat as short tables, with a one-line summary above each. Some chat apps do not draw tables. Keep each cell short, so the raw text still reads as aligned rows. `track-record` prints tables in this form. The data below is invented.

### Requirement map with gaps

    Requirement map: 2 of 4 must-haves on record or in the person's account; 1 gap.

    | Must-have                    | Evidence                        | Mark          |
    | ---------------------------- | ------------------------------- | ------------- |
    | 3+ years forecasting demand  | weekly forecast, 40 stores      | on record     |
    | SQL                          | wrote the stock queries         | person's acct |
    | cold-chain logistics         | dry-goods replenishment         | adjacent      |
    | Tableau                      | nothing found                   | gap           |

### Fit verdict

    Verdict: apply. Your decision.

    | Reason                                  | Weight |
    | --------------------------------------- | ------ |
    | forecasting is the core of the role     | high   |
    | Tableau is a gap, listed as "nice"      | low    |
    | cold chain is adjacent, not a must-have | medium |

### Changed lines, side by side

    2 lines changed in résumé v3 (from v2). Both need your yes.

    | Before (v2)                     | After (v3)                                  |
    | ------------------------------- | ------------------------------------------- |
    | Did forecasting for stores.     | Built the weekly demand forecast, 40 stores |
    | Worked on stock sheets.         | Helped replace paper counts with a sheet    |

### Test results by lens

    Reader test: 1 reader, 3 lenses. Not counted: no reader passed the blindness check.
    Model readers are not hiring outcomes.

    | Lens            | Résumé v3 | Letter v2 | Counted |
    | --------------- | --------- | --------- | ------- |
    | recruiter       | 4 of 5    | 3 of 5    | no      |
    | hiring manager  | 4 of 5    | 4 of 5    | no      |
    | skeptic         | 3 of 5    | 3 of 5    | no      |

### What is left

    3 things left before the files to send.

    | Item                              | State      |
    | --------------------------------- | ---------- |
    | letter: "what I would do there"   | missing    |
    | résumé line 4 approved            | waiting    |
    | posting rechecked, form read      | not yet    |
