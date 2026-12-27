"""Tests of ``track-record gather mine``. Every file and name is invented and made by the test."""

import builtins
import contextlib
import errno
import hashlib
import io
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from career_track_record import cli, gather_inventory, gather_mine  # noqa: E402

HELP = """\
usage: track-record gather inventory DECLARATION
       track-record gather mine DECLARATION
       track-record gather evidence DECLARATION
       track-record gather authors DIR [--ext LIST] [--head N]
                                       [--group SUBSTR ...] [--list SUBSTR]
       track-record gather fleet SNAPSHOT --prefix PREFIX [--exclude-repo NAME ...]
                                 [--snapshot-date YYYY-MM-DD] [--list]
       track-record gather add PROPOSALS [--yes]

Find out what is in the folders the declaration names, check your evidence tables, and add the jobs, sources and facts your app proposes.

  inventory   count and list the files and group identical copies; it writes one
              new file, the list, and changes nothing else
  mine        read the listed files and say which hold your declared names,
              bylines, addresses or domains; it writes nothing
  evidence    check the three tables you keep of jobs, sources and facts: that they
              point at each other, and that each fact is confirmed and graded; it
              writes nothing and reads no source

  authors     tally who created files according to @author headers, with
              dates from @created. Repeat --group to combine matching names.
              Use --list for paths, --ext for extensions and --head for characters.

  fleet       count distinct repos declaring a package with a plain string prefix
              in JSON or JSON.gz (shape A reads only node, shape B reads a repo map)
              Repeat --exclude-repo to omit repos. --list shows the sorted names.

  add         add jobs, sources and facts your app proposes, once each quote is
              found in its file

Inventory and mine never open files whose names suggest a credential.
Authors reads every matching regular file. It exits 0 with at least one header,
even if some files could not be read, and 2 with none.

  -h, --help  show this summary and exit

exit: 0 complete, 1 a file was not read, a table has a finding, a proposed line is
      refused, or no declaring repo remains, 2 DEAD or cannot run
"""

NAME = "Avery Quill"
ADDRESS = "avery@quill.example"
DECLARATION = ("label: invented\nfolders:\n  notes\noutput: list.tsv\n"
               "control: orbit lantern\n"
               "names:\n  Avery Quill\nbylines:\n  By A. Quill\n"
               "addresses:\n  avery@quill.example\ndomains:\n  quill.example\n")
MINE = "Minutes by Avery Quill.\n"
CONTROL = "The orbit lantern plan.\n"
# The words that may never reach standard output, however they got into a file or a path.
SECRET_WORDS = ("Avery", "avery", "A. Quill", "quill.example", "orbit lantern", "Minutes")
ZERO_WIDTH = chr(0x200B)    # a format character, which the source may not hold raw


class Dataless(object):
    """An lstat result with the macOS not-downloaded flag, which a test cannot really set."""

    def __init__(self, info):
        self.info = info
        self.st_flags = 0x40000000

    def __getattr__(self, name):
        return getattr(self.info, name)


def tree(top):
    """Every name under ``top`` with what it holds or points at."""
    found = {}
    for folder, dirs, names in os.walk(top):
        for name in dirs + names:
            full = os.path.join(folder, name)
            key = os.path.relpath(full, top)
            if os.path.islink(full):
                found[key] = ("link", os.readlink(full))
            elif os.path.isfile(full):
                with open(full, "rb") as handle:
                    found[key] = ("file", hashlib.sha256(handle.read()).hexdigest())
            else:
                found[key] = ("other",)
    return found


