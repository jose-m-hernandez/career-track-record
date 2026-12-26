"""Tests for ``track-record polish lock`` and ``polish compare``
(docs/specs/keyword-polish-checks.md, section 3).

One test for each row of the table in section 3.6, named for its row, then tests for rules of
section 3 that no row covers. The fixtures are the spec's own and are invented: Alex Rivera is not
a real person. The command runs in this process through ``cli.main``. The account's home folder
is a scratch one, given by replacing the user-database lookup here, in the test; the command has
nothing that does that, and no test reads the real account's config."""

from contextlib import redirect_stderr, redirect_stdout
import csv
import hashlib
from io import StringIO
import json
import os
import tempfile
import threading
import unittest
from unittest.mock import patch

from career_track_record import claims, cli, polish, record_ingest, tables

PC = ("Records Clerk, Example County Office\n"
      "You will handle filing and indexing.\n"
      "Payroll support is a plus.\n")
PA = ("Alex Rivera\n"
      "Summary: Records clerk, six years of filing.\n"
      "- Provided assistance with the indexing of 40 folders.\n"
      "- Handled filing for three county offices.\n"
      "Skills: scheduling, front desk\n")
LINE_3 = "- Provided assistance with the indexing of 40 folders."
RA = PA.replace(LINE_3, "- Helped index 40 folders.")
CA = ("Provided assistance with the indexing of 40 folders.",
      "Handled filing for three county offices.",
      "Alex Rivera",
      "Summary: Records clerk, six years of filing.",
      "Skills: scheduling, front desk")
CA2 = CA + ("Helped index 40 folders.",)
ASSISTED = "Assisted with indexing 40 folders."
F1 = ("f1", "indexed 40 folders, support role")
F2 = ("f2", "filing, three offices")
REVIEWED_A = "6\tf1\tAlex Rivera, 2026-12-20, read against f1, support role kept\n"  # P3-R's file
TELLS_A = "removed a wordy opening; no other finding\n"
COLUMNS = ("lines", "term", "variants", "value", "initial", "evidence", "skip", "decision",
           "final", "flag", "limit")
JOB_TITLE = {"lines": "1", "value": "other", "skip": "none: the job title"}
FILING = {"lines": "2", "term": "filing", "value": "required", "initial": "3",
          "evidence": "summary, bullet at line 4", "final": "2",
          "flag": "cut: skills entry replaced"}
INDEXING = {"lines": "2", "term": "indexing", "variants": "index;indexed", "value": "required",
            "initial": "0", "evidence": "bullet at line 3",
            "decision": "accept: the posting allows it", "final": "1"}
PAYROLL = {"lines": "3", "term": "payroll", "value": "distinctive", "initial": "0",
           "skip": "skip: no supporting work", "decision": "decline: no supporting work",
           "final": "0"}
TC2_ROWS = (JOB_TITLE, FILING, INDEXING, PAYROLL)
FRONT_DESK = ("--control", "front desk")
NO_RECORD = ("cannot run: no usable record folder is set up in your account's home folder (polish "
             "ignores HOME); run track-record setup --folder <folder> with HOME set to your "
             "account's home folder\n")
TOO_BROAD = ("cannot run: the record folder is too broad: it is /, your home folder or a folder "
             "above it\n")
MEANING = ("Meaning: not checked. Matching rows and a clean claims check do not show that the "
           "wording kept the meaning; a reviewer reads each changed passage against its claim.")
PLANTED = "\x1b[2J"
REASON = "Alex Rivera, 2026-12-20, fact f1 corrected"


