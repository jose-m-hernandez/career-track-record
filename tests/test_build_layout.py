"""The three-part job line, mark, bold, font, title hash and order check of build. Invented data."""

from contextlib import redirect_stderr, redirect_stdout
from dataclasses import replace
import hashlib
import io
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
import zlib

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from career_track_record import (application, build, chrome_print, claims, cli,  # noqa: E402
                                 pdf_text, tables)
from tests import test_placement  # noqa: E402

HEAD = "# Mira Tern\nContact: mira.tern@example.invalid\n\n## Experience\n"
JOB = "### Larkfen Tool Library | 2022-04 – Present | Volunteer Coordinator"
SOURCE = HEAD + JOB + "\n- Wrote a handover checklist.\n"
TWO_PART = HEAD + "### Coordinator, Larkfen Tool Library | 2022-04 – Present\n- Wrote a checklist.\n"
SPANS = ('<span class="employer">Larkfen Tool Library</span> '
         '<span class="date">2022-04 – Present</span> '
         '<span class="role-title">Volunteer Coordinator</span>')
MARK = '<span class="mark">' + chr(0x2022) + "</span> "
FLEX = (".role { display: flex; flex-wrap: wrap; justify-content: space-between; "
        "column-gap: 12pt; }\n.date { margin-left: auto; }\n.role-title { flex-basis: 100%; }\n")
SYSTEM_FONTS = ("/System/Library/Fonts/Supplemental/Courier New.ttf",
                "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf")


def browser_environ(folder):
    """A child environment built from nothing: the search path and an empty configuration."""
    return {"PATH": os.pathsep.join(os.get_exec_path()), "CTR_CONFIG_DIR": str(folder)}


def real_programs():
    """Whether Chrome and pdftotext are both here."""
    try:
        chrome_print._executable(browser_environ("."))
    except chrome_print.PrintError:
        return False
    return shutil.which("pdftotext") is not None


class Case(unittest.TestCase):
    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.folder = Path(holder.name).resolve()
        self.out = self.folder / "page.pdf"
        self.source = self.write("page.md", SOURCE)
        self.css = self.write("page.css", ".date { color: navy; }\n")
        self.markup = None

    def write(self, name, data):
        path = self.folder / name
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(data if isinstance(data, bytes) else data.encode("utf-8"))
        return path

    def printer(self, html, pdf, _environ):
        """A stand-in browser: keeps the page and writes the built-in PDF of the source."""
        self.markup = html.read_text(encoding="utf-8")
        lines = build.parse_source(self.source.read_text(encoding="utf-8"))
        pdf.write_bytes(build.render_pdf(
            [replace(line, text=line.text.replace(" | ", " ")) for line in lines]))

    def build(self, **options):
        options.setdefault("renderer", "chrome")
        options.setdefault("stylesheet", self.css)
        with mock.patch.object(chrome_print, "print_pdf", side_effect=self.printer):
            return build.run(source=self.source, out=self.out, max_pages=None, force=True,
                             environ={"CTR_CONFIG_DIR": str(self.folder)}, **options)

    def refused(self, message, **options):
        result = self.build(**options)
        code = result.exit_code
        self.assertEqual(code, 2, "a refusal does not exit 2")
        self.assertTrue(result.error == "cannot run: " + message, "not the expected refusal")
        self.assertFalse(self.out.exists(), "a refusal wrote a PDF")
        self.assertFalse(self.out.with_suffix(".html").exists(), "a refusal wrote HTML")
        self.assertTrue(self.markup is None, "a refusal started the browser")


