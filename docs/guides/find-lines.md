# `track-record find-lines`

Find the lines you have already approved that hold a word, and see which saved versions used each one. It lists. It does not rank, suggest or reword, and it changes no file.

It searches one record folder: the one `--folder` names, else the one `setup` or `start` saved ([setup](setup.md)), else `my-record` ([where your files live](start.md#where-your-files-live)). A saved folder that cannot be found, or a settings file that cannot be read, counts as nothing saved, so `my-record` is searched instead. When the folder searched is not there, or holds no claims list, the search stops with `cannot run:`.

    track-record find-lines --word "load*"

With an invented record holding three approved lines and one saved résumé, it prints:

    2 of 3 approved lines hold: load*

    #2  Wrote the depot's loading guide.
        2026-02-02-invented-freight-shift-lead: resume v1
    #3  Trained new starters on the loading bay.
        not used in a saved version

`#2` is the line's number in your claims list, the one `approve --withdraw` takes.

- `--word` takes a word or a phrase. Give it more than once to list lines that hold any one of them. A word matches whole: `import` does not find `importer`. A `*` at the end means "starts with". Put such a word in quotation marks, or your shell may read the `*` itself.
- `--not-in APPLICATION` leaves out the lines that the application's latest résumé version already uses.
- `--folder FOLDER` names the record folder. Without it, your saved record folder is used, as above.

The exit status is `0` when the search ran, whether or not a line matched. It is `1` when a versions file or a version could not be read; the output names each one, and "used in" may be incomplete. It is `2` when the search cannot run.

**Treat the output as private,** like the record itself. It holds your approved sentences and the names of your application folders, which can name employers.

## What it does not see

- It finds the words you type, not their meaning. `--word billing` does not find a line that says "invoices".
- Only versions saved in the record folder are read. A résumé built elsewhere is not counted, and a saved version is not proof that you sent it.
- Your name, plain section headings, contact details and a letter's greeting and sign-off are not read by the claim check. An approved line that appears only there shows as not used, and `--not-in` does not leave it out.
- A page line counts only when all of it passes the claim check. A line that also holds a sentence you have not approved counts for none of its sentences.
- An older version whose wording has since left your claims list is not shown.
