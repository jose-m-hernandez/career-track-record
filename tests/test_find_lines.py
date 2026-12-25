"""Tests for ``track-record find-lines``: the known answers of docs/specs/find-lines.md section 10,
one test each, on invented data."""

import contextlib
import hashlib
import io
import os
import tempfile
import unittest

from career_track_record import claims, cli, storage, tables

A = "2026-01-10-sample-co-engineer"
B = "2026-01-12-other-co-lead"
ONE = "Led a team of six engineers at Example Corp."
TWO = "Shipped the Example importer in 2021."
THREE = "Joined Example Corp. in 2019."
FOUR = "Built an end-to-end import pipeline."
CLAIMS = (("approved", ONE), ("approved", TWO), ("approved", THREE), ("approved", FOUR),
          ("proposed", "Cut import times by forty percent."),
          ("refused", "Increased revenue tenfold."))


def page(*bullets):
    return ("# Pat Example\nContact: pat@example.com\n\n## Experience\n\n"
            + "".join("- %s\n" % b for b in bullets))


def build_record(folder):
    """The record folder of spec section 10."""
    storage.write_new_or_replace(os.path.join(folder, storage.LAYOUT_FILE),
                                 storage.LAYOUT_TEXT.encode("utf-8"))
    rows = [[status, sentence, "", "", "", "", ""] for status, sentence in CLAIMS]
    storage.write_new_or_replace(os.path.join(folder, storage.CLAIMS_CSV),
                                 tables.data(list(claims.LIST_COLUMNS), rows))
    for name, versions in ((A, (page(TWO, FOUR), page(FOUR))), (B, (page(TWO),))):
        app = os.path.join(folder, "applications", name)
        storage.write_new_or_replace(os.path.join(app, "posting.md"), b"# Invented posting\n")
        for text in versions:
            storage.add_version(os.path.join(app, "resume.md"), text, "invented")


def hashes(folder):
    found = {}
    for root, _dirs, files in os.walk(folder):
        for name in files:
            path = os.path.join(root, name)
            with open(path, "rb") as handle:
                found[os.path.relpath(path, folder)] = hashlib.sha256(handle.read()).hexdigest()
    return found


