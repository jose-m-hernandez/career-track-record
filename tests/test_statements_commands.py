"""Rows of the same specs that run through the application commands, record --ingest, change-page and
polish. All data is invented."""

import io
import os
import shlex
import sys
import unittest
from pathlib import Path
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

from career_track_record import claims, storage, tables  # noqa: E402
from tests import test_polish  # noqa: E402
from tests.test_statements import D_NAME, D_TEXT, F_NAME, F_TEXT, HEADING  # noqa: E402
from tests.test_storage import PAGE, StorageCase  # noqa: E402

ANSWERS = "sources/answers/2026-12-22-example.md"
COUNTED = "Counted 900 shelves each week."
OWN = "your own words: "


class OnYourWord(StorageCase):
    def application(self, rows):
        app = self.started()
        self.write("record/record/unused.txt", "")
        listing = Path(self.dir, "record", "record", "claims.csv")
        listing.write_bytes(tables.data(list(claims.LAYOUT_COLUMNS), rows))
        return app

    def rows(self):
        return [["approved", "Stock Lead, Example Grocers | 2020 – 2024", "sources/cv.txt",
                 "Stock Lead, Example Grocers (2020 - 2024)", "", "", "", "", ""],
                ["approved", COUNTED, "", "", "", "", "",
                 OWN + COUNTED, ANSWERS]]

    def test_finish_version_and_build_count_lines_on_your_word(self):
        app = self.application(self.rows())
        source = self.write("resume-in.md", PAGE)
        code, out, err = self.run_cli("version", app, "resume", "--from", source,
                                      "--change", "a change")
        self.assertTrue((code) == (0), "the two values differ")
        number = PAGE.split("\n").index("- " + COUNTED) + 1
        want = ("on your word, with no document: 1 line (%d), 1 with a figure (%d)"
                % (number, number))
        self.assertTrue(want in out.splitlines(), "not as expected")
        code, out, err = self.run_cli("finish", app, "--no-letter")
        self.assertTrue((code) == (0), "the two values differ")
        lines = out.splitlines()
        self.assertTrue("resume v2: " + want in lines or "resume v1: " + want in lines, "not as expected")
        self.assertTrue(out.index("on your word") < out.index("Each Markdown file matches"), "not as expected")
        for name in os.listdir(os.path.join(app, "final")):
            data = Path(app, "final", name).read_bytes()
            self.assertTrue(b"own words" not in data and b"answers" not in data, "not as expected")

    def test_a_line_only_in_an_answers_file_is_offered_as_a_statement(self):
        app = self.application(self.rows()[:1])
        line = "Sorted the example crates by hand."
        self.write("record/" + ANSWERS, line + "\n")
        source = self.write("resume-in.md", PAGE.replace(COUNTED, line))
        code, out, err = self.run_cli("version", app, "resume", "--from", source,
                                      "--change", "a change")
        self.assertTrue((code) == (0), "the two values differ")
        names = [n for n in os.listdir(app) if "proposals" in n]
        text = "".join(Path(app, n).read_text(encoding="utf-8") for n in sorted(names))
        self.assertTrue("proposed\t%s\nstatement\t%s\t%s\n" % (line, line, ANSWERS)
                        in text, "not as expected")
        self.assertTrue("  1 line rests on a file under sources/answers/: add its label to each "
                        "statement line in " in out, "not as expected")


NOTES = "sources/notes.txt"
FIGURE = "Cut intake time by 40 percent."


