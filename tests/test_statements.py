"""Lines that rest on the person's word (approve.md revision 8, claims.md revision 11, storage.md
revision 10, record-ingest.md revision 4, keyword-polish-checks.md revision 10). The names carry the
rows of the draft's known answers (T1 to T3, K1 to K46). All data is invented."""

import hashlib
import io
import os
import shlex
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

from tests.test_approve import Case as _Case

from career_track_record import claims, cli, tables

F_NAME = "sources/answers/2026-12-22-example.md"
H_NAME = "sources/answers/2026-12-22-wording.md"
G_NAME = "sources/importer-history.txt"
D_NAME = "sources/review-2023.txt"
F_LINES = ["My own account, given 2026-12-22.",
           "I ran the Example importer from plan to launch.",
           "Python, SQL",
           "Warehouse Lead, Example Tool Library | 2022-04 - Present",
           "I moved the example archive to cloud storage.",
           "I helped the example intake team.",
           "- Forklift, inventory",
           "I cut intake time by 40 percent."]
F_TEXT = "\n\n".join(F_LINES) + "\n"
H_TEXT = ("Drafted by my app. I read each line and said it is true, 2026-12-22.\n\n"
          "Support lead who calms busy front desks.\n")
G_TEXT = "4f2a91c 2021-03-04 Alex Rivera: Ship the Example importer\n"
D_TEXT = "Alex cut intake time for the whole desk.\n"

RAN = "Ran the Example importer from plan to launch in 2021."
SHIP = "2021-03-04 Alex Rivera: Ship the Example importer"
RAN_OWN = "I ran the Example importer from plan to launch"
HEADING = "Warehouse Lead, Example Tool Library | 2022-04 - Present"
OWN = "your own words: "
WORDING = "confirmed wording: "
SUMMARY = "Support lead who calms busy front desks."

QUESTION = ("Are these your own words, or wording you confirmed? If the label on a statement is "
            "wrong, change it in your proposals file and list again; this command cannot tell "
            "who wrote the words.\n")
K1_PROPOSALS = ("proposed\t" + RAN + "\t" + G_NAME + "\n"
                "quote\t" + SHIP + "\n"
                "statement\t" + OWN + RAN_OWN + "\t" + F_NAME + "\n"
                "proposed\tPython, SQL\n"
                "statement\t" + OWN + "Python, SQL\t" + F_NAME + "\n")
K1_LISTING = (
    "offered #1\n"
    "    sentence: " + RAN + "\n"
    "    source: " + G_NAME + "\n"
    "    quote: " + SHIP + "\n"
    "    line 1: 4f2a91c " + SHIP + "\n"
    "    your own words, beside the document: " + RAN_OWN + "\n"
    "    statement file: " + F_NAME + "\n"
    "    statement line 1: My own account, given 2026-12-22.\n"
    "    statement line 3: I ran the Example importer from plan to launch.\n"
    "    statement line 5: Python, SQL\n"
    "    in neither: in\n"
    "offered #2\n"
    "    sentence: Python, SQL\n"
    "    your own words, no document: Python, SQL\n"
    "    statement file: " + F_NAME + "\n"
    "    statement line 3: I ran the Example importer from plan to launch.\n"
    "    statement line 5: Python, SQL\n"
    "    statement line 7: " + HEADING + "\n"
    "    nothing else backs this line: the statement is the sentence itself\n"
    + QUESTION +
    "shown: 856ff58bddb9573b03dc92b1630477cde551ec3e873115f61bcdaa837949c8cd\n")
DIGEST_1 = "c7a10e80593141801fa464c51598a2faf4da890fdfaffcfe0eaab5a2a35a2008"
DIGEST_2 = "5343905c543ac340d851a9f0a322fc6c547832bc0bf3c364812d0532a9bdd3aa"
SHORT_2 = "6b809e3960ede2e2191deabe0227fb9b1050c43e82ad31d8b63a175d40e3ae06"

