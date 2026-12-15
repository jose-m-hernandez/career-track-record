"""Authorship on local histories made entirely by the tests."""

import contextlib
import io
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from career_track_record import cli, record_folder  # noqa: E402

MINE = "dana@example.com"
OTHER = "other@example.com"


class AuthorshipCase(unittest.TestCase):
    def setUp(self):
        top = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, top)
        self.repo = Path(top) / "example-app"
        self.repo.mkdir()
        self.git("init", "-q", "-b", "main")

    def git(self, *args, address=MINE):
        env = dict(PATH=os.defpath, GIT_CONFIG_NOSYSTEM="1",
                   GIT_CONFIG_GLOBAL=os.devnull, GIT_AUTHOR_NAME="dana",
                   GIT_AUTHOR_EMAIL=address, GIT_COMMITTER_NAME="dana",
                   GIT_COMMITTER_EMAIL=MINE, GIT_AUTHOR_DATE="2001-01-01T12:00:00Z")
        return subprocess.run(["git", *args], cwd=self.repo, env=env,
                              capture_output=True, check=True).stdout

    def commit(self, address, **files):
        for name, body in files.items():
            path = self.repo / name
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_bytes(body.encode())
        self.git("add", "-A")
        self.git("commit", "-qm", "edit", address=address)

    def invoke(self, *args, code=0):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            actual = cli.main(["authorship", *map(str, args)])
        self.assertTrue(actual == code, "unexpected authorship exit code")
        return out.getvalue() + err.getvalue()

    def report(self, *args, code=0):
        return self.invoke(self.repo, "--email", MINE.upper(), *args, code=code)

    def test_two_authors(self):
        self.commit(MINE, **{"a.py": "one\ntwo\n", "a.md": "doc\n", "a.json": "{}\n"})
        self.commit(OTHER, **{"a.py": "one\nthree\n"})
        self.commit(MINE, **{"a.py": "one\nnew\n"})
        text = self.report()
        for part in ("3 at HEAD, 3 non-merge, mine 2 of 3 (67%)", "rank: 1 of 2",
                     "first 2001-01-01, last 2001-01-01, by year 2001 2",
                     "added 5 of 6 (83%), deleted 1, net +4",
                     "mine 4 of 4 (100%), code 2, docs 1, data 1", "Left out", "Limits:"):
            self.assertTrue(part in text, "missing expected authorship output")
        self.assertTrue(OTHER not in text, "author identity disclosed in report")
        self.assertTrue("dana" not in text, "author identity disclosed in report")

    def test_namesake_and_mailmap_do_not_change_credit(self):
        self.commit(MINE, a="first\n")
        self.commit(OTHER, **{".mailmap": "dana <%s> <%s>\n" % (MINE, OTHER), "b": "two\n"})
        text = self.report()
        self.assertTrue("mine 1 of 2" in text, "missing expected authorship output")
        self.assertTrue("added 1 of 3" in text, "missing expected authorship output")
        self.assertTrue("mine 1 of 3" in text, "missing expected authorship output")
        self.assertTrue(OTHER in self.invoke("--list-identities", self.repo),
                        "missing expected authorship output")
        self.assertTrue("rank: 1 of 1" in self.report("--email", OTHER),
                        "missing expected authorship output")

    def test_merge_excluded(self):
        self.commit(MINE, a="one\n")
        self.git("checkout", "-qb", "side")
        self.commit(OTHER, b="two\n")
        self.git("checkout", "-q", "main")
        self.git("merge", "--no-ff", "-m", "combine", "side")
        text = self.report()
        self.assertTrue("3 at HEAD, 2 non-merge, mine 1 of 2 (50%), mine including merges 2" in text,
                        "missing expected authorship output")
        self.assertTrue("added 1 of 2" in text, "missing expected authorship output")

    def test_moved_line_and_whitespace(self):
        self.commit(OTHER, a="move\nkeep\nlast\n")
        self.commit(MINE, a=" keep\nlast\nmove\n")
        self.assertTrue("Surviving at HEAD: mine 1 of 3" in self.report(),
                        "missing expected authorship output")

    def test_whole_file_move(self):
        self.commit(OTHER, a="line\n")
        self.git("mv", "a", "b")
        self.commit(MINE)
        self.assertTrue("Surviving at HEAD: mine 1 of 1" in self.report(),
                        "missing expected authorship output")

    def test_empty_commit_and_one_unmatched_alias(self):
        self.git("commit", "--allow-empty", "-qm", "empty")
        self.assertTrue("added 0 of 0 (no share)" in self.report(), "missing expected authorship output")
        self.assertTrue("DEAD   no commit for --email number 2" in self.report("--email", OTHER, code=2),
                        "missing expected authorship output")

    def test_wrong_address(self):
        self.commit(OTHER, a="one")
        text = self.report(code=2)
        self.assertTrue("DEAD" in text, "missing expected authorship output")
        self.assertTrue("--list-identities" in text, "missing expected authorship output")
        self.assertTrue(OTHER not in text, "author identity disclosed in report")

    def test_not_repository(self):
        self.assertTrue("cannot run" in self.invoke(self.repo.parent, "--email", MINE, code=2),
                        "missing expected authorship output")

    def test_bare_repository_is_refused(self):
        self.commit(MINE, a="one\n")
        bare = self.repo.parent / "bare.git"
        subprocess.run(["git", "clone", "--bare", "-q", str(self.repo), str(bare)], check=True)
        self.assertTrue("cannot run" in self.invoke(bare, "--email", MINE, code=2),
                        "a bare repository was read")

    def test_configured_programs_do_not_run(self):
        self.commit(MINE, **{".gitattributes": "*.txt diff=sample filter=sample\n",
                            "a.txt": "sample\n"})
        marker = self.repo.parent / "marker"
        for key in ("diff.sample.textconv", "filter.sample.clean", "filter.sample.smudge",
                    "diff.external", "core.fsmonitor"):
            self.git("config", key, "touch '%s' #" % marker)
        self.assertTrue("mine 2 of 2" in self.report(), "missing expected authorship output")
        self.assertFalse(marker.exists(), "Git ran a configured program")

    def test_shallow(self):
        self.commit(MINE, a="one")
        (self.repo / ".git/shallow").write_bytes(self.git("rev-parse", "HEAD"))
        self.assertTrue("shallow" in self.report(code=2), "missing expected authorship output")

    def test_partial(self):
        self.commit(MINE, a="one")
        self.git("config", "remote.origin.promisor", "true")
        self.assertTrue("partial" in self.report(code=2), "missing expected authorship output")

    def test_exclusions_and_unusual_paths(self):
        self.commit(MINE, **{name: "skip\n" for name in (
            "package-lock.json", "vendor/a", "dist/b", "a.snap", "a.min.js", "a.svg",
            "a.zip", "bulk.csv")}, **{"binary": "a\0b", "-a\nb\tc": "keep\n"})
        text = self.report()
        self.assertTrue("added 1 of 1" in text, "missing expected authorship output")
        self.assertTrue("Surviving at HEAD: mine 1 of 1" in text, "missing expected authorship output")

    def test_failure_is_not_a_count(self):
        self.commit(MINE, a="one")
        real = record_folder.history_git

        def fail_blame(directory, verb, *args):
            if verb == "blame":
                return 1, b""
            return real(directory, verb, *args)

        with mock.patch.object(record_folder, "history_git", fail_blame):
            self.assertTrue("cannot run: Repository 1: git blame" in self.report(code=2),
                            "missing expected authorship output")

    def test_usage_and_multiple_repositories(self):
        self.commit(MINE, a="one")
        self.assertTrue("Repository 2" in self.report(self.repo), "missing expected authorship output")
        for args in ([], [self.repo], ["--email", "dana", self.repo],
                     ["--email", MINE, "--list-identities", self.repo]):
            self.assertTrue("cannot run" in self.invoke(*args, code=2),
                            "missing expected authorship output")
        self.assertTrue("--list-identities" in self.invoke("--help"),
                        "missing expected authorship output")


if __name__ == "__main__":
    unittest.main()
