# Freeze custom reader prompts by file hash

Date: 2026-12-11

Status: accepted. The maintainer signed it on 2026-12-11.

> **The rule.** An optional `prompt` plan key supplies the exact bytes of every
> read's `PROMPT.txt`. Freeze validates the prompt and records its file hash.

A custom prompt can ask for `READ: none` because the read folder already
identifies the reply. Reusing the file hash for compatibility checks keeps
results based on the same prompt together, even across different file paths.
