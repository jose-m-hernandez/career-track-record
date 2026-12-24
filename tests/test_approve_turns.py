"""Approving takes the lock of the folder that holds the claims list (storage spec 5.1). The
write is replaced by a probe, so no approval is recorded here. All data is invented."""

import os
import shutil
import tempfile
import unittest
from unittest import mock

from career_track_record import approve, claims, series, storage

FCNTL = series._fcntl()


def held(directory):
    """Whether someone holds the lock of ``directory``."""
    handle = os.open(directory, os.O_RDONLY)
    try:
        try:
            FCNTL.flock(handle, FCNTL.LOCK_EX | FCNTL.LOCK_NB)
        except OSError:
            return True
        return False
    finally:
        os.close(handle)


@unittest.skipIf(FCNTL is None, "this computer has no flock")
class ApprovingTakesTurns(unittest.TestCase):
    def setUp(self):
        self.folder = os.path.realpath(tempfile.mkdtemp(prefix="ctr-turns-"))
        self.addCleanup(shutil.rmtree, self.folder, True)
        self.record = os.path.join(self.folder, "record")
        os.mkdir(self.record)
        with open(os.path.join(self.folder, "layout.txt"), "w", encoding="utf-8") as handle:
            handle.write(storage.LAYOUT_TEXT)
        self.seen = []

    def probe(self, *_args):
        self.seen.append(held(self.record))

    def decide(self):
        item = approve._Offered("counted shelves", "Counted shelves.", "", "", None)
        listing = approve._Listed("", "x", [item], set(), None)
        with mock.patch.object(approve, "_listing", return_value=listing), \
                mock.patch.object(approve, "_offer", return_value=((), "")), \
                mock.patch.object(approve, "_write", self.probe):
            approve._decide("unused", self.folder, "x", None, ["1"], {})

    def test_deciding_holds_the_lock_while_it_writes(self):
        self.decide()
        self.assertTrue(self.seen == [True], "the lock was not held at the write")
        self.assertFalse(held(self.record), "the lock was kept")

    def test_withdrawing_holds_the_lock_from_reading_the_list_to_writing(self):
        entries = ([(1, "approved", "counted shelves")], [], {1: "Counted shelves."}, {1: ""},
                   {}, None)

        def read(_folder):
            self.probe()
            return entries

        with mock.patch.object(approve, "_claims_list", read), \
                mock.patch.object(approve, "_write", self.probe), \
                mock.patch.object(claims, "record_key", return_value="k"):
            approve._withdraw(self.folder, "1", {})
        self.assertTrue(self.seen == [True, True], "the lock was not held at both")
        self.assertFalse(held(self.record), "the lock was kept")

    def test_a_folder_that_is_not_there_is_not_made(self):
        os.rmdir(self.record)
        with approve._turn(self.folder):
            pass
        self.assertFalse(os.path.exists(self.record), "a folder was made")


if __name__ == "__main__":
    unittest.main()
