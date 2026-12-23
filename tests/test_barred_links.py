"""Tests for ``track-record barred`` reading the addresses of a PDF's links (spec 3.5, 10.13).

All data here is invented. The committed fixtures used are tests/fixtures/barred/*link*.pdf and
the lists list-l1.txt and list-l2.txt, written by make_fixtures.py, whose link_pdf also builds
the PDFs written at run time. A test that needs the real pdftotext or pdfinfo goes through one
gate: it runs where they are installed, fails in CI where they are not, and skips elsewhere. A
test with "stand_in" in its name puts a shell script first on PATH in place of one program or
both, and its stand-in pdfinfo answers ``-v`` with a new enough version unless the test says
otherwise (spec R11.5). A real link answer assumes a new enough pdfinfo (26.07.0), so a test of
one is skipped with an older one; the version-boundary tests run with either. Every run gets
an environment built from nothing, so no real list and no real home is read. As ci/hygiene.py asks, a failure prints a fixed message and nothing a program wrote.
"""

import functools
import inspect
import os
import re
import shutil
import stat
import sys
import unittest
from unittest import mock

from tests.support.cli import empty_environment, run_cli
from tests.support.workspace import Workspace
from tests.test_barred_pdf_layout import (NOT_READ, NOTHING, FOUND, contains_entry,
                                          load_make_fixtures, page, pdftotext_gate, printf,
                                          real_pdfinfo_is_new_enough)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FX = os.path.join(ROOT, "tests", "fixtures", "barred")
sys.path.insert(0, os.path.join(ROOT, "src"))

from career_track_record import barred, build, pdf_links, pdf_write  # noqa: E402

L1 = os.path.join(FX, "list-l1.txt")
L2 = os.path.join(FX, "list-l2.txt")
CTRL = ["--control", "Example Corp"]
HEADER = "Page  Type          URL"
MAKE = load_make_fixtures()

L1_ENTRIES = [("turnkey synergy", False), ("rockstar ninja", False), ("moonshot", False),
              ("fix it", False)]
L2_ENTRIES = [("grossweg", False), ("padded phrase", False), ("fix", True), ("caf\u00e9", False)]


NEW = "pdfinfo version 26.07.0"
OLD = "pdfinfo version 24.02.0"
XPDF = "pdfinfo version 4.05 [www.xpdfreader.com]"


def version_answer(line=NEW, status=0, stream=">&2"):
    """The start of a stand-in pdfinfo's script: its answer to ``-v``."""
    return ('if [ "$1" = "-v" ]; then echo \'%s\' %s; exit %d; fi\n' % (line, stream, status))


def info(*addresses):
    """A stand-in pdfinfo's script body: the header, then one line for each address."""
    lines = [HEADER] + ["   1  Annotation    %s" % address for address in addresses]
    return printf("".join(line + "\n" for line in lines))


def info_bytes(*lines):
    """A stand-in pdfinfo's script body writing the header and these byte lines, unchanged."""
    out = []
    for byte in b"".join(line + b"\n" for line in [HEADER.encode("ascii")] + list(lines)):
        char = chr(byte)
        out.append(char if 0x20 <= byte < 0x7F and char not in "'\\%" else "\\%03o" % byte)
    return "printf '" + "".join(out) + "'"


def address_line(raw, page_number=1):
    return b"%4d  Annotation    %s" % (page_number, raw)


def failed(label, entry, page_number=1):
    return ("FAIL  %s: 1 entries\n%s:0: entry #%d (link address, page %d)\n"
            % (label, label, entry, page_number))


def dead(reason, label="x.pdf"):
    return "DEAD  %s: %s\n" % (label, reason)


def is_ok(result, label="x.pdf", entries=5, ending=""):
    """Exit 0, nothing on standard error, and the one OK line with exactly this ending."""
    code, out, err = result
    line = (r"\AOK    %s: 0 of %d entries \(control found; [0-9]+ chars\)%s\n\Z"
            % (re.escape(label), entries, re.escape(ending)))
    return code == 0 and err == "" and re.search(line, out) is not None


def not_read(result, label="x.pdf", entries=5):
    """The OK line that says the link addresses were not read."""
    return is_ok(result, label, entries, NOT_READ)


def failed_not_read(label, entry, page_number=1):
    first, rest = failed(label, entry, page_number).split("\n", 1)
    return first + NOT_READ + "\n" + rest


class LinkCase(unittest.TestCase):
    """The run helpers."""

    def setUp(self):
        self.workspace = Workspace().__enter__()
        self.addCleanup(self.workspace.__exit__, None, None, None)
        self.work = str(self.workspace.path("work"))
        self.bin = str(self.workspace.path("bin"))
        for folder in (self.work, self.bin):
            os.mkdir(folder)

    def need_new(self):
        self.need_real()
        if not real_pdfinfo_is_new_enough():
            self.skipTest("this pdfinfo is older than 26.07.0")

    def need_real(self, *names):
        found = all(shutil.which(name) for name in names or ("pdftotext", "pdfinfo"))
        gate = pdftotext_gate(found, {"GITHUB_ACTIONS": os.getenv("GITHUB_ACTIONS", "")})
        if gate == "skip":
            self.skipTest("poppler is not installed")
        if gate == "fail":
            self.fail("poppler is not installed in CI; install poppler-utils")

    def real_path(self, *names):
        return os.pathsep.join(os.path.dirname(shutil.which(name))
                               for name in names or ("pdftotext", "pdfinfo"))

    def stand_in(self, name, body, version=None):
        """``version`` is the script's answer to ``-v``; a pdfinfo has NEW unless told."""
        if name == "pdfinfo":
            body = (version_answer() if version is None else version) + body
        path = os.path.join(self.bin, name)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("#!/bin/sh\n" + body + "\n")
        os.chmod(path, os.stat(path).st_mode | stat.S_IXUSR | stat.S_IRUSR)

    def texts(self, text=NOTHING):
        """A quiet stand-in pdftotext that gives ``text`` to both reads."""
        self.stand_in("pdftotext", printf(text))

    def write(self, name, data):
        with open(os.path.join(self.work, name), "wb") as handle:
            handle.write(data)

    def barred(self, args, path, cwd=None):
        with empty_environment({"PATH": path}):
            return run_cli(["barred"] + list(args), cwd=cwd or self.work)

    def real(self, name, listing=L1, cwd=FX):
        self.need_new()
        return self.barred(["--list", listing] + CTRL + [name], self.real_path(), cwd=cwd)

    def stood(self, body, text=NOTHING, listing=L1, name="x.pdf", version=None, options=()):
        """A run with a stand-in pdftotext and a stand-in pdfinfo, and nothing else on PATH."""
        self.texts(text)
        self.stand_in("pdfinfo", body, version)
        self.write(name, b"not really a pdf\n")
        return self.barred(["--list", listing] + CTRL + list(options) + [name], self.bin)

    def old(self, body, line=OLD, **run):
        """A run whose stand-in pdfinfo is not new enough."""
        return self.stood(body, version=version_answer(line), **run)

    def list_of(self, *entries):
        path = os.path.join(self.work, "list-own.txt")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("".join(entry + "\n" for entry in entries))
        return path

    def logged(self, log):
        with open(log, encoding="utf-8") as handle:
            return handle.read()

    def assertRun(self, result, code, out):
        """``out`` is the whole of standard output; standard error must be empty."""
        self.assertTrue(result == (code, out, ""), "not the expected exit status and output")


