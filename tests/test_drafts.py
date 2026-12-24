"""Tests for ``track-record drafts``: the known answers, each rule's planted fault, the sha256
of a version and the self-test. Every draft file, version and note here is invented.

The known answers are section 10 of docs/specs/drafts.md, read from the spec file itself.
Tests of section 10 are named ``test_10_`` and quote the bullet they cover. A test that needs a
file name as printed copies the fixtures into a temporary folder and works from there. The
sentinel check and the traceback check of ``RecordCase.tearDown`` apply to every run these
tests make. Invisible and control characters are written with chr(), never raw.
"""

import hashlib
import html
import os
import re
import shutil
import sys
import types
import unittest
import unittest.mock

from tests import test_record_check as base

ROOT = base.ROOT
SPEC = os.path.join(ROOT, "docs", "specs", "drafts.md")
FIXTURES = os.path.join(ROOT, "tests", "fixtures", "drafts")

from career_track_record import cli, drafts  # noqa: E402

NAMES = ("letter.txt", "letter-before.txt", "letter-edited.txt")
NO_EARLIER = "no earlier copy given"
NO_EARLIER_LINE = ("no earlier copy given: not checked that the file only grew at its end; "
                   "--earlier COPY checks that\n")
V3_SHA = "e9db1dc84b01be6dbafe216e3dd033b3ecb1c83db3143a2925d3381348bfe6b8"
OK_LINE = ("OK    letter.txt: versions 3, parents resolved 3, results 1, run folders found 1, "
           "send entries 1; send copy v3; earlier copy 259 bytes, file 600 bytes")
FAIL_EDITED = ("FAIL  letter-edited.txt: versions 2, parents resolved 2, results 1, run folders "
               "found 1, send entries 0; faults 1; earlier copy 259 bytes, file 359 bytes\n"
               "letter-edited.txt:10: differs from the earlier copy\n")


def text_of(name):
    return base.read(os.path.join(FIXTURES, name))


def lines_of(text):
    """The lines of a text whose every line ends with LF."""
    return text.split("\n")[:-1]


def joined(lines):
    return "\n".join(lines) + "\n"


def counts(v, p, r, f, s):
    return ("versions %d, parents resolved %d, results %d, run folders found %d, "
            "send entries %d" % (v, p, r, f, s))


def fail(name, c, faults, earlier=NO_EARLIER):
    return "FAIL  %s: %s; faults %d; %s\n" % (name, c, faults, earlier)


def finding_lines(name, found):
    return "".join("%s:%d: %s\n" % (name, line, text) if line is not None
                   else "%s: %s\n" % (name, text) for line, text in found)


def digests(text):
    """{id: sha256 of the version's bytes} for the accepted versions of a draft file's text."""
    draft = drafts.read_draft(drafts.split_lines(text))
    return dict((s.ident, hashlib.sha256(drafts.version_bytes(s)).hexdigest())
                for s in draft.accepted() if s.kind == "version")


def version(ident, parent="none", date="2026-01-01", change="first", text="Words.\n",
            extra=""):
    return ("## %s\nparent: %s\ndate: %s\nchange: %s\n%stext:\n%s"
            % (ident, parent, date, change, extra, text))


def entry(kind, ident, date="2026-01-01", extra=""):
    return "## %s\nversion: %s\ndate: %s\n%s" % (kind, ident, date, extra)


class DraftsCase(base.RecordCase):
    def work(self, files=NAMES):
        """A temporary folder, with the fixtures copied into it and its run folder made, that
        this test works from."""
        folder = self.folder()
        for name in files:
            shutil.copy(os.path.join(FIXTURES, name), folder.path(name))
        os.makedirs(folder.path("runs/panel-01"))
        old = os.getcwd()
        os.chdir(folder.dir)
        self.addCleanup(os.chdir, old)
        return folder

    def check(self, *args):
        return self.cli(["drafts", "check"] + list(args))

    def why_work(self):
        """As work(), with the why example of revision 3 copied in too."""
        folder = self.work()
        shutil.copy(os.path.join(FIXTURES, "letter-why.txt"), folder.path("letter-why.txt"))
        return folder

    def extract(self, *args):
        return self.cli(["drafts", "extract"] + list(args))

    def planted(self, lines, c, found, earlier=None, name="letter.txt"):
        """Write ``lines`` as letter.txt, check it, and expect the FAIL line and findings."""
        folder = self.work()
        folder.put(name, joined(lines))
        args = [name] if earlier is None else [name, "--earlier", earlier]
        code, out, err = self.check(*args)
        shown = NO_EARLIER if earlier is None else None
        if shown is None:
            data = folder.path(earlier)
            with open(data, "rb") as handle:
                before = len(handle.read())
            with open(folder.path(name), "rb") as handle:
                now = len(handle.read())
            shown = "earlier copy %d bytes, file %d bytes" % (before, now)
        self.assertEqual((code, err), (1, ""))
        self.assertEqual(out, fail(name, c, len(found), shown) + finding_lines(name, found))
        return folder


class FixtureTest(DraftsCase):
    def test_10_the_fixtures_are_the_specs_block_and_cuts(self):
        """The fixtures are invented: a letter to Example Corp in three versions."""
        spec = base.read(SPEC)
        block = base.fenced_after(spec, "`letter.txt`:")
        letter = lines_of(block)
        self.assertEqual(text_of("letter.txt"), block)
        self.assertEqual(text_of("letter-before.txt"), joined(letter[:17]))
        middle = ["## result", "version: v1", "date: 2026-03-03", "run: runs/panel-01",
                  "note: two readers found the opening slow", ""]
        self.assertEqual(text_of("letter-edited.txt"), joined(letter[:9] + middle + letter[9:17]))

    def test_10_the_fixtures_have_the_specs_sizes_and_line_counts(self):
        """Every line ends with LF, so the file is 37 lines and 600 bytes."""
        for name, lines, size in (("letter.txt", 37, 600), ("letter-before.txt", 17, 259),
                                  ("letter-edited.txt", 23, 359)):
            with self.subTest(name):
                with open(os.path.join(FIXTURES, name), "rb") as handle:
                    data = handle.read()
                self.assertEqual((data.count(b"\n"), len(data)), (lines, size))
                self.assertFalse(data.endswith(b"\n\n"))

    def test_10_the_specs_sha256_is_the_value_on_v3s_line(self):
        """Its sha256 is the value on v3's `sha256:` line."""
        self.assertIn("sha256: " + V3_SHA + "\n", text_of("letter.txt"))
        self.assertEqual(digests(text_of("letter.txt"))["v3"], V3_SHA)


