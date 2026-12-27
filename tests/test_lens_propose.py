"""Tests for `ci/lens_eval.py propose`: a dry run prints the prompt and starts nothing; the live
call's argument list carries the tool-less flags; a selection-split batch is refused before any
start; the prompt holds the missed key line and no posting or anchor text; a good reply is written
once, and not replaced; a reply that pastes a case line, or changes two places, writes nothing; a
fake that lists a tool is refused. All data here is invented.

The batches come from the gate tests' scratch eval tree (tests/test_lens_gate.py, Tree): a tune
batch is planned on the fake reader and filled in by hand. The live tests put a fake `claude` in a
folder that is the only one on PATH. The environment the call sees is built by name: PATH and an
empty new HOME, with CI and the API variables absent. Nothing here runs git or a repository
command."""

import json
import os
import shlex
import sys
import unittest
from unittest import mock

from tests.test_lens_gate import ACCEPT, ALL, QUOTE, REAL_LENS, Tree, WORK, read, write

MODEL = "m-1"
EFFORT = "low"
VERSION = "2.9.9"
PREFLIGHT_PROMPT = "Reply with the word ready."
# The fake claude. It logs its arguments and standard input, then prints preflight.jsonl for the
# preflight (its arguments end with the fixed prompt) and stream.jsonl for the real call.
FAKE = '''#!%(python)s
import json, os, sys
HERE = %(here)r
args = sys.argv[1:]
stdin = sys.stdin.read()
with open(os.path.join(HERE, "calls.jsonl"), "a", encoding="utf-8") as handle:
    handle.write(json.dumps({"args": args, "stdin": stdin}) + "\\n")
name = "preflight.jsonl" if %(pre)r in args else "stream.jsonl"
with open(os.path.join(HERE, name), encoding="utf-8") as handle:
    sys.stdout.write(handle.read())
'''


def init_line(tools=()):
    event = {"type": "system", "subtype": "init", "mcp_servers": [], "tools": list(tools),
             "claude_code_version": VERSION}
    return json.dumps(event) + "\n"


def stream_lines(reply):
    events = [
        {"type": "system", "subtype": "init", "mcp_servers": [], "tools": [],
         "claude_code_version": VERSION},
        {"type": "assistant", "message": {"model": MODEL, "content": []}},
        {"type": "result", "subtype": "success", "is_error": False, "result": reply,
         "usage": {"input_tokens": 3, "cache_creation_input_tokens": 5,
                   "cache_read_input_tokens": 7, "output_tokens": 11}},
    ]
    return "".join(json.dumps(event) + "\n" for event in events)


