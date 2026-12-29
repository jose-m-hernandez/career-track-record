# How much of this repository's history carries my commit identity?

Use `track-record authorship` on one or more local Git repositories. To find
the addresses recorded at HEAD, run `track-record authorship --list-identities example-app`.
Only this listing prints addresses. Keep it private.

For example, to count the work recorded under one invented address, run

```sh
track-record authorship --email dana@example.com example-app
```

Repeat `--email` for each address you used. The command matches whole author
addresses, ignoring case. It never guesses from a name or your Git settings.
All three views use the original addresses and ignore `.mailmap`. Each repository
gets a separate result, numbered in argument order. Only commits reachable
from HEAD count. Uncommitted edits stay out.

## Several repositories

An address does not have to appear in every repository you name. A repository
with no commit for one of them says which, by the position of its `--email`
option, and counts the others:

```text
No commit here for --email number 2.
```

A repository with none of them, when each address is in another repository of
the same run, shows this in place of its counts, and no share:

```text
No commit here for any --email address, so no share is counted.
```

## Read the three views

- **Commits** counts all commits and shows your share of non-merge commits.
  For example, of 130 commits, 118 might be non-merges and 72 of those yours
  (61%). The separate count including merges can be higher. Rank, first and
  last author dates and yearly counts use non-merges. Your addresses count as
  one identity. Another person's two addresses count as two. Ties share a rank.
- **Lines** counts additions and deletions in non-merge commits, reports the
  difference and gives your share of all additions. A replacement counts as
  a deletion and an addition. A file moved or renamed with at least half its
  content kept counts only the lines that changed, so a pure move adds and
  deletes nothing. A file moved and more than half rewritten counts as deleted
  and added.
- **Surviving** counts the lines Git still attributes to you at HEAD, with a
  repository total and your counts for code, docs and data. Git blame ignores
  whitespace and follows a renamed file, so its untouched lines stay with
  whoever wrote them. It credits lines moved within or between files to the
  mover. A file moved and then more than half rewritten credits its kept lines
  to the person who moved it. It does not search for copied blocks.

Both line views leave out lockfiles, vendored and built folders, snapshots,
minified files, images, archives, other binaries and bulk data files. The
command uses common names and extensions such as `vendor/`, `dist/`, `.min.js`
and `.csv`, plus Git's binary check. Unusual names can fool it. For surviving
lines it counts regular files, treating documentation formats and files in
`docs/` as docs, structured files such as JSON and YAML and remaining files
in `data/` as data, and the rest as code.

## Limits

An author address cannot tell you who typed the work. AI-assisted and pasted
work carries the author's address. Lines measure neither effort nor value.
Squash merges and co-author trailers can hide or move credit. Rewritten or
imported history shows the rewrite or import, not the original work.

## Exit codes

- **0** means a result or identity listing.
- **2** means bad usage, a failed read or **DEAD**. A run is DEAD when an
  address matches no commit in any repository named. It prints no count, and
  its last line names each such address by its position.
  A bare repository is refused (exit 2), because the command reads the repository with
  `safe.bareRepository=explicit`; clone it with a working tree to count it.
  Check `--list-identities` before interpreting any counts. It prints every author
  address in the history, other people's too, and the output stays in your terminal
  and any transcript. Shallow and
  partial clones are refused because missing history can change the result.
  The command reads local objects only and never downloads missing history.

## Reading the history against a claim

**To test.** These are about a claim that rests on who made a change. No command checks them.

- **Where a claim and the history disagree, name the other author and the commit.** Say whose change it was and which commit shows it, so the disagreement can be read, not argued.
- **Check whether a title belonged to a colleague.** A title that a claim gives you may have been a colleague's.
- **A header in a built file shows who wrote it, not who shipped it.** The person who shipped it may be someone else.
- **A launch post proves the product, not who built it.** Keep "shipped" for a merged change you can point at ([grades](grades.md#shipped-means-merged)).
- **A screenshot does not prove use, and money spent is not revenue.** Each needs its own source before a line says it.
- **Cite the merged change, not a draft branch.** A branch that was never merged is not the work the line describes.
