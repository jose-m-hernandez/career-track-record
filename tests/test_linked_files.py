"""Links in a record folder that a command would lose (storage spec revision 12). All data is
invented."""

import os
import pathlib
import shutil
import unittest
import zipfile
from unittest.mock import patch

from career_track_record import application, claims, storage, tables, trail
from tests.support.linked_case import RESUME, LinkedCase
from tests.support.linked_words import GUIDE, LINES

FILES = ("layout.txt", "README.md", "record/jobs.csv", "record/sources.csv",
         "record/facts.csv", "record/claims.csv", "record/approvals.csv", "record/terms.csv")
FOLDERS = ("sources", "record", "applications")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def line(number, path):
    return LINES[number].replace("<path>", path)


class StartAndSetupAtDeadLinks(LinkedCase):
    def test_start_stops_at_each_file_and_keeps_the_link_once_the_file_is_back(self):
        for number, name in enumerate(FILES):
            with self.subTest(name=name):
                self.folder("R%d" % number)
                self.setup_folder()
                restore = self.dead(self.at(name))
                self.stops(self.start_args(),
                                   line("6" if name == "record/sources.csv" else "1",
                                        self.at(name)))
                restore()
                if name != "record/sources.csv":
                    self.ran(*self.start_args())
                    self.assertTrue(os.path.islink(self.at(name)), "the link was not kept")

    def test_setup_stops_at_each_file_and_saves_no_settings(self):
        for number, name in enumerate(FILES):
            with self.subTest(name=name):
                self.folder("R%d" % number)
                self.setup_folder()
                shutil.rmtree(self.env["CTR_CONFIG_DIR"])
                if name != "README.md":
                    os.remove(self.at("README.md"))
                self.dead(self.at(name))
                self.stops(("setup", "--folder", self.r),
                                   line("2a" if name == "record/sources.csv" else "2",
                                        self.at(name)))

    def test_each_folder_inside(self):
        for number, name in enumerate(FOLDERS):
            for command, args_number in (("start", "3"), ("setup", "4")):
                with self.subTest(name=name, command=command):
                    self.folder("R%d%s" % (number, command))
                    self.setup_folder()
                    if os.path.isdir(self.at(name)):
                        shutil.rmtree(self.at(name))
                    os.symlink(self.at("not-there"), self.at(name))
                    args = (self.start_args() if command == "start"
                            else ("setup", "--folder", self.r))
                    self.stops(args, line(args_number, self.at(name)))

    def test_a_folder_never_set_up_gains_nothing(self):
        for command, number in (("start", "3"), ("setup", "4")):
            with self.subTest(command=command):
                self.folder("N" + command)
                os.mkdir(self.r)
                os.symlink(self.at("not-there"), self.at("applications"))
                args = self.start_args() if command == "start" else ("setup", "--folder", self.r)
                self.stops(args, line(number, self.at("applications")))
                self.assertTrue(os.listdir(self.r) == ["applications"], "something was made")

    def test_a_folder_link_leading_outside_is_refused_before_anything_is_made(self):
        for kind in ("live", "dead"):
            for command in ("start", "setup"):
                with self.subTest(kind=kind, command=command):
                    self.folder("O" + kind + command)
                    os.mkdir(self.r)
                    target = os.path.join(self.dir, "away", kind + command)
                    if kind == "live":
                        os.mkdir(target)
                    os.symlink(target, self.at("applications"))
                    args = (self.start_args() if command == "start"
                            else ("setup", "--folder", self.r))
                    before = self.picture()
                    code, _out, err = self.run_cli(*args)
                    self.assertEqual(code, 2, "the command did not exit 2")
                    self.assertTrue("is a link that leads outside the record folder" in err,
                                    "not today's message")
                    self.assertTrue(self.picture() == before, "something was made")

    def earlier(self, name):
        self.folder(name)
        self.write(self.at("claims-list.txt"), "approved\tCounted 900 shelves each week.\n")

    def test_an_earlier_folder_with_a_dead_layout_link(self):
        for command, number in (("start", "1"), ("setup", "2")):
            with self.subTest(command=command):
                self.earlier("E" + command)
                self.dead(self.at("layout.txt"))
                args = self.start_args() if command == "start" else ("setup", "--folder", self.r)
                self.stops(args, line(number, self.at("layout.txt")))

    def test_an_earlier_folder_and_a_folder_link_leading_outside(self):
        self.earlier("live")
        target = os.path.join(self.dir, "away", "kept")
        os.mkdir(target)
        os.symlink(target, self.at("sources"))
        out, _err = self.ran("setup", "--folder", self.r)
        self.assertTrue("track-record upgrade" in out, "setup did not name upgrade")
        before = self.picture()
        code, _out, err = self.run_cli(*self.start_args())
        self.assertEqual(code, 2, "start did not stop")
        self.assertTrue("from an earlier version" in err, "not the earlier-version message")
        self.assertTrue(self.picture() == before, "something was written")
        for command, number in (("start", "3"), ("setup", "4")):
            with self.subTest(command=command):
                self.earlier("dead" + command)
                os.symlink(os.path.join(self.dir, "away", "not-there"), self.at("sources"))
                args = self.start_args() if command == "start" else ("setup", "--folder", self.r)
                self.stops(args, line(number, self.at("sources")))

    def test_the_order_when_several_lead_nowhere(self):
        self.setup_folder()
        self.dead(self.at("record/jobs.csv"))
        self.dead(self.at("README.md"))
        self.stops(("setup", "--folder", self.r), line("2", self.at("README.md")))
        shutil.rmtree(self.at("applications"))
        os.symlink(self.at("not-there"), self.at("applications"))
        self.stops(("setup", "--folder", self.r), line("4", self.at("applications")))

    def test_the_roles_file_is_left_as_it_is(self):
        self.setup_folder()
        self.dead(self.at("record/roles.txt"))
        self.ran("setup", "--folder", self.r)
        self.assertTrue(os.path.islink(self.at("record/roles.txt")), "the link was not kept")


