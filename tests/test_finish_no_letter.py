"""`finish --no-letter` (docs/specs/storage.md section 3): the résumé files only, and the run
says so. Without the option a missing, empty or unapproved letter still stops the run. Also: a
refused name, section heading or contact line is reported by the commands that report a refused
line of the body. All data is invented. Assertions follow the hygiene rule (ci/hygiene.py): a
boolean and a fixed message."""

import os
import sys
import unittest
from pathlib import Path
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

from career_track_record import application, build, claims, pdf_read, storage, tables  # noqa: E402
from tests.test_storage import PAGE, POSTING, RESUME, StorageCase  # noqa: E402

BODY = ["I admire Example Foods.", "Counted 900 shelves each week.",
        "I would count every aisle.", "Thank you for reading."]
LETTER = PAGE.split("\n## ")[0].rstrip() + "\n\n" + "\n\n".join(BODY) + "\n"
SAYS = "letter: none, by --no-letter\n"
REFUSED = "Not finished: fix these first"


class FinishNoLetter(StorageCase):
    def application(self):
        """A started application whose résumé is approved; no letter version yet."""
        app = self.started()
        listing = Path(self.dir, "record", "record", "claims.csv")
        rows = [["approved", "Stock Lead, Example Grocers | 2020 – 2024", "sources/cv.txt",
                 "Stock Lead, Example Grocers (2020 - 2024)", "", "", ""],
                ["approved", "Counted 900 shelves each week.", "sources/cv.txt",
                 "Counted 900 shelves each week.", "", "", ""]] + [
            ["approved", line, "", "", "", "", ""] for line in BODY if line != BODY[1]]
        listing.write_bytes(tables.data(list(claims.LIST_COLUMNS), rows))
        self.add(app, "resume", PAGE)
        return app

    def add(self, app, document, text):
        source = self.write(document + "-in.md", text)
        code, _out, _err = self.run_cli("version", app, document, "--from", source,
                                        "--change", "a change")
        self.assertEqual(code, 0, "version did not exit 0")

    def final(self, app):
        folder = os.path.join(app, "final")
        return sorted(os.listdir(folder)) if os.path.isdir(folder) else []

    def kinds(self, app):
        """The (document, extension) of each file in final/."""
        return sorted((name.split("-")[2], os.path.splitext(name)[1]) for name in self.final(app))

    def refused(self, app, words):
        """Whether a plain finish exits 1, names ``words`` and makes no file."""
        code, out, _err = self.run_cli("finish", app)
        return (code == 1 and out.startswith(REFUSED) and words in out and SAYS not in out
                and self.final(app) == [])

    def test_resume_only_finishes(self):
        app = self.application()
        code, out, err = self.run_cli("finish", app, "--no-letter")
        self.assertEqual(code, 0, "finish did not exit 0")
        self.assertTrue(err == "", "finish wrote to standard error")
        self.assertTrue(out.startswith(SAYS), "the run does not say there is no letter")
        self.assertTrue(self.kinds(app) == [("Resume", ".md"), ("Resume", ".pdf")],
                        "the files are not the résumé's two")
        header, rows = tables.read(os.path.join(app, "versions.csv"))
        made = [row[header.index("document")] for row in rows
                if row[header.index("event")] == "finish"]
        self.assertTrue(made == ["resume"], "the finish rows are not the résumé's one")

    def test_letter_present_behaves_as_today(self):
        app = self.application()
        self.add(app, "letter", LETTER)
        code, out, _err = self.run_cli("finish", app)
        self.assertEqual(code, 0, "finish did not exit 0")
        self.assertTrue(SAYS not in out, "the run says there is no letter")
        self.assertTrue(self.kinds(app) == [("Letter", ".md"), ("Letter", ".pdf"),
                                            ("Resume", ".md"), ("Resume", ".pdf")],
                        "the files are not both documents'")

    def test_no_letter_version_still_refuses(self):
        self.assertTrue(self.refused(self.application(), "letter: no version yet"),
                        "finish did not refuse a missing letter")

    def test_empty_letter_file_still_refuses(self):
        app = self.application()
        Path(app, "letter.md").write_bytes(b"")
        self.assertTrue(self.refused(app, "letter: no version yet"),
                        "finish did not refuse an empty letter file")

    def test_unapproved_letter_still_refuses(self):
        app = self.application()
        self.add(app, "letter", LETTER.replace("every aisle", "every shelf twice"))
        self.assertTrue(self.refused(app, "is not approved"),
                        "finish did not refuse an unapproved letter")

    def test_no_letter_does_not_read_the_letter(self):
        app = self.application()
        self.add(app, "letter", LETTER.replace("every aisle", "every shelf twice"))
        with mock.patch.object(storage, "versions", wraps=storage.versions) as reads:
            code, out, _err = self.run_cli("finish", app, "--no-letter")
        self.assertFalse(any(Path(call.args[0]).name == "letter.md" for call in reads.call_args_list),
                         "read the skipped letter")
        self.assertEqual(code, 0, "finish did not exit 0")
        self.assertTrue(out.startswith(SAYS), "the run does not say there is no letter")
        self.assertTrue(self.kinds(app) == [("Resume", ".md"), ("Resume", ".pdf")],
                        "a letter file was made")

    def test_no_letter_still_refuses_an_unapproved_resume(self):
        app = self.application()
        self.add(app, "resume", PAGE.replace("900", "950"))
        code, out, _err = self.run_cli("finish", app, "--no-letter")
        self.assertEqual(code, 1, "finish did not exit 1")
        self.assertTrue(out.startswith(REFUSED) and "letter:" not in out,
                        "the refusal is not about the résumé alone")
        self.assertTrue(self.final(app) == [], "finish made files")

    def test_no_letter_with_a_letter_version_is_refused(self):
        app = self.application()
        self.add(app, "letter", LETTER)
        code, _out, err = self.run_cli("finish", app, "--no-letter", "--letter-version", "v1")
        self.assertEqual(code, 2, "finish did not exit 2")
        self.assertTrue("not allowed with" in err, "the message does not say why")
        self.assertTrue(self.final(app) == [], "finish made files")

    def test_status_does_not_count_the_letter_after_no_letter(self):
        """After finish --no-letter, status does not count the letter as left."""
        app = self.application()
        code, _out, _err = self.run_cli("finish", app, "--no-letter")
        self.assertEqual(code, 0, "finish did not exit 0")
        code, out, _err = self.run_cli("status", app)
        self.assertEqual(code, 0, "status did not exit 0")
        self.assertTrue("no version yet" not in out, "status still lists the letter as left")
        self.assertTrue("run track-record finish when both" not in out,
                        "status still lists the files to send as left")
        self.assertTrue("Resume-" in out and ".pdf" in out,
                        "status does not name the résumé's PDF as the files to send")

    def test_next_finish_remembers_no_letter(self):
        app = self.application()
        self.assertTrue(self.run_cli("finish", app, "--no-letter")[0] == 0, "finish failed")
        source = self.write("again.md", PAGE)
        for args in (("version", app, "resume", "--from", source, "--change", "again"),
                     ("take-back", app, source, "--document", "resume")):
            code, out, _err = self.run_cli(*args)
            self.assertEqual(code, 0, "edit failed")
            self.assertTrue(any(line.startswith("next: track-record finish ")
                                and line.endswith(" --no-letter") for line in out.splitlines()),
                            "next command asks for a letter")

    def test_a_blank_letter_still_has_no_version(self):
        app = self.application()
        self.assertTrue(self.run_cli("finish", app, "--no-letter")[0] == 0, "finish failed")
        for blank in (" \t\n", "\ufeff"):
            with self.subTest(blank=blank):
                Path(app, "letter.md").write_bytes(blank.encode("utf-8"))
                code, out, _err = self.run_cli("status", app)
                self.assertEqual(code, 0, "status failed")
                self.assertTrue("none, by --no-letter" in out and "Resume-" in out,
                                "blank letter counted as a version")
                self.assertTrue(application._next_line(app).endswith(" --no-letter"),
                                "next command asks for a letter")

    def test_a_letter_version_after_no_letter_counts_again(self):
        app = self.application()
        code, _out, _err = self.run_cli("finish", app, "--no-letter")
        self.assertEqual(code, 0, "finish did not exit 0")
        self.add(app, "letter", LETTER)
        code, out, _err = self.run_cli("status", app)
        self.assertEqual(code, 0, "status did not exit 0")
        self.assertTrue("letter lines approved" in out,
                        "status does not list the letter's lines once a letter exists")


