"""`status APPLICATION --versions` (docs/specs/storage.md section 3b). All data is invented.
Assertions follow the hygiene rule (ci/hygiene.py): a boolean and a fixed message."""

import hashlib
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

from career_track_record import record_check, storage, tables  # noqa: E402
from tests.test_storage import StorageCase  # noqa: E402

HEADER = "document\torder\tid\tdate\n"
POSTING = "Company: Quillmark\nRole: Analyst\nSaved: 2026-11-02\n---\nInvented.\n"
COLUMNS = "event,document,version,parent,day,sha256,posting,tool,pdf,pdf-sha256\n"


def text(number):
    return "# Robin Vale\n\n## Work\n\n- Counted invented stock, line %d\n" % number


def digest(body):
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


def version(number, parent="none", day="2026-11-02", head=None, body=None, change=None,
            sha=None):
    body = text(number) if body is None else body
    return "%s\nparent: %s\ndate: %s\nchange: %s\nsha256: %s\ntext:\n%s" % (
        head or "## v%d" % number, parent, day, change or "note %d" % number,
        sha or digest(body), body)


def row(folder, document, number):
    full = digest(text(number))
    return "version,%s,%s/%s/v%d/%s,none,2026-11-02,%s,posting.md,x,,\n" % (
        document, folder, document, number, full[:12], full)


V1 = version(1)
V2 = version(2, "v1", "2026-11-03")
TWO = V1 + "\n" + V2


class ListCase(StorageCase):
    def app(self, name="good", resume=None, letter=None, rows=None, table=None):
        """An application folder; ``rows`` is [(document, number)] for versions.csv."""
        app = os.path.join(self.dir, "rec", "applications", "2026-11-02-" + name)
        os.makedirs(app)
        self.write(os.path.join("rec", "layout.txt"), "record folder layout 1\n")
        files = {"posting.md": POSTING, "requirement-map.md": "Verdict: not decided\n",
                 "resume.md": resume, "letter.md": letter, "versions.csv": table}
        if rows is not None:
            files["versions.csv"] = COLUMNS + "".join(
                row(os.path.basename(app), document, number) for document, number in rows)
        for leaf, body in files.items():
            if body is not None:
                Path(app, leaf).write_bytes(body if isinstance(body, bytes)
                                            else body.encode("utf-8"))
        return app

    def listed(self, app):
        code, out, err = self.run_cli("status", app, "--versions")
        self.assertTrue(code == 0, "the list did not exit 0")
        self.assertTrue(err == "", "a successful list wrote to standard error")
        return out

    def refused(self, app, *words):
        """The one Stopped: line, after checking exit 2 and empty standard output."""
        code, out, err = self.run_cli("status", app, "--versions")
        self.assertTrue(code == 2, "a refusal did not exit 2")
        self.assertTrue(out == "", "a refusal wrote to standard output")
        self.assertTrue(err.startswith("Stopped: ") and err.count("\n") == 1,
                        "a refusal is not one Stopped: line")
        for word in words:
            self.assertTrue(word in err, "the refusal does not say why")
        return err

    def line(self, app, document, order, number, day="2026-11-02"):
        return "%s\t%d\t%s/%s/v%d/%s\t%s\n" % (document, order, os.path.basename(app),
                                                 document, number, digest(text(number))[:12],
                                                 day)