class MineCase(unittest.TestCase):
    def setUp(self):
        made = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, made)
        # The temporary folder may be reached through a link, which gather does not follow.
        self.top = os.path.realpath(made)
        os.mkdir(self.path("notes"))
        # Nothing of the person's own environment reaches the command: no config is found.
        self.settings = {"CTR_CONFIG_DIR": self.path("no-config")}

    def path(self, *parts):
        return os.path.join(self.top, *parts)

    def make(self, name, data):
        full = self.path(*name.split("/"))
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "wb") as handle:
            handle.write(data)
        return full

    def command(self, *args):
        """(exit code, standard output, standard error) of the command line, in process."""
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = cli.main(list(args), self.settings)
        return code, out.getvalue(), err.getvalue()

    def declare(self, declaration=DECLARATION):
        self.make("declaration.txt", declaration.encode("utf-8"))
        return self.path("declaration.txt")

    def inventory(self, declaration=DECLARATION):
        if os.path.exists(self.path("list.tsv")):
            os.remove(self.path("list.tsv"))
        result = gather_inventory.run(self.declare(declaration), self.settings)
        self.assertIn(result.exit_code, (0, 1), result.text + result.error)

    def mine(self, declaration=DECLARATION):
        return gather_mine.run(self.declare(declaration), self.settings)

    def both(self, declaration=DECLARATION):
        self.inventory(declaration)
        return self.mine(declaration)

    def note(self, name, text=MINE):
        return self.make("notes/" + name, text.encode("utf-8"))

    def write_list(self, *rows):
        """A list written by hand, to say what inventory saw before the folder changed."""
        lines = ["\t".join(gather_inventory._HEADER)]
        lines.extend("%s\t%s\t1\t\t\t" % row for row in rows)
        self.make("list.tsv", "".join(line + "\n" for line in lines).encode("utf-8"))

    def watched(self, declaration=DECLARATION, lstat=None):
        """(result, the names of every file opened while mine ran)."""
        opened = []
        real_open, real_os_open = builtins.open, os.open

        def watch(real):
            def spy(path, *args, **kwargs):
                if not isinstance(path, int):
                    opened.append(os.path.basename(str(path)))
                return real(path, *args, **kwargs)
            return spy

        path = self.declare(declaration)
        with mock.patch.object(builtins, "open", watch(real_open)), \
                mock.patch.object(os, "open", watch(real_os_open)), \
                mock.patch.object(os, "lstat", lstat or os.lstat):
            result = gather_mine.run(path, self.settings)
        return result, opened


