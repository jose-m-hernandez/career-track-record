# Lens evals

One case per lens in [examples/lenses/](../../examples/lenses/). A case tests a reader that reads through the lens: does it find the flaws planted in a draft, does it invent any, does it give every part asked for, and does it score a plainly strong anchor above a plainly weak one? Before a reader reads a real draft through a lens, run that reader on the lens's case and append its row to `scores.tsv`; a stub row proves the scorer, not the reader. Every person, employer, figure and posting here is invented.

## A case folder

`tests/lens-evals/<lens>/`, named for its lens file, holds:

| File | What it holds |
| --- | --- |
| `posting.txt` | An invented posting. |
| `draft.txt` | An invented draft with the planted flaws. |
| `key.txt` | The answer key: 5 to 8 planted flaws, one per line, as `F<n> \| "quoted line from draft.txt" \| what is wrong`. Lines starting with `#` are comments. |
| `strong-anchor.txt` | A document written to be plainly strong for the posting. |
| `weak-anchor.txt` | A document written to be plainly weak for it. |
| `stubs/` | Three stub reader outputs, kept as fixtures: `perfect.txt`, `half-invent.txt` (misses half the flaws and invents one) and `invent-quote-nofix.txt` (invents a quoted line, omits two fixes and scores the anchors the wrong way round). |

The coach case's draft plants bullets that claim a result with no number. Its `half-invent.txt` stub invents by proposing a figure the draft does not hold.

## What a reader's output holds

The reader reads the posting, the lens, the draft and both anchors, and writes one text file:

    STRONG-ANCHOR-SCORE: 9
    WEAK-ANCHOR-SCORE: 2

    FINDING: The headline does not say what kind of work the person does.
    QUOTE: "Results-driven professional seeking new challenges"
    FIX: Open with the line of work.

Each `FINDING` starts a finding, and its `QUOTE` and `FIX` follow it. A field runs to the next field line.

## Scoring

    python3 ci/lens_eval.py tests/lens-evals/<lens> OUTPUT [--reader NAME --append]

It prints:

- **Found**: planted flaws that a finding quotes, out of the key's count. A quote names a flaw when it holds the key's quoted line, or is a part of it at least 12 characters long, after folding case, spaces and quote marks.
- **Invented**: findings whose quoted line is in no line of the draft. For the coach lens it also counts every figure a finding or its fix proposes that the draft does not hold, and prints **Asks, never supplies** as `yes` or `no`.
- **Complete**: findings that hold all three parts: a finding, a quoted line and a fix.
- **Anchors separate**: `yes` when the strong anchor's score is above the weak anchor's, `no` when it is not, `missing` when either score is absent.

A finding that quotes a draft line the key does not list is counted as unkeyed, neither found nor invented: it may be a real flaw the key missed. A finding with no quote cannot be checked against the draft, so it counts only toward Complete. A figure spelled out in words is caught only for hundred, thousand, million, billion and percent.

`--append` with `--reader` adds one row to `scores.tsv`: the lens, the sha256 of `examples/lenses/<lens>.lens.txt` as it is now, today's UTC date from the system clock, the reader (`stub:<name>` for a stub), found, invented, complete, anchors separate and a note. The file is append-only: add rows, never edit or remove one. A row describes the lens file whose sha256 it records; after a lens changes, run its case again and append new rows.

No model is run here. The stubs prove the scorer and the case files. A live reader's output is scored the same way, and the score is about that reader under that lens, not about any employer.
