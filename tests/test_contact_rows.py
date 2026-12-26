"""Contact details share a printed row, with dots between (DEV-20261222-99). Invented text, no
browser."""

import contextlib
import hashlib
import io
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from career_track_record import (application, build, claims, cli, parse, pdf_read,  # noqa: E402
                                 pdf_text, pdf_write, tables)


DOT = chr(0xb7)
RIGHT = pdf_write.PAGE_WIDTH - pdf_write.MARGIN
MAIL, PHONE, PLACE = "mira@example.invalid", "+1 555 010 0142", "Portland, OR 97201"
WEB, SECOND = "www.example.invalid/m", "www.example.invalid/c"
SIXTH = "www.example.invalid/notes/tool-library"
FIVE = [MAIL, PHONE, PLACE, WEB, SECOND]
# Each fits a row alone and not with its dot.
LONG, OTHER = "www.example.invalid/" + "a" * 75, "www.example.invalid/" + "b" * 75
MAILTO, HTTPS_M, HTTPS_C = ("mailto:" + MAIL, "https://" + WEB, "https://" + SECOND)
LINKED = ["[%s](%s)" % (MAIL, MAILTO), PHONE, PLACE, "[%s](%s)" % (WEB, HTTPS_M),
          "[%s](%s)" % (SECOND, HTTPS_C)]
ONE_ROW = (" " + DOT + " ").join(FIVE)


def page(contacts, bullets=1):
    return ("# Mira Tern\n" + "".join("Contact: %s\n" % item for item in contacts)
            + "\n## Experience\n### Coordinator, Larkfen Tool Library | 2022-04 – Present\n"
            + "".join("- Kept the tool shelf log for week %d.\n" % n
                      for n in range(1, bullets + 1)))


def rendered(contacts, bullets=1):
    return build.render_pdf(build.parse_source(page(contacts, bullets)))


def width(text):
    return pdf_write.text_width(pdf_write.encode(text, 1), "regular", 10.0)


def contact_runs(data):
    """(x, y, text) of each text run in the contact size on the first page."""
    return [(x, y, raw.decode("cp1252"))
            for _font, size, x, y, raw in pdf_read.read(data)[0][2] if size == 10.0]


def rectangles(data):
    """(address, left, bottom, right, top) of each link annotation."""
    found = re.findall(rb"/Rect \[([0-9. ]+)\] /Border \[0 0 0\] /A << /S /URI /URI \(([^)]*)\)",
                       data)
    return [(address.decode("ascii"),) + tuple(float(n) for n in box.split())
            for box, address in found]