class KnownAnswersCase(LinkCase):
    """Spec 10.13, its table, with the real programs."""

    def test_link(self):
        self.assertRun(self.real("link.pdf"), 1, failed("link.pdf", 4))

    def test_linkpct(self):
        self.assertRun(self.real("linkpct.pdf"), 1, failed("linkpct.pdf", 1))

    def test_linkmail(self):
        self.assertRun(self.real("linkmail.pdf"), 1, failed("linkmail.pdf", 2))

    def test_linkpage(self):
        self.assertRun(self.real("linkpage.pdf"), 1, failed("linkpage.pdf", 4, 3))

    def test_linktwice(self):
        self.assertRun(self.real("linktwice.pdf"), 1, failed("linktwice.pdf", 4, 2))

    def test_linktext(self):
        self.assertRun(self.real("linktext.pdf"), 1,
                       "FAIL  linktext.pdf: 1 entries\nlinktext.pdf:13: entry #4 (1 x)\n"
                       "linktext.pdf:0: entry #4 (link address, page 1)\n")

    def test_linkutf16(self):
        self.assertRun(self.real("linkutf16.pdf", L2), 1, failed("linkutf16.pdf", 2))

    def test_linklatin1(self):
        self.assertRun(self.real("linklatin1.pdf", L2), 1, failed("linklatin1.pdf", 5))

    def test_linkpctcafe(self):
        self.assertRun(self.real("linkpctcafe.pdf", L2), 1, failed("linkpctcafe.pdf", 5))

    def test_linkword2(self):
        self.assertRun(self.real("linkword2.pdf", L2), 1, failed("linkword2.pdf", 4))

    def test_linkword(self):
        self.assertTrue(is_ok(self.real("linkword.pdf", L2), "linkword.pdf"), "not OK")

    def test_cleanlink(self):
        self.assertTrue(is_ok(self.real("cleanlink.pdf"), "cleanlink.pdf"), "not OK")

    def test_linkdash_the_known_limit_for_spaces(self):
        self.assertTrue(is_ok(self.real("linkdash.pdf"), "linkdash.pdf"), "not OK")

    def test_linkdouble_decoded_once(self):
        self.assertTrue(is_ok(self.real("linkdouble.pdf"), "linkdouble.pdf"), "not OK")

    def test_linknl_the_known_limit_for_line_breaks(self):
        self.assertTrue(is_ok(self.real("linknl.pdf"), "linknl.pdf"), "not OK")

    def test_linkbutton_the_known_limit_for_what_is_not_read(self):
        self.assertTrue(is_ok(self.real("linkbutton.pdf"), "linkbutton.pdf"), "not OK")

    def test_a_relative_address_is_read_joined_to_the_base_address(self):
        self.write("base.pdf", MAKE.link_pdf(
            [[MAKE.link(MAKE.literal("page"))]],
            catalog=b"/URI << /Base (https://example.invalid/turnkey%20synergy/) >>"))
        self.assertRun(self.real("base.pdf", cwd=self.work), 1, failed("base.pdf", 1))


class DamagedLinksCase(LinkCase):
    """Spec 10.13's three damaged PDFs. pdftotext warns about each too and is read first, so
    with both real programs each is ``pdftotext failed``, as the table says. ``links not all
    read``, the link read's own answer to the same damage, is reached only with a quiet
    stand-in pdftotext, which each ``stand_in`` test uses beside the real pdfinfo."""

    def with_stand_in_text(self, name):
        self.need_new()
        self.texts()
        path = self.bin + os.pathsep + self.real_path("pdfinfo")
        return self.barred(["--list", L1] + CTRL + [name], path, cwd=FX)

    def test_linkbaduri_with_a_stand_in_pdftotext_is_links_not_all_read(self):
        self.assertRun(self.with_stand_in_text("linkbaduri.pdf"), 2,
                       dead("links not all read", "linkbaduri.pdf"))

    def test_linkbaduri_with_the_real_programs_is_pdftotext_failed(self):
        self.assertRun(self.real("linkbaduri.pdf"), 2,
                       dead("pdftotext failed", "linkbaduri.pdf"))

    def test_linkbadtext_with_a_stand_in_pdftotext_is_links_not_all_read(self):
        self.assertRun(self.with_stand_in_text("linkbadtext.pdf"), 2,
                       dead("links not all read", "linkbadtext.pdf"))

    def test_linkbadtext_with_the_real_programs_is_pdftotext_failed(self):
        self.assertRun(self.real("linkbadtext.pdf"), 2,
                       dead("pdftotext failed", "linkbadtext.pdf"))

    def test_linkbadlist_with_a_stand_in_pdftotext_is_links_not_all_read(self):
        self.assertRun(self.with_stand_in_text("linkbadlist.pdf"), 2,
                       dead("links not all read", "linkbadlist.pdf"))

    def test_linkbadlist_with_the_real_programs_is_pdftotext_failed(self):
        self.assertRun(self.real("linkbadlist.pdf"), 2,
                       dead("pdftotext failed", "linkbadlist.pdf"))


