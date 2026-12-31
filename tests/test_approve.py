"""Tests for ``track-record approve``: listing, deciding and withdrawing (spec:
docs/specs/approve.md). The numbers in the test names are the rows of its section 12. Runs are
in process but for 12.19,
with an environment built from nothing and CTR_CONFIG_DIR in a scratch folder. All data is
invented. One test starts a child process, so ci/hygiene.py holds every assertion here to a
fixed message."""

import builtins
import contextlib
import datetime
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from career_track_record import approve, claims, cli, quote_check, tables, trail  # noqa: E402
from tests.support.workspace import Workspace  # noqa: E402

SENTENCE = "Led forty engineers."
QUOTE = "Led forty engineers"
SOURCE = "sources/resume-2019.txt"
RESUME = "Led forty engineers at Example Corp.\n"

# The shown values of the spec that are the last line of a listing.
H_A = "915cf12291d12456d2d264b34f5937c2ee5dc661d48839179ecec3277c0269f9"
H_B = "c94df387f478bd729cf7e6057f02fff81cf7001be623620b1e8ff913d5779cb1"
H_8 = "a08cef4d6df1eb1e0c06e739d446cffc636038ba964b85415cdc548d015c9d04"

NOT_A_SOURCE = "not offered, proposal entry #%d: source is not a file under sources/\n"
# The refusal for a proposals file that cannot be read (spec section 2). A claims list that
# cannot be read keeps the reader's own message, UNREAD below.
PROPOSALS_UNREAD = ("the proposals file cannot be read; check the path after --proposals, then "
                    "run the command again")
# The line a listing ends with, before shown:, when an entry was not offered (spec section 4).
FIX = ("For a line not offered, fix its entry in your proposals file and list again; "
       "docs/guides/approve.md says what each reason means.\n")


def entry(sentence=SENTENCE, source=SOURCE, quote=QUOTE):
    return "proposed\t%s\t%s\nquote\t%s\n" % (sentence, source, quote)


def block(number, *lines, sentence=SENTENCE, quote=QUOTE):
    return ("offered #%d\n    sentence: %s\n    source: %s\n    quote: %s\n"
            % (number, sentence, SOURCE, quote)) + "".join("    %s\n" % x for x in lines)


LINE_1 = "line 1: Led forty engineers at Example Corp."
LISTING_A = block(1, LINE_1) + "shown: %s\n" % H_A


