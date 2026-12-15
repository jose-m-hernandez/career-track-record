"""Invented dependency snapshots for track-record gather fleet."""

import contextlib
import gzip
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from career_track_record import cli, gather_fleet  # noqa: E402

PREFIX = "@example-scope/lib-"


def usage(repo, spec, file="package.json"):
    return {"repo": repo, "spec": spec, "file": file}


class Fleet(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.twice = [usage("app-two", "~2.9.4"), usage("app-two", "~2.9.4", "web/package.json")]
        packages = {
            PREFIX + "core": {"latest": "3.1.0", "usage": [
                usage("app-one", "^3.1.0"), *self.twice, usage("core-lib", "3.1.0")]},
            PREFIX + "ui": {"latest": "1.4.0", "usage": [
                usage("app-one", ">=1.2.0"), usage("app-three", "1.4.0")]},
            PREFIX + "only-core": {"usage": [usage("core-lib", "0.1.0")]},
            "@other-scope/thing": {"usage": [usage("app-nine", "9.0.0")]},
        }
        self.a = self.root / "a.json"
        self.a.write_bytes(json.dumps({"packages": {"node": packages}}).encode())

    def command(self, *args, file="a.json", prefix=PREFIX):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = cli.main(["gather", "fleet", str(self.root / file), "--prefix", prefix,
                             *args], {})
        return code, out.getvalue(), err.getvalue()

    def refused(self, reason, *args, **kwargs):
        code, out, err = self.command(*args, **kwargs)
        self.assertEqual(code, 2, "expected a refusal")
        self.assertTrue(not out and reason in err, "missing refusal reason or printed a report")
        if reason[0] != "-":
            self.assertTrue(kwargs.get("file", "a.json") in err, "missing file name")

    def test_node_usage(self):
        code, out, err = self.command()
        self.assertEqual(code, 0, "shape A failed")
        self.assertTrue(not err and "node (shape A)" in out, "missing ecosystem")
        self.assertTrue("matched 3 packages, 7 declaration rows, 4 DISTINCT declaring repos" in out,
                        "wrong totals")
        for line in ("core    repos 3 | version majors 2-3", "ui    repos 2 | version majors 1-1",
                     "only-core    repos 1 | version majors 0-0"):
            self.assertTrue("  " + PREFIX + line in out.splitlines(), "wrong package summary")

    def test_exclude_and_list(self):
        code, out, err = self.command("--exclude-repo", "core-lib", "--list")
        self.assertEqual(code, 0, "exclusion failed")
        self.assertTrue("matched 2 packages, 5 declaration rows, 3 DISTINCT" in out, "wrong totals")
        self.assertTrue("declaring repos: app-one, app-three, app-two" in out, "wrong list")
        self.assertTrue("no declaring repo left after exclusion: " + PREFIX + "only-core" in out
                        and "repos 0" not in out, "empty package counted")

    def test_gzip(self):
        data = gzip.compress(self.a.read_bytes())
        (self.root / "a.json.gz").write_bytes(data)
        code, out, err = self.command(file="a.json.gz")
        self.assertEqual(code, 0, "gzip failed")
        self.assertTrue("matched 3 packages, 7 declaration rows, 4 DISTINCT" in out, "wrong totals")
        self.assertTrue("sha256 %s   bytes %d" % (hashlib.sha256(data).hexdigest(), len(data))
                        in out, "wrong compressed file identity")

    def test_repo_map_and_list(self):
        data = {PREFIX + "core": {"app-one": ["pkgs/app/^3.1.0"],
                                  "app-two": ["pkgs/a/~2.9.4", "pkgs/b/~2.9.4"],
                                  "core-lib": ["3.1.0"]},
                PREFIX + "ui": ["app-one", "app-three"], "@other-scope/thing": {"app-nine": ["x/9.0.0"]}}
        (self.root / "b.json").write_bytes(json.dumps(data).encode())
        code, out, err = self.command("--exclude-repo", "core-lib", "--list", file="b.json")
        self.assertEqual(code, 0, "shape B failed")
        self.assertTrue("matched 2 packages, 5 declaration rows, 3 DISTINCT" in out, "wrong totals")
        self.assertTrue("core    repos 2 | version majors 2-3" in out, "wrong version range")
        self.assertTrue("  " + PREFIX + "ui    repos 2" in out.splitlines(), "invented range")
        self.assertTrue("declaring repos: app-one, app-three, app-two" in out, "wrong list")

    def test_all_excluded(self):
        code, out, err = self.command("--exclude-repo", "core-lib", prefix=PREFIX + "only")
        self.assertEqual(code, 1, "empty result looked successful")
        self.assertTrue("no declaring repo left after exclusion" in out and "0 declaration" not in out,
                        "missing empty result")

    def test_no_match(self):
        self.refused("matched no package", prefix="@nomatch/")

    def test_array(self):
        self.a.write_bytes(b"[1]")
        self.refused("not a JSON object")

    def test_invalid_json(self):
        self.a.write_bytes(b"{bad")
        self.refused("not valid JSON")

    def test_missing_file(self):
        self.refused("no such file", file="missing.json")

    def test_empty_prefix(self):
        self.refused("--prefix", prefix="")

    def test_invalid_date(self):
        self.refused("--snapshot-date", "--snapshot-date", "2026-13-40")

    def test_undeclared_date(self):
        code, out, err = self.command()
        self.assertEqual(code, 0, "optional date required")
        self.assertTrue("snapshot date: not declared" in out.splitlines()[0], "missing date status")
        self.assertTrue("snapshot date not declared" in out.split("claim this supports:")[-1],
                        "claim lost date status")

    def test_two_files_one_repo(self):
        data = {"packages": {"node": {PREFIX + "core": {"usage": self.twice}}}}
        self.a.write_bytes(json.dumps(data).encode())
        code, out, err = self.command()
        self.assertEqual(code, 0, "duplicate declarations failed")
        self.assertTrue("2 declaration rows, 1 DISTINCT" in out, "counted files as repos")

    def test_claim(self):
        code, out, err = self.command("--snapshot-date", "2026-01-01", "--exclude-repo", "core-lib")
        self.assertEqual(code, 0, "dated count failed")
        claim = ('claim this supports: "3 repos declare a package starting @example-scope/lib- '
                 'in a.json (snapshot date 2026-01-01), excluding core-lib"')
        self.assertTrue(claim in out.splitlines(), "claim changed its scope")

    def test_control_must_count_two(self):
        original = gather_fleet._count
        seen = []

        def miscount(path, prefix, excluded):
            result = original(path, prefix, excluded)
            seen.append(len(result[2]))
            result[2].clear()
            return result

        with mock.patch.object(gather_fleet, "_count", side_effect=miscount):
            code, out, err = self.command()
        self.assertEqual(code, 2, "failed control accepted")
        self.assertTrue(seen == [2] and out.startswith("DEAD   fleet:") and not err,
                        "did not stop after the planted count failed")


if __name__ == "__main__":
    unittest.main()
