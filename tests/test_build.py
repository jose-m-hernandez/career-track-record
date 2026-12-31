"""Build sources and output refusal, using invented text and no browser."""

from contextlib import redirect_stderr
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from career_track_record import (application, build, chrome_print, claims, cli,  # noqa: E402
                                 config, parse, pdf_read, pdf_write, tables)


SOURCE = """\
# Mira Tern
Contact: mira@example.invalid

## Experience
### Monitor, Fen Library | 2022-01 – Present
- Organizes tools & supplies.

Writes the weekly schedule.
"""


class BuildSourceTest(unittest.TestCase):
    def test_default_html_matches_example_bytes(self):
        root = Path(__file__).resolve().parents[1]
        source = (root / "examples/build/resume.md").read_text(encoding="utf-8")
        expected = (root / "tests/fixtures/build-resume.html").read_bytes()
        self.assertEqual(build.render_html(build.parse_source(source)).encode("utf-8"), expected)

    def test_stylesheet_adds_classes_and_scopes_skills(self):
        source = SOURCE + "## SKILLS\n- Planning\nScheduling\n## Education\n- Certificate\n"
        css = ".date { color: navy; }"
        html = build.render_html(build.parse_source(source), stylesheet=css)
        self.assertIn("<style>\n" + build._STYLE + css + "\n</style>", html)
        for fragment in ('<h1 class="name">Mira Tern</h1>', '<p class="contacts">', '<span class="contact">',
                         '<h2 class="section">SKILLS</h2>',
                         '<h3 class="role">Monitor, <span class="date">Fen Library | '
                         '2022-01 – Present</span></h3>',
                         '<li class="bullet skills"><span class="mark">•</span> Planning</li>',
                         '<p class="paragraph skills">Scheduling</p>',
                         '<li class="bullet"><span class="mark">•</span> Certificate</li>'):
            self.assertIn(fragment, html)

    def test_uses_only_source_text_and_keeps_line_numbers(self):
        lines = build.parse_source(SOURCE)
        self.assertEqual([line.number for line in lines], [1, 2, 4, 5, 6, 8])
        self.assertEqual([line.kind for line in lines],
                         ["name", "contact", "section", "role", "bullet", "paragraph"])
        html = build.render_html(lines)
        self.assertIn("<li>\u2022 Organizes tools &amp; supplies.</li>", html)
        self.assertNotIn("Contact:", html)
        self.assertLess(html.index("<h3>"), html.index("<li>"))

    def test_unsupported_syntax_points_to_the_source_line(self):
        for text in ("![alt](https://example.invalid/image)", "<script>alert(1)</script>",
                     "```", "---", "**bold**", "  - nested", "1. numbered", "| cell |",
                     "### Role | 2022-17", "A line\nAnother line"):
            with self.subTest(text=text):
                number = 9 if "\n" in text else 8
                with self.assertRaisesRegex(build.BuildError, "line %d:" % number):
                    build.parse_source(SOURCE.replace("Writes the weekly schedule.", text))


    def test_a_contact_line_may_open_with_a_phone_plus(self):
        contact = "Contact: mira@example.invalid"
        for value in ("+1 503 555 0100", "+(1) 503 555 0100", "+15035550100"):
            with self.subTest(value=value):
                lines = build.parse_source(SOURCE.replace(contact, "Contact: " + value))
                self.assertEqual((lines[1].kind, lines[1].text), ("contact", value))
                self.assertIn(value, build.render_html(lines))
        for value in ("+ item", "+", "+x", "#x", "- x"):
            with self.subTest(value=value):
                with self.assertRaisesRegex(build.BuildError, "line 2:"):
                    build.parse_source(SOURCE.replace(contact, "Contact: " + value))
        with self.assertRaisesRegex(build.BuildError, "line 8:"):
            build.parse_source(SOURCE.replace("Writes the weekly schedule.", "+15035550100"))

    def test_a_bar_outside_a_role_line_names_its_cause(self):
        cases = (
            (SOURCE.replace("Contact: mira@example.invalid",
                            "Contact: mira@example.invalid | +1 555 0100"),
             'line 2: unsupported Markdown syntax: a Contact: line cannot hold "|"; put each '
             'detail on its own Contact: line'),
            (SOURCE.replace("Organizes tools & supplies.", "Organizes tools | supplies."),
             'line 6: unsupported Markdown syntax: "|" is only allowed in a ### role line or '
             'a Title: line'),
        )
        for text, message in cases:
            with self.subTest(message=message):
                with self.assertRaises(build.BuildError) as caught:
                    build.parse_source(text)
                self.assertEqual(str(caught.exception), message)
                self.assertNotIn("Organizes", str(caught.exception))
                self.assertNotIn("555", str(caught.exception))

    def test_claims_use_approval_status_and_original_line_numbers(self):
        with tempfile.TemporaryDirectory() as folder:
            approved = Path(folder) / "claims-list.txt"
            approved.write_text("approved\torganizes tools & supplies\n"
                                "proposed\tWrites the weekly schedule.\n", encoding="utf-8")
            lines = [(line.number, line.text) for line in build.parse_source(SOURCE)
                     if line.kind in ("bullet", "paragraph", "role")]
            findings = claims.check_source_lines(approved, lines)
        self.assertEqual([(number, reason) for number, reason, _ in findings],
                         [(5, "unlisted"), (8, "proposed, entry #2")])