class UpgradeAtLinks(LinkedCase):
    TABLES = (("record/jobs.csv", "14a"), ("record/sources.csv", "14d"),
              ("record/facts.csv", "14a"), ("record/approvals.csv", "14a"),
              ("record/terms.csv", "14a"))
    OLD = (("claims-list.txt", "approved\tCounted 900 shelves each week.\n"),
           ("approvals.tsv", "2026-01-05\tapproved\tk1\tnone\n"),
           ("terms.tsv", "family\tpattern\tnote\nsql\tSQL\tx\n"))

    def earlier(self, name, *old):
        self.folder(name)
        os.mkdir(self.r)
        texts = dict(self.OLD)
        for one in old or ("claims-list.txt",):
            self.write(self.at(one), texts[one])

    def both(self):
        return (("upgrade", "--folder", self.r), ("upgrade", "--folder", self.r, "--yes"))

    def test_each_table_that_leads_nowhere(self):
        for index, (name, number) in enumerate(self.TABLES):
            self.earlier("T%d" % index)
            self.dead(self.at(name))
            for args in self.both():
                with self.subTest(name=name, args=args[-1]):
                    self.stops(args, line(number, self.at(name)))

    def test_a_folder_with_no_layout_and_no_old_file(self):
        self.folder("bare")
        self.dead(self.at("record/facts.csv"))
        for args in self.both():
            self.stops(args, line("14a", self.at("record/facts.csv")))

    def test_a_table_beside_the_file_it_is_made_from_keeps_todays_words(self):
        for index, (table, old) in enumerate((("record/approvals.csv", "approvals.tsv"),
                                              ("record/terms.csv", "terms.tsv"))):
            with self.subTest(table=table):
                self.earlier("B%d" % index, old)
                self.dead(self.at(table))
                before = self.picture()
                code, _out, err = self.run_cli("upgrade", "--folder", self.r, "--yes")
                self.assertEqual(code, 2, "upgrade did not stop")
                self.assertTrue("is already there and holds something else" in err,
                                "not today's message")
                self.assertTrue(self.picture() == before, "something changed")
                os.remove(self.at(table))
                self.ran("upgrade", "--folder", self.r, "--yes")

    def test_each_old_file_that_leads_to_no_file(self):
        for index, (old, _text) in enumerate(self.OLD):
            for kind in ("nowhere", "folder"):
                self.earlier("%s%d" % (kind, index), old)
                restore = None
                if kind == "nowhere":
                    restore = self.dead(self.at(old))
                else:
                    self.to_a_folder(self.at(old))
                for args in self.both():
                    with self.subTest(old=old, kind=kind, args=args[-1]):
                        self.stops(args, line("14b", self.at(old)))
                if restore:
                    with self.subTest(old=old, kind="back"):
                        restore()
                        self.ran("upgrade", "--folder", self.r, "--yes")
                        self.assertTrue(os.path.islink(self.at(old)), "the link was not kept")

    def test_each_folder_that_leads_nowhere(self):
        cases = [(name, "in") for name in FOLDERS] + [("sources", "out"),
                                                      ("applications", "out")]
        for index, (name, where) in enumerate(cases):
            self.earlier("D%d" % index)
            os.symlink(self.at("not-there") if where == "in"
                       else os.path.join(self.dir, "away", "not-there"), self.at(name))
            for args in self.both():
                with self.subTest(name=name, where=where, args=args[-1]):
                    self.stops(args, line("14c", self.at(name)))

    def test_record_leading_outside_keeps_todays_words(self):
        for kind in ("live", "dead"):
            with self.subTest(kind=kind):
                self.earlier("out" + kind)
                target = os.path.join(self.dir, "away", kind)
                if kind == "live":
                    os.mkdir(target)
                os.symlink(target, self.at("record"))
                before = self.picture()
                code, _out, err = self.run_cli("upgrade", "--folder", self.r, "--yes")
                self.assertEqual(code, 2, "upgrade did not stop")
                self.assertTrue("is a link that leads outside" in err, "not today's message")
                self.assertTrue(self.picture() == before, "something changed")

    def test_a_dead_layout_link_on_each_kind_of_folder(self):
        self.earlier("earlier")
        self.dead(self.at("layout.txt"))
        for args in self.both():
            self.stops(args, line("14", self.at("layout.txt")))
        for kind in ("current", "one"):
            self.folder(kind)
            self.setup_folder()
            if kind == "one":
                self.write(self.at("layout.txt"), "record folder layout 1\n")
            self.dead(self.at("layout.txt"))
            self.dead(self.at("record/facts.csv"))
            self.dead(self.at("record/sources.csv"))
            for args in self.both():
                with self.subTest(kind=kind, args=args[-1]):
                    self.stops(args, line("14", self.at("layout.txt")))

    def test_a_live_layout_link_on_a_layout_1_folder(self):
        self.setup_folder()
        self.write(self.at("layout.txt"), "record folder layout 1\n")
        self.live(self.at("layout.txt"))
        for args in self.both():
            self.stops(args, line("13", self.at("layout.txt")))

    def test_a_live_layout_link_on_a_current_folder_has_nothing_to_do(self):
        self.setup_folder()
        self.live(self.at("layout.txt"))
        out, _err = self.ran("upgrade", "--folder", self.r, "--yes")
        self.assertTrue("nothing to do" in out, "not today's answer")


