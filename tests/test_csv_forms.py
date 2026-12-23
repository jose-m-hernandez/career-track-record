"""The CSV forms of the series file and of the inventory list (series.md, CSV series revision;
docs/guides/gather.md). All data here is invented."""

import csv
import io
import os
import shutil
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from career_track_record import packet, record_check, series  # noqa: E402
from tests import test_ab_rev5_series as ser  # noqa: E402
from tests import test_gather_mine as mine  # noqa: E402
from tests import test_packet as pkt  # noqa: E402

BOM = b"\xef\xbb\xbf"
NAMES = ",".join(series.COLUMNS)
SHA = "a" * 64
LIST_NAMES = "bucket,path,size,modified,sha256,copy-group"


def line(cells):
    out = io.StringIO(newline="")
    csv.writer(out, lineterminator="\r\n").writerow(cells)
    return out.getvalue()[:-2]


def base_row(draft="base", note="the one you start from", date="2026-11-15", parent="",
             file_sha=ser.BASE_SHA):
    return [draft, parent, file_sha, "", "", "", "", date, note]


def as_csv(*lines, ending="\r\n", start=BOM):
    return start + "".join(each + ending for each in (NAMES,) + lines).encode("utf-8")


class SeriesForms(ser.FollowUpBase):
    def test_the_first_line_decides_the_form_and_never_the_name(self):
        tabs = ser.HEADER + "\n" + ser.BASE_ROW + "\n"
        commas = as_csv(line(base_row()), ending="\n", start=b"")
        for number, (name, data) in enumerate((("labs.series.csv", tabs.encode("utf-8")),
                                               ("labs.series.txt", tabs.encode("utf-8")),
                                               ("labs.series.tsv", commas))):
            with self.subTest(name=name, number=number):
                folder = os.path.join(self.root, "case%d" % number)
                os.makedirs(folder)
                path = os.path.join(folder, name)
                with open(path, "wb") as handle:
                    handle.write(data)
                r = ser.Round(self, folder, series="../" + name)
                self.assertTrue(r.freeze().exit_code == 0, "freeze did not accept the series")
                self.assertTrue(r.run().exit_code == 0, "run did not exit 0")
                self.assertTrue("series: no change" in r.score().text, "score changed the series")
                with open(path, "rb") as handle:
                    written = handle.read()
                self.assertTrue(written.startswith(data), "the earlier bytes changed")
                separator = b"," if data == commas else b"\t"
                self.assertTrue(b"skills-top" + separator + b"base" + separator in written,
                                "the row was not written in the file's form")

    def test_a_tab_series_keeps_its_refusals_and_a_csv_takes_a_mark_and_crlf(self):
        tabs = (ser.HEADER + "\n" + ser.BASE_ROW + "\n").encode("utf-8")
        for data, finding in (
                (BOM + tabs, "s:1: the file starts with a byte-order mark"),
                (tabs.replace(b"\n", b"\r\n"),
                 "s:1: a carriage return; line breaks are LF only")):
            with self.assertRaises(series.Fault) as caught:
                series.parse(data, "s")
            self.assertTrue(str(caught.exception) == finding, "a tab series has a new message")
        self.assertTrue(series.parse(as_csv(line(base_row())), "s")[0]["draft"] == "base",
                        "a CSV with a mark and CRLF was not read")

    def test_a_csv_gains_a_row_and_an_item_and_keeps_every_other_line(self):
        other = '"other",,%s,,,,,2026-11-15,"kept, as ""typed"""' % SHA
        start = as_csv(line(base_row(note='first, "by hand"')), other)
        self.write_raw(start)
        first, _result = self.first(series_note="shorter, summary")
        added = self.raw()
        self.assertTrue(added.startswith(start), "a line before the new row changed")
        item = "r1@%s: h1 SUPPORTED" % first.plan_sha()
        cells = ["skills-top", "base", first.sha("skills-top.txt"), first.sha("posting.txt"),
                 "r1", first.plan_sha(), item, "2026-11-16", "shorter, summary"]
        self.assertTrue(added[len(start):] == (line(cells) + "\r\n").encode("utf-8"),
                        "the new row is not one CSV row with CRLF")
        x = self.frozen(self.extension(series_note="shorter, summary"))
        result = self.run_ok(x)
        self.assertTrue("series: added result of r1x to row skills-top" in result.text,
                        "the extension added no item")
        cells[6] = item + "; r1x@%s extends: h1 SUPPORTED" % x.plan_sha()
        self.assertTrue(self.raw() == start + (line(cells) + "\r\n").encode("utf-8"),
                        "more than the one result cell changed")

    def test_a_cell_a_spreadsheet_would_run_is_guarded_and_reads_back(self):
        self.write_raw(as_csv(line(base_row(draft="'-base"))))
        old, rows = series.load(self.series, "s")
        f = series.Facts()
        f.kind, f.shown, f.draft, f.parent = None, "s", "-alt", "-base"
        f.digests = {"-alt": (SHA, "the file's bytes")}
        f.posting_digest, f.plan_digest, f.round = SHA, SHA, "r1"
        f.today, f.note = "2026-11-16", "=1+1"
        item = "r1@%s: h1 SUPPORTED" % SHA
        new = series._build(old, rows, f, item)
        series._validate(old, new, rows, f, item)
        self.assertTrue("\r\n'-alt,'-base," in new, "a draft id is not guarded")
        self.assertTrue(new.endswith(",'=1+1\r\n"), "a note is not guarded")
        read = series.parse(new.encode("utf-8"), "s")[1]
        self.assertTrue((read["draft"], read["parent"], read["note"]) == ("-alt", "-base", "=1+1"),
                        "the guarded cells do not read back")

    def test_a_malformed_csv_row_is_refused(self):
        good = line(base_row())
        cases = [
            (as_csv(good.rsplit(",", 1)[0]), "s:2: fields 8, the header has 9"),
            (as_csv(line(base_row(note="two\r\nlines"))), "s:2: note: holds a line break"),
            (as_csv(line(base_row(note="a\ttab"))), "s:2: note: holds a tab"),
            (as_csv(good + "\r" + good), "s:2: a carriage return without a line feed; "
                                         "lines end LF or CRLF"),
            (as_csv(line(base_row(date="11/15/2026"))),
             "s:2: date: is not a real YYYY-MM-DD date: 11/15/2026"),
            (as_csv(good)[:-2], "s:2: the file does not end with a line break"),
            (as_csv(line(base_row(draft="")), "a,b"), "s:2: draft: letters, digits and - only, "
                                                      "and not empty: "),
        ]
        for data, finding in cases:
            with self.subTest(finding=finding):
                with self.assertRaises(series.Fault) as caught:
                    series.parse(data, "s")
                self.assertTrue(str(caught.exception) == finding, "the wrong fault was named")

    def test_record_reads_a_written_csv_series(self):
        self.write_raw(as_csv(line(base_row())))
        self.admitted()
        with open(os.path.join(self.root, "record.txt"), "w", encoding="utf-8") as handle:
            handle.write("tables:\n  series | labs.series.tsv | csv | draft\nrequired:\n"
                         "  series | file_sha256\n  series | date\ndates:\n  series | date\n"
                         "corrections:\n  series | parent | date\n")
        found = record_check.run(os.path.join(self.root, "record.txt"))
        self.assertTrue(found.exit_code == 0, "record found fault with the written series")