class LayoutTest(unittest.TestCase):
    def test_five_contacts_share_one_row(self):
        runs = contact_runs(rendered(FIVE))
        self.assertEqual([text for _x, _y, text in runs], [ONE_ROW])

    def test_contacts_wrap_whole_inside_margin(self):
        runs = contact_runs(rendered(FIVE + [SIXTH]))
        self.assertEqual([text for _x, _y, text in runs], [ONE_ROW + " " + DOT, SIXTH])
        self.assertGreater(runs[0][1], runs[1][1])
        for x, _y, text in runs:
            self.assertLessEqual(x + width(text), RIGHT)

    def test_overlong_contact_wraps(self):
        long = "www.example.invalid/" + "shelf-notes/" * 12 + "end"
        runs = contact_runs(rendered([MAIL, long, PHONE]))
        for x, _y, text in runs:
            self.assertLessEqual(x + width(text), RIGHT)
        texts = [text for _x, _y, text in runs]
        self.assertEqual(texts[0], MAIL + " " + DOT)  # the long item starts its own row
        self.assertEqual("".join(texts[1:]), long + " " + DOT + " " + PHONE)
        self.assertEqual(len(set(y for _x, y, _text in runs)), len(runs))
        # An item whose words fit a row but whose dot does not never leaves the dot alone.
        full = "a"
        while width(full + "a") <= RIGHT - pdf_write.MARGIN:
            full += "a"
        self.assertLessEqual(width(full), RIGHT - pdf_write.MARGIN)
        texts = [text for _x, _y, text in contact_runs(rendered([full, PHONE]))]
        self.assertEqual(texts, [full, DOT + " " + PHONE])

    def test_overlong_contact_with_a_short_first_word_starts_its_row(self):
        address = "www.example.invalid/" + "a" * 90
        runs = contact_runs(rendered([MAIL, "Portfolio " + address, PHONE]))
        for x, _y, text in runs:
            self.assertLessEqual(x + width(text), RIGHT)
        texts = [text for _x, _y, text in runs]
        self.assertEqual(texts[:2], [MAIL + " " + DOT, "Portfolio"])
        self.assertEqual("".join(texts[2:]), address + " " + DOT + " " + PHONE)
        self.assertEqual(len(set(y for _x, y, _text in runs)), len(runs))

    def test_each_link_covers_its_label(self):
        data = rendered(LINKED)
        ((x, y, row),) = contact_runs(data)
        boxes = rectangles(data)
        self.assertEqual([box[0] for box in boxes], [MAILTO, HTTPS_M, HTTPS_C])
        for (_address, left, bottom, right, top), label in zip(boxes, (MAIL, WEB, SECOND)):
            before = x + width(row[:row.index(label)])
            self.assertAlmostEqual(left, before, delta=0.02)
            self.assertAlmostEqual(right, before + width(label), delta=0.02)
            self.assertTrue(bottom < y < top)
        label = " ".join(["portfolio"] * 40)
        data = rendered(["[%s](%s)" % (label, HTTPS_M), PHONE])
        runs, boxes = contact_runs(data), rectangles(data)
        self.assertGreater(len(boxes), 1)
        self.assertEqual(len(boxes), len(runs))
        pieces = []
        for (_address, left, bottom, right, top), (x, y, text) in zip(boxes, runs):
            piece = text.split(" " + DOT)[0]
            pieces.append(piece)
            self.assertAlmostEqual(left, x, delta=0.02)
            self.assertAlmostEqual(right, x + width(piece), delta=0.02)
            self.assertTrue(bottom < y < top)
        self.assertEqual(" ".join(pieces), label)

    def test_one_contact_line_bytes_unchanged(self):
        # The hashes were recorded from the base, 776fe5e7, with the page streams left
        # uncompressed so that they do not depend on the zlib that runs the test.
        cases = {"linked": ["[%s](%s)" % (MAIL, MAILTO)], "plain": [PHONE],
                 "overlong": ["www.example.invalid/" + "shelf-notes/" * 12]}
        found = {}
        with patch.object(pdf_write.zlib, "compress", lambda data, _level: data):
            for name, contacts in cases.items():
                found[name] = hashlib.sha256(rendered(contacts, 3)).hexdigest()
        self.assertEqual(found, ONE_CONTACT_HASHES)

    def test_text_order_with_both_readers(self):
        data = rendered(FIVE)
        self.assertIn(ONE_ROW + "\n", pdf_read.text(data))
        with tempfile.TemporaryDirectory() as folder:
            pdf = os.path.join(folder, "page.pdf")
            Path(pdf).write_bytes(data)
            if shutil.which("pdftotext"):
                self.assertIn(ONE_ROW + "\n", pdf_text.pdf_text(pdf))
            status, findings = parse.check_file(pdf, "Mira Tern", FIVE, ["experience"], 1)
        self.assertEqual(status, "OK", findings)

    def test_finish_passes_with_contacts_on_a_row(self):
        lines = build.parse_source(page([MAIL, PHONE + " " + DOT, WEB]))
        with tempfile.TemporaryDirectory() as folder:
            pdf = os.path.join(folder, "page.pdf")
            Path(pdf).write_bytes(build.render_pdf(lines, version_id="v1-abc"))
            for without in (False, True):
                missing = patch.object(pdf_text.subprocess, "run", side_effect=FileNotFoundError)
                with self.subTest(without_pdftotext=without), \
                        (missing if without else contextlib.nullcontext()):
                    checks = application._check_final(pdf, lines, "v1-abc", 1)
                    self.assertEqual([name for name, ok, _ in checks if not ok], [], checks)
                    text = " ".join(pdf_text.pdf_text(pdf).split())
                    self.assertIn("%s %s %s %s %s" % (MAIL, DOT, PHONE, DOT, WEB), text)

    def test_five_contacts_two_pages(self):
        data = rendered(FIVE, 71)
        self.assertEqual(len(pdf_read.read(data)), 2)