TITLED = SOURCE.replace("# Mira Tern\n", "# Mira Tern\nTitle: Fen Monitor | Records\n")


class TitleLineTest(unittest.TestCase):
    def test_title_with_a_pipe_builds_and_reads_back_above_the_contacts(self):
        lines = build.parse_source(TITLED)
        self.assertEqual([line.kind for line in lines][:3], ["name", "title", "contact"])
        self.assertEqual(lines[1].text, "Fen Monitor | Records")
        page = pdf_read.text(build.render_pdf(lines))
        self.assertLess(page.index("Mira Tern"), page.index("Fen Monitor | Records"))
        self.assertLess(page.index("Fen Monitor | Records"), page.index("mira@example.invalid"))
        markup = build.render_html(lines)
        self.assertLess(markup.index("<header>"), markup.index('<p class="title">Fen Monitor'))
        self.assertLess(markup.index('<p class="title">'), markup.index('<span class="contact">mira@'))
        self.assertLess(markup.index('<span class="contact">mira@'), markup.index("</header>"))
        self.assertIn(".title {", markup)
        self.assertNotIn(".title", build.render_html(build.parse_source(SOURCE)))

    def test_a_person_stylesheet_comes_after_the_title_rule(self):
        css = ".title { color: navy; }"
        markup = build.render_html(build.parse_source(TITLED), stylesheet=css)
        self.assertIn('<p class="title">Fen Monitor | Records</p>', markup)
        self.assertLess(markup.index(".title { font-size"), markup.index(css))

    def test_a_title_line_is_only_allowed_once_directly_after_the_name(self):
        second = TITLED.replace("Records\n", "Records\nTitle: Second\n")
        after_contact = SOURCE.replace("example.invalid\n", "example.invalid\nTitle: Late\n")
        in_body = SOURCE.replace("Writes the weekly schedule.", "Title: Late")
        for text, number in ((second, 3), (after_contact, 3), (in_body, 8)):
            with self.subTest(number=number):
                with self.assertRaisesRegex(build.BuildError, "line %d: put one Title: line "
                                            "directly after the name" % number) as caught:
                    build.parse_source(text)
                self.assertNotIn("Late", str(caught.exception))
                self.assertNotIn("Second", str(caught.exception))

    def test_a_bare_line_above_a_contact_line_says_how_a_job_title_starts(self):
        hint = "; a job title directly under the name starts \"Title: \""
        mail = "Contact: mira@example.invalid\n"
        for text, message in (
                ("# Mira Tern\nMonitor\n" + mail, "line 2: add a Contact: line before the body"),
                ("# Mira Tern\n" + mail + "\nMonitor\n\n" + mail,
                 "line 6: put contact lines directly after the name")):
            with self.subTest(message=message):
                with self.assertRaises(build.BuildError) as caught:
                    build.parse_source(text)
                self.assertEqual(str(caught.exception), message + hint)
        with self.assertRaises(build.BuildError) as caught:
            build.parse_source("# Mira Tern\n" + mail + "\n## Experience\n\n" + mail)
        self.assertNotIn("Title:", str(caught.exception))

    def test_a_title_line_follows_the_other_text_rules(self):
        for value in ("**Monitor**", "[Monitor](https://example.invalid)", "# Monitor"):
            with self.subTest(value=value):
                with self.assertRaisesRegex(build.BuildError, "line 2: unsupported"):
                    build.parse_source(TITLED.replace("Fen Monitor | Records", value))
        with self.assertRaisesRegex(build.BuildError, "line 2: add a Contact:"):
            build.parse_source("# Mira Tern\nTitle: Monitor\n")
        with self.assertRaisesRegex(build.BuildError, "line 1: start with # Name"):
            build.parse_source("Title: Monitor\n# Mira Tern\n")

    def test_build_reports_a_title_line_the_claims_list_has_not_approved(self):
        with tempfile.TemporaryDirectory() as folder:
            record, settings = Path(folder) / "record", {"CTR_CONFIG_DIR": folder + "/settings"}
            record.mkdir()
            config.write_config(str(record), settings)
            (record / "claims-list.txt").write_text(
                "approved\torganizes tools & supplies\n", encoding="utf-8")
            source = Path(folder) / "page.md"
            source.write_text(TITLED, encoding="utf-8")
            result = build.run(source=source, out=Path(folder) / "page.pdf", max_pages="1",
                               force=False, environ=settings)
        self.assertIn("line 2: unlisted: Fen Monitor | Records", result.text, result.error)

    def test_the_claim_check_reads_every_title_line(self):
        with tempfile.TemporaryDirectory() as record:
            def asked(text, document):
                lines = build.parse_source(text)
                return [row[0] for row in application.claim_check(record, lines, document)]

            self.assertEqual(asked(TITLED, "resume"), [2, 6, 7, 9])
            figure = TITLED.replace("Fen Monitor | Records", "Monitor with 12 fens")
            self.assertEqual(asked(figure, "resume"), [2, 6, 7, 9])
            letter = ("# Mira Tern\nTitle: Fen Monitor | Records\n"
                      "Contact: mira@example.invalid\n\nDecember 14, 2026\n\nDear Team,\n\n"
                      "I keep the fen records.\n")
            self.assertEqual(asked(letter, "letter"), [2, 9])

    def test_finish_checks_pass_on_a_pdf_with_a_title_line(self):
        lines = build.parse_source(TITLED)
        with tempfile.TemporaryDirectory() as folder:
            pdf = os.path.join(folder, "page.pdf")
            Path(pdf).write_bytes(build.render_pdf(lines, version_id="v1-abc"))
            checks = application._check_final(pdf, lines, "v1-abc", 1)
        self.assertEqual([name for name, ok, _detail in checks if not ok], [], checks)