# The entry of approve.md revision 9. W_SHOWN and W_DIGEST are what 85853ff2 gives for these files.
W_NAME = "sources/answers/2026-12-23-example.md"
W_SENTENCE = "Migrated the example billing database."
W_QUOTE = "migrate the example billing database"
W_WORDS = OWN + "I moved the example billing database with two others"
W_WARNING = "    warning: dropped qualifier: helped\n"
W_SHOWN = "d6b38ab4a6fabb5fdd38a6e421d1dabfab13a1e6356f0fe3cbb3ae90de44cc7e"
W_DIGEST = "9104a767a4ad571c40b521119fe7eb9b7ae878ea336d0c782d25b0e24aadaec5"


def proposal(sentence, statement=None, file=F_NAME, source="", quote=None):
    text = "proposed\t" + sentence + ("\t" + source if source else "") + "\n"
    if quote is not None:
        text += "quote\t" + quote + "\n"
    if statement is not None:
        text += "statement\t" + statement + "\t" + file + "\n"
    return text


class Case(_Case):
    layout = 2

    def setUp(self):
        super().setUp()
        self.write("record/layout.txt", "record folder layout %d\n" % self.layout)
        os.makedirs(self.path("record", "record"), exist_ok=True)
        for name, text in ((F_NAME, F_TEXT), (H_NAME, H_TEXT), (G_NAME, G_TEXT),
                           (D_NAME, D_TEXT)):
            self.write("record/" + name, text)

    def propose(self, text):
        self.write("record/proposals.txt", text)

    def block(self, text):
        self.propose(text)
        return self.listing()

    def offered(self, text, *ends):
        out = self.block(text)
        self.assertTrue(out.startswith("offered #1\n"), "not as expected")
        for end in ends:
            self.assertTrue(end in out, "not as expected")
        return out

    def not_offered(self, text, reason):
        out = self.block(text)
        self.assertTrue(out.startswith("not offered, proposal entry #1: %s\n" % reason), "not as expected")

    def yes(self, numbers="1"):
        shown = self.listing().splitlines()[-1].split()[1]
        return self.approve("--proposals", self.path("record", "proposals.txt"),
                            "--shown", shown, "--yes", numbers)

    def k2(self):
        self.propose(K1_PROPOSALS)
        code, out, err = self.yes("1,2")
        self.assertTrue(((code, err)) == ((0, "")), "the two values differ")
        return out

    def csv(self, name):
        header, rows = tables.read(self.path("record", "record", name))
        return [dict(zip(header, row)) for row in rows]

    def put_claims(self, rows):
        columns = list(claims.LAYOUT_COLUMNS)
        data = tables.data(columns, [[row.get(c, "") for c in columns] for row in rows])
        os.makedirs(self.path("record", "record"), exist_ok=True)
        with open(self.path("record", "record", "claims.csv"), "wb") as handle:
            handle.write(data)

    def claims(self, *options, text=None):
        self.write("record/page.txt", text or (RAN + "\n\nPython, SQL\n"))
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = cli.main(["claims", "--list", self.path("record", "record", "claims.csv"),
                             "--control", "Python", "--control", "example"] + list(options)
                            + [self.path("record", "page.txt")], environ=self.env)
        return code, out.getvalue() + err.getvalue()

    def both(self):
        return self.claims("--require-local-sources", "--require-approval-record")


