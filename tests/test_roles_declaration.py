"""``start`` and ``setup`` write the declaration that ``roles`` and ``claims --placement`` read
(docs/specs/storage.md section 2, roles.md sections 1 to 3). All data is invented."""

import os
import sys
import unittest
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

from career_track_record import claims, tables  # noqa: E402
from tests.test_storage import StorageCase  # noqa: E402

DECLARATION = (
    b"# Made by track-record. It names your tables for roles and claims --placement and says "
    b"nothing about you.\n"
    b"# To treat a heading as naming no job, add a line \"neutral-headings:\" and, indented under "
    b"it, one heading per line.\n"
    b"label: record\n"
    b"claims: claims.csv\n"
    b"facts: facts.csv\n"
    b"jobs: jobs.csv\n")
MADE = "made the file that roles and claims --placement read: "
BULLET = ("- `record/roles.txt`, written by `start` and `setup`: names your tables for the "
          "`roles` and `claims --placement` commands.\n")
JOB_LINE = "Stock Clerk, Pellmoor Kettle Company, 2021 - 2025"
BULLET_SENTENCE = "Wrote the reorder list the buyers used."
RESUME = ("Rowan Ilsley\nrowan@example.com\n\n## Experience\n\n%s\n\n- %s\n"
          % (JOB_LINE, BULLET_SENTENCE))
POSTING = "Company: Quillmark Foods\nRole: Inventory Analyst\n\n- Keep the stock counts right\n"
JOBS = "id,employer,title,start,end,note\n"
JOB_1 = "j1,Pellmoor Kettle Company,Stock Clerk,2021-03,2025-05,\n"
FACTS = ("id,job,statement,fact-date,cites,grade,recorded-date,confirmed,note,corrects,quote\n"
         "f1,j1,Kept the reorder list,,s1,,,,,,\n")


class Declared(StorageCase):
    """Runs from the test's own folder, with ``rec`` as the record folder."""

    def setUp(self):
        super().setUp()
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(self.dir)

    def start(self):
        self.write("resume.md", RESUME)
        self.write("posting.txt", POSTING)
        code, out, _err = self.run_cli("start", "--resume", "resume.md", "--posting",
                                       "posting.txt", "--folder", "rec")
        self.assertEqual(code, 0, "start did not exit 0")
        return out

    def setup_folder(self, folder="rec"):
        code, out, _err = self.run_cli("setup", "--folder", folder)
        self.assertEqual(code, 0, "setup did not exit 0")
        return out

    def said(self, *args):
        code, out, err = self.run_cli(*args)
        return code, out + err

    def table(self, name, text):
        self.write(os.path.join("rec", "record", name), text)

    def linked_claims(self):
        rows = [["approved", sentence, "", "", "", ident, "f1"]
                for ident, sentence in (("c1", JOB_LINE), ("c2", BULLET_SENTENCE))]
        Path("rec", "record", "claims.csv").write_bytes(
            tables.data(list(claims.LIST_COLUMNS), rows))

    def by_hand(self, jobs):
        """A declaration the person wrote, so these cases do not rest on ``setup``."""
        self.write("own/roles.txt", DECLARATION.decode("utf-8"))
        self.write("own/jobs.csv", JOBS + jobs)
        return os.path.join("own", "roles.txt")