class JobLineTest(Case):
    def test_three_part_job_line_spans_in_order(self):
        html = build.render_html(build.parse_source(SOURCE), "")
        self.assertTrue('<h3 class="role">' + SPANS + "</h3>" in html, "not three spans in order")
        self.assertTrue(".role-title { display: block; }" in html, "no line for the title")
        self.assertFalse("|" in html.split("<body>")[1], "a bar is printed")

    def test_three_part_line_without_stylesheet_is_as_written(self):
        lines = build.parse_source(SOURCE)
        html = build.render_html(lines)
        self.assertTrue("<h3>" + JOB[4:] + "</h3>" in html, "the line is not as written")
        self.assertFalse("role-title" in html, "a part is marked without a stylesheet")
        with redirect_stdout(io.StringIO()):
            code = cli.main(["build", str(self.source), "--out", str(self.out)],
                            environ={"CTR_CONFIG_DIR": str(self.folder)})
        self.assertEqual(code, 0, "the built-in build did not pass")
        # render_pdf is also what finish writes with.
        self.assertTrue(self.out.read_bytes() == build.render_pdf(lines), "not the same PDF")

    def test_two_part_job_line_html_unchanged(self):
        source = SOURCE + "### Usher, Ibb Arts | 2020 – 2022\n"
        styled = build.render_html(build.parse_source(source), "")
        self.assertTrue('<h3 class="role">Usher, <span class="date">Ibb Arts | 2020 – 2022'
                        "</span></h3>" in styled, "a two-part line changed")
        alone = build.parse_source(HEAD + "### Usher, Ibb Arts | 2020 – 2022\n")
        self.assertFalse(".role-title" in build.render_html(alone, ""), "the style changed")

    def test_bad_three_part_line_refused(self):
        build.parse_source(SOURCE)  # the good line is taken
        for line in ("### | 2020 | Usher", "### Ibb Arts | 2020-13 | Usher",
                     "### Ibb Arts | Spring | Usher", "### Ibb Arts | 2020 | ",
                     "### Ibb Arts | 2020 |", "### Ibb Arts |  | Usher",
                     "### Ibb Arts | 2020 | Usher | Lead", "### Ibb Arts | Usher | 2020"):
            with self.subTest(line=line):
                with self.assertRaises(build.BuildError) as caught:
                    build.parse_source(HEAD + line + "\n")
                self.assertTrue(str(caught.exception).startswith("line 5: "), "not line 5")

    def test_mark_span_keeps_text(self):
        html = build.render_html(build.parse_source(SOURCE), "")
        self.assertTrue('<li class="bullet">' + MARK + "Wrote a handover checklist.</li>" in html,
                        "the mark is not alone in its span")


class PlacementTest(test_placement.PlacementCase):
    def test_claims_and_placement_read_three_part_line(self):
        job = "Pellmoor Kettle Company | 2021 - 2025 | Stock Clerk"
        other = "Quillmark Foods | 2025 - 2026 | Inventory Analyst"
        page = test_placement.resume("## Experience", "### " + job,
                                     "- " + test_placement.C1, "### " + other,
                                     "- " + test_placement.C2)
        lines = build.parse_source("# Mira Tern\nContact: mira@example.invalid\n\n" + page)
        role = next(line for line in lines if line.kind == "role")
        entries = [(1, "approved", claims.prepare(job))]
        checks = dict((number, (found, used)) for number, found, used
                      in application.line_checks(entries, lines, "resume"))
        self.assertTrue(checks[role.number] == ([], {1}), "the approval missed the line")
        unapproved = [(1, "approved", claims.prepare("Stock Clerk"))]
        checks = dict((number, found) for number, found, _used
                      in application.line_checks(unapproved, lines, "resume"))
        self.assertTrue(checks[role.number], "a part approved the whole line")
        self.write("resume.md", page)
        out = io.StringIO()
        with redirect_stdout(out):
            code = cli.main(["claims", "--placement",
                             os.path.join(self.folder, "placement.txt"),
                             os.path.join(self.folder, "resume.md")], environ={})
        self.assertEqual(code, 0, "placement did not pass")
        self.assertTrue("under a job 2, misplaced 0" in out.getvalue(), "a job was missed")


