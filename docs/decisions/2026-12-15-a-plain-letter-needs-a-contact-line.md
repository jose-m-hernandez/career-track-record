# A plain letter needs a contact line

Date: 2026-12-15

> **The rule.** A line is a contact line only when the whole line is made of contact
> items (email with a dotted domain, web address, phone, place with postal code,
> city and state such as `Portland, OR` with no postal code, street address), each
> optionally labelled, separated by `|`, `·` or commas. A
> sentence that merely mentions one is ordinary text and keeps needing approval.
> When unsure, it is not a contact line. The plain-letter reading and the claim
> check use this one rule. `start` uses it too, and also takes the first line under
> the name as the person's own contact line when it is labelled `Contact:` (also in
> bold, or after a bullet mark) and holds a contact detail, even with words the rule
> does not read; the claim check still asks for a yes on such a line. A plain letter
> is read into the page format only when every line under its name is a contact
> line; otherwise `version` and `take-back` exit 2 and add nothing.

Exempting a sentence from approval is the dangerous direction. An earlier check
asked only whether a line held something contact-like, so "Built example.com for
clients." became a contact line and skipped approval.

A town with a state code is a contact item because a résumé's header often gives
only the city and state (`Portland, OR | a@example.com`). A town with no state
code is not, and nor is a sentence that merely ends in a state code. The rule
reads the whole item: one to three capitalised words, a comma, and a state code in
capitals, so `Led teams, OR so.`, `Portland, or` and `I moved to Portland, OR`
stay ordinary text.