HEADED = """\
# Mira Tern
Contact: mira@example.invalid

## Experience
- Organizes tools & supplies.
"""


class HeadingClaimsTest(unittest.TestCase):
    """A name or ## heading needs approval only when it holds a figure or a first-person
    sentence; a year or a year range is not a figure."""

    def built(self, page, *approved, refused=()):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "config.json").write_text(
                json.dumps({"config-version": 1, "record-folder": folder}), encoding="utf-8")
            (Path(folder) / "claims-list.txt").write_text(
                "".join("approved\t%s\n" % text for text in approved)
                + "".join("refused\t%s\n" % text for text in refused), encoding="utf-8")
            source = Path(folder) / "page.md"
            source.write_text(page, encoding="utf-8")
            return build.run(source=source, out=Path(folder) / "page.pdf", max_pages=None,
                             force=False, environ={"CTR_CONFIG_DIR": folder})

    def assert_reported(self, page, *findings):
        result = self.built(page, "Organizes tools & supplies.")
        self.assertEqual(result.exit_code, 1, result.text + result.error)
        for finding in findings:
            self.assertIn("\n  line " + finding, result.text)

    def test_an_unapproved_name_and_plain_headings_pass(self):
        page = "# Mira Tern\nContact: mira@example.invalid\n" + "".join(
            "\n## %s\n- Organizes tools & supplies.\n" % heading
            for heading in ("Summary", "Experience", "Skills", "Education"))
        result = self.built(page, "Organizes tools & supplies.")
        self.assertEqual(result.exit_code, 0, result.text + result.error)
        self.assertIn("claims: OK", result.text)

    def test_the_next_step_says_to_reword_what_you_refused(self):
        result = self.built(HEADED, refused=("Organizes tools & supplies.",))
        self.assertEqual(result.exit_code, 1, result.text + result.error)
        self.assertIn("\nNext: reword or remove each sentence you refused.\n", result.text)
        self.assertNotIn("approve --proposals", result.text)
        result = self.built(HEADED + "- Keeps the fen records.\n",
                            refused=("Organizes tools & supplies.",))
        self.assertIn("\nNext: reword or remove each sentence you refused. For any other line, "
                      "approve it with track-record approve --proposals FILE, which lists it",
                      result.text)

    def test_a_refused_heading_is_reported_though_it_holds_no_claim(self):
        # A refused sentence is refused wherever it sits, here in a heading that holds no claim.
        page = "# Mira Tern\nContact: mira@example.invalid\n\n## Experience\n" \
               "- Organizes tools & supplies.\n"
        result = self.built(page, "Organizes tools & supplies.", refused=("Experience",))
        self.assertEqual(result.exit_code, 1, result.text + result.error)
        self.assertIn("\n  line 4: refused", result.text)

    def test_a_refused_contact_line_is_reported_though_it_is_contact_details(self):
        # Storage spec, revision 17 (W144 item 4): a contact line of contact items is not read for
        # approval, but a refused sentence that is the whole line is reported. build stores the
        # line's text without its "Contact: " marker.
        page = "# Mira Tern\nContact: mira@example.invalid\n\n## Experience\n" \
               "- Organizes tools & supplies.\n"
        result = self.built(page, "Organizes tools & supplies.", refused=("mira@example.invalid",))
        self.assertEqual(result.exit_code, 1, result.text + result.error)
        self.assertIn("\n  line 2: refused", result.text)

    def test_a_heading_with_a_figure_is_reported(self):
        self.assert_reported(HEADED.replace("Experience", "Led 40 people"),
                             "4: unlisted: Led 40 people")

    def test_a_heading_in_the_first_person_is_reported(self):
        self.assert_reported(HEADED.replace("Experience", "How we ship"),
                             "4: unlisted: How we ship")

    def test_a_name_line_that_makes_a_claim_is_reported(self):
        for name in ("Mira Tern, 40 hires", "I am Mira Tern"):
            with self.subTest(name=name):
                self.assert_reported(HEADED.replace("Mira Tern", name), "1: unlisted: " + name)

    def test_a_year_range_in_a_heading_is_not_a_figure(self):
        # The name is approved, so the heading is the one line that could fail the page.
        result = self.built(HEADED.replace("Experience", "Acme, 2019-2023"),
                            "Mira Tern", "Organizes tools & supplies.")
        self.assertEqual(result.exit_code, 0, result.text + result.error)
        self.assertIn("claims: OK", result.text)

    def test_a_year_range_after_a_comma_with_no_space_is_not_a_figure(self):
        result = self.built(HEADED.replace("Experience", "Acme,2019-2023"),
                            "Mira Tern", "Organizes tools & supplies.")
        self.assertEqual(result.exit_code, 0, result.text + result.error)
        self.assertIn("claims: OK", result.text)

    def test_a_number_with_a_thousands_comma_that_looks_like_a_year_is_reported(self):
        self.assert_reported(HEADED.replace("Experience", "Acme 1,2019"),
                             "4: unlisted: Acme 1,2019")

    # Known limit: a count such as "2000+ customers" or "2000 SQL queries" is read as a year.
    def test_a_count_that_looks_like_a_year_is_reported(self):
        for heading in ("Supported 2000 customers", "Acme, 2019-2023 remote"):
            with self.subTest(heading=heading):
                self.assert_reported(HEADED.replace("Experience", heading),
                                     "4: unlisted: " + heading)

    def test_a_year_range_written_with_a_word_is_not_a_figure(self):
        # The word sits straight after a year, where any other lower-case word would make it
        # a count.
        for dates in ("2019 to 2023", "2019 through 2023", "2019 until 2023", "2019 and 2023",
                      "2019 or 2023", "2019 present"):
            with self.subTest(dates=dates):
                page = HEADED.replace("Experience", "Acme, " + dates)
                self.assertFalse(application.holds_claim(build.parse_source(page)[2]))

    def test_a_year_before_a_hyphenated_word_is_reported(self):
        for heading in ("Closed 2000 to-do items", "Sold 2000 and-up seats",
                        "Wrote 2000 or-gate tests", "Built 2000 present-day tools"):
            with self.subTest(heading=heading):
                page = HEADED.replace("Experience", heading)
                self.assertTrue(application.holds_claim(build.parse_source(page)[2]))

    def test_an_unapproved_role_line_and_bullet_are_still_reported(self):
        page = HEADED.replace("- Organizes tools & supplies.",
                              "### Monitor, Fen Library | 2022-01 – Present\n- Kept records.")
        self.assert_reported(page, "5: unlisted: Monitor, Fen Library",
                             "6: unlisted: Kept records")