def sha256(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


TC2 = "\n".join(["posting-sha256: " + sha256(PC), "", "\t".join(COLUMNS)]
                + ["\t".join(row.get(name, "") for name in COLUMNS) for row in TC2_ROWS]) + "\n"


class PolishCase(unittest.TestCase):
    """A scratch place holding a home folder, the record folder ``rec`` with the lists in
    ``rec/lists/`` and the sources in ``rec/sources/``, and a work folder for the texts."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = os.path.realpath(temp.name)
        self.home = self.path("home")
        self.rec = self.path("rec")
        for name in ("home", "rec/lists", "rec/sources", "work"):
            os.makedirs(self.path(name))
        self.config(self.home, self.rec)
        self.use_home(self.home)
        self.write("work/PA", PA)
        self.write("work/RA", RA)
        self.write("work/tells-A", TELLS_A)
        self.write("work/reviewed-A", REVIEWED_A)
        self.write("work/TC2", TC2)
        self.write("work/PC", PC)
        self.approvals = []
        self.claims("CA", CA)
        self.claims("CA2", CA2)
        self.facts(F1, F2)

    # ---- the scratch place

    def path(self, name):
        return os.path.join(self.dir, *name.split("/"))

    def write(self, name, text):
        path = self.path(name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="") as handle:
            handle.write(text)
        return path

    def read(self, name):
        with open(self.path(name), encoding="utf-8", newline="") as handle:
            return handle.read()

    def config(self, home, folder):
        path = os.path.join(home, ".config", "track-record", "config.json")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as handle:
            json.dump({"config-version": 1, "record-folder": folder}, handle)

    def use_home(self, home):
        """Give ``polish`` this home folder by replacing the user-database lookup in process."""
        entry = polish.pwd.struct_passwd(("alex", "x", 0, 0, "", home, "/bin/sh"))
        replaced = patch.object(polish.pwd, "getpwuid", lambda _uid: entry)
        replaced.start()
        self.addCleanup(replaced.stop)

    def claims(self, name, sentences, sources=None):
        """The claims list rec/lists/<name>.txt, every sentence approved in the one approval
        record beside the lists. Each entry cites a file in rec/sources/ that is written here
        and holds its sentence; ``sources`` replaces the cited source of an entry, by number."""
        lines = []
        for number, sentence in enumerate(sentences, 1):
            source = (sources or {}).get(number)
            if source is None:
                file_name = sha256(sentence)[:8] + ".txt"
                self.write("rec/sources/" + file_name, "Old text. %s More.\n" % sentence)
                source = "../sources/" + file_name
            lines += ["approved\t%s\t%s" % (sentence, source), "quote\t" + sentence]
            self.approvals.append("2026-12-20\tapproved\t%s\tx\n" % claims.record_key(
                claims.prepare(sentence), source, sentence))
        self.write("rec/lists/approvals.tsv", "".join(self.approvals))
        return self.write("rec/lists/%s.txt" % name, "\n".join(lines) + "\n")

    def facts(self, *rows, name="FA"):
        return self.write("rec/lists/%s.tsv" % name,
                          "".join("\t".join(row) + "\n" for row in (("id", "statement"),) + rows))

    # ---- the commands

    def cli(self, *args, environ=None):
        out, err = StringIO(), StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = cli.main(["polish"] + list(args), {} if environ is None else environ)
        return code, out.getvalue(), err.getvalue()

    def lock(self, parent="PA", claims_list="lists/CA.txt", facts="FA", out="LOCK-A",
             controls=FRONT_DESK, more=(), environ=None):
        return self.cli("lock", self.path("work/" + parent), "--claims",
                        self.path("rec/" + claims_list), "--facts",
                        self.path("rec/lists/%s.tsv" % facts), *controls, "--out",
                        self.path("work/" + out), *more, environ=environ)

    def compare(self, result="RA", claims_list="CA2", facts="FA", decision="changed",
                tells="tells-A", keywords=True, controls=FRONT_DESK, more=(), environ=None,
                lock="LOCK-A"):
        """The P3 command, but for what the row changes."""
        args = [self.path("work/" + name) for name in (lock, "PA", result)]
        args += ["--claims", self.path("rec/lists/%s.txt" % claims_list), "--facts",
                 self.path("rec/lists/%s.tsv" % facts), "--decision", decision, "--tells",
                 self.path("work/" + tells)]
        if keywords:
            args += ["--keyword-table", self.path("work/TC2"), "--posting",
                     self.path("work/PC")]
        return self.cli("compare", *args, *controls, *more, environ=environ)

    # ---- what a run is checked for

    def exists(self, name):
        return os.path.lexists(self.path("work/" + name))

    def assertLocked(self, got, out="LOCK-A"):
        code, text, err = got
        self.assertEqual((code, err), (0, ""), text)
        self.assertIn("\ngate: clean\n", self.read("work/" + out))

    def assertCannot(self, got, *words):
        """Exit 2, nothing on standard output, one line on standard error holding ``words``."""
        code, out, err = got
        self.assertEqual((code, out), (2, ""), err)
        self.assertTrue(err.startswith("cannot run: "), err)
        self.assertEqual(err.count("\n"), 1, err)
        for word in words:
            self.assertIn(word, err)
        return err

    def assertNotLocked(self, got, *words):
        err = self.assertCannot(got, *words)
        self.assertFalse(self.exists("LOCK-A"))
        return err

    def assertUnverified(self, got):
        err = self.assertNotLocked(got, "approved, entry #1: source unverified")
        self.assertNotIn("zzoutside", err)
        self.assertNotIn("unreadable", err)

    def assertNoPass(self, got, *words):
        err = self.assertCannot(got, *words)
        self.assertFalse(self.exists("LOCK-A.pass"))
        return err

    def assertRan(self, got, code, findings, status=None):
        """The exit status, the number of findings, the last line, and the pass record's status
        (``None`` when there must be no pass record)."""
        got_code, out, err = got
        self.assertEqual((got_code, err), (code, ""), out)
        self.assertIn("\nfindings: %d\n" % findings, out)
        self.assertEqual(out.splitlines()[-1], MEANING)
        self.assertEqual(self.exists("LOCK-A.pass"), status is not None, out)
        if status is not None:
            self.assertTrue(
                self.read("work/LOCK-A.pass").endswith("\nexit-status: %d\n" % status))
        return out

    def assertClean(self, got):
        return self.assertRan(got, 0, 0, status=0)

class LockRows(PolishCase):
    """The rows of section 3.6 that run ``polish lock``."""

    def test_p1(self):
        self.assertLocked(self.lock())
        lines = self.read("work/LOCK-A").splitlines()
        self.assertEqual(lines[0], "parent-sha256: " + sha256(PA))
        self.assertEqual(lines[1], "claims-sha256: "
                         + sha256(self.read("rec/lists/CA.txt")))
        self.assertEqual(lines[2], "facts-sha256: " + sha256(self.read("rec/lists/FA.tsv")))
        self.assertEqual(lines[3], "gate: clean")
        self.assertRegex(lines[4], r"\Alock-day: 20[0-9]{2}-[0-9]{2}-[0-9]{2}\Z")
        self.assertEqual(lines[5:7], ["claims: 5", "facts: 2"])
        self.assertEqual([line.rsplit("\t", 1)[0] for line in lines[7:]],
                         ["claim\t1", "claim\t2", "claim\t3", "claim\t4", "claim\t5",
                          "fact\tf1", "fact\tf2"])

    def test_p2_r(self):
        self.write("work/PA", PA + "Led a team of nine.\n")
        self.assertNotLocked(self.lock(), "Led a team of nine.", "unlisted")

    def test_p2_c(self):
        self.assertLocked(self.lock())

    def test_p13_r(self):
        self.lock()
        self.assertCannot(self.lock(out="LOCK-B",
                                    more=("--supersedes", self.path("work/LOCK-A"))),
                          "--authorized-by")
        self.assertFalse(self.exists("LOCK-B"))

    def supersede(self, reason):
        self.assertLocked(self.lock())
        return self.lock(out="LOCK-B", more=("--supersedes", self.path("work/LOCK-A"),
                                             "--authorized-by", reason))

    def test_p13_c(self):
        self.assertLocked(self.supersede(REASON), "LOCK-B")
        self.assertIn("\nsupersedes: %s\nauthorized-by: %s\nclaim\t1\t"
                      % (sha256(self.read("work/LOCK-A")), REASON), self.read("work/LOCK-B"))

    def test_p13_l(self):
        self.assertLocked(self.lock())
        self.assertLocked(self.lock(out="LOCK-B"), "LOCK-B")

    def test_p14(self):
        self.write("work/LOCK-A", "kept\n")
        self.assertCannot(self.lock(), "never overwritten")
        self.assertEqual(self.read("work/LOCK-A"), "kept\n")
        self.assertLocked(self.lock(out="LOCK-B"), "LOCK-B")

    def test_p15_r(self):
        self.assertCannot(self.supersede("x" * 81), "--authorized-by", "80")
        self.assertFalse(self.exists("LOCK-B"))

    def test_p15_c(self):
        self.assertLocked(self.supersede("x" * 80), "LOCK-B")
        self.assertIn("\nauthorized-by: %s\n" % ("x" * 80), self.read("work/LOCK-B"))

    def test_p16_r(self):
        self.assertCannot(self.supersede("Alex Rivera\nfact f1 corrected"), "one line")
        self.assertFalse(self.exists("LOCK-B"))

    def test_p16_c(self):
        self.assertLocked(self.supersede("Alex Rivera fact f1 corrected"), "LOCK-B")

    def test_p20_r(self):
        self.write("work/PA", PA.replace("indexing", "index\u200bing"))
        err = self.assertNotLocked(self.lock(), "PA line 3")
        self.assertNotIn("\u200b", err)

    def test_p20_c(self):
        self.assertLocked(self.lock())

    def cite(self, source, written=None):
        """P1 where entry 1 cites ``source``; the file at ``written`` holds its sentence."""
        if written is not None:
            self.write(written, "zzoutside\nOld text. %s\n" % CA[0])
        self.claims("CA", CA, sources={1: source})
        return self.lock()

    def test_p21_r(self):
        self.assertUnverified(self.cite(self.path("elsewhere/note.txt"), "elsewhere/note.txt"))

    def test_p21_c(self):
        self.assertLocked(self.cite(self.path("rec/moved/note.txt"), "rec/moved/note.txt"))

    def test_p22_r(self):
        os.makedirs(self.path("elsewhere"))
        fifo = self.path("elsewhere/pipe")
        os.mkfifo(fifo)
        got = []
        run = threading.Thread(target=lambda: got.append(self.cite(fifo)), daemon=True)
        run.start()
        run.join(30)
        self.assertFalse(run.is_alive(), "the run is waiting on the FIFO")
        self.assertUnverified(got[0])

    def test_p23_r(self):
        self.write("elsewhere/note.txt", "zzoutside\nOld text. %s\n" % CA[0])
        link = self.path("rec/sources/link.txt")
        os.symlink(self.path("elsewhere/note.txt"), link)
        self.assertUnverified(self.cite(link))

    def test_p25_r(self):
        self.assertNotLocked(self.lock(controls=()), "--control")
        self.assertLocked(self.lock())

    def test_p26_r(self):
        err = self.assertNotLocked(self.lock(controls=("--control", "night shift")),
                                   "--control phrase 1")
        self.assertNotIn("night shift", err)

    def test_p26_c(self):
        self.assertLocked(self.lock())

    def test_p29_r(self):
        self.assertUnverified(self.cite("../../outside/note.txt", "outside/note.txt"))

    def test_p29_c(self):
        self.assertLocked(self.cite("../sources/note.txt", "rec/sources/note.txt"))

    def test_p30_r(self):
        self.assertUnverified(self.cite(self.path("rec-evil/note.txt"), "rec-evil/note.txt"))

    def test_p30_c(self):
        self.assertLocked(self.cite(self.path("rec/sources/note.txt"), "rec/sources/note.txt"))

    def test_p31_r(self):
        os.remove(self.path("home/.config/track-record/config.json"))
        self.assertEqual(self.assertNotLocked(self.lock()), NO_RECORD)

    def test_a_setup_under_another_home_is_named_as_not_the_accounts(self):
        os.remove(self.path("home/.config/track-record/config.json"))
        self.assertEqual(self.assertNotLocked(self.lock_with_home_variable()), NO_RECORD)

    def test_p31_c(self):
        self.assertLocked(self.lock())

    def test_p32_r(self):
        link = self.path("home-link")
        os.symlink(self.home, link)
        for folder in ("/", self.home, os.path.dirname(self.home), link):
            with self.subTest(folder):
                self.config(self.home, folder)
                self.assertEqual(self.assertNotLocked(self.lock()), TOO_BROAD)

    def test_p32_c(self):
        self.config(self.home, self.rec)
        self.assertLocked(self.lock())

    def csv_list(self, first_source):
        """P33: the entries of CA as rec/record/claims.csv, with approvals.csv beside it."""
        rows = []
        record = []
        for number, sentence in enumerate(CA, 1):
            source = (first_source if number == 1 else
                      self.path("rec/sources/%s.txt" % sha256(sentence)[:8]))
            rows.append(["approved", sentence, source, sentence, ""])
            record.append(["2026-12-20", "approved",
                           claims.record_key(claims.prepare(sentence), source, sentence), "x"])
        os.makedirs(self.path("rec/record"), exist_ok=True)
        for name, header, data in (
                ("claims.csv", ["status", "sentence", "source", "quote", "note"], rows),
                ("approvals.csv", ["date", "decision", "key", "shown"], record)):
            with open(self.path("rec/record/" + name), "wb") as handle:
                handle.write(tables.data(header, data))
        for place in ("rec/sources/note.txt", "sources/note.txt"):
            self.write(place, "Old text. %s\n" % CA[0])
        return self.lock(claims_list="record/claims.csv")

    def test_p33_r(self):
        self.assertUnverified(self.csv_list("../sources/note.txt"))

    def test_p33_c(self):
        self.assertLocked(self.csv_list(self.path("rec/sources/note.txt")))

    def test_p34_r(self):
        self.config(self.path("other"), self.rec)
        scratch = self.path("other/.config")
        for name, value in (("CTR_CONFIG_DIR", os.path.join(scratch, "track-record")),
                            ("XDG_CONFIG_HOME", scratch)):
            with self.subTest(name):
                self.assertEqual(
                    self.assertNotLocked(self.lock(environ={name: value})),
                    "cannot run: the config location is set by the environment: %s\n" % name)

    def test_p34_c(self):
        self.assertLocked(self.lock(environ={}))

    def lock_with_home_variable(self):
        """P1 with HOME, in this process too, naming a folder whose config names ``rec``."""
        self.config(self.path("other"), self.rec)
        with patch.dict("os.environ", {"HOME": self.path("other")}):
            return self.lock(environ={"HOME": self.path("other")})

    def test_p35_r(self):
        self.config(self.home, self.home)
        self.assertEqual(self.assertNotLocked(self.lock_with_home_variable()), TOO_BROAD)

    def test_p35_c(self):
        self.assertLocked(self.lock_with_home_variable())

    def lock_with_linked_home(self, folder):
        self.config(self.home, folder)
        link = self.path("home-link")
        os.symlink(self.home, link)
        self.use_home(link)
        return self.lock()

    def test_p36_r(self):
        self.assertEqual(self.assertNotLocked(self.lock_with_linked_home(self.home)), TOO_BROAD)

    def test_p36_c(self):
        self.assertLocked(self.lock_with_linked_home(self.rec))


class NoDocumentLines(PolishCase):
    """An entry on the person's word alone is information, not a problem to fix or a finding."""

    def setUp(self):
        super().setUp()
        rows, record = [], []
        for sentence in CA:
            source = self.path("rec/sources/%s.txt" % sha256(sentence)[:8])
            rows.append(["approved", sentence, source, sentence, "", "", ""])
            record.append(["2026-12-20", "approved",
                           claims.record_key(claims.prepare(sentence), source, sentence), "x"])
        statement_file = "sources/answers/words.md"
        self.write("rec/" + statement_file, "Python, SQL\n\nFiling by hand\n")
        for words in ("Python, SQL", "Filing by hand"):
            labelled = "your own words: " + words
            rows.append(["approved", words + ".", "", "", "", labelled, statement_file])
            record.append(["2026-12-20", "approved", claims.record_key(
                claims.prepare(words + "."), "", "", (labelled, statement_file)), "x"])
        os.makedirs(self.path("rec/record"), exist_ok=True)
        for name, header, body in (
                ("claims.csv", claims.LAYOUT_COLUMNS[:3] + ("quote", "note") +
                 claims.STATEMENT_COLUMNS, rows),
                ("approvals.csv", claims.RECORD_COLUMNS, record)):
            with open(self.path("rec/record/" + name), "w", encoding="utf-8",
                      newline="") as handle:
                csv.writer(handle).writerows([header] + body)
        self.list = self.path("rec/record/claims.csv")

    def lock_csv(self):
        return self.cli("lock", self.path("work/PA"), "--claims", self.list, "--facts",
                        self.path("rec/lists/FA.tsv"), *FRONT_DESK, "--out",
                        self.path("work/LOCK-A"))

    def test_the_refused_lock_counts_problems_only(self):
        self.write("work/PA", PA + "Led a team of nine.\nRan the night desk.\n")
        err = self.assertNotLocked(self.lock_csv(), "Led a team of nine.")
        self.assertTrue(err.endswith(
            " (and 1 more; fix this one, then run polish lock again)\n"), err)

    def test_compare_neither_prints_nor_counts_them(self):
        self.assertLocked(self.lock_csv())
        self.write("work/RA", PA + "Led a team of nine.\n")
        code, out, err = self.cli(
            "compare", self.path("work/LOCK-A"), self.path("work/PA"), self.path("work/RA"),
            "--claims", self.list, "--facts", self.path("rec/lists/FA.tsv"), "--decision",
            "changed", "--tells", self.path("work/tells-A"), *FRONT_DESK)
        self.assertEqual((code, err), (1, ""), out)
        self.assertNotIn("no document", out)
        self.assertIn("\nfindings: 1\n", out)


class CompareRows(PolishCase):
    """The rows of section 3.6 that run ``polish compare`` on LOCK-A."""

    def setUp(self):
        super().setUp()
        self.assertLocked(self.lock())

    def relock(self):
        os.remove(self.path("work/LOCK-A"))
        self.assertLocked(self.lock())

    def test_a_recount_left_out_says_why_the_exit_status_is_1(self):
        code, out, err = self.compare(keywords=False)
        self.assertEqual((code, err), (1, ""), out)
        self.assertIn("\n2. keyword recount: not run: no --keyword-table was given, so the exit "
                      "status is 1\n", out)

    def test_changed_rows_are_noted_once_and_each_finding_is_marked(self):
        self.facts(("f1", "indexed 41 folders"), ("f2", "filing, four offices"))
        code, out, err = self.compare()
        self.assertEqual((code, err), (1, ""), out)
        note = ("note: compare cannot say which part of a claim or fact changed; read again "
                "each one listed as changed")
        self.assertEqual(out.count(note), 1, out)
        self.assertIn("\nfact f1 changed\nfact f2 changed\n%s\ndecision: " % note, out)
        self.assertIn("\nfindings: 2\nfinding: fact f1 changed\nfinding: fact f2 changed\n"
                      "ordered checks:\n", out)

    def test_a_keyword_finding_is_not_marked_twice(self):
        self.write("work/TC2", TC2.replace("summary, bullet at line 4", ""))
        _code, out, _err = self.compare(decision="no-change")
        count = int(out.split("\nfindings: ")[1].split("\n")[0])
        self.assertGreater(count, 1, out)
        self.assertEqual(sum(line.startswith("finding: ") for line in out.splitlines()), count,
                         out)

    def test_p3_r(self):
        got = self.compare(more=("--added-claims-reviewed", self.path("work/reviewed-A")))
        self.assertNoPass(got, "unknown option --added-claims-reviewed")
        self.assertClean(self.compare())

    def test_p3_c(self):
        plain = self.assertClean(self.compare())
        os.remove(self.path("work/LOCK-A.pass"))
        self.assertEqual(self.assertClean(self.compare(more=("--show-text",))), plain)

    def test_p3(self):
        out = self.assertClean(self.compare())
        self.assertEqual(out.splitlines()[:5], [
            "changed passages: 1", "PARENT line 3, RESULT line 3", "  PARENT 3: " + LINE_3,
            "  RESULT 3: - Helped index 40 folders.", "claim 6 added"])
        for line in ("claims: 5 unchanged, 1 added", "facts: 2 unchanged",
                     "claims recheck: clean", "keyword recount: clean",
                     "posting's wording absent: indexing (matched: index)",
                     "1. claims recheck: ran: clean", "2. keyword recount: ran: clean",
                     "3. barred check: not run by this command",
                     "4. build: not run by this command"):
            with self.subTest(line):
                self.assertIn("\n%s\n" % line, out)
        self.assertIn("| indexing | 0 | 1 | 1 | equivalent | 3 |", out)
        lines = self.read("work/LOCK-A.pass").splitlines()
        self.assertEqual(lines[:4], ["lock-sha256: " + sha256(self.read("work/LOCK-A")),
                                     "result-sha256: " + sha256(RA), "decision: changed",
                                     "tells-sha256: " + sha256(TELLS_A)])
        self.assertEqual([line.split(":")[0] for line in lines[4:]],
                         ["pass-day", "exit-status"])

    def test_p4_r(self):
        self.assertClean(self.compare())
        before = self.read("work/LOCK-A.pass")
        self.assertEqual(self.assertCannot(self.compare()),
                         "cannot run: a pass is already recorded on this lock\n")
        self.assertEqual(self.read("work/LOCK-A.pass"), before)

    def test_p4_c(self):
        self.assertClean(self.compare())

    def test_p5(self):
        self.claims("CA2", (ASSISTED,) + CA2[1:])
        self.assertIn("\nclaim 1 changed\n", self.assertRan(self.compare(), 1, 1, status=1))

    def test_p6(self):
        self.facts(F1)
        self.assertIn("\nfact f2 removed\n", self.assertRan(self.compare(), 1, 1, status=1))

    def raise_helped_to_indexed(self):
        """P7: "helped" raised to doing the work, in a sentence that was approved."""
        self.write("work/RA", PA.replace(LINE_3, "- Indexed 40 folders."))
        self.claims("CA2", CA + ("Indexed 40 folders.",))

    def test_p7(self):
        self.raise_helped_to_indexed()
        out = self.assertClean(self.compare())
        self.assertIn("\n  RESULT 3: - Indexed 40 folders.\nclaim 6 added\n", out)
        self.assertIn("\nclaims recheck: clean\nkeyword recount: clean\n", out)

    def test_p8_r(self):
        out = self.assertRan(self.compare(decision="no-change"), 1, 1, status=1)
        self.assertIn("\nthe decision is no-change and RESULT is not identical to PARENT\n", out)

    def test_p8_c(self):
        self.write("work/RA", PA)
        out = self.assertClean(self.compare(decision="no-change", claims_list="CA"))
        self.assertIn("changed passages: 0\n", out)

    def test_p9(self):
        self.write("work/RA", RA.replace("three county", "four county"))
        out = self.assertRan(self.compare(), 1, 1, status=1)
        self.assertIn("\nclaims recheck: RESULT line 4: no approved sentence matches\n", out)
        self.assertIn("\n  RESULT 4: - Handled filing for four county offices.\n", out)
        self.assertEqual([line for line in out.splitlines()
                          if "county" in line and not line.startswith(("  PARENT ",
                                                                       "  RESULT "))], [])

    def test_p10_r(self):
        out = self.assertRan(self.compare(keywords=False), 1, 0, status=1)
        self.assertIn("\nkeyword recount: not run\n", out)

    def test_p10_c(self):
        self.assertClean(self.compare())

    def test_p11_r(self):
        self.write("work/PA", PA.replace("six", "Six"))
        self.assertNoPass(self.compare(), "the parent is not the one")

    def test_p11_c(self):
        self.assertClean(self.compare())

    def test_p12_r(self):
        self.write("work/tells-A", "")
        self.assertNoPass(self.compare(), "tells file is empty")

    def test_p12_c(self):
        self.write("work/tells-A", "none found")
        self.assertClean(self.compare())

    def assertBothWays(self):
        """The P3 command without --show-text, then on a fresh lock with it, both clean."""
        outs = [self.assertClean(self.compare())]
        os.remove(self.path("work/LOCK-A.pass"))
        self.relock()
        outs.append(self.assertClean(self.compare(more=("--show-text",))))
        return outs

    def test_p17(self):
        self.facts((F1[0], "zzplant " + F1[1]), F2)
        self.relock()
        for out in self.assertBothWays():
            self.assertNotIn("zzplant", out)

    def helped(self, sentence):
        """CA2's entry 6 and line 3 of RA both read ``sentence``."""
        self.write("work/RA", PA.replace(LINE_3, "- " + sentence))
        self.claims("CA2", CA + (sentence,))

    def test_p17_c(self):
        self.helped("Helped index 40 folders zzshown.")
        out = self.assertClean(self.compare())
        self.assertIn("\n  RESULT 3: - Helped index 40 folders zzshown.\n", out)

    def test_p18(self):
        self.facts((F1[0], PLANTED + F1[1]), F2)
        self.relock()
        for out in self.assertBothWays():
            self.assertNotIn("\x1b", out)
            self.assertNotIn("[2J", out)

    def hide_in_line_3(self, hidden):
        self.write("work/RA", RA.replace("Helped index", "Helped %s index" % hidden))

    def assertLine3Refused(self, got):
        err = self.assertNoPass(got, "RA line 3")
        for text in ("\x1b", "[2J", "Helped", "\U000e0041", "\r"):
            self.assertNotIn(text, err)

    def test_p19_r(self):
        self.hide_in_line_3(PLANTED)
        for more in ((), ("--show-text",)):
            with self.subTest(more):
                self.assertLine3Refused(self.compare(more=more))
        self.write("work/RA", RA)
        self.assertClean(self.compare())

    def test_p24_r(self):
        for hidden in (PLANTED, "\U000e0041"):
            for more in ((), ("--show-text",)):
                with self.subTest(hidden=ascii(hidden), more=more):
                    self.hide_in_line_3(hidden)
                    self.assertLine3Refused(self.compare(keywords=False, more=more))

    def test_p24_c(self):
        out = self.assertRan(self.compare(keywords=False), 1, 0, status=1)
        self.assertIn("\nkeyword recount: not run\n", out)

    def test_p27_r(self):
        err = self.assertNoPass(
            self.compare(controls=FRONT_DESK + ("--control", "Provided assistance")),
            "--control phrase 2", "RA")
        self.assertNotIn("Provided", err)
        self.assertClean(self.compare())

    def test_p27_c(self):
        self.assertClean(self.compare())

    def test_p28(self):
        out = polish.changed_text("RESULT", ["- " + PLANTED], 0, 1)
        self.assertEqual(out, ["  RESULT 1: - \\u001B[2J"])

    def test_p37(self):
        self.hide_in_line_3("\r")
        self.assertLine3Refused(self.compare())
        self.write("work/RA", RA.replace("\n", "\r\n"))
        self.assertIn("changed passages: 1\nPARENT line 3, RESULT line 3\n",
                      self.assertClean(self.compare()))

    def test_p38(self):
        sentence = ("Helped index 40 folders " + "for the county clerk records room " * 6
                    + "zzend.")
        self.assertGreater(len(sentence), 200)
        self.helped(sentence)
        out = self.assertClean(self.compare())
        self.assertIn("\n  RESULT 3: - %s\n" % sentence, out)
        self.assertNotIn("(cut)", out)

    def test_p39(self):
        added = ["zzline %d" % number for number in range(6, 65)] + ["zzlast"]
        self.assertEqual(len(added), 60)
        self.write("work/RA", RA + "".join(line + "\n" for line in added))
        code, out, err = self.compare()
        self.assertEqual((code, err), (1, ""), out)
        for number, line in enumerate(added, 6):
            self.assertIn("\n  RESULT %d: %s\n" % (number, line), out)
        self.assertNotIn("was cut", out)
        self.assertIn("\nclaims recheck: FAIL\n", out)
        self.assertTrue(self.read("work/LOCK-A.pass").endswith("\nexit-status: 1\n"))

    def test_p40(self):
        self.write("work/RA", RA.replace("three county", "four county"))
        self.assertRan(self.compare(), 1, 1, status=1)
        self.write("work/RA", RA)
        self.assertLocked(self.lock(claims_list="lists/CA2.txt", out="LOCK-B",
                                    more=("--supersedes", self.path("work/LOCK-A"),
                                          "--authorized-by", "second pass")), "LOCK-B")
        code, out, err = self.compare(lock="LOCK-B")
        self.assertEqual((code, err), (0, ""), out)
        self.assertIn("\nclaims: 6 unchanged, 0 added\n", out)
        self.assertNotIn("claim 6 added", out)
        self.assertIn("\n  RESULT 3: - Helped index 40 folders.\n", out)
        self.assertTrue(self.exists("LOCK-B.pass"))


class LockRules(PolishCase):
    """Rules of sections 3.1, 3.2 and 3.5 for ``lock`` that no row covers."""

    def test_help_and_usage_errors(self):
        for args in (("--help",), ("lock", "-h"), ("compare", "a", "--help")):
            code, out, err = self.cli(*args, environ={"CTR_CONFIG_DIR": "/x"})
            self.assertEqual((code, err), (0, ""))
            self.assertTrue(out.startswith("usage: track-record polish lock PARENT "))
        for args, word in (((), "lock or compare"), (("check",), "lock or compare"),
                           (("lock",), "PARENT"), (("lock", "a"), "--claims"),
                           (("compare", "a", "b"), "RESULT"),
                           (("lock", "a", "--show-text"), "unknown option --show-text"),
                           (("lock", "a", "--record-root", "/"), "unknown option")):
            with self.subTest(args):
                self.assertCannot(self.cli(*args), word)

    def test_both_variables_are_named_in_order_even_when_empty(self):
        err = self.assertNotLocked(self.lock(environ={"XDG_CONFIG_HOME": "zzvalue",
                                                      "CTR_CONFIG_DIR": ""}))
        self.assertEqual(err, "cannot run: the config location is set by the environment: "
                              "CTR_CONFIG_DIR, XDG_CONFIG_HOME\n")

    def test_a_config_that_is_not_usable_or_names_no_folder_is_no_record_folder(self):
        for text in ("{", '{"config-version": 1, "record-folder": "rec"}',
                     json.dumps({"config-version": 1, "record-folder": self.path("gone")})):
            with self.subTest(text):
                self.write("home/.config/track-record/config.json", text)
                self.assertEqual(self.assertNotLocked(self.lock()), NO_RECORD)

    def test_links_in_the_home_path_and_the_record_path_are_followed(self):
        deep = self.path("place/home")
        self.config(deep, self.path("place"))
        os.symlink(deep, self.path("home-link"))
        self.use_home(self.path("home-link"))
        self.assertEqual(self.assertNotLocked(self.lock()), TOO_BROAD)
        os.symlink(self.rec, self.path("rec-link"))
        self.config(deep, self.path("rec-link"))
        self.assertLocked(self.lock())

    def test_an_account_the_user_database_lacks_has_no_record_folder(self):
        def missing(_uid):
            raise KeyError("no such uid")

        with patch.object(polish.pwd, "getpwuid", missing):
            self.assertEqual(self.assertNotLocked(self.lock()), NO_RECORD)
        with patch.object(polish, "pwd", None):
            self.assertNotLocked(self.lock(), "no user database")

    def test_a_missing_source_outside_the_root_reads_as_one_that_is_there(self):
        self.write("elsewhere/note.txt", "Old text. %s\n" % CA[0])
        errors = []
        for source in ("elsewhere/note.txt", "elsewhere/gone.txt"):
            self.claims("CA", CA, sources={1: self.path(source)})
            errors.append(self.assertNotLocked(self.lock()))
        self.assertEqual(errors[0], errors[1])

    def test_nothing_outside_the_root_is_looked_up_or_opened(self):
        outside = self.write("elsewhere/note.txt", "Old text. %s\n" % CA[0])
        self.claims("CA", CA, sources={1: outside})
        asked = []
        real = {name: getattr(os, name) for name in ("stat", "lstat")}

        def watch(name):
            def seen(path, *args, **kwargs):
                asked.append((name, path))
                return real[name](path, *args, **kwargs)
            return seen

        with patch.object(claims.os, "stat", watch("stat")), \
                patch("career_track_record.quote_check.check_quote",
                      side_effect=AssertionError) as opened:
            claims._check_one_source(self.path("rec/lists/CA.txt"), outside, CA[0],
                                     self.rec)
        self.assertEqual((asked, opened.call_count), ([], 0))

    def lock_and_watch_opens(self, source, watched):
        """P1 where entry 1 cites ``source``, and whether anything opened ``watched``."""
        self.claims("CA", CA, sources={1: source})
        opened = []

        def watch(real):
            def seen(path, *args, **kwargs):
                if not isinstance(path, int) and os.path.exists(path):
                    opened.append(os.path.samefile(path, watched))
                return real(path, *args, **kwargs)
            return seen

        with patch("builtins.open", watch(open)), patch.object(os, "open", watch(os.open)):
            got = self.lock()
        self.assertTrue(opened, "the watch saw no file opened")
        return got, any(opened)

    def link_in_lists(self, name, target):
        os.symlink(target, self.path("rec/lists/" + name))

    def test_every_folder_on_the_way_to_a_source_is_checked(self):
        outside = self.write("elsewhere/note.txt", "zzoutside\nOld text. %s\n" % CA[0])
        self.link_in_lists("loop", "loop")
        self.link_in_lists("out", outside)
        got, opened = self.lock_and_watch_opens("loop/../out", outside)
        self.assertFalse(opened)
        self.assertUnverified(got)

    def test_a_source_that_is_a_link_out_of_the_record_is_unverified(self):
        outside = self.write("elsewhere/note.txt", "zzoutside\nOld text. %s\n" % CA[0])
        self.link_in_lists("out", outside)
        got, opened = self.lock_and_watch_opens("out", outside)
        self.assertFalse(opened)
        self.assertUnverified(got)

    def test_a_normal_source_in_the_record_is_checked_as_usual(self):
        inside = self.write("rec/lists/deep/er/note.txt", "Old text. %s\n" % CA[0])
        got, opened = self.lock_and_watch_opens("deep/er/note.txt", inside)
        self.assertTrue(opened)
        self.assertLocked(got)
        self.write("rec/lists/deep/er/note.txt", "Another text.\n")
        os.remove(self.path("work/LOCK-A"))
        self.assertNotLocked(self.lock(), "approved, entry #1: quote not found")

    def test_the_command_reads_the_real_environment(self):
        args = ["polish", "lock", self.path("work/PA"), "--claims",
                self.path("rec/lists/CA.txt"), "--facts", self.path("rec/lists/FA.tsv"),
                *FRONT_DESK, "--out", self.path("work/LOCK-A")]
        out, err = StringIO(), StringIO()
        with patch.dict("os.environ", {"CTR_CONFIG_DIR": self.path("home")}), \
                redirect_stdout(out), redirect_stderr(err):
            code = cli.main(args)
        self.assertNotLocked((code, out.getvalue(), err.getvalue()),
                             "set by the environment: CTR_CONFIG_DIR")

    def test_an_internal_error_prints_no_traceback_with_ctr_debug(self):
        for place in ("career_track_record.polish._fact_rows",
                      "career_track_record.claims._run"):
            with self.subTest(place), patch.dict("os.environ", {"CTR_DEBUG": "1"}), \
                    patch(place, side_effect=RuntimeError("zzplanted")):
                self.assertNotIn("zzplanted", self.assertNotLocked(self.lock(),
                                                                   "internal error"))

    def test_claims_alone_still_reads_a_source_outside_the_record(self):
        outside = self.write("elsewhere/note.txt", "Old text. %s\n" % CA[0])
        list_path = self.claims("CA", CA, sources={1: outside})
        got = claims.run(list_path=list_path, files=[self.path("work/PA")],
                         controls=["front desk"], require_local_sources=True,
                         require_approval_record=True)
        self.assertEqual(got.exit_code, 0, got.text)

    def test_a_withdrawn_approval_and_an_unreadable_source_refuse(self):
        path = "rec/lists/approvals.tsv"
        rows = self.read(path)
        self.write(path, rows + rows.split("\n")[0].replace("\tapproved\t", "\twithdrawn\t")
                   + "\n")
        self.assertNotLocked(self.lock(), "approval withdrawn, entry #1")
        self.claims("CA", CA, sources={1: self.path("rec/sources")})
        self.assertNotLocked(self.lock(), "entry #1: source unreadable")

    def test_a_facts_table_that_cannot_give_identifiers_is_refused(self):
        for text, word in (("f1\tindexed\nf2\tfiling\n", "first column is not id"),
                           ("id\tstatement\nf1\ta\nf1\tb\n", "two rows"),
                           ("id\tstatement\n \ta\n", "no usable identifier"), ("", "empty")):
            with self.subTest(text):
                self.write("rec/lists/FA.tsv", text)
                self.assertNotLocked(self.lock(), word)

    def test_an_old_lock_that_is_not_one_and_a_blank_reason_are_refused(self):
        old = self.write("work/old", "parent-sha256: x\n")
        self.assertNotLocked(self.lock(more=("--supersedes", old, "--authorized-by", REASON)),
                             "not a lock")
        self.assertNotLocked(self.lock(more=("--authorized-by", REASON)), "--supersedes")
        self.assertNotLocked(self.lock(more=("--supersedes", old, "--authorized-by", " ")),
                             "--authorized-by is empty")

    def test_every_control_must_be_there_and_a_hidden_character_in_one_is_refused(self):
        self.assertNotLocked(self.lock(controls=FRONT_DESK + ("--control", "desk clerk")),
                             "--control phrase 2")
        self.assertNotLocked(self.lock(controls=("--control", "front\u202e desk")),
                             "--control phrase 1")

    def test_the_lock_holds_no_sentence(self):
        self.assertLocked(self.lock())
        text = self.read("work/LOCK-A")
        for sentence in CA + (F1[1], F2[1]):
            self.assertNotIn(sentence, text)

    def supersede_by(self, old_name):
        return self.lock(out="LOCK-B", more=("--supersedes", self.path("work/" + old_name),
                                             "--authorized-by", REASON))

    def test_an_old_lock_that_is_a_symbolic_link_is_refused(self):
        self.assertLocked(self.lock())
        os.symlink(self.path("work/LOCK-A"), self.path("work/LINK"))
        self.assertCannot(self.supersede_by("LINK"), "superseded lock", "symbolic link")
        self.assertFalse(self.exists("LOCK-B"))
        self.assertLocked(self.supersede_by("LOCK-A"), "LOCK-B")

    def test_an_old_lock_with_a_second_hard_link_is_refused(self):
        self.assertLocked(self.lock())
        os.link(self.path("work/LOCK-A"), self.path("work/LINK"))
        self.assertCannot(self.supersede_by("LOCK-A"), "superseded lock", "hard link")
        self.assertFalse(self.exists("LOCK-B"))
        os.remove(self.path("work/LINK"))
        self.assertLocked(self.supersede_by("LOCK-A"), "LOCK-B")

    def test_a_facts_row_with_another_number_of_cells_is_refused_by_its_line(self):
        for text, line in (("id\tstatement\nEarned 90000 at Alder Mill\n", 2),
                           ("id\tstatement\nf1\tindexed\nf2\tfiling\tAlder Mill\n", 3)):
            with self.subTest(line=line):
                self.write("rec/lists/FA.tsv", text)
                err = self.assertNotLocked(self.lock(), "facts table line %d " % line)
                self.assertNotIn("Alder", err)
        self.facts(F1, F2)
        self.assertLocked(self.lock())

    def test_a_cited_path_that_is_not_there_as_written_is_unverified(self):
        self.write("rec/sources/note.txt", "Old text. %s\n" % CA[0])
        self.assertUnverified(self.cite_entry_1("gone/../../sources/note.txt"))
        os.mkdir(self.path("rec/lists/gone"))
        self.assertLocked(self.lock())

    def cite_entry_1(self, source):
        self.claims("CA", CA, sources={1: source})
        return self.lock()

    def leaving_and_returning(self):
        """A source that is inside the record, cited through a folder ``outside/dir`` beside it,
        as a relative path and as an absolute one."""
        self.write("rec/sources/note.txt", "Old text. %s\n" % CA[0])
        return ("../../outside/dir/../../rec/sources/note.txt",
                self.path("outside/dir/../../rec/sources/note.txt"))

    def test_a_folder_outside_the_record_reads_the_same_present_or_absent(self):
        for source in self.leaving_and_returning():
            with self.subTest(source):
                absent = self.cite_entry_1(source)
                os.makedirs(self.path("outside/dir"))
                present = self.cite_entry_1(source)
                os.removedirs(self.path("outside/dir"))
                self.assertEqual(present, absent)
                self.assertUnverified(present)

    def test_a_cited_path_that_leaves_the_record_is_not_looked_up(self):
        sources = self.leaving_and_returning()
        os.makedirs(self.path("outside/dir"))
        asked = []
        real = {name: getattr(os, name) for name in ("stat", "lstat")}

        def watch(name):
            def seen(path, *args, **kwargs):
                asked.append(str(path))
                return real[name](path, *args, **kwargs)
            return seen

        for source in sources:
            with self.subTest(source):
                with patch.object(os, "stat", watch("stat")), \
                        patch.object(os, "lstat", watch("lstat")):
                    got = claims._check_one_source(self.path("rec/lists/CA.txt"), source,
                                                   CA[0], self.rec)
                self.assertEqual(got, (claims._QUOTE_UNVERIFIED, ""))
        self.assertTrue(asked, "the watch saw no lookup")
        self.assertEqual([path for path in asked if "outside" in path], [])

    def test_a_cited_path_that_stays_on_the_way_to_the_record_is_read(self):
        for source in ("note.txt", "deep/note.txt", "../sibling/note.txt",
                       "../../rec/sources/note.txt"):
            with self.subTest(source):
                self.write("rec/lists/" + source, "Old text. %s\n" % CA[0])
                self.assertLocked(self.cite_entry_1(source))
                os.remove(self.path("work/LOCK-A"))

    def test_a_claims_list_reached_through_a_link_still_reads_its_sources(self):
        os.makedirs(self.path("work/deep"))
        os.symlink(self.path("rec/lists"), self.path("work/deep/lists"))
        self.assertLocked(self.lock(claims_list="../work/deep/lists/CA.txt"))

    def test_a_claims_list_outside_the_record_may_cite_into_it(self):
        self.claims("CA", CA, sources={
            number: "../../rec/sources/%s.txt" % sha256(sentence)[:8]
            for number, sentence in enumerate(CA, 1)})
        for name in ("CA.txt", "approvals.tsv"):
            self.write("work/lists/" + name, self.read("rec/lists/" + name))
        self.assertLocked(self.lock(claims_list="../work/lists/CA.txt"))

    # ---- symbolic links on a cited path

    def looked_up(self, source):
        """What the source check gives for ``source``, and every path it gave to ``stat``,
        ``lstat`` or ``readlink``."""
        asked = []
        real = {name: getattr(os, name) for name in ("stat", "lstat", "readlink")}

        def watch(name):
            def seen(path, *args, **kwargs):
                asked.append(str(path))
                return real[name](path, *args, **kwargs)
            return seen

        with patch.object(os, "stat", watch("stat")), patch.object(os, "lstat", watch("lstat")), \
                patch.object(os, "readlink", watch("readlink")):
            got = claims._check_one_source(self.path("rec/lists/CA.txt"), source, CA[0],
                                           self.rec)
        return got, asked

    def note(self, name="rec/sources/note.txt"):
        return self.write(name, "Old text. %s\n" % CA[0])

    def link(self, name, target):
        os.makedirs(os.path.dirname(self.path(name)), exist_ok=True)
        os.symlink(target, self.path(name))

    def test_a_cited_link_through_a_missing_folder_is_unverified(self):
        self.note()
        self.link("rec/sources/alias.txt", "missing/../note.txt")
        self.assertUnverified(self.cite_entry_1("../sources/alias.txt"))
        os.mkdir(self.path("rec/sources/missing"))
        self.assertLocked(self.lock())

    def test_nothing_after_a_part_that_is_not_there_is_looked_up(self):
        note = self.note()
        got, asked = self.looked_up("gone/../../sources/note.txt")
        self.assertEqual(got, (claims._QUOTE_UNVERIFIED, ""))
        self.assertIn(self.path("rec/lists/gone"), asked)
        self.assertNotIn(note, asked)

    def test_a_link_to_an_outside_file_reads_the_same_whatever_is_there(self):
        note = self.note()
        outside = self.note("elsewhere/note.txt")
        self.link("rec/sources/alias.txt", outside)
        ordinary = self.cite_entry_1("../sources/alias.txt")
        os.remove(outside)
        missing = self.cite_entry_1("../sources/alias.txt")
        os.symlink(note, outside)
        linked_back = self.cite_entry_1("../sources/alias.txt")
        self.assertEqual((missing, linked_back), (ordinary, ordinary))
        self.assertUnverified(ordinary)

    def test_a_link_to_an_outside_file_is_not_looked_up(self):
        note = self.note()
        outside = self.path("elsewhere/note.txt")
        self.link("elsewhere/note.txt", note)
        self.link("rec/sources/alias.txt", outside)
        self.link("rec/sources/first.txt", "alias.txt")
        for source in ("../sources/alias.txt", "../sources/first.txt"):
            with self.subTest(source):
                got, asked = self.looked_up(source)
                self.assertEqual(got, (claims._QUOTE_UNVERIFIED, ""))
                self.assertIn(self.path("rec/sources/alias.txt"), asked)
                self.assertEqual([path for path in asked if "elsewhere" in path], [])

    def test_a_folder_behind_a_link_out_of_the_record_reads_the_same_present_or_absent(self):
        self.note()
        os.makedirs(self.path("elsewhere"))
        self.link("rec/lists/link", self.path("elsewhere"))
        source = "link/sub/../../rec/sources/note.txt"
        absent = self.cite_entry_1(source)
        os.mkdir(self.path("elsewhere/sub"))
        present = self.cite_entry_1(source)
        self.assertEqual(present, absent)
        self.assertUnverified(present)
        got, asked = self.looked_up(source)
        self.assertEqual(got, (claims._QUOTE_UNVERIFIED, ""))
        self.assertIn(self.path("rec/lists/link"), asked)
        self.assertEqual([path for path in asked if "elsewhere" in path], [])

    def test_a_link_target_spelled_through_a_link_outside_the_record_is_unverified(self):
        self.note()
        self.link("rec-link", self.rec)
        self.link("rec/sources/alias.txt", self.path("rec-link/sources/note.txt"))
        self.assertUnverified(self.cite_entry_1("../sources/alias.txt"))

    def test_links_that_stay_in_the_record_are_followed(self):
        note = self.note()
        self.note("rec/sources/sub/deep.txt")
        self.note("rec/sibling/note.txt")
        self.link("rec/sources/file-relative", "note.txt")
        self.link("rec/sources/file-absolute", note)
        self.link("rec/lists/folder", "../sources")
        self.link("rec/sources/chain", "file-relative")
        self.link("rec/sources/sub/up", "../note.txt")
        self.link("rec/sources/round", "../../rec/sources/note.txt")
        for source in ("../sources/note.txt", "../sources/sub/deep.txt", "../sibling/note.txt",
                       "../sources/file-relative", "../sources/file-absolute", "folder/note.txt",
                       "../sources/chain", "../sources/sub/up", "../sources/round"):
            with self.subTest(source):
                self.assertLocked(self.cite_entry_1(source))
                os.remove(self.path("work/LOCK-A"))
        self.link("work/deep/lists", self.path("rec/lists"))
        self.claims("CA", CA, sources={1: "../sources/chain"})
        self.assertLocked(self.lock(claims_list="../work/deep/lists/CA.txt"))

    def test_a_link_loop_in_the_record_is_unverified(self):
        self.note("rec/sources/note.txt")
        self.link("rec/sources/loop", "loop")
        self.link("rec/sources/a", "b")
        self.link("rec/sources/b", "a")
        for source in ("../sources/loop", "../sources/a", "../sources/loop/note.txt",
                       "../sources/loop/../note.txt"):
            with self.subTest(source):
                self.assertEqual(self.looked_up(source)[0], (claims._QUOTE_UNVERIFIED, ""))

    @unittest.skipIf(os.geteuid() == 0, "root looks into every folder")
    def test_a_folder_that_cannot_be_searched_makes_the_source_unreadable(self):
        self.note("rec/lists/note.txt")
        closed = self.path("rec/lists/closed")
        os.mkdir(closed)
        os.chmod(closed, 0)
        self.addCleanup(os.chmod, closed, 0o700)
        for source in ("closed/note.txt", "closed/../note.txt"):
            with self.subTest(source):
                self.assertEqual(self.looked_up(source)[0],
                                 (claims._QUOTE_UNREADABLE, "cannot read"))

    # ---- the facts table

    def lock_facts(self, name, text):
        path = self.write("rec/lists/" + name, text)
        return self.cli("lock", self.path("work/PA"), "--claims", self.path("rec/lists/CA.txt"),
                        "--facts", path, *FRONT_DESK, "--out", self.path("work/LOCK-A"))

    def assertOnlyIdRefused(self, name, mark):
        err = self.assertNotLocked(self.lock_facts(name, "id\nEarned 90000 at Alder Mill\n"),
                                   "only the id column", name)
        self.assertNotIn("Alder", err)
        self.assertLocked(self.lock_facts(
            name, "id%sstatement\nf1%sEarned 90000 at Alder Mill\n" % (mark, mark)))

    def test_a_tsv_facts_table_with_only_the_id_column_is_refused(self):
        self.assertOnlyIdRefused("FA.tsv", "\t")

    def test_a_csv_facts_table_with_only_the_id_column_is_refused(self):
        self.assertOnlyIdRefused("FA.csv", ",")

    def test_the_fact_digest_covers_the_header_read_as_the_cells_are(self):
        guarded = tables.data(["id", "=note"], [["f1", "x"]])
        self.assertIn(b"'=note", guarded)
        as_tsv = polish._fact_rows("facts.tsv", b"id\t=note\nf1\tx\n")
        as_csv = polish._fact_rows("facts.csv", guarded)
        self.assertEqual([row[:2] for row in as_csv], [row[:2] for row in as_tsv])
        other = polish._fact_rows("facts.tsv", b"id\t=other\nf1\tx\n")
        self.assertNotEqual(other[0][1], as_tsv[0][1])

    def test_a_parent_that_changes_during_the_run_is_refused(self):
        real = claims.run

        def swapped(**kwargs):
            result = real(**kwargs)
            self.write("work/PA", PA + "Later.\n")
            return result

        with patch.object(claims, "run", swapped):
            self.assertNotLocked(self.lock(), "changed while it was being checked")


class CompareRules(PolishCase):
    """Rules of sections 3.3 and 3.4 for ``compare`` that no row covers."""

    def setUp(self):
        super().setUp()
        self.assertLocked(self.lock())

    def test_a_missing_file_and_a_bad_lock_are_refused(self):
        self.assertNoPass(self.compare(result="gone"), "gone")
        self.assertNoPass(self.compare(tells="gone"), "gone")
        good = self.read("work/LOCK-A")
        for text in ("", "a lock\n", good.replace("gate: clean", "gate: open"),
                     good + "claim\t9\n", good.rstrip("\n")):
            with self.subTest(text[-20:]):
                self.write("work/LOCK-A", text)
                self.assertNoPass(self.compare(), "not a lock")

    def lock_lines(self):
        return self.read("work/LOCK-A").splitlines(True)

    def assertDamaged(self, lines, *absent, facts=(F1, F2)):
        """``compare`` refuses the lock made of ``lines``, and with the whole lock put back it is
        clean. The scratch place is restored before anything is asserted, for the next subtest."""
        good = self.read("work/LOCK-A")
        self.write("work/LOCK-A", "".join(lines))
        self.facts(*facts)
        code, out, err = self.compare()
        wrote = self.exists("LOCK-A.pass")
        if wrote:
            os.remove(self.path("work/LOCK-A.pass"))
        self.write("work/LOCK-A", good)
        self.facts(F1, F2)
        self.assertEqual((code, out, wrote), (2, "", False), err)
        self.assertTrue(err.startswith("cannot run: this is not a lock: "), err)
        for text in absent:
            self.assertNotIn(text, err)
        self.assertClean(self.compare())
        os.remove(self.path("work/LOCK-A.pass"))

    def row_of(self, lines, start):
        return next(number for number, line in enumerate(lines) if line.startswith(start))

    def test_a_lock_that_names_a_claim_twice_is_refused(self):
        lines = self.lock_lines()
        lines[self.row_of(lines, "claim\t5\t")] = lines[self.row_of(lines, "claim\t4\t")]
        self.assertDamaged(lines)

    def test_a_lock_that_names_a_fact_twice_is_refused(self):
        lines = self.lock_lines()
        lines[self.row_of(lines, "fact\tf2\t")] = lines[self.row_of(lines, "fact\tf1\t")]
        self.assertDamaged(lines)

    def assertSecondRowRefused(self, row, changed):
        """A row appended for a name the lock already has keeps both counts right. Without it
        the change is the finding ``changed``; with it the lock is refused."""
        lines = self.lock_lines()
        self.write("work/LOCK-A", "".join(lines + [row]))
        self.assertNoPass(self.compare(), "this is not a lock")
        self.write("work/LOCK-A", "".join(lines))
        self.assertIn("\n%s\n" % changed, self.assertRan(self.compare(), 1, 1, status=1))

    def test_a_second_row_for_a_changed_fact_does_not_hide_the_change(self):
        changed = ("f1", "indexed 400 folders, support role")
        self.facts(changed, F2)
        self.assertSecondRowRefused("fact\tf1\t%s\n" % polish._digest(list(changed)),
                                    "fact f1 changed")

    def test_a_second_row_for_a_changed_claim_does_not_hide_the_change(self):
        path = self.claims("CA2", (ASSISTED,) + CA2[1:])
        with open(path, "rb") as handle:
            digest = polish._claim_rows(path, handle.read())[0][1]
        self.assertSecondRowRefused("claim\t1\t%s\n" % digest, "claim 1 changed")

    def test_a_lock_whose_claim_number_is_not_a_whole_number_is_refused(self):
        for number in ("Led a team of nine.", "05", "0", "-5", "5.0"):
            with self.subTest(number):
                lines = self.lock_lines()
                at = self.row_of(lines, "claim\t5\t")
                lines[at] = lines[at].replace("\t5\t", "\t%s\t" % number)
                self.assertDamaged(lines, "Led a team")

    def test_a_lock_that_lost_a_fact_row_is_refused(self):
        lines = self.lock_lines()
        del lines[self.row_of(lines, "fact\tf2\t")]
        self.assertDamaged(lines, facts=(F1,))

    def test_a_lock_that_lost_a_claim_row_or_gained_one_is_refused(self):
        lines = self.lock_lines()
        lost = list(lines)
        del lost[self.row_of(lost, "claim\t5\t")]
        more = lines + ["claim\t9\t%s\n" % ("0" * 64)]
        for name, damaged in (("lost", lost), ("more", more)):
            with self.subTest(name):
                self.assertDamaged(damaged)

    def test_a_lock_without_its_row_counts_is_refused(self):
        for start in ("claims: ", "facts: "):
            with self.subTest(start):
                self.assertDamaged([line for line in self.lock_lines()
                                    if not line.startswith(start)])

    def test_a_lock_that_is_a_symbolic_link_is_refused(self):
        lock, real = self.path("work/LOCK-A"), self.path("work/REAL")
        os.rename(lock, real)
        os.symlink(real, lock)
        self.assertNoPass(self.compare(), "the lock is a symbolic link")
        os.remove(lock)
        os.rename(real, lock)
        self.assertClean(self.compare())

    def test_a_lock_with_a_second_hard_link_is_refused(self):
        os.link(self.path("work/LOCK-A"), self.path("work/LINK"))
        self.assertNoPass(self.compare(), "hard link")
        os.remove(self.path("work/LINK"))
        self.assertClean(self.compare())

    def test_the_other_refusals(self):
        self.assertNoPass(self.compare(decision="maybe"), "--decision")
        self.assertNoPass(self.compare(keywords=False, more=("--posting", "x")),
                          "--keyword-table and --posting")
        self.assertNoPass(self.compare(controls=()), "--control")
        self.assertNoPass(self.compare(environ={"CTR_CONFIG_DIR": ""}), "CTR_CONFIG_DIR")
        self.config(self.home, self.home)
        self.assertNoPass(self.compare(), "too broad")

    def test_the_posting_and_the_table_are_refused_by_check_1s_rule(self):
        self.write("work/TC2", TC2.replace("indexing", "index\u00ading", 1))
        self.assertNoPass(self.compare(), "TC2 line 6")
        self.write("work/TC2", TC2.replace("skip: no", "no"))
        self.assertNoPass(self.compare(), "table line 7")

    def test_keyword_findings_are_findings_here(self):
        self.write("work/TC2", TC2.replace("\t1\t\t\n", "\t2\t\t\n"))
        out = self.assertRan(self.compare(), 1, 1, status=1)
        self.assertIn("finding: indexing: final says 2, the text has 1", out)
        self.assertIn("\n2. keyword recount: ran: findings\n", out)

    def test_an_added_claim_and_no_recount_still_spend_the_lock(self):
        out = self.assertRan(self.compare(keywords=False), 1, 0, status=1)
        self.assertIn("\nclaim 6 added\n", out)

    def test_the_help_says_no_claim_is_named_or_reviewed(self):
        code, out, err = self.cli("--help")
        self.assertEqual((code, err), (0, ""))
        words = " ".join(out.split())
        self.assertIn("it shows what changed, checks that no locked claim or fact did, and "
                      "lists each claim not in the lock.", words)
        for gone in ("--added-claims-reviewed", "you named", "reviewed", "not yet"):
            with self.subTest(gone):
                self.assertNotIn(gone, words)

    def test_an_added_and_a_changed_fact_and_a_removed_claim_are_findings(self):
        self.facts(("f1", "changed"), F2, ("f9", "new"))
        self.claims("CA2", CA[:4])
        self.write("work/RA", "".join(PA.splitlines(True)[:4]))
        out = self.assertRan(self.compare(keywords=False,
                                          controls=("--control", "county offices")),
                             1, 3, status=1)
        for line in ("claim 5 removed", "fact f1 changed", "fact f9 added"):
            self.assertIn("\n%s\n" % line, out)

    def test_a_change_to_an_entrys_source_alone_is_a_change(self):
        self.write("rec/sources/second.txt", "Old text. %s\n" % CA[1])
        self.claims("CA2", CA2, sources={2: "../sources/second.txt"})
        self.assertIn("\nclaim 2 changed\n", self.assertRan(self.compare(), 1, 1, status=1))

    def test_a_change_to_an_entrys_quote_alone_is_a_change(self):
        path = "rec/lists/CA2.txt"
        self.write(path, self.read(path).replace("quote\t" + CA[1], "quote\tHandled filing"))
        self.approvals.append("2026-12-20\tapproved\t%s\tx\n" % claims.record_key(
            claims.prepare(CA[1]), "../sources/%s.txt" % sha256(CA[1])[:8], "Handled filing"))
        self.write("rec/lists/approvals.tsv", "".join(self.approvals))
        self.assertIn("\nclaim 2 changed\n", self.assertRan(self.compare(), 1, 1, status=1))

    def test_a_claims_check_that_cannot_finish_refuses_and_spends_nothing(self):
        self.claims("CA2", CA2, sources={6: self.path("rec/sources")})
        self.assertNoPass(self.compare(), "entry #6: source unreadable (not a regular file)")

    def test_a_result_that_changes_during_the_run_is_refused(self):
        real = claims.run

        def swapped(**kwargs):
            result = real(**kwargs)
            self.write("work/RA", RA.replace("three", "nine"))
            return result

        with patch.object(claims, "run", swapped):
            self.assertNoPass(self.compare(), "RA", "changed while it was being checked")

    def assertChangeAfterTheRecountRefused(self, name):
        real = polish.keyword_count.prove
        before = self.read("work/" + name)

        def swapped(*args):
            proof = real(*args)
            self.write("work/" + name, before + "\n")
            return proof

        with patch.object(polish.keyword_count, "prove", swapped):
            self.assertNoPass(self.compare(), name, "changed while it was being checked")
        self.write("work/" + name, before)
        self.assertClean(self.compare())

    def test_a_keyword_table_that_changes_during_the_run_is_refused(self):
        self.assertChangeAfterTheRecountRefused("TC2")

    def test_compare_with_a_csv_keyword_table(self):
        tab = self.read("work/TC2")
        first, _blank, rest = tab.split("\n", 2)
        rows = [[first], []] + [line.split("\t") for line in rest.splitlines()]
        csv_text = tables.data(rows[2], rows[3:]).decode("utf-8-sig")
        self.write("work/TC2.csv", first + "\r\n\r\n" + csv_text)
        expected = self.assertClean(self.compare())
        os.remove(self.path("work/LOCK-A.pass"))
        more = ["--keyword-table", self.path("work/TC2.csv"), "--posting", self.path("work/PC")]
        for start in ("", chr(0xFEFF)):
            with self.subTest(bom=bool(start)):
                self.write("work/TC2.csv", start + first + "\r\n\r\n" + csv_text)
                got = self.compare(keywords=False, more=more)
                self.assertEqual(self.assertClean(got), expected)
                os.remove(self.path("work/LOCK-A.pass"))

    def test_a_posting_that_changes_during_the_run_is_refused(self):
        self.assertChangeAfterTheRecountRefused("PC")

    def test_a_facts_header_with_two_names_swapped_changes_every_fact(self):
        def facts(header):
            self.write("rec/lists/FA.tsv", "".join(
                "\t".join(row) + "\n" for row in (header, F1 + ("a",), F2 + ("b",))))

        facts(("id", "statement", "note"))
        os.remove(self.path("work/LOCK-A"))
        self.assertLocked(self.lock())
        self.assertClean(self.compare())
        os.remove(self.path("work/LOCK-A.pass"))
        facts(("id", "note", "statement"))
        out = self.assertRan(self.compare(), 1, 2, status=1)
        for line in ("fact f1 changed", "fact f2 changed"):
            self.assertIn("\n%s\n" % line, out)

    def test_a_csv_claims_list_is_compared_by_every_cell_the_id_and_facts_included(self):
        header = ["status", "sentence", "source", "quote", "note", "id", "facts"]
        row = ["approved", "One.", "a.txt", "One", "", "c-1", "f1"]
        base = polish._claim_rows("claims.csv", tables.data(header, [["#", "", "", "", "", "", "x"],
                                                                     row]))
        self.assertEqual([number for number, _digest in base], ["1"])
        for column in range(1, len(row)):
            changed = list(row)
            changed[column] += "x"
            with self.subTest(header[column]):
                self.assertNotEqual(polish._claim_rows("claims.csv",
                                                       tables.data(header, [changed])), base)

    def test_output_holds_no_unchanged_line_no_fact_and_not_the_tells(self):
        out = self.assertClean(self.compare())
        for text in ("Handled", "Records clerk", "support role", "Alex Rivera", "wordy"):
            with self.subTest(text):
                self.assertNotIn(text, out)

    def test_an_identifier_is_capped_and_a_changed_line_is_not(self):
        self.assertEqual(len(polish.escaped("x" * 200)), 200)
        long = polish.escaped("x" * 201)
        self.assertEqual((len(long), long[-6:]), (200, " (cut)"))
        self.assertLessEqual(len(polish.escaped("\x1b" * 100)), 200)
        self.assertEqual(polish.escaped("a\tb\U000e0041" + chr(0x2028) + "\x9b"),
                         "a\\u0009b\\U000E0041\\u2028\\u009B")
        self.assertEqual(polish.changed_text("RESULT", ["x" * 500] * 60, 0, 60)[59],
                         "  RESULT 60: " + "x" * 500)

    def test_no_pass_record_is_left_when_the_output_cannot_be_written(self):
        def broken(_text):
            raise cli._OutputError()

        with patch.object(cli, "_out", broken):
            got = self.compare()
        self.assertEqual(self.assertNoPass(got), "cannot run: cannot write output\n")
        self.assertClean(self.compare())

    def test_a_pass_recorded_while_this_run_checked_is_not_overwritten(self):
        real = claims.run

        def other_run(**kwargs):
            self.write("work/LOCK-A.pass", "theirs\n")
            return real(**kwargs)

        with patch.object(claims, "run", other_run):
            self.assertCannot(self.compare(), "a pass is already recorded")
        self.assertEqual(self.read("work/LOCK-A.pass"), "theirs\n")

    def test_compare_writes_the_pass_record_and_nothing_else(self):
        def files():
            return {os.path.join(folder, name): hashlib.sha256(
                open(os.path.join(folder, name), "rb").read()).hexdigest()
                    for folder, _dirs, names in os.walk(self.dir) for name in names}

        before = files()
        self.assertClean(self.compare())
        after = files()
        after.pop(self.path("work/LOCK-A.pass"))
        self.assertEqual(after, before)


class LockAfterAColumnIsAdded(PolishCase):
    """``record --ingest --add-column`` changes the header of the facts table, which is part of
    each fact row's hash (docs/guides/record.md)."""

    def test_an_old_lock_reports_every_fact_changed_and_a_new_one_does_not(self):
        header = "id,job,statement,fact-date,cites,grade,recorded-date,confirmed\r\n"
        facts = self.write(
            "rec/record/facts.csv", header
            + "f1,j1,Indexed 40 folders,2025,s1,A,2026-01-05,yes\r\n"
            + "f2,j1,Filed for three offices,2025,s1,A,2026-01-05,yes\r\n")
        self.write("rec/record/jobs.csv", "id\r\nj1\r\n")
        self.write("rec/record/sources.csv", "id,path\r\ns1,sources/note.txt\r\n")
        self.write("rec/sources/note.txt", "I indexed forty folders that year.\n")
        declaration = self.write(
            "rec/declaration.txt", "label: demo\nsources: record/sources.csv\n"
            "facts: record/facts.csv\njobs: record/jobs.csv\ngrades:\n  A\n")
        # A row the table already holds, so that the column is the only change.
        proposals = self.write(
            "work/proposals.csv", "id,job,statement,fact-date,source,quote,grade\r\n"
            "f9,j1,Indexed 40 folders,2025,s1,indexed forty folders,A\r\n")

        def lock(out):
            return self.cli("lock", self.path("work/PA"), "--claims",
                            self.path("rec/lists/CA.txt"), "--facts", facts, *FRONT_DESK,
                            "--out", self.path("work/" + out))

        def compare(name):
            return self.cli(
                "compare", self.path("work/" + name), self.path("work/PA"),
                self.path("work/RA"), "--claims", self.path("rec/lists/CA2.txt"), "--facts",
                facts, "--decision", "changed", "--tells", self.path("work/tells-A"),
                "--keyword-table",
                self.path("work/TC2"), "--posting", self.path("work/PC"), *FRONT_DESK)

        self.assertLocked(lock("LOCK-A"))
        added = record_ingest.run(declaration, proposals, folder=self.rec, add_column=True,
                                  yes=True, environ={})
        self.assertEqual(added.exit_code, 0, added.text or added.error)
        self.assertIn("HAVE f9\n", added.text)
        self.assertIn("added the quote column\n", added.text)

        code, out, err = compare("LOCK-A")
        self.assertEqual((code, err), (1, ""), out)
        self.assertIn("facts: 0 unchanged\nfact f1 changed\nfact f2 changed\n", out)
        self.assertIn("\nfindings: 2\n", out)

        self.assertLocked(lock("LOCK-B"), out="LOCK-B")
        code, out, err = compare("LOCK-B")
        self.assertEqual((code, err), (0, ""), out)
        self.assertIn("facts: 2 unchanged\n", out)


class QuoteRowCase(PolishCase):
    """A CSV claims list whose quotes may be rows of their own, ``status`` ``quote``, under the
    claim they belong to. The list holds the six entries of CA2, ids ``c-1`` to ``c-6`` and
    facts ``f-1`` to ``f-6``, so ``compare`` adds nothing and every finding is a changed claim."""

    HEADER = ["status", "sentence", "source", "quote", "note", "id", "facts"]
    ID, FACTS = 5, 6

    def rows(self, quoted):
        """{claim number: its row}, with a quote row under each claim in ``quoted`` keyed
        ``(number, "quote")``. Any other claim has its quote in the ``quote`` cell."""
        rows = {}
        for number, sentence in enumerate(CA2, 1):
            source = self.path("rec/sources/%s.txt" % sha256(sentence)[:8])
            cell = "" if number in quoted else sentence
            rows[number] = ["approved", sentence, source, cell, "", "c-%d" % number,
                            "f-%d" % number]
            if number in quoted:
                rows[number, "quote"] = ["quote", sentence, "", "", "", "", ""]
        return rows

    def write_table(self, name, header, rows):
        os.makedirs(self.path("rec/record"), exist_ok=True)
        with open(self.path("rec/record/" + name), "wb") as handle:
            handle.write(tables.data(header, rows))

    def write_list(self, rows):
        self.write_table("claims.csv", self.HEADER, list(rows.values()))

    def lock_list(self, rows):
        """Write the list and lock it as LOCK-A, in place of any lock already there."""
        if self.exists("LOCK-A"):
            os.remove(self.path("work/LOCK-A"))
        self.write_table("approvals.csv", ["date", "decision", "key", "shown"], [
            ["2026-12-20", "approved", claims.record_key(
                claims.prepare(sentence), self.path("rec/sources/%s.txt" % sha256(sentence)[:8]),
                sentence), "x"] for sentence in CA2])
        self.write_list(rows)
        return self.lock(claims_list="record/claims.csv")

    def changed_claims(self):
        """The numbers of the claims that ``compare`` reports as changed. The run is checked to
        have no other finding, and its exit status and pass record to agree."""
        got = self.cli(
            "compare", *(self.path("work/" + name) for name in ("LOCK-A", "PA", "RA")),
            "--claims", self.path("rec/record/claims.csv"), "--facts",
            self.path("rec/lists/FA.tsv"), "--decision", "changed", "--tells",
            self.path("work/tells-A"), "--keyword-table", self.path("work/TC2"), "--posting",
            self.path("work/PC"), *FRONT_DESK)
        found = [int(line.split()[1]) for line in got[1].splitlines()
                 if line.startswith("claim ") and line.endswith(" changed")]
        code = 1 if found else 0
        out = self.assertRan(got, code, len(found), status=code)
        self.assertIn("\nclaims: %d unchanged, 0 added\n" % (len(CA2) - len(found)), out)
        os.remove(self.path("work/LOCK-A.pass"))
        return found

    def assertEachChangeIsReported(self, quoted, column, numbers):
        """Lock the list, then change ``column`` of one claim at a time: ``compare`` names that
        claim and no other, and names none when nothing changed."""
        rows = self.rows(quoted)
        self.assertLocked(self.lock_list(rows))
        self.assertEqual(self.changed_claims(), [])
        for number in numbers:
            changed = {key: list(row) for key, row in rows.items()}
            changed[number][column] += "x"
            self.write_list(changed)
            with self.subTest(claim=number):
                self.assertEqual(self.changed_claims(), [number])


class QuoteRows(QuoteRowCase):
    """A claim is locked and compared with the id and facts of its own row."""

    def test_facts_changed_on_a_claim_after_a_quote_row_on_a_middle_claim(self):
        self.assertEachChangeIsReported((2,), self.FACTS, (3, 4, 5, 6))

    def test_facts_changed_on_the_last_claim_with_a_quote_row_on_it(self):
        self.assertEachChangeIsReported((6,), self.FACTS, (6,))

    def test_facts_changed_on_the_last_claim_with_quote_rows_on_it_and_on_a_middle_claim(self):
        self.assertEachChangeIsReported((2, 6), self.FACTS, (6,))

    def test_id_changed_on_a_claim_after_a_quote_row(self):
        self.assertEachChangeIsReported((2,), self.ID, (3, 4, 5, 6))

    def test_control_the_same_changes_with_no_quote_row(self):
        for column in (self.FACTS, self.ID):
            with self.subTest(self.HEADER[column]):
                self.assertEachChangeIsReported((), column, (3, 4, 5, 6))

    def test_id_or_facts_changed_on_a_quote_row_is_a_change_to_the_claim_above_it(self):
        for column in (self.FACTS, self.ID):
            with self.subTest(self.HEADER[column]):
                rows = self.rows((2, 4))
                self.assertLocked(self.lock_list(rows))
                rows[4, "quote"][column] = "x"
                self.write_list(rows)
                self.assertEqual(self.changed_claims(), [4])

    def test_a_row_with_no_status_or_sentence_but_a_source_or_a_note_is_refused(self):
        """Such a row is an entry with no status, so neither command pairs anything."""
        for column in (self.HEADER.index("source"), self.HEADER.index("note")):
            stray = [""] * len(self.HEADER)
            stray[column] = "x"
            rows = self.rows(())
            self.assertLocked(self.lock_list(rows))
            rows = dict(list(rows.items())[:2] + [("stray", stray)] + list(rows.items())[2:])
            with self.subTest(self.HEADER[column]):
                self.write_list(rows)
                self.assertNoPass(
                    self.cli("compare", *(self.path("work/" + name)
                                          for name in ("LOCK-A", "PA", "RA")),
                             "--claims", self.path("rec/record/claims.csv"), "--facts",
                             self.path("rec/lists/FA.tsv"), "--decision", "changed", "--tells",
                             self.path("work/tells-A"), *FRONT_DESK),
                    "unknown status in entry #3")
                self.assertNotLocked(self.lock_list(rows), "unknown status in entry #3")

    def test_a_row_that_is_a_comment_or_blank_moves_no_pair(self):
        for column, text in (("source", "# x"), ("note", "# x"), ("id", "x"), ("facts", "x")):
            extra = [""] * len(self.HEADER)
            extra[self.HEADER.index(column)] = text
            rows = self.rows(())
            self.assertLocked(self.lock_list(rows))
            self.write_list(dict(list(rows.items())[:2] + [("extra", extra)]
                                 + list(rows.items())[2:]))
            with self.subTest(column):
                self.assertEqual(self.changed_claims(), [])

    def assertAFirstRowThatIsNoEntryMovesNoPair(self, status):
        """Lock a list whose first data row holds only ``status``, an id and facts, then change
        the facts of claim 3: ``compare`` names claim 3 and no other."""
        first = [""] * len(self.HEADER)
        first[self.HEADER.index("status")] = status
        first[self.ID], first[self.FACTS] = "x", "x"
        rows = {"first": first, **self.rows(())}
        self.assertLocked(self.lock_list(rows))
        self.assertEqual(self.changed_claims(), [])
        rows[3][self.FACTS] += "x"
        self.write_list(rows)
        self.assertEqual(self.changed_claims(), [3])

    def test_a_first_row_whose_status_is_only_a_byte_order_mark_moves_no_pair(self):
        self.assertAFirstRowThatIsNoEntryMovesNoPair(chr(0xFEFF))

    def test_a_first_row_whose_status_is_a_byte_order_mark_then_a_hash_moves_no_pair(self):
        self.assertAFirstRowThatIsNoEntryMovesNoPair(chr(0xFEFF) + "#")


class LocksFromBeforeTheQuoteRowFix(QuoteRowCase):
    """A lock that 0.36.0 to 0.38.0 made from a CSV list with a quote row. Those versions paired
    the claims with the id and facts of every row that was not blank or a comment, quote rows
    included, by position."""

    def old_lock(self, rows):
        """LOCK-A as those versions wrote it: a new lock with its claim rows hashed their way."""
        self.assertLocked(self.lock_list(rows))
        held = []
        for status, sentence, source, quote, note, _id, _facts in rows.values():
            fields = [status, sentence, source] + ([note] if note else [])
            if status == "quote":
                held[-1].append(fields)
            else:
                held.append([fields] + ([["quote", quote]] if quote else []))
        cells = [[row[self.ID], row[self.FACTS]] for row in rows.values()]
        lines = [line for line in self.read("work/LOCK-A").splitlines()
                 if not line.startswith("claim\t")]
        lines[7:7] = ["claim\t%d\t%s" % (number, sha256(json.dumps(fields + [pair])))
                      for number, (fields, pair) in enumerate(zip(held, cells), 1)]
        self.write("work/LOCK-A", "\n".join(lines) + "\n")

    def test_every_claim_after_the_quote_row_is_reported_though_none_changed(self):
        """Claims 1 and 2 are unchanged. Claims 3 to 6, which did not change either, are each
        reported as changed, until the lock is made again."""
        rows = self.rows((2,))
        self.old_lock(rows)
        self.assertEqual(self.changed_claims(), [3, 4, 5, 6])
        self.assertLocked(self.lock_list(rows))
        self.assertEqual(self.changed_claims(), [])

    def test_with_no_quote_row_an_old_lock_still_matches(self):
        self.old_lock(self.rows(()))
        self.assertEqual(self.changed_claims(), [])

    # Known limit: an old lock holds the quote row's pair for the claim after it, so that claim
    # is not reported when its own id and facts became that pair since. Make the lock again.
    def test_an_old_lock_does_not_show_a_pair_that_became_the_quote_rows(self):
        rows = self.rows((2,))
        self.old_lock(rows)
        rows[3][self.ID] = rows[3][self.FACTS] = ""
        self.write_list(rows)
        self.assertEqual(self.changed_claims(), [4, 5, 6])


if __name__ == "__main__":
    unittest.main()
