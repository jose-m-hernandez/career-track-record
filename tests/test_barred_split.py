"""Tests for a listed word split by a control character (docs/specs/barred.md, Revision 12).

All data here is invented. Every run gets an environment built from nothing. As ci/hygiene.py
asks, a failure prints a fixed message and nothing a program wrote.
"""

import os
import sys

from tests.support.cli import empty_environment, run_cli
from tests.test_barred_links import CTRL, MAKE, LinkCase, failed
from tests.test_barred_pdf_layout import page, printf
from tests.test_gather_mine import CONTROL, MineCase

TAB, LF, CR = "\t", "\n", "\r"
ENTRIES = ("quillback harbor", "mosswick", "orrin\tword")


class SplitCase(LinkCase):
    def listed(self, *extra):
        return self.list_of(*(ENTRIES + extra))

    def check(self, names, *extra):
        with empty_environment({"PATH": self.bin}):
            return run_cli(["barred", "--list", self.listed(*extra)] + CTRL + list(names),
                           cwd=self.work)

    def of(self, block, name="x.txt", *extra):
        self.write(name, page(block).encode("utf-8"))
        return self.check([name], *extra)

    def is_ok(self, result, label="x.txt"):
        code, out, err = result
        start = "OK    %s: 0 of 3 entries (control found; " % label
        return code == 0 and err == "" and out.startswith(start) and out.count("\n") == 1


class TextCase(SplitCase):
    def test_1_a_control_between_two_words(self):
        for control in ("\x00", "\x01", "\x7f"):
            with self.subTest(code=ord(control)):
                self.assertRun(self.of(["quillback" + control + "harbor"]), 1,
                               "FAIL  x.txt: 1 entries\nx.txt:13: entry #1 (1 x)\n")

    def test_2_a_control_inside_a_word(self):
        for control in ("\x00", "\x01", "\x7f"):
            with self.subTest(code=ord(control)):
                self.assertRun(self.of(["moss" + control + "wick"]), 1,
                               "FAIL  x.txt: 1 entries\nx.txt:13: entry #2 (1 x)\n")

    def test_3_whitespace_inside_a_word_of_a_file_stays_ok(self):
        for control in (TAB, LF, "\x0b", "\x0c", "\x1c", "\x1f", "\x85"):
            with self.subTest(code=ord(control)):
                self.assertTrue(self.is_ok(self.of(["moss" + control + "wick"])), "not one OK line")

    def test_8_a_split_match_never_moves_a_line_or_adds_to_a_count(self):
        result = self.of(["moss\x01wick", "nothing listed", "mosswick"])
        self.assertRun(result, 1, "FAIL  x.txt: 1 entries\nx.txt:15: entry #2 (2 x)\n")

    def test_a_removed_control_between_cr_and_lf_moves_no_line(self):
        result = self.of(["a" + CR + "\x01" + LF + "moss\x01wick"])
        self.assertRun(result, 1, "FAIL  x.txt: 1 entries\nx.txt:15: entry #2 (1 x)\n")

    def test_the_soft_hyphen_rule_applies_to_a_split_reading(self):
        result = self.of(["mo\x01ss" + chr(0xAD), "wick"], "x.txt", "moss-wick")
        self.assertRun(result, 1, "FAIL  x.txt: 2 entries\nx.txt:13: entry #2 (1 x)\n"
                       "x.txt:13: entry #4 (1 x)\n")

    def test_9_an_entry_that_holds_the_control_still_matches(self):
        self.write("x.txt", page(["moss\x01wick"]).encode("utf-8"))
        with empty_environment({"PATH": self.bin}):
            result = run_cli(["barred", "--list", self.list_of("moss\x01wick")] + CTRL
                             + ["x.txt"], cwd=self.work)
        self.assertRun(result, 1, "FAIL  x.txt: 1 entries\nx.txt:13: entry #1 (1 x)\n")

    def test_10_both_inside_and_between_is_a_stated_limit(self):
        self.assertTrue(self.is_ok(self.of(["quill\x01back\x01harbor"])), "not one OK line")

    def test_the_control_is_not_taken_from_a_split_reading(self):
        self.write("x.txt", page(["nothing"], pad="Exam\x01ple Corp shipped a reporting tool for teams.").encode("utf-8"))
        self.assertRun(self.check(["x.txt"]), 2, "DEAD  x.txt: control not found\n")

    def test_a_pdf_layout_text_alone_is_split_read(self):
        layout = page(["moss\x01wick"])
        self.stand_in("pdftotext", 'case "$*" in *-layout*) %s ;; *) %s ;; esac'
                      % (printf(layout), printf(page(["nothing listed"]))))
        self.stand_in("pdfinfo", "echo 'Page  Type          URL'")
        self.write("x.pdf", b"not really a pdf\n")
        with empty_environment({"PATH": self.bin + os.pathsep + "/bin"}):
            result = run_cli(["barred", "--list", self.listed()] + CTRL + ["x.pdf"],
                             cwd=self.work)
        self.assertRun(result, 1, "FAIL  x.pdf: 1 entries\nx.pdf:13: entry #2 (1 x)\n")