class Listing(Case):
    def test_k1_listing_and_shown(self):
        self.assertTrue((self.block(K1_PROPOSALS)) == (K1_LISTING), "the two values differ")

    def test_k2_approve_writes_the_two_rows(self):
        out = self.k2()
        self.assertTrue((out) == ("approved, offered #1, now entry #1 in your claims list, with your "
                         "own words beside the document\napproved, offered #2, now entry #2 in "
                         "your claims list, on your own words, no document\n"), "the two values differ")
        first, second = self.csv("claims.csv")
        self.assertTrue(((first["source"], first["quote"], first["own-statement"],
                          first["statement-file"], first["id"])) == ((G_NAME, SHIP, OWN + RAN_OWN, F_NAME, "c1")), "the two values differ")
        self.assertTrue(((second["source"], second["quote"], second["own-statement"],
                          second["statement-file"])) == (("", "", OWN + "Python, SQL", F_NAME)), "the two values differ")
        self.assertTrue(([row["key"] for row in self.csv("approvals.csv")]) == ([DIGEST_1, DIGEST_2]), "the two values differ")

    def test_t1_confirmed_wording(self):
        self.offered(proposal(SUMMARY, WORDING + SUMMARY, H_NAME),
                     "    confirmed wording, no document: " + SUMMARY + "\n",
                     "    nothing else backs this line: the statement is the sentence itself\n")

    def test_t2_a_name_with_a_digit(self):
        out = self.offered(proposal("Moved the example archive to S3.",
                                    OWN + "I moved the example archive to cloud storage"),
                           "    in neither: s3\n")
        self.assertTrue("figures on your word alone" not in out, "not as expected")

    def test_t3_a_verb_that_grew(self):
        self.offered(proposal("Directed the example intake team.",
                              OWN + "I helped the example intake team"),
                     "    in neither: directed\n")

    def test_k3_label_changed_refuses_the_old_shown(self):
        self.propose(proposal(SUMMARY, WORDING + SUMMARY, H_NAME))
        shown = self.listing().splitlines()[-1].split()[1]
        self.propose(proposal(SUMMARY, OWN + SUMMARY, H_NAME))
        code, _out, err = self.approve("--proposals", self.path("record", "proposals.txt"),
                                       "--shown", shown, "--yes", "1")
        self.assertTrue((code) == (2), "the two values differ")
        self.assertTrue("the --shown value does not match this listing" in err, "not as expected")
        self.assertFalse(os.path.exists(self.path("record", "record", "claims.csv")), "not as expected")

    def test_k4_heading(self):
        self.offered(proposal(HEADING, OWN + HEADING),
                     "    figures on your word alone: 2022-04\n"
                     "    nothing else backs this line: the statement is the sentence itself\n")

    def test_k5_not_a_whole_line(self):
        self.not_offered(proposal("Python", OWN + "Python"), "fewer than three words")

    def test_k6_k8_a_figure_in_neither(self):
        reason = "a figure in the sentence is in neither the quote nor the statement"
        self.not_offered(proposal(RAN, OWN + RAN_OWN), reason)
        self.not_offered(proposal("Cut intake time by 60 percent.",
                                  OWN + "I cut intake time by 40 percent", source=D_NAME,
                                  quote="cut intake time"), reason)

    def test_k7_figure_on_your_word(self):
        self.offered(proposal("Cut intake time by 40 percent.",
                              OWN + "I cut intake time by 40 percent", source=D_NAME,
                              quote="cut intake time"),
                     "    figures on your word alone: 40 percent\n")

    def test_k7_the_block_ends_with_the_figures_line(self):
        out = self.offered(proposal("Cut intake time by 40 percent.",
                                    OWN + "I cut intake time by 40 percent", source=D_NAME,
                                    quote="cut intake time"))
        self.assertTrue(out.split(QUESTION)[0].endswith(
            "    figures on your word alone: 40 percent\n"), "the block does not end as expected")

    def test_k9_answers_file_as_source(self):
        reason = "source is under sources/answers/; put it on a statement line"
        self.not_offered(proposal(RAN_OWN + ".", source=F_NAME, quote=RAN_OWN), reason)

    def test_k10_document_as_statement_file(self):
        self.not_offered(proposal("Ship the Example importer.",
                                  OWN + "Ship the Example importer", G_NAME),
                         "statement file is not a file under sources/answers/")

    def test_k11_statement_not_found(self):
        self.not_offered(proposal("Designed the Example importer.",
                                  OWN + "I designed the Example importer"), "statement not found")

    def test_k14_in_neither(self):
        self.offered(proposal("Designed the Example importer from plan to launch.", OWN
                              + "I ran the Example importer from plan to launch."),
                     "    in neither: designed\n")

    def test_k23_bullet_is_a_whole_line(self):
        self.offered(proposal("Forklift, inventory", OWN + "Forklift, inventory"),
                     "    nothing else backs this line: the statement is the sentence itself\n")

    def test_k24_no_label(self):
        self.not_offered(proposal("Python, SQL", "Python, SQL"),
                         'the statement has no label; start it with "your own words: " or '
                         '"confirmed wording: "')

    def test_k33_no_statement_prints_as_before(self):
        out = self.offered(proposal("Shipped the Example importer in 2021.", source=G_NAME,
                                    quote="Ship the Example importer"))
        self.assertTrue("in neither" not in out and QUESTION not in out, "not as expected")

    def test_k44_quote_beside_says_no_nothing_else_line(self):
        sentence = RAN_OWN + "."
        self.write("record/sources/old-notes.txt", sentence + "\n")
        out = self.offered(proposal(sentence, OWN + sentence, source="sources/old-notes.txt",
                                    quote=RAN_OWN))
        self.assertTrue("nothing else backs" not in out, "not as expected")

    def test_warning_lines_with_a_statement(self):
        self.write("record/sources/old.txt", "Helped migrate the example billing database.\n")
        quote = "migrate the example billing database"
        sentence = "Migrated the example billing database."
        plain = self.block(proposal(sentence, source="sources/old.txt", quote=quote))
        self.assertTrue("    warning: " in plain, "not as expected")
        stated = self.block(proposal(sentence, OWN + "I ran the Example importer from plan to "
                                     "launch", source="sources/old.txt", quote=quote))
        self.assertTrue(stated.startswith("offered #1\n") and W_WARNING in stated,
                        "not as expected")

    def wk(self, statement=True, quoted=True):
        """The entry of approve.md revision 9, and its listing."""
        self.write("record/sources/old.txt", "Helped migrate the example billing database.\n")
        self.write("record/" + W_NAME,
                   "I moved the example billing database with two others.\n")
        return self.block(proposal(W_SENTENCE, W_WORDS if statement else None, W_NAME,
                                   "sources/old.txt" if quoted else "",
                                   W_QUOTE if quoted else None))

    def test_wk1_warning_between_the_line_and_the_statement(self):
        self.assertTrue("    line 1: Helped migrate the example billing database.\n" + W_WARNING
                        + "    your own words, beside the document: " in self.wk(),
                        "the three lines are not in a row")

    def test_wk2_no_statement_warns_the_same(self):
        out = self.wk(statement=False)
        self.assertTrue(W_WARNING in out, "the warning is missing")
        self.assertTrue(out.count("warning: ") == 1, "not exactly one warning")

    def test_wk3_no_quote_no_warning(self):
        out = self.wk(quoted=False)
        self.assertTrue(out.startswith("offered #1\n"), "not as expected")
        self.assertTrue("warning: " not in out, "a warning with no quote")

    def test_wk4_shown_and_key_as_before(self):
        out = self.wk()
        self.assertTrue(out.splitlines()[-1] == "shown: " + W_SHOWN, "not the shown: value")
        self.assertTrue(claims.record_key(claims.prepare(W_SENTENCE), "sources/old.txt", W_QUOTE,
                                          (W_WORDS, W_NAME)) == W_DIGEST, "not the key")
        code, _out, err = self.approve("--proposals", self.path("record", "proposals.txt"),
                                       "--shown", W_SHOWN, "--yes", "1")
        self.assertEqual(code, 0, "the yes did not exit 0")
        self.assertTrue(err == "", "the yes printed on stderr")
        self.assertTrue([row["key"] for row in self.csv("approvals.csv")] == [W_DIGEST],
                        "not the one row with that key")

    def test_reader_refusals(self):
        line = "statement\t" + OWN + "Python, SQL\t" + F_NAME + "\n"
        for text, reason in (
                (line, "a statement line comes before the first entry"),
                ("proposed\tPython, SQL\n" + line + line, "entry #1 has two statement lines"),
                (proposal("Python, SQL", OWN), "entry #1 has an empty statement"),
                (proposal("Python, SQL", OWN + "Python, SQL", ""),
                 "entry #1 has a statement but no statement file"),
                ("proposed\tPython, SQL\n" + line[:-1] + "\tmore\n",
                 "entry #1 has a statement line with a fourth field"),
                ("proposed\tPython, SQL\n", "entry #1 has no source"),
                ("proposed\tPython, SQL\t" + G_NAME + "\n" + line,
                 "entry #1 has no quote")):
            self.propose(text)
            self.refused(reason)


