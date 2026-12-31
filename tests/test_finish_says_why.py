"""`finish` gives the files to send, or says why not, and says what it changed or left behind. All
data is invented. Assertions follow the hygiene rule (ci/hygiene.py): a boolean and a fixed
message."""

import os
import sys
import unittest
from pathlib import Path
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

from career_track_record import claims, storage, tables  # noqa: E402
from tests.test_storage import PAGE, StorageCase  # noqa: E402

ROLE = "Stock Lead, Example Grocers | 2020 – 2024"
BULLET = "Counted 900 shelves each week."


class FinishCase(StorageCase):
    def application(self, page=PAGE, approved=(ROLE, BULLET)):
        """A started application whose résumé version is ``page``, with ``approved`` lines."""
        app = self.started()
        listing = Path(self.dir, "record", "record", "claims.csv")
        rows = [["approved", line, "sources/cv.txt", line, "", "", ""] for line in approved]
        listing.write_bytes(tables.data(list(claims.LIST_COLUMNS), rows))
        source = self.write("resume-in.md", page)
        code, _out, _err = self.run_cli("version", app, "resume", "--from", source,
                                        "--change", "a change")
        self.assertEqual(code, 0, "version did not exit 0")
        return app


class TemporaryFolderThatStays(FinishCase):
    def test_a_folder_that_cannot_be_deleted_is_named_and_the_files_are_kept(self):
        """A delete refused after the files were made once ended finish in a recursion error."""
        app = self.application()
        real = os.rmdir

        def rmdir(path, *args, **kwargs):
            if os.path.basename(os.fspath(path)).startswith(".finish-"):
                raise PermissionError(1, "Operation not permitted", os.fspath(path))
            return real(path, *args, **kwargs)

        with mock.patch("os.rmdir", rmdir):
            code, _out, err = self.run_cli("finish", app, "--no-letter")
        self.assertEqual(code, 0, "finish did not exit 0")
        names = os.listdir(os.path.join(app, "final"))
        left = [name for name in names if name.startswith(".finish-")]
        self.assertTrue(len(left) == 1, "the folder the test keeps is not there")
        self.assertTrue(sorted(os.path.splitext(name)[1] for name in names if name not in left)
                        == [".md", ".pdf"], "the two finished files are not in final/")
        self.assertTrue(err.count("could not delete the temporary folder") == 1 and left[0] in err,
                        "the folder is not named on one line")


class AStopSaysWhy(FinishCase):
    def test_spaces_at_the_end_of_a_line_stop_nothing(self):
        page = PAGE.replace("each week.\n", "each week.  \n   \n")
        app = self.application(page)
        code, _out, _err = self.run_cli("build", os.path.join(self.dir, "resume-in.md"),
                                        "--out", os.path.join(self.dir, "preview.pdf"))
        self.assertEqual(code, 0, "build did not exit 0")
        code, _out, _err = self.run_cli("finish", app, "--no-letter")
        self.assertEqual(code, 0, "finish did not exit 0")

    def test_an_undated_job_heading_names_the_line_and_the_next_command(self):
        app = self.application()
        page = PAGE.replace(" | 2020 – 2024", "")
        source = self.write("undated.md", page)
        code, out, err = self.run_cli("build", source, "--out",
                                      os.path.join(self.dir, "preview.pdf"))
        self.assertEqual(code, 2, "build did not exit 2")
        self.assertTrue("line 6: " in out + err and "run the same command again" in out + err,
                        "build does not name the line and the next command")
        storage.add_version(os.path.join(app, "resume.md"), page, "by hand")
        code, out, _err = self.run_cli("finish", app, "--no-letter")
        self.assertEqual(code, 1, "finish did not exit 1")
        self.assertTrue("line 6: " in out and "track-record version " in out,
                        "finish does not name the line and the next command")


class AJobHeadingWithNoBullet(FinishCase):
    def test_version_and_finish_name_the_empty_heading_only(self):
        empty = "Night Packer, Example Grocers | 2018 – 2020"
        app = self.application(PAGE + "\n### %s\n" % empty, approved=(ROLE, BULLET, empty))
        source = self.write("again.md", PAGE + "\n### %s\n\n" % empty)
        code, added, _err = self.run_cli("version", app, "resume", "--from", source,
                                         "--change", "a change")
        self.assertEqual(code, 0, "version did not exit 0")
        code, finished, _err = self.run_cli("finish", app, "--no-letter")
        self.assertEqual(code, 0, "finish did not exit 0")
        for out in (added, finished):
            said = [line for line in out.split("\n") if "no bullet under it" in line]
            self.assertTrue(len(said) == 1 and said[0].endswith(": " + empty),
                            "the empty heading is not the one heading named")


class AReplacedCharacter(FinishCase):
    def test_finish_names_the_line_whose_arrow_the_pdf_prints_otherwise(self):
        bullet = "Counted 900 shelves → restocked them."
        app = self.application(PAGE.replace(BULLET, bullet), approved=(ROLE, bullet))
        code, out, _err = self.run_cli("finish", app, "--no-letter")
        self.assertEqual(code, 0, "finish did not exit 0")
        said = [line for line in out.split("\n") if line.startswith("resume v2 in the PDF: ")]
        self.assertTrue(said == ['resume v2 in the PDF: replaced 1 arrow with "->" on line 7'],
                        "finish does not name the line it changed")


if __name__ == "__main__":
    unittest.main()
