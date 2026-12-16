"""Tests for ci/run_shards.py: the merged result of passing, failing and crashing modules.
Every test module it runs here is invented and written into a temporary folder."""

import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNNER = os.path.join(ROOT, "ci", "run_shards.py")

PASSING = (
    "import unittest\n"
    "class T(unittest.TestCase):\n"
    "%s"
    "if __name__ == '__main__':\n"
    "    unittest.main()\n")

METHOD = "    def test_%d(self):\n        self.assertTrue(True)\n"

FAILING = (
    "import unittest\n"
    "class T(unittest.TestCase):\n"
    "    def test_good(self):\n"
    "        self.assertTrue(True)\n"
    "    def test_bad(self):\n"
    "        self.fail('invented failure')\n")

CRASHING = "import os\nos._exit(3)\n"


def passing(count):
    return PASSING % "".join(METHOD % n for n in range(count))


def run_runner(modules, *args):
    """Run the runner on a temporary root holding the invented modules; return the exit code
    and its two outputs."""
    with tempfile.TemporaryDirectory() as folder:
        os.mkdir(os.path.join(folder, "tests"))
        for name, source in modules.items():
            with open(os.path.join(folder, "tests", name + ".py"), "w", encoding="utf-8") as handle:
                handle.write(source)
        proc = subprocess.run(
            [sys.executable, "-B", RUNNER, "--root", folder] + list(args),
            env={"PATH": "/usr/bin:/bin"}, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, universal_newlines=True, timeout=120)
    return proc.returncode, proc.stdout, proc.stderr


class Merge(unittest.TestCase):
    def test_two_passing_modules_give_one_summed_ok(self):
        code, out, err = run_runner({"test_a": passing(2), "test_b": passing(3)}, "--shards", "2")
        self.assertEqual(code, 0, "two passing modules do not exit 0")
        self.assertTrue("Ran 5 tests in " in out, "the footer does not hold the summed count")
        self.assertTrue(out.rstrip("\n").endswith("\n\nOK"), "the footer does not end in OK")
        self.assertTrue(err.count("ok\n") == 2, "not one progress line per module")

    def test_a_failing_module_keeps_its_fail_line_and_exits_1(self):
        code, out, err = run_runner({"test_a": passing(2), "test_bad": FAILING}, "--shards", "2")
        self.assertEqual(code, 1, "a failing module does not exit 1")
        self.assertTrue("FAIL: test_bad (tests.test_bad.T" in out,
                        "the FAIL line is not printed verbatim")
        self.assertTrue("Ran 4 tests in " in out, "the footer does not hold the summed count")
        self.assertTrue(out.rstrip("\n").endswith("FAILED (failures=1, errors=0)"),
                        "the footer does not count one failure")

    def test_a_crashed_worker_is_one_error_and_the_others_still_run(self):
        code, out, err = run_runner({"test_a": passing(2), "test_crash": CRASHING}, "--shards", "1")
        self.assertEqual(code, 1, "a crashed worker does not exit 1")
        self.assertTrue("ERROR: test_crash did not finish" in out,
                        "the crashed module is not named")
        self.assertTrue("Ran 2 tests in " in out, "the other module did not run")
        self.assertTrue(out.rstrip("\n").endswith("FAILED (failures=0, errors=1)"),
                        "the crash is not counted as one error")


class Refusal(unittest.TestCase):
    def test_a_test_file_the_glob_would_skip_is_refused_with_exit_2(self):
        code, out, err = run_runner({"test_ok": passing(1), "testing_x": passing(1)})
        self.assertEqual(code, 2, "a test file the glob misses does not exit 2")
        self.assertTrue("tests/testing_x.py" in err, "the skipped file is not named")
        self.assertFalse("Ran " in out, "a refused tree still ran the tests")


if __name__ == "__main__":
    unittest.main()
