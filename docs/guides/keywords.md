# `track-record keywords`

Keep a folder of job postings you've saved yourself, and a table of the terms you care about. The scan shows which terms the postings ask for that your copy never uses. It has three modes: `demand` shows which terms the postings ask for, `coverage` shows which terms your copy uses, and `report` puts the two together and lists the gaps.

Each posting is a `.txt` file whose short header, or `.meta.json` sidecar, records its SHA-256; a posting that no longer matches is refused. [keyword-scan.md § 4](../specs/keyword-scan.md) shows both formats. The term table has the columns `family`, `pattern` and `note`, in that order; it is CSV when its name ends `.csv` and tab-separated otherwise. The names are not checked, so keep the order. In `demand` and `report`, mark at least one family `must-find` in its note, so a run that can't see the postings stops instead of reporting zeros. Mark a term `chosen` when it's your own choice of word.

The tool has no terms of its own and chooses none, so whoever writes the table chooses them. If an assistant drafts the table for you, read and change it before you rely on the result. A pattern is a regular expression, so ask the assistant to say in plain words what each one finds, and run `coverage` on your own copy: a pattern that misses your own wording, such as `led (a )?team` against "Led a night-shift team", can report a gap that is not there. In the table `report` prints, the `family` column names every family in your file, including one found in no posting and no copy. The patterns appear below the table and summary.

    track-record keywords demand   --postings postings/ --terms terms.tsv
    track-record keywords coverage --terms terms.tsv resume.md
    track-record keywords report   --postings postings/ --terms terms.tsv --copy resume.md

It reports gaps and never rewrites your copy or sets a keyword-score target. A `chosen` term is labelled as yours in the report, and the scan never suggests dropping or replacing one your copy uses. See the [keyword scan spec](../specs/keyword-scan.md).

## PDF copy files

`coverage` and `report` accept copy files ending in `.pdf` in any letter case. With Poppler's `pdftotext` on your `PATH`, you can pass the PDF directly.

    track-record keywords coverage --terms terms.tsv resume.pdf
    track-record keywords report --postings postings/ --terms terms.tsv --copy resume.pdf

The scan uses default extraction and counts over all pages together. It folds runs of whitespace, including line and page breaks, to one space in the extracted text. A two-word pattern can match across a line or page break. `--keep-notes` applies only to TypeScript copy. Postings still use `.txt` files.

If any PDF has no extracted letters or digits, or if `pdftotext` is missing, fails or exceeds 60 seconds, the run exits `2` with an error and no table. A file beginning `%PDF-` needs the `.pdf` ending. A plain-text file named `.pdf` fails extraction.

Counts describe the extracted text. Columns can come out in a different order, ligatures can miss a match, and hidden text can count. A mixed PDF with text and image-only pages is counted from the available text. Use [parse](parse.md) to see what each page yielded and [wrapped-compounds](wrapped-compounds.md) to find words that extraction joins at a wrapped hyphen, such as `crossfunctional`.

## A worked example

The files below are in `examples/keywords/`, invented, and the commands run green on them from the top folder of your clone.

**A posting needs a record of its hash.** A posting you save by hand is the easiest with a sidecar: save the job text as `postings/care-manager.txt`, then write a file beside it named `postings/care-manager.txt.meta.json`:

    {
      "format": "raw-posting-with-sidecar",
      "source_url": "https://example.com/jobs/care-manager",
      "bytes": 247,
      "sha256": "09bda8265d4b4efe4c0d42083bbc9d48841a7325242cca51a2e8aac48a0d2a8a"
    }

`source_url` must start with `https://`, or be exactly `pasted` for posting text you pasted in and have no web address for. Never make up an address. `bytes` and `sha256` describe the posting file exactly as saved, so change one character of the posting and you must redo both. Get the size and the hash with Python, which works the same on macOS, Linux and Windows:

    python3 -c "import os,sys;print(os.path.getsize(sys.argv[1]))" examples/keywords/postings/care-manager.txt
    python3 -c "import hashlib,sys;print(hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" examples/keywords/postings/care-manager.txt

On Windows use `python` if that is the command you have. `shasum -a 256 FILE` on macOS and Linux, or `certutil -hashfile FILE SHA256` on Windows, print the same hash; the Windows one was not run for this guide. [`track-record save-posting`](save-posting.md) writes the sidecar, hash included, for you.

**The other form is a header.** `examples/keywords/postings/support-lead.txt` starts with six header lines and then the job text. This is the form a fetch tool writes; it is harder by hand, because its `sha256` is the hash of the text after the header, with no line break added at the end, and many editors add one:

    source_url: https://example.com/jobs/support-lead
    api_endpoint: https://example.com/api/jobs/support-lead
    fetched_at: 2026-01-15T09:00:00Z
    http_status: 200
    sha256: 4db3f35cf7f352de2b622cba5944069bced330073beedcd496c35838e55fdb17
    bytes: 306
    Support Operations Lead
    Brightfield Goods, remote
    ...

A posting with neither a header nor a sidecar is refused, and the error says so.

**The term table** is `examples/keywords/terms.tsv`: one header row and then one row per term, with the three columns separated by a tab (not spaces). The pattern is a regular expression, matched without regard to case; the note may be empty.

    family	pattern	note
    help-desk	help desk	must-find
    reply-templates	reply templates?
    reporting	report(ing)?

`help-desk` is marked `must-find`: it has to appear in the postings, or the run stops, because zero hits could mean the scan could not see them.

**Run it.** `resume.txt` is an invented copy to check:

    track-record keywords demand   --postings examples/keywords/postings --terms examples/keywords/terms.tsv
    track-record keywords coverage --terms examples/keywords/terms.tsv examples/keywords/resume.txt
    track-record keywords report   --postings examples/keywords/postings --terms examples/keywords/terms.tsv --copy examples/keywords/resume.txt

Each exits 0. The report's summary line is `Keywords: reply-templates (100% of postings, 0 in copy)`: both postings ask for reply templates and the copy never says so.