class KnownAnswerTest(DraftsCase):
    def test_10_k1_check_with_an_earlier_copy_is_ok(self):
        """`drafts check letter.txt --earlier letter-before.txt` writes the line below and
        exits 0."""
        self.work()
        self.assertEqual(self.check("letter.txt", "--earlier", "letter-before.txt"),
                         (0, OK_LINE + "\n", ""))
        spec = base.fenced_after(base.read(SPEC), "writes the line below and exits `0`:")
        self.assertEqual(spec, OK_LINE + "\n")

    def test_10_k2_without_an_earlier_copy_the_line_says_so(self):
        """Without `--earlier`, the line ends `send copy v3; no earlier copy given`."""
        self.work()
        code, out, err = self.check("letter.txt")
        self.assertEqual((code, err), (0, ""))
        self.assertTrue(out.endswith("; send copy v3; no earlier copy given\n"))
        self.assertEqual(out.count("\n"), 1)

    def test_10_k3_an_edited_file_fails(self):
        """`drafts check letter-edited.txt --earlier letter-before.txt` writes these lines and
        exits 1."""
        self.work()
        self.assertEqual(self.check("letter-edited.txt", "--earlier", "letter-before.txt"),
                         (1, FAIL_EDITED, ""))
        spec = base.fenced_after(base.read(SPEC), "writes these lines and exits `1`:")
        self.assertEqual(spec, FAIL_EDITED)

    def test_10_k4_extract_with_an_earlier_copy_writes_the_bytes_only(self):
        """`drafts extract letter.txt v3 --out v3.txt --earlier letter-before.txt` writes the
        66 bytes of v3's text to `v3.txt`; it writes nothing to standard output or standard
        error, and exits 0."""
        folder = self.work()
        self.assertEqual(self.extract("letter.txt", "v3", "--out", "v3.txt", "--earlier",
                                      "letter-before.txt"), (0, "", ""))
        with open(folder.path("v3.txt"), "rb") as handle:
            data = handle.read()
        self.assertEqual(len(data), 66)
        self.assertEqual(hashlib.sha256(data).hexdigest(), V3_SHA)

    def test_the_no_earlier_copy_line_says_what_was_not_checked(self):
        self.work()
        self.assertEqual(self.extract("letter.txt", "v3", "--out", "v3.txt"),
                         (0, "", "no earlier copy given: not checked that the file only grew a"
                          "t its end; --earlier COPY checks that\n"))

    def test_10_k5_extract_without_an_earlier_copy_says_rule_8_was_not_applied(self):
        """Without `--earlier`, it writes the same bytes, writes the no-earlier-copy line to
        standard error, and exits 0."""
        folder = self.work()
        self.assertEqual(self.extract("letter.txt", "v3", "--out", "v3.txt"),
                         (0, "", NO_EARLIER_LINE))
        with open(folder.path("v3.txt"), "rb") as handle:
            self.assertEqual(hashlib.sha256(handle.read()).hexdigest(), V3_SHA)

    def test_10_k6_extract_from_an_edited_file_writes_no_file(self):
        """`drafts extract letter-edited.txt v2 --out v2.txt --earlier letter-before.txt`
        writes no file, writes the two lines above to standard error and exits 1."""
        folder = self.work()
        self.assertEqual(self.extract("letter-edited.txt", "v2", "--out", "v2.txt", "--earlier",
                                      "letter-before.txt"), (1, "", FAIL_EDITED))
        self.assertFalse(os.path.lexists(folder.path("v2.txt")))

    def test_10_k7_facts_only_leaves_out_headings_contact_and_blanks_but_never_a_bullet(self):
        """`drafts extract draft.txt v1 --out facts.txt --facts-only` writes the heading, the
        `Contact:` line and the blank line out of v1's text, and keeps both bullets, one of
        which starts with `Contact:` after its dash; it exits 0 with the no-earlier line."""
        folder = self.work()
        folder.put("draft.txt", "## v1\nparent: none\ndate: 2026-03-02\nchange: first\ntext:\n"
                   "# Iris Example\nContact: iris@example.com\n\n## Experience\n"
                   "- Contact: led the team\n- Ran the warehouse for a year.\n")
        self.assertEqual(self.extract("draft.txt", "v1", "--out", "facts.txt", "--facts-only"),
                         (0, "", NO_EARLIER_LINE + "--facts-only left out 3 lines: 6, 7, 9\n"))
        with open(folder.path("facts.txt"), "rb") as handle:
            self.assertEqual(handle.read(),
                             b"- Contact: led the team\n- Ran the warehouse for a year.\n")

    def test_10_facts_only_leaves_out_the_title_line_and_nothing_else_more(self):
        """A `Title: ` line is not a fact line; a bullet that holds `Title:` after its dash and
        every other line stay."""
        folder = self.work()
        folder.put("draft.txt", "## v1\nparent: none\ndate: 2026-03-02\nchange: first\ntext:\n"
                   "# Iris Example\nTitle: Warehouse Lead | Stock\nContact: iris@example.com\n\n"
                   "## Experience\n- Title: kept the loading dock\nTitles are reviewed yearly.\n"
                   "- Ran the warehouse for a year.\n")
        self.assertEqual(self.extract("draft.txt", "v1", "--out", "facts.txt", "--facts-only"),
                         (0, "", NO_EARLIER_LINE + "--facts-only left out 4 lines: 6, 7, 8, 10\n"))
        with open(folder.path("facts.txt"), "rb") as handle:
            self.assertEqual(handle.read(), b"- Title: kept the loading dock\n"
                                            b"Titles are reviewed yearly.\n"
                                            b"- Ran the warehouse for a year.\n")

    def test_10_the_known_answers_are_the_same_in_a_process_of_their_own(self):
        """A command run as a user runs it."""
        self.work()
        self.assertEqual(self.sub(["drafts", "check", "letter.txt", "--earlier",
                                   "letter-before.txt"]), (0, OK_LINE + "\n", ""))
        self.assertEqual(self.sub(["drafts", "check", "letter-edited.txt", "--earlier",
                                   "letter-before.txt"]), (1, FAIL_EDITED, ""))


