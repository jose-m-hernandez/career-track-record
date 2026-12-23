"""Tests for ``track-record page-budget`` (guide: docs/guides/page-budget.md).

The PDFs are built here, word by word at stated places, so a column or a right-aligned date
stands exactly where the case says. The command is run in this process through
``cli.main``. Cases that need the real pdftotext skip where it is not installed and fail
in CI. All data here is invented.
"""

import io
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from career_track_record import cli, page_budget as pb  # noqa: E402

GUIDE = os.path.join(ROOT, "docs", "guides", "page-budget.md")
NAME = "Ada Example"
BULLET = chr(0x2022)
LEFT, MARK_X, TEXT_X, DATE_X = 50, 62, 76, 500  # "2019 - 2023" at 500 ends near 559

# The help text is fixed (docs/specs/cli.md section 5): change it here and in cli.py together.
HELP = """\
usage: track-record page-budget --control TEXT [--control TEXT]...
    [--max-pages N] [--max-bullet-lines N] [--warn-bullet-lines N]
    [--mark CHAR]... FILE...

Counts a PDF's pages and the lines of each bullet, and compares them with the
limits you give. There is no default limit: give at least one of the three.
Line counts come from pdftotext's word positions and can differ from what the
eye sees. It never changes the file.

A file is DEAD when its layout cannot be judged, as with two columns, or when a
bullet may go on past a header, a wide space or a piece at the right edge. It
can still miss a few such shapes; docs/guides/page-budget.md lists them.

  --control TEXT         text that must appear in the file, such as your name;
                         letter case is ignored; repeatable; if none appears
                         the file is reported DEAD (it could not be checked),
                         never OK
  --max-pages N          more pages than N is a finding
  --max-bullet-lines N   a bullet of more than N lines is a finding
  --warn-bullet-lines N  list a bullet of N lines or more that is not a
                         finding; the exit code does not change
  --mark CHAR            a character that begins a bullet; repeatable; any
                         --mark replaces the defaults, which are the bullet,
                         white bullet and small square characters, - and *
  -h, --help             show this summary and exit

exit: 0 within the limits, 1 over a limit, 2 no verdict (a file is DEAD, or
      the command could not run); 2 is not a pass
"""