PAGE = """# Avery Quintal
Contact: avery.quintal@example.com · +1 555 0142

## Experience

### Stock Lead, Example Grocers | 2020 – 2024
- Counted 900 shelves each week.
"""
NEW_PAGE = PAGE.replace("900", "950")
BULLET = "- Counted 900 shelves each week.\n"


class ApplicationCase(LinkedCase):
    def application(self, page=PAGE):
        """A: an application whose résumé and letter have a version, with the résumé's lines
        in a claims list written here."""
        app = self.started()
        rows = [["approved", text, "", "", "", "", ""]
                for text in ("Stock Lead, Example Grocers | 2020 – 2024",
                             "Counted 900 shelves each week.",
                             "Counted 950 shelves each week.")]
        with open(self.at("record/claims.csv"), "wb") as handle:
            handle.write(tables.data(list(claims.LIST_COLUMNS), rows))
        for document, text in (("resume", page), ("letter", page)):
            source = self.write(os.path.join(self.dir, "in", document + "-first.md"), text)
            self.ran("version", app, document, "--from", source, "--change", "page form")
        return app


class VersionAndTakeBackAtLinks(ApplicationCase):
    def command(self, app, command, document, text):
        source = self.write(os.path.join(self.dir, "in", "edit.md"), text)
        if command == "version":
            return ("version", app, document, "--from", source, "--change", "a change")
        return ("take-back", app, source, "--document", document)

    def each(self):
        index = 0
        for command, live, dead in (("version", "7", "8"), ("take-back", "9", "10")):
            for document in ("resume", "letter"):
                for name in (document + ".md", "versions.csv"):
                    index += 1
                    self.folder("V%d" % index)
                    app = self.application()
                    yield app, command, document, name, live, dead

    def test_a_live_link_stops_new_text_and_keeps_the_same_text(self):
        for app, command, document, name, live, _dead in self.each():
            with self.subTest(command=command, document=document, name=name):
                path = os.path.join(app, name)
                self.live(path)
                self.stops(self.command(app, command, document, NEW_PAGE), line(live, path))
                self.ran(*self.command(app, command, document, PAGE))
                self.assertTrue(os.path.islink(path), "the link was not kept")

    def test_a_dead_link_stops(self):
        for app, command, document, name, _live, dead in self.each():
            with self.subTest(command=command, document=document, name=name):
                path = os.path.join(app, name)
                self.dead(path)
                self.stops(self.command(app, command, document, NEW_PAGE), line(dead, path))
                if name == "versions.csv":
                    before = os.readlink(path)
                    self.ran(*self.command(app, command, document, PAGE))
                    self.assertTrue(os.readlink(path) == before, "the link changed")
                else:
                    self.stops(self.command(app, command, document, PAGE), line(dead, path))

    def test_a_link_to_a_folder_stops(self):
        for app, command, document, name, _live, dead in self.each():
            with self.subTest(command=command, document=document, name=name):
                path = os.path.join(app, name)
                self.to_a_folder(path)
                self.stops(self.command(app, command, document, NEW_PAGE), line(dead, path))
                if name != "versions.csv":
                    self.stops(self.command(app, command, document, PAGE), line(dead, path))

    def test_the_versions_file_is_named_before_the_list(self):
        app = self.application()
        self.live(os.path.join(app, "resume.md"))
        self.live(os.path.join(app, "versions.csv"))
        self.stops(self.command(app, "version", "resume", NEW_PAGE),
                   line("7", os.path.join(app, "resume.md")))

    def test_a_hard_link_becomes_two_files(self):
        app = self.application()
        path = os.path.join(app, "versions.csv")
        other = os.path.join(self.dir, "away", "other")
        os.link(path, other)
        self.ran(*self.command(app, "version", "resume", NEW_PAGE))
        self.assertFalse(os.path.samefile(path, other), "still one file")