class RefusedHeaderLines(StorageCase):
    """A name, section heading or contact line that is, as a whole line, a refused sentence is
    reported by every command that reports a refused line of the body (storage spec, section 2,
    revision 17), though none of the three is read for a yes. build's case is in test_build.py.
    Each command runs first without the refusal, as its control."""

    # The contact line of PAGE and of the v1 that start makes from RESUME: line 2 of both.
    CONTACT = "avery.quintal@example.com · +1 555 0142"
    PASSED = "every line it reads is approved"
    COUNTED = "1 line not approved"

    application = FinishNoLetter.application
    add = FinishNoLetter.add
    final = FinishNoLetter.final

    def refuse(self, sentence):
        listing = Path(self.dir, "record", "record", "claims.csv")
        header, rows = tables.read(str(listing))
        listing.write_bytes(tables.data(header, rows + [["refused", sentence, "", "", "", "",
                                                         ""]]))

    def said(self, *args):
        code, out, _err = self.run_cli(*args)
        return code, out

    def test_finish_reports_a_refused_contact_line(self):
        app = self.application()
        code, out = self.said("finish", app, "--no-letter")
        self.assertEqual(code, 0, "the control did not exit 0")
        self.refuse(self.CONTACT)
        code, out = self.said("finish", app, "--no-letter")
        self.assertEqual(code, 1, "finish did not exit 1")
        self.assertTrue("resume v2 line 2 is not approved (refused, entry #" in out,
                        "finish did not report the contact line")

    def finish_refuses(self, sentence, number):
        app = self.application()
        self.refuse(sentence)
        code, out = self.said("finish", app, "--no-letter")
        self.assertEqual(code, 1, "finish did not exit 1")
        self.assertTrue("resume v2 line %d is not approved (refused, entry #" % number in out,
                        "finish did not report the line")
        self.assertTrue(self.final(app) == [], "finish made files")

    def test_finish_reports_a_refused_name(self):
        self.finish_refuses("Avery Quintal", 1)

    def test_finish_reports_a_refused_heading(self):
        self.finish_refuses("Experience", 4)

    def test_version_and_take_back_report_a_refused_contact_line(self):
        app = self.application()
        source = self.write("again.md", PAGE)
        runs = (("version", app, "resume", "--from", source, "--change", "again"),
                ("take-back", app, source, "--document", "resume"))
        for args in runs:
            code, out = self.said(*args)
            self.assertTrue(code == 0 and self.PASSED in out, "the control did not pass")
        self.refuse(self.CONTACT)
        for args in runs:
            code, out = self.said(*args)
            self.assertEqual(code, 0, "the command did not exit 0")
            self.assertTrue("  line 2 (refused, entry #" in out and self.COUNTED in out,
                            "the contact line was not reported")

    def test_status_and_report_count_a_refused_contact_line(self):
        app = self.application()

        def pages(name):
            code, out = self.said("status", app)
            self.assertEqual(code, 0, "status did not exit 0")
            page = os.path.join(self.dir, name)
            code, _out = self.said("report", app, "--html", "--out", page)
            self.assertEqual(code, 0, "report did not exit 0")
            return out, Path(page).read_text(encoding="utf-8")

        for shown in pages("before.html"):
            self.assertTrue(self.PASSED in shown and self.COUNTED not in shown,
                            "the control did not pass")
        self.refuse(self.CONTACT)
        for shown in pages("after.html"):
            self.assertTrue(self.COUNTED in shown, "the contact line was not counted")

    def test_start_lists_a_refused_contact_line(self):
        self.application()  # the record folder and its approved list
        args = ("start", "--resume", self.write("cv.txt", RESUME), "--posting",
                self.write("posting.txt", POSTING), "--folder", os.path.join(self.dir, "record"))
        listed = "    line 2: " + self.CONTACT
        code, out = self.said(*args)
        self.assertTrue(code == 0 and listed not in out, "the control lists the contact line")
        self.refuse(self.CONTACT)
        code, out = self.said(*args)
        self.assertEqual(code, 0, "start did not exit 0")
        self.assertTrue(listed in out, "start did not list the contact line")


