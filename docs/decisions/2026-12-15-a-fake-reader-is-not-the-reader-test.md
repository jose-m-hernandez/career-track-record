# A fake reader is not the reader test

Date: 2026-12-15

> **The rule.** `status` marks the reader test done only for a run in the
> application's `tests/` folder whose plan names no fake reader and which has
> read the page with a reader that passed the blindness check. A `--reader
> fake` run, a preview that read nothing, or a run whose every reader is marked
> `not-blind` leaves the step open, and `status` names that run.

A fake reader's replies are invented by a rule in the plan. They test the plan,
not the page, so counting them would tell the person a reader had read their
résumé when none had.
A reader that failed the blindness check may know who wrote the page, so `try`
shows its scores as not counted; `status` follows the same line.