class Candidates(MineCase):
    def test_each_item_is_named_by_key_and_position_and_the_tree_is_unchanged(self):
        self.note("a.txt", "Written by Avery Quill <avery@quill.example>.\n")
        self.note("b.txt", "By A. Quill\n")
        self.note("c.txt", CONTROL)
        self.note("d.txt", "Ask at sales.quill.example today.\n")
        self.note("e.txt", "Avery Quillon and aquill.examples\n")
        self.inventory()
        before = tree(self.top)
        result = self.mine()
        self.assertEqual(result.exit_code, 0)
        self.assertEqual(result.text.split("\n")[2:], [
            "candidate notes/a.txt: names #1, addresses #1, domains #1",
            "candidate notes/b.txt: bylines #1",
            "candidate notes/d.txt: domains #1",
            "searched 5", "not searched 0", "links 0", "credential 0", "placeholder 0",
            "special 0",
            "rows = searched + not searched + links + credential + placeholder + special: "
            "5 = 5 + 0 + 0 + 0 + 0 + 0",
            "candidates 3",
            "a candidate is a file that holds a declared item: you confirm which words are yours",
            "FOUND  invented: 3 candidates in 5 searched files", ""])
        head = result.text.split("\n")
        with open(self.path("list.tsv"), "rb") as handle:
            listed = hashlib.sha256(handle.read()).hexdigest()
        self.assertEqual(head[:2], [
            "declaration sha256 " + hashlib.sha256(DECLARATION.encode("utf-8")).hexdigest(),
            "list sha256 " + listed])
        after = tree(self.top)
        self.assertEqual(after, before)

    def test_matched_text_and_the_control_are_never_printed(self):
        self.note("a.txt", "Minutes by Avery Quill, avery@quill.example. orbit lantern\n")
        self.note("Avery Quill cv.txt")
        self.note("sub-QUILL.EXAMPLE/plain.txt")
        self.make("notes/avery@quill.example.docx", b"PK\x03\x04 invented")
        result = self.both()
        for word in SECRET_WORDS:
            with self.subTest(word=word):
                self.assertNotIn(word, result.text + result.error)
        with open(self.path("list.tsv"), encoding="utf-8") as handle:
            paths = [line.split("\t")[1] for line in handle.read().split("\n")[1:-1]]
        for hidden in ("notes/Avery Quill cv.txt", "notes/sub-QUILL.EXAMPLE/plain.txt"):
            self.assertIn("\ncandidate row #%d: names #1\n" % (paths.index(hidden) + 1),
                          result.text)
        number = paths.index("notes/avery@quill.example.docx") + 1
        self.assertIn("\nnot searched row #%d: not a text file\n" % number, result.text)
        self.assertIn("\ncandidate notes/a.txt: names #1, addresses #1, domains #1\n",
                      result.text)

    def test_the_folder_and_file_names_are_not_evidence(self):
        self.note("Avery Quill/plain.txt", CONTROL)
        result = self.both()
        self.assertEqual(result.exit_code, 0)
        self.assertIn("\ncandidates 0\n", result.text)

    def test_a_path_that_holds_the_control_phrase_is_shown_as_a_row(self):
        # The control phrase is never printed, so a path holding it is hidden like a path
        # holding an item. The folder is named for the control; the file holds an item.
        self.note("orbit lantern/plain.txt")
        self.note("c.txt", CONTROL)
        result = self.both()
        self.assertEqual(result.exit_code, 0)
        with open(self.path("list.tsv"), encoding="utf-8") as handle:
            paths = [line.split("\t")[1] for line in handle.read().split("\n")[1:-1]]
        number = paths.index("notes/orbit lantern/plain.txt") + 1
        self.assertIn("\ncandidate row #%d: names #1\n" % number, result.text)
        self.assertNotIn("orbit lantern", result.text)

    def test_a_type_it_cannot_read_is_listed_as_not_searched(self):
        self.note("a.txt")
        self.make("notes/deck.pptx", b"PK\x03\x04Avery Quill")
        self.make("notes/blob.bin", b"Avery Quill\x00")
        self.make("notes/old.gz", b"\x1f\x8bAvery Quill")
        self.make("notes/scan.dat", b"%PDF-1.4 Avery Quill")
        result = self.both()
        self.assertEqual(result.exit_code, 1)
        for name in ("blob.bin", "deck.pptx", "old.gz", "scan.dat"):
            self.assertIn("\nnot searched notes/%s: not a text file\n" % name, result.text)
        self.assertIn("\nsearched 1\nnot searched 4\n", result.text)
        self.assertIn("\nFOUND  invented: 1 candidates in 1 searched files; 4 not searched and "
                      "0 placeholder\n", result.text)

    def test_a_pdf_that_cannot_be_read_or_holds_no_text_is_not_searched(self):
        self.note("a.txt")
        self.make("notes/a.pdf", b"%PDF invented")
        self.inventory()
        for reply, reason in ((gather_mine.barred._Dead("pdftotext not found"),
                               "pdftotext not found"),
                              ("\f \n", "no text in the PDF")):
            with self.subTest(reason=reason):
                patch = ({"side_effect": reply} if isinstance(reply, Exception)
                         else {"return_value": reply})
                with mock.patch.object(gather_mine.barred, "_pdf_from_bytes", **patch):
                    result = self.mine()
                self.assertEqual(result.exit_code, 1)
                self.assertIn("\nnot searched notes/a.pdf: %s\n" % reason, result.text)

    def test_a_pdf_is_read_from_the_captured_bytes(self):
        self.make("notes/a.pdf", b"%PDF invented")
        self.inventory()
        with mock.patch.object(gather_mine.barred, "_pdf_from_bytes",
                               return_value=MINE) as reader:
            result = self.mine()
        self.assertIn("\ncandidate notes/a.pdf: names #1\n", result.text)
        self.assertEqual(reader.call_args_list[0][0][0], b"%PDF invented")

    @unittest.skipUnless(shutil.which("pdftotext"), "needs pdftotext")
    def test_a_real_pdf_is_searched(self):
        folder = os.path.join(ROOT, "tests", "fixtures", "barred")
        shutil.copy(os.path.join(folder, "sample.pdf"), self.path("notes", "sample.pdf"))
        text = gather_mine.barred._read_text(self.path("notes", "sample.pdf"), False)
        word = max(text.split(), key=len)
        declaration = DECLARATION.replace("  Avery Quill\n", "  %s\n" % word)
        result = self.both(declaration)
        self.assertIn("\ncandidate notes/sample.pdf: names #1\n", result.text)


