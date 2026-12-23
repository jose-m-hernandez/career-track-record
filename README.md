# career-track-record

Your career record: yours to own, and to present as well as you can. It lives in plain files you keep, with commands that help you prove, check and test what you say about yourself.

![In an invented example, you wrote 'Trained 4 new hires' and the AI draft adds 'Led a team of 12', which you never approved, so you approve it or cut it.](docs/lead-visual.svg)

![An invented example maps four posting requirements to your record and then to résumé bullets: two come from old résumés, one from your own account after you refuse a line the AI overstated, and one has nothing behind it and gets no bullet.](docs/mapping-visual.svg)

![Your AI drafts, you approve sentence by sentence, and you send, because the tool never sends for you.](docs/you-decide-visual.svg)

Nineteen checks for the career copy you send, six tools for gathering evidence, a change page for a draft, a PDF builder, and a setup command. Open the repository in your own AI agent and ask in plain words. To try one now, go to [First run](#first-run). Use [`track-record try`](docs/guides/try.md) to prepare a redacted reader test for a saved posting.

To see what it produces before installing anything, read [one invented application, start to finish](docs/showcase.md): the sources, both versions of the résumé, the reason for each change, and what the checks printed.

To go from your old résumés and a job posting to a checked draft, paste this sentence into your AI app with the repository open:

    Follow docs/guides/change-page.md in career-track-record: use my old résumés in sources/ and the posting I saved in postings/, have me approve each proposed sentence, write the draft from my approved sentences, and give me the change page.

You say yes or no to each proposed sentence, and you get one page: the sentences in the draft that you have not approved, which searched terms from your saved postings the draft does not say, and some of the choices made for you on the way: the terms searched, any placeholders, how your old lines were split, and what you approved. It does not show what your app left out. The [change-page guide](docs/guides/change-page.md) has the steps.

## Six stages

Gather → Prove → Aim → Write → Check → Test

For a résumé and cover letter for one job, ask your AI app to follow [the walking skill](skills/walk-the-method/SKILL.md). Your app judges what it finds in the sources you allow, looks for possible introductions and asks about each open requirement before recommending whether to apply. You decide whether to proceed, approve the final documents and send them yourself.

1. **Gather** your history. Partly built. `gather inventory` lists the files in folders you name and shows which are identical copies and which it did not open. `gather mine` says which of them hold your name or address; these are candidates, and you confirm which words are yours ([guide](docs/guides/gather.md)). `gather evidence` checks the jobs, sources and facts tables you write and says where they break; it reads no source. You or your AI app copy the files you confirm into `sources/`; no command does. `start` saves the résumé you give it and, for Word, saves a text file you can cite. `approve` checks quotes against text files. Commands that find what you wrote and build the evidence list are planned.
2. **Prove** what you say. Your AI app proposes sentences from your old documents; `approve` shows each one beside the old text it quotes and saves your yes or no. `claims` fails a sentence your claims list hasn't approved. `record` checks that the tables of your record still point at each other. No command can tell whether a sentence is true: you judge that.
3. **Aim** at a role. Your AI app researches the employer and maps your approved claims to the saved posting. `keywords` shows which of the terms you list your saved postings ask for and your copy never uses. You save the postings and choose the terms.
4. **Write** the résumé and cover letter. You or your AI app draft both for the same posting. Keep a versions file for each. `drafts` checks each file and copies out the version you name. Use `build` to turn an editable Markdown draft into a PDF and check the result.
5. **Check** the draft. `barred` finds wording you ruled out, `tone` flags hype, `claims` finds sentences you haven't approved, and `absence` searches every file you list for a term you ruled out. For a PDF, `parse` and `wrapped-compounds` check the text a program gets from it. `page-budget` checks a PDF against the page and bullet-length limits you set. `ready` checks that each required check on your review sheet has a recorded result or a stated skip, not that it was done well. `change-page` puts on one page the draft's unapproved sentences, the searched terms from your saved postings that it doesn't say, and some choices made for you. [The review method](docs/review.md) sets the order. Judging the draft's structure is still yours.
6. **Test** it on readers. `ab` compares two versions, `panel` reads one, and `packet` reads the documents you send together for one posting. Each runs a plan you freeze first, and `panel` and `packet` read through lenses you write. `try` prepares the panel and optional A/B plans and offers a shipped model reader. Live readers run only with `--live`. A result is what those readers said. An employer may read it differently.

![Your agent drafts from an invented résumé and job posting; one line she never approved is flagged for her to approve or cut, then two versions are read side by side.](docs/readme-visual.svg)

The [tailoring guide](docs/guides/tailoring.md) works an invented records-clerk example: two approved sentences answer two requirements, a third stays open, and AI readers you name can compare the two draft orders.

## From a résumé and a posting to two PDFs

Download the folder ([Install](#install)), save the job posting as a text file, and run:

    ./track-record start --resume my-old-resume.docx --posting posting.txt

On Windows, use `track-record.cmd` in place of `./track-record`. Nothing needs setting up first. You get a record folder, your résumé kept unchanged, a first draft of your résumé as Markdown, and a first look at what the posting asks and which of its words your résumé already uses. Then ask your AI app to walk the method with you (the [walk-the-method skill](skills/walk-the-method/SKILL.md)); `./track-record status` shows what is done and what is left, and `./track-record finish` makes the résumé and letter files to send once you have approved both. With no letter to send, `./track-record finish APPLICATION --no-letter` makes the résumé files only. [The start guide](docs/guides/start.md) has the whole path.

track-record sends nothing anywhere and the project receives nothing. Your AI app sends what it reads to its model provider.

## The tools

| Tool | Question | Guide |
| --- | --- | --- |
| `track-record barred` | Did any wording I ruled out get into this file? | [barred](docs/guides/barred.md) |
| `track-record keywords` | What do the postings I saved ask for that my copy never says? | [keywords](docs/guides/keywords.md) |
| `track-record tone` | Does this sound like hype? | [tone](docs/guides/tone.md) |
| `track-record ab` | Which of these two drafts reads better? | [ab](docs/guides/ab.md) |
| `track-record claims` | Is every sentence in this file one I approved? | [claims](docs/guides/claims.md) |
| `track-record approve` | Which of these old résumé lines do I say yes to? | [approve](docs/guides/approve.md) |
| `track-record find-lines` | Which of my approved lines hold this word, and which saved versions used each one? | [find-lines](docs/guides/find-lines.md) |
| `track-record record` | Do the tables of my record still point at each other? | [record](docs/guides/record.md) |
| `track-record roles` | What goes in each box of a form's work history? | [roles](docs/specs/roles.md) |
| `track-record drafts` | Which version of this letter is the current one, and is the file that keeps them still in order? | [drafts](docs/guides/drafts.md) |
| `track-record panel` | How does this one draft read to a recruiter, and to the hiring manager? | [panel](docs/guides/panel.md) |
| `track-record try` | How does my redacted résumé read against this saved posting? | [try](docs/guides/try.md) |
| `track-record packet` | Do the documents I send together hold up as one packet? | [packet](docs/guides/packet.md) |
| `track-record wrapped-compounds` | Does my PDF split a hyphenated word across two lines, so a text search misses it? | [wrapped-compounds](docs/guides/wrapped-compounds.md) |
| `track-record parse` | What text comes out of my résumé PDF when a program reads it? | [parse](docs/guides/parse.md) |
| `track-record absence` | Does a term I ruled out appear nowhere in these files, and did the search look at all of them? | [absence](docs/guides/absence.md) |
| `track-record ready` | Does each pre-send check on my sheet have a recorded result or a stated skip? | [ready](docs/guides/ready.md) |
| `track-record gather inventory` | What is in these folders, which files are identical copies, and which were not opened? | [gather](docs/guides/gather.md) |
| `track-record gather mine` | Which of those files hold my name or address? | [gather mine](docs/guides/gather.md#gather-mine) |
| `track-record gather authors` | Who do the headers say created these files, and when? | [gather authors](docs/guides/gather-authors.md) |
| `track-record gather fleet` | How many distinct repositories declare a package with this prefix in one snapshot? | [gather fleet](docs/guides/gather-fleet.md) |
| `track-record gather evidence` | Do my tables of jobs, sources and facts point at each other, and is each fact confirmed and graded? | [gather evidence](docs/guides/gather.md#gather-evidence) |
| `track-record authorship` | How much of a local Git repository's history carries my author address? | [authorship](docs/guides/authorship.md) |
| `track-record page-budget` | Is my PDF within the pages and bullet lengths I set? | [page-budget](docs/guides/page-budget.md) |
| `track-record change-page` | Which sentences in this draft have I not approved, which searched terms from my saved postings does it not say, and what were some of the choices made for me? | [change-page](docs/guides/change-page.md) |
| `track-record keyword-count` | Does my résumé text hold the terms my table says, and is every line of the posting accounted for? | [keyword-count](docs/guides/keyword-count.md) |
| `track-record polish lock` | Can I bind this finished text to the claims and facts it was made from? | [polish](docs/guides/polish.md) |
| `track-record polish compare` | What did one polish pass change, and did it change a locked claim or fact? `compare` prints every changed line, so résumé text reaches the terminal, or an app's transcript. It reports a claim as added only when it is not in the lock. Make the lock before you approve the new sentence. | [polish](docs/guides/polish.md) |
| `track-record build` | Can I build and check a PDF from one Markdown file? | [build](docs/guides/build.md) |
| `track-record note` | How do I record what was decided or done on this application, and why? | [decision trail](docs/guides/trail.md) |
| `track-record trail` | What does the decision trail say, and which quoted words still wait to be confirmed? | [decision trail](docs/guides/trail.md) |
| `track-record report` | Can I read this application's decision trail as one page? | [the report](docs/guides/trail.md#the-report) |
| `track-record answers check` | Are my standing application answers in order, and how many would I still be asked? | [answers](docs/guides/answers.md) |
| `track-record save-posting` | How do I make a posting I saved readable by `keywords` without writing the sidecar by hand? | [save-posting](docs/guides/save-posting.md) |
| `track-record setup` | Where do my files live, so `keywords`, `barred`, `tone` and `claims` find them without a path? It asks in a terminal; without one, give `--folder PATH`. | [setup](docs/guides/setup.md) |

The approved list that `claims` reads can come from your old résumés: `approve` shows each sentence it can offer beside the old text it quotes and records your yes or no, and `claims --require-local-sources --require-approval-record` then fails an approved sentence with no source, one whose quote's source is not a file, and one with no yes on record.

Your agent runs the tools and tells you what they returned. Before you trust a clean result, each check shows it was looking.

- a control phrase that must be found
- a term that must be found in the postings
- rules tested against their own examples

The two reader tools measure their readers rather than prove them, and each result says how (see [Why you can trust a result](#why-you-can-trust-a-result)). It needs only Python 3.9 or later (reading a PDF also needs `pdftotext`), and it is under the AGPL.

Tested in a desktop AI agent app: none yet.

The method behind the tools, and which parts are built so far, is in [METHOD.md](METHOD.md).

## Install

You need Python 3.9 or later and this folder. Nothing else: no git, no virtual environment, no Poppler and no browser. Your AI app can do every step below for you; ask it to "set up career-track-record from the README".

1. **Python.** On a Mac, open Terminal and type `python3 --version`; if a box offers to install the command line developer tools, accept it. On Windows, install Python from https://www.python.org/downloads/ and tick "Add python.exe to PATH" on the first screen. Most Linux systems already have it.
2. **The folder.** Open https://github.com/jose-m-hernandez/career-track-record/releases/latest, click Source code (zip) under Assets, and unzip it into a folder you choose. Use the folder that holds `README.md` (on Windows, Extract All can put it inside a second folder of the same name). You can delete the zip afterwards. To get a newer version later, download the zip again into a new folder.
3. **Run it.** Open that folder in your AI app, or open a terminal in it, and run:

        ./track-record --help

    On Windows, run `track-record.cmd --help` instead. If your system says permission denied, run `python3 track-record --help` (on Windows, `py track-record --help`). `python3 track-record` from this folder is also the supported way to run it on a stock Python 3.9, where installing it with pip offline does not work (see [For developers](#for-developers)).

That is the whole install. Nothing is copied anywhere else, and there is no environment to switch on in each new terminal: run `./track-record` from this folder each time, or give its full path. The examples in this README write `track-record`; read that as `./track-record` from this folder.

What was tried: these steps were run in a Linux shell with Python 3.13, without pdftotext and without a browser, from the folder alone. They were not tried on macOS or Windows, and not inside a desktop AI app.

### For developers

The older install still works and puts a `track-record` command on your `PATH` inside a virtual environment:

    python3 -m venv .venv
    .venv/bin/python -m pip install .
    . .venv/bin/activate

Installing from source needs setuptools 70.1 or later, which provides the `bdist_wheel` step that pip builds with. With no network, `python -m pip install --no-build-isolation .` works only in an environment that already has it. A stock Python 3.9 virtual environment does not: whichever 3.9 release made it, the pip it comes with varies, but its setuptools is older than 70.1 and it has no `wheel` package, so nothing there provides `bdist_wheel` and the offline install fails. On a stock Python 3.9 with no network, run `python3 track-record` from this folder instead, as in [Install](#install); it needs nothing but Python. `pdftotext` (from Poppler) is optional: with it, every PDF check reads any PDF; without it, the checks read only the PDFs this project writes. With git, `git clone https://github.com/jose-m-hernandez/career-track-record.git` gets the same files as the zip.

## First run

The repository ships invented files to try the tools on. You do not need git to get them: [Install](#install) says how to download them as one zip file. From the top folder of the unzipped folder or of your clone:

    cd tests/fixtures/barred
    track-record barred --list list-l1.txt --control "Example Corp" clean.txt two.txt nocontrol.txt

In a macOS or Linux shell, you can run the same check without installing `track-record`. Run this from `tests/fixtures/barred`:

    PYTHONPATH=../../../src python3 -m career_track_record barred --list list-l1.txt --control "Example Corp" clean.txt two.txt nocontrol.txt

You should see this:

    OK    clean.txt: 0 of 5 entries (control found; 1209 chars)
    FAIL  two.txt: 2 entries
    two.txt:13: entry #1 (2 x)
    two.txt:13: entry #2 (1 x)
    DEAD  nocontrol.txt: control not found

`clean.txt` passes. `two.txt` uses two of the five entries on the list, so it fails. `nocontrol.txt` lacks the control phrase, so the check says DEAD and does not vouch for it: a file read as blank or garbled cannot pass as clean. The run exits 2 because of that one DEAD file. The three demo files are `clean.txt`, `two.txt` and `nocontrol.txt`. The run also reads the list `list-l1.txt`. The remaining files in `tests/fixtures/barred` are for the repository's own tests. If `track-record` is not found, see Install.

Then point it at your own files: `track-record barred --list your-list.txt --control "Your Name" your-file.md`. The list format, with its comments and whole-word flag, is in [the barred guide](docs/guides/barred.md). `barred` needs each file to hold at least 500 characters; a shorter file is DEAD. `--min-chars N` sets another minimum. The other tools are under [The tools](#the-tools).

New to the reader tests or the keyword scan? Try [Your first A/B test](docs/guides/ab.md#your-first-ab-test) and the [keywords worked example](docs/guides/keywords.md#a-worked-example), which come with invented files under `examples/`.

To set up your record folder without being asked questions, run `track-record setup --folder PATH`, with PATH replaced by the folder you keep your files in. In a terminal, `track-record setup` alone asks you for it.

## Exit codes

Every tool exits 0, 1 or 2; what each means per tool:

- `track-record barred`: Exit 0 means every file is OK, 1 means a match, and 2 means the check couldn't vouch for a file, or couldn't run.
- `track-record keywords`: Exit status for every mode: 0 means the run worked, whether or not it found gaps; 2 means it cannot run. In this version no mode exits 1. Spec: [docs/specs/keyword-scan.md](docs/specs/keyword-scan.md).
- `track-record tone`: Exit 0 means no errors (warnings allowed), 1 means at least one error, and 2 means the check couldn't run.
- `track-record ab`: Exit 0 means `freeze` wrote the freeze file, or `run` or `score` completed and scored its replies, whatever the verdicts, or `run` only printed the commands because `--live` was absent. Exit 1 means it finished but a read failed, or the spend ceiling cut it short. Exit 2 means the command was refused or the run stopped early. For `check`, exit 0 means no findings, 1 means a finding, and 2 means the check was refused or a live reader was left unprobed.
- `track-record claims`: Exit 0 means every file is OK. Exit 1 means a sentence is not approved, with `--stale-check` an approved entry no file uses, with `--check-sources` an approved quote not found, with `--require-local-sources` an approved quote it could not check or an approved entry with no source, or with `--require-approval-record` an approved sentence with no approval row or with its approval withdrawn. Exit 2 means a file is DEAD, with `--check-sources` an approved entry's source cannot be read, or the gate couldn't run.
- `track-record record`: Exit 0 means every check is OK (or, with `--report-only`, none is DEAD), 1 means a check found a problem, and 2 means a check is DEAD or the check couldn't run.
- `track-record drafts`: Exit 0 means every rule holds, 1 means a fault that `check` reports or `extract` refuses, and 2 means a DEAD check or that the command could not run.
- `track-record panel`: The exit codes for `freeze`, `run` and `score` are those of `ab`. For `check`, exit 0 means no findings, 1 means a finding, and 2 means the check was refused or a live reader was left unprobed.
- `track-record try`: exit 0 means the preview or scored run completed, 1 means a scored run had failed or cut reads or a record-folder write was refused, and 2 means the command was refused or stopped.
- `track-record packet`: exit 0 means the run was scored, whatever the verdicts, or was a live preview; 1 means a read failed, the run was cut, no read was valid or the series write failed; 2 means it was refused or stopped early.
- `track-record wrapped-compounds`: Exit 0 means no split hyphenated word needs a fix, 1 means at least one finding, and 2 means a file is DEAD or the command could not run. 2 is not a pass.
- `track-record parse`: Exit 0 means every file is OK, 1 means at least one finding and no file is DEAD, and 2 means a file is DEAD or the command could not run. 2 is not a pass.
- `track-record absence`: Exit 0 means CLEAN, 1 means a term was found, and 2 means the search is DEAD or the command could not run. 2 is not a pass. A list entry that occurs inside one of the verdict words (`CLEAN`, `FOUND`, `DEAD`, `control found`) is refused unless it has the `word` flag and does not match there as a whole word.
- `track-record ready`: Exit 0 means ready, 1 means not ready, and 2 means it cannot judge. 2 is not a pass. Ready means each required check has a recorded result or a stated skip, not that a check was done well.
- `track-record gather inventory`: Exit 0 means the list is complete, 1 means it is written but a file or folder is unreadable or not downloaded, and 2 means no list was written.
- `track-record gather mine`: Exit 0 means every listed file to be searched was, 1 means some were not, and 2 means DEAD or the command could not run. 2 is not a pass, and never means "none found".
- `track-record gather evidence`: Exit 0 means no finding, 1 means a finding, and 2 means DEAD or the command could not run. 2 is not a pass. A clean run says the tables hold together, not that a fact is true.
- `track-record page-budget`: Exit 0 means within the limits you gave, 1 means over a limit, and 2 means a file is DEAD or the command could not run. 2 is not a pass. It reads one column, and can still count wrong for some second columns, for a two-line bullet set with wide spacing, for a bullet whose last line sits at the right edge, and for a heading that reads like a wrapped line; the [known limits](docs/guides/page-budget.md#known-limits) say which.
- `track-record change-page`: Exit 0 means the page is written and every sentence in the draft is approved, 1 means the page is written and the claims check found a problem, and 2 means no page is written. 2 is not a pass.
- `track-record build` exits 0 when the PDF was written and the checks that ran passed, 1 for findings, and 2 when the build or a check could not run. If the browser cannot print, it saves HTML beside the requested PDF. See the [build guide](docs/guides/build.md).
- `track-record keyword-count`: Exit 0 means the proof is met, 1 means findings, and 2 means it cannot run.
- `track-record polish lock`: Exit 0 means the lock was written and 2 means anything else.
- `track-record polish compare`: Exit 0 means every check ran clean, 1 means a finding or a keyword recount that was not run, and 2 means it cannot run.
- `track-record note`: Exit 0 means the row was added, 1 means it was refused (a rule, or a damaged trail), and 2 means the command couldn't run.
- `track-record trail`: Exit 0 means done, 1 means it was refused (a rule, or a damaged trail), and 2 means the command couldn't run.
- `track-record report`: Exit 0 means the page was written, 1 means no page is written: the trail has no rows, is damaged or can't be read, or the record folder refuses the write, and 2 means the command couldn't run.
- `track-record answers check`: Exit 0 means no row was refused, 1 means a row was refused, and 2 means the command couldn't run.
- `track-record save-posting`: Exit 0 means the sidecar was written (or help was printed), and 2 means the command couldn't run and wrote nothing.
## Why you can trust a result

- **A check that finds nothing shows it was looking.** Every barred-wording run names a control phrase that must be in each file. A file too short or lacking it is DEAD, never OK. The reader tools are different: their readers can't be checked the same way. Reader A/B runs an A/A control in every run, which shows how often a reader picks a side when the drafts are the same. It doesn't show that a reader noticed your change.

How `track-record barred` reaches OK, FAIL or DEAD, and the exit code for each. The claim gate follows the same control and DEAD rules but has no minimum length, so this picture is `barred`'s alone. The picture shows the usual route only; a bad option such as an invalid `--min-chars`, a configuration file that cannot be read, or an error inside the check itself also ends in a message on standard error and exit 2, without a verdict.

```mermaid
flowchart TD
  start["track-record barred: a list, a control, your files"] --> pre{"A file named, a usable control, a usable list?"}
  pre -- no --> cannot["cannot run: one line on standard error, exit 2"]
  pre -- yes --> read{"Can the file be read?"}
  read -- no --> dead["DEAD: the check does not vouch for the file"]
  read -- yes --> len{"At least the minimum length? 500 characters unless you set it"}
  len -- no --> dead
  len -- yes --> ctl{"Is any control string found in it?"}
  ctl -- no --> dead
  ctl -- yes --> hit{"Does any list entry match the text or the file name?"}
  hit -- yes --> fail["FAIL: findings name an entry by number only"]
  hit -- no --> ok["OK: control found"]
  dead --> x2["Any file DEAD: exit 2"]
  fail --> x1["A FAIL and no DEAD: exit 1"]
  ok --> x0["Every file OK: exit 0"]
```

The same picture in plain text, for a viewer that does not draw it:

```text
track-record barred: a list, a control, your files
  no file named, no usable control or no usable list --> cannot run: one line on standard error, exit 2
  each file, in this order:
    cannot be read                                   --> DEAD: the check does not vouch for the file
    shorter than the minimum (500 unless you set it) --> DEAD
    no control string found in it                    --> DEAD
    a list entry matches its text or its file name   --> FAIL: findings name an entry by number only
    none of these                                    --> OK: control found
  any file DEAD        --> exit 2
  a FAIL and no DEAD   --> exit 1
  every file OK        --> exit 0
```

- **No network library in the package.** No tool under `src/` imports a network or mail library, and a [test](tests/test_no_network.py), which scans `src/` only, fails if one does. The example reader under `examples/` is outside the package and outside that test.
- **The rules are fixed before the answer.** A Reader A/B or reader panel plan is frozen by hash before the first read, and a run refuses anything that has changed since.

The tools start only three kinds of outside program: `pdftotext`, to read a PDF; `git`, which `track-record setup` and the check that runs before a command writes into your record folder use to ask whether git tracks or ignores that folder; and, in `track-record ab`, `track-record panel`, `track-record packet` and `track-record try`, a reader command. That command runs only when you add `--live`, and the built-in `fake` reader only tests a plan. The shipped example reader has a tool-free API mode for `try` and separate `codex` and `claude` CLI modes. All three model modes reach the network and use your own API or plan. A reader command can do whatever its program does, including reaching the network, so choose it with care. Apart from that command, the tools can't submit an application, publish a post or send a message for you. None of this covers what your AI agent does on its own or what you share with your AI provider.

Notice for 0.10.2 through 0.10.4: If you use the example reader from 0.10.2 through 0.10.4 with the `claude` option and your Claude Code has claude.ai connectors, don't run it on text you don't trust; upgrade to 0.10.5, or don't use that option. If you already ran it on untrusted text with connectors on, review your connectors' recent activity.

## Links

- [docs/specs/](docs/specs/)
- [METHOD.md](METHOD.md)
- [docs/record-model.md](docs/record-model.md)
- [CHANGELOG.md](CHANGELOG.md)
- [CONTRIBUTING.md](CONTRIBUTING.md)
- [SECURITY.md](SECURITY.md)
- [LICENSE](LICENSE) and [LICENSE-COMMERCIAL.md](LICENSE-COMMERCIAL.md)

## Coming

Later: more default rules for the voice and tone check.

## Maintainer

Maintainer: José Miguel Hernandez (@jose-m-hernandez) · https://jose.io

Designed and directed by José Miguel Hernandez, built with AI coding agents. Where it was recorded, [docs/provenance.md](docs/provenance.md) names the harness and model that wrote each file.

## Licence

Copyright (c) 2026 José Miguel Hernandez.

GNU Affero General Public License v3.0 or later; see [LICENSE](LICENSE).
A commercial licence is also available from the copyright holder.

## Development

Run the tests from the repository root:

    python3 -m unittest discover -s tests -t . -v

The barred-strings scan, `ci/barred_strings.py` (a maintainer check on this repository's history, not the `barred` tool), is not run by CI, and CI never holds its private list, because a branch's own script could print it. The owner scans each open pull request from their own machine. It checks committed history, not uncommitted edits. To run it locally, keep a list file outside the repository and run:

    BARRED_STRINGS_PATH=/path/to/list python3 ci/barred_strings.py

`barred`, `absence` (when its declaration names no list) and `ready` also read `BARRED_STRINGS_PATH`, so setting it for this scan also changes the list those commands use when you don't name one.

The first entry in the list must be a canary: `barred-strings-canary-` followed by at least 8 letters or digits. The scan prints each hit's entry number and where it was found. It never prints the matched text. Exit 0 means clean, 1 a hit, 2 the scan could not run.

An intentional use of a barred entry in one file's contents or one commit (a commit that quotes a barred string on purpose, say) can be approved privately by the maintainer; the scan then accepts that entry there and still fails everywhere else. A file name or branch name is never approved.