@unittest.skipIf(getattr(os, "geteuid", lambda: 1)() == 0,
                 "root can write a read-only file, so there is nothing to refuse")
class ReadOnlyVersionsCsv(ApplicationCase):
    def test_a_read_only_versions_csv_stops_version_before_the_versions_file_is_written(self):
        app = self.application()
        version_file = os.path.join(app, "resume.md")
        csv = os.path.join(app, "versions.csv")
        kept = [pathlib.Path(path).read_bytes() for path in (version_file, csv)]
        os.chmod(csv, 0o444)
        try:
            source = self.write(os.path.join(self.dir, "in", "edit.md"), NEW_PAGE)
            code, _out, err = self.run_cli("version", app, "resume", "--from", source,
                                           "--change", "a change")
            after = [pathlib.Path(path).read_bytes() for path in (version_file, csv)]
            mode = os.stat(csv).st_mode & 0o777
        finally:
            os.chmod(csv, 0o644)
        self.assertTrue(code != 0, "version on a read-only versions.csv exited 0")
        self.assertTrue(after == kept, "version wrote a file before refusing read-only csv")
        self.assertTrue(mode == 0o444, "version changed the mode of a read-only versions.csv")
        self.assertTrue(err.startswith("Stopped: Permission denied: ")
                        and err.rstrip("\n").endswith("versions.csv"),
                        "version did not print the system's permission error for versions.csv")


class FinishAtLinks(ApplicationCase):
    def test_a_new_pair_stops_at_a_linked_list(self):
        pages = (("passing", PAGE), ("failing", PAGE + BULLET * 400))
        kinds = (("live", "11"), ("dead", "12"), ("folder", "12"))
        for index, (passes, page) in enumerate(pages):
            for kind, number in kinds:
                with self.subTest(passes=passes, kind=kind):
                    self.folder("F%d%s" % (index, kind))
                    app = self.application(page)
                    path = os.path.join(app, "versions.csv")
                    getattr(self, {"folder": "to_a_folder"}.get(kind, kind))(path)
                    self.stops(("finish", app, "--no-letter"), line(number, path))
                    self.assertFalse(os.path.exists(os.path.join(app, "final")),
                                     "final/ was made")

    def test_the_failing_page_does_fail_its_checks(self):
        app = self.application(PAGE + BULLET * 400)
        code, out, _err = self.run_cli("finish", app, "--no-letter")
        self.assertEqual(code, 1, "the page did not fail")
        self.assertTrue("FAIL" in out, "no check failed")

    def test_a_pair_already_made_goes_on(self):
        for kind in ("live", "dead"):
            with self.subTest(kind=kind):
                self.folder("made" + kind)
                app = self.application()
                self.ran("finish", app, "--no-letter")
                path = os.path.join(app, "versions.csv")
                getattr(self, kind)(path)
                before = os.readlink(path)
                self.ran("finish", app, "--no-letter")
                self.assertTrue(os.readlink(path) == before, "the link changed")

    def test_a_second_new_document_stops_before_anything_is_saved(self):
        app = self.application()
        self.ran("finish", app, "--no-letter")
        body = ["I admire Example Foods.", "Counted 900 shelves each week.",
                "I would count every aisle.", "Thank you for reading."]
        listing = self.at("record/claims.csv")
        header, rows = tables.read(listing)
        rows += [["approved", text, "", "", "", "", ""] for text in body if text != body[1]]
        with open(listing, "wb") as handle:
            handle.write(tables.data(header, rows))
        letter = PAGE.split("\n## ")[0].rstrip() + "\n\n" + "\n\n".join(body) + "\n"
        source = self.write(os.path.join(self.dir, "in", "letter.md"), letter)
        self.ran("version", app, "letter", "--from", source, "--change", "a letter")
        path = os.path.join(app, "versions.csv")
        self.live(path)
        self.stops(("finish", app), line("11", path))


