# career-track-record

Your career record: yours to own, and to present as well as you can.

An AI app can write you a good résumé quickly. It can also add things you never did. career-track-record works alongside your AI app to turn your old résumé and a job posting into a résumé and cover letter for that job, and it stops lines you haven't approved, with a few [exceptions](#what-it-cant-do).

![In an invented example, you wrote 'Trained 4 new hires' and the AI draft adds 'Led a team of 12', which you never approved, so you approve it or cut it.](docs/lead-visual.svg)

It is free and open source, it runs on your own computer, and everything it saves is a plain file you keep. Want to look before you download? See [one invented résumé, checked and corrected](docs/showcase.md).

## How it works

![Your AI drafts, you approve sentence by sentence, and you send, because the tool never sends for you.](docs/you-decide-visual.svg)

1. **Your AI app reads** your old résumé and the job posting, and drafts lines that fit the job.
2. **You decide on each line.** Say yes, say no, or say what really happened.
3. **You get two PDFs,** a résumé and a cover letter, once every line it checks has your yes.
4. **You send them.** Nothing is ever sent, posted or submitted for you.

When the posting asks for something your résumé doesn't show, your app asks you about it. If you haven't done it, it stays open and gets no line.

![An invented example maps four posting requirements to your record and then to résumé bullets: two come from old résumés, one from your own account after you refuse a line the AI overstated, and one has nothing behind it and gets no bullet.](docs/mapping-visual.svg)

## Get started

You need Python 3.9 or later, and an AI app that can open a folder on your computer and run commands in it.

1. **Download it.** Open the [latest release](https://github.com/jose-m-hernandez/career-track-record/releases/latest), click **Source code (zip)**, and unzip it.
2. **Add your two files.** Put your old résumé in the unzipped folder, the one with `README.md` in it (a Word or text file works best). Copy the job posting into a text file there, named `posting.txt`.
3. **Open the folder in your AI app and paste this,** with your own file names:

        Follow skills/walk-the-method/SKILL.md in this folder.
        Start with my old résumé my-old-resume.docx and the job posting posting.txt.
        Ask me to approve each line, and make the résumé and cover letter.

If your app asks for permission to rename or delete files in this folder, allow it: the tool cannot save without that. Your app copies your old résumé into a first version you can edit, shows you which of the posting's words it already uses, and starts asking you questions. You can stop at any point and pick it up later.

Everything is saved in a folder named `my-record`, inside the folder you unzipped, unless you choose another place. The files to send go in `my-record/applications`, in that job's own folder, under `final`. If you download a newer version later, it goes on using the same `my-record`, so keep the folder it is in.

If you don't have Python, or a step fails, the [install page](docs/install.md) helps.

### If you'd rather type the commands

    ./track-record start --resume my-old-resume.docx --posting posting.txt --company "Company Name" --role "Job Title"
    ./track-record status
    ./track-record status 2026-12-23-company-name-job-title

Guides and messages write `track-record`; from this folder, type `./track-record` (on Windows, `track-record.cmd`).

`start` copies your résumé into a first version you can edit, and saves the posting beside it. `status` alone lists your applications. With an application's name after it, `status` shows what is done and what is left for that one. If a file name has spaces, put quotes around it. On Windows, type `track-record.cmd` in place of `./track-record`.

The [start guide](docs/guides/start.md) goes through each command, down to `finish`, which makes the files to send. With no letter to send, `./track-record finish APPLICATION --no-letter` makes the résumé files only. Either way, `finish` names any line it checks that is not yet approved, and stops ([approve guide](docs/guides/approve.md)). The commands keep and check your words. They don't write any: the letter and any new lines come from you, or from you and an AI app.

Check negative amounts against the source. Import can lose a minus with formatting inside a figure or a multi-word currency name. The quote check can miss one on an apostrophe-grouped amount. Avoid editing files during `finish`, which can miss changes made after its last check.

## See it catch a line

The download comes with an invented person, Pat. Pat approved "Helped move the society's survey maps", and a draft says "Led". This checks the draft and changes nothing:

    ./track-record claims --list examples/showcase/pat-example/record/claims-list.txt --control map examples/showcase/pat-example/claim-check/v1-lines.txt

The answer starts like this:

    FAIL  examples/showcase/pat-example/claim-check/v1-lines.txt: 1 of 3 sentences not approved
    examples/showcase/pat-example/claim-check/v1-lines.txt:3: unlisted: Led the move of the society's survey maps into flat storage.
        closest approved sentence, entry #5 (3 of 12 words differ): Helped move the society's survey maps into flat storage.

## What leaves your computer

- **career-track-record sends nothing,** and the project receives nothing.
- **Your AI app sends what it reads** to the company that runs its model, as it always does. Leave out files that hold other people's details or a former employer's documents.
- **Test readers are optional.** You can have an AI read your draft as a recruiter would. That sends the draft out, and it only happens when you ask for it. You can send without one; `track-record ready` asks you to write down why you skipped it.

[More on privacy, and on why you can trust a result](docs/trust.md)

## What it can't do

- It can't tell whether a line is true. Only you can.
- It doesn't ask for your yes on lines that hold only your contact details, or on your name and section headings unless they hold "I", "we" or a number that cannot be read as a year ("2000+" can). In a letter it doesn't read the date, the greeting or the sign-off. Read those yourself, above all a job title or credential typed as a heading.
- It can't predict what an employer will think. A test reader's opinion is only that.
- It hasn't been tried everywhere. These steps have been run on Linux, and not yet on a Mac, on Windows or inside a desktop AI app. If one fails for you, [please say so](SUPPORT.md).

## Where to go next

| You want to | Read |
| --- | --- |
| Follow the whole path for one job | [From a résumé and a posting to two PDFs](docs/guides/start.md) |
| Write stronger lines | [Writing a line](docs/guides/writing.md) |
| Check a draft before it goes out | [Review before you send](docs/review.md) |
| Find one command | [The commands](docs/commands.md) |
| Understand the thinking behind it | [The method](METHOD.md) |
| See everything there is | [All the documentation](docs/README.md) |

## Who makes it

Designed and directed by José Miguel Hernandez ([@jose-m-hernandez](https://github.com/jose-m-hernandez), https://jose.io), built with AI coding agents. Where it was recorded, [docs/provenance.md](docs/provenance.md) names the harness and model that wrote each file.

Copyright (c) 2026 José Miguel Hernandez. GNU Affero General Public License v3.0 or later; see [LICENSE](LICENSE). A [commercial licence](LICENSE-COMMERCIAL.md) is also available from the copyright holder.
