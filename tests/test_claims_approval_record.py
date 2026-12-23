"""Tests for ``track-record claims --require-approval-record``. All data here is invented.

The known answers R5.1 to R5.12 are those of claims.md revision 5, on its list L5. The other
tests cover what a gate on a record can get wrong: a record it half reads, a key that leaves a
part of the entry out, and a key that drifts from the one ``approve`` writes.
"""

import builtins
import hashlib
import os
import sys
import unittest
from unittest import mock

from tests.support.cli import run_cli
from tests.support.workspace import Workspace

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "src")
sys.path.insert(0, SRC)

import career_track_record.approve as approve  # noqa: E402
import career_track_record.claims as claims  # noqa: E402
from tests import test_claims  # noqa: E402

FLAG = "--require-approval-record"
L5_HASH = "465d4a9fda95f77d7d5e4d2cde0074f8c83bea4eb49eeb56849dd1a92f366f10"
SHOWN = "915cf12291d12456d2d264b34f5937c2ee5dc661d48839179ecec3277c0269f9"
SENTENCE = "Led forty engineers."
SOURCE = "sources/resume-2019.txt"
QUOTE = "Led forty engineers"
HELD = "Led forty engineers at Example Corp.\n"
L5 = "approved\t%s\t%s\nquote\t%s\n" % (SENTENCE, SOURCE, QUOTE)

OK = "OK    f.txt: 1 sentences, all approved (control found)\n"
NO_RECORD = "approved, entry #1: no approval record\n"
WITHDRAWN = "approval withdrawn, entry #1\n"
CANNOT_READ = "cannot run: cannot read approvals.tsv\n"


def row(decision, key=L5_HASH):
    shown = "none" if decision == "withdrawn" else SHOWN
    return "2026-01-05\t%s\t%s\t%s\n" % (decision, key, shown)


def rows(*decisions):
    return "".join(row(decision) for decision in decisions)


class RecordCase(unittest.TestCase):
    def setUp(self):
        self.workspace = Workspace().__enter__()
        self.addCleanup(self.workspace.__exit__, None, None, None)
        self.dir = os.path.realpath(str(self.workspace.root))
        os.mkdir(os.path.join(self.dir, "sources"))
        self.write(SOURCE, HELD)
        self.write("L5", L5)
        self.write("f.txt", SENTENCE + "\n")

    def write(self, name, text):
        """Write bytes as given and text as UTF-8, with no line-end translation."""
        data = text if isinstance(text, bytes) else text.encode("utf-8")
        self.workspace.path(name).write_bytes(data)

    def claims(self, extra=(FLAG,), list_name="L5", control="engineers", files=("f.txt",)):
        """Run the gate in this process. The environment holds only PATH, as the child
        process's did, so no config, home folder or barred list of the machine is read."""
        args = ["claims", "--list", list_name, "--control", control] + list(extra) + list(files)
        with mock.patch.dict("os.environ", {"PATH": "/usr/bin:/bin"}, clear=True):
            return run_cli(args, cwd=self.dir)

    def gives(self, got, code, out, err=""):
        """A whole result, to the byte. A failure prints nothing the run wrote."""
        self.assertTrue(got == (code, out, err), "the run did not give the expected result")


class WithdrawnClosestLine(RecordCase):
    """claims.md revision 12: with the flag, a withdrawn entry is not offered as the closest
    approved sentence."""

    NEAR = "Led fifty engineers."
    NONE = ("    closest approved sentence: none (more than half the words differ from every "
            "approved sentence)\n")
    METHOD = ("closest approved sentence: the approved entry with the fewest changed words, ties "
              "to the lower entry; shown only, it approves nothing\n")
    FAIL = ("FAIL  f.txt: 1 of 1 sentences not approved\n"
            "f.txt:1: unlisted: Led fifty engineers.\n")

    def test_r12_2_the_withdrawn_entry_is_not_offered(self):
        self.write("approvals.tsv", rows("approved", "withdrawn"))
        self.write("f.txt", self.NEAR + "\n")
        self.gives(self.claims(), 1, self.FAIL + self.NONE + self.METHOD + WITHDRAWN)

    def test_the_next_close_entry_is_offered(self):
        other = "Led forty other engineers."
        self.write("L5", L5 + "approved\t%s\n" % other)
        self.write("approvals.tsv", rows("approved", "withdrawn"))
        self.write("f.txt", self.NEAR + "\n")
        out = self.claims()[1]
        self.assertTrue("closest approved sentence, entry #2 " in out
                        and "entry #1 (" not in out, "the withdrawn entry was offered")

    def test_an_entry_approved_again_is_offered(self):
        self.write("approvals.tsv", rows("approved", "withdrawn", "approved"))
        self.write("f.txt", self.NEAR + "\n")
        self.assertTrue("closest approved sentence, entry #1 " in self.claims()[1],
                        "an entry approved again was not offered")

    def test_without_the_flag_it_is_offered(self):
        self.write("approvals.tsv", rows("approved", "withdrawn"))
        self.write("f.txt", self.NEAR + "\n")
        self.assertTrue("closest approved sentence, entry #1 " in self.claims(extra=())[1],
                        "without the flag the entry was left out")