class NeverOpened(MineCase):
    """Links, credential names and placeholders, whatever the list or today's folder says."""

    def assertUnopened(self, result, opened, name, term):
        self.assertIn("here.txt", opened)
        self.assertNotIn(name, opened)
        self.assertIn("\n%s 1\n" % term, result.text)
        self.assertNotIn("candidate notes/" + name, result.text)

    def test_the_rows_inventory_marked(self):
        self.note("here.txt")
        self.note("prod.env")
        self.note("cloud.txt")
        self.note("target-of-link.txt")
        os.symlink("target-of-link.txt", self.path("notes", "way"))
        real = os.lstat

        def lstat(path, *args, **kwargs):
            info = real(path, *args, **kwargs)
            return Dataless(info) if str(path).endswith("cloud.txt") else info

        with mock.patch.object(os, "lstat", lstat):
            self.inventory()
        result, opened = self.watched(lstat=lstat)
        for name, term in (("prod.env", "credential"), ("cloud.txt", "placeholder"),
                           ("way", "links")):
            with self.subTest(name=name):
                self.assertUnopened(result, opened, name, term)
        self.assertEqual(result.exit_code, 1)

    def test_a_listed_bucket_holds_though_the_file_looks_ordinary_now(self):
        self.note("here.txt")
        for bucket, name, term in (("link", "was-link.txt", "links"),
                                   ("credential", "was-pattern.txt", "credential"),
                                   ("placeholder", "was-cloud.txt", "placeholder"),
                                   ("special", "was-pipe.txt", "special")):
            with self.subTest(bucket=bucket):
                self.note(name)
                self.write_list(("hashed", "notes/here.txt"), (bucket, "notes/" + name))
                result, opened = self.watched()
                self.assertUnopened(result, opened, name, term)

    def test_a_credential_name_or_pattern_added_after_the_inventory(self):
        self.note("here.txt")
        for name, extra in (("id_invented", ""),
                            ("vault.txt", "credential-patterns:\n  VAULT*\n")):
            with self.subTest(name=name):
                self.note(name)
                self.write_list(("hashed", "notes/here.txt"), ("hashed", "notes/" + name))
                result, opened = self.watched(DECLARATION + extra)
                self.assertUnopened(result, opened, name, "credential")
                os.remove(self.path("notes", name))

    def test_a_listed_file_that_is_a_link_now(self):
        self.note("here.txt")
        self.make("outside/far.txt", MINE.encode("utf-8"))
        os.symlink(self.path("outside", "far.txt"), self.path("notes", "now-link.txt"))
        self.write_list(("hashed", "notes/here.txt"), ("hashed", "notes/now-link.txt"))
        result, opened = self.watched()
        self.assertUnopened(result, opened, "now-link.txt", "links")

    def test_a_listed_file_under_a_folder_that_is_a_link_now(self):
        self.note("here.txt")
        self.make("outside/far.txt", MINE.encode("utf-8"))
        os.symlink(self.path("outside"), self.path("notes", "sub"))
        self.write_list(("hashed", "notes/here.txt"), ("hashed", "notes/sub/far.txt"))
        result, opened = self.watched()
        self.assertUnopened(result, opened, "far.txt", "links")

    def test_a_listed_file_that_is_a_placeholder_now(self):
        self.note("here.txt")
        self.note("cloud.txt")
        self.inventory()
        real = os.lstat

        def lstat(path, *args, **kwargs):
            info = real(path, *args, **kwargs)
            return Dataless(info) if str(path).endswith("cloud.txt") else info

        result, opened = self.watched(lstat=lstat)
        self.assertUnopened(result, opened, "cloud.txt", "placeholder")
        self.assertEqual(result.exit_code, 1)

    @unittest.skipUnless(hasattr(os, "mkfifo"), "needs a named pipe")
    def test_a_listed_file_that_is_a_pipe_now(self):
        self.note("here.txt")
        os.mkfifo(self.path("notes", "pipe.txt"))
        self.write_list(("hashed", "notes/here.txt"), ("hashed", "notes/pipe.txt"))
        result, opened = self.watched()
        self.assertUnopened(result, opened, "pipe.txt", "special")

    def test_a_row_outside_the_declared_folders_stops_before_any_file_is_opened(self):
        self.note("here.txt")
        self.make("outside/far.txt", MINE.encode("utf-8"))
        for path in ("outside/far.txt", "notes/../outside/far.txt", self.path("outside/far.txt")):
            with self.subTest(path=path):
                self.write_list(("hashed", "notes/here.txt"), ("hashed", path))
                result, opened = self.watched()
                self.assertEqual(result.exit_code, 2)
                self.assertIn("DEAD   invented: row #2 of the list is not inside a declared "
                              "folder\n", result.text)
                self.assertNotIn("far.txt", opened)
                self.assertNotIn("here.txt", opened)

    def test_read_answers_and_rows_that_are_gone_or_unreadable(self):
        self.note("here.txt")
        self.write_list(("hashed", "notes/here.txt"), ("hashed", "notes/gone.txt"),
                        ("unreadable", "notes/shut.txt"))
        result = self.mine()
        self.assertEqual(result.exit_code, 1)
        self.assertIn("\nnot searched notes/gone.txt: missing\n", result.text)
        self.assertIn("\nnot searched notes/shut.txt: unreadable when the list was made\n",
                      result.text)
        for number, line in ((errno.EDEADLK, "placeholder 1"), (errno.EIO, "not searched 1")):
            with self.subTest(line=line):
                self.write_list(("hashed", "notes/here.txt"))
                with mock.patch.object(gather_mine, "_read",
                                       side_effect=OSError(number, "invented")):
                    result = self.mine()
                self.assertIn("\n%s\n" % line, result.text)


