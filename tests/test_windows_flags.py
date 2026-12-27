"""barred and a styled build open their files where the Unix-only open flags are absent, as on
Windows. All text here is invented."""

import os
import tempfile
import unittest
from unittest import mock

from career_track_record import barred, build

# Known limit: Windows is simulated by removing the flags; no CI job runs on Windows.


class WithoutUnixFlags(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        # Registered first, so it runs last: removing a folder may need the flags back.
        self.addCleanup(tmp.cleanup)
        self.folder = tmp.name
        self.list_path = self.write("list.txt", b"zzqx\n")
        self.file = self.write("file.txt", b"An invented sentence.\r\n\x1a after\n")
        for name in ("O_NONBLOCK", "O_NOFOLLOW"):
            if hasattr(os, name):
                self.addCleanup(setattr, os, name, getattr(os, name))
                delattr(os, name)

    def write(self, name, data):
        path = os.path.join(self.folder, name)
        with open(path, "wb") as handle:
            handle.write(data)
        return path

    def test_barred_reads_its_list_and_its_files(self):
        # require_regular_list, so that the list's own opener is taken as well as the file's.
        result = barred.run(list_path=self.list_path, files=[self.file], controls=["invented"],
                            min_chars=1, require_regular_list=True)
        self.assertEqual(result.exit_code, 0, result.text)
        self.assertTrue(result.text.startswith("OK"), result.text)

    def test_build_reads_a_file_byte_for_byte(self):
        self.assertEqual(build._read_open(self.file, "bold list", 1024, "1 KiB"),
                         b"An invented sentence.\r\n\x1a after\n")

    def test_build_asks_for_binary_mode_where_there_is_one(self):
        mark = 1 << 30  # stands for O_BINARY, and is taken off again before the real open
        asked, real_open = [], os.open

        def record(path, flags, *args, **kwargs):
            asked.append(flags)
            return real_open(path, flags & ~mark, *args, **kwargs)

        with mock.patch.object(os, "O_BINARY", mark, create=True), \
                mock.patch.object(os, "open", record):
            build._read_open(self.file, "font", 1024, "1 KiB")
        self.assertTrue(asked and asked[0] & mark, "binary mode was not asked for")


if __name__ == "__main__":
    unittest.main()