SHIFT = "I ran the night shift at a warehouse for a year."
GUIDE_LINE = "I wrote the guide new staff still use."
CLOSE = "I would like to talk about the role with you."


class LetterFactsTest(DraftsCase):
    """``--facts-only`` on a letter: the date, greeting, sign-off and signed name are no claim.
    The letters and names here are invented."""

    def facts(self, text, left=""):
        """The lines ``extract --facts-only`` writes for a version whose text is ``text``. ``left``
        is the count and line numbers of the lines it leaves out (see LeftOutTest), or "" for none."""
        folder = self.work()
        folder.put("draft.txt", version("v1", text=text))
        expected = NO_EARLIER_LINE + ("--facts-only left out %s\n" % left if left else "")
        self.assertEqual(self.extract("draft.txt", "v1", "--out", "facts.txt", "--facts-only"),
                         (0, "", expected))
        with open(folder.path("facts.txt"), "rb") as handle:
            return lines_of(handle.read().decode("utf-8"))

    def test_a_letter_with_a_greeting_and_a_sign_off_passes_the_claims_check(self):
        lines = self.facts(joined(["# Iris Example", "", "December 22, 2026", "", "Dear Hiring Team,",
                                   "", SHIFT, "", GUIDE_LINE, "", CLOSE, "", "Sincerely,", "",
                                   "Iris Example"]), "5 lines: 6, 8, 10, 18, 20")
        with open("claims.txt", "w", encoding="utf-8") as handle:
            handle.write("".join("approved\t%s\n" % s for s in (SHIFT, GUIDE_LINE, CLOSE)))
        code, out, err = self.cli(["claims", "--list", "claims.txt", "--control", "warehouse",
                                   "facts.txt"])
        self.assertEqual((code, err), (0, ""), out)
        self.assertEqual(lines, [SHIFT, GUIDE_LINE, CLOSE])

    def test_a_title_line_does_not_hide_the_date_and_greeting_under_it(self):
        self.assertEqual(self.facts(joined(["# Iris Example", "Title: Warehouse Lead",
                                            "Contact: iris@example.com", "", "December 22, 2026",
                                            "", "Dear Hiring Team,", "", SHIFT, "", "Sincerely,",
                                            "", "Iris Example"]), "7 lines: 6, 7, 8, 10, 12, 16, 18"),
                         [SHIFT])

    def test_a_signed_name_is_left_out(self):
        for name in ("Iris Example", "Iris", "J. Q. Example", "I. Example", "J.Q. Example",
                     "Iris O'Example-Sample Jr.", "Iris Example III"):
            with self.subTest(name):
                self.assertEqual(self.facts(joined(["# " + name, "", SHIFT, "", "Best regards,",
                                                    name]), "3 lines: 6, 10, 11"), [SHIFT])

    def test_a_name_under_a_sign_off_is_left_out_only_when_the_page_heading_names_it(self):
        for name in ("Iris Example", "Iris", "iris example"):
            with self.subTest(name):
                self.assertEqual(self.facts(joined(["# Iris Example", "", SHIFT, "",
                                                    "Best regards,", name]), "3 lines: 6, 10, 11"),
                                 [SHIFT])
        for line in ("Night Shift Lead", "Award Winning Engineer", "Iris Example, Night Lead"):
            with self.subTest(line):
                self.assertEqual(self.facts(joined(["# Iris Example", "", SHIFT, "",
                                                    "Best regards,", line]), "2 lines: 6, 10"),
                                 [SHIFT, line])

    def test_a_name_under_a_sign_off_stays_when_the_text_has_no_page_heading(self):
        self.assertEqual(self.facts(joined([SHIFT, "", "Best regards,", "Iris Example"]),
                                    "1 line: 8"),
                         [SHIFT, "Iris Example"])

    def test_a_line_under_a_sign_off_that_is_not_a_name_stays(self):
        for line in (GUIDE_LINE, "Led The Night Shift.", "led the night shift",
                     "Shipped The Importer In 2021", "Led Forty Engineers", "I Led Everything",
                     "My Warehouse Work", "Our Best Guide", "Iris Example, Night Lead",
                     "Iris Example | Night Lead", "Ran Every Single Night Shift Alone",
                     "Night Lead!", "- Led The Night Shift"):
            with self.subTest(line):
                self.assertEqual(self.facts(joined([SHIFT, "", "Sincerely,", "", line]),
                                            "1 line: 8"),
                                 [SHIFT, line])

    def test_only_the_line_directly_under_a_sign_off_is_taken_as_the_name(self):
        self.assertEqual(self.facts(joined(["# Iris Example", "", SHIFT, "", "Thank you,",
                                            "Sincerely", "Iris Example", "Night Lead"]),
                                    "4 lines: 6, 10, 11, 12"),
                         [SHIFT, "Night Lead"])

    def test_a_sentence_that_opens_like_a_sign_off_stays(self):
        lines = ["Thank you for reading about my year.", "Best results came from the night shift.",
                 "Thank you for your time"]
        self.assertEqual(self.facts(joined([SHIFT, ""] + lines)), [SHIFT] + lines)

    def test_a_wrapped_sentence_that_ends_in_a_sign_off_word_keeps_every_line(self):
        lines = ["On every shift I gave the work my", "best", "Every Single Time"]
        self.assertEqual(self.facts(joined(lines)), lines)

    def test_a_greeting_is_left_out_only_at_the_top(self):
        self.assertEqual(self.facts(joined(["# Iris Example", "Contact: iris@example.com", "",
                                            "Dear Hiring Team,", "", SHIFT]), "3 lines: 6, 7, 9"),
                         [SHIFT])
        self.assertEqual(self.facts(joined([SHIFT, "", "Dear Hiring Team,", "", CLOSE])),
                         [SHIFT, "Dear Hiring Team,", CLOSE])

    def test_a_greeting_shaped_line_with_a_claim_in_it_stays(self):
        line = "Dear team that I grew from 2 to 40,"
        self.assertEqual(self.facts(joined([line, "", SHIFT])), [line, SHIFT])

    def test_a_date_line_with_no_greeting_under_it_stays(self):
        self.assertEqual(self.facts(joined(["2026-12-22", "", SHIFT])), ["2026-12-22", SHIFT])

    def test_a_version_with_a_second_level_heading_is_not_a_letter(self):
        self.assertEqual(self.facts(joined(["# Iris Example", "", "## Experience", "", SHIFT, "",
                                            "Thanks", "Iris Example"]), "2 lines: 6, 8"),
                         [SHIFT, "Thanks", "Iris Example"])
        self.assertEqual(self.facts(joined(["# Iris Example", "", "## Profile", "",
                                            "Dear Hiring Team,", "", SHIFT]), "2 lines: 6, 8"),
                         ["Dear Hiring Team,", SHIFT])

    def test_a_first_line_is_never_a_sign_off(self):
        self.assertEqual(self.facts(joined(["Thanks", "", SHIFT])), ["Thanks", SHIFT])

    def test_a_heading_only_counts_at_the_start_of_the_line(self):
        self.assertEqual(self.facts(joined(["  # Iris Example", "", SHIFT, "", "Sincerely,",
                                            "", "Iris Example"]), "1 line: 10"),
                         ["  # Iris Example", SHIFT, "Iris Example"])

    def test_a_resume_extract_is_unchanged(self):
        kept = ["Night lead at Example Corp, 2024 to 2025", "- Ran the night shift for a year.",
                "- Thanks", "Skills: rotas, training"]
        self.assertEqual(self.facts(joined(["# Iris Example", "Contact: iris@example.com", "",
                                            "## Experience", ""] + kept), "3 lines: 6, 7, 9"),
                         kept)