class KnownAnswers(RecordCase):
    def test_r5_1_an_approval_row_passes_with_the_output_of_a_run_without_the_flag(self):
        self.write("approvals.tsv", rows("approved"))
        self.gives(self.claims(), 0, OK)
        self.gives(self.claims(extra=()), 0, OK)

    def test_r5_2_no_record_file_fails(self):
        self.gives(self.claims(), 1, OK + NO_RECORD)

    def test_r5_3_a_changed_source_field_has_no_record(self):
        self.write("sources/resume-2020.txt", HELD)
        self.write("L5", L5.replace("resume-2019", "resume-2020"))
        self.write("approvals.tsv", rows("approved"))
        self.gives(self.claims(), 1, OK + NO_RECORD)

    def test_r5_4_a_later_withdrawal_fails(self):
        self.write("approvals.tsv", rows("approved", "withdrawn"))
        self.gives(self.claims(), 1, OK + WITHDRAWN)

    def test_r5_5_an_approval_after_the_withdrawal_passes(self):
        self.write("approvals.tsv", rows("approved", "withdrawn", "approved"))
        self.gives(self.claims(), 0, OK)

    def test_r5_6_a_refused_row_alone_is_no_record(self):
        self.write("approvals.tsv", rows("refused"))
        self.gives(self.claims(), 1, OK + NO_RECORD)

    def test_r5_7_without_the_flag_revision_4_answers_are_unchanged(self):
        """The record here is a folder: a run that opened it could not go ahead."""
        os.mkdir(os.path.join(self.dir, "approvals.tsv"))
        self.write("L1", test_claims.L1)
        for number, (text, control, extra, out, expected) in test_claims.CASES.items():
            with self.subTest(case=number):
                self.write("f.txt", text)
                self.gives(self.claims(extra=extra, list_name="L1", control=control),
                           expected, out)

    def test_r5_7_without_the_flag_the_record_is_not_opened(self):
        self.write("approvals.tsv", rows("approved"))
        seen = []
        real = builtins.open

        def watching(path, *args, **kwargs):
            seen.append(os.path.basename(str(path)))
            return real(path, *args, **kwargs)

        arguments = {"list_path": os.path.join(self.dir, "L5"), "controls": ["engineers"],
                     "files": [os.path.join(self.dir, "f.txt")]}
        with mock.patch("builtins.open", watching):
            code = claims.run(**arguments).exit_code
        self.assertEqual(code, 0, "the run without the flag did not exit 0")
        self.assertTrue("L5" in seen, "the watched open saw nothing of the run")
        self.assertTrue("approvals.tsv" not in seen, "the record was opened without the flag")
        with mock.patch("builtins.open", watching):
            code = claims.run(require_approval_record=True, **arguments).exit_code
        self.assertEqual(code, 0, "the run with the flag did not exit 0")
        self.assertTrue("approvals.tsv" in seen, "the record was not opened under the flag")

    def test_r5_8_the_flag_twice_changes_nothing(self):
        self.gives(self.claims(extra=(FLAG, FLAG)), 1, OK + NO_RECORD)

    def test_r5_9_output_holds_no_key_hash_record_path_or_sentence(self):
        seen = []
        seen.append(self.claims())  # R5.2
        seen.append(self.claims(extra=(FLAG, FLAG)))  # R5.8
        for decisions in (("approved",), ("approved", "withdrawn"),
                          ("approved", "withdrawn", "approved"), ("refused",)):
            self.write("approvals.tsv", rows(*decisions))
            seen.append(self.claims())
        self.write("L5", L5.replace("resume-2019", "resume-2020"))  # R5.3
        seen.append(self.claims())
        text = "".join(out + err for _code, out, err in seen)
        self.assertTrue("no approval record" in text, "no run wrote a record line")
        barred = (L5_HASH, SHOWN, "approvals.tsv", self.dir, SENTENCE, SOURCE, "resume-2020")
        for position, value in enumerate(barred):
            with self.subTest(position=position):
                self.assertTrue(value not in text, "the output holds a value it must not")

    def test_r5_10_a_refused_row_does_not_undo_an_approval(self):
        self.write("approvals.tsv", rows("approved", "refused"))
        self.gives(self.claims(), 0, OK)

    def test_r5_11_a_refused_row_does_not_undo_a_withdrawal(self):
        self.write("approvals.tsv", rows("approved", "withdrawn", "refused"))
        self.gives(self.claims(), 1, OK + WITHDRAWN)

    def test_r5_12_a_withdrawal_alone_is_named_as_one(self):
        self.write("approvals.tsv", rows("withdrawn"))
        self.gives(self.claims(), 1, OK + WITHDRAWN)