class StandInKnownAnswersCase(LinkCase):
    """Spec 10.13, its stand-in table and the dash path."""

    def test_stand_in_usage_message_and_exit_99_is_pdfinfo_failed(self):
        self.assertRun(self.stood("echo 'Usage: pdfinfo' >&2; exit 99"), 2,
                       dead("pdfinfo failed"))

    def test_stand_in_absent_pdfinfo_is_not_read(self):
        self.texts()
        self.write("x.pdf", b"not really a pdf\n")
        result = self.barred(["--list", L1] + CTRL + ["x.pdf"], self.bin)
        self.assertTrue(not_read(result), "not an OK that says not read")

    def test_stand_in_standard_error_is_not_all_read(self):
        self.assertRun(self.stood(info() + "; echo 'turnkey synergy complaint' >&2"), 2,
                       dead("links not all read"))

    def test_stand_in_line_of_another_shape_is_not_all_read(self):
        self.assertRun(self.stood(info() + "; echo 'something else'"), 2,
                       dead("links not all read"))

    def test_stand_in_that_writes_nothing_is_not_all_read(self):
        self.assertRun(self.stood("exit 0"), 2, dead("links not all read"))

    def test_stand_in_exit_1_with_listed_text_has_no_finding_line(self):
        self.assertRun(self.stood("exit 1", text=FOUND), 2, dead("pdfinfo failed"))

    def test_stand_in_dash_path_is_two_calls_the_second_with_a_dot_slash(self):
        log = str(self.workspace.path("calls.txt"))
        self.texts()
        self.stand_in("pdfinfo", info(), "echo \"$@\" >> '%s'\n%s" % (log, version_answer()))
        self.write("-x.pdf", b"not really a pdf\n")
        result = self.barred(["--list", L1] + CTRL + ["--", "-x.pdf"], self.bin)
        self.assertTrue(is_ok(result, "-x.pdf"), "not OK")
        self.assertTrue(self.logged(log) == "-v\n-url ./-x.pdf\n", "not exactly the two calls")


class OwnPdfCase(LinkCase):
    """Spec 3.5 and 10.13: a PDF this tool wrote, with neither program on PATH."""

    ARGS = ["--list", L1, "--control", "Counted shelves", "--min-chars", "0"]

    def own(self, line="Counted shelves."):
        lines = build.parse_source("# Avery Example\n\nContact: avery@example.invalid\n\n"
                                   "## Work\n- %s\n" % line)
        return pdf_write.render([(item.number, item.kind, item.text) for item in lines],
                                title="Resume", author="Avery Example", version_id="x")

    def check(self, name, data):
        self.write(name, data)
        return self.barred(self.ARGS + [name], self.bin)

    def test_an_own_pdf_holding_nothing_listed_is_ok(self):
        self.assertTrue(is_ok(self.check("own.pdf", self.own()), "own.pdf"), "not OK")

    def test_an_own_pdf_with_a_listed_word_fails(self):
        code, out, _err = self.check("own.pdf", self.own("Counted shelves, a moonshot."))
        self.assertTrue(code == 1 and out.startswith("FAIL  own.pdf: 1 entries\n"), "not a FAIL")

    def test_an_own_pdf_with_an_annot_line_is_not_read_with_neither_program(self):
        result = self.check("own_annot.pdf", self.own() + b"% /Annot\n")
        self.assertTrue(not_read(result, "own_annot.pdf"), "not an OK that says not read")

    def test_an_own_pdf_with_an_annot_line_is_not_read_with_pdftotext_alone(self):
        self.texts(page(["Counted shelves."]))
        result = self.check("own_annot.pdf", self.own() + b"% /Annot\n")
        self.assertTrue(not_read(result, "own_annot.pdf"), "not an OK that says not read")

    def test_each_marker_makes_an_own_pdf_not_read(self):
        for marker in (b"/Annot", b"/Annots", b"/URI", b"/ObjStm", b"/Encrypt"):
            with self.subTest(marker=marker):
                result = self.check("own.pdf", self.own() + b"% " + marker + b"\n")
                self.assertTrue(not_read(result, "own.pdf"), "not an OK that says not read")

    def test_a_marker_far_into_a_large_own_pdf_still_counts(self):
        self.write("own.pdf", self.own() + b"%" + b" " * (51 << 20) + b"\n% /URI\n")
        self.texts(page(["Counted shelves."]))
        result = self.barred(self.ARGS + ["own.pdf"], self.bin)
        self.assertTrue(not_read(result, "own.pdf"), "not an OK that says not read")

    def test_stand_in_a_pdf_that_is_not_its_own_is_not_read_without_a_marker(self):
        self.texts()
        self.write("x.pdf", b"%PDF-1.4\nnothing\n")
        result = self.barred(["--list", L1] + CTRL + ["x.pdf"], self.bin)
        self.assertTrue(not_read(result), "not an OK that says not read")

    def test_stand_in_an_older_pdfinfo_does_not_excuse_an_own_pdf(self):
        self.stand_in("pdfinfo", info(), version_answer(OLD))
        result = self.check("own.pdf", self.own())
        self.assertTrue(not_read(result, "own.pdf"), "not an OK that says not read")

    def test_stand_in_a_new_pdfinfo_gone_before_the_listing(self):
        # ``-v`` answers, then the program moves itself away, so ``-url`` cannot be found.
        gone = 'if [ "$1" = "-v" ]; then /bin/mv "$0" "$0.gone"; fi\n' + version_answer()
        for data, wanted in ((self.own(), None),
                             (self.own() + b"% /URI\n",
                              dead("pdfinfo not found", "own.pdf"))):
            with self.subTest(marked=wanted is not None):
                self.stand_in("pdfinfo", info(), gone)
                result = self.check("own.pdf", data)
                if wanted is None:
                    self.assertTrue(is_ok(result, "own.pdf"), "not a plain OK")
                else:
                    self.assertRun(result, 2, wanted)

    def captured(self, data):
        with empty_environment({"PATH": self.bin}):
            return barred.run(list_path=L1, files=["own.pdf"], controls=["Counted shelves"],
                              min_chars=0, captured={"own.pdf": data})

    def test_captured_own_bytes_follow_the_same_rule(self):
        clean = self.captured(self.own())
        marked = self.captured(self.own() + b"% /URI\n")
        self.assertTrue(clean.exit_code == 0 and clean.text.find(NOT_READ) < 0,
                        "the own bytes are not a plain OK")
        self.assertTrue(marked.exit_code == 0 and marked.text.endswith(NOT_READ + "\n"),
                        "the marked bytes")


