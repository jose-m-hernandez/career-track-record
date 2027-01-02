"""The decision trail (docs/specs/decision-trail.md: revision 1 is signed, its appended
Revision 2 is not): trail.csv in an application folder, its writer, its reader, the note and
trail commands and the report. Each rule has a test with a passing control beside it; the pull
request lists the one-change mutants of trail.py and trail_report.py these tests let through.
All data is invented (Alex Rivera of Springfield, Example Corp). Assertions follow the hygiene
rule (ci/hygiene.py): a boolean and a fixed message."""

import contextlib
import datetime
import hashlib
import io
import os
import shutil
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

from career_track_record import (__version__, application, claims, cli, config, storage,  # noqa: E402
                                 tables, trail, trail_report)

RESUME = """Alex Rivera
alex.rivera@example.com · Springfield, IL
EXPERIENCE
Office Lead, Example Corp (2019 - 2024)
• Kept 300 supply orders on time each year.
"""
POSTING = """Office Manager at Example Corp
- Keep supply orders on time
"""
PAGE = """# Alex Rivera
Contact: alex.rivera@example.com · Springfield, IL

## Experience

### Office Lead, Example Corp | 2019 – 2024
- Kept 300 supply orders on time each year.
"""
BODY = ["I admire Example Corp.", "Kept 300 supply orders on time each year.",
        "I would keep every order on time.", "Thank you for reading."]
LETTER = PAGE.split("\n## ")[0].rstrip() + "\n\n" + "\n\n".join(BODY) + "\n"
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

    def test_an_extra_step_keeps_its_cause_and_the_old_name_is_refused(self):
        self.add(kind="extra-step", what="Rewrote the dates: the form read 03/04 as April 3")
        self.assertTrue(trail.read(self.folder)[0]["kind"] == "extra-step",
                        "an extra-step row was not taken")
        with self.assertRaises(trail.TrailError):
            self.add(kind="parser-iteration", what="Rewrote the dates")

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

    def test_a_row_without_a_why_says_not_stated(self):
        self.add()
        self.add(why="   ")
        self.add(why="close to home")
        self.assertTrue([row["why"] for row in trail.read(self.folder)]
                        == ["not stated", "not stated", "close to home"],
                        "a row without a why does not say not stated")

    def test_the_actor_must_be_known(self):
        with self.assertRaises(trail.TrailError):
            self.add(actor="robot")
        self.assertTrue(self.add(actor=trail.tool_actor()) == "T0001",
                        "the tool actor was refused")


class Words(TrailCase):
    def fresh(self):
        if os.path.exists(os.path.join(self.folder, trail.FILE)):
            os.remove(os.path.join(self.folder, trail.FILE))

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

    def test_confirming_in_other_words_writes_the_typed_words_and_keeps_the_quote(self):
        for typed in ("I led the office move in 2023", "I led the move"):
            self.fresh()
            self.add(kind="fact-given", what="I led the move", confirmed="pending-confirm")
            quoted = trail.read(self.folder)[0]
            trail.confirm(self.folder, "T0001", typed, clock=fixed_clock)
            rows = trail.read(self.folder)
            self.assertTrue(rows[0] == quoted, "confirming changed the quoted row")
            self.assertTrue(rows[1]["what"] == typed and rows[1]["corrects"] == "T0001",
                            "the confirmation does not hold the typed words")
            self.assertTrue(trail.confirmed_by(rows) == {"T0001": "T0002"},
                            "the quote is not confirmed in the later row")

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
            self.add(kind="correction", what="I led the move", corrects="T0001")
        self.assertTrue(len(trail.read(self.folder)) == 1, "the refused correction was added")
        trail.confirm(self.folder, "T0001", "I led the move", clock=fixed_clock)
        self.assertTrue(self.add(kind="correction", what="I led the office move",
                                 corrects="T0001") == "T0003",
                        "a confirmed row cannot be corrected")

    # Known limit: on a file system that keeps no locks (spec section 7) both could pass.
    def test_two_confirmations_at_once_add_one_row(self):
        # The first confirm reads the trail and then waits for the second, which runs in full
        # in that time unless the read is under the lock it then writes under.
        self.add(kind="fact-given", what="I led the move", confirmed="pending-confirm")
        real_read = trail.read
        first_read, second_done = threading.Event(), threading.Event()
        results = {}

        def read(folder):
            rows = real_read(folder)
            if threading.current_thread().name == "first" and not first_read.is_set():
                first_read.set()
                second_done.wait(0.5)
            return rows

        def run(name):
            try:
                if name == "second":
                    first_read.wait(5)
                results[name] = trail.confirm(self.folder, "T0001", "I led the move",
                                              clock=fixed_clock)
            except trail.TrailError:
                results[name] = None
            finally:
                if name == "second":
                    second_done.set()

        with mock.patch.object(trail, "read", read):
            workers = [threading.Thread(target=run, args=(name,), name=name)
                       for name in ("first", "second")]
            for worker in workers:
                worker.start()
            for worker in workers:
                worker.join(10)
        rows = trail.read(self.folder)
        self.assertTrue(sorted(results.values(), key=str) == [None, "T0002"],
                        "two confirmations at once did not leave exactly one")
        self.assertTrue(len(rows) == 2, "two confirmations at once added two rows")


class Confirmation(TrailCase):
    """A quoted row's confirmed words are those of its earliest confirmation row: kind
    correction, confirmed yes, actor person, why CONFIRM_WHY, as trail confirm writes it.
    The reader checks this on read, not only the writer. start adds T0001, so the quote is
    T0002."""

    def setUp(self):
        super().setUp()
        self.folder = self.started()

    def hand_row(self, *cells):
        """Add a row to trail.csv by hand, as a person editing the file could."""
        path = os.path.join(self.folder, trail.FILE)
        number = len(trail.read(self.folder)) + 1
        with open(path, "ab") as handle:
            handle.write(tables.row_text([trail.ident(number), "2026-12-20T12:00:00Z"]
                                         + list(cells)).encode("utf-8"))

    def quoted(self):
        return self.add(kind="fact-given", what="I ran the PLANTEDNIGHT shift",
                        confirmed="pending-confirm", actor="agent")

    def page(self):
        record = os.path.dirname(os.path.dirname(self.folder))
        return trail_report.page(record, self.folder, clock=fixed_clock)

    def test_a_later_correction_does_not_take_the_confirmation_s_place(self):
        self.quoted()
        trail.confirm(self.folder, "T0002", "I ran the PLANTEDNIGHT shift", clock=fixed_clock)
        self.add(kind="correction", what="typo: the night shift was in 2021",
                 corrects="T0002", actor="agent")
        rows = trail.read(self.folder)
        self.assertTrue(trail.confirmed_by(rows) == {"T0002": "T0003"},
                        "a later correction took the confirmation's place")
        self.assertTrue(trail.corrected_by(rows) == {"T0002": ["T0004"]},
                        "the later correction is not listed beside the row")
        shown = trail.show(self.folder).splitlines()[1]
        self.assertTrue("(confirmed in T0003)" in shown and "(corrected in T0004)" in shown,
                        "trail show does not name the confirmation and the correction")
        page = self.page()
        self.assertTrue("confirmed in T0003" in page and "corrected in T0004" in page,
                        "the report does not name the confirmation and the correction")
        self.assertTrue("I ran the PLANTEDNIGHT shift</td>" in page,
                        "the report does not show the confirmed words")
        self.assertFalse("confirmed words are in T0004" in page,
                         "the report points to the later correction")

    def test_the_earliest_of_two_confirmations_holds(self):
        self.quoted()
        trail.confirm(self.folder, "T0002", "I ran the PLANTEDNIGHT shift", clock=fixed_clock)
        self.hand_row("person", "correction", "I ran the day shift", trail.CONFIRM_WHY, "",
                      "", "", "", "", "T0002", "yes")
        rows = trail.read(self.folder)
        self.assertTrue(trail.confirmed_by(rows) == {"T0002": "T0003"},
                        "a later confirmation took the earliest one's place")

    def test_a_hand_made_confirmation_that_trail_confirm_did_not_write_is_unconfirmed(self):
        self.quoted()
        for actor, why, kind in (("agent", trail.CONFIRM_WHY, "correction"),
                                 (trail.tool_actor(), trail.CONFIRM_WHY, "correction"),
                                 ("person", "I checked it myself", "correction")):
            self.hand_row(actor, kind, "I ran the day shift", why, "", "", "", "", "",
                          "T0002", "yes")
            rows = trail.read(self.folder)
            self.assertTrue(trail.states(rows)["T0002"] == "pending-confirm",
                            "a row trail confirm did not write confirmed a quote")
            self.assertTrue(trail.confirmed_by(rows) == {}, "an unexpected row is a confirmation")
        self.assertTrue("(unconfirmed)" in trail.show(self.folder).splitlines()[1],
                        "trail show does not mark the quote unconfirmed")
        page = self.page()
        self.assertTrue('class="badge unconfirmed"' in page,
                        "the report does not badge the quote unconfirmed")
        self.assertFalse("PLANTEDNIGHT" in page, "the report shows the quote's words")

    def test_a_confirmation_from_trail_confirm_is_one(self):
        self.quoted()
        trail.confirm(self.folder, "T0002", "I ran the PLANTEDNIGHT shift", clock=fixed_clock)
        rows = trail.read(self.folder)
        self.assertTrue(rows[2]["actor"] == "person" and rows[2]["why"] == trail.CONFIRM_WHY,
                        "trail confirm did not write person and the fixed why")
        self.assertTrue(trail.states(rows)["T0002"] == "yes", "the confirmation did not count")

    def test_a_confirmation_shaped_row_of_a_plain_row_confirms_nothing(self):
        self.add()
        self.add(kind="correction", what="Applied on the 21st", corrects="T0002",
                 why=trail.CONFIRM_WHY)
        self.assertTrue(trail.confirmed_by(trail.read(self.folder)) == {},
                        "a row that was never quoted has a confirmation")