class Key(RecordCase):
    def test_the_key_of_l5_is_the_one_the_spec_states(self):
        key = claims.record_key(claims.prepare(SENTENCE), SOURCE, QUOTE)
        self.assertTrue(key == L5_HASH, "the key of L5 is not the one the spec states")

    def test_the_key_is_the_one_approve_hashes(self):
        """``approve`` computes the key inline, and prints only a hash built over it. So build
        that hash with this module's key and compare: a quote with outer spaces and a sentence
        that preparing changes would show any difference."""
        sentence = "LED “forty”  engineers!"
        source = "  %s  " % SOURCE
        quote = " Led forty engineers "
        self.write("proposals.txt", "proposed\t%s\t%s\nquote\t%s\n" % (sentence, source, quote))
        result = approve.run(proposals=os.path.join(self.dir, "proposals.txt"), folder=self.dir)
        lines = result.text.splitlines()
        self.assertTrue(lines[0] == "offered #1", "approve did not offer the entry")
        context = hashlib.sha256("".join(
            line + "\n" for line in lines if line.startswith("    line ")).encode("utf-8"))
        with open(os.path.join(self.dir, "proposals.txt"), "rb") as handle:
            first = "%s none\n" % hashlib.sha256(handle.read()).hexdigest()
        key = claims.record_key(claims.prepare(sentence), source.strip(), quote)
        hashed = first + "1 %s %s\n" % (key, context.hexdigest())
        self.assertTrue(lines[-1] == "shown: " + hashlib.sha256(hashed.encode("utf-8")).hexdigest(),
                        "approve's hash was not built over the same key")

    def test_an_approval_does_not_follow_the_entry_to_another_source(self):
        """R5.3 uses the spec's literal key, which a key without the source would also miss.
        Here the row holds the key this module computes, so the source has to be part of it."""
        self.write("sources/resume-2020.txt", HELD)
        self.write("approvals.tsv",
                   row("approved", claims.record_key(claims.prepare(SENTENCE), SOURCE, QUOTE)))
        self.gives(self.claims(), 0, OK)
        self.write("L5", L5.replace("resume-2019", "resume-2020"))
        self.gives(self.claims(), 1, OK + NO_RECORD)

    def test_a_changed_quote_has_no_record(self):
        self.write("approvals.tsv", rows("approved"))
        self.write("L5", L5.replace("quote\t%s\n" % QUOTE, "quote\tforty engineers\n"))
        self.gives(self.claims(), 1, OK + NO_RECORD)

    def test_an_entry_without_a_quote_or_a_source_is_keyed_with_empty_values(self):
        for line, source in (("approved\t%s\t%s\n" % (SENTENCE, SOURCE), SOURCE),
                             ("approved\t%s\n" % SENTENCE, "")):
            with self.subTest(source=source):
                self.write("L5", line)
                key = claims.record_key(claims.prepare(SENTENCE), source, "")
                self.write("approvals.tsv", row("approved", key))
                self.gives(self.claims(), 0, OK)


class Lines(RecordCase):
    def test_only_approved_entries_without_a_record_are_named_by_number(self):
        """Entry #2 was written into the list by hand. Proposed and refused entries are not
        asked for a record."""
        self.write("L5", L5 + "approved\tShipped the Example importer.\n"
                   "proposed\tMentored two interns.\nrefused\tIncreased revenue tenfold.\n")
        self.write("approvals.tsv", rows("approved"))
        self.gives(self.claims(), 1, OK + "approved, entry #2: no approval record\n")

    def test_the_lines_stand_after_the_stale_lines_and_before_the_quote_lines(self):
        self.write("L5", L5 + "approved\tShipped the Example importer.\t%s\n"
                   "quote\tShipped the importer\n" % SOURCE)
        code, out, err = self.claims(extra=(FLAG, "--stale-check", "--check-sources"))
        self.assertEqual(code, 1, "the run did not exit 1")
        self.assertTrue(err == "", "the run wrote to standard error")
        self.assertTrue(out.splitlines()[:5] == [
            OK.rstrip("\n"), "stale entry #2", NO_RECORD.rstrip("\n"),
            "approved, entry #2: no approval record", "approved, entry #2: quote not found"],
            "the lines are not in the order the spec gives")

    def test_a_dead_file_keeps_its_exit_status_and_the_line_is_still_printed(self):
        self.gives(self.claims(control="zebra"),
                   2, "DEAD  f.txt: control not found\n" + NO_RECORD)

    def test_the_record_is_read_beside_the_list(self):
        os.mkdir(os.path.join(self.dir, "lists"))
        self.write("lists/L5", L5)
        self.write("approvals.tsv", rows("approved"))
        self.gives(self.claims(list_name="lists/L5"), 1, OK + NO_RECORD)
        self.write("lists/approvals.tsv", rows("approved"))
        self.gives(self.claims(list_name="lists/L5"), 0, OK)