class FilesToSend(StorageCase):
    application = FinishNoLetter.application
    add = FinishNoLetter.add

    def files_row(self, app):
        code, out, _err = self.run_cli("status", app)
        self.assertEqual(code, 0, "status did not exit 0")
        row = next(line for line in out.splitlines() if line.startswith("| files to send"))
        return row.split("|")[2].strip()

    def finish(self, app, *options):
        code, _out, _err = self.run_cli("finish", app, *options)
        self.assertEqual(code, 0, "finish did not exit 0")

    def test_two_resumes_are_not_a_resume_and_a_letter(self):
        app = self.application()
        self.finish(app, "--no-letter")
        self.add(app, "resume", PAGE.replace("- Counted", "Counted"))
        self.finish(app, "--no-letter")
        self.add(app, "letter", LETTER)
        self.assertTrue(self.files_row(app).startswith("left"),
                        "status counts the letter's PDF as made")
        self.finish(app)
        self.assertTrue(self.files_row(app).startswith("done"),
                        "status does not count both PDFs")

    def test_an_obsolete_version_does_not_count(self):
        app = self.application()
        self.add(app, "letter", LETTER)
        self.finish(app)
        self.add(app, "resume", PAGE.replace("- Counted", "Counted"))
        self.assertTrue(self.files_row(app).startswith("left"),
                        "status counts an obsolete version's PDF")