def pdf(pages):
    """A PDF with one page per item: a list of (x, y, text), 11 point Helvetica. An item
    of None for a page draws a filled box and no text, as a scan would give."""
    count = len(pages)
    kids = " ".join("%d 0 R" % (4 + 2 * i) for i in range(count))
    objects = [b"<< /Type /Catalog /Pages 2 0 R >>",
               ("<< /Type /Pages /Kids [%s] /Count %d >>" % (kids, count)).encode("ascii"),
               b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica "
               b"/Encoding /WinAnsiEncoding >>"]
    for index, items in enumerate(pages):
        if items is None:
            stream = "0 0 300 300 re f\n"
        else:
            stream = "".join("BT /F1 11 Tf %d %d Td (%s) Tj ET\n"
                             % (x, y, text.replace(BULLET, chr(0x95))) for x, y, text in items)
        stream = stream.encode("latin-1")
        objects.append(("<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
                        "/Resources << /Font << /F1 3 0 R >> >> /Contents %d 0 R >>"
                        % (5 + 2 * index)).encode("ascii"))
        objects.append(b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"endstream")
    out = b"%PDF-1.4\n"
    offsets = []
    for number, body in enumerate(objects, 1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % number + body + b"\nendobj\n"
    start = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
    out += b"".join(b"%010d 00000 n \n" % offset for offset in offsets)
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (
        len(objects) + 1, start)
    return out


def flow(*rows, top=750):
    """Place rows 13 points apart from ``top``. A row is (x, text), a list of those for
    pieces of one line, or None for a blank line."""
    items = []
    y = top
    for row in rows:
        for x, text in ([row] if isinstance(row, tuple) else row or []):
            items.append((x, y, text))
        y -= 13
    return items


def bullet(*lines, mark=BULLET):
    """A bullet with a hanging indent: the mark, then every line at the text's place."""
    return ([[(MARK_X, mark), (TEXT_X, lines[0])]] + [(TEXT_X, line) for line in lines[1:]])


HEAD = [(275, NAME), None, (LEFT, "EXPERIENCE"),  # the name stands centred
        [(LEFT, "Engineer, Example Corp"), (DATE_X, "2019 - 2023")]]


def run(args):
    old = (sys.stdout, sys.stderr)
    try:
        sys.stdout, sys.stderr = io.StringIO(), io.StringIO()
        code = cli.main(["page-budget"] + list(args), environ={})
        return code, sys.stdout.getvalue(), sys.stderr.getvalue()
    finally:
        sys.stdout, sys.stderr = old


class PdfCase(unittest.TestCase):
    def setUp(self):
        if shutil.which("pdftotext") is None:
            if os.getenv("GITHUB_ACTIONS") == "true":
                self.fail("pdftotext is not installed in CI; install poppler-utils")
            self.skipTest("pdftotext is not installed")
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def file(self, *pages, name="cv.pdf"):
        path = os.path.join(self.tmp, name)
        with open(path, "wb") as handle:
            handle.write(pdf(list(pages)))
        return path

    def check(self, path, *options):
        return run(["--control", NAME] + list(options) + [path])


class DoneWhen(PdfCase):
    def test_within_the_limits_exit_0_and_the_bullet_count_is_shown(self):
        path = self.file(flow(*HEAD, *bullet("Built a zebra tool for the team"),
                              *bullet("Cut the nightly run", "from six hours to one")))
        code, out, err = self.check(path, "--max-pages", "1", "--max-bullet-lines", "2")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(out, "OK    %s: 2 bullet(s) looked at, 0 finding(s) (control found)\n"
                              "  page budget: 1 page(s), within the maximum of 1\n"
                              "  page budget: page 1: 6 line(s) (last page)\n" % path)

    def test_a_bullet_at_the_limit_passes_and_one_a_line_over_is_the_only_finding(self):
        path = self.file(flow(*HEAD, *bullet("At the limit, first", "and second"),
                              *bullet("Over the limit by one", "second", "third")))
        code, out, _err = self.check(path, "--max-bullet-lines", "2")
        self.assertEqual(code, 1)
        self.assertEqual([line for line in out.split("\n") if "bullet \"" in line],
                         ['  page budget: page 1 bullet "Over the limit by one": 3 line(s), '
                          "over the maximum of 2 (finding)"])

    def test_a_bullet_across_a_page_break_is_one_bullet_with_its_full_length(self):
        first = flow(*HEAD, *bullet("Moved the zebra store", "and its old records"))
        second = flow((TEXT_X, "to the new service"), (TEXT_X, "with no lost rows"),
                      *bullet("Wrote the guide"))
        # A page number at the foot of page 1 stands between the two halves.
        path = self.file(first + [(300, 40, "1")], second)
        code, out, _err = self.check(path, "--max-bullet-lines", "3")
        self.assertEqual(code, 1)
        self.assertIn(": 2 bullet(s) looked at, 1 finding(s)", out)
        self.assertIn('  page budget: page 1 bullet "Moved the zebra store and": 4 line(s), '
                      "over the maximum of 3 (finding)\n", out)

    def test_an_extra_page_is_a_finding(self):
        path = self.file(flow(*HEAD, *bullet("Built a zebra tool")),
                         flow((LEFT, "One more line")))
        code, out, _err = self.check(path, "--max-pages", "1")
        self.assertEqual(code, 1)
        self.assertIn("  page budget: 2 page(s), over the maximum of 1 (finding)\n"
                      "  page budget: page 1: 4 line(s)\n"
                      "  page budget: page 2: 1 line(s) (last page)\n", out)

    def test_an_image_only_file_a_wrong_control_and_no_marks_are_each_dead(self):
        scan = self.file(None, name="scan.pdf")
        plain = self.file(flow(*HEAD, (LEFT, "Built a zebra tool")), name="plain.pdf")
        cases = ((["--control", NAME, "--max-pages", "1", scan], "no text"),
                 (["--control", "Grace Example", "--max-pages", "1", plain],
                  "control not found"),
                 (["--control", NAME, "--max-bullet-lines", "2", plain],
                  "no bullet mark found"),
                 (["--control", NAME, "--warn-bullet-lines", "2", plain],
                  "no bullet mark found"))
        for args, reason in cases:
            with self.subTest(reason=reason):
                code, out, err = run(args)
                self.assertEqual((code, err), (2, ""))
                self.assertTrue(out.startswith("DEAD  "), out)
                self.assertIn(reason, out)

    def test_no_bullet_mark_is_fine_when_only_pages_are_limited(self):
        path = self.file(flow(*HEAD, (LEFT, "Built a zebra tool")))
        code, out, _err = self.check(path, "--max-pages", "1")
        self.assertEqual(code, 0)
        self.assertIn(": 0 bullet(s) looked at", out)

    def test_no_bullet_mark_with_a_bullet_limit_is_dead_and_still_judges_the_page_limit(self):
        # The bullet limit is named as not checked; the file is DEAD (exit 2, never a pass),
        # and the page limit is judged beneath that reason.
        path = self.file(flow(*HEAD, (LEFT, "Built a zebra tool")))
        code, out, err = self.check(path, "--max-pages", "1", "--max-bullet-lines", "2")
        self.assertEqual((code, err), (2, ""))
        self.assertEqual(out.split("\n")[0],
                         "DEAD  %s: bullet limit not checked: no bullet mark found, so no "
                         "bullet was measured; name the mark your bullets use with --mark" % path)
        self.assertIn("  page budget: 1 page(s), within the maximum of 1\n", out)


class Layouts(PdfCase):
    # Known limit: a narrow left column that never stands level with or overlaps the main one passes.
    # Known limit: a right column whose every line ends at the right margin reads as dates.
    # Known limit: two justified columns with a very narrow space between them read as one,
    # when no bullet mark of the right-hand one falls in the middle of a line.
    def assert_refused(self, items):
        code, out, _err = self.check(self.file(items), "--max-pages", "2")
        self.assertEqual(code, 2, out)
        self.assertIn("cannot judge the layout", out)

    def test_two_columns_on_shared_baselines_do_not_pass(self):
        left = flow(*[(LEFT, "Ada Example wrote line %d" % i) for i in range(8)])
        right = flow(*[(330, "Sidebar item number %d" % i) for i in range(8)])
        self.assert_refused(left + right)

    def test_two_columns_half_a_line_apart_do_not_pass(self):
        left = flow(*[(LEFT, "Ada Example wrote line %d" % i) for i in range(8)])
        right = flow(*[(330, "Sidebar item number %d" % i) for i in range(8)], top=744)
        self.assert_refused(left + right)

    def test_a_column_that_never_shares_a_line_does_not_pass(self):
        left = flow(*[(LEFT, "Ada Example wrote line %d" % i) for i in range(4)])
        right = flow(*[(330, "Sidebar item number %d" % i) for i in range(4)], top=650)
        self.assert_refused(left + right)

    def test_a_narrow_left_sidebar_does_not_pass(self):
        side = flow(*[(LEFT, "Python")] * 6)
        main = flow(*[(130, "Ada Example built a zebra tool")] * 6, top=744)
        self.assert_refused(side + main)

    def test_right_aligned_dates_on_a_one_column_page_pass(self):
        jobs = [[(LEFT, "Engineer %d, Example Corp" % i), (DATE_X, "2019 - 2023")]
                for i in range(3)]
        path = self.file(flow((275, NAME), jobs[0],*bullet("Built a zebra tool"), jobs[1],
                              jobs[2], (DATE_X, "2017 - 2019"), (LEFT, "Example University")))
        code, out, _err = self.check(path, "--max-pages", "1", "--max-bullet-lines", "1")
        self.assertEqual(code, 0, out)
        self.assertIn("page 1: 7 line(s)", out)


class BulletEnds(PdfCase):
    """Where a bullet stops. Each case limits bullets to one line, so a line wrongly taken
    into the bullet is a finding."""

    # Known limit: a bullet of two widely spaced lines whose first is short is counted as one.
    # Known limit: a last line set at the right edge, with no bullet straight after it, reads
    # as a date and is left out of the bullet above.
    # Known limit: a same-size heading level with the mark under a full line is counted in.

    def lengths(self, *rows):
        path = self.file(flow(*HEAD, *rows))
        code, out, err = self.check(path, "--max-bullet-lines", "1")
        self.assertIn(code, (0, 1), out + err)
        return code

    def test_a_heading_a_blank_gap_and_a_dated_line_end_a_bullet(self):
        one = bullet("Built a zebra tool")
        for label, after in (("heading", [(LEFT, "SKILLS")]),
                             ("blank gap", [None, (TEXT_X, "A note set apart")]),
                             ("dated line", [[(TEXT_X, "Analyst"), (DATE_X, "2017 - 2019")]]),
                             ("date alone", [(DATE_X, "2017 - 2019")])):
            with self.subTest(label):
                self.assertEqual(self.lengths(*one, *after), 0)

    def test_a_flush_heading_after_a_short_bullet_is_not_part_of_it(self):
        self.assertEqual(self.lengths((LEFT, "- Built a zebra tool"), (LEFT, "SKILLS")), 0)

    def test_a_wrapped_line_with_no_hanging_indent_is_counted(self):
        full = ("- Rebuilt the invented zebra inventory service so the warehouse team could "
                "reconcile stock and orders")
        self.assertEqual(self.lengths((LEFT, full), (LEFT, "counts")), 1)


FULL = ("Rebuilt the invented zebra inventory service so the warehouse team could reconcile "
        "stock and orders")  # reaches past the date, the furthest of the head lines


class NoMiscountPasses(PdfCase):
    """Each shape once said OK with a bullet unseen or counted short. It is counted whole or
    reported DEAD."""

    def assert_dead(self, reason, *pages):
        code, out, err = self.check(self.file(*pages), "--max-bullet-lines", "9")
        self.assertEqual((code, err), (2, ""), out)
        self.assertIn(reason, out)

    def test_a_mark_in_the_middle_of_a_line_is_dead(self):
        for mark in (BULLET, "-"):
            with self.subTest(mark=ascii(mark)):
                rows = bullet("Built a zebra tool", mark=mark) + [
                    [(MARK_X, mark), (TEXT_X, "Fed the board a pack " + mark + " Ran the rota")]]
                self.assert_dead("a bullet mark stands in the middle of the line",
                                 flow(*HEAD, *rows))

    def test_a_dash_that_is_not_the_bullet_mark_or_is_inside_a_date_passes(self):
        dated = [(LEFT, "Analyst, Example Town"), (DATE_X, "2017 - 2019")]
        for mark, text in ((BULLET, "Cut the run - by half"), ("-", "Built a zebra tool")):
            with self.subTest(mark=ascii(mark)):
                path = self.file(flow(*HEAD, *bullet(text, mark=mark), dated))
                code, out, _err = self.check(path, "--max-bullet-lines", "1")
                self.assertEqual(code, 0, out)

    def test_a_running_header_or_footer_inside_a_bullet_is_dead(self):
        first = flow(*HEAD, *bullet("Moved the zebra store", "and its old records"))
        second = flow((TEXT_X, "to the new service"), (TEXT_X, "with no lost rows"))
        header = [(LEFT, 770, "Ada Example, Resume")]
        footer = [(LEFT, 40, "Ada Example, Resume")]
        for label, pages in (("header", (first, header + second)),
                             ("footer", (first + footer, second)),
                             ("one line left", (first, header + second[:1]))):
            with self.subTest(label):
                self.assert_dead("cannot tell where the bullet", *pages)

    def test_wide_line_spacing_inside_a_bullet_is_dead(self):
        short = [(MARK_X, 600, BULLET), (TEXT_X, 600, "Spaced one"), (TEXT_X, 574, "two"),
                 (TEXT_X, 548, "three")]
        full = [(MARK_X, 600, BULLET), (TEXT_X, 600, FULL), (TEXT_X, 574, "counts")]
        for label, rows in (("short lines", short), ("a full first line", full)):
            with self.subTest(label):
                self.assert_dead("cannot tell where the bullet", flow(*HEAD) + rows)

    def test_a_piece_set_at_the_right_edge_inside_a_bullet_is_dead(self):
        start = [(MARK_X, BULLET), (TEXT_X, "Led the zebra move")]
        rest = (TEXT_X, "and kept the old store")
        tail = (515, "the team.")  # ends at the right margin, as a date does
        other = bullet("Wrote the guide")
        for label, rows in (
                ("alone, with more below", [start, tail, rest]),
                ("alone, before the next bullet", [start, tail] + other),
                ("on a line, before the next bullet", [start, [rest, tail]] + other)):
            with self.subTest(label):
                self.assert_dead("cannot tell where the bullet", flow(*HEAD, *rows))

    def test_a_stray_link_past_the_text_does_not_shorten_a_bullet(self):
        path = self.file(flow((590, "link"), (275, NAME), None, (MARK_X - 12, "- " + FULL),
                              (LEFT, "counts")))
        code, out, _err = self.check(path, "--max-bullet-lines", "1")
        self.assertEqual(code, 1, out)
        self.assertIn(": 2 line(s), over the maximum of 1", out)

    def test_a_wrapped_line_of_bare_digits_is_not_taken_for_a_page_number(self):
        first = flow(*HEAD, *bullet("Moved the zebra store", "and its records in"))
        path = self.file(first, flow((TEXT_X, "2023")))
        code, out, _err = self.check(path, "--max-bullet-lines", "2")
        self.assertEqual(code, 1, out)
        self.assertIn(": 3 line(s), over the maximum of 2", out)

    def test_a_mark_that_is_not_one_character_once_normalised_is_refused(self):
        path = self.file(flow(*HEAD, *bullet("Built a zebra tool")))
        for mark in (chr(0x200B), chr(0x2026), chr(0x00A0)):
            with self.subTest(mark=ascii(mark)):
                code, out, err = self.check(path, "--max-pages", "1", "--mark", mark)
                self.assertEqual((code, out, err), (2, "", "cannot run: --mark needs one "
                                                           "character\n"))

    def test_a_word_with_no_height_is_dead_with_its_reason(self):
        word = '<word xMin="%d" yMin="%d" xMax="%d" yMax="%d">%s</word>'
        raw = '<page width="612" height="792">%s</page>' % "".join(
            word % box for box in ((50, 40, 90, 50, "Ada"), (62, 60, 66, 60, BULLET),
                                   (76, 60, 90, 60, "Flat"), (76, 73, 90, 83, "next")))
        with self.assertRaises(pb.Dead) as caught:
            pb.measure("Ada Flat next\f", raw, pb.DEFAULT_MARKS)
        self.assertIn("a word has no height", caught.exception.reason)


class Marks(PdfCase):
    def test_the_default_marks_and_that_mark_replaces_them(self):
        path = self.file(flow(*HEAD, *bullet("One"), (LEFT, "- Two"), (LEFT, "* Three"),
                              (LEFT, "> Four")))
        _code, out, _err = self.check(path, "--max-bullet-lines", "9")
        self.assertIn(": 3 bullet(s) looked at", out)
        _code, out, _err = self.check(path, "--max-bullet-lines", "9", "--mark", ">")
        self.assertIn(": 1 bullet(s) looked at", out)
        _code, out, _err = self.check(path, "--max-bullet-lines", "9", "--mark", "-",
                                      "--mark=*")
        self.assertIn(": 2 bullet(s) looked at", out)

    def test_a_glyph_mark_may_touch_its_word_and_an_ascii_mark_may_not(self):
        for text, bullets in ((chr(0x25E6) + "Built", 1), (chr(0x25AA) + " Built", 1),
                              ("-based on records", 0)):
            with self.subTest(text=ascii(text)):
                words = [pb.Word(50 + 40 * i, 10, 85 + 40 * i, 20, w)
                         for i, w in enumerate(text.split())]
                page = pb.Page(612, pb.lines_of(words, pb.DEFAULT_MARKS))
                frame = pb.Frame(50, 560, 560)
                self.assertEqual(len(pb.bullets_of([page], pb.DEFAULT_MARKS, frame)), bullets)


class Warning(PdfCase):
    def test_warn_lists_at_or_above_and_leaves_the_exit_code(self):
        path = self.file(flow(*HEAD, *bullet("One line"), *bullet("Two lines", "here"),
                              *bullet("Three lines", "are", "here")))
        code, out, _err = self.check(path, "--warn-bullet-lines", "2",
                                     "--max-bullet-lines", "3")
        self.assertEqual(code, 0)
        self.assertEqual(out.count("(warning, not a finding)"), 2)
        self.assertNotIn('"One line"', out)
        code, out, _err = self.check(path, "--warn-bullet-lines", "3",
                                     "--max-bullet-lines", "2")
        self.assertEqual(code, 1)
        self.assertEqual(out.count("(warning, not a finding)"), 0)


class LeftAtTheFoot(PdfCase):
    """The warning for a label or heading that ends a page while its list starts on the next."""

    @staticmethod
    def said(words):
        return ('  page budget: page 1 ends with "%s" and the list after it starts on page 2 '
                "(warning, not a finding)\n" % words)

    def two_pages(self, first, second):
        code, out, err = self.check(self.file(first, second), "--max-pages", "2")
        self.assertEqual((code, err), (0, ""), out)
        self.assertIn("  page budget: 2 page(s), within the maximum of 2\n", out)
        return out

    def test_a_label_after_bullets_or_a_heading_at_a_page_foot_is_warned_about(self):
        one, two = bullet("Sorted the seed trays"), bullet("Fixed the potting bench")
        label = (LEFT, "Tool Repair and upkeep of the benches")
        for name, first, second, words in (
                ("label", flow(*HEAD, *one, label), flow(*two),
                 "Tool Repair and upkeep of"),
                ("heading", flow(*HEAD, *one, None, (LEFT, "SKILLS")), flow(*two), "SKILLS"),
                ("page numbers between", flow(*HEAD, *one, label) + [(300, 40, "1")],
                 [(300, 770, "2")] + flow(*two), "Tool Repair and upkeep of")):
            with self.subTest(name):
                self.assertIn("  page budget: page 2: %d line(s) (last page)\n%s"
                              % (len({y for _x, y, _text in second}), self.said(words)),
                              self.two_pages(first, second))

    def test_no_warning_when_nothing_is_left_behind(self):
        one, two = bullet("Sorted the seed trays"), bullet("Fixed the potting bench")
        label = (LEFT, "Tool Repair")
        for name, first, second in (
                ("ends in a bullet", flow(*HEAD, *one), flow(*two)),
                ("ends in a wrapped line",
                 flow(*HEAD, *bullet("Moved the seed store", "and its records")), flow(*two)),
                ("label with its bullets", flow(*HEAD, *one), flow(label, *two)),
                ("a paragraph comes next", flow(*HEAD, *one, label),
                 flow((LEFT, "Kept the shed in order"), None, *two))):
            with self.subTest(name):
                self.assertNotIn("starts on page", self.two_pages(first, second))
        code, out, _err = self.check(self.file(flow(*HEAD, *one, label)), "--max-pages", "1")
        self.assertEqual(code, 0, out)
        self.assertNotIn("starts on page", out)


class CannotRun(unittest.TestCase):
    def test_each_bad_command_line_says_why_and_exits_2(self):
        cases = (
            (["--control", NAME, "cv.pdf"],
             "no limit given; give --max-pages, --max-bullet-lines or --warn-bullet-lines"),
            (["--max-pages", "1", "cv.pdf"], "no --control given"),
            (["--control", NAME, "--max-pages", "1"], "no input file"),
            (["--control", NAME, "--max-pages", "0", "cv.pdf"],
             "--max-pages needs a whole number of 1 or more"),
            (["--control", NAME, "--max-bullet-lines", "two", "cv.pdf"],
             "--max-bullet-lines needs a whole number of 1 or more"),
            (["--control", NAME, "--max-pages", "1", "--max-pages", "2", "cv.pdf"],
             "--max-pages given twice"),
            (["--control", NAME, "--max-pages", "1", "--mark", "ab", "cv.pdf"],
             "--mark needs one character"),
            (["--control", NAME, "cv.pdf", "--max-pages"], "--max-pages needs a value"),
        )
        for args, reason in cases:
            with self.subTest(reason=reason):
                self.assertEqual(run(args), (2, "", "cannot run: %s\n" % reason))

    def test_a_file_that_is_not_a_pdf_is_dead(self):
        code, out, _err = run(["--control", NAME, "--max-pages", "1", "cv.txt"])
        self.assertEqual((code, out), (2, "DEAD  cv.txt: not a PDF; give the PDF file\n"))

    def test_help_is_exactly_the_fixed_text(self):
        for flag in ("-h", "--help"):
            with self.subTest(flag=flag):
                self.assertEqual(run([flag]), (0, HELP, ""))

    def test_help_names_every_option_and_the_limit_of_the_count(self):
        code, out, err = run(["-h"])
        self.assertEqual((code, err), (0, ""))
        for word in ("--control", "--max-pages", "--max-bullet-lines", "--warn-bullet-lines",
                     "--mark", "pdftotext", "can differ from what the\neye sees"):
            with self.subTest(word=word):
                self.assertIn(word, out)


class Guide(unittest.TestCase):
    def test_the_guide_says_where_line_counts_come_from_and_that_the_eye_can_differ(self):
        with open(GUIDE, encoding="utf-8") as handle:
            text = handle.read()
        self.assertIn("Line counts come from `pdftotext` and can differ from what the eye "
                      "sees.", text)


if __name__ == "__main__":
    unittest.main()
