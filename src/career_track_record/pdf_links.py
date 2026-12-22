"""Read the addresses of a PDF's links with the pdfinfo program.

This is the only module that starts pdfinfo, and it starts it in one call:
``pdfinfo -url FILE``. With captured bytes, FILE is "-" and pdfinfo reads standard input.
No shell is used. The program is found on PATH by its name, as pdftotext is, and nothing in
this project lets an option or an environment variable name another.

A second module rather than a second call in ``pdf_text``, so each program's one call is
pinned on its own in ``tests/test_no_network.py``.

pdfinfo lists the web address of each link on a page. It leaves other places out without a
word (docs/specs/barred.md section 3.5), so an empty list does not mean a file holds no
address.
"""

import re
import subprocess

_HEADER = b"Page  Type          URL"
# Any spaces, the page number, two spaces, a one-word type, spaces, then the address.
_LINE = re.compile(rb" *([0-9]+)  \S+ +(.*)", re.DOTALL)


class PdfLinksError(Exception):
    """pdfinfo could not list the links. ``reason`` is "not found", "failed" or
    "not all read"."""

    def __init__(self, reason):
        Exception.__init__(self, reason)
        self.reason = reason


def link_addresses(path, timeout=60, *, data=None):
    """[(page, address as bytes)] for each link pdfinfo lists in the PDF at ``path``.

    Anything on standard error, or standard output of another shape, is a failure: pdfinfo
    exits 0 after some damage, lists no address and says so only on standard error. Nothing
    it wrote is carried in the error, because that is text from the input."""
    if path != "-" and path.startswith("-"):
        # A relative name that starts with a dash would reach pdfinfo as an option.
        path = "./" + path
    try:
        done = subprocess.run(["pdfinfo", "-url", path],
                              stdin=subprocess.DEVNULL if data is None else None, input=data,
                              capture_output=True, timeout=timeout, check=False)
    except FileNotFoundError:
        raise PdfLinksError("not found")
    except (subprocess.TimeoutExpired, OSError):
        raise PdfLinksError("failed")
    if done.returncode != 0:
        raise PdfLinksError("failed")
    # Only a line feed ends a line, and every line has one: a last piece that is not empty is
    # output cut short.
    lines = done.stdout.split(b"\n")
    if done.stderr or len(lines) < 2 or lines[0] != _HEADER or lines[-1] != b"":
        raise PdfLinksError("not all read")
    found = []
    for line in lines[1:-1]:
        match = _LINE.fullmatch(line)
        if match is None:
            raise PdfLinksError("not all read")
        found.append((int(match.group(1)), match.group(2)))
    return found
