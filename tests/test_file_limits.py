"""Word and PDF files that are built to be hard to read, and words too long for a line: each is
refused or handled in plain words and in bounded time and memory. All text here is invented."""

import os
import re
import tempfile
import time
import unittest
import zipfile
import zlib

from career_track_record import build, docx_text, pdf_read, pdf_write

_W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
_BOX = ('<w:r><w:pict><v:shape xmlns:v="urn:schemas-microsoft-com:vml"><v:textbox>'
        '<w:txbxContent><w:p><w:r><w:t>%s</w:t></w:r></w:p></w:txbxContent>'
        '</v:textbox></v:shape></w:pict></w:r>')
_BODY = ('<w:document %s><w:body>'
         '<w:p><w:r><w:t>Counted shelves.</w:t></w:r>' + _BOX % "Boxed body words." + '</w:p>'
         '<w:tbl><w:tr><w:tc><w:p><w:r><w:t>Cell words.</w:t></w:r>'
         + _BOX % "Boxed cell words." + '</w:p></w:tc></w:tr></w:tbl>'
         '</w:body></w:document>') % _W


class Case(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)

    def docx(self, name, body):
        path = os.path.join(self._tmp.name, name)
        with zipfile.ZipFile(path, "w") as archive:
            archive.writestr("word/document.xml", body)
        return path


class WordText(Case):
    def test_a_text_box_inside_a_paragraph_or_a_cell_is_left_out(self):
        got = docx_text.text(self.docx("boxes.docx", _BODY))
        self.assertTrue(got == "Counted shelves.\nCell words.\n",
                        "a text box's words were read as the document's own")

    def test_a_password_protected_word_file_is_a_docx_error(self):
        path = self.docx("protected.docx", _BODY)
        with open(path, "rb") as handle:
            data = bytearray(handle.read())
        # Set the "encrypted" flag in the local header and in the central directory.
        data[6] |= 1
        data[data.find(b"PK\x01\x02") + 8] |= 1
        with open(path, "wb") as handle:
            handle.write(bytes(data))
        with self.assertRaises(docx_text.DocxError):
            docx_text.text(path)
        try:
            docx_text.text(path)
        except docx_text.DocxError as error:
            self.assertTrue("password" in str(error), "the message does not say why")


def _xml(tag, inner):
    return '<w:%s %s>%s</w:%s>' % (tag, _W, inner, tag)


def _words(text):
    return '<w:p><w:r><w:t>%s</w:t></w:r></w:p>' % text


_PLAIN_BODY = _xml("document", "<w:body>" + _words("Counted shelves.") + "</w:body>")
_BOXED_BODY = _xml("document", "<w:p>" + _BOX % "Boxed words." + "</w:p>")


class WordPartsNotRead(Case):
    """unread_parts names, in order, the parts of a Word file outside the body that hold words
    text() does not read. Invented text only."""

    def word(self, parts, body=_PLAIN_BODY):
        path = os.path.join(self._tmp.name, "parts.docx")
        with zipfile.ZipFile(path, "w") as archive:
            archive.writestr("word/document.xml", body)
            for name, data in parts.items():
                archive.writestr(name, data)
        return path

    def test_one_part_with_words_is_named(self):
        path = self.word({"word/header1.xml": _xml("hdr", _words("Acme Ltd, Leeds"))})
        self.assertEqual(docx_text.unread_parts(path), ["header"])

    def test_two_parts_are_named_in_order(self):
        path = self.word({"word/footnotes.xml": _xml("footnotes", _words("A note.")),
                          "word/header1.xml": _xml("hdr", _words("Acme Ltd, Leeds"))})
        self.assertEqual(docx_text.unread_parts(path), ["header", "footnotes"])

    def test_three_parts_including_a_text_box_are_named_in_order(self):
        path = self.word({"word/footer1.xml": _xml("ftr", _words("Quintal footer")),
                          "word/endnotes.xml": _xml("endnotes", _words("An end note."))},
                         body=_BOXED_BODY)
        self.assertEqual(docx_text.unread_parts(path), ["footer", "endnotes", "text boxes"])

    def test_an_empty_footnotes_part_is_not_named(self):
        separator = ('<w:footnote w:type="separator" w:id="-1"><w:p><w:r><w:separator/></w:r>'
                     '</w:p></w:footnote>')
        path = self.word({"word/footnotes.xml": _xml("footnotes", separator)})
        self.assertEqual(docx_text.unread_parts(path), [])

    def test_a_file_with_none_of_these_parts_names_none(self):
        self.assertEqual(docx_text.unread_parts(self.word({})), [])

    def test_a_page_number_alone_is_not_named(self):
        path = self.word({"word/footer1.xml": _xml("ftr", _words("1"))})
        self.assertEqual(docx_text.unread_parts(path), [])

    def test_text_still_leaves_the_parts_out(self):
        path = self.word({"word/header1.xml": _xml("hdr", _words("Acme Ltd, Leeds"))})
        self.assertEqual(docx_text.text(path), "Counted shelves.\n")

    def test_a_phone_number_alone_is_named(self):
        path = self.word({"word/header1.xml": _xml("hdr", _words("555 0102233"))})
        self.assertEqual(docx_text.unread_parts(path), ["header"])

    def test_six_digits_alone_are_not_named(self):
        path = self.word({"word/footer1.xml": _xml("ftr", _words("123456"))})
        self.assertEqual(docx_text.unread_parts(path), [])

    def test_a_damaged_header_is_named_and_the_body_is_still_read(self):
        path = self.word({"word/header1.xml": '<w:hdr %s><w:p><w:r><w:t>Acme' % _W})
        self.assertEqual(docx_text.unread_parts(path), ["header"])
        self.assertEqual(docx_text.text(path), "Counted shelves.\n")

    def test_a_damaged_document_is_still_a_docx_error(self):
        path = self.word({}, body='<w:document %s><w:body><w:p>' % _W)
        with self.assertRaises(docx_text.DocxError):
            docx_text.unread_parts(path)
        with self.assertRaises(docx_text.DocxError):
            docx_text.text(path)

    def test_a_zip_with_no_document_is_a_docx_error(self):
        path = os.path.join(self._tmp.name, "no-body.docx")
        with zipfile.ZipFile(path, "w") as archive:
            archive.writestr("word/header1.xml", _xml("hdr", _words("Acme Ltd, Leeds")))
        with self.assertRaises(docx_text.DocxError):
            docx_text.unread_parts(path)