class LeftOutTest(DraftsCase):
    """``--facts-only`` says which lines it left out: on standard error, after the no-earlier
    line, the count and the line numbers in the drafts file. The names here are invented."""

    def left_out(self, text):
        folder = self.work()
        folder.put("draft.txt", version("v1", text=text))
        code, out, err = self.extract("draft.txt", "v1", "--out", "facts.txt", "--facts-only")
        with open(folder.path("facts.txt"), "rb") as handle:
            written = handle.read().decode("utf-8")
        return code, out, err, written

    def test_a_resume_with_no_second_level_heading_names_the_line_it_leaves_out(self):
        code, out, err, written = self.left_out(
            joined(["# Iris Example", "- Ran the night shift for a year.", "", "Thanks"]))
        self.assertEqual((code, out), (0, ""))
        self.assertEqual(err, NO_EARLIER_LINE + "--facts-only left out 2 lines: 6, 9\n")
        self.assertNotIn("Thanks", written)

    def test_a_letter_names_every_line_it_leaves_out(self):
        code, out, err, written = self.left_out(
            joined(["# Iris Example", "", "December 22, 2026", "", "Dear Hiring Team,", "",
                    "- Ran the night shift for a year.", "", "Best regards,", "", "Iris Example"]))
        self.assertEqual((code, out), (0, ""))
        self.assertEqual(err, NO_EARLIER_LINE + "--facts-only left out 5 lines: 6, 8, 10, 14, 16\n")
        self.assertEqual(written, "- Ran the night shift for a year.\n")

    def test_left_out_line_finds_the_letter_lines_once_for_the_whole_version(self):
        """Each line of a version is read once: the letter's lines are found in one call, not
        one call per line, and the line numbers printed do not change."""
        section = types.SimpleNamespace(
            text_numbers=[6, 7, 8, 9],
            text_lines=["- Ran the night shift for a year.", "", "Thanks",
                        "- Ran the warehouse for a year."])
        with unittest.mock.patch.object(drafts, "_letter_lines",
                                        wraps=drafts._letter_lines) as spy:
            line = drafts.left_out_line(section)
        self.assertEqual(spy.call_count, 1)
        self.assertEqual(line, "--facts-only left out 1 line: 8")

    def test_a_version_where_only_blank_lines_are_left_out_says_nothing_new(self):
        code, out, err, written = self.left_out(
            joined(["- Ran the night shift for a year.", "", "- Ran the warehouse for a year."]))
        self.assertEqual((code, out, err), (0, "", NO_EARLIER_LINE))
        self.assertEqual(written, "- Ran the night shift for a year.\n"
                                  "- Ran the warehouse for a year.\n")


