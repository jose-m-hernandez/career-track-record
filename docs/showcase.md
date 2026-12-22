# A case study you can rebuild

career-track-record checks what your résumé says against sentences you have approved, and
records why a draft changed. Here is one invented application run through it.

[examples/showcase/pat-example/](../examples/showcase/pat-example/) holds one invented
application from start to finish: the source résumés and the claims list (approved sentences, each with its source), two versions of a
résumé with the reason for each change, the claim check's output for both, the page `build`
turned into a PDF, what `build` printed, and a panel run (several readers score one page
under a written plan; see [docs/guides/panel.md](guides/panel.md)). Pat Example-000, the
employers and the posting do not exist.

Rebuild the folder from the repository root with one command (Python 3.9 or later):

    python3 scripts/make_showcase.py

It runs this repository's own commands on the invented files in
`tests/fixtures/people/pat-example/`. No model reads anything and nothing is sent. The
approvals are written by hand for this example: no person said yes and `approve` was not run.

## What changed between the two versions

| Change | Reason recorded |
| --- | --- |
| "Led the move" became "Helped move" | the claim check did not pass it, and the record says helped |
| The "Indexed sample maps" line moved first | the posting asks for indexing first |
| The labelling-guide line was added | the posting asks for notes other volunteers can follow |

[drafts/journey.html](../examples/showcase/pat-example/drafts/journey.html) shows the same as
a page. Download it and open it in a browser; GitHub shows its source. The finished résumé is [pdf/resume.md](../examples/showcase/pat-example/pdf/resume.md).

## Three receipts

### A line the claim check refuses

The first version says Pat "led" a move that the record says Pat "helped" with. This is what
`claims` printed, from
[claim-check/v1.txt](../examples/showcase/pat-example/claim-check/v1.txt):

    FAIL  claim-check/v1-lines.txt: 1 of 3 sentences not approved
    claim-check/v1-lines.txt:3: unlisted: Led the move of the society's survey maps into flat storage.
        closest approved sentence, entry #5 (3 of 12 words differ): Helped move the society's survey maps into flat storage.

The second version passes ([what `claims` printed](../examples/showcase/pat-example/claim-check/v2.txt)). The check
read the sentences in the two `-lines.txt` files, which leave out the name, the contact line
and the section heading.

### A panel result that does not count

**NOT COUNTED (fake readers; scores invented)**

The panel in [panel/result-1.txt](../examples/showcase/pat-example/panel/result-1.txt) gives an INCONCLUSIVE verdict under both lenses (the two points of view a reader scores from: recruiter and hiring manager), with a score of 7 on every read of the résumé. The 7 is written in the plan. The run shows what a
panel records and how its rules are applied, and nothing about the résumé.

`NOT COUNTED` is this case study's label, not the program's. In `result-1.txt`,
`lens l1: counted` means only that the lens passed its anchor check: the two sample documents,
one strong and one weak, got the scores the plan told the fake readers to give. Both rules are
INCONCLUSIVE for the reason the file prints: 2 valid strong-anchor reads, at least 3 needed.
This plan has only 2, so neither rule could pass. The `validity` line in `result-1.txt` speaks of models; no model read anything in this run.

### Where things came from

[record/claims-list.txt](../examples/showcase/pat-example/record/claims-list.txt) names, for
each approved sentence, the source file and the words quoted from it. The source paths in the
claims list are relative to `record/`. [docs/provenance.md](provenance.md) lists every file in
this repository, this folder's included, with the harness and model recorded writing to it.
For a generated file, such as a panel reply, that is the session that ran the script, not a
reader that scored the résumé.

## The PDF appears when you rebuild

[pdf/resume.md](../examples/showcase/pat-example/pdf/resume.md) is the text the PDF is made
from. The command above writes `examples/showcase/pat-example/pdf/resume.pdf`, which shows the
invented email address `pat.example@example.invalid`. The PDF is not committed. What `build` printed when it
made and checked the PDF is in
[pdf/checks.txt](../examples/showcase/pat-example/pdf/checks.txt). `claims: skipped` in that
file means `build` had no claims list configured; the claim check ran separately, shown above.
