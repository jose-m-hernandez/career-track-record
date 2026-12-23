"""A Contact: line that is one link: what build takes and refuses, what both renderers write,
and that each check reads the line as its label alone. Invented text, no browser."""

import contextlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from career_track_record import (application, barred, build, chrome_print, cli,  # noqa: E402
                                 claims, pdf_read, pdf_write, storage, tables)
from tests import test_storage  # noqa: E402


PAGE = """\
# Mira Tern
Contact: %s

## Experience
### Monitor, Fen Library | 2022-01 – Present
- Organizes tools and supplies.

Writes the weekly schedule.
"""

POSTING = "Company: Larkfen\nRole: Coordinator\n\nKeep the tool shelves in order.\n"

GITHUB = "https://example.invalid/mira?tab=code&page=2#top"
MAIL = "mailto:mira@example.invalid"
OVERRIDE = chr(0x202e)  # reverses the reading order of what follows it
SOFT_HYPHEN = chr(0xad)  # unseen on the page, and one the built-in fonts take


def linked(label, address=GITHUB):
    return "[%s](%s)" % (label, address)


def page(value):
    return PAGE % value


def uris(data):
    return [found.decode("ascii") for found in re.findall(rb"/URI \(((?:\\.|[^\\)])*)\)", data)]


class ParseTest(unittest.TestCase):
    def refused(self, text, number, *words):
        with self.assertRaises(build.BuildError) as caught:
            build.parse_source(text)
        message = str(caught.exception)
        with self.subTest(message=message):
            self.assertTrue(message.startswith("line %d: " % number), "another line is named")
            self.assertTrue(all(word in message for word in words), "the reason is not given")

    def test_a_whole_contact_value_link_is_taken_as_its_label(self):
        for label, address in (("GitHub", GITHUB), ("Email", MAIL),
                               ("+1 503 555 0100", "https://example.invalid/call"),
                               ("www.example.invalid/mira", "https://example.invalid/a_b_/*c*|d")):
            with self.subTest(label=label):
                line = build.parse_source(page(linked(label, address)))[1]
                self.assertTrue((line.kind, line.text, line.link) == ("contact", label, address),
                                "the line is not the label with its address")

    def test_a_line_without_a_link_has_none(self):
        self.assertFalse(any(line.link for line in build.parse_source(page("GitHub"))),
                         "a line without a link has an address")

    def test_an_address_of_another_scheme_is_refused(self):
        for address in ("http://example.invalid", "HTTPS://example.invalid", "example.invalid",
                        "javascript:alert", "file:///etc/hosts", "tel:5035550100", ""):
            with self.subTest(address=address):
                self.refused(page(linked("GitHub", address)), 2, "https://", "mailto:")

    def test_an_address_with_a_space_bracket_or_parenthesis_is_refused(self):
        for bad in (" ", "(", ")", "[", "]"):
            for address in ("https://example.invalid/a%sb" % bad,
                            "https://example.invalid/a%s" % bad):
                with self.subTest(address=address):
                    self.refused(page(linked("GitHub", address)), 2, "space, bracket")

    def test_an_address_that_is_not_printable_ascii_is_refused(self):
        for bad in (chr(0xe9), OVERRIDE, chr(0x200b)):
            with self.subTest(bad=ascii(bad)):
                self.refused(page(linked("GitHub", "https://example.invalid/" + bad)), 2,
                             "printable ASCII")

    def test_a_link_with_other_text_or_a_second_link_is_refused(self):
        for value in ("See " + linked("GitHub"), linked("GitHub") + " me",
                      linked("GitHub") + " (me)", linked("GitHub") + " " + linked("Mail", MAIL),
                      linked("GitHub") + linked("Mail", MAIL), "[GitHub]", "[GitHub] (x)",
                      "![GitHub](%s)" % GITHUB, "<%s>" % GITHUB, "[[GitHub]](%s)" % GITHUB):
            with self.subTest(value=value):
                self.refused(page(value), 2)

    def test_the_label_obeys_the_contact_value_rules(self):
        for label in ("", " GitHub", "GitHub ", "a | b", "**bold**", "_x_", "- item", "# x",
                      "1. x", "a `code`", "<b>", "&amp;"):
            with self.subTest(label=label):
                self.refused(page(linked(label)), 2)

    def test_a_link_on_any_other_line_is_refused(self):
        link = linked("GitHub")
        for text, number in (
                (page("GitHub").replace("# Mira Tern", "# " + link), 1),
                (page("GitHub").replace("Contact:", "Title: %s\nContact:" % link), 2),
                (page("GitHub").replace("## Experience", "## " + link), 4),
                (page("GitHub").replace("### Monitor", "### " + link), 5),
                (page("GitHub").replace("- Organizes tools and supplies.", "- " + link), 6),
                (page("GitHub").replace("Writes the weekly schedule.", link), 8)):
            with self.subTest(number=number):
                self.refused(text, number, "unsupported Markdown syntax")