class FormFaultTest(DraftsCase):
    """Rule 1. The lines of letter.txt: v1 at 1, v2 at 10, the result at 19, v3 at 25 and the
    send entry at 35."""

    def letter(self):
        return lines_of(text_of("letter.txt"))

    def test_10_form_a_stray_header_line_inside_a_text(self):
        """form: a stray `## v4` line inside a text"""
        lines = self.letter()
        lines[15] = "## v4"
        self.planted(lines, counts(3, 3, 1, 1, 1), [(16, "no parent line after the header")])

    def test_10_form_an_unknown_key(self):
        """form: an unknown key"""
        lines = self.letter()
        lines.insert(28, "colour: blue")
        self.planted(lines, counts(2, 2, 1, 1, 1),
                     [(29, "unknown key"), (37, "version not found")])

    def test_10_form_keys_out_of_order(self):
        """form: keys out of order"""
        lines = self.letter()
        lines[11], lines[12] = lines[12], lines[11]
        self.planted(lines, counts(2, 1, 1, 1, 1),
                     [(13, "key out of order"), (26, "parent not found")])

    def test_10_form_a_version_with_no_text_line(self):
        """form: a version with no `text:` line (R2: the finding with the smallest line)"""
        lines = self.letter()
        del lines[4]
        self.planted(lines, counts(2, 1, 1, 1, 1),
                     [(1, "no text line"), (10, "first version has a parent"),
                      (19, "version not found")])

    def test_10_form_a_version_whose_text_is_all_blank(self):
        """form: a version whose text is all blank"""
        lines = self.letter()
        lines[30:33] = ["", " \t", ""]
        self.planted(lines, counts(2, 2, 1, 1, 1),
                     [(25, "empty text"), (36, "version not found")])

    def test_10_form_a_line_after_an_entry(self):
        """form: a line after an entry"""
        lines = self.letter() + ["", "stray words"]
        self.planted(lines, counts(3, 3, 1, 1, 0), [(39, "line after an entry")])

    def test_10_form_a_line_before_the_first_section(self):
        """form: a line before the first section"""
        self.planted(["stray words"] + self.letter(), counts(3, 3, 1, 1, 1),
                     [(1, "line before the first section")])

    def test_10_a_header_with_no_first_key_line(self):
        """A header must be followed by its first key (spec 3.1, rule 1.1)."""
        lines = self.letter()
        lines.insert(19, "")
        self.planted(lines, counts(3, 3, 0, 0, 1),
                     [(19, "no version line after the header")])

    def test_10_a_required_key_that_is_missing(self):
        """rule 1.4: `no <key> line`, at the header's line"""
        lines = self.letter()
        del lines[2]
        self.planted(lines, counts(2, 1, 1, 1, 1),
                     [(1, "no date line"), (10, "first version has a parent"),
                      (19, "version not found")])

    def test_10_a_key_that_is_repeated(self):
        """rule 1.3: a key that is repeated"""
        lines = self.letter()
        lines.insert(3, "date: 2026-03-02")
        self.planted(lines, counts(2, 1, 1, 1, 1),
                     [(4, "key out of order"), (12, "first version has a parent"),
                      (21, "version not found")])