class OnYourWordAtFinish(StorageCase):
    """K19, K29 and K30: what finish prints. Line 6 is the heading of K4, line 10 a list of
    skills, and line 12, when there is one, the sentence of K7."""

    def stated(self, sentence, words):
        return ["approved", sentence, "", "", "", "", "", OWN + words, F_NAME]

    def documented(self, sentence):
        return ["approved", sentence, NOTES, sentence.rstrip("."), "", "", "", "", ""]

    def finished(self, rows, figure_line=True):
        app = self.started()
        for name, text in ((F_NAME, F_TEXT), (D_NAME, D_TEXT),
                           (NOTES, "\n".join((HEADING, COUNTED, "Python, SQL")) + "\n")):
            self.write("record/" + name, text)
        Path(self.dir, "record", "record", "claims.csv").write_bytes(
            tables.data(list(claims.LAYOUT_COLUMNS), rows))
        lines = ["# Avery Quintal", "Contact: avery.quintal@example.com · +1 555 0142", "",
                 "## Experience", "", "### " + HEADING, "- " + COUNTED, "", "## Skills",
                 "Python, SQL"]
        if figure_line:
            lines += ["", FIGURE]
        resume = os.path.join(app, "resume.md")
        os.remove(resume)
        storage.add_version(resume, "\n".join(lines) + "\n", "a change")
        code, out, _err = self.run_cli("finish", app, "--no-letter")
        self.assertTrue(code == 0, "finish did not exit 0")
        self.assertTrue(any(n.endswith(".pdf") for n in os.listdir(os.path.join(app, "final"))),
                        "no file was made")
        return [line for line in out.splitlines() if "on your word" in line]

    def figure_row(self):
        return ["approved", FIGURE, D_NAME, "cut intake time", "", "", "",
                OWN + "I cut intake time by 40 percent", F_NAME]

    def test_k19_two_lines_on_statements(self):
        got = self.finished([self.stated(HEADING, HEADING), self.documented(COUNTED),
                             self.stated("Python, SQL", "Python, SQL")], figure_line=False)
        self.assertTrue(got == ["resume v1: on your word, with no document: 2 lines (6, 10), "
                                "1 with a figure (6)"], "not the line of K19")

    def test_k29_and_a_figure_on_your_word_alone(self):
        got = self.finished([self.stated(HEADING, HEADING), self.documented(COUNTED),
                             self.stated("Python, SQL", "Python, SQL"), self.figure_row()])
        self.assertTrue(got == ["resume v1: on your word, with no document: 2 lines (6, 10), "
                                "1 with a figure (6); 1 more with a figure on your word alone "
                                "(12)"], "not the line of K29")

    def test_k30_only_the_figure_on_your_word_alone(self):
        got = self.finished([self.documented(HEADING), self.documented(COUNTED),
                             self.documented("Python, SQL"), self.figure_row()])
        self.assertTrue(got == ["resume v1: on your word, with no document: 0 lines, 0 with a "
                                "figure; 1 more with a figure on your word alone (12)"],
                        "not the line of K30")


TO_FILE = ("Stopped: %s is a link, so nothing was changed. Replace the link with a copy of the "
           "file it leads to, then run upgrade again\n")
TO_NOTHING = ("Stopped: %s is a link that leads to no file, so nothing was changed. Get that file "
              "back (reconnect the drive or let the cloud folder download it), replace the link "
              "with a copy of it, then run upgrade again\n")
LAYOUT_1 = "record folder layout 1\n"
PLAN = "Upgrading %s would:\n%sNothing is moved or deleted. Run again with --yes to do it.\n"
FROM_1 = ("- add the columns own-statement and statement-file to record/claims.csv, blank in each of "
          "its 0 rows\n- change layout.txt from layout 1 to layout 2\n- add what the two columns hold "
          "to the end of README.md\n")
FROM_NONE = "- add layout.txt\n- add README.md\n- add record/\n- add applications/\n\n"
DONE_1 = "upgraded %s to layout 2; no approval changed\n"
# Follows DONE_1 when nothing is at record/roles.txt; {0} is the folder, quoted for the shell.
NO_ROLES = ("upgrade does not make record/roles.txt, which the roles command and claims "
            "--placement read; to make it, run track-record setup --folder {0}, which also makes "
            "{0} your record folder\n")
DONE_NONE = "upgraded %s to layout 2; the earlier files are still there\n"
CLAIMS = "record/claims.csv"
BOTH = ((), ("--yes",))


