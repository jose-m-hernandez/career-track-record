# Panel run

NOT COUNTED (fake readers; scores invented)

Both readers are the built-in `fake`, which replies with the scores written in `plan.txt`.
No model read anything. The verdicts in `result-1.txt` test the plan's rules and say nothing
about the résumé.

`NOT COUNTED` is this case study's label, not the program's. In `result-1.txt`,
`lens l1: counted` means only that the lens passed its anchor check: the two sample documents,
one strong and one weak, got the scores the plan told the fake readers to give. Both rules are INCONCLUSIVE for the
reason the file prints: 2 valid strong-anchor reads, at least 3 needed. Its `validity` line
speaks of models; no model read anything in this run.
