# Build a PDF from Markdown

Edit one UTF-8 Markdown file to make a résumé or cover letter. The command writes the
PDF itself, with nothing else installed: no browser and no Poppler. If `pdftotext` (from
Poppler) is installed, the checks use it; if not, they read back the PDF this command
wrote. `--renderer chrome` prints the same page with a local Chrome or Chromium instead.
`build` makes a PDF from the Markdown you already have and leaves that file as it is.
For an application made with `track-record start`, `finish` makes the two files to send,
the Markdown and the PDF, and checks one against the other ([start](start.md)).

```sh
track-record build examples/build/resume.md --out resume.pdf --max-pages 1
track-record build examples/build/letter.md --out letter.pdf
```

## Source format

Copy the [résumé example](../../examples/build/resume.md) or the
[letter example](../../examples/build/letter.md). Put each item on its own line and
leave a blank line between paragraphs. Write plain text inside each item.

| Write | What it produces |
| --- | --- |
| `# Mira Tern` on the first nonblank line | Your name |
| `Contact: mira.tern@example.invalid` after your name | One contact detail per line, without the `Contact:` marker |
| `## Experience` | A section heading |
| `### Volunteer Coordinator, Larkfen Tool Library \| 2022-04 – Present` below a section heading | A role line with its title and dates |
| `- Wrote a shift handover checklist.` | A bullet in a single-level list |
| An ordinary line of text | A paragraph |

Give at least one contact detail and some body content. Put all contact lines before
the body. A cover letter can use paragraphs for its greeting, body and sign-off.
For a role, write `YYYY` or `YYYY-MM`. To make a range, add a spaced en dash or hyphen
and another date or `Present`. The PDF preserves the role's pipe and dates.

Use one space after markers. Keep lines free of indentation, trailing whitespace and
control characters. The subset excludes other Markdown constructs such as links,
images, emphasis, numbered lists, nested lists, tables, block quotes, code and inline
HTML. A source error names its original line number.

## Use a local stylesheet

Save these rules in `resume.css` and add `--renderer chrome --stylesheet resume.css`
to the résumé command above. Chrome reads your rules after the built-in styles.

```css
body { font-family: Georgia, serif; }
.date { color: #305878; }
```

Use `.name`, `.contact`, `.section`, `.role`, `.bullet` and `.paragraph` to style each
kind of line. In a role, `.date` covers the text after the last comma if it contains
a four-digit year or the word Present. In the example, that includes the library
name. Bullets and paragraphs under a Skills heading also match `.skills`.

Use a regular UTF-8 `.css` file of at most 64 KiB. The file name must end in
`.css` (any case). The command refuses names that contain credential words
such as `secret` or `token`. For a symbolic link, both rules apply to the link
name and the target file name.

The command rejects `@import`, `url(`, `<`, `expression(` and NUL characters,
regardless of case. This is a convenience check only. The page’s
Content-Security-Policy (`default-src 'none'`) stops the stylesheet from
fetching anything.

## Output and checks

The PDF uses one column and US Letter pages with 0.65in margins. Text is near black, the
contact lines are grey, section headings are brown, and a thin brown rule runs under the
contact lines. The built-in renderer uses the standard
PDF fonts Helvetica and Helvetica-Bold, which every PDF reader has, so nothing is
embedded. They print English and most Western European accented letters (the
Windows-1252 set); a character outside that set, such as a Polish ł or any non-Latin
script, is refused with its line number, and `--renderer chrome` can print it. Lines
break only at spaces, never at a hyphen. Known limit: the built-in renderer has no
kerning or hyphenation, so its spacing is plainer than a browser's.
`build` keeps a one-line label (a short line straight above a list), and any headings above
it, with the first bullet.
With the built-in renderer, when the headings, a label and its first bullet together are
taller than one page, they are split: a heading can be left on a page of its own, and with
a long enough bullet the label is parted from the bullet as well.

With `--renderer chrome`, the page uses inline CSS and Chrome uses a temporary
profile. Set `CTR_CHROME` to the browser executable if it is outside the usual app
locations and your terminal's `PATH`.

With `--renderer chrome`, if the browser is missing or printing fails, the command keeps an HTML file next
to the requested PDF, with the same stem. Open it locally and use your browser's
Print dialog to save a PDF. Switch off the browser's print headers and footers, and
run the PDF checks manually. See [parse](parse.md) and [page-budget](page-budget.md).

Both destination names are protected. If either already exists, choose a new name or
pass `--force` to allow replacement of a regular file. A failed print keeps an existing
PDF and replaces the fallback HTML only with `--force`. A successful print leaves any
existing HTML alone. The source file stays intact.

After a successful print, `parse` checks for text on every page and for the supplied
name and each contact detail on page 1. Section names are optional. The check also
reports date-format and wrapped-compound findings.
`--max-pages` also runs `page-budget` with the name as its control and reports the
result. The PDF stays available for review when a check finds a problem.

If your configured record folder contains `claims-list.txt`, the command compares
each visible source line, including headings and contact details, with the approved
entries using the [claims matching rules](../specs/claims.md). Matching happens within
each line. Findings give the original line number and distinguish unlisted text from
proposed or refused entries. The command reads the list without checking source
quotes or approval records. Without a configured list, the claims check is skipped.

## Exit codes

- `0` means the PDF was written and the checks that ran passed.
- `1` means at least one check found a problem.
- `2` means the build or a check could not run, or a PDF check came back DEAD. This
  takes precedence over `1`.
