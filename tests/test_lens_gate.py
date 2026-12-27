"""Tests for `ci/lens_eval.py grade` and `gate`: the rows and columns `grade` appends; each refusal
of `grade`, with no row written; a failed trial recorded; `gate`'s accept and each of its rules (a)
to (e); the A/A and control checks that write no row; the tune split, a second gate and the cap.
Every batch is made by `plan_batch` on the fake reader and then filled in by hand, the way a run
would leave its folders, from a reply the test writes. All data is invented: the case files are
copies of the peer-engineer lens folder with invented work lines added. Each test works in a
scratch folder and a copy of the eval tree. No child process starts here, so no HOME is set:
the commands are called in process, and touch only the scratch copy."""

import contextlib
import hashlib
import io
import json
import os
import shutil
import tempfile
import unittest
from unittest import mock

from ci import lens_eval

REAL_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REAL_EVALS = os.path.join(REAL_ROOT, "tests", "lens-evals")
REAL_LENS = os.path.join(REAL_ROOT, "examples", "lenses", "peer-engineer.lens.txt")
LENS = "peer-engineer"
ARMS = ("l1", "l2")
# The run's reads per arm, numbered as the plan numbers them: strong, weak, then the version.
NUMBERED = ((1, "strong"), (2, "strong"), (3, "weak"), (4, "weak"),
            (5, "version"), (6, "version"), (7, "version"))
DOCUMENT_FILE = {"version": "draft.txt", "strong": "strong-anchor.txt", "weak": "weak-anchor.txt"}
WORK = ["- Invented work line %d: wrote a test for the parser." % number for number in range(1, 9)]
CASES = {"c1": "selection", "c2": "selection", "c3": "selection", "t1": "tune"}
CANDIDATE_TEXT_ADDITION = "One extra line for the reader.\n"