class Claims(Case):
    def test_k15_both_checks(self):
        self.k2()
        code, out = self.both()
        self.assertTrue((code) == (0), "the two values differ")
        self.assertTrue((out.splitlines()[1:]) == ([
            "approved, entry #2: your own words, no document",
            "quotes, approved: 1 found, 0 not found, 0 unreadable, 0 unverified",
            "quotes, proposed: 0 found, 0 not found, 0 unreadable, 0 unverified",
            "sources, approved: 0 no source",
            "sources, proposed: 0 no source",
            "statements, approved: 2 found, 0 not found, 0 unreadable, 0 unverified; 1 with no "
            "document",
            "statements, proposed: 0 found, 0 not found, 0 unreadable, 0 unverified; 0 with no "
            "document"]), "the two values differ")

    def test_k16_statement_edited(self):
        self.k2()
        self.write("record/" + F_NAME, F_TEXT.replace("I ran the", "I helped with the"))
        code, out = self.both()
        self.assertTrue((code) == (1), "the two values differ")
        self.assertTrue("approved, entry #1: statement not found\n" in out, "not as expected")
        self.assertTrue("quotes, approved: 1 found" in out, "not as expected")

    def test_k17_k25_moved_or_relabelled_has_no_record(self):
        self.k2()
        first, second = self.csv("claims.csv")
        self.put_claims([first, dict(second, quote="Python, SQL", source=F_NAME,
                                     **{"own-statement": "", "statement-file": ""})])
        code, out = self.both()
        self.assertTrue((code) == (1), "the two values differ")
        self.assertTrue("approved, entry #2: no approval record\n" in out, "not as expected")
        self.put_claims([first, dict(second, **{"own-statement": WORDING + "Python, SQL"})])
        code, out = self.both()
        self.assertTrue(code == 1 and "approved, entry #2: no approval record\n" in out, "not as expected")

    def test_k18_withdraw_writes_two_rows(self):
        self.k2()
        code, _out, _err = self.approve("--withdraw", "2")
        self.assertTrue((code) == (0), "the two values differ")
        rows = self.csv("approvals.csv")[2:]
        self.assertTrue(([(r["decision"], r["key"], r["shown"]) for r in rows]) == ([("withdrawn", DIGEST_2, "none"), ("withdrawn", SHORT_2, "none")]), "the two values differ")
        code, out = self.both()
        self.assertTrue((code) == (1), "the two values differ")
        self.assertTrue("approval withdrawn, entry #2\n" in out, "not as expected")

    def test_k34_k35_withdrawal_reaches_other_evidence_until_a_new_yes(self):
        self.k2()
        first, second = self.csv("claims.csv")
        other = dict(second, **{"own-statement": WORDING + "Python, SQL"})
        bare = dict(second, **{"own-statement": "", "statement-file": ""})
        record = self.path("record", "record", "approvals.csv")

        def yes(row):
            stated = ((row["own-statement"], row["statement-file"])
                      if row["own-statement"] else None)
            key = claims.record_key("python, sql", row["source"], row["quote"], stated)
            with open(record, "a", encoding="utf-8", newline="") as handle:
                handle.write(tables.row_text(["2026-12-23", "approved", key, "none"]))

        yes(other)
        yes(bare)
        self.assertTrue((self.approve("--withdraw", "2")[0]) == (0), "the two values differ")
        for row in (other, bare):
            self.put_claims([first, row])
            code, out = self.both()
            self.assertTrue(code == 1 and "approval withdrawn, entry #2\n" in out, "not as expected")
        yes(other)
        self.put_claims([first, other])
        self.assertTrue((self.both()[0]) == (0), "the two values differ")
        self.put_claims([first, second])
        self.assertTrue("approval withdrawn, entry #2\n" in self.both()[1], "not as expected")

    def test_k36_the_same_sentence_twice(self):
        self.k2()
        first, second = self.csv("claims.csv")
        self.put_claims([first, second, dict(second, **{"own-statement": "",
                                                        "statement-file": ""})])
        code, out = self.both()
        self.assertTrue((code) == (2), "the two values differ")
        self.assertTrue("entries #2 and #3 are the same sentence" in out, "not as expected")
        self.assertTrue("entries #2 and #3" in self.approve("--withdraw", "2")[2], "not as expected")

    def test_k39_a_three_value_yes_never_counts(self):
        self.k2()
        with open(self.path("record", "record", "approvals.csv"), "wb") as handle:
            handle.write(tables.data(list(claims.RECORD_COLUMNS),
                                     [["2026-12-23", "approved", DIGEST_1, "none"],
                                      ["2026-12-23", "approved", SHORT_2, "none"]]))
        code, out = self.both()
        self.assertTrue(code == 1 and "approved, entry #2: no approval record\n" in out, "not as expected")

    def test_k21_k28_quotes_from_answers_files(self):
        self.put_claims([{"status": "approved", "sentence": "Python, SQL", "source": F_NAME,
                          "quote": "Python, SQL"}])
        code, out = self.claims("--check-sources", text="Python, SQL\n")
        self.assertTrue((code) == (0), "the two values differ")
        self.assertTrue(out.endswith(
            "sources, proposed: 0 no source\n"
            "quotes from your answers files, not documents: approved 1, proposed 0\n"), "not as expected")
        self.put_claims([{"status": "approved", "sentence": "Python, SQL",
                          "source": "sources/note.txt", "quote": "Python, SQL"}])
        code, out = self.claims("--require-local-sources", text="Python, SQL\n")
        self.assertTrue(code == 1 and "source unverified" in out, "not as expected")

    def test_statement_file_outside_answers_is_unverified(self):
        self.put_claims([{"status": "approved", "sentence": "Python, SQL",
                          "own-statement": OWN + "Ship the Example importer",
                          "statement-file": G_NAME}])
        code, out = self.claims("--require-local-sources", text="Python, SQL\n")
        self.assertTrue(code == 1 and "approved, entry #1: statement file unverified\n" in out, "not as expected")
        self.assertTrue((self.claims("--check-sources", text="Python, SQL\n")[0]) == (0), "the two values differ")

    def test_k27_repeated_column_and_no_label(self):
        with open(self.path("record", "proposals.txt"), "wb"):
            pass
        path = self.path("record", "record", "claims.csv")
        with open(path, "wb") as handle:
            handle.write(tables.data(["status", "sentence", "own-statement", "own-statement"], []))
        code, out = self.claims()
        self.assertTrue(code == 2 and "claims.csv has the own-statement column more than once"
                        in out, "not as expected")
        self.put_claims([{"status": "approved", "sentence": "Python, SQL",
                          "own-statement": "Python, SQL", "statement-file": F_NAME}])
        code, out = self.claims()
        self.assertTrue(code == 2 and "entry #1 has a statement with no label" in out, "not as expected")