class RenderTest(unittest.TestCase):
    def test_the_pdf_has_one_link_annotation_over_the_label(self):
        data = build.render_pdf(build.parse_source(page(linked("GitHub"))))
        self.assertTrue(uris(data) == [GITHUB], "the address is not the one annotation's")
        self.assertTrue(data.count(b"/Subtype /Link") == 1, "not one link annotation")
        rect = [float(n) for n in re.search(rb"/Rect \[([^\]]*)\]", data).group(1).split()]
        width = pdf_write.text_width(b"GitHub", "regular", 10.0)
        baseline = pdf_write.layout([(1, "name", "Mira Tern"),
                                     (2, "contact", "GitHub")])[0][1][2]
        self.assertTrue(abs(rect[0] - pdf_write.MARGIN) < 0.05, "left edge")
        self.assertTrue(abs(rect[2] - pdf_write.MARGIN - width) < 0.05, "right edge")
        self.assertTrue(rect[1] < baseline, "bottom edge is above the baseline")
        self.assertTrue(rect[3] > baseline + 6, "top edge is below the capitals")

    def test_a_label_that_wraps_links_every_printed_piece(self):
        label = " ".join(["portfolio"] * 40)
        data = build.render_pdf(build.parse_source(page(linked(label))))
        self.assertTrue(len(uris(data)) > 1, "a wrapped label has one annotation only")
        self.assertTrue(set(uris(data)) == {GITHUB}, "another address")

    def test_the_text_and_pages_are_those_of_the_label_alone(self):
        long = "\n".join("- Sorted shelf %d." % n for n in range(120))
        for extra in ("", long + "\n"):
            plain = build.render_pdf(build.parse_source(page("GitHub") + extra))
            with_link = build.render_pdf(build.parse_source(page(linked("GitHub")) + extra))
            self.assertTrue(pdf_read.read(with_link) == pdf_read.read(plain), "pages differ")
            self.assertTrue(pdf_read.text(with_link) == pdf_read.text(plain), "text differs")
            self.assertTrue(pdf_read.info(with_link) == pdf_read.info(plain), "info differs")
            self.assertFalse(b"/Annot" in plain, "a page without a link has an annotation")

    def test_the_link_is_on_the_page_that_prints_its_label(self):
        data = build.render_pdf(build.parse_source(page(linked("GitHub"))))
        first = re.search(rb"/Type /Page /Parent.*?>>\nendobj", data, re.S).group(0)
        self.assertTrue(b"/Annots [" in first, "the page does not list its annotation")

    def test_the_html_holds_an_anchor_around_the_label(self):
        html = build.render_html(build.parse_source(page(linked('A "B" & C', GITHUB + '"<x>'))))
        self.assertTrue('<span class="contact"><a href="https://example.invalid/mira?tab=code&amp;page=2#top'
                        '&quot;&lt;x&gt;">A &quot;B&quot; &amp; C</a></span>' in html,
                        "the anchor is not escaped around the label")
        styled = build.render_html(build.parse_source(page(linked("GitHub", MAIL))),
                                   stylesheet=".contact { color: navy; }")
        self.assertTrue('<span class="contact"><a href="%s">GitHub</a></span>' % MAIL in styled,
                        "no anchor in the styled page")

    def test_a_page_without_a_link_has_no_link_style(self):
        self.assertFalse("\na {" in build.render_html(build.parse_source(page("GitHub"))),
                         "a link style on a page without a link")

    @unittest.skipUnless(shutil.which("pdfinfo"), "pdfinfo (Poppler) is not installed")
    def test_pdfinfo_lists_the_address(self):
        with tempfile.TemporaryDirectory() as folder:
            source, out = Path(folder) / "cv.md", Path(folder) / "cv.pdf"
            source.write_text(page(linked("GitHub")), encoding="utf-8")
            result = build.run(source=source, out=out, max_pages="1", force=False,
                               environ={"CTR_CONFIG_DIR": folder})
            code = result.exit_code
            self.assertEqual(code, 0, "build did not pass")
            listed = subprocess.run([shutil.which("pdfinfo"), "-url", str(out)], check=True,
                                    capture_output=True, text=True).stdout
        self.assertTrue(GITHUB in listed, "pdfinfo does not list the address")


class BuildRunTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        (self.folder / "config.json").write_text(
            json.dumps({"config-version": 1, "record-folder": str(self.folder)}),
            encoding="utf-8")

    def built(self, value, **options):
        source, out = self.folder / "cv.md", self.folder / "cv.pdf"
        source.write_text(page(value), encoding="utf-8")
        return build.run(source=source, out=out, max_pages="1", force=True,
                         environ={"CTR_CONFIG_DIR": str(self.folder)}, **options)

    def test_each_link_is_printed_with_its_address_after_the_pdf(self):
        result = self.built(linked("GitHub") + "\nContact: " + linked("Email", MAIL))
        lines = result.text.splitlines()
        self.assertTrue(lines[1:3] == ["link: GitHub -> " + GITHUB, "link: Email -> " + MAIL],
                        "not one line per link, in order")
        self.assertTrue(lines[0].startswith("PDF written: "), "the links are not after the PDF")

    def test_the_label_is_escaped_as_a_printed_path_is(self):
        result = self.built(linked("Git" + SOFT_HYPHEN + "Hub"))
        shown = "Git" + chr(92) + "u00adHub"
        self.assertTrue("link: %s -> %s" % (shown, GITHUB) in result.text.splitlines(),
                        "the label is not escaped")

    def test_chrome_prints_the_same_lines_only_when_it_writes_a_pdf(self):
        def print_pdf(_html, pdf, _environ):
            pdf.write_bytes(build.render_pdf(build.parse_source(page(linked("GitHub")))))

        with patch.object(chrome_print, "print_pdf", side_effect=print_pdf):
            result = self.built(linked("GitHub"), renderer="chrome")
        self.assertTrue("link: GitHub -> " + GITHUB in result.text.splitlines(), "no link line")
        with patch.object(chrome_print, "print_pdf",
                          side_effect=chrome_print.PrintError("no browser")):
            result = self.built(linked("GitHub"), renderer="chrome")
        self.assertFalse("link:" in result.text, "a link line with no PDF written")

    def test_the_claim_verdict_is_that_of_the_label_alone(self):
        listed = ("Mira Tern", "Experience", "Monitor, Fen Library | 2022-01 – Present",
                  "Organizes tools and supplies.", "Writes the weekly schedule.")
        for label, extra, code in (("Fen tool library notes", (), 1),
                                   ("Fen tool library notes", ("Fen tool library notes",), 0),
                                   ("www.example.invalid/mira", (), 0),
                                   ("www.example.invalid/mira", ("www.example.invalid/mira",), 0)):
            (self.folder / "claims-list.txt").write_text(
                "".join("approved\t%s\n" % text for text in listed + extra),
                encoding="utf-8")
            plain, with_link = self.built(label), self.built(linked(label))
            with self.subTest(label=label, listed=bool(extra)):
                self.assertTrue(with_link.exit_code == plain.exit_code == code, "another status")
                self.assertTrue(with_link.text.replace("link: %s -> %s\n" % (label, GITHUB), "")
                                == plain.text, "the reports differ beyond the link line")