class CallCase(LinkCase):
    """Spec 3.5, "What is read", and section 3.2's order."""

    def test_stand_in_one_link_read_after_the_two_text_reads_with_no_page_option(self):
        log = str(self.workspace.path("calls.txt"))
        self.stand_in("pdftotext", "echo \"pdftotext $@\" >> '%s'\n%s" % (log, printf(NOTHING)))
        self.stand_in("pdfinfo", info(),
                      "echo \"pdfinfo $@\" >> '%s'\n%s" % (log, version_answer()))
        self.write("X.PDF", b"not really a pdf\n")
        result = self.barred(["--list", L1] + CTRL + ["X.PDF"], self.bin)
        self.assertTrue(is_ok(result, "X.PDF"), "not OK")
        self.assertTrue(self.logged(log) == "pdftotext X.PDF -\npdftotext X.PDF - -layout\n"
                                            "pdfinfo -v\npdfinfo -url X.PDF\n",
                        "not these four calls")

    def test_stand_in_captured_bytes_go_in_on_standard_input(self):
        log = str(self.workspace.path("calls.txt"))
        seen = str(self.workspace.path("seen"))
        self.texts()
        self.stand_in("pdfinfo", "/bin/cat > '%s'\n%s" % (seen, info()),
                      "echo \"$@\" >> '%s'\n%s" % (log, version_answer()))
        with empty_environment({"PATH": self.bin}):
            result = barred.run(list_path=L1, files=["x.pdf"], controls=["Example Corp"],
                                captured={"x.pdf": b"invented bytes"})
        self.assertTrue(result.exit_code == 0, "not OK")
        self.assertTrue(self.logged(log) == "-v\n-url -\n", "not these two calls")
        self.assertTrue(self.logged(seen) == "invented bytes", "other bytes on standard input")

    def test_captured_bytes_are_read_by_the_real_programs(self):
        self.need_new()
        with open(os.path.join(FX, "link.pdf"), "rb") as handle:
            data = handle.read()
        with empty_environment({"PATH": self.real_path()}):
            result = barred.run(list_path=L1, files=["x.pdf"], controls=["Example Corp"],
                                captured={"x.pdf": data})
        self.assertTrue((result.exit_code, result.text) == (1, failed("x.pdf", 4)), "no FAIL")

    def test_stand_in_a_file_that_is_not_a_pdf_has_no_link_read(self):
        self.stand_in("pdfinfo", "exit 1")
        self.write("x.txt", page(["nothing listed"]).encode("ascii"))
        result = self.barred(["--list", L1] + CTRL + ["x.txt"], self.bin)
        self.assertTrue(is_ok(result, "x.txt"), "not OK")

    def test_stand_in_a_failed_link_read_is_dead_before_the_length_check(self):
        self.assertRun(self.stood("exit 1", text="Example Corp\n"), 2, dead("pdfinfo failed"))

    def test_stand_in_a_failed_link_read_is_dead_before_the_control_check(self):
        self.assertRun(self.stood("exit 1", text=page(["x"], pad="Another firm wrote it here.")),
                       2, dead("pdfinfo failed"))

    def test_stand_in_a_pdfinfo_that_cannot_start_is_not_read(self):
        # Its version cannot be asked, so it is not new enough.
        self.texts()
        with open(os.path.join(self.bin, "pdfinfo"), "w", encoding="utf-8") as handle:
            handle.write("not executable\n")
        self.write("x.pdf", b"not really a pdf\n")
        result = self.barred(["--list", L1] + CTRL + ["x.pdf"], self.bin)
        self.assertTrue(not_read(result), "not an OK that says not read")

    def test_stand_in_a_new_pdfinfo_that_then_cannot_start_is_failed(self):
        closed = 'if [ "$1" = "-v" ]; then /bin/chmod -x "$0"; fi\n' + version_answer()
        self.assertRun(self.stood(info(), version=closed), 2, dead("pdfinfo failed"))

    def test_stand_in_a_pdfinfo_killed_by_a_signal_is_failed(self):
        # A signal gives a negative status, so "greater than 0" is not the test for failure.
        self.assertRun(self.stood(info() + "; kill -9 $$"), 2, dead("pdfinfo failed"))

    def test_stand_in_an_unforeseen_error_in_the_link_read_is_dead(self):
        with mock.patch.object(pdf_links, "link_addresses",
                               side_effect=RuntimeError("invented")):
            result = self.stood(info())
        self.assertRun(result, 2, dead("cannot read"))

    def test_the_link_read_may_run_60_seconds(self):
        for function in (pdf_links.link_addresses, pdf_links.new_enough):
            default = inspect.signature(function).parameters["timeout"].default
            self.assertTrue(default == 60, "the default is not 60")

    def test_stand_in_a_pdfinfo_that_runs_too_long_is_failed(self):
        short = functools.partial(pdf_links.link_addresses, timeout=1)
        with mock.patch.object(pdf_links, "link_addresses", short):
            result = self.stood("exec /bin/sleep 20")
        self.assertRun(result, 2, dead("pdfinfo failed"))


class OutputShapeCase(LinkCase):
    """Spec 3.5, "The output"."""

    def not_all_read(self, body):
        self.assertRun(self.stood(body), 2, dead("links not all read"))

    def test_stand_in_another_header(self):
        self.not_all_read("echo 'Page  Type  URL'")

    def test_stand_in_a_last_line_with_no_line_feed(self):
        self.not_all_read(info() + "; printf '   1  Annotation    https://example.inv'")

    def test_stand_in_a_header_with_no_line_feed(self):
        self.not_all_read("printf 'Page  Type          URL'")

    def test_stand_in_an_empty_line(self):
        self.not_all_read(info("https://example.invalid/about") + "; echo")

    def test_stand_in_one_space_after_the_page_number(self):
        self.not_all_read(info() + "; echo '   1 Annotation    https://example.invalid/a'")

    def test_stand_in_no_page_number(self):
        self.not_all_read(info() + "; echo '      Annotation    https://example.invalid/a'")

    def test_stand_in_a_crlf_header(self):
        self.not_all_read("printf 'Page  Type          URL\\r\\n'")

    def test_stand_in_white_space_alone_on_standard_error(self):
        self.not_all_read(info() + "; echo >&2")

    def test_stand_in_only_a_line_feed_ends_a_line(self):
        raw = b"https://example.invalid/a\rb\x0cc\xe2\x80\xa8moonshot"
        self.assertRun(self.stood(info_bytes(address_line(raw))), 1, failed("x.pdf", 4))

    def test_stand_in_an_empty_address_is_a_line_of_the_shape(self):
        result = self.stood("echo '%s'; echo '   1  Annotation    '" % HEADER)
        self.assertTrue(is_ok(result), "not OK")

    def test_stand_in_a_page_number_wider_than_its_column(self):
        body = info_bytes(address_line(b"https://example.invalid/moonshot", 123456))
        self.assertRun(self.stood(body), 1, failed("x.pdf", 4, 123456))