class Case(unittest.TestCase):
    def setUp(self):
        temp = Workspace().__enter__()
        self.addCleanup(temp.__exit__, None, None, None)
        self.dir = os.path.realpath(str(temp.root))
        self.record = self.path("record")
        self.env = {"CTR_CONFIG_DIR": self.path("cfg")}
        os.mkdir(self.record)
        self.write("cfg/config.json",
                   json.dumps({"config-version": 1, "record-folder": self.record}))

    def path(self, *parts):
        return os.path.join(self.dir, *parts)

    def write(self, name, text):
        path = self.path(name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as handle:
            handle.write(text.encode("utf-8"))
        return path

    def record_files(self, proposals=None, resume=RESUME, claims_list=None):
        self.write("record/proposals.txt", entry() if proposals is None else proposals)
        if resume is not None:
            self.write("record/" + SOURCE, resume)
        if claims_list is not None:
            self.write("record/claims-list.txt", claims_list)

    def snapshot(self):
        """Every path under the record folder, with its bytes (or link) and modified time."""
        found = {}
        for folder, folders, files in os.walk(self.record):
            for name in folders + files:
                path = os.path.join(folder, name)
                status = os.lstat(path)
                if os.path.islink(path):
                    content = os.readlink(path)
                elif os.path.isfile(path):
                    with io.FileIO(path) as handle:
                        content = handle.read()
                else:
                    content = None
                found[path] = (content, status.st_mtime_ns)
        return found

    def approve(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = cli.main(["approve"] + list(args), environ=self.env)
        return code, out.getvalue(), err.getvalue()

    def listed(self, proposals=None):
        """Run a listing and check that nothing under the record folder changed."""
        before = self.snapshot()
        result = self.approve("--proposals",
                              proposals or self.path("record", "proposals.txt"))
        self.assertTrue(self.snapshot() == before, "a listing changed the record folder")
        return result

    def listing(self):
        code, out, err = self.listed()
        self.assertEqual(code, 0, "the listing did not exit 0")
        self.assertTrue(err == "", "the listing wrote to standard error")
        return out

    def shown(self):
        return self.listing().splitlines()[-1]

    def refused(self, reason, proposals=None):
        self.assertTrue(self.listed(proposals) == (2, "", "cannot run: %s\n" % reason),
                        "not the refusal expected")


class Listings(Case):
    def test_a_new_figure_after_a_year_range_or_line_break_is_offered(self):
        quote = "500 net change"
        for before in ("2018 -2020\n", "2018 -2020 ", "-1\n"):
            with self.subTest(before=before):
                self.record_files(resume=before + quote, proposals=entry(quote, quote=quote))
                self.assertTrue(self.listing().startswith("offered #1\n"),
                                "the separate figure was not offered")

    # Known limit: the quote check can miss a minus on an apostrophe-grouped amount.
    def test_no_offer_for_a_grouped_or_formatted_amount_missing_its_minus(self):
        for amount, fragment in (("1 500", "500"), ("1\u202f500", "500"), ("1,500", "500"),
                                 ("$**12M**", "$**12M**"), ("US$`12M`", "US$`12M`")):
            with self.subTest(amount=amount):
                quote = fragment + " net change"
                self.check_nothing_offered("quote not found", resume="-" + amount + " net change",
                                           proposals=entry(quote, quote=quote))

    def check(self, expected, **files):
        self.record_files(**files)
        self.assertTrue(self.listing() == expected, "not the listing expected")

    def check_nothing_offered(self, reason, **files):
        """One not-offered line, then the hash of the first line alone (no claims list)."""
        self.record_files(**files)
        with open(self.path("record", "proposals.txt"), "rb") as handle:
            first = "%s none\n" % hashlib.sha256(handle.read()).hexdigest()
        self.assertTrue(
            self.listing() == "not offered, proposal entry #1: %s\n%sshown: %s\n"
            % (reason, FIX, hashlib.sha256(first.encode("ascii")).hexdigest()),
            "not the listing expected")

    def test_12_1_listing_a(self):
        self.check(LISTING_A)

    def test_12_6_listing_b_quote_not_found(self):
        self.check("not offered, proposal entry #1: quote not found\n%sshown: %s\n" % (FIX, H_B),
                   proposals=entry(quote="Led fifty engineers at Example Corp"))

    def test_12_8_already_in_the_claims_list(self):
        self.check("not offered, proposal entry #1: already in the claims list\n"
                   "%sshown: %s\n" % (FIX, H_8), claims_list="refused\t%s\n" % SENTENCE)

    def test_12_21_listing_c_offered_numbers_skip_the_entry_not_offered(self):
        long_sentence = "Led forty engineers at Example Corp."
        long_quote = "Led forty engineers at Example Corp"
        self.check(
            block(1, LINE_1) + block(2, LINE_1, sentence=long_sentence, quote=long_quote)
            + "not offered, proposal entry #2: quote not found\n" + FIX +
            "shown: cfab6dd7c027a0e757d27b6413394a57cd7a130cc4d20f829ba0d674c66c7b07\n",
            proposals=entry() + entry("Led fifty engineers.", quote="Led fifty engineers")
            + entry(long_sentence, quote=long_quote))

    def test_12_22_listing_d_an_invisible_character_is_shown_as_an_escape(self):
        self.check(
            block(1, LINE_1, sentence="Led\\u200b forty engineers.")
            + "shown: db6d7c88f87727a08a7ba404932aaf1b930b4d15dcb592eb2d3adc98b458c6ff\n",
            proposals=entry("Led" + chr(0x200B) + " forty engineers."))

    def test_12_28_a_source_that_does_not_exist(self):
        self.check_nothing_offered("source is not a file under sources/",
                                   proposals=entry(source="sources/missing.txt"))

    def test_12_37_listing_e_the_neighbour_lines(self):
        self.check(
            block(1, "line 1: Team of five at Example Corp.",
                  "line 2: Led forty engineers at Example Corp.",
                  "line 3: Shipped the Example importer in 2021.")
            + "shown: a47ef9a6c3d8887fbd678dbed2e36be76a6965bee24c674eac88d10d4d238dec\n",
            resume="Team of five at Example Corp.\n" + RESUME
            + "Shipped the Example importer in 2021.\n")

    def test_12_39_a_quote_of_two_words(self):
        self.check_nothing_offered("quote fewer than three words",
                                   proposals=entry(quote="forty engineers"))

    def test_12_40_listing_g_a_quote_in_two_places(self):
        nine = ("Example Corp, 2018 to 2019.\n" + RESUME
                + "Shipped the Example importer in 2021.\nWrote the Example style guide.\n"
                "Reviewed two hiring panels.\nRan the Example hiring panel.\n"
                "Mentored two interns.\nLed forty engineers at Example Two.\nLeft in 2022.\n")
        self.check(
            block(1, "line 1: Example Corp, 2018 to 2019.",
                  "line 2: Led forty engineers at Example Corp.",
                  "line 3: Shipped the Example importer in 2021.",
                  "line 7: Mentored two interns.",
                  "line 8: Led forty engineers at Example Two.", "line 9: Left in 2022.")
            + "shown: 5794882acb12716f16c1485589f20601f23a7003f77cf3c3d3c231ba9e1ffd5f\n",
            resume=nine)

    def test_12_41_listing_h_a_wrapped_quote_and_blank_lines(self):
        self.check(
            block(1, "line 1: Example Corp, 2018 to 2019.", "line 3: Led forty",
                  "line 4: engineers at Example Corp.",
                  "line 6: Shipped the Example importer in 2021.")
            + "shown: a7e0cca49777b9ef22feb8fc413eb6503fd2688accb56ff2b3c9d650dafa94a8\n",
            resume="Example Corp, 2018 to 2019.\n\nLed forty\nengineers at Example Corp.\n"
            "\nShipped the Example importer in 2021.\n")

    def test_12_42_listing_i_two_lines_above_is_not_shown(self):
        self.check(
            block(1, "line 2: Team of five at Example Corp.",
                  "line 3: Led forty engineers at Example Corp.")
            + "shown: 7e51071b4d304fde5b86489b78808aa99fdd0b108d2a78a9292b91772f8b8796\n",
            resume="Helped with the Example importer.\nTeam of five at Example Corp.\n"
            + RESUME)

    def test_12_43_listing_f_with_a_claims_list(self):
        self.check(
            block(1, LINE_1)
            + "shown: 051dbf8b59657147f22446ea645a459cbd3078c95ea5c2f1b4ad1cfccb2312e8\n",
            claims_list="refused\tIncreased revenue tenfold.\n"
            "refused\tWrote the Example style guide.\n")

    def check_title_offered(self, source_line):
        """The two-word entry is offered beside a source whose second line is ``source_line``."""
        self.record_files(proposals=entry("Warehouse Lead", quote="Warehouse Lead"),
                          resume="Alex Rivera\n%s\n" % source_line)
        self.assertTrue(
            self.listing().startswith(
                block(1, "line 1: Alex Rivera", "line 2: %s" % source_line,
                      sentence="Warehouse Lead", quote="Warehouse Lead") + "shown: "),
            "the title line was not offered")

    def test_12_44_a_title_line_of_two_words(self):
        self.check_title_offered("Title: Warehouse Lead")

    def test_12_45_the_same_two_words_with_no_label(self):
        self.check_nothing_offered("fewer than three words",
                                   proposals=entry("Warehouse Lead", quote="Warehouse Lead"),
                                   resume="Alex Rivera\nWarehouse Lead\n")

    def test_12_46_one_word_of_a_title_line(self):
        self.check_nothing_offered("fewer than three words",
                                   proposals=entry("Warehouse", quote="Warehouse"),
                                   resume="Alex Rivera\nTitle: Warehouse Lead\n")

    def test_12_47_a_title_label_in_bold(self):
        self.check_title_offered("**Title:** Warehouse Lead")

    def test_a_title_line_needs_its_quote_to_be_the_sentence(self):
        """Section 3: a longer quote of the title line leaves the floor in place."""
        self.check_nothing_offered("fewer than three words",
                                   proposals=entry("Warehouse Lead",
                                                   quote="Title: Warehouse Lead"),
                                   resume="Alex Rivera\nTitle: Warehouse Lead\n")

    def test_line_ends_form_feeds_and_a_byte_order_mark(self):
        self.record_files(resume=chr(0xFEFF)
                          + "Example Corp\r\n\x0cLed forty\x0c engineers\r\f\rLeft")
        self.assertTrue(
            self.listing().splitlines()[4:-1]
            == ["    line 1: Example Corp", "    line 2: Led forty engineers",
                "    line 4: Left"], "not the lines expected")


class Refusals(Case):
    def refuses(self, proposals, reason, claims_list=None):
        self.record_files(proposals=proposals, claims_list=claims_list)
        self.refused(reason)

    def test_12_2_not_proposed(self):
        self.refuses(entry().replace("proposed", "approved"), "entry #1 is not proposed")

    def test_12_3_a_note_field(self):
        self.refuses(entry().replace(SOURCE, SOURCE + "\tExample note"),
                     "entry #1 has a note field")

    def test_12_4_a_third_field_on_the_quote_line(self):
        self.refuses(entry(quote=QUOTE + "\tmore"),
                     "entry #1 has a quote line with a third field")

    def test_12_5_no_quote(self):
        self.refuses("proposed\t%s\t%s\n" % (SENTENCE, SOURCE), "entry #1 has no quote")

    def test_12_9_one_sentence_twice(self):
        self.refuses(entry() + entry("led forty engineers."),
                     "entries #1 and #2 are the same sentence")

    def test_12_25_a_quote_and_no_source(self):
        self.refuses("proposed\t%s\nquote\t%s\n" % (SENTENCE, QUOTE),
                     "entry #1 has a quote but no source")

    def test_12_26_no_source(self):
        self.refuses("proposed\t%s\n" % SENTENCE, "entry #1 has no source")

    def test_12_27_the_reader_refuses_first(self):
        first = "proposed\tLed fifty engineers.\t%s\tExample note\nquote\tLed fifty engineers\n"
        self.refuses(first % SOURCE + entry() + entry(),
                     "entries #2 and #3 are the same sentence")

    def test_12_31_a_claims_list_the_reader_refuses(self):
        self.refuses(entry(), "unknown status in entry #1",
                     claims_list="bogus\t%s\n" % SENTENCE)

    def test_12_34_a_proposals_file_outside_the_record_folder(self):
        self.record_files()
        outside = self.write("outside.txt", entry())
        link = self.path("record", "linked.txt")
        os.symlink(outside, link)
        for path in (outside, link):
            self.refused("the proposals file is not inside the record folder", path)

    def test_a_missing_proposals_file_inside_says_what_to_check(self):
        self.refused(PROPOSALS_UNREAD)

    def test_no_record_folder(self):
        self.record_files()
        os.remove(self.path("cfg", "config.json"))
        self.refused("no record folder is set up; run track-record setup --folder <folder>")


@contextlib.contextmanager
def opens(on_open):
    """Call ``on_open(path)`` before each ``open`` and ``os.open``; a name opened relative to
    a folder descriptor is given in full."""
    real_open, real_os_open = builtins.open, os.open
    folders = {}

    def spy_open(file, *args, **kwargs):
        if isinstance(file, str):
            on_open(file)
        return real_open(file, *args, **kwargs)

    def spy_os_open(path, flags, mode=0o777, *, dir_fd=None):
        full = path if dir_fd is None else os.path.join(folders[dir_fd], path)
        on_open(full)
        fd = real_os_open(path, flags, mode, dir_fd=dir_fd)
        folders[fd] = os.path.realpath(full)
        return fd

    with mock.patch("builtins.open", spy_open), mock.patch("os.open", spy_os_open):
        yield


class Sources(Case):
    def allowed(self, path):
        """Folders, and the files a listing may read."""
        record = self.record + os.sep
        return (os.path.isdir(path) or path.startswith(record + "sources" + os.sep)
                or path in (record + "proposals.txt", record + "claims-list.txt",
                            record + "approvals.tsv", self.path("cfg", "config.json")))

    @contextlib.contextmanager
    def guard(self):
        """Refuse to open any other file under the test's folder. Yields (those that were
        asked for, every path opened)."""
        refused, seen = [], []

        def check(name):
            path = os.path.realpath(name)
            seen.append(path)
            if path.startswith(self.dir + os.sep) and not self.allowed(path):
                refused.append(path)
                raise AssertionError("opened a file a listing may not read")

        with opens(check):
            yield refused, seen

    def opened(self):
        """A listing under the guard. Returns (output, refused paths, every path opened)."""
        with self.guard() as (refused, seen):
            code, out, err = self.approve("--proposals", self.path("record", "proposals.txt"))
        self.assertEqual(code, 0, "the listing did not exit 0")
        self.assertTrue(err == "", "the listing wrote to standard error")
        return out, refused, seen

    def test_the_guard_flags_a_file_beside_sources(self):
        path = self.write("record/resume.txt", RESUME)
        with self.guard() as (refused, _seen):
            for how in (lambda: open(path, "rb"), lambda: os.open(path, os.O_RDONLY)):
                with self.assertRaises(AssertionError):
                    how()
        self.assertTrue(refused == [path, path], "the file beside sources/ was not flagged")

    def test_12_7_sources_outside_are_not_offered_and_never_opened(self):
        absolute = self.write("outside/outside.txt", RESUME)
        self.write("record/resume.txt", RESUME)
        self.write("record/" + SOURCE, RESUME)
        os.symlink(absolute, self.path("record", "sources", "link.txt"))
        self.write("record/proposals.txt",
                   entry(source=absolute)
                   + entry("Shipped the Example importer in 2021.", "../resume.txt",
                           "Shipped the Example importer")
                   + entry("Wrote the Example style guide.", "sources/link.txt",
                           "Wrote the Example style guide")
                   + entry("Led forty engineers here.", "resume.txt")
                   + entry("Led forty engineers there.",
                           os.path.join(self.record, SOURCE))
                   + entry("Led forty engineers again."))
        out, outside, seen = self.opened()
        for number in (1, 2, 3, 4, 5):
            self.assertTrue(NOT_A_SOURCE % number in out, "an outside source was offered")
        self.assertTrue(outside == [], "an outside file was opened")
        # The control: the inside source is opened, and the sixth entry is offered.
        self.assertTrue(self.path("record", SOURCE) in seen, "the inside source was not seen")
        self.assertTrue("offered #1\n    sentence: Led forty engineers again.\n" in out,
                        "the inside source was not offered")

    def test_12_36_a_sources_folder_that_links_outside(self):
        self.write("outside/resume-2019.txt", RESUME)
        os.symlink(self.path("outside"), self.path("record", "sources"))
        self.write("record/proposals.txt", entry())
        out, outside, _seen = self.opened()
        self.assertTrue(out.startswith(NOT_A_SOURCE % 1 + FIX + "shown: ") and out.count("\n") == 3,
                        "not the listing expected")
        self.assertTrue(outside == [], "an outside file was opened")

    def test_12_10_fewer_than_three_words(self):
        self.record_files(proposals=entry("Led forty.") + entry())
        out = self.listing()
        self.assertTrue("offered #1\n    sentence: Led forty engineers.\n" in out,
                        "three words were not offered")
        self.assertTrue("not offered, proposal entry #1: fewer than three words\n" in out,
                        "two words got no reason")
        self.assertFalse("offered #2" in out, "two words were offered")

    def test_an_unreadable_source_names_the_reason(self):
        self.record_files(resume=None)
        os.makedirs(self.path("record", "sources"))
        with open(self.path("record", SOURCE), "wb") as handle:
            handle.write(b"\xff\xfe")
        self.assertTrue(
            "not offered, proposal entry #1: source unreadable (not UTF-8)\n" in self.listing(),
            "not the reason expected")


    def test_a_sources_that_is_a_file_offers_nothing_and_is_not_read(self):
        self.write("record/private.txt", RESUME + "Marker private line.\n")
        os.symlink("private.txt", self.path("record", "sources"))
        self.write("record/proposals.txt", entry(source="sources"))
        out, refused, _seen = self.opened()
        self.assertTrue(out.startswith(NOT_A_SOURCE % 1 + FIX + "shown: "), "the file was offered")
        self.assertFalse("Marker" in out, "the file was printed")
        self.assertTrue(refused == [], "the file was opened")

    def test_a_dot_dot_that_leaves_sources_is_refused_even_when_it_comes_back(self):
        os.makedirs(self.path("record", "sources", "sub"))
        self.write("record/sources/resume.txt", RESUME)
        stays = "sources/sub/../resume-2019.txt"
        self.record_files(proposals=entry(source="sources/../sources/resume.txt")
                          + entry("Led forty engineers again.", stays))
        out, _refused, _seen = self.opened()
        self.assertTrue(NOT_A_SOURCE % 1 in out, "a .. that left sources/ was offered")
        self.assertTrue("offered #1\n    sentence: Led forty engineers again.\n"
                        "    source: %s\n" % stays in out, "a .. inside sources/ was refused")

    def test_a_source_the_person_may_not_read_is_unreadable(self):
        if not hasattr(os, "geteuid") or os.geteuid() == 0:
            self.skipTest("file permissions do not stop this user")
        self.record_files()
        os.chmod(self.path("record", SOURCE), 0)
        # Not through listing(): its before-and-after comparison reads every file.
        code, out, _err = self.approve("--proposals", self.path("record", "proposals.txt"))
        self.assertEqual(code, 0, "the listing did not exit 0")
        self.assertTrue("not offered, proposal entry #1: source unreadable (cannot read)\n"
                        in out, "not the reason expected")

    @contextlib.contextmanager
    def swapped(self, names, swap):
        """Run ``swap`` once, just before the first open of a file or folder in ``names``."""
        done = []

        def on_open(path):
            if not done and os.path.basename(path) in names:
                done.append(path)
                swap()

        with opens(on_open):
            yield
        self.assertTrue(len(done) == 1, "the swap did not happen")

    def outside_resume(self, name):
        return self.write(name, "Marker neighbour line.\n" + RESUME)

    def check_swapped_source(self, names, swap):
        with self.swapped(names, swap):
            code, out, err = self.approve("--proposals", self.path("record", "proposals.txt"))
        self.assertFalse("Marker" in out + err, "a line from outside was printed")
        self.assertEqual(code, 0, "the listing did not exit 0")
        self.assertTrue(out.startswith(NOT_A_SOURCE % 1 + FIX + "shown: "), "the source was offered")

    def test_a_source_swapped_for_a_link_as_it_is_opened(self):
        self.record_files()
        outside = self.outside_resume("outside/resume-2019.txt")

        def swap():
            os.remove(self.path("record", SOURCE))
            os.symlink(outside, self.path("record", SOURCE))

        self.check_swapped_source(("resume-2019.txt",), swap)

    def test_a_source_folder_swapped_for_a_link_as_it_is_opened(self):
        self.record_files(proposals=entry(source="sources/old/resume-2019.txt"), resume=None)
        self.write("record/sources/old/resume-2019.txt", RESUME)
        self.outside_resume("outside/old/resume-2019.txt")

        def swap():
            folder = self.path("record", "sources", "old")
            os.rename(folder, folder + "-was")
            os.symlink(self.path("outside", "old"), folder)

        self.check_swapped_source(("old", "resume-2019.txt"), swap)

    def test_a_proposals_file_swapped_for_a_link_as_it_is_opened(self):
        self.record_files()
        path = self.path("record", "proposals.txt")
        outside = self.write("outside/proposals.txt", entry("Marker sentence from outside."))

        def swap():
            os.remove(path)
            os.symlink(outside, path)

        with self.swapped(("proposals.txt",), swap):
            result = self.approve("--proposals", path)
        self.assertFalse("Marker" in result[1] + result[2], "the outside file was printed")
        self.assertTrue(result == (2, "", "cannot run: %s\n" % PROPOSALS_UNREAD),
                        "not the refusal expected")

    def test_a_pdf_source_is_read_through_standard_input(self):
        if shutil.which("pdftotext") is None:
            self.skipTest("pdftotext is not installed")
        source = "sources/resume-2019.pdf"
        self.record_files(proposals=entry(source=source), resume=None)
        os.makedirs(self.path("record", "sources"))
        with open(self.path("record", source), "wb") as handle:
            handle.write(pdf("Led forty engineers at Example Corp."))
        real = subprocess.run
        targets = []

        def run(command, *args, **kwargs):
            targets.append(command[1])
            return real(command, *args, **kwargs)

        with mock.patch.object(subprocess, "run", run):
            out = self.listing()
        self.assertTrue("offered #1\n" in out and "    %s\n" % LINE_1 in out,
                        "the PDF source was not offered with its line")
        self.assertTrue(targets != [] and set(targets) == {"-"},
                        "pdftotext was handed something but standard input")


class SourcesWithoutFolderDescriptors(Sources):
    """The same, opened as it is where a folder descriptor cannot be used."""

    def setUp(self):
        super().setUp()
        patch = mock.patch.object(approve, "_DIR_FD", False, create=True)
        patch.start()
        self.addCleanup(patch.stop)


def pdf(line):
    """A one-page PDF holding one line of ASCII with no brackets."""
    stream = ("BT /F1 10 Tf 40 780 Td (%s) Tj ET\n" % line).encode("ascii")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 842] /Contents 4 0 R "
        b"/Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"endstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = b"%PDF-1.4\n"
    offsets = []
    for number, body in enumerate(objects, 1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % number + body + b"\nendobj\n"
    start = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
    for offset in offsets:
        out += b"%010d 00000 n \n" % offset
    return out + b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (
        len(objects) + 1, start)


class OneVersion(Case):
    """A file edited during a run: everything the run says comes from one version of it."""

    def after_first(self, module, name, when, edit):
        """``module.name`` patched to run ``edit`` once, after the first call that ``when``
        accepts. Returns (the patch, a list that is empty until the edit has run)."""
        real = getattr(module, name)
        done = []

        def then_edit(*args, **kwargs):
            result = real(*args, **kwargs)
            if not done and when(args[0]):
                done.append(None)
                edit()
            return result

        return mock.patch.object(module, name, then_edit), done

    def test_a_source_edited_after_its_first_read(self):
        second = entry("Shipped the Example importer in 2021.",
                       quote="Shipped the Example importer")
        first = ("Team of five at Example Corp.\n" + RESUME
                 + "Shipped the Example importer in 2021.\n")
        self.record_files(proposals=entry() + second, resume=first)
        expected = self.listing()
        patch, done = self.after_first(
            quote_check, "check_quote", lambda _quote: True,
            lambda: self.write("record/" + SOURCE, "Marker neighbour line.\n" + RESUME))
        with patch:
            code, out, _err = self.approve("--proposals", self.path("record", "proposals.txt"))
        self.assertTrue(len(done) == 1, "the source was not edited")
        self.assertEqual(code, 0, "the listing did not exit 0")
        self.assertTrue(out == expected, "the listing mixes two versions of the source")

    def check_list_file(self, name, sentence):
        """``name`` is rewritten as soon as ``sentence`` has been parsed from it."""
        with open(self.path("record", name), "rb") as handle:
            text = handle.read().decode("utf-8")
        expected = self.listing()
        patch, done = self.after_first(
            claims, "prepare", lambda given: given == sentence,
            lambda: self.write("record/" + name, text + "# edited\n"))
        with patch:
            code, out, _err = self.approve("--proposals", self.path("record", "proposals.txt"))
        self.assertTrue(len(done) == 1, "the file was not rewritten")
        self.assertEqual(code, 0, "the listing did not exit 0")
        self.assertTrue(out == expected, "shown: is not the hash of the version used")

    def test_a_proposals_file_edited_after_its_first_read(self):
        self.record_files()
        self.check_list_file("proposals.txt", SENTENCE)

    def test_a_claims_list_edited_after_its_first_read(self):
        other = "Wrote the Example style guide."
        self.record_files(claims_list="refused\t%s\n" % other)
        self.check_list_file("claims-list.txt", other)

    def test_a_withdrawal_reads_the_claims_list_once(self):
        self.record_files(claims_list=APPROVED)
        patch, done = self.after_first(
            claims, "prepare", lambda given: given == SENTENCE,
            lambda: self.write("record/claims-list.txt",
                               APPROVED.replace(SOURCE, "sources/other.txt")))
        with patch:
            code = self.approve("--withdraw", "1")[0]
        self.assertTrue(len(done) == 1, "the claims list was not rewritten")
        self.assertEqual(code, 0, "the withdrawal did not exit 0")
        with open(self.path("record", "approvals.tsv"), "rb") as handle:
            self.assertTrue(handle.read().split(b"\t")[2] == E_HASH.encode("ascii"),
                            "the key is not of the version first read")


class OptionValues(Case):
    def test_an_option_is_not_taken_as_a_value(self):
        self.record_files()
        self.write("record/--bogus", entry())
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(self.record)
        for args in (["--proposals", "--bogus"], ["--proposals", "proposals.txt",
                                                  "--shown", "--bogus"]):
            with self.subTest(args=args):
                seen = []
                with opens(lambda path: seen.append(os.path.basename(path))):
                    result = self.approve(*args)
                self.assertTrue(result == (2, "", "cannot run: unknown option --bogus\n"),
                                "not the usage error expected")
                self.assertFalse("--bogus" in seen, "the file named --bogus was read")


class Shown(Case):
    def test_a_source_edit_that_moves_the_numbers_changes_it(self):
        others = "Shipped the Example importer in 2021.\nWrote the Example style guide.\n"
        self.record_files(
            proposals=entry()
            + entry("Shipped the Example importer in 2021.",
                    quote="Shipped the Example importer")
            + entry("Mentored two Example interns.", "sources/b.txt", "Mentored two interns"),
            resume=RESUME + others)
        self.write("record/sources/b.txt", "Nothing here yet.\n")
        first = self.listing()
        self.assertTrue(first.count("\n    sentence: ") == 2, "two entries are not offered")
        # A drops out and C is offered; neither list file changes.
        self.write("record/" + SOURCE, others)
        self.write("record/sources/b.txt", "Mentored two interns.\n")
        second = self.listing()
        self.assertTrue(second.count("\n    sentence: ") == 2, "two entries are not offered")
        self.assertTrue("not offered, proposal entry #1: quote not found\n" in second,
                        "the first entry did not drop out")
        self.assertTrue(first.splitlines()[-1] != second.splitlines()[-1], "H did not change")

    def test_a_byte_moved_from_one_list_file_to_the_other_changes_it(self):
        self.record_files(proposals=entry(), claims_list="\n")
        first = self.shown()
        self.record_files(proposals=entry() + "\n", claims_list="")
        self.assertTrue(self.shown() != first, "H did not change")

    def test_12_19_stdin_that_is_not_a_terminal(self):
        self.record_files()
        env = dict(self.env, PYTHONPATH=os.path.join(ROOT, "src"), PYTHONDONTWRITEBYTECODE="1")
        before = self.snapshot()
        done = subprocess.run(
            [sys.executable, "-m", "career_track_record", "approve", "--proposals",
             "proposals.txt"],
            cwd=self.record, env=env, stdin=subprocess.DEVNULL, capture_output=True,
            timeout=60, check=False)
        code = done.returncode
        self.assertEqual(code, 0, "the listing did not exit 0")
        self.assertTrue(done.stdout.decode() == LISTING_A, "not the listing expected")
        self.assertTrue(done.stderr == b"", "the listing wrote to standard error")
        self.assertTrue(self.snapshot() == before, "a listing changed the record folder")


class Places(unittest.TestCase):
    """``quote_check.places`` must find what ``check_quote`` finds, on the same text."""

    # Curly quotes, a combining accent, a zero-width space and a no-break space, among line
    # ends of every kind, a form feed and a line-end hyphen.
    TEXT = ("Ran Version 2.5 of {open}Example{close}.\r\nBuilt end-\nto-end tests\x0c\n"
            "  .NET and ASP.NET\rLe{accent}d forty {zero}engineers{nbsp}here").format(
                open=chr(0x201C), close=chr(0x201D), accent=chr(0x301), zero=chr(0x200B),
                nbsp=chr(0xA0))

    def test_the_text_with_line_numbers_is_the_checked_text(self):
        squashed, where = quote_check._squash_with_lines(self.TEXT)
        self.assertTrue(squashed == claims._squash(self.TEXT), "not the checked text")
        self.assertTrue(len(where) == len(squashed), "not one line number per character")
        self.assertTrue((where[0], where[-1]) == (1, 5), "wrong line numbers")


class Command(Case):
    HELP = (
        "usage: track-record approve --proposals FILE [--shown H [--yes LIST] [--no LIST "
        "[--reason N TEXT]...]]\n"
        "       track-record approve --withdraw N\n"
        "\n"
        "Show proposed claims with the old text or the statement behind them, and record your "
        "yes or no.\n"
        "\n"
        "  --proposals FILE  the proposals to list or decide\n"
        "  --shown H         the hash the listing ended with\n"
        "  --yes LIST        entry numbers you approve, separated by commas\n"
        "  --no LIST         entry numbers you refuse, separated by commas\n"
        "  --reason N TEXT   your reason for refusing entry N (repeatable)\n"
        "  --withdraw N      withdraw approved entry N of your claims list\n"
        "  -h, --help        show this summary and exit\n"
        "\n"
        "exit: 0 listed or recorded, 2 cannot run\n")

    def test_help_is_the_text_of_section_14_as_revision_11_changes_it(self):
        for args in (["-h"], ["--help"], ["--proposals", "--help"], ["--nonsense", "-h"]):
            self.assertTrue(self.approve(*args) == (0, self.HELP, ""), "not the help expected")

    def test_usage_errors(self):
        self.record_files()
        for args, reason in (
                ([], "approve needs --proposals FILE"),
                (["--proposals"], "--proposals needs a value"),
                (["--proposals", "a", "--proposals", "a"], "--proposals given twice"),
                (["extra"], "approve: extra argument extra"),
                (["--proposals", "a", "--nonsense"], "unknown option --nonsense"),
                (["--proposals", "a", "--shown"], "--shown needs a value"),
                (["--shown", "h", "--yes", "1"], "approve needs --proposals FILE"),
                (["--proposals", "a", "--yes", "1", "--yes", "2"], "--yes given twice")):
            with self.subTest(args=args):
                self.assertTrue(self.approve(*args) == (2, "", "cannot run: %s\n" % reason),
                                "not the usage error expected")


# The key and the H of listing E, as the spec gives them.
E_HASH = "465d4a9fda95f77d7d5e4d2cde0074f8c83bea4eb49eeb56849dd1a92f366f10"
H_E = "a47ef9a6c3d8887fbd678dbed2e36be76a6965bee24c674eac88d10d4d238dec"
APPROVED = "approved\t%s\t%s\nquote\t%s\n" % (SENTENCE, SOURCE, QUOTE)
SECOND = "Shipped the Example importer in 2021."
SECOND_QUOTE = "Shipped the Example importer"
THREE_LINES = ("Team of five at Example Corp.\n" + RESUME
               + "Shipped the Example importer in 2021.\n")
CHANGED = ("the proposals, your claims list or a source changed since they were shown; list them "
           "again")
SHOWN_WRONG = ("the --shown value does not match this listing: it was copied wrong, or the "
               "proposals, your claims list or a source changed; list them again and copy the "
               "value on the shown: line")
NOTHING_CHANGED = "cannot write the record; nothing was changed"
STANDING_UNREAD = ("record/standing-answers.csv cannot be read; check that it is a file you can "
                   "open, and run again")
CHECK_FILES = "cannot write the record; check claims-list.txt and approvals.tsv"
UNREAD = "the list file cannot be read"
STILL = "still in your claims list; claims fails it only with --require-approval-record\n"


class Broken(io.TextIOBase):
    """A standard output that cannot be written."""

    def write(self, text):
        raise OSError("broken")


class Writing(Case):
    def read(self, name):
        try:
            with open(self.path("record", name), "rb") as handle:
                return handle.read()
        except FileNotFoundError:
            return None

    def lists(self):
        return self.read("claims-list.txt"), self.read("approvals.tsv")

    def hash_now(self):
        return self.shown()[len("shown: "):]

    def decide(self, *args, shown=None):
        return self.approve("--proposals", self.path("record", "proposals.txt"),
                            "--shown", self.hash_now() if shown is None else shown, *args)

    def refused_unwritten(self, reason, result_of):
        """``result_of()`` refuses with ``reason`` and leaves the record folder as it was."""
        before = self.snapshot()
        result = result_of()
        self.assertTrue(result == (2, "", "cannot run: %s\n" % reason),
                        "not the refusal expected")
        self.assertTrue(self.snapshot() == before, "a refusal changed the record folder")

    def usage_error(self, *args):
        before = self.snapshot()
        code, out, err = self.approve(*args)
        self.assertEqual(code, 2, "a usage error did not exit 2")
        self.assertTrue(out == "" and err.startswith("cannot run: ") and err.count("\n") == 1,
                        "not one cannot-run line")
        self.assertTrue(self.snapshot() == before, "a usage error changed the record folder")

    def rows(self, *decided):
        """The bytes approvals.tsv may hold for (decision, key, shown) rows written today."""
        days = {datetime.date.today(), datetime.date.today() - datetime.timedelta(days=1)}
        return ["".join("%s\t%s\t%s\t%s\n" % ((day.isoformat(),) + row)
                        for row in decided).encode("ascii") for day in days]

    def two_entries(self, claims_list=None):
        self.record_files(proposals=entry() + entry(SECOND, quote=SECOND_QUOTE),
                          resume=THREE_LINES, claims_list=claims_list)

    def claims(self):
        copy = self.write("copy.md", SENTENCE + "\n")
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = cli.main(["claims", "--require-local-sources", "--control", "Led forty",
                             copy], environ=self.env)
        return code


class Deciding(Writing):
    def test_csv_keeps_ids_and_facts_and_assigns_the_next_id(self):
        self.record_files(proposals=entry() + entry("Ran the team."))
        before = ("status,sentence,source,quote,note,id,facts,mine\n"
                  "approved,Counted the boxes.,,,,c8,f1 f2,keep\n"
                  "refused,Sorted the boxes.,,,,c2,,also keep\n")
        self.write("record/record/claims.csv", before)
        result = self.decide("--yes", "1", "--no", "2")
        code = result[0]
        self.assertEqual(code, 0, "the decisions failed")
        expected = (before + "approved,Led forty engineers.,sources/resume-2019.txt,"
                    "Led forty engineers,,c9,,\r\nrefused,Ran the team.,,,,c10,,\r\n")
        self.assertTrue(self.read("record/claims.csv") == expected.encode("ascii"),
                        "the old rows changed or the new ids were wrong")

    def test_a_new_csv_approvals_record_starts_with_the_byte_order_mark(self):
        self.record_files()
        before = "status,sentence,source,quote,note,id,facts\n"
        self.write("record/record/claims.csv", before)
        code = self.decide("--yes", "1")[0]
        self.assertEqual(code, 0, "the approval failed")
        made = self.read("record/approvals.csv")
        self.assertTrue(made.startswith(b"\xef\xbb\xbf" + b"date,"),
                        "a new approvals.csv has no byte order mark")
        self.assertFalse(self.read("record/claims.csv").startswith(b"\xef\xbb\xbf"),
                         "an existing table gained a byte order mark")

    def test_old_five_column_csv_still_approves(self):
        self.record_files()
        before = "status,sentence,source,quote,note\nrefused,Sorted the boxes.,,,\n"
        self.write("record/record/claims.csv", before)
        result = self.decide("--yes", "1")
        code = result[0]
        self.assertEqual(code, 0, "the approval failed")
        expected = (before + "approved,Led forty engineers.,sources/resume-2019.txt,"
                    "Led forty engineers,\r\n")
        self.assertTrue(self.read("record/claims.csv") == expected.encode("ascii"),
                        "the old list did not gain a five-cell row")

    def test_12_11_one_yes_writes_the_two_lines_and_one_row(self):
        self.record_files()
        result = self.decide("--yes", "1", shown=H_A)
        self.assertTrue(
            result == (0, "approved, offered #1, now entry #1 in your claims list\n", ""),
            "not the output expected")
        self.assertTrue(self.read("claims-list.txt") == APPROVED.encode("ascii"),
                        "not the claims list expected")
        self.assertTrue(self.read("approvals.tsv") in self.rows(("approved", E_HASH, H_A)),
                        "not the row expected")

    def test_12_12_a_wrong_shown(self):
        self.record_files(claims_list="refused\tWrote the Example style guide.\n")
        self.refused_unwritten(SHOWN_WRONG, lambda: self.decide("--yes", "1", shown=H_A))

    def test_12_13_a_number_twice(self):
        self.record_files()
        for args in (["--yes", "1,1"], ["--yes", "1", "--no", "1"], ["--no", "1,1"]):
            with self.subTest(args=args):
                self.refused_unwritten("1 is given twice", lambda: self.decide(*args))

    def test_12_14_a_number_not_offered(self):
        self.record_files()
        for args in (["--yes", "2"], ["--yes", "1", "--no", "2"]):
            with self.subTest(args=args):
                self.refused_unwritten("2 is not an offered entry", lambda: self.decide(*args))

    def test_12_15_a_line_feed_is_written_first(self):
        old = "refused\tLed fifty engineers."
        self.record_files(claims_list=old)
        self.write("record/approvals.tsv", "old row")
        code, out, _err = self.decide("--yes", "1")
        self.assertEqual(code, 0, "the write did not exit 0")
        self.assertTrue(out == "approved, offered #1, now entry #2 in your claims list\n",
                        "not the output expected")
        self.assertTrue(self.read("claims-list.txt") == (old + "\n" + APPROVED).encode("ascii"),
                        "not the claims list expected")
        self.assertTrue(self.read("approvals.tsv").startswith(b"old row\n2"),
                        "approvals.tsv got no line feed first")

    def test_12_16_a_source_edit_that_moves_the_numbers(self):
        self.two_entries()
        old = self.hash_now()
        self.write("record/" + SOURCE, "Shipped the Example importer in 2021.\n")
        now = self.listing()
        self.assertTrue("offered #1\n    sentence: %s\n" % SECOND in now,
                        "the second entry did not take number 1")
        self.refused_unwritten(SHOWN_WRONG, lambda: self.decide("--yes", "1", shown=old))
        self.assertTrue(self.lists() == (None, None), "a list file was written")

    def test_12_23_yes_without_shown(self):
        self.record_files()
        path = self.path("record", "proposals.txt")
        for option in ("--yes", "--no"):
            self.refused_unwritten("--shown is required with --yes or --no; list the proposals, "
                                   "then run the command again with --shown and the value the "
                                   "listing ends with",
                                   lambda: self.approve("--proposals", path, option, "1"))
        self.refused_unwritten("give --yes or --no with --shown",
                               lambda: self.approve("--proposals", path, "--shown", H_A))

    def test_12_29_list_values_that_are_not_allowed(self):
        self.record_files()
        path = self.path("record", "proposals.txt")
        for value in ("01", "1,,2", " 1", "+1", "1,", "1 2", "", "0", "1\n", chr(0x661)):
            for option in ("--yes", "--no"):
                with self.subTest(value=value, option=option):
                    self.usage_error("--proposals", path, "--shown", H_A, option, value)
        for value in ("10", "9" * 5000):
            self.refused_unwritten("%s is not an offered entry" % value,
                                   lambda: self.decide("--yes", value, shown=H_A))

    def test_12_30_a_claims_list_with_one_sentence_twice(self):
        self.record_files(claims_list="refused\t%s\nrefused\tled forty engineers.\n" % SENTENCE)
        path = self.path("record", "proposals.txt")
        reason = "entries #1 and #2 are the same sentence"
        self.refused_unwritten(reason, lambda: self.approve("--proposals", path))
        self.refused_unwritten(reason, lambda: self.decide("--yes", "1", shown=H_A))
        self.refused_unwritten(reason, lambda: self.approve("--withdraw", "1"))

    def test_12_31_an_unknown_status_stops_a_write_too(self):
        self.record_files(claims_list="bogus\t%s\n" % SENTENCE)
        reason = "unknown status in entry #1"
        self.refused_unwritten(reason, lambda: self.decide("--yes", "1", shown=H_A))
        self.refused_unwritten(reason, lambda: self.approve("--withdraw", "1"))

    def test_12_38_an_edit_to_a_shown_neighbour_line(self):
        self.record_files(resume=THREE_LINES)
        self.assertTrue(self.hash_now() == H_E, "not the H of listing E")
        self.write("record/" + SOURCE, THREE_LINES.replace("of five", "of fifty"))
        self.refused_unwritten(SHOWN_WRONG, lambda: self.decide("--yes", "1", shown=H_E))
        self.assertTrue(
            self.hash_now() == "c4b44768096d13944ac521cde75625c29897b7691e541f6d4bbeb092bcf290c7",
            "not the new H expected")

    def test_12_43_the_entry_number_counts_the_list(self):
        self.record_files(claims_list="refused\tIncreased revenue tenfold.\n"
                          "refused\tWrote the Example style guide.\n")
        result = self.decide(
            "--yes", "1",
            shown="051dbf8b59657147f22446ea645a459cbd3078c95ea5c2f1b4ad1cfccb2312e8")
        self.assertTrue(
            result == (0, "approved, offered #1, now entry #3 in your claims list\n", ""),
            "not the output expected")

    def test_a_yes_and_a_no_only_append(self):
        kept = "# mine\nrefused\tWrote the Example style guide.\n"
        self.two_entries(claims_list=kept)
        self.write("record/approvals.tsv", "old row\n")
        shown = self.hash_now()
        result = self.decide("--yes", "1", "--no", "2", shown=shown)
        self.assertTrue(
            result == (0, "approved, offered #1, now entry #2 in your claims list\n"
                       "refused, offered #2, now entry #3 in your claims list\n", ""),
            "not the output expected")
        claims_list, approvals = self.lists()
        self.assertTrue(claims_list == (kept + APPROVED + "refused\t%s\n" % SECOND).encode(),
                        "not the claims list expected")
        second_key = hashlib.sha256(
            ("shipped the example importer in 2021\t%s\t%s"
             % (SOURCE, SECOND_QUOTE)).encode("ascii")).hexdigest()
        self.assertTrue(
            approvals in [b"old row\n" + rows for rows in self.rows(
                ("approved", E_HASH, shown), ("refused", second_key, shown))],
            "not the rows expected")

    def test_rows_are_in_number_order_whatever_order_the_options_give(self):
        self.two_entries()
        code, out, _err = self.decide("--no", "1", "--yes", "2")
        self.assertEqual(code, 0, "the write did not exit 0")
        self.assertTrue(out == "refused, offered #1, now entry #1 in your claims list\n"
                        "approved, offered #2, now entry #2 in your claims list\n",
                        "not the order expected")

    def test_a_quote_that_fails_the_second_check_writes_nothing(self):
        self.record_files()
        real = approve._offer
        calls = []

        def changed_later(*args):
            calls.append(None)
            return real(*args) if len(calls) == 1 else (None, "quote not found")

        with mock.patch.object(approve, "_offer", changed_later):
            self.refused_unwritten(CHANGED, lambda: self.decide("--yes", "1", shown=H_A))

    def test_12_20_claims_checks_the_approved_sentence_against_its_source(self):
        self.record_files()
        code = self.decide("--yes", "1", shown=H_A)[0]
        self.assertEqual(code, 0, "the write did not exit 0")
        code = self.claims()
        self.assertEqual(code, 0, "claims did not pass the approved sentence")
        self.write("record/" + SOURCE, "Led fifty engineers at Example Corp.\n")
        code = self.claims()
        self.assertEqual(code, 1, "claims passed a quote its source no longer holds")


class Withdrawing(Writing):
    def approved(self):
        """The state after 12.11."""
        self.record_files()
        code = self.decide("--yes", "1", shown=H_A)[0]
        self.assertEqual(code, 0, "the write did not exit 0")
        return self.lists()

    def test_12_17_withdraw_appends_one_row(self):
        claims_list, approvals = self.approved()
        result = self.approve("--withdraw", "1")
        self.assertTrue(
            result == (0, "withdrawn, claims list entry #1: %s\n%s" % (SENTENCE, STILL), ""),
            "not the output expected")
        self.assertTrue(self.read("claims-list.txt") == claims_list, "the claims list changed")
        self.assertTrue(
            self.read("approvals.tsv")
            in [approvals + row for row in self.rows(("withdrawn", E_HASH, "none"))],
            "not the row expected")

    def test_the_key_of_an_entry_with_a_source_and_no_quote(self):
        self.record_files(claims_list="refused\tWrote the Example style guide.\n"
                          "approved\t%s\t %s \tmy note\n" % (SENTENCE, SOURCE))
        code, out, _err = self.approve("--withdraw", "2")
        self.assertEqual(code, 0, "the withdrawal did not exit 0")
        self.assertTrue(out.startswith("withdrawn, claims list entry #2: "), "not entry 2")
        key = hashlib.sha256(
            ("led forty engineers\t%s\t" % SOURCE).encode("ascii")).hexdigest()
        self.assertTrue(self.read("approvals.tsv") in self.rows(("withdrawn", key, "none")),
                        "not the row expected")

    def test_12_24_only_an_approved_entry(self):
        self.record_files(claims_list="refused\t%s\n" % SENTENCE)
        for number in ("1", "2", "9" * 5000):
            self.refused_unwritten("entry #%s is not an approved entry" % number,
                                   lambda: self.approve("--withdraw", number))
        os.remove(self.path("record", "claims-list.txt"))
        self.refused_unwritten("entry #1 is not an approved entry",
                               lambda: self.approve("--withdraw", "1"))

    def test_12_32_withdraw_values_that_are_not_allowed(self):
        self.approved()
        for value in ("x", "0", "01", "1,2", "", "-1"):
            with self.subTest(value=value):
                self.usage_error("--withdraw", value)
        self.usage_error("--withdraw")

    def test_12_33_withdraw_takes_no_other_option(self):
        self.approved()
        for option, value in (("--proposals", self.path("record", "proposals.txt")),
                              ("--shown", H_A), ("--yes", "1"), ("--no", "1")):
            with self.subTest(option=option):
                self.usage_error("--withdraw", "1", option, value)

    def test_12_35_approved_again_after_its_lines_are_deleted(self):
        self.approved()
        code = self.approve("--withdraw", "1")[0]
        self.assertEqual(code, 0, "the withdrawal did not exit 0")
        self.write("record/claims-list.txt", "")
        listing = self.listing()
        self.assertTrue(listing.startswith("offered #1\n"), "the entry is not offered again")
        shown = listing.splitlines()[-1][len("shown: "):]
        result = self.decide("--yes", "1", shown=shown)
        self.assertTrue(
            result == (0, "approved, offered #1, now entry #1 in your claims list\n", ""),
            "not the output expected")
        rows = [line.split("\t")[1:3]
                for line in self.read("approvals.tsv").decode("ascii").splitlines()]
        self.assertTrue(rows == [["approved", E_HASH], ["withdrawn", E_HASH], ["approved", E_HASH]],
                        "not the rows expected")


class Failures(Writing):
    def failing_second_append(self):
        """_append that writes part of approvals.tsv and then fails."""
        real = approve._append

        def append(path, data):
            if path.endswith("approvals.tsv"):
                real(path, data[:7])
                raise OSError("disk full")
            real(path, data)

        return mock.patch.object(approve, "_append", append)

    def test_a_failed_append_restores_both_files(self):
        self.record_files(claims_list="refused\tLed fifty engineers.")
        self.write("record/approvals.tsv", "old row\n")
        shown = self.hash_now()
        before = self.lists()
        with self.failing_second_append():
            result = self.decide("--yes", "1", shown=shown)
        self.assertTrue(result == (2, "", "cannot run: %s\n" % NOTHING_CHANGED),
                        "not the refusal expected")
        self.assertTrue(self.lists() == before, "a file was not restored")

    def test_a_failed_append_removes_the_files_the_run_created(self):
        self.record_files()
        with self.failing_second_append():
            result = self.decide("--yes", "1", shown=H_A)
        self.assertTrue(result == (2, "", "cannot run: %s\n" % NOTHING_CHANGED),
                        "not the refusal expected")
        self.assertTrue(self.lists() == (None, None), "a created file was left")

    def test_approvals_that_is_a_folder_restores_the_claims_list(self):
        self.record_files(claims_list="refused\tLed fifty engineers.\n")
        os.mkdir(self.path("record", "approvals.tsv"))
        shown = self.hash_now()
        before = self.read("claims-list.txt")
        result = self.decide("--yes", "1", shown=shown)
        self.assertTrue(result == (2, "", "cannot run: %s\n" % NOTHING_CHANGED),
                        "not the refusal expected")
        self.assertTrue(self.read("claims-list.txt") == before, "the claims list was not cut")
        self.assertTrue(os.path.isdir(self.path("record", "approvals.tsv")), "the folder went")

    def test_a_restore_that_fails_too(self):
        self.record_files(claims_list="refused\tLed fifty engineers.\n")
        shown = self.hash_now()
        with self.failing_second_append(), \
                mock.patch.object(approve.os, "truncate", side_effect=OSError("no")):
            result = self.decide("--yes", "1", shown=shown)
        self.assertTrue(result == (2, "", "cannot run: %s\n" % CHECK_FILES),
                        "not the refusal expected")
        # The other file is still restored: this run created it.
        self.assertTrue(self.read("approvals.tsv") is None, "approvals.tsv was not removed")

    def test_a_withdrawal_that_cannot_be_appended(self):
        self.record_files(claims_list=APPROVED)
        before = self.lists()
        with self.failing_second_append():
            result = self.approve("--withdraw", "1")
        self.assertTrue(result == (2, "", "cannot run: %s\n" % NOTHING_CHANGED),
                        "not the refusal expected")
        self.assertTrue(self.lists() == before, "a file was not restored")

    def test_output_that_cannot_be_written_leaves_the_decisions(self):
        self.record_files()
        path = self.path("record", "proposals.txt")
        for args in (["--proposals", path, "--shown", H_A, "--yes", "1"], ["--withdraw", "1"]):
            err = io.StringIO()
            with redirect_stdout(Broken()), redirect_stderr(err):
                code = cli.main(["approve"] + args, environ=self.env)
            self.assertEqual(code, 2, "lost output did not exit 2")
            self.assertTrue(err.getvalue() == "cannot run: cannot write output\n",
                            "not the line expected")
        claims_list, approvals = self.lists()
        self.assertTrue(claims_list == APPROVED.encode("ascii"), "the decision did not stand")
        self.assertTrue(approvals.count(b"\n") == 2, "not two rows")

    def test_a_target_the_write_guard_refuses_is_not_written(self):
        outside = self.write("outside.tsv", "kept\n")
        self.record_files(claims_list=APPROVED.replace("approved", "refused"))
        link = self.path("record", "approvals.tsv")
        os.symlink(outside, link)
        self.write("record/proposals.txt", entry(SECOND, quote=SECOND_QUOTE))
        self.write("record/" + SOURCE, THREE_LINES)
        shown = self.hash_now()
        reason = ("%s is inside the record folder as written but resolves outside it" % link)
        self.refused_unwritten(reason, lambda: self.decide("--yes", "1", shown=shown))
        self.write("record/claims-list.txt", APPROVED)
        self.refused_unwritten(reason, lambda: self.approve("--withdraw", "1"))
        with open(outside, "rb") as handle:
            self.assertTrue(handle.read() == b"kept\n", "the outside file was written")


OTHER = "approved\tWrote the Example style guide.\n"
EDITED = "refused\tReviewed two hiring panels.\n"


class ClaimsListKept(Writing):
    """The claims list is read from inside the record folder only, is never the approval
    record too, and is as it was listed when a decision is appended to it."""

    def remove_list_files(self):
        for name in ("claims-list.txt", "approvals.tsv"):
            if os.path.lexists(self.path("record", name)):
                os.remove(self.path("record", name))

    def test_a_claims_list_that_leads_outside_the_record_folder_is_not_read(self):
        outside = "Marker sentence kept elsewhere."
        target = self.write("outside-list.txt", "approved\t%s\n" % outside)
        self.record_files()
        self.write("record/approvals.tsv", "old row\n")
        os.symlink(target, self.path("record", "claims-list.txt"))
        path = self.path("record", "proposals.txt")
        for args in (["--withdraw", "1"], ["--proposals", path],
                     ["--proposals", path, "--shown", H_A, "--yes", "1"]):
            with self.subTest(args=args[0], options=len(args)):
                before = self.snapshot()
                code, out, err = self.approve(*args)
                self.assertTrue(outside not in out + err, "the outside sentence was printed")
                self.assertTrue((code, out, err) == (2, "", "cannot run: %s\n" % UNREAD),
                                "not the refusal expected")
                self.assertTrue(self.snapshot() == before, "a refusal changed the record")

    def test_a_claims_list_that_is_a_dangling_link_or_a_folder_cannot_be_read(self):
        self.record_files()
        name = self.path("record", "claims-list.txt")
        for make, remove in ((lambda: os.symlink(self.path("record", "gone.txt"), name),
                              os.remove),
                             (lambda: os.mkdir(name), os.rmdir)):
            make()
            self.refused(UNREAD)
            self.refused_unwritten(UNREAD, lambda: self.approve("--withdraw", "1"))
            remove(name)

    def test_a_claims_list_that_links_to_a_file_inside_the_record_folder_is_used(self):
        self.record_files()
        kept = self.write("record/lists/mine.txt", OTHER)
        os.symlink(kept, self.path("record", "claims-list.txt"))
        code, out, _err = self.decide("--yes", "1")
        self.assertEqual(code, 0, "the write did not exit 0")
        self.assertTrue(out == "approved, offered #1, now entry #2 in your claims list\n",
                        "not the output expected")
        self.assertTrue(self.read("lists/mine.txt") == (OTHER + APPROVED).encode("ascii"),
                        "the linked list was not appended to")

    def refuses_one_file(self):
        """A yes and a withdrawal both refuse and leave the record folder as it was."""
        shown = self.hash_now()
        self.refused_unwritten(NOTHING_CHANGED,
                               lambda: self.decide("--yes", "1", shown=shown))
        self.refused_unwritten(NOTHING_CHANGED, lambda: self.approve("--withdraw", "1"))

    def test_approvals_that_links_to_the_claims_list_is_not_written(self):
        self.record_files(claims_list=OTHER)
        os.symlink(self.path("record", "claims-list.txt"),
                   self.path("record", "approvals.tsv"))
        self.refuses_one_file()

    def test_approvals_that_is_a_hard_link_of_the_claims_list_is_not_written(self):
        self.record_files(claims_list=OTHER)
        os.link(self.path("record", "claims-list.txt"), self.path("record", "approvals.tsv"))
        self.refuses_one_file()

    def test_one_file_is_not_damaged_when_the_second_append_would_fail(self):
        self.record_files(claims_list=OTHER)
        os.symlink(self.path("record", "claims-list.txt"),
                   self.path("record", "approvals.tsv"))
        real = approve._append
        calls = []

        def fail_second(path, data):
            calls.append(None)
            if len(calls) == 2:
                raise OSError("disk full")
            real(path, data)

        shown = self.hash_now()
        with mock.patch.object(approve, "_append", fail_second):
            result = self.decide("--yes", "1", shown=shown)
        self.assertTrue(self.read("claims-list.txt") == OTHER.encode("ascii"),
                        "the claims list was changed")
        self.assertTrue(result == (2, "", "cannot run: %s\n" % NOTHING_CHANGED),
                        "not the refusal expected")

    def test_approvals_that_links_to_a_claims_list_not_yet_made_creates_nothing(self):
        # The second name is one file with the list where the file system ignores case.
        for name in ("claims-list.txt", "Claims-List.txt"):
            with self.subTest(name=name):
                self.remove_list_files()
                self.record_files()
                os.symlink(self.path("record", name), self.path("record", "approvals.tsv"))
                self.refused_unwritten(NOTHING_CHANGED,
                                       lambda: self.decide("--yes", "1", shown=H_A))

    # Known limit: an edit made after the last read of the claims list is not seen.
    def test_a_claims_list_edited_after_the_listing_is_not_appended_to(self):
        real = approve.write_guard.recheck
        name = self.path("record", "claims-list.txt")
        cases = (("edited", OTHER, OTHER + EDITED), ("appears", None, EDITED),
                 ("disappears", OTHER, None))
        for label, listed, edited in cases:
            for approvals in (None, "old row\n"):
                with self.subTest(label=label, approvals=approvals):
                    self.remove_list_files()
                    self.record_files(claims_list=listed)
                    if approvals is not None:
                        self.write("record/approvals.tsv", approvals)
                    shown = self.hash_now()

                    def edit_then_check(*args):
                        if edited is None:
                            os.remove(name)
                        else:
                            self.write("record/claims-list.txt", edited)
                        return real(*args)

                    with mock.patch.object(approve.write_guard, "recheck", edit_then_check):
                        result = self.decide("--yes", "1", shown=shown)
                    self.assertTrue(result == (2, "", "cannot run: %s\n" % CHANGED),
                                    "not the refusal expected")
                    self.assertTrue(
                        self.lists() == tuple(None if text is None else text.encode("ascii")
                                              for text in (edited, approvals)),
                        "not the editor's bytes, or approvals.tsv changed")

    def test_12_18_claims_requiring_a_record_fails_a_withdrawn_approval(self):
        self.record_files()
        code = self.decide("--yes", "1")[0]
        self.assertEqual(code, 0, "the write did not exit 0")
        draft = self.write("draft.md", SENTENCE + "\n")

        def claims_run():
            out, err = io.StringIO(), io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                code = cli.main(["claims", "--require-approval-record", "--control",
                                 "Led forty", draft], environ=self.env)
            return code, out.getvalue()

        code = claims_run()[0]
        self.assertEqual(code, 0, "claims did not pass the recorded approval")
        code = self.approve("--withdraw", "1")[0]
        self.assertEqual(code, 0, "the withdrawal did not exit 0")
        code, out = claims_run()
        self.assertEqual(code, 1, "claims passed a withdrawn approval")
        self.assertTrue("approval withdrawn, entry #1\n" in out, "not the line expected")


class TrailRows(Writing):
    APP = "record/applications/2026-01-05-example-role"

    def put(self, name="record/applications/2026-01-05-example-role/proposals.txt"):
        self.record_files()
        os.makedirs(self.path(*self.APP.split("/")), exist_ok=True)
        return self.write(name, entry())

    def on(self, path, *args):
        shown = self.approve("--proposals", path)[1].splitlines()[-1][len("shown: "):]
        return self.approve("--proposals", path, "--shown", shown, *args)

    def rows(self):
        return trail.read(self.path(*self.APP.split("/")))

    def no_trail(self):
        found = [name for _top, _folders, files in os.walk(self.dir) for name in files
                 if name == "trail.csv"]
        self.assertTrue(found == [], "a trail was made")

    def test_a_yes_on_an_applications_file_adds_one_row(self):
        code, out, err = self.on(self.put(), "--yes", "1")
        self.assertTrue(code == 0 and err == "" and "now entry #1 " in out, "not decided")
        rows = self.rows()
        self.assertTrue(len(rows) == 1, "not one row")
        self.assertTrue(rows[0]["kind"] == "approval" and rows[0]["confirmed"] == "yes"
                        and rows[0]["evidence"] == "proposals.txt" and len(rows[0]["sha256"]) == 64
                        and rows[0]["what"] == "approve recorded claims list entries: "
                        "approved 1; refused none", "not the row expected")
        self.assertTrue(SENTENCE not in "".join(rows[0].values()), "the row holds a sentence")

    def test_a_no_is_recorded_as_refused(self):
        self.on(self.put(), "--no", "1")
        self.assertTrue(self.rows()[0]["what"].endswith("approved none; refused 1"),
                        "not recorded as refused")

    def test_a_listing_and_a_refused_run_add_no_row(self):
        path = self.put()
        self.approve("--proposals", path)
        code = self.approve("--proposals", path, "--shown", "0" * 64, "--yes", "1")[0]
        self.assertTrue(code == 2, "the refused run did not exit 2")
        self.no_trail()

    def test_withdraw_adds_no_row(self):
        path = self.put()
        self.on(path, "--yes", "1")
        self.assertTrue(self.approve("--withdraw", "1")[0] == 0, "not withdrawn")
        self.assertTrue(len(self.rows()) == 1, "withdraw added a row")

    def test_a_file_elsewhere_adds_no_row(self):
        for name in ("record/proposals.txt", "record/applications/proposals.txt",
                     self.APP + "/final/proposals.txt"):
            with self.subTest(name=name):
                self.write("record/claims-list.txt", "")
                self.assertTrue(self.on(self.put(name), "--yes", "1")[0] == 0, "not decided")
                self.no_trail()

    def test_a_link_to_a_file_outside_an_application_adds_no_row(self):
        kept = self.put("record/proposals.txt")
        link = self.path(*(self.APP + "/proposals.txt").split("/"))
        os.symlink(kept, link)
        self.assertTrue(self.on(link, "--yes", "1")[0] == 0, "not decided")
        self.no_trail()

    def test_a_row_that_cannot_be_added_leaves_the_run_as_it_was(self):
        path = self.put()
        os.mkdir(self.path(*(self.APP + "/trail.csv").split("/")))
        code, out, err = self.on(path, "--yes", "1")
        self.assertTrue(code == 0 and "now entry #1 " in out, "the run did not stand")
        self.assertTrue(err.startswith("warning: the step was done, but its row could not be "
                                       "added to trail.csv: ") and err.count("\n") == 1,
                        "not one warning line")

    def test_a_failed_write_adds_no_row(self):
        path = self.put()
        os.mkdir(self.path("record", "approvals.tsv"))
        code = self.on(path, "--yes", "1")[0]
        self.assertTrue(code == 2, "the failed write did not exit 2")
        self.no_trail()

    def test_a_trail_that_is_a_link_to_a_valid_empty_trail_keeps_the_approval(self):
        path = self.put()
        kept = self.path("elsewhere", "trail.csv")
        os.makedirs(os.path.dirname(kept), exist_ok=True)
        with open(kept, "wb") as handle:
            handle.write(tables.data(list(trail.COLUMNS), []))
        with open(kept, "rb") as handle:
            before = handle.read()
        link = self.path(*(self.APP + "/trail.csv").split("/"))
        os.symlink(kept, link)
        code, out, err = self.on(path, "--yes", "1")
        self.assertTrue(code == 0 and "now entry #1 " in out, "the approval did not stand")
        self.assertTrue(os.path.islink(link) and os.readlink(link) == kept, "the link changed")
        with open(kept, "rb") as handle:
            self.assertTrue(handle.read() == before, "the linked trail changed")
        self.assertTrue(err.startswith("warning: the step was done, but its row could not be "
                                       "added to trail.csv: ") and err.count("\n") == 1,
                        "not one warning line")


REASON = "I helped; I did not lead"
CSV_HEADER = "status,sentence,source,quote,note,id,facts\n"
LISTED = "not offered, proposal entry #1: already in the claims list"
NO_CSV = ("a reason needs record/claims.csv; run track-record upgrade --yes and list the "
          "proposals again, or leave the reason out")
ONE_LINE = "--reason %s: the reason must be one line of text"


class Reasons(Writing):
    """A reason on a no (approve.md revision 11): it is kept in the note cell of the refused
    row of the claims list and nowhere else, and it is shown back when the sentence comes again."""

    def csv_list(self, rows=""):
        self.write("record/record/claims.csv", CSV_HEADER + rows)

    def at(self, path, *args):
        shown = self.approve("--proposals", path)[1].splitlines()[-1][len("shown: "):]
        return self.approve("--proposals", path, "--shown", shown, *args)

    def application(self):
        """Two entries in an application folder, so a decision also writes a trail row."""
        self.record_files(resume=THREE_LINES)
        self.csv_list()
        return self.write("record/applications/2026-01-05-example-role/proposals.txt",
                          entry() + entry(SECOND, quote=SECOND_QUOTE))

    def test_a_reason_goes_to_the_note_cell_of_its_refused_row_and_nowhere_else(self):
        path = self.application()
        code, out, err = self.at(path, "--yes", "1", "--no", "2", "--reason", "2", REASON)
        self.assertTrue(code == 0 and err == "", "the decisions did not stand")
        self.assertTrue(REASON not in out, "the reason is printed by the decision")
        expected = (CSV_HEADER
                    + "approved,%s,%s,%s,,c1,\r\n" % (SENTENCE, SOURCE, QUOTE)
                    + "refused,%s,,,%s,c2,\r\n" % (SECOND, REASON))
        self.assertTrue(self.read("record/claims.csv") == expected.encode("ascii"),
                        "the reason is not in the note cell of the refused row")
        self.assertTrue(self.read("applications/2026-01-05-example-role/trail.csv") is not None,
                        "no trail row was written, so the case did not run")
        holding = sorted(os.path.relpath(name, self.record)
                         for name, (content, _mtime) in self.snapshot().items()
                         if isinstance(content, bytes) and REASON.encode("utf-8") in content)
        self.assertTrue(holding == ["record/claims.csv"],
                        "the reason is in a file other than the claims list")

    def test_each_refusal_writes_nothing_and_says_why(self):
        self.two_entries()
        self.csv_list()
        for args, reason in (
                (["--yes", "1", "--no", "2", "--reason", "1", REASON],
                 "--reason 1: 1 is not in --no; add it to --no or drop the reason"),
                (["--no", "2", "--reason", "2", REASON, "--reason", "2", "again"],
                 "--reason 2 is given twice; give it once"),
                (["--no", "2", "--reason", "2", "two\nlines"], ONE_LINE % "2"),
                (["--no", "2", "--reason", "2", "a\tb"], ONE_LINE % "2"),
                (["--no", "2", "--reason", "2", "   "], ONE_LINE % "2")):
            with self.subTest(args=args):
                self.refused_unwritten(reason, lambda args=args: self.decide(*args))

    def test_a_reason_in_a_folder_with_the_old_text_list_is_refused_and_writes_nothing(self):
        self.record_files(claims_list="")
        self.refused_unwritten(NO_CSV, lambda: self.decide("--no", "1", "--reason", "1", REASON))

    def test_the_same_sentence_again_shows_the_reason_under_its_line(self):
        self.two_entries()
        self.csv_list("refused,%s,,,%s,c1,\r\n" % (SENTENCE, REASON))
        lines = self.listing().splitlines()
        where = lines.index(LISTED) if LISTED in lines else -1
        self.assertTrue(where >= 0 and lines[where + 1] == "    your reason: %s" % REASON,
                        "the reason is not shown under its line")
        # The shown value the listing ends with is still the one a decision accepts: the
        # second entry is offered, and its yes is recorded.
        self.assertTrue(lines[-1].startswith("shown: "), "the listing does not end with shown")
        code, out, err = self.approve("--proposals", self.path("record", "proposals.txt"),
                                      "--shown", lines[-1][len("shown: "):], "--yes", "1")
        self.assertTrue(code == 0 and "now entry #2 " in out, "the shown value was not accepted")

    def test_a_refused_row_without_a_note_and_an_approved_row_with_one_show_no_reason(self):
        self.record_files()
        for rows in ("refused,%s,,,,c1,\r\n" % SENTENCE,
                     "approved,%s,%s,%s,hand note,c1,\r\n" % (SENTENCE, SOURCE, QUOTE)):
            with self.subTest(rows=rows):
                self.csv_list(rows)
                self.assertTrue("your reason" not in self.listing(), "a reason line with no reason")

    def test_a_reason_alone_lists_nothing_and_writes_nothing(self):
        self.two_entries()
        self.csv_list()
        before = self.snapshot()
        code, out, err = self.approve("--proposals", self.path("record", "proposals.txt"),
                                      "--reason", "2", REASON)
        self.assertTrue(code == 2 and out == "" and err.startswith("cannot run: --shown is "
                        "required with --yes or --no; "), "a reason alone did not refuse")
        self.assertTrue(self.snapshot() == before, "a refused run changed the record folder")

    def test_a_reason_is_shown_under_its_own_sentence_whatever_the_rows_around_it_are(self):
        # A blank row and a row marked as a comment are no entries, and a status typed in
        # another case is still a refusal: the reason must follow its sentence, not its row.
        self.two_entries()
        self.csv_list(",,,,,,\r\n"
                      "#skip,%s,,,a note on a comment,c1,\r\n" % SECOND
                      + "refused,%s,,,,c2,\r\n" % SENTENCE
                      + "Refused,%s,,,%s,c3,\r\n" % (SECOND, REASON))
        lines = self.listing().splitlines()
        shown = [line for line in lines if line.startswith("    your reason: ")]
        self.assertTrue(shown == ["    your reason: %s" % REASON],
                        "a reason is shown under no sentence, or under the wrong one")
        where = lines.index(shown[0])
        self.assertTrue(lines[where - 1] == "not offered, proposal entry #2: already in the "
                        "claims list", "the reason is not under its own sentence")

    def test_a_reason_that_starts_with_equals_is_shown_back_as_typed(self):
        self.record_files()
        self.csv_list()
        code = self.decide("--no", "1", "--reason", "1", "=I kept the books")[0]
        self.assertTrue(code == 0, "the no did not stand")
        self.assertTrue("    your reason: =I kept the books\n" in self.listing(),
                        "the reason is not shown back as typed")


class SavedAnswerIds(Writing):
    """A claim id a saved answer still names is never given to another claim."""

    def test_a_named_id_whose_row_was_deleted_is_not_given_again(self):
        self.record_files(proposals=entry() + entry("Ran the team."))
        before = CSV_HEADER + "approved,Counted the boxes.,,,,c2,\r\n"
        self.write("record/record/claims.csv", before)
        # Not a whole standing answers table: the file is searched, not read as one.
        self.write("record/record/standing-answers.csv",
                   "key,source\ngone,record/claims.csv#c7\nkept,record/claims.csv#c2\n")
        code = self.decide("--yes", "1", "--no", "2")[0]
        self.assertEqual(code, 0, "the decisions failed")
        expected = (before + "approved,%s,%s,%s,,c8,\r\n" % (SENTENCE, SOURCE, QUOTE)
                    + "refused,Ran the team.,,,,c9,\r\n")
        self.assertTrue(self.read("record/claims.csv") == expected.encode("ascii"),
                        "a new id is not above the highest one a saved answer names")

    def test_a_saved_answers_file_that_cannot_be_read_writes_nothing(self):
        self.record_files()
        self.write("record/record/claims.csv", CSV_HEADER)
        os.mkdir(self.path("record", "record", "standing-answers.csv"))
        shown = self.hash_now()
        self.refused_unwritten(STANDING_UNREAD,
                               lambda: self.decide("--yes", "1", shown=shown))

    def utf16_saved_answers_file(self, bom, codec):
        self.record_files(proposals=entry() + entry("Ran the team."))
        before = CSV_HEADER + "approved,Counted the boxes.,,,,c2,\r\n"
        self.write("record/record/claims.csv", before)
        table = "key,source\r\nkept,record/claims.csv#c2\r\ngone,record/claims.csv#c7\r\n"
        with open(self.path("record", "record", "standing-answers.csv"), "wb") as handle:
            handle.write(bom + table.encode(codec))
        code = self.decide("--yes", "1", "--no", "2")[0]
        self.assertEqual(code, 0, "the decisions failed")
        expected = (before + "approved,%s,%s,%s,,c8,\r\n" % (SENTENCE, SOURCE, QUOTE)
                    + "refused,Ran the team.,,,,c9,\r\n")
        self.assertTrue(self.read("record/claims.csv") == expected.encode("ascii"),
                        "a saved answers file in UTF-16 hides the id it names")

    def test_a_named_id_in_a_utf16_le_saved_answers_file_is_not_given_again(self):
        self.utf16_saved_answers_file(b"\xff\xfe", "utf-16-le")

    def test_a_named_id_in_a_utf16_be_saved_answers_file_is_not_given_again(self):
        self.utf16_saved_answers_file(b"\xfe\xff", "utf-16-be")

    def test_a_named_id_of_more_than_nine_digits_is_still_counted(self):
        for named in (1000000000, 10000000000):
            self.write("record/record/standing-answers.csv",
                       "key,source\ngone,record/claims.csv#c%d\n" % named)
            self.assertTrue(approve._named_claim_number(self.record) == named,
                            "a long claim number a saved answer names is not counted")

    def test_a_claim_number_of_five_thousand_digits_does_not_stop_the_run(self):
        self.record_files(proposals=entry())
        before = CSV_HEADER + "approved,Counted the boxes.,,,,c2,\r\n"
        self.write("record/record/claims.csv", before)
        self.write("record/record/standing-answers.csv",
                   "key,source\nkept,record/claims.csv#c2\n"
                   "long,record/claims.csv#c%s\n" % ("9" * 5000))
        code = self.decide("--yes", "1")[0]
        self.assertEqual(code, 0, "the decision failed on a long claim number")
        # A Python with a digit limit passes the number over; one without reads it.
        limit = getattr(sys, "get_int_max_str_digits", lambda: 0)()
        following = 3 if 0 < limit < 5000 else int("9" * 5000) + 1
        expected = before + "approved,%s,%s,%s,,c%d,\r\n" % (SENTENCE, SOURCE, QUOTE, following)
        self.assertTrue(self.read("record/claims.csv") == expected.encode("ascii"),
                        "not the next id expected after a claim number of 5000 digits")


class HeaderUnderTheLock(Writing):
    def test_a_withdrawal_that_takes_the_lock_first_leaves_one_header_row(self):
        self.two_entries()
        self.write("record/record/claims.csv",
                   CSV_HEADER + "approved,%s,%s,%s,,c1,\r\n" % (SENTENCE, SOURCE, QUOTE))
        shown = self.hash_now()
        real, withdrawn = approve._turn, []

        def turn(folder):
            # The withdrawal runs once the decision has got as far as asking for the lock.
            if not withdrawn:
                withdrawn.append(None)
                withdrawn[0] = self.approve("--withdraw", "1")[0]
            return real(folder)

        with mock.patch.object(approve, "_turn", turn):
            code = self.decide("--yes", "1", shown=shown)[0]
        self.assertTrue(withdrawn == [0] and code == 0, "a run did not go through")
        made = self.read("record/approvals.csv")
        self.assertTrue(made.count(b"date,decision,key,shown") == 1, "not one header row")
        self.assertTrue(made.count(b",withdrawn,") == 1 and made.count(b",approved,") == 1,
                        "not the two rows expected")


if __name__ == "__main__":
    unittest.main()