class Declaration(Declared):
    def test_start_writes_declaration_exact_bytes(self):
        out = self.start()
        path = Path("rec", "record", "roles.txt")
        self.assertTrue(path.is_file(), "no declaration was written")
        self.assertTrue(path.read_bytes() == DECLARATION, "the declaration's bytes differ")
        self.assertTrue(MADE + os.path.join("rec", "record", "roles.txt") + "\n" in out,
                        "start did not say it made the file")
        readme = Path("rec", "README.md").read_text(encoding="utf-8")
        self.assertTrue(BULLET in readme, "the README lacks the bullet")

    def test_setup_writes_declaration_and_says_so_once(self):
        first = self.setup_folder()
        self.assertTrue(first.count(MADE) == 1, "the first run did not say it once")
        self.assertTrue(Path("rec", "record", "roles.txt").read_bytes() == DECLARATION,
                        "the declaration's bytes differ")
        self.assertFalse(MADE in self.setup_folder(), "a second run said it again")

    def test_declaration_in_place_is_left(self):
        os.makedirs(os.path.join("mine", "record"))
        self.write("mine/record/roles.txt", "label: own\n")
        os.makedirs(os.path.join("folder", "record", "roles.txt"))
        os.makedirs(os.path.join("link", "record"))
        target = os.path.abspath("elsewhere.txt")
        os.symlink(target, os.path.join("link", "record", "roles.txt"))
        for name in ("mine", "folder", "link"):
            with self.subTest(name):
                self.assertFalse(MADE in self.setup_folder(name), "setup said it made the file")
        own = Path("mine/record/roles.txt").read_text(encoding="utf-8")
        self.assertTrue(own == "label: own\n", "the person's own file changed")
        self.assertTrue(os.listdir("folder/record/roles.txt") == [], "the folder was written in")
        self.assertTrue(os.path.islink("link/record/roles.txt"), "the link was replaced")
        self.assertFalse(os.path.lexists(target), "the link was written through")
        # The same run does write where nothing is in the way.
        self.assertTrue(MADE in self.setup_folder("free"), "nothing was written in a free folder")

    def test_earlier_folder_and_upgrade_gain_no_declaration(self):
        self.write("old/claims-list.txt", "approved\tRan counts.\n")
        declaration = os.path.join("old", "record", "roles.txt")
        self.setup_folder("old")
        self.assertTrue(os.listdir("old") == ["claims-list.txt"], "setup changed the folder")
        self.write("resume.md", RESUME)
        self.write("posting.txt", POSTING)
        code, _out = self.said("start", "--resume", "resume.md", "--posting", "posting.txt",
                               "--folder", "old")
        self.assertEqual(code, 2, "start did not refuse an earlier folder")
        self.assertTrue(os.listdir("old") == ["claims-list.txt"], "start changed the folder")
        code, _out = self.said("upgrade", "--folder", "old", "--yes")
        self.assertEqual(code, 0, "upgrade did not exit 0")
        self.assertFalse(os.path.lexists(declaration), "upgrade wrote the declaration")
        readme = Path("old", "README.md").read_text(encoding="utf-8")
        self.assertTrue(BULLET in readme, "the upgraded README lacks the bullet")
        self.assertTrue(MADE in self.setup_folder("old"), "the next setup did not write it")
        self.assertTrue(Path(declaration).read_bytes() == DECLARATION,
                        "the declaration's bytes differ")

    def test_fresh_folder_checks_do_not_pass(self):
        self.start()
        self.write("paste.txt", "Stock Clerk\n")
        declaration = os.path.join("rec", "record", "roles.txt")
        for args in (("roles", declaration, "--check", "paste.txt"),
                     ("claims", "--placement", declaration, "resume.md")):
            with self.subTest(args[0]):
                code, out = self.said(*args)
                self.assertEqual(code, 2, "an unfilled record did not exit 2")
                self.assertTrue("cannot run: the jobs table: no whole rows" in out,
                                "the reason is not the empty jobs table")

    def test_newcomer_runs_both_checks(self):
        self.start()
        declaration = os.path.join("rec", "record", "roles.txt")
        self.table("jobs.csv", JOBS + JOB_1)
        self.write("paste.txt", "Stock Clerk\nPellmoor Kettle Company\n03/2021 - 05/2025\n")
        code, out = self.said("roles", declaration, "--check", "paste.txt")
        self.assertEqual(code, 0, "roles --check did not exit 0")
        self.assertTrue("jobs 1, entries 1, findings 0\n" in out, "the roles summary differs")
        self.linked_claims()
        code, out = self.said("claims", "--placement", declaration, "resume.md")
        self.assertEqual(code, 2, "placement with no fact did not exit 2")
        self.assertTrue("cannot run: the facts table: no whole rows" in out,
                        "the reason is not the empty facts table")
        self.table("facts.csv", FACTS)
        code, out = self.said("claims", "--placement", declaration, "resume.md")
        self.assertEqual(code, 0, "placement did not exit 0")
        self.assertTrue("found 2, under a job 2, misplaced 0, unplaced 0, shared 0, neutral 0, "
                        "unlinked 0, other lines 0\n" in out, "the placement summary differs")


class NotStated(Declared):
    def test_blank_employer_or_title_is_not_stated(self):
        declaration = self.by_hand("j1,,,2021-03,2025-05,\n")
        code, out = self.said("roles", declaration, "--form", "--out", "form.txt")
        self.assertEqual(code, 1, "a form with blank boxes did not exit 1")
        form_text = Path("form.txt").read_text(encoding="utf-8")
        self.assertTrue(form_text == "employer: NOT STATED\ntitle: NOT STATED\n"
                        "start: 03/2021\nend: 05/2025\n\n", "the form differs")
        self.write("own/facts.csv", FACTS)
        Path("own", "claims.csv").write_bytes(tables.data(
            list(claims.LIST_COLUMNS),
            [["approved", BULLET_SENTENCE, "", "", "", "c1", "f1"]]))
        for number, (employer, title) in enumerate(
                (("", "Stock Clerk"), ("Pellmoor Kettle Company", ""))):
            with self.subTest(employer=employer, title=title):
                self.write("own/jobs.csv", JOBS + "j1,%s,%s,2021-03,2025-05,\n"
                           % (employer, title))
                page = "role-%d.md" % number
                code, out = self.said("roles", declaration, "--out", page)
                self.assertEqual(code, 1, "by role did not exit 1")
                heading = Path(page).read_text(encoding="utf-8").split("\n")[0]
                self.assertTrue(heading == "## %s, %s, 2021-03 - 2025-05"
                                % (title or "NOT STATED", employer or "NOT STATED"),
                                "the heading differs")
                form = "form-%d.txt" % number
                code, out = self.said("roles", declaration, "--form", "--out", form)
                self.assertEqual(code, 1, "the form did not exit 1")

    def test_form_with_not_stated_title_is_leftover(self):
        declaration = self.by_hand(JOB_1 + "j2,Tarn Ferry Depot,,2018-01,2020-12,\n")
        code, out = self.said("roles", declaration, "--form", "--out", "form.txt")
        self.assertEqual(code, 1, "the form did not exit 1")
        code, out = self.said("roles", declaration, "--check", "form.txt")
        self.assertEqual(code, 1, "the check of the form did not exit 1")
        self.assertTrue(out == "MISSING j2\nLEFTOVER line 7: NOT STATED\n"
                        "jobs 2, entries 1, findings 2\n", "the findings differ")


if __name__ == "__main__":
    unittest.main()