class Reader(TrailCase):
    def fresh(self):
        if os.path.exists(os.path.join(self.folder, trail.FILE)):
            os.remove(os.path.join(self.folder, trail.FILE))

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
        try:
            trail.read(self.folder)
        except trail.TrailError as exc:
            self.assertTrue(all(kind in str(exc) for kind in trail.KINDS),
                            "the refusal does not name the allowed kinds")

    def test_a_wrong_header_is_refused(self):
        self.add()
        self.damage(b"id,when", b"key,when")
        self.assertRefusedAt(1)

    def test_a_duplicate_id_is_refused_naming_its_line(self):
        self.add()
        self.add(kind="check", what="Ran the claim check")
        self.damage(b"T0002,", b"T0001,")
        self.assertRefusedAt(3)

    def test_a_doubled_byte_order_mark_is_refused(self):
        self.add()
        Path(self.folder, trail.FILE).write_bytes(tables.BOM + self.raw())
        self.assertRefusedAt(1)

    def test_a_line_break_inside_a_cell_is_refused(self):
        for broken in (b'"Applied\r\nlate"', b'"Applied\x0blate"'):
            self.fresh()
            self.add(what="Applied late")
            self.damage(b"Applied late", broken)
            self.assertRefusedAt(2)

    def test_lf_line_ends_are_read_and_an_add_keeps_the_bytes_before_it(self):
        self.add()
        Path(self.folder, trail.FILE).write_bytes(self.raw().replace(b"\r\n", b"\n"))
        before = self.raw()
        self.assertTrue(len(trail.read(self.folder)) == 1, "an LF trail was not read")
        self.add()
        self.assertTrue(self.raw().startswith(before), "the add rewrote the bytes before it")

    def test_a_file_that_is_not_a_table_cannot_be_read(self):
        Path(self.folder, trail.FILE).write_bytes(b"")
        try:
            trail.read(self.folder)
        except trail.TrailError as exc:
            self.assertTrue("cannot be read" in str(exc), "the refusal does not say why")
            return
        self.fail("an empty file was read")

    def test_each_cell_outside_the_spec_is_refused_naming_its_line(self):
        cases = ((b"2026-12-20T12:00:00Z", b"2026-12-20 12:00"),
                 (b"2026-12-20T12:00:00Z", b"2026-12-20T12:00Z"),
                 (b"2026-12-20T12:00:00Z", b"2026-13-45T99:99:99Z"),
                 (b"2026-12-20T12:00:00Z", b"2026-02-30T12:00:00Z"),
                 (b"2026-12-20T12:00:00Z", b"2026-12-20T1:00:00Z"),
                 (b",person,", b",robot,"),
                 (b",person,", b",tool track-record 1 2,"),
                 (b",Applied late,", b",   ,"),
                 (b",yes\r\n", b",maybe\r\n"))
        for old, new in cases:
            self.fresh()
            self.add(what="Applied late")
            self.damage(old, new)
            self.assertRefusedAt(2)

    def test_a_time_that_does_not_exist_stops_the_next_add(self):
        self.add()
        self.damage(b"2026-12-20T12:00:00Z", b"2026-13-45T99:99:99Z")
        self.assertRefusedAt(2)
        with self.assertRaises(trail.TrailError):
            self.add()

    def test_a_corrects_that_names_no_earlier_row_is_refused(self):
        self.add()
        self.add(kind="correction", what="Not that role", corrects="T0001")
        self.damage(b",T0001,yes", b",T0002,yes")
        self.assertRefusedAt(3)

    def test_a_corrects_on_another_kind_is_refused(self):
        self.add()
        self.add(kind="check", what="Ran the claim check")
        self.damage(b",Ran the claim check,not stated,,,,,,,yes",
                    b",Ran the claim check,not stated,,,,,,T0001,yes")
        self.assertRefusedAt(3)


class Rules(TrailCase):
    """The writer's and the state's rules that no other test pins down."""

    def test_an_unknown_confirmed_value_is_refused(self):
        with self.assertRaises(trail.TrailError):
            self.add(confirmed="maybe")

    def test_corrects_on_another_kind_is_refused_by_the_writer(self):
        self.add()
        with self.assertRaises(trail.TrailError):
            self.add(kind="decision", what="Changed my mind", corrects="T0001")

    def test_every_line_break_character_becomes_one_space(self):
        self.add(what="a\x0bb\x0cc\x1cd\x1de\x1ef\x85g\u2028h\u2029i")
        self.assertTrue(trail.read(self.folder)[0]["what"] == "a b c d e f g h i",
                        "a line break character was kept")

    def test_corrects_is_taken_without_its_spaces(self):
        self.add()
        self.add(kind="correction", what="Not that role", corrects=" T0001 ")
        self.assertTrue(trail.read(self.folder)[1]["corrects"] == "T0001",
                        "corrects kept its spaces")

    def test_the_tool_actor_names_the_version(self):
        self.assertTrue(trail.tool_actor() == "tool track-record %s" % __version__,
                        "the tool actor does not name the version")

    def test_a_clock_in_another_zone_is_written_in_utc(self):
        zone = datetime.timezone(datetime.timedelta(hours=-8))
        trail.append(self.folder, "decision", "Applied", clock=lambda: NOON.astimezone(zone))
        self.assertTrue(trail.read(self.folder)[0]["when"] == "2026-12-20T12:00:00Z",
                        "the time is not written in UTC")

    def test_the_trail_is_read_under_the_folder_lock(self):
        held = []
        reads = []
        real_locked, real_read = storage.locked, trail.read

        @contextlib.contextmanager
        def locked(folder):
            with real_locked(folder):
                held.append(True)
                try:
                    yield
                finally:
                    held.pop()

        def read(folder):
            reads.append(bool(held))
            return real_read(folder)

        with mock.patch.object(storage, "locked", locked), \
                mock.patch.object(trail, "read", read):
            self.add()
        self.assertTrue(reads and all(reads), "the trail was read outside the lock")

    def test_a_quoted_correction_is_refused(self):
        self.add()
        with self.assertRaises(trail.TrailError):
            self.add(kind="correction", what="She said wait a week", corrects="T0001",
                     confirmed="pending-confirm")
        self.assertTrue(self.add(kind="correction", what="She said wait a week",
                                 corrects="T0001") == "T0002",
                        "a plain correction was refused")

    def test_a_hand_made_quoted_correction_leaves_the_corrected_row_as_it_was(self):
        self.add()
        path = os.path.join(self.folder, trail.FILE)
        with open(path, "ab") as handle:
            handle.write(tables.row_text(["T0002", "2026-12-20T12:00:00Z", "agent",
                                          "correction", "She said wait a week", "", "", "",
                                          "", "", "", "T0001", "pending-confirm"]
                                         ).encode("utf-8"))
        state = trail.states(trail.read(self.folder))
        self.assertTrue(state["T0001"] == "yes" and state["T0002"] == "pending-confirm",
                        "a quoted correction changed the corrected row's state")
        with self.assertRaises(trail.TrailError):
            trail.confirm(self.folder, "T0001", "anything at all", clock=fixed_clock)

    def test_a_pending_correction_shaped_like_a_confirmation_confirms_nothing(self):
        self.add(kind="fact-given", what="I led the move", confirmed="pending-confirm",
                 actor="agent")
        path = os.path.join(self.folder, trail.FILE)
        with open(path, "ab") as handle:
            handle.write(tables.row_text(["T0002", "2026-12-20T12:00:00Z", "person",
                                          "correction", "I led the move", trail.CONFIRM_WHY,
                                          "", "", "", "", "", "T0001", "pending-confirm"]
                                         ).encode("utf-8"))
        self.assertTrue(trail.confirmed_by(trail.read(self.folder)) == {},
                        "a pending row confirmed a quote")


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

    @unittest.skipIf(getattr(os, "geteuid", lambda: 1)() == 0,
                     "root can write a read-only file, so there is nothing to refuse")
    def test_note_leaves_a_read_only_trail_as_it_is(self):
        app = self.started()
        code, _out, _err = self.run_cli("note", app, "--kind", "decision", "--what",
                                        "Apply to Example Corp")
        self.assertTrue(code == 0, "the first note did not exit 0")
        path = Path(app, trail.FILE)
        kept = path.read_bytes()
        os.chmod(path, 0o444)
        try:
            code, out, err = self.run_cli("note", app, "--kind", "decision", "--what",
                                          "Apply to Example Corp")
            mode = path.stat().st_mode & 0o777
            after = path.read_bytes()
        finally:
            os.chmod(path, 0o600)
        self.assertTrue(code != 0, "note on a read-only trail exited 0")
        self.assertTrue(after == kept, "note changed the bytes of a read-only trail")
        self.assertTrue(mode == 0o444, "note changed the mode of a read-only trail")
        self.assertTrue(out == "", "note printed on standard output for a refusal")
        self.assertTrue(err.startswith("cannot run: [Errno 13] Permission denied: ")
                        and err.endswith("trail.csv'\n"),
                        "note did not print the system's permission error for trail.csv")

    def test_report_says_a_step_file_that_is_not_utf8_cannot_be_read(self):
        app = self.started()
        self.run_cli("note", app, "--kind", "decision", "--what", "Apply to Example Corp")
        report = Path(app, "report.html")
        for name in ("research.md", "requirement-map.md"):
            with self.subTest(name):
                path = Path(app, name)
                kept = path.read_bytes()
                path.write_bytes(b"\xff invented")
                code, out, err = self.run_cli("report", app, "--html")
                path.write_bytes(kept)
                self.assertEqual(code, 0, out + err)
                self.assertNotIn("Traceback", out + err)
                self.assertIn("%s cannot be read" % name, report.read_text(encoding="utf-8"))

    def test_note_refuses_an_unknown_kind_with_exit_1(self):
        app = self.started()
        code, _out, err = self.run_cli("note", app, "--kind", "guess", "--what", "x")
        self.assertEqual(code, 1, "an unknown kind did not exit 1")
        self.assertTrue("guess" in err, "the refusal does not name the kind")
        self.assertTrue(all(kind in err for kind in trail.KINDS),
                        "the refusal does not name the allowed kinds")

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

    def test_a_correction_without_corrects_is_refused_and_writes_nothing(self):
        # Acceptance check T4: kind correction needs a corrects id.
        app = self.started()
        self.run_cli("note", app, "--kind", "decision", "--what", "Apply this week")
        path = Path(app, trail.FILE)
        before = path.read_bytes()
        code, _out, err = self.run_cli("note", app, "--kind", "correction", "--what",
                                       "Apply next week")
        self.assertEqual(code, 1, "a correction without --corrects did not exit 1")
        self.assertTrue("--corrects T0002" in err, "the refusal does not say what to do next")
        self.assertTrue(path.read_bytes() == before, "the refused correction wrote to the trail")
        code, _out, _err = self.run_cli("note", app, "--kind", "correction", "--what",
                                        "Apply next week", "--corrects", "T0002")
        self.assertEqual(code, 0, "a correction with --corrects T0002 did not exit 0")
        self.assertTrue(trail.read(app)[-1]["corrects"] == "T0002",
                        "the correction does not name T0002")

    def test_a_quoted_correction_is_refused_and_confirms_nothing(self):
        # The fresh read's case B.
        app = self.started()
        self.run_cli("note", app, "--kind", "decision", "--what", "Apply this week")
        decision = trail.read(app)[-1]["id"]
        code, _out, err = self.run_cli("note", app, "--kind", "correction", "--corrects",
                                       decision, "--what", "She said wait a week", "--quote")
        self.assertEqual(code, 1, "a quoted correction did not exit 1")
        self.assertTrue("correction is not quoted" in err, "the refusal does not say why")
        code, _out, _err = self.run_cli("trail", "confirm", app, decision, "--text",
                                        "anything at all")
        self.assertEqual(code, 1, "trail confirm confirmed a row that holds no quote")
        self.assertFalse("(unconfirmed)" in self.run_cli("trail", "show", app)[1],
                         "a row is marked unconfirmed")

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

    def test_note_names_the_tool_unless_an_actor_is_given(self):
        app = self.started()
        self.run_cli("note", app, "--kind", "decision", "--what", "Apply")
        self.run_cli("note", app, "--kind", "decision", "--what", "Apply", "--actor", "agent")
        self.run_cli("note", app, "--kind", "decision", "--what", "Apply", "--actor", "person")
        actors = [row["actor"] for row in trail.read(app)][-3:]
        self.assertTrue(actors == [trail.tool_actor(), "agent", "person"],
                        "the actors are not the tool, agent and person")

    def test_note_refuses_any_other_actor(self):
        app = self.started()
        for actor in ("robot", "tool track-record 9.9"):
            code, _out, _err = self.run_cli("note", app, "--kind", "decision", "--what",
                                            "Apply", "--actor", actor)
            self.assertEqual(code, 2, "an unknown actor did not exit 2")

    def test_help_exits_0(self):
        for args in (("note", "--help"), ("trail", "-h")):
            code, out, _err = self.run_cli(*args)
            self.assertEqual(code, 0, "help did not exit 0")
            self.assertTrue(out.startswith("usage: track-record"), "help is not the usage")