def _own_pdf():
    lines = build.parse_source("# Avery Example\n\nContact: avery@example.invalid\n\n"
                               "## Work\n- Counted shelves.\n")
    return pdf_write.render([(line.number, line.kind, line.text) for line in lines],
                            title="Resume", author="Avery Example", version_id="x")


def _with_contents(data, stream):
    number = re.search(rb"/Contents (\d+) 0 R", data).group(1)
    pattern = re.compile(rb"(" + number + rb" 0 obj\s.*?stream\r?\n).*?(\r?\nendstream)", re.S)
    return pattern.sub(lambda m: m.group(1) + stream + m.group(2), data, count=1)


class PdfReadLimits(unittest.TestCase):
    def test_a_stream_that_inflates_past_the_cap_is_refused(self):
        bomb = zlib.compress(b" " * (pdf_read._MOST_STREAM_BYTES + 1), 9)
        data = _with_contents(_own_pdf(), bomb)
        self.assertTrue(len(data) < 100000, "the test file is not small")
        with self.assertRaises(pdf_read.ReadError):
            pdf_read.text(data)

    def test_pages_that_share_a_stream_count_against_one_budget(self):
        # Known limit: the cap counts inflated bytes, not pages; a file of many small pages
        # that stays under 64 MB in all is read.
        data = _own_pdf()
        page = re.search(rb"/Kids\s*\[\s*(\d+) 0 R", data).group(1)
        kids = b" ".join([page + b" 0 R"] * 5)
        data = re.sub(rb"/Kids\s*\[[^\]]*\]", lambda m: b"/Kids [" + kids + b"]", data,
                      count=1)
        stream = zlib.compress(b" " * (pdf_read._MOST_STREAM_BYTES - 1), 9)
        data = _with_contents(data, stream)
        with self.assertRaises(pdf_read.ReadError):
            pdf_read.text(data)

    def test_an_ordinary_page_still_reads(self):
        self.assertTrue("Counted shelves." in pdf_read.text(_own_pdf()),
                        "the page's words were not read")


class LongWord(unittest.TestCase):
    def test_a_long_unbroken_word_wraps_in_time(self):
        start = time.monotonic()
        pieces = pdf_write.wrap("x" * 40000, "regular", 10, 450, 450, 1)
        self.assertTrue(time.monotonic() - start < 5, "wrapping a long word stalled")
        self.assertTrue(b"".join(pieces) == b"x" * 40000, "letters were lost or added")
        self.assertTrue(all(pdf_write.text_width(piece, "regular", 10) <= 450
                            for piece in pieces), "a piece is wider than the line")

    def test_breaks_are_the_ones_measuring_every_prefix_gives(self):
        # The widest prefix that fits, and one letter when not even one fits.
        width = pdf_write.text_width(b"W", "bold", 11)
        pieces = pdf_write.wrap("Wide " + "W" * 9, "bold", 11, width * 3.5, width * 2.5, 1)
        self.assertTrue(pieces == [b"Wide", b"WW", b"WW", b"WW", b"WW", b"W"],
                        "the pieces are not the widest that fit")
        pieces = pdf_write.wrap("WW", "bold", 11, width / 2, width / 2, 1)
        self.assertTrue(b"".join(pieces) == b"WW" and all(len(p) <= 1 for p in pieces),
                        "a letter wider than the line was not kept on its own")


if __name__ == "__main__":
    unittest.main()