class BoldTest(Case):
    def test_bold_terms_whole_word_longest_first(self):
        source = HEAD + ("### Python Lead, Python Club | 2022\n"
                         "- Taught Python and Python tools, not Pythons or python or CPython.\n\n"
                         "Ran Python tools.\n")
        terms = [(1, "Python"), (2, "Python tools"), (3, "tools.")]
        found = set()
        html = build.render_html(build.parse_source(source), "", bold=terms, found=found)
        self.assertTrue(MARK + "Taught <b>Python</b> and <b>Python tools</b>, not Pythons or "
                        "python or CPython.</li>" in html, "a bullet is bolded wrongly")
        self.assertTrue(">Ran <b>Python tools</b>.</p>" in html, "a paragraph is bolded wrongly")
        # "tools." only overlaps bold text, and nothing is bolded in the job line.
        self.assertTrue(found == {1, 2}, "the wrong terms were found")
        self.assertTrue(html.count("<b>") == 3, "bold outside bullets and paragraphs")

    def test_bold_before_escaping(self):
        source = HEAD + "- Ran R&D <5 days.\n"
        lines = build.parse_source(source)
        found = set()
        html = build.render_html(lines, "", bold=[(1, "amp"), (2, "lt"), (3, "R&D")],
                                 found=found)
        plain = build.render_html(lines, "")
        self.assertTrue(html == plain.replace("R&amp;D", "<b>R&amp;D</b>"),
                        "not bolded before escaping")
        self.assertTrue(found == {3}, "a term matched inside an escape, or R&D did not match")

    def test_bold_list_refusals_and_misses(self):
        listed = self.write("terms.TXT", b"\xef\xbb\xbf# private-note\r\n\r\n  checklist  \r\n"
                            b"Rust\r\nchecklist\r\n")
        result = self.build(bold=listed)
        code = result.exit_code
        self.assertEqual(code, 0, "a miss changed the exit status")
        self.assertTrue("<b>checklist</b>" in self.markup, "the term is not bold")
        self.assertTrue("bold: 1 of 2 terms found\nbold: line 4 of the list matched nothing\n"
                        "parse:\n" in result.text, "not the bold report")
        self.assertFalse("Rust" in result.text, "a term was printed")
        self.out.unlink()
        self.markup = None
        os.mkfifo(self.folder / "pipe.txt")
        (self.folder / "dir.txt").mkdir()
        (self.folder / "link.txt").symlink_to(self.write("notes.md", "private-note"))
        cases = (
            (self.write("terms.csv", "private-note"), "bold list needs a .txt file name"),
            (self.folder / "link.txt", "bold list needs a .txt file name"),
            (self.write("my-token.txt", "private-note"),
             "bold list name looks like a credential"),
            (self.folder / "pipe.txt", "bold list is not a regular file"),
            (self.folder / "dir.txt", "bold list is not a regular file"),
            (self.write("big.txt", b"a" * 65537), "bold list exceeds 64 KiB"),
            (self.write("latin.txt", b"\xff"), "bold list is not UTF-8"),
            (self.write("none.txt", "# private-note\n\n"), "bold list holds no terms"),
            (self.folder / "gone.txt", "cannot read bold list (No such file or directory)"),
        )
        for path, message in cases:
            with self.subTest(message=message, path=path.name):
                self.refused(message, bold=path)
        self.refused("--bold needs --stylesheet", bold=listed, stylesheet=None)


