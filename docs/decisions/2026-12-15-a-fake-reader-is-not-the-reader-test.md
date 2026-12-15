# A fake reader is not the reader test

Date: 2026-12-15

> **The rule.** `status` marks the reader test done only for a run in the
> application's `tests/` folder whose plan names no fake reader and which has
> read the page. A `--reader fake` run, or a preview that read nothing, leaves
> the step open, and `status` names that run.

A fake reader's replies are invented by a rule in the plan. They test the plan,
not the page, so counting them would tell the person a reader had read their
résumé when none had.