class Hooks(TrailCase):
    """Rows the application commands add once they have succeeded (spec section 5)."""

    def rows(self, app):
        return trail.read(app)

    def version(self, app, document, text, name="new.md"):
        return self.run_cli("version", app, document, "--from", self.write(name, text),
                            "--change", "tightened the summary")

    def approve_all(self):
        listing = Path(self.dir, "record", "record", "claims.csv")
        rows = [["approved", "Office Lead, Example Corp | 2019 – 2024", "sources/cv.txt",
                 "Office Lead, Example Corp (2019 - 2024)", "", "", ""],
                ["approved", BODY[1], "sources/cv.txt", BODY[1], "", "", ""]] + [
            ["approved", line, "", "", "", "", ""] for line in BODY if line != BODY[1]]
        listing.write_bytes(tables.data(list(claims.LIST_COLUMNS), rows))

    def test_start_adds_one_source_row(self):
        app = self.started()
        rows = self.rows(app)
        self.assertTrue(len(rows) == 1 and rows[0]["kind"] == "source",
                        "start did not add one source row")
        self.assertTrue(rows[0]["evidence"] == "posting.md" and len(rows[0]["sha256"]) == 64,
                        "the source row does not name the saved posting")
        self.assertTrue(rows[0]["actor"] == trail.tool_actor(), "the actor is not the tool")
        self.assertTrue("Example Corp" in rows[0]["what"], "the what does not name the posting")

    def test_tool_rows_without_a_reason_say_not_stated(self):
        app = self.started()
        self.run_cli("note", app, "--kind", "decision", "--what", "Apply")
        self.assertTrue([row["why"] for row in self.rows(app)] == ["not stated", "not stated"],
                        "start or note made up a reason")

    def test_a_failed_start_adds_no_row(self):
        code, _out, _err = self.run_cli("start", "--resume", self.write("cv.txt", RESUME),
                                        "--posting", self.write("posting.txt", "   \n"),
                                        "--folder", os.path.join(self.dir, "record"))
        self.assertEqual(code, 2, "an empty posting did not exit 2")
        found = [name for _root, _dirs, files in os.walk(self.dir) for name in files
                 if name == trail.FILE]
        self.assertTrue(found == [], "a failed start wrote a trail")

    def test_version_adds_one_change_row(self):
        app = self.started()
        code, _out, _err = self.version(app, "resume", PAGE)
        self.assertEqual(code, 0, "version did not exit 0")
        rows = self.rows(app)
        self.assertTrue(len(rows) == 2, "version did not add exactly one row")
        self.assertTrue(rows[1]["kind"] == "change" and rows[1]["from"] == "v1"
                        and rows[1]["to"] == "v2", "the change row is wrong")
        self.assertTrue(rows[1]["why"] == "tightened the summary", "the why is not the change")

    def test_a_version_with_the_same_text_adds_no_row(self):
        app = self.started()
        self.version(app, "resume", PAGE)
        count = len(self.rows(app))
        code, out, _err = self.version(app, "resume", PAGE, "same.md")
        self.assertEqual(code, 0, "the same text did not exit 0")
        self.assertTrue("nothing was added" in out, "the command's output changed")
        self.assertTrue(len(self.rows(app)) == count, "the same text added a row")

    def test_a_refused_version_adds_no_row(self):
        app = self.started()
        code, _out, _err = self.version(app, "resume", "no heading here\n")
        self.assertEqual(code, 2, "a text outside the page format did not exit 2")
        self.assertTrue(len(self.rows(app)) == 1, "a refused version added a row")

    def test_finish_adds_one_change_row(self):
        app = self.started()
        self.approve_all()
        self.version(app, "resume", PAGE)
        self.version(app, "letter", LETTER, "letter-in.md")
        count = len(self.rows(app))
        code, _out, _err = self.run_cli("finish", app)
        self.assertEqual(code, 0, "finish did not exit 0")
        rows = self.rows(app)
        self.assertTrue(len(rows) == count + 1, "finish did not add exactly one row")
        self.assertTrue(rows[-1]["kind"] == "change" and rows[-1]["from"] == "in progress"
                        and rows[-1]["to"] == "finished files made",
                        "the finish row is wrong")

    def test_a_finish_that_stops_adds_no_row(self):
        app = self.started()
        count = len(self.rows(app))
        code, _out, _err = self.run_cli("finish", app)
        self.assertEqual(code, 1, "finish with no letter did not exit 1")
        self.assertTrue(len(self.rows(app)) == count, "a finish that stopped added a row")

    def test_every_command_keeps_the_bytes_of_earlier_rows(self):
        # Acceptance check T1: after any command, the bytes before are a prefix of the bytes after.
        app = self.started()
        self.approve_all()
        path = Path(app, trail.FILE)
        steps = (("note", app, "--kind", "fact-given", "--what", "I ran it", "--quote"),
                 ("trail", "confirm", app, "T0002", "--text", "I ran it"),
                 ("note", app, "--kind", "correction", "--what", "I ran it alone",
                  "--corrects", "T0002"),
                 ("version", app, "resume", "--from", self.write("new.md", PAGE), "--change",
                  "tightened the summary"),
                 ("version", app, "letter", "--from", self.write("letter-in.md", LETTER),
                  "--change", "first letter"),
                 ("finish", app),
                 ("trail", "show", app),
                 ("report", app, "--html"))
        for step in steps:
            before = path.read_bytes()
            code, _out, _err = self.run_cli(*step)
            self.assertEqual(code, 0, "a command in the sequence did not exit 0")
            self.assertTrue(path.read_bytes().startswith(before),
                            "a command changed the bytes of an earlier row")
        self.assertTrue(len(self.rows(app)) == 7, "the sequence did not add its rows")

    def test_a_trail_that_cannot_be_written_only_warns(self):
        app = self.started()
        os.remove(os.path.join(app, trail.FILE))
        os.makedirs(os.path.join(app, trail.FILE))
        code, out, err = self.version(app, "resume", PAGE)
        self.assertEqual(code, 0, "a trail that cannot be written failed the command")
        self.assertTrue("added resume version v2" in out, "the command's output changed")
        self.assertTrue(err.count("warning:") == 1 and err.endswith("\n"),
                        "there is not one warning line")
        self.assertTrue(trail.FILE in err, "the warning does not name the trail")