class FontTest(Case):
    TTF = b"\x00\x01\x00\x00invented"

    def test_font_outside_folder_refused(self):
        self.css = self.write("styles/page.css", "body { font-family: ctr-font; }\n")
        (self.folder / "styles/deep").mkdir()
        inside = self.write("styles/deep/body.ttf", self.TTF)
        outside = self.write("body.ttf", self.TTF)
        (self.folder / "styles/out.ttf").symlink_to(outside)
        message = "font is outside the stylesheet's folder"
        for path in (outside, self.folder / "styles/../body.ttf", self.folder / "styles/out.ttf"):
            with self.subTest(path=str(path)):
                self.refused(message, font=path)
                self.refused(message, font=inside, font_bold=path)
        # A linked stylesheet: the folder is its target's, not the link's. The two folders are
        # side by side, so neither holds the other.
        (self.folder / "links").mkdir()
        link = self.folder / "links/linked.css"
        link.symlink_to(self.css)
        beside = self.write("links/body.ttf", self.TTF)
        self.refused(message, font=beside, stylesheet=link)
        result = self.build(font=inside, stylesheet=link)
        code = result.exit_code
        self.assertEqual(code, 0, "a font beside the stylesheet's target was refused")

    def test_font_name_type_size_magic_refused(self):
        os.mkfifo(self.folder / "pipe.ttf")
        (self.folder / "link.ttf").symlink_to(self.write("body.bin", self.TTF))
        kind = "font file is not the kind its name says"
        needs = "font needs a .ttf, .otf, .woff or .woff2 file name"
        cases = (
            (self.write("a.ttc", b"ttcf"), needs),
            (self.folder / "link.ttf", needs),
            (self.write("secret.ttf", self.TTF), "font name looks like a credential"),
            (self.folder / "pipe.ttf", "font is not a regular file"),
            (self.write("big.ttf", self.TTF + b"x" * (5 * 1024 * 1024)), "font exceeds 5 MiB"),
            (self.write("text.ttf", "private-note"), kind),
            (self.write("collection.ttf", b"ttcf1234"), kind),
            (self.write("woff.woff2", b"wOFF1234"), kind),
            (self.folder / "gone.ttf", "cannot read font (No such file or directory)"),
        )
        (self.folder / "as.otf").symlink_to(self.write("real.ttf", self.TTF))
        for path, message in cases + ((self.folder / "as.otf", kind),):
            with self.subTest(path=path.name):
                self.refused(message, font=path)
        for name, magic in (("a.ttf", b"true"), ("a.otf", b"OTTO"), ("a.woff", b"wOFF"),
                            ("a.woff2", b"wOF2")):
            with self.subTest(name=name):
                result = self.build(font=self.write(name, magic + b"1234"))
                code = result.exit_code
                self.assertEqual(code, 0, "a font of its named kind was refused")
        self.out.unlink()
        self.out.with_suffix(".html").unlink(missing_ok=True)
        self.markup = None
        self.refused("--font needs --stylesheet", font=self.folder / "a.ttf", stylesheet=None)
        self.refused("--font-bold needs --font", font_bold=self.folder / "a.ttf")

    def test_csp_font_src_only_with_font(self):
        self.source.write_text(TWO_PART, encoding="utf-8")
        plain = "content=\"default-src 'none'; style-src 'unsafe-inline'\">"
        self.build()
        self.assertTrue(plain in self.markup, "the policy changed without --font")
        self.assertFalse("@font-face" in self.markup, "a face without --font")
        body = self.write("body.ttf", self.TTF)
        self.build(font=body, font_bold=body)
        self.assertTrue(plain[:-2] + "; font-src data:\">" in self.markup, "not data: only")
        for weight in (400, 700):
            self.assertTrue("@font-face { font-family: ctr-font; font-weight: %d; src: url(data:"
                            "font/ttf;base64," % weight in self.markup, "a weight is missing")
        self.assertFalse(str(body) in self.markup, "the page holds the path")

    def test_font_one_read(self):
        body = self.write("body.ttf", self.TTF)
        other = self.write("other.bin", b"\x00\x01\x00\x00swapped")
        real_open, real_fdopen = os.open, os.fdopen
        opens, reads = [], []

        def opening(path, *args, **kwargs):
            fd = real_open(path, *args, **kwargs)
            if str(path) == str(body):
                opens.append(path)
                os.replace(other, body)  # the name now leads elsewhere
            return fd

        class Counting:
            def __init__(self, stream):
                self.stream = stream

            def __enter__(self):
                return self

            def __exit__(self, *_args):
                self.stream.close()

            def read(self, size=-1):
                reads.append(size)
                return self.stream.read(size)

        with mock.patch.object(os, "open", opening), mock.patch.object(
                os, "fdopen", lambda *a, **k: Counting(real_fdopen(*a, **k))):
            mime, data = build._read_font(body, str(self.folder))
        self.assertTrue((mime, data) == ("font/ttf", self.TTF), "not the bytes that were opened")
        self.assertTrue(len(opens) == 1, "the font was opened more than once")
        self.assertTrue(reads == [5 * 1024 * 1024 + 1], "the read is not the cap plus one")
        os.mkfifo(self.folder / "pipe.ttf")
        self.refused("font is not a regular file", font=self.folder / "pipe.ttf")

    def test_font_unresolved_link_refused(self):
        self.write("body.ttf", self.TTF)
        (self.folder / "loop").symlink_to("loop")
        result = self.build(font=self.folder / "loop" / ".." / "body.ttf")
        code = result.exit_code
        self.assertEqual(code, 2, "a link loop was followed")
        self.assertTrue(result.error.startswith("cannot run: cannot read font ("), "not a read error")
        self.assertFalse(self.out.exists(), "a PDF was written")


class TitleHashTest(Case):
    def test_title_hash_matches_source_bytes(self):
        stored = b"\xef\xbb\xbf" + SOURCE.replace("\n", "\r\n").encode("utf-8")
        self.source.write_bytes(stored)
        expected = "Mira Tern (%s)" % hashlib.sha256(stored).hexdigest()[:8]

        def printer(html, pdf, _environ):
            self.markup = html.read_text(encoding="utf-8")
            pdf.write_bytes(build.render_pdf(build.parse_source(SOURCE)))

        self.printer = printer
        result = self.build(title_hash=True, stylesheet=None)
        self.assertTrue("title: %s\nparse:\n" % expected in result.text, "no title line")
        self.assertTrue("<title>%s</title>" % expected in self.markup, "not the hash of the bytes")
        result = self.build(stylesheet=None)
        self.assertTrue("<title>Mira Tern</title>" in self.markup, "the title changed")
        self.assertFalse("title:" in result.text, "a title line without the option")
        result = self.build(title_hash=True, stylesheet=None, renderer="builtin")
        self.assertTrue("title: " + expected in result.text, "no title line, built-in")
        self.assertTrue(self.out.read_bytes() == build.render_pdf(build.parse_source(SOURCE),
                                                                  title=expected),
                        "the built-in title differs")


