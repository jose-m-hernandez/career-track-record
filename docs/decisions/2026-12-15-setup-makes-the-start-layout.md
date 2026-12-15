# Setup makes the start layout

Date: 2026-12-15

> **The rule.** `setup` lays out a new record folder exactly as `start` does,
> through the same code: `layout.txt`, `README.md`, `sources/`, `record/` with
> its tables, and `applications/`. A folder holding only the folders `setup`
> made before gains the layout. A record folder from an earlier version is
> recorded and left as it is, and `upgrade` is named.

Two commands that make the record folder must make the same one, or a person
who ran `setup` first meets a folder `start` and the guides do not describe.
Nothing in an earlier folder moves without the person's yes, which is what
`upgrade` asks for.
