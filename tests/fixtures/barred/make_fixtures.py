"""Write the barred-check fixtures (invented data) into OUTDIR.

Usage: python3 make_fixtures.py OUTDIR

The output is deterministic: the same bytes every run. The contents follow
docs/specs/barred.md section 10.
"""

import os
import sys

sys.dont_write_bytecode = True

PAD_LINE = "Example Corp shipped a reporting tool for teams."

L1 = (
    "# an invented list\n"
    "\n"
    "turnkey synergy\tnote: entry one\n"
    "rockstar ninja\tnote: entry two\n"
    "—\tnote: the em dash\n"
    "moonshot\n"
    "fix it\n"
)
L2 = (
    "# a second invented list, in the CI format\n"
    "barred-strings-canary-example0001\n"
    "grossweg\n"
    "   padded phrase   \tnote: trimmed\n"
    "fix\tWORD\n"
    "café\n"
)
L3 = (
    "# a third invented list\n"
    "zebra-word\n"
)
L4 = (
    "# a fourth invented list\n"
    "zebra\tword\n"
    "word\tword\n"
)
SHORT_LINE = "Example Corp wrote it."


def padded(block, eol="\n"):
    """Twelve padding lines, the test block (a list of lines), twelve padding lines."""
    lines = [PAD_LINE] * 12 + list(block) + [PAD_LINE] * 12
    return "".join(line + eol for line in lines)


CLEAN = padded(["We wrote tests for the importer."])
SUBSTR = padded(["the moonshots were many"])
SHORT = "turnkey synergy here but no anchor word\n"
PLAIN = padded(["We delivered a turnkey synergy for the team."])
HYPH = padded(["a turnkey syn-", "ergy plan"])

TEXT_FILES = {
    "plain.txt": PLAIN,
    "case.txt": padded(["TURNKEY SYNERGY was the pitch."]),
    "wrap.txt": padded(["turnkey", "synergy across lines"]),
    "hyph.txt": HYPH,
    "hyphcrlf.txt": padded(["a turnkey syn-", "ergy plan"], eol="\r\n"),
    "hyphcr.txt": (
        "".join(PAD_LINE + "\n" for _ in range(12))
        + "a turnkey syn-\rergy plan\n"
        + "".join(PAD_LINE + "\n" for _ in range(12))
    ),
    "hyphsp.txt": padded(["a turnkey syn-  ", "ergy plan"]),
    "soft.txt": padded(["turnkey syn\u00adergy"]),
    "shyend.txt": padded(["a turnkey syn\u00ad", "ergy plan"]),
    "shyendsp.txt": padded(["a turnkey syn\u00ad  \t", "ergy plan"]),
    "shyendcrlf.txt": padded(["a turnkey syn\u00ad", "ergy plan"], eol="\r\n"),
    "shyendcr.txt": (
        "".join(PAD_LINE + "\n" for _ in range(12))
        + "a turnkey syn\u00ad\rergy plan\n"
        + "".join(PAD_LINE + "\n" for _ in range(12))
    ),
    "shymid.txt": padded(["a turnkey syn\u00ad x", "ergy plan"]),
    "shynonword.txt": padded(["a turnkey syn.\u00ad", "ergy plan"]),
    "shyalone.txt": padded(["\u00ad", "ergy plan"]),
    "shyspace.txt": padded(["a blorf\u00ad", "quaxel here"]),
    "shyline.txt": padded(["a blorf\u00ad", "quaxel plan", "blorfquaxel again"]),
    "shycomment.ts": padded(["a turnkey syn\u00ad // a note", "ergy plan"]),
    "zw.txt": padded(["turnkey\u200b synergy"]),
    "nbsp.txt": padded(["turnkey\u00a0synergy"]),
    "lig.txt": padded(["weﬁx it fast"]),
    "emdash.txt": padded(["fast — and more"]),
    "clean.txt": CLEAN,
    "endash.txt": padded(["from 2017–2026"]),
    "compound.txt": padded(["end-to-end tests and moon-shot ideas"]),
    "note.txt": padded(["note: entry one"]),
    "nbhyph.txt": padded(["a turnkey syn‑", "ergy plan"]),
    "two.txt": padded(["a turnkey synergy and a rockstar ninja and another turnkey synergy"]),
    "substr.txt": SUBSTR,
    "early.txt": padded(["turnkey syn-", "ergy and later turnkey", "synergy"]),
    "src.ts": padded([
        "// turnkey synergy in a comment",
        'export default { value: "clean text", note: "rockstar ninja" + "more" };',
        "/* moonshot in a block */",
    ]),
    "lines.ts": padded(["/* a block", "that spans */", "rockstar ninja here"]),
    "nlnote.ts": padded(["x = { note:", '  "moonshot" +', '  "more" };']),
    "url.ts": padded(['x = "https://moonshot.example";']),
    "footnote.ts": padded(['x = { footnote: "moonshot" };']),
    "spcolon.ts": padded(['x = { note : "moonshot" };']),
    "single.ts": padded(["x = { note: 'moonshot' };"]),
    "unterm.ts": padded(["/* moonshot never closed"]),
    "strblock.ts": padded(['x = "a/*b"; moonshot; y = "*/";']),
    "strip.txt": padded(["// turnkey synergy"]),
    "value.ts": padded(['export default { value: "turnkey synergy" };']),
    "short.txt": SHORT,
    "nocontrol.txt": "A turnkey synergy line. " * 40 + "\n",
    "fold.txt": padded(["the Großweg plan"]),
    "trim.txt": padded(["a padded phrase here"]),
    "word.txt": padded(["we fix bugs; prefix and fixes do not count; fix."]),
    "word2.txt": padded(["fix_it and fix2"]),
    "decomp.txt": padded(["café menu"]),
    "lrm.txt": padded(["gross\u200eweg"]),
    "canary.txt": padded(["barred-strings-canary-example0001"]),
    "moonshot-notes.txt": CLEAN,
    "moonshot-plain.txt": SUBSTR,
    "moonshot-short.txt": SHORT,
    "prefix-notes.txt": CLEAN,
    "hyphkeep.txt": padded(["a zebra-", "word here"]),
    "hyphff1.txt": padded(["a zebra-", "\fword here"]),
    "hyphff2.txt": padded(["a zebra-\f", "word here"]),
    "hyphkeepcrlf.txt": padded(["a zebra-", "word here"], eol="\r\n"),
    "nokeep.txt": padded(["a zebra -", "word here"]),
}


