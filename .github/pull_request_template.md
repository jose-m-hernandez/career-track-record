## What this changes for the user

<!-- One or two sentences. -->

## Disclose

- [ ] CHANGELOG.md has a line for this change under `## [Unreleased]`
- [ ] A decision this change makes is recorded in `docs/decisions/`
- [ ] Signed spec text is unchanged, and each unsigned revision is named
- [ ] The AI harness and model that wrote the change are in its `docs/provenance.md` row
- [ ] Examples use invented names and figures
- [ ] A live reader was run, or this says it was not
- [ ] Graphics were viewed as GitHub renders them, or this says they were not

## Verify

- [ ] README claims match the commit
- [ ] Every date written is the UTC day (`date -u +%F`)
- [ ] Each edited file's `docs/provenance.md` row has the day of the change

## Test

- [ ] Tests added or updated, and they pass
- [ ] Full suite run as CI runs it (`python3 -m unittest discover -s tests -t . -v`), with the Python version and OS named
- [ ] A test seen to fail without the change is named

## What is not done

<!-- Anything not run, not viewed, or left for a later change. -->
