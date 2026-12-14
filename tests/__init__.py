"""Use a clean home for tests that rely on the CLI's default config lookup."""

import os
import tempfile


# The sandbox profile tests need the real home; the rest get an empty one.
REAL_HOME = os.environ.get("HOME")
_test_home = tempfile.TemporaryDirectory(prefix="track-record-tests-")
TEST_HOME = _test_home.name
os.environ["HOME"] = TEST_HOME
os.environ.pop("CTR_CONFIG_DIR", None)
os.environ.pop("XDG_CONFIG_HOME", None)
