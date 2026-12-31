# A minus before a figure is kept

Date: 2026-12-31

> **The rule.** When a prepared quote opens with a figure, a match may not leave
> off a minus sign before that figure. A dash joins only where section 3.5 of
> `docs/specs/claims.md` (R14.1) says it does.

The quote check already refused to drop a minus sign, but the spec did not say
so. A quote `12%` would otherwise be found in a source that says `-12%`, and pass
for a figure the source states with the opposite sign. The owner signed the
wording in R14.1, which states the rule and the cases where a dash joins.