class FindLinesCase(unittest.TestCase):
    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.record = os.path.join(holder.name, "record-folder")
        build_record(self.record)

    def find(self, *args):
        """(exit status, standard output lines, standard error) of one run."""
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = cli.main(["find-lines", "--folder", self.record] + list(args), {})
        return code, out.getvalue().splitlines(), err.getvalue()

    def path(self, *parts):
        return os.path.join(self.record, "applications", *parts)

    def check(self, args, expected, status=0):
        code, out, err = self.find(*args)
        self.assertEqual(out, expected)
        self.assertEqual(err, "")
        self.assertEqual(code, status)

    def cannot(self, *args):
        code, out, err = self.find(*args)
        self.assertEqual(code, 2)
        self.assertEqual(out, [])
        self.assertEqual(len(err.splitlines()), 1)
        self.assertTrue(err.startswith("cannot run: "), err)

    def edit_b(self):
        with open(self.path(B, "resume.md"), "rb") as handle:
            data = handle.read()
        with open(self.path(B, "resume.md"), "wb") as handle:
            handle.write(data.replace(b"importer in 2021", b"importer in 2022"))

    def test_10_1_prefix(self):
        self.check(["--word", "import*"], [
            "2 of 4 approved lines hold: import*", "",
            "#2  " + TWO, "    %s: resume v1" % A, "    %s: resume v1" % B,
            "#4  " + FOUR, "    %s: resume v1, v2" % A])

    ONLY_FOUR = ["#4  " + FOUR, "    %s: resume v1, v2" % A]

    def test_10_2_whole_word(self):
        self.check(["--word", "import"],
                   ["1 of 4 approved lines hold: import", ""] + self.ONLY_FOUR)

    def test_10_3_capitals(self):
        self.check(["--word", "IMPORT"],
                   ["1 of 4 approved lines hold: IMPORT", ""] + self.ONLY_FOUR)

    def test_10_4_two_words(self):
        self.check(["--word", "engineers", "--word", "importer"], [
            "2 of 4 approved lines hold: engineers, importer", "",
            "#1  " + ONE, "    not used in a saved version",
            "#2  " + TWO, "    %s: resume v1" % A, "    %s: resume v1" % B])

    def test_10_5_phrase(self):
        self.check(["--word", "example corp"], [
            "2 of 4 approved lines hold: example corp", "",
            "#1  " + ONE, "    not used in a saved version",
            "#3  " + THREE, "    not used in a saved version"])

    def test_10_6_refused_is_not_searched(self):
        self.check(["--word", "revenue"], ["0 of 4 approved lines hold: revenue"])

    def test_10_7_withdrawn(self):
        key = claims.record_key(claims.prepare(FOUR), "", "")
        storage.write_new_or_replace(
            os.path.join(self.record, storage.APPROVALS_CSV),
            tables.data(list(claims.RECORD_COLUMNS), [["2026-01-20", "withdrawn", key, ""]]))
        self.check(["--word", "import"], ["0 of 3 approved lines hold: import"])

    def test_10_8_not_in(self):
        self.check(["--word", "import*", "--not-in", A], [
            "1 of 4 approved lines hold: import*",
            "left out, already in %s resume v2: 1" % A, "",
            "#2  " + TWO, "    %s: resume v1" % A, "    %s: resume v1" % B])

    def test_10_9_edited_version_is_not_shown_as_unused(self):
        self.edit_b()
        self.check(["--word", "import*"], [
            "2 of 4 approved lines hold: import*", "",
            "#2  " + TWO, "    %s: resume v1" % A,
            "#4  " + FOUR, "    %s: resume v1, v2" % A,
            "could not read: %s/resume.md" % B], status=1)

    def test_10_10_not_used_in_a_version_that_could_be_read(self):
        self.edit_b()
        self.check(["--word", "engineers"], [
            "1 of 4 approved lines hold: engineers", "",
            "#1  " + ONE, "    not used in a version that could be read",
            "could not read: %s/resume.md" % B], status=1)

    def test_10_11_two_sentences_use_both(self):
        storage.add_version(self.path(B, "resume.md"), page(TWO + " " + FOUR), "invented")
        self.check(["--word", "import*"], [
            "2 of 4 approved lines hold: import*", "",
            "#2  " + TWO, "    %s: resume v1" % A, "    %s: resume v1, v2" % B,
            "#4  " + FOUR, "    %s: resume v1, v2" % A, "    %s: resume v2" % B])

    def test_10_12_letters(self):
        for greeting in ("Dear team,", "Hello team,"):
            letter = "# Pat Example\nContact: pat@example.com\n\n%s\n\n%s\n" % (greeting, THREE)
            storage.add_version(self.path(A, "letter.md"), letter, "invented")
        self.check(["--word", "joined"], [
            "1 of 4 approved lines hold: joined", "",
            "#3  " + THREE, "    %s: letter v1, v2" % A])

    def test_10_13_usage(self):
        for args in (["--word", ""], ["--word", "*"], []):
            with self.subTest(args=args):
                self.cannot(*args)

    def test_10_14_not_in_without_posting(self):
        os.makedirs(self.path("2026-01-15-no-posting"))
        self.cannot("--word", "import", "--not-in", "2026-01-15-no-posting")

    def test_10_15_no_claims_list(self):
        os.remove(os.path.join(self.record, storage.CLAIMS_CSV))
        self.cannot("--word", "import")

    def test_no_claims_list_names_the_remedy(self):
        os.remove(os.path.join(self.record, storage.CLAIMS_CSV))
        self.assertEqual(self.find("--word", "import"),
                         (2, [], "cannot run: there is no claims list in the record folder %s; "
                                 "have your AI app propose sentences, approve them with "
                                 "track-record approve, then run again\n" % self.record))

    def test_10_17_no_approved_line(self):
        rows = [["proposed", ONE], ["refused", TWO]]
        storage.write_new_or_replace(os.path.join(self.record, storage.CLAIMS_CSV),
                                     tables.data(list(claims.LIST_COLUMNS),
                                                 [[status, sentence, "", "", "", "", ""]
                                                  for status, sentence in rows]))
        self.check(["--word", "revenue"], [
            "0 of 0 approved lines hold: revenue",
            "no line is approved yet: approve one, then search again (docs/guides/approve.md)"])

    def test_10_16_no_file_changes(self):
        before = hashes(self.record)
        for args in (["--word", "import*"], ["--word", "import"], ["--word", "IMPORT"],
                     ["--word", "engineers", "--word", "importer"], ["--word", "example corp"],
                     ["--word", "revenue"], ["--word", "import*", "--not-in", A],
                     ["--word", "joined"], ["--word", ""], ["--word", "*"], [],
                     ["--word", "import", "--not-in", "2026-01-15-no-posting"]):
            self.find(*args)
        self.assertEqual(hashes(self.record), before)

    def test_an_empty_resume_is_named_and_not_passed_in_silence(self):
        for data in (b"", b"  \n\n"):
            with self.subTest(data=data):
                with open(self.path(B, "resume.md"), "wb") as handle:
                    handle.write(data)
                self.check(["--word", "engineers"],
                           ["1 of 4 approved lines hold: engineers", "",
                            "#1  " + ONE,
                            "    not used in a version that could be read",
                            "could not read: %s/resume.md" % B], status=1)


if __name__ == "__main__":
    unittest.main()
