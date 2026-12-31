# Build a PDF from Markdown

Edit one UTF-8 Markdown file to make a résumé or cover letter. The command writes the
PDF itself, with nothing else installed: no browser and no Poppler. If `pdftotext` (from
Poppler) is installed, the checks use it; if not, the default renderer's checks read back the PDF this command
wrote. `--renderer chrome` prints the same page with a local Chrome or Chromium instead; its checks need `pdftotext`, and without it they report DEAD and the run exits `2`.
`build` makes a PDF from the Markdown you already have and leaves that file as it is.
For an application made with `track-record start`, `finish` makes the two files to send,
the Markdown and the PDF, and checks one against the other ([start](start.md)).

The two example files are in the downloaded folder, so run these from that folder, or give
their full paths. Each PDF is written to the folder you run the command from.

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
| `Title: Volunteer Coordinator \| Tool Libraries` directly after your name | A title line under your name, without the `Title:` marker |
| `Contact: mira.tern@example.invalid` after your name, or after the title line | One contact detail per line, without the `Contact:` marker. Consecutive contact lines print on one row, with `·` between them |
| `Contact: [www.example.invalid/mira](https://www.example.invalid/mira)` among the contact lines | A contact line that shows the label and opens the address when clicked ([links](#links)). It shares the row with the others |
| `## Experience` | A section heading |
| `### Volunteer Coordinator, Larkfen Tool Library \| 2022-04 – Present` below a section heading | A role line with its title and dates |
| `### Larkfen Tool Library \| 2022-04 – Present \| Volunteer Coordinator` below a section heading | A job line in three parts: employer, dates, title ([job lines](#three-part-job-lines)) |
| `- Wrote a shift handover checklist.` | A bullet in a single-level list |
| An ordinary line of text | A paragraph |

Give at least one contact detail and some body content. Put all contact lines before
the body. A cover letter can use paragraphs for its greeting, body and sign-off.
The title line is optional. A page takes one, only as the first line after your name,
so before every contact line. It may hold a pipe. A line that starts with `Title: `
anywhere else is refused. A title line states something about you, so `finish` asks for
your yes on it as for a summary paragraph, with or without a figure in it.

For a role, write `YYYY`, `YYYY-MM` or `Mon YYYY`, where `Mon` is exactly one of `Jan`,
`Feb`, `Mar`, `Apr`, `May`, `Jun`, `Jul`, `Aug`, `Sep`, `Oct`, `Nov` or `Dec`. To make a
range, add a spaced en dash or hyphen and another date or `Present`. The PDF preserves
the role's pipe and dates. Use one date form on a page: the `parse` check reports date
ranges in two forms, such as `Mar 2011` in one and `2022-04` in another, as a warning.

Use one space after markers. Keep lines free of indentation, tabs and other
control characters. Spaces at the end of a line are ignored. The subset excludes other Markdown constructs such as links
other than a [contact link](#links), images, emphasis, numbered lists, nested lists, tables, block quotes, code and inline
HTML. A source error names its original line number.

## Three-part job lines

A job line may be written `### Employer | Dates | Title`. Employer and title are not empty
and hold no `|`, and the dates take the forms above. With `--stylesheet` the bars are not
printed: the parts are separate elements, `.employer`, `.date` and `.role-title`, in that
order, and the title is on a line of its own unless your stylesheet lays the job line out
otherwise. Without a stylesheet, and in the files `finish` makes, the line prints as written.
The claims check reads the whole line.

A date at the right edge often fails the order check; move it beside the employer.
This stylesheet keeps the date there, puts the title on the next line and sizes the bullet mark:

```css
.role-title { display: block; }
.mark { font-size: 9pt; margin-right: 4pt; }
```

## Links

A `Contact:` line can be one link, `[label](address)`, when the link is its whole value.
A link on any other line, or with other text or a second link beside it, is refused.

- The address starts with `https://` or `mailto:`, is printable ASCII and holds no space,
  bracket or parenthesis.
- The label follows the rules for any contact value.

The page shows the label alone, and both renderers make it clickable. A link covers its own
label, not the `·` after it; a label too long for one row has a link on each piece. After writing the
PDF, `build` prints `link: label -> address` for each link. `finish` prints the same for each
link in a PDF it lists, naming the document: `resume link: label -> address` or
`letter link: label -> address`. Read those lines: a label does not have to match where it
points. Neither command opens the address.

`build`, `start`, `version` and `finish` judge the line by its label. A label that is a
contact detail, such as `www.example.invalid/mira`, needs no approval, and a label such as
`GitHub` needs approval. `approve` takes a label under three words, as that
one is, only on a statement line, when it is a whole line of a file under
`sources/answers/` ([approve](approve.md#your-own-words-or-confirmed-wording)).
`change-page`, `polish` and `track-record claims` run directly on the Markdown file are
different: they check the file as written, so they read the link with its address and treat
the line as not approved.

## Use a local stylesheet

Save these rules in `resume.css` and add `--renderer chrome --stylesheet resume.css`
to the résumé command above. Chrome reads your rules after the built-in styles.

```css
body { font-family: Georgia, serif; }
.date { color: #305878; }
```

Use `.name`, `.title`, `.contact`, `.section`, `.role`, `.bullet` and `.paragraph` to
style each kind of line. Each bullet's mark is `.mark`: `font-size` sets its size and
`margin-right` its gap. The `·` after a contact line is its own element, `.contact-dot`. A
stylesheet can hide it with `.contact-dot { display: none; }`. The order check does not require
this dot. A three-part job line has the elements named above. In a two-part
role line, `.date` covers the text after the last comma if it contains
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

## Bold terms

`--bold terms.txt`, with `--stylesheet`, bolds the terms of a UTF-8 `.txt` file of at most
64 KiB, one term a line. Empty lines and lines starting `#` are skipped. A term is bolded in
bullets and paragraphs only, where the case matches and no letter or digit touches it; longer
terms are taken first, and a match that overlaps bold text is passed over. The words do not
change. `build` prints `bold: N of M terms found` and, for each term bolded nowhere,
`bold: line L of the list matched nothing`. It prints no term, and a miss does not change
the exit status.

## Your own font

`--font FONT`, with `--stylesheet`, declares the family `ctr-font`, and `--font-bold FONT`
adds its bold weight. Name the family in your stylesheet to use it:

```css
body { font-family: ctr-font; }
```

A font is a `.ttf`, `.otf`, `.woff` or `.woff2` file of at most 5 MiB, in the folder that holds
the stylesheet (links followed) or in a folder below it. Its name holds no credential word and
its first bytes are those of the kind the name says. `build` places the font's data in the
page, so the PDF, and the HTML kept after a failed print, carry it: you need the right to
embed it. `build` does not check that the browser accepted the font. A font decides what
each letter looks like, and every check reads the text, so use only a font you trust.

## PDF title

`--title-hash` makes the PDF title `Name (xxxxxxxx)`, the first 8 hex digits of the SHA-256
of the source file's bytes, so you can tell which source a PDF came from. It works with both
renderers.

## Order check

With `--stylesheet`, `build` compares the words and punctuation `pdftotext` reads with the
page's, in order, ignoring case and bullet marks. It prints `order: OK, N words in page order`
or the first difference, which exits `1`. Rules that move text (`float`, flex or grid,
`order`, positioning, columns), hide it or add it (`display: none`, `content:`), or set two
pieces far apart can fail it. Ligatures in some fonts may too. Without `pdftotext` it prints
`order: cannot run: pdftotext not found` and the run exits `2`.

## Output and checks

The PDF uses one column and US Letter pages with 0.65in margins. Text is near black, the
contact lines are grey, section headings are brown, and a thin brown rule runs under the
contact lines. Consecutive contact lines print on one row, in order, each but the last
followed by `·` (a line that already ends in `·` gets no second one). A line that does not
fit in what is left of the row starts the next row, and only a line wider than a whole row
is broken. A line that fits a row but not with its `·` stays whole, and the `·` starts the
next row. A program that reads the PDF line by line gets several details in one line,
told apart by the `·`. The built-in renderer uses the standard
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

With `--renderer chrome`, a program the browser started and left running does not by itself cost you the PDF. When the browser does not close in time, or ends with an error, `build` keeps the PDF only if the browser reported that it wrote the whole file.

Both destination names are protected. If either already exists, choose a new name or
pass `--force` to allow replacement of a regular file. A failed print keeps an existing
PDF and replaces the fallback HTML only with `--force`. A successful print leaves any
existing HTML alone. The source file stays intact.

After a successful print, `parse` checks for text on every page and for the supplied
name and each contact detail on page 1. Section names are optional. The check also
reports date-format and wrapped-compound findings.
`--max-pages` also runs `page-budget` with the name as its control and reports the
result. The PDF stays available for review when a check finds a problem.

If your configured record folder has a claims list, `record/claims.csv`, or
`claims-list.txt` in an earlier folder, the command compares
each visible source line with the approved
entries using the [claims matching rules](../specs/claims.md). Matching happens within
each line. A contact line made wholly of contact details (an email or web address, a phone
number, a place or a street address) is not compared, linked or not. Your name or a section heading is compared only when it holds a first-person sentence or a figure other than a year, as `version` and `finish` do. A number from 1900 to 2099 followed by a space and a lower-case word, as in `2000 customers`, counts as a figure, not a year, unless the word is `to`, `through`, `until`, `and`, `or` or `present`.
A count written another way, such as `2000+ customers`,
`2000 SQL queries` or `Led a 2000-person team`, is read as a year and
not reported, so check such a heading yourself.
Findings give the original line number and distinguish unlisted text from
proposed or refused entries. The command reads the list without checking source
quotes or approval records. Without a configured list, the claims check is skipped, and the line under `claims: skipped` says how to turn it on: name your record folder with `track-record setup --folder FOLDER`.

## Exit codes

- `0` means the PDF was written and the checks that ran passed.
- `1` means at least one check found a problem.
- `2` means the build or a check could not run, or a PDF check came back DEAD. This
  takes precedence over `1`.

When the PDF was written and the exit code is not `0`, the last line starts `Not passed:`,
and the line before it says how the checks of the PDF file and the claims check each did,
with the numbers of the lines not approved. Do not send that PDF. Fix what the checks report, then run the command again with
`--force`, which replaces it.