class ListVersions(ListCase):
    def test_lists_resume_then_letter_byte_for_byte(self):
        app = self.app(resume=TWO, letter=version(1, day="2026-11-04"),
                       rows=[("resume", 1), ("resume", 2)])
        want = (HEADER
                + "resume\t1\t2026-11-02-good/resume/v1/c36a7824a8fd\t2026-11-02\n"
                + "resume\t2\t2026-11-02-good/resume/v2/bac3d7aedb42\t2026-11-03\n"
                + "letter\t1\t2026-11-02-good/letter/v1/c36a7824a8fd\t2026-11-04\n")
        self.assertTrue(self.listed(app) == want, "the list differs from the signed example")

    def test_order_counts_places_not_version_numbers(self):
        app = self.app(resume=V1 + "\n" + version(3, "v1", "2026-11-03"))
        want = (HEADER + self.line(app, "resume", 1, 1)
                + self.line(app, "resume", 2, 3, "2026-11-03"))
        self.assertTrue(self.listed(app) == want, "order is not the place in the file")

    def test_id_equals_storage_version_id(self):
        app = self.started()
        out = self.listed(app)
        ident, body, _change, _day = storage.versions(os.path.join(app, "resume.md"))[0]
        want = storage.version_id(app, "resume", ident, body)
        self.assertTrue(out.split("\n")[1].split("\t")[2] == want, "the id differs")

    def test_no_text_and_no_change_note_in_any_output(self):
        body = "# Robin Vale\n\n- zebratext\n"
        good = version(1, body=body, change="zebranote")
        cases = {
            "good": {"resume": good},
            "before": {"resume": "zebratext\n" + good},
            "date": {"resume": version(1, day="zebraday", body=body, change="zebranote")},
            "sha": {"resume": version(1, body=body, change="zebranote", sha="0" * 64)},
            "missing": {"resume": good, "rows": [("resume", 2)]},
            "letter": {"resume": good, "letter": "zebratext\n"},
            "cell": {"resume": good,
                     "table": COLUMNS + "zebracell,resume,zebracell,,,,,,,\n"},
        }
        for name, files in cases.items():
            with self.subTest(case=name):
                code, out, err = self.run_cli("status", self.app(name, **files), "--versions")
                self.assertTrue(code == (0 if name == "good" else 2), "the exit is wrong")
                self.assertFalse("zebra" in out + err, "text, a note or a cell was printed")

    def test_no_versions_is_header_and_exit_0(self):
        self.assertTrue(self.listed(self.app()) == HEADER, "not the header alone")

    def test_missing_application_is_exit_2(self):
        app = os.path.join(self.dir, "rec", "applications", "2026-11-02-nope")
        self.refused(app, "cannot find the application " + app)

    def test_versions_without_application_refused(self):
        code, out, err = self.run_cli("status", "--versions")
        self.assertTrue(code == 2 and out == "", "not refused")
        self.assertTrue(err.startswith("usage: track-record status "), "no usage line")
        self.assertTrue(err.endswith(
            "track-record status: error: --versions needs an application\n"), "other words")

    def test_damaged_header_first_and_later(self):
        first = self.app("first", resume=version(1, head="## V1") + "\n" + version(2))
        self.refused(first, "resume.md line 1: text before the first version header",
                     "drafts check")
        later = self.app("later", resume=V1 + "\n" + version(2, "v1", head="## V2"))
        self.refused(later, "resume.md line 5: sha256 does not match")

    def test_text_changed_or_bad_id_or_parent_refused(self):
        cases = {"text": (V1.replace("stock", "crates"), "sha256 does not match"),
                 "id": (V1 + "\n" + version(1), "repeated id"),
                 "parent": (version(2, "v1"), "first version has a parent")}
        for name, (body, why) in cases.items():
            with self.subTest(case=name):
                self.refused(self.app(name, resume=body), why, "drafts check")

    def test_cut_or_removed_file_with_csv_row_refused(self):
        for name, resume in (("cut", V1), ("removed", None)):
            with self.subTest(case=name):
                app = self.app(name, resume=resume, rows=[("resume", 1), ("resume", 2)])
                lost = 2 if resume else 1
                self.refused(app, "resume.md does not hold v%d (%s), which %s records"
                             % (lost, digest(text(lost))[:12],
                                os.path.join(app, "versions.csv")), "from a copy")

    def test_cut_letter_with_csv_row_refused(self):
        app = self.app(letter=V1, rows=[("letter", 1), ("letter", 2)])
        self.refused(app, "letter.md does not hold v2 (%s)" % digest(text(2))[:12])

    def test_renamed_folder_still_matches_csv(self):
        app = self.app(resume=TWO, rows=[("resume", 1), ("resume", 2)])
        renamed = app + "-renamed"
        os.rename(app, renamed)
        out = self.listed(renamed)
        self.assertTrue(out.count("2026-11-02-good-renamed/resume/") == 2, "a row was lost")

    def test_links_outside_stop_the_list_before_any_version_is_read(self):
        for name in ("versions.csv", "resume.md", "letter.md"):
            with self.subTest(name=name):
                app = self.app(name, resume=V1, letter=V1, rows=[("resume", 1)])
                path = Path(app, name)
                outside = Path(self.dir, name)
                path.rename(outside)
                path.symlink_to(outside)
                with mock.patch.object(tables, "read") as history, \
                        mock.patch.object(record_check, "read_source") as source, \
                        mock.patch.object(storage, "versions") as versions:
                    self.refused(app, name, "leads out of the application folder")
                self.assertFalse(history.called or source.called or versions.called,
                                 "read before checking links")

    def test_damaged_versions_csv_refused(self):
        cases = {"ragged": COLUMNS + "version,resume\n", "column": "event,document\n",
                 "empty": "", "bytes": b"\xff\xfe\n",
                 "cell": COLUMNS + "version,letter,a/resume/v1/0123456789ab,,,,,,,\n",
                 "digits": COLUMNS + "version,resume,a/resume/v1/0123,,,,,,,\n",
                 "folder": None}
        for name, table in cases.items():
            with self.subTest(case=name):
                app = self.app(name, resume=V1, table=table)
                if name == "folder":
                    os.mkdir(os.path.join(app, "versions.csv"))
                err = self.refused(app)
                self.assertTrue(err == "Stopped: %s cannot be read; put the file back from a "
                                "copy\n" % os.path.join(app, "versions.csv"), "other words")

    def test_online_only_unreadable_not_utf8_empty(self):
        for name, why in (("online", "is kept online only; download it"),
                          ("table", "versions.csv is kept online only"),
                          ("folder", "cannot read "), ("link", "cannot read "),
                          ("bytes", "is not UTF-8 text"), ("empty", "holds no version")):
            with self.subTest(case=name):
                app = self.app(name, resume={"bytes": b"\xff\n", "empty": ""}.get(name))
                path = os.path.join(app, "resume.md")
                if name in ("online", "table"):
                    leaf = "resume.md" if name == "online" else "versions.csv"
                    Path(app, ".%s.icloud" % leaf).write_bytes(b"")
                elif name == "folder":
                    os.mkdir(path)
                elif name == "link":
                    os.symlink(os.path.join(app, "gone"), path)
                self.refused(app, why)

    def test_bad_date_refused(self):
        for number, day in enumerate(("soon", "2026-02-30", "20261102")):
            with self.subTest(day=day):
                app = self.app("d%d" % number, resume=version(1, day=day))
                self.refused(app, "resume.md line 3: not a date", "drafts check")

    def test_letter_fault_prints_no_resume_rows(self):
        self.refused(self.app(resume=TWO, letter=version(1, day="soon")), "letter.md")

    def test_unprintable_folder_name_refused(self):
        for number, mark in enumerate(("\t", "\n")):
            with self.subTest(number=number):
                app = self.app("a%sb%d" % (mark, number), resume=V1)
                self.refused(app, "name holds a character that cannot be listed")

    def test_writes_nothing(self):
        app = self.app(resume=TWO, rows=[("resume", 1)])

        def state():
            found = {}
            for here, folders, files in os.walk(self.dir):
                for name in folders + files:
                    path = os.path.join(here, name)
                    found[path] = (Path(path).read_bytes() if name in files else None,
                                   os.stat(path).st_mtime_ns)
            return found

        before = state()
        self.listed(app)
        self.assertTrue(state() == before, "the record folder changed")

    def test_status_without_the_option_is_unchanged(self):
        app = self.app(resume=TWO)
        before = self.run_cli("status", app)
        self.listed(app)
        self.assertTrue(self.run_cli("status", app) == before, "the board changed")
        self.assertTrue(before[0] == 0 and before[1] == BOARD, "the board differs from before")


BOARD = ("Analyst, Quillmark (2026-11-02-good)\n\n"
         "| Step                  | State | Detail                                              |\n"
         "| --------------------- | ----- | --------------------------------------------------- |\n"
         "| posting saved         | done  | 2026-11-02                                          |\n"
         "| employer research     | left  | research.md                                         |\n"
         "| requirement map       | left  | requirement-map.md                                  |\n"
         "| apply-or-drop verdict | left  | not decided                                         |\n"
         "| resume                | left  | v2: line 3: add a Contact: line before the body     |\n"
         "| letter                | left  | no version yet: see docs/guides/start.md, section 2 |\n"
         "| reader test           | left  | none yet                                            |\n"
         "| files to send         | left  | run track-record finish when both are approved      |\n")


if __name__ == "__main__":
    unittest.main()