class ApplicationTest(unittest.TestCase):
    """start, version and finish, each run once with the link and once with its label."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.dir = os.path.realpath(folder.name)

    def write(self, name, text):
        path = os.path.join(self.dir, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)
        return path

    def session(self, side, resume, commands=()):
        """(what start and each later command printed, with this run's folder taken out;
        the application folder)."""
        env = {"CTR_CONFIG_DIR": os.path.join(self.dir, side, "config")}
        record = os.path.join(self.dir, side, "record")
        printed = []

        def run(*args):
            out = io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
                code = cli.main(list(args), env)
            printed.append((code, out.getvalue().replace(os.path.join(self.dir, side), "")))

        run("start", "--resume", self.write(side + "/cv.txt", resume), "--posting",
            self.write(side + "/posting.txt", POSTING), "--folder", record)
        apps = os.path.join(record, "applications")
        app = os.path.join(apps, os.listdir(apps)[0])
        for command in commands:
            run(*[app if word == "APP" else word for word in command])
        return printed, app

    @staticmethod
    def settled(printed, label):
        """What was printed, with the link written as its label and without the hashes, which
        differ because the files do."""
        return [(code, re.sub(r"[0-9a-f]{12,}", "HASH", text.replace(linked(label), label)))
                for code, text in printed]

    ONE, TWO = "https://a.invalid/one", "https://a.invalid/two"
    RESUME = "Mira Tern\n%s\n\nExperience\n- Sorted the shelves.\n"
    LETTER = "Mira Tern\n%s\n\nDear team,\nI keep shelves\nin order.\n"

    def pairs(self):
        """(name, contact lines): each must reach the page line for line, as written."""
        label = "www.example.invalid/mira"
        one = "Contact: " + linked(label, self.ONE)
        two = "Contact: " + linked(label, self.TWO)
        plain = "Contact: " + label
        return (("two-links", (one, two)), ("plain-first", (plain, one)),
                ("link-first", (one, plain)), ("plain-between", (one, plain, two)))

    @staticmethod
    def contacts(text):
        return [line for line in text.split("\n") if line.startswith("Contact: ")]

    def test_start_keeps_each_link_on_its_own_line(self):
        for name, lines in self.pairs():
            with self.subTest(name=name):
                _printed, app = self.session(name, self.RESUME % "\n".join(lines))
                held = application.latest(app, "resume")[1]
                self.assertTrue(self.contacts(held) == list(lines), "a link changed lines")

    def test_start_keeps_the_pairing_of_a_link_under_the_contact_lines(self):
        link = "Contact: " + linked("www.example.invalid/mira", self.ONE)
        resume = ("Mira Tern\nContact: www.example.invalid/mira\n\nExperience\n"
                  "- Sorted the shelves.\n\n%s\n" % link)
        _printed, app = self.session("late", resume)
        held = application.latest(app, "resume")[1]
        self.assertTrue(self.contacts(held) == ["Contact: www.example.invalid/mira", link],
                        "a link changed lines")

    def test_start_keeps_the_address_of_a_label_it_rewrites(self):
        label = "Mira " + chr(0x2022) + " notes mira@example.invalid"
        said = label.replace(chr(0x2022), chr(0xb7))
        _printed, app = self.session("rewritten", self.RESUME % ("Contact: " + linked(label)))
        held = application.latest(app, "resume")[1]
        self.assertTrue(self.contacts(held) == ["Contact: " + linked(said)],
                        "the address did not stay with its line")

    def test_start_refuses_a_link_it_cannot_keep_and_names_the_line(self):
        resume = self.write("name/cv.txt", "\nContact: %s\n\nExperience\n- Sorted the shelves.\n"
                            % linked("www.example.invalid/mira"))
        record, out = os.path.join(self.dir, "record"), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = cli.main(["start", "--resume", resume, "--posting",
                             self.write("name/posting.txt", POSTING), "--folder", record],
                            {"CTR_CONFIG_DIR": os.path.join(self.dir, "config")})
        self.assertTrue(code == 2 and "line 2 " in out.getvalue(), "no refusal with the line")
        self.assertFalse(os.path.exists(record), "something was written")

    def test_version_and_take_back_keep_each_link_on_its_own_line(self):
        for name, lines in self.pairs():
            text = self.LETTER % "\n".join(lines)
            for command in ("version", "take-back"):
                with self.subTest(name=name, command=command):
                    side = name + command
                    new = self.write(side + "-letter.txt", text)
                    args = (("version", "APP", "letter", "--from", new, "--change", "x")
                            if command == "version" else
                            ("take-back", "APP", new, "--document", "letter"))
                    _printed, app = self.session(side, self.RESUME % "mira@example.invalid",
                                                 (args,))
                    held = application.latest(app, "letter")[1]
                    self.assertTrue(self.contacts(held) == list(lines), "a link changed lines")

    def test_a_plain_letter_keeps_unlabelled_and_linked_lines_apart(self):
        link = "Contact: " + linked("www.example.invalid/mira", self.ONE)
        page_made, _note = application.plain_letter(
            self.LETTER % ("www.example.invalid/mira\n" + link))
        self.assertTrue(self.contacts(page_made) == ["Contact: www.example.invalid/mira", link],
                        "a link changed lines")

    def test_start_holds_the_link_line_and_reads_its_label(self):
        for index, label in enumerate(("www.example.invalid/mira", "GitHub", "mira@example.invalid")):
            with self.subTest(label=label):
                resume = "Mira Tern\nContact: %s\n\nExperience\n- Sorted the shelves.\n"
                plain, plain_app = self.session("p%d" % index, resume % label)
                link, link_app = self.session("l%d" % index, resume % linked(label))
                held = application.latest(link_app, "resume")[1]
                self.assertTrue("Contact: %s\n" % linked(label) in held, "the link line is lost")
                self.assertTrue(held.replace(linked(label), label)
                                == application.latest(plain_app, "resume")[1], "another page")
                self.assertTrue(self.settled(link, label) == self.settled(plain, label),
                                "start says something else")

    def test_version_and_finish_give_the_verdict_of_the_label(self):
        resume = "Mira Tern\nmira@example.invalid\n\nExperience\n- Sorted the shelves.\n"
        for index, label in enumerate(("www.example.invalid/mira", "Fen tool library notes")):
            with self.subTest(label=label):
                results = []
                for side, value in (("p", label), ("l", linked(label))):
                    new = self.write("%s%d.md" % (side, index), page(value))
                    printed, _app = self.session(
                        "%s%d" % (side, index), resume,
                        (("version", "APP", "resume", "--from", new, "--change", "link"),
                         ("finish", "APP")))
                    results.append(self.settled(printed[1:], label))
                self.assertTrue(results[0] == results[1], "version or finish says something else")

    def test_a_plain_letter_reads_a_link_contact_line_as_its_label(self):
        text = "Mira Tern\nContact: %s\n\nDear team,\nI keep shelves\nin order.\n"
        label = "www.example.invalid/mira"
        plain, plain_note = application.plain_letter(text % label)
        with_link, note = application.plain_letter(text % linked(label))
        self.assertTrue(with_link == plain.replace(label, linked(label)), "another page")
        self.assertTrue(note == plain_note, "another note")
        self.assertTrue(build.parse_source(with_link)[1].link == GITHUB, "the address is lost")


class FinishTest(test_storage.StorageCase):
    """A finish that passes, on a résumé of two pages with a link on page one."""

    LABEL, ADDRESS = "www.example.invalid/avery", "https://www.example.invalid/avery"

    def record(self, resume_links=(), letter_links=()):
        """An application that finish passes, each document with these (label, address)
        links as contact lines."""
        app = self.started()
        head = test_storage.PAGE.split("\n## ")[0].rstrip()
        heads = [head + "".join("\nContact: " + linked(*link) for link in links)
                 for links in (resume_links, letter_links)]
        labels = sorted({label for label, _address in (*resume_links, *letter_links)})
        role = "Stock Lead, Example Grocers | 2020 – 2024"
        bullets = ["Counted the stock on shelf %d each week." % n for n in range(60)]
        body = ["I admire Example Foods.", "Counted 900 shelves each week.",
                "I would count every aisle.", "Thank you for reading."]
        listing = os.path.join(self.dir, "record", "record", "claims.csv")
        with open(listing, "wb") as handle:
            handle.write(tables.data(list(claims.LIST_COLUMNS), [
                ["approved", line, "", "", "", "", ""]
                for line in [role] + bullets + body + labels]))
        storage.add_version(os.path.join(app, "resume.md"), "%s\n\n## Experience\n\n### %s\n%s"
                            % (heads[0], role, "".join("- %s\n" % line for line in bullets)),
                            "long")
        storage.add_version(os.path.join(app, "letter.md"),
                            "%s\n\n%s\n" % (heads[1], "\n\n".join(body)), "first letter")
        return app

    def finished(self, app):
        """What one finish that passes prints, as lines."""
        code, out, err = self.run_cli("finish", app)
        self.assertEqual(code, 0, "finish did not pass")
        self.assertTrue(err == "", "finish wrote to the error stream")
        return out.splitlines()

    def before_the_closing(self, lines, count):
        """The ``count`` lines above the closing advice, which follows the file table."""
        at = [line.startswith("Each Markdown file matches") for line in lines].index(True)
        return lines[at - count:at]

    def test_finish_prints_each_link_and_its_document_on_both_runs(self):
        web, mail = (self.LABEL, self.ADDRESS), ("desk@example.invalid",
                                                 "mailto:desk@example.invalid")
        app = self.record([web, mail], [web])
        expected = ["resume link: %s -> %s" % web, "resume link: %s -> %s" % mail,
                    "letter link: %s -> %s" % web]

        first = self.finished(app)
        made = {path.name: path.read_bytes() for path in Path(app, "final").iterdir()}
        again = self.finished(app)

        self.assertTrue({path.name: path.read_bytes()
                         for path in Path(app, "final").iterdir()} == made, "a file changed")
        for run, lines in (("writes", first), ("writes nothing", again)):
            with self.subTest(run=run):
                self.assertTrue([line for line in lines if " link: " in line] == expected,
                                "not one line per link, in order")
                self.assertTrue(self.before_the_closing(lines, 5) == [""] + expected + [""],
                                "not a block under the file table")

    def test_finish_escapes_each_link_as_build_does(self):
        app = self.record([(self.LABEL, self.ADDRESS)])
        with patch.object(barred, "printed_path", lambda said: "<%s>" % said):
            lines = self.finished(app)
        expected = "resume link: <%s> -> <%s>" % (self.LABEL, self.ADDRESS)
        self.assertTrue([line for line in lines if " link: " in line] == [expected],
                        "not escaped as build escapes it")

    def test_finish_prints_no_link_for_a_pdf_it_did_not_save(self):
        # The built-in PDF drops a soft hyphen, so the résumé's text check fails.
        app = self.record([("Avery shelf no" + SOFT_HYPHEN + "tes page", self.ADDRESS)],
                          [(self.LABEL, self.ADDRESS)])

        code, out, _err = self.run_cli("finish", app)

        self.assertTrue(code == 1, "the résumé passed")
        self.assertTrue([line for line in out.splitlines() if " link: " in line]
                        == ["letter link: %s -> %s" % (self.LABEL, self.ADDRESS)],
                        "not the saved file's link alone")

    def test_finish_of_a_record_without_a_link_prints_no_link_block(self):
        lines = self.finished(self.record())
        self.assertFalse(any("link:" in line for line in lines), "a link line with no link")
        above = self.before_the_closing(lines, 3)
        self.assertTrue(above[0] != "" and above[1] != "" and above[2] == "",
                        "not one blank line under the file table")

    def test_finish_puts_the_link_in_each_final_pdf(self):
        link = (self.LABEL, self.ADDRESS)
        app = self.record([link], [link])

        code, out, err = self.run_cli("finish", app)

        self.assertEqual(code, 0, "finish did not pass")
        made = sorted(Path(app, "final").glob("*.pdf"))
        self.assertTrue(len(made) == 2, "not one PDF for each document")
        pages = {}
        for path in made:
            data = path.read_bytes()
            found = re.findall(rb"/Type /Page /Parent.*?>>\nendobj", data, re.S)
            pages["-Resume-" in path.name] = len(found)
            with self.subTest(name=path.name):
                self.assertTrue(uris(data) == [self.ADDRESS], "not the one link")
                listing_pages = [b"/Annots [" in page_object for page_object in found]
                self.assertTrue(listing_pages == [True] + [False] * (len(found) - 1),
                                "not on page one only")
        self.assertTrue(pages == {True: 2, False: 1}, "the résumé is not two pages")


if __name__ == "__main__":
    unittest.main()
