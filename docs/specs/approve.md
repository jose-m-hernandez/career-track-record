# `track-record approve`: behaviour spec

Status: accepted. The maintainer signed it on 2026-12-11 (sha256 6fb6f68b2016cd143ce49618a150b8ed84a3eee4027f0e96b5c9446f96da285a, taken with this line reading `Status: draft, not signed.`) and twice on 2026-12-22: first sha256 25c0044496fc5b8240be5a647dd0b49e5c42ce9dbd126d9972fe5f1be36d59df, of the file as it then read, and later sha256 bf2c7015a4ebb2dd0130ada6e2a2f2a7c3aeb76cdb986903942ead312dbde33e, of the file as it then read; the status words changed after are not in it. He signed the wording of the sentences for a line not offered (sections 4 and 12) on 2026-12-22. He signed the wording of the two refusals that say what to do next (`--yes` or `--no` without `--shown`, and a proposals file that cannot be read; sections 2, 5, 9 and 12) on 2026-12-22 and it was applied after, so it is in no file hash. Signed by the owner on 2026-12-22 (sha256 9587b95edcaee057cb9471c1d45ae13c6519096522648dbd51d9288e69021003, of the file as it then read; the status words changed after are not in it). Revision 5 signed by the owner on 2026-12-22 (sha256 baa3058aa28015a23a8a24c0a959627a44033c74d883554b15c8040cf37a1185, of the file as it then read marked draft; the status words changed after are not in it). Revision 6 signed by the owner on 2026-12-23 (sha256 852959815f1ffa37c19e40ac4fc654743001858b7d6d30402048097a466dc669, of the file as it then read marked draft; the status words changed after are not in it). Revision 7 signed by the owner on 2026-12-23 (sha256 1f6d9898e3910cf8906c56455d1820971c99efec8c2f92ee62422c5e7bf6d6a8, of the file as it then read marked draft; the status words changed after are not in it). Revision 8 signed by the owner on 2026-12-23 (sha256 cd086ab255e47cd65fee0db81b3cec13a9f95e82380a2eafb960db1e5bb85303, of the file as it then read marked draft; the status words changed after are not in it). Revision 10 signed by the owner on 2026-12-24 (sha256 e977e886da4542863e435d015b3b8ab9b9f7b2f99f5624fd7196c3a7353c190f, of the file as it then read marked draft; the status words changed after are not in it). Revision 11 signed by the owner on 2026-12-24 (sha256 5e28245440c70758d547204140b43ebe887b5e96de12ecb552f8ff9ed074bfe7, of the draft of the wording as he signed it, which is not in this repository). Revision 12 was signed by the owner on 2026-12-24 (sha256 dae9d05663f3628dd6a8e204cb115908fce600ec81ca015dc0364c37f2e9178a, of the wording as he signed it, which is not in this repository). Revision 13 was signed by the owner on 2026-12-25 (sha256 981e814ab7cd5c3f06def53fc63ba45b04c2c302a262032a8e568d86d7da5908, of the wording as he signed it, which is not in this repository).
Date: 2026-12-11.
Revision: 13. Gives a current folder whose `claims.csv` lacks a statement column its own refusal (the section at the end; signed 2026-12-25). Revision 12. Says that a claim id a saved answer names is not given again (the section at the end; signed 2026-12-24). Revision 11. With `--no`, `--reason N TEXT` records your reason for a refusal and a later listing shows it (the section at the end; signed 2026-12-24). Revision 10. A `--yes` or `--no` run adds a row to an application's decision trail when the proposals file is directly in that application's folder (the section at the end; signed 2026-12-24). Revision 9. Warnings are printed beside a statement too (the section at the end; signed 2026-12-23). Revision 8. Adds the statement line: a line can rest on the person's word, with or without a quote (the section at the end; signed 2026-12-23). Revision 7. Replaces the sentence of section 6 that begins "Without `--require-approval-record`, `claims` still passes" and ends "reads `approvals.tsv`.", and says which `claims` section 1 means (the section at the end; signed 2026-12-23). Revision 6 adds warning lines to the listing; see the section of that name (signed 2026-12-23). Revision 5. `approve` writes nothing when `approvals.csv` repeats a column the tool reads (the section at the end; signed 2026-12-22). Revision 4. A `--shown` value that does not match the listing gets its own words, in section 5 and in rows 12.12, 12.16 and 12.38; a change during the run keeps the earlier words (section 5). (signed 2026-12-22) Revision 3. A title line, as section 3 defines it, is offered at any length (sections 3 and 11, rows 12.44 to 12.47). Revision 2. Adds the file names and CSV form of the claims list and approval record in a record folder with the new layout, and the claim ids `approve` assigns (the section 'Revision 2'). Revision 1 was signed on 2026-12-11.

`approve` is a working name until the owner settles it. So are the file names `proposals.txt` and `approvals.tsv`, and the option `--shown`. `track-record` is the command name this release uses.

## 1. Scope

`approve` lists sentences that an AI app has proposed from the person's old résumés, shows each one with the old text it quotes, and records the person's yes or no. It never writes an `approved` sentence to the claims list unless the command is given a yes for that exact listing; it cannot tell who gave it (section 11); a no writes a `refused` line (section 7).

It reads two things and writes two things:

- reads `proposals.txt` and the files under the record folder's `sources/` folder it names;
- reads `claims-list.txt` (section 7) and `approvals.tsv`, both in the record folder;
- writes `claims-list.txt` and `approvals.tsv` only in write mode (section 5) and in `--withdraw` (section 6, which writes `approvals.tsv` only). A run that succeeds only appends (section 7); a run whose write fails restores the files as section 7 says.

The person's app runs the command for the person. The command cannot tell the person's keystrokes from the app's (section 11). This command therefore records a proposal as approved only on a `--yes` with a matching `--shown`. An app or a person can still edit the files directly, and `--shown` does not prove that anyone saw the listing (section 11).

Nothing here is a claim about the sentence's truth. Approval is the person's, and by default `claims` checks only that an approved sentence is still on the list; `--require-approval-record` also checks the approval record.

## 2. The proposals file

`proposals.txt` is read with the claims-list reader of [claims.md](claims.md) section 3.1, with two differences. The first is the status: every entry must be `proposed`. The second is that a note field is refused, which is a departure from `claims.md` section 3.1 and is deliberate. The reason: a note would be text the person is not shown, and a fourth field is also how a tab inside a sentence would be caught. The shared sentence is the reader's rule, used unchanged: two entries with one prepared sentence refuse the whole file, as `claims.md` section 3.1 says.

Each entry is two lines:

```text
proposed<TAB>Led forty engineers.<TAB>sources/resume-2019.txt
quote<TAB>Led forty engineers
```

- The **sentence** is how the claim would read on a résumé. The **source** is a path relative to the record folder, as `claims.md` section 3.5 reads it. The **quote** is what the old résumé says, word for word.
- An entry line has at most three fields. A quote line has at most two: `quote`, then the quote.

**The place of the file.** The proposals file must resolve inside the record folder, by the same test as sources (section 3, condition 1): `os.path.realpath`, then `write_guard.inside` against the record folder. Otherwise the run is refused with `cannot run: the proposals file is not inside the record folder`, exit `2`, nothing written, and nothing of the file is read. A missing file whose path is inside the record folder gets the reader's message, as section 9 says. For the proposals file that line is `cannot run: the proposals file cannot be read; check the path after --proposals, then run the command again`. This check comes before the reader, so a file outside is refused whatever its content.

`approve` refuses the whole file, exit `2`, and writes nothing. Each refusal prints one line, `cannot run: <reason>`, on standard error (section 9). The checks run in two stages:

1. **The reader first.** The claims-list reader of `claims.md` section 3.1 reads the whole file before `approve` checks anything, so its refusals come first. They are the reader's own messages, as `claims.md` section 7 gives them, and they include:
   - a quote line under an entry with no source: `entry #<N> has a quote but no source`;
   - two entries with the same prepared sentence: `entries #<M> and #<N> are the same sentence`, where `<M>` is the earlier entry. The reader checks this after the whole list is read;
   - the other rules of `claims.md` section 3.1 that the reader enforces (the list cannot be read, a quote line comes before the first entry, an entry has two quote lines, a quote is empty once prepared).
2. **Then `approve`, entry by entry in file order.** For each entry the checks run in this order, and the first one the entry fails refuses the file:
   - any entry is not `proposed`, so a proposals file can never carry an approval: `entry #<N> is not proposed`;
   - any entry line has more than three fields (a note field): `entry #<N> has a note field`;
   - any quote line has more than two fields: `entry #<N> has a quote line with a third field`;
   - the entry has no source and no quote line: `entry #<N> has no source`. (An entry with a quote line and no source is refused by the reader first, as in stage 1.)
   - the entry has no quote line: `entry #<N> has no quote`.

`<N>` is the entry's number in the proposals file.

### 2.1 The proposer's duties

