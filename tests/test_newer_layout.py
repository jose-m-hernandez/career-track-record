"""Every command that reaches a record folder refuses one with a newer layout, says to download
the latest version, and writes nothing (docs/specs/storage.md section 2). Four commands read only the
files they are given and do not look for layout.txt. All data is invented."""

import contextlib
import hashlib
import io
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

from career_track_record import application, barred, claims, cli, storage, tables
from tests import test_keyword_count, test_polish

MESSAGE = ("this record folder uses layout 3, newer than this copy of track-record knows; "
           "download the latest version")
LINE = "Counted 900 shelves each week."
PAGE = """# Avery Quintal
Contact: avery.quintal@example.com

## Experience

- Counted 900 shelves each week.
"""
RESUME = """Avery Quintal
avery.quintal@example.com
EXPERIENCE
Stock Lead, Example Grocers (2020 - 2024)
• Counted 900 shelves each week.
"""
POSTING = """Inventory Clerk at Example Foods
- Count stock each week
"""

# Commands that find the record folder through the config or by name. No word here is a path
# into the record folder. {out} is a folder outside it, {name} an application's name.
CONFIGURED = {
    "build": "build {out}/page.md --out {out}/page.pdf",
    "claims": "claims --control Counted {out}/line.txt",
    "barred": "barred {out}/page.md",
    "tone": "tone {out}/page.md",
    "keywords_demand": "keywords demand",
    "keywords_report": "keywords report --copy {out}/page.md",
    "answers": "answers check",
    "answers_form": "answers form {name}",
    "ready": "ready {out}/sheet.md",
    "approve_list": "approve --proposals {out}/proposals.txt",
    "approve_decide": "approve --proposals {out}/proposals.txt --shown 0 --yes 1",
    "approve_withdraw": "approve --withdraw 1",
    "record_ingest": "record --ingest {out}/declaration.json {out}/proposals.tsv",
    "status_all": "status",
    "status_name": "status {name}",
    "version": "version {name} resume --from {out}/page.md --change edit",
    "finish": "finish {name}",
    "take_back": "take-back {name} {out}/page.md",
    "upgrade": "upgrade",
    "find_lines": "find-lines --word shelves",
    "drafts_sends": "drafts sends",
    "note": "note {name} --kind decision --what text",
    "trail_show": "trail show {name}",
    "trail_confirm": "trail confirm {name} t1 --text words",
    "report": "report {name} --html",
}

# Commands given a path in the record folder, run with no config. {rec} is the record folder,
# {app} an application folder in it.
NAMED = {
    "claims_list": "claims --list {rec}/record/claims.csv --control Avery {out}/page.md",
    "claims_placement": "claims --placement {rec}/placement.json {out}/page.md",
    "barred_list": "barred --list {rec}/barred-list.txt {out}/page.md",
    "tone_rules": "tone --rules={rec}/tone-rules.json {out}/page.md",
    "keywords_coverage": "keywords coverage --terms {rec}/record/terms.csv {out}/page.md",
    "record": "record {rec}/declaration.json",
    "absence": "absence {rec}/declaration.json",
    "roles": "roles {rec}/placement.json --out {rec}/roles.md",
    "change_page": "change-page --list {rec}/record/claims.csv --control Avery --postings "
                   "{rec}/postings --terms {rec}/record/terms.csv --placeholders "
                   "{out}/page.md --out {rec}/change.md {out}/page.md",
    "find_lines_folder": "find-lines --word shelves --folder {rec}",
    "upgrade_folder": "upgrade --folder {rec}",
    "start_folder": "start --resume {out}/cv.txt --posting {out}/posting.txt --folder {rec}",
    "status_app": "status {app}",
    "version_app": "version {app} resume --from {out}/page.md --change edit",
    "finish_app": "finish {app}",
    "take_back_app": "take-back {app} {out}/page.md",
    "note_app": "note {app} --kind decision --what text",
    "trail_app": "trail show {app}",
    "report_app": "report {app} --html",
    "drafts_sends_app": "drafts sends {app}",
    "drafts_check": "drafts check {app}/resume.md",
    "drafts_extract": "drafts extract {app}/resume.md v1 --out {app}/v1.md",
    "panel": "panel check {app}/tests/plan.json",
    "packet": "packet freeze {app}/tests/plan.json",
    "ab": "ab check {app}/tests/plan.json",
    "try": "try {out}/page.md {app}/posting.md --out {app}/tests/run --reader fake",
    "parse": "parse --name Avery {app}/final/page.pdf",
    "page_budget": "page-budget --control Avery --max-pages 1 {app}/final/page.pdf",
    "authorship": "authorship --list-identities {rec}",
    "gather": "gather authors {rec}/sources",
}


