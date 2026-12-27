"""Tests for `ci/lens_eval.py plan` and `hash`: each refusal, with a control that the same inputs
plan; the layout of a candidate batch and an A/A batch; the case hash; and an end-to-end run of a
fake batch through its run.sh. All data is invented: the case files are copies of the peer-engineer
lens folder, and the work lines and candidate edits are written here. No live reader starts. The
end-to-end runs use the fake reader, in a child process whose environment is built by name, with a
new empty HOME. Every test works in a scratch folder and a copy of the eval tree."""

import contextlib
import datetime
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from ci import lens_eval
from career_track_record import panel

REAL_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REAL_EVALS = os.path.join(REAL_ROOT, "tests", "lens-evals")
REAL_LENS = os.path.join(REAL_ROOT, "examples", "lenses", "peer-engineer.lens.txt")
LENS = "peer-engineer"
LIVE = "claude-haiku-5-5"
# One planted line of the peer-engineer key, quoted from its draft: a candidate that holds it
# holds case text.
CASE_TEXT = "Leveraged cutting-edge AI, blockchain and cloud-native synergies"
WORK = ["- Invented work line %d: wrote a test for the parser." % number for number in range(1, 9)]


def read(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


def set_sha(hashes):
    return hashlib.sha256("".join("%s\n" % h for h in sorted(hashes)).encode("ascii")).hexdigest()


class Tree(unittest.TestCase):
    """A copy of the eval tree and the shipped lens, under a scratch folder. ROOT, EVALS,
    LENS_DIR and the three history paths point at the copy for each test."""

    def setUp(self):
        self.scratch = tempfile.mkdtemp(prefix="lens-plan-")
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
        self.lens_text = read(REAL_LENS)
        patch = mock.patch.multiple(
            lens_eval, ROOT=self.root, EVALS=self.evals, LENS_DIR=self.lens_dir,
            CASES_TSV=os.path.join(self.evals, "cases.tsv"),
            TRIALS_TSV=os.path.join(self.evals, "trials.tsv"),
            CANDIDATES_TSV=os.path.join(self.evals, "candidates.tsv"),
            TEST_PLANS_TSV=os.path.join(self.evals, "test-plans.tsv"))
        patch.start()
        self.addCleanup(patch.stop)
        self.batches = os.path.join(self.scratch, "batches")
        os.makedirs(self.batches)
        self.write_cases([("-", "regression", "-", self.lens_folder)])

    def write_cases(self, rows):
        """Write cases.tsv from (id, split, checked_by, folder), or a fifth item for a stated hash."""
        lines = ["\t".join(lens_eval.CASE_HEADER)]
        for row in rows:
            ident, split, checked, folder = row[:4]
            sha = row[4] if len(row) > 4 else lens_eval.case_hash(folder)
            lines.append("\t".join([LENS, ident, split, checked, sha]))
        write(os.path.join(self.evals, "cases.tsv"), "\n".join(lines) + "\n")

    def make_case(self, folder, work=True):
        """A case folder under cases/: copies of the five files, with work lines added to the draft
        so that R3 (a work line for each key) holds."""
        os.makedirs(folder)
        for name in lens_eval.CASE_FILES:
            shutil.copy(os.path.join(self.lens_folder, name), os.path.join(folder, name))
        if work:
            draft = read(os.path.join(folder, "draft.txt"))
            if not draft.endswith("\n"):
                draft += "\n"
            write(os.path.join(folder, "draft.txt"), draft + "\n".join(WORK) + "\n")
        return folder

    def argv(self, batch, *extra, ceiling="14", model="fake", effort="low"):
        args = ["--lens", LENS, "--batch", batch, "--model", model, "--effort", effort]
        if ceiling is not None:
            args += ["--ceiling", ceiling]
        return args + list(extra)

    def plan(self, argv):
        out, err = io.StringIO(), io.StringIO()
        code = lens_eval.main(["plan"] + argv, out=out, err=err)
        return code, out.getvalue(), err.getvalue()

    def candidate_copies(self):
        folder = os.path.join(self.evals, "candidates")
        return sorted(os.listdir(folder)) if os.path.isdir(folder) else []

    def refused(self, *extra, phrase, batch=None, ceiling="14", model="fake", **kwargs):
        """The plan is refused with exit 2, one line that says the phrase, and nothing written:
        no new batch folder, no new candidate copy. A folder the test made first is left as it
        was."""
        batch = batch or os.path.join(self.batches, "batch")
        # A folder that already exists is the refusal's own case, so record it before the plan.
        before = os.path.lexists(batch)
        kept = self.candidate_copies()
        code, out, err = self.plan(self.argv(batch, *extra, ceiling=ceiling, model=model,
                                             **kwargs))
        self.assertTrue(code == 2, "a refused plan does not exit 2")
        self.assertTrue(phrase in err, "the refusal does not say why")
        self.assertTrue(err.count("\n") == 1, "the refusal is not one line")
        self.assertTrue(out == "", "a refused plan printed a batch")
        self.assertTrue(os.path.lexists(batch) == before,
                        "a refused plan changed whether the batch folder exists")
        if before:
            self.assertTrue(os.listdir(batch) == [], "a refused plan wrote into the batch folder")
        self.assertTrue(self.candidate_copies() == kept, "a refused plan wrote a candidate copy")

    def allowed(self, *extra, batch=None, ceiling="14", model="fake", **kwargs):
        """The control: the same inputs with the fault removed, which plans."""
        batch = batch or os.path.join(self.batches, "batch")
        code, out, err = self.plan(self.argv(batch, *extra, ceiling=ceiling, model=model,
                                             **kwargs))
        self.assertTrue(code == 0, "the control plan was refused")
        self.assertTrue(os.path.isfile(os.path.join(batch, "batch.json")),
                        "the control wrote no batch.json")
        return batch

    def candidate(self, name, text):
        path = os.path.join(self.scratch, name)
        write(path, text)
        return path

    def good_edit(self):
        """The shipped lens with one line changed: one round of edit."""
        lines = self.lens_text.splitlines()
        first = [i for i, line in enumerate(lines) if line.strip()][0]
        lines[first] += " Name the figure the claim rests on."
        return "\n".join(lines) + "\n"

    def non_empty(self):
        lines = self.lens_text.splitlines()
        return lines, [i for i, line in enumerate(lines) if line.strip()]


class Refusals(Tree):
    def test_no_ceiling_is_refused(self):
        self.refused("--aa", phrase="--ceiling", ceiling=None)
        self.allowed("--aa")

    def test_starts_over_the_ceiling_are_refused(self):
        # A fake case plans 2 x (3 + 2 x 2) = 14 starts.
        self.refused("--aa", phrase="over the ceiling", ceiling="13")
        self.allowed("--aa", ceiling="14")

    def test_a_candidate_identical_to_the_shipped_lens_is_refused(self):
        same = self.candidate("same.lens.txt", self.lens_text)
        self.refused("--candidate", same, phrase="identical")
        self.allowed("--candidate", self.candidate("edit.lens.txt", self.good_edit()))

    def test_a_candidate_that_changes_more_than_half_is_refused(self):
        lines = ["an unrelated line %d" % number for number in range(40)]
        self.refused("--candidate", self.candidate("rewrite.lens.txt", "\n".join(lines) + "\n"),
                     phrase="more than half")
        self.allowed("--candidate", self.candidate("edit.lens.txt", self.good_edit()))

    def test_a_candidate_with_two_changes_is_refused(self):
        lines, marks = self.non_empty()
        lines[marks[0]] += " Two."
        lines[marks[-1]] += " Two."
        self.refused("--candidate", self.candidate("two.lens.txt", "\n".join(lines) + "\n"),
                     phrase="makes 2 changes")
        self.allowed("--candidate", self.candidate("edit.lens.txt", self.good_edit()))

    def test_a_candidate_longer_than_the_limit_is_refused(self):
        lines, marks = self.non_empty()
        lines[marks[0]] += " " + "x" * (lens_eval.MAX_ADDED + 50)
        self.refused("--candidate", self.candidate("long.lens.txt", "\n".join(lines) + "\n"),
                     phrase="longer than the shipped lens")
        self.allowed("--candidate", self.candidate("edit.lens.txt", self.good_edit()))

    def test_a_candidate_holding_case_text_is_refused(self):
        lines = self.lens_text.splitlines()
        lines.append(CASE_TEXT)
        self.refused("--candidate", self.candidate("case.lens.txt", "\n".join(lines) + "\n"),
                     phrase="case text")
        self.allowed("--candidate", self.candidate("edit.lens.txt", self.good_edit()))

    def test_a_case_folder_outside_the_eval_tree_is_refused(self):
        outside = self.make_case(os.path.join(self.scratch, "elsewhere"))
        os.makedirs(os.path.join(self.lens_folder, "cases"))
        os.symlink(outside, os.path.join(self.lens_folder, "cases", "c2"))
        self.write_cases([("c2", "tune", "-", os.path.join(self.lens_folder, "cases", "c2"))])
        self.refused("--aa", "--split", "tune", phrase="not a folder inside")
        real = self.make_case(os.path.join(self.lens_folder, "cases", "c1"))
        self.write_cases([("c1", "tune", "-", real)])
        self.allowed("--aa", "--split", "tune")

    def test_a_case_whose_hash_differs_from_its_row_is_refused(self):
        self.write_cases([("-", "regression", "-", self.lens_folder, "0" * 64)])
        self.refused("--aa", phrase="differs from its hash in cases.tsv")
        self.write_cases([("-", "regression", "-", self.lens_folder)])
        self.allowed("--aa")

    def test_a_case_that_does_not_load_is_refused(self):
        key = [line for line in read(os.path.join(self.lens_folder, "key.txt")).splitlines()
               if line.startswith("F")]
        write(os.path.join(self.lens_folder, "key.txt"), "\n".join(key[:2]) + "\n")
        self.write_cases([("-", "regression", "-", self.lens_folder)])
        self.refused("--aa", phrase="planted flaws")
        shutil.copy(os.path.join(REAL_EVALS, LENS, "key.txt"),
                    os.path.join(self.lens_folder, "key.txt"))
        self.write_cases([("-", "regression", "-", self.lens_folder)])
        self.allowed("--aa")

    def test_split_test_without_release_is_refused(self):
        self.write_cases([("-", "test", "alex", self.lens_folder)])
        self.refused("--aa", "--split", "test", phrase="needs --release")
        self.allowed("--aa", "--split", "test", "--release")

    def test_a_test_row_nobody_checked_is_refused(self):
        self.write_cases([("-", "test", "-", self.lens_folder)])
        self.refused("--aa", "--split", "test", "--release", phrase="has no checked_by")
        self.write_cases([("-", "test", "alex", self.lens_folder)])
        self.allowed("--aa", "--split", "test", "--release")

    def test_a_test_set_already_read_in_trials_is_refused(self):
        self.write_cases([("-", "test", "alex", self.lens_folder)])
        trials = os.path.join(self.evals, "trials.tsv")
        digest = lens_eval.case_hash(self.lens_folder)
        write(trials, "lens\tsplit\tcase_sha256\n%s\ttest\t%s\n" % (LENS, digest))
        self.refused("--aa", "--split", "test", "--release", phrase="read once")
        os.remove(trials)
        self.allowed("--aa", "--split", "test", "--release")

    def test_a_fake_reader_trial_does_not_use_up_the_test_set(self):
        self.write_cases([("-", "test", "alex", self.lens_folder)])
        trials = os.path.join(self.evals, "trials.tsv")
        row = "%s\ttest\t%s\t" % (LENS, lens_eval.case_hash(self.lens_folder))
        header = "lens\tsplit\tcase_sha256\tmodel\n"
        # The live row sits after a fake one, so a fake row does not hide it.
        write(trials, header + row + "fake\n" + row + "m-1\n")
        self.refused("--aa", "--split", "test", "--release", phrase="read once")
        write(trials, header + row + "fake\n")
        self.allowed("--aa", "--split", "test", "--release")

    def test_a_second_live_test_plan_of_the_same_set_is_refused(self):
        # The first plan's batch is never run, and its row still blocks the set.
        self.write_cases([("-", "test", "alex", self.lens_folder)])
        path = os.path.join(self.evals, "test-plans.tsv")
        first = self.allowed("--aa", "--split", "test", "--release", model=LIVE, ceiling="15")
        rows = read(path).splitlines()
        self.assertTrue(rows[0] == "\t".join(lens_eval.TEST_PLAN_COLUMNS),
                        "test-plans.tsv does not have the plan's header")
        self.assertTrue(len(rows) == 2, "a live test plan did not write one row per case")
        lens, digest, model, batch, day, kind, lens_sha, effort = rows[1].split("\t")
        with open(os.path.join(first, "batch.json"), encoding="utf-8") as handle:
            self.assertTrue(batch == json.load(handle)["batch"], "the row names another batch")
        self.assertTrue((lens, digest, model) == (LENS, lens_eval.case_hash(self.lens_folder), LIVE),
                        "the row does not name the lens, the case hash and the model")
        self.assertTrue(kind == "aa", "the row does not name the batch kind")
        self.assertTrue((lens_sha, effort) == (self.lens_sha(), "low"),
                        "the row does not name the shipped lens's hash and the effort")
        datetime.datetime.strptime(day, "%Y-%m-%d")
        self.refused("--aa", "--split", "test", "--release", model=LIVE, ceiling="15",
                     batch=os.path.join(self.batches, "second"), phrase="planned once")
        self.assertTrue(len(read(path).splitlines()) == 2, "a refused plan wrote a row")

    def test_a_test_plan_row_with_no_final_newline_is_not_glued_to_the_next(self):
        # A row a person left with no final newline: the next live plan's row must start its own
        # line, or the set it names reads as unplanned and can be planned again.
        path = os.path.join(self.evals, "test-plans.tsv")
        self.write_cases([("-", "test", "alex", self.lens_folder)])
        self.allowed("--aa", "--split", "test", "--release", model=LIVE, ceiling="15")
        write(path, read(path).rstrip("\n"))
        self.assertFalse(read(path).endswith("\n"), "the ledger still ends in a newline")
        second = self.make_case(os.path.join(self.lens_folder, "cases", "c2"))
        self.write_cases([("c2", "test", "alex", second)])
        self.allowed("--aa", "--split", "test", "--release", model=LIVE, ceiling="15",
                     batch=os.path.join(self.batches, "second"))
        self.assertTrue(len(read(path).splitlines()) == 3,
                        "the second plan's row was not written on a line of its own")
        self.refused("--aa", "--split", "test", "--release", model=LIVE, ceiling="15",
                     batch=os.path.join(self.batches, "third"), phrase="planned once")

    def live_test(self, name):
        """The keywords of a live test plan into the batch folder `name`; one case costs 15."""
        return {"batch": os.path.join(self.batches, name), "model": LIVE, "ceiling": "15"}

    def ledger(self):
        return read(os.path.join(self.evals, "test-plans.tsv")).splitlines()[1:]

    def shipped_lens(self):
        return os.path.join(self.lens_dir, LENS + ".lens.txt")

    def lens_sha(self):
        with open(self.shipped_lens(), "rb") as handle:
            return hashlib.sha256(handle.read()).hexdigest()

    def test_the_three_kinds_of_one_live_test_run_plan_in_turn_and_none_twice(self):
        # gate needs all three batches, and none is graded until all three are planned.
        self.write_cases([("-", "test", "alex", self.lens_folder)])
        ways = (("--candidate", self.candidate("edit.lens.txt", self.good_edit())), ("--aa",),
                ("--control", self.candidate("control.lens.txt", self.lens_text)))
        for number, way in enumerate(ways):
            self.allowed(*way, "--split", "test", "--release", **self.live_test("run%d" % number))
        self.assertTrue([row.split("\t")[5] for row in self.ledger()]
                        == ["candidate", "aa", "control"],
                        "the rows do not name the three batch kinds")
        for number, way in enumerate(ways):
            self.refused(*way, "--split", "test", "--release", phrase="planned once",
                         **self.live_test("again%d" % number))
        self.assertTrue(len(self.ledger()) == 3, "a refused plan wrote a row")

    def test_another_model_does_not_join_a_live_test_run(self):
        self.write_cases([("-", "test", "alex", self.lens_folder)])
        self.allowed("--aa", "--split", "test", "--release", **self.live_test("aa"))
        control = self.candidate("control.lens.txt", self.lens_text)
        other = dict(self.live_test("other"), model="claude-sonnet-5-6")
        self.refused("--control", control, "--split", "test", "--release", phrase="planned once",
                     **other)
        self.allowed("--control", control, "--split", "test", "--release",
                     **self.live_test("same"))

    def test_another_case_set_sharing_a_case_does_not_join_a_live_test_run(self):
        second = self.make_case(os.path.join(self.lens_folder, "cases", "c2"))
        third = self.make_case(os.path.join(self.lens_folder, "cases", "c3"))
        write(os.path.join(third, "draft.txt"),
              read(os.path.join(third, "draft.txt")) + "- One more invented work line.\n")
        one = ("-", "test", "alex", self.lens_folder)
        two = ("c2", "test", "alex", second)
        self.write_cases([one, two])
        self.allowed("--aa", "--split", "test", "--release",
                     **dict(self.live_test("aa"), ceiling="30"))
        control = self.candidate("control.lens.txt", self.lens_text)
        # Fewer cases than the first batch, then more: each shares a case with it.
        for name, rows in (("fewer", [one]), ("more", [one, two, ("c3", "test", "alex", third)])):
            self.write_cases(rows)
            self.refused("--control", control, "--split", "test", "--release",
                         phrase="planned once", **dict(self.live_test(name), ceiling="45"))
        self.write_cases([one, two])
        self.allowed("--control", control, "--split", "test", "--release",
                     **dict(self.live_test("same"), ceiling="30"))

    def test_no_more_of_a_live_test_run_is_planned_once_one_batch_is_graded(self):
        self.write_cases([("-", "test", "alex", self.lens_folder)])
        self.allowed("--aa", "--split", "test", "--release", **self.live_test("aa"))
        trials = os.path.join(self.evals, "trials.tsv")
        write(trials, "lens\tsplit\tcase_sha256\tmodel\n%s\ttest\t%s\t%s\n"
              % (LENS, lens_eval.case_hash(self.lens_folder), LIVE))
        control = self.candidate("control.lens.txt", self.lens_text)
        self.refused("--control", control, "--split", "test", "--release", phrase="read once",
                     **self.live_test("control"))
        os.remove(trials)
        self.allowed("--control", control, "--split", "test", "--release",
                     **self.live_test("control"))

    def test_a_test_plan_file_or_row_with_no_kind_is_refused_and_not_read_as_free(self):
        self.write_cases([("-", "test", "alex", self.lens_folder)])
        path = os.path.join(self.evals, "test-plans.tsv")
        old = "lens\tcase_sha256\tmodel\tbatch\tdate\n"
        new = "\t".join(lens_eval.TEST_PLAN_COLUMNS) + "\n"
        row = "\t".join([LENS, lens_eval.case_hash(self.lens_folder), LIVE, "earlier",
                         "2026-01-01"])
        same = "%s\tlow" % self.lens_sha()
        # A file with no kind column, with and without a row for this set; then, with the
        # column, a row that stops short of it, one that leaves it empty, one that names no kind.
        for text in (old, old + row + "\n", new + row + "\n", new + row + "\t\t%s\n" % same,
                     new + row + "\tother\t%s\n" % same):
            write(path, text)
            self.refused("--aa", "--split", "test", "--release", phrase="planned once",
                         **self.live_test("aa"))
            self.assertTrue(read(path) == text, "a refused plan changed test-plans.tsv")
        # The same row with another batch's kind is this run's other batch.
        write(path, new + row + "\tcontrol\t%s\n" % same)
        self.allowed("--aa", "--split", "test", "--release", **self.live_test("aa"))

    def test_a_test_plan_row_with_no_lens_hash_or_effort_is_refused(self):
        self.write_cases([("-", "test", "alex", self.lens_folder)])
        path = os.path.join(self.evals, "test-plans.tsv")
        kind_only = "lens\tcase_sha256\tmodel\tbatch\tdate\tkind\n"
        new = "\t".join(lens_eval.TEST_PLAN_COLUMNS) + "\n"
        row = "\t".join([LENS, lens_eval.case_hash(self.lens_folder), LIVE, "earlier",
                         "2026-01-01", "control"])
        sha = self.lens_sha()
        # A file that stops at kind; then rows that stop short, or leave one of the two empty.
        for text in (kind_only + row + "\n", new + row + "\n", new + row + "\t%s\n" % sha,
                     new + row + "\t%s\t\n" % sha, new + row + "\t\tlow\n"):
            write(path, text)
            self.refused("--aa", "--split", "test", "--release", phrase="planned once",
                         **self.live_test("aa"))
            self.assertTrue(read(path) == text, "a refused plan changed test-plans.tsv")
        write(path, new + row + "\t%s\tlow\n" % sha)
        self.allowed("--aa", "--split", "test", "--release", **self.live_test("aa"))

    def test_an_edited_shipped_lens_does_not_join_a_live_test_run(self):
        # The A/A batch measures the noise of the lens the candidate is compared with, so an
        # edit between two plans would measure it on another prompt.
        self.write_cases([("-", "test", "alex", self.lens_folder)])
        self.allowed("--aa", "--split", "test", "--release", **self.live_test("aa"))
        control = self.candidate("control.lens.txt", self.lens_text)
        write(self.shipped_lens(), self.lens_text + "An invented later line.\n")
        self.refused("--control", control, "--split", "test", "--release", phrase="planned once",
                     **self.live_test("edited"))
        write(self.shipped_lens(), self.lens_text)
        self.allowed("--control", control, "--split", "test", "--release",
                     **self.live_test("same"))

    def test_another_effort_does_not_join_a_live_test_run(self):
        self.write_cases([("-", "test", "alex", self.lens_folder)])
        self.allowed("--aa", "--split", "test", "--release", **self.live_test("aa"))
        control = self.candidate("control.lens.txt", self.lens_text)
        self.refused("--control", control, "--split", "test", "--release", phrase="planned once",
                     effort="high", **self.live_test("other"))
        self.allowed("--control", control, "--split", "test", "--release",
                     **self.live_test("same"))

    def test_a_test_plan_header_in_another_order_is_refused_with_the_planned_once_line(self):
        self.write_cases([("-", "test", "alex", self.lens_folder)])
        path = os.path.join(self.evals, "test-plans.tsv")
        columns = list(lens_eval.TEST_PLAN_COLUMNS)
        columns[-2], columns[-1] = columns[-1], columns[-2]
        text = "\t".join(columns) + "\n"
        write(path, text)
        self.refused("--aa", "--split", "test", "--release", **self.live_test("aa"),
                     phrase="lens_eval: plan refused: test-plans.tsv: its header is not the one "
                            "this command writes; a test set is planned once")
        self.assertTrue(read(path) == text, "a refused plan changed test-plans.tsv")
        write(path, "\t".join(lens_eval.TEST_PLAN_COLUMNS) + "\n")
        self.allowed("--aa", "--split", "test", "--release", **self.live_test("aa"))

    def test_a_fake_plan_and_a_tune_plan_pass_and_write_no_row(self):
        self.write_cases([("-", "test", "alex", self.lens_folder),
                          ("c1", "tune", "-", self.make_case(os.path.join(self.lens_folder,
                                                                          "cases", "c1")))])
        path = os.path.join(self.evals, "test-plans.tsv")
        self.allowed("--aa", "--split", "test", "--release", model=LIVE, ceiling="15")
        before = read(path)
        self.allowed("--aa", "--split", "test", "--release", batch=os.path.join(self.batches, "f"))
        self.allowed("--aa", "--split", "tune", model=LIVE, ceiling="15",
                     batch=os.path.join(self.batches, "t"))
        self.assertTrue(read(path) == before, "a fake or tune plan changed test-plans.tsv")

    def test_a_refused_live_test_plan_writes_no_row(self):
        path = os.path.join(self.evals, "test-plans.tsv")
        self.write_cases([("-", "test", "-", self.lens_folder)])
        self.refused("--aa", "--split", "test", "--release", model=LIVE, ceiling="15",
                     phrase="has no checked_by")
        self.write_cases([("-", "test", "alex", self.lens_folder)])
        self.refused("--aa", "--split", "test", "--release", model=LIVE, ceiling="14",
                     phrase="over the ceiling")
        self.assertTrue(not os.path.exists(path), "a refused live test plan wrote test-plans.tsv")

    def test_a_candidate_set_with_ten_candidates_is_refused(self):
        digest = set_sha([lens_eval.case_hash(self.lens_folder)])
        history = os.path.join(self.evals, "candidates.tsv")
        rows = "".join("%s\n" % digest for _ in range(lens_eval.MAX_CANDIDATES))
        write(history, "case_set_sha256\n" + rows)
        edit = self.candidate("edit.lens.txt", self.good_edit())
        self.refused("--candidate", edit, phrase="already holds 10 candidates")
        write(history, "case_set_sha256\n" + rows[:-len(digest) - 1])
        self.allowed("--candidate", edit)

    def test_a_batch_folder_that_exists_is_refused(self):
        batch = os.path.join(self.batches, "batch")
        os.makedirs(batch)
        self.refused("--aa", phrase="already exists", batch=batch)
        self.allowed("--aa", batch=os.path.join(self.batches, "other"))

    def test_a_batch_folder_inside_the_repository_is_refused(self):
        self.refused("--aa", phrase="inside the repository",
                     batch=os.path.join(self.root, "batch"))
        self.allowed("--aa")


class Layout(Tree):
    def test_a_candidate_batch_has_its_files_and_a_plan_the_panel_parses(self):
        edit = self.candidate("edit.lens.txt", self.good_edit())
        batch = self.allowed("--candidate", edit)
        case = os.path.join(batch, LENS)
        for name in ("posting.txt", "draft.txt", "strong-anchor.txt", "weak-anchor.txt",
                     "plan.txt", "lenses/current.lens.txt", "lenses/candidate.lens.txt"):
            self.assertTrue(os.path.isfile(os.path.join(case, name)), "a case file is missing")
        self.assertTrue(os.path.isfile(os.path.join(batch, "run.sh")), "run.sh is missing")
        self.assertTrue(read(os.path.join(case, "lenses", "candidate.lens.txt")) == read(edit),
                        "the candidate copy in the batch is not the candidate")
        digest = hashlib.sha256(read(edit).encode("utf-8")).hexdigest()
        copy = os.path.join(self.evals, "candidates", digest + ".lens.txt")
        self.assertTrue(os.path.isfile(copy), "the candidate was not kept under candidates/")
        with open(os.path.join(batch, "batch.json"), encoding="utf-8") as handle:
            manifest = json.load(handle)
        self.assertTrue(manifest["kind"] == "candidate", "batch.json does not say candidate")
        self.assertTrue(manifest["candidate_sha256"] != manifest["lens_sha256"],
                        "a candidate batch shows the shipped lens's hash")
        self.assertTrue(manifest["planned_starts"] == 14, "the planned starts are not 14")
        self.assertTrue(manifest["cases"][0]["id"] == "-", "the lens row is not id -")
        parsed = panel.parse(os.path.join(case, "plan.txt"))
        self.assertTrue(len(parsed.lenses) == 2, "the plan does not hold two lenses")

    def test_an_aa_batch_names_the_shipped_lens_twice_and_has_no_candidate_file(self):
        batch = self.allowed("--aa")
        case = os.path.join(batch, LENS)
        self.assertTrue(not os.path.exists(os.path.join(case, "lenses", "candidate.lens.txt")),
                        "an A/A batch has a candidate file")
        plan = read(os.path.join(case, "plan.txt"))
        self.assertTrue(plan.count("lenses/current.lens.txt") == 2,
                        "an A/A plan does not name the shipped lens for both arms")
        with open(os.path.join(batch, "batch.json"), encoding="utf-8") as handle:
            manifest = json.load(handle)
        self.assertTrue(manifest["kind"] == "aa", "batch.json does not say aa")
        self.assertTrue(manifest["candidate_sha256"] == manifest["lens_sha256"],
                        "an A/A batch's candidate hash is not the lens hash")

    def test_a_live_plan_names_the_reader_and_its_model_and_effort(self):
        batch = self.allowed("--aa", model="claude-haiku-5-5", effort="high", ceiling="15")
        plan = read(os.path.join(batch, LENS, "plan.txt"))
        self.assertTrue("--model claude-haiku-5-5 --effort high | cost 1" in plan,
                        "the live reader line does not pin the model and effort")
        self.assertTrue("spend-ceiling: 15" in plan, "the live plan's ceiling is not 15")

    def test_the_hash_command_prints_the_case_hash(self):
        out = io.StringIO()
        code = lens_eval.main(["hash", self.lens_folder], out=out, err=io.StringIO())
        self.assertTrue(code == 0, "hash of a case folder did not exit 0")
        self.assertTrue(out.getvalue() == lens_eval.case_hash(self.lens_folder) + "\n",
                        "hash does not print the case hash")

    def test_case_hash_changes_when_any_one_case_file_changes(self):
        before = lens_eval.case_hash(self.lens_folder)
        self.assertTrue(before == lens_eval.case_hash(self.lens_folder),
                        "the case hash is not stable")
        for name in lens_eval.CASE_FILES:
            copy = os.path.join(self.scratch, "copy-" + name)
            shutil.copytree(self.lens_folder, copy)
            write(os.path.join(copy, name), read(os.path.join(copy, name)) + "\n")
            self.assertTrue(lens_eval.case_hash(copy) != before,
                            "the case hash did not change with one file")

    def test_plan_help_exits_zero(self):
        with contextlib.redirect_stdout(io.StringIO()):
            code = lens_eval.main(["plan", "--help"], out=io.StringIO(), err=io.StringIO())
        self.assertTrue(code == 0, "plan --help did not exit 0")


class RunScript(Tree):
    def child_env(self, bin_dir, home):
        """The child's environment, built by name: a PATH with a python3 of this interpreter
        first, a new empty HOME, and no bytecode written into the source tree."""
        return {"PATH": os.pathsep.join([bin_dir, "/usr/bin", "/bin"]), "HOME": home,
                "PYTHONDONTWRITEBYTECODE": "1"}

    def fixture_bin(self):
        bin_dir = os.path.join(self.scratch, "bin")
        os.makedirs(bin_dir)
        os.symlink(sys.executable, os.path.join(bin_dir, "python3"))
        return bin_dir

    def test_a_live_run_sh_refuses_to_start_without_an_author(self):
        batch = self.allowed("--aa", model="claude-haiku-5-5", effort="high", ceiling="15")
        home = os.path.join(self.scratch, "home")
        os.makedirs(home)
        env = self.child_env(self.fixture_bin(), home)
        run = subprocess.run(["sh", os.path.join(batch, "run.sh")], cwd=self.scratch, env=env,
                             stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE, timeout=120)
        self.assertTrue(run.returncode == 2, "run.sh without an author did not exit 2")
        self.assertTrue(not os.path.exists(os.path.join(batch, LENS, "reads")),
                        "run.sh started a read without an author")

    def test_fake_candidate_and_aa_batches_run_end_to_end_from_another_folder(self):
        edit = self.candidate("edit.lens.txt", self.good_edit())
        bin_dir = self.fixture_bin()
        for kind, extra in (("candidate", ["--candidate", edit]), ("aa", ["--aa"])):
            batch = self.allowed(*extra, batch=os.path.join(self.batches, kind))
            home = os.path.join(self.scratch, "home-" + kind)
            os.makedirs(home)
            run = subprocess.run(["sh", os.path.join(batch, "run.sh")], cwd=home,
                                 env=self.child_env(bin_dir, home), stdin=subprocess.DEVNULL,
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=600)
            self.assertTrue(run.returncode == 0, "run.sh of a fake batch did not exit 0")
            case = os.path.join(batch, LENS)
            self.assertTrue(os.path.isfile(os.path.join(case, "run-log.txt")),
                            "a fake batch wrote no run-log.txt")
            for arm in ("l1", "l2"):
                reply = os.path.join(case, "reads", arm, "1", "REPLY.txt")
                self.assertTrue(os.path.isfile(reply), "a lens arm wrote no REPLY.txt")


if __name__ == "__main__":
    unittest.main()
