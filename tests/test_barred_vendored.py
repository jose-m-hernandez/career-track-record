"""Pins the scanner and its test file by sha256.

Works unchanged in two layouts: the module at scripts/barred_strings.py with the
tests in tests/py/, or the module at ci/barred_strings.py with the tests in
tests/. Any edit to either pinned file must update the constants below.
"""

import hashlib
import os
import unittest

MODULE_SHA256 = "7c9a98d82bc37ed6752682a2b46bcc783a8d4a6b3b225d372ee03509889b12b4"
TEST_SHA256 = "601be00b70175a6958cff0973a1bda606763fd44938391fabfcb0895f24d6ceb"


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