def read(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


def sha_of(path):
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def key_pairs():
    """The peer-engineer key as (id, quoted line), read from the repository's own key file."""
    pairs = []
    for line in read(os.path.join(REAL_EVALS, LENS, "key.txt")).splitlines():
        if line.strip() and not line.lstrip().startswith("#"):
            match = lens_eval.KEY_LINE.match(line.strip())
            pairs.append((match.group(1), match.group(2)))
    return pairs


KEYS = key_pairs()
ALL = [ident for ident, _ in KEYS]
# The key's quoted column keeps its own quote marks; a reply quotes the bare line, once.
QUOTE = {ident: quote.strip().strip('"') for ident, quote in KEYS}


def reply_text(found=(), extra=(), score=9):
    """A reply that quotes the key lines of the ids in found, and each extra text, in DOUBTS."""
    quotes = [QUOTE[ident] for ident in found] + list(extra)
    doubts = ("DOUBTS:\n" + "\n".join('- "%s"' % quote for quote in quotes)) if quotes else "DOUBTS: none"
    return ("READ: invented read\nPRIOR: none\nSCORE: %d\nSTRENGTHS: none\n%s\n"
            "UNDERSOLD: none\nOVEREXPLAINED: none\nOWNED: none\nFLAG-FIXES: none\n" % (score, doubts))


def batch_id(batch):
    with open(os.path.join(batch, "batch.json"), encoding="utf-8") as handle:
        return json.load(handle)["batch"]


def arms(current, candidate, current_score=6, candidate_score=8):
    """A behaviour for a batch: the current arm reads as `current`, the candidate as `candidate`,
    each a list of key ids found, or the string 'quote-all'; anchors pass."""
    def behave(arm, number, document):
        if document != "version":
            return {"reply": reply_text(score=9 if document == "strong" else 2)}
        found = current if arm == "l1" else candidate
        score = current_score if arm == "l1" else candidate_score
        if found == "quote-all":
            return {"reply": reply_text(found=ALL, extra=WORK, score=score)}
        return {"reply": reply_text(found=found, score=score)}
    return behave


ACCEPT = arms(current=[], candidate=ALL)
AA = arms(current=[], candidate=[])
CONTROL = arms(current=ALL, candidate=[])


class Tree(unittest.TestCase):
    """A scratch copy of the eval tree: the lens folder, three selection cases and one tune case,
    each a copy of the peer-engineer case files with the invented work lines added to its draft.
    The module's path constants point at the copy for each test."""

    def setUp(self):
        self.scratch = tempfile.mkdtemp(prefix="lens-gate-")
        self.addCleanup(shutil.rmtree, self.scratch, True)
        self.root = os.path.join(self.scratch, "repo")
        self.evals = os.path.join(self.root, "tests", "lens-evals")
        self.lens_dir = os.path.join(self.root, "examples", "lenses")
        self.lens_folder = os.path.join(self.evals, LENS)
        os.makedirs(self.lens_folder)
        os.makedirs(self.lens_dir)
        for name in lens_eval.CASE_FILES:
            shutil.copy(os.path.join(REAL_EVALS, LENS, name), os.path.join(self.lens_folder, name))
        shutil.copy(REAL_LENS, os.path.join(self.lens_dir, LENS + ".lens.txt"))
        lens_text = read(REAL_LENS)
        self.candidate = os.path.join(self.scratch, "candidate.lens.txt")
        write(self.candidate, lens_text + CANDIDATE_TEXT_ADDITION)
        self.control = os.path.join(self.scratch, "control.lens.txt")
        write(self.control, lens_text)
        self.trials = os.path.join(self.evals, "trials.tsv")
        self.candidates = os.path.join(self.evals, "candidates.tsv")
        patch = mock.patch.multiple(
            lens_eval, ROOT=self.root, EVALS=self.evals, LENS_DIR=self.lens_dir,
            CASES_TSV=os.path.join(self.evals, "cases.tsv"), TRIALS_TSV=self.trials,
            CANDIDATES_TSV=self.candidates,
            TEST_PLANS_TSV=os.path.join(self.evals, "test-plans.tsv"))
        patch.start()
        self.addCleanup(patch.stop)
        self.batches = os.path.join(self.scratch, "batches")
        os.makedirs(self.batches)
        rows = [("-", "regression", "-", self.lens_folder)]
        for ident, split in CASES.items():
            folder = os.path.join(self.evals, LENS, lens_eval.CASES, ident)
            for name in ("posting.txt", "key.txt", "strong-anchor.txt", "weak-anchor.txt"):
                os.makedirs(folder, exist_ok=True)
                shutil.copy(os.path.join(self.lens_folder, name), os.path.join(folder, name))
            draft = read(os.path.join(self.lens_folder, "draft.txt"))
            write(os.path.join(folder, "draft.txt"), draft.rstrip("\n") + "\n" + "\n".join(WORK) + "\n")
            rows.append((ident, split, "-", folder))
        lines = ["\t".join(lens_eval.CASE_HEADER)]
        for ident, split, checked, folder in rows:
            lines.append("\t".join([LENS, ident, split, checked, lens_eval.case_hash(folder)]))
        write(os.path.join(self.evals, "cases.tsv"), "\n".join(lines) + "\n")

    def plan(self, name, split, *ways, model="fake", effort="high"):
        batch = os.path.join(self.batches, name)
        args = lens_eval.parser().parse_args(
            ["plan", "--lens", LENS, "--batch", batch, "--model", model, "--effort", effort,
             "--ceiling", "1000", "--split", split] + list(ways)
            + (["--release"] if split == "test" else []))
        lens_eval.plan_batch(args)
        return batch

    def run_batch(self, batch, behave, log=(), stderr=None):
        """Fill in a planned batch the way a finished run leaves it: per case, a key, a run log,
        and each read's folder. `behave(arm, number, document)` returns a dict: reply, failure,
        stderr, or meta (READER.json for a live read; None writes none)."""
        with open(os.path.join(batch, "batch.json"), encoding="utf-8") as handle:
            man = json.load(handle)
        live = man["model"] != "fake"
        for case in man["cases"]:
            label = LENS if case["id"] == "-" else case["id"]
            out = os.path.join(batch, label)
            key = "".join("%s/%d\treader-1\t%s\n" % (arm, number, document)
                          for arm in ARMS for number, document in NUMBERED)
            write(os.path.join(out, "key.txt"), key)
            failures = []
            for arm in ARMS:
                for number, document in NUMBERED:
                    where = os.path.join(out, "reads", arm, str(number))
                    os.makedirs(where, exist_ok=True)
                    write(os.path.join(where, "PROMPT.txt"), "invented prompt\n")
                    lens_name = "current" if arm == "l1" or man["kind"] == "aa" else "candidate"
                    shutil.copy(os.path.join(out, "lenses", lens_name + ".lens.txt"),
                                os.path.join(where, "LENS.txt"))
                    shutil.copy(os.path.join(out, DOCUMENT_FILE[document]),
                                os.path.join(where, "DOCUMENT.txt"))
                    res = behave(arm, number, document)
                    if res.get("reply") is not None:
                        write(os.path.join(where, "REPLY.txt"), res["reply"])
                    if res.get("failure"):
                        failures.append("failure %s/%d: %s" % (arm, number, res["failure"]))
                    if res.get("stderr"):
                        write(os.path.join(where, "STDERR.txt"), res["stderr"])
                    default = ({"model": man["model"], "harness": "2.1.0", "input_tokens": 1,
                                "output_tokens": 2} if live else None)
                    meta = res["meta"] if "meta" in res else default
                    if meta is not None:
                        write(os.path.join(where, "READER.json"), json.dumps(meta))
            text = ["planned reads: 14", "reads run: 14", "spend: 14", "spend ceiling: none",
                    "cut: no", "key sha256: %s" % hashlib.sha256(key.encode("utf-8")).hexdigest()]
            write(os.path.join(out, "run-log.txt"),
                  "\n".join(text + failures + list(log)) + "\n")

    def cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        code = lens_eval.main(list(args), out=out, err=err)
        return code, out.getvalue(), err.getvalue()

    def grade(self, batch):
        return self.cli("grade", batch)

    def gate(self, batch, aa=None, control=None):
        args = ["gate", batch]
        if aa is not None:
            args += ["--aa", aa]
        if control is not None:
            args += ["--control", control]
        return self.cli(*args)

    def trial_rows(self):
        lines = read(self.trials).splitlines()
        return [line.split("\t") for line in lines[1:]]

    def verdict_rows(self):
        return [line.split("\t") for line in read(self.candidates).splitlines()[1:]]

    def selection_set(self, cand_behave, aa_behave=AA, control_behave=CONTROL, split="selection",
                      model="fake"):
        """Plan all three of one split's candidate, A/A and control batches, then run and grade
        each."""
        cand = self.plan("cand", split, "--candidate", self.candidate, model=model)
        aa = self.plan("aa", split, "--aa", model=model)
        control = self.plan("control", split, "--control", self.control, model=model)
        for batch, behave in ((cand, cand_behave), (aa, aa_behave), (control, control_behave)):
            self.run_batch(batch, behave)
            self.assertEqual(self.grade(batch)[0], 0)
        return cand, aa, control


class RowsAndRefusals(Tree):

    def test_grade_writes_one_row_per_version_read_with_the_named_columns(self):
        cand, _aa, _control = self.selection_set(ACCEPT)
        header = read(self.trials).splitlines()[0].split("\t")
        self.assertEqual(header, list(lens_eval.TRIAL_COLUMNS))
        self.assertEqual(len(header), 21)
        rows = [row for row in self.trial_rows() if row[0] == batch_id(cand)]
        # Three cases, three version reads per arm, two arms: 18 rows for the candidate batch.
        self.assertEqual(len(rows), 18)
        self.assertTrue(all(len(row) == 21 for row in rows))
        self.assertEqual({row[12] for row in rows}, {"l1/5", "l1/6", "l1/7", "l2/5", "l2/6", "l2/7"})
        self.assertEqual({row[9] for row in rows}, {"fake"})
        self.assertEqual({row[10] for row in rows}, {"-"})
        l2 = [row for row in rows if row[12].startswith("l2")][0]
        self.assertEqual(l2[13], "8")
        self.assertEqual(l2[14], str(len(ALL)))

    def test_grade_records_a_failed_trial_with_no_reply(self):
        def behave(arm, number, document):
            if (arm, number) == ("l2", 5):
                return {}
            return ACCEPT(arm, number, document)
        cand = self.plan("cand", "selection", "--candidate", self.candidate)
        self.run_batch(cand, behave)
        code, _out, _err = self.grade(cand)
        self.assertEqual(code, 0)
        failed = [row for row in self.trial_rows() if row[13] == "failed"]
        self.assertEqual(len(failed), 3)
        # Columns: 12 trial, 13 score, 14 found, 15 keyed, 16 quoted, 17 invented, 20 reply_sha256.
        self.assertTrue(all(row[12] == "l2/5" and row[14] == "0" and row[16] == "0"
                            and row[17] == "0" for row in failed))
        self.assertTrue(all(row[15] == str(len(ALL)) and row[20] == "-" for row in failed))

    def test_grade_refuses_an_auth_or_limit_batch_and_writes_nothing(self):
        cand = self.plan("cand", "selection", "--candidate", self.candidate)
        def behave(arm, number, document):
            if (arm, number) == ("l1", 1):
                return {"reply": reply_text(), "stderr": "AUTH-OR-LIMIT: usage limit\n"}
            return ACCEPT(arm, number, document)
        self.run_batch(cand, behave)
        code, _out, err = self.grade(cand)
        self.assertEqual(code, 1)
        self.assertIn("void", err)
        self.assertFalse(os.path.exists(self.trials))

    def test_grade_refuses_a_case_not_run(self):
        cand = self.plan("cand", "selection", "--candidate", self.candidate)
        self.run_batch(cand, ACCEPT)
        os.remove(os.path.join(cand, "c2", "run-log.txt"))
        code, _out, err = self.grade(cand)
        self.assertEqual(code, 1)
        self.assertIn("not run", err)
        self.assertFalse(os.path.exists(self.trials))

    def test_grade_refuses_a_cut_or_stopped_case(self):
        for log in ("cut: yes", "stopped: a reader stopped"):
            with self.subTest(log=log):
                cand = self.plan("cut-" + log[:4].strip(":"), "selection", "--candidate", self.candidate)
                self.run_batch(cand, ACCEPT, log=(log,))
                self.assertEqual(self.grade(cand)[0], 1)
                self.assertFalse(os.path.exists(self.trials))

    def test_grade_refuses_a_case_changed_since_the_plan(self):
        cand = self.plan("cand", "selection", "--candidate", self.candidate)
        self.run_batch(cand, ACCEPT)
        draft = os.path.join(self.evals, LENS, lens_eval.CASES, "c1", "draft.txt")
        write(draft, read(draft) + "A line added after the plan.\n")
        code, _out, err = self.grade(cand)
        self.assertEqual(code, 1)
        self.assertIn("differs from its hash", err)
        self.assertFalse(os.path.exists(self.trials))

    def test_grade_refuses_a_read_whose_lens_is_not_the_planned_one(self):
        cand = self.plan("cand", "selection", "--candidate", self.candidate)
        self.run_batch(cand, ACCEPT)
        write(os.path.join(cand, "c1", "reads", "l2", "5", "LENS.txt"), "a different lens\n")
        code, _out, err = self.grade(cand)
        self.assertEqual(code, 1)
        self.assertIn("LENS.txt is not the planned lens", err)
        self.assertFalse(os.path.exists(self.trials))

    def test_grade_refuses_a_live_reply_with_no_reader_json(self):
        cand = self.plan("live", "selection", "--candidate", self.candidate, model="claude-x-1")
        def behave(arm, number, document):
            res = ACCEPT(arm, number, document)
            res["meta"] = None
            return res
        self.run_batch(cand, behave)
        code, _out, err = self.grade(cand)
        self.assertEqual(code, 1)
        self.assertIn("no READER.json", err)
        self.assertFalse(os.path.exists(self.trials))

    def test_grade_refuses_a_reader_json_naming_another_model(self):
        cand = self.plan("live", "selection", "--candidate", self.candidate, model="claude-x-1")
        def behave(arm, number, document):
            res = ACCEPT(arm, number, document)
            if (arm, number) == ("l1", 6):
                res["meta"] = {"model": "claude-other", "harness": "2.1.0", "input_tokens": 1,
                               "output_tokens": 1}
            return res
        self.run_batch(cand, behave)
        code, _out, err = self.grade(cand)
        self.assertEqual(code, 1)
        self.assertIn("did not plan", err)
        self.assertFalse(os.path.exists(self.trials))

    def test_grade_refuses_two_harness_versions_in_one_batch(self):
        cand = self.plan("live", "selection", "--candidate", self.candidate, model="claude-x-1")
        def behave(arm, number, document):
            res = ACCEPT(arm, number, document)
            if (arm, number) == ("l2", 7):
                res["meta"] = {"model": "claude-x-1", "harness": "9.9.9", "input_tokens": 1,
                               "output_tokens": 1}
            return res
        self.run_batch(cand, behave)
        code, _out, err = self.grade(cand)
        self.assertEqual(code, 1)
        self.assertIn("more than one harness version", err)

    def test_grade_refuses_a_batch_already_in_trials(self):
        cand = self.plan("cand", "selection", "--candidate", self.candidate)
        self.run_batch(cand, ACCEPT)
        self.assertEqual(self.grade(cand)[0], 0)
        before = read(self.trials)
        code, _out, err = self.grade(cand)
        self.assertEqual(code, 1)
        self.assertIn("graded once", err)
        self.assertEqual(read(self.trials), before)

    def test_grade_refuses_a_missing_or_malformed_batch_json_with_exit_2(self):
        cand = self.plan("cand", "selection", "--candidate", self.candidate)
        self.run_batch(cand, ACCEPT)
        write(os.path.join(cand, "batch.json"), "{not json")
        self.assertEqual(self.grade(cand)[0], 2)
        os.remove(os.path.join(cand, "batch.json"))
        self.assertEqual(self.grade(cand)[0], 2)
        self.assertFalse(os.path.exists(self.trials))


class Gate(Tree):

    def test_gate_accepts_a_candidate_that_beats_the_current_lens(self):
        cand, aa, control = self.selection_set(ACCEPT)
        code, out, _err = self.gate(cand, aa, control)
        self.assertEqual(code, 0)
        self.assertIn("verdict: accept", out)
        self.assertEqual(self.verdict_rows()[-1][5], "accept")

    def test_gate_decides_a_live_test_run_whose_three_batches_were_planned_first(self):
        # A live plan records its test set, so the gate's three batches must all get past that
        # record. No model starts: run_batch writes the replies and READER.json.
        lines = ["\t".join(lens_eval.CASE_HEADER)]
        for ident in ("x1", "x2"):
            folder = os.path.join(self.lens_folder, lens_eval.CASES, ident)
            shutil.copytree(os.path.join(self.lens_folder, lens_eval.CASES, "c1"), folder)
            draft = os.path.join(folder, "draft.txt")
            write(draft, read(draft) + "- Invented work line for %s.\n" % ident)
            lines.append("\t".join([LENS, ident, "test", "alex", lens_eval.case_hash(folder)]))
        write(os.path.join(self.evals, "cases.tsv"), "\n".join(lines) + "\n")
        cand, aa, control = self.selection_set(ACCEPT, split="test", model="claude-x-1")
        code, out, _err = self.gate(cand, aa, control)
        self.assertEqual(code, 0)
        self.assertIn("verdict: accept", out)
        self.assertEqual(self.verdict_rows()[-1][5], "accept")

    def test_gate_refuses_a_baseline_planned_on_another_shipped_lens_or_effort(self):
        shipped = os.path.join(self.lens_dir, LENS + ".lens.txt")
        original = read(shipped)
        cand, aa, control = self.selection_set(ACCEPT)
        others = []
        for kind, way, behave in (("aa", ("--aa",), AA),
                                  ("control", ("--control", self.control), CONTROL)):
            effort = self.plan(kind + "-effort", "selection", *way, effort="low")
            write(shipped, original + "An invented later line.\n")
            edited = self.plan(kind + "-lens", "selection", *way)
            write(shipped, original)
            for name, batch in (("effort", effort), ("lens_sha256", edited)):
                self.run_batch(batch, behave)
                self.assertEqual(self.grade(batch)[0], 0)
                others.append((kind, name, batch))
        for kind, name, batch in others:
            with self.subTest(kind=kind, name=name):
                code, _out, err = self.gate(cand, batch if kind == "aa" else aa,
                                            batch if kind == "control" else control)
                self.assertEqual(code, 2)
                self.assertIn("the %s batch differs from the candidate in %s" % (kind, name), err)
        self.assertFalse(os.path.exists(self.candidates), "a row was written")
        self.assertEqual(self.gate(cand, aa, control)[0], 0)

    def test_gate_regression_check_claims_no_gain(self):
        cand = self.plan("reg", "regression", "--candidate", self.candidate)
        self.run_batch(cand, ACCEPT)
        self.assertEqual(self.grade(cand)[0], 0)
        code, _out, _err = self.gate(cand)
        self.assertEqual(code, 0)
        reason = self.verdict_rows()[-1][6]
        self.assertTrue(reason.startswith("regression check only, claims no gain"))

    def test_gate_rejects_a_tie_under_rule_a(self):
        cand, aa, control = self.selection_set(AA)
        self.assertEqual(self.gate(cand, aa, control)[0], 0)
        row = self.verdict_rows()[-1]
        self.assertEqual(row[5], "reject")
        self.assertIn("(a)", row[6])

    def test_gate_rejects_quote_everything_under_rule_b(self):
        cand, aa, control = self.selection_set(arms(current=[], candidate="quote-all"))
        self.assertEqual(self.gate(cand, aa, control)[0], 0)
        row = self.verdict_rows()[-1]
        self.assertEqual(row[5], "reject")
        self.assertIn("(b)", row[6])

    def test_gate_rejects_a_failed_trial_under_rule_c(self):
        def behave(arm, number, document):
            if (arm, number) == ("l2", 6):
                return {}
            return ACCEPT(arm, number, document)
        cand, aa, control = self.selection_set(behave)
        self.assertEqual(self.gate(cand, aa, control)[0], 0)
        row = self.verdict_rows()[-1]
        self.assertEqual(row[5], "reject")
        self.assertIn("(c)", row[6])
        self.assertTrue("failed trial(s) in l2:" in row[6], "rule (c) does not name l2")

    def test_gate_rejects_a_failed_trial_of_the_current_lens_under_rule_c(self):
        def behave(arm, number, document):
            if (arm, number) == ("l1", 6):
                return {}
            return ACCEPT(arm, number, document)
        cand, aa, control = self.selection_set(behave)
        self.assertTrue(self.gate(cand, aa, control)[0] == 0, "the gate did not write a row")
        row = self.verdict_rows()[-1]
        self.assertTrue(row[5] == "reject", "a failed current-arm read was accepted")
        self.assertTrue("failed trial(s) in l1:" in row[6], "rule (c) does not name l1")

    def test_gate_writes_no_row_when_an_aa_read_failed(self):
        def behave(arm, number, document):
            if (arm, number) == ("l1", 5):
                return {}
            return AA(arm, number, document)
        cand, aa, control = self.selection_set(ACCEPT, aa_behave=behave)
        code, _out, err = self.gate(cand, aa, control)
        self.assertTrue(code == 1, "a failed A/A read did not make the run invalid")
        self.assertTrue("A/A batch" in err, "the message does not name the A/A batch")
        self.assertFalse(os.path.exists(self.candidates), "a row was written")

    def test_gate_writes_no_row_when_the_control_reads_all_failed(self):
        # Only the control arm fails, which on its own reads as a caught loss.
        def behave(arm, number, document):
            if arm == "l2" and document == "version":
                return {}
            return CONTROL(arm, number, document)
        cand, aa, control = self.selection_set(ACCEPT, control_behave=behave)
        code, _out, err = self.gate(cand, aa, control)
        self.assertTrue(code == 1, "failed control reads did not make the run invalid")
        self.assertTrue("control batch" in err, "the message does not name the control batch")
        self.assertFalse(os.path.exists(self.candidates), "a row was written")

    def test_gate_rejects_a_failed_anchor_read_of_the_current_lens_under_rule_c(self):
        def behave(arm, number, document):
            if (arm, number) == ("l1", 1):
                return {}
            return ACCEPT(arm, number, document)
        cand, aa, control = self.selection_set(behave)
        self.assertTrue(self.gate(cand, aa, control)[0] == 0, "the gate did not write a row")
        row = self.verdict_rows()[-1]
        self.assertTrue(row[5] == "reject", "a failed current-arm anchor read was accepted")
        self.assertTrue("failed trial(s) in l1:" in row[6], "rule (c) does not name l1")

    def test_gate_writes_no_row_when_a_control_anchor_read_failed(self):
        def behave(arm, number, document):
            if (arm, number) == ("l2", 3):
                return {"reply": "no fields here\n"}
            return CONTROL(arm, number, document)
        cand, aa, control = self.selection_set(ACCEPT, control_behave=behave)
        code, _out, err = self.gate(cand, aa, control)
        self.assertTrue(code == 1, "a failed control anchor read did not make the run invalid")
        self.assertTrue("control batch" in err, "the message does not name the control batch")
        self.assertFalse(os.path.exists(self.candidates), "a row was written")

    def test_gate_takes_a_low_but_readable_control_anchor_score(self):
        def behave(arm, number, document):
            if arm == "l2" and document == "strong":
                return {"reply": reply_text(score=3)}
            return CONTROL(arm, number, document)
        cand, aa, control = self.selection_set(ACCEPT, control_behave=behave)
        self.assertTrue(self.gate(cand, aa, control)[0] == 0, "the gate did not write a row")
        self.assertTrue(self.verdict_rows()[-1][5] == "accept", "the candidate was not accepted")

    def test_gate_says_when_the_verdict_came_from_the_fake_reader(self):
        note = "; fake reader: says nothing about the lens"
        for name, model, fake in (("fake-reg", "fake", True), ("live-reg", "claude-x-1", False)):
            with self.subTest(model=model):
                cand = self.plan(name, "regression", "--candidate", self.candidate, model=model)
                self.run_batch(cand, ACCEPT)
                self.assertTrue(self.grade(cand)[0] == 0, "the batch was not graded")
                code, out, _err = self.gate(cand)
                self.assertTrue(code == 0, "the gate did not write a row")
                verdict = [line for line in out.splitlines() if line.startswith("verdict:")][0]
                self.assertTrue(verdict.endswith(note) == fake, "the printed verdict is wrong")
                self.assertTrue(self.verdict_rows()[-1][6].endswith(note) == fake,
                                "the ledger reason is wrong")

    def test_gate_rejects_a_lost_anchor_under_rule_d(self):
        def behave(arm, number, document):
            if arm == "l2" and document == "strong":
                return {"reply": reply_text(score=3)}
            return ACCEPT(arm, number, document)
        cand, aa, control = self.selection_set(behave)
        self.assertEqual(self.gate(cand, aa, control)[0], 0)
        row = self.verdict_rows()[-1]
        self.assertEqual(row[5], "reject")
        self.assertIn("(d)", row[6])

    def test_gate_rejects_a_flaw_the_current_lens_always_found_under_rule_e(self):
        # The current lens finds every flaw in all three trials. The candidate finds them in its
        # first trial only, so each flaw is missed in two of its three trials: rule (e). Its
        # interval is also negative, so rule (a) fails too; the test reads the reason for (e).
        current_all = arms(current=ALL, candidate=[])

        def behave(arm, number, document):
            if arm == "l2" and document == "version" and number == 5:
                return {"reply": reply_text(found=ALL, score=8)}
            return current_all(arm, number, document)
        cand, aa, control = self.selection_set(behave)
        self.assertEqual(self.gate(cand, aa, control)[0], 0)
        row = self.verdict_rows()[-1]
        self.assertEqual(row[5], "reject")
        self.assertIn("(e)", row[6])

    def test_gate_writes_no_row_when_the_aa_interval_excludes_zero(self):
        cand, _aa, control = self.selection_set(ACCEPT)
        aa_bad = self.plan("aa-bad", "selection", "--aa")
        self.run_batch(aa_bad, ACCEPT)
        self.assertEqual(self.grade(aa_bad)[0], 0)
        code, _out, err = self.gate(cand, aa_bad, control)
        self.assertEqual(code, 1)
        self.assertIn("A/A interval", err)
        self.assertFalse(os.path.exists(self.candidates))

    def test_gate_writes_no_row_when_the_control_is_not_caught(self):
        cand, aa, _control = self.selection_set(ACCEPT)
        control_bad = self.plan("control-bad", "selection", "--control", self.control)
        self.run_batch(control_bad, AA)
        self.assertEqual(self.grade(control_bad)[0], 0)
        code, _out, err = self.gate(cand, aa, control_bad)
        self.assertEqual(code, 1)
        self.assertIn("control interval", err)
        self.assertFalse(os.path.exists(self.candidates))

    def test_gate_refuses_the_tune_split(self):
        cand = self.plan("tune", "tune", "--candidate", self.candidate)
        self.run_batch(cand, ACCEPT)
        self.assertEqual(self.grade(cand)[0], 0)
        code, _out, err = self.gate(cand, self.plan("aa-t", "tune", "--aa"),
                                    self.plan("ct-t", "tune", "--control", self.control))
        self.assertEqual(code, 2)
        self.assertIn("tune", err)

    def test_gate_refuses_a_second_gate_of_one_batch(self):
        cand, aa, control = self.selection_set(ACCEPT)
        self.assertEqual(self.gate(cand, aa, control)[0], 0)
        code, _out, err = self.gate(cand, aa, control)
        self.assertEqual(code, 2)
        self.assertIn("already gated", err)
        self.assertEqual(len(self.verdict_rows()), 1)

    def test_gate_refuses_past_the_candidate_cap(self):
        cand, aa, control = self.selection_set(ACCEPT)
        with open(os.path.join(cand, "batch.json"), encoding="utf-8") as handle:
            case_set = json.load(handle)["case_set_sha256"]
        rows = ["\t".join(["old-%d" % n, LENS, "x", "y", case_set, "reject", "r"])
                for n in range(lens_eval.MAX_CANDIDATES)]
        write(self.candidates, "\t".join(lens_eval.CANDIDATE_COLUMNS) + "\n"
              + "\n".join(rows) + "\n")
        code, _out, err = self.gate(cand, aa, control)
        self.assertEqual(code, 2)
        self.assertIn("already holds", err)

    def test_gate_refuses_a_reply_changed_after_grading(self):
        cand, aa, control = self.selection_set(ACCEPT)
        write(os.path.join(cand, "c1", "reads", "l2", "5", "REPLY.txt"), reply_text(found=[]))
        code, _out, err = self.gate(cand, aa, control)
        self.assertEqual(code, 2)
        self.assertIn("differs from its row", err)
        self.assertFalse(os.path.exists(self.candidates))


class Source(unittest.TestCase):

    def test_the_grader_source_names_no_subprocess_and_no_git_call(self):
        source = read(os.path.join(REAL_ROOT, "ci", "lens_eval.py"))
        self.assertNotIn("subprocess", source)
        self.assertNotIn('"git"', source)

    def test_the_t_table_takes_the_nearest_lower_row(self):
        self.assertEqual(lens_eval.t_value(1), 12.706)
        self.assertEqual(lens_eval.t_value(35), 2.042)
        self.assertEqual(lens_eval.t_value(45), 2.021)
        self.assertEqual(lens_eval.t_value(200), 1.96)


if __name__ == "__main__":
    unittest.main()