class Printed(TrailCase):
    """What trail show prints of a cell: a terminal must not obey it."""

    def test_trail_show_prints_control_and_format_characters_as_escapes(self):
        app = self.started()
        trail.append(app, "decision", "Chose \x1b[2J the Café role", why="before\u202eafter",
                     evidence="no\x1bfile", from_="a\x1b", to="b\u202e", refs="c4\x1b",
                     clock=fixed_clock)
        code, out, _err = self.run_cli("trail", "show", app)
        self.assertEqual(code, 0, "trail show did not exit 0")
        self.assertFalse("\x1b" in out or "\u202e" in out, "a raw character was printed")
        self.assertTrue(all(part in out for part in (
            "Chose \\x1b[2J the Café role", "because: before\\u202eafter",
            "(a\\x1b -> b\\u202e)", "evidence: no\\x1bfile", "refs: c4\\x1b")),
            "a cell was not printed as escapes, or ordinary text changed")
        self.assertTrue(out.count("\n") == 2 and out.endswith("\n"),
                        "the two rows are not one line each")

    def test_trail_show_escapes_the_cells_only_a_hand_edit_can_fill(self):
        app = self.started()
        with open(os.path.join(app, trail.FILE), "ab") as handle:
            handle.write(tables.row_text(
                ["T0002", "2026-12-20T12:00:00Z", "tool track-record 1\x1b", "decision",
                 "Applied", "", "x.txt", "ab\u202e", "", "", "", "", "yes"]).encode("utf-8"))
        code, out, _err = self.run_cli("trail", "show", app)
        self.assertEqual(code, 0, "trail show did not exit 0")
        self.assertTrue("track-record 1\\x1b decision" in out and "sha256 ab\\u202e" in out
                        and "\x1b" not in out and "\u202e" not in out,
                        "the actor or the sha256 was printed raw")

    def test_a_refused_trail_names_its_bad_cell_as_an_escape(self):
        app = self.started()
        path = Path(app, trail.FILE)
        good = path.read_bytes()
        bad = "x\x1b\u202e"
        base = ["T0002", "2026-12-20T12:00:00Z", "person", "decision", "Applied", "", "", "",
                "", "", "", "", "yes"]
        for column in ("id", "kind", "confirmed", "corrects"):
            cells = list(base)
            cells[trail.COLUMNS.index(column)] = bad
            path.write_bytes(good + tables.row_text(cells).encode("utf-8"))
            code, _out, err = self.run_cli("trail", "show", app)
            self.assertEqual(code, 1, "a bad cell did not exit 1")
            self.assertTrue("x\\x1b\\u202e" in err and "\x1b" not in err and "\u202e" not in err,
                            "an error message printed a cell raw")


class ReportOut(TrailCase):
    """report --out never replaces something that is there."""

    REFUSAL = "cannot run: --out names a path that already exists\n"

    def setUp(self):
        super().setUp()
        self.app = self.started()

    def report(self, *args):
        return self.run_cli("report", self.app, "--html", *args)

    def test_out_that_already_exists_writes_nothing(self):
        kept = self.write("notes.txt", "keep these words")
        link = os.path.join(self.dir, "link.html")
        os.symlink(kept, link)
        dangling = os.path.join(self.dir, "dangling.html")
        os.symlink(os.path.join(self.dir, "not-there.html"), dangling)
        folder = os.path.join(self.dir, "a-folder")
        os.makedirs(folder)
        for target in (kept, link, dangling, folder, os.path.join(self.app, "trail.csv")):
            before = Path(self.app, trail.FILE).read_bytes()
            code, out, err = self.report("--out", target)
            self.assertTrue((code, out, err) == (2, "", self.REFUSAL), "an --out was not refused")
            self.assertTrue(Path(self.app, trail.FILE).read_bytes() == before,
                            "the trail was written over")
        self.assertTrue(Path(kept).read_text(encoding="utf-8") == "keep these words"
                        and os.path.islink(link) and os.path.islink(dangling)
                        and not os.path.exists(dangling), "a refused --out changed a path")

    def test_the_default_report_is_rewritten_however_out_names_it(self):
        default = os.path.join(self.app, trail_report.FILE)
        alias = os.path.join(self.dir, "alias")
        os.symlink(self.app, alias)
        for args in ((), ("--out", default), ("--out", os.path.join(alias, trail_report.FILE))):
            Path(default).write_bytes(b"an old page")
            code, _out, err = self.report(*args)
            self.assertEqual(code, 0, err)
            self.assertTrue(Path(default).read_bytes().startswith(b"<!DOCTYPE html>"),
                            "report.html was not rewritten")

    def test_a_refused_trail_still_exits_1_when_out_exists(self):
        kept = self.write("notes.txt", "keep these words")
        Path(self.app, trail.FILE).write_bytes(b"\xff\xfe not a table")
        code, _out, err = self.report("--out", kept)
        self.assertTrue(code == 1 and err.startswith("refused:"), "the trail was not refused")


class NoteEvidence(TrailCase):
    """note --evidence takes a file's path: an address is refused before anything is
    written, since it would be stored as a path that names a home folder."""

    REFUSAL = "cannot run: --evidence takes the path of a file, not an address\n"

    def setUp(self):
        super().setUp()
        self.app = self.started()

    def note(self, evidence):
        return self.run_cli("note", self.app, "--kind", "check", "--what", "Read it",
                            "--evidence", evidence)

    def test_an_address_is_refused_and_nothing_is_written(self):
        before = self.raw(self.app)
        for address in ("file:///Users/alex/private/x.pdf", "FILE:/Users/alex/private/x.pdf",
                        "https://example.com/offer", "  https://example.com/offer",
                        "file:x.pdf"):
            code, out, err = self.note(address)
            self.assertTrue((code, out, err) == (2, "", self.REFUSAL),
                            "an address was not refused")
            self.assertTrue(self.raw(self.app) == before, "a refused note changed the trail")

    def test_a_path_with_a_colon_in_a_name_is_taken(self):
        code, _out, err = self.note("notes/call 10:30.txt")
        self.assertEqual(code, 0, err)
        self.assertTrue(trail.read(self.app)[-1]["evidence"].endswith("notes/call 10:30.txt"),
                        "a path with a colon was not kept")

    def test_a_folder_is_shown_as_a_folder_not_as_missing(self):
        os.mkdir(os.path.join(self.app, "samples"))
        self.assertEqual(self.note(os.path.join(self.app, "samples"))[0], 0)
        self.assertEqual(self.note(os.path.join(self.app, "gone.txt"))[0], 0)
        folder, gone = trail.show(self.app).splitlines()[-2:]
        self.assertTrue(folder.endswith("(a folder, not a file)"), "a folder read as missing")
        self.assertTrue(gone.endswith("(not found)"), "a missing file was not reported")


class LinkedReport(TrailCase):
    """The application's own report.html is rewritten, but a link there is left alone."""

    REFUSAL = ("cannot run: report.html in the application folder is a link, so it is not "
               "written\n")

    def setUp(self):
        super().setUp()
        self.app = self.started()
        self.default = os.path.join(self.app, trail_report.FILE)

    def report(self, *args):
        return self.run_cli("report", self.app, "--html", *args)

    def test_a_linked_report_is_not_written(self):
        # Targets outside the record folder and inside the application folder.
        outside = self.write("mine.txt", "keep these words")
        inside = os.path.join(self.app, "mine.txt")
        Path(inside).write_text("keep these words", encoding="utf-8")
        missing = [os.path.join(folder, "not-there.txt") for folder in (self.dir, self.app)]
        for leads in [outside, inside] + missing:
            os.symlink(leads, self.default)
            for args in ((), ("--out", self.default)):
                code, out, err = self.report(*args)
                self.assertTrue((code, out, err) == (2, "", self.REFUSAL),
                                "a linked report.html was not refused")
                self.assertTrue(os.path.islink(self.default)
                                and os.readlink(self.default) == leads, "the link changed")
            os.remove(self.default)
        for kept in (outside, inside):
            self.assertTrue(Path(kept).read_text(encoding="utf-8") == "keep these words",
                            "a link's target was written")
        self.assertFalse(any(os.path.lexists(path) for path in missing),
                         "a dangling link's target was made")

    def test_a_damaged_trail_still_exits_1_at_a_linked_report(self):
        os.symlink(os.path.join(self.dir, "not-there.txt"), self.default)
        Path(self.app, trail.FILE).write_bytes(b"\xff\xfe not a table")
        code, _out, err = self.report()
        self.assertTrue(code == 1 and err.startswith("refused:"), "the trail was not refused")

    def test_a_regular_report_is_rewritten(self):
        Path(self.default).write_bytes(b"an old page")
        code, _out, err = self.report()
        self.assertEqual(code, 0, err)
        self.assertTrue(Path(self.default).read_bytes().startswith(b"<!DOCTYPE html>"),
                        "report.html was not rewritten")


class VersionsError(TrailCase):
    """A versions file that cannot be read is named in the page without its folder."""

    def setUp(self):
        super().setUp()
        self.app = self.started()
        self.path = os.path.join(self.app, "resume.md")

    def says(self, rest):
        text = trail_report._versions(self.app, "resume")
        self.assertFalse(self.dir in text, "the page names a folder")
        self.assertTrue(text == '<p class="quiet">resume.md cannot be read: %s</p>' % rest,
                        "the message is not the file's name and the rest")

    def test_a_file_that_is_not_utf_8_is_named_without_its_folder(self):
        Path(self.path).write_bytes(b"\xff\xfe")
        self.says("resume.md is not UTF-8 text")

    def test_a_folder_in_the_file_s_place_is_named_without_its_folder(self):
        os.remove(self.path)
        os.mkdir(self.path)
        self.says("cannot read resume.md")

    def test_a_message_that_holds_the_path_twice_loses_both(self):
        error = storage.StorageError('%s line 4: bad; run "track-record drafts check %s"'
                                     % (self.path, self.path))
        with mock.patch.object(storage, "versions", side_effect=error):
            self.says("resume.md line 4: bad; run &quot;track-record drafts check "
                      "resume.md&quot;")


class ReportUnreadableVersions(TrailCase):
    """report --html still writes the page when a versions file cannot be read: it names the
    file, compares nothing and names no folder (decision-trail spec)."""

    def setUp(self):
        super().setUp()
        self.app = self.started()
        self.path = os.path.join(self.app, "resume.md")

    def page(self):
        code, _out, err = self.run_cli("report", self.app, "--html")
        self.assertTrue((code, err) == (0, ""), "the report was not written")
        return Path(self.app, trail_report.FILE).read_text(encoding="utf-8")

    def check(self, why):
        page = self.page()
        self.assertTrue("resume.md cannot be read: %s" % why in page, "the file is not named")
        self.assertFalse(self.dir in page, "the page names a folder")
        self.assertFalse('data-doc="resume"' in page, "an unreadable file was compared")
        code, _out, _err = self.run_cli("status", self.app)
        self.assertEqual(code, 2, "status changed")

    def test_a_file_that_is_not_utf_8(self):
        Path(self.path).write_bytes(b"\xff\xfe")
        self.check("resume.md is not UTF-8 text")

    def test_a_folder_in_the_file_s_place(self):
        os.remove(self.path)
        os.mkdir(self.path)
        self.check("cannot read resume.md")

    def test_a_letter_that_is_not_utf_8(self):
        Path(self.app, "letter.md").write_bytes(b"\xff\xfe")
        page = self.page()
        self.assertTrue("letter.md cannot be read: letter.md is not UTF-8 text" in page,
                        "the file is not named")
        self.assertFalse(self.dir in page, "the page names a folder")

    def test_a_readable_file_is_reported_as_before(self):
        page = self.page()
        self.assertFalse("cannot be read" in page, "a readable file was called unreadable")
        self.assertTrue("has one version" in page, "the versions section is missing")