class Propose(Tree):
    def setUp(self):
        Tree.setUp(self)
        self.bin = os.path.join(self.scratch, "bin")
        self.home = os.path.join(self.scratch, "home")
        os.makedirs(self.bin)
        os.makedirs(self.home)
        path = os.path.join(self.bin, "claude")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(FAKE % {"python": sys.executable, "here": self.bin,
                                 "pre": PREFLIGHT_PROMPT})
        os.chmod(path, 0o755)
        write(os.path.join(self.bin, "preflight.jsonl"), init_line())
        self.calls = os.path.join(self.bin, "calls.jsonl")
        self.out = os.path.join(self.scratch, "proposal.lens.txt")
        env = mock.patch.dict("os.environ", {"PATH": self.bin, "HOME": self.home}, clear=True)
        env.start()
        self.addCleanup(env.stop)

    def tune_batch(self):
        """A tune batch planned with the candidate and filled in: the current arm finds no
        flaw, so every key line is missed in the prompt."""
        batch = self.plan("tune", "tune", "--candidate", self.candidate)
        self.run_batch(batch, ACCEPT)
        return batch

    def propose(self, batch, live=False, out=None, model=MODEL, effort=EFFORT):
        args = ["propose", "--batch", batch, "--model", model, "--effort", effort,
                "--out", out or self.out]
        return self.cli(*(args + (["--live"] if live else [])))

    def call_log(self):
        if not os.path.exists(self.calls):
            return []
        return [json.loads(line) for line in read(self.calls).splitlines()]

    def answer(self, reply, preflight=None):
        write(os.path.join(self.bin, "stream.jsonl"), stream_lines(reply))
        if preflight is not None:
            write(os.path.join(self.bin, "preflight.jsonl"), preflight)

    def test_dry_run_prints_the_prompt_and_starts_nothing(self):
        batch = self.tune_batch()
        code, out, _err = self.propose(batch)
        self.assertEqual(code, 0, "the dry run did not exit 0")
        # Positive control: the prompt holds a missed key line, so the check below means something.
        self.assertTrue(QUOTE[ALL[0]] in out, "the prompt does not hold the missed key line")
        self.assertTrue(self.call_log() == [], "the dry run started a process")
        self.assertFalse(os.path.exists(self.out), "the dry run wrote an output file")

    def test_a_dry_run_says_on_stderr_that_nothing_was_called(self):
        code, out, err = self.propose(self.tune_batch())
        self.assertEqual(code, 0, "the dry run did not exit 0")
        self.assertTrue("dry run: no call made" in err, "stderr does not say it was a dry run")
        self.assertFalse("dry run:" in out, "the note went into the prompt on stdout")

    def test_a_model_or_effort_of_more_than_one_word_is_refused(self):
        batch = self.tune_batch()
        self.answer(read(self.candidate))
        for model, effort in (("m 1", EFFORT), (MODEL, "low; x")):
            with self.subTest(model=model, effort=effort):
                code, _out, _err = self.propose(batch, live=True, model=model, effort=effort)
                self.assertEqual(code, 2, "a value of two words was not refused with exit 2")
                self.assertTrue(self.call_log() == [], "a refused value started a process")
                self.assertFalse(os.path.exists(self.out), "a refused value wrote an output file")

    def test_the_next_command_quotes_a_path_with_a_space(self):
        batch = self.tune_batch()
        self.answer(read(self.candidate))
        target = os.path.join(self.scratch, "my proposal.lens.txt")
        code, out, _err = self.propose(batch, live=True, out=target)
        self.assertEqual(code, 0, "the live call did not exit 0")
        self.assertTrue("--candidate " + shlex.quote(target) in out, "the path is not quoted")

    def test_the_real_call_carries_the_tool_less_flags(self):
        batch = self.tune_batch()
        self.answer(read(self.candidate))
        code, _out, _err = self.propose(batch, live=True)
        self.assertEqual(code, 0, "the live call did not exit 0")
        real = [call["args"] for call in self.call_log() if PREFLIGHT_PROMPT not in call["args"]]
        self.assertTrue(len(real) == 1, "the live call did not start exactly one real process")
        argv = real[0]
        self.assertTrue(argv[argv.index("--tools") + 1] == "", "the call does not disable tools")
        self.assertTrue("--strict-mcp-config" in argv, "the call does not pin the MCP config")
        self.assertTrue(argv[argv.index("--model") + 1] == MODEL, "the call has the wrong model")

    def test_a_selection_batch_is_refused_and_the_fake_never_starts(self):
        batch = self.plan("sel", "selection", "--candidate", self.candidate)
        code, _out, _err = self.propose(batch, live=True)
        self.assertEqual(code, 2, "a selection batch was not refused with exit 2")
        self.assertTrue(self.call_log() == [], "a selection batch started a process")
        self.assertFalse(os.path.exists(self.out), "a selection batch wrote an output file")

    def test_the_prompt_holds_the_missed_line_and_no_posting_or_anchor_text(self):
        batch = self.tune_batch()
        code, out, _err = self.propose(batch)
        self.assertEqual(code, 0, "the dry run did not exit 0")
        draft = read(os.path.join(self.lens_folder, "draft.txt"))
        lens_text = read(REAL_LENS)
        for name in ("posting.txt", "strong-anchor.txt", "weak-anchor.txt"):
            for line in read(os.path.join(self.lens_folder, name)).splitlines():
                if len(line.strip()) >= 20 and line not in draft and line not in lens_text:
                    self.assertTrue(line not in out, "the prompt holds posting or anchor text")
        self.assertTrue(QUOTE[ALL[0]] in out, "the prompt does not hold the missed key line")

    def test_a_good_reply_is_written_once_and_never_replaced(self):
        batch = self.tune_batch()
        self.answer(read(self.candidate))
        code, out, _err = self.propose(batch, live=True)
        self.assertEqual(code, 0, "the good reply was not accepted with exit 0")
        self.assertTrue(read(self.out) == read(self.candidate), "the written proposal differs")
        self.assertTrue("plan --lens" in out, "the output does not name the next command")
        code, _out, _err = self.propose(batch, live=True)
        self.assertEqual(code, 2, "a second propose was not refused with exit 2")
        self.assertTrue(read(self.out) == read(self.candidate), "the proposal was replaced")

    def test_a_reply_that_pastes_a_case_line_writes_nothing(self):
        batch = self.tune_batch()
        self.answer(read(REAL_LENS) + WORK[0] + "\n")
        code, _out, _err = self.propose(batch, live=True)
        self.assertEqual(code, 1, "a reply with a pasted case line was not refused with exit 1")
        self.assertFalse(os.path.exists(self.out), "a refused reply wrote an output file")

    def test_a_reply_that_changes_two_places_writes_nothing(self):
        batch = self.tune_batch()
        lines = read(REAL_LENS).splitlines()
        lines[0] += " edited"
        lines[-1] += " edited"
        self.answer("\n".join(lines) + "\n")
        code, _out, _err = self.propose(batch, live=True)
        self.assertEqual(code, 1, "a reply with two changed places was not refused with exit 1")
        self.assertFalse(os.path.exists(self.out), "a refused reply wrote an output file")

    def test_a_fake_that_lists_a_tool_is_refused(self):
        batch = self.tune_batch()
        self.answer(read(self.candidate), preflight=init_line(tools=["Bash"]))
        code, _out, _err = self.propose(batch, live=True)
        self.assertEqual(code, 2, "a fake that lists a tool was not refused with exit 2")
        self.assertFalse(os.path.exists(self.out), "a refused fake wrote an output file")


if __name__ == "__main__":
    unittest.main()