class Zero(MineCase):
    def assertVerdict(self, result, code, verdict):
        self.assertEqual(result.exit_code, code, result.text + result.error)
        self.assertEqual(result.text.split("\n")[-2], verdict)

    def test_none_needs_the_control_found_in_a_searched_file(self):
        self.note("a.txt", CONTROL)
        self.assertVerdict(self.both(), 0, "NONE   invented: no candidate in 1 searched files; "
                                           "control found")

    def test_a_control_that_is_not_found_is_dead(self):
        self.note("a.txt", "Nothing of note.\n")
        # Nor does a name that holds the control phrase count: the text is what was searched.
        self.note("orbit lantern.txt", "Nothing of note.\n")
        self.assertVerdict(self.both(), 2, "DEAD   invented: no candidate, and the control was "
                                           "not found")

    def test_a_control_only_in_a_file_that_is_not_searched_is_dead(self):
        self.note("a.txt", "Nothing of note.\n")
        self.make("notes/b.bin", b"orbit lantern\x00")
        self.note("key.pem", CONTROL)
        self.assertVerdict(self.both(), 2, "DEAD   invented: no candidate, and the control was "
                                           "not found")

    def test_no_declared_control_is_dead_only_without_a_candidate(self):
        plain = DECLARATION.replace("control: orbit lantern\n", "")
        self.note("a.txt", "Nothing of note.\n")
        self.assertVerdict(self.both(plain), 2,
                           "DEAD   invented: no candidate, and no control is declared to show "
                           "the search could see")
        self.note("b.txt")
        self.assertVerdict(self.both(plain), 0,
                           "FOUND  invented: 1 candidates in 2 searched files")

    def test_no_file_searched_is_dead(self):
        self.make("notes/a.bin", b"\x00")
        self.assertVerdict(self.both(), 2, "DEAD   invented: no file searched")

    def test_a_declaration_inside_a_searched_folder_is_dead(self):
        inside = DECLARATION.replace("  notes\n", "  .\n").replace("list.tsv", "../unused.tsv")
        self.note("a.txt", "Nothing of note.\n")
        self.make("notes/declaration.txt", inside.encode("utf-8"))
        self.write_list(("hashed", "./a.txt"))
        shutil.copy(self.path("list.tsv"), self.path("unused.tsv"))
        result = gather_mine.run(self.path("notes", "declaration.txt"), self.settings)
        self.assertVerdict(result, 2, "DEAD   invented: the declaration is inside a searched "
                                      "folder")

    def test_a_list_that_is_missing_or_not_an_inventory_list_is_dead(self):
        self.note("a.txt")
        self.assertVerdict(self.mine(), 2, "DEAD   invented: the list is missing: run gather "
                                           "inventory first")
        header = "\t".join(gather_inventory._HEADER) + "\n"
        row = "hashed\tnotes/a.txt\t1\t\t\t\n"
        for data in (b"", b"\xff\n", b"other\n", (header + row[:-1]).encode(),
                     (header + "seen\tnotes/a.txt\t1\t\t\t\n").encode(),
                     (header + "hashed\tnotes/a.txt\n").encode(),
                     (header + "hashed\tnotes/a\\q.txt\t1\t\t\t\n").encode()):
            with self.subTest(data=data):
                self.make("list.tsv", data)
                self.assertVerdict(self.mine(), 2, "DEAD   invented: the list is not one gather "
                                                   "inventory wrote")

    def test_an_escaped_name_is_read_back(self):
        self.note("a\tb\nc\\d" + ZERO_WIDTH + ".txt")
        result = self.both()
        self.assertEqual(result.exit_code, 0)
        self.assertIn("\ncandidate notes/a\\tb\\nc\\\\d\\u200b.txt: names #1\n", result.text)


    def test_a_name_that_is_not_utf_8_can_still_be_printed(self):
        self.note("a.txt")
        self.write_list(("hashed", "notes/a.txt"), ("hashed", "notes/b\\udcff.txt"))
        result = self.mine()
        self.assertIn("not searched notes/b\\udcff.txt: ", result.text)
        result.text.encode("utf-8")