def two_texts(default, layout):
    """The body of a stand-in pdftotext that gives each of its two modes its own text."""
    return 'case "$*" in *-layout*) %s ;; *) %s ;; esac' % (printf(layout), printf(default))


class OwnTextCase(SplitCase):
    def test_split_only_matches_in_both_pdf_texts_take_the_default_texts_line(self):
        self.stand_in("pdftotext", two_texts(page(["nothing listed", "", "moss\x01wick"]),
                                             page(["moss\x01wick"])))
        self.stand_in("pdfinfo", "echo 'Page  Type          URL'")
        self.write("x.pdf", b"not really a pdf\n")
        with empty_environment({"PATH": self.bin + os.pathsep + "/bin"}):
            result = run_cli(["barred", "--list", self.listed()] + CTRL + ["x.pdf"],
                             cwd=self.work)
        self.assertRun(result, 1, "FAIL  x.pdf: 1 entries\nx.pdf:15: entry #2 (1 x)\n")

    def test_a_list_entry_that_holds_a_control_gets_no_split_reading(self):
        self.write("x.txt", page(["mosswick", "moss wick"]).encode("utf-8"))
        with empty_environment({"PATH": self.bin}):
            code, out, err = run_cli(["barred", "--list", self.list_of("moss\x01wick")] + CTRL
                                     + ["x.txt"], cwd=self.work)
        self.assertTrue(code == 0 and err == ""
                        and out.startswith("OK    x.txt: 0 of 1 entries (control found; ")
                        and out.count("\n") == 1, "not one OK line")

    def test_the_length_floor_is_not_taken_from_a_split_reading(self):
        # Without its control characters the text is 40 characters shorter than the floor.
        text = page(["a" + "\x01" * 40 + "b"])
        length = len(" ".join(text.split())) + 1    # the last line break folds to one space
        self.write("x.txt", text.encode("utf-8"))
        with empty_environment({"PATH": self.bin}):
            result = run_cli(["barred", "--list", self.listed(), "--min-chars", str(length)]
                             + CTRL + ["x.txt"], cwd=self.work)
        self.assertRun(result, 0, "OK    x.txt: 0 of 3 entries (control found; %d chars)\n"
                       % length)


class NameCase(SplitCase):
    def named(self, control):
        name = "moss" + control + "wick.txt"
        self.assertRun(self.of(["nothing listed"], name), 1,
                       "FAIL  file #1: 1 entries\nfile #1:0: entry #2 (file name)\n")

    def test_4_a_tab_in_a_name(self):
        self.named(TAB)

    def test_5_a_line_feed_in_a_name(self):
        self.named(LF)

    def test_every_other_control_in_a_name(self):
        for control in (CR, "\x01", "\x0b", "\x0c", "\x1c", "\x1f", "\x85"):
            with self.subTest(code=ord(control)):
                self.named(control)


class LinkSplitCase(SplitCase):
    def linked(self, value):
        self.need_new()
        self.write("x.pdf", MAKE.link_pdf([[MAKE.link(value)]]))
        return self.barred(["--list", self.listed()] + CTRL + ["x.pdf"], self.real_path())

    def test_6_a_control_in_a_link_address(self):
        cases = (("quillback\\001harbor", 1), ("moss\\000wick", 2), ("moss%09wick", 2),
                 ("moss%0Cwick", 2))
        for tail, entry in cases:
            with self.subTest(tail):
                value = ("(https://example.invalid/%s)" % tail).encode("ascii")
                self.assertRun(self.linked(value), 1, failed("x.pdf", entry))

    def test_7_a_question_mark_and_an_escaped_line_break_stay_ok(self):
        for address in ("https://example.invalid/quillback?harbor=1",
                        "mailto:a@example.invalid?body=moss%0D%0Awick"):
            with self.subTest(address):
                self.assertTrue(self.is_ok(self.linked(MAKE.literal(address)), "x.pdf"),
                                "not one OK line")


