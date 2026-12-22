# Pat Example-000: an invented case study

Everyone and everything here is invented. `python3 scripts/make_showcase.py` builds this
folder, and [docs/showcase.md](../../../docs/showcase.md) says what to look at.

- [posting.txt](posting.txt): a posting from an employer that does not exist.
- `record/`: the source résumés, the suggested sentences (proposals), the claims list and the
  record of approvals (approval rows). The approval rows are written by hand: no person said
  yes, and `approve` was not run.
- `drafts/`: two versions of the résumé with the reason for each change, and
  [the journey page](drafts/journey.html) (download it and open it in a browser).
- `claim-check/`: what `claims` printed for each version:
  [claim-check/v1.txt](claim-check/v1.txt), then [claim-check/v2.txt](claim-check/v2.txt).
- `pdf/`: the page, [pdf/resume.md](pdf/resume.md), what `build` printed about its PDF, and
  after a rebuild the PDF itself, `resume.pdf`, which is not committed.
- `panel/`: a panel run with fake readers. NOT COUNTED (fake readers; scores invented). Its
  result is [panel/result-1.txt](panel/result-1.txt). `panel/reads/` holds the raw files of
  the 12 reads and can be skipped.