class StartAtALinkedSourceList(LinkedCase):
    OTHER = RESUME.replace("900", "950")

    def test_a_live_link_stops_a_new_resume_and_keeps_a_listed_one(self):
        self.started()
        path = self.at("record/sources.csv")
        self.live(path)
        other = self.write(os.path.join(self.dir, "in", "other.txt"), self.OTHER)
        self.stops(self.start_args(other), line("5", path))
        self.ran(*self.start_args())
        self.assertTrue(os.path.islink(path), "the link was not kept")

    def test_nothing_is_written_when_the_layout_takes_the_name_and_a_row_is_needed(self):
        self.setup_folder()
        os.remove(self.at("record/roles.txt"))
        os.rmdir(self.at("sources"))
        os.symlink(self.at("record"), self.at("sources"))
        path = self.at("record/sources.csv")
        header, _rows = tables.read(path)
        listed = {"id": "s1", "path": "sources/roles.txt"}
        with open(path, "wb") as handle:
            handle.write(tables.data(header, [[listed.get(column, "") for column in header]]))
        target = self.live(path)
        before = self.read(target)
        whole = self.picture()
        code, _out, err = self.run_cli(*self.start_args(name="roles.txt"))
        self.assertTrue(os.path.islink(path), "the link was replaced")
        self.assertEqual(code, 2, "start did not stop")
        self.assertTrue(err == line("5", path) + "\n", "not the signed line")
        self.assertTrue(self.read(target) == before, "the linked table changed")
        self.assertTrue(self.picture() == whole, "something was written")

    def test_a_listed_resume_goes_on_when_the_layout_takes_its_name(self):
        self.setup_folder()
        os.remove(self.at("record/roles.txt"))
        os.rmdir(self.at("sources"))
        os.symlink(self.at("record"), self.at("sources"))
        path = self.at("record/sources.csv")
        header, _rows = tables.read(path)
        listed = {"id": "s1", "path": "sources/roles-2.txt"}
        with open(path, "wb") as handle:
            handle.write(tables.data(header, [[listed.get(column, "") for column in header]]))
        target = self.live(path)
        before = self.read(target)
        code, _out, _err = self.run_cli(*self.start_args(name="roles.txt"))
        self.assertTrue(code == 0, "start stopped although no row was needed")
        self.assertTrue(os.path.islink(path), "the link was replaced")
        self.assertTrue(self.read(target) == before, "the linked table changed")

    def test_the_append_itself_refuses_a_linked_list(self):
        self.started()
        path = self.at("record/sources.csv")
        target = self.live(path)
        before = self.read(target)
        other = self.write(os.path.join(self.dir, "in", "other.txt"), self.OTHER)
        with patch.object(application, "_refuse_linked_source_list", lambda *given: None):
            code, _out, err = self.run_cli(*self.start_args(other))
        self.assertTrue(os.path.islink(path), "the link was replaced")
        self.assertEqual(code, 2, "start did not stop")
        self.assertTrue(err == line("5", path) + "\n", "not the signed line")
        self.assertTrue(self.read(target) == before, "the linked table changed")

    def test_a_link_to_a_folder_stops(self):
        self.setup_folder()
        path = self.at("record/sources.csv")
        self.to_a_folder(path)
        self.stops(self.start_args(), line("6", path))

    def test_a_word_resume_whose_text_is_not_listed_stops(self):
        word = os.path.join(self.dir, "in", "resume.docx")
        os.makedirs(os.path.dirname(word), exist_ok=True)
        body = "".join("<w:p><w:r><w:t>%s</w:t></w:r></w:p>" % text
                       for text in RESUME.splitlines())
        with zipfile.ZipFile(word, "w") as out:
            out.writestr("word/document.xml",
                         '<w:document xmlns:w="http://schemas.openxmlformats.org/'
                         'wordprocessingml/2006/main"><w:body>%s</w:body></w:document>' % body)
        self.started()
        self.ran(*self.start_args(word))
        path = self.at("record/sources.csv")
        header, rows = tables.read(path)
        with open(path, "wb") as handle:
            handle.write(tables.data(header, [row for row in rows
                                              if not row[header.index("path")]
                                              .endswith("-text.txt")]))
        self.live(path)
        self.stops(self.start_args(word), line("5", path))

    def test_an_earlier_folder_keeps_its_own_message(self):
        self.write(self.at("claims-list.txt"), "approved\tCounted 900 shelves each week.\n")
        self.write(self.at("record/sources.csv"), "id,path\r\n")
        self.live(self.at("record/sources.csv"))
        before = self.picture()
        code, _out, err = self.run_cli(*self.start_args())
        self.assertEqual(code, 2, "start did not stop")
        self.assertTrue("from an earlier version" in err, "not the earlier-version message")
        self.assertTrue(self.picture() == before, "something was written")