class BytesAndReadingsCase(LinkCase):
    """Spec 3.5, "Bytes to text", "Two readings" and "Matching"."""

    def address(self, raw, listing=L1):
        return self.stood(info_bytes(address_line(raw)), listing=listing)

    def test_stand_in_every_scheme_and_none(self):
        for scheme in (b"https://x.invalid/", b"mailto:", b"file:///", b"javascript:",
                       b"data:text/plain,", b""):
            with self.subTest(scheme=scheme):
                self.assertRun(self.address(scheme + b"moonshot"), 1, failed("x.pdf", 4))

    def test_stand_in_utf16_little_endian(self):
        raw = b"\xff\xfe" + "moonshot".encode("utf-16-le")
        self.assertRun(self.address(raw), 1, failed("x.pdf", 4))

    def test_stand_in_utf16_big_endian(self):
        raw = b"\xfe\xff" + "moonshot".encode("utf-16-be")
        self.assertRun(self.address(raw), 1, failed("x.pdf", 4))

    def test_stand_in_utf16_with_an_odd_last_byte_is_still_read(self):
        raw = b"\xfe\xff" + "moonshot".encode("utf-16-be") + b"x"
        self.assertRun(self.address(raw), 1, failed("x.pdf", 4))

    def test_stand_in_utf8_when_all_of_it_is_valid(self):
        self.assertRun(self.address("x/caf\u00e9".encode("utf-8"), L2), 1, failed("x.pdf", 5))

    def test_stand_in_latin1_when_any_of_it_is_not_utf8(self):
        self.assertRun(self.address(b"x/caf\xe9/\xc3\xa9", L2), 1, failed("x.pdf", 5))

    def test_stand_in_the_address_is_matched_as_written(self):
        self.assertRun(self.address(b"x/a%20b", self.list_of("a%20b")), 1, failed("x.pdf", 1))

    def test_stand_in_lower_case_hex_is_decoded(self):
        self.assertRun(self.address(b"x/caf%c3%a9", L2), 1, failed("x.pdf", 5))

    def test_stand_in_decoded_bytes_that_are_not_utf8_are_latin1(self):
        self.assertRun(self.address(b"x/caf%E9", L2), 1, failed("x.pdf", 5))

    def test_stand_in_a_percent_without_two_hex_digits_stays(self):
        listing = self.list_of("100%", "%zz", "%4")
        self.assertRun(self.address(b"x/100%/%zz/%4", listing), 1,
                       "FAIL  x.pdf: 3 entries\n" + "".join(
                           "x.pdf:0: entry #%d (link address, page 1)\n" % n for n in (1, 2, 3)))

    def test_stand_in_a_plus_is_not_a_space(self):
        self.assertTrue(is_ok(self.address(b"x/turnkey+synergy")), "not OK")

    def test_stand_in_percent_escapes_in_a_utf16_address_are_decoded(self):
        raw = b"\xfe\xff" + "x/turnkey%20synergy".encode("utf-16-be")
        self.assertRun(self.address(raw), 1, failed("x.pdf", 1))

    def test_stand_in_folding(self):
        for raw, entry in ((b"x/TURNKEY%20SYNERGY", 1), ("x/we\ufb01x it".encode("utf-8"), 5),
                           ("x/moon\u200bshot".encode("utf-8"), 4),
                           (b"x/turnkey%C2%A0synergy", 1)):
            with self.subTest(raw=raw):
                self.assertRun(self.address(raw), 1, failed("x.pdf", entry))

    def test_stand_in_the_three_forms(self):
        for raw, entry in ((b"x/turnkey%0Asynergy", "turnkey synergy"),
                           (b"x/moon-%0Ashot", "moonshot"),
                           (b"x/zebra-%0Aword", "zebra-word")):
            with self.subTest(entry=entry):
                self.assertRun(self.address(raw, self.list_of(entry)), 1, failed("x.pdf", 1))

    def test_stand_in_the_soft_hyphen_rule(self):
        self.assertRun(self.address(b"x/syn%C2%AD%0Aergy", self.list_of("syn-ergy")), 1,
                       failed("x.pdf", 1))

    def test_stand_in_addresses_are_not_joined_to_each_other(self):
        body = info_bytes(address_line(b"x/moon"), address_line(b"shot"))
        self.assertTrue(is_ok(self.stood(body)), "not OK")

    def test_stand_in_an_address_is_not_joined_to_the_page_text(self):
        for text, raw in ((page(["x"]) + "moon", b"shot"), ("shot\n" + page(["x"]), b"x/moon")):
            with self.subTest(raw=raw):
                result = self.stood(info_bytes(address_line(raw)), text=text)
                self.assertTrue(is_ok(result), "not OK")