class WholeItemTest(unittest.TestCase):
    """An item that fits a row, but not with its dot, stays whole and the dot starts the next
    row; finish passes with and without pdftotext."""

    def check(self, contacts, expected):
        for item in (LONG, OTHER):
            self.assertLessEqual(width(item), RIGHT - pdf_write.MARGIN)
            self.assertGreater(width(item + " " + DOT), RIGHT - pdf_write.MARGIN)
        runs = contact_runs(rendered(contacts))
        self.assertEqual([text for _x, _y, text in runs], expected)
        for x, _y, text in runs:
            self.assertLessEqual(x + width(text), RIGHT)
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        folder = os.path.realpath(temporary.name)
        env = {"CTR_CONFIG_DIR": os.path.join(folder, "config")}

        def write(name, text):
            path = os.path.join(folder, name)
            Path(path).write_text(text, encoding="utf-8")
            return path

        def run(*args):
            out = io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
                code = cli.main(list(args), env)
            return code, out.getvalue()

        record = os.path.join(folder, "record")
        posting = write("posting.md", "Company: Larkfen\nRole: Coordinator\n\n"
                        "Keep the tool shelves in order.\n")
        code, out = run("start", "--resume", write("first.md", page(contacts)), "--posting",
                        posting, "--folder", record)
        self.assertEqual(code, 0, out)
        apps = os.path.join(record, "applications")
        app = os.path.join(apps, os.listdir(apps)[0])
        listing = Path(record, "record", "claims.csv")
        approved = ["Coordinator, Larkfen Tool Library | 2022-04 – Present"]
        approved += ["Kept the tool shelf log for week %d." % week for week in (1, 2)]
        listing.write_bytes(tables.data(list(claims.LIST_COLUMNS),
                                        [["approved", line, "", "", "", "", ""]
                                         for line in approved]))
        # A new version for each reader, so that each run makes its own files.
        for bullets, without in ((1, False), (2, True)):
            source = write("page-%d.md" % bullets, page(contacts, bullets))
            code, out = run("version", app, "resume", "--from", source, "--change", "a change")
            self.assertEqual(code, 0, out)
            missing = patch.object(pdf_text.subprocess, "run", side_effect=FileNotFoundError)
            with self.subTest(without_pdftotext=without), \
                    (missing if without else contextlib.nullcontext()):
                code, out = run("finish", app, "--no-letter")
                self.assertEqual(code, 0, out)
                self.assertIn("PDF text matches the Markdown", out)

    def test_whole_item_first(self):
        self.check([LONG, MAIL, PHONE], [LONG, " ".join([DOT, MAIL, DOT, PHONE])])

    def test_whole_item_in_the_middle(self):
        self.check([MAIL, LONG, PHONE], [MAIL + " " + DOT, LONG, DOT + " " + PHONE])

    def test_whole_item_second_to_last(self):
        self.check([MAIL, PHONE, LONG, WEB],
                   [" ".join([MAIL, DOT, PHONE, DOT]), LONG, DOT + " " + WEB])

    def test_two_whole_items_in_a_row(self):
        self.check([MAIL, LONG, OTHER, PHONE],
                   [MAIL + " " + DOT, LONG, DOT, OTHER, DOT + " " + PHONE])