class WhatCountsAsFinished(StorageCase):
    application = FinishNoLetter.application
    add = FinishNoLetter.add
    files_row = FilesToSend.files_row

    def finished(self):
        """(application, the path of the letter's PDF) after a finish of both documents."""
        app = self.application()
        self.add(app, "letter", LETTER)
        code, _out, _err = self.run_cli("finish", app)
        self.assertEqual(code, 0, "finish did not exit 0")
        [letter] = [path for path in Path(app, "final").iterdir()
                    if "-Letter-" in path.name and path.suffix == ".pdf"]
        return app, letter

    def listed(self):
        code, out, _err = self.run_cli("status")
        self.assertEqual(code, 0, "status did not exit 0")
        return "finished files made" in out

    def test_a_pdf_counts_by_what_it_holds(self):
        app, letter = self.finished()
        for path in letter.parent.glob("*.md"):
            path.unlink()
        letter.rename(letter.with_name("renamed.pdf"))
        self.assertTrue(self.files_row(app).startswith("done"), "a current PDF is not counted")
        self.assertTrue(self.listed(), "the list does not count the current PDFs")

    def test_an_uppercase_pdf_extension_counts(self):
        app, letter = self.finished()
        letter.rename(letter.with_name("renamed.PDF"))
        self.assertTrue(self.files_row(app).startswith("done"), "uppercase PDF ignored")

    def test_a_conflict_copy_does_not_stand_in_for_a_damaged_original(self):
        app, letter = self.finished()
        original = letter.read_bytes()
        letter.write_bytes(b"damaged")
        for suffix in (".pdf", ".PDF"):
            with self.subTest(suffix=suffix):
                copy = letter.with_name(letter.stem + " (1)" + suffix)
                copy.write_bytes(original)
                self.assertFalse(self.listed(), "conflict copy counted")
                self.assertTrue(self.files_row(app).startswith("left"), "board counted the copy")
                self.assertTrue("sync conflict:" in self.run_cli("status", app)[1], "no warning")
                copy.unlink()

    def test_a_split_amount_is_not_the_same_word(self):
        app, letter = self.finished()
        identity = pdf_read.info(letter.read_bytes())["CTRVersionId"]
        lines = build.parse_source(LETTER.replace("900 shelves", "90 0 shelves"))
        letter.write_bytes(build.render_pdf(lines, version_id=identity, title="Example"))
        self.assertFalse(self.listed(), "split amount counted")
        self.assertTrue(self.files_row(app).startswith("left"), "board counted a split amount")
        self.assertTrue(self.run_cli("finish", app)[0] == 1, "finish accepted a split amount")

    def test_a_file_that_only_names_the_version_does_not_count(self):
        app, letter = self.finished()
        good = letter.read_bytes()
        ident = pdf_read.info(good)["CTRVersionId"].encode()
        trailer = b" >>\nendobj\ntrailer << /Info 1 0 R >>\n"
        for label, data in (
                ("only the id", b"1 0 obj\n<< /CTRVersionId (" + ident + b")" + trailer),
                ("damaged", good.replace(b"stream", b"strean", 1)),
                ("bad hex", b"1 0 obj\n<< /CTRVersionId <F>" + trailer),
                ("bad UTF-16", b"1 0 obj\n<< /CTRVersionId <FEFF41>" + trailer),
                ("bad escape", b"1 0 obj\n<< /CTRVersionId (\\8)" + trailer)):
            with self.subTest(label=label):
                letter.write_bytes(data)
                self.assertTrue(self.files_row(app).startswith("left"), "it counts")
                self.assertFalse(self.listed(), "the list counts it")

    def test_a_link_that_leaves_the_application_is_not_read(self):
        app, letter = self.finished()
        outside = Path(self.dir, "outside.pdf")
        letter.rename(outside)
        os.symlink(outside, letter)
        self.assertTrue(self.files_row(app).startswith("left"), "a linked file counts")

    def test_list_and_next_commands_do_not_read_outside_versions(self):
        app, _pdf = self.finished()
        source = self.write("again.md", PAGE)
        for document in ("letter", "resume"):
            path = Path(app, document + ".md")
            outside = Path(self.dir, path.name)
            path.rename(outside)
            path.symlink_to(outside)
            with mock.patch.object(storage, "versions", wraps=storage.versions) as reads:
                if document == "letter":
                    for args in (("version", app, "resume", "--from", source, "--change", "again"),
                                 ("take-back", app, source, "--document", "resume")):
                        self.assertTrue(self.run_cli(*args)[0] == 0, "resume edit refused")
                listed = self.listed()
            with self.subTest(document=document):
                self.assertFalse(any(Path(call.args[0]) == path for call in reads.call_args_list),
                                 "read an outside version")
                self.assertFalse(listed, "counted an outside version")
            path.unlink()
            outside.rename(path)

    def test_malformed_metadata_is_a_read_error(self):
        for value in (b"<F>", b"<FEFF41>", b"(\\8)"):
            with self.subTest(value=value):
                with self.assertRaises(pdf_read.ReadError):
                    pdf_read.info(b"1 0 obj\n<< /CTRVersionId " + value
                                  + b" >>\nendobj\ntrailer << /Info 1 0 R >>\n")