class NewerLayout(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = os.path.realpath(temp.name)
        self.rec = os.path.join(self.dir, "record-folder")
        self.out = os.path.join(self.dir, "out")
        self.env = {"CTR_CONFIG_DIR": os.path.join(self.dir, "config")}
        self.write("out/page.md", PAGE)
        self.write("out/line.txt", LINE + "\n")
        self.write("out/sheet.md", "# Sheet\n## Checks\n")
        self.write("out/cv.txt", RESUME)
        self.write("out/posting.txt", POSTING)
        code, _out, err = self.run_cli("start --resume {out}/cv.txt --posting {out}/posting.txt "
                                       "--folder {rec}")
        self.assertEqual(code, 0, "start did not exit 0")
        self.name = os.listdir(os.path.join(self.rec, "applications"))[0]
        self.app = os.path.join(self.rec, "applications", self.name)
        self.write("record-folder/sources/saved.txt", POSTING)
        with open(os.path.join(self.rec, "record", "claims.csv"), "wb") as handle:
            handle.write(tables.data(
                ["status", "sentence", "source", "quote", "note", "id", "facts"],
                [["approved", LINE, "sources/cv.txt", LINE, "", "c1", ""]]))

    def write(self, name, text):
        path = os.path.join(self.dir, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)

    def run_cli(self, command, env=None):
        args = [word.format(rec=self.rec, out=self.out, app=getattr(self, "app", ""),
                            name=getattr(self, "name", ""))
                for word in command.split()]
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = cli.main(args, self.env if env is None else env)
        return code, out.getvalue(), err.getvalue()

    def layout(self, number):
        path = os.path.join(self.rec, "layout.txt")
        if number is None:
            os.replace(path, os.path.join(self.dir, "layout-taken-away"))
            return
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("record folder layout %d\n" % number)

    def tree(self):
        found = {}
        for top, folders, files in os.walk(self.dir):
            for name in folders:
                found[os.path.join(top, name)] = None
            for name in files:
                with open(os.path.join(top, name), "rb") as handle:
                    found[os.path.join(top, name)] = hashlib.sha256(handle.read()).hexdigest()
        return found

    def refused(self, command, line, env=None):
        before = self.tree()
        code, out, err = self.run_cli(command, env)
        with self.subTest(code=code, out=out[:200], err=err[:200]):
            self.assertTrue((code, out, err) == (2, "", line + "\n"), "not refused as it should be")
        self.assertTrue(self.tree() == before, "something was written")

    def start_of(self, command):
        word = command.split()[0]
        return "Stopped" if word in cli._APPLICATION_COMMANDS else "cannot run"

    def test_setup_folder(self):
        self.layout(3)
        self.env = {"CTR_CONFIG_DIR": os.path.join(self.dir, "other-config")}
        self.refused("setup --folder {rec}", "cannot run: setup: " + MESSAGE)

    def test_setup_folder_inside(self):
        self.layout(3)
        self.refused("setup --folder {rec}/inner", "cannot run: setup: " + MESSAGE)

    def link_into_the_record(self):
        """A link outside the newer record folder that leads to a folder inside it. No
        layout.txt is at or above the path as written, so only following the link finds it."""
        self.layout(3)
        os.symlink(os.path.join(self.rec, "sources"), os.path.join(self.out, "link"))

    def test_build_out_through_a_link(self):
        # No config, so that only the look at the given path can refuse.
        self.link_into_the_record()
        self.refused("build {out}/page.md --out {out}/link/page.pdf", "cannot run: " + MESSAGE,
                     env={"CTR_CONFIG_DIR": os.path.join(self.dir, "no-config")})

    def test_approve_proposals_through_a_link(self):
        self.link_into_the_record()
        self.write("record-folder/sources/proposals.txt", LINE + "\n")
        self.refused("approve --proposals {out}/link/proposals.txt", "cannot run: " + MESSAGE,
                     env={"CTR_CONFIG_DIR": os.path.join(self.dir, "no-config")})

    def test_setup_folder_through_a_link(self):
        self.link_into_the_record()
        self.env = {"CTR_CONFIG_DIR": os.path.join(self.dir, "other-config")}
        self.refused("setup --folder {out}/link", "cannot run: setup: " + MESSAGE)

    def test_the_claims_list_of_a_newer_folder_is_not_read(self):
        # A declaration anywhere may name the list, so the reader of the list refuses it too.
        self.layout(3)
        with self.assertRaises(claims.ListError) as caught:
            claims.current_entries(os.path.join(self.rec, "record", "claims.csv"))
        self.assertTrue(str(caught.exception) == MESSAGE, "the message is another one")

    def nest(self):
        """Move the layout 1 record folder into a folder with a newer layout."""
        outer = os.path.join(self.dir, "outer")
        os.mkdir(outer)
        os.rename(self.rec, os.path.join(outer, "nested"))
        self.rec = os.path.join(outer, "nested")
        self.app = os.path.join(self.rec, "applications", self.name)
        self.write("outer/layout.txt", "record folder layout 3\n")
        self.env = {"CTR_CONFIG_DIR": os.path.join(self.dir, "nested-config")}

    def test_a_layout_1_folder_inside_a_newer_one_is_not_refused(self):
        # The nearest layout.txt at or above a path says which layout it has.
        self.nest()
        code, _out, err = self.run_cli("setup --folder {rec}")
        self.assertTrue("newer than" not in err and code == 0, "setup refused")
        for command in ("claims --control Counted {out}/line.txt",
                        "claims --list {rec}/record/claims.csv --control Counted "
                        "{out}/line.txt",
                        "status",
                        "status {app}"):
            with self.subTest(command=command):
                code, _out, err = self.run_cli(command)
                self.assertTrue("newer than" not in err and code == 0, "refused")
        for command in list(CONFIGURED.values()) + list(NAMED.values()):
            with self.subTest(command=command):
                _code, out, err = self.run_cli(command)
                self.assertTrue("newer than" not in out + err, "refused")

    def test_files_of_the_newer_folder_around_it_are_still_refused(self):
        self.nest()
        self.write("outer/saved.txt", POSTING)
        self.write("outer/sub/saved.txt", POSTING)
        for command in ("barred {rec}/../saved.txt",
                        "barred {rec}/../sub/saved.txt",
                        "claims --list {rec}/../sub/claims.csv --control Counted {out}/line.txt",
                        "setup --folder {rec}/../sub"):
            with self.subTest(command=command):
                start = "cannot run: setup" if command.startswith("setup") else "cannot run"
                self.refused(command, "%s: %s" % (start, MESSAGE))

    def test_start_with_the_configured_folder(self):
        self.layout(3)
        self.refused("start --resume {out}/cv.txt --posting {out}/posting.txt",
                     "Stopped: " + MESSAGE)

    def test_start_elsewhere_keeps_the_usual_folder(self):
        self.layout(3)
        config = os.path.join(self.env["CTR_CONFIG_DIR"], "config.json")
        with open(config, "rb") as handle:
            before = handle.read()
        code, out, err = self.run_cli("start --resume {out}/cv.txt --posting {out}/posting.txt "
                                      "--folder {out}/second")
        self.assertEqual(code, 0, "start did not exit 0")
        self.assertTrue("note: your usual record folder is " + self.rec in out, "no note")
        with open(config, "rb") as handle:
            self.assertTrue(handle.read() == before, "the config changed")

    def test_layout_1_and_no_layout_are_not_refused(self):
        # One line the claims list has not approved, so that build reads the list and refuses it.
        self.write("out/page.md", PAGE + "- Restocked 40 carts each day.\n")
        for number in (1, None):
            self.layout(number)
            for command in ("claims --control Counted {out}/line.txt",
                            "claims --list {rec}/record/claims.csv --control Counted "
                            "{out}/line.txt",
                            "build {out}/page.md --out {out}/page-%s.pdf" % number,
                            "setup --folder {rec}"):
                with self.subTest(layout=number, command=command):
                    code, _out, err = self.run_cli(command)
                    self.assertTrue("newer than" not in err, "refused")
                    # build finds a line with no approval in this page (exit 1); it still runs.
                    expected = 1 if command.startswith("build") else 0
                    self.assertTrue(code == expected, "another exit status")

    def test_a_layout_file_that_holds_no_layout_line_is_left_as_before(self):
        with open(os.path.join(self.rec, "layout.txt"), "w", encoding="utf-8") as handle:
            handle.write("not a layout line\n")
        code, _out, err = self.run_cli("claims --control Counted {out}/line.txt")
        self.assertEqual(code, 0, "claims did not exit 0")

    def test_a_layout_file_that_cannot_be_read_is_left_as_before(self):
        self.layout(3)
        path = os.path.join(self.rec, "layout.txt")
        mode = os.stat(path).st_mode
        os.chmod(path, 0)
        try:
            try:
                with open(path, "rb"):
                    pass
            except PermissionError:
                pass
            else:
                self.skipTest("a mode 0 file can still be opened here (running as root)")
            code, _out, err = self.run_cli("claims --control Counted {out}/line.txt")
            self.assertEqual(code, 0, "claims did not exit 0")
        finally:
            os.chmod(path, mode)


# Commands that look for the record folder themselves, run with no config, so that they reach
# my-record in the downloaded folder or in the current folder.
FALLBACK = {
    "status_all": "status",
    "status_name": "status {name}",
    "version": "version {name} resume --from {out}/page.md --change edit",
    "finish": "finish {name}",
    "take_back": "take-back {name} {out}/page.md",
    "upgrade": "upgrade",
    "find_lines": "find-lines --word shelves",
    "drafts_sends": "drafts sends",
    "drafts_sends_name": "drafts sends {name}",
    "note": "note {name} --kind decision --what text",
    "trail_show": "trail show {name}",
    "trail_confirm": "trail confirm {name} t1 --text words",
    "report": "report {name} --html",
    "start": "start --resume {out}/cv.txt --posting {out}/posting.txt",
}


class NewerFallback(unittest.TestCase):
    """With no config the record folder is my-record in the downloaded folder, else my-record in
    the current folder."""

    setUp = NewerLayout.setUp
    write = NewerLayout.write
    run_cli = NewerLayout.run_cli
    tree = NewerLayout.tree
    refused = NewerLayout.refused
    start_of = NewerLayout.start_of

    def fallback(self, downloaded, current):
        """No config; the program is in ``downloaded`` and runs from ``current``."""
        self.env = {"CTR_CONFIG_DIR": os.path.join(self.dir, "no-config")}
        program = os.path.join(downloaded, "src", "career_track_record", "application.py")
        patch = mock.patch.object(application, "__file__", program)
        patch.start()
        self.addCleanup(patch.stop)
        os.makedirs(current, exist_ok=True)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(current)

    def my_record(self, parent, number):
        """Move the record folder to ``parent``/my-record and give it layout ``number``."""
        os.makedirs(parent, exist_ok=True)
        os.rename(self.rec, os.path.join(parent, "my-record"))
        self.rec = os.path.join(parent, "my-record")
        self.write(os.path.join(self.rec, "layout.txt"), "record folder layout %d\n" % number)

    def in_download_folder(self, number):
        downloaded = os.path.join(self.dir, "downloaded")
        self.my_record(downloaded, number)
        self.write("downloaded/track-record", "")
        self.fallback(downloaded, os.path.join(self.dir, "elsewhere"))

    def in_current_folder(self, number):
        current = os.path.join(self.dir, "current")
        self.my_record(current, number)
        self.fallback(os.path.join(self.dir, "installed"), current)

    def inside_a_newer_folder(self, *below):
        """The current folder is the newer record folder, or one inside it; no my-record."""
        self.write("record-folder/layout.txt", "record folder layout 3\n")
        self.fallback(os.path.join(self.dir, "installed"), os.path.join(self.rec, *below))

    def test_status_from_inside_a_newer_folder(self):
        self.inside_a_newer_folder()
        self.refused("status", "Stopped: " + MESSAGE)

    def test_start_from_inside_a_newer_folder(self):
        self.inside_a_newer_folder()
        self.refused(FALLBACK["start"], "Stopped: " + MESSAGE)

    def test_status_from_a_subfolder_of_a_newer_folder(self):
        self.inside_a_newer_folder("sources")
        self.refused("status", "Stopped: " + MESSAGE)

    def test_status_when_the_configured_folder_is_missing(self):
        # It stops for the saved folder (storage spec, revision 19) before my-record, newer or
        # not, is looked at.
        self.in_download_folder(3)
        self.env = {"CTR_CONFIG_DIR": os.path.join(self.dir, "gone")}
        saved = os.path.join(self.dir, "not-there")
        self.write("gone/config.json", '{"config-version": 1, "record-folder": "%s"}' % saved)
        self.refused("status", "Stopped: your record folder is not there: %s. Nothing was "
                     "written. Connect the drive or restore the folder, then run this again. To "
                     "use another folder, run: track-record setup --folder FOLDER"
                     % barred.printed_path(saved))

    def test_a_layout_1_my_record_is_not_refused(self):
        self.in_current_folder(1)
        code, out, err = self.run_cli("status")
        self.assertTrue((code, err) == (0, "") and self.name in out, "refused")


def _fallback(place, command):
    def test(self):
        getattr(self, place)(3)
        self.refused(command, "%s: %s" % (self.start_of(command), MESSAGE))
    return test


for _place in ("in_download_folder", "in_current_folder"):
    for _name, _command in FALLBACK.items():
        setattr(NewerFallback, "test_%s_%s" % (_place, _name), _fallback(_place, _command))


class NewerOtherWays(unittest.TestCase):
    """A list named by BARRED_STRINGS_PATH, and a layout.txt that is not a layout line."""

    setUp = NewerLayout.setUp
    write = NewerLayout.write
    run_cli = NewerLayout.run_cli
    tree = NewerLayout.tree
    refused = NewerLayout.refused
    layout = NewerLayout.layout

    def listed(self, command):
        self.layout(3)
        self.write("record-folder/barred-list.txt", "synergy\n")
        env = {"CTR_CONFIG_DIR": os.path.join(self.dir, "no-config"),
               "BARRED_STRINGS_PATH": os.path.join(self.rec, "barred-list.txt")}
        self.refused(command, "cannot run: " + MESSAGE, env=env)

    def test_barred_list_from_the_variable(self):
        self.listed("barred --control Avery {out}/page.md")

    def test_ready_list_from_the_variable(self):
        self.listed("ready --control Avery {out}/sheet.md")

    def test_absence_list_from_the_variable(self):
        self.write("out/place.md", "Avery\n")
        self.layout(3)
        self.write("record-folder/barred-list.txt", "synergy\n")
        self.write("out/absence.json",
                   "label: names\nsearch:\n  page.md\n  place.md\nplace: place.md\ncontrol: Avery\n")
        self.refused("absence {out}/absence.json", "cannot run: " + MESSAGE, env={
            "CTR_CONFIG_DIR": os.path.join(self.dir, "no-config"),
            "BARRED_STRINGS_PATH": os.path.join(self.rec, "barred-list.txt")})

    def other_file(self, folder, command, line):
        self.layout(3)
        self.write("record-folder/%s/layout.txt" % folder, "page layout notes\n")
        self.refused(command, line)

    def test_claims_list_beside_another_layout_file(self):
        self.other_file("record", "claims --list {rec}/record/claims.csv --control Counted "
                        "{out}/line.txt", "cannot run: " + MESSAGE)

    def test_build_beside_another_layout_file(self):
        self.other_file("record", "build {out}/page.md --out {rec}/record/page.pdf",
                        "cannot run: " + MESSAGE)

    def test_setup_beside_another_layout_file(self):
        self.other_file("sources", "setup --folder {rec}/sources",
                        "cannot run: setup: " + MESSAGE)


def _configured(command):
    def test(self):
        self.layout(3)
        self.refused(command, "%s: %s" % (self.start_of(command), MESSAGE))
    return test


def _named(command):
    def test(self):
        self.layout(3)
        self.refused(command, "%s: %s" % (self.start_of(command), MESSAGE),
                     env={"CTR_CONFIG_DIR": os.path.join(self.dir, "no-config")})
    return test


for _name, _command in CONFIGURED.items():
    setattr(NewerLayout, "test_configured_" + _name, _configured(_command))
for _name, _command in NAMED.items():
    setattr(NewerLayout, "test_named_" + _name, _named(_command))


# Words that are not paths: application names, subcommand words and option values.
WORDS = (
    "status {name}",
    "version {name} resume --from {out}/page.md --change edit",
    "finish {name}",
    "take-back {name} {out}/page.md",
    "find-lines --word shelves",
    "find-lines --word shelves --not-in {name}",
    "drafts sends",
    "drafts sends {name}",
    "note {name} --kind decision --what text",
    "trail show {name}",
    "trail confirm {name} t1 --text words",
    "report {name} --html",
    "keywords demand",
    "claims --control Counted {out}/line.txt",
)


class NewerCurrentFolder(unittest.TestCase):
    """The current folder is a record folder with a newer layout. That alone refuses nothing:
    only a file or folder a command is given, or finds, inside it."""

    setUp = NewerLayout.setUp
    write = NewerLayout.write
    run_cli = NewerLayout.run_cli
    tree = NewerLayout.tree
    refused = NewerLayout.refused
    nest = NewerLayout.nest
    start_of = NewerLayout.start_of

    def stand_in(self, *parts):
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(os.path.join(self.dir, *parts))

    def runs(self, command):
        _code, out, err = self.run_cli(command)
        with self.subTest(command=command, err=err[:200]):
            self.assertTrue("newer than" not in out + err, "refused")

    def configured_outside_or_nested(self, nested):
        if nested:
            self.nest()
            code, _out, _err = self.run_cli("setup --folder {rec}")
            self.assertEqual(code, 0, "setup did not exit 0")
        else:
            self.write("outer/layout.txt", "record folder layout 3\n")
        self.stand_in("outer")

    def test_words_with_the_record_outside(self):
        self.configured_outside_or_nested(False)
        for command in WORDS:
            self.runs(command)

    def test_words_with_the_record_nested(self):
        self.configured_outside_or_nested(True)
        for command in WORDS + tuple(CONFIGURED.values()) + tuple(NAMED.values()):
            self.runs(command)

    def test_relative_paths_into_the_nested_record(self):
        self.configured_outside_or_nested(True)
        app = "nested/applications/" + self.name
        for command in ("status " + app, "drafts check %s/resume.md" % app,
                        "claims --list nested/record/claims.csv --control Counted "
                        "{out}/line.txt",
                        "find-lines --word shelves --folder nested"):
            self.runs(command)

    def test_relative_paths_into_the_newer_folder(self):
        self.configured_outside_or_nested(True)
        self.write("outer/saved.txt", POSTING)
        for command in ("barred --list saved.txt {out}/page.md",
                        "barred saved.txt"):
            with self.subTest(command=command):
                self.refused(command, "cannot run: " + MESSAGE)


# One path at a time lies in the newer folder {new}; every other path is outside it, so each
# case fails unless the command checks that very value. The files need not exist.
EACH_PATH = (
    "barred --list {new}/f {out}/page.md",
    "barred {out}/page.md {new}/f",
    "parse --name Avery {new}/f",
    "authorship --list-identities {new}",
    "page-budget --control Avery --max-pages 1 {new}/f",
    "build {new}/f --out {out}/a.pdf",
    "build {out}/page.md --out {new}/f.pdf",
    "build {out}/page.md --out {out}/a.pdf --renderer chrome --stylesheet {new}/f",
    "ready {new}/f",
    "approve --proposals {new}/f",
    "claims --placement {new}/f {out}/page.md",
    "claims --placement {out}/f {new}/f",
    "claims --list {new}/f --control Avery {out}/page.md",
    "claims --control Avery {new}/f",
    "record --ingest {new}/f {out}/f",
    "record --ingest {out}/f {new}/f",
    "record {new}/f",
    "absence {new}/f",
    "tone --rules {new}/f {out}/page.md",
    "tone {new}/f",
    "keywords demand --terms {new}/f --postings {out}",
    "keywords demand --terms {out}/f --postings {new}",
    "keywords demand --terms {out}/f --postings {out} --out {new}/f",
    "keywords coverage --terms {out}/f {new}/f",
    "keywords report --terms {out}/f --postings {out} --copy {new}/f",
    "roles {new}/f --out {out}/a",
    "roles {out}/f --out {new}/a",
    "roles {out}/f --check {new}/f",
    "gather inventory {new}/f",
    "gather authors {new}",
    "gather fleet --prefix x {new}/f",
    "gather add {new}/f",
    "drafts check {new}/f",
    "drafts check {out}/f --earlier {new}/f",
    "drafts extract {new}/f v1 --out {out}/a",
    "drafts extract {out}/f v1 --out {new}/a",
    "drafts journey {out}/f --out {new}/a",
    "drafts sends {new}",
    "ab check {new}/f",
    "panel check {new}/f",
    "packet freeze {new}/f",
    "try {new}/f {out}/f --out {out}/a",
    "try {out}/f {new}/f --out {out}/a",
    "try {out}/f {out}/f --out {new}/a",
    "try {out}/f {out}/f --out {out}/a --letter {new}/f",
    "try {out}/f {out}/f --out {out}/a --alternate {new}/f",
    "try {out}/f {out}/f --out {out}/a --strong-anchor {new}/f",
    "try {out}/f {out}/f --out {out}/a --weak-anchor {new}/f",
    "try {out}/f {out}/f --out {out}/a --lenses {new}",
    "note {name} --kind decision --what text --evidence {new}/f",
    "note {new} --kind decision --what text",
    "trail show {new}",
    "report {name} --html --out {new}/a.html",
    "report {new} --html",
    "find-lines --word shelves --folder {new}",
    "find-lines --word shelves --not-in {new}",
    "upgrade --folder {new}",
    "status {new}",
    "version {new} resume --from {out}/page.md --change edit",
    "version {name} resume --from {new}/f --change edit",
    "finish {new}",
    "take-back {new} {out}/page.md",
    "take-back {name} {new}/f",
    "start --resume {new}/f --posting {out}/posting.txt",
    "start --resume {out}/cv.txt --posting {new}/f",
    "start --resume {out}/cv.txt --posting {out}/posting.txt --folder {new}/inner",
    "setup --folder {new}",
) + tuple("change-page --control Avery " + " ".join(
    "%s %s/f" % (option, "{new}" if option == bad else "{out}")
    for option in ("--list", "--postings", "--terms", "--placeholders", "--out")
) + " %s/f" % ("{new}" if bad == "draft" else "{out}")
    for bad in ("--list", "--postings", "--terms", "--placeholders", "--out", "draft")
) + tuple("polish lock %s --claims %s --facts %s --control A --out %s --supersedes %s "
          "--authorized-by why" % tuple("{new}/f" if at == bad else "{out}/f"
                                        for at in range(5)) for bad in range(5)
) + tuple("polish compare %s %s %s --claims %s --facts %s --tells %s --keyword-table %s "
          "--posting %s --decision changed --control A" % tuple(
              "{new}/f" if at == bad else "{out}/f" for at in range(8)) for bad in range(8))


class NewerEachPath(unittest.TestCase):
    setUp = NewerLayout.setUp
    write = NewerLayout.write
    tree = NewerLayout.tree
    refused = NewerLayout.refused
    start_of = NewerLayout.start_of

    def run_cli(self, command, env=None):
        command = command.replace("{new}", os.path.join(self.dir, "newer"))
        return NewerLayout.run_cli(self, command, env)

    def test_each_path_on_its_own(self):
        self.write("newer/layout.txt", "record folder layout 3\n")
        for command in EACH_PATH:
            with self.subTest(command=command):
                if command.startswith("setup"):
                    start = "cannot run: setup"
                else:
                    start = self.start_of(command)
                self.refused(command, "%s: %s" % (start, MESSAGE))

    def test_parse_source_in_a_newer_folder(self):
        self.write("newer/layout.txt", "record folder layout 3\n")
        self.write("newer/source.txt", LINE + "\n")
        self.refused("parse --source {new}/source.txt {out}/line.txt", "cannot run: " + MESSAGE)


class NewerThroughTheFolder(unittest.TestCase):
    """The record folder in use, or an application folder in it, leads into a newer folder."""

    setUp = NewerLayout.setUp
    write = NewerLayout.write
    run_cli = NewerLayout.run_cli
    tree = NewerLayout.tree
    refused = NewerLayout.refused
    start_of = NewerLayout.start_of

    COMMANDS = ("status", "note {name} --kind decision --what text",
                "start --resume {out}/cv.txt --posting {out}/posting.txt",
                "claims --control Counted {out}/line.txt")

    def configure(self, folder):
        self.write("config/config.json", '{"config-version": 1, "record-folder": "%s"}' % folder)

    def all_refused(self):
        for command in self.COMMANDS:
            with self.subTest(command=command):
                self.refused(command, "%s: %s" % (self.start_of(command), MESSAGE))

    def newer(self):
        self.write("newer/layout.txt", "record folder layout 3\n")
        return os.path.join(self.dir, "newer")

    def test_a_configured_folder_inside_a_newer_one(self):
        os.rename(self.rec, os.path.join(self.newer(), "rec"))
        os.remove(os.path.join(self.dir, "newer", "rec", "layout.txt"))
        self.configure(os.path.join(self.dir, "newer", "rec"))
        self.all_refused()

    def test_a_configured_link_into_a_newer_folder(self):
        target = os.path.join(self.newer(), "sub")
        os.mkdir(target)
        link = os.path.join(self.dir, "link")
        os.symlink(target, link)
        self.configure(link)
        self.all_refused()

    def test_an_application_folder_linked_into_a_newer_one(self):
        target = os.path.join(self.newer(), "application")
        os.rename(self.app, target)
        os.symlink(target, self.app)
        for command in ("status {name}", "status {app}",
                        "note {name} --kind decision --what text", "trail show {name}",
                        "drafts sends {name}", "find-lines --word shelves --not-in {name}"):
            with self.subTest(command=command):
                self.refused(command, "%s: %s" % (self.start_of(command), MESSAGE))


# Paths of layout.txt opened while a test records them; None when nothing records. An audit
# hook cannot be taken off again, so there is one, added when first needed.
_LAYOUT_OPENS = None
_HOOKED = []


def _record_layout_opens(event, args):
    if event == "open" and _LAYOUT_OPENS is not None:
        path = args[0]
        if isinstance(path, bytes):
            path = os.fsdecode(path)
        if isinstance(path, str) and path.endswith("layout.txt"):
            _LAYOUT_OPENS.append(path)


class NewerGivenFilesOnly(unittest.TestCase):
    """save-posting, keyword-count, wrapped-compounds and answers check FILE read only the files
    they are given: run from inside a newer record folder, on files in it, none of them looks
    for layout.txt."""

    setUp = NewerLayout.setUp
    write = NewerLayout.write
    run_cli = NewerLayout.run_cli

    def inside(self, name, text):
        self.write("record-folder/inside/" + name, text)

    def does_not_look(self, command, expected):
        global _LAYOUT_OPENS
        if not _HOOKED:
            sys.addaudithook(_record_layout_opens)
            _HOOKED.append(True)
        self.write("record-folder/layout.txt", "record folder layout 3\n")
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(os.path.join(self.rec, "inside"))
        _LAYOUT_OPENS = opened = []
        try:
            with mock.patch.object(storage, "refuse_newer_holding",
                                   wraps=storage.refuse_newer_holding) as refuse, \
                    mock.patch.object(storage, "layout_version",
                                      wraps=storage.layout_version) as version:
                code, _out, err = self.run_cli(command)
        finally:
            _LAYOUT_OPENS = None
        self.assertTrue(not opened and not refuse.call_args_list and not version.call_args_list,
                        "the command looked for a layout file")
        self.assertTrue(code == expected, "the exit is not the expected one")

    def test_save_posting(self):
        self.inside("saved.txt", POSTING)
        self.does_not_look("save-posting {rec}/inside/saved.txt", 0)

    def test_keyword_count(self):
        self.inside("table.txt", test_keyword_count.table(*test_keyword_count.TC))
        self.inside("posting.txt", test_keyword_count.PC)
        self.inside("text.txt", test_keyword_count.T1)
        self.inside("earlier.txt", test_keyword_count.T0)
        self.does_not_look("keyword-count {rec}/inside/table.txt --posting "
                           "{rec}/inside/posting.txt --text {rec}/inside/text.txt --earlier "
                           "{rec}/inside/earlier.txt --control filing --out "
                           "{rec}/inside/result.txt", 0)

    def test_wrapped_compounds(self):
        self.inside("page.md", PAGE)
        self.run_cli("build {rec}/inside/page.md --out {rec}/inside/page.pdf")
        self.assertTrue(os.path.isfile(os.path.join(self.rec, "inside", "page.pdf")), "no PDF")
        self.does_not_look("wrapped-compounds --control Avery {rec}/inside/page.pdf", 0)

    def test_wrapped_compounds_source(self):
        self.inside("page.md", PAGE)
        self.run_cli("build {rec}/inside/page.md --out {rec}/inside/page.pdf")
        self.assertTrue(os.path.isfile(os.path.join(self.rec, "inside", "page.pdf")), "no PDF")
        self.does_not_look("wrapped-compounds --control Avery --source {rec}/inside/page.md "
                           "{rec}/inside/page.pdf", 0)

    def test_answers_check_file(self):
        self.inside("standing-answers.csv",
                    "key,question_pattern,answer_type,answer,scope,status,approved_by,"
                    "approved_on,expires_on,source,note\n"
                    "city,current city,text,Springfield,all,APPROVED,person,2026-12-01,,"
                    "sources/a.md,\n")
        self.does_not_look("answers check {rec}/inside/standing-answers.csv", 0)


class NewerLayoutPolish(test_polish.PolishCase):
    """polish reads the record folder from the account's config; the home folder here is the
    scratch one that test_polish gives it."""

    def newer(self):
        with open(self.path("rec/layout.txt"), "w", encoding="utf-8") as handle:
            handle.write("record folder layout 3\n")

    def refused_by_polish(self, got, not_written):
        code, out, err = got
        with self.subTest(code=code, out=out[:200], err=err[:200]):
            self.assertTrue((code, out, err) == (2, "", "cannot run: " + MESSAGE + "\n"),
                            "not refused as it should be")
        self.assertTrue(not os.path.exists(self.path(not_written)), "something was written")

    def test_lock(self):
        self.newer()
        self.refused_by_polish(self.lock(), "work/LOCK-A")

    def test_compare(self):
        code, _out, _err = self.lock()
        self.assertEqual(code, 0, "lock did not exit 0")
        self.newer()
        self.refused_by_polish(self.compare(), "work/LOCK-A.pass")


if __name__ == "__main__":
    unittest.main()