class MonthNameDateTest(unittest.TestCase):
    def role(self, dates):
        return SOURCE.replace("2022-01 – Present", dates)

    def test_a_role_date_takes_a_three_letter_month_name(self):
        for dates in ("Mar 2011 – Apr 2014", "Mar 2011 – Present", "Mar 2011", "Mar 2011 - 2014",
                      "2011 – Dec 2014", "2011-03 – Jan 2014"):
            with self.subTest(dates=dates):
                lines = build.parse_source(self.role(dates))
                self.assertEqual(lines[3].text, "Monitor, Fen Library | " + dates)
                self.assertIn(dates, pdf_read.text(build.render_pdf(lines)))
        for month in "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split():
            with self.subTest(month=month):
                build.parse_source(self.role(month + " 2011"))

    def test_other_month_spellings_are_refused_without_the_text(self):
        for dates in ("March 2011", "mar 2011", "MAR 2011", "Sept 2011", "Mar. 2011",
                      "Mar 11", "Mar  2011", "Mar 2011 – april 2014", "Present"):
            with self.subTest(dates=dates):
                with self.assertRaisesRegex(build.BuildError, "line 5: use ### Role") as caught:
                    build.parse_source(self.role(dates))
                self.assertNotIn("Fen Library", str(caught.exception))


class ToRangeHintTest(unittest.TestCase):
    PLAIN = "line 5: use ### Role | YYYY, YYYY-MM, Mon YYYY or a date range"
    HINTED = PLAIN + "; write a date range with \" - \", not \"to\""

    def refusal(self, role):
        source = SOURCE.replace("Monitor, Fen Library | 2022-01 – Present", role)
        with self.assertRaises(build.BuildError) as caught:
            build.parse_source(source)
        return str(caught.exception)

    def test_a_range_written_with_to_is_named_in_the_refusal(self):
        # Red if the hint is dropped, "to" must be lower case, "Present" no longer ends a
        # range, one space only is allowed, or only the two-part role form is looked at.
        for role in ("Monitor | 2019 to 2023", "Monitor | 2019 to 2023 | Aide",
                     "Monitor | Mar 2011 TO Present", "Monitor | 2019-03 To Dec 2023 | Aide",
                     "Monitor | 2019  to  2023"):
            with self.subTest(role=role):
                self.assertEqual(self.refusal(role), self.HINTED)

    def test_a_refusal_with_no_to_range_is_worded_as_before(self):
        # Red if the hint is added to every refusal of a role line, or if a date is read out of
        # part of a longer number or word.
        for role in ("Monitor | sometime", "Monitor | sometime | Aide",
                     "Monitor | 12019 to 2023", "Monitor | 2019 to Presently"):
            with self.subTest(role=role):
                self.assertEqual(self.refusal(role), self.PLAIN)

    def test_the_word_to_in_a_title_draws_no_hint(self):
        # Red if "to" alone draws the hint, or if it needs a date on one side only.
        for role in ("Liaison to Council | sometime", "Monitor | sometime | Guide to 2020 Records",
                     "Monitor | sometime | Class of 2019 to Council"):
            with self.subTest(role=role):
                self.assertEqual(self.refusal(role), self.PLAIN)