class HalfPairs(StorageCase):
    application = FinishNoLetter.application
    add = FinishNoLetter.add
    final = FinishNoLetter.final
    kinds = FinishNoLetter.kinds
    PAIR = [("Resume", ".md"), ("Resume", ".pdf")]

    def finish(self, app):
        code, out, err = self.run_cli("finish", app, "--no-letter")
        return code, out + err

    def test_final_cannot_lead_to_a_sibling_application(self):
        app = self.application()
        sibling = Path(app).with_name("other-application")
        sibling.mkdir()
        final = Path(app, "final")
        if final.is_dir():
            final.rmdir()
        final.symlink_to(sibling, target_is_directory=True)
        code, said = self.finish(app)
        self.assertEqual(code, 2, "finish accepted an outside folder")
        self.assertTrue("final/" in said, "the linked folder was not named")
        self.assertFalse(any(sibling.iterdir()), "finish wrote into a sibling folder")

    # Known limit: another program can change a file after the last check during finish.
    def test_markdown_changed_during_finish_is_kept_and_refused(self):
        app = self.application()
        markdown = None
        render = application._render_checked
        publish = storage.publish_new

        def change(path):
            nonlocal markdown
            markdown = Path(app, "final", Path(path).with_suffix(".md").name)
            markdown.write_bytes(b"Unapproved new line.\n")

        def during_render(path, *args, **kwargs):
            checks = render(path, *args, **kwargs)
            change(path)
            return checks

        def after_publish(source, target):
            publish(source, target)
            change(target)

        with mock.patch.object(application, "_render_checked", side_effect=during_render):
            code, said = self.finish(app)
        self.assertTrue(code != 0 and "approved text" in said, "late Markdown accepted")
        self.assertTrue(markdown.read_bytes() == b"Unapproved new line.\n", "edit lost")
        self.assertFalse(markdown.with_suffix(".pdf").exists(), "PDF published")
        markdown.write_text(PAGE)
        with mock.patch.object(storage, "publish_new", side_effect=after_publish):
            code, said = self.finish(app)
        self.assertTrue(code != 0 and "approved text" in said, "changed Markdown accepted")
        self.assertTrue(markdown.read_bytes() == b"Unapproved new line.\n", "edit lost")
        header, rows = tables.read(os.path.join(app, "versions.csv"))
        self.assertFalse(any(row[header.index("event")] == "finish" for row in rows),
                         "a failed finish was recorded")

    def test_pdf_swapped_at_publication_is_kept_and_refused(self):
        app = self.application()
        publish = storage.publish_new

        def swap(source, target):
            publish(source, target)
            Path(target).unlink()
            Path(target).write_bytes(b"changed")

        with mock.patch.object(storage, "publish_new", side_effect=swap):
            code, said = self.finish(app)
        self.assertTrue(code != 0 and "PDF changed" in said, "a replaced PDF passed")
        pdf, = Path(app, "final").glob("*.pdf")
        self.assertTrue(pdf.read_bytes() == b"changed", "the new file was lost")

    def test_failed_markdown_write_leaves_pdf_for_retry(self):
        app = self.application()
        write = storage.write_new_or_replace

        def fail(path, *args, **kwargs):
            if path.endswith(".md"):
                raise OSError("drive full")
            write(path, *args, **kwargs)

        with mock.patch.object(storage, "write_new_or_replace", side_effect=fail):
            self.assertTrue(self.finish(app)[0] != 0, "finish exited 0")
        self.assertTrue(self.kinds(app) == [("Resume", ".pdf")], "published PDF deleted")
        with mock.patch.object(storage, "publish_new", side_effect=AssertionError):
            self.assertTrue(self.finish(app)[0] == 0, "retry failed")
        self.assertTrue(self.kinds(app) == self.PAIR, "incomplete pair")

    def test_a_changed_pdf_does_not_get_another_finish_row(self):
        app = self.application()
        self.assertTrue(self.finish(app)[0] == 0, "first finish failed")
        history = Path(app, "versions.csv")
        before = history.read_bytes()
        pdf = next(Path(app, "final").glob("*.pdf"))
        pdf.write_bytes(pdf.read_bytes() + b"\n% another program\n")
        _code, said = self.finish(app)
        self.assertTrue(history.read_bytes() == before, "changed PDF rewrote history")
        self.assertTrue("PDF changed" in said and pdf.name in said, "no changed PDF notice")

    def test_retry_finds_a_finish_row_by_column_name(self):
        app = self.application()
        self.assertTrue(self.finish(app)[0] == 0, "first finish failed")
        history = Path(app, "versions.csv")
        header, rows = tables.read(history)
        before = tables.data(header[::-1] + ["note"], [row[::-1] + ["kept"] for row in rows])
        history.write_bytes(before)
        self.assertTrue(self.finish(app)[0] == 0, "retry refused readable history")
        self.assertTrue(history.read_bytes() == before, "retry rewrote readable history")

    def test_retry_repairs_a_missing_finish_row_once(self):
        app = self.application()
        with mock.patch.object(storage, "add_version_row", side_effect=OSError("drive full")):
            self.assertTrue(self.finish(app)[0] == 2, "write failure went unreported")
        for _ in range(2):
            self.assertTrue(self.finish(app)[0] == 0, "retry failed")
        header, rows = tables.read(os.path.join(app, "versions.csv"))
        self.assertTrue(sum(row[header.index("event")] == "finish" for row in rows) == 1,
                        "wrong finish row count")
        self.assertTrue("finished files made" in self.run_cli("status")[1], "still in progress")

    def test_finish_writes_the_missing_half_and_keeps_the_other(self):
        app = self.application()
        self.assertTrue(self.finish(app)[0] == 0, "finish did not exit 0")
        for gone in (".md", ".pdf"):
            with self.subTest(gone=gone):
                for name in self.final(app):
                    path = Path(app, "final", name)
                    if name.endswith(gone):
                        path.unlink()
                    else:
                        kept, before = path, path.read_bytes()
                self.assertTrue(self.finish(app)[0] == 0, "finish did not exit 0")
                self.assertTrue(self.kinds(app) == self.PAIR, "the pair is not whole")
                self.assertTrue(kept.read_bytes() == before, "the half left was rewritten")

    def test_the_finished_pdf_is_not_written_a_second_time(self):
        app = self.application()
        with mock.patch.object(storage, "write_new_or_replace",
                               wraps=storage.write_new_or_replace) as write:
            self.assertTrue(self.finish(app)[0] == 0, "finish did not exit 0")
        written = [call for call in write.call_args_list if call[0][0].endswith(".pdf")]
        self.assertTrue(len(written) == 1, "the PDF was written twice")

    def test_a_refused_delete_still_leaves_a_whole_pair(self):
        app = self.application()
        real_remove = os.remove

        def remove(path, *args, **kwargs):
            if ".writing-" in str(path):
                raise PermissionError("denied")
            real_remove(path, *args, **kwargs)

        with mock.patch("os.remove", side_effect=remove):
            code, said = self.finish(app)
        self.assertEqual(code, 0, "finish did not exit 0")
        self.assertTrue("could not delete" in said, "the file left is not named")
        self.assertTrue([name for name in self.final(app) if not name.startswith(".")]
                        == sorted(self.final(app))[-2:], "the pair is not there")

    def test_a_pdf_another_program_put_there_is_not_deleted(self):
        app = self.application()
        real_link = os.link
        published = []

        def link(source, target):
            if target.endswith(".md") and published:
                os.remove(published[0])
                Path(published[0]).write_bytes(b"theirs\n")
                raise FileExistsError(target)
            if target.endswith(".pdf"):
                published.append(target)
            real_link(source, target)

        with mock.patch("os.link", side_effect=link):
            self.assertTrue(self.finish(app)[0] != 0, "finish exited 0")
        self.assertTrue(Path(published[0]).read_bytes() == b"theirs\n", "their file is gone")

    def test_an_empty_file_is_named_as_empty(self):
        app = self.application()
        self.finish(app)
        for name in self.final(app):
            path = Path(app, "final", name)
            path.write_bytes(b"") if name.endswith(".pdf") else path.unlink()
        code, said = self.finish(app)
        self.assertTrue(code != 0, "finish exited 0")
        self.assertTrue("is empty" in said, "the empty file is not called empty")


class NoHardLinks(StorageCase):
    # Known limit: another writer can take the reserved name between the check and replacement.
    application = FinishNoLetter.application
    add = FinishNoLetter.add

    def test_finish_saves_the_files(self):
        app = self.application()
        with mock.patch("os.link", side_effect=OSError("no hard links")):
            code, _out, _err = self.run_cli("finish", app, "--no-letter")
        self.assertEqual(code, 0, "finish did not exit 0")
        final = os.path.join(app, "final")
        self.assertTrue(sorted(os.path.splitext(name)[1] for name in os.listdir(final))
                        == [".md", ".pdf"], "the files are not the résumé's two")


if __name__ == "__main__":
    unittest.main()
