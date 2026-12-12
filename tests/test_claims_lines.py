"""Tests for Lines and the closest approved sentence of ``track-record claims``. All data is invented.

Known answers 9.45 to 9.53 of spec revision 4, over list L3, and what the two rules do at
their edges. Every list and sentence below is made up (Example Corp., Dana Example). Files are
written into a temporary folder, which is the working folder while a test runs, and the gate
is called in-process through ``claims.run``. Every expected output is a whole string.
"""

import os
import random
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

import career_track_record.claims as claims  # noqa: E402

L3_NAME = "the-list-9-45.tsv"

# List L3 of spec section 9 (tab-separated; invented).
L3 = (
    "# invented list L3\n"
    "approved\tDana Example\n"
    "approved\tOperations Coordinator, Example Corp.\n"
    "approved\tJoined Example Corp. in 2019.\n"
    "proposed\tMentored two interns.\n"
    "approved\tOperations Planner, Example Corp.\n"
)

# List L1 of spec section 9, for 9.51 (tab-separated; invented).
L1 = (
    "# invented list\n"
    "approved\tLed a team of six engineers at Example Corp.\tnotes/offer-letter.txt\n"
    "approved\tShipped the Example importer in 2021.\n"
    "approved\tJoined Example Corp. in 2019.\tnotes/start.txt\tinvented note\n"
    "approved\tBuilt an end-to-end import pipeline.\n"
    "proposed\tCut build times by forty percent.\tnotes/draft.txt\n"
    "refused\tIncreased revenue tenfold.\n"
)

COORDINATOR = "Operations Coordinator, Example Corp."
METHOD = ("closest approved sentence: the approved entry with the fewest changed words, ties to "
          "the lower entry; shown only, it approves nothing\n")
NONE_CLOSE = ("    closest approved sentence: none (more than half the words differ from every "
              "approved sentence)\n")


def ok(count):
    return "OK    f.txt: %d sentences, all approved (control found)\n" % count


def fail(bad, total):
    return "FAIL  f.txt: %d of %d sentences not approved\n" % (bad, total)


def finding(line, kind, sentence):
    return "f.txt:%d: %s: %s\n" % (line, kind, sentence)


def closest(number, differ, words, sentence):
    return ("    closest approved sentence, entry #%d (%d of %d words differ): %s\n"
            % (number, differ, words, sentence))


STALE = "stale entry #3\nstale entry #5\n"

# Row 9.51 names its own control, "build": its input does not hold the section's "example".
CONTROLS = {51: "build"}

# The known answers: number -> (list text, input text, stale check, expected stdout, exit code).
CASES = {
    45: (L3, "Dana Example\n" + COORDINATOR, False, ok(1), 0),
    46: (L3, "Dana Example " + COORDINATOR, False,
         fail(1, 1) + finding(1, "unlisted", "Dana Example " + COORDINATOR)
         + closest(2, 2, 6, COORDINATOR) + METHOD, 1),
    47: (L3, "Dana Example\nJoined Example Corp. in 2019.", False, ok(2), 0),
    48: (L3, "Dana Example\nMentored two interns.", False,
         fail(1, 1) + finding(2, "proposed, entry #4", "Mentored two interns."), 1),
    49: (L3, "Dana Example\nOperations Analyst, Example Corp.", False,
         fail(1, 1) + finding(1, "unlisted", "Dana Example Operations Analyst, Example Corp.")
         + closest(2, 3, 6, COORDINATOR) + METHOD, 1),
    50: (L3, "Operations Analyst, Example Corp.", False,
         fail(1, 1) + finding(1, "unlisted", "Operations Analyst, Example Corp.")
         + closest(2, 1, 4, COORDINATOR) + METHOD, 1),
    51: (L1, "Cut build times by fifty percent.", False,
         fail(1, 1) + finding(1, "unlisted", "Cut build times by fifty percent.")
         + NONE_CLOSE + METHOD, 1),
    52: (L3, "Dana Example\n" + COORDINATOR, True, ok(1) + STALE, 1),
}