class AlreadyMadeTest(unittest.TestCase):
    """finish passes a PDF it did not make in this run with or without the dots; one it makes
    must have them."""

    LETTER = ("Dear Hiring Team,", "I want to keep the shelves at Larkfen in order.",
              "Kept the tool shelf log for week 1.", "I would count the shelves each week.",
              "Thank you for reading.")

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = os.path.realpath(temporary.name)
        self.env = {"CTR_CONFIG_DIR": os.path.join(self.folder, "config")}

    def write(self, name, text):
        path = os.path.join(self.folder, name)
        Path(path).write_text(text, encoding="utf-8")
        return path

    def run_cli(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = cli.main(list(args), self.env)
        return code, out.getvalue()

    def start(self, contacts):
        record = os.path.join(self.folder, "record")
        posting = self.write("posting.md", "Company: Larkfen\nRole: Coordinator\n\n"
                             "Keep the tool shelves in order.\n")
        code, out = self.run_cli("start", "--resume", self.write("first.md", page(contacts)),
                                 "--posting", posting, "--folder", record)
        self.assertEqual(code, 0, out)
        apps = os.path.join(record, "applications")
        self.app = os.path.join(apps, os.listdir(apps)[0])
        approved = ["Coordinator, Larkfen Tool Library | 2022-04 – Present"]
        approved += list(self.LETTER[1:]) + ["Kept the tool shelf log for week 2."]
        Path(record, "record", "claims.csv").write_bytes(tables.data(
            list(claims.LIST_COLUMNS),
            [["approved", line, "", "", "", "", ""] for line in approved]))
        code, out = self.run_cli("version", self.app, "resume", "--from",
                                 self.write("page.md", page(contacts, 2)), "--change", "a change")
        self.assertEqual(code, 0, out)

    @staticmethod
    @contextlib.contextmanager
    def old_layout():
        """Each contact line on its own row and no dot, as before the rows were shared."""
        def rows(items, links, usable):
            return [row for number, text in items for row in
                    pdf_write._placed(number, "contact", text, links.get(number), usable)]
        with patch.object(pdf_write, "_contact_rows", rows):
            yield

    def make_old(self, *args):
        """finish as it made and checked a PDF before the dots."""
        with self.old_layout(), patch.object(
                application, "_visible", lambda lines: " ".join(line.text for line in lines)):
            code, out = self.run_cli("finish", self.app, *args)
        self.assertEqual(code, 0, out)

    def finished(self, kind, suffix):
        final = os.path.join(self.app, "final")
        (name,) = [n for n in os.listdir(final) if kind in n and n.endswith(suffix)]
        return os.path.join(final, name)

    def add_letter(self, contacts):
        text = ("# Mira Tern\n" + "".join("Contact: %s\n" % item for item in contacts)
                + "\n" + "\n\n".join(self.LETTER) + "\n\nSincerely,\n\nMira Tern\n")
        code, out = self.run_cli("version", self.app, "letter", "--from",
                                 self.write("letter.md", text), "--change", "a letter")
        self.assertEqual(code, 0, out)

    def check_old(self, contacts, without_pdftotext):
        self.start(contacts)
        self.make_old("--no-letter")
        pdf = self.finished("Resume", ".pdf")
        before = Path(pdf).read_bytes()
        self.assertNotIn(DOT, pdf_read.text(before))
        missing = patch.object(pdf_text.subprocess, "run", side_effect=FileNotFoundError)
        with (missing if without_pdftotext else contextlib.nullcontext()):
            code, out = self.run_cli("finish", self.app, "--no-letter")
            self.assertEqual(code, 0, out)
            self.add_letter(contacts)
            code, out = self.run_cli("finish", self.app)
            self.assertEqual(code, 0, out)
        self.assertEqual(Path(pdf).read_bytes(), before)
        # The letter was made by that last run, so it has the dots.
        self.assertIn(DOT, pdf_read.text(Path(self.finished("Letter", ".pdf")).read_bytes()))

    def test_old_pdf_with_two_contacts(self):
        self.check_old([MAIL, PHONE], False)

    def test_old_pdf_with_two_contacts_without_pdftotext(self):
        self.check_old([MAIL, PHONE], True)

    def test_old_pdf_with_five_contacts(self):
        self.check_old(FIVE, False)

    def test_old_pdf_with_five_contacts_without_pdftotext(self):
        self.check_old(FIVE, True)

    def test_new_pdf_without_dots_fails(self):
        self.start(FIVE)
        with self.old_layout():
            code, out = self.run_cli("finish", self.app, "--no-letter")
        self.assertEqual(code, 1, out)
        self.assertRegex(out, r"PDF text matches the Markdown \| FAIL")
        final = os.path.join(self.app, "final")
        self.assertEqual([n for n in os.listdir(final) if n.endswith(".pdf")], [])

    def test_old_pdf_with_a_changed_word_fails(self):
        self.start(FIVE)
        self.make_old("--no-letter")
        pdf = self.finished("Resume", ".pdf")
        identity = pdf_read.info(Path(pdf).read_bytes())["CTRVersionId"]
        text = Path(self.finished("Resume", ".md")).read_text(encoding="utf-8")
        with self.old_layout():
            changed = build.render_pdf(build.parse_source(text.replace("shelf", "bench")),
                                       version_id=identity)
        Path(pdf).write_bytes(changed)
        code, out = self.run_cli("finish", self.app, "--no-letter")
        self.assertEqual(code, 1, out)
        self.assertRegex(out, r"PDF text matches the Markdown \| FAIL")
        self.assertIn("'bench'", out)


class StartFromPdfTest(unittest.TestCase):
    def test_start_drops_a_leading_and_a_lone_dot(self):
        data = rendered([MAIL, LONG, OTHER, PHONE])
        for without in (False, True):
            missing = patch.object(pdf_text.subprocess, "run", side_effect=FileNotFoundError)
            with self.subTest(without_pdftotext=without), \
                    tempfile.TemporaryDirectory() as folder, \
                    (missing if without else contextlib.nullcontext()):
                folder = os.path.realpath(folder)
                pdf = os.path.join(folder, "page.pdf")
                Path(pdf).write_bytes(data)
                posting = os.path.join(folder, "posting.md")
                Path(posting).write_text("Company: Larkfen\nRole: Coordinator\n\n"
                                         "Keep the tool shelves in order.\n", encoding="utf-8")
                record = os.path.join(folder, "record")
                out = io.StringIO()
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
                    code = cli.main(["start", "--resume", pdf, "--posting", posting,
                                     "--folder", record],
                                    {"CTR_CONFIG_DIR": os.path.join(folder, "config")})
                self.assertEqual(code, 0, out.getvalue())
                apps = os.path.join(record, "applications")
                written = Path(apps, os.listdir(apps)[0], "resume.md").read_text(encoding="utf-8")
                self.assertEqual([line for line in written.split("\n")
                                  if line.startswith("Contact:") or DOT in line],
                                 ["Contact: " + item for item in (MAIL, LONG, OTHER, PHONE)])


class HtmlTest(unittest.TestCase):
    def test_html_contacts_row(self):
        contacts = ["[A & B](https://example.invalid/a&b)", PHONE + " " + DOT, PLACE]
        lines = build.parse_source(page(contacts))
        for css in (None, ".contact { color: navy; }"):
            with self.subTest(stylesheet=css):
                html = build.render_html(lines, stylesheet=css)
                self.assertIn('<p class="contacts">\n'
                              '<span class="contact"><a href="https://example.invalid/a&amp;b">'
                              'A &amp; B</a><span class="contact-dot"> %s</span></span>\n'
                              '<span class="contact">%s %s</span>\n'
                              '<span class="contact">%s</span>\n</p>\n</header>'
                              % (DOT, PHONE, DOT, PLACE), html)
                self.assertIn(".contacts .contact { display: inline-block; max-width: 100%; }",
                              html)


class AgreementTest(unittest.TestCase):
    """build, version and finish on one record folder with no approvals."""

    def listed(self, contacts):
        """{command: the source lines it lists as not approved} for a page with ``contacts``."""
        with tempfile.TemporaryDirectory() as folder:
            folder = os.path.realpath(folder)
            env = {"CTR_CONFIG_DIR": os.path.join(folder, "config")}

            def write(name, text):
                path = os.path.join(folder, name)
                Path(path).write_text(text, encoding="utf-8")
                return path

            def run(*args):
                out = io.StringIO()
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
                    cli.main(list(args), env)
                return out.getvalue()

            record = os.path.join(folder, "record")
            first = write("f.md", page(contacts))
            later = write("f3.md", page(contacts, 3))
            posting = write("posting.md", "Company: Larkfen\nRole: Coordinator\n\n"
                            "Keep the tool shelves in order.\n")
            run("start", "--resume", first, "--posting", posting, "--folder", record)
            apps = os.path.join(record, "applications")
            app = os.path.join(apps, os.listdir(apps)[0])
            said = {"version": run("version", app, "resume", "--from", later, "--change", "x"),
                    "finish": run("finish", app, "--no-letter"),
                    "build": run("build", later, "--out", os.path.join(folder, "f.pdf"))}
        source = page(contacts, 3).split("\n")
        numbers = {name: set(int(n) for n in re.findall(r"(?m)^(?:  |- resume v2 )line (\d+)\b", text))
                   for name, text in said.items()}
        return {name: [source[n - 1] for n in sorted(found)
                       if source[n - 1].startswith("Contact: ")]
                for name, found in numbers.items()}, said

    def test_build_version_finish_agree(self):
        found, said = self.listed(LINKED)
        self.assertEqual(found, {"version": [], "finish": [], "build": []}, said)
        others = ["[GitHub](https://www.example.invalid/code)",
                  "I kept 12 sheds tidy every week", MAIL]
        found, said = self.listed(others)
        expected = ["Contact: " + item for item in others[:2]]
        self.assertEqual(found, {"version": expected, "finish": expected, "build": expected},
                         said)


ONE_CONTACT_HASHES = {
    "linked": "243d3d94166368939e4d8ed189b8a0b68f9c6e73de0b32b30c97bab0494fe1f7",
    "plain": "7ce18567066d34883ae22f67f2c6458f219dd0ce65f3eba65f24eccda1178b18",
    "overlong": "50832bdf9e7d334f6b25625b764387931eb278c8311876b557bcd016be9e9b8a",
}

if __name__ == "__main__":
    unittest.main()


class CountryItems(unittest.TestCase):
    """A city and a country is a contact item only beside an email address or a phone number, or
    after "Location:" or "Address:" (storage spec, section 2, revision 17; card W144 item 2)."""

    def test_a_city_and_country_alone_needs_approval(self):
        self.assertFalse(application.is_contact_line("London, United Kingdom"))
        self.assertFalse(application.is_contact_line("Toronto, Canada"))

    def test_a_country_beside_an_email_is_a_contact_line(self):
        self.assertTrue(application.is_contact_line(
            "Regional Manager, France | mira@example.invalid"))

    def test_a_country_after_location_is_a_contact_line(self):
        self.assertTrue(application.is_contact_line("Location: London, United Kingdom"))

    def test_a_name_not_on_the_list_is_not_a_country(self):
        self.assertFalse(application.is_contact_line(
            "Kitchener, Canadaville | mira@example.invalid"))
