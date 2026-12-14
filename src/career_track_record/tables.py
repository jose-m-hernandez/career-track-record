"""The record's tables as CSV that a spreadsheet can open, with TSV still read.

A table is a header row of well-named columns and one row per item. CSV is written in UTF-8
with a byte order mark, so that Excel shows accented names correctly, and with CRLF line ends,
as the csv module writes them. A cell that a spreadsheet would run as a formula (one starting
with =, +, -, @, a tab or a carriage return) is written with one apostrophe in front, and one
apostrophe is taken off again when it is read, so every cell comes back exactly as it went in.
A cell that already starts with apostrophes before such a character gets one more, for the
same reason.

Known limit: Excel turns a cell that looks like a date, such as 2026-03-02, into its own date
when it opens the file, and writes it back in its own form if the file is saved from Excel.
The tables are read and written here without Excel, and opening them in Excel was not tried.
"""

import csv
import io
import os
import re

from career_track_record import record_check

BOM = b"\xef\xbb\xbf"
_GUARDED = re.compile(r"'*[=+\-@\t\r]")
_UNGUARD = re.compile(r"'+[=+\-@\t\r]")


class TableError(Exception):
    """A table that cannot be read or written; the message is plain words for the person."""


def guard(cell):
    """The cell as written to CSV: one apostrophe in front of what a spreadsheet would run."""
    return "'" + cell if _GUARDED.match(cell) else cell


def unguard(cell):
    """The cell as read from CSV: the apostrophe ``guard`` added is taken off."""
    return cell[1:] if _UNGUARD.match(cell) else cell


def fmt_of(path):
    """csv or tsv, by the file's extension; anything but .tsv is read as CSV."""
    return "tsv" if str(path).lower().endswith(".tsv") else "csv"


def load(path):
    """The record_check.Table in the file at ``path``, read by its extension, with the CSV
    guard taken off every cell. A file that cannot be used has its reason set."""
    fmt = fmt_of(path)
    table = record_check.load_table(path, fmt)
    if fmt == "csv" and table.reason is None:
        table = record_check.Table(None, [unguard(cell) for cell in table.header],
                                   [(number, [unguard(cell) for cell in fields])
                                    for number, fields in table.rows])
    return table


def read(path):
    """(header, rows) of a table, each row a list of cells; raises TableError in plain words."""
    table = load(path)
    if table.reason is not None:
        raise TableError("%s cannot be read: %s" % (os.path.basename(str(path)), table.reason))
    if table.ragged:
        raise TableError("%s line %d has %d cells where the header has %d"
                         % (os.path.basename(str(path)), table.ragged[0][0],
                            len(table.ragged[0][1]), len(table.header)))
    return table.header, [fields for _number, fields in table.rows]


def text(header, rows):
    """The CSV text of a header and rows, guarded, with CRLF line ends."""
    out = io.StringIO(newline="")
    writer = csv.writer(out, lineterminator="\r\n")
    for row in [header] + list(rows):
        writer.writerow([guard(str(cell)) for cell in row])
    return out.getvalue()


def row_text(row):
    """One guarded CSV row, for appending to a table that already has its header."""
    out = io.StringIO(newline="")
    csv.writer(out, lineterminator="\r\n").writerow([guard(str(cell)) for cell in row])
    return out.getvalue()


def data(header, rows):
    """The bytes of a CSV file: byte order mark, then the text in UTF-8."""
    return BOM + text(header, rows).encode("utf-8")


def tsv_rows(raw):
    """(header, rows) of TSV bytes, split exactly as the record check splits them."""
    table = record_check.parse_table(raw, "tsv")
    if table.reason is not None:
        raise TableError("the TSV file cannot be read: %s" % table.reason)
    return table.header, [fields for _number, fields in table.rows]


def convert(raw):
    """CSV bytes holding exactly the cells of the TSV bytes ``raw``, checked by reading them
    back. Raises TableError when anything would be lost: a cell that holds a line break, or a
    read-back that differs. Empty lines, which never held a row, are not kept."""
    header, rows = tsv_rows(raw)
    out = data(header, rows)
    back = record_check.parse_table(out, "csv")
    got = ([unguard(cell) for cell in back.header],
           [[unguard(cell) for cell in fields] for _number, fields in back.rows])
    if back.reason is not None or got != (header, rows):
        raise TableError("converting would change a cell, so nothing was converted")
    return out