class StrayByteCase(LinkCase):
    """Spec 3.5, "Two readings": a byte that is not valid UTF-8, anywhere in an address, must
    not hide a listed word. Without the replacing readings the whole address is read as Latin-1,
    or as UTF-16, and the word is garbled."""

    B = b"https://example.invalid/"

    # Rows a to f, each (address, entry): one byte that is not UTF-8, or one escape that
    # decodes to such a byte, would garble the entry's word under the two readings alone.
    ROWS = {"a": (b"x/turnkey%20caf\xc3\xa9%E9", "turnkey caf\u00e9"),
            "b": (b"turnkey%20caf%C3%A9?k=%FF", "turnkey caf\u00e9"),
            "c": (b"\xfc/turnkey%20caf%C3%A9", "turnkey caf\u00e9"),
            "d": (b"?k=%80&t=caf%C3%A9%20society", "caf\u00e9 society"),
            "e": (b"caf%C3%A9?k=%FF", "caf\u00e9"),
            "f": (b"moon%E2%80%8Bshot?k=%FF", "moonshot")}

    def listed(self, raw, entry):
        self.assertRun(self.stood(info_bytes(address_line(raw)), listing=self.list_of(entry)), 1,
                       failed("x.pdf", 1))

    def row(self, name):
        raw, entry = self.ROWS[name]
        self.listed(self.B + raw, entry)

    def test_stand_in_row_a_a_stray_escape_beside_a_raw_accented_letter(self):
        self.row("a")

    def test_stand_in_row_b_a_stray_escape_in_a_tracking_parameter(self):
        self.row("b")

    def test_stand_in_row_c_a_stray_raw_byte(self):
        self.row("c")

    def test_stand_in_row_d_a_stray_escape_before_the_words(self):
        self.row("d")

    def test_stand_in_row_e_a_one_word_entry(self):
        self.row("e")

    def test_stand_in_row_f_a_zero_width_character_and_a_stray_escape(self):
        self.row("f")

    def test_stand_in_escapes_that_decode_to_a_leading_fe_ff(self):
        self.listed(b"%FE%FFturnkey%20synergy", "turnkey synergy")

    def test_stand_in_escapes_that_decode_to_a_leading_ff_fe(self):
        self.listed(b"%FF%FEturnkey%20synergy", "turnkey synergy")

    # The two below start with a UTF-16 mark and are not UTF-16: only the replacing reading
    # of the address as written finds the word.
    def test_stand_in_a_leading_fe_ff_before_plain_bytes(self):
        self.listed(b"\xfe\xffmoonshot", "moonshot")

    def test_stand_in_a_leading_ff_fe_before_plain_bytes(self):
        self.listed(b"\xff\xfemoonshot", "moonshot")

    # A raw mark before an address written with escapes: the address's text is read as UTF-16
    # and shows no "%", so only decoding the escapes in its bytes finds the word.
    def test_stand_in_escapes_behind_a_raw_fe_ff(self):
        self.listed(b"\xfe\xff" + self.B + b"turnkey%20synergy", "turnkey synergy")

    def test_stand_in_escapes_behind_a_raw_ff_fe(self):
        self.listed(b"\xff\xfe" + self.B + b"turnkey%20synergy", "turnkey synergy")

    def test_stand_in_an_escaped_accented_letter_behind_a_raw_fe_ff(self):
        self.listed(b"\xfe\xff" + self.B + b"caf%C3%A9", "caf\u00e9")

    def test_stand_in_an_escaped_accented_letter_behind_a_raw_ff_fe(self):
        self.listed(b"\xff\xfe" + self.B + b"caf%C3%A9", "caf\u00e9")

    def test_stand_in_a_clean_address_behind_a_raw_mark_is_ok(self):
        for mark in (b"\xfe\xff", b"\xff\xfe"):
            with self.subTest(mark=mark):
                body = info_bytes(address_line(mark + self.B + b"about%20us"))
                self.assertTrue(is_ok(self.stood(body)), "not OK")

    def test_stand_in_a_clean_address_with_a_stray_escape_is_ok(self):
        body = info_bytes(address_line(self.B + b"about?k=%FF"))
        self.assertTrue(is_ok(self.stood(body)), "not OK")

    def test_stand_in_the_word_flag_holds_beside_a_stray_escape(self):
        body = info_bytes(address_line(self.B + b"prefix?k=%FF"))
        self.assertTrue(is_ok(self.stood(body, listing=L2)), "not OK")


class LengthAndControlCase(LinkCase):
    """Spec 3.5, "Length and control"."""

    def test_stand_in_link_addresses_add_nothing_to_the_length(self):
        without = self.stood(info())
        with_link = self.stood(info("https://example.invalid/" + "a" * 200))
        self.assertTrue(is_ok(without), "not OK")
        self.assertTrue(without == with_link, "the length changed")

    def test_stand_in_a_long_address_does_not_save_a_short_file(self):
        self.assertRun(self.stood(info("x/" + "a" * 600), text="Example Corp\n"), 2,
                       dead("too short (13 chars, minimum 500)"))

    def test_stand_in_a_control_is_not_looked_for_in_addresses(self):
        text = page(["x"], pad="Another firm shipped a reporting tool for teams.")
        self.assertRun(self.stood(info("x/Example Corp"), text=text), 2,
                       dead("control not found"))


class FindingLinesCase(LinkCase):
    """Spec section 6 as amended."""

    def test_stand_in_name_text_and_link_each_once_and_counted_once(self):
        result = self.stood(info("x/moonshot"), text=page(["a moonshot"]), name="moonshot.pdf")
        self.assertRun(result, 1, "FAIL  file #1: 1 entries\nfile #1:0: entry #4 (file name)\n"
                                  "file #1:13: entry #4 (1 x)\n"
                                  "file #1:0: entry #4 (link address, page 1)\n")

    def test_stand_in_link_lines_come_last_in_entry_order_with_the_lowest_page(self):
        body = info_bytes(address_line(b"x/moonshot", 5), address_line(b"x/moonshot", 2),
                          address_line(b"x/rockstar%20ninja", 7), address_line(b"x/moonshot", 3))
        result = self.stood(body, text=page(["a turnkey synergy"]))
        self.assertRun(result, 1, "FAIL  x.pdf: 3 entries\nx.pdf:13: entry #1 (1 x)\n"
                                  "x.pdf:0: entry #2 (link address, page 7)\n"
                                  "x.pdf:0: entry #4 (link address, page 2)\n")

    def test_stand_in_a_dead_file_gets_no_finding_line(self):
        result = self.stood("exit 1", name="moonshot.pdf")
        self.assertRun(result, 2, dead("pdfinfo failed", "file #1"))

    def test_stand_in_a_dead_file_beside_a_link_match_exits_2(self):
        self.texts()
        self.stand_in("pdfinfo", 'case "$2" in y.pdf) exit 1;; esac\n' + info("x/moonshot"))
        for name in ("x.pdf", "y.pdf"):
            self.write(name, b"not really a pdf\n")
        result = self.barred(["--list", L1] + CTRL + ["x.pdf", "y.pdf"], self.bin)
        self.assertRun(result, 2, failed("x.pdf", 4) + dead("pdfinfo failed", "y.pdf"))


