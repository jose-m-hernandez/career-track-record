# A plain letter needs a contact line

Date: 2026-12-15

> **The rule.** A plain letter is read into the page format only when at least one
> line under its name holds a contact detail: an email or web address, a phone
> number, a postal code or a street number. A contact detail is matched as a whole
> token or pattern, never inside a word. No line under the name may open with
> `Dear`, `Hello`, `Hi`, `To whom` or `To the`. Otherwise the letter is refused,
> `version` and `take-back` exit 2 and add nothing.

A greeting is not a contact line, and neither is prose such as "I work in Florida."
or a bare "@". Before this rule the check accepted both, so a version could be saved
with a contact line that held no contact detail.