class Declarations(MineCase):
    def test_a_declaration_problem_cannot_run(self):
        base = "label: invented\nfolders:\n  notes\noutput: list.tsv\n"
        cases = (
            (base, "the declaration has no names, bylines, addresses or domains"),
            (base + "names:\n", "the declaration has no names, bylines, addresses or domains"),
            (base + "names:\n  " + ZERO_WIDTH + "\n", "declaration line 6: an empty item"),
            (base + "names: Avery Quill\n",
             "declaration line 5: names is a list: write its items on indented lines"),
            (base + "names:\n  Avery Quill\ncontrol: " + ZERO_WIDTH + "\n",
             "the control phrase is empty"),
            (base.replace("invented", "quill") + "names:\n  Quill\n",
             "the label matches a declared item"),
        )
        for text, line in cases:
            with self.subTest(line=line):
                result = self.mine(text)
                self.assertEqual((result.exit_code, result.ran, result.text), (2, False, ""))
                self.assertIn("cannot run: " + line, result.error)
                self.assertNotIn("Avery", result.error)

    def test_inventory_accepts_the_declaration_mine_reads(self):
        self.note("a.txt")
        self.inventory()


class MineCommandLine(MineCase):
    def test_help_and_a_run(self):
        self.note("a.txt")
        self.inventory()
        with mock.patch.object(builtins, "open", side_effect=AssertionError("opened")):
            self.assertEqual(self.command("gather", "mine", "--help"), (0, HELP, ""))
        code, out, err = self.command("gather", "mine", self.declare())
        self.assertEqual((code, err), (0, ""))
        self.assertIn("\ncandidate notes/a.txt: names #1\n", out)

    def test_mine_usage_errors(self):
        for args, line in (
                (("gather", "mine"), "gather mine needs a DECLARATION file"),
                (("gather", "mine", "x", "y"),
                 "gather mine takes one DECLARATION file, not several"),
                (("gather", "mine", "--bogus", "x"), "unknown option --bogus")):
            with self.subTest(args=args):
                self.assertEqual(self.command(*args), (2, "", "cannot run: %s\n" % line))


if __name__ == "__main__":
    unittest.main()
