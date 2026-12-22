"""Tests for tests/support: run_cli_subprocess gives its child an environment built from nothing.

Each test plants names in this process's environment, runs a real child through
run_cli_subprocess and looks at the environment the child was started with. All names and
values are invented.
"""

import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from tests import TEST_HOME  # noqa: E402
from tests.support import cli as support_cli  # noqa: E402

PLANTED = "CTR_TEST_SUPPORT_PLANTED"
EXPECTED_NAMES = {"PATH", "HOME", "PYTHONPATH", "PYTHONDONTWRITEBYTECODE", "LANG", "LC_ALL"}


class ChildEnvironmentCase(unittest.TestCase):
    def run_child(self, planted):
        """Run `--help` in a real child with planted names; return (code, child env, seen)."""
        seen = {}
        real_run = subprocess.run

        def recording_run(command, *args, **kwargs):
            env = kwargs["env"]
            seen["home_is_a_folder"] = os.path.isdir(env["HOME"])
            return real_run(command, *args, **kwargs)

        with mock.patch.dict("os.environ", planted), \
                mock.patch.object(support_cli.subprocess, "run", side_effect=recording_run) as spy:
            code, _out, _err = support_cli.run_cli_subprocess(["--help"])
        return code, dict(spy.call_args.kwargs["env"]), seen

    def test_a_planted_variable_is_absent_from_the_child(self):
        code, env, _seen = self.run_child({PLANTED: "planted value", "LC_CTYPE": "C"})
        self.assertEqual(code, 0, "the child did not exit 0")
        self.assertTrue(PLANTED not in env, "a planted variable reached the child")
        self.assertTrue("LC_CTYPE" not in env, "a planted locale variable reached the child")
        self.assertTrue(set(env) == EXPECTED_NAMES, "the child has names beyond the fixed set")

    def test_home_is_a_temporary_folder(self):
        real_home = os.path.expanduser("~")
        code, env, seen = self.run_child({"HOME": os.path.join(ROOT, "not-a-home")})
        home = env["HOME"]
        self.assertEqual(code, 0, "the child did not exit 0")
        self.assertTrue(home != real_home, "the child's HOME is this process's HOME")
        self.assertTrue(home != os.path.join(ROOT, "not-a-home"),
                        "the planted HOME reached the child")
        temporary = os.path.realpath(tempfile.gettempdir())
        self.assertTrue(os.path.realpath(home).startswith(temporary + os.sep),
                        "the child's HOME is not under the temporary folder")
        self.assertTrue(seen["home_is_a_folder"], "the child's HOME did not exist during the run")
        self.assertFalse(os.path.exists(home), "the child's HOME is left behind after the run")

    def test_the_locale_is_fixed(self):
        code, env, _seen = self.run_child({"LANG": "C", "LC_ALL": "C"})
        self.assertEqual(code, 0, "the child did not exit 0")
        self.assertTrue(env["LANG"] == support_cli.LOCALE, "LANG is not the fixed locale")
        self.assertTrue(env["LC_ALL"] == support_cli.LOCALE, "LC_ALL is not the fixed locale")
        self.assertTrue(support_cli.LOCALE.endswith(".UTF-8"), "the fixed locale is not UTF-8")
        _code, other, _seen = self.run_child({"LANG": "en_US.ISO-8859-1", "LC_ALL": "POSIX"})
        self.assertTrue((other["LANG"], other["LC_ALL"]) == (env["LANG"], env["LC_ALL"]),
                        "the child's locale follows this process's locale")


class SuiteHomeCase(unittest.TestCase):
    """Children see the suite's empty home, not this machine's config. This module sorts after
    the modules that change HOME for their own run, so a change left behind shows here."""

    def child_config_path(self, **kwargs):
        probe = "from career_track_record import config; print(config.config_path())"
        proc = subprocess.run([sys.executable, "-B", "-c", probe], capture_output=True,
                              text=True, cwd=os.path.join(ROOT, "src"), **kwargs)
        code = proc.returncode
        self.assertEqual(code, 0, "the child did not exit 0")
        return proc.stdout.strip()

    def test_a_child_that_inherits_the_environment_reads_under_the_suite_home(self):
        path = self.child_config_path()
        self.assertTrue(path.startswith(TEST_HOME + os.sep),
                        "an inheriting child's config is outside the suite's home")

    def test_a_child_of_the_helper_environment_reads_under_its_own_home(self):
        with tempfile.TemporaryDirectory() as home:
            path = self.child_config_path(env=support_cli.child_environment(home))
        self.assertTrue(path.startswith(home + os.sep),
                        "a helper child's config is outside its home")


class EmptyEnvironmentCase(unittest.TestCase):
    """An emptied environment must not fall back to the real home through the account database."""

    def test_config_path_stays_inside_the_empty_home_and_opens_nothing_under_the_real_home(self):
        from career_track_record import config

        real_home = os.path.expanduser("~")
        opened = []
        real_open = open

        def recording_open(file, *args, **kwargs):
            opened.append(str(file))
            return real_open(file, *args, **kwargs)

        with support_cli.empty_environment() as home:
            with mock.patch("builtins.open", recording_open):
                path = config.config_path()
                support_cli.run_cli(["barred", "--help"])
        self.assertTrue(path.startswith(home + os.sep), "config_path leaves the empty home")
        self.assertTrue(not [p for p in opened if p.startswith(real_home + os.sep)],
                        "a file under the real home was opened")


if __name__ == "__main__":
    unittest.main()
