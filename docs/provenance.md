# Provenance

This ledger lists every file in the repository once, with the harness and model recorded writing to it and the day (UTC) of the latest recorded write. A filled row names every harness and model that the maintainer's local session records show writing to the file. It does not say who created the file, or that nothing else wrote to it. `not recorded` means those records hold no write to the file; most files written before 2026-11-01 have none. A change that adds or edits a file updates that file's row in the same change. `tests/test_provenance.py` fails if a file has no row, a row has no file, or the table has any column other than these four. The ledger lists itself.

| path | harness | model | date |
| --- | --- | --- | --- |
| .github/CODEOWNERS | not recorded | not recorded | not recorded |
| .github/ISSUE_TEMPLATE/bug_report.md | claude-code | claude-sonnet-5-5 | 2026-11-21 |
| .github/ISSUE_TEMPLATE/feature_request.md | claude-code | claude-sonnet-5-5 | 2026-11-20 |
| .github/pull_request_template.md | claude-code | claude-haiku-5-5 | 2026-12-14 |
| .github/workflows/ci.yml | claude-code | claude-haiku-5-5, claude-sonnet-5-5, claude-sonnet-5-6 | 2026-12-29 |
| .gitignore | claude-code, codex | claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2026-12-22 |
| AGENTS.md | claude-code, codex | claude-fable-5-1, claude-haiku-5-5, claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2026-12-26 |
| CHANGELOG.md | claude-code, codex | claude-fable-5-1, claude-fable-5-2, claude-haiku-5-5, claude-opus-5-5, claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2027-01-01 |
| CODE_OF_CONDUCT.md | claude-code | claude-sonnet-5-5 | 2026-11-20 |
| CONTRIBUTING.md | claude-code | claude-haiku-5-5, claude-sonnet-5-5, claude-sonnet-5-6 | 2026-12-26 |
| LICENSE | not recorded | not recorded | not recorded |
| LICENSE-COMMERCIAL.md | not recorded | not recorded | not recorded |
| METHOD.md | claude-code, codex | claude-fable-5-1, claude-haiku-5-5, claude-opus-5-5, claude-sonnet-5-5, gpt-6 | 2026-12-22 |
| README.md | claude-code, codex | claude-fable-5-1, claude-haiku-5-5, claude-opus-5-5, claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2027-01-01 |
| SECURITY.md | not recorded | not recorded | not recorded |
| SUPPORT.md | claude-code | claude-sonnet-5-5 | 2026-11-20 |
| ci/__init__.py | not recorded | not recorded | not recorded |
| ci/barred_strings.py | claude-code | claude-sonnet-5-6 | 2026-12-26 |
| ci/forced_failures.py | claude-code | claude-opus-5-5, claude-sonnet-5-5 | 2026-11-23 |
| ci/hygiene.py | claude-code, codex | claude-haiku-5-5, claude-opus-5-5, claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2026-12-26 |
| ci/lens_eval.py | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-27 |
| ci/requirements-build.txt | claude-code | claude-sonnet-5-5 | 2026-11-16 |
| ci/run_shards.py | claude-code | claude-haiku-5-5, claude-sonnet-5-5 | 2026-12-16 |
| docs/README.md | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-25 |
| docs/commands.md | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-26 |
| docs/decisions/2026-10-19-claude-md-is-a-one-line-bridge-to-agents-md.md | not recorded | not recorded | not recorded |
| docs/decisions/2026-10-19-the-changelog-follows-keep-a-changelog-and-semver.md | not recorded | not recorded | not recorded |
| docs/decisions/2026-10-19-what-was-read-of-career-ops-and-how-it-reached-this-repo.md | not recorded | not recorded | not recorded |
| docs/decisions/2026-10-27-a-test-modules-main-guard-is-last.md | not recorded | not recorded | not recorded |
| docs/decisions/2026-10-27-agents-md-is-the-only-instruction-file.md | not recorded | not recorded | not recorded |
| docs/decisions/2026-10-27-committed-files-are-utf-8.md | not recorded | not recorded | not recorded |
| docs/decisions/2026-10-27-known-limits-sit-beside-their-tests.md | claude-code | claude-opus-5-5 | 2026-11-05 |
| docs/decisions/2026-10-27-one-module-per-outside-program.md | not recorded | not recorded | not recorded |
| docs/decisions/2026-10-29-a-reader-command-is-the-one-outside-program-a-user-names.md | not recorded | not recorded | not recorded |
| docs/decisions/2026-11-01-every-file-has-a-provenance-row.md | claude-code | claude-sonnet-5-5 | 2026-11-01 |
| docs/decisions/2026-11-05-the-reader-commands-share-one-harness.md | claude-code | claude-fable-5-1, claude-opus-5-5, claude-sonnet-5-5 | 2026-11-14 |
| docs/decisions/2026-11-14-every-date-a-change-writes-is-the-utc-day.md | claude-code | claude-sonnet-5-5 | 2026-11-14 |
| docs/decisions/2026-11-14-no-file-ships-with-a-sentence-still-to-be-worded.md | claude-code | claude-sonnet-5-5 | 2026-11-14 |
| docs/decisions/2026-12-11-freeze-custom-reader-prompts-by-file-hash.md | claude-code, codex | claude-haiku-5-5, gpt-6 | 2026-12-12 |
| docs/decisions/2026-12-13-packet-plans-require-a-rule.md | codex | gpt-6 | 2026-12-13 |
| docs/decisions/2026-12-13-the-change-page-shows-only-what-existing-output-says.md | claude-code | claude-haiku-5-5 | 2026-12-24 |
| docs/decisions/2026-12-13-the-walking-skill-is-read-only-when-pointed-at.md | not recorded | not recorded | not recorded |
| docs/decisions/2026-12-13-try-counts-the-example-reader-after-a-check.md | codex | gpt-6 | 2026-12-13 |
| docs/decisions/2026-12-15-a-fake-reader-is-not-the-reader-test.md | claude-code | claude-opus-5-5 | 2026-12-15 |
| docs/decisions/2026-12-15-a-plain-letter-needs-a-contact-line.md | claude-code | claude-haiku-5-5, claude-sonnet-5-5, claude-sonnet-5-6 | 2026-12-22 |
| docs/decisions/2026-12-15-a-refused-version-exits-2.md | claude-code | claude-opus-5-5 | 2026-12-15 |
| docs/decisions/2026-12-15-an-edited-proposals-file-is-never-overwritten.md | claude-code | claude-haiku-5-5 | 2026-12-15 |
| docs/decisions/2026-12-15-job-lines-need-a-yes-offered-in-one-step.md | claude-code | claude-opus-5-5 | 2026-12-15 |
| docs/decisions/2026-12-15-only-known-section-names-become-headings.md | claude-code | claude-haiku-5-5 | 2026-12-15 |
| docs/decisions/2026-12-15-setup-makes-the-start-layout.md | claude-code | claude-opus-5-5 | 2026-12-15 |
| docs/decisions/2026-12-19-panel-is-packets-base-for-now.md | claude-code | claude-haiku-5-5 | 2026-12-19 |
| docs/decisions/2026-12-19-two-outside-programs-a-reader-command-and-chrome-with-renderer-chrome.md | claude-code | claude-haiku-5-5, claude-sonnet-5-5 | 2026-12-22 |
| docs/decisions/2026-12-22-the-fixed-programs-ctr-starts.md | claude-code | claude-sonnet-5-6 | 2026-12-23 |
| docs/decisions/2026-12-31-a-minus-before-a-figure-is-kept.md | claude-code | claude-haiku-5-5 | 2026-12-31 |
| docs/exit-codes.md | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-26 |
| docs/guides/ab.md | claude-code, codex | claude-haiku-5-5, claude-opus-5-5, claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2026-12-31 |
| docs/guides/absence.md | claude-code | claude-haiku-5-5, claude-sonnet-5-5, claude-sonnet-5-6 | 2026-12-25 |
| docs/guides/answers.md | claude-code | claude-haiku-5-5, claude-opus-5-6, claude-sonnet-5-6 | 2026-12-26 |
| docs/guides/approve.md | claude-code, codex | claude-haiku-5-5, claude-sonnet-5-6, gpt-6 | 2026-12-25 |
| docs/guides/authorship.md | claude-code, codex | claude-haiku-5-5, claude-sonnet-5-6, gpt-6 | 2026-12-29 |
| docs/guides/barred.md | claude-code | claude-sonnet-5-5, claude-sonnet-5-6 | 2026-12-23 |
| docs/guides/build.md | claude-code, codex | claude-haiku-5-5, claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2026-12-30 |
| docs/guides/career-spine.md | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-25 |
| docs/guides/change-page.md | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2027-01-01 |
| docs/guides/claims.md | claude-code, codex | claude-haiku-5-5, claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2026-12-25 |
| docs/guides/composition.md | claude-code | claude-haiku-5-5, claude-sonnet-5-5, claude-sonnet-5-6 | 2026-12-25 |
| docs/guides/drafts.md | claude-code | claude-haiku-5-5, claude-opus-5-5, claude-sonnet-5-5, claude-sonnet-5-6 | 2026-12-25 |
| docs/guides/find-lines.md | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-26 |
| docs/guides/gather-authors.md | claude-code, codex | claude-haiku-5-5, claude-sonnet-5-5, gpt-6 | 2026-12-21 |
| docs/guides/gather-fleet.md | claude-code, codex | claude-sonnet-5-6, gpt-6 | 2026-12-26 |
| docs/guides/gather.md | claude-code, codex | claude-haiku-5-5, claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2026-12-27 |
| docs/guides/grades.md | claude-code | claude-haiku-5-5, claude-sonnet-5-5, claude-sonnet-5-6 | 2026-12-25 |
| docs/guides/interview-answers.md | claude-code | claude-haiku-5-5, claude-sonnet-5-5, claude-sonnet-5-6 | 2026-12-25 |
| docs/guides/keyword-count.md | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-22 |
| docs/guides/keywords.md | claude-code, codex | claude-haiku-5-5, claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2026-12-23 |
| docs/guides/method-rules.md | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-25 |
| docs/guides/number-questions.md | claude-code | claude-haiku-5-5, claude-sonnet-5-5, claude-sonnet-5-6 | 2026-12-25 |
| docs/guides/outreach.md | claude-code | claude-haiku-5-5, claude-sonnet-5-5, claude-sonnet-5-6 | 2026-12-25 |
| docs/guides/packet.md | claude-code, codex | claude-haiku-5-5, claude-opus-5-5, claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2026-12-25 |
| docs/guides/page-budget.md | claude-code | claude-haiku-5-5, claude-sonnet-5-5, claude-sonnet-5-6 | 2026-12-25 |
| docs/guides/panel.md | claude-code, codex | claude-haiku-5-5, claude-opus-5-5, claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2026-12-25 |
| docs/guides/parse.md | claude-code | claude-haiku-5-5, claude-sonnet-5-5, claude-sonnet-5-6 | 2026-12-28 |
| docs/guides/pay-answer.md | claude-code | claude-opus-5-6, claude-sonnet-5-6 | 2026-12-22 |
| docs/guides/polish.md | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-23 |
| docs/guides/ready.md | claude-code, codex | claude-haiku-5-5, claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2026-12-25 |
| docs/guides/recall.md | claude-code | claude-sonnet-5-5 | 2026-11-20 |
| docs/guides/record.md | claude-code | claude-sonnet-5-5, claude-sonnet-5-6 | 2026-12-25 |
| docs/guides/research-employer.md | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-26 |
| docs/guides/resume-topics.md | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-26 |
| docs/guides/review-round.md | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-25 |
| docs/guides/save-posting.md | claude-code | claude-sonnet-5-5, claude-sonnet-5-6 | 2026-12-25 |
| docs/guides/scoring.md | claude-code | claude-sonnet-5-5 | 2026-11-20 |
| docs/guides/setup.md | claude-code | claude-haiku-5-5, claude-opus-5-5, claude-sonnet-5-5, claude-sonnet-5-6 | 2026-12-27 |
| docs/guides/start.md | claude-code, codex | claude-haiku-5-5, claude-opus-5-5, claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2027-01-01 |
| docs/guides/structure-read.md | claude-code | claude-sonnet-5-5, claude-sonnet-5-6 | 2026-12-22 |
| docs/guides/tailoring.md | claude-code | claude-haiku-5-5, claude-sonnet-5-5, claude-sonnet-5-6 | 2026-12-25 |
| docs/guides/testing-a-review.md | claude-code | claude-sonnet-5-5 | 2026-11-20 |
| docs/guides/tone.md | claude-code | claude-haiku-5-5, claude-sonnet-5-5, claude-sonnet-5-6 | 2026-12-25 |
| docs/guides/trail.md | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-28 |
| docs/guides/try.md | claude-code, codex | claude-opus-5-5, claude-sonnet-5-5, gpt-6 | 2027-01-01 |
| docs/guides/walkthrough.md | claude-code | claude-haiku-5-5, claude-opus-5-5, claude-sonnet-5-5, claude-sonnet-5-6 | 2026-12-23 |
| docs/guides/wrapped-compounds.md | claude-code, codex | claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2026-12-23 |
| docs/guides/writing.md | claude-code | claude-haiku-5-5, claude-sonnet-5-5, claude-sonnet-5-6 | 2026-12-25 |
| docs/install.md | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-28 |
| docs/lead-visual.svg | not recorded | not recorded | not recorded |
| docs/mapping-visual.svg | not recorded | not recorded | not recorded |
| docs/provenance.md | claude-code, codex | claude-fable-5-1, claude-fable-5-2, claude-haiku-5-5, claude-opus-5-5, claude-opus-5-6, claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2027-01-01 |
| docs/readme-visual.svg | claude-code, codex | claude-haiku-5-5, gpt-6 | 2026-12-12 |
| docs/record-model.md | claude-code | claude-sonnet-5-5 | 2026-11-16 |
| docs/review-readme-built-stages.md | not recorded | not recorded | not recorded |
| docs/review.md | claude-code, codex | claude-haiku-5-5, claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2026-12-27 |
| docs/showcase.md | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| docs/specs/absence.md | claude-code | claude-sonnet-5-5, claude-sonnet-5-6 | 2026-12-23 |
| docs/specs/approve.md | claude-code | claude-haiku-5-5, claude-sonnet-5-5, claude-sonnet-5-6 | 2027-01-01 |
| docs/specs/authorship.md | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| docs/specs/barred.md | claude-code | claude-fable-5-2, claude-haiku-5-5, claude-opus-5-5, claude-sonnet-5-5, claude-sonnet-5-6 | 2026-12-23 |
| docs/specs/claims-placement.md | claude-code | claude-sonnet-5-6 | 2026-12-23 |
| docs/specs/claims.md | claude-code | claude-haiku-5-5, claude-opus-5-5, claude-sonnet-5-5, claude-sonnet-5-6 | 2027-01-01 |
| docs/specs/cli-revision-keyword-polish.md | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-23 |
| docs/specs/cli.md | claude-code, codex | claude-fable-5-1, claude-haiku-5-5, claude-opus-5-5, claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2027-01-01 |
| docs/specs/decision-trail.md | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2027-01-01 |
| docs/specs/drafts-sends.md | claude-code | claude-sonnet-5-6 | 2027-01-01 |
| docs/specs/drafts.md | claude-code | claude-haiku-5-5, claude-opus-5-5, claude-sonnet-5-5, claude-sonnet-5-6 | 2027-01-01 |
| docs/specs/find-lines.md | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-22 |
| docs/specs/gather-add.md | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-26 |
| docs/specs/keyword-polish-checks.md | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-23 |
| docs/specs/keyword-scan.md | claude-code | claude-haiku-5-5, claude-sonnet-5-5, claude-sonnet-5-6 | 2026-12-23 |
| docs/specs/packet.md | claude-code, codex | claude-haiku-5-5, claude-sonnet-5-6, gpt-6 | 2027-01-01 |
| docs/specs/parse.md | claude-code | claude-haiku-5-5, claude-sonnet-5-5, claude-sonnet-5-6 | 2026-12-28 |
| docs/specs/reader-ab-aa-band.md | claude-code | claude-sonnet-5-5 | 2026-11-19 |
| docs/specs/reader-ab.md | claude-code, codex | claude-haiku-5-5, claude-opus-5-5, claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2027-01-01 |
| docs/specs/reader-panel.md | claude-code, codex | claude-fable-5-1, claude-haiku-5-5, claude-opus-5-5, claude-sonnet-5-5, gpt-6 | 2026-12-14 |
| docs/specs/reader-preflight.md | claude-code, codex | claude-opus-5-5, claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2026-12-22 |
| docs/specs/ready.md | claude-code | claude-haiku-5-5, claude-sonnet-5-5 | 2026-12-15 |
| docs/specs/record-check.md | claude-code | claude-haiku-5-5, claude-sonnet-5-5, claude-sonnet-5-6 | 2026-12-23 |
| docs/specs/record-ingest.md | claude-code | claude-sonnet-5-6 | 2026-12-23 |
| docs/specs/roles.md | claude-code | claude-sonnet-5-6 | 2026-12-23 |
| docs/specs/save-posting.md | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-22 |
| docs/specs/series.md | claude-code, codex | claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2026-12-23 |
| docs/specs/standing-answers.md | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-26 |
| docs/specs/storage.md | claude-code, codex | claude-haiku-5-5, claude-opus-5-5, claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2027-01-01 |
| docs/specs/tone-and-tells.md | claude-code | claude-opus-5-5, claude-sonnet-5-6 | 2026-12-23 |
| docs/specs/version-metadata-gap-report.md | not recorded | not recorded | not recorded |
| docs/specs/work-search-fields.md | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-22 |
| docs/specs/wrapped-compounds.md | claude-code | claude-sonnet-5-5, claude-sonnet-5-6 | 2026-12-23 |
| docs/trust.md | not recorded | not recorded | not recorded |
| docs/you-decide-visual.svg | not recorded | not recorded | not recorded |
| examples/ab-fake-plan.txt | claude-code | claude-sonnet-5-5 | 2026-11-20 |
| examples/ab-first-plan.txt | claude-code, codex | claude-sonnet-5-5, gpt-6 | 2026-12-15 |
| examples/ab-first/posting.txt | claude-code | claude-sonnet-5-5 | 2026-11-17 |
| examples/ab-first/resume-base.txt | claude-code | claude-sonnet-5-5 | 2026-11-17 |
| examples/ab-first/resume-skills-top.txt | claude-code | claude-sonnet-5-5 | 2026-11-17 |
| examples/build/letter.md | codex | gpt-6 | 2026-12-13 |
| examples/build/resume.md | codex | gpt-6 | 2026-12-13 |
| examples/first-release/approvals.tsv | not recorded | not recorded | not recorded |
| examples/first-release/claims-list.txt | not recorded | not recorded | not recorded |
| examples/first-release/draft.txt | not recorded | not recorded | not recorded |
| examples/first-release/expected-change-page.md | claude-code | claude-haiku-5-5 | 2026-12-26 |
| examples/first-release/placeholders.txt | not recorded | not recorded | not recorded |
| examples/first-release/postings/support-coordinator.txt | not recorded | not recorded | not recorded |
| examples/first-release/postings/support-coordinator.txt.meta.json | not recorded | not recorded | not recorded |
| examples/first-release/proposals.txt | not recorded | not recorded | not recorded |
| examples/first-release/sources/resume-2023.txt | not recorded | not recorded | not recorded |
| examples/first-release/terms.tsv | not recorded | not recorded | not recorded |
| examples/gather-evidence/evidence.txt | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-23 |
| examples/gather-evidence/facts.csv | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-23 |
| examples/gather-evidence/jobs.csv | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-23 |
| examples/gather-evidence/sources.csv | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-23 |
| examples/good.pdf | claude-code | claude-sonnet-5-5 | 2026-11-19 |
| examples/keywords/postings/care-manager.txt | claude-code | claude-sonnet-5-5 | 2026-11-17 |
| examples/keywords/postings/care-manager.txt.meta.json | claude-code | claude-sonnet-5-5 | 2026-11-17 |
| examples/keywords/postings/support-lead.txt | claude-code | claude-sonnet-5-5 | 2026-11-17 |
| examples/keywords/resume.txt | claude-code | claude-sonnet-5-5 | 2026-11-17 |
| examples/keywords/terms.tsv | claude-code | claude-sonnet-5-5 | 2026-11-17 |
| examples/lens-pass-plan.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/lenses/coach.lens.txt | not recorded | not recorded | not recorded |
| examples/lenses/crawler.lens.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/lenses/hiring-manager.lens.txt | not recorded | not recorded | not recorded |
| examples/lenses/machine-reader.lens.txt | not recorded | not recorded | not recorded |
| examples/lenses/peer-engineer.lens.txt | not recorded | not recorded | not recorded |
| examples/lenses/product-or-exec.lens.txt | not recorded | not recorded | not recorded |
| examples/lenses/recruiter.lens.txt | not recorded | not recorded | not recorded |
| examples/lenses/screener.lens.txt | not recorded | not recorded | not recorded |
| examples/lenses/site.lens.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/lenses/skeptic.lens.txt | not recorded | not recorded | not recorded |
| examples/panel-fake-plan.txt | codex | gpt-6 | 2026-12-15 |
| examples/panel-first/anchor-strong.txt | codex | gpt-6 | 2026-12-15 |
| examples/panel-first/anchor-weak.txt | codex | gpt-6 | 2026-12-15 |
| examples/panel-first/lenses/hiring-manager.lens.txt | codex | gpt-6 | 2026-12-15 |
| examples/panel-first/lenses/recruiter.lens.txt | codex | gpt-6 | 2026-12-15 |
| examples/panel-first/posting.txt | codex | gpt-6 | 2026-12-15 |
| examples/panel-first/resume.txt | codex | gpt-6 | 2026-12-15 |
| examples/readers/__init__.py | codex | gpt-6 | 2026-12-13 |
| examples/readers/model_reader.py | claude-code, codex | claude-haiku-5-5, claude-opus-5-5, claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2026-12-27 |
| examples/showcase/pat-example/README.md | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/claim-check/v1-lines.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/claim-check/v1.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/claim-check/v2-lines.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/claim-check/v2.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/drafts/check.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/drafts/journey.html | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/drafts/resume.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/README.md | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/anchor-strong.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/anchor-weak.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/key.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/lenses/hiring-manager.lens.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/lenses/recruiter.lens.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/plan.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/plan.txt.freeze | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/posting.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/reads/l1/1/DOCUMENT.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/reads/l1/1/LENS.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/reads/l1/1/POSTING.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/reads/l1/1/PROMPT.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/reads/l1/1/REPLY.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/reads/l1/2/DOCUMENT.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/reads/l1/2/LENS.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/reads/l1/2/POSTING.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/reads/l1/2/PROMPT.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/reads/l1/2/REPLY.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/reads/l1/3/DOCUMENT.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/reads/l1/3/LENS.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/reads/l1/3/POSTING.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/reads/l1/3/PROMPT.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/reads/l1/3/REPLY.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/reads/l1/4/DOCUMENT.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/reads/l1/4/LENS.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/reads/l1/4/POSTING.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/reads/l1/4/PROMPT.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/reads/l1/4/REPLY.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/reads/l1/5/DOCUMENT.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/reads/l1/5/LENS.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/reads/l1/5/POSTING.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/reads/l1/5/PROMPT.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/reads/l1/5/REPLY.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/reads/l1/6/DOCUMENT.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/reads/l1/6/LENS.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/reads/l1/6/POSTING.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/reads/l1/6/PROMPT.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/reads/l1/6/REPLY.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/reads/l2/1/DOCUMENT.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/reads/l2/1/LENS.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/reads/l2/1/POSTING.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/reads/l2/1/PROMPT.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/reads/l2/1/REPLY.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/reads/l2/2/DOCUMENT.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/reads/l2/2/LENS.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/reads/l2/2/POSTING.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/reads/l2/2/PROMPT.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/reads/l2/2/REPLY.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/reads/l2/3/DOCUMENT.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/reads/l2/3/LENS.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/reads/l2/3/POSTING.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/reads/l2/3/PROMPT.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/reads/l2/3/REPLY.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/reads/l2/4/DOCUMENT.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/reads/l2/4/LENS.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/reads/l2/4/POSTING.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/reads/l2/4/PROMPT.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/reads/l2/4/REPLY.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/reads/l2/5/DOCUMENT.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/reads/l2/5/LENS.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/reads/l2/5/POSTING.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/reads/l2/5/PROMPT.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/reads/l2/5/REPLY.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/reads/l2/6/DOCUMENT.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/reads/l2/6/LENS.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/reads/l2/6/POSTING.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/reads/l2/6/PROMPT.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/reads/l2/6/REPLY.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/result-1.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/panel/resume.md | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/pdf/checks.txt | claude-code | claude-sonnet-5-6 | 2026-12-30 |
| examples/showcase/pat-example/pdf/resume.md | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/posting.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/record/approvals.tsv | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/record/claims-list.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/record/proposals.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/record/sources/resume-2022.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/record/sources/resume-2024.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/showcase/pat-example/record/sources/resume.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/tone/after.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/tone/before.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| examples/tone/general-writing.json | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| pyproject.toml | not recorded | not recorded | not recorded |
| scripts/make_showcase.py | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| setup.cfg | claude-code, codex | claude-sonnet-5-5, gpt-6 | 2026-12-13 |
| skills/walk-the-method/SKILL.md | claude-code, codex | claude-haiku-5-5, claude-opus-5-5, claude-sonnet-5-6, gpt-6 | 2027-01-01 |
| skills/walk-the-method/example-walk-log.md | claude-code, codex | claude-sonnet-5-6, gpt-6 | 2026-12-31 |
| src/career_track_record/__init__.py | claude-code, codex | claude-haiku-5-5, claude-opus-5-5, claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2027-01-02 |
| src/career_track_record/__main__.py | not recorded | not recorded | not recorded |
| src/career_track_record/ab.py | claude-code, codex | claude-fable-5-1, claude-opus-5-5, claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2026-12-22 |
| src/career_track_record/ab_reader_command.py | claude-code, codex | claude-sonnet-5-5, gpt-6 | 2026-12-19 |
| src/career_track_record/absence.py | claude-code, codex | claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2026-12-23 |
| src/career_track_record/answers.py | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-26 |
| src/career_track_record/application.py | claude-code, codex | claude-haiku-5-5, claude-opus-5-5, claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2027-01-01 |
| src/career_track_record/approve.py | claude-code, codex | claude-haiku-5-5, claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2026-12-28 |
| src/career_track_record/approve_warnings.py | claude-code | claude-sonnet-5-6 | 2026-12-23 |
| src/career_track_record/authorship.py | claude-code, codex | claude-haiku-5-5, claude-sonnet-5-6, gpt-6 | 2026-12-29 |
| src/career_track_record/barred.py | claude-code, codex | claude-opus-5-5, claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2026-12-26 |
| src/career_track_record/build.py | claude-code, codex | claude-haiku-5-5, claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2026-12-30 |
| src/career_track_record/change_page.py | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2027-01-01 |
| src/career_track_record/chrome_print.py | claude-code, codex | claude-sonnet-5-6, gpt-6 | 2026-12-24 |
| src/career_track_record/claims.py | claude-code, codex | claude-opus-5-5, claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2027-01-01 |
| src/career_track_record/cli.py | claude-code, codex | claude-fable-5-1, claude-haiku-5-5, claude-opus-5-5, claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2027-01-01 |
| src/career_track_record/config.py | claude-code | claude-sonnet-5-5, claude-sonnet-5-6 | 2026-12-26 |
| src/career_track_record/data/font-widths.json | not recorded | not recorded | not recorded |
| src/career_track_record/data/section-names.txt | claude-code | claude-sonnet-5-5 | 2026-11-19 |
| src/career_track_record/data/tone-default.json | not recorded | not recorded | not recorded |
| src/career_track_record/docx_text.py | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-27 |
| src/career_track_record/drafts.py | claude-code | claude-haiku-5-5, claude-opus-5-5, claude-sonnet-5-5, claude-sonnet-5-6 | 2026-12-22 |
| src/career_track_record/drafts_journey.py | claude-code | claude-haiku-5-5, claude-opus-5-5, claude-sonnet-5-6 | 2026-12-22 |
| src/career_track_record/drafts_sends.py | claude-code | claude-sonnet-5-6 | 2026-12-26 |
| src/career_track_record/find_lines.py | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-24 |
| src/career_track_record/gather_add.py | claude-code | claude-haiku-5-5 | 2026-12-26 |
| src/career_track_record/gather_authors.py | claude-code, codex | claude-haiku-5-5, claude-sonnet-5-5, gpt-6 | 2026-12-21 |
| src/career_track_record/gather_evidence.py | claude-code, codex | claude-haiku-5-5, gpt-6 | 2026-12-20 |
| src/career_track_record/gather_fleet.py | codex | gpt-6 | 2026-12-15 |
| src/career_track_record/gather_inventory.py | claude-code | claude-sonnet-5-5, claude-sonnet-5-6 | 2026-12-23 |
| src/career_track_record/gather_mine.py | claude-code | claude-haiku-5-5, claude-sonnet-5-5, claude-sonnet-5-6 | 2026-12-23 |
| src/career_track_record/keyword_count.py | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| src/career_track_record/keywords.py | claude-code, codex | claude-haiku-5-5, claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2026-12-23 |
| src/career_track_record/linked.py | claude-code | claude-sonnet-5-6 | 2026-12-26 |
| src/career_track_record/packet.py | claude-code, codex | claude-sonnet-5-5, gpt-6 | 2026-12-19 |
| src/career_track_record/page_budget.py | claude-code, codex | claude-haiku-5-5, claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2026-12-22 |
| src/career_track_record/panel.py | claude-code, codex | claude-fable-5-1, claude-haiku-5-5, claude-opus-5-5, claude-sonnet-5-5, gpt-6 | 2026-12-22 |
| src/career_track_record/parse.py | claude-code | claude-haiku-5-5, claude-sonnet-5-5, claude-sonnet-5-6 | 2026-12-28 |
| src/career_track_record/pdf_links.py | claude-code | claude-sonnet-5-6 | 2026-12-23 |
| src/career_track_record/pdf_read.py | claude-code | claude-sonnet-5-6 | 2026-12-30 |
| src/career_track_record/pdf_text.py | claude-code, codex | claude-opus-5-5, claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2026-12-22 |
| src/career_track_record/pdf_write.py | claude-code, codex | claude-haiku-5-5, claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2026-12-25 |
| src/career_track_record/placement.py | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| src/career_track_record/polish.py | claude-code | claude-sonnet-5-6 | 2026-12-23 |
| src/career_track_record/posting_file.py | claude-code | claude-haiku-5-5, claude-sonnet-5-5 | 2026-12-22 |
| src/career_track_record/quote_check.py | claude-code, codex | claude-opus-5-5, claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2027-01-01 |
| src/career_track_record/reader_harness.py | claude-code, codex | claude-fable-5-1, claude-haiku-5-5, claude-opus-5-5, claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2027-01-01 |
| src/career_track_record/ready.py | claude-code, codex | claude-sonnet-5-5, gpt-6 | 2026-12-20 |
| src/career_track_record/record_check.py | claude-code | claude-sonnet-5-5, claude-sonnet-5-6 | 2026-12-22 |
| src/career_track_record/record_folder.py | claude-code, codex | claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2026-12-27 |
| src/career_track_record/record_ingest.py | claude-code | claude-sonnet-5-6 | 2026-12-23 |
| src/career_track_record/roles.py | claude-code | claude-sonnet-5-6 | 2026-12-23 |
| src/career_track_record/save_posting.py | claude-code | claude-sonnet-5-5, claude-sonnet-5-6 | 2026-12-21 |
| src/career_track_record/series.py | claude-code, codex | claude-haiku-5-5, claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2026-12-26 |
| src/career_track_record/setup_cmd.py | claude-code, codex | claude-haiku-5-5, claude-opus-5-5, claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2026-12-26 |
| src/career_track_record/statements.py | claude-code | claude-sonnet-5-6 | 2026-12-23 |
| src/career_track_record/stats.py | claude-code | claude-sonnet-5-5 | 2026-11-10 |
| src/career_track_record/storage.py | claude-code, codex | claude-opus-5-5, claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2027-01-01 |
| src/career_track_record/tables.py | not recorded | not recorded | not recorded |
| src/career_track_record/tone.py | claude-code | claude-sonnet-5-5 | 2026-12-22 |
| src/career_track_record/trail.py | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2027-01-01 |
| src/career_track_record/trail_report.py | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-24 |
| src/career_track_record/try_cmd.py | claude-code, codex | claude-opus-5-5, claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2027-01-01 |
| src/career_track_record/wrapped_compounds.py | claude-code | claude-sonnet-5-5, claude-sonnet-5-6 | 2026-12-23 |
| src/career_track_record/write_guard.py | claude-code | claude-sonnet-5-5 | 2026-12-13 |
| tests/__init__.py | not recorded | not recorded | not recorded |
| tests/fixtures/ab/base-weak.txt | claude-code | claude-sonnet-5-5 | 2026-11-10 |
| tests/fixtures/ab/base.txt | not recorded | not recorded | not recorded |
| tests/fixtures/ab/golden/10-1.txt | claude-code | claude-opus-5-5, claude-sonnet-5-5 | 2026-11-14 |
| tests/fixtures/ab/golden/10-11.txt | claude-code | claude-opus-5-5, claude-sonnet-5-5 | 2026-11-14 |
| tests/fixtures/ab/golden/10-8.txt | claude-code | claude-opus-5-5, claude-sonnet-5-5 | 2026-11-14 |
| tests/fixtures/ab/golden/10-9.txt | claude-code | claude-opus-5-5, claude-sonnet-5-5 | 2026-11-14 |
| tests/fixtures/ab/posting.txt | not recorded | not recorded | not recorded |
| tests/fixtures/ab/skills-top-short.txt | not recorded | not recorded | not recorded |
| tests/fixtures/ab/skills-top.txt | not recorded | not recorded | not recorded |
| tests/fixtures/barred/bom.txt | not recorded | not recorded | not recorded |
| tests/fixtures/barred/canary.txt | not recorded | not recorded | not recorded |
| tests/fixtures/barred/case.txt | not recorded | not recorded | not recorded |
| tests/fixtures/barred/clean.txt | not recorded | not recorded | not recorded |
| tests/fixtures/barred/cleanlink.pdf | claude-code | claude-sonnet-5-6 | 2026-12-23 |
| tests/fixtures/barred/compound.txt | not recorded | not recorded | not recorded |
| tests/fixtures/barred/decomp.txt | not recorded | not recorded | not recorded |
| tests/fixtures/barred/early.txt | not recorded | not recorded | not recorded |
| tests/fixtures/barred/emdash.txt | not recorded | not recorded | not recorded |
| tests/fixtures/barred/endash.txt | not recorded | not recorded | not recorded |
| tests/fixtures/barred/fold.txt | not recorded | not recorded | not recorded |
| tests/fixtures/barred/footnote.ts | not recorded | not recorded | not recorded |
| tests/fixtures/barred/hyph.txt | not recorded | not recorded | not recorded |
| tests/fixtures/barred/hyphcr.txt | not recorded | not recorded | not recorded |
| tests/fixtures/barred/hyphcrlf.txt | not recorded | not recorded | not recorded |
| tests/fixtures/barred/hyphff1.txt | not recorded | not recorded | not recorded |
| tests/fixtures/barred/hyphff2.txt | not recorded | not recorded | not recorded |
| tests/fixtures/barred/hyphkeep.txt | not recorded | not recorded | not recorded |
| tests/fixtures/barred/hyphkeepcrlf.txt | not recorded | not recorded | not recorded |
| tests/fixtures/barred/hyphmid.pdf | not recorded | not recorded | not recorded |
| tests/fixtures/barred/hyphsp.txt | not recorded | not recorded | not recorded |
| tests/fixtures/barred/lig.txt | not recorded | not recorded | not recorded |
| tests/fixtures/barred/lines.ts | not recorded | not recorded | not recorded |
| tests/fixtures/barred/link.pdf | claude-code | claude-sonnet-5-6 | 2026-12-23 |
| tests/fixtures/barred/linkbadlist.pdf | claude-code | claude-sonnet-5-6 | 2026-12-23 |
| tests/fixtures/barred/linkbadtext.pdf | claude-code | claude-sonnet-5-6 | 2026-12-23 |
| tests/fixtures/barred/linkbaduri.pdf | claude-code | claude-sonnet-5-6 | 2026-12-23 |
| tests/fixtures/barred/linkbutton.pdf | claude-code | claude-sonnet-5-6 | 2026-12-23 |
| tests/fixtures/barred/linkdash.pdf | claude-code | claude-sonnet-5-6 | 2026-12-23 |
| tests/fixtures/barred/linkdouble.pdf | claude-code | claude-sonnet-5-6 | 2026-12-23 |
| tests/fixtures/barred/linklatin1.pdf | claude-code | claude-sonnet-5-6 | 2026-12-23 |
| tests/fixtures/barred/linkmail.pdf | claude-code | claude-sonnet-5-6 | 2026-12-23 |
| tests/fixtures/barred/linknl.pdf | claude-code | claude-sonnet-5-6 | 2026-12-23 |
| tests/fixtures/barred/linkpage.pdf | claude-code | claude-sonnet-5-6 | 2026-12-23 |
| tests/fixtures/barred/linkpct.pdf | claude-code | claude-sonnet-5-6 | 2026-12-23 |
| tests/fixtures/barred/linkpctcafe.pdf | claude-code | claude-sonnet-5-6 | 2026-12-23 |
| tests/fixtures/barred/linktext.pdf | claude-code | claude-sonnet-5-6 | 2026-12-23 |
| tests/fixtures/barred/linktwice.pdf | claude-code | claude-sonnet-5-6 | 2026-12-23 |
| tests/fixtures/barred/linkutf16.pdf | claude-code | claude-sonnet-5-6 | 2026-12-23 |
| tests/fixtures/barred/linkword.pdf | claude-code | claude-sonnet-5-6 | 2026-12-23 |
| tests/fixtures/barred/linkword2.pdf | claude-code | claude-sonnet-5-6 | 2026-12-23 |
| tests/fixtures/barred/linkzero.pdf | claude-code | claude-sonnet-5-6 | 2026-12-23 |
| tests/fixtures/barred/list-l1.txt | not recorded | not recorded | not recorded |
| tests/fixtures/barred/list-l2.txt | not recorded | not recorded | not recorded |
| tests/fixtures/barred/list-l3.txt | not recorded | not recorded | not recorded |
| tests/fixtures/barred/list-l4.txt | claude-code | claude-opus-5-5 | 2026-11-05 |
| tests/fixtures/barred/lrm.txt | not recorded | not recorded | not recorded |
| tests/fixtures/barred/make_fixtures.py | claude-code | claude-opus-5-5, claude-sonnet-5-5, claude-sonnet-5-6 | 2026-12-23 |
| tests/fixtures/barred/moonshot-notes.txt | not recorded | not recorded | not recorded |
| tests/fixtures/barred/moonshot-plain.txt | not recorded | not recorded | not recorded |
| tests/fixtures/barred/moonshot-short.txt | not recorded | not recorded | not recorded |
| tests/fixtures/barred/nbhyph.txt | not recorded | not recorded | not recorded |
| tests/fixtures/barred/nbsp.txt | not recorded | not recorded | not recorded |
| tests/fixtures/barred/nlnote.ts | not recorded | not recorded | not recorded |
| tests/fixtures/barred/nocontrol.txt | not recorded | not recorded | not recorded |
| tests/fixtures/barred/nokeep.txt | not recorded | not recorded | not recorded |
| tests/fixtures/barred/note.txt | not recorded | not recorded | not recorded |
| tests/fixtures/barred/page3wrap.pdf | claude-code | claude-opus-5-5 | 2026-11-05 |
| tests/fixtures/barred/pagewrap.pdf | claude-code | claude-opus-5-5 | 2026-11-05 |
| tests/fixtures/barred/plain.txt | not recorded | not recorded | not recorded |
| tests/fixtures/barred/prefix-notes.txt | not recorded | not recorded | not recorded |
| tests/fixtures/barred/sample.pdf | not recorded | not recorded | not recorded |
| tests/fixtures/barred/short.txt | not recorded | not recorded | not recorded |
| tests/fixtures/barred/shyalone.txt | claude-code | claude-sonnet-5-5 | 2026-11-14 |
| tests/fixtures/barred/shycomment.ts | claude-code | claude-sonnet-5-5 | 2026-11-14 |
| tests/fixtures/barred/shyend.txt | claude-code | claude-sonnet-5-5 | 2026-11-14 |
| tests/fixtures/barred/shyendcr.txt | claude-code | claude-sonnet-5-5 | 2026-11-14 |
| tests/fixtures/barred/shyendcrlf.txt | claude-code | claude-sonnet-5-5 | 2026-11-14 |
| tests/fixtures/barred/shyendsp.txt | claude-code | claude-sonnet-5-5 | 2026-11-14 |
| tests/fixtures/barred/shyline.txt | claude-code | claude-sonnet-5-5 | 2026-11-14 |
| tests/fixtures/barred/shymid.txt | claude-code | claude-sonnet-5-5 | 2026-11-14 |
| tests/fixtures/barred/shynonword.txt | claude-code | claude-sonnet-5-5 | 2026-11-14 |
| tests/fixtures/barred/shyspace.txt | claude-code | claude-sonnet-5-5 | 2026-11-14 |
| tests/fixtures/barred/single.ts | not recorded | not recorded | not recorded |
| tests/fixtures/barred/soft.txt | not recorded | not recorded | not recorded |
| tests/fixtures/barred/softhyph.pdf | claude-code | claude-opus-5-5 | 2026-11-05 |
| tests/fixtures/barred/spcolon.ts | not recorded | not recorded | not recorded |
| tests/fixtures/barred/src.ts | not recorded | not recorded | not recorded |
| tests/fixtures/barred/strblock.ts | not recorded | not recorded | not recorded |
| tests/fixtures/barred/strip.txt | not recorded | not recorded | not recorded |
| tests/fixtures/barred/substr.txt | not recorded | not recorded | not recorded |
| tests/fixtures/barred/trim.txt | not recorded | not recorded | not recorded |
| tests/fixtures/barred/two.txt | not recorded | not recorded | not recorded |
| tests/fixtures/barred/twocol.pdf | claude-code | claude-opus-5-5 | 2026-11-05 |
| tests/fixtures/barred/unterm.ts | not recorded | not recorded | not recorded |
| tests/fixtures/barred/url.ts | not recorded | not recorded | not recorded |
| tests/fixtures/barred/value.ts | not recorded | not recorded | not recorded |
| tests/fixtures/barred/word.txt | not recorded | not recorded | not recorded |
| tests/fixtures/barred/word2.txt | not recorded | not recorded | not recorded |
| tests/fixtures/barred/wrap.txt | not recorded | not recorded | not recorded |
| tests/fixtures/barred/zw.txt | not recorded | not recorded | not recorded |
| tests/fixtures/build-resume.html | claude-code, codex | claude-sonnet-5-6, gpt-6 | 2026-12-23 |
| tests/fixtures/drafts/README.md | claude-code | claude-opus-5-5, claude-sonnet-5-5 | 2026-12-14 |
| tests/fixtures/drafts/letter-before.txt | claude-code | claude-sonnet-5-5 | 2026-11-14 |
| tests/fixtures/drafts/letter-edited.txt | claude-code | claude-sonnet-5-5 | 2026-11-14 |
| tests/fixtures/drafts/letter-why.txt | claude-code | claude-opus-5-5 | 2026-12-14 |
| tests/fixtures/drafts/letter.txt | claude-code | claude-sonnet-5-5 | 2026-11-14 |
| tests/fixtures/keywords/copy.txt | not recorded | not recorded | not recorded |
| tests/fixtures/keywords/copy2.ts | not recorded | not recorded | not recorded |
| tests/fixtures/keywords/copy3.txt | not recorded | not recorded | not recorded |
| tests/fixtures/keywords/copy4.txt | not recorded | not recorded | not recorded |
| tests/fixtures/keywords/make_fixtures.py | not recorded | not recorded | not recorded |
| tests/fixtures/keywords/postings-d/2026-01-15-example-d.txt | not recorded | not recorded | not recorded |
| tests/fixtures/keywords/postings-e10/2026-01-15-edge-01.txt | not recorded | not recorded | not recorded |
| tests/fixtures/keywords/postings-e10/2026-01-15-edge-02.txt | not recorded | not recorded | not recorded |
| tests/fixtures/keywords/postings-e10/2026-01-15-edge-03.txt | not recorded | not recorded | not recorded |
| tests/fixtures/keywords/postings-e10/2026-01-15-edge-04.txt | not recorded | not recorded | not recorded |
| tests/fixtures/keywords/postings-e10/2026-01-15-edge-05.txt | not recorded | not recorded | not recorded |
| tests/fixtures/keywords/postings-e10/2026-01-15-edge-06.txt | not recorded | not recorded | not recorded |
| tests/fixtures/keywords/postings-e10/2026-01-15-edge-07.txt | not recorded | not recorded | not recorded |
| tests/fixtures/keywords/postings-e10/2026-01-15-edge-08.txt | not recorded | not recorded | not recorded |
| tests/fixtures/keywords/postings-e10/2026-01-15-edge-09.txt | not recorded | not recorded | not recorded |
| tests/fixtures/keywords/postings-e10/2026-01-15-edge-10.txt | not recorded | not recorded | not recorded |
| tests/fixtures/keywords/postings-e7/2026-01-15-edge-01.txt | not recorded | not recorded | not recorded |
| tests/fixtures/keywords/postings-e7/2026-01-15-edge-02.txt | not recorded | not recorded | not recorded |
| tests/fixtures/keywords/postings-e7/2026-01-15-edge-03.txt | not recorded | not recorded | not recorded |
| tests/fixtures/keywords/postings-e7/2026-01-15-edge-04.txt | not recorded | not recorded | not recorded |
| tests/fixtures/keywords/postings-e7/2026-01-15-edge-05.txt | not recorded | not recorded | not recorded |
| tests/fixtures/keywords/postings-e7/2026-01-15-edge-06.txt | not recorded | not recorded | not recorded |
| tests/fixtures/keywords/postings-e7/2026-01-15-edge-07.txt | not recorded | not recorded | not recorded |
| tests/fixtures/keywords/postings-e8/2026-01-15-edge-01.txt | not recorded | not recorded | not recorded |
| tests/fixtures/keywords/postings-e8/2026-01-15-edge-02.txt | not recorded | not recorded | not recorded |
| tests/fixtures/keywords/postings-e8/2026-01-15-edge-03.txt | not recorded | not recorded | not recorded |
| tests/fixtures/keywords/postings-e8/2026-01-15-edge-04.txt | not recorded | not recorded | not recorded |
| tests/fixtures/keywords/postings-e8/2026-01-15-edge-05.txt | not recorded | not recorded | not recorded |
| tests/fixtures/keywords/postings-e8/2026-01-15-edge-06.txt | not recorded | not recorded | not recorded |
| tests/fixtures/keywords/postings-e8/2026-01-15-edge-07.txt | not recorded | not recorded | not recorded |
| tests/fixtures/keywords/postings-e8/2026-01-15-edge-08.txt | not recorded | not recorded | not recorded |
| tests/fixtures/keywords/postings-p1-ab/2026-01-15-example-a.txt | not recorded | not recorded | not recorded |
| tests/fixtures/keywords/postings-p1-ab/2026-01-15-example-b.txt | not recorded | not recorded | not recorded |
| tests/fixtures/keywords/postings-p1/2026-01-15-example-a.txt | not recorded | not recorded | not recorded |
| tests/fixtures/keywords/postings-p1/2026-01-15-example-b.txt | not recorded | not recorded | not recorded |
| tests/fixtures/keywords/postings-p1/2026-01-15-example-c.txt | not recorded | not recorded | not recorded |
| tests/fixtures/keywords/postings-raw-crlf/2026-01-15-example-r.txt | not recorded | not recorded | not recorded |
| tests/fixtures/keywords/postings-raw-crlf/2026-01-15-example-r.txt.meta.json | not recorded | not recorded | not recorded |
| tests/fixtures/keywords/terms-t1.tsv | not recorded | not recorded | not recorded |
| tests/fixtures/packet/controls/letter-for-another-posting.txt | claude-code | claude-sonnet-5-5 | 2026-12-13 |
| tests/fixtures/packet/controls/letter-repeating-resume.txt | claude-code | claude-sonnet-5-5 | 2026-12-13 |
| tests/fixtures/packet/lenses/hiring-manager.lens.txt | claude-code | claude-sonnet-5-5 | 2026-12-13 |
| tests/fixtures/packet/lenses/recruiter.lens.txt | claude-code | claude-sonnet-5-5 | 2026-12-13 |
| tests/fixtures/packet/parts/answers.txt | claude-code | claude-sonnet-5-5 | 2026-12-13 |
| tests/fixtures/packet/parts/letter-v2.txt | claude-code | claude-sonnet-5-5 | 2026-12-13 |
| tests/fixtures/packet/parts/letter.txt | claude-code | claude-sonnet-5-5 | 2026-12-13 |
| tests/fixtures/packet/parts/resume.txt | claude-code | claude-sonnet-5-5 | 2026-12-13 |
| tests/fixtures/packet/postings/alder-fen-volunteer-coordinator.txt | claude-code | claude-sonnet-5-5 | 2026-12-13 |
| tests/fixtures/panel/anchor-strong.txt | claude-code | claude-fable-5-1 | 2026-11-05 |
| tests/fixtures/panel/anchor-weak.txt | claude-code | claude-fable-5-1 | 2026-11-05 |
| tests/fixtures/panel/golden/10-1.txt | claude-code | claude-sonnet-5-5 | 2026-11-19 |
| tests/fixtures/panel/golden/10-3.txt | claude-code | claude-sonnet-5-5 | 2026-11-19 |
| tests/fixtures/panel/hiring-manager.lens.txt | claude-code | claude-fable-5-1 | 2026-11-05 |
| tests/fixtures/panel/recruiter.lens.txt | claude-code | claude-fable-5-1 | 2026-11-05 |
| tests/fixtures/people/pat-example/drafts/resume.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| tests/fixtures/people/pat-example/name.txt | codex | gpt-6 | 2026-12-16 |
| tests/fixtures/people/pat-example/panel/anchor-strong.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| tests/fixtures/people/pat-example/panel/anchor-weak.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| tests/fixtures/people/pat-example/panel/lenses/hiring-manager.lens.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| tests/fixtures/people/pat-example/panel/lenses/recruiter.lens.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| tests/fixtures/people/pat-example/panel/plan.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| tests/fixtures/people/pat-example/posting.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| tests/fixtures/people/pat-example/record/approvals.tsv | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| tests/fixtures/people/pat-example/record/claims-list.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| tests/fixtures/people/pat-example/record/proposals.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| tests/fixtures/people/pat-example/resume.txt | codex | gpt-6 | 2026-12-16 |
| tests/fixtures/people/pat-example/sources/resume-2022.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| tests/fixtures/people/pat-example/sources/resume-2024.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| tests/fixtures/people/sam-sample/name.txt | codex | gpt-6 | 2026-12-16 |
| tests/fixtures/people/sam-sample/resume.txt | codex | gpt-6 | 2026-12-16 |
| tests/fixtures/record/README.md | claude-code | claude-sonnet-5-5 | 2026-11-14 |
| tests/fixtures/record/known/entry-table-before.tsv | claude-code | claude-sonnet-5-5 | 2026-11-14 |
| tests/fixtures/record/known/entry-table.tsv | claude-code | claude-sonnet-5-5 | 2026-11-14 |
| tests/fixtures/record/known/origin-table.csv | claude-code | claude-sonnet-5-5 | 2026-11-14 |
| tests/fixtures/record/known/record.txt | claude-code | claude-sonnet-5-5 | 2026-11-14 |
| tests/fixtures/record/sentinel/entry-table-before.tsv | claude-code | claude-sonnet-5-5 | 2026-11-14 |
| tests/fixtures/record/sentinel/entry-table.tsv | claude-code | claude-sonnet-5-5 | 2026-11-14 |
| tests/fixtures/record/sentinel/origin-table.csv | claude-code | claude-sonnet-5-5 | 2026-11-14 |
| tests/fixtures/record/sentinel/record.txt | claude-code | claude-sonnet-5-5 | 2026-11-14 |
| tests/fixtures/resolution/base-help.json | claude-code | claude-sonnet-5-5 | 2026-11-20 |
| tests/fixtures/resolution/base-outputs.json | claude-code | claude-haiku-5-5, claude-sonnet-5-5 | 2026-12-11 |
| tests/fixtures/standing-answers-example.csv | not recorded | not recorded | not recorded |
| tests/fixtures/tone/case-11-01.txt | not recorded | not recorded | not recorded |
| tests/fixtures/tone/case-11-03.txt | not recorded | not recorded | not recorded |
| tests/fixtures/tone/case-11-04.txt | not recorded | not recorded | not recorded |
| tests/fixtures/tone/case-11-05.txt | not recorded | not recorded | not recorded |
| tests/fixtures/tone/case-11-06.txt | not recorded | not recorded | not recorded |
| tests/fixtures/tone/case-11-07.txt | not recorded | not recorded | not recorded |
| tests/fixtures/tone/case-11-08.txt | not recorded | not recorded | not recorded |
| tests/fixtures/tone/case-11-09.txt | not recorded | not recorded | not recorded |
| tests/fixtures/tone/case-11-10.txt | not recorded | not recorded | not recorded |
| tests/fixtures/tone/case-11-11.txt | not recorded | not recorded | not recorded |
| tests/fixtures/tone/case-11-12.txt | not recorded | not recorded | not recorded |
| tests/fixtures/tone/case-11-23.txt | not recorded | not recorded | not recorded |
| tests/fixtures/tone/case-11-24.txt | not recorded | not recorded | not recorded |
| tests/fixtures/tone/case-11-25.txt | not recorded | not recorded | not recorded |
| tests/fixtures/tone/case-11-26.txt | not recorded | not recorded | not recorded |
| tests/fixtures/tone/case-11-27.txt | not recorded | not recorded | not recorded |
| tests/fixtures/tone/case-11-28.txt | not recorded | not recorded | not recorded |
| tests/fixtures/tone/case-11-29.txt | not recorded | not recorded | not recorded |
| tests/fixtures/tone/case-11-30.txt | not recorded | not recorded | not recorded |
| tests/fixtures/tone/case-11-31.txt | not recorded | not recorded | not recorded |
| tests/fixtures/tone/case-11-32.txt | not recorded | not recorded | not recorded |
| tests/fixtures/tone/case-11-33.txt | not recorded | not recorded | not recorded |
| tests/fixtures/tone/case-11-37.txt | not recorded | not recorded | not recorded |
| tests/fixtures/tone/make_fixtures.py | claude-code | claude-sonnet-5-5 | 2026-10-20 |
| tests/fixtures/tone/rules-r1.json | not recorded | not recorded | not recorded |
| tests/fixtures/tone/rules-r2.json | not recorded | not recorded | not recorded |
| tests/lens-evals/README.md | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-27 |
| tests/lens-evals/cases.tsv | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-31 |
| tests/lens-evals/coach/draft.txt | not recorded | not recorded | not recorded |
| tests/lens-evals/coach/key.txt | not recorded | not recorded | not recorded |
| tests/lens-evals/coach/posting.txt | not recorded | not recorded | not recorded |
| tests/lens-evals/coach/strong-anchor.txt | not recorded | not recorded | not recorded |
| tests/lens-evals/coach/stubs/half-invent.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/coach/stubs/invent-quote-nofix.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/coach/stubs/perfect.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/coach/weak-anchor.txt | not recorded | not recorded | not recorded |
| tests/lens-evals/crawler/draft.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| tests/lens-evals/crawler/key.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| tests/lens-evals/crawler/posting.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| tests/lens-evals/crawler/strong-anchor.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| tests/lens-evals/crawler/stubs/half-invent.txt | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-26 |
| tests/lens-evals/crawler/stubs/invent-quote-nofix.txt | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-26 |
| tests/lens-evals/crawler/stubs/perfect.txt | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-26 |
| tests/lens-evals/crawler/weak-anchor.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| tests/lens-evals/hiring-manager/draft.txt | not recorded | not recorded | not recorded |
| tests/lens-evals/hiring-manager/key.txt | not recorded | not recorded | not recorded |
| tests/lens-evals/hiring-manager/posting.txt | not recorded | not recorded | not recorded |
| tests/lens-evals/hiring-manager/strong-anchor.txt | not recorded | not recorded | not recorded |
| tests/lens-evals/hiring-manager/stubs/half-invent.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/hiring-manager/stubs/invent-quote-nofix.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/hiring-manager/stubs/perfect.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/hiring-manager/weak-anchor.txt | not recorded | not recorded | not recorded |
| tests/lens-evals/machine-reader/draft.txt | not recorded | not recorded | not recorded |
| tests/lens-evals/machine-reader/key.txt | not recorded | not recorded | not recorded |
| tests/lens-evals/machine-reader/posting.txt | not recorded | not recorded | not recorded |
| tests/lens-evals/machine-reader/strong-anchor.txt | not recorded | not recorded | not recorded |
| tests/lens-evals/machine-reader/stubs/half-invent.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/machine-reader/stubs/invent-quote-nofix.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/machine-reader/stubs/perfect.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/machine-reader/weak-anchor.txt | not recorded | not recorded | not recorded |
| tests/lens-evals/peer-engineer/cases/s01/draft.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s01/key.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s01/posting.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s01/strong-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s01/weak-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s02/draft.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s02/key.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s02/posting.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s02/strong-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s02/weak-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s03/draft.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s03/key.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s03/posting.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s03/strong-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s03/weak-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s04/draft.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s04/key.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s04/posting.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s04/strong-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s04/weak-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s05/draft.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s05/key.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s05/posting.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s05/strong-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s05/weak-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s06/draft.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s06/key.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s06/posting.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s06/strong-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s06/weak-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s07/draft.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s07/key.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s07/posting.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s07/strong-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s07/weak-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s08/draft.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s08/key.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s08/posting.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s08/strong-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s08/weak-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s09/draft.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s09/key.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s09/posting.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s09/strong-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s09/weak-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s10/draft.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s10/key.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s10/posting.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s10/strong-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s10/weak-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s11/draft.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s11/key.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s11/posting.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s11/strong-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s11/weak-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s12/draft.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s12/key.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s12/posting.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s12/strong-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s12/weak-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s13/draft.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s13/key.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s13/posting.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s13/strong-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s13/weak-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s14/draft.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s14/key.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s14/posting.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s14/strong-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s14/weak-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s15/draft.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s15/key.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s15/posting.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s15/strong-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s15/weak-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s16/draft.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s16/key.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s16/posting.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s16/strong-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s16/weak-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s17/draft.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s17/key.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s17/posting.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s17/strong-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s17/weak-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s18/draft.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s18/key.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s18/posting.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s18/strong-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/s18/weak-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/t01/draft.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/t01/key.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/t01/posting.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/t01/strong-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/t01/weak-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/t02/draft.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/t02/key.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/t02/posting.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/t02/strong-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/t02/weak-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/t03/draft.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/t03/key.txt | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-31 |
| tests/lens-evals/peer-engineer/cases/t03/posting.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/t03/strong-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/t03/weak-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/t04/draft.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/t04/key.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/t04/posting.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/t04/strong-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/t04/weak-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/t05/draft.txt | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-31 |
| tests/lens-evals/peer-engineer/cases/t05/key.txt | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-31 |
| tests/lens-evals/peer-engineer/cases/t05/posting.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/t05/strong-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/t05/weak-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/t06/draft.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/t06/key.txt | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-31 |
| tests/lens-evals/peer-engineer/cases/t06/posting.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/t06/strong-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/t06/weak-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/t07/draft.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/t07/key.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/t07/posting.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/t07/strong-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/t07/weak-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/t08/draft.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/t08/key.txt | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-31 |
| tests/lens-evals/peer-engineer/cases/t08/posting.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/t08/strong-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/t08/weak-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/x01/draft.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/x01/key.txt | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-31 |
| tests/lens-evals/peer-engineer/cases/x01/posting.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/x01/strong-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/x01/weak-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/x02/draft.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/x02/key.txt | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-31 |
| tests/lens-evals/peer-engineer/cases/x02/posting.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/x02/strong-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/x02/weak-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/x03/draft.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/x03/key.txt | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-31 |
| tests/lens-evals/peer-engineer/cases/x03/posting.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/x03/strong-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/x03/weak-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/x04/draft.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/x04/key.txt | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-31 |
| tests/lens-evals/peer-engineer/cases/x04/posting.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/x04/strong-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/x04/weak-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/x05/draft.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/x05/key.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/x05/posting.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/x05/strong-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/x05/weak-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/x06/draft.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/x06/key.txt | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-31 |
| tests/lens-evals/peer-engineer/cases/x06/posting.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/x06/strong-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/x06/weak-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/x07/draft.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/x07/key.txt | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-31 |
| tests/lens-evals/peer-engineer/cases/x07/posting.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/x07/strong-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/x07/weak-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/x08/draft.txt | claude-code | claude-haiku-5-5 | 2026-12-31 |
| tests/lens-evals/peer-engineer/cases/x08/key.txt | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-31 |
| tests/lens-evals/peer-engineer/cases/x08/posting.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/x08/strong-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/cases/x08/weak-anchor.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/draft.txt | not recorded | not recorded | not recorded |
| tests/lens-evals/peer-engineer/key.txt | not recorded | not recorded | not recorded |
| tests/lens-evals/peer-engineer/posting.txt | not recorded | not recorded | not recorded |
| tests/lens-evals/peer-engineer/strong-anchor.txt | not recorded | not recorded | not recorded |
| tests/lens-evals/peer-engineer/stubs/half-invent.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/stubs/invent-quote-nofix.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/stubs/perfect.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/stubs/quote-everything.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/stubs/rewrite-suggested.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/peer-engineer/weak-anchor.txt | not recorded | not recorded | not recorded |
| tests/lens-evals/product-or-exec/draft.txt | not recorded | not recorded | not recorded |
| tests/lens-evals/product-or-exec/key.txt | not recorded | not recorded | not recorded |
| tests/lens-evals/product-or-exec/posting.txt | not recorded | not recorded | not recorded |
| tests/lens-evals/product-or-exec/strong-anchor.txt | not recorded | not recorded | not recorded |
| tests/lens-evals/product-or-exec/stubs/half-invent.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/product-or-exec/stubs/invent-quote-nofix.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/product-or-exec/stubs/perfect.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/product-or-exec/weak-anchor.txt | not recorded | not recorded | not recorded |
| tests/lens-evals/recruiter/draft.txt | not recorded | not recorded | not recorded |
| tests/lens-evals/recruiter/key.txt | not recorded | not recorded | not recorded |
| tests/lens-evals/recruiter/posting.txt | not recorded | not recorded | not recorded |
| tests/lens-evals/recruiter/strong-anchor.txt | not recorded | not recorded | not recorded |
| tests/lens-evals/recruiter/stubs/half-invent.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/recruiter/stubs/invent-quote-nofix.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/recruiter/stubs/perfect.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/recruiter/weak-anchor.txt | not recorded | not recorded | not recorded |
| tests/lens-evals/scores.tsv | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| tests/lens-evals/screener/draft.txt | not recorded | not recorded | not recorded |
| tests/lens-evals/screener/key.txt | not recorded | not recorded | not recorded |
| tests/lens-evals/screener/posting.txt | not recorded | not recorded | not recorded |
| tests/lens-evals/screener/strong-anchor.txt | not recorded | not recorded | not recorded |
| tests/lens-evals/screener/stubs/half-invent.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/screener/stubs/invent-quote-nofix.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/screener/stubs/perfect.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/screener/weak-anchor.txt | not recorded | not recorded | not recorded |
| tests/lens-evals/site/draft.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| tests/lens-evals/site/key.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| tests/lens-evals/site/posting.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| tests/lens-evals/site/strong-anchor.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| tests/lens-evals/site/stubs/half-invent.txt | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-26 |
| tests/lens-evals/site/stubs/invent-quote-nofix.txt | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-26 |
| tests/lens-evals/site/stubs/perfect.txt | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-26 |
| tests/lens-evals/site/weak-anchor.txt | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| tests/lens-evals/skeptic/draft.txt | not recorded | not recorded | not recorded |
| tests/lens-evals/skeptic/key.txt | not recorded | not recorded | not recorded |
| tests/lens-evals/skeptic/posting.txt | not recorded | not recorded | not recorded |
| tests/lens-evals/skeptic/strong-anchor.txt | not recorded | not recorded | not recorded |
| tests/lens-evals/skeptic/stubs/half-invent.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/skeptic/stubs/invent-quote-nofix.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/skeptic/stubs/perfect.txt | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/lens-evals/skeptic/weak-anchor.txt | not recorded | not recorded | not recorded |
| tests/live_profile_check.py | claude-code | claude-sonnet-5-5, claude-sonnet-5-6 | 2026-12-24 |
| tests/pipelines.json | claude-code, codex | claude-haiku-5-5, claude-opus-5-5, claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2026-12-30 |
| tests/support/__init__.py | codex | gpt-6 | 2026-12-16 |
| tests/support/cli.py | claude-code, codex | claude-opus-5-5, gpt-6 | 2026-12-16 |
| tests/support/linked_case.py | claude-code | claude-sonnet-5-6 | 2026-12-23 |
| tests/support/linked_words.py | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-24 |
| tests/support/people.py | codex | gpt-6 | 2026-12-16 |
| tests/support/workspace.py | codex | gpt-6 | 2026-12-16 |
| tests/test_ab.py | claude-code, codex | claude-opus-5-5, claude-sonnet-5-5, gpt-6 | 2026-12-16 |
| tests/test_ab_document.py | claude-code | claude-opus-5-5, claude-sonnet-5-5 | 2026-11-14 |
| tests/test_ab_escape.py | claude-code | claude-opus-5-5, claude-sonnet-5-5 | 2026-11-17 |
| tests/test_ab_live.py | claude-code, codex | claude-opus-5-5, claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2026-12-22 |
| tests/test_ab_reader_command.py | claude-code, codex | claude-sonnet-5-5, gpt-6 | 2026-12-16 |
| tests/test_ab_rev2.py | claude-code | claude-opus-5-5, claude-sonnet-5-5 | 2026-11-14 |
| tests/test_ab_rev3.py | claude-code, codex | claude-opus-5-5, claude-sonnet-5-5, gpt-6 | 2026-12-15 |
| tests/test_ab_rev4.py | claude-code | claude-opus-5-5, claude-sonnet-5-5 | 2026-11-15 |
| tests/test_ab_rev4_runs.py | claude-code | claude-sonnet-5-5 | 2026-11-16 |
| tests/test_ab_rev5_series.py | claude-code | claude-haiku-5-5, claude-sonnet-5-5 | 2026-12-26 |
| tests/test_ab_rev5_series_recheck.py | claude-code | claude-sonnet-5-5 | 2026-11-19 |
| tests/test_ab_rev5_tie.py | claude-code, codex | claude-sonnet-5-5, gpt-6 | 2026-12-15 |
| tests/test_ab_run_failures.py | claude-code, codex | claude-opus-5-5, claude-sonnet-5-5, gpt-6 | 2026-12-15 |
| tests/test_ab_vr1.py | claude-code | claude-opus-5-5, claude-sonnet-5-5 | 2026-11-17 |
| tests/test_ab_vr2.py | claude-code, codex | claude-opus-5-5, claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2026-12-24 |
| tests/test_absence.py | claude-code, codex | claude-opus-5-5, claude-sonnet-5-5, gpt-6 | 2026-12-16 |
| tests/test_absence_pdf.py | claude-code | claude-opus-5-5, claude-sonnet-5-5 | 2026-12-16 |
| tests/test_ai_limit.py | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-27 |
| tests/test_answers.py | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-25 |
| tests/test_approvals_repeated_columns.py | claude-code | claude-sonnet-5-6 | 2026-12-23 |
| tests/test_approve.py | claude-code, codex | claude-haiku-5-5, claude-opus-5-5, claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2027-01-01 |
| tests/test_approve_acceptance.py | claude-code, codex | claude-haiku-5-5, claude-opus-5-5, claude-sonnet-5-6, gpt-6 | 2026-12-22 |
| tests/test_approve_turns.py | claude-code | claude-sonnet-5-6 | 2026-12-23 |
| tests/test_approve_warnings.py | claude-code | claude-sonnet-5-6 | 2026-12-23 |
| tests/test_authorship.py | claude-code, codex | claude-opus-5-5, claude-sonnet-5-6, gpt-6 | 2026-12-29 |
| tests/test_barred.py | claude-code | claude-opus-5-5, claude-sonnet-5-5, claude-sonnet-5-6 | 2026-12-23 |
| tests/test_barred_links.py | claude-code | claude-sonnet-5-6 | 2026-12-23 |
| tests/test_barred_pdf_layout.py | claude-code | claude-opus-5-5, claude-sonnet-5-6 | 2026-12-23 |
| tests/test_barred_soft_hyphen.py | claude-code | claude-opus-5-5, claude-sonnet-5-5 | 2026-12-16 |
| tests/test_barred_split.py | claude-code | claude-sonnet-5-6 | 2026-12-23 |
| tests/test_barred_strings.py | claude-code | claude-opus-5-5, claude-sonnet-5-5, claude-sonnet-5-6 | 2026-12-26 |
| tests/test_barred_vendored.py | claude-code | claude-sonnet-5-6 | 2026-12-26 |
| tests/test_build.py | claude-code, codex | claude-haiku-5-5, claude-opus-5-5, claude-sonnet-5-6, gpt-6 | 2026-12-30 |
| tests/test_build_layout.py | claude-code | claude-sonnet-5-5, claude-sonnet-5-6 | 2026-12-24 |
| tests/test_build_links.py | claude-code | claude-sonnet-5-6 | 2026-12-23 |
| tests/test_build_trail.py | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-25 |
| tests/test_change_page.py | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-25 |
| tests/test_chrome_print.py | claude-code | claude-haiku-5-5, claude-sonnet-5-5, claude-sonnet-5-6 | 2026-12-24 |
| tests/test_claims.py | claude-code | claude-opus-5-5, claude-sonnet-5-5, claude-sonnet-5-6 | 2027-01-01 |
| tests/test_claims_approval_record.py | claude-code | claude-opus-5-5, claude-sonnet-5-5, claude-sonnet-5-6 | 2026-12-23 |
| tests/test_claims_lines.py | claude-code | claude-sonnet-5-5 | 2026-12-11 |
| tests/test_claims_require_sources.py | claude-code | claude-opus-5-5, claude-sonnet-5-5 | 2026-12-16 |
| tests/test_claims_runs.py | claude-code | claude-opus-5-5, claude-sonnet-5-5 | 2026-12-16 |
| tests/test_claims_sources.py | claude-code | claude-opus-5-5, claude-sonnet-5-5 | 2026-12-16 |
| tests/test_cli.py | claude-code, codex | claude-haiku-5-5, claude-opus-5-5, claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2026-12-22 |
| tests/test_config.py | claude-code | claude-sonnet-5-5 | 2026-11-18 |
| tests/test_contact_rows.py | claude-code | claude-sonnet-5-6 | 2026-12-24 |
| tests/test_csv_forms.py | claude-code | claude-sonnet-5-6 | 2026-12-23 |
| tests/test_doc_cites.py | claude-code | claude-opus-5-5, claude-sonnet-5-5 | 2026-12-22 |
| tests/test_docs_0_14_2.py | claude-code | claude-opus-5-5, claude-sonnet-5-5 | 2026-12-22 |
| tests/test_docs_map.py | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-26 |
| tests/test_drafts.py | claude-code | claude-haiku-5-5, claude-opus-5-5, claude-sonnet-5-5, claude-sonnet-5-6 | 2026-12-22 |
| tests/test_drafts_docs.py | claude-code | claude-haiku-5-5, claude-sonnet-5-5 | 2026-12-22 |
| tests/test_drafts_inputs.py | claude-code | claude-haiku-5-5, claude-opus-5-5, claude-sonnet-5-5, claude-sonnet-5-6 | 2027-01-01 |
| tests/test_drafts_sends.py | claude-code | claude-sonnet-5-6 | 2026-12-23 |
| tests/test_example_keywords.py | claude-code, codex | claude-opus-5-5, claude-sonnet-5-5, gpt-6 | 2026-12-16 |
| tests/test_example_reader.py | claude-code, codex | claude-opus-5-5, claude-sonnet-5-5, gpt-6 | 2026-12-19 |
| tests/test_example_tone.py | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| tests/test_file_limits.py | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-27 |
| tests/test_find_lines.py | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-25 |
| tests/test_finish_no_letter.py | claude-code, codex | claude-haiku-5-5, claude-sonnet-5-6, gpt-6 | 2026-12-31 |
| tests/test_finish_says_why.py | claude-code | claude-sonnet-5-6 | 2026-12-30 |
| tests/test_first_run.py | claude-code, codex | claude-haiku-5-5, claude-opus-5-5, claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2027-01-01 |
| tests/test_fold_agreement.py | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-26 |
| tests/test_forced_failures.py | claude-code | claude-opus-5-5, claude-sonnet-5-5 | 2026-12-16 |
| tests/test_freeze_reader_warning.py | claude-code, codex | claude-opus-5-5, claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2027-01-01 |
| tests/test_gather_add.py | claude-code | claude-haiku-5-5 | 2026-12-26 |
| tests/test_gather_authors.py | claude-code, codex | claude-haiku-5-5, claude-sonnet-5-5, gpt-6 | 2026-12-21 |
| tests/test_gather_evidence.py | claude-code, codex | claude-haiku-5-5, gpt-6 | 2026-12-19 |
| tests/test_gather_fleet.py | codex | gpt-6 | 2026-12-15 |
| tests/test_gather_inventory.py | claude-code, codex | claude-haiku-5-5, claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2026-12-26 |
| tests/test_gather_mine.py | claude-code, codex | claude-haiku-5-5, claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2026-12-26 |
| tests/test_help_lines.py | claude-code, codex | claude-haiku-5-5, claude-opus-5-5, claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2027-01-01 |
| tests/test_keyword_count.py | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| tests/test_keywords.py | claude-code, codex | claude-haiku-5-5, claude-opus-5-5, claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2026-12-22 |
| tests/test_lens_eval.py | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-26 |
| tests/test_lens_gate.py | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-27 |
| tests/test_lens_pass.py | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| tests/test_lens_plan.py | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-27 |
| tests/test_lens_propose.py | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-26 |
| tests/test_linked_files.py | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-27 |
| tests/test_live_profile_check.py | claude-code | claude-haiku-5-5, claude-sonnet-5-5, claude-sonnet-5-6 | 2026-12-29 |
| tests/test_name_scan_fold.py | claude-code, codex | claude-opus-5-5, gpt-6 | 2026-12-19 |
| tests/test_newer_layout.py | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-26 |
| tests/test_no_network.py | claude-code, codex | claude-haiku-5-5, claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2026-12-23 |
| tests/test_note_home.py | claude-code | claude-sonnet-5-6 | 2026-12-28 |
| tests/test_output_failures.py | claude-code, codex | claude-haiku-5-5, claude-opus-5-5, claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2026-12-22 |
| tests/test_packaging.py | claude-code, codex | claude-sonnet-5-5, gpt-6 | 2026-12-13 |
| tests/test_packet.py | claude-code, codex | claude-sonnet-5-5, gpt-6 | 2026-12-19 |
| tests/test_page_budget.py | claude-code | claude-haiku-5-5, claude-sonnet-5-5, claude-sonnet-5-6 | 2026-12-22 |
| tests/test_panel.py | claude-code, codex | claude-fable-5-1, claude-opus-5-5, claude-sonnet-5-5, gpt-6 | 2026-12-16 |
| tests/test_panel_rev2.py | claude-code | claude-sonnet-5-5 | 2026-11-19 |
| tests/test_panel_rev3.py | claude-code, codex | claude-sonnet-5-5, gpt-6 | 2026-12-15 |
| tests/test_panel_rev4.py | claude-code | claude-sonnet-5-5 | 2026-11-19 |
| tests/test_panel_rev4_runs.py | claude-code, codex | claude-sonnet-5-5, gpt-6 | 2026-12-12 |
| tests/test_parse.py | claude-code | claude-haiku-5-5, claude-opus-5-5, claude-sonnet-5-5, claude-sonnet-5-6 | 2026-12-28 |
| tests/test_parse_pdf.py | claude-code | claude-opus-5-5, claude-sonnet-5-5 | 2026-12-16 |
| tests/test_pdf_text.py | claude-code | claude-opus-5-5, claude-sonnet-5-5, claude-sonnet-5-6 | 2026-12-23 |
| tests/test_pipeline_map.py | codex | gpt-6 | 2026-12-16 |
| tests/test_placeholders.py | claude-code | claude-sonnet-5-5 | 2026-11-14 |
| tests/test_placement.py | claude-code | claude-sonnet-5-6 | 2026-12-23 |
| tests/test_polish.py | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-25 |
| tests/test_posting_file.py | claude-code | claude-sonnet-5-5 | 2026-12-11 |
| tests/test_provenance.py | claude-code | claude-haiku-5-5, claude-sonnet-5-5 | 2026-12-24 |
| tests/test_quote_check.py | claude-code, codex | claude-opus-5-5, claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2027-01-01 |
| tests/test_reader_check.py | claude-code, codex | claude-haiku-5-5, claude-opus-5-5, claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2026-12-22 |
| tests/test_reader_contract.py | claude-code, codex | claude-opus-5-5, claude-sonnet-5-5, gpt-6 | 2026-12-16 |
| tests/test_reader_pin.py | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2026-12-27 |
| tests/test_reader_preflight.py | claude-code, codex | claude-sonnet-5-6, gpt-6 | 2027-01-01 |
| tests/test_reader_profile.py | claude-code | claude-sonnet-5-5 | 2026-11-20 |
| tests/test_reader_program.py | claude-code, codex | claude-opus-5-5, gpt-6 | 2026-12-16 |
| tests/test_reader_prompt_file.py | claude-code, codex | gpt-6 | 2026-12-13 |
| tests/test_readme_diagram.py | claude-code | claude-sonnet-5-5 | 2026-12-22 |
| tests/test_readme_truth.py | claude-code, codex | claude-haiku-5-5, claude-opus-5-5, claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2026-12-26 |
| tests/test_ready.py | claude-code, codex | claude-sonnet-5-5, gpt-6 | 2026-12-15 |
| tests/test_record_check.py | claude-code | claude-opus-5-5, claude-sonnet-5-5, claude-sonnet-5-6 | 2026-12-23 |
| tests/test_record_check_inputs.py | claude-code | claude-sonnet-5-5 | 2026-11-16 |
| tests/test_record_docs.py | claude-code | claude-sonnet-5-5 | 2026-11-16 |
| tests/test_record_folder.py | claude-code | claude-opus-5-5, claude-sonnet-5-5, claude-sonnet-5-6 | 2026-12-27 |
| tests/test_record_ingest.py | claude-code | claude-sonnet-5-6 | 2026-12-23 |
| tests/test_resolution.py | claude-code | claude-haiku-5-5, claude-opus-5-5, claude-sonnet-5-5 | 2026-12-16 |
| tests/test_review_method.py | claude-code, codex | claude-opus-5-5, claude-sonnet-5-5, gpt-6 | 2026-12-14 |
| tests/test_roles.py | claude-code | claude-sonnet-5-6 | 2026-12-23 |
| tests/test_roles_declaration.py | claude-code | claude-sonnet-5-6 | 2026-12-23 |
| tests/test_run_shards.py | claude-code | claude-haiku-5-5, claude-sonnet-5-5 | 2026-12-15 |
| tests/test_run_shards_pipelines.py | not recorded | not recorded | not recorded |
| tests/test_save_posting.py | claude-code | claude-haiku-5-5, claude-sonnet-5-5, claude-sonnet-5-6 | 2026-12-22 |
| tests/test_saved_folder.py | claude-code | claude-sonnet-5-6 | 2026-12-26 |
| tests/test_setup.py | claude-code, codex | claude-haiku-5-5, claude-opus-5-5, claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2026-12-26 |
| tests/test_showcase.py | claude-code | claude-sonnet-5-6 | 2026-12-22 |
| tests/test_source_hygiene.py | not recorded | not recorded | not recorded |
| tests/test_spec_readings.py | claude-code | claude-haiku-5-5, claude-sonnet-5-5 | 2026-12-21 |
| tests/test_spec_revisions.py | claude-code, codex | claude-fable-5-1, claude-fable-5-2, claude-haiku-5-5, claude-opus-5-5, claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2027-01-01 |
| tests/test_statements.py | claude-code | claude-sonnet-5-6 | 2026-12-23 |
| tests/test_statements_commands.py | claude-code | claude-sonnet-5-6 | 2026-12-23 |
| tests/test_stats.py | claude-code | claude-sonnet-5-5 | 2026-11-10 |
| tests/test_status_versions.py | claude-code, codex | claude-haiku-5-5, claude-sonnet-5-6, gpt-6 | 2026-12-31 |
| tests/test_steps_notice.py | claude-code, codex | claude-haiku-5-5, claude-sonnet-5-6, gpt-6 | 2027-01-01 |
| tests/test_storage.py | claude-code, codex | claude-opus-5-5, claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2026-12-30 |
| tests/test_support.py | claude-code | claude-opus-5-5 | 2026-12-16 |
| tests/test_take_back_edits.py | claude-code | claude-sonnet-5-6 | 2026-12-23 |
| tests/test_test_hygiene.py | claude-code | claude-opus-5-5, claude-sonnet-5-5 | 2026-11-23 |
| tests/test_tone.py | claude-code | claude-opus-5-5, claude-sonnet-5-5 | 2026-12-22 |
| tests/test_tone_pdf.py | claude-code | claude-opus-5-5 | 2026-12-16 |
| tests/test_trail.py | claude-code | claude-haiku-5-5, claude-sonnet-5-6 | 2027-01-01 |
| tests/test_try.py | claude-code, codex | claude-sonnet-5-5, claude-sonnet-5-6, gpt-6 | 2027-01-01 |
| tests/test_versions_csv.py | claude-code | claude-sonnet-5-5 | 2026-12-18 |
| tests/test_walk_skill.py | claude-code, codex | claude-sonnet-5-6, gpt-6 | 2026-12-22 |
| tests/test_windows_flags.py | claude-code | claude-sonnet-5-6 | 2026-12-26 |
| tests/test_wrapped_compounds.py | claude-code | claude-opus-5-5, claude-sonnet-5-5, claude-sonnet-5-6 | 2026-12-23 |
| tests/test_wrapped_compounds_pdf.py | claude-code | claude-opus-5-5, claude-sonnet-5-5, claude-sonnet-5-6 | 2026-12-23 |
| tests/test_write_recheck.py | claude-code | claude-opus-5-5, claude-sonnet-5-5 | 2026-12-16 |
| track-record | not recorded | not recorded | not recorded |
| track-record.cmd | not recorded | not recorded | not recorded |