class SettingsInsideTheRecordFolder(LinkedCase):
    def test_setup_still_replaces_a_linked_settings_file(self):
        self.env["CTR_CONFIG_DIR"] = self.r
        self.setup_folder()
        path = self.at("config.json")
        self.live(path)
        self.ran("setup", "--folder", self.at("other"))
        self.assertFalse(os.path.islink(path), "the settings file is still a link")


class HistoryAtLinks(ApplicationCase):
    def quoted(self):
        app = self.application()
        self.ran("note", app, "--kind", "decision", "--what", "their words", "--quote")
        rows = trail.read(app)
        return app, rows[-1]["id"]

    def commands(self):
        app, waiting = self.quoted()
        yield app, ("note", app, "--kind", "decision", "--what", "x"), "15", "16"
        yield app, ("trail", "confirm", app, waiting, "--text", "x"), "17", "18"

    def test_note_and_confirm_add_nothing(self):
        for index in range(2):
            for kind in ("live", "dead", "folder"):
                self.folder("H%d%s" % (index, kind))
                app, args, live, dead = list(self.commands())[index]
                path = os.path.join(app, "trail.csv")
                getattr(self, {"folder": "to_a_folder"}.get(kind, kind))(path)
                with self.subTest(command=args[0], kind=kind):
                    self.stops(args, line(live if kind == "live" else dead, path))

    def test_a_row_refused_today_is_refused_as_today(self):
        app = self.application()
        path = os.path.join(app, "trail.csv")
        self.live(path)
        before = self.picture()
        code, _out, err = self.run_cli("trail", "confirm", app, "T0001", "--text", "x")
        self.assertEqual(code, 1, "not today's exit status")
        self.assertTrue(err.startswith("refused: "), "not today's refusal")
        self.assertTrue(self.picture() == before, "something changed")

    def test_version_and_finish_do_their_step_and_warn(self):
        for kind, number in (("live", "19"), ("dead", "20"), ("folder", "20")):
            with self.subTest(kind=kind):
                self.folder("W" + kind)
                app = self.application()
                path = os.path.join(app, "trail.csv")
                getattr(self, {"folder": "to_a_folder"}.get(kind, kind))(path)
                link = os.readlink(path)
                held = self.read(path) if kind == "live" else None
                source = self.write(os.path.join(self.dir, "in", "new.md"), NEW_PAGE)
                _out, err = self.ran("version", app, "resume", "--from", source,
                                     "--change", "a change")
                self.assertTrue(err == line(number, path) + "\n", "not the warning")
                _out, err = self.ran("finish", app, "--no-letter")
                self.assertTrue(err == line(number, path) + "\n", "not the warning")
                self.assertTrue(b"Counted 950 shelves each week."
                                in self.read(os.path.join(app, "resume.md")).split(b"## v2")[-1],
                                "the new version does not hold the new text")
                final = os.path.join(app, "final")
                for extension in (".md", ".pdf"):
                    made = [name for name in os.listdir(final) if name.endswith(extension)]
                    code = len(made)
                    self.assertEqual(code, 1, "not one file of this kind")
                    self.assertTrue(os.path.getsize(os.path.join(final, made[0])) > 0,
                                    "a file of this kind is empty")
                self.assertTrue(os.readlink(path) == link, "the link changed")
                if held is not None:
                    self.assertTrue(self.read(path) == held, "what it leads to changed")

    def test_take_back_says_nothing(self):
        app = self.application()
        path = os.path.join(app, "trail.csv")
        self.live(path)
        held = self.read(path)
        source = self.write(os.path.join(self.dir, "in", "edit.md"), NEW_PAGE)
        _out, err = self.ran("take-back", app, source, "--document", "resume")
        self.assertTrue(err == "", "take-back wrote to standard error")
        self.assertTrue(os.path.islink(path) and self.read(path) == held, "the history changed")


class StartAtARepeatedPathColumn(LinkedCase):
    def test_the_check_reads_the_column_the_row_is_added_by(self):
        self.started()
        path = self.at("record/sources.csv")
        header, rows = tables.read(path)
        with open(path, "wb") as handle:
            handle.write(tables.data(header + ["path"],
                                     [row + ["sources/other.txt"] for row in rows]))
        self.live(path)
        self.stops(self.start_args(), line("5", path))


