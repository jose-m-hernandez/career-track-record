"""`version` and `take-back` name the lines of a `take-back` edit that a new version undoes
(docs/specs/storage.md section 3). All data is invented. Assertions follow the hygiene rule
(ci/hygiene.py): a boolean and a fixed message."""

import os
import shutil
import sys
import unittest
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

from career_track_record import claims, storage, tables  # noqa: E402
from tests.test_storage import POSTING, StorageCase  # noqa: E402

FRIDAY = "- Counted the stock room every Friday"
EACH = "- Counted the stock room each Friday"
CHECKLIST = "- Wrote the returns checklist for the night shift"
SHELVES = "- Restocked the front shelves each morning"
LABELS = "- Printed the shelf labels"
CV = """Avery Quintal
avery.quintal@example.com · +1 555 0142
EXPERIENCE
Stock Lead, Example Grocers (2020 - 2024)
• %s
• %s
• %s
""" % (FRIDAY[2:], CHECKLIST[2:], SHELVES[2:])
HEAD = "this version undoes an edit that came in by take-back:"
TAIL = ("The version is saved; nothing is blocked. Unless the person asked for this, add a "
        "version that keeps their edit.")
NOT_CHECKED = "take-back edits: not checked: "


def without(text, line):
    return text.replace(line + "\n", "")