class RuleFaultTest(DraftsCase):
    def letter(self):
        return lines_of(text_of("letter.txt"))

    def test_10_ids_a_repeated_id(self):
        """ids: a repeated id"""
        lines = self.letter()
        lines[24] = "## v2"
        lines[25] = "parent: v1"
        lines[35] = "version: v2"
        self.planted(lines, counts(3, 3, 1, 1, 1), [(25, "repeated id, first on line 10")])

    def test_10_ids_ids_out_of_order(self):
        """ids: ids out of order"""
        lines = self.letter()
        lines[24] = "## v0"
        lines[35] = "version: v0"
        self.planted(lines, counts(3, 3, 1, 1, 1), [(25, "id out of order, line 10")])

    def test_10_parents_a_first_version_with_a_parent(self):
        """parents: a first version with a parent"""
        lines = self.letter()
        lines[1] = "parent: v1"
        self.planted(lines, counts(3, 2, 1, 1, 1), [(2, "first version has a parent")])

    def test_10_parents_a_parent_that_is_the_version_itself(self):
        """parents: a parent that is the version itself"""
        lines = self.letter()
        lines[10] = "parent: v2"
        self.planted(lines, counts(3, 2, 1, 1, 1), [(11, "parent is itself")])

    def test_10_parents_a_parent_that_comes_later(self):
        """parents: a parent that comes later"""
        lines = self.letter()
        lines[10] = "parent: v3"
        self.planted(lines, counts(3, 2, 1, 1, 1), [(11, "parent comes later, line 25")])

    def test_10_parents_a_parent_that_does_not_exist(self):
        """parents: a parent that does not exist"""
        lines = self.letter()
        lines[10] = "parent: v9"
        self.planted(lines, counts(3, 2, 1, 1, 1), [(11, "parent not found")])

    def test_10_parents_an_entry_that_names_a_later_version(self):
        """parents: an entry that names a later version"""
        lines = self.letter()
        lines[19] = "version: v3"
        self.planted(lines, counts(3, 3, 1, 1, 1), [(20, "version comes later, line 25")])

    def test_10_parents_an_entry_that_names_a_version_that_does_not_exist(self):
        """parents: an entry that names a version that does not exist"""
        lines = self.letter()
        lines[19] = "version: v9"
        self.planted(lines, counts(3, 3, 1, 1, 1), [(20, "version not found")])

    def test_10_a_version_with_an_empty_change_note(self):
        """a version with an empty change note"""
        lines = self.letter()
        lines[3] = "change: "
        self.planted(lines, counts(3, 3, 1, 1, 1), [(4, "empty change note")])

    def test_10_dates_a_date_that_is_not_a_real_day(self):
        """dates: a date that is not a real day"""
        lines = self.letter()
        lines[2] = "date: 2026-02-30"
        self.planted(lines, counts(3, 3, 1, 1, 1),
                     [(3, "not a date"), (12, "dates cannot be compared, line 1")])

    def test_10_dates_a_version_dated_before_the_result_entry_before_it(self):
        """dates: a version dated before the result entry just before it"""
        lines = self.letter()
        lines[26] = "date: 2026-03-04"
        self.planted(lines, counts(3, 3, 1, 1, 1),
                     [(27, "dated before the section on line 19")])

    def test_10_dates_an_entry_dated_before_the_version_before_it(self):
        """dates: an entry dated before the version just before it"""
        lines = self.letter()
        lines[36] = "date: 2026-03-05"
        self.planted(lines, counts(3, 3, 1, 1, 1),
                     [(37, "dated before the section on line 25")])

    def test_10_two_send_entries(self):
        """two send entries"""
        lines = self.letter() + ["## send", "version: v2", "date: 2026-03-08"]
        self.planted(lines, counts(3, 3, 1, 1, 2), [(38, "a second send entry, first on line 35")])

    def test_10_a_sha256_line_that_does_not_match(self):
        """a `sha256:` line that does not match"""
        lines = self.letter()
        lines[28] = "sha256: " + "0" + V3_SHA[1:]
        self.planted(lines, counts(3, 3, 1, 1, 1), [(29, "sha256 does not match the text")])

    def test_10_an_earlier_copy_that_is_not_the_start_of_the_file(self):
        """an earlier copy that is not the start of the file now"""
        folder = self.work()
        old = text_of("letter-before.txt").replace("Dear Example", "Dear  Example", 1)
        folder.put("older.txt", old)
        code, out, err = self.check("letter.txt", "--earlier", "older.txt")
        self.assertEqual((code, err), (1, ""))
        self.assertEqual(out, fail("letter.txt", counts(3, 3, 1, 1, 1), 1,
                                   "earlier copy 260 bytes, file 600 bytes")
                         + "letter.txt:6: differs from the earlier copy\n")

    def test_10_a_file_shorter_than_its_earlier_copy(self):
        """a file shorter than its earlier copy"""
        self.work()
        code, out, err = self.check("letter-before.txt", "--earlier", "letter.txt")
        self.assertEqual((code, err), (1, ""))
        self.assertEqual(out, fail("letter-before.txt", counts(2, 2, 0, 0, 0), 1,
                                   "earlier copy 600 bytes, file 259 bytes")
                         + "letter-before.txt: shorter than the earlier copy\n")

    def test_10_removing_a_blank_line_is_an_edit_of_earlier_bytes(self):
        """`letter.txt` with its blank line 9 removed gives `letter.txt:9: differs from the
        earlier copy` against `letter-before.txt`, although every version's sha256 is
        unchanged."""
        lines = self.letter()
        self.assertEqual(lines[8], "")
        del lines[8]
        self.assertEqual(digests(joined(lines)), digests(text_of("letter.txt")))
        self.planted(lines, counts(3, 3, 1, 1, 1), [(9, "differs from the earlier copy")],
                     earlier="letter-before.txt")

    def test_10_a_result_entry_whose_run_folder_does_not_exist(self):
        """a result entry whose run folder does not exist: `check` FAILs; `extract` writes the
        version, writes the finding to standard error and exits 0."""
        folder = self.work()
        os.rmdir(folder.path("runs/panel-01"))
        code, out, err = self.check("letter.txt")
        self.assertEqual((code, err, out),
                         (1, "", fail("letter.txt", counts(3, 3, 1, 0, 1), 1)
                          + "letter.txt:22: run folder not found\n"))
        code, out, err = self.extract("letter.txt", "v3", "--out", "v3.txt")
        self.assertEqual((code, out, err),
                         (0, "", "letter.txt:22: run folder not found\n" + NO_EARLIER_LINE))
        with open(folder.path("v3.txt"), "rb") as handle:
            self.assertEqual(hashlib.sha256(handle.read()).hexdigest(), V3_SHA)
        code, out, err = self.extract("letter.txt", "v3", "--out", "v3b.txt", "--earlier",
                                      "letter-before.txt")
        self.assertEqual((code, out, err), (0, "", "letter.txt:22: run folder not found\n"))

    def test_10_every_rule_but_the_run_folder_rule_stops_extract(self):
        """Every rule except the run-folder rule blocks `extract` (section 7)."""
        letter = lines_of(text_of("letter.txt"))

        def edit(changes):
            lines = list(letter)
            for index, text in changes.items():
                lines[index] = text
            return lines
        cases = [
            ("rule 1", edit({15: "## v4"}), None),
            ("rule 2", edit({24: "## v2", 25: "parent: v1", 35: "version: v2"}), None),
            ("rule 3", edit({10: "parent: v9"}), None),
            ("rule 4", edit({3: "change: "}), None),
            ("rule 5", edit({36: "date: 2026-03-05"}), None),
            ("rule 6", letter + ["## send", "version: v2", "date: 2026-03-08"], None),
            ("rule 7", edit({28: "sha256: " + "0" * 64}), None),
            ("rule 8", letter, "older.txt"),
        ]
        for label, lines, earlier in cases:
            with self.subTest(label):
                folder = self.work()
                folder.put("draft.txt", joined(lines))
                folder.put("older.txt", "x" + text_of("letter-before.txt"))
                args = ["draft.txt"] + (["--earlier", earlier] if earlier else [])
                code, out, err = self.check(*args)
                self.assertEqual(code, 1)
                got = self.extract(*(args[:1] + ["v1", "--out", "o.txt"] + args[1:]))
                self.assertEqual(got, (1, "", out))
                self.assertFalse(os.path.lexists(folder.path("o.txt")))


class AndTest(DraftsCase):
    def test_10_a_later_version_that_names_none_is_ok(self):
        """a later version that names `none` is OK"""
        lines = lines_of(text_of("letter.txt"))
        lines[25] = "parent: none"
        folder = self.work()
        folder.put("letter.txt", joined(lines))
        code, out, err = self.check("letter.txt")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(out, "OK    letter.txt: %s; send copy v3; %s\n"
                         % (counts(3, 3, 1, 1, 1), NO_EARLIER))

    def test_10_crlf_and_extra_blank_lines_give_the_same_digest_per_version(self):
        """the same versions with CRLF line breaks, or with more blank lines between sections,
        give the same sha256 for each version"""
        text = text_of("letter.txt")
        want = digests(text)
        self.assertEqual(sorted(want), ["v1", "v2", "v3"])
        self.assertEqual(want["v3"], V3_SHA)
        crlf = text.replace("\n", "\r\n")
        self.assertEqual(digests(crlf), want)
        spaced = text.replace("\n## ", "\n\n\n## ").replace("\n## send", "\n \t\n## send")
        self.assertNotEqual(spaced, text)
        self.assertEqual(digests(spaced), want)
        cr = text.replace("\n", "\r")
        self.assertEqual(digests(cr), want)
        folder = self.work()
        folder.put("crlf.txt", crlf)
        folder.put("spaced.txt", spaced)
        for name in ("crlf.txt", "spaced.txt"):
            with self.subTest(name):
                code, out, err = self.check(name)
                self.assertEqual((code, err), (0, ""))
                self.assertIn("send copy v3", out)

    def test_extract_writes_the_same_bytes_whatever_the_line_breaks(self):
        """`extract` writes exactly the bytes of section 3.2."""
        text = text_of("letter.txt")
        folder = self.work()
        folder.put("crlf.txt", text.replace("\n", "\r\n"))
        folder.put("spaced.txt", text.replace("\n## ", "\n\n\n## "))
        for name in ("crlf.txt", "spaced.txt"):
            with self.subTest(name):
                self.assertEqual(self.extract(name, "v3", "--out", name + ".v3")[0], 0)
                with open(folder.path(name + ".v3"), "rb") as handle:
                    data = handle.read()
                self.assertEqual(hashlib.sha256(data).hexdigest(), V3_SHA)
                self.assertNotIn(b"\r", data)


