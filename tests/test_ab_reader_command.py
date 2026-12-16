"""Tests for the reader command module (career_track_record.ab_reader_command).

They start only the Python program that runs the tests, a local program with no network."""

import os
import sys
import unittest

from tests.support.workspace import Workspace

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from career_track_record import ab_reader_command  # noqa: E402


class ReaderCommandCase(unittest.TestCase):
    def test_it_runs_the_list_in_the_folder_and_returns_the_output(self):
        with Workspace() as workspace:
            folder = str(workspace.root)
            done = ab_reader_command.run_reader_command(
                [sys.executable, "-c", "print('ok')"], folder, 30)
            self.assertEqual((done.returncode, done.stdout, done.stderr), (0, b"ok\n", b""))
            where = ab_reader_command.run_reader_command(
                [sys.executable, "-c", "import os; print(os.getcwd())"], folder, 30)
            self.assertEqual(os.path.realpath(where.stdout.decode("utf-8").strip()),
                             os.path.realpath(folder))

    def test_it_gives_the_program_no_input(self):
        with Workspace() as workspace:
            folder = str(workspace.root)
            done = ab_reader_command.run_reader_command(
                [sys.executable, "-c", "import sys; print(repr(sys.stdin.read()))"], folder, 30)
            self.assertEqual(done.stdout, b"''\n")

    def test_a_failing_program_is_returned_not_raised(self):
        with Workspace() as workspace:
            folder = str(workspace.root)
            done = ab_reader_command.run_reader_command(
                [sys.executable, "-c", "import sys; sys.exit(3)"], folder, 30)
            self.assertEqual(done.returncode, 3)

    def test_anything_but_a_list_of_strings_raises_type_error(self):
        with Workspace() as workspace:
            folder = str(workspace.root)
            for bad in ("echo hi", ("echo", "hi"), [], ["echo", 1], None, b"echo"):
                with self.subTest(bad):
                    with self.assertRaises(TypeError):
                        ab_reader_command.run_reader_command(bad, folder, 30)

    def test_a_missing_program_raises_its_error(self):
        with Workspace() as workspace:
            folder = str(workspace.root)
            missing = os.path.join(folder, "no-such-reader")
            with self.assertRaises(ab_reader_command.ReaderCommandError) as caught:
                ab_reader_command.run_reader_command([missing], folder, 30)
            self.assertEqual(caught.exception.reason, "not found")

    def test_a_timeout_raises_its_error(self):
        with Workspace() as workspace:
            folder = str(workspace.root)
            with self.assertRaises(ab_reader_command.ReaderCommandError) as caught:
                ab_reader_command.run_reader_command(
                    [sys.executable, "-c", "import time; time.sleep(10)"], folder, 0.5)
            self.assertEqual(caught.exception.reason, "timed out")

    def test_a_missing_working_folder_raises_its_error(self):
        with Workspace() as workspace:
            folder = str(workspace.root)
            with self.assertRaises(ab_reader_command.ReaderCommandError) as caught:
                ab_reader_command.run_reader_command(
                    [sys.executable, "-c", "pass"], os.path.join(folder, "gone"), 30)
            self.assertEqual(caught.exception.reason, "not found")

    def test_a_null_byte_in_the_command_or_the_folder_raises_its_error(self):
        with Workspace() as workspace:
            folder = str(workspace.root)
            cases = (("program", ["reader" + chr(0) + "name"], folder),
                     ("argument", [sys.executable, "a" + chr(0) + "b"], folder),
                     ("folder", [sys.executable, "-c", "pass"], folder + chr(0) + "x"))
            for what, args, where in cases:
                with self.subTest(what):
                    with self.assertRaises(ab_reader_command.ReaderCommandError) as caught:
                        ab_reader_command.run_reader_command(args, where, 30)
                    self.assertEqual(caught.exception.reason, "failed")


if __name__ == "__main__":
    unittest.main()
