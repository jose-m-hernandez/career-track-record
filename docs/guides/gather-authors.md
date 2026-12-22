# Who do the file headers say created these files?

When you have a source folder without Git history, `track-record gather authors`
counts the files that name each person in an `@author` header. Unpack an archive
first. Choose a folder you have permission to read. The command does not open a
matching file whose name contains one of these words, ignoring case, and counts
those files instead: `credential`, `secret`, `token`, `password`, `passwd`,
`apikey`, `api-key`, `api_key`, `private`, `id_rsa`, `.env`. It prints every
name it finds in an `@author` header, not only the ones you ask about, so read the output
before you share it. Point it only at code you may lawfully read and keep; a name list or a --list path list from an employer's code may be covered by what you agreed to there, so check before pasting either into anything public.

```text
track-record gather authors DIR [--ext LIST] [--head N] [--group SUBSTR ...] [--list SUBSTR]
```

The command first checks that it can find a known header in a temporary file.
It prints the report to standard output and leaves the source tree unchanged.
It skips symbolic links and folders named `.git`, `node_modules` or `vendor`.

- `--ext` selects a comma-separated list with or without leading dots. The
  default is `js,hbs,html,css,scss,php,json,py,ts,tsx,java,rb`.
- `--head` sets how many characters to read per file. The default is 1,500.
  Invalid UTF-8 bytes become replacement characters.
- Repeat `--group` for a combined count per substring. Each file counts once
  per matching group. `--list` prints matching paths relative to DIR in order.
  Both ignore case.

## Example

Suppose `demo/app.js` starts with these lines.

```js
/**
 * @author Dana <dana@example.com>
 * @created 26-Mar-2013
 */
```

```sh
track-record gather authors demo --group dana --list dana
```

If this is the only file, the Dana row shows one file with a header and one
dated file. Both the first and last created dates are 2013-03-26. The group
also counts one file and the list shows `app.js`.

The first `@author` value ends at a line break, `<` or `*`. A same-line
`@created` before those delimiters becomes part of the name. Spaces collapse,
case differences combine and the first spelling in sorted path order wins.
A shared credit stays together in one row. The first `@created` value can
look like `2013-03-26`, `2013/03/26`, `26MAR2013`, `26March2013` or
`26-Mar-2013`. Month names ignore case.

## Limits

- A header shows who created a file, not who led, directed, reviewed or later rewrote it.
- A file with no header is not evidence of anything. A header can be copied from a template.
- Dates come from headers, not file times. Missing or unrecognised dates count as undated.
- Co-credited files count for each person named in a group line, so group totals can overlap.

## Exit codes

- **0** means at least one header was found. Check the separate counts of
  files without headers and files that could not be read.
- **2** means invalid input, a failed control or no headers found. If the
  count is zero, check `--ext` and `--head`. The tree may have no author headers.