def no_source(statuses):
    """The lines --check-sources adds: no entry of the list has a source or a quote."""
    out = "".join("%s, entry #%d (list line %d): no source\n" % (status, number, number + 1)
                  for number, status in enumerate(statuses, 1) if status != "refused")
    for status in ("approved", "proposed"):
        out += "quotes, %s: 0 found, 0 not found, 0 unreadable, 0 unverified\n" % status
    for status in ("approved", "proposed"):
        out += "sources, %s: %d no source\n" % (status, statuses.count(status))
    return out


# L3's entries as --check-sources reports them; L1's entries #1, #3 and #5 have a source.
CHECKED = {
    L3: no_source(["approved", "approved", "approved", "proposed", "approved"]),
    L1: ("approved, entry #2 (list line 3): no source\n"
         "approved, entry #4 (list line 5): no source\n"
         "quotes, approved: 0 found, 0 not found, 0 unreadable, 0 unverified\n"
         "quotes, proposed: 0 found, 0 not found, 0 unreadable, 0 unverified\n"
         "sources, approved: 2 no source\n"
         "sources, proposed: 0 no source\n"),
}


class LinesCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = tmp.name
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(self.dir)

    def gate(self, list_text, text, stale=False, check=False, control="example"):
        """Write the list and f.txt, run the gate with one control; (code, out, err)."""
        for name, data in ((L3_NAME, list_text), ("f.txt", text)):
            with open(name, "w", encoding="utf-8", newline="") as handle:
                handle.write(data)
        result = claims.run(list_path=L3_NAME, files=["f.txt"], controls=[control],
                            stale_check=stale, check_sources=check)
        return result.exit_code, result.text, result.error

    def known(self, number):
        list_text, text, stale, out, code = CASES[number]
        got = self.gate(list_text, text, stale, control=CONTROLS.get(number, "example"))
        self.assertEqual(got, (code, out, ""))


class KnownAnswers(LinesCase):
    def test_9_45_two_approved_lines_pass(self):
        self.known(45)

    def test_9_46_two_entries_on_one_line_fail_with_the_closest_entry(self):
        self.known(46)

    def test_9_47_a_run_of_two_sentences_on_the_second_line(self):
        self.known(47)

    def test_9_48_a_proposed_line_is_found_on_its_own_line_with_no_closest_line(self):
        self.known(48)

    def test_9_49_one_changed_line_leaves_the_stretch_joined(self):
        self.known(49)

    def test_9_50_a_tie_goes_to_the_lower_entry(self):
        self.known(50)

    def test_9_51_a_proposed_entry_is_never_the_closest(self):
        self.known(51)
        self.assertNotIn("forty", self.gate(L1, CASES[51][1], control=CONTROLS[51])[1])

    def test_9_52_entries_covered_by_lines_count_as_used(self):
        self.known(52)

    def test_9_53_privacy_of_9_45_to_9_52_with_and_without_check_sources(self):
        unheld = ("Cut build times by forty percent.", "Increased revenue tenfold.")
        for number, (list_text, text, stale, out, code) in sorted(CASES.items()):
            for check in (False, True):
                with self.subTest(case=number, check=check):
                    got = self.gate(list_text, text, stale, check,
                                    CONTROLS.get(number, "example"))
                    want = out + (CHECKED[list_text] if check else "")
                    self.assertEqual(got, (code, want, ""))
                    for secret in ("notes/", "invented note", L3_NAME, self.dir,
                                   os.path.realpath(self.dir)) + unheld:
                        self.assertNotIn(secret, got[1])
                    self.assertEqual("Mentored two interns" in got[1], number == 48)


class Lines(LinesCase):
    def test_two_unapproved_lines_in_one_sentence_count_one_sentence(self):
        listed = "refused\tLed Example\nproposed\tShipped Example\n"
        self.assertEqual(
            self.gate(listed, "Led Example\nShipped Example"),
            (1, fail(1, 1) + finding(1, "refused, entry #1", "Led Example")
             + finding(2, "proposed, entry #2", "Shipped Example"), ""))

    def test_a_crlf_break_and_a_lone_cr_are_line_breaks(self):
        self.assertEqual(
            self.gate(L3, "Dana Example\r\n" + COORDINATOR + "\r\nDana Example\rDana Example"),
            (0, ok(2), ""))

    def test_a_line_removed_by_the_hyphen_join_is_not_a_break(self):
        listed = "approved\tLed Example co-\napproved\toperations\n"
        self.assertEqual(
            self.gate(listed, "Led Example co-\noperations"),
            (1, fail(1, 1) + finding(1, "unlisted", "Led Example co- operations")
             + closest(1, 1, 4, "Led Example co-") + METHOD, ""))

    def test_the_longest_run_of_lines_wins(self):
        listed = ("refused\tLed Example\napproved\tLed Example teams\n"
                  "approved\tShipped it\n")
        self.assertEqual(self.gate(listed, "Led Example\nteams\nShipped it"), (0, ok(1), ""))

    def test_no_other_split_is_tried(self):
        listed = "approved\tAlpha Example\napproved\tAlpha\napproved\tExample Beta\n"
        # The longest run from the first line is "Alpha Example", which leaves "Beta" alone, so
        # the stretch stays unlisted although "Alpha" then "Example Beta" would cover it.
        self.assertEqual(
            self.gate(listed, "Alpha\nExample\nBeta"),
            (1, fail(1, 1) + finding(1, "unlisted", "Alpha Example Beta")
             + closest(1, 1, 3, "Alpha Example") + METHOD, ""))

    def test_a_sentence_end_also_cuts_pieces(self):
        listed = ("approved\tDana Example\napproved\tShipped it.\napproved\tLed it.\n"
                  "approved\tBuilt it\n")
        self.assertEqual(
            self.gate(listed, "Dana Example\nShipped it. Led it\nBuilt it\n", control="dana"),
            (0, ok(2), ""), "a sentence end did not cut a piece")

    # Known limit: a stretch with no final full stop and one wrong line is one long finding.
    def test_a_line_with_no_letter_or_digit_is_a_piece_no_entry_covers(self):
        self.assertEqual(
            self.gate(L3, "Dana Example\n---\nDana Example"),
            (1, fail(1, 1) + finding(1, "unlisted", "Dana Example --- Dana Example")
             + closest(1, 2, 4, "Dana Example") + METHOD, ""))

    def test_a_bullet_is_its_own_block_and_its_wrapped_lines_are_tried(self):
        self.assertEqual(
            self.gate(L3, "- Dana Example\n  " + COORDINATOR + "\n- Dana Example"),
            (0, ok(2), ""))


class Closest(LinesCase):
    def test_the_sentence_field_is_printed_as_written_with_its_spaces_collapsed(self):
        self.assertEqual(
            self.gate("approved\t  LED   the Example" + chr(0x200b) + " team.  \n",
                      "Led an Example team."),
            (1, fail(1, 1) + finding(1, "unlisted", "Led an Example team.")
             + closest(1, 1, 4, "LED the Example\\u200b team.") + METHOD, ""))

    # Known limit: each unlisted sentence is compared with every entry of similar length.
    def test_half_the_words_is_close_and_more_is_not(self):
        listed = "approved\tAlpha Beta Gamma Delta Example\n"
        self.assertEqual(
            self.gate("approved\tOne two three Example\n", "One two Example now"),
            (1, fail(1, 1) + finding(1, "unlisted", "One two Example now")
             + closest(1, 2, 4, "One two three Example") + METHOD, ""))
        self.assertEqual(
            self.gate(listed, "Alpha Beta Example"),
            (1, fail(1, 1) + finding(1, "unlisted", "Alpha Beta Example")
             + closest(1, 2, 5, "Alpha Beta Gamma Delta Example") + METHOD, ""))
        self.assertEqual(
            self.gate(listed, "Alpha Example"),
            (1, fail(1, 1) + finding(1, "unlisted", "Alpha Example") + NONE_CLOSE + METHOD, ""))

    def test_one_method_line_for_two_files_and_none_beside_a_dead_one(self):
        for name, data in ((L3_NAME, L3), ("f.txt", "Operations Analyst, Example Corp."),
                           ("g.txt", "Operations Analyst, Example Corp."), ("h.txt", "nothing")):
            with open(name, "w", encoding="utf-8") as handle:
                handle.write(data)
        one = ("FAIL  %s: 1 of 1 sentences not approved\n"
               "%s:1: unlisted: Operations Analyst, Example Corp.\n"
               + closest(2, 1, 4, COORDINATOR))
        result = claims.run(list_path=L3_NAME, files=["f.txt", "g.txt"], controls=["example"])
        self.assertEqual(result.text, one % ("f.txt", "f.txt") + one % ("g.txt", "g.txt") + METHOD)
        result = claims.run(list_path=L3_NAME, files=["h.txt"], controls=["example"])
        self.assertEqual(result.text, "DEAD  h.txt: control not found\n")

    def test_one_word_over_half_is_not_close(self):
        self.assertEqual(
            self.gate("approved\tManaged inventory.\n", "Managed the stock.\n", control="stock"),
            (1, fail(1, 1) + finding(1, "unlisted", "Managed the stock.") + NONE_CLOSE + METHOD,
             ""), "two of three words differing counted as close")

    def test_the_method_line_stays_when_a_later_file_has_no_unlisted_finding(self):
        for name, data in ((L3_NAME, "approved\tManaged inventory.\n"),
                           ("f.txt", "Managed stock.\n"), ("g.txt", "Managed inventory.\n")):
            with open(name, "w", encoding="utf-8") as handle:
                handle.write(data)
        result = claims.run(list_path=L3_NAME, files=["f.txt", "g.txt"], controls=["managed"])
        self.assertEqual(
            (result.exit_code, result.text, result.error),
            (1, fail(1, 1) + finding(1, "unlisted", "Managed stock.")
             + closest(1, 1, 2, "Managed inventory.")
             + "OK    g.txt: 1 sentences, all approved (control found)\n" + METHOD, ""),
            "the method line was not printed once after the later file")

    def test_a_combining_mark_stays_inside_its_word(self):
        word = "Zoq" + chr(0x301) + "a"  # a combining acute accent with no composed form
        self.assertEqual(
            self.gate("approved\tVisit %s hall\n" % word, "Visit %s room" % word, control="visit"),
            (1, fail(1, 1) + finding(1, "unlisted", "Visit %s room" % word)
             + closest(1, 1, 3, "Visit %s hall" % word) + METHOD, ""),
            "a combining mark split its word")


    def test_the_search_matches_a_plain_search_over_every_pair(self):
        # The search skips pairs a word count rules out and stops a table early; neither may
        # change which entry is closest, nor let a tie go to a later entry.
        def plain(first, second):
            row = list(range(len(second) + 1))
            for i, word in enumerate(first, 1):
                new = [i]
                for j, other in enumerate(second, 1):
                    new.append(min(row[j] + 1, new[j - 1] + 1, row[j - 1] + (word != other)))
                row = new
            return row[-1]

        def expected(words, approved):
            best = None
            for number, other, sentence in approved:
                longer = max(len(words), len(other))
                differ = plain(words, other)
                if 2 * differ <= longer and (best is None or differ < best[0]):
                    best = (differ, longer, number, sentence)
            if best is None:
                return NONE_CLOSE.rstrip("\n")
            return closest(best[2], best[0], best[1], best[3]).rstrip("\n")

        rng = random.Random(20261211)
        for case in range(300):
            words = [rng.choice("abcd") for _ in range(rng.randint(0, 8))]
            approved = []
            for number in range(1, rng.randint(1, 5) + 1):
                other = [rng.choice("abcd") for _ in range(rng.randint(0, 8))]
                approved.append((number, other, "entry %d" % number))
            self.assertEqual(claims._closest_line(words, approved), expected(words, approved),
                             "case %d: words %r, approved %r" % (case, words, approved))


if __name__ == "__main__":
    unittest.main()