class LayoutOne(Case):
    layout = 1

    def test_k20_layout_one_cannot_hold_a_statement(self):
        out = self.block(K1_PROPOSALS)
        reason = "your record folder cannot hold a statement yet; run track-record upgrade"
        for number in (1, 2):
            self.assertTrue("not offered, proposal entry #%d: %s\n" % (number, reason) in out, "not as expected")

    def test_k26_k46_upgrade(self):
        columns = list(claims.LIST_COLUMNS)
        rows = [["approved", "Line number %d here." % n, "", "", "", "c%d" % n, ""]
                for n in range(1, 4)]
        with open(self.path("record", "record", "claims.csv"), "wb") as handle:
            handle.write(tables.data(columns, rows))
        self.write("record/README.md", "# Mine\nMy note: the 2022 dates are from my old "
                   "badge.\n")
        before = self.snapshot()
        folder = self.record

        def upgrade(*args):
            out, err = io.StringIO(), io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                code = cli.main(["upgrade", "--folder", folder] + list(args), environ=self.env)
            return code, out.getvalue() + err.getvalue()

        self.assertTrue((upgrade()) == ((0, (
            "Upgrading %s would:\n"
            "- add the columns own-statement and statement-file to record/claims.csv, blank in "
            "each of its 3 rows\n"
            "- change layout.txt from layout 1 to layout 2\n"
            "- add what the two columns hold to the end of README.md\n"
            "Nothing is moved or deleted. Run again with --yes to do it.\n") % folder)), "the two values differ")
        self.assertTrue(self.snapshot() == before, "a dry run changed something")
        no_roles = ("upgrade does not make record/roles.txt, which the roles command and claims "
                    "--placement read; to make it, run track-record setup --folder {0}, which "
                    "also makes {0} your record folder\n").format(shlex.quote(folder))
        self.assertTrue((upgrade("--yes")) == ((0, "upgraded %s to layout 2; no approval changed\n" % folder + no_roles)), "the two values differ")
        header, found = tables.read(self.path("record", "record", "claims.csv"))
        self.assertTrue((header) == (columns + ["own-statement", "statement-file"]), "the two values differ")
        self.assertTrue((found) == ([row + ["", ""] for row in rows]), "the two values differ")
        with open(self.path("record", "README.md"), encoding="utf-8") as handle:
            readme = handle.read()
        self.assertTrue(readme.startswith("# Mine\nMy note: the 2022 dates are from my old "
                                          "badge.\n"), "not as expected")
        self.assertTrue((readme.count("- `own-statement`: ")) == (1), "the two values differ")
        after = self.snapshot()
        self.assertTrue((upgrade("--yes")) == ((0, "%s already follows layout 2; nothing to do\n" % folder)), "the two values differ")
        self.assertTrue(self.snapshot() == after, "not as expected")

    def upgrade_run(self, *extra):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = cli.main(["upgrade", "--folder", self.record] + list(extra), environ=self.env)
        return code, out.getvalue(), err.getvalue()

    def test_upgrade_refuses_a_record_folder_that_leads_outside(self):
        outside = self.path("outside")
        os.mkdir(outside)
        inner = self.path("record", "record")
        os.rmdir(inner)
        os.symlink(outside, inner)
        message = ("%s is a link that leads outside the record folder %s, so nothing is "
                   "written there. Make it a plain folder inside the record folder, then try "
                   "again" % (inner, self.record))
        for extra in ((), ("--yes",)):
            code, out, err = self.upgrade_run(*extra)
            self.assertTrue(code == 2 and message in err and out == "", "not refused as expected")
            self.assertTrue(os.listdir(outside) == [], "something was written outside")
            with open(self.path("record", "layout.txt"), "rb") as handle:
                self.assertTrue(handle.read() == b"record folder layout 1\n",
                                "the layout changed")

    def test_upgrade_refuses_a_record_folder_that_leads_outside_with_no_layout_file(self):
        outside = self.path("outside")
        os.mkdir(outside)
        inner = self.path("record", "record")
        os.rmdir(inner)
        os.symlink(outside, inner)
        os.remove(self.path("record", "layout.txt"))
        message = ("%s is a link that leads outside the record folder %s, so nothing is "
                   "written there. Make it a plain folder inside the record folder, then try "
                   "again" % (inner, self.record))
        earlier = self.path("record", "claims-list.txt")
        for with_earlier_list in (False, True):
            if with_earlier_list:
                with open(earlier, "wb") as handle:
                    handle.write(b"# an invented earlier list with no entry\n")
            before = sorted(os.listdir(self.record))
            for extra in ((), ("--yes",)):
                with self.subTest(with_earlier_list=with_earlier_list, extra=extra):
                    code, out, err = self.upgrade_run(*extra)
                    self.assertTrue(code == 2 and message in err and out == "",
                                    "not refused as expected")
                    self.assertTrue(os.listdir(outside) == [], "something was written outside")
                    self.assertTrue(sorted(os.listdir(self.record)) == before,
                                    "something was made in the record folder")

    def upgrade_with_a_write_in_between(self, rows):
        """Run upgrade --yes while another writer saves claims.csv holding ``rows``, once, just
        after upgrade has built its new table. Returns the table left."""
        path = self.path("record", "record", "claims.csv")
        real = tables.data
        other = real(list(claims.LIST_COLUMNS), rows)
        written = []

        def build(header, cells):
            made = real(header, cells)
            if not written:
                written.append(True)
                with open(path, "wb") as handle:
                    handle.write(other)
            return made

        with mock.patch.object(tables, "data", build):
            code, _out, _err = self.upgrade_run("--yes")
        self.assertTrue(written, "the other write was not made")
        self.assertTrue(code == 0, "upgrade did not exit 0")
        return tables.read(path)

    def test_upgrade_keeps_a_row_added_while_it_runs(self):
        first = ["approved", "Line number 1 here.", "", "", "", "c1", ""]
        added = ["approved", "Line number 2 here.", "", "", "", "c2", ""]
        with open(self.path("record", "record", "claims.csv"), "wb") as handle:
            handle.write(tables.data(list(claims.LIST_COLUMNS), [first]))
        header, found = self.upgrade_with_a_write_in_between([first, added])
        self.assertTrue(header == list(claims.LAYOUT_COLUMNS), "the two columns are not there")
        self.assertTrue(found == [first + ["", ""], added + ["", ""]], "a row was lost")

    def test_upgrade_keeps_a_claims_file_made_while_it_runs(self):
        added = ["approved", "Line number 1 here.", "", "", "", "c1", ""]
        header, found = self.upgrade_with_a_write_in_between([added])
        self.assertTrue(header == list(claims.LAYOUT_COLUMNS), "the two columns are not there")
        self.assertTrue(found == [added + ["", ""]], "a row was lost")


class Figures(unittest.TestCase):
    def test_the_figures_table(self):
        from career_track_record import statements
        for text, want in (
                ("Cut costs by $1,318.50 and 40% in March 2021.",
                 ["$1,318.50", "40%", "march 2021"]),
                ("Moved S3 and Q4 data for a 3rd party", ["3rd"]),
                ("Led forty-two people and 3 million rows", ["forty-two", "3 million"]),
                ("2019-2023, 04/2022, 2022-04-01", ["2019", "2023", "04/2022", "2022-04-01"]),
                ("the 2019-20 season", ["2019", "20"]),
                ("2022-13, 2022-04-99 and 13/2022",
                 ["2022", "13", "2022-04", "99", "13", "2022"]),
                ("2010-12, 03/04/2022 and March 3, 2021",
                 ["2010-12", "03/04/2022", "march 3, 2021"])):
            found = [f.text for f in statements.figures(claims.prepare(text))]
            self.assertTrue((found) == (want), "the two values differ")


if __name__ == "__main__":
    unittest.main()