class OrderTest(Case):
    def check(self, source, text, layout=None):
        def fake(_path, *_args, **kwargs):
            return layout if kwargs.get("layout") and layout is not None else text

        with mock.patch.object(pdf_text, "pdf_text", fake):
            return build._check_order(self.out, build.parse_source(source))

    def test_order_check_reports_moved_date(self):
        top = "Mira Tern mira.tern@example.invalid Experience "
        bottom = " " + chr(0x2022) + " Wrote a handover checklist."
        good = "Larkfen Tool Library 2022-04 – Present Volunteer Coordinator"
        moved = "Larkfen Tool Library Volunteer Coordinator 2022-04 – Present"
        cases = (
            ((top + good + bottom).upper(), 0, "OK, 16 words in page order"),
            (top + moved + bottom, 1, "FAIL, word 8: expected '2022-04', the PDF has 'Volunteer'"),
            (top + good, 1, "FAIL, word 13: expected 'Wrote', the PDF has nothing"),
            (top + good + bottom + " extra", 1,
             "FAIL, word 17: expected nothing, the PDF has 'extra'"),
        )
        for text, code, report in cases:
            with self.subTest(report=report):
                self.assertTrue(self.check(SOURCE, text) == (code, "order: %s\n" % report),
                                "not the expected report")
        long = SOURCE.replace("checklist.", "a" * 60)
        expected = "order: FAIL, word 16: expected '%s', the PDF has '%s'\n" % ("a" * 40, "b" * 40)
        self.assertTrue(self.check(long, top + good + " Wrote a handover " + "b" * 60)
                        == (1, expected), "a long word is not cut")

    def test_order_check_expects_the_dot_between_contacts(self):
        dot = chr(0xb7)
        mail, phone = "mira.tern@example.invalid", "555-555-0100"
        source = HEAD.replace(mail, mail + "\nContact: " + phone) + "- Wrote a checklist.\n"
        top, end = "Mira Tern ", " Experience Wrote a checklist."
        typed = source.replace(mail, mail + " " + dot)
        last = source.replace(phone, phone + " " + dot)
        row = "%s %s %s" % (mail, dot, phone)
        cases = (
            (source, row, "OK, 9 words in page order"),
            # A dot the person typed is the only one on the page, and it is still looked for.
            (typed, row, "OK, 9 words in page order"),
            (typed, mail + " " + phone,
             "FAIL, word 4: expected '%s', the PDF has '%s'" % (dot, phone)),
            (last, row + " " + dot, "OK, 10 words in page order"),
            (last, row, "FAIL, word 6: expected '%s', the PDF has 'Experience'" % dot),
        )
        for page, contacts, report in cases:
            with self.subTest(page=page, contacts=contacts):
                said = self.check(page, top + contacts + end)[1]
                self.assertTrue(said == "order: %s\n" % report, "not the expected report")

    def reports(self, contacts, cases):
        """Each case is (the contact row the PDF holds, the report expected for it)."""
        head = "# Mira Tern\n" + "".join("Contact: %s\n" % item for item in contacts)
        source = head + "\n## Experience\n- Wrote a checklist.\n"
        for row, report in cases:
            with self.subTest(contacts=contacts, row=row):
                said = self.check(source, "Mira Tern " + row + " Experience Wrote a checklist.")
                expected = (0 if report.startswith("OK") else 1, "order: %s\n" % report)
                self.assertTrue(said == expected, "not the expected report")

    def test_order_check_passes_with_the_dot_shown_or_hidden(self):
        dot = chr(0xb7)
        mail, phone, web = "mira@example.invalid", "555-555-0100", "www.example.invalid/m"
        self.reports((mail, phone, web), (
            ("%s %s %s %s %s" % (mail, dot, phone, dot, web), "OK, 11 words in page order"),
            ("%s %s %s" % (mail, phone, web), "OK, 9 words in page order"),
            ("%s %s %s %s" % (mail, dot, phone, web), "OK, 10 words in page order"),
        ))

    def test_order_check_still_fails_a_missing_or_moved_contact(self):
        dot = chr(0xb7)
        mail, phone, web = "mira@example.invalid", "555-555-0100", "www.example.invalid/m"
        fail = "FAIL, word %d: expected '%s', the PDF has '%s'"
        self.reports((mail, phone, web), (
            # A contact missing, the dot shown and then hidden.
            ("%s %s %s" % (phone, dot, web), fail % (3, mail, phone)),
            ("%s %s" % (phone, web), fail % (3, mail, phone)),
            ("%s %s %s" % (mail, dot, web), fail % (5, phone, web)),
            ("%s %s" % (mail, web), fail % (4, phone, web)),
            ("%s %s %s %s" % (mail, dot, phone, dot), fail % (7, web, "Experience")),
            ("%s %s" % (mail, phone), fail % (5, web, "Experience")),
            # Two contacts in each other's places, both ways.
            ("%s %s %s %s %s" % (phone, dot, mail, dot, web), fail % (3, mail, phone)),
            ("%s %s %s" % (phone, mail, web), fail % (3, mail, phone)),
            ("%s %s %s %s %s" % (mail, dot, web, dot, phone), fail % (5, phone, web)),
            ("%s %s %s" % (mail, web, phone), fail % (4, phone, web)),
        ))

    # Known limit: when a contact line starts with a typed `·`, a stylesheet aimed at it can clip the
    # typed one away while CTR's dot shows, and the order check passes, because the two are the same
    # character.
    def test_order_check_still_looks_for_a_typed_dot(self):
        dot = chr(0xb7)
        mail, phone, web = "mira@example.invalid", "555-555-0100", "www.example.invalid/m"
        fail = "FAIL, word %d: expected '%s', the PDF has '%s'"
        self.reports((mail + " " + dot, phone, web), (
            ("%s %s %s %s" % (mail, dot, phone, web), "OK, 10 words in page order"),
            ("%s %s %s" % (mail, phone, web), fail % (4, dot, phone)),
        ))
        # A typed dot that opens the next contact line is not taken for the one before it.
        self.reports((mail, dot + " " + web), (
            ("%s %s %s %s" % (mail, dot, dot, web), "OK, 10 words in page order"),
            ("%s %s %s" % (mail, dot, web), "OK, 9 words in page order"),
            ("%s %s" % (mail, web), fail % (4, dot, web)),
        ))

    def test_each_dot_is_its_own_element(self):
        dot = chr(0xb7)
        source = SOURCE.replace("\n\n", "\nContact: 555-555-0100 %s\nContact: Portland, OR\n\n"
                                % dot, 1)
        expected = ('<p class="contacts">\n'
                    '<span class="contact">mira.tern@example.invalid'
                    '<span class="contact-dot"> %s</span></span>\n'
                    '<span class="contact">555-555-0100 %s</span>\n'
                    '<span class="contact">Portland, OR</span>\n</p>\n</header>' % (dot, dot))
        for css in (None, ""):
            with self.subTest(stylesheet=css):
                html = build.render_html(build.parse_source(source), css)
                self.assertTrue(expected in html, "not the expected contact markup")
        alone = build.render_html(build.parse_source(SOURCE))
        self.assertFalse("contact-dot" in alone, "one contact has a dot element")

    def test_order_check_accepts_a_wrapped_hyphen(self):
        source = HEAD + "- Ran a self-service desk.\n"
        top = "Mira Tern mira.tern@example.invalid Experience Ran a "
        split = top + "self-\nservice desk."
        short = top + "self-\nservce desk."
        # pdftotext may join the word and drop the hyphen; the layout text shows the split.
        cases = ((split, split, 0), (top + "selfservice desk.", split, 0),
                 (top + "selfservice desk.", top + "selfservice", 1), (short, short, 1),
                 (top + "selfservce desk.", short, 1))
        for text, layout, expected in cases:
            with self.subTest(text=text, layout=layout):
                code = self.check(source, text, layout)[0]
                self.assertTrue(code == expected, "a wrapped word is judged wrongly")

    def test_order_check_binds_a_wrapped_hyphen_to_its_place(self):
        source = HEAD + "- Ran a self-service desk and a self-service bar.\n"
        top = "Mira Tern mira.tern@example.invalid Experience Ran a "
        joined = top + "selfservice desk and a selfservice bar."
        wrapped, whole = "self-\nservice", "selfservice"
        line = top + "%s desk and a %s bar."
        fail = "order: FAIL, word %d: expected 'self-service', the PDF has 'selfservice'\n"
        cases = (
            (line % (wrapped, wrapped), (0, "order: OK, 12 words in page order\n")),
            (line % (wrapped, whole), (1, fail % 11)),
            (line % (whole, wrapped), (1, fail % 7)),
        )
        for layout, expected in cases:
            with self.subTest(layout=layout):
                self.assertTrue(self.check(source, joined, layout) == expected,
                                "a split elsewhere was accepted here, or here was refused")

    def test_order_check_word_split_on_many_lines_returns(self):
        # A child process with a time limit: a list that doubles at each break never ends.
        script = ("from career_track_record import build\n"
                  "words = build._pdf_words('ab-\\n' * 40 + 'ab')\n"
                  "print(build._taken('ab-' * 40 + 'ab', words, 0, None))\n")
        env = {"PATH": os.pathsep.join(os.get_exec_path()), "PYTHONDONTWRITEBYTECODE": "1",
               "PYTHONPATH": os.path.dirname(os.path.dirname(build.__file__))}
        done = subprocess.run([sys.executable, "-B", "-c", script], env=env, timeout=10,
                              capture_output=True, text=True)
        self.assertTrue(done.stdout == "41\n", "the split word did not match")

    def test_stylesheet_run_without_pdftotext(self):
        self.source.write_text(TWO_PART, encoding="utf-8")
        with mock.patch.object(subprocess, "run", side_effect=FileNotFoundError), \
                mock.patch.object(pdf_text, "_own_text", return_value=None):
            result = self.build()
            code = result.exit_code
            self.assertEqual(code, 2, "unread text passed")
            self.assertTrue("order: cannot run: pdftotext not found\nclaims:" in result.text,
                            "no order line")
            self.assertTrue(self.out.is_file(), "the PDF was dropped")
            plain = self.build(stylesheet=None)
            code = plain.exit_code
        self.assertEqual(code, 2, "the run without --stylesheet has a new exit status")
        self.assertFalse("order:" in plain.text, "an order line without --stylesheet")
        with mock.patch.object(chrome_print, "print_pdf",
                               side_effect=chrome_print.PrintError("no browser")):
            result = build.run(source=self.source, out=self.out, max_pages=None, force=True,
                               environ={"CTR_CONFIG_DIR": str(self.folder)}, renderer="chrome",
                               stylesheet=self.css)
        self.assertTrue("order: skipped (no PDF written)\n" in result.text, "not skipped")