class UpgradeLinkedFiles(StorageCase):
    """Rows U1 to U9 of storage.md 7.1."""

    def folder(self, case, layout=None, earlier=False, claims_csv="plain", readme="plain"):
        """A new record folder. A file is "plain", "missing", "to file" or "to nothing"."""
        root = os.path.join(self.dir, case)
        folder = os.path.join(root, "record")
        os.makedirs(os.path.join(folder, "record"))
        os.mkdir(os.path.join(root, "outside"))
        if layout:
            self.write(case + "/record/layout.txt", layout)
        if earlier:
            self.write(case + "/record/claims-list.txt", "approved\tRan counts.\n")
        data = tables.data(list(claims.LIST_COLUMNS), []).decode("utf-8")
        for name, kind, text in ((CLAIMS, claims_csv, data), ("README.md", readme, "# Mine\n")):
            path = os.path.join(folder, name)
            target = os.path.join(root, "outside", os.path.basename(name))
            if kind == "plain":
                self.write(os.path.relpath(path, self.dir), text)
            elif kind != "missing":
                if kind == "to file":
                    self.write(os.path.relpath(target, self.dir), text)
                os.symlink(target, path)
        return folder

    def snapshot(self, folder):
        """Every path in the case's folders: a link's target, a file's bytes, or None."""
        found = {}
        for where, folders, files in os.walk(os.path.dirname(folder)):
            for name in folders + files:
                path = os.path.join(where, name)
                if os.path.islink(path):
                    found[path] = ("link", os.readlink(path))
                elif os.path.isfile(path):
                    found[path] = ("file", Path(path).read_bytes())
                else:
                    found[path] = None
        return found

    def refused(self, folder, message, name, runs=BOTH):
        before = self.snapshot(folder)
        for extra in runs:
            with self.subTest(folder=folder, extra=extra):
                code, out, err = self.run_cli("upgrade", "--folder", folder, *extra)
                self.assertEqual(code, 2, "not the exit status of a refusal")
                self.assertTrue(out == "", "a refusal printed on stdout")
                self.assertTrue(err == message % os.path.join(folder, name),
                                "not the line of the refusal")
                self.assertTrue(self.snapshot(folder) == before, "a refusal changed a file")

    def test_u1_layout_1_linked_claims(self):
        self.refused(self.folder("u1", LAYOUT_1, claims_csv="to file"), TO_FILE, CLAIMS, ((),))

    def test_u2_layout_1_linked_claims_with_yes(self):
        folder = self.folder("u2", LAYOUT_1, claims_csv="to file")
        self.refused(folder, TO_FILE, CLAIMS, (("--yes",),))
        self.assertTrue(Path(folder, "layout.txt").read_text(encoding="utf-8") == LAYOUT_1,
                        "layout.txt is not as before")

    def test_u3_layout_1_linked_readme(self):
        for kind, message in (("to file", TO_FILE), ("to nothing", TO_NOTHING)):
            folder = self.folder("u3 " + kind, LAYOUT_1, readme=kind)
            self.refused(folder, message, "README.md")

    def test_u4_no_layout_linked_readme(self):
        for earlier in (False, True):
            for kind, message in (("to file", TO_FILE), ("to nothing", TO_NOTHING)):
                folder = self.folder("u4 %s %s" % (earlier, kind), earlier=earlier,
                                     claims_csv="missing", readme=kind)
                self.refused(folder, message, "README.md")

    def test_u5_no_link(self):
        for number, (layout, kind) in enumerate(((LAYOUT_1, "plain"), (LAYOUT_1, "missing"),
                                                 (None, "plain"), (None, "missing"))):
            folder = self.folder("u5 %d" % number, layout, claims_csv=kind, readme=kind)
            steps, done = (FROM_1, DONE_1) if layout else (FROM_NONE, DONE_NONE)
            said = done % folder + (NO_ROLES.format(shlex.quote(folder)) if layout else "")
            for extra, printed in zip(BOTH, (PLAN % (folder, steps), said)):
                with self.subTest(layout=layout, kind=kind, extra=extra):
                    code, out, err = self.run_cli("upgrade", "--folder", folder, *extra)
                    self.assertEqual(code, 0, "upgrade did not exit 0")
                    self.assertTrue(err == "", "upgrade printed on stderr")
                    self.assertTrue(out == printed, "not the output of before")
            self.assertTrue(storage.layout_version(folder) == 2, "not at layout 2")

    def test_u6_no_layout_linked_claims(self):
        self.refused(self.folder("u6", claims_csv="to file"), TO_FILE, CLAIMS)

    def test_u7_no_layout_claims_linked_to_nothing(self):
        self.refused(self.folder("u7", claims_csv="to nothing"), TO_NOTHING, CLAIMS)

    def test_u8_earlier_list_linked_claims(self):
        for kind, message in (("to file", TO_FILE), ("to nothing", TO_NOTHING)):
            folder = self.folder("u8 " + kind, earlier=True, claims_csv=kind)
            self.refused(folder, message, CLAIMS)

    def test_u9_current_layout_is_not_looked_at(self):
        for number, (claims_csv, readme) in enumerate(
                (("to file", "plain"), ("to nothing", "plain"), ("plain", "to file"),
                 ("plain", "to nothing"))):
            folder = self.folder("u9 %d" % number, "record folder layout 2\n",
                                 claims_csv=claims_csv, readme=readme)
            before = self.snapshot(folder)
            for extra in BOTH:
                with self.subTest(claims_csv=claims_csv, readme=readme, extra=extra):
                    code, out, err = self.run_cli("upgrade", "--folder", folder, *extra)
                    self.assertEqual(code, 0, "upgrade did not exit 0")
                    self.assertTrue(out == "%s already follows layout 2; nothing to do\n" % folder,
                                    "not the line of a current folder")
                    self.assertTrue(err == "", "upgrade printed on stderr")
                    self.assertTrue(self.snapshot(folder) == before, "a current folder changed")

    def test_both_linked_names_claims_csv(self):
        folder = self.folder("both", LAYOUT_1, claims_csv="to file", readme="to nothing")
        self.refused(folder, TO_FILE, CLAIMS)