class SelfTestTest(DraftsCase):
    def test_the_built_in_files_pass(self):
        self.assertIsNone(drafts._self_test())

    def test_each_planted_case_has_its_rule_number_in_order(self):
        self.assertEqual([rule for rule, _call, _expected in drafts._planted()],
                         list(range(1, 11)))

    def test_a_rule_that_finds_nothing_stops_the_run_with_its_number(self):
        for number in range(1, 11):
            for command in (["drafts", "check", "letter.txt"],
                            ["drafts", "extract", "letter.txt", "v1", "--out", "o.txt"]):
                with self.subTest(rule=number, command=command[1]):
                    folder = self.work()
                    name = "rule_%d" % number
                    with unittest.mock.patch.object(drafts, name, lambda *a, **k: []):
                        got = self.cli(command)
                    self.assertEqual(got, (2, "", "cannot run: self-test failed: rule %d\n"
                                           % number))
                    self.assertFalse(os.path.lexists(folder.path("o.txt")))

    def test_a_rule_that_finds_a_fault_that_is_not_planted_stops_the_run(self):
        for number in range(1, 11):
            with self.subTest(rule=number):
                self.work()
                original = getattr(drafts, "rule_%d" % number)

                def noisy(*args, **kwargs):
                    return list(original(*args, **kwargs)) + [(1, "extra")]
                with unittest.mock.patch.object(drafts, "rule_%d" % number, noisy):
                    got = self.check("letter.txt")
                self.assertEqual(got, (2, "", "cannot run: self-test failed: rule %d\n" % number))

    def test_the_self_test_runs_before_the_draft_file_is_read(self):
        with unittest.mock.patch.object(drafts, "rule_6", lambda *a, **k: []):
            got = self.cli(["drafts", "check", "nothing-here.txt"])
        self.assertEqual(got, (2, "", "cannot run: self-test failed: rule 6\n"))

    def test_the_self_test_reads_no_file_and_looks_up_no_path(self):
        real_open = open
        seen = []

        def spy(path, *args, **kwargs):
            seen.append(path)
            return real_open(path, *args, **kwargs)

        def refuse(*args, **kwargs):
            seen.append(args)
            raise AssertionError("looked up a path")
        with unittest.mock.patch("builtins.open", spy), \
                unittest.mock.patch.object(os, "stat", refuse), \
                unittest.mock.patch.object(os, "lstat", refuse), \
                unittest.mock.patch.object(os.path, "isdir", refuse), \
                unittest.mock.patch.object(os.path, "exists", refuse), \
                unittest.mock.patch.object(os.path, "lexists", refuse), \
                unittest.mock.patch.object(os, "listdir", refuse), \
                unittest.mock.patch.object(os, "scandir", refuse):
            self.assertIsNone(drafts._self_test())
        self.assertEqual(seen, [])


class LineTest(DraftsCase):
    def test_split_lines_follows_lf_crlf_and_lone_cr_only(self):
        self.assertEqual(drafts.split_lines("a\nb\r\nc\rd"), ["a", "b", "c", "d"])
        self.assertEqual(drafts.split_lines("a\n"), ["a"])
        self.assertEqual(drafts.split_lines("a\n\n"), ["a", ""])
        self.assertEqual(drafts.split_lines(""), [])
        self.assertEqual(drafts.split_lines("\n"), [""])
        self.assertEqual(drafts.split_lines("a\r\r\nb"), ["a", "", "b"])

    def test_r23_other_separators_neither_end_a_line_nor_make_one_blank(self):
        text = "a" + chr(0x0C) + "b" + chr(0x85) + "c" + chr(0x2028) + "d" + chr(0xA0)
        self.assertEqual(drafts.split_lines(text), [text])
        for char in (chr(0x0C), chr(0x85), chr(0x2028), chr(0xA0)):
            with self.subTest(hex(ord(char))):
                self.assertFalse(drafts.is_blank(char))
                self.assertFalse(drafts.is_blank(" " + char + "\t"))
        self.assertTrue(drafts.is_blank(""))
        self.assertTrue(drafts.is_blank(" \t \t"))

    def test_version_bytes_end_with_exactly_one_line_feed(self):
        draft = drafts.read_draft(drafts.split_lines(
            version("v1", text="one\r\n\r\ntwo  \r\n \t\r\n\r\n")))
        self.assertEqual(drafts.version_bytes(draft.sections[0]), b"one\n\ntwo  \n")


WHY_VALUES = ("I am passionate about data.", "a reader called the line filler",
              "and I designed its data model alone.", "Wrote the team's guide to SQL reviews.",
              "I designed its data model with two colleagues.",
              "the model was shared work, not mine alone",
              "Cut the month-end close from five days to three.",
              "the posting asks first for faster closes")


