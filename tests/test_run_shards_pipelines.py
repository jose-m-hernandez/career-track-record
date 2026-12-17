"""Tests for ci/run_shards.py --pipeline, --changed and --quick. Each test builds an invented
repository in a temporary folder: a tests/pipelines.json, invented test modules and invented
src/career_track_record modules, committed in a throwaway git repository whose origin/main ref
is its first commit. Each invented module runs a distinct power-of-two number of tests, so the
merged count says which modules ran."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNNER = os.path.join(ROOT, "ci", "run_shards.py")
PATH = os.pathsep.join(["/usr/local/bin", "/usr/bin", "/bin"])
GIT = shutil.which("git", path=PATH)

MODULE = (
    "%s"
    "import unittest\n"
    "class T(unittest.TestCase):\n"
    "%s"
    "if __name__ == '__main__':\n"
    "    unittest.main()\n")

METHOD = "    def test_%d(self):\n        self.assertTrue(True)\n"

FAILING_METHOD = "    def test_planted(self):\n        self.fail('invented failure')\n"

# name: (pipeline, import lines, tests). test_barred is in the runner's SLOW table.
MODULES = {
    "test_a": ("one", "from career_track_record import alpha\n", 1),
    "test_b": ("one", "", 2),
    "test_c": ("two", "from career_track_record.beta import thing\n", 4),
    "test_d": ("three", "", 8),
    "test_barred": ("two", "", 16),
}

PIPELINES = {"one": "First.", "two": "Second.", "three": "Third."}


def module_source(imports, count, failing=False):
    methods = "".join(METHOD % n for n in range(count))
    return MODULE % (imports, methods + (FAILING_METHOD if failing else ""))


def write(folder, relative, text):
    path = os.path.join(folder, *relative.split("/"))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


def child_env(folder):
    """The environment every child gets, built from nothing: no user or system git config."""
    return {"PATH": PATH, "HOME": folder, "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": os.devnull}


def git(folder, *args):
    """Run git in the invented repository with a configuration built from nothing."""
    proc = subprocess.run([GIT, "-c", "user.name=Invented",
                           "-c", "user.email=invented@example.invalid",
                           "-c", "commit.gpgsign=false", "-c", "init.defaultBranch=main"]
                          + list(args), cwd=folder, env=child_env(folder),
                          stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, universal_newlines=True, timeout=60)
    if proc.returncode != 0:
        raise AssertionError("git %s failed in the invented repository" % args[0])


def build(folder, with_base=True):
    """Write the invented repository, commit it and point origin/main at that commit."""
    data = {"pipelines": PIPELINES,
            "modules": {name: {"pipeline": row[0], "schema": "none"}
                        for name, row in MODULES.items()}}
    write(folder, "tests/pipelines.json", json.dumps(data, indent=2) + "\n")
    write(folder, "tests/__init__.py", "")
    for name, (_pipeline, imports, count) in MODULES.items():
        write(folder, "tests/%s.py" % name, module_source(imports, count))
    write(folder, "src/career_track_record/__init__.py", "")
    write(folder, "src/career_track_record/alpha.py", "VALUE = 1\n")
    write(folder, "src/career_track_record/beta.py", "def thing():\n    return 2\n")
    write(folder, "README.md", "Invented.\n")
    git(folder, "init", "-q")
    git(folder, "add", "-A")
    git(folder, "commit", "-q", "-m", "invented")
    if with_base:
        git(folder, "update-ref", "refs/remotes/origin/main", "HEAD")


def run_runner(folder, *args):
    """Run the runner on the invented root; return the exit code and its two outputs."""
    proc = subprocess.run([sys.executable, "-B", RUNNER, "--root", folder, "--shards", "2"]
                          + list(args),
                          env=child_env(folder),
                          stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          universal_newlines=True, timeout=300)
    return proc.returncode, proc.stdout, proc.stderr


class Base(unittest.TestCase):
    def setUp(self):
        if GIT is None:
            self.skipTest("git is not installed")
        self.folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.folder, True)
        build(self.folder)


class Pipeline(Base):
    def test_an_unknown_pipeline_exits_2_and_lists_the_valid_names(self):
        code, out, err = run_runner(self.folder, "--pipeline", "nope")
        self.assertEqual(code, 2, "an unknown pipeline does not exit 2")
        self.assertTrue("no such pipeline: nope" in err, "the unknown name is not reported")
        self.assertTrue("valid pipelines: one, three, two" in err,
                        "the valid names are not listed")
        self.assertFalse("Ran " in out, "an unknown pipeline still ran tests")

    def test_a_pipeline_runs_only_its_own_modules(self):
        code, out, err = run_runner(self.folder, "--pipeline", "one")
        self.assertEqual(code, 0, "a passing pipeline does not exit 0")
        self.assertTrue("Ran 3 tests in " in out,
                        "pipeline one did not run exactly test_a and test_b")
        self.assertTrue("--pipeline one: 2 modules" in err, "the choice is not reported")

    def test_a_pipeline_cannot_be_combined_with_module_names(self):
        code, out, err = run_runner(self.folder, "--pipeline", "one", "test_d")
        self.assertEqual(code, 2, "--pipeline with a module name does not exit 2")


class Changed(Base):
    def test_a_changed_src_file_runs_the_pipelines_whose_modules_import_it(self):
        write(self.folder, "src/career_track_record/alpha.py", "VALUE = 2\n")
        code, out, err = run_runner(self.folder, "--changed")
        self.assertEqual(code, 0, "a passing changed run does not exit 0")
        self.assertTrue("Ran 3 tests in " in out, "alpha.py did not run exactly pipeline one")
        self.assertTrue("pipelines one;" in err, "the chosen pipeline is not reported")

    def test_a_from_module_import_counts_as_importing_that_module(self):
        write(self.folder, "src/career_track_record/beta.py", "def thing():\n    return 3\n")
        code, out, err = run_runner(self.folder, "--changed")
        self.assertEqual(code, 0, "a passing changed run does not exit 0")
        self.assertTrue("Ran 20 tests in " in out, "beta.py did not run exactly pipeline two")

    def test_a_changed_test_file_runs_only_its_own_module(self):
        write(self.folder, "tests/test_d.py", module_source("", 8) + "# edited\n")
        code, out, err = run_runner(self.folder, "--changed")
        self.assertEqual(code, 0, "a passing changed run does not exit 0")
        self.assertTrue("Ran 8 tests in " in out, "the changed test did not run alone")

    def test_a_committed_change_counts_too(self):
        write(self.folder, "src/career_track_record/alpha.py", "VALUE = 3\n")
        git(self.folder, "commit", "-q", "-a", "-m", "second")
        code, out, err = run_runner(self.folder, "--changed")
        self.assertEqual(code, 0, "a passing changed run does not exit 0")
        self.assertTrue("Ran 3 tests in " in out, "a committed change was not seen")

    def test_a_planted_failure_in_a_chosen_module_is_reported_as_failed(self):
        write(self.folder, "src/career_track_record/alpha.py", "VALUE = 4\n")
        write(self.folder, "tests/test_b.py", module_source("", 2, failing=True))
        code, out, err = run_runner(self.folder, "--changed")
        self.assertEqual(code, 1, "a planted failure does not exit 1")
        self.assertTrue("FAIL: test_planted (tests.test_b.T" in out,
                        "the FAIL line is not printed")
        self.assertTrue(out.rstrip("\n").endswith("FAILED (failures=1, errors=0)"),
                        "the footer does not count the planted failure")

    def test_a_change_that_maps_to_nothing_runs_the_full_suite(self):
        write(self.folder, "README.md", "Edited.\n")
        code, out, err = run_runner(self.folder, "--changed")
        self.assertEqual(code, 0, "a passing full run does not exit 0")
        self.assertTrue("Ran 31 tests in " in out, "the full suite did not run")
        self.assertTrue("running the full suite" in err, "the fallback is not reported")

    def test_no_change_at_all_runs_the_full_suite(self):
        code, out, err = run_runner(self.folder, "--changed")
        self.assertEqual(code, 0, "a passing full run does not exit 0")
        self.assertTrue("Ran 31 tests in " in out, "the full suite did not run")

    def test_quick_skips_the_slow_modules_it_chose(self):
        write(self.folder, "src/career_track_record/beta.py", "def thing():\n    return 5\n")
        code, out, err = run_runner(self.folder, "--changed", "--quick")
        self.assertEqual(code, 0, "a passing quick run does not exit 0")
        self.assertTrue("Ran 4 tests in " in out, "--quick did not skip test_barred")
        self.assertTrue("skipping 1 slow modules: test_barred" in err,
                        "the skip is not reported")

    def test_quick_without_changed_exits_2(self):
        code, out, err = run_runner(self.folder, "--quick")
        self.assertEqual(code, 2, "--quick without --changed does not exit 2")
        self.assertFalse("Ran " in out, "--quick without --changed still ran tests")

    def test_changed_without_an_origin_main_ref_exits_2(self):
        git(self.folder, "update-ref", "-d", "refs/remotes/origin/main")
        code, out, err = run_runner(self.folder, "--changed")
        self.assertEqual(code, 2, "a missing origin/main does not exit 2")
        self.assertTrue("git diff against origin/main failed" in err,
                        "the git failure is not named")


if __name__ == "__main__":
    unittest.main()