class PacketForms(pkt.PacketCase):
    def test_a_packet_round_goes_into_a_csv_series_once(self):
        path = os.path.join(self.tmp, "garden.series.csv")
        with open(path, "wb") as handle:
            handle.write(as_csv())
        keys = {"series": "../garden.series.csv", "series_note": "first, full packet"}
        plan = self.frozen("round-1", **keys)
        result = packet.run(plan)
        self.assertTrue(result.exit_code == 0, "the packet round did not run")
        self.assertTrue("series: added row garden-coordinator" in result.text, "no row added")
        with open(path, "rb") as handle:
            written = handle.read()
        again = packet.score(plan)
        self.assertTrue("series: no change" in again.text, "the rescore added again")
        with open(path, "rb") as handle:
            self.assertTrue(handle.read() == written, "the rescore changed the file")
        rows = series.parse(written, "s")
        self.assertTrue([(r["draft"], r["packet"], r["note"]) for r in rows]
                        == [("garden-coordinator", True, "first, full packet")],
                        "the packet row did not read back")


class ListForms(mine.MineCase):
    def listed(self, name, folder="notes"):
        declaration = mine.DECLARATION.replace("list.tsv", name).replace("  notes\n",
                                                                       "  %s\n" % folder)
        result = self.both(declaration)
        with open(self.path(name), "rb") as handle:
            return declaration, result, handle.read()

    def candidates(self, result):
        return [each for each in result.text.split("\n") if each.startswith("candidate ")]

    def check_csv(self, data):
        self.assertTrue(data.startswith(BOM + LIST_NAMES.encode("ascii") + b"\r\n"),
                        "the list is not CSV with a mark and CRLF")

    def test_a_csv_list_and_a_tab_list_give_the_same_candidates(self):
        self.note("a.txt")
        self.note("b.txt", mine.CONTROL)
        _d, from_csv, data = self.listed("list.CSV")
        self.check_csv(data)
        _d, from_tabs, tabs = self.listed("list.tsv")
        self.assertTrue(tabs.startswith(b"bucket\tpath\t"), "the .tsv list is not tabs")
        self.assertTrue(self.candidates(from_csv) == ["candidate notes/a.txt: names #1"],
                        "mine lost the candidate from the CSV list")
        self.assertTrue(self.candidates(from_csv) == self.candidates(from_tabs),
                        "the two forms give different candidates")

    def test_a_path_with_a_comma_a_quote_or_a_formula_sign(self):
        self.make('=notes/a, "b".txt', mine.MINE.encode("utf-8"))
        _d, result, data = self.listed("list.csv", folder="=notes")
        self.check_csv(data)
        rows = list(csv.reader(io.StringIO(data[len(BOM):].decode("utf-8"), newline="")))
        self.assertTrue([len(row) for row in rows] == [6, 6], "a path was split")
        self.assertTrue(rows[1][1] == '\'=notes/a, "b".txt', "a formula path is not guarded")
        self.assertTrue(self.candidates(result) == ['candidate =notes/a, "b".txt: names #1'],
                        "mine did not read the path back")

    def test_a_tab_list_named_csv_reads_and_a_cut_csv_list_is_dead(self):
        self.note("a.txt")
        declaration, _result, data = self.listed("list.csv")
        self.check_csv(data)
        for cut in (data[:-1], data[:-2], data[:-30], data.replace(b"copy-group", b"group")):
            self.make("list.csv", cut)
            found = self.mine(declaration)
            self.assertTrue(found.exit_code == 2, "a cut list was passed")
            self.assertTrue("the list is not one gather inventory wrote" in found.text,
                            "a cut list has the wrong reason")
        os.remove(self.path("list.csv"))
        self.make("list.csv", self.listed("other.tsv")[2])
        found = self.mine(declaration)
        self.assertTrue(self.candidates(found) == ["candidate notes/a.txt: names #1"],
                        "a tab list named .csv did not read")


if __name__ == "__main__":
    unittest.main()
