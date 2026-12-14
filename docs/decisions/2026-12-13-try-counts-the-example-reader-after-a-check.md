# Try counts the example reader after a check

Date: 2026-12-13

> **The rule.** A preview plan from `track-record try` marks its model reader
> `not-blind`. A live run generates a countable plan only after the reader says
> it knows nothing about each supplied candidate name and recognizes a public
> control. The shipped example's API mode sends each read independently with
> no model tools or conversation context.

The preview and the check plans can be opened and inspected before drafts are
sent. Separate API requests keep locally installed agent instructions and
conversation history out of the reads. The name probe checks one observable
route to prior knowledge. It cannot establish what the model might infer from
the wording of the draft.
