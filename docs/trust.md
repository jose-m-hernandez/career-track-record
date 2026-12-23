# Why you can trust a result, and what leaves your computer

Your AI app runs the commands and tells you what they returned. This page says what stands behind those answers, what they do not cover, and what goes out over the network.

## A check that finds nothing shows it was looking

Before you trust a clean result, each check shows it was looking. It uses one of these:

- a control phrase that must be found, such as your own name
- a term that must be found in the postings
- rules tested against their own examples

Every barred-wording run names a control phrase that must be in each file. A file too short or lacking it is DEAD, never OK. DEAD means that the check could not see enough to give an answer, so it does not vouch for the file. The [barred guide](guides/barred.md#how-a-run-reaches-ok-fail-or-dead) draws the whole route, and [exit codes](exit-codes.md) lists the answers of every command.

## Reader tests are measured, not proven

The reader tools are different: their readers can't be checked the same way. The two reader tools, [`ab`](guides/ab.md) and [`panel`](guides/panel.md), measure their readers rather than prove them, and each result says how. Reader A/B runs an A/A control in every run, which shows how often a reader picks a side when the drafts are the same. It doesn't show that a reader noticed your change.

**The rules are fixed before the answer.** A Reader A/B or reader panel plan is frozen by hash before the first read, and a run refuses anything that has changed since.

A result is what those readers said. An employer may read it differently.

## What leaves your computer

track-record sends nothing anywhere and the project receives nothing. Your AI app sends what it reads to its model provider. The one exception is a reader test that you start with `--live`: the reader you name may send the text it reads.

**No network library in the package.** No tool under `src/` imports a network or mail library, and a [test](../tests/test_no_network.py), which scans `src/` only, fails if one does. The example reader under `examples/` is outside the package and outside that test.

**The outside programs it starts.** The tools start only four kinds:

- `pdftotext` and `pdfinfo`, to read a PDF;
- `git`, which `track-record setup` and the check that runs before a command writes into your record folder use to ask whether git tracks or ignores that folder;
- Chrome or Chromium, only when you run `track-record build` with `--renderer chrome`;
- a reader command, in `track-record ab`, `track-record panel`, `track-record packet` and `track-record try`.

**Reader commands.** That command runs only when you add `--live`, and the built-in `fake` reader only tests a plan. The shipped example reader has a tool-free API mode for `try` and separate `codex` and `claude` CLI modes. All three model modes reach the network and use your own API or plan. A reader command can do whatever its program does, including reaching the network, so choose it with care.

Apart from that command, the tools can't submit an application, publish a post or send a message for you. None of this covers what your AI app does on its own or what you share with your AI provider.

An old version, 0.10.2 through 0.10.4, has a notice of its own in [SECURITY.md](../SECURITY.md#notice-for-0102-through-0104).