Whatever writes `proposals.txt` (the person's app, or the person) must follow these duties. After each one, what the tool can and cannot check is stated. The tool checks the file it is given; it does not check the proposer's judgement.

1. **One claim per sentence.** A sentence states one piece of work under one verb. A list of tools or places under that verb stays one claim. Two verbs about different work make two sentences. A split never drops a qualifier ("helped", "co-", the team, a date range, "about"): the qualifier travels with every sentence it governed. Sentences are never merged. **Not checked.**
2. **One contiguous quote.** A quote is one contiguous passage, verbatim, from the named source: no ellipses, no stitched pieces, no paraphrase. Every number, title, date and the leading verb of the proposed sentence appear inside the quote. **Checked:** the quote is found in the source (`claims.md` section 3.5, folding). That every number, title, date and the leading verb of the proposed sentence appear inside the quote is **not checked**; the person sees the lines around the quote (section 4) and decides.
3. **Sources are the person's own documents.** Sources are documents about the person's own work: earlier résumés, cover letters, profile exports, and things others wrote about them (a review, an offer letter). Not job postings, templates or samples, another person's résumé, or an AI draft the person never sent. **Not checked:** the tool cannot tell these apart. It checks only that the source is a file under `sources/` (section 3, condition 1).
4. **An old document is an earlier statement, not proof.** Neither the tool's output nor a guide says "verified", "checked" or "sourced" about a proposal or its approval. **Checked:** the tool's own wording never uses those words. **Not checked:** what the proposer's app writes around a proposal.
5. **A proposal carries no grade, and the claims list gains none.** **Checked:** a note field is refused (section 2), so no grade rides in a field. **Not checked:** a grade written into the sentence text itself.

## 3. Offered and not offered

A file in which two entries have one prepared sentence is refused as a whole (section 2), so no entry of such a file is offered.

For each entry, in file order, `approve` checks the five conditions below in this order, and **offers** the entry when all five hold (conditions 4 and 5 do not apply to a title line, below). An entry that fails one gives the reason of the first it fails, and the conditions after it are not run for that entry:

1. the source resolves, after following links, to a regular file inside the record folder's `sources/` folder. The check uses `os.path.realpath` and `write_guard.inside`, and runs before any file is opened. The record folder's `sources/` folder **itself** must also resolve, after following links, inside the record folder, by the same test and before any file is opened; if it does not, every entry fails with the reason `source is not a file under sources/`. An absolute path, a `..` that leaves `sources/`, a link that leads out of it, or a path that does not exist fails. Reason: `source is not a file under sources/`.
2. the quote is found in the source, by the quote check of `claims.md` section 3.5. Reason: `quote not found`, or `source unreadable (<r>)`, where `<r>` is the reason of `claims.md` section 3.5.
3. the prepared sentence (`claims.prepare`, `claims.md` section 4) is not in the claims list under any status. Reason: `already in the claims list`.
4. the prepared sentence has at least three words. The words are counted after `claims.prepare`, split on whitespace. Reason: `fewer than three words`.
5. the **quote** has at least three words, counted after `claims.prepare`, split on whitespace. Reason: `quote fewer than three words`.

The two three-word conditions, 4 and 5, are a floor only: three words can match by chance. They do not apply to a title line. An entry is a **title line** when a line of the named source, its surrounding space and its paired bold and italic marks taken off, starts `Title:`, what follows that label, prepared by `claims.prepare`, is exactly the prepared sentence, and the prepared quote is exactly the prepared sentence too. A title line is offered at any length when conditions 1 to 3 hold, and the person decides it like any offered entry.

An entry that is a `##` heading typed with a final colon is not offered when you refused the same words without it. Reason: `already in the claims list`.

A not-offered entry prints one line and nothing else about the entry: `not offered, proposal entry #<M>: <reason>`, where `<M>` is its entry number in the proposals file. It prints no sentence, source or quote.

An entry not offered is not read further than its reason needs. In particular, condition 1 is checked before any file is opened, so a source outside `sources/` is never opened.

## 4. The listing and the shown hash

`approve --proposals FILE` writes nothing. It prints the offered entries first, in file order, then one `not offered` line for each entry not offered, in file order, then, when at least one entry was not offered, the line `For a line not offered, fix its entry in your proposals file and list again; docs/guides/approve.md says what each reason means.`, then the last line. It exits `0`.

Offered entries are numbered from 1 in file order. That **offered number** is the number that `--yes`, `--no` and the shown hash use. Each offered entry is printed as a block:

```text
offered #<N>
    sentence: <sentence>
    source: <source>
    quote: <quote>
    line <n>: <text>
```

`<sentence>`, `<source>` and `<quote>` are the fields as stored, escaped exactly as `barred.md` section 6 escapes a printed path, so that no field can forge or hide a line. The last line is `shown: <H>`, always, also when no entry is offered.

**The source lines.** After the `quote:` line of each offered entry's block, one `line <n>: <text>` line is printed for each source line shown for that entry (the block above shows one). The source's text is the text the quote check reads (`claims.md` section 3.5). Lines and their numbers, from 1, are as `claims.md` section 3.2 counts them: LF, CRLF and a lone CR each break a line, and a form feed does not. For **each** place the quote is found, the **run** is every line from the one holding the first character of the match to the one holding the last. Each run is shown with the nearest non-blank line before it and the nearest non-blank line after it, where there is one. A blank line is one holding only whitespace. The lines shown are those of all the places, in file order, each line once; blank lines are not shown. Line numbers show where the shown lines are not next to each other. `<text>` is the line without its line break and without form feeds, otherwise as stored, escaped as the other fields are.

**The shown hash H.** H is the lower-case hexadecimal sha256 of a text built as follows:

1. the first line is `<sha256 of the proposals.txt bytes> <sha256 of the claims-list.txt bytes, or the word none when the claims list is missing>`, the two hashes separated by one space. Each file is hashed on its own;
2. then one line `<number> <key> <context>` for each offered entry, in the order listed. `key` is as section 8 defines it. `context` is the lower-case hexadecimal sha256 of the UTF-8 bytes of that entry's `line` lines exactly as printed (section 4), each ending in one line feed;
3. every line ends in one line feed, the last included.

Each file is hashed on its own. So bytes moved between the two files change H. The lines of step 2 bind each number to the entry she was shown: a change under `sources/` that changes which entry a number names also changes H, although neither list file changed. The context of step 2 binds the source lines shown: a change to a shown line, or one that changes which lines are shown, changes H.

**Worked example (invented data).** The proposals file is the two lines above, 80 bytes, sha256 `0d73506db193d4904767a7e0ec4a18770a35431f7f6f701e38da06fb9c2bd273`. The source `sources/resume-2019.txt` holds `Led forty engineers at Example Corp.`. There is no claims list, so the first line ends in `none`. The key of the entry is `465d4a9fda95f77d7d5e4d2cde0074f8c83bea4eb49eeb56849dd1a92f366f10` (section 8). The hashed text is:

```text
0d73506db193d4904767a7e0ec4a18770a35431f7f6f701e38da06fb9c2bd273 none
1 465d4a9fda95f77d7d5e4d2cde0074f8c83bea4eb49eeb56849dd1a92f366f10 685009481544a5c09ef773ab008c00dc67765e996da613a8c1d5db459e78b9a9
```

The entry's one `line` line is `    line 1: Led forty engineers at Example Corp.`, so its context is the sha256 of that line with its line feed, `685009481544a5c09ef773ab008c00dc67765e996da613a8c1d5db459e78b9a9`. Then H is `915cf12291d12456d2d264b34f5937c2ee5dc661d48839179ecec3277c0269f9`. The last line of the listing is `shown: 915cf12291d12456d2d264b34f5937c2ee5dc661d48839179ecec3277c0269f9`.

**Invisible characters.** Control and format characters in a field are shown as escapes, as above. Other characters that do not show on screen (for example a variation selector or an unusual space) are kept in the record and in the hash, and the person does not see them. A sentence holding one is still the sentence the record stores.

## 5. Deciding: `--shown`, `--yes`, `--no`

Write mode is `approve --proposals FILE --shown H --yes LIST --no LIST`. `--shown` is required with `--yes` or `--no`, and at least one of `--yes` and `--no` is required with `--shown`. Not every offered entry needs a decision. `LIST` is numbers separated by single commas, for example `--yes 1,3 --no 2`. Each number is a digit 1 to 9 followed by any digits. Anything else (an empty element, a sign, a space, a leading zero) is a usage error (section 9).

The command reads the proposals file and builds the offered list again, computes H from it, and refuses the whole run, exit `2`, with nothing written, in this order. Each refusal is `cannot run: <reason>`:

- `--yes` or `--no` is given without `--shown`: `--shown is required with --yes or --no; list the proposals, then run the command again with --shown and the value the listing ends with`;
- `--shown` is given without `--yes` or `--no`: `give --yes or --no with --shown`;
- H does not match `--shown`: `the --shown value does not match this listing: it was copied wrong, or the proposals, your claims list or a source changed; list them again and copy the value on the shown: line`;
- your claims list changes, or a chosen entry's source no longer passes the re-check, between the `--shown` check and the write: `the proposals, your claims list or a source changed since they were shown; list them again`;
- a number is not an offered entry: `<n> is not an offered entry`;
- a number is given twice, in one option or across `--yes` and `--no`: `<n> is given twice`.

Otherwise it re-checks each quote and the `sources/` rule of section 3, then writes (section 7).

## 6. Withdrawing an approval

A wrong approval cannot be reversed by writing `refused`: two entries with one prepared sentence make the whole claims list unusable (`claims.md` section 3.1). So `approve --withdraw N` is the only way to reverse an approval.

`approve --withdraw N` takes no `--proposals`, `--shown`, `--yes` or `--no`: with any of them it is a usage error (section 9). `N` is one number: a digit 1 to 9 followed by any digits. Anything else (for example `x`, `0`, `01`, `1,2`, or nothing) is a usage error. `N` is the number of an `approved` entry in the claims list: the `<C>` that the write line of section 7 names (`now entry #<C> in your claims list`). The command appends one `withdrawn` row with that entry's `key` to `approvals.tsv` (section 8), prints two lines, `withdrawn, claims list entry #<N>: <sentence>` and `still in your claims list; claims fails it only with --require-approval-record`, and exits `0`. `<sentence>` is the entry's sentence as stored, escaped as section 4 says. The claims list is unchanged: its bytes are the same before and after. Repeating the command appends another row.

An `N` that is not an `approved` entry, including one that is not in the claims list, is refused with `cannot run: entry #<N> is not an approved entry`, exit `2`, and nothing written. A missing claims list counts as empty, so it gives that same refusal; it is not a refusal of its own. A claims list that the reader refuses (`claims.md` section 3.1, for example two entries with one sentence, or an unknown status) is refused with the reader's own message as `cannot run: <reason>`, exit `2`, and nothing written. A withdrawal that cannot be appended follows section 7, including its rollback, and `approvals.tsv` is created when missing as section 7 says.

A withdrawn sentence is not offered again until its line is deleted from the claims list. The rule for offering in section 3, condition 3, applies while the line stays. To drop the sentence for good, the person deletes the line, or asks the app to, which is an edit of the person's own data and outside this tool.

Once the withdrawn sentence's lines are deleted, the sentence can be proposed and approved again. The new `approved` row, after the `withdrawn` one, passes `--require-approval-record`, because the last matching row that is `approved` or `withdrawn` is then `approved`. Without `--require-approval-record`, `claims` still passes a withdrawn sentence whose line is on the claims list: the flag is the only check that reads `approvals.tsv`.

Under `--require-approval-record` (`claims.md` revision 5), an entry fails when the last matching row that is `approved` or `withdrawn` is `withdrawn` (`claims.md` R5.4). The run exits `1` with `approval withdrawn, entry #N`.

## 7. The record: append and rollback

The record folder is the one `track-record setup` records. Without one the command cannot run: it exits `2` and prints one `cannot run:` line on standard error, as the other commands of this tool do. The wording of that line is not promised in this spec.

Writes go through `write_guard.recheck`, and every target must be inside the record folder.

- **`claims-list.txt`** receives, for each yes, the two lines `approved<TAB>sentence<TAB>source` and `quote<TAB>quote`; for each no, the line `refused<TAB>sentence`. The sentence and source are the fields as stored. The file is created if missing. If the file is not empty and its last byte is not a line feed, one line feed is written first.
- **`approvals.tsv`** (beside the claims list) receives one row per decision, section 8. It is created if missing, and gets the same line-feed rule as the claims list.

A run that succeeds only appends to both files: the prior bytes stay an exact prefix of the new bytes. A run whose write fails restores both files, as the next two sentences say. The claims list is appended first and `approvals.tsv` second, so a death between the two leaves an approval with no record, which fails under `--require-approval-record`. If either append fails, each file is restored to the bytes it held before the run: a file the run created is removed, and any other is cut back to its prior length. The run then exits `2` with `cannot run: cannot write the record; nothing was changed`. If the restore fails too, the run exits `2` with `cannot run: cannot write the record; check claims-list.txt and approvals.tsv`.

On success, one line per decision, in number order, `approved, offered #<N>, now entry #<C> in your claims list` or `refused, offered #<N>, now entry #<C> in your claims list`; the run exits `0`. `<N>` is the offered number (what `--yes` and `--no` took). `<C>` is the entry's number in the claims list after the write, counted as the claims reader numbers entries (entry lines only), so `--withdraw` takes it. If that output cannot be written, the run exits `2` with one line `cannot run: cannot write output` on standard error, and the decisions stand.

## 8. `approvals.tsv`

Four tab-separated fields, one row per decision, no header row. Every row has four fields.

| column | content |
|---|---|
| `date` | the local calendar date of the decision, `YYYY-MM-DD` |
| `decision` | `approved`, `refused` or `withdrawn` |
| `key` | the key of the entry (below) |
| `shown` | the H the decision was made against; `none` for a `withdrawn` row |

"Latest" means last in the file.

**`key`** is the lower-case hexadecimal sha256 of the UTF-8 bytes of three values joined with tab characters: the prepared sentence (`claims.prepare`), the source field, and the quote, each as the claims reader returns it. The reader trims the sentence and the source; it does not trim the quote, which is used exactly as returned. No line feed is added. In `key`, a missing source or quote is the empty string. So a record approves one sentence, from one source, with one quote.

## 9. Exit status

- `0`: a listing; a write that completes; a withdrawal that completes.
- `2`: every refusal under sections 2, 3, 5 and 6, and every refusal of the claims list (section 6), with nothing written; a write that fails and is rolled back (section 7), with the messages of section 7; and an output that cannot be written: for a listing, a write or a withdrawal, one line `cannot run: cannot write output` on standard error. For a write or a withdrawal the decisions stand.

Every refusal is one line on standard error, `cannot run: <reason>`, with nothing on standard output, and exits `2`. When a run meets more than one fault, it reports the first in this order:

1. usage: an unknown option, a missing `--proposals`, a list value that is not allowed by section 5, and `--withdraw` with an `N` not allowed by section 6 or with `--proposals`, `--shown`, `--yes` or `--no` (each is a usage error, as `cli.md` section 3 says; the wording of its reason is not promised, as `cli.md` section 5 says of usage messages);
2. no record folder (section 7);
3. with `--proposals`: the proposals file's place (section 2), then the reader's refusals on it, then section 2's checks entry by entry; a missing or unreadable file is refused with the reader's own message, which for the proposals file is the line `cannot run: the proposals file cannot be read; check the path after --proposals, then run the command again`;
4. the claims list: the reader's refusals (section 6); a missing claims list counts as empty;
5. `--shown`: the checks of section 5, in the order that section gives;
6. the numbers: the checks of section 5 for `--yes` and `--no`.

A `--withdraw` run has no proposals file, so its order is usage, no record folder, the claims list, then the entry check of section 6.

## 10. Privacy

`approve` prints quotes and source paths. `claims` never does (`claims.md` section 6). This is a review screen for the person's own files under `sources/`, and the printed text is only what is in those files and in the person's own claims list. The spec says so here so that no reader takes `approve` output for `claims` output.

The output of section 4 never prints a key. The `shown:` line holds a hash, not a key or a path. Apart from the entry numbers, the `shown:` hash and the fixed not-offered reasons of section 3, nothing is printed that is not in the proposals file, the claims list or under `sources/`, apart from the fixed words of sections 4, 6 and 7.

## 11. Known limits

These are the limits of the design, stated as they stand. Where a limit cites a file, the file is in this repository. Each row is the design's own row; a row marked Closed says what a check does, and a row marked Limit says what is not checked.

| Way it could happen | Closed by, or stated limit |
|---|---|
| Her app writes `approved` straight into `proposals.txt` | Closed: `approve` refuses any non-`proposed` entry |
| Her app writes or edits `approved` straight into `claims-list.txt` | Closed under `--require-approval-record` (`claims.md` revision 5): no matching `key`, unless a record row is forged too. The README path turns it on |
| After approval, the source field is pointed at another file holding the quote | Closed: the source field is part of `key` |
| A proposal quotes text its source does not hold | Closed: not offered; `claims` re-checks it under `--require-local-sources` |
| A proposal cites a file outside `sources/`, such as anything her app can read | Closed: not offered, and nothing is read from it |
| The same number given twice, or in both `--yes` and `--no` | Closed: the run is refused and nothing is written |
| Bytes moved between the proposals file and the list keep H the same | Closed: H hashes each file on its own |
| A file under `sources/` changes after the listing, so a number names an entry she was not shown | Closed: H includes each offered number with its `key` and the `line` lines shown (section 4), so editing a shown neighbour line refuses the run |
| The claims list does not end in a line feed, so the first appended line joins the last one | Closed: a line feed is written first |
| A tab inside a sentence splits it, so she is asked about a fragment | Partly closed: she is shown the stored field exactly as it will be stored, and a fourth field refuses the file. **Limit:** a sentence cut by a tab into sentence and source is offered only if the "source" is a file under `sources/` holding the quote |
| A wrong approval needs reversing | Closed: `--withdraw` (section 6) |
| An approved sentence later changes in case, spacing, curly quotes, U+2010/2011, invisible characters, or one final `.`, `!` or `?` | **Limit, by design:** these fold to the same prepared sentence (`claims.md` section 4; `claims.py` lines 77–89), so "LED FORTY ENGINEERS?" passes as approved "Led forty engineers." The record `key` uses the same prepared form. This spec says so word for word |
| A line-start bullet, number or `#` is added | **Limit, by design:** markers at a block start are not part of a sentence (`claims.py` line 42, `_MARKER`). `**`, `_` and backticks still count as text and fail |
| Two approved fragments on two lines pass as one claim | **Limit:** `claims.md` revision 4, decision 12, and `_cover_lines` (`claims.py` lines 330–348). Mitigated by the proposer's duty 1 (section 2.1), which the tool does not check, and by the three-word floors of section 3 (conditions 4 and 5) |
| The sentence goes further than the quote ("led" where the old résumé says "helped") | **Not closed by a check.** She sees the sentence and quote side by side before saying yes. The guide says to compare the verb (`docs/guides/claims.md` line 74) |
| Her app runs `approve --yes` without asking her | **Not closable by a local tool** while her app runs commands for her: the tool cannot tell her keystrokes from the app's. What it can do: each decision leaves a dated row in `approvals.tsv`; a wrong one is withdrawn with `--withdraw`. Requiring a real terminal would close it, but it would shut out the person the tool is for. The decision is made: her app carries her yes. `--shown` matches the files to a listing; it does not show that anyone saw it. |
| A qualifier further from the quote than the lines shown (section 4) is not shown, so the person does not see it | **Limit:** the lines shown are each run and its nearest non-blank neighbours, so a qualifier two non-blank lines above the quote's line is not shown (12.42). The person sees the lines shown and decides |
| A record row forged by hand or by the app | **Limit:** the flag cannot tell a forged row from a real one (`claims.md` R5.6). |
| An approved title line of one or two words is a claims-list entry like any other | **Limit:** the claim check takes those words wherever they stand as their own sentence, not only under the name, and short entries can together cover a longer line (`claims.md` revision 4, decision 12). The person decides each one |

## 12. Known answers

Invented data throughout. The example proposals file of section 2, with its source `sources/resume-2019.txt` holding `Led forty engineers at Example Corp.`, is the base case. Every row is decided by the rules of sections 2 to 9. In every row the proposals file is inside the record folder unless the row says otherwise. The listings are given after the table, each in full; the hash values are computed.

| # | Input | Expected |
|---|---|---|
| 12.1 | the section 2 file, with `--proposals` only | listing A below; exit 0; nothing written |
| 12.2 | the section 2 file with its entry's status changed to `approved` | `cannot run: entry #1 is not proposed`; exit 2; nothing written |
| 12.3 | the section 2 file with a fourth field `Example note` on the entry line | `cannot run: entry #1 has a note field`; exit 2; nothing written |
| 12.4 | the section 2 file with the quote line having a third field | `cannot run: entry #1 has a quote line with a third field`; exit 2; nothing written |
| 12.5 | an entry with no quote line | `cannot run: entry #1 has no quote`; exit 2; nothing written |
| 12.6 | the section 2 file with the quote `Led fifty engineers at Example Corp` (the word `fifty` is not in the source) | listing B below: not offered, no entry block; exit 0; nothing written |
| 12.7 | three proposals with three distinct sentences, each with a quote line of the form `quote<TAB>...`: `Led forty engineers.` (quote `Led forty engineers`), `Shipped the Example importer in 2021.` (quote `Shipped the Example importer`) and `Wrote the Example style guide.` (quote `Wrote the Example style guide`); their sources are `/example/outside.txt` (absolute), `../resume.txt`, and a link inside `sources/` that points to a file outside it | each not offered, `not offered, proposal entry #N: source is not a file under sources/`; exit 0; the file is never opened (a test replaces `open` with a failure and runs it) |
| 12.8 | the claims list is the one line `refused<TAB>Led forty engineers.` ending in a line feed; the proposals file is the section 2 file | `not offered, proposal entry #1: already in the claims list`, then `shown:` with the hash of the first line (the proposals hash and the claims-list hash, as section 4 gives them) and no entry block; exit 0 |
| 12.9 | two proposals whose sentences fold to one prepared form, `Led forty engineers.` and `led forty engineers.`, both with source `sources/resume-2019.txt` and quote `Led forty engineers` | `cannot run: entries #1 and #2 are the same sentence`; exit 2; nothing written |
| 12.10 | the sentence `Led forty.` (two words after `claims.prepare`) | not offered, `fewer than three words`; `Led forty engineers.` (three words) is offered |
| 12.11 | section 4's example, then `--shown` with the H of 12.1 and `--yes 1` | written: `claims-list.txt` gains the two `approved` lines of section 7; `approvals.tsv` gains one row, four fields: the local date, `approved`, key `465d4a9f…f10`, shown `915cf122…269f9`; `approved, offered #1, now entry #1 in your claims list`; exit 0 |
| 12.12 | 12.11 with a wrong `--shown` | `cannot run: the --shown value does not match this listing: it was copied wrong, or the proposals, your claims list or a source changed; list them again and copy the value on the shown: line`; exit 2; both files byte-identical |
| 12.13 | `--yes 1,1`, and `--yes 1 --no 1` | each `cannot run: 1 is given twice`; exit 2; both files byte-identical |
| 12.14 | `--yes 2` where only one entry is offered | `cannot run: 2 is not an offered entry`; exit 2; both files byte-identical |
| 12.15 | a claims list holding the one line `refused<TAB>Led fifty engineers.` with no final line feed; the section 2 file with the source of 12.1, listed (listing A's shape, its last line `shown: 3e5529027e8bcf397b89384e01fd44b6a6ad6d1291577a8cf58e021c2f4a39b2`), then `--shown 3e5529027e8bcf397b89384e01fd44b6a6ad6d1291577a8cf58e021c2f4a39b2` with `--yes 1` | the claims list gains one line feed before the appended lines; its old bytes are an exact prefix; `approved, offered #1, now entry #2 in your claims list`; exit 0 |
| 12.16 | the section 2 file with a second entry, `proposed<TAB>Shipped the Example importer in 2021.<TAB>sources/resume-2019.txt` and `quote<TAB>Shipped the Example importer`, the source holding both sentences, one per line; then the source's first line is removed | before the edit, two offered entries, numbered 1 and 2; after it, the first entry is not offered and the second takes number 1, so H changes; `--shown` of the old listing refused, `cannot run: the --shown value does not match this listing: it was copied wrong, or the proposals, your claims list or a source changed; list them again and copy the value on the shown: line`; exit 2; neither list file changed by the edit |
| 12.17 | `--withdraw 1` on a claims list holding entry 1 as `approved` with the sentence `Led forty engineers.`, with its approval row | `withdrawn, claims list entry #1: Led forty engineers.`, then `still in your claims list; claims fails it only with --require-approval-record`; one `withdrawn` row appended, its `shown` field `none`; the claims list byte-identical; exit 0 |
| 12.18 | 12.17, then `claims --require-approval-record` (`claims.md` revision 5) | exit 1, `approval withdrawn, entry #1` |
| 12.19 | 12.1 run with stdin redirected from `/dev/null` (not a terminal) | the same as 12.1; no rule above depends on stdin |
| 12.20 | a file in `sources/` changed so that its quote no longer matches, after 12.11 | `claims --require-local-sources` fails the entry; `approve` is not run again |
| 12.21 | three proposals in this order: `Led forty engineers.` with quote `Led forty engineers`; `Led fifty engineers.` with quote `Led fifty engineers`; `Led forty engineers at Example Corp.` with quote `Led forty engineers at Example Corp`; the source holds `Led forty engineers at Example Corp.` | listing C below: the offered numbers 1 and 2 are proposal entries 1 and 3; the not-offered line names proposal entry #2; exit 0 |
| 12.22 | the section 2 file with the sentence `Led` followed by a zero-width space (U+200B), then ` forty engineers.` | listing D below: the sentence is shown as `Led\u200b forty engineers.`; the key is the same as 12.1's (the prepared sentence drops the character); exit 0 |
| 12.23 | `--yes 1` with no `--shown`, on the section 2 file | `cannot run: --shown is required with --yes or --no; list the proposals, then run the command again with --shown and the value the listing ends with`; exit 2; nothing written |
| 12.24 | `--withdraw 1` on a claims list holding entry 1 as `refused` | `cannot run: entry #1 is not an approved entry`; exit 2; the claims list and `approvals.tsv` byte-identical |
| 12.25 | the section 2 file with the source field removed from the entry line, so the entry has a quote line and no source | `cannot run: entry #1 has a quote but no source`; exit 2; nothing written. The reader's refusal of section 2, stage 1 |
| 12.26 | a proposals file holding one line, `proposed<TAB>Led forty engineers.`, with no quote line and no source | `cannot run: entry #1 has no source`; exit 2; nothing written |
| 12.27 | entry 1 with a note field, `proposed<TAB>Led fifty engineers.<TAB>sources/resume-2019.txt<TAB>Example note`, and the quote line `quote<TAB>Led fifty engineers`; entries 2 and 3 both with the sentence `Led forty engineers.`, source `sources/resume-2019.txt` and quote `Led forty engineers` | `cannot run: entries #2 and #3 are the same sentence`; exit 2; nothing written. The reader's refusal comes before the note-field refusal of section 2 |
| 12.28 | the section 2 file with its source field `sources/missing.txt`, a file that does not exist | `not offered, proposal entry #1: source is not a file under sources/`, then `shown:` with the hash of the first line (the proposals hash and `none`, as section 4 gives them); exit 0; nothing opened |
| 12.29 | `--yes` given, with `--shown` of 12.1, each of `01`, `1,,2`, ` 1`, `+1`, `1,` and `1 2`, one run each | each a usage error: `cannot run: ...` on standard error, nothing on standard output, exit 2, both files byte-identical. `--yes 10` on the one-entry listing of 12.1 is not a usage error: `cannot run: 10 is not an offered entry`, exit 2 |
| 12.30 | a claims list of two lines, `refused<TAB>Led forty engineers.` and `refused<TAB>led forty engineers.`; run the section 2 listing, then `--shown` with `--yes 1`, then `--withdraw 1` | each `cannot run: entries #1 and #2 are the same sentence`; exit 2; nothing written |
| 12.31 | a claims list of one line, `bogus<TAB>Led forty engineers.`; the section 2 listing | `cannot run: unknown status in entry #1`; exit 2; nothing written |
| 12.32 | `--withdraw` with each of `x`, `0`, `01`, `1,2`, one run each | each a usage error; exit 2; nothing written |
| 12.33 | `--withdraw 1` with each of `--proposals FILE`, `--shown H`, `--yes 1`, `--no 1`, one run each | each a usage error; exit 2; nothing written |
| 12.34 | the section 2 file placed outside the record folder; and a link inside the record folder that points to it | each `cannot run: the proposals file is not inside the record folder`; exit 2; nothing written |
| 12.35 | after 12.17, delete entry 1's two lines from the claims list, list the section 2 file, then `--shown` with that listing's H and `--yes 1`, then `claims --require-approval-record` | the entry is offered as `offered #1`; `approved, offered #1, now entry #1 in your claims list`; one `approved` row appended after the `withdrawn` one; `claims` exits 0 |
| 12.36 | the section 2 file, where the record folder's `sources/` is a link to a folder outside the record folder that holds `resume-2019.txt` with the quote | `not offered, proposal entry #1: source is not a file under sources/`, then `shown:` with the hash of the first line (the proposals hash and `none`, as section 4 gives them); exit 0; the outside file is not opened |
| 12.37 | a source `sources/resume-2019.txt` of three lines: `Team of five at Example Corp.`, `Led forty engineers at Example Corp.`, `Shipped the Example importer in 2021.`; the section 2 file | listing E below: lines 1, 2 and 3 shown; exit 0; nothing written |
| 12.38 | 12.37's source with line 1 changed to `Team of fifty at Example Corp.`; `--shown` of listing E with `--yes 1` | `cannot run: the --shown value does not match this listing: it was copied wrong, or the proposals, your claims list or a source changed; list them again and copy the value on the shown: line`; exit 2; nothing written; the entry's key is unchanged (`465d4a9f…f10`). Listed again, the file shows `shown: c4b44768096d13944ac521cde75625c29897b7691e541f6d4bbeb092bcf290c7` |
| 12.39 | the sentence `Led forty engineers.` with the quote `forty engineers`, and the source of 12.1 | `not offered, proposal entry #1: quote fewer than three words`, then `shown:` with the hash of the first line alone, as 12.28; exit 0; nothing written |
| 12.40 | a source `sources/resume-2019.txt` of nine non-blank lines: `Example Corp, 2018 to 2019.`, `Led forty engineers at Example Corp.`, `Shipped the Example importer in 2021.`, `Wrote the Example style guide.`, `Reviewed two hiring panels.`, `Ran the Example hiring panel.`, `Mentored two interns.`, `Led forty engineers at Example Two.`, `Left in 2022.`, so the quote is on lines 2 and 8; the section 2 file | listing G below: lines 1, 2, 3, 7, 8 and 9 shown, each once; exit 0 |
| 12.41 | a source `sources/resume-2019.txt` of six lines: `Example Corp, 2018 to 2019.`, a blank line, `Led forty`, `engineers at Example Corp.`, a blank line, `Shipped the Example importer in 2021.`, so the quote is wrapped over lines 3 and 4; the section 2 file | listing H below: lines 1, 3, 4 and 6 shown, the blank lines 2 and 5 skipped; exit 0 |
| 12.42 | a source `sources/resume-2019.txt` of three lines: `Helped with the Example importer.`, `Team of five at Example Corp.`, `Led forty engineers at Example Corp.`; the section 2 file | listing I below: lines 2 and 3 shown; line 1 is two non-blank lines above the quote's line and is not shown (the limit in section 11); exit 0 |
| 12.43 | a claims list of two lines, `refused<TAB>Increased revenue tenfold.` and `refused<TAB>Wrote the Example style guide.`, each ending in a line feed; the section 2 file with the source of 12.1, listed (listing F below, `shown: 051dbf8b…2312e8`), then `--shown` of that listing with `--yes 1` | `approved, offered #1, now entry #3 in your claims list`; exit 0 |
| 12.44 | a source of the lines `Alex Rivera` and `Title: Warehouse Lead`; an entry whose sentence and quote are `Warehouse Lead` | offered |
| 12.45 | the same entry; the source's second line is `Warehouse Lead`, with no label | not offered, `fewer than three words` |
| 12.46 | the source of 12.44; an entry whose sentence and quote are `Warehouse` | not offered, `fewer than three words` |
| 12.47 | the entry of 12.44; the source's second line is `**Title:** Warehouse Lead` | offered |

**Listing A (12.1).** Exact output, every line:

```text
offered #1
    sentence: Led forty engineers.
    source: sources/resume-2019.txt
    quote: Led forty engineers
    line 1: Led forty engineers at Example Corp.
shown: 915cf12291d12456d2d264b34f5937c2ee5dc661d48839179ecec3277c0269f9
```

**Listing B (12.6).** Exact output, every line. The proposals file is the section 2 file with the quote changed, so its hash is its own; no entry is offered, so the hashed text is the first line alone:

```text
not offered, proposal entry #1: quote not found
For a line not offered, fix its entry in your proposals file and list again; docs/guides/approve.md says what each reason means.
shown: c94df387f478bd729cf7e6057f02fff81cf7001be623620b1e8ff913d5779cb1
```

**Listing C (12.21).** Exact output, every line:

```text
offered #1
    sentence: Led forty engineers.
    source: sources/resume-2019.txt
    quote: Led forty engineers
    line 1: Led forty engineers at Example Corp.
offered #2
    sentence: Led forty engineers at Example Corp.
    source: sources/resume-2019.txt
    quote: Led forty engineers at Example Corp
    line 1: Led forty engineers at Example Corp.
not offered, proposal entry #2: quote not found
For a line not offered, fix its entry in your proposals file and list again; docs/guides/approve.md says what each reason means.
shown: cfab6dd7c027a0e757d27b6413394a57cd7a130cc4d20f829ba0d674c66c7b07
```

**Listing D (12.22).** Exact output, every line. The `\u200b` is the six characters of the escape, not the character:

```text
offered #1
    sentence: Led\u200b forty engineers.
    source: sources/resume-2019.txt
    quote: Led forty engineers
    line 1: Led forty engineers at Example Corp.
shown: db6d7c88f87727a08a7ba404932aaf1b930b4d15dcb592eb2d3adc98b458c6ff
```

**Listing E (12.37).** Exact output, every line:

```text
offered #1
    sentence: Led forty engineers.
    source: sources/resume-2019.txt
    quote: Led forty engineers
    line 1: Team of five at Example Corp.
    line 2: Led forty engineers at Example Corp.
    line 3: Shipped the Example importer in 2021.
shown: a47ef9a6c3d8887fbd678dbed2e36be76a6965bee24c674eac88d10d4d238dec
```

**Listing F (12.43).** Exact output, every line, with the claims list of 12.43 (two entries) in place:

```text
offered #1
    sentence: Led forty engineers.
    source: sources/resume-2019.txt
    quote: Led forty engineers
    line 1: Led forty engineers at Example Corp.
shown: 051dbf8b59657147f22446ea645a459cbd3078c95ea5c2f1b4ad1cfccb2312e8
```

**Listing G (12.40).** Exact output, every line:

```text
offered #1
    sentence: Led forty engineers.
    source: sources/resume-2019.txt
    quote: Led forty engineers
    line 1: Example Corp, 2018 to 2019.
    line 2: Led forty engineers at Example Corp.
    line 3: Shipped the Example importer in 2021.
    line 7: Mentored two interns.
    line 8: Led forty engineers at Example Two.
    line 9: Left in 2022.
shown: 5794882acb12716f16c1485589f20601f23a7003f77cf3c3d3c231ba9e1ffd5f
```

**Listing H (12.41).** Exact output, every line:

```text
offered #1
    sentence: Led forty engineers.
    source: sources/resume-2019.txt
    quote: Led forty engineers
    line 1: Example Corp, 2018 to 2019.
    line 3: Led forty
    line 4: engineers at Example Corp.
    line 6: Shipped the Example importer in 2021.
shown: a7e0cca49777b9ef22feb8fc413eb6503fd2688accb56ff2b3c9d650dafa94a8
```

**Listing I (12.42).** Exact output, every line:

```text
offered #1
    sentence: Led forty engineers.
    source: sources/resume-2019.txt
    quote: Led forty engineers
    line 2: Team of five at Example Corp.
    line 3: Led forty engineers at Example Corp.
shown: 7e51071b4d304fde5b86489b78808aa99fdd0b108d2a78a9292b91772f8b8796
```

The shown value of 12.8 is `a08cef4d6df1eb1e0c06e739d446cffc636038ba964b85415cdc548d015c9d04`, and the listing has the one not-offered line of 12.8 and no entry block.

## 13. Open questions

For the owner and the product owner to settle before signature:

1. The working names `approve`, `proposals.txt`, `approvals.tsv` and `--shown`.

## 14. Help

The help summary is the text below, byte for byte, ending in one line feed.

```text
usage: track-record approve --proposals FILE [--shown H [--yes LIST] [--no LIST]]
       track-record approve --withdraw N

Show proposed claims with the old text they quote, and record your yes or no.

  --proposals FILE  the proposals to list or decide
  --shown H         the hash the listing ended with
  --yes LIST        entry numbers you approve, separated by commas
  --no LIST         entry numbers you refuse, separated by commas
  --withdraw N      withdraw approved entry N of your claims list
  -h, --help        show this summary and exit

exit: 0 listed or recorded, 2 cannot run
```

## Revision 2 (signed 2026-12-22)

Written on 2026-12-19 from the shipped code (`approve.py`, `claims.py`, `storage.py`), not from a new decision. This section edits nothing above; the signed text keeps the names `claims-list.txt` and `approvals.tsv`. Where this section and sections 1 to 8 disagree, this section governs.

**R2.1 The two layouts.** `approve` works on one of two layouts of the record folder. In a record folder with `layout.txt`, or one that holds `record/claims.csv` (storage.md sections 2 and 7), the claims list is `record/claims.csv` and the approval record is `record/approvals.csv`. In an earlier folder without either, they are `claims-list.txt` and `approvals.tsv` at its top, as sections 1, 7 and 8 say. Every rule above that names `claims-list.txt` or `approvals.tsv` holds for the earlier layout; for the new layout read `record/claims.csv` and `record/approvals.csv` in their place.

**R2.2 What a run writes in the new layout.** Both files are CSV, appended in the same order and with the same rollback as section 7. An approved entry is one row, not the two lines `approved` and `quote`: its `status`, `sentence`, `source` and `quote` cells are filled and `note` and `facts` are blank. A refused entry is one row with `status` and `sentence`, and with `id` as R2.3 says; `source`, `quote`, `note` and `facts` are blank. A decision row of `approvals.csv` has the columns `date`, `decision`, `key` and `shown`, with the same values as section 8, and a `--withdraw` row has `none` in `shown`. A file that is missing is created with a byte order mark and its header row first. An empty file is not a missing one: for an empty `claims.csv` the run exits 2 and writes nothing, with `cannot run: claims.csv cannot be read: empty file`; an empty `approvals.csv` is accepted, and the first row written to it comes after a byte order mark and its header row; a file that is there keeps its header, each new row is written in that header's column order, and a column the header lacks is left out only when the value to write is blank. If a value has no column the run is refused with `cannot run: cannot write the record; nothing was changed` and nothing is written. The two files are read back as `claims.md` revision 6 says.

**R2.3 Claim ids.** In `record/claims.csv` each row `approve` adds gets an `id` cell `c<N>`: `N` is one more than the largest `c` followed by digits already in the `id` column (1 when the file is missing or holds none), and the rows added in one run take the next numbers in order, approved and refused alike. Gaps are left as they are, and no existing row changes. When the file's header has no `id` column, no id is written. An id is not the entry number. `--withdraw N` and the output use the entry number of `claims.md` revision 6, which does not count blank, `#` or quote rows, so it is not the line number in the file. `approve` prints that number when it adds an entry (`now entry #N in your claims list`), `claims` prints it in the report lines that name an entry, and `change-page` writes a page that lists your entries with their numbers and sentences. Example, `tests/test_approve.py` lines 818 to 826: a file whose largest id is `c8` gains `c9` and `c10`.

## Revision 5 (signed 2026-12-22)

Nothing above is edited. Where this section and the sections above disagree, this section governs.

**R5.1 A repeated column in the approval record.** Before `--yes`, `--no` or `--withdraw` writes to `record/approvals.csv`, its header is checked. If it names `date`, `decision`, `key` or `shown` more than once, the run exits `2` with `cannot run: approvals.csv has the <column> column more than once` (claims.md R9.1) and writes nothing to either file. A listing without `--yes` or `--no` does not read the approval record and is unchanged.

## Revision 6 (signed 2026-12-23)

**R6.1 Warnings.** After the last `line` line of an offered entry's block, one `warning:` line is printed for each word the rules of R6.2 find. A warning changes nothing else: not what is offered, its number, the `shown:` value, what a decision writes or the exit status. The fixed words that section 10 names as printed include the warning words of R6.2.

**R6.2** The four output lines, one for each word found, ordered by kind as below and then by list order:

    warning: dropped qualifier: <word>
    warning: shifted subject: <word>
    warning: absolute word not in your source: <word>
    warning: reason not in your source: <word>

List order is the order of the table rows, and then of the words in a row.

Each is indented four spaces. `<word>` is always a listed word or phrase from the tables below (`co-` for a word that starts so), never other text from a file. One listed word is printed once for an entry. An entry with nothing found gets no line.

**What is compared.** The proposed sentence against the **source sentence**, for each place the quote is found. It is taken only from the lines the listing shows for that place, so `shown:` already covers every byte a warning depends on. A line joins the line above it only when it starts with a lower-case letter; every other line break splits. The lower-case test is made on the line as written, after leading spaces and format characters, so a line that starts with a list marker does not join. The text also splits after `.`, `!`, `?` or `;` followed by a space, and at a blank line, even before a line that starts with a lower-case letter. The source sentence is every piece that holds part of the match. Both sides are folded as `claims.prepare` does. So a hyphen that ends a line inside a word joins it to the next word, even across a blank line, and nothing splits there. A quote is found in the source as `claims.md` section 3.5 finds it, with its word and number boundaries. The source is read as plain text: the text the quote check reads, with no markup removed.

**Terms.**

- A *word* is a run of letters, digits, apostrophes and hyphens that holds at least one letter or digit. A phrase is matched as whole words in order. Punctuation between the words does not count. A single quote mark, straight or curly, counts as an apostrophe, so one that touches a word is part of that word. `draft*` stands for any word that starts with `draft`.
- A *past word* is a word of four letters or more that ends in `ed`, or one of: beat, began, bought, brought, built, chose, cut, did, drew, drove, found, gave, got, grew, held, hit, kept, led, made, met, put, ran, rebuilt, rewrote, sent, set, shut, sold, spoke, taught, took, won, wrote.
- A *number* is a word that starts with a digit, or one of: two, three, four, five, six, seven, eight, nine, ten, eleven, twelve, fifteen, twenty, thirty, forty, fifty, sixty, seventy, eighty, ninety, hundred, thousand, million, dozen, half.
- *Kept by*: when one of these words is on the other side, the row gives no warning. For a dropped qualifier or a shifted subject the other side is the proposed sentence; for an added word it is any source sentence of the entry. A row's own listed words always keep it too. A word that keeps a row keeps it for every listed word of that row. Row S2 is the exception: each of `desk`, `office`, `store`, `shop`, `branch` and `company`, with or without `'s`, keeps only the warning about that same noun, apart from the shared list under the shifted subject table ("Both rows are kept by"). The other nouns of row S2 (`team`, `crew`, `group`, `department`, `staff`, `committee`, `unit`, `squad`, `division`) are in that shared list, so any one of them in the proposed sentence keeps every warning of rows S1 and S2.

**Dropped qualifier.** A listed word is in the source sentence, its condition holds, and nothing in the proposed sentence keeps it.

| Row | Listed words | Counts only when | Also kept by |
|---|---|---|---|
| Q1 share | helped, helps, helping, help, assisted, assists, assisting, assist, contributed to, contributes to, contributing to | it leads its part and is not serving people (both below) | contribut*, supported, supporting, in support of, participat*, collaborat*, took part, part of, member of, worked with, working with, alongside, jointly, with the team, with a team, with my team, on the team, on a team, any word starting `co-` |
| Q2 rough number | about, around, approximately, roughly, nearly, almost, close to, just under | the next word (or the one after it, when the next is `a`) is a number, and that number is in the proposed sentence; after nearly and almost, the next word may also be all, every or always | some, approx, estimated, or so |
| Q3 upper limit | up to, as many as | the next word is a number, and that number is in the proposed sentence | maximum, at most, no more than |
| Q4 portion | some of, most of, many of, much of, half of, several of, parts of, part of | the two words after it stand in the proposed sentence, together and in order; part of and parts of also need a past word directly before them | some, most, mostly, many, much, half, several, few, part, parts, partly, partially, portion, portions, section, sections, majority |
| Q5 partly | partly, partially | the next word is in the proposed sentence | the words that keep Q4 |
| Q6 draft | draft of, first draft, rough draft | always | draft*, first version, initial, outline* |
| Q7 trial | pilot program, pilot programme, pilot project, pilot test, pilot of, prototype of | always | pilot*, prototyp*, trial*, test*, mock-up |
| Q8 not done | attempted to, tried to, planned to | always | attempt*, try, trying, tried, planned, plan, plans, sought, aimed, effort, efforts |
| Q9 stand-in | acting, interim, temporary | the next word, or the one after it, is one of manager, supervisor, director, lead, leader, head, chief, coordinator, principal, chair, editor, treasurer, secretary, president, officer, and that title word is in the proposed sentence | temporarily, covered, covering, filled in, filling in, stood in, standing in |
| Q10 usual | usually, often, typically | it is the first word of the source sentence or directly after `I` or `we`, or the next word is in the proposed sentence | regularly, frequent*, normally, generally, mostly, most, sometimes, occasional* |
| Q11 now and then | sometimes, occasionally | as Q10 | occasional, at times, from time to time, now and then, periodically, as needed, when needed |
| Q12 shared | any word starting `co-` | the rest of that word, after `co-`, is a word of the proposed sentence | jointly, joint, together, alongside, shared, helped |

For Q1 only, the source sentence is first cut into *parts*: a cut falls before `and`, or after a comma, when the next word after it (past an `and` that follows the comma) is a past word. Only a part that holds some of the match is read. The whole listed word or phrase stands in that part. A Q1 word *leads* its part when no word stands before it in the part, or when what stands directly before it, spaces aside, is a character other than a letter or digit, or is one of the words I, we, and, also, then, included, including. It is *serving people*, and does not count, when the next word (past `the`, `our` or a number) is one of customers, clients, patients, guests, visitors, students, pupils, callers, shoppers, residents, tenants, members, patrons, passengers, diners, donors, users, people, children, families, seniors. Any run of `the`, `our` and numbers is passed over. The words after a listed word are read from the whole source sentence, not only its part. `help` also does not count before desk, center, centre, line or page, and `helped` and `assisted` do not count before `by`.

When the next word after `nearly` or `almost` is `all`, `every` or `always`, that word must be in the proposed sentence. With fewer than two words after a Q4 phrase, there is no warning.

**Shifted subject.** The source sentence says a group did it and nothing in the proposed sentence names a group.

| Row | Listed words | Counts only when |
|---|---|---|
| S1 | we | it is the first word of the source sentence, or that sentence starts with an opener and no `I` stands before the `we`; and in both cases no `I`, `I'd` or `I've` stands after it |
| S2 | team, crew, group, department, staff, committee, unit, squad, division, desk, office, store, shop, branch, company | it ends a group phrase in one of the two places below, and the past word that follows is also in the proposed sentence |

An *opener* is one of: after, as, at, before, during, each, every, in, last, later, on, that, then, when, while.

A *group phrase* is `the`, `our`, `my`, `a` or `an`, then at most three other words, then a listed noun, then, if present, `of` and one or two words ("of six"). A phrase starts the source sentence when its first word is the sentence's first word. The two places are:

- *As the subject.* The phrase starts the source sentence; or that sentence starts with an opener, no `I` stands before the phrase, and the word directly before the phrase is not after, as, at, before, by, during, for, from, in, of, on, to or with. The past word comes directly after the phrase.
- *As a membership.* The phrase comes directly after member of, part of, one of, worked in, worked on, worked with, served on, sat on, was on, was in, joined or belonged to. After it come `that`, `who` or `which` and then, directly, the past word.

Both rows are kept by: we, us, our, team*, crew*, group*, department*, staff, committee*, unit, squad, division, colleague*, coworker*, together, jointly, alongside, member, part of, any word starting `co-`, helped, helping, assisted, assisting, contributed, supported, collaborat*. A desk, office, store, shop, branch or company is also kept by its own word, with or without `'s`, but not by another of these six.

**Absolute word.** A listed word is in the proposed sentence, its condition holds, and no source sentence keeps it.

| Row | Listed words | Does not count when | Also kept by |
|---|---|---|---|
| A1 no exception | all, every, everyone, everything, entire, entirely, completely, always, without exception | `every` comes before a number, `other`, or a time word (below); `all` comes before a number that is in a source sentence, or before ages, kinds, sorts, types or levels | everybody, each, any, whole, complete, full, fully, both, total, never, no, none |
| A2 steady | consistently | - | consistent, regularly, routinely, steadily, reliably, daily, weekly, monthly, and the words of A1 with what keeps them |
| A3 no failure | never, zero, error-free, flawless, flawlessly, perfect, perfectly, guaranteed | - | no, none, not, without, 0, always, every, all, guarantee* |
| A4 nobody else | the only, sole, solely, single-handed, single-handedly, personally, independently | - | only, alone, myself, on my own, own, one, independent, unsupervised, individually |

A time word is one of: day, night, morning, afternoon, evening, weekday, weekend, week, month, quarter, season, spring, summer, fall, autumn, winter, year, hour, minute, Monday, Tuesday, Wednesday, Thursday, Friday, Saturday, Sunday.

**Reason.** A listed phrase is in the proposed sentence and no source sentence keeps it. Every row is kept by a source sentence that holds any of these words, whether or not it gives a reason or a result there: because, since, so, due to, in order to, thereby, thus, after, which, resulted in, resulting in, led to, leading to, or any listed phrase of R1 to R8.

| Row | Listed phrases | Also kept by |
|---|---|---|
| R1 cause | because, due to, owing to, driven by, prompted by, as a result of; and `since` when it comes directly after a comma and not before a number or `then` | caused, prompted |
| R2 answer | in response to | respon*, reply, replies, replied, answer* |
| R3 link | so that, in order to, thereby, thus, resulting in, leading to, which led to | - |
| R4 letting | enabling, allowing, ensuring, to enable, to ensure | enabl*, allow*, ensur*, let, lets, made sure, make sure, making sure |
| R5 less | to reduce, to cut, to lower, to shorten, to minimize, to minimise, to save | reduc*, cut*, lower*, short*, minimi*, sav*, decreas*, drop*, trim*, fewer, less |
| R6 more | to increase, to boost | increas*, boost*, grow*, grew, rais*, rise, rose, more, higher |
| R7 better | to improve, to streamline, to speed | improv*, streamlin*, speed*, better, faster, quick*, simpl*, easier, short*, reduc* |
| R8 avoid | to avoid, to prevent | avoid*, prevent*, stop*, reduc* |

A dropped qualifier or shifted subject warns when any place of the quote has it. An added word, and the words that keep it, are looked for in every place: it warns only when no place has it.

**R6.3** Duty 1 of section 2.1 is partly checked: the listing warns for the words of R6.2. A date range, a qualifier in other words and a merged sentence are not checked.

**R6.4** The sentence goes further than the quote: not closed by a check. A warning names a listed qualifier, subject word, absolute word or reason. It does not compare verbs, numbers or dates. A faithful line can still be warned, because the rules read words and not meaning ('Wrote about 40 shops', where the shops are the topic). A listed word outside the conditions of R6.2 is not warned. No warning does not mean the sentence is faithful.

**R6.5** A qualifier outside the source sentence is not warned about, and one on a line not shown is neither shown nor warned about. A wrapped line that starts with a capital ends the source sentence at the line break, so a qualifier on the line above it is not warned. Neither is a qualifier that governs only another part of the source sentence by the cut of R6.2. The person sees the lines shown and decides.

**R6.6** Rows 12.48 to 12.82 below are known answers of this revision. In them a warning is named without its `warning:` prefix, `/` separates lines of the source file, and a quote that is not given is the source sentence asked about, without its final stop.

| Row and test | Input | Expected | Fault it catches |
|---|---|---|---|
| 12.48 `helped_dropped` | source `Helped migrate the example billing database.`, quote `migrate the example billing database`, sentence `Migrated the example billing database.` | `dropped qualifier: helped` | no comparison, or quote only |
| 12.49 `we_dropped` | source `We cut the example ticket backlog in half.`, quote `cut the example ticket backlog in half`, sentence `Cut the example ticket backlog in half.` | `shifted subject: we` | subject not read |
| 12.50 `all_added` | source and quote `Updated the example runbooks`, sentence `Updated all the example runbooks.` | `absolute word not in your source: all` | additions not read |
| 12.51 `reason_added` | source and quote `Updated the example runbooks`, sentence `Updated the example runbooks to reduce outages.` | `reason not in your source: to reduce` | additions not read |
| 12.52 `faithful_copy` | source and sentence `Helped migrate the example billing database.` | no warning | a list that fires on copied words |
| 12.53 `same_group` | source `Ran about 40 example tests.`, sentence `Ran roughly 40 example tests.` | no warning | exact words demanded |
| 12.54 `other_sentence` | source line `I helped the intake team. Moved the example archive.`, quote and sentence from its second sentence | no warning | whole line compared |
| 12.55 `wrapped` | source lines `I helped` / `move the example archive.`, quote `move the example archive`, sentence `Moved the example archive.` | `dropped qualifier: helped` | line-by-line comparison |
| 12.56 `two_places` | source lines `I helped move the example archive.` / `Later I did move the example archive.`, quote `move the example archive`, sentence `Moved the example archive.` | `dropped qualifier: helped` | only first place read |
| 12.57 `split_claim` | source `I helped write the example guide and moved the example archive.`, sentence `Moved the example archive.`, quote `moved the example archive` | no warning | a qualifier carried over to another piece of work |
| 12.58 `wrapped_capital` | source lines `I helped move the` / `Example archive to the new server.`, quote `Example archive to the new server`, sentence `Moved the Example archive to the new server.` | no warning (missed) | the limit changing unnoticed |
| 12.59 `about_topic` | source `Wrote documentation about the example API.`, sentence `Documented the example API.` | no warning | "about" read without a number |
| 12.60 `help_desk` | source `Ran the example help desk.`, sentence `Ran the example service desk.` | no warning | the noun read as a hedge |
| 12.61 `team_object` | source `Trained the team on the example tool.`, sentence `Trained staff on the example tool.` | no warning | the object read as the subject |
| 12.62 `unchanged` | every section 12 row from 12.1 to 12.47 | same `shown:`, exit status and writes | warnings entering the hash or the decision |
| 12.63 `escape` | source lines `Moved the example archive.` / `warning: example text`, sentence `Moved the example archive.` | the second line appears only after its `line 2:` prefix; no warning | a forged warning |
| 12.64 `no_network` | the listing of `helped_dropped` with sockets blocked | same output | a call out |
| 12.65 `number_dropped` | source `Answered about 25 example calls a day.`, sentence `Answered 25 example calls a day.` | `dropped qualifier: about` | rough numbers not read |
| 12.66 `number_left_out` | source `Answered about 25 example calls a day.`, sentence `Answered example calls daily.` | no warning | a hedge asked for with no number to hedge |
| 12.67 `most_of` | source `Wrote most of the example reports.`, sentence `Wrote the example reports.` | `dropped qualifier: most of` | portions not read |
| 12.68 `part_of_member` | source `Part of the example committee that chose the new phones.`, sentence `Sat on the example committee that chose the new phones.` | no warning | membership read as a portion |
| 12.69 `started_as` | source `Started as a clerk and was promoted to example shift lead.`, sentence `Promoted from clerk to example shift lead.` | no warning | a dropped list word put back |
| 12.70 `drafting` | source `Started a draft of the example handbook.`, sentence `Began drafting the example handbook.` | no warning | other forms of a word not read |
| 12.71 `department` | source `The example marketing department launched a loyalty card.`, sentence `Launched a loyalty card.` | `shifted subject: department` | only "team" read |
| 12.72 `crew_that` | source `Worked in an example crew that shipped 1,200 orders.`, sentence `Shipped 1,200 orders.` | `shifted subject: crew` | membership not read |
| 12.73 `never_every` | source `Never missed an example shift.`, sentence `Attended every example shift.` | no warning | exact words demanded |
| 12.74 `every_night` | source `Backed up the example files nightly.`, sentence `Backed up the example files every night.` | no warning | a schedule read as an absolute |
| 12.75 `error_free` | source `Proofread the example flyers.`, sentence `Proofread the example flyers, error-free.` | `absolute word not in your source: error-free` | hyphenated words not read |
| 12.76 `since_comma` | source `Switched the example office to a new tool.`, sentence `Switched the example office to a new tool, since the old one failed.` | `reason not in your source: since` | the comma not read |
| 12.77 `same_result` | source `Reduced example wait times with the shift lead.`, sentence `Worked with the shift lead to cut example wait times.` | no warning | the source's own result read as a new reason |
| 12.78 `reason_reworded` | source `Rewrote the example policy because customers were confused.`, sentence `Rewrote the example policy, since customers were confused.` | no warning | exact words demanded |
| 12.79 `under_senior` | source `Trained example staff under a senior agent.`, sentence `Trained example staff.` | no warning (missed) | the limit changing unnoticed |
| 12.80 `whole_quote` | source `Helped write the example guide and moved the example archive.`, sentence `Moved the example archive.` | `dropped qualifier: helped` (false) | the limit changing unnoticed |
| 12.81 `co_ordinated` | source `Co-ordinated the example fair.`, sentence `Organized the example fair.` | no warning | a spelling read as shared work |
| 12.82 `we_then_i` | source `We ran an example shop where I kept the books.`, sentence `Kept the books of an example shop.` | no warning | the group's work confused with the person's own |

## Revision 7 (signed 2026-12-23)

Nothing above is edited. Where this section and the sections above disagree, this section governs.

**R7.1 A withdrawn sentence without the flag.** This replaces the sentence of section 6 that begins "Without `--require-approval-record`, `claims` still passes" and ends "reads `approvals.tsv`." Without `--require-approval-record`, `claims FILE...` still passes a withdrawn sentence whose line is on the claims list, but some other commands read the approval record with no flag and do not count a withdrawn approval.

**R7.2 What "by default" covers.** In section 1, "by default `claims` checks only that an approved sentence is still on the list" is about `claims FILE...`, not `claims --placement` (claims-placement.md).

## Revision 8 (signed 2026-12-23)

Nothing above is edited.

### 3.1 The proposals file and an earlier `claims-list.txt`

A new line kind, `statement`, under its entry. Fields are separated by a tab:

```text
proposed<TAB>Ran the Example importer from plan to launch in 2021.<TAB>sources/importer-history.txt
quote<TAB>2021-03-04 Alex Rivera: Ship the Example importer
statement<TAB>your own words: I ran the Example importer from plan to launch<TAB>sources/answers/2026-12-22-example.md
proposed<TAB>Python, SQL
statement<TAB>your own words: Python, SQL<TAB>sources/answers/2026-12-22-example.md
```

- A statement line has three fields: `statement`, the labelled statement, and the statement file. The labelled statement is `your own words: ` or `confirmed wording: `, in exactly those letters, then the words. Where this spec says "the statement", the label is not part of it.
- A statement line belongs to the nearest entry above it, takes no entry number, and may come before or after the quote line. An entry has at most one.
- A statement-only entry has no source field and no quote line. An entry with a source still needs its quote.
- `your own words` is only for words the person wrote or said. Words that an AI app or another person drafted are `confirmed wording`, however closely the person read them. **Not checked:** the tool cannot tell who wrote the words.
- New refusals of the list reader, exit `2`: `a statement line comes before the first entry`; `entry #<N> has two statement lines`; `entry #<N> has an empty statement` (no letter or digit once the label is off and the rest is prepared); `entry #<N> has a statement but no statement file`. In a claims list, also `entry #<N> has a statement with no label`. In a proposals file, also `entry #<N> has a statement line with a fourth field`, asked straight after the check of the quote line's third field.

### 3.2 What `approve` lists

For the file above, with the files F and G of section 6, in a layout 2 folder with no claims list, the listing is exactly:

```text
offered #1
    sentence: Ran the Example importer from plan to launch in 2021.
    source: sources/importer-history.txt
    quote: 2021-03-04 Alex Rivera: Ship the Example importer
    line 1: 4f2a91c 2021-03-04 Alex Rivera: Ship the Example importer
    your own words, beside the document: I ran the Example importer from plan to launch
    statement file: sources/answers/2026-12-22-example.md
    statement line 1: My own account, given 2026-12-22.
    statement line 3: I ran the Example importer from plan to launch.
    statement line 5: Python, SQL
    in neither: in
offered #2
    sentence: Python, SQL
    your own words, no document: Python, SQL
    statement file: sources/answers/2026-12-22-example.md
    statement line 3: I ran the Example importer from plan to launch.
    statement line 5: Python, SQL
    statement line 7: Warehouse Lead, Example Tool Library | 2022-04 - Present
    nothing else backs this line: the statement is the sentence itself
Are these your own words, or wording you confirmed? If the label on a statement is wrong, change it in your proposals file and list again; this command cannot tell who wrote the words.
shown: 856ff58bddb9573b03dc92b1630477cde551ec3e873115f61bcdaa837949c8cd
```

- The first statement line of a block is `    <label>, beside the document: <statement>` when the entry has a quote, and `    <label>, no document: <statement>` when it has none. `<label>` is `your own words` or `confirmed wording`.
- `statement line <n>` lines follow the rule of the `line <n>` lines: the run, and the nearest non-blank line on each side.
- Then up to three lines, in this order, each only when it applies:
  - `    figures on your word alone: <figures>`, the figures of the sentence that the quote does not hold, or all of them when there is no quote;
  - `    in neither: <words>`, the words of the sentence that are part of no figure and are a word of neither the quote nor the statement. It is information, never a refusal. A word is a word of claims.md section 6. No list of small words is kept, so `in` is printed above;
  - `    nothing else backs this line: the statement is the sentence itself`, when the prepared statement equals the prepared sentence and the entry has no quote.
- The statement, its file and its `statement line` lines are escaped as the other fields and lines are.
- Figures and words are printed as prepared (so in lower case), each once, in sentence order, separated by a comma and a space.
- The line that starts `Are these your own words` is printed once, when at least one offered entry has a statement. It comes after any `not offered` lines and their advice line, directly before `shown:`.
- An entry with no statement prints as in 0.43.0, byte for byte, with no `in neither:` line (ruling 13) and the same key. A listing keeps its `shown:` value when no entry has a statement and none quotes a file under `sources/answers/`. An entry that quotes such a file was offered by 0.43.0 and is not offered, so that listing changes.

**What a figure is.** It is read from the prepared text, from left to right, the first of these that fits at a place. Each one ends where its last word or number ends, never part of the way into a longer one:

1. a date with a four-digit year, printed whole: `2022-04`, `2022-04-01`, `04/2022`, `03/04/2022`, or a month name or its short form with a year and an optional day (`march 2021`, `3 march 2021`). A month in digits is 1 to 12 and a day is 1 to 31, both two digits long in the `2022-04` forms. Anything else is not a date: `2019-20` is `2019` and `20`, and `2022-13` is `2022` and `13`;
2. a percentage, printed whole: a number or number words, then `%`, `percent` or `per cent` (`40 percent`);
3. a number: a digit that starts a word, or a currency sign, with the letters, digits and inner `.` or `,` that run on from it, and a following `hundred`, `thousand`, `million`, `billion`, `trillion` or `dozen` (`$1,318.50`, `40k`, `3rd`, `3 million`);
4. the number words of storage.md section 2, singular or plural, those joined by a space or a hyphen read as one (`forty-two`).

A digit inside or at the end of a word that starts with a letter is not a figure, so `S3` and `Q4` are names and can appear only on the `in neither:` line. In `COVID-19`, the `19` starts a word and is a figure.

**When a quote or a statement holds a figure.** When the same figure is read from it by the same rule, or when the figure is a four-digit year and a date there has that year. Nothing is converted: `12` and `twelve` differ, and so do `40%` and `40 percent`, `2022-04` and `April 2022`, and `318` and `1,318`.

**What is not offered.** For an entry with a statement the checks run in the order of this table. The first that fails gives the reason after `not offered, proposal entry #<M>: `.

| # | Reason | When |
|---|---|---|
| 1 | `source is under sources/answers/; put it on a statement line` | the `source` of a quote resolves to a file under `sources/answers/`. Asked with condition 1, before the file is opened, and also of an entry with no statement |
| 2 | the reasons of conditions 1, 2 and 5 | as section 3 gives them, only for an entry with a quote |
| 3 | `already in the claims list` | condition 3 |
| 4 | `your record folder cannot hold a statement yet; run track-record upgrade` | `layout.txt` says a layout lower than 2, or an existing `claims.csv` lacks either column. A folder with no `layout.txt` and a `claims-list.txt` can hold one |
| 5 | `the statement has no label; start it with "your own words: " or "confirmed wording: "` | the second field starts with neither |
| 6 | `statement file is not a file under sources/answers/` | the containment test of condition 1, with that folder |
| 7 | `statement not found`, `statement file unreadable (<r>)` | as for a quote |
| 8 | `fewer than three words`, then `statement fewer than three words` | unless the prepared statement is exactly the prepared sentence and is a **whole line** of the statement file. The first is also not given for a title line, as section 3 says |
| 9 | `a figure in the sentence is in neither the quote nor the statement` | as above |

**A whole line.** A line of the file counts when, once these are taken off in this order, what is left, prepared, is the prepared sentence: its surrounding space; one list marker (a line marker of claims.md section 4: `-`, `*`, `+` or `•`, one to three digits with `.` or `)`, or one to six `#`, then a space); its paired bold and italic marks; a leading `Title:`. So a skills line written as a bullet, `- Forklift, inventory`, counts.

On a yes, the output line says what the line rests on, after the words `now entry #<C> in your claims list`: `, on your own words, no document`; `, on confirmed wording, no document`; `, with your own words beside the document`; or `, with confirmed wording beside the document`. With no statement, and on a no, the line is as in 0.43.0.

### 3.3 What the record stores

`claims.csv` gains two columns after `facts`: `own-statement`, the labelled statement, and `statement-file`, the path. For the two entries above:

| status | sentence | source | quote | note | id | facts | own-statement | statement-file |
|---|---|---|---|---|---|---|---|---|
| approved | Ran the Example importer from plan to launch in 2021. | sources/importer-history.txt | 2021-03-04 Alex Rivera: Ship the Example importer | | c1 | | your own words: I ran the Example importer from plan to launch | sources/answers/2026-12-22-example.md |
| approved | Python, SQL | | | | c2 | | your own words: Python, SQL | sources/answers/2026-12-22-example.md |

- The label is stored in the `own-statement` cell, in front of the words, so a person who opens the table reads it there. An `own-statement` cell with no label refuses the list (section 3.1).
- A statement is never written to `source` or `quote`. A blank `quote` cell is how a reader sees that no document is quoted.
- The two columns are read only when the header has both. A refused entry leaves both blank.
- The **key** in `approvals.csv` covers the label, the words and the file. With a statement it is the sha256 of five values joined by tabs: prepared sentence, source, quote, labelled statement, statement file. Without one it is 0.43.0's three. The keys above are `c7a10e80593141801fa464c51598a2faf4da890fdfaffcfe0eaab5a2a35a2008` and `5343905c543ac340d851a9f0a322fc6c547832bc0bf3c364812d0532a9bdd3aa`. So changing the label or the words, or moving a statement into the quote column, leaves the entry with no approval record.
- **Withdrawing.** `approve --withdraw N` on an entry with a statement appends two `withdrawn` rows in one write: one with the entry's five-value key, then one with 0.43.0's three-value key (prepared sentence, source, quote, the last two blank when there is no quote). Both have `none` in `shown`, and what the command prints does not change. For entry 2 above the second key is `6b809e3960ede2e2191deabe0227fb9b1050c43e82ad31d8b63a175d40e3ae06`. An entry with no statement gets one row, as in 0.43.0.
- **Which rows count for an entry with a statement** (ruling 14): the rows with its five-value key, and every `withdrawn` row with its three-value key, whichever version wrote it. The last of these that is `approved` or `withdrawn` decides. An `approved` row with the three-value key never counts for it. `claims --require-approval-record`, `finish`, `build` and every other command that reads the record use this rule.
- **Row order decides.** A yes that stands before the `withdrawn` row does not survive it. A yes for the entry's own five-value key that stands after it does.
- **One withdrawal reaches every entry with the same sentence, source and quote**, with another statement, another label or no statement at all, until that entry has a new yes of its own. Such entries never stand in one list together, because two entries with one sentence refuse the list (claims.md:66). They follow one another: a line is withdrawn and deleted, and the same sentence comes back with other evidence. A yes that evidence got before the withdrawal does not count.
- `approvals.csv` keeps its four columns. Its row does not say who gave the yes. The `facts` cell may still name facts of any kind.

### Changed sentences

The place is the file and line at commit 5b95b5a3. No signed sentence is edited in place: each spec keeps its signed text, and the New words of each row are written in the new section of the spec that holds its place (section 5.1), which governs.

| # | Place | New |
|---|---|---|
| A1 | approve.md:11 | "`approve` lists sentences that an AI app has proposed from the person's documents or their statements, shows each one with the old text it quotes, the labelled statement it rests on, or both, and records the person's yes or no." |
| A2 | approve.md:35 | "An entry line has at most three fields. A quote line has at most two: `quote`, then the quote. A statement line has three: `statement`, the labelled statement, then the file that holds it." |
| A3 | approve.md:49 | "the entry has no source, no quote line and no statement line: `entry #<N> has no source`." |
| A4 | approve.md:50 | "the entry has a source and no quote line: `entry #<N> has no quote`." |
| A5 | approve.md:59 | "Every number, title, date and the leading verb of the proposed sentence appear inside the quote or, where the entry has one, the statement." |
| A6 | approve.md:60 | "Sources are documents about the person's own work: earlier résumés, cover letters, profile exports, a code history saved as text, and things others wrote about them (a review, an offer letter). A file under `sources/answers/` is not a source in this sense: what it holds goes on a statement line, labelled as the person's own words or as wording they confirmed." |
| A7 | approve.md:68 | "For each entry, in file order, `approve` checks the five conditions below in this order, and **offers** the entry when all five hold (conditions 4 and 5 do not apply to a title line, below). An entry with a statement is checked, and offered, as revision 8 says, and so is an entry whose source is under `sources/answers/`." |
| A8 | approve.md:76 | "The two three-word conditions, 4 and 5, are a floor only: three words can match by chance. They do not apply to a title line, and condition 4 does not apply when the entry's statement is exactly the sentence and a whole line of its file (revision 8)." |
| A9 | approve.md:84 | "It prints the offered entries first, in file order, then one `not offered` line for each entry not offered, in file order, then, when at least one entry was not offered, the line `For a line not offered, fix its entry in your proposals file and list again; docs/guides/approve.md says what each reason means.`, then, when at least one offered entry has a statement, the line `Are these your own words, or wording you confirmed? If the label on a statement is wrong, change it in your proposals file and list again; this command cannot tell who wrote the words.`, then the last line." |
| A10 | approve.md:103 | "`context` is the lower-case hexadecimal sha256 of the UTF-8 bytes of the lines printed in that entry's block after its `quote:` line, or after its `sentence:` line when it has no quote, exactly as printed (section 4), each ending in one line feed;" |
| A11 | approve.md:154 | "**`claims-list.txt`** receives, for each yes, the line `approved<TAB>sentence<TAB>source` (with no source, `approved<TAB>sentence`), then `quote<TAB>quote` when there is a quote, then `statement<TAB>labelled statement<TAB>statement file` when there is a statement; for each no, the line `refused<TAB>sentence`." |
| A12 | approve.md:174 | "**`key`** is the lower-case hexadecimal sha256 of the UTF-8 bytes of three values joined with tab characters: the prepared sentence (`claims.prepare`), the source field, and the quote, each as the claims reader returns it. An entry with a statement has five values: those three, then the labelled statement, not trimmed, and the statement file, trimmed." |
| A13 | approve.md:174 | "So a record approves one sentence with one set of evidence: one quote from one source, one statement with one label from one file, or both." |
| A14 | approve.md:426 | "An approved entry is one row, not separate lines: its `status` and `sentence` cells are filled, `source` and `quote` when it quotes a document, `own-statement` and `statement-file` when it has a statement, and `note` and `facts` are blank." |
| A15 | approve.md:408 | "Show proposed claims with the old text or the statement behind them, and record your yes or no." |
| A16 | approve.md:27 | "An entry that quotes a document and has no statement is two lines (revision 8 gives the statement line):" |
| A17 | approve.md:59 | "For an entry with a statement, that each figure is in the quote or the statement is **checked** (revision 8). Otherwise, that every number, title, date and the leading verb of the proposed sentence appear inside the quote or the statement is **not checked**; the person sees the lines around each (section 4) and decides." |
| A18 | approve.md:159 | "On success, one line per decision, in number order, `approved, offered #<N>, now entry #<C> in your claims list`, followed for an entry with a statement by the words revision 8 gives, or `refused, offered #<N>, now entry #<C> in your claims list`; the run exits `0`." |
| A19 | approve.md:196 | "Apart from the entry numbers, the `shown:` hash and the fixed not-offered reasons of section 3 and revision 8, nothing is printed that is not in the proposals file, the claims list or under `sources/`, apart from the fixed words of sections 4, 6 and 7 and of revision 8." |
| A20 | approve.md:426 | "A refused entry is one row with `status` and `sentence`, and with `id` as R2.3 says; `source`, `quote`, `note`, `facts`, `own-statement` and `statement-file` are blank." |
| A21 | approve.md:138 | "The command appends one `withdrawn` row with that entry's `key` to `approvals.tsv` (section 8), and for an entry with a statement a second `withdrawn` row with its three-value key (revision 8), prints two lines, `withdrawn, claims list entry #<N>: <sentence>` and `still in your claims list; claims fails it only with --require-approval-record`, and exits `0`." |
| A22 | approve.md:138 | "Repeating the command appends the same row or rows again." |
| A23 | approve.md:155 | "**`approvals.tsv`** (beside the claims list) receives one row per decision, section 8, and two for the withdrawal of an entry with a statement (revision 8)." |
| A24 | approve.md:163 | "Four tab-separated fields, one row per decision (two for the withdrawal of an entry with a statement, revision 8), no header row." |
| A25 | approve.md:25 | "`proposals.txt` is read with the claims-list reader of [claims.md](claims.md) section 3.1, with two differences, and for statement lines with those of revision 8." |
| A26 | approve.md:45 | "For each entry the checks run in this order, with the one for a statement line where revision 8 puts it, and the first one the entry fails refuses the file:" |
| A27 | approve.md:60 | "It checks only that the source is a file under `sources/` and not under `sources/answers/` (section 3, condition 1)." |
| A28 | approve.md:70 | "1. the source resolves, after following links, to a regular file inside the record folder's `sources/` folder and outside its `sources/answers/` folder (revision 8 gives the reason for a file there)." |
| A29 | approve.md:76 | "A title line is offered at any length when conditions 1 to 3 hold and, where the entry has a statement, the statement conditions of revision 8 hold too, and the person decides it like any offered entry." |
| A30 | approve.md:86 | "Each offered entry is printed as a block. This is the block of an entry with a quote and no statement; revision 8 gives the lines a statement adds, and the block of an entry with no quote:" |
| A31 | approve.md:98 | "After the `quote:` line in the block of each offered entry that has a quote, one `line <n>: <text>` line is printed for each source line shown for that entry (the block above shows one)." |
| A32 | approve.md:128 | "- your claims list changes, or a chosen entry's source or statement file no longer passes the re-check, between the `--shown` check and the write:" |
| A33 | approve.md:132 | "Otherwise it re-checks each quote, each statement, the `sources/` rule of section 3 and the `sources/answers/` rule of revision 8, then writes (section 7)." |
| A34 | approve.md:217 | "Mitigated by the proposer's duty 1 (section 2.1), which the tool does not check, and by the three-word floors of section 3 (conditions 4 and 5), which do not hold a statement that is a whole line of its file (revision 8)" |

Where this section and the sections above disagree, this section governs.

An offered entry that has a statement line, or no quote, gets no warning line. Warning lines are not among the lines `shown:` is computed from, and where this revision says an entry prints as it did before, a warning line is not counted. The fixed words that section 10 names as printed include the warning words of revision 6.

## Revision 9 (signed 2026-12-23)

Nothing above is edited.

### Warnings beside a statement

An offered entry with a quote gets the warning lines of revision 6 whether or not it has a statement line. They stand after the last `line <n>:` line of the block, before the `your own words` or `confirmed wording` line. A word the statement holds can still be warned as not in your source, because only the quote's source sentence is compared. The proposed sentence is compared with the source sentence of the quote only, by the rules of R6.2; the statement is not compared and keeps no word. An offered entry with no quote gets no warning line. A warning still changes nothing else: not what is offered, its number, the `shown:` value, what a decision writes or the exit status.

### Changed sentences

| # | Place | Old | New |
|---|---|---|---|
| W1 | approve.md:729, end of revision 8 | "An offered entry that has a statement line, or no quote, gets no warning line." | "An offered entry with no quote gets no warning line. An offered entry with a quote gets the warning lines of revision 6 whether or not it has a statement line." |

| # | Case | Expected |
|---|---|---|
| W-K1 | the entry below | `warning: dropped qualifier: helped` between `line 1:` and `your own words, beside the document:` |
| W-K2 | the same entry with no statement line | the same warning, as today |
| W-K3 | the same statement and no quote | no warning line |
| W-K4 | the listing of W-K1 | the same `shown:` value and the same key as 0.44.0 gives for the same files |

The entry (invented). `sources/old.txt`, one line:

    Helped migrate the example billing database.

`sources/answers/2026-12-23-example.md`, one line:

    I moved the example billing database with two others.

Proposal (the fields are separated by tabs in the file):

    proposed  Migrated the example billing database.  sources/old.txt
    quote     migrate the example billing database
    statement your own words: I moved the example billing database with two others  sources/answers/2026-12-23-example.md

Where this section and the sections above disagree, this section governs.

## Revision 10 (signed 2026-12-24)

The signed text above is left as signed. Where this section and it disagree, this section governs.

**R10.1 The trail row.** A `--yes` or `--no` run adds one row to an application's decision trail (decision-trail.md) when the proposals file, after following links, lies directly in a folder under the record folder's `applications/` folder. The trail is that folder's `trail.csv`. A run with any other proposals file adds no row. A listing and `--withdraw` add no row.

**R10.2 When.** The row is added after the claims list and the approval record are both written. A run that is refused, or whose write fails, adds no row. If the row cannot be added, the run still succeeds and prints one plain warning line on standard error; the two files stand as written. What the run otherwise prints and its exit status do not change.

**R10.3 The row.**

| Column | Holds |
|---|---|
| `actor` | `tool track-record <version>` |
| `kind` | `approval` |
| `what` | `approve recorded claims list entries: approved <list>; refused <list>` |
| `why` | `not stated` |
| `evidence` | the proposals file, as a path from the application folder |
| `sha256` | that file's sha256 |
| `confirmed` | `yes` |

`<list>` is the claims list entry numbers the run printed after `now entry #`, not the offered numbers, separated by a comma and a space, or `none`. The row holds no sentence, quote or source. `from`, `to`, `refs` and `corrects` are empty.

**R10.4 Limits.** The entry numbers are the claims list's as this run wrote it; a later hand edit of the claims list can move them. The tool cannot tell who gave the yes (section 11).

**Changed sentences**

| # | Place | New |
|---|---|---|
| T1 | approve.md section 1, "It reads two things and writes two things:" | "It reads two things and writes two things (revision 10 adds a third write, a trail row):" |

## Revision 11 (signed 2026-12-24)

**R11.1 A reason on a no.** With `--no`, `approve` also takes `--reason N TEXT`, once for each number it gives a reason for. N is a number in `--no`. TEXT is your own words, one line. A reason is never required. Each of these refuses the whole run, exit `2`, with nothing written:

- `cannot run: --reason <n>: <n> is not in --no; add it to --no or drop the reason`
- `cannot run: --reason <n> is given twice; give it once`
- `cannot run: --reason <n>: the reason must be one line of text`
- `cannot run: a reason needs record/claims.csv; run track-record upgrade --yes and list the proposals again, or leave the reason out`

**R11.2 Where it is kept.** The reason goes in the `note` cell of the refused sentence's row in `claims.csv`, and nowhere else: not in `approvals.csv`, not in an application's trail, not in a key or in the `shown:` value.

**R11.3 Shown back.** When a proposal is not offered because its sentence is already refused and that row has a note, the listing prints one more line after its `not offered` line:

```text
    your reason: <note>
```

**R11.6 `approve --help`** (`cli.py:445-457`, pinned by `tests/test_approve.py:744`). The first usage line becomes:

```text
usage: track-record approve --proposals FILE [--shown H [--yes LIST] [--no LIST [--reason N TEXT]...]]
```

The options gain, after `--no LIST`:

```text
  --reason N TEXT   your reason for refusing entry N (repeatable)
```

## Revision 12 (signed 2026-12-24)

**R12.1 A claim id a saved answer names.** N in R2.3 is one more than the largest of the `c` numbers in the `id` column and the `c` numbers that `record/standing-answers.csv` names as `record/claims.csv#c<N>` (1 when neither holds one). Before it gives an id, `approve` also reads that file, searching its bytes, so a name counts even when the file cannot be read as a table. No file means no names. A file that is there and cannot be read exits `2` with `cannot run: record/standing-answers.csv cannot be read; check that it is a file you can open, and run again`, and nothing is written.

## Revision 13 (signed 2026-12-25)

The signed text above is left as written. Where this section and it disagree, this section governs.

**Revision 8, section 3.2, the table under "What is not offered", row 4.** It becomes two rows:

| Words | When |
|---|---|
| `your record folder cannot hold a statement yet; run track-record upgrade` | `layout.txt` says a layout lower than 2 |
| `your record folder cannot hold a statement yet; record/claims.csv needs the columns own-statement and statement-file, so add whichever is missing after its last column, blank in every row` | the layout is current, or there is no `layout.txt`, and an existing `record/claims.csv` lacks either column |

The row's last sentence stays: "A folder with no `layout.txt` and a `claims-list.txt` can hold one".