class ReportEvidence(TrailCase):
    """An evidence cell shows a file inside the record folder from the application folder,
    text with no / \\ ~ or $ as written, and otherwise one fixed line, so the report names no
    folder outside the record folder there. trail.csv and trail show keep the whole path."""

    HOME_NAME = "zz-fake-home"
    LINE = "evidence is not a file inside this record folder; see trail.csv"
    BLANKS = [""] + [chr(n) for n in (0x20, 0x09, 0xA0, 0x200B, 0xFEFF, 0x2060, 0x180E, 0x34F,
                                      0xFE0F, 0x3164, 0x2800, 0x01)]

    def setUp(self):
        super().setUp()
        self.app = self.started()
        self.record = os.path.dirname(os.path.dirname(self.app))
        self.home = os.path.join(self.dir, self.HOME_NAME)
        self.private = os.path.join(self.home, "zz-private")
        os.makedirs(self.private)
        os.makedirs(os.path.join(self.record, "sources"), exist_ok=True)
        Path(self.record, "sources", "inside.txt").write_text("invented", encoding="utf-8")
        # "~" means the invented home; an account nobody has stays unexpanded, as it would.
        patched = mock.patch.object(
            os.path, "expanduser", lambda p: self.home + p[1:]
            if p == "~" or p.startswith("~/") else p)
        patched.start()
        self.addCleanup(patched.stop)

    def shows(self, evidence, expected):
        self.assertTrue(self.cells(evidence) == expected,
                        "an evidence cell does not show what it should")

    def cells(self, evidence):
        """The evidence cell of a new check row, as the timeline and the Checks table show
        it, after asserting that the page names neither the home nor its private folder."""
        ident = trail.append(self.app, "check", "Read it", evidence=evidence, clock=fixed_clock)
        return self.shown(ident)

    def shown(self, ident):
        """The evidence cell of the row ident in the timeline, and for a check row the same
        in the Checks table, on a page that names neither the home nor its private folder."""
        text = trail_report.page(self.record, self.app, clock=fixed_clock)
        self.assertFalse(self.HOME_NAME in text or "zz-private" in text,
                         "the page names a folder outside the record folder")
        timeline, checks = text.split("<h2>Checks</h2>", 1)
        in_timeline = timeline.split("<td>%s</td>" % ident, 1)[1].split("</tr>", 1)[0]
        first = in_timeline.split("<td>")[-3].split("</td>")[0].split("<br>")[0]
        kinds = [row["kind"] for row in trail.read(self.app) if row["id"] == ident]
        if kinds == ["check"]:
            self.assertTrue("<td>%s</td>" % ident in checks,
                            "a check row is missing from the Checks table")
            in_checks = checks.split("<td>%s</td>" % ident, 1)[1].split("</tr>", 1)[0]
            second = in_checks.split("<td>")[2].split("</td>")[0]
            self.assertTrue(first == second, "the two tables show different evidence")
        else:
            self.assertFalse("<td>%s</td>" % ident in checks,
                             "a row that is not a check is in the Checks table")
        return first

    def offer(self):
        """An invented file in the private folder."""
        path = os.path.join(self.private, "offer.pdf")
        Path(path).write_text("invented", encoding="utf-8")
        return path

    def test_an_absolute_path_outside_shows_the_line(self):
        self.shows(os.path.join(self.private, "offer.pdf"), self.LINE)

    def test_a_relative_path_climbing_out_shows_the_line(self):
        path = os.path.relpath(os.path.join(self.private, "climb.txt"), self.app)
        self.shows(path, self.LINE)
        self.shows("x/../" + path, self.LINE)

    def test_a_path_from_the_home_folder_shows_the_line(self):
        self.shows("~/zz-private/tilde.txt", self.LINE)
        self.shows("~nobody-zz/zz-private/other.txt", self.LINE)

    def test_a_folder_outside_is_not_named(self):
        for folder in ("~", "~/zz-private", self.private, self.home + "/gone/"):
            self.shows(folder, self.LINE)

    def test_a_link_in_the_record_folder_that_leaves_it_is_outside(self):
        target = os.path.join(self.private, "real.txt")
        Path(target).write_text("invented", encoding="utf-8")
        link = os.path.join(self.record, "sources", "linked.txt")
        os.symlink(target, link)
        self.shows(link, self.LINE)

    def test_a_path_inside_the_record_folder_is_shown_from_the_application_folder(self):
        inside = os.path.join(self.record, "sources", "inside.txt")
        self.shows(inside, "../../sources/inside.txt")
        self.shows(os.path.join(self.app, "posting.md"), "posting.md")
        self.shows("../../sources/inside.txt", "../../sources/inside.txt")

    def test_a_linked_application_folder_does_not_name_the_way_to_the_record(self):
        moved = os.path.join(self.private, "moved-app")
        os.rename(self.app, moved)
        os.symlink(moved, self.app)
        self.shows(os.path.join(self.record, "sources", "inside.txt"), self.LINE)
        self.shows("posting.md", "posting.md")

    def reported(self, app, stored):
        """The evidence cells that `report APP --html` writes for each stored value, after
        asserting that neither the page nor the screen names the private folder."""
        idents = [trail.append(app, "check", "Read it", evidence=value, clock=fixed_clock)
                  for value in stored]
        code, out, err = self.run_cli("report", app, "--html")
        self.assertEqual(code, 0, err)
        text = Path(app, trail_report.FILE).read_text(encoding="utf-8")
        self.assertFalse("zz-private" in text + out + err,
                         "report names a folder outside the record folder")
        self.assertTrue(out.startswith("wrote ") and not err, "report printed something else")
        timeline = text.split("<h2>Checks</h2>", 1)[0]
        return [timeline.split("<td>%s</td>" % ident, 1)[1].split("</tr>", 1)[0]
                .split("<td>")[-3].split("</td>")[0].split("<br>")[0] for ident in idents]

    def values(self):
        """An outside file, a file in the record folder by two spellings, and a bare name."""
        return [self.offer(), os.path.join(self.record, "sources", "inside.txt"),
                "../../sources/inside.txt", "posting.md"]

    INSIDE = [LINE, "../../sources/inside.txt", "../../sources/inside.txt", "posting.md"]

    def test_report_through_a_linked_application_folder_shows_the_line(self):
        link = os.path.join(self.home, "Desktop", "job")
        os.makedirs(os.path.dirname(link))
        os.symlink(self.app, link)
        cells = self.reported(link, self.values())
        self.assertEqual(cells, [self.LINE, self.LINE, self.LINE, "posting.md"])
        self.assertFalse(self.HOME_NAME in Path(link, trail_report.FILE).read_text("utf-8"),
                         "the page names the home folder")

    def test_report_through_a_linked_record_folder_shows_relative_paths(self):
        kept = os.path.join(self.home, "kept")
        os.symlink(self.record, kept)
        app = os.path.join(kept, "applications", os.path.basename(self.app))
        stored = self.values() + [os.path.join(kept, "sources", "inside.txt")]
        self.assertEqual(self.reported(app, stored), self.INSIDE + ["../../sources/inside.txt"])

    def test_report_with_no_link_shows_relative_paths(self):
        self.assertEqual(self.reported(self.app, self.values()), self.INSIDE)

    def job(self, *parts):
        """A place for an application folder that does not exist yet, its parent made."""
        path = os.path.join(*parts)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        return path

    def proves_nothing(self, app):
        """report on app shows the line for the outside file and the record's files alike."""
        cells = self.reported(app, self.values())
        self.assertEqual(cells, [self.LINE, self.LINE, self.LINE, "posting.md"])
        self.assertFalse(self.HOME_NAME in Path(app, trail_report.FILE).read_text("utf-8"),
                         "the page names the home folder")

    def test_report_on_a_copy_outside_the_record_shows_the_line(self):
        copy = self.job(self.home, "Desktop", "job")
        shutil.copytree(self.app, copy)
        self.proves_nothing(copy)

    def test_report_on_a_moved_application_folder_shows_the_line(self):
        moved = self.job(self.home, "Desktop", "job")
        os.rename(self.app, moved)
        self.proves_nothing(moved)

    def test_report_in_a_folder_with_only_the_layout_file_and_applications_shows_the_line(self):
        # Such a folder, a home folder for one, is not a record folder: it has no tables.
        # Known limit: a folder that also holds record/claims.csv and record/approvals.csv
        # counts as one, so report shows paths of files in it.
        shutil.copy(os.path.join(self.record, storage.LAYOUT_FILE), self.home)
        copy = self.job(self.home, "applications", "job")
        shutil.copytree(self.app, copy)
        own = os.path.join(self.private, "offer.pdf")
        Path(own).write_text("invented", encoding="utf-8")
        ident = trail.append(copy, "check", "Read it", evidence=own, clock=fixed_clock)
        code, _out, err = self.run_cli("report", copy, "--html")
        self.assertEqual(code, 0, err)
        text = Path(copy, trail_report.FILE).read_text(encoding="utf-8")
        self.assertFalse("zz-private" in text or "../" in text,
                         "report names a folder outside the record folder")
        self.assertTrue(ident in text and self.LINE in text, "the row is not on the page")

    def test_one_missing_approval_table_proves_nothing(self):
        for name in (storage.CLAIMS_CSV, storage.APPROVALS_CSV):
            path = os.path.join(self.record, name)
            os.rename(path, path + ".away")
            self.shows(os.path.join(self.record, "sources", "inside.txt"), self.LINE)
            os.rename(path + ".away", path)

    def test_report_under_applications_with_no_layout_file_shows_the_line(self):
        copy = self.job(self.home, "applications", "job")
        shutil.copytree(self.app, copy)
        self.proves_nothing(copy)

    def test_report_in_a_record_folder_but_not_under_applications_shows_the_line(self):
        copy = self.job(self.record, "drafts", "job")
        shutil.copytree(self.app, copy)
        self.proves_nothing(copy)

    def test_report_with_the_layout_file_removed_shows_the_line(self):
        os.remove(os.path.join(self.record, storage.LAYOUT_FILE))
        self.proves_nothing(self.app)

    def test_a_layout_file_that_cannot_be_read_proves_nothing(self):
        # Asked of the function: report does not run for such a record folder.
        Path(self.record, storage.LAYOUT_FILE).write_text("not a layout", encoding="utf-8")
        value = os.path.join(self.record, "sources", "inside.txt")
        self.assertTrue(trail_report._shown_evidence(value, self.record, self.app) == self.LINE,
                        "a layout file that cannot be read proved the record folder")

    def second_record(self):
        """A second record folder, under the home folder, with one file of its own."""
        second = os.path.join(self.home, "second")
        os.makedirs(os.path.join(second, "sources"))
        os.makedirs(os.path.join(second, "applications"))
        shutil.copy(os.path.join(self.record, storage.LAYOUT_FILE), second)
        shutil.copytree(os.path.join(self.record, "record"), os.path.join(second, "record"))
        Path(second, "sources", "own.txt").write_text("invented", encoding="utf-8")
        return second

    def test_report_on_a_copy_in_a_second_record_folder_shows_only_its_files(self):
        second = self.second_record()
        copy = os.path.join(second, "applications", "job")
        shutil.copytree(self.app, copy)
        stored = self.values() + [os.path.join(second, "sources", "own.txt")]
        self.assertEqual(self.reported(copy, stored),
                         [self.LINE, self.LINE, self.LINE, "posting.md", "../../sources/own.txt"])

    def test_report_through_a_link_in_a_second_record_folder_shows_the_line(self):
        second = self.second_record()
        link = os.path.join(second, "applications", "job")
        os.symlink(self.app, link)
        stored = self.values() + [os.path.join(second, "sources", "own.txt")]
        self.assertEqual(self.reported(link, stored),
                         [self.LINE, self.LINE, self.LINE, "posting.md", self.LINE])

    def test_report_on_a_copy_under_the_records_applications_shows_relative_paths(self):
        copy = os.path.join(self.record, "applications", "job")
        shutil.copytree(self.app, copy)
        self.assertEqual(self.reported(copy, self.values()), self.INSIDE)

    def test_report_by_name_shows_relative_paths(self):
        config.write_config(self.record, self.env)
        name = os.path.basename(self.app)
        self.assertEqual(application.application(name, self.env, folder=self.record),
                         (self.record, self.app))
        for stored in self.values():
            trail.append(self.app, "check", "Read it", evidence=stored, clock=fixed_clock)
        code, _out, err = self.run_cli("report", name, "--html")
        self.assertEqual(code, 0, err)
        text = Path(self.app, trail_report.FILE).read_text(encoding="utf-8")
        self.assertTrue("<td>../../sources/inside.txt<br>" in text and "zz-private" not in text,
                        "report by name does not show a record file's path")

    def test_a_file_address_outside_shows_the_line(self):
        offer = self.offer()
        for stored in ("file:" + offer, "tests/FILE:" + offer,
                       "file://" + os.path.join(self.private, "x%20y.pdf"),
                       "file://" + os.path.join(self.private, "a%00b.pdf"),
                       "file://" + os.path.join(self.private, "r%C3%A9sum%C3%A9.pdf")):
            self.shows(stored, self.LINE)
        self.assertFalse("file:" in trail_report.page(self.record, self.app, clock=fixed_clock),
                         "the page still holds an address")

    def test_a_file_address_inside_the_record_shows_the_line(self):
        inside = os.path.join(self.record, "sources", "inside.txt")
        self.shows("file://" + inside, self.LINE)

    def test_a_file_address_inside_a_sentence_shows_the_line(self):
        self.shows("see file:///x", self.LINE)

    def test_only_text_without_the_four_characters_is_shown_as_written(self):
        for written in ("posting.md", "a phone call on Monday", "", " a phone call on Monday",
                        "\t" + chr(0xA0) + "a phone call on Monday"):
            self.shows(written, written)
        for hidden in ("notes/plain.txt", chr(0x200B) + "notes/plain.txt", "./run.txt",
                       "~3 emails", "costs $3", "a\\b", "https://example.com/offer"):
            self.shows(hidden, self.LINE)

    def test_no_blank_before_a_path_that_leaves_lets_it_show(self):
        offer = self.offer()
        stored = (offer, "~/zz-private/offer.pdf", "file://" + offer,
                  os.path.relpath(offer, self.app))
        self.assertTrue(stored[3].startswith("../../../"), "the relative path does not climb")
        for blank in self.BLANKS:
            for value in stored:
                with self.subTest(blank=ascii(blank), value=value[:5]):
                    # A path alone that leaves the record folder, or one after a blank.
                    self.shows(blank + value, self.LINE)

    def test_a_path_inside_other_words_shows_the_line(self):
        offer = self.offer()
        for written in ("see " + offer, "[offer](%s)" % offer, offer + " then call",
                        "see file:" + offer, "~zz-private/offer.pdf",
                        self.private + " then call", "x /zz-private/offer.pdf"):
            with self.subTest(written=written[:5]):
                self.shows(written, self.LINE)

    def test_a_variable_or_a_relative_path_to_no_file_shows_the_line(self):
        self.offer()
        for written in ("$HOME/zz-private/offer.pdf", "notes/$HOME/zz-private/offer.pdf",
                        "../$HOME/zz-private/offer.pdf",
                        chr(0xA0) + "./../../../zz-private/offer.pdf", "zz-private/offer.pdf",
                        "x ../zz-private/offer.pdf", "zz-private\\offer.pdf"):
            with self.subTest(written=ascii(written)):
                self.shows(written, self.LINE)

    def test_what_is_not_a_file_inside_the_record_shows_the_line(self):
        sibling = self.record + "-other"
        os.makedirs(sibling)
        Path(sibling, "next.txt").write_text("invented", encoding="utf-8")
        os.makedirs(os.path.join(self.record, "sources", "folder"))
        link = os.path.join(self.record, "sources", "leaves.txt")
        os.symlink(self.offer(), link)
        for written in (os.path.join(self.record, "sources", "missing.txt"),
                        os.path.join(self.record, "sources", "folder"),
                        os.path.join(sibling, "next.txt"), link,
                        "../../sources/" + "a" * 5000):
            with self.subTest(written=written[-12:]):
                self.shows(written, self.LINE)

    def looked_up(self, value):
        """What the page shows for value, and every path given to realpath, stat, lstat or
        isfile on the way."""
        seen = []

        def recorder(real):
            def call(path, *args, **kwargs):
                seen.append(str(path))
                return real(path, *args, **kwargs)
            return call

        with mock.patch.object(os.path, "realpath", recorder(os.path.realpath)), \
                mock.patch.object(os.path, "isfile", recorder(os.path.isfile)), \
                mock.patch.object(os, "stat", recorder(os.stat)), \
                mock.patch.object(os, "lstat", recorder(os.lstat)):
            shown = trail_report._shown_evidence(value, self.record, self.app)
        return shown, seen

    def test_a_network_path_is_never_looked_up(self):
        back = "\\"
        for written in (back * 2 + "zz-server" + back + "share" + back + "x",
                        "//zz-server/share/x", back + "/zz-server/share/x",
                        "/" + back + "zz-server/share/x",
                        back * 2 + "?" + back + "UNC" + back + "zz-server" + back + "share"):
            with self.subTest(written=written):
                shown, seen = self.looked_up(written)
                self.assertEqual(shown, self.LINE)
                self.assertFalse([path for path in seen if "zz-server" in path],
                                 "a network path was looked up")

    def test_a_home_folder_on_a_network_share_is_never_looked_up(self):
        for home in ("//zz-server/share", "\\\\zz-server\\share"):
            with self.subTest(home=home), mock.patch.object(
                    os.path, "expanduser",
                    lambda p, home=home: home + p[1:] if p.startswith("~") else p):
                shown, seen = self.looked_up("~/x")
                self.assertEqual(shown, self.LINE)
                self.assertFalse([path for path in seen if "zz-server" in path],
                                 "a network path was looked up")

    def test_a_local_evidence_path_is_still_looked_up_and_resolves(self):
        for written in ("../../sources/inside.txt",
                        os.path.join(self.record, "sources", "inside.txt")):
            with self.subTest(written=written[-12:]):
                shown, seen = self.looked_up(written)
                self.assertEqual(shown, "../../sources/inside.txt")
                self.assertTrue([path for path in seen if path.endswith("inside.txt")],
                                "the recorder saw no lookup")

    def test_a_value_with_a_nul_byte_shows_the_line(self):
        # Asked of the function: a trail file with a NUL byte is not read by every Python.
        value = os.path.join(self.record, "sources", "a" + chr(0) + "b")
        self.assertTrue(trail_report._shown_evidence(value, self.record, self.app) == self.LINE,
                        "a NUL byte is not the line")

    def outside_note(self, *extra):
        """note, run from the application folder, with a relative path that leaves."""
        given = os.path.relpath(self.offer(), self.app)
        here = os.getcwd()
        os.chdir(self.app)
        try:
            code, _out, err = self.run_cli("note", self.app, "--kind", "check", "--what",
                                           "Read it", "--evidence", given, *extra)
        finally:
            os.chdir(here)
        self.assertEqual(code, 0, err)
        row = trail.read(self.app)[-1]
        self.assertTrue(os.path.isabs(row["evidence"]), "the outside path is not kept whole")
        return row["id"]

    def test_the_row_note_writes_shows_the_line(self):
        ident = self.outside_note()
        self.assertTrue(self.shown(ident) == self.LINE, "a note's row does not show the line")

    def test_the_rows_of_a_confirmed_quote_show_no_outside_folder(self):
        ident = self.outside_note("--quote", "--actor", "agent")
        code, _out, err = self.run_cli("trail", "confirm", self.app, ident, "--text", "Read it")
        self.assertEqual(code, 0, err)
        confirmation = trail.read(self.app)[-1]["id"]
        self.assertTrue(self.shown(ident) == self.LINE, "the quoted row does not show the line")
        self.assertTrue(self.shown(confirmation) == "", "the confirming row shows evidence")

    def test_the_row_version_writes_shows_the_saved_file(self):
        source = os.path.join(self.private, "new.md")
        Path(source).write_text(PAGE, encoding="utf-8")
        code, _out, err = self.run_cli("version", self.app, "resume", "--from", source,
                                       "--change", "tightened the summary")
        self.assertEqual(code, 0, err)
        self.assertTrue(self.shown(trail.read(self.app)[-1]["id"]) == "resume.md",
                        "a version's row does not show the saved file")

    def test_the_row_start_writes_shows_the_saved_posting(self):
        posting = os.path.join(self.private, "posting.txt")
        Path(posting).write_text(POSTING.replace("Office Manager", "Office Clerk"),
                                 encoding="utf-8")
        code, _out, err = self.run_cli("start", "--resume", self.write("cv.txt", RESUME),
                                       "--posting", posting, "--folder", self.record)
        self.assertEqual(code, 0, err)
        apps = os.path.join(self.record, "applications")
        others = [os.path.join(apps, name) for name in os.listdir(apps)
                  if os.path.join(apps, name) != self.app]
        self.assertEqual(len(others), 1, "start did not make one more application")
        self.app = others[0]
        self.assertTrue(self.shown(trail.read(self.app)[0]["id"]) == "posting.md",
                        "start's row does not show the saved posting")

    def test_the_row_finish_writes_names_no_outside_folder(self):
        Hooks.approve_all(self)
        for document, text in (("resume", PAGE), ("letter", LETTER)):
            code, _out, err = self.run_cli("version", self.app, document, "--from",
                                           self.write(document + "-in.md", text), "--change",
                                           "first text")
            self.assertEqual(code, 0, err)
        code, _out, err = self.run_cli("finish", self.app)
        self.assertEqual(code, 0, err)
        row = trail.read(self.app)[-1]
        self.assertTrue(row["to"] == "finished files made", "finish wrote no row")
        self.assertTrue(self.shown(row["id"]) == row["evidence"],
                        "finish's row does not show its evidence")

    def test_the_trail_and_trail_show_keep_the_whole_path(self):
        path = os.path.join(self.private, "offer.pdf")
        Path(path).write_text("invented", encoding="utf-8")
        self.cells(path)
        row = trail.read(self.app)[-1]
        self.assertTrue(row["evidence"] == path and len(row["sha256"]) == 64,
                        "trail.csv no longer holds the whole path")
        _code, out, _err = self.run_cli("trail", "show", self.app)
        self.assertTrue("evidence: %s sha256 %s" % (path, row["sha256"]) in out,
                        "trail show changed")