class MissingTablesAreOnlyCreated(LinkedCase):
    FILLED = b"id,path\r\ns1,sources/invented.txt\r\n"

    def filled_meanwhile(self, path):
        """Another command makes and fills ``path`` just before it is written here."""
        real = storage.write_new_or_replace

        def write(target, data, **options):
            if os.path.abspath(target) == path and not os.path.lexists(path):
                with open(path, "wb") as handle:
                    handle.write(self.FILLED)
            return real(target, data, **options)

        return patch.object(storage, "write_new_or_replace", write)

    def test_setup_keeps_a_table_filled_meanwhile(self):
        self.setup_folder()
        path = self.at("record/sources.csv")
        os.remove(path)
        with self.filled_meanwhile(path):
            self.ran("setup", "--folder", self.r)
        self.assertTrue(self.read(path) == self.FILLED, "setup did not keep the table")

    def test_upgrade_keeps_a_table_filled_meanwhile(self):
        self.write(self.at("claims-list.txt"), "approved\tCounted 900 shelves each week.\n")
        path = self.at("record/sources.csv")
        with self.filled_meanwhile(path):
            self.ran("upgrade", "--folder", self.r, "--yes")
        self.assertTrue(self.read(path) == self.FILLED, "upgrade did not keep the table")

    def test_setup_keeps_a_layout_file_made_meanwhile(self):
        path = self.at("layout.txt")
        self.FILLED = (storage.LAYOUT_TEXT + "# kept\n").encode("utf-8")
        with self.filled_meanwhile(path):
            self.ran("setup", "--folder", self.r)
        self.assertTrue(self.read(path) == self.FILLED, "setup did not keep layout.txt")

    def test_setup_keeps_a_readme_made_meanwhile(self):
        path = self.at("README.md")
        with self.filled_meanwhile(path):
            self.ran("setup", "--folder", self.r)
        self.assertTrue(self.read(path) == self.FILLED, "setup did not keep README.md")

    def test_upgrade_keeps_a_readme_made_meanwhile(self):
        self.write(self.at("claims-list.txt"), "approved\tCounted 900 shelves each week.\n")
        path = self.at("README.md")
        with self.filled_meanwhile(path):
            self.ran("upgrade", "--folder", self.r, "--yes")
        self.assertTrue(self.read(path).startswith(self.FILLED), "upgrade did not keep README.md")


def not_a_file(path):
    return "Stopped: %s is not a file; nothing was changed" % path


class FolderWhereATableBelongs(ApplicationCase):
    def folder_at(self, path):
        if os.path.lexists(path):
            os.remove(path)
        os.mkdir(path)
        return path

    def test_version_and_take_back_save_nothing(self):
        for command in ("version", "take-back"):
            with self.subTest(command=command):
                self.folder("D" + command)
                app = self.application()
                path = self.folder_at(os.path.join(app, "versions.csv"))
                source = self.write(os.path.join(self.dir, "in", "edit.md"), NEW_PAGE)
                args = (("version", app, "resume", "--from", source, "--change", "a change")
                        if command == "version"
                        else ("take-back", app, source, "--document", "resume"))
                self.stops(args, not_a_file(path))

    def test_finish_saves_no_pair(self):
        app = self.application()
        path = self.folder_at(os.path.join(app, "versions.csv"))
        self.stops(("finish", app, "--no-letter"), not_a_file(path))

    def test_start_copies_no_resume(self):
        self.setup_folder()
        path = self.folder_at(self.at("record/sources.csv"))
        self.stops(self.start_args(), not_a_file(path))

    def test_start_stops_at_each_table_and_changes_nothing(self):
        for name in ("jobs.csv", "sources.csv", "facts.csv", "claims.csv", "approvals.csv",
                     "terms.csv"):
            with self.subTest(name=name):
                self.folder("S" + name)
                path = self.at("record/" + name)
                os.makedirs(path)
                self.stops(self.start_args(), not_a_file(path))

    def test_upgrade_stops_before_writing_anything(self):
        for name in ("jobs.csv", "sources.csv", "facts.csv", "claims.csv", "approvals.csv",
                     "terms.csv"):
            with self.subTest(name=name):
                self.folder("U" + name)
                self.write(self.at("claims-list.txt"),
                           "approved\tCounted 900 shelves each week.\n")
                path = self.at("record/" + name)
                os.makedirs(path)
                self.stops(("upgrade", "--folder", self.r, "--yes"), not_a_file(path))
                self.stops(("upgrade", "--folder", self.r), not_a_file(path))


