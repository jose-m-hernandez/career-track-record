# Commit identity counts: behaviour spec

Status: signed by the owner on 2026-12-22 (sha256 0678967290a22e378a19fc709b033868a71aacf79dcdc2a9a82a578ea36c2cdc, of the file as it then read marked draft; the status words changed after are not in it). Every example is invented.

Revision: 1.

This spec states only the rule for an `--email` address that matches no commit. The rest of `track-record authorship` is described in [the guide](../guides/authorship.md) and is not restated or changed here.

## 1. Matching (signed 2026-12-22)

`track-record authorship --email ADDRESS [--email ADDRESS]... REPO...`

An `--email` address **matches** a repository when at least one commit reachable from `HEAD`, merges included, has it as its whole author address, case ignored. An address is named by the position of its `--email` option, counted from 1.

## 2. An address that matches nowhere (signed 2026-12-22)

The run is `DEAD` only when an `--email` address matches no repository named in the run. An address that matches at least one of them does not make the run `DEAD`, whatever the others hold.

A `DEAD` run exits `2` and prints no count. Each repository prints its `Repository N` label and, when it has no commit for an address, the row of section 3. One last line names every address that matched no repository:

```text
DEAD   no commit in any repository for --email number 2. Try --list-identities.
```

## 3. An address missing from one repository (signed 2026-12-22)

A repository with no commit for an address says so in its own block, so that a mistyped address still shows.

When some addresses match it, its counts are printed as for any repository, after this row:

```text
No commit here for --email number 2.
```

When no address matches it, in a run where each address matches another repository, the block says so in words in place of the counts:

```text
No commit here for any --email address, so no share is counted.
```

No share, rank or line count is printed for that repository, and never a zero share. The run exits `0`.

## 4. Addresses in the output (signed 2026-12-22)

No author address is printed outside `--list-identities`, in a count, in a row about an address that did not match, or in an error.

## 5. Known answers (signed 2026-12-22)

Repository 1 has commits by `dana@example.com` only. Repository 2 has commits by `dana@example.org` only. Repository 3 has commits by `other@example.com` only.

| Case | Run | Expected |
|---|---|---|
| two addresses, two repositories | both of Dana's, repositories 1 and 2 | each block has its counts and one `No commit here for --email number` row; exit 0 |
| a repository without Dana | both of Dana's, repositories 1, 2 and 3 | block 3 is the sentence for no address, with no share; exit 0 |
| typo | `dana@example.com` and `dnaa@example.org`, repositories 1 and 2 | `DEAD` for number 2; no count; exit 2 |
| wrong address | `dana@example.com`, repository 3 | `DEAD` for number 1; no count; exit 2 |
| privacy | every case above | no author address in standard output or standard error |

## 6. What this changes (signed 2026-12-22)

Before this rule, a repository that lacked any one of the addresses printed only a `DEAD` line in place of its counts, and the run exited `2`, even when the address matched another repository in the same run.