class Report(TrailCase):
    """The HTML report (spec section 6)."""

    def built(self):
        app = self.started()
        self.run_cli("version", app, "resume", "--from", self.write("new.md", PAGE),
                     "--change", "tightened the summary")
        Path(app, "claims-run.txt").write_bytes(b"claims: 0 findings, invented\n")
        self.run_cli("note", app, "--kind", "check", "--what", "Ran the claim check",
                     "--evidence", os.path.join(app, "claims-run.txt"))
        self.run_cli("note", app, "--kind", "decision", "--what",
                     "<script>planted()</script> see https://example.com/role")
        self.run_cli("note", app, "--kind", "fact-given", "--what",
                     "I ran the Springfield office alone", "--quote")
        return app

    def page(self, app):
        record = os.path.dirname(os.path.dirname(app))
        return trail_report.page(record, app, clock=fixed_clock)

    def test_the_page_names_no_address(self):
        text = self.page(self.built())
        self.assertFalse("http://" in text or "https://" in text,
                         "the page holds an address")

    def test_the_page_holds_every_row_id(self):
        app = self.built()
        text = self.page(app)
        ids = [row["id"] for row in trail.read(app)]
        self.assertTrue(len(ids) == 5 and all(("<td>%s</td>" % i) in text for i in ids),
                        "a row id is missing from the page")

    def test_a_planted_script_is_escaped(self):
        text = self.page(self.built())
        self.assertFalse("<script>planted" in text, "the planted script is in the page bare")
        self.assertTrue("&lt;script&gt;planted()&lt;/script&gt;" in text,
                        "the planted cell is not shown escaped")

    def test_an_unconfirmed_quote_is_withheld_until_confirmed(self):
        app = self.built()
        text = self.page(app)
        self.assertFalse("Springfield office alone" in text, "a pending quote is shown")
        self.assertTrue('class="badge unconfirmed"' in text, "the badge is missing")
        trail.confirm(app, "T0005", "I ran the Springfield office alone", clock=fixed_clock)
        text = self.page(app)
        self.assertTrue("Springfield office alone" in text, "the confirmed words are missing")
        self.assertFalse('class="badge unconfirmed"' in text,
                         "the confirmed quote is still badged unconfirmed")

    def test_two_runs_with_a_fixed_clock_are_byte_identical(self):
        app = self.built()
        record = os.path.dirname(os.path.dirname(app))
        first = Path(trail_report.write(record, app, clock=fixed_clock)).read_bytes()
        second = Path(trail_report.write(record, app, clock=fixed_clock)).read_bytes()
        self.assertTrue(first == second, "two runs differ")
        self.assertTrue(b"Made 2026-12-20T12:00:00Z" in first, "the clock was not used")

    def test_a_check_row_shows_its_sha256(self):
        text = self.page(self.built())
        want = hashlib.sha256(b"claims: 0 findings, invented\n").hexdigest()
        self.assertTrue(('<td class="sha">%s</td>' % want) in text,
                        "the check row's sha256 is not listed")

    def test_the_step_board_and_open_steps_come_from_status(self):
        app = self.built()
        text = self.page(app)
        record = os.path.dirname(os.path.dirname(app))
        _info, rows, _warnings = application.status_board(record, app)
        self.assertTrue(all(trail_report.escape(step) in text for step, _s, _d in rows),
                        "a status step is missing from the board")
        self.assertTrue("Open steps for you" in text and "employer research" in text,
                        "the open steps are missing")

    def test_two_versions_can_be_compared(self):
        text = self.page(self.built())
        self.assertTrue('data-pair="v1-v2"' in text and 'class="added"' in text,
                        "the version comparison is missing")

    def test_the_command_writes_the_page_in_the_application_folder(self):
        app = self.built()
        code, out, _err = self.run_cli("report", app, "--html")
        self.assertEqual(code, 0, "report did not exit 0")
        self.assertTrue(os.path.isfile(os.path.join(app, "report.html")) and "wrote" in out,
                        "the page was not written in the application folder")

    def test_the_command_writes_where_out_says(self):
        app = self.built()
        out_path = os.path.join(self.dir, "elsewhere.html")
        code, _out, _err = self.run_cli("report", app, "--html", "--out", out_path)
        self.assertEqual(code, 0, "report --out did not exit 0")
        self.assertTrue(os.path.isfile(out_path), "the page was not written at --out")

    def test_the_command_needs_html(self):
        app = self.built()
        code, _out, _err = self.run_cli("report", app)
        self.assertEqual(code, 2, "report without --html did not exit 2")

    def test_a_damaged_trail_is_refused(self):
        app = self.built()
        path = os.path.join(app, trail.FILE)
        Path(path).write_bytes(Path(path).read_bytes() + b"T0099,broken\r\n")
        code, _out, _err = self.run_cli("report", app, "--html")
        self.assertEqual(code, 1, "a damaged trail did not exit 1")
        self.assertFalse(os.path.exists(os.path.join(app, "report.html")),
                         "a page was written from a damaged trail")


