"""The decision trail (docs/specs/decision-trail.md, revision 1, not signed): trail.csv in an
application folder, its writer, its reader and the note and trail commands. Each rule has a
test that fails without its check, with a passing control beside it. All data is invented
(Alex Rivera of Springfield, Example Corp). Assertions follow the hygiene rule
(ci/hygiene.py): a boolean and a fixed message."""

import contextlib
import datetime
import hashlib
import io
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

from career_track_record import cli, tables, trail  # noqa: E402

RESUME = """Alex Rivera
alex.rivera@example.com · Springfield, IL
EXPERIENCE
Office Lead, Example Corp (2019 - 2024)
• Kept 300 supply orders on time each year.
"""
POSTING = """Office Manager at Example Corp
- Keep supply orders on time
"""
NOON = datetime.datetime(2026, 12, 20, 12, 0, 0, tzinfo=datetime.timezone.utc)


def fixed_clock():
    return NOON


class TrailCase(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="ctr-trail-")
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.env = {"CTR_CONFIG_DIR": os.path.join(self.dir, "config")}
        self.folder = os.path.join(self.dir, "app")
        os.makedirs(self.folder)

    def add(self, kind="decision", what="Applied to the Example Corp role", **row):
        return trail.append(self.folder, kind, what, clock=fixed_clock, **row)

    def raw(self, folder=None):
        return Path(folder or self.folder, trail.FILE).read_bytes()

    def write(self, name, text):
        path = os.path.join(self.dir, name)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)
        return path

    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = cli.main(list(args), self.env)
        return code, out.getvalue(), err.getvalue()

    def started(self):
        code, _out, _err = self.run_cli("start", "--resume", self.write("cv.txt", RESUME),
                                        "--posting", self.write("posting.txt", POSTING),
                                        "--folder", os.path.join(self.dir, "record"))
        self.assertEqual(code, 0, "start did not exit 0")
        apps = os.path.join(self.dir, "record", "applications")
        return os.path.join(apps, os.listdir(apps)[0])


class Writer(TrailCase):
    def test_an_unknown_kind_is_refused(self):
        with self.assertRaises(trail.TrailError):
            self.add(kind="guess")
        self.assertFalse(os.path.exists(os.path.join(self.folder, trail.FILE)),
                         "a refused row made the file")

    def test_every_listed_kind_is_taken(self):
        for kind in trail.KINDS:
            if kind != "correction":
                self.add(kind=kind)
        self.assertTrue([row["kind"] for row in trail.read(self.folder)]
                        == [k for k in trail.KINDS if k != "correction"],
                        "a listed kind was not taken")

    def test_an_empty_what_is_refused(self):
        for what in ("", "   ", "\n"):
            with self.assertRaises(trail.TrailError):
                self.add(what=what)

    def test_a_what_with_words_is_taken(self):
        self.assertTrue(self.add(what="Chose the letter's second opening") == "T0001",
                        "a what with words was not taken")

    def test_correcting_an_unknown_id_is_refused(self):
        self.add()
        with self.assertRaises(trail.TrailError):
            self.add(kind="correction", what="The date was wrong", corrects="T0009")
        self.assertTrue(len(trail.read(self.folder)) == 1, "the refused correction was added")

    def test_correcting_an_existing_id_is_taken(self):
        self.add()
        self.assertTrue(self.add(kind="correction", what="The date was wrong",
                                 corrects="T0001") == "T0002", "the correction was not taken")

    def test_ids_count_up_and_a_refusal_uses_none(self):
        self.assertTrue(self.add() == "T0001", "the first id is not T0001")
        with self.assertRaises(trail.TrailError):
            self.add(kind="guess")
        self.assertTrue(self.add() == "T0002", "a refused row used an id")
        self.assertTrue(self.add(kind="correction", what="Changed my mind",
                                 corrects="T0001") == "T0003", "a correction reused an id")
        self.assertTrue([row["id"] for row in trail.read(self.folder)]
                        == ["T0001", "T0002", "T0003"], "the ids do not count up")

    def test_a_line_break_in_a_cell_becomes_one_space(self):
        self.add(what="Line one\nline two", why="first\r\nsecond")
        row = trail.read(self.folder)[0]
        self.assertTrue(row["what"] == "Line one line two", "the what kept its line break")
        self.assertTrue(row["why"] == "first second", "the why kept its line break")
        self.assertTrue(self.raw().count(b"\r\n") == 2, "a cell broke a line in the file")

    def test_a_cell_without_a_line_break_is_kept(self):
        self.add(what="Kept as typed")
        self.assertTrue(trail.read(self.folder)[0]["what"] == "Kept as typed",
                        "a plain cell changed")

    def test_a_formula_cell_is_guarded(self):
        self.add(what="=HYPERLINK(1)", refs="+F12 @F13")
        self.assertTrue(b"'=HYPERLINK(1)" in self.raw(), "the formula cell was written bare")
        self.assertTrue(b"'+F12 @F13" in self.raw(), "the refs cell was written bare")
        row = trail.read(self.folder)[0]
        self.assertTrue(row["what"] == "=HYPERLINK(1)", "the guard was not taken off")

    def test_a_plain_cell_has_no_guard(self):
        self.add(what="Plain words")
        self.assertFalse(b"'Plain words" in self.raw(), "a plain cell was guarded")

    def test_sha256_is_kept_for_an_evidence_file_that_exists(self):
        Path(self.folder, "offer.txt").write_bytes(b"Example Corp offer, invented\n")
        self.add(kind="fact-given", what="Read the offer", evidence="offer.txt")
        want = hashlib.sha256(b"Example Corp offer, invented\n").hexdigest()
        self.assertTrue(trail.read(self.folder)[0]["sha256"] == want, "the sha256 is wrong")

    def test_sha256_is_empty_for_evidence_that_is_not_there(self):
        self.add(kind="fact-given", what="Read the offer", evidence="missing.txt")
        row = trail.read(self.folder)[0]
        self.assertTrue(row["sha256"] == "" and row["evidence"] == "missing.txt",
                        "a missing file got a sha256 or lost its path")

    def test_a_note_only_adds_bytes_at_the_end(self):
        self.add()
        before = self.raw()
        self.add(kind="correction", what="Not that role", corrects="T0001")
        after = self.raw()
        self.assertTrue(after.startswith(before) and len(after) > len(before),
                        "the file before the note is not a prefix of the file after")

    def test_the_header_and_byte_order_mark_are_written_once(self):
        self.add()
        self.add()
        raw = self.raw()
        self.assertTrue(raw.startswith(tables.BOM) and raw.count(b"id,when,actor") == 1,
                        "the header or byte order mark is wrong")

    def test_a_fixed_clock_sets_when(self):
        self.add()
        self.assertTrue(trail.read(self.folder)[0]["when"] == "2026-12-20T12:00:00Z",
                        "the time is not the clock's")

    def test_the_actor_must_be_known(self):
        with self.assertRaises(trail.TrailError):
            self.add(actor="robot")
        self.assertTrue(self.add(actor=trail.tool_actor()) == "T0001",
                        "the tool actor was refused")