class TakeBackEdits(StorageCase):
    def begun(self, folder="record"):
        """(application, v1 text): started, v1 not finished, its lines approved."""
        code, _out, _err = self.run_cli(
            "start", "--resume", self.write(folder + "-in/cv.txt", CV),
            "--posting", self.write(folder + "-in/posting.txt", POSTING),
            "--folder", os.path.join(self.dir, folder))
        self.assertEqual(code, 0, "start did not exit 0")
        apps = os.path.join(self.dir, folder, "applications")
        app = os.path.join(apps, os.listdir(apps)[0])
        first = self.text(app, "v1")
        self.assertTrue(all(line in first.split("\n") for line in (FRIDAY, CHECKLIST, SHELVES)),
                        "v1 does not hold the three bullets")
        rows = [["approved", line.lstrip("#- "), "", "", "", "", ""]
                for line in first.split("\n") if line.strip()]
        Path(self.dir, folder, "record", "claims.csv").write_bytes(
            tables.data(list(claims.LIST_COLUMNS), rows))
        return app, first

    def finish(self, app):
        code, _out, _err = self.run_cli("finish", app, "--no-letter")
        self.assertEqual(code, 0, "finish did not exit 0")

    def finished(self, folder="record"):
        app, first = self.begun(folder)
        self.finish(app)
        return app, first

    def text(self, app, ident):
        return dict((one[0], one[1]) for one in
                    storage.versions(os.path.join(app, "resume.md")))[ident]

    def add(self, app, text, verb="version"):
        """The lines one version or take-back printed."""
        source = self.write("resume-in.md", text)
        if verb == "version":
            args = ("version", app, "resume", "--from", source, "--change", "a change")
        else:
            args = ("take-back", app, source, "--document", "resume")
        code, out, _err = self.run_cli(*args)
        self.assertEqual(code, 0, "the command did not exit 0")
        return out.split("\n")

    def take_back(self, app, text):
        return self.add(app, text, "take-back")

    def block(self, out):
        """The lines between the block's first and last line; [] when there is no block."""
        if HEAD not in out:
            self.assertTrue(TAIL not in out, "a last line without a first")
            return []
        return out[out.index(HEAD) + 1:out.index(TAIL)]

    def test_a_removed_bullet_that_returns_is_named(self):
        app, first = self.finished()
        self.take_back(app, without(first, CHECKLIST))
        out = self.add(app, first)
        self.assertTrue(self.block(out) == ["  back, removed in v2: " + CHECKLIST],
                        "the returned bullet is not named")
        self.assertTrue(out[out.index(HEAD) - 1] == "added resume version v3",
                        "the block is not right after the added line")
        self.assertTrue(out[out.index(TAIL) + 1].startswith("claim check:"),
                        "the claim check does not follow the block")
        self.assertTrue([line for line in out if line][-1].startswith("These steps come before"),
                        "the steps lines are not last")

    def test_reworded_line_restored_is_back_and_gone(self):
        app, first = self.finished()
        self.take_back(app, without(first.replace(FRIDAY, EACH), CHECKLIST))
        self.assertTrue(self.block(self.add(app, first)) == [
            "  back, removed in v2: " + FRIDAY, "  back, removed in v2: " + CHECKLIST,
            "  gone, added in v2: " + EACH], "the lines or their order are wrong")

    def test_a_version_that_keeps_the_edit_says_nothing(self):
        app, first = self.finished()
        edited = first.replace(FRIDAY, EACH)
        self.take_back(app, edited)
        kept = self.add(app, edited.replace(SHELVES, LABELS))
        self.assertTrue(self.block(kept) == [], "a kept edit was reported")
        self.assertTrue(len(self.block(self.add(app, first))) == 2, "the control did not fire")

    def test_a_restored_line_is_named_once(self):
        app, first = self.finished()
        self.take_back(app, without(first, CHECKLIST))
        self.assertTrue(len(self.block(self.add(app, first))) == 1, "not named")
        later = self.add(app, first.replace(SHELVES, LABELS))
        self.assertTrue(self.block(later) == [], "the warning repeats")

    def test_a_later_take_back_that_keeps_the_line_ends_the_removal(self):
        app, first = self.finished()
        self.take_back(app, without(first, CHECKLIST))
        self.assertTrue(len(self.block(self.add(app, first))) == 1, "not named")
        self.take_back(app, first.replace(SHELVES, LABELS))
        self.add(app, without(first, CHECKLIST))
        self.assertTrue(self.block(self.add(app, first)) == [], "a stale removed line")

    def test_an_older_copy_taken_back_names_what_it_undoes(self):
        app, first = self.finished()
        self.take_back(app, without(first.replace(FRIDAY, EACH), CHECKLIST))
        out = self.take_back(app, first.replace(SHELVES, LABELS))
        self.assertTrue(self.block(out) == [
            "  back, removed in v2: " + FRIDAY, "  back, removed in v2: " + CHECKLIST,
            "  gone, added in v2: " + EACH], "take-back did not check")
        self.assertTrue(out[out.index(HEAD) - 1].startswith("took your edit back as resume "
                                                              "version v3"),
                        "the block is not right after the took line")

    def test_a_line_the_app_dropped_is_not_the_persons(self):
        app, first = self.finished()
        self.take_back(app, without(first, CHECKLIST))
        self.add(app, without(without(first, CHECKLIST), SHELVES))
        back = self.add(app, without(first, CHECKLIST))
        self.assertTrue(self.block(back) == [], "the app's own edit was reported")
        self.assertTrue(len(self.block(self.add(app, first))) == 1, "the control did not fire")

    def test_lines_only_reordered_say_nothing(self):
        app, first = self.finished()
        edited = without(first, CHECKLIST)
        self.take_back(app, edited)
        moved = edited.replace(FRIDAY + "\n" + SHELVES, SHELVES + "\n" + FRIDAY)
        self.assertTrue(moved != edited, "nothing was reordered")
        self.assertTrue(self.block(self.add(app, moved)) == [], "a moved line was reported")
        self.assertTrue(len(self.block(self.add(app, first))) == 1, "the control did not fire")

    def test_a_check_that_cannot_run_says_so(self):
        cases = [
            (None, "versions.csv is missing"),
            (b"garbage\n", "versions.csv does not have each of these columns once: event, "
                           "document, version"),
            (b"event,document,version\none\n",
             "versions.csv line 2 has 1 cells where the header has 3"),
        ]
        for number, (data, reason) in enumerate(cases):
            app, first = self.finished("record%d" % number)
            path = Path(app, "versions.csv")
            if data is None:
                path.unlink()
            else:
                path.write_bytes(data)
            out = self.add(app, without(first, CHECKLIST))
            self.assertTrue(NOT_CHECKED + reason in out, "the reason is not printed")
            self.assertTrue(self.text(app, "v2") == without(first, CHECKLIST), "not saved")

    def test_a_first_letter_without_the_table_says_so_and_a_same_text_does_not(self):
        app, first = self.finished()
        Path(app, "versions.csv").unlink()
        same = self.add(app, first)
        self.assertTrue(not any(line.startswith(NOT_CHECKED) for line in same),
                        "a text equal to the latest got a line")
        letter = self.write("letter.md", "Avery Quintal\navery.quintal@example.com\n\n"
                                          "Dear team,\n\nI count stock.\n")
        code, out, _err = self.run_cli("version", app, "letter", "--from", letter,
                                       "--change", "a change")
        self.assertTrue(code == 0 and NOT_CHECKED + "versions.csv is missing" in out,
                        "the skipped check is silent")

    def test_the_versions_file_is_the_same_without_the_check(self):
        files = []
        for folder, checked in (("record", True), ("other", False)):
            app, first = self.finished(folder)
            self.take_back(app, without(first, CHECKLIST))
            if not checked:
                Path(app, "versions.csv").unlink()
            out = self.add(app, first)
            self.assertTrue((HEAD in out) == checked, "the block is not as expected")
            files.append(Path(app, "resume.md").read_bytes())
        self.assertTrue(files[0] == files[1], "the check changed what is saved")

    def test_a_line_the_person_never_saw_is_not_removed(self):
        app, first = self.finished()
        added = first.replace(SHELVES, SHELVES + "\n" + LABELS)
        self.add(app, added)
        self.take_back(app, without(first, CHECKLIST))
        out = self.add(app, added)
        self.assertTrue(self.block(out) == ["  back, removed in v3: " + CHECKLIST],
                        "a line the copy could not hold was called removed")

    def test_a_restored_line_is_remembered(self):
        app, first = self.finished()
        edited = without(first, CHECKLIST)
        self.take_back(app, edited)
        self.assertTrue(self.block(self.take_back(app, first))
                        == ["  back, removed in v2: " + CHECKLIST], "take-back did not say")
        self.assertTrue(self.block(self.add(app, edited))
                        == ["  gone, added in v3: " + CHECKLIST], "the restore was forgotten")
        self.assertTrue(self.block(self.add(app, first)) == [], "called removed again")

    def test_no_finished_version_at_the_take_back_counts_nothing(self):
        app, first = self.begun()
        edited = without(first, CHECKLIST)
        self.take_back(app, edited)
        self.assertTrue(self.block(self.add(app, first)) == [], "guessed what the person saw")
        self.add(app, edited)
        # A finish row below a take-back row does not make its version copyable there.
        self.finish(app)
        self.assertTrue(self.block(self.add(app, first)) == [], "a later finish counted")
        self.take_back(app, without(first, SHELVES))
        self.assertTrue(len(self.block(self.add(app, first))) == 1, "the control did not fire")

    def test_a_version_with_no_row_counts_as_finished(self):
        app, first = self.begun()
        path = Path(app, "versions.csv")
        header, _rows = tables.read(str(path))
        path.write_bytes(tables.data(header, []))
        self.take_back(app, without(first, CHECKLIST))
        self.assertTrue(self.block(self.add(app, first))
                        == ["  back, removed in v2: " + CHECKLIST], "a row-less version")

    def test_a_printed_line_is_escaped(self):
        app, first = self.finished()
        mark = chr(0x202e)
        odd = LABELS + mark
        self.take_back(app, first.replace(SHELVES, SHELVES + "\n" + odd))
        out = self.add(app, first)
        self.assertTrue(self.block(out) == ["  gone, added in v2: " + LABELS + chr(92) + "u202e"],
                        "the line is not escaped")
        self.assertTrue(not any(mark in line for line in self.block(out)), "a bare mark")


if __name__ == "__main__":
    unittest.main()