class Unreadable(RecordCase):
    def test_a_line_that_is_not_a_row_refuses_the_run(self):
        good = row("approved")
        for label, record in (
                ("three fields", "2026-01-05\tapproved\t%s\n" % L5_HASH),
                ("five fields", good.rstrip("\n") + "\textra\n"),
                ("unknown decision", good.replace("approved", "Approved")),
                ("blank line", good + "\n" + good),
                ("comment", "# rows\n" + good),
                ("not UTF-8", good.encode("utf-8") + b"\xff\n")):
            with self.subTest(label):
                self.write("approvals.tsv", record)
                self.gives(self.claims(), 2, "", CANNOT_READ)

    def test_a_record_that_is_there_but_is_not_a_readable_file_refuses_the_run(self):
        record = os.path.join(self.dir, "approvals.tsv")
        for label, make, remove in (
                ("folder", os.mkdir, os.rmdir),
                ("FIFO", os.mkfifo, os.remove),
                ("dangling link", lambda path: os.symlink("nowhere", path), os.remove)):
            with self.subTest(label):
                make(record)
                self.gives(self.claims(), 2, "", CANNOT_READ)
                remove(record)

    def test_other_line_ends_and_a_missing_last_one_are_rows(self):
        for label, record in (("CRLF", rows("approved").replace("\n", "\r\n")),
                              ("no final line end", rows("approved").rstrip("\n"))):
            with self.subTest(label):
                self.write("approvals.tsv", record)
                self.gives(self.claims(), 0, OK)

    def test_an_empty_record_approves_nothing(self):
        self.write("approvals.tsv", "")
        self.gives(self.claims(), 1, OK + NO_RECORD)

    def test_a_row_with_no_key_after_a_valid_approval_refuses_the_run(self):
        """The approval before the damaged row is still there, so without this check the run
        would pass: the damaged row matches nothing and is skipped."""
        self.write("approvals.tsv", rows("approved") + row("withdrawn", ""))
        self.gives(self.claims(), 2, "", CANNOT_READ)

    def test_a_damaged_key_refuses_the_run_whatever_the_decision(self):
        """A key that is not 64 lower-case hexadecimal characters matches no entry. Every row
        is checked, refused rows too."""
        damaged = (("63 hex characters", row("withdrawn", L5_HASH[:-1])),
                   ("64 upper-case characters", row("withdrawn", L5_HASH.upper())),
                   ("64 hex and a trailing space", row("withdrawn", L5_HASH + " ")),
                   ("a refused row with key x", row("refused", "x")))
        for label, damaged_row in damaged:
            with self.subTest(label):
                self.write("approvals.tsv", rows("approved") + damaged_row)
                self.gives(self.claims(), 2, "", CANNOT_READ)


class Fixture(RecordCase):
    def test_a_key_covers_the_quote_as_written_in_a_bom_cr_file(self):
        """The list is written with a UTF-8 BOM, CR-only line ends and tab-separated fields,
        and its quote keeps its outer spaces. The expected keys are computed here with hashlib
        from literal strings, not with claims: the prepared sentence is the literal
        ``led forty engineers`` (the final full stop and case folded away)."""
        prepared = "led forty engineers"
        padded = hashlib.sha256(
            ("%s\t%s\t%s" % (prepared, SOURCE, " Led forty engineers ")).encode("utf-8")
        ).hexdigest()
        stripped = hashlib.sha256(
            ("%s\t%s\t%s" % (prepared, SOURCE, "Led forty engineers")).encode("utf-8")
        ).hexdigest()
        bom = bytes([0xEF, 0xBB, 0xBF])
        self.write("L6", bom + ("approved\tLed forty engineers.\t%s\r"
                                "quote\t Led forty engineers \r" % SOURCE).encode("utf-8"))
        self.write("approvals.tsv", row("approved", padded))
        self.gives(self.claims(list_name="L6"), 0, OK)
        self.write("approvals.tsv", row("approved", stripped))
        self.gives(self.claims(list_name="L6"), 1, OK + NO_RECORD)


if __name__ == "__main__":
    unittest.main()