class Words(TrailCase):
    def test_a_quote_stays_pending_until_confirmed(self):
        self.add(kind="fact-given", what="I led the move to Springfield",
                 confirmed="pending-confirm")
        rows = trail.read(self.folder)
        self.assertTrue(trail.states(rows)["T0001"] == "pending-confirm",
                        "the quote is not pending")
        trail.confirm(self.folder, "T0001", "I led the move to Springfield", clock=fixed_clock)
        rows = trail.read(self.folder)
        self.assertTrue(trail.states(rows)["T0001"] == "yes", "the quote is not confirmed")
        self.assertTrue(rows[0]["confirmed"] == "pending-confirm",
                        "the quoted row was rewritten")
        self.assertTrue(rows[1]["kind"] == "correction" and rows[1]["corrects"] == "T0001"
                        and rows[1]["confirmed"] == "yes", "the confirmation row is wrong")

    def test_confirming_a_confirmed_row_is_refused(self):
        self.add(kind="fact-given", what="I led the move", confirmed="pending-confirm")
        trail.confirm(self.folder, "T0001", "I led the move", clock=fixed_clock)
        with self.assertRaises(trail.TrailError):
            trail.confirm(self.folder, "T0001", "I led the move", clock=fixed_clock)
        self.add()
        with self.assertRaises(trail.TrailError):
            trail.confirm(self.folder, "T0003", "Applied", clock=fixed_clock)

    def test_confirming_an_unknown_row_is_refused(self):
        with self.assertRaises(trail.TrailError):
            trail.confirm(self.folder, "T0001", "anything", clock=fixed_clock)

    def test_a_plain_correction_cannot_settle_a_pending_quote(self):
        self.add(kind="fact-given", what="I led the move", confirmed="pending-confirm")
        with self.assertRaises(trail.TrailError):
            trail.refuse_pending(self.folder, "T0001")
        trail.confirm(self.folder, "T0001", "I led the move", clock=fixed_clock)
        self.assertTrue(trail.refuse_pending(self.folder, "T0001") is None,
                        "a confirmed row cannot be corrected")


class Reader(TrailCase):
    def damage(self, old, new):
        path = os.path.join(self.folder, trail.FILE)
        Path(path).write_bytes(self.raw().replace(old, new))

    def assertRefusedAt(self, line):
        try:
            trail.read(self.folder)
        except trail.TrailError as exc:
            self.assertTrue(("line %d" % line) in str(exc), "the refusal names another line")
            return
        self.fail("a damaged trail was read")

    def test_a_missing_trail_is_empty(self):
        self.assertTrue(trail.read(self.folder) == [], "a missing trail is not empty")

    def test_an_intact_trail_is_read(self):
        self.add()
        self.add(kind="check", what="Ran the claim check")
        self.assertTrue(len(trail.read(self.folder)) == 2, "an intact trail was not read")

    def test_a_ragged_row_is_refused_naming_its_line(self):
        self.add()
        self.add(kind="check", what="Ran the claim check")
        self.damage(b",yes\r\n", b",yes,extra\r\n")
        self.assertRefusedAt(2)

    def test_an_id_out_of_order_is_refused_naming_its_line(self):
        self.add()
        self.add(kind="check", what="Ran the claim check")
        self.damage(b"T0002,", b"T0007,")
        self.assertRefusedAt(3)

    def test_an_unknown_kind_in_the_file_is_refused(self):
        self.add()
        self.damage(b",decision,", b",guess,")
        self.assertRefusedAt(2)

    def test_a_wrong_header_is_refused(self):
        self.add()
        self.damage(b"id,when", b"key,when")
        self.assertRefusedAt(1)


