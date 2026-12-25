# `track-record page-budget`

Is the PDF within the number of pages and the bullet lengths you set? This check counts them on the finished PDF, not on the document you wrote it in. It never edits, shortens or rewrites anything, and it has no opinion on what length is right: you give the limits.

    track-record page-budget --control "Your Name" --max-pages 2 --max-bullet-lines 4 --warn-bullet-lines 3 resume.pdf

Those numbers are an example, not a default. There is no default limit.

`resume.pdf` stands for your own file. The shipped `examples/good.pdf`, used in [parse](parse.md), has no bullet marks, so with either bullet limit it is `DEAD` and the run exits `2`. With `--max-pages` alone its pages are judged.

## Options

- `--control TEXT`: text that must be in the file, such as your name; letter case is ignored. Every run needs one, so a file read as blank or garbled can't pass as clean. You can give it more than once; finding any one is enough.
- `--max-pages N`: more pages than N is a finding.
- `--max-bullet-lines N`: a bullet of more than N lines is a finding.
- `--warn-bullet-lines N`: a bullet of N lines or more that is not a finding is listed as a warning. The exit code does not change.
- `--mark CHAR`: a character that begins a bullet. You can give it more than once. Any `--mark` replaces the defaults, which are `•`, `◦`, `▪`, `-` and `*`.

Give at least one of the three limits, or the command stops with `cannot run`. Each N is a whole number of 1 or more.

## What it prints

    OK    resume.pdf: 2 bullet(s) looked at, 0 finding(s) (control found)
      page budget: 1 page(s), within the maximum of 1
      page budget: page 1: 8 line(s) (last page)

    FAIL  resume.pdf: 2 bullet(s) looked at, 1 finding(s) (control found)
      page budget: 1 page(s), within the maximum of 1
      page budget: page 1: 8 line(s) (last page)
      page budget: page 1 bullet "Built a reporting tool for": 2 line(s), over the maximum of 1 (finding)

The status line says how many bullets were looked at. Each page has its line count, so you can see how full the last one is. A bullet over a limit is named by its page, its first five words and its line count. These lines quote words from your own file. When a page ends with a line that is no bullet's and the next page starts with a bullet at that line's left position or further right, as when a group label or a heading is parted from its list, a warning quotes the line's first five words; it is not a finding and does not change the exit code.

## How lines and bullets are counted

Line counts come from `pdftotext` and can differ from what the eye sees. The command reads where each word stands on the page and groups words at the same height into one line, so a job title and a date at the right edge are one line. A heading, a name and a page number are lines too.

A bullet starts at its mark. `-` and `*`, and any other plain keyboard character, must be followed by a space. A line without a mark belongs to the bullet above until one of these:

- the next bullet;
- a heading: a line in a clearly different size, a line further left than the mark, or a line level with the mark when the line above still had room for its first word;
- a blank gap;
- a line with a date or a place at the right edge.

Whether a line above had room is judged by how far the running text reaches. Text set flush right, such as a date or a header link, is not running text.

A bullet that runs onto the next page is one bullet with its full length. A page number at the top or foot of a page is stepped over, unless it is indented as the bullet's next line would be.

The file is DEAD when a bullet may go on past the line that seemed to end it, so that its length is not known:

- an indented line on a later page before the next bullet, as when a running header or footer stands inside a bullet;
- below a blank gap, two indented lines in a row, or one that would not have fitted on the line above, as with double spacing inside a bullet;
- an indented line after a piece set at the right edge, or such a piece standing directly between two bullets.

## Exit codes

Exit 0 means within the limits. Exit 1 means over a limit. Exit 2 means no verdict: a file is DEAD, or the command could not run. 2 is not a pass: when one file is DEAD and another fails, read every status line, not only the exit code.

A DEAD line gives its reason after the path:

- `not a PDF; give the PDF file`, `cannot read`, `pdftotext not found` or `pdftotext failed`: the file could not be read. `pdftotext` is part of Poppler.
- `no text; the PDF holds no selectable text (a scan?)`: there is nothing to count. Export the PDF again from the document.
- `page counts differ` or `cannot read the word positions`: the two readings of the file disagree. Export the PDF again.
- `cannot judge the layout at page N line M`: text stands where the check cannot place it. Two columns, a sidebar, a table, rotated text, a deep indent or a label set off from its text by a wide tab all read this way. The check does not guess how such a page is read.
- `a bullet mark stands in the middle of the line`: two columns that share lines read this way. So does a contact line that separates its items with `•`, and, when your bullets start with `-` or `*`, a line such as `Example Corp - Engineer`. A dash inside a date at the right edge is fine.
- `cannot tell where the bullet ... ends`: see above. It names the bullet by its first words.
- `a word has no height`: the positions cannot be used. Export the PDF again.
- `--mark needs one character` stops the run: the mark must be one visible character, also after the text normalisation that turns `…` into three dots.
- `control not found`: none of your controls is in the file.
- `bullet limit not checked: no bullet mark found`: you gave a bullet limit and no line starts with a mark, so no bullet was measured. The file is DEAD, exit 2, and is not a pass. The page limit is still judged, and its line (`within the maximum` or `over the maximum`) is printed under the DEAD line. Some programs draw the bullet as a shape and not as a character; a web page printed with its default list style is one. A symbol font can also give the mark a different character: copy a bullet from the PDF and pass it with `--mark`.

## Known limits

- **One column.** A line is accepted when it starts near the left margin, is centred, or ends at the right margin and is short, like a date. A layout outside these is DEAD, even when a person would read it easily.
- **Columns that can slip through.** A narrow left column whose lines never stand level with, or overlap, a line of the main column; and a right column whose lines end at the right margin or are run together with the left one by a very narrow space, when none of its bullet marks falls in the middle of a line. A right column that uses `-` or `*` beside a left column that uses another mark is one such case.
- **A short bullet set with wide spacing.** Two lines far apart, the first of which had room to spare, read as a bullet and a note, so the bullet is counted as one line.
- **A last line set at the right edge.** A short piece flush right that ends a bullet, with no bullet straight after it, reads as a date and is not counted.
- **Refused though readable.** An indented paragraph of two lines below a bullet and a blank gap, or indented text on a later page before its first bullet, is DEAD.
- **A heading that looks like a wrapped line.** A heading in the same size, level with the mark, directly under a full line, is counted into the bullet above.
- **A paragraph before a list.** The last line of a paragraph that ends a page, with a list starting the next, gets the same warning as a parted label: the two look alike on the page.

The command reads no configuration file and writes nothing; its only inputs are its arguments, the files they name, and the `pdftotext` program that your `PATH` finds.
