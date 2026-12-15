# A plain letter needs a contact line

Date: 2026-12-15

> **The rule.** A line is a contact line only when the whole line is made of contact
> items (email with a dotted domain, web address, phone, place with postal code,
> street address), each optionally labelled, separated by `|`, `·` or commas. A
> sentence that merely mentions one is ordinary text and keeps needing approval.
> When unsure, it is not a contact line. `start`, the plain-letter reading and the
> claim check use this one rule. A plain letter is read into the page format only
> when every line under its name is a contact line; otherwise `version` and
> `take-back` exit 2 and add nothing.

Exempting a sentence from approval is the dangerous direction. An earlier check
asked only whether a line held something contact-like, so "Built example.com for
clients." became a contact line and skipped approval.
