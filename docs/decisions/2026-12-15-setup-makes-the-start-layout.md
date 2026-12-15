# Setup makes the start layout

Date: 2026-12-15

> **The rule.** `setup` lays out a new record folder exactly as `start` does,
> through the same code: `layout.txt`, `README.md`, `sources/`, `record/` with
> its tables, and `applications/`. Only `claims-list.txt`, `approvals.tsv` or
> `terms.tsv` at the top of a folder without `layout.txt` mark a record folder
> from an earlier version; such a folder is recorded and left as it is,
> `upgrade` is named, and `setup` does not say `Setup done.`. Any other folder,
> whatever it holds (the folders `setup` made before, a `.DS_Store`, the
> person's own files), gains the layout beside what is there.

Two commands that make the record folder must make the same one, or a person
who ran `setup` first meets a folder `start` and the guides do not describe.
Nothing in an earlier folder moves without the person's yes, which is what
`upgrade` asks for.

A `.DS_Store` or a file of the person's own says nothing about an earlier
track-record, so it must not stop the layout or be met with a success line
when nothing was made.