class ReportParts(TrailCase):
    """The parts of the report page one at a time (spec section 6)."""

    def setUp(self):
        super().setUp()
        self.app = self.started()
        self.record = os.path.dirname(os.path.dirname(self.app))

    def page(self):
        return trail_report.page(self.record, self.app, clock=fixed_clock)

    def section(self, title):
        return self.page().split("<h2>%s</h2>" % title, 1)[1].split("<h2>", 1)[0]

    def hand_row(self, actor, kind, what):
        path = os.path.join(self.app, trail.FILE)
        number = len(trail.read(self.app)) + 1
        with open(path, "ab") as handle:
            handle.write(tables.row_text([trail.ident(number), "2026-12-20T12:00:00Z", actor,
                                          kind, what, "", "", "", "", "", "", "", "yes"]
                                         ).encode("utf-8"))

    def test_a_hostile_actor_is_escaped_once_in_its_attribute_and_filter(self):
        self.hand_row('tool track-record 1"onmouseover=x&y', "decision", "Applied")
        text = self.page()
        self.assertFalse('"onmouseover' in text, "a quote in the actor broke its attribute")
        self.assertTrue('data-actor="tool track-record 1&quot;onmouseover=x&amp;y"' in text,
                        "the actor attribute is not escaped")
        self.assertTrue('<option value="tool track-record 1&quot;onmouseover=x&amp;y">' in text
                        and "&amp;amp;" not in text, "the actor filter is not escaped once")

    def test_the_page_says_what_it_does_not_record(self):
        self.assertTrue(('<p class="card">%s</p>' % trail_report.escape(trail_report.NOT_RECORDED))
                        in self.page()
                        and "withdrawals are not recorded" in
                        trail_report.NOT_RECORDED and "not complete" in
                        trail_report.NOT_RECORDED,
                        "the page does not say what it does not record")

    def test_a_narrow_screen_shows_each_row_as_a_card(self):
        # The page cannot be measured here; these are the rules that keep it inside a 390 px
        # screen: rows become cards below 800 px, each cell labelled, free text may break.
        self.run_cli("note", self.app, "--kind", "check", "--what", "Read it again")
        text = self.page()
        narrow = text.split("@media (max-width:800px){", 1)[1].split("</style>", 1)[0]
        self.assertTrue('<table id="timeline" class="rows">' in text
                        and '<table id="checks" class="rows">' in text,
                        "the two row tables are not marked for the narrow layout")
        self.assertTrue(".rows,.rows tbody,.rows tr,.rows td{display:block;width:auto}" in narrow
                        and ".rows thead{display:none}" in narrow,
                        "a narrow screen does not show rows as cards")
        self.assertTrue(all(('#timeline td:nth-child(%d)::before' % n) in narrow
                            for n in range(1, len(trail_report.TIMELINE_COLUMNS) + 1))
                        and all(('#checks td:nth-child(%d)::before' % n) in narrow
                                for n in range(1, len(trail_report.CHECK_COLUMNS) + 1)),
                        "a cell in the narrow layout has no label")
        self.assertTrue("[hidden]{display:none!important}" in text,
                        "a filtered-out row would show as a card")
        self.assertTrue("overflow-wrap:anywhere" in narrow and "select{max-width:100%}" in text,
                        "long text or a filter can run past a narrow screen")

    def test_the_kind_filter_lists_every_kind(self):
        text = self.page()
        self.assertTrue(all(('<option value="%s">' % kind) in text for kind in trail.KINDS),
                        "a kind is missing from the filter")

    def test_the_page_sets_a_strict_content_security_policy(self):
        self.assertTrue('<meta http-equiv="Content-Security-Policy" content="default-src '
                        "'none'; " in self.page(), "the content security policy is missing")

    def test_the_title_escapes_the_folder_name(self):
        moved = os.path.join(os.path.dirname(self.app), "example-<i>-role")
        os.rename(self.app, moved)
        self.app = moved
        text = self.page()
        self.assertTrue("<title>Decision trail: example-&lt;i&gt;-role</title>" in text,
                        "the title does not escape the folder name")

    def test_a_version_row_shows_from_and_to(self):
        self.run_cli("version", self.app, "resume", "--from", self.write("new.md", PAGE),
                     "--change", "tightened the summary")
        self.assertTrue("<td>v1 &rarr; v2</td>" in self.section("Timeline"),
                        "the version row does not show from and to")

    def test_evidence_with_a_file_shows_its_sha256_in_the_timeline(self):
        want = hashlib.sha256(Path(self.app, "posting.md").read_bytes()).hexdigest()
        self.assertTrue(('<span class="sha">%s</span>' % want) in self.section("Timeline"),
                        "the timeline does not show the evidence sha256")

    def test_the_checks_table_lists_only_check_rows(self):
        self.assertTrue("No check rows yet." in self.section("Checks"),
                        "a trail with no check row lists one")
        self.run_cli("note", self.app, "--kind", "check", "--what", "Read it again")
        checks = self.section("Checks")
        self.assertTrue("<td>T0002</td>" in checks and "<td>T0001</td>" not in checks,
                        "the Checks table does not list only check rows")
        self.assertTrue("no file" in checks, "a check without evidence does not say no file")

    def assertNoPage(self):
        out_path = os.path.join(self.dir, "elsewhere.html")
        for args in ((), ("--out", out_path)):
            code, _out, err = self.run_cli("report", self.app, "--html", *args)
            self.assertEqual(code, 1, "a report with nothing to show did not exit 1")
            self.assertTrue(err.startswith("refused:"), "the refusal does not say refused")
        self.assertFalse(os.path.exists(os.path.join(self.app, trail_report.FILE))
                         or os.path.exists(out_path), "a page was written")

    def test_a_trail_with_no_rows_writes_no_page(self):
        path = os.path.join(self.app, trail.FILE)
        Path(path).write_bytes(tables.data(list(trail.COLUMNS), []))
        self.assertNoPage()
        os.remove(path)
        self.assertNoPage()

    def test_a_trail_that_cannot_be_read_writes_no_page(self):
        Path(self.app, trail.FILE).write_bytes(b"\xff\xfe not a table")
        self.assertNoPage()

    def test_a_trail_with_rows_writes_a_page(self):
        code, _out, _err = self.run_cli("report", self.app, "--html")
        self.assertEqual(code, 0, "a trail with a row did not exit 0")
        self.assertTrue(os.path.getsize(os.path.join(self.app, trail_report.FILE)) > 0,
                        "the page is empty")

    def test_a_missing_requirement_map_is_named_with_what_to_do(self):
        path = os.path.join(self.app, "requirement-map.md")
        os.remove(path)
        for args in (("report", self.app, "--html"), ("status", self.app)):
            code, _out, err = self.run_cli(*args)
            self.assertEqual(code, 2, err)
            self.assertNotIn("Errno", err)
            self.assertIn("requirement-map.md is missing", err)
            self.assertIn("then run the same command again", err)
        Path(path).write_bytes(b"")
        code, _out, err = self.run_cli("report", self.app, "--html")
        self.assertEqual(code, 0, err)

    def test_the_step_board_marks_done_and_left_steps(self):
        board = self.section("Steps")
        _info, rows, _warnings = application.status_board(self.record, self.app)
        for step, state, _detail in rows:
            mark = "done" if state == "done" else "left"
            self.assertTrue(('<div class="step %s"><strong>%s</strong>'
                             % (mark, trail_report.escape(step))) in board,
                            "a step has the wrong mark")
        left = self.section("Open steps for you")
        self.assertTrue("posting saved" not in left and "employer research" in left,
                        "the open steps are not the steps left")

    def test_open_steps_say_when_nothing_is_left(self):
        self.assertTrue("Nothing is left" in trail_report._open_steps([("letter", "done", "")]),
                        "an all-done board does not say nothing is left")

    def test_the_version_comparison_opens_on_the_latest_pair(self):
        self.run_cli("version", self.app, "resume", "--from", self.write("new.md", PAGE),
                     "--change", "tightened the summary")
        text = self.section("Résumé versions")
        self.assertTrue('data-pair="v1-v2"><div class="card">' in text,
                        "the latest pair is not shown first")
        self.assertTrue('<select id="resume-a" data-doc-select="resume"><option value="v1" '
                        'selected>' in text and '<option value="v2" selected>' in text,
                        "the latest pair is not selected")
        self.assertTrue('data-pair="v1-v1" hidden><p class="quiet">Pick two different '
                        'versions.' in text, "a version paired with itself is compared")

    def test_two_versions_with_the_same_text_say_so(self):
        units = ["Kept 300 supply orders on time each year."]
        self.assertTrue("hold the same text" in trail_report._pair_html(units, units, False),
                        "the same text does not say so")

    def test_a_versions_file_that_cannot_be_read_is_named(self):
        with mock.patch.object(storage, "versions",
                               side_effect=storage.StorageError("not the drafts form")):
            text = trail_report._versions(self.app, "resume")
        self.assertTrue("resume.md cannot be read: not the drafts form" in text,
                        "a versions file that cannot be read is not named")