class VersionCase(LinkCase):
    """R11.1, "Which pdfinfo": doubt is "not new enough"."""

    def verdict(self, version):
        return self.stood(info(), version=version)

    def test_stand_in_26_07_0_and_later_are_new_enough(self):
        for number in ("26.07.0", "26.7.0", "26.07.1", "26.10.0", "27.0.0", "100.0.0"):
            with self.subTest(number=number):
                result = self.verdict(version_answer("pdfinfo version " + number))
                self.assertTrue(is_ok(result), "not a plain OK")

    def test_stand_in_an_earlier_number_is_not_new_enough(self):
        for number in ("26.06.99", "26.06.0", "25.12.0", "24.02.0", "3.0.0", "0.62.0"):
            with self.subTest(number=number):
                result = self.verdict(version_answer("pdfinfo version " + number))
                self.assertTrue(not_read(result), "not an OK that says not read")

    def test_stand_in_any_other_line_is_not_new_enough(self):
        for line in (XPDF, "", "pdfinfo version 26.07", "pdfinfo version 26.07.0 ",
                     "pdfinfo version 26.07.0-dev", "pdfinfo version 26.07.0.1",
                     " pdfinfo version 26.07.0", "Pdfinfo version 26.07.0",
                     "pdfinfo version 4294967296.0.0", "pdftotext version 26.07.0"):
            with self.subTest(line=line):
                self.assertTrue(not_read(self.verdict(version_answer(line))),
                                "not an OK that says not read")

    def test_stand_in_the_line_must_be_the_first_of_standard_error(self):
        late = 'if [ "$1" = "-v" ]; then echo warning >&2; echo \'%s\' >&2; exit 0; fi\n' % NEW
        self.assertTrue(not_read(self.verdict(late)), "not an OK that says not read")

    def test_stand_in_the_line_on_standard_output_does_not_count(self):
        self.assertTrue(not_read(self.verdict(version_answer(stream=""))),
                        "not an OK that says not read")

    def test_stand_in_a_status_other_than_0_is_not_new_enough(self):
        for status in (1, 99):
            with self.subTest(status=status):
                self.assertTrue(not_read(self.verdict(version_answer(status=status))),
                                "not an OK that says not read")

    def test_stand_in_a_version_run_that_is_too_long_is_not_new_enough(self):
        slow = 'if [ "$1" = "-v" ]; then echo \'%s\' >&2; exec /bin/sleep 20; fi\n' % NEW
        short = functools.partial(pdf_links.new_enough, timeout=1)
        with mock.patch.object(pdf_links, "new_enough", short):
            result = self.verdict(slow)
        self.assertTrue(not_read(result), "not an OK that says not read")

    def test_stand_in_the_version_is_asked_once_in_a_run(self):
        log = str(self.workspace.path("calls.txt"))
        self.texts()
        self.stand_in("pdfinfo", info(), "echo \"$@\" >> '%s'\n%s" % (log, version_answer()))
        for name in ("x.pdf", "y.pdf"):
            self.write(name, b"not really a pdf\n")
        result = self.barred(["--list", L1] + CTRL + ["x.pdf", "y.pdf"], self.bin)
        self.assertTrue(result[0] == 0, "not OK")
        self.assertTrue(self.logged(log) == "-v\n-url x.pdf\n-url y.pdf\n", "not these calls")

    def test_stand_in_no_pdf_means_no_version_run(self):
        log = str(self.workspace.path("calls.txt"))
        self.stand_in("pdfinfo", "exit 1", "echo \"$@\" >> '%s'\n" % log)
        self.write("x.txt", page(["nothing listed"]).encode("ascii"))
        result = self.barred(["--list", L1] + CTRL + ["x.txt"], self.bin)
        self.assertTrue(is_ok(result, "x.txt"), "not a plain OK")
        self.assertTrue(not os.path.exists(log), "pdfinfo was started")


class NotNewEnoughCase(LinkCase):
    """R11.5's stand-in table, and R11.1 "Not new enough": a hit still counts, and nothing the
    listing does wrong makes the file DEAD."""

    MOON = "https://example.invalid/moonshot"

    def test_stand_in_older_and_no_address_is_ok_not_read(self):
        self.assertTrue(not_read(self.old(info())), "not an OK that says not read")

    def test_stand_in_older_and_a_listed_address_fails_not_read(self):
        self.assertRun(self.old(info(self.MOON)), 1, failed_not_read("x.pdf", 4))

    def test_stand_in_older_that_lists_then_exits_1_fails_not_read(self):
        self.assertRun(self.old(info(self.MOON) + "; exit 1"), 1, failed_not_read("x.pdf", 4))

    def test_stand_in_older_that_writes_nothing_and_exits_1_is_ok_not_read(self):
        self.assertTrue(not_read(self.old("exit 1")), "not an OK that says not read")

    def test_stand_in_xpdf_and_no_address_is_ok_not_read(self):
        self.assertTrue(not_read(self.old(info(), line=XPDF)), "not an OK that says not read")

    def test_stand_in_older_with_links_required_is_dead(self):
        self.assertRun(self.old(info(), options=["--links-required"]), 2, dead("links not read"))

    def test_stand_in_a_matching_line_counts_whatever_else_the_listing_does(self):
        line = "   1  Annotation    " + self.MOON
        for label, body in (("standard error", info(self.MOON) + "; echo trouble >&2"),
                            ("another shape", info(self.MOON) + "; echo 'something else'"),
                            ("no header", "echo '%s'" % line),
                            ("no last line feed", "printf '%%s' '%s'" % line),
                            ("killed", info(self.MOON) + "; kill -9 $$")):
            with self.subTest(label):
                self.assertRun(self.old(body), 1, failed_not_read("x.pdf", 4))

    def test_stand_in_a_listing_that_runs_too_long_still_counts_what_it_wrote(self):
        short = functools.partial(pdf_links.link_addresses, timeout=1)
        with mock.patch.object(pdf_links, "link_addresses", short):
            result = self.old(info(self.MOON) + "; exec /bin/sleep 20")
        self.assertRun(result, 1, failed_not_read("x.pdf", 4))

    def test_stand_in_no_damage_to_the_listing_makes_the_file_dead(self):
        for body in ("echo 'Usage: pdfinfo' >&2; exit 99", "exit 0", "echo 'Page  Type  URL'",
                     info() + "; echo complaint >&2"):
            with self.subTest(body=body):
                self.assertTrue(not_read(self.old(body)), "not an OK that says not read")

    def test_stand_in_the_words_are_on_each_pdf_line_and_no_other(self):
        self.texts()
        self.stand_in("pdfinfo", info(), version_answer(OLD))
        for name in ("x.pdf", "y.pdf"):
            self.write(name, b"not really a pdf\n")
        self.write("z.txt", page(["nothing listed"]).encode("ascii"))
        code, out, err = self.barred(["--list", L1] + CTRL + ["x.pdf", "z.txt", "y.pdf"],
                                     self.bin)
        endings = [line.endswith(NOT_READ) for line in out.splitlines()]
        self.assertTrue(code == 0 and err == "", "not exit 0 with a silent standard error")
        self.assertTrue(endings == [True, False, True], "not on the PDF lines alone")

    def test_stand_in_a_dead_file_does_not_say_the_words(self):
        self.assertRun(self.old(info(), text="Example Corp\n"), 2,
                       dead("too short (13 chars, minimum 500)"))