class PageTextCase(SplitCase):
    def of_page(self, *extra):
        self.need_new()
        self.write("x.pdf", MAKE.link_pdf([[]], text="quillback\\001harbor"))
        return self.barred(["--list", self.listed(*extra)] + CTRL + ["x.pdf"],
                           self.real_path())

    def test_10_a_control_pdftotext_drops_is_a_stated_limit(self):
        self.assertTrue(self.is_ok(self.of_page(), "x.pdf"), "not one OK line")

    def test_12_the_joined_spelling_as_its_own_entry_catches_it(self):
        self.assertRun(self.of_page("quillbackharbor"), 1,
                       "FAIL  x.pdf: 1 entries\nx.pdf:13: entry #4 (1 x)\n")


class AbsenceSplitCase(SplitCase):
    def absence(self, plan, control_line="Approved vendors: Example Corp."):
        self.write("terms.txt", b"mosswick\nfernlight\n")
        self.write("vendors.txt", (control_line + "\n").encode("utf-8"))
        self.write("plan.txt", plan.encode("utf-8"))
        self.write("absence.txt", b"label: invented\nlist: terms.txt\nsearch:\n  vendors.txt\n"
                                  b"  plan.txt\nplace: vendors.txt\ncontrol: approved vendors\n")
        with empty_environment({"PATH": self.bin}):
            return run_cli(["absence", "absence.txt"], cwd=self.work)

    def test_11_absence_reports_a_split_word(self):
        code, out, err = self.absence("fern light moss\x01wick\n")
        self.assertTrue(code == 1 and err == ""
                        and "\nhit plan.txt: 1 hits, entries #1\n" in out, "no hit")

    def test_absence_takes_no_control_from_a_split_reading(self):
        code, out, err = self.absence("nothing\n", "Approved\x01vendors: Example Corp.")
        self.assertTrue(code == 2 and err == ""
                        and out.endswith("DEAD   invented: control not found at the place\n"),
                        "the control was found")


class AbsenceLayoutSplitCase(SplitCase):
    def test_absence_reports_a_split_word_of_the_layout_text_alone(self):
        self.stand_in("pdftotext", two_texts(page(["nothing listed"]), page(["moss\x01wick"])))
        self.write("terms.txt", b"mosswick\nfernlight\n")
        self.write("vendors.txt", b"Approved vendors: Example Corp.\n")
        self.write("plan.pdf", b"not really a pdf\n")
        self.write("absence.txt", b"label: invented\nlist: terms.txt\nsearch:\n  vendors.txt\n"
                                  b"  plan.pdf\nplace: vendors.txt\ncontrol: approved vendors\n")
        with empty_environment({"PATH": self.bin + os.pathsep + "/bin"}):
            code, out, err = run_cli(["absence", "absence.txt"], cwd=self.work)
        self.assertTrue(code == 1 and err == ""
                        and "\nhit plan.pdf: 1 hits, entries #1\n" in out, "no hit")


class MineSplitCase(MineCase):
    def test_gather_mine_finds_a_split_item_and_takes_no_split_control(self):
        self.note("a.txt", "By Avery\x01Quill, with the orbit lantern plan.\n")
        result = self.both()
        self.assertTrue(result.exit_code == 0
                        and "candidate notes/a.txt: names #1\n" in result.text, "no candidate")
        self.note("a.txt", "The orbit\x01lantern plan.\n")
        result = self.both()
        self.assertTrue(result.exit_code == 2 and "the control was not found" in result.text,
                        "the control was found")

    def test_gather_mine_finds_a_split_item_of_the_layout_text_alone(self):
        os.mkdir(self.path("bin"))
        program = self.make("bin/pdftotext", ("#!/bin/sh\n" + two_texts(
            CONTROL, "By Avery\x01Quill.\n") + "\n").encode("utf-8"))
        os.chmod(program, 0o755)
        self.make("notes/a.pdf", b"not really a pdf\n")
        with empty_environment({"PATH": self.path("bin") + os.pathsep + "/bin"}):
            result = self.both()
        self.assertTrue(result.exit_code == 0
                        and "candidate notes/a.pdf: names #1\n" in result.text, "no candidate")


if __name__ == "__main__":
    sys.exit("run with: python3 -m unittest tests.test_barred_split")