class Withheld(TrailCase):
    """A row still waiting for confirmation has its words withheld in every section of the
    page, every attribute and the script; once confirmed they show (spec section 6)."""

    def page(self, app):
        record = os.path.dirname(os.path.dirname(app))
        return trail_report.page(record, app, clock=fixed_clock)

    def section(self, text, title):
        return text.split("<h2>%s</h2>" % title, 1)[1].split("<h2>", 1)[0]

    def quote(self, app, kind, what, *extra):
        code, _out, _err = self.run_cli("note", app, "--kind", kind, "--what", what,
                                        "--quote", "--actor", "agent", *extra)
        self.assertEqual(code, 0, "note --quote did not exit 0")
        return trail.read(app)[-1]["id"]

    def test_each_kind_of_quote_is_withheld_everywhere_until_confirmed(self):
        app = self.started()
        Path(app, "run.txt").write_bytes(b"check run, invented\n")
        for kind in trail.KINDS:
            if kind == "correction":
                continue
            word = "PLANTED%sWORD" % kind.replace("-", "").upper()
            extra = ("--evidence", os.path.join(app, "run.txt")) if kind == "check" else ()
            ident = self.quote(app, kind, "Alex said %s at Example Corp" % word, *extra)
            self.assertFalse(word in self.page(app), "a pending quote's words are in the page")
            trail.confirm(app, ident, "Alex said %s at Example Corp" % word, clock=fixed_clock)
            text = self.page(app)
            self.assertTrue(word in self.section(text, "Timeline"),
                            "the confirmed words are not in the timeline")
            if kind == "check":
                self.assertTrue(word in self.section(text, "Checks"),
                                "the confirmed check words are not in the Checks table")

    def withheld_cell(self, option):
        """Plant a word in one cell of a quote: absent from the page while pending, in the
        timeline once confirmed."""
        app = self.started()
        word = "PLANTED%sWORD" % option.strip("-").upper()
        what = word if option == "--what" else "I ran the Springfield office"
        extra = () if option == "--what" else (option, "she said %s" % word)
        ident = self.quote(app, "fact-given", what, *extra)
        self.assertFalse(word in self.page(app), "a pending quote's cell is in the page")
        trail.confirm(app, ident, what, clock=fixed_clock)
        self.assertTrue(word in self.section(self.page(app), "Timeline"),
                        "a confirmed quote's cell is not shown")

    def test_the_what_of_a_pending_quote_is_withheld_until_confirmed(self):
        self.withheld_cell("--what")

    def test_the_why_of_a_pending_quote_is_withheld_until_confirmed(self):
        self.withheld_cell("--why")

    def test_the_refs_of_a_pending_quote_are_withheld_until_confirmed(self):
        self.withheld_cell("--refs")

    def test_a_pending_check_quote_is_withheld_in_the_checks_table(self):
        app = self.started()
        Path(app, "run.txt").write_bytes(b"check run, invented\n")
        self.quote(app, "check", "PLANTEDCHECKWORD ran clean", "--evidence",
                   os.path.join(app, "run.txt"))
        checks = self.section(self.page(app), "Checks")
        self.assertFalse("PLANTEDCHECKWORD" in checks, "the Checks table shows a pending quote")
        self.assertTrue("words withheld until confirmed" in checks,
                        "the Checks table does not say the words are withheld")

    def test_a_quote_confirmed_in_other_words_points_to_the_confirmation(self):
        app = self.started()
        ident = self.quote(app, "fact-given", "PLANTEDOLDWORD led the move")
        new = trail.confirm(app, ident, "I led the office move", clock=fixed_clock)
        text = self.page(app)
        self.assertFalse("PLANTEDOLDWORD" in text, "words the person did not confirm show")
        self.assertTrue(("the confirmed words are in %s" % new) in text,
                        "the row does not point to its confirmation")


if __name__ == "__main__":
    unittest.main()
