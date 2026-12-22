"""The committed case-study folder is what scripts/make_showcase.py builds today.

The script runs once, with a marker config in the caller's home that would change the output
of build and claims if a child process read it."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from tests.support.cli import child_environment

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "make_showcase.py"
COMMITTED = ROOT / "examples" / "showcase" / "pat-example"
MACHINE_PATHS = ("/Users/", "/private/", "/tmp/", "/var/folders/")
NOT_COUNTED = "NOT COUNTED (fake readers; scores invented)"
# Built by the script and left out of git, since it is not UTF-8 text (.gitignore).
PDF = "pdf/resume.pdf"
# Built by the script and left out of git too (.gitignore): a scanner reads its key hash as a secret.
RUN_LOG = "panel/run-log.txt"
REFUSED = "unlisted: Led the move of the society's survey maps into flat storage."


def files(folder):
    return {path.relative_to(folder).as_posix(): path.read_bytes()
            for path in sorted(folder.rglob("*")) if path.is_file()}


def marker_config(home):
    """A usable config under `home` whose claims list approves nothing in the case study."""
    record = home / "record"
    record.mkdir()
    (record / "claims-list.txt").write_text("approved\tAn invented marker sentence.\n",
                                            encoding="utf-8")
    folder = home / ".config" / "track-record"
    folder.mkdir(parents=True)
    (folder / "config.json").write_text(
        json.dumps({"config-version": 1, "record-folder": str(record)}), encoding="utf-8")
    return folder


class Showcase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp).resolve()
            config = marker_config(home)
            env = child_environment(home)
            env["XDG_CONFIG_HOME"] = str(home / ".config")
            env["CTR_CONFIG_DIR"] = str(config)
            done = subprocess.run([sys.executable, str(SCRIPT), "--out", str(home / "out")],
                                  env=env, stdin=subprocess.DEVNULL, capture_output=True,
                                  timeout=60)
            cls.status = done.returncode
            cls.built = files(home / "out")
        cls.pdf = cls.built.pop(PDF, b"")
        cls.run_log = cls.built.pop(RUN_LOG, b"")
        cls.committed = files(COMMITTED)
        # A rebuild in this checkout leaves the untracked PDF in the folder.
        cls.committed.pop(PDF, None)
        cls.committed.pop(RUN_LOG, None)

    def test_the_script_builds(self):
        code = self.status
        self.assertEqual(code, 0, "make_showcase.py did not build")

    def test_the_committed_folder_is_what_the_script_builds(self):
        with self.subTest(missing_or_extra=sorted(set(self.built) ^ set(self.committed))):
            self.assertTrue(set(self.built) == set(self.committed),
                            "the built and committed folders hold different files")
        for name in sorted(set(self.built) & set(self.committed)):
            with self.subTest(file=name):
                self.assertTrue(self.built[name] == self.committed[name],
                                "a committed file differs from the built one")

    def test_the_build_still_writes_the_run_log(self):
        self.assertTrue(self.run_log.strip(), "make_showcase.py wrote no run log")

    def test_the_build_makes_the_pdf_and_its_checks_pass(self):
        self.assertTrue(self.pdf.startswith(b"%PDF-"), "the build made no PDF")
        checks = self.built["pdf/checks.txt"].decode("utf-8")
        for line in ("parse:\nOK    pdf/resume.pdf\n", "page-budget:\nOK    pdf/resume.pdf:",
                     "\nexit status: 0\n"):
            with self.subTest(line=line):
                self.assertTrue(line in checks, "a check of the PDF did not pass")

    def test_no_committed_file_names_a_machine_path(self):
        self.assertTrue(bool(self.committed), "the committed folder is empty")
        for name, data in self.committed.items():
            for mark in MACHINE_PATHS:
                with self.subTest(file=name, mark=mark):
                    self.assertTrue(mark.encode("ascii") not in data,
                                    "a committed file holds a machine path")

    def test_the_refusal_and_the_label_are_there(self):
        refusal = self.committed["claim-check/v1.txt"].decode("utf-8")
        self.assertTrue(REFUSED in refusal and "exit status: 1" in refusal,
                        "the claim check's refusal is missing")
        for text in (self.committed["panel/README.md"].decode("utf-8"),
                     (ROOT / "docs" / "showcase.md").read_text(encoding="utf-8")):
            self.assertTrue(NOT_COUNTED in text, "the panel is not labelled as not counted")


if __name__ == "__main__":
    unittest.main()
