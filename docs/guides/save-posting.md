# `track-record save-posting`

You saved a job posting as a `.txt` file. `save-posting` writes the file beside it that `keywords` needs, so you don't hash the posting by hand. The spec is [save-posting.md](../specs/save-posting.md).

    track-record save-posting postings/care-manager.txt
    track-record save-posting postings/support-lead.txt --url "https://example.com/jobs/support-lead?utm_source=newsletter" --fetched-at 2026-12-19T09:30:00Z

It writes `postings/care-manager.txt.meta.json`, which holds `format`, `source_url`, `bytes` and `sha256`; `keywords demand --postings postings --terms terms.tsv` can then read it. That command also needs `terms.tsv`, a term table you write first, with at least one row whose `note` column (the third) is `must-find`; `save-posting` does not make it, and [keywords](keywords.md#a-worked-example) shows its columns. Without `--url` the source is recorded as `pasted`. With `--url` the sidecar also holds `fetched_at`: the time you give, or the time of the write when you give none. Give `--fetched-at` with the time you saved the posting; without it the sidecar records when `save-posting` ran. Neither is when the employer published it. `keywords` ignores `fetched_at`.

## What it never does

- It makes no network call. You save the posting yourself; `--url` says where it came from.
- It never changes the posting, and never replaces a sidecar that is already there. If you edit a posting on purpose, remove the old sidecar first, then run `save-posting` again. `keywords` refuses a posting that no longer matches its sidecar.
- It writes only `FILE.meta.json`, in the folder `FILE` is in, whole or not at all. It never prints a success line. A stopped run can leave one file whose name begins `.save-posting-` and ends `.tmp`; `keywords` never reads it, and you can delete it.

## The address

By default only the scheme and the host of `--url` are stored, and the port when it is not 443: `https://example.com/jobs/support-lead?utm_source=newsletter` is stored as `https://example.com`. The scheme and the host are stored in lower case. A host that is not ASCII is stored in its ASCII (punycode) form, and standard error shows the stored host beside the host you typed.

The path, the query string and the fragment are dropped, and standard error says so by count only, never by name or value: `dropped path`, `dropped query: 2 parameters`, `dropped fragment`. Only two names are ever printed, from a closed list: `utm_*` and `ref`. A magic link is a query string, so dropping the whole query is what keeps a login out of the file.

`--keep-path` stores the path of the address, and a path can name a person. The command prints one warning, "This address path may name a person." Everything from a `;` to the end of each path segment is dropped (`/jobs;jsessionid=...` is stored as `/jobs`), and standard error gives only the count: `dropped path parameters: 1`.

The refusals on a kept path look for tokens and do not detect names. A path that holds an `@`, a segment shaped like a UUID, or a long hexadecimal or base64 segment is refused. A path like `/people/alex-rivera` passes them and can still name a person, so open the `.meta.json` file and read the stored address before you share it.

A kept path segment of 20 or more characters made only of letters, digits, `+`, `=`, `-` and `_`, with at least one letter and one digit, such as a slug with a year, is refused; the refusal names the rule and never prints the segment, so drop that segment or keep the host only. There is no flag to override it. A segment with a dot in it, such as `senior-care-manager-2026.html`, is not refused by this rule.

`--keep-query` (it needs `--keep-path`) keeps the query string and the fragment as you typed them, and prints one warning: "This address may carry a login or an identifier."

Sharing the sidecar file shares the address.

## What it refuses

It exits `2` with one line on standard error and writes nothing when:

- `FILE` is missing, is not a regular file (a symbolic link is not), does not end in `.txt`, is larger than 1,048,576 bytes, is not valid UTF-8, holds only whitespace, or already begins with `source_url:` (a headed posting needs no sidecar).
- Anything, a folder or a symbolic link included, is already at `FILE.meta.json`.
- `--url` does not use `https`, is longer than 2048 characters, has a name or password before the host (it is refused, never cleaned), has a backslash, a host in brackets, an encoded character in the host or a host that is not valid, a port that is not valid (a port with a leading zero included), or holds a character Unicode classes as a control, format, private-use, unassigned or space character (category C or Z), which covers zero-width spaces and direction overrides. Some characters that show nothing, such as U+3164, are not in those classes and are accepted.
- `--keep-path`, `--keep-query` or `--fetched-at` is given without `--url`, `--keep-query` is given without `--keep-path`, or `--fetched-at` is not a real `YYYY-MM-DDTHH:MM:SSZ` time in UTC.
- The folder cannot hold a hard link. The command does not fall back to a rename, because a rename could replace a file placed there a moment before.

The refusal line never repeats the address you typed.