def png():
    """An 8 by 8 red square."""
    def chunk(name, data):
        return (struct.pack(">I", len(data)) + name + data
                + struct.pack(">I", zlib.crc32(name + data)))

    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 8, 8, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress((b"\x00" + b"\xff\x00\x00" * 8) * 8))
            + chunk(b"IEND", b""))


@unittest.skipUnless(real_programs(), "Chrome and pdftotext are needed")
class RealChromeTest(Case):
    def real(self, **options):
        return build.run(source=self.source, out=self.out, max_pages="5", force=True,
                         environ=browser_environ(self.folder),
                         renderer="chrome", stylesheet=self.css, **options)

    def test_flex_job_line_order_is_checked(self):
        result = self.real()
        self.assertTrue("order: OK, 16 words in page order\n" in result.text, "not in order")
        self.assertTrue("1 bullet(s) looked at" in result.text, "page-budget lost the bullet")
        self.css.write_text(FLEX, encoding="utf-8")
        result = self.real()
        code = result.exit_code
        self.assertEqual(code, 1, "a moved date passed")
        self.assertTrue("order: FAIL, word 8: expected '2022-04', the PDF has 'Volunteer'\n"
                        in result.text, "not the moved date")

    def test_two_contacts_pass_and_a_moved_date_still_fails(self):
        self.source.write_text(SOURCE.replace("\n\n", "\nContact: 555-555-0100\n\n"),
                               encoding="utf-8")
        self.css.write_text("body { color: #222; }\n", encoding="utf-8")
        result = self.real()
        self.assertTrue("order: OK, 18 words in page order\n" in result.text, "not in order")
        self.css.write_text(FLEX, encoding="utf-8")
        result = self.real()
        code = result.exit_code
        self.assertEqual(code, 1, "a moved date passed")
        self.assertTrue("order: FAIL, word 10: expected '2022-04', the PDF has 'Volunteer'\n"
                        in result.text, "not the moved date")

    def test_hidden_dot_passes_and_a_contact_still_has_to_be_in_place(self):
        self.source.write_text(SOURCE.replace("\n\n", "\nContact: 555-555-0100\n\n", 1),
                               encoding="utf-8")
        hidden = ".contact-dot { display: none; }\n.contact { margin-right: 8pt; }\n"
        self.css.write_text(hidden, encoding="utf-8")
        result = self.real()
        self.assertTrue("order: OK, 17 words in page order\n" in result.text, "not in order")
        for dots in ("", hidden):
            with self.subTest(dots=dots):
                self.css.write_text(dots + ".contact:last-child { display: none; }\n",
                                    encoding="utf-8")
                result = self.real()
                self.assertTrue("order: FAIL, word " in result.text, "a missing contact passed")
                self.css.write_text(dots + ".contacts { display: flex; "
                                    "flex-direction: row-reverse; }\n", encoding="utf-8")
                result = self.real()
                self.assertTrue("order: FAIL, word 3: " in result.text, "moved contacts passed")

    def test_three_contacts_build_then_version_then_finish(self):
        # version and finish take no stylesheet: they print with the built-in renderer and
        # check the PDF against the Markdown, on the record the styled build was made beside.
        contacts = ("mira.tern@example.invalid", "555-555-0100", "Portland, OR 97201")
        head = "# Mira Tern\n" + "".join("Contact: %s\n" % item for item in contacts)
        job = "Coordinator, Larkfen Tool Library | 2022-04 – Present"
        bullets = ["Wrote a handover checklist.", "Kept the tool shelf log."]
        first = head + "\n## Experience\n### " + job + "\n- " + bullets[0] + "\n"
        later = first + "- " + bullets[1] + "\n"
        record = self.folder / "record"
        env = browser_environ(self.folder / "config")

        def run(*args):
            out = io.StringIO()
            with redirect_stdout(out), redirect_stderr(out):
                code = cli.main([str(arg) for arg in args], env)
            self.assertEqual(code, 0, "a step did not pass")
            return out.getvalue()

        posting = self.write("posting.md", b"Company: Larkfen\nRole: Coordinator\n\n"
                             b"Keep the tool shelves in order.\n")
        run("start", "--resume", self.write("first.md", first.encode("utf-8")),
            "--posting", posting, "--folder", record)
        (app,) = (record / "applications").iterdir()
        (record / "record" / "claims.csv").write_bytes(tables.data(
            list(claims.LIST_COLUMNS),
            [["approved", line, "", "", "", "", ""] for line in ["Mira Tern", "Experience", job] + bullets]))
        page = self.write("later.md", later.encode("utf-8"))
        self.css.write_text("body { color: #222; }\n", encoding="utf-8")
        said = run("build", page, "--out", self.folder / "styled.pdf", "--renderer", "chrome",
                   "--stylesheet", self.css)
        self.assertTrue("order: OK, 27 words in page order\n" in said, "not in order")
        run("version", app, "resume", "--from", page, "--change", "one more bullet")
        said = run("finish", app, "--no-letter")
        self.assertTrue(re.search(r"PDF text matches the Markdown +\| OK ", said),
                        "finish did not match the PDF")

    def test_escaped_file_address_loads_nothing(self):
        picture = self.write("probe.png", png()).as_uri()
        css = ('h1::before { content: u\\72l("%s"); }\n' % picture)
        probe_font = next((Path(p) for p in SYSTEM_FONTS if os.path.isfile(p)), None)
        if probe_font:
            face = shutil.copy(str(probe_font), str(self.folder / "probe.ttf"))
            css += ('@font-face { font-family: Probe; src: u\\72l("%s"); }\n'
                    "h2 { font-family: Probe; }\n" % Path(face).as_uri())
        self.css.write_text(css, encoding="utf-8")
        result = self.real(font=self.write("body.ttf", b"true-not-a-real-font"))
        self.assertTrue(self.out.is_file(), "no PDF")

        def loaded(pdf):
            data = pdf.read_bytes()
            return (b"/Subtype /Image" in data,
                    probe_font is not None and probe_font.stem.replace(" ", "").encode() in data)

        self.assertTrue(loaded(self.out) == (False, False), "a file address loaded")
        # The control: the same page without its policy does load them.
        html = build.render_html(build.parse_source(SOURCE), css)
        start = html.index('<meta http-equiv="Content-Security-Policy"')
        page = self.write("control.html", html[:start] + html[html.index("\n", start):])
        control = self.folder / "control.pdf"
        chrome_print.print_pdf(page, control, browser_environ(self.folder))
        self.assertTrue(loaded(control) == (True, probe_font is not None), "the probe is dead")


if __name__ == "__main__":
    unittest.main()