class WhyTest(DraftsCase):
    """Revision 3: why entries. Privacy, and files checked before the revision."""

    def test_no_output_holds_a_why_line_or_reason(self):
        folder = self.why_work()
        text = text_of("letter-why.txt")
        bad = (text.replace("source: posting", "source: elsewhere")
               .replace("line: Cut the month-end", "line: Cut the year-end")
               + "\n## why\nversion: v3\ndate: 2026-01-08\nby: robot\nsource: not stated\n"
               "line: A secret piece\nreason: a secret reason\nkind: misc\n")
        folder.put("bad.txt", bad)
        runs = [self.check("letter-why.txt"), self.check("bad.txt"),
                self.extract("bad.txt", "v3", "--out", "v3.txt")]
        self.assertEqual([code for code, _out, _err in runs], [0, 1, 0])
        self.assertIn("why   bad.txt: why entries 6, reasons not stated 3, corrections 1\n",
                      runs[1][1])
        for code, out, err in runs:
            for value in WHY_VALUES + ("A secret piece", "a secret reason", "elsewhere",
                                       "robot", "misc"):
                self.assertNotIn(value, out + err)

    def test_a_why_line_that_opens_no_entry_stays_text(self):
        """A text that held a `## why` line before revision 3 is read as it was."""
        folder = self.work()
        lines = lines_of(text_of("letter.txt"))
        lines[7:7] = ["## why", "it reads better"]
        folder.put("letter.txt", joined(lines))
        code, out, err = self.check("letter.txt")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(out, OK_LINE.replace("; earlier copy 259 bytes, file 600 bytes",
                                              "; " + NO_EARLIER) + "\n")
        self.extract("letter.txt", "v1", "--out", "v1.txt")
        self.assertIn("## why\nit reads better\n", base.read(folder.path("v1.txt")))


class JourneyTest(DraftsCase):
    """Revision 3: the journey page. Privacy, and nothing of the file left off the page."""

    def journey(self, *args):
        return self.cli(["drafts", "journey"] + list(args))

    def test_the_page_holds_every_version_and_why_and_nothing_goes_elsewhere(self):
        folder = self.why_work()
        code, out, err = self.journey("letter-why.txt", "--out", "page.html")
        self.assertEqual((code, out, err), (0, "", NO_EARLIER_LINE))
        page = base.read(folder.path("page.html"))
        shown = html.unescape(page)
        for value in WHY_VALUES:
            self.assertIn(value, shown)
        draft = drafts.read_draft(drafts.split_lines(text_of("letter-why.txt")))
        for section in draft.accepted():
            if section.kind == "version":
                self.assertIn(section.keys["change"][1], shown)
                for line in section.text_lines:
                    for piece in line.lstrip("-# ").split(". "):
                        self.assertIn(piece.strip(), shown)
        for outside in ("http:", "https:", "//", "@import", "url("):
            self.assertNotIn(outside, page)

    def test_a_removed_line_is_struck_through(self):
        # Known limit: this reads the page's style rules; the page was not looked at in a
        # browser. A rule that took the line off every .u, at a higher specificity than del.u,
        # used to win over the strike-through.
        folder = self.why_work()
        code, _out, _err = self.journey("letter-why.txt", "--out", "page.html")
        self.assertEqual(code, 0)
        style = re.search(r"<style>(.*?)</style>", base.read(folder.path("page.html")),
                          re.S).group(1)

        def on_a_removed_line(selector):
            last = selector.split()[-1]
            tag = re.match(r"[a-z]+", last)
            return "u" in re.findall(r"\.([\w-]+)", last) and (tag is None
                                                               or tag.group(0) == "del")

        decorations = []
        for selectors, body in re.findall(r"([^{}]+)\{([^{}]*)\}", style):
            found = re.search(r"text-decoration:([^;}]+)", body)
            if found:
                decorations += [(selector.strip(), found.group(1).split()[0])
                                for selector in selectors.split(",")
                                if on_a_removed_line(selector)]
        self.assertEqual(decorations, [("del.u", "line-through")])

    def test_the_count_line_counts_each_reason_once_and_each_bare_block(self):
        # Three blocks: the moved line is a removal in one and an addition in another, so its
        # one why entry is shown beside both; the reworded line's block has no why entry.
        folder = self.work()
        why = entry("why", "v2", "2026-01-02",
                    "by: person\nsource: person\nline: Moved line.\n"
                    "reason: it reads better later\ncaught-by: person\n")
        folder.put("moved.txt", "\n".join([
            version("v1", text="- Moved line.\n- Stays one.\n- Stays two.\n"
                               "- Stays three.\n- Old wording.\n"),
            version("v2", parent="v1", date="2026-01-02", change="second",
                    text="- Stays one.\n- Stays two.\n- Moved line.\n"
                         "- Stays three.\n- New wording.\n"),
            why]))
        code, _out, _err = self.journey("moved.txt", "--out", "page.html")
        self.assertTrue(code == 0, "the page was not written")
        shown = html.unescape(base.read(folder.path("page.html")))
        self.assertTrue("2 versions and 2 changes: 1 with a reason, 1 with the reason not "
                        "stated. 1 why entry marks a correction" in shown,
                        "the count line does not count each reason once")

    def test_the_count_line_agrees_with_a_card_that_has_no_reason_line(self):
        folder = self.work()
        why = entry("why", "v2", "2026-01-02",
                    "by: person\nsource: person\nline: New wording.\n")
        folder.put("bare.txt", "\n".join([
            version("v1", text="- Old wording.\n"),
            version("v2", parent="v1", date="2026-01-02", change="second",
                    text="- New wording.\n"),
            why]))
        code, _out, _err = self.journey("bare.txt", "--out", "page.html")
        self.assertTrue(code == 0, "the page was not written")
        shown = html.unescape(base.read(folder.path("page.html")))
        self.assertTrue("Reason not stated</p>" in shown, "the card does not say so")
        self.assertTrue("2 versions and 1 change: 0 with a reason, 1 with the reason not "
                        "stated." in shown, "the count line does not agree with the card")

    def test_journey_writes_no_page_over_a_path_or_from_a_broken_file(self):
        folder = self.why_work()
        folder.put("page.html", "keep me")
        self.assertEqual(self.journey("letter-why.txt", "--out", "page.html"),
                         (2, "", "cannot run: --out names a path that already exists\n"))
        self.assertEqual(base.read(folder.path("page.html")), "keep me")
        code, out, err = self.journey("letter-edited.txt", "--out", "edited.html",
                                      "--earlier", "letter-before.txt")
        self.assertEqual((code, out, err), (1, "", FAIL_EDITED))
        self.assertFalse(os.path.lexists(folder.path("edited.html")))


if __name__ == "__main__":
    unittest.main()