class DeepHeadingRefusalTest(unittest.TestCase):
    DEEP = ('line 8: unsupported Markdown syntax: a page has no "####" heading; write a role '
            'line as "### Role | dates", or remove the leading "#" marks')

    def refusal(self, line):
        source = SOURCE.replace("Writes the weekly schedule.", line)
        with self.assertRaises(build.BuildError) as caught:
            build.parse_source(source)
        return str(caught.exception)

    def test_a_line_of_four_or_more_marks_says_what_to_change(self):
        # Red if the message is dropped or reworded, quotes the line, is given only for exactly
        # four marks, or is checked after the "|" rule.
        for line in ("#### Clerk work", "#### Clerk, Fen Library, 2019 - 2021",
                     "#### Clerk | 2019 - 2021", "##### Highlights", "####  Clerk work"):
            with self.subTest(line=line):
                self.assertEqual(self.refusal(line), self.DEEP)

    def test_other_refused_lines_are_worded_as_before(self):
        # Red if the message is given to a line with no space after its marks, to marks that do
        # not open the line, or ahead of the indentation or one-space rules.
        cases = (
            ("  #### Clerk work", "line 8: indentation, trailing space or control character"),
            ("##  Clerk work", "line 8: use one space after the marker"),
            ("####Clerk work", "line 8: unsupported Markdown syntax"),
            ("- #### Clerk work", "line 8: unsupported Markdown syntax"),
            ("Clerk | #### work", 'line 8: unsupported Markdown syntax: "|" is only allowed in '
             'a ### role line or a Title: line'),
        )
        for line, message in cases:
            with self.subTest(line=line):
                self.assertEqual(self.refusal(line), message)


class LabelStaysWithItsBulletsTest(unittest.TestCase):
    """The built-in renderer's page breaks around a group label: a one-line paragraph above
    bullets. The filler count moves the label down the page one line at a time, so some count
    puts it at the foot. All text is invented."""

    COUNTS = range(20, 61)
    # A first bullet of one, two and three printed lines: the renderer never splits one.
    FIRST = tuple("Fixed the potting bench" + " and sharpened every pair of shears" * times
                  for times in (0, 3, 6))

    @staticmethod
    def place(count, *tail):
        """Lay out ``count`` filler bullets under a role, then ``tail``: {text: page}."""
        rows = [("name", "Robin Example"), ("contact", "robin@example.com"),
                ("section", "Experience"),
                ("role", "Gardener, Example Nursery | 2015-01 – 2020-01"),
                ("paragraph", "Plant Care")]
        rows += [("bullet", "Sorted seed trays for greenhouse row %d." % n)
                 for n in range(1, count + 1)]
        rows += tail
        pages = pdf_write.layout([(n, kind, text) for n, (kind, text) in enumerate(rows, 1)])
        return {piece.decode("cp1252"): number
                for number, page in enumerate(pages, 1) for _k, _x, _y, piece in page}

    @staticmethod
    def first_bullet_page(where):
        return next(page for text, page in where.items() if text.startswith("• Fixed"))

    def test_a_label_is_on_the_page_of_its_first_bullet(self):
        for lines, first in enumerate(self.FIRST, 1):
            for count in self.COUNTS:
                with self.subTest(lines=lines, count=count):
                    where = self.place(count, ("paragraph", "Tool Repair"), ("bullet", first),
                                       ("bullet", "Sharpened the shears."))
                    self.assertEqual(where["Tool Repair"], self.first_bullet_page(where))

    def test_a_role_above_a_label_is_on_that_page_too(self):
        role = "Helper, Example Orchard | 2012-01 – 2015-01"
        for lines, first in enumerate(self.FIRST, 1):
            for count in self.COUNTS:
                with self.subTest(lines=lines, count=count):
                    where = self.place(count, ("role", role), ("paragraph", "Tool Repair"),
                                       ("bullet", first), ("bullet", "Sharpened the shears."))
                    self.assertEqual((where[role], where["Tool Repair"]),
                                     (self.first_bullet_page(where),) * 2)

    # Known limit: a run of headings, label and first bullet taller than one page splits.
    def test_every_heading_above_a_label_is_on_that_page_too(self):
        short = "Helper, Example Orchard | 2012-01 – 2015-01"
        wrapped = "Helper" + " and keeper of the long orchard wall" * 3 + " | 2012-01 – 2015-01"
        for role in (short, wrapped):
            for lines, first in enumerate(self.FIRST, 1):
                for count in self.COUNTS:
                    with self.subTest(wrapped=role == wrapped, lines=lines, count=count):
                        where = self.place(count, ("section", "Volunteering"), ("role", role),
                                           ("paragraph", "Tool Repair"), ("bullet", first))
                        heads = [page for text, page in where.items()
                                 if text == "Volunteering" or text.startswith("Helper")
                                 or text.endswith("2015-01")]
                        self.assertEqual(len(heads), 3 if role == wrapped else 2)
                        self.assertEqual(set(heads + [where["Tool Repair"]]),
                                         {self.first_bullet_page(where)})

    def test_a_paragraph_of_two_lines_above_bullets_is_not_kept_with_them(self):
        # The control: only a one-line paragraph is a label. At one count this one has both
        # lines at a page foot and its bullet overleaf, label rule or not. It is one count
        # because the space before a paragraph that follows a bullet moves the two lines
        # down, so at the next count they cross to the next page together.
        first = "Looked after the tools " * 6
        second = "and kept each one in its place on the long wall."
        left_behind = []
        for count in self.COUNTS:
            where = self.place(count, ("paragraph", first + second),
                               ("bullet", "Fixed the potting bench."))
            ends = [page for text, page in where.items() if text.endswith("long wall.")]
            self.assertEqual(len(ends), 1)
            self.assertNotIn(first + second, where, "the paragraph did not wrap")
            if ends[0] < where["• Fixed the potting bench."]:
                left_behind.append(count)
        self.assertEqual(left_behind, [30])


class BuildOutputTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.out = Path(folder.name) / "document.pdf"
        self.html = self.out.with_suffix(".html")
        self.source = self.out.with_suffix(".md")
        self.source.write_text(SOURCE, encoding="utf-8")
        self.child_env = {"CTR_CONFIG_DIR": folder.name}

    def run_build(self, force=False):
        return build.run(source=self.source, out=self.out, max_pages="1", force=force,
                         environ=self.child_env, renderer="chrome")

    ARROW_SOURCE = "# Alex Example\nContact: alex@example.com\n- Cut load time from 8s → 3s\n"

    def test_builtin_prints_arrow_as_ascii(self):
        pdf = build.render_pdf(build.parse_source(self.ARROW_SOURCE))
        self.assertIn("Cut load time from 8s -> 3s", pdf_read.text(pdf))

    def test_builtin_names_unsupported_snowman(self):
        lines = build.parse_source(self.ARROW_SOURCE.replace("→", "☃"))
        with self.assertRaisesRegex(build.BuildError, "☃"):
            build.render_pdf(lines)

    def test_a_skipped_claims_check_says_how_to_turn_it_on(self):
        result = build.run(source=self.source, out=self.out, max_pages=None, force=False,
                           environ=self.child_env)
        self.assertIn("claims: skipped (no configured claims list)\n  to turn this check on, "
                      "name your record folder: track-record setup --folder YOUR-RECORD-FOLDER\n",
                      result.text)

    def test_builtin_reports_arrow_replacement(self):
        self.source.write_text(self.ARROW_SOURCE, encoding="utf-8")
        result = build.run(source=self.source, out=self.out, max_pages=None, force=False,
                           environ=self.child_env)
        self.assertIn('replaced 1 arrow with "->" on line 3', result.text.splitlines(),
                      result.error)

    def test_statement_sentence_only_where_the_folder_can_hold_one(self):
        folder = self.out.parent
        (folder / "config.json").write_text(
            json.dumps({"config-version": 1, "record-folder": str(folder)}), encoding="utf-8")
        claims_list = folder / "claims-list.txt"

        def built():
            result = build.run(source=self.source, out=self.out, max_pages=None, force=True,
                               environ=self.child_env)
            self.assertEqual(result.exit_code, 1, result.error)
            return result.text

        # No failing line is short, and the claims list is a text list, which can hold a
        # statement: the statement wording is the one that is true.
        claims_list.write_text("".join("approved\t%s\n" % text for text in (
            "Mira Tern", "mira@example.invalid", "Experience")), encoding="utf-8")
        text = built()
        self.assertIn("Next: approve a line", text)
        self.assertIn("or on a statement, when it is a whole line of a file under sources/answers/",
                      text)
        self.assertNotIn("cannot be proposed, except", text)
        # A layout 1 table has no statement columns, so it cannot hold one.
        claims_list.unlink()
        (folder / "record").mkdir()
        (folder / "layout.txt").write_text("record folder layout 1\n", encoding="utf-8")
        (folder / "record" / "claims.csv").write_bytes(tables.data(list(claims.LIST_COLUMNS), []))
        text = built()
        self.assertIn("a line under three words cannot be proposed", text)
        self.assertNotIn("statement", text)

    def test_a_long_failing_line_in_a_folder_that_holds_statements_names_the_statement(self):
        # No failing line is short ("Writes the weekly schedule." has four words), so only the
        # folder decides the wording: it can hold a statement, so the statement wording is true.
        folder = self.out.parent
        (folder / "config.json").write_text(
            json.dumps({"config-version": 1, "record-folder": str(folder)}), encoding="utf-8")
        claims_list = folder / "claims-list.txt"
        claims_list.write_text("".join("approved\t%s\n" % text for text in (
            "Mira Tern", "mira@example.invalid", "Experience",
            "Monitor, Fen Library | 2022-01 – Present", "Organizes tools & supplies.")),
            encoding="utf-8")
        result = build.run(source=self.source, out=self.out, max_pages=None, force=True,
                           environ=self.child_env)
        self.assertEqual(result.exit_code, 1, result.error)
        self.assertIn("claims: FAIL, source lines without approval", result.text)
        self.assertIn("Writes the weekly schedule.", result.text)
        self.assertIn("or on a statement, when it is a whole line of a file under sources/answers/",
                      result.text)
        self.assertNotIn("cannot be proposed, except", result.text)

    def test_claims_failure_names_the_next_step_once(self):
        folder = self.out.parent
        (folder / "config.json").write_text(
            json.dumps({"config-version": 1, "record-folder": str(folder)}), encoding="utf-8")
        claims_list = folder / "claims-list.txt"
        claims_list.write_text("approved\tOrganizes tools & supplies.\n", encoding="utf-8")
        next_step = ("Next: approve a line with track-record approve --proposals FILE, which "
                     "lists it, then the same command with --shown and --yes "
                     "(docs/guides/approve.md); a line under three words can be proposed only as "
                     "your Title: line, when a file under sources/ holds it as a Title: line, or "
                     "on a statement, when it is a whole line of a file under sources/answers/, "
                     "so reword any other into a longer line or drop it.")
        # The name and "Experience" are not checked, so add a short line that is.
        self.source.write_text(SOURCE + "- Kept records.\n", encoding="utf-8")
        result = build.run(source=self.source, out=self.out, max_pages=None, force=False,
                           environ=self.child_env)
        self.assertEqual(result.exit_code, 1, result.error)
        self.assertTrue(self.out.exists())
        self.assertIn("claims: FAIL, source lines without approval", result.text)
        self.assertEqual(result.text.count(next_step), 1, result.text)
        claims_list.write_text("".join("approved\t%s\n" % text for text in (
            "Mira Tern", "mira@example.invalid", "Experience",
            "Monitor, Fen Library | 2022-01 – Present", "Organizes tools & supplies.",
            "Writes the weekly schedule.", "Kept records.")), encoding="utf-8")
        result = build.run(source=self.source, out=self.out, max_pages=None, force=True,
                           environ=self.child_env)
        self.assertEqual(result.exit_code, 0, result.text + result.error)
        self.assertNotIn("Next:", result.text)

    def test_build_passes_no_source(self):
        said = "Built a well-known tool."
        self.source.write_text(SOURCE.replace("Writes the weekly schedule.", said),
                               encoding="utf-8")
        head = "Mira Tern\nmira@example.invalid\nExperience\nSkills\n"

        def read(_path, layout):
            return head + ("Built a well-\nknown tool.\n" if layout
                           else "Built a wellknown tool.\n")

        with patch.object(parse, "_read", side_effect=read):
            result = build.run(source=self.source, out=self.out, max_pages=None, force=False,
                               environ=self.child_env)
            self.assertIn('extracted text reads "wellknown" (finding)', result.text,
                          result.error)
            # The same PDF with that source would be cleared, so build did not pass it.
            _status, lines = parse.check_file(str(self.out), "Mira Tern", [], [], 1,
                                              source_raw=self.source.read_text(encoding="utf-8"))
        self.assertIn('(source has "well-known", not a finding)', "\n".join(lines))

    def test_a_written_pdf_with_a_failed_check_says_not_to_send_it(self):
        folder = self.out.parent
        (folder / "config.json").write_text(
            json.dumps({"config-version": 1, "record-folder": str(folder)}), encoding="utf-8")
        claims_list = folder / "claims-list.txt"
        claims_list.write_text("approved\tOrganizes tools & supplies.\n", encoding="utf-8")
        start = "Not passed: the PDF was written, but a check above "
        for force, again in ((False, "run the same command with --force, which replaces the PDF."),
                             (True, "run the same command again.")):
            with self.subTest(force=force):
                result = build.run(source=self.source, out=self.out, max_pages=None, force=force,
                                   environ=self.child_env)
                self.assertEqual(result.exit_code, 1, result.error)
                self.assertEqual(result.text.splitlines()[-1],
                                 start + "found a problem, so do not send it yet. Fix what it "
                                 "reports, then " + again)
        claims_list.unlink()
        claims_list.mkdir()
        result = build.run(source=self.source, out=self.out, max_pages=None, force=True,
                           environ=self.child_env)
        self.assertEqual(result.exit_code, 2, result.error)
        self.assertEqual(result.text.splitlines()[-1],
                         start + "could not run, so do not send it yet. Fix what it reports, "
                         "then run the same command again.")
        claims_list.rmdir()
        result = build.run(source=self.source, out=self.out, max_pages=None, force=True,
                           environ=self.child_env)
        self.assertEqual(result.exit_code, 0, result.text + result.error)
        self.assertNotIn("Not passed", result.text)

    def test_styled_build_still_checks_the_pdf(self):
        css = ".date { color: navy; }"

        def print_pdf(html, pdf, _environ):
            markup = html.read_text(encoding="utf-8")
            self.assertIn(css, markup)
            self.assertIn('<meta http-equiv="Content-Security-Policy" '
                          'content="default-src \'none\'; style-src \'unsafe-inline\'">',
                          markup.splitlines())
            pdf.write_bytes(build.render_pdf(build.parse_source(SOURCE)))

        for name in ("style.css", "STYLE.CSS"):
            with self.subTest(name=name):
                path = self.source.with_name(name)
                path.write_text(css, encoding="utf-8")
                with patch.object(chrome_print, "print_pdf", side_effect=print_pdf):
                    result = build.run(source=self.source, out=self.out, max_pages="1", force=False,
                                       environ=self.child_env, renderer="chrome", stylesheet=path)
                self.assertEqual(result.exit_code, 0, result.error + result.text)
                self.assertIn("parse:\n", result.text)
                self.assertIn("page-budget:\n", result.text)
                self.out.unlink()
                path.unlink()

    def test_stylesheet_needs_chrome(self):
        error = io.StringIO()
        with redirect_stderr(error):
            code = cli.main(["build", str(self.source), "--out", str(self.out),
                             "--stylesheet", "custom.css"], environ=self.child_env)
        self.assertEqual(code, 2)
        self.assertIn("--stylesheet needs --renderer chrome", error.getvalue())

    def test_bad_stylesheet_reports_only_the_reason(self):
        path = self.source.with_suffix(".css")
        for data, reason in ((b"@ImPoRt", "@import"), (b"URL(", "url("), (b"<", "<"),
                             (b"Expression(", "expression("), (b"\x00", "NUL"),
                             (b"\xff", "UTF-8"), (b" " * 65536, "64 KiB")):
            with self.subTest(reason=reason):
                path.write_bytes(data + b" private-example")
                self.assert_stylesheet_refused(path, reason)

    def assert_stylesheet_refused(self, path, reason):
        error = io.StringIO()
        with patch.object(chrome_print, "print_pdf") as browser, redirect_stderr(error):
            code = cli.main(["build", str(self.source), "--out", str(self.out),
                             "--renderer", "chrome", "--stylesheet", str(path)],
                            environ=self.child_env)
        self.assertEqual(code, 2)
        self.assertIn(reason, error.getvalue())
        self.assertNotIn("private-example", error.getvalue())
        browser.assert_not_called()

    def test_stylesheet_needs_css_suffix(self):
        path = self.source.with_name("style.txt")
        path.write_bytes(b"private-example")
        self.assert_stylesheet_refused(path, "stylesheet needs a .css file name")

    def test_stylesheet_refuses_credential_target(self):
        target = self.source.with_name("SeCrEt-notes.css")
        target.write_bytes(b"private-example")
        link = self.source.with_name("style.css")
        link.symlink_to(target)
        self.assert_stylesheet_refused(link, "stylesheet name looks like a credential")

    def test_stylesheet_refuses_credential_link_name(self):
        target = self.source.with_name("style.css")
        target.write_bytes(b"private-example")
        link = self.source.with_name("my-TOKEN.css")
        link.symlink_to(target)
        self.assert_stylesheet_refused(link, "stylesheet name looks like a credential")

    def test_stylesheet_target_needs_css_suffix(self):
        target = self.source.with_name("notes.txt")
        target.write_bytes(b"private-example")
        link = self.source.with_name("style.css")
        link.symlink_to(target)
        self.assert_stylesheet_refused(link, "stylesheet needs a .css file name")

    def test_stylesheet_refuses_fifo(self):
        path = self.source.with_name("x.css")
        os.mkfifo(path)
        self.assert_stylesheet_refused(path, "stylesheet is not a regular file")

    def test_refuses_existing_pdf_or_html_before_starting_chrome(self):
        for path in (self.out, self.html):
            with self.subTest(path=path), patch.object(chrome_print, "print_pdf") as browser:
                path.write_bytes(b"keep")
                result = self.run_build()
                self.assertEqual(result.exit_code, 2)
                self.assertIn("already exists", result.error)
                self.assertEqual(path.read_bytes(), b"keep")
                browser.assert_not_called()
                path.unlink()

    def test_refuses_an_output_created_while_chrome_is_printing(self):
        def print_pdf(_html, pdf, _environ):
            self.out.write_bytes(b"concurrent")
            pdf.write_bytes(b"%PDF-new")

        with patch.object(chrome_print, "print_pdf", side_effect=print_pdf):
            result = self.run_build()
        self.assertEqual(result.exit_code, 2)
        self.assertEqual(self.out.read_bytes(), b"concurrent")

    def test_force_cannot_replace_the_source_through_a_hard_link(self):
        os.link(self.source, self.html)
        result = self.run_build(force=True)
        self.assertEqual(result.exit_code, 2)
        self.assertIn("is the source file", result.error)
        self.assertEqual(self.source.read_text(encoding="utf-8"), SOURCE)

    def test_browser_failure_saves_html_and_preserves_the_old_pdf(self):
        self.out.write_bytes(b"old")
        self.html.write_bytes(b"old fallback")
        with patch.object(chrome_print, "print_pdf",
                          side_effect=chrome_print.PrintError("no browser")):
            result = self.run_build(force=True)
        self.assertEqual(result.exit_code, 2)
        self.assertIn("cannot run: no browser", result.error)
        self.assertIn("page-budget: skipped", result.text)
        self.assertEqual(self.out.read_bytes(), b"old")
        self.assertIn("<h1>Mira Tern</h1>", self.html.read_text(encoding="utf-8"))
        self.assertEqual(self.source.read_text(encoding="utf-8"), SOURCE)


class MissingSourceTest(unittest.TestCase):
    def test_a_source_that_is_not_there_is_named(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "nope.md"
            result = build.run(source=source, out=Path(folder) / "n.pdf", max_pages=None,
                               force=False, environ={"CTR_CONFIG_DIR": folder})
        self.assertEqual(result.exit_code, 2, result.text)
        self.assertEqual(result.error, "cannot run: cannot find %s; check the name and the folder"
                         % source)

class ContactPlaceholderTest(unittest.TestCase):
    def test_the_placeholder_line_is_not_counted_as_a_found_contact(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "p.md"
            source.write_text("# Rowan Ilsley\nContact: your email and phone\n"
                              "Contact: rowan@example.com\n\n## Experience\n\n"
                              "- Filed records for three offices.\n", encoding="utf-8")
            result = build.run(source=source, out=Path(folder) / "p.pdf", max_pages=None,
                               force=False, environ={"CTR_CONFIG_DIR": folder})
        self.assertEqual(result.exit_code, 0, result.text + result.error)
        self.assertIn('contact "rowan@example.com": page 1', result.text)
        self.assertNotIn('contact "your email and phone"', result.text)

if __name__ == "__main__":
    unittest.main()
