# Save posting: behaviour spec

Status: signed by the owner on 2026-12-22 (sha256 045821de954a781594c2e47613489be558e3d6b35e311c806b7eae3e918cf053, of the file as it then read; the status words changed after are not in it). An earlier signature of 2026-12-22 (sha256 2fba780fd13a9bc252701cb9fda8c4626f3ca521956d3a6f2bc4a271ed6a61f1, taken before this file's status words were changed to say signed) came before two sentences on cli.md's command list (section 2 and section 7, question 5) were changed; the later one has them. Written on 2026-12-19 from the ask in ticket DEV-20261218-24. It describes `save-posting`, which is built. Revision 4 applies four conditions of the security reader on items 4 to 6 of the product reader's rulings (2026-12-20); the privacy choice in section 5(b) was made on 2026-12-20: C (host only by default). Revision 5 applies the security reader's round 4 condition and two earlier notes, and the product reader's rulings on questions 8 to 10. Revision 6 applies the security reader's round 5 condition (host labels, a leading-zero port) and two notes (no rename fallback, the temporary name's shape). Revision 7 writes the reason lines as built, T90 to T112 as built, and the as-built rules for the order of checks, the tracking list order, the stored-host line, the case 14 decode order and the IDNA codec, for the readers to overrule; no security reader or reviewer has read revision 7.
Revision: 7. Signed.

`<cli>` is the command name until it is settled; this release names it `track-record`, as [cli.md](cli.md) does. All examples are invented. The two example addresses use `example.com`.

## 1. Purpose

Before `save-posting`, a person who pasted a job posting into a file, or who had the posting's public address, had no command that made the file readable by `<cli> keywords`: they hashed the file and wrote the sidecar by hand ([keyword-scan.md](keyword-scan.md) section 4.3 describes the sidecar; the keywords guide then said the tool had no command of its own that wrote the hash). `save-posting` writes that sidecar for them, once, from the file as it stands.

It does not read the web, rewrite the posting, or judge it. `keywords` stays as signed: it reads postings and refuses a file that no longer matches (keyword-scan.md section 8, case 3).

## 2. Command shape

```text
track-record save-posting FILE [--url ADDRESS [--keep-path [--keep-query]]] [--fetched-at TIME]
```

- `FILE` is one existing plain-text posting file the person has already saved, no larger than the cap in section 4, case 11. The tool never creates, edits or renames it.
- `--url ADDRESS` is the public address the person got the posting from. Without it the source is recorded as `pasted`.
- `--keep-path` keeps the address's path, which is dropped by default (section 5). It is rejected without `--url`.
- `--keep-query` keeps the address's query string and fragment, which are dropped by default (section 5). It is rejected without `--url`, and it is rejected without `--keep-path` (a query without its path means nothing).
- `--fetched-at TIME` is when the person saved the posting, as `YYYY-MM-DDTHH:MM:SSZ` in UTC. Without it, and with `--url`, the tool records the time from its own clock at the moment it writes (section 3). It is rejected without `--url`.
- `-h` and `--help` follow the help rule of cli.md section 4, and a failed write of help exits `2` as in keyword-scan.md section 8, case 10.

cli.md section 4 lists the commands and its help text; from cli.md revision 26 that list includes this command (section 7, question 5).

## 3. What it writes

Beside `FILE` it writes one file, `FILE.meta.json`: the file's own name with `.meta.json` added, as keyword-scan.md section 4.3 names it (`<posting>.txt.meta.json`). It is a JSON object with these fields, and the three below marked "read by keywords" are the ones `keywords` reads today:

| Field | Value | Read by keywords |
| --- | --- | --- |
| `format` | exactly `raw-posting-with-sidecar` | yes |
| `source_url` | the address as stored under section 5 (by default the scheme and host, and the port when it is not 443; the path only with `--keep-path`; the query and fragment only with `--keep-query`), or exactly `pasted` when no `--url` is given | yes |
| `bytes` | the number of bytes in `FILE` exactly as stored | yes |
| `sha256` | the SHA-256 of those bytes, as 64 lower-case hexadecimal digits | yes |
| `fetched_at` | when `--url` is given: the time in the form above; absent when it is not | no (proposed; section 7, question 4) |

`bytes` and `sha256` are computed over the file's bytes with no line-ending translation, so `wc -c` and `shasum -a 256` on the file reproduce them (keyword-scan.md section 4.3).

The tool never writes a `source_url` the person did not give. With no `--url` it writes `pasted`, never an address it guessed from the text. The file must be named so `keywords` reads it: the name ends in `.txt` (keyword-scan.md section 4.1, case-sensitive).

Before it writes anything it checks the posting the way `keywords` will: the file is valid UTF-8 and contains a character that is not whitespace. It writes the sidecar only after those checks pass, and writes it once: if anything is already at the path `FILE.meta.json` (a file, a folder or a link, even one that points nowhere) it refuses (section 4, case 3) and does not replace it. The write is two steps. The tool writes the content to a temporary name in the same folder (a name no other file holds, created exclusively, so it is never written through a link; its shape is below), then links the temporary name into place at `FILE.meta.json` and removes the temporary name. The link fails if anything is at the final path at that moment (a file, a folder or a link, even one that points nowhere), so a file or link placed after the first look is never written through or over; that refusal is case 3. The temporary name is `.save-posting-` followed by 16 random lowercase hexadecimal digits and `.tmp`; it begins with a dot and ends in neither `.txt` nor `.meta.json`, so `keywords` (keyword-scan.md section 4.1) never reads a leftover as a posting or as a sidecar. There is no fallback: if the folder does not support a hard link, the tool refuses with `cannot write output` (section 4, case 10), removes its temporary file and writes nothing, because a rename would replace whatever a person or process placed at `FILE.meta.json` since the first look, which is the case T80 exists to stop. A kill in the middle of the write leaves at most the temporary file, never a partial sidecar at the final name, so the next run is not blocked by it. The sidecar is whole or absent; a failed write removes its temporary file. A person who edits the posting on purpose removes the old sidecar first, so a changed hash is always a deliberate act.

The fetch time is the one given by `--fetched-at`, which is the time the person saved the posting; without it, it is the time the tool writes. Neither is a claim about when the employer published it.

## 4. Refusals and exit codes

`0` means the sidecar was written, or that help was asked for and printed. `2` means the command cannot run: nothing is written, one line goes to standard error and none to standard output, with no traceback. The same exit code and one-line shape as keyword-scan.md section 8 ("It exits 2 with one line on standard error"). The line is `cannot run: ` and the reason named in the case below. The line never holds the character, parameter name or path segment that caused the refusal.

The address checks run in this order, and the first one that refuses is the only line printed: case 7, case 8, case 6, case 5, case 12, case 13, then case 14 when the path is kept. Across the three groups of cases the order is, as built, for the reader to overrule: the flag rules of case 9 first (the flags without `--url`, then `--keep-query` without `--keep-path`, then the `--fetched-at` form and instant), then the address cases in the order above, then the file cases in this order: 1, 11, 3, 2, 4. The cases:

1. `FILE` is missing, is not a regular file, or its name does not end in `.txt`. Reason: `the file is missing, is not a regular file or does not end in .txt`. The name test is case-sensitive, so `care-manager.TXT` is refused. A symbolic link given as `FILE` is not a regular file and is refused. The line echoes no file name. If `FILE` is a regular `.txt` file that cannot be opened or read, the reason is `the file cannot be read`.
2. `FILE` is not valid UTF-8, or holds only whitespace. Reason: `the file is not valid UTF-8 or holds only whitespace`.
3. Anything is already at the path `FILE.meta.json`: a file, a folder or a symbolic link (also one that points nowhere). The same refusal comes from the write itself when it finds something there at the moment it creates the sidecar (section 3). Reason: `a sidecar is already there; remove it first to save again`. The line echoes no file name.
4. `FILE` itself begins with `source_url:` (it is a headed posting, keyword-scan.md section 4.2, and needs no sidecar). Reason: `the file begins with source_url: and needs no sidecar`.
5. **Userinfo.** `--url` has a name or password before the host (`https://name:secret@host/...`). It is found by parsing the authority: the text after `//` up to the first of `/`, `?` or `#` (or the end of the address). Any `@` in the authority refuses the address, as typed and after one percent-decoding, so `https://user@host/`, `https://@host/` (empty userinfo) and `https://example.com%40host.example/` are all refused. An `@` after the authority (in the path, query or fragment) is not userinfo here and follows section 5. The address is refused, not cleaned. Reason: `address has userinfo; remove the sign-in details and the @ before the host, then run the command again`. Exit `2`.
6. **Scheme.** The text of `--url` before its first `:` is not `https`, compared without regard to case, or there is no `:`. `http:`, `file:`, `javascript:`, `data:` and every other scheme are refused. `HTTPS://example.com/` is accepted and the scheme is stored in lower case. Reason: `address is not https`. Exit `2`. The rule is https only because the signed keyword-scan.md line 78 says the `source_url` is "a string on the secure web scheme". The security reader first asked for http as well, then withdrew the ask and accepted https only (section 7, closed items).
7. **Length.** `--url` is longer than 2048 characters, counted as Unicode code points of the address as typed (Python `len` of the string given, before any decoding and before anything is dropped). An address typed at 2049 characters is refused even when its percent-escapes decode to fewer; one typed at exactly 2048 passes this check. Reason: `address is longer than 2048 characters`. Exit `2`. 2048 is the number the draft proposes: it is the long-standing practical limit for an address in browsers and servers, and far above any posting's public address. The security reader accepted it and set the as-typed count (section 7, closed items).
8. **Hidden characters.** `--url`, as typed, or after one percent-decoding, holds a character of Unicode general category C (control, format, surrogate, private use, unassigned) or Z (space, line and paragraph separators). That covers a tab, a line feed, `%0A`, a no-break space, a zero-width space or joiner, a byte-order mark, and the bidirectional marks and overrides that reorder how an address reads. The whole address is checked, including a query or fragment that is dropped. Decoding is done once; a `%` not followed by two hexadecimal digits is left as typed, and a byte sequence that is not valid UTF-8 decodes to the replacement character, which does not refuse by itself. The address is stored and printed, so none of these may reach either. Reason: `address holds a control, format or space character`; the line never echoes the character. Exit `2`.
9. `--keep-path`, `--keep-query` or `--fetched-at` is given without `--url`, or `--keep-query` is given without `--keep-path`, or `--fetched-at` is not in the form in section 2. The form is tested with the characters 0 to 9 (U+0030 to U+0039) only: a digit of any other script is not a digit here. The value must also be a real calendar instant: month 1 to 12, a day that exists in that month, hour 0 to 23, minute 0 to 59, second 0 to 59, and 29 February only in a leap year. Reasons, one for each way to refuse, none echoing the value given: a flag without `--url`: `--keep-path, --keep-query and --fetched-at need --url`; `--keep-query` without `--keep-path`: `--keep-query needs --keep-path`; a `--fetched-at` not in the form: `--fetched-at is not a time in the form YYYY-MM-DDTHH:MM:SSZ`; a `--fetched-at` in the form that is not a real instant: `--fetched-at is not a time that exists`. Exit `2`.
10. The sidecar cannot be written, or standard output (for help) is closed or cannot be written: `cannot run: cannot write output`, as in keyword-scan.md section 8, case 10. That includes a folder where a hard link cannot be made: the tool does not fall back to a rename (section 3).
11. **Size.** `FILE` is larger than 1,048,576 bytes (1 MiB), checked before the file is read for hashing, so the hash step is never fed an unbounded file. The read is also bounded: the tool reads at most 1,048,577 bytes (the cap plus one) of `FILE`, and if that many come back the file is refused under this case, so a file that grows after the size check is still refused. Reason: `the file is larger than 1048576 bytes`. keyword-scan.md names no size cap on a posting file: sections 4.1 to 4.3 and 8 hold none, and the `keywords` reader takes the whole file (`src/career_track_record/keywords.py:72-75`). This number is proposed here and is the security reader's to confirm (section 7, question 3). Exit `2`.
12. **Strict address shape; no repairs.** One strict parser reads the address, and an address it would have to repair is refused, because a repaired address is a different address from the one the person gave. Refused, each with its reason: a backslash anywhere (`address holds a backslash`); `https:` followed by one slash or none (`address has no // after https:`); no host (`https:///...`, `https://:443/`) (`address has no host`); a host in brackets (an address of the `[::1]` kind) (`address host is not supported`); a `%` in the host, because the host is literal characters only (`address host holds an encoded character`). The host is the text of the host part before its last `:` (all of it when there is no `:`). A host that is not ASCII is converted to its ASCII (punycode) form and stored in that form (T43); one that fails the conversion is refused with `address host is not supported`, the same line as a bracketed host. The converter is Python's `idna` codec (IDNA 2003), used only when the host holds a character above 127; a host that is valid only under IDNA 2008 is refused as `address host is not supported` (as built, for the reader to overrule). The ASCII host is then written in lower case, and it must hold only letters, digits, `.` and `-`; anything else, such as a second `:` (`a:b:443`), `!`, `*` or `_`, is refused (`address host is not valid`). The host is then read as labels, the text between dots: each label is 1 to 63 characters and neither begins nor ends with `-`, and the whole host is at most 253 characters. An empty label (`a..b`), a trailing dot (`example.com.`), a label of 64 characters or more, a leading or trailing hyphen on a label and a host of 254 characters or more are refused with the same line, `address host is not valid`. (A non-ASCII host whose conversion fails is refused earlier, with `address host is not supported`, T70.) No other rule on the host being an IP address is made here. Exit `2`.
13. **Port.** The port is the digits after the last `:` of the host part (the text after `//` up to the first of `/`, `?` or `#`). An empty port (`https://example.com:/`), a port that is not made only of the characters 0 to 9 (U+0030 to U+0039), port `0`, a port above 65535, and a port written with a leading zero (`0443`, `08443`; a person never types one on purpose, and a port is kept "as written" or dropped by its value, so the two must not differ) are refused. A port written in the digits of another script (Arabic-Indic or fullwidth) is refused, not read as the number it looks like. Reason: `address port is not valid`. A port whose value is 443 is dropped; any other valid port is kept as written. Exit `2`.
14. **Identifiers in the path, only when `--keep-path` keeps it.** After the path parameters are dropped (section 5, P8), the path that would be stored, checked as typed and after one percent-decoding, holds an `@` (reason: `address path holds an @`), or a segment (the text between two `/`) that is UUID-shaped (8, 4, 4, 4 and 12 hexadecimal digits joined by hyphens), or a segment of 20 or more characters that is all hexadecimal digits, or a segment of 20 or more characters that is base64 (letters, digits, `+`, `/`, `=`, `-` and `_`) and holds at least one letter and at least one digit (reason: `address path holds an identifier`). The line never prints the segment. The two readings run on the path that would be stored: the typed text is split into segments as typed, and the once-decoded text is split into segments after the decoding, so a `%2F` is a segment boundary in the decoded reading (as built, for the reader to overrule). A long slug of letters and hyphens only passes. The known cost: a kept segment that holds a digit and is 20 or more characters of letters, digits, `-` and `_` (a slug with a year, `senior-engineer-2024-remote`) is refused; the refusal names the rule, never prints the segment, and there is no override flag. The guide tells the person to drop the segment or keep host only (P10). Without `--keep-path` the path is not stored, and this case does not apply. Exit `2`. This is a token guard only (section 5, P9).

It never prints success on a refusal and never leaves a partial `.meta.json`: the file is written whole or not at all.

The edited-file case belongs to `keywords`, not this command. A file changed after saving fails the recorded hash and `keywords` stops with exit `2` (keyword-scan.md section 8, case 3: "A body does not match its `sha256`, a raw posting does not match its sidecar's `bytes` or `sha256`, or a body is blank"). `save-posting` run again on that file refuses under case 3 above; it does not repair the sidecar.

## 5. Privacy and egress

The security reader's position of 2026-12-19 and the security reader's conditions of 2026-12-20 are applied here. The reviewer read section 5(b) on 2026-12-20 and chose C: by default only the scheme and host are stored, and the path is stored only with the explicit opt-in flag `--keep-path`.

(a) **No fetch.** The step makes no network call.

It records only. The person saves the posting themselves; `--url` says where it came from and `--fetched-at` when. keyword-scan.md section 2 keeps network access out of scope for `keywords`, and storage.md section 1 says no command opens a network connection unless the person asks for a live reader test. OPEN: a future command that fetches an address is a separate feature, with its own spec and its own reads by the security reader and the reviewer.

(b) **What is stored of the address.** A recorded address can carry a private link (a magic link is a query string), an identifier, or a path that names a person (a profile page, a handle, a name slug). By default only the scheme and host are stored, with the port when it is not 443 (section 4, case 13). The scheme and the host are stored in lower case (`https://EXAMPLE.com/` stores `https://example.com`). A host that is not ASCII is stored in its ASCII (punycode) form, which is what would be fetched, and the tool prints one line on standard error with the stored host and the host as typed, so the person sees both: `host stored as xn--bcher-kva.example (typed as bücher.example)`. That line is the only place the typed form is printed, and it is not stored. It is the first notice line, before any `dropped` line and before the warnings (as built, for the reader to overrule).

- P1. The query string (anything from `?`) and the fragment (anything from `#`) are dropped. The output says what was dropped, one line on standard error per part, as a count and never a parameter name or a value: `dropped query: 2 parameters` (`dropped query: 1 parameter` for one) and `dropped fragment`. The count is the number of non-empty pieces of the query between `&` signs; a query with no `=` (`?q7Zk3x9Lm2`) is one piece, and its text, which is the secret, is never printed. A lone `?` prints `dropped query: 0 parameters`. The only names that may appear are those on a closed list of tracking names: `utm_*` (a name that begins `utm_`) and `ref`. A piece whose name, the text before its first `=` and compared as typed without regard to case, is on the list adds the list entry (not the typed name) to the line once: `dropped query: 3 parameters (tracking: utm_*, ref)`. The entries are printed in the order of the list (`utm_*`, then `ref`), not in the order they appear in the query (as built, for the reader to overrule). No other name is printed, with or without `=`, and no test of a name's shape is used: a 40-character hexadecimal token fits any shape rule, and a magic link can carry its token in the name. When nothing was dropped, nothing is printed.
- P2. `--keep-query` (with `--keep-path`) keeps the query string and the fragment as given. It prints exactly one plain warning, once, on standard error: "This address may carry a login or an identifier." Nothing of the query is dropped, so nothing else is printed about it.
- P3. Userinfo is refused, never cleaned (section 4, case 5), with or without `--keep-path` and `--keep-query`. The scheme, length, character and shape rules (cases 6, 7, 8 and 12) apply the same way with them.
- P4. The stored address is what is written; a successful run prints no address, except that a non-ASCII host is printed once, the stored form beside the typed one (see above). The typed form is never stored. The original address is never kept anywhere.
- P5. No parameter name is refused by its look (`token`, `key`, `sig`). The security reader's reason for the rule is that a magic link is a query string, and the default already drops the whole query string, so a name list adds nothing there. With `--keep-query` the person has chosen to keep it and has been warned once; a list of names would only guess. The closed list in P1 decides only which names may be printed, never which addresses are refused.
- P6. **Path, by default: dropped.** The path is not stored. When the typed path is anything other than empty or `/`, the output says so: one line on standard error, `dropped path`, before the query and fragment lines. A path alone can name a person, and the reviewer chose this default (above).
- P7. `--keep-path` stores the path. It prints exactly one plain warning, once, on standard error: "This address path may name a person." The warning is printed after the `--keep-query` warning when both are given. The path rules P8 and P9 apply only then.
- P8. **Path parameters.** When the path is kept, everything from `;` to the end of each path segment is dropped (`/jobs;jsessionid=...` is stored as `/jobs`). The output gives one line on standard error, `dropped path parameters: N`, where N is the number of segments that lost text, and never prints the text. When no segment had a `;`, nothing is printed. The engineering lead ruled this on the security reader's recommendation.
- P9. **Path identifiers: a token guard only.** When the path is kept, section 4, case 14 refuses an address whose stored path holds an `@`, a UUID-shaped segment, or a long hexadecimal or base64 segment. These rules guard against tokens. They do not detect a name: a path like `/people/alex-rivera` passes them and can still name a person. The guide text says so, and the product reader's wording, provisional until the reviewer answers, is settled: the reviewer said these rules are a token guard only.
- P10. **Guide text.** The guide for this command (section 7, question 6 on the name) must hold these three sentences, with the exact words fixed when the guide is written: that `--keep-path` stores the path and a path can name a person; that the refusals on a kept path look for tokens and do not detect names; and, in one sentence, that sharing the sidecar file shares the address (5(d)). The guide also holds a fourth sentence, the known cost of case 14: a kept path segment of 20 or more characters of letters, digits, `+`, `=`, `-` and `_` that holds a letter and a digit, such as a slug with a year, is refused; the refusal names the rule and never prints the segment, so the person drops that segment or keeps the host only. There is no flag to override it.

(c) **Nothing is written outside the file's own folder.** The command writes exactly one file that stays, `FILE.meta.json`, in the folder `FILE` is in, through one temporary file in that folder that it removes (section 3). It writes no log, cache, index, config entry or telemetry, and reads nothing but `FILE`. It does not follow a link out of the folder: if `FILE` is a symbolic link it refuses under case 1, and if anything, a symbolic link included, is at the sidecar path it refuses under case 3.

(d) **The record is the person's.** The address and time stay in a file on the person's machine. They go nowhere unless the person sends the file, and sharing the file shares the address. A posting's address can identify an employer; the command never prints a name or address other than the stored form of the `--url` the person typed (and the typed host of a non-ASCII host, P4).

## 6. Examples

All invented. `care-manager.txt` is a posting for "Care Manager at Example Clinic".

**Example 1: a pasted file.** The person pastes the text into `postings/care-manager.txt`.

```text
$ track-record save-posting postings/care-manager.txt
```

Exit `0`. `postings/care-manager.txt.meta.json` now reads:

```json
{
  "format": "raw-posting-with-sidecar",
  "source_url": "pasted",
  "bytes": 1204,
  "sha256": "<64 hexadecimal digits of the file's bytes>"
}
```

No `source_url` address is invented and there is no `fetched_at`. `keywords demand --postings postings --terms terms.tsv` then runs on it with no hand-made hash.

**Example 2: a public address.**

```text
$ track-record save-posting postings/support-lead.txt --url "https://example.com/jobs/support-lead?utm_source=newsletter" --fetched-at 2026-12-19T09:30:00Z
dropped path
dropped query: 1 parameter (tracking: utm_*)
```

Exit `0`. The sidecar records `"source_url": "https://example.com"` and `"fetched_at": "2026-12-19T09:30:00Z"`, the time the person gave, not one the tool made up. A `--url` of `http://example.com/jobs/support-lead` exits `2` under case 6, and nothing is written. Run with `--keep-path`, the same address stores `https://example.com/jobs/support-lead` and prints `dropped query: 1 parameter (tracking: utm_*)` and "This address path may name a person."

**Example 3: a file edited after saving.** The person changes one word in `postings/care-manager.txt` and runs `keywords`:

```text
$ track-record keywords demand --postings postings --terms terms.tsv
```

It exits `2`, prints nothing on standard output and one line on standard error, because the file no longer matches its recorded hash (keyword-scan.md section 8, case 3; the verbatim guarantee of section 9 stands). Running `save-posting` on it again exits `2` under case 3 of section 4, because `care-manager.txt.meta.json` already exists. To accept the edit on purpose the person removes the sidecar and runs `save-posting` again.

### Test rows

Each refusal row sits beside a control that must pass: the control column names it. Every new or changed rule of revisions 4 to 7 has a row here and a firing control beside it, and the build reads no rule that has no row. Addresses are invented; `FILE` is a valid `.txt` posting with no sidecar. "Absent from all output" means the text is in none of standard error, standard output or the sidecar's bytes. A refusal row also checks that standard error is one line and holds none of the refused text.

| Row | `--url` and flags | Result | Control for |
| --- | --- | --- | --- |
| T1 | none (any valid call) | Exit `0`; no network connection is opened (the test runs with the network blocked, and the sidecar is still written). The step makes no network call. | none; this is the pinned sentence |
| T2 | `https://name:secret@example.com/jobs/lead` | Exit `2`, one line on standard error, nothing written (case 5) | T3 |
| T3 | `https://example.com/jobs/lead` | Exit `0`; `source_url` is `https://example.com`; standard error is exactly `dropped path` (control for T2, T4 and the refusals that name T3) | T2 |
| T4 | `http://example.com/jobs/lead` | Exit `2`, nothing written (case 6) | T5 |
| T5 | `https://example.com/jobs/lead` | Exit `0` (control for T4) | T4 |
| T6 | `file:///jobs/lead`, `javascript:alert(1)`, `data:text/plain,x` | Each exits `2`, nothing written (case 6) | T5 |
| T7 | `https://example.com/` plus a path of short segments (`/a`) that makes the address 2049 characters | Exit `2`, nothing written (case 7) | T8 |
| T8 | the same address at exactly 2048 characters | Exit `0` (control for T7) | T7 |
| T9 | `https://example.com/jobs/lead?id=7#top` | Exit `0`; `source_url` is `https://example.com`; standard error is exactly three lines in this order: `dropped path`, `dropped query: 1 parameter`, `dropped fragment`; the name `id` is absent from standard output, standard error and the stored `source_url` value, and `id=7` is absent from the whole sidecar (the sidecar's fixed text holds the letters `id` in other words, so a search of its whole text for the name alone cannot pass) | T10 |
| T10 | the same with `--keep-path --keep-query` | Exit `0`; `source_url` keeps `https://example.com/jobs/lead?id=7#top`; standard error is exactly two lines: "This address may carry a login or an identifier." then "This address path may name a person." Run twice, each is printed once per run | T9 |
| T11 | none; the same test as T1, plus a deliberate connection attempt made by the test itself under the same network block | The deliberate attempt fails (the block is live); and T1's run still exits `0` with the sidecar written | T1 (a dead block would give T1 a false pass) |
| T12 | `https://example.com/?q7Zk3x9Lm2` (a bare token, no `=`; invented) | Exit `0`; `source_url` is `https://example.com`; standard error is exactly `dropped query: 1 parameter`; the text `q7Zk3x9Lm2` is absent from all output | T13 |
| T13 | the same address with `--keep-path --keep-query` | Exit `0`; the same search for `q7Zk3x9Lm2` finds it in the sidecar (control: the search works and can fail) | T12 |
| T14 | the address with a bell control character (U+0007) inside the path | Exit `2`, nothing written (case 8, family Cc); the character is not in standard error | T15 |
| T15 | `https://example.com/jobs/lead` | Exit `0` (control for T14, T16 to T19, T44 to T46) | T14, T16 to T19, T44 to T46 |
| T16 | the address with a zero-width space (U+200B) inside the path | Exit `2`, nothing written (case 8, family Cf: format); the character is not in standard error | T15 |
| T17 | the address with a right-to-left override (U+202E) inside the path | Exit `2`, nothing written (case 8, family Cf: bidirectional mark); the character is not in standard error | T15 |
| T18 | the address with a no-break space (U+00A0) inside the path | Exit `2`, nothing written (case 8, family Zs: space separator); the character is not in standard error | T15 |
| T19 | the address with a line separator (U+2028) inside the path | Exit `2`, nothing written (case 8, family Zl; U+2029 is Zp, the same refusal); the character is not in standard error | T15 |
| T20 | `https://user@example.com/jobs/lead` | Exit `2`, nothing written (case 5) | T3 and T22 |
| T21 | `https://@example.com/jobs/lead` (empty userinfo) | Exit `2`, nothing written (case 5) | T3 and T22 |
| T22 | `https://example.com/jobs/lead?contact=a@b` | Exit `0`; `@` only in the query, so the address is not refused as userinfo; `source_url` is `https://example.com` (the default rules drop the path and query) | T20, T21 |
| T23 | none; a symbolic link planted at `FILE.meta.json` (pointing at an invented file in the same folder) | Exit `2`, nothing written, the link's target unchanged (case 3) | T24 |
| T24 | none; nothing at `FILE.meta.json` | Exit `0`, the sidecar written (control for T23) | T23 |
| T25 | none; `FILE` of exactly 1,048,577 bytes | Exit `2`, nothing written (case 11) | T26 |
| T26 | none; `FILE` of exactly 1,048,576 bytes | Exit `0` (control for T25) | T25 |
| T27 | `https://example.com/` followed by percent-escapes (`%41` repeated) so the address is 2049 characters as typed and decodes to fewer than 2048 | Exit `2`, nothing written (case 7: the count is of the string as typed, so a decoded count would let it pass) | T28 |
| T28 | the same shape at exactly 2048 characters as typed | Exit `0` (control for T27) | T27 |
| T29 | `https://example.com\jobs\lead` | Exit `2`, nothing written; the reason names the backslash (case 12) | T3 |
| T30 | each of `https:/example.com/jobs/lead` and `https:example.com/jobs/lead` | Each exits `2`, nothing written; the reason names the missing `//` (case 12) | T3 |
| T31 | `https:///jobs/lead` | Exit `2`, nothing written; the reason names the missing host (case 12) | T3 |
| T32 | `HTTPS://example.com/jobs/lead` with `--keep-path` | Exit `0`; `source_url` is `https://example.com/jobs/lead` (scheme stored in lower case; case 6 accepts scheme case) | T4 |
| T33 | `https://example.com%40host.example/jobs/lead` | Exit `2`, nothing written (case 5: `@` after one decoding) | T3 and T22 |
| T34 | `https://ex%61mple.com/jobs/lead` | Exit `2`, nothing written; the reason names the encoded character (case 12) | T3 |
| T35 | `https://[::1]/jobs/lead` | Exit `2`, nothing written; the reason names the unsupported host (case 12) | T3 |
| T36 | `https://example.com:0/jobs/lead` | Exit `2`, nothing written (case 13) | T37 |
| T37 | `https://example.com:8443/jobs/lead` | Exit `0`; `source_url` is `https://example.com:8443` (a non-default port is kept as written) | T36, T38 to T41, T86 |
| T38 | `https://example.com:443/jobs/lead` | Exit `0`; `source_url` is `https://example.com` (the default port is dropped) | T37, T86 |
| T39 | `https://example.com:/jobs/lead` (empty port) | Exit `2`, nothing written (case 13) | T37 |
| T40 | `https://example.com:80a/jobs/lead` | Exit `2`, nothing written (case 13) | T37 |
| T41 | `https://example.com:65536/jobs/lead` | Exit `2`, nothing written (case 13) | T42 |
| T42 | `https://example.com:65535/jobs/lead` | Exit `0`; `source_url` is `https://example.com:65535` (control for T41) | T41 |
| T43 | `https://bücher.example/jobs/lead` | Exit `0`; `source_url` is `https://xn--bcher-kva.example`; standard error holds the line `host stored as xn--bcher-kva.example (typed as bücher.example)`; the typed form is absent from the sidecar | T3 (an ASCII host prints no such line) |
| T44 | the address with `%0A` inside the path | Exit `2`, nothing written (case 8, the decoded character is a control); no line feed is in standard error | T15 |
| T45 | the address with `%E2%80%8B` (a zero-width space) inside the path | Exit `2`, nothing written (case 8, after one decoding) | T15 |
| T46 | `https://example.com/jobs/lead?x=%C2%A0` (a no-break space in the dropped query) | Exit `2`, nothing written (case 8 checks the whole address, including a part that would be dropped) | T15 |
| T47 | `https://example.com/?utm_source=news&ref=a&id=7` | Exit `0`; standard error is exactly `dropped query: 3 parameters (tracking: utm_*, ref)`; `news` is absent from all output; `source`, `id` and `7` are absent from standard output, standard error and the stored `source_url` value (the sidecar's fixed text and hash hold those characters, so its whole text is not searched for them) | T9 (a query with no listed name prints no parenthesis) |
| T48 | `https://example.com/?Zk3x9Lm2Qp=1` (a token as a name, with `=`; invented) | Exit `0`; standard error is exactly `dropped query: 1 parameter`; `Zk3x9Lm2Qp` is absent from all output | T49 |
| T49 | the same address with `--keep-path --keep-query` | Exit `0`; the search for `Zk3x9Lm2Qp` finds it in the sidecar (control: the search works and can fail) | T48 |
| T50 | `https://example.com/?utm_Zk3x9Lm2=1` (a token after a list prefix) | Exit `0`; standard error is exactly `dropped query: 1 parameter (tracking: utm_*)`; `Zk3x9Lm2` is absent from all output | T51 |
| T51 | the same address with `--keep-path --keep-query` | Exit `0`; the search for `Zk3x9Lm2` finds it in the sidecar | T50 |
| T52 | `https://example.com/jobs/lead?id=7` with `--keep-query` only | Exit `2`, nothing written (case 9: a query without its path) | T10 |
| T53 | no `--url`, with `--keep-path` | Exit `2`, nothing written (case 9) | T54 |
| T54 | `https://example.com/jobs/lead` with `--keep-path` | Exit `0`; `source_url` is `https://example.com/jobs/lead`; standard error is exactly "This address path may name a person.", once; run on T3's address without the flag the sentence is absent (control for T53 and for P6) | T53, T3 |
| T55 | `https://example.com/jobs;jsessionid=Ab3xK9/lead;v=2` with `--keep-path` | Exit `0`; `source_url` is `https://example.com/jobs/lead`; standard error is exactly `dropped path parameters: 2` then the path warning; `jsessionid`, `Ab3xK9` and `v=2` are absent from all output | T56 |
| T56 | `https://example.com/jobs/Ab3xK9/lead` with `--keep-path` | Exit `0`; `Ab3xK9` is found in the sidecar (the search works); there is no `dropped path parameters` line | T55 |
| T57 | `https://example.com/people/alex@example.com` with `--keep-path` | Exit `2`, nothing written; the reason names the `@` (case 14); the text before and after the `@` is absent from standard error | T58 |
| T58 | each address of T57 and T59 to T63, without `--keep-path` | Each exits `0` and none is refused (the path is not stored, so case 14 does not apply) | T57, T59 to T63 |
| T59 | `https://example.com/people/alex%40example.com` with `--keep-path` | Exit `2`, nothing written (case 14, `@` after one decoding); the segment is absent from standard error | T58 |
| T60 | `https://example.com/jobs/123e4567-e89b-12d3-a456-426614174000` with `--keep-path` (UUID-shaped; invented) | Exit `2`, nothing written (case 14); the segment is absent from standard error | T58 and T64 |
| T61 | `https://example.com/files/da39a3ee5e6b4b0d3255bfef95601890afd80709` with `--keep-path` (40 hexadecimal digits) | Exit `2`, nothing written (case 14); the segment is absent from standard error | T58 and T64 |
| T62 | `https://example.com/s/Qm9iQWxpY2VTZWNyZXQx2Zz9` with `--keep-path` (base64, letters and digits, 24 characters) | Exit `2`, nothing written (case 14); the segment is absent from standard error | T58 and T64 |
| T63 | `https://example.com/s/%51m9iQWxpY2VTZWNyZXQx2Zz9` with `--keep-path` (the same segment with its first letter percent-encoded, which as typed holds a `%`) | Exit `2`, nothing written (case 14 is also checked after one decoding) | T58 and T64 |
| T64 | with `--keep-path`: `https://example.com/jobs/senior-customer-support-lead` (letters and hyphens), `https://example.com/files/da39a3ee5e6b4b0d325` (19 hexadecimal digits), and `https://example.com/s/abcdefghijklmnopqrstuvwxyz` (26 letters, no digit) | Each exits `0` and its path is stored as given (control for T57 to T63: the guard refuses tokens and passes ordinary paths) | T57, T59 to T63 |
| T65 | `https://example.com/jobs/lead;sid=123e4567-e89b-12d3-a456-426614174000` with `--keep-path` | Exit `0`; `source_url` is `https://example.com/jobs/lead`; standard error is exactly `dropped path parameters: 1` then the path warning; the UUID is absent from all output (the identifier check reads the path that would be stored) | T60 |
| T66 | none; the guide text of the build, checked for the three sentences of P10 and the fourth, the known cost | Each sentence is present | the same check run on a copy of the guide with one sentence removed must fail |
| T67 | `https://EXAMPLE.com/jobs/lead` | Exit `0`; `source_url` is `https://example.com` (the host is stored in lower case) | T3 (the same address in lower case stores the same value) |
| T68 | `https://a:b:443/jobs/lead` (a second colon) | Exit `2`, nothing written (case 12, `address host is not valid`); the host text is not in standard error | T3 |
| T69 | each of `https://exa!mple.com/jobs/lead` and `https://exa*mple.com/jobs/lead` | Each exits `2`, nothing written (case 12, `address host is not valid`) | T3 |
| T70 | `https://bücher..example/jobs/lead` (a non-ASCII host that fails the conversion: an empty label) | Exit `2`, nothing written (case 12, `address host is not supported`, the same line as T35); no `host stored as` line | T43 |
| T71 | `https://example.com:` followed by the Arabic-Indic digits for 443 (U+0664 U+0664 U+0663) and `/jobs/lead` | Exit `2`, nothing written (case 13); the address is not stored as `https://example.com` | T38 (the same port in ASCII digits is dropped as the default) |
| T72 | `https://example.com:` followed by the fullwidth digits for 443 (U+FF14 U+FF14 U+FF13) and `/jobs/lead` | Exit `2`, nothing written (case 13) | T38 |
| T73 | `https://example.com/` with `--fetched-at 2026-13-45T99:99:99Z` | Exit `2`, nothing written (case 9) | T74 |
| T74 | `https://example.com/` with `--fetched-at 2026-12-19T09:30:00Z` | Exit `0`; `fetched_at` is `2026-12-19T09:30:00Z` (control for T73 and T75 to T78) | T73, T75 to T78 |
| T75 | `https://example.com/` with `--fetched-at` each of `2026-02-30T10:00:00Z`, `2026-12-19T24:00:00Z` and `2026-12-19T09:30:60Z` | Each exits `2`, nothing written (case 9) | T74 |
| T76 | `https://example.com/` with `--fetched-at 2026-02-29T10:00:00Z` (2026 is not a leap year) | Exit `2`, nothing written (case 9) | T77 |
| T77 | `https://example.com/` with `--fetched-at 2024-02-29T10:00:00Z` | Exit `0`; `fetched_at` is `2024-02-29T10:00:00Z` (control for T76) | T76 |
| T78 | `https://example.com/` with `--fetched-at` written in the fullwidth digits of 2026-12-19T09:30:00Z (the same instant as T74) | Exit `2`, nothing written (case 9) | T74 |
| T79 | none; the test stops the write after part of the content is in the temporary file (a hook in the test), and the process ends | Nothing is at `FILE.meta.json`; the temporary file is found partial (the stop fired); the next run exits `0` and writes a whole sidecar | T24 (the same run with no stop writes the sidecar) |
| T80 | none; a symbolic link planted at `FILE.meta.json` after the temporary file is written and before it is linked into place (a hook in the test) | Exit `2`, nothing written through the link, its target unchanged, the temporary file removed (case 3) | T24 |
| T81 | none; `FILE` is 1,048,576 bytes or fewer when the size is checked and the test then makes more than 1,048,576 bytes readable (a hook in the test) | Exit `2`, nothing written (case 11); at most 1,048,577 bytes were read | T26 |
| T82 | `https://example.com/jobs/senior-engineer-2024-remote` with `--keep-path` | Exit `2`, nothing written (case 14, `address path holds an identifier`); the segment is absent from standard error | T83 |
| T84 | each of these hosts, as `https://HOST/jobs/lead`: `a..b` (empty label), `-a.example.com` (leading hyphen), `a-.example.com` (trailing hyphen), a 64-character label (64 letters `a`) followed by `.example.com`, a 254-character host (labels of at most 63 characters), and `example.com.` (trailing dot) | Each exits `2`, nothing written (case 12, `address host is not valid`); the host text is not in standard error | T3 and T85 |
| T85 | each of these hosts, as `https://HOST/jobs/lead`: a 63-character label (63 letters `a`) followed by `.example.com`, `a-b.example.com`, and a 253-character host (labels of at most 63 characters) | Each exits `0`; `source_url` is `https://` and the host as typed (control for T84: each limit passes at its edge) | T84 |
| T86 | each of `https://example.com:0443/jobs/lead` and `https://example.com:08443/jobs/lead` (a leading zero) | Each exits `2`, nothing written (case 13, `address port is not valid`) | T37 and T38 |
| T87 | none; a hook in the test makes the hard link fail as not supported and, at the same moment, places a regular file with invented bytes at `FILE.meta.json` | Exit `2`, one line on standard error: `cannot run: cannot write output` (case 10); the placed file's bytes are unchanged (a rename fallback would have replaced them); the temporary file is removed | T24 (with no hook the same call writes the sidecar) |
| T88 | none; the stop of T79 leaves the temporary file, and `keywords` is then run on the folder | The temporary name starts with `.save-posting-`, then 16 lowercase hexadecimal digits, and ends `.tmp`, so it ends in neither `.txt` nor `.meta.json`; `keywords` does not read it as a posting or as a sidecar | T89 |
| T89 | none; the same folder with a leftover that holds the same bytes under a name ending `.txt` | `keywords` reads it as a posting file (control for T88: the check can fail) | T88 |
| T83 | `https://example.com/jobs/senior-engineer-remote` with `--keep-path` | Exit `0`; the path is stored as given (control for T82: the same slug without the year passes) | T82 |
| T90 | none; `FILE` names a path where nothing exists | Exit `2`, nothing written; standard error is exactly `cannot run: the file is missing, is not a regular file or does not end in .txt` (case 1) | T24 |
| T91 | none; `FILE` is a folder whose name ends in `.txt` | Exit `2`, nothing written; the same line as T90 (case 1) | T24 |
| T92 | none; `FILE` is `care-manager.TXT` (upper-case extension, valid content) | Exit `2`, nothing written; one line on standard error that begins `cannot run: `, without the file name (case 1) | T24 |
| T93 | none; `FILE` is a symbolic link to a valid `.txt` posting in the same folder | Exit `2`, nothing written; one line on standard error that begins `cannot run: `, without the file name (case 1) | T24 |
| T94 | none; `FILE` holds the bytes of a posting with an invalid UTF-8 sequence (`0xFF 0xFE`) in the middle | Exit `2`, nothing written; the reason is `the file is not valid UTF-8 or holds only whitespace` (case 2) | T24 |
| T95 | none; `FILE` holds only spaces, tabs and line endings | Exit `2`, nothing written; the same line as T94 (case 2) | T24 |
| T96 | none; a regular file with invented bytes at `FILE.meta.json`, then, in a fresh folder, a folder at `FILE.meta.json` | Each exits `2`, nothing written; the file's bytes are unchanged; the reason is `a sidecar is already there; remove it first to save again` (case 3) | T24 |
| T97 | none; a symbolic link at `FILE.meta.json` that points at a name where nothing exists | Exit `2`, nothing written; nothing is created at the link's target (case 3) | T24 |
| T98 | none; `FILE` begins with `source_url:` | Exit `2`, nothing written; the reason is `the file begins with source_url: and needs no sidecar` (case 4) | T24 |
| T99 | each of `--keep-query` and `--fetched-at 2026-12-19T09:30:00Z`, with no `--url` (T53 holds the `--keep-path` member) | Each exits `2`, nothing written; the reason is `--keep-path, --keep-query and --fetched-at need --url` (case 9) | T10 and T74 |
| T100 | `https://example.com/` with `--fetched-at` each of `2026-12-19`, `2026-12-19T09:30:00`, `2026-12-19 09:30:00Z` and `2026-12-19T09:30:00+00:00` | Each exits `2`, nothing written; the reason is `--fetched-at is not a time in the form YYYY-MM-DDTHH:MM:SSZ` (case 9) | T74 |
| T101 | none (a valid call with no `--url`); `FILE` holds an invented posting | Exit `0`; the sidecar holds exactly the four fields of section 3's table, `format`, `source_url` (`pasted`), `bytes` and `sha256`, which match `FILE`'s bytes; `FILE` is unchanged | T24 (the same file with a sidecar already there is refused by T96) |
| T102 | none; `FILE` holds `Care Manager`, a CRLF line ending, `at Example Clinic` and a CRLF line ending | Exit `0`; `bytes` and `sha256` are those of the file's bytes with the CRLF endings kept (no line-ending translation) | T101 |
| T103 | `https://example.com/` and no `--fetched-at` | Exit `0`; `fetched_at` is present and in the form `YYYY-MM-DDTHH:MM:SSZ` (the tool's clock; section 2) | T107 (with no `--url`, no `fetched_at` is written) |
| T104 | each of `-h` and `--help` | Each exits `0`; standard error is empty; standard output names `--url`, `--keep-path`, `--keep-query` and `--fetched-at` (section 2) | T105 |
| T105 | `--help` with standard output closed so it cannot be written | Exit `2`; standard error is exactly `cannot run: cannot write output` (case 10) | T104 |
| T106 | the unknown option `--uri=https://user:secret@example.com/` | Exit `2`, nothing written; standard error is one line; the text `secret` and the text `user:` are absent from it | T24 |
| T107 | Example 1 (section 6): `FILE` with no flags, then `keywords demand` over the folder | Exit `0` for both; `source_url` is `pasted`; no `fetched_at` | T109 |
| T108 | Example 2 (section 6): `--url "https://example.com/jobs/support-lead?utm_source=newsletter" --fetched-at 2026-12-19T09:30:00Z`, then `keywords demand`; then in a fresh folder the same with `--keep-path` | Exit `0` for each; standard error is exactly `dropped path` then `dropped query: 1 parameter (tracking: utm_*)` for the first, and `dropped query: 1 parameter (tracking: utm_*)` then "This address path may name a person." for the second; `source_url` is `https://example.com` and `https://example.com/jobs/support-lead`; `fetched_at` is `2026-12-19T09:30:00Z`; `keywords demand` reads the first | T107 |
| T109 | Example 3 (section 6): after T107, one word of `FILE` is changed, then `keywords demand`, then `save-posting` again | `keywords demand` exits `2`; `save-posting` exits `2` (case 3) and the sidecar's bytes are unchanged | T107 (before the edit, `keywords demand` exits `0`) |
| T110 | none; `FILE` is a regular `.txt` file with invented content whose permissions allow no reading by its owner | Exit `2`, nothing written; standard error is exactly `cannot run: the file cannot be read` (case 1) | T24 |
| T111 | `FILE --fetched-at 2026-12-19T09:30:00Z --url`, with `--url` as the last word and no value after it | Exit `2`, nothing written; standard error is exactly `cannot run: --url needs a value`, one line; the text `2026-12-19` is absent from it (an option given with its value missing, as T106) | T24 |
| T112 | `FILE --url https://user:secret@example.com/ --url https://other.example.com/`, `--url` given twice | Exit `2`, nothing written; standard error is exactly `cannot run: --url given twice`, one line; the text `secret`, the text `user:` and the text `other.example.com` are absent from it | T24 |

Rows T90 onward are as built: they are the cases the build's own tests (`test_case_*` and `test_example_*`) run for rules that had no row, written here so the reader can overrule them. They cover case 1 (T90 to T93, and T110 for a file that cannot be read), case 2 (T94, T95), case 3 (T96, T97), case 4 (T98), the case 9 combinations other than T52, T53 and T73 to T78 (T99, T100), the section 3 field list and the no-line-ending-translation sentence (T101, T102, and T103 for the clock), the help rule (T104, T105), an unknown option (T106), an option missing its value (T111), `--url` given twice (T112) and the three examples of section 6 (T107 to T109). The build also has a test that a leftover temporary file never blocks the next run; T79 already holds that sentence in its last clause.

## 7. Open questions

Only what is still open.

Closed by the security reader's read of 2026-12-19 and no longer asked: the length cap of 2048 (accepted, counted on the address as typed, 2026-12-20), and "http allowed?" (https only, accepted; the security reader withdrew the ask, so the signed keyword-scan.md line 78 stays as it is).

Closed on 2026-12-20, no longer asked: question 1 (the reviewer read section 5(b) and chose C: by default only the scheme and host are stored, and the path only with `--keep-path`) and question 2 (the engineering lead ruled: when the path is kept, drop everything from `;` in each path segment, with a count line on standard error and never the text; section 5, P8). Their numbers are not reused.

Closed on 2026-12-20 by the product reader, no longer asked (numbers not reused): question 8 (a bracketed host is refused `address host is not supported`; a non-ASCII host that converts cleanly is stored in punycode as in T43, and one that fails the conversion is refused with the same line; no other IP-literal rule; T35, T43, T70), question 9 (the closed tracking list is exactly `utm_*` and `ref`, printed as the list entry and never the typed name; everything else is counted; P1, T47 to T51) and question 10 (the reading stands: a letter and a digit, 20 or more characters, `-` and `_` in the alphabet, so a kept slug with a year is refused and the guide says so, with no override flag; T82, T83; rows T60 to T63 refuse whatever is later decided).

3. **Security reader:** the size cap of 1 MiB on `FILE` (section 4, case 11). keyword-scan.md names no cap to copy, so the number is proposed here and is the security reader's to confirm.
4. **`fetched_at` key.** keyword-scan.md section 4.3 lists four fields and says nothing about extra keys; the reader today reads four and ignores others. A fifth key is a decision about a signed format. Alternative: no fetch time is written.
5. **cli.md command list.** Closed: from cli.md revision 26, `save-posting` is in the command list of cli.md.
6. **Command name.** `save-posting` follows the ticket; the exact name is not settled.
7. **Time source.** Whether the default time is the tool's clock (this draft) or required from the person.

Dropped, not open: refusing token-like parameter names (section 5, P5). The default already drops the whole query string, so the idea has no case to cover.

## 8. Acceptance (from the ticket)

- Revision 7 added rows T90 to T112 as built; they are the readers' to overrule.
- Example 1 holds: a pasted file gets a sidecar with `pasted` and the hash, and `keywords demand` runs on it.
- Example 2 holds: a public address is recorded with a fetch time, never invented, and by default only its scheme and host are stored.
- Example 3 holds: a file edited after saving is refused by `keywords`.
- The five conditions of the security reader's read of 2026-12-19 hold: counts only in the drop line (T9, T10, T12, T13), Unicode categories C and Z refused (T14 to T19), the sidecar created exclusively with a symlink refused (T23, T24), the no-network test has a live-block control (T11), and userinfo found in the authority (T20 to T22).
- The four conditions of the security reader's verdict of 2026-12-20 hold: K1, no query parameter name printed and a closed list (T12, T13, T47 to T51); K2, categories C and Z checked as typed and once decoded, the character never echoed (T14 to T19, T44 to T46); K3, path identifiers refused only when the path is kept, the segment never printed (T57 to T65); K4, the length counted on the address as typed (T7, T8, T27, T28).
- The security reader's round 4 condition and notes hold: the port and `--fetched-at` tests use 0 to 9 only (T71, T72, T78), the host holds only letters, digits, `.` and `-` and is stored in lower case (T67 to T70), `--fetched-at` is a real instant (T73 to T77), the sidecar is linked into place from a temporary name (T79, T80) and the read is bounded to the cap plus one byte (T81). The product reader's rulings on questions 8 to 10 hold (T35, T43, T70, T82, T83). The security reader's round 5 condition and notes hold: host labels and length (T84, T85), no leading-zero port (T86), no rename fallback when a hard link is not supported (T87) and a temporary name that `keywords` never reads (T88, T89).
- The reviewer's choice holds: host only by default and `--keep-path` an explicit opt-in, with `--keep-query` refused without it (T3, T9, T10, T52 to T54), and the guide says the guard is for tokens and that sharing the file shares the address (T66).