class LinksRequiredCase(LinkCase):
    """R11.3: ``--links-required``."""

    OPTION = ["--links-required"]

    def test_stand_in_a_listed_address_does_not_beat_the_option(self):
        result = self.old(info("x/moonshot"), text=page(["a moonshot"]), name="moonshot.pdf",
                          options=self.OPTION)
        self.assertRun(result, 2, dead("links not read", "file #1"))

    def test_stand_in_it_comes_before_the_length_check(self):
        self.assertRun(self.old(info(), text="Example Corp\n", options=self.OPTION), 2,
                       dead("links not read"))

    def test_stand_in_it_may_be_given_twice(self):
        self.assertRun(self.old(info(), options=self.OPTION * 2), 2, dead("links not read"))

    def test_stand_in_it_changes_nothing_when_the_links_were_read(self):
        self.assertTrue(is_ok(self.stood(info(), options=self.OPTION)), "not a plain OK")
        self.assertRun(self.stood(info("x/moonshot"), options=self.OPTION), 1,
                       failed("x.pdf", 4))

    def test_stand_in_a_file_that_is_not_a_pdf_is_not_dead(self):
        self.write("x.txt", page(["nothing listed"]).encode("ascii"))
        result = self.barred(["--list", L1] + CTRL + self.OPTION + ["x.txt"], self.bin)
        self.assertTrue(is_ok(result, "x.txt"), "not a plain OK")

    def test_an_own_pdf_with_no_link_is_not_dead_without_poppler(self):
        lines = build.parse_source("# Avery Example\n\nContact: avery@example.invalid\n\n"
                                   "## Work\n- Counted shelves.\n")
        self.write("own.pdf", pdf_write.render(
            [(item.number, item.kind, item.text) for item in lines],
            title="Resume", author="Avery Example", version_id="x"))
        result = self.barred(["--list", L1, "--control", "Counted shelves", "--min-chars", "0"]
                             + self.OPTION + ["own.pdf"], self.bin)
        self.assertTrue(is_ok(result, "own.pdf"), "not a plain OK")

    def test_it_takes_no_value_and_cannot_be_the_value_of_another_option(self):
        for args, wanted in ((["--links-required=1", "x.pdf"],
                              "cannot run: --links-required takes no value\n"),
                             (["--list", "--links-required", "x.pdf"],
                              "cannot run: --list needs a value\n")):
            with self.subTest(args=args):
                result = self.barred(args, self.bin)
                self.assertTrue(result == (2, "", wanted), "not this refusal")


class ReadyCase(LinkCase):
    """R11.2 and R11.5: ``ready`` prints barred's lines as they are."""

    def ready(self, listing):
        self.texts()
        self.stand_in("pdfinfo", listing, version_answer(OLD))
        self.write("resume.pdf", b"not really a pdf\n")
        self.write("sheet.md", b"## Checks\n\n- Claims: passed\n- Wording: passed\n"
                               b"- Keywords: passed\n- Fresh reader: passed\n"
                               b"- Resume: resume.pdf\n\nExample Corp.\n")
        with empty_environment({"PATH": self.bin, "BARRED_STRINGS_PATH": L1}):
            return run_cli(["ready", "--control", "Example Corp", "sheet.md"], cwd=self.work)

    def test_stand_in_ready_shows_the_words(self):
        code, out, err = self.ready(info())
        said = [line for line in out.splitlines() if line.endswith(NOT_READ)]
        self.assertTrue(code == 0 and err == "", "not ready with a silent standard error")
        self.assertTrue(len(said) == 1 and said[0].startswith("OK    resume.pdf: "),
                        "the resume's line does not say not read")

    def test_stand_in_ready_is_not_ready_for_a_listed_address(self):
        code, out, _err = self.ready(info("x/moonshot"))
        wanted = failed_not_read("resume.pdf", 4)
        self.assertTrue(code == 1 and out.find(wanted) >= 0, "no FAIL that says not read")


class VersionBoundaryCase(LinkCase):
    """R11.5, "The version boundary": two real PDFs. With 26.07.0 or later each FAILs on its
    link; with an older pdfinfo each file's line ends with the words. Run with whichever is
    installed, and read by the test's name and its skip."""

    def boundary(self, name, listing, entry, new):
        self.need_real()
        if real_pdfinfo_is_new_enough() is not new:
            self.skipTest("the other side of the boundary")
        result = self.barred(["--list", listing] + CTRL + [name], self.real_path(), cwd=FX)
        if new:
            self.assertRun(result, 1, failed(name, entry))
        else:
            _code, out, err = result
            status = out.split("\n")[0]
            said = status.find(name) >= 0 and status.endswith(NOT_READ)
            self.assertTrue(said and err == "", "the file's line does not say not read")

    def test_linkutf16_with_2607_or_later_fails_on_its_link(self):
        self.boundary("linkutf16.pdf", L2, 2, True)

    def test_linkutf16_with_an_older_pdfinfo_is_not_read(self):
        self.boundary("linkutf16.pdf", L2, 2, False)

    def test_linkzero_with_2607_or_later_fails_on_its_link(self):
        self.boundary("linkzero.pdf", L1, 4, True)

    def test_linkzero_with_an_older_pdfinfo_is_not_read(self):
        self.boundary("linkzero.pdf", L1, 4, False)


class NothingIsPrintedCase(LinkCase):
    """Spec 10.8 over the 10.13 runs: no entry and no address reaches the output."""

    ADDRESS_PARTS = ("example.invalid", "mailto", "https", "%20")

    def check_clean(self, result, entries):
        _code, out, err = result
        captured = (out + err).lower()
        for entry, word in entries:
            self.assertFalse(contains_entry(captured, entry, word), "an entry was printed")
        for part in self.ADDRESS_PARTS:
            self.assertTrue(captured.find(part) < 0, "part of an address was printed")

    def test_the_search_finds_each_entry_in_its_list(self):
        for listing, entries in ((L1, L1_ENTRIES), (L2, L2_ENTRIES)):
            with open(listing, encoding="utf-8") as handle:
                text = handle.read().lower()
            for entry, word in entries:
                self.assertTrue(contains_entry(text, entry, word), "not found in its list")

    def test_no_run_on_a_link_fixture_prints_an_entry_or_an_address(self):
        names = sorted(n for n in os.listdir(FX) if "link" in n and n.endswith(".pdf"))
        self.assertTrue(len(names) == 20, "the link fixtures are not all there")
        for listing, entries in ((L1, L1_ENTRIES), (L2, L2_ENTRIES)):
            for name in names:
                with self.subTest(name=name):
                    self.check_clean(self.real(name, listing), entries)

    def test_stand_in_nothing_pdfinfo_writes_is_printed(self):
        said = "moonshot https://example.invalid/turnkey%20synergy"
        quoted = said.replace("%", "%%")
        for body in (info(said) + "; echo '%s' >&2" % said, "echo '%s' >&2; exit 3" % said,
                     "echo '%s'" % said, info(said), "printf '%s'" % quoted):
            with self.subTest(body=body):
                self.check_clean(self.stood(body), L1_ENTRIES)


if __name__ == "__main__":
    unittest.main()