class PolishStatementOutside(test_polish.PolishCase):
    """K42: an approved entry's statement file is outside the record root."""

    def test_k42_statement_file_outside_the_record_is_not_opened(self):
        outside = self.write("outside/answers.md", "Python, SQL\n")
        rows, approvals = [], []

        def entry(sentence, source="", quote="", own="", file=""):
            rows.append(["approved", sentence, source, quote, "", "", "", own, file])
            key = claims.record_key(claims.prepare(sentence), source, quote,
                                    (own, file) if own else None)
            approvals.append(["2026-12-20", "approved", key, "x"])

        for sentence in test_polish.CA:
            # PolishCase has written this file under rec/sources/.
            name = test_polish.sha256(sentence)[:8] + ".txt"
            entry(sentence, source="sources/" + name, quote=sentence)
        entry("Python, SQL", own=OWN + "Python, SQL", file="../outside/answers.md")
        os.makedirs(self.path("rec/record"))
        for name, header, cells in (("claims.csv", claims.LAYOUT_COLUMNS, rows),
                                    ("approvals.csv", claims.RECORD_COLUMNS, approvals)):
            with open(self.path("rec/record/" + name), "wb") as handle:
                handle.write(tables.data(list(header), cells))
        opened = []

        def watch(real):
            def seen(path, *args, **kwargs):
                if not isinstance(path, int) and os.path.exists(path):
                    opened.append(os.path.samefile(path, outside))
                return real(path, *args, **kwargs)
            return seen

        with mock.patch("builtins.open", watch(open)), \
                mock.patch("io.open", watch(io.open)), \
                mock.patch.object(os, "open", watch(os.open)):
            code, out, err = self.lock(claims_list="record/claims.csv")
        self.assertTrue(opened, "the watch saw no file opened")
        self.assertTrue(not any(opened), "the file outside was opened")
        self.assertTrue(code == 2 and out == "", "lock did not exit 2")
        self.assertTrue("approved, entry #%d: statement file unverified" % len(rows) in err,
                        "not the line of K42")
        self.assertTrue(not self.exists("LOCK-A"), "a lock was written")


class PolishLock(unittest.TestCase):
    """K43: a lock covers the statement line; an entry without one hashes as before."""

    def test_k43_a_changed_label_changes_the_entry(self):
        from career_track_record import polish
        head = b"approved\tPython, SQL\n"
        line = b"statement\t%s: Python, SQL\tsources/answers/a.md\n"
        own = polish._claim_rows("c.txt", head + line % b"your own words")
        other = polish._claim_rows("c.txt", head + line % b"confirmed wording")
        self.assertTrue(len(own) == 1 and own != other, "the label is not covered")


if __name__ == "__main__":
    unittest.main()