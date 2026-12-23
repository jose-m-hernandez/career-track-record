"""The warning lines of ``track-record approve`` (docs/specs/approve.md, Revision 6). The numbers in
the test names are the rows of R6.6. All data is invented."""

import hashlib
import socket
import unittest
from unittest import mock

from tests.test_approve import SOURCE, Case as _Case, entry

from career_track_record import claims

DQ = "dropped qualifier: "
SS = "shifted subject: "
AW = "absolute word not in your source: "
RN = "reason not in your source: "


class Case(_Case):
    def warned(self, source, sentence, quote=None):
        """The listing of one entry, and its warnings without the ``warning:`` prefix. ``/`` in
        ``source`` separates the lines; a quote not given is the source without its final stop."""
        quote = source.rstrip(".") if quote is None else quote
        self.record_files(proposals=entry(sentence, SOURCE, quote),
                          resume="".join(line + "\n" for line in source.split("/")))
        out = self.listing()
        self.assertTrue(out.startswith("offered #1\n"), "the entry was not offered")
        return out, [line[len("    warning: "):] for line in out.splitlines()
                     if line.startswith("    warning: ")]

    def row(self, expected, source, sentence, quote=None):
        self.assertTrue(self.warned(source, sentence, quote)[1] == expected,
                        "not the warnings expected")


class KnownAnswers(Case):
    def test_12_48_helped_dropped(self):
        self.row([DQ + "helped"], "Helped migrate the example billing database.",
                 "Migrated the example billing database.", "migrate the example billing database")

    def test_12_49_we_dropped(self):
        self.row([SS + "we"], "We cut the example ticket backlog in half.",
                 "Cut the example ticket backlog in half.",
                 "cut the example ticket backlog in half")

    def test_12_50_all_added(self):
        self.row([AW + "all"], "Updated the example runbooks",
                 "Updated all the example runbooks.")

    def test_12_51_reason_added(self):
        self.row([RN + "to reduce"], "Updated the example runbooks",
                 "Updated the example runbooks to reduce outages.")

    def test_12_52_faithful_copy(self):
        self.row([], "Helped migrate the example billing database.",
                 "Helped migrate the example billing database.")

    def test_12_53_same_group(self):
        self.row([], "Ran about 40 example tests.", "Ran roughly 40 example tests.")

    def test_12_54_other_sentence(self):
        self.row([], "I helped the intake team. Moved the example archive.",
                 "Moved the example archive.", "Moved the example archive")

    def test_12_55_wrapped(self):
        self.row([DQ + "helped"], "I helped/move the example archive.",
                 "Moved the example archive.", "move the example archive")

    def test_12_56_two_places(self):
        self.row([DQ + "helped"],
                 "I helped move the example archive./Later I did move the example archive.",
                 "Moved the example archive.", "move the example archive")

    def test_12_57_split_claim(self):
        self.row([], "I helped write the example guide and moved the example archive.",
                 "Moved the example archive.", "moved the example archive")

    def test_12_58_wrapped_capital(self):
        self.row([], "I helped move the/Example archive to the new server.",
                 "Moved the Example archive to the new server.",
                 "Example archive to the new server")

    def test_12_59_about_topic(self):
        self.row([], "Wrote documentation about the example API.", "Documented the example API.")

    def test_12_60_help_desk(self):
        self.row([], "Ran the example help desk.", "Ran the example service desk.")

    def test_12_61_team_object(self):
        self.row([], "Trained the team on the example tool.",
                 "Trained staff on the example tool.")

    def test_12_63_escape(self):
        out, warnings = self.warned("Moved the example archive./warning: example text",
                                    "Moved the example archive.", "Moved the example archive")
        self.assertTrue(warnings == [], "a warning from a source line")
        self.assertTrue("\n    line 2: warning: example text\n" in out
                        and out.count("warning:") == 1, "the source line has no line prefix")

    def test_12_64_no_network(self):
        refuse = mock.Mock(side_effect=AssertionError("a call out"))
        with mock.patch.object(socket, "socket", refuse), \
                mock.patch.object(socket, "create_connection", refuse):
            self.test_12_48_helped_dropped()

    def test_12_65_number_dropped(self):
        self.row([DQ + "about"], "Answered about 25 example calls a day.",
                 "Answered 25 example calls a day.")

    def test_12_66_number_left_out(self):
        self.row([], "Answered about 25 example calls a day.", "Answered example calls daily.")

    def test_12_67_most_of(self):
        self.row([DQ + "most of"], "Wrote most of the example reports.",
                 "Wrote the example reports.")

    def test_12_68_part_of_member(self):
        self.row([], "Part of the example committee that chose the new phones.",
                 "Sat on the example committee that chose the new phones.")

    def test_12_69_started_as(self):
        self.row([], "Started as a clerk and was promoted to example shift lead.",
                 "Promoted from clerk to example shift lead.")

    def test_12_70_drafting(self):
        self.row([], "Started a draft of the example handbook.",
                 "Began drafting the example handbook.")

    def test_12_71_department(self):
        self.row([SS + "department"],
                 "The example marketing department launched a loyalty card.",
                 "Launched a loyalty card.")

    def test_12_72_crew_that(self):
        self.row([SS + "crew"], "Worked in an example crew that shipped 1,200 orders.",
                 "Shipped 1,200 orders.")

    def test_12_73_never_every(self):
        self.row([], "Never missed an example shift.", "Attended every example shift.")

    def test_12_74_every_night(self):
        self.row([], "Backed up the example files nightly.",
                 "Backed up the example files every night.")

    def test_12_75_error_free(self):
        self.row([AW + "error-free"], "Proofread the example flyers.",
                 "Proofread the example flyers, error-free.")

    def test_12_76_since_comma(self):
        self.row([RN + "since"], "Switched the example office to a new tool.",
                 "Switched the example office to a new tool, since the old one failed.")

    def test_12_77_same_result(self):
        self.row([], "Reduced example wait times with the shift lead.",
                 "Worked with the shift lead to cut example wait times.")

    def test_12_78_reason_reworded(self):
        self.row([], "Rewrote the example policy because customers were confused.",
                 "Rewrote the example policy, since customers were confused.")

    def test_12_79_under_senior(self):
        self.row([], "Trained example staff under a senior agent.", "Trained example staff.")

    def test_12_80_whole_quote(self):
        self.row([DQ + "helped"],
                 "Helped write the example guide and moved the example archive.",
                 "Moved the example archive.")

    def test_12_81_co_ordinated(self):
        self.row([], "Co-ordinated the example fair.", "Organized the example fair.")

    def test_12_82_we_then_i(self):
        self.row([], "We ran an example shop where I kept the books.",
                 "Kept the books of an example shop.")


class Listing(Case):
    def test_12_62_warnings_are_not_in_the_shown_value_or_the_decision(self):
        sentence = "Migrated the example billing database."
        quote = "migrate the example billing database"
        out, warnings = self.warned("Helped migrate the example billing database.", sentence,
                                    quote)
        self.assertTrue(warnings == [DQ + "helped"], "not the warnings expected")
        with open(self.path("record", "proposals.txt"), "rb") as handle:
            hashed = "%s none\n" % hashlib.sha256(handle.read()).hexdigest()
        context = "    line 1: Helped migrate the example billing database.\n"
        hashed += "1 %s %s\n" % (claims.record_key(claims.prepare(sentence), SOURCE, quote),
                                 hashlib.sha256(context.encode("utf-8")).hexdigest())
        shown = hashlib.sha256(hashed.encode("ascii")).hexdigest()
        self.assertTrue(out.splitlines()[-1] == "shown: " + shown, "warnings entered the hash")
        code, out, _err = self.approve("--proposals", self.path("record", "proposals.txt"),
                                       "--shown", shown, "--yes", "1")
        self.assertTrue((code, out) == (0, "approved, offered #1, now entry #1 in your claims "
                                        "list\n"), "a warning changed the decision")

    def test_warnings_follow_the_lines_in_kind_order_once_each(self):
        out, warnings = self.warned(
            "We helped test the example tool and helped fix it.",
            "Tested all the example tool and all of it to reduce faults.")
        self.assertTrue(warnings == [DQ + "helped", SS + "we", AW + "all", RN + "to reduce"],
                        "not the warnings expected")
        lines = out.splitlines()
        self.assertTrue([x.split()[0] for x in lines[4:9]]
                        == ["line", "warning:", "warning:", "warning:", "warning:"],
                        "the warnings do not follow the line lines")


del _Case

if __name__ == "__main__":
    unittest.main()