class Guides(unittest.TestCase):
    def test_each_guide_sentence_is_in_its_guide(self):
        for number, name in (("22", "setup.md"), ("22a", "setup.md"),
                             ("23", "start.md"), ("24", "trail.md")):
            with open(os.path.join(ROOT, "docs", "guides", name), encoding="utf-8") as handle:
                text = handle.read()
            with self.subTest(number=number):
                self.assertTrue(GUIDE[number] in text, "the signed sentence is not in the guide")


# Storage spec revision 18 (card item 8, signed 2026-12-25). The two lines are copied from the
# signed text; status and trail show print them with the exit 2 the spec names.
STATUS_OUT = ('Stopped: <path> is a link that leads out of the application folder, so it was not '
              'read. Replace the link with a copy of the file it leads to, then run status again')
TRAIL_OUT = ('cannot run: <path> is a link that leads out of the application folder, so it was '
             'not read. Replace the link with a copy of the file it leads to, then run trail show '
             'again')

# Storage spec revision 20 (card item 4a, signed 2026-12-26), copied from the signed text.
FINISH_OUT = ('Stopped: <path> is a link that leads out of the application folder, so it was not '
              'read. Replace the link with a copy of the file it leads to, then run finish again')


class StatusAndTrailAtLinksOut(LinkedCase):
    def app_with_a_link_out(self, name):
        """A started application whose file ``name`` is a link out of the application folder
        (a live file moved away, or a link to nothing where the file is not there)."""
        app = self.started()
        path = os.path.join(app, name)
        if os.path.lexists(path):
            self.live(path)
        else:
            self.dead(path)
        return app, path

    def test_status_is_a_positive_control_without_links(self):
        self.folder("Sctl")
        app = self.started()
        self.ran("status", app)

    def test_status_stops_at_each_file_a_link_takes_out(self):
        # Order of the files as status reads them: posting, research, requirement map, resume,
        # letter. Folders tests/ and final/ are not covered (card item 8).
        for index, name in enumerate(("posting.md", "research.md", "requirement-map.md",
                                      "resume.md", "letter.md")):
            with self.subTest(name=name):
                self.folder("S%d" % index)
                app, path = self.app_with_a_link_out(name)
                self.stops(("status", app), STATUS_OUT.replace("<path>", path))

    def test_status_names_each_file_a_link_takes_out_in_reading_order(self):
        # resume.md is linked first, but status reads posting.md before resume.md, so its line
        # comes first. Each file gets its own Stopped: line; nothing else is printed.
        self.folder("Sboth")
        app = self.started()
        resume = os.path.join(app, "resume.md")
        posting = os.path.join(app, "posting.md")
        self.live(resume)
        self.live(posting)
        self.stops(("status", app), "\n".join((STATUS_OUT.replace("<path>", posting),
                                              STATUS_OUT.replace("<path>", resume))))

    def test_finish_stops_at_each_file_a_link_takes_out(self):
        # A link to nothing where there is no letter yet; posting.md and resume.md are moved.
        for index, name in enumerate(("posting.md", "resume.md", "letter.md")):
            with self.subTest(name=name):
                self.folder("F%d" % index)
                app, path = self.app_with_a_link_out(name)
                self.stops(("finish", app), FINISH_OUT.replace("<path>", path))

    def test_finish_names_each_file_a_link_takes_out_in_reading_order(self):
        self.folder("Fboth")
        app = self.started()
        resume = os.path.join(app, "resume.md")
        posting = os.path.join(app, "posting.md")
        self.live(resume)
        self.live(posting)
        self.stops(("finish", app, "--no-letter"),
                   "\n".join((FINISH_OUT.replace("<path>", posting),
                              FINISH_OUT.replace("<path>", resume))))

    def test_finish_control_without_links_is_not_refused_as_a_link(self):
        self.folder("Fctl")
        app = self.started()
        _code, _out, err = self.run_cli("finish", app, "--no-letter")
        self.assertFalse("leads out of the application folder" in err,
                         "the link refusal printed with no link")

    def test_trail_show_stops_at_a_trail_csv_link_out(self):
        self.folder("Ttrail")
        app = self.started()
        path = os.path.join(app, "trail.csv")
        if os.path.lexists(path):
            self.live(path)
        else:
            self.dead(path)
        self.stops(("trail", "show", app), TRAIL_OUT.replace("<path>", path))

    def test_trail_show_control_a_regular_trail_csv_is_not_refused_as_a_link(self):
        self.folder("Tctl")
        app = self.started()
        path = os.path.join(app, "trail.csv")
        if os.path.lexists(path):
            os.remove(path)
        self.write(path, "")
        _code, _out, err = self.run_cli("trail", "show", app)
        self.assertFalse("leads out of the application folder" in err, "the link refusal printed for a regular trail.csv")


if __name__ == "__main__":
    unittest.main()
