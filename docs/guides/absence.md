# `track-record absence`

Some claims are claims of absence: a term appears nowhere in a set of files. A search that finds nothing proves that only if it could see the place where the term would be, read every file it was given, and says which files it left out. `absence` runs that search and shows the evidence for each of those three.

It uses the list file that `barred` uses: one term per line, with an optional `word` flag after a tab, read exactly as `barred` reads it. It also matches a term split by a control character, as `barred` does ([barred](barred.md)), and takes no control phrase from such a reading. Output names a term by its entry number only. It never prints a term, a matched text or the control phrase.

You give it one declaration file. The declaration names everything the run depends on, so the same file can be run again and cited. The output starts with the declaration's sha256.

## A worked example

The files are made up. Make a folder with these four.

`terms.txt`, the list (the tab before `word` is a real tab):

    orbit-lantern
    velvet compass
    quill	word
    lanternfish

`notes/vendors.txt` holds `Approved vendors: Example Corp and Sample Ltd.`, `notes/plan.txt` holds `The team sharpened its quills before the review.`, and `summary.txt` holds `A quarterly summary of invented work.`

`absence.txt`, the declaration:

    # an invented declaration
    label: no-vendor-terms
    list: terms.txt
    search:
      notes
      summary.txt
    place: notes/vendors.txt
    control: approved vendors

`label` names the run. `search` lists the files and folders to search; a folder is searched in full, hidden files included, and a file's name is searched too. `place` is a file or folder inside the search where the fact would live, and `control` is a phrase that must be found there: it proves the search could see that place. Paths are relative to the declaration's folder.

    track-record absence absence.txt
    declaration sha256 d0fd170273c50a854e05eac8261ba2fd2a66c506dddbd7121a323648fcdb373a
    files: found 3, read 3, excluded 0, unreadable 0, links not followed 0
    CLEAN  no-vendor-terms: 0 hits in 3 files, 0 links not followed, control found

`quills` is not a hit, because entry 3 carries the `word` flag.

## Exclusions

Add `exclusions:` to the declaration, with one `path | reason` item per line, to leave a path out. The reason is required and is never printed. An excluded path is still read, and the output says how many hits it held, as a number:

    excluded notes/archive: 2 hits in 1 files, 0 not read

So an exclusion shows how much it hid. A file inside an exclusion that cannot be read is counted as not read and does not stop the run.

## The result

- `CLEAN` means no hit outside the exclusions. Exit 0.
- `FOUND` means a term appears. Each path that holds one is listed by its name and the entry numbers. A path whose own name matches an entry is listed as `file #<n>`, by its place in the search order, never by its name. Exit 1.
- `DEAD` means the search could not see, and proves nothing: no file was found, the place is outside the search or inside an exclusion, a file could not be read, or the control was not found at the place. A DEAD run reports no hits. Exit 2, which is not a pass.

A run that cannot go ahead, for example a declaration with a problem or counts that do not reconcile, writes nothing to standard output and says why on standard error. Exit 2.

## Choosing the place and the entries

`absence` can only confirm what you ask it to look for. A search for nothing can undercount in five silent ways, and most are ones the searcher chose in advance. Run through them when you write `place`, `search` and the list:

1. **A search tool that skips ignored folders.** Configuration files are often ignored. Name the folder, or turn the skipping off, and say which you did.
2. **A correct search piped through a command that cuts its output short.** Read the whole result, or count it before it is cut.
3. **Only names searched, never contents.** `absence` searches a file's name too, but read what a hit or a miss was matched against.
4. **A few named files instead of the whole tree.** A search of three files supports a claim about three files.
5. **One syntax matched and the others not.** A value can be assigned with `=`, with `:` or inside a longer line. Write an entry for each form.

A negative finding needs more care than a positive one. Before you write it down, vary the depth, the path and the pattern ([claims](claims.md), "Beyond the gate"), and keep a **ruled-out list** beside the declaration: things that matched and do not count, such as a vendored library, a sample key in a guide, a variable that holds a key and not a key. The next pass then sorts instead of investigating again. This is a way of working to test; no command keeps the list.

Invented example. A records clerk searches an archive for the word "password" and finds nothing. The tool skipped an ignored `config` folder, and the clerk's entry matched only `password=`, not `password:`. After naming the folder and adding the second form, three hits remain. Two are sample text in a guide and go on the ruled-out list. One is not, and it goes to the person.

## "Not audited", never "clean"

A claim that no credentials or private records were found is an absence claim in disguise, and the one with the highest stakes: it gets repeated, and people use it to decide what is safe to share. If nobody searched the tree on purpose for them, write `not audited`. Write one line for each tree:

    audited: <how it was searched, with its control>
    not audited

The credential check in [gather](gather.md) reads file names only, so it is not an audit of what files hold. A thing found while searching for something else, such as a tax form saved in the wrong folder or a list of named people, is listed and handed to whoever files it. It is not moved or opened further. Ask before opening any folder that may hold a former employer's material, as step 1.1 of [walk the method](../../skills/walk-the-method/SKILL.md) says.

## "It ran automatically" and "nothing did"

A claim that something ran on a schedule, or that nothing did, needs an inventory of the places a schedule can live. List the automation of every repository (workflow files and any other scheduler) and name the repositories covered. A search of three repositories supports a claim about those three and no more. Write the claim, the list covered and the control that showed the search could see a known schedule.

Invented example. "The nightly filing report ran by itself" is written with the three repositories searched and the workflow file that holds the schedule. A fourth repository, where a different scheduler might sit, is named as not covered.

## Known limits

- It cannot see words inside a file that is not text, such as an image or an archive. Such a file counts as read, and its name is still searched.
- Symbolic links are counted and not followed. The output says how many.
- An entry that occurs inside one of the verdict words (`CLEAN`, `FOUND`, `DEAD`, `control found`) is refused: the run cannot go ahead. For example, `lean` occurs inside `CLEAN`. Give such an entry the `word` flag, and it is refused only when it matches there as a whole word, as `found` does. The message gives the entry number only: `cannot run: entry #<N> matches one of the verdict words`.

Spec: [docs/specs/absence.md](../specs/absence.md).
