"""note --evidence with a quoted "~": it is the home folder. All data is invented.

Apart from test_trail.py because importing tests.support puts a module under ci/hygiene.py's
assertion rule (R3), which that module's older assertions do not meet. It can move back when
they do.
"""

import hashlib
import unittest
from pathlib import Path

from tests import test_trail
from tests.support.cli import empty_environment


class QuotedTilde(test_trail.TrailCase):
    def test_a_quoted_tilde_is_the_home_folder(self):
        app = self.started()
        home = Path(self.dir, "home")
        home.mkdir()
        data = b"invented evidence\n"
        (home / "evidence.txt").write_bytes(data)
        with empty_environment({"HOME": str(home)}):
            code, _out, _err = self.run_cli("note", app, "--kind", "check", "--what", "Read it",
                                            "--evidence", "~/evidence.txt")
        self.assertEqual(code, 0, "note did not exit 0")
        row = test_trail.trail.read(app)[-1]
        self.assertTrue(row["evidence"] == str(home / "evidence.txt"),
                        "the kept path is not the file in the home folder")
        self.assertTrue(row["sha256"] == hashlib.sha256(data).hexdigest(),
                        "the kept sha256 is not the file's")


if __name__ == "__main__":
    unittest.main()