class Commands(TrailCase):
    def test_note_adds_a_row_and_show_lists_it(self):
        app = self.started()
        code, out, _err = self.run_cli("note", app, "--kind", "decision", "--what",
                                       "Apply to Example Corp", "--why", "close to home")
        self.assertEqual(code, 0, "note did not exit 0")
        self.assertTrue("T0002" in out or "T0001" in out, "note did not name the new row")
        code, out, _err = self.run_cli("trail", "show", app)
        self.assertEqual(code, 0, "trail show did not exit 0")
        self.assertTrue("Apply to Example Corp" in out and "because: close to home" in out,
                        "trail show did not list the row")

    def test_note_refuses_an_unknown_kind_with_exit_1(self):
        app = self.started()
        code, _out, err = self.run_cli("note", app, "--kind", "guess", "--what", "x")
        self.assertEqual(code, 1, "an unknown kind did not exit 1")
        self.assertTrue("guess" in err, "the refusal does not name the kind")

    def test_note_without_what_cannot_run(self):
        app = self.started()
        code, _out, _err = self.run_cli("note", app, "--kind", "decision")
        self.assertEqual(code, 2, "a missing --what did not exit 2")

    def test_note_on_an_unknown_application_cannot_run(self):
        code, _out, _err = self.run_cli("note", os.path.join(self.dir, "nowhere"), "--kind",
                                        "decision", "--what", "x")
        self.assertEqual(code, 2, "an unknown application did not exit 2")

    def test_a_quote_is_shown_unconfirmed_until_confirmed(self):
        app = self.started()
        code, out, _err = self.run_cli("note", app, "--kind", "fact-given", "--what",
                                       "I ran the Springfield office", "--quote")
        self.assertEqual(code, 0, "note --quote did not exit 0")
        self.assertTrue("trail confirm" in out, "note --quote did not say how to confirm")
        ident = [row["id"] for row in trail.read(app)][-1]
        code, out, _err = self.run_cli("trail", "show", app)
        self.assertTrue("(unconfirmed)" in out, "the quote is not marked unconfirmed")
        code, _out, _err = self.run_cli("trail", "confirm", app, ident, "--text",
                                        "I ran the Springfield office")
        self.assertEqual(code, 0, "trail confirm did not exit 0")
        code, out, _err = self.run_cli("trail", "show", app)
        self.assertFalse("(unconfirmed)" in out, "the confirmed quote is still unconfirmed")
        code, _out, _err = self.run_cli("trail", "confirm", app, ident, "--text", "again")
        self.assertEqual(code, 1, "confirming twice did not exit 1")

    def test_note_cannot_correct_a_pending_quote(self):
        app = self.started()
        self.run_cli("note", app, "--kind", "fact-given", "--what", "I ran it", "--quote")
        ident = [row["id"] for row in trail.read(app)][-1]
        code, _out, _err = self.run_cli("note", app, "--kind", "correction", "--what",
                                        "I ran it", "--corrects", ident)
        self.assertEqual(code, 1, "a correction settled a pending quote")

    def test_a_damaged_trail_is_refused_by_show(self):
        app = self.started()
        self.run_cli("note", app, "--kind", "decision", "--what", "Apply")
        path = os.path.join(app, trail.FILE)
        Path(path).write_bytes(Path(path).read_bytes() + b"T0099,broken\r\n")
        code, _out, err = self.run_cli("trail", "show", app)
        self.assertEqual(code, 1, "a damaged trail did not exit 1")
        self.assertTrue("line" in err, "the refusal does not name the line")

    def test_evidence_inside_the_application_is_kept_relative(self):
        app = self.started()
        code, _out, _err = self.run_cli("note", app, "--kind", "source", "--what",
                                        "Saved the posting", "--evidence",
                                        os.path.join(app, "posting.md"))
        self.assertEqual(code, 0, "note --evidence did not exit 0")
        row = trail.read(app)[-1]
        self.assertTrue(row["evidence"] == "posting.md" and len(row["sha256"]) == 64,
                        "the evidence path or its sha256 is wrong")

    def test_help_exits_0(self):
        for args in (("note", "--help"), ("trail", "-h")):
            code, out, _err = self.run_cli(*args)
            self.assertEqual(code, 0, "help did not exit 0")
            self.assertTrue(out.startswith("usage: track-record"), "help is not the usage")


if __name__ == "__main__":
    unittest.main()