def one_page_pdf(lines):
    """A one-page PDF, built by hand, whose text is the given lines (ASCII only)."""
    stream = "BT\n/F1 11 Tf\n13 TL\n40 770 Td\n"
    stream += "".join("(%s) '\n" % line for line in lines)
    stream += "ET\n"
    stream = stream.encode("latin-1")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 842] "
        b"/Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>",
        b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"endstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = b"%PDF-1.4\n"
    offsets = []
    for number, body in enumerate(objects, 1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % number + body + b"\nendobj\n"
    start = len(out)
    out += b"xref\n0 %d\n" % (len(objects) + 1)
    out += b"0000000000 65535 f \n"
    for offset in offsets:
        out += b"%010d 00000 n \n" % offset
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (
        len(objects) + 1, start)
    return out


def sample_pdf():
    """The PDF whose text is the padded test line of plain.txt."""
    return one_page_pdf(
        [PAD_LINE] * 12 + ["We delivered a turnkey synergy for the team."] + [PAD_LINE] * 12)


def hyphmid_pdf():
    """The PDF whose one page wraps `a zebra-` / `word here` inside the page."""
    return one_page_pdf([PAD_LINE] * 12 + ["a zebra-", "word here"] + [PAD_LINE] * 12)


BLOCK_PLACES = ("40 770", "330 770")


def pages_pdf(pages, encoding=None):
    """A PDF, built by hand, with one page per item of ``pages`` (ASCII only).

    Each page is a list of text blocks, each block a list of lines. The first block
    starts at ``40 770``, the second at ``330 770``. Every block is written as
    one_page_pdf writes its one block. ``encoding``, if given, is the font's
    /Encoding value."""
    font = b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica"
    if encoding is not None:
        font += b" /Encoding " + encoding.encode("latin-1")
    font += b" >>"
    count = len(pages)
    kids = " ".join("%d 0 R" % (4 + 2 * i) for i in range(count))
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        ("<< /Type /Pages /Kids [%s] /Count %d >>" % (kids, count)).encode("latin-1"),
        font,
    ]
    for index, blocks in enumerate(pages):
        stream = ""
        for place, lines in zip(BLOCK_PLACES, blocks):
            stream += "BT\n/F1 11 Tf\n13 TL\n%s Td\n" % place
            stream += "".join("(%s) '\n" % line for line in lines)
            stream += "ET\n"
        stream = stream.encode("latin-1")
        objects.append(
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 842] "
            b"/Resources << /Font << /F1 3 0 R >> >> /Contents %d 0 R >>" % (5 + 2 * index))
        objects.append(b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"endstream")
    out = b"%PDF-1.4\n"
    offsets = []
    for number, body in enumerate(objects, 1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % number + body + b"\nendobj\n"
    start = len(out)
    out += b"xref\n0 %d\n" % (len(objects) + 1)
    out += b"0000000000 65535 f \n"
    for offset in offsets:
        out += b"%010d 00000 n \n" % offset
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (
        len(objects) + 1, start)
    return out


def twocol_pdf():
    """One page in two columns; the left one wraps `a zebra-` / `word here`."""
    left = ([SHORT_LINE] * 12 + ["a turnkey", "synergy plan", "a zebra-", "word here"]
            + [SHORT_LINE] * 12)
    right = ["Right column text line %d." % n for n in range(1, 29)]
    return pages_pdf([[left, right]])


SOFT_HYPHEN_ENCODING = (
    "<< /Type /Encoding /BaseEncoding /WinAnsiEncoding /Differences [173 /sfthyphen] >>")


def softhyph_pdf():
    """One page that wraps `a turnkey syn` / `ergy plan` at a soft hyphen (byte 0xAD)."""
    lines = [PAD_LINE] * 12 + ["a turnkey syn\\255", "ergy plan"] + [PAD_LINE] * 12
    return pages_pdf([[lines]], encoding=SOFT_HYPHEN_ENCODING)


def pagewrap_pdf():
    """Two pages: `a zebra-` ends page 1 and `word here` starts page 2."""
    return pages_pdf([[[PAD_LINE] * 12 + ["a zebra-"]],
                      [["word here"] + [PAD_LINE] * 12]])


def page3wrap_pdf():
    """Three pages; the wrap `a zebra-` / `word here` is inside page 3."""
    return pages_pdf([[[PAD_LINE] * 12], [[PAD_LINE] * 12],
                      [["a zebra-", "word here"] + [PAD_LINE] * 12]])


PARSE_GOOD_PAGE1 = [
    "Ada Example",
    "ada@example.com",
    "Experience",
    "Built reporting tools for small teams.",
    "Wrote guides for new staff.",
    "Jan 2020 - Present",
    "Mar 2017 - Dec 2019",
    "Jun 2014 - Feb 2017",
    "Education",
    "Studied data analysis at Example College.",
    "Finished a short course in writing.",
    "Skills",
    "Reporting and charts.",
    "Clear writing and teaching.",
]


def parse_good_pdf():
    """The base fixture of docs/specs/parse.md (spec 1, section 7), also examples/good.pdf:
    page 1 holds the name, an email, three headings and three date ranges; page 2 holds
    the padding line six times. ASCII only."""
    return pages_pdf([[PARSE_GOOD_PAGE1], [[PAD_LINE] * 6]])


def parse_name_page2_pdf():
    """The name and the email are on page 2 only; page 1 holds two headings and one range."""
    page1 = ["Experience", "Built reporting tools for small teams.", "Jan 2020 - Present",
             "Skills", "Reporting and charts."]
    return pages_pdf([[page1], [["Ada Example", "ada@example.com"] + [PAD_LINE] * 3]])


def parse_empty_page2_pdf():
    """The base fixture's page 1, then a page 2 with no text (an image-only page)."""
    return pages_pdf([[PARSE_GOOD_PAGE1], [[""]]])


def parse_empty_pdf():
    """One page with no text."""
    return pages_pdf([[[""]]])


def link_pdf(annots, text="see the page", annots_value=None, catalog=b""):
    """A PDF for spec section 10.13: one page per item of ``annots``, each holding the
    padding, the line ``text``, then the padding. An item is the page's list of annotation
    dictionaries (bytes). ``annots_value``, if given, is page 1's /Annots value in place of
    the array, with ``%s`` standing for the reference to its first annotation. ``catalog``
    is added to the document catalog. Everything is written in ASCII, so an address with
    other characters goes in as PDF escapes."""
    lines = [PAD_LINE] * 12 + [text] + [PAD_LINE] * 12
    stream = "BT\n/F1 11 Tf\n13 TL\n40 770 Td\n"
    stream += "".join("(%s) '\n" % line for line in lines)
    stream = (stream + "ET\n").encode("ascii")
    pages = len(annots)
    content = 3 + pages + 1  # catalog, page tree, the pages and the font come first
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R " + catalog + b">>",
        ("<< /Type /Pages /Kids [%s] /Count %d >>"
         % (" ".join("%d 0 R" % (3 + i) for i in range(pages)), pages)).encode("ascii"),
    ]
    number = content + 1
    found = []
    for index, items in enumerate(annots):
        refs = b" ".join(b"%d 0 R" % (number + i) for i in range(len(items)))
        value = b"[" + refs + b"]"
        if index == 0 and annots_value is not None:
            value = annots_value % refs
        objects.append(
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 842] /Resources << /Font "
            b"<< /F1 %d 0 R >> >> /Contents %d 0 R /Annots " % (3 + pages, content)
            + value + b" >>")
        number += len(items)
        found.extend(items)
    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    objects.append(b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"endstream")
    objects.extend(found)
    out = b"%PDF-1.4\n"
    offsets = []
    for number, body in enumerate(objects, 1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % number + body + b"\nendobj\n"
    start = len(out)
    out += b"xref\n0 %d\n" % (len(objects) + 1)
    out += b"0000000000 65535 f \n"
    for offset in offsets:
        out += b"%010d 00000 n \n" % offset
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (
        len(objects) + 1, start)
    return out


def link(value):
    """A link annotation whose web-address action holds ``value``, a PDF object."""
    return (b"<< /Type /Annot /Subtype /Link /Rect [40 40 200 60] /Border [0 0 0] "
            b"/A << /S /URI /URI " + value + b" >> >>")


def button(value):
    """A form button, not a link, with the same kind of action."""
    return (b"<< /Type /Annot /Subtype /Widget /FT /Btn /Ff 65536 /T (go) "
            b"/Rect [40 40 200 60] /A << /S /URI /URI " + value + b" >> >>")


def literal(address):
    """An address as a PDF literal string. ASCII, without parentheses or backslashes."""
    return b"(" + address.encode("ascii") + b")"


def link_fixtures():
    """The PDFs of spec section 10.13, by file name."""
    about = link(literal("https://example.invalid/about"))
    moonshot = link(literal("https://example.invalid/moonshot"))
    number = link(b"7")
    utf16 = "https://example.invalid/Gro\u00dfweg".encode("utf-16-be")
    one = {
        "link.pdf": [moonshot],
        "linkpct.pdf": [link(literal("https://example.invalid/turnkey%20synergy"))],
        "linkmail.pdf": [link(literal(
            "mailto:someone@example.invalid?subject=rockstar%20ninja"))],
        "linkutf16.pdf": [link(b"<FEFF" + utf16.hex().upper().encode("ascii") + b">")],
        "linklatin1.pdf": [link(b"(https://example.invalid/caf\\351)")],
        "linkpctcafe.pdf": [link(literal("https://example.invalid/caf%C3%A9"))],
        "linkword2.pdf": [link(literal("https://example.invalid/a%20fix"))],
        "linkword.pdf": [link(literal("https://example.invalid/prefix"))],
        "cleanlink.pdf": [about, link(literal("mailto:someone@example.invalid"))],
        "linkbaduri.pdf": [number],
        "linkbadtext.pdf": [about, number],
        "linkdash.pdf": [link(literal("https://example.invalid/turnkey-synergy"))],
        "linkdouble.pdf": [link(literal("https://example.invalid/moon%2573hot"))],
        "linknl.pdf": [link(b"(https://example.invalid/moon\\nshot)")],
        "linkbutton.pdf": [button(literal("https://example.invalid/moonshot"))],
        # Section R11.5: a zero byte, after which an older pdfinfo stops reading.
        "linkzero.pdf": [link(b"(https://example.invalid/\\000moonshot)")],
    }
    files = dict((name, link_pdf([items])) for name, items in one.items())
    files["linkpage.pdf"] = link_pdf([[], [], [moonshot]])
    files["linktwice.pdf"] = link_pdf([[], [about, moonshot]])
    files["linktext.pdf"] = link_pdf([[moonshot]], text="we saw a moonshot")
    files["linkbadlist.pdf"] = link_pdf([[about]], annots_value=b"<< /A %s >>")
    return files


def main(argv):
    if len(argv) != 2:
        sys.stderr.write("usage: make_fixtures.py OUTDIR\n")
        return 2
    outdir = argv[1]
    os.makedirs(outdir, exist_ok=True)
    files = {"list-l1.txt": L1.encode("utf-8"), "list-l2.txt": L2.encode("utf-8"),
             "list-l3.txt": L3.encode("utf-8"), "list-l4.txt": L4.encode("utf-8")}
    for name, text in TEXT_FILES.items():
        files[name] = text.encode("utf-8")
    files["bom.txt"] = b"\xef\xbb\xbf" + PLAIN.encode("utf-8")
    files["sample.pdf"] = sample_pdf()
    files["hyphmid.pdf"] = hyphmid_pdf()
    files["twocol.pdf"] = twocol_pdf()
    files["softhyph.pdf"] = softhyph_pdf()
    files["pagewrap.pdf"] = pagewrap_pdf()
    files["page3wrap.pdf"] = page3wrap_pdf()
    files.update(link_fixtures())
    for name in sorted(files):
        with open(os.path.join(outdir, name), "wb") as handle:
            handle.write(files[name])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
