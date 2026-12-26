"""Pins the scanner and its test file by sha256.

Works unchanged in two layouts: the module at scripts/barred_strings.py with the
tests in tests/py/, or the module at ci/barred_strings.py with the tests in
tests/. Any edit to either pinned file must update the constants below.
"""

import hashlib
import os
import unittest

MODULE_SHA256 = "b0a5100943b32e76ec8d1ff84785a86b5d7a78270975257e216e75b6b802784c"
TEST_SHA256 = "2e75882bf1ab608a8e55ba5d3558c7aaa33756cfee33dec491095690b2933148"


def _locate():
    here = os.path.dirname(os.path.abspath(__file__))
    while True:
        for rel in ("ci/barred_strings.py", "scripts/barred_strings.py"):
            candidate = os.path.join(here, *rel.split("/"))
            if os.path.isfile(candidate):
                return candidate
        parent = os.path.dirname(here)
        if parent == here:
            raise ImportError("barred_strings.py not found above the test")
        here = parent


def _digest(path):
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


class VendoredPinTests(unittest.TestCase):
    def test_module_matches_its_pin(self):
        self.assertEqual(_digest(_locate()), MODULE_SHA256)

    def test_scanner_tests_match_their_pin(self):
        sibling = os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_barred_strings.py")
        self.assertEqual(_digest(sibling), TEST_SHA256)


if __name__ == "__main__":
    unittest.main()
