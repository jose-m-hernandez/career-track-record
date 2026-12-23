"""Read the addresses of a PDF's links with the pdfinfo program.

This is the only module that starts pdfinfo, and it starts it in one call: ``pdfinfo -v``
for its version, or ``pdfinfo -url FILE`` for the links. With captured bytes, FILE is "-" and
pdfinfo reads standard input. No shell is used. The program is found on PATH by its name, as
pdftotext is, and nothing in this project lets an option or an environment variable name
another.

A second module rather than a second call in ``pdf_text``, so each program's one call is
pinned on its own in ``tests/test_no_network.py``.

pdfinfo lists the web address of each link on a page. It leaves other places out without a
word (docs/specs/barred.md section 3.5), so an empty list does not mean a file holds no
address. An older release also cuts an address at its first zero byte and says nothing, so
its listing is trusted only from ``NEW_ENOUGH`` on.
"""

import re
import subprocess

# The first release whose listing is taken to be whole (spec section 3.5, "Which pdfinfo").
NEW_ENOUGH = (26, 7, 0)
_VERSION = re.compile(rb"pdfinfo version ([0-9]{1,9})\.([0-9]{1,9})\.([0-9]{1,9})")
_HEADER = b"Page  Type          URL"
# Any spaces, the page number, two spaces, a one-word type, spaces, then the address.
_LINE = re.compile(rb" *([0-9]+)  \S+ +(.*)", re.DOTALL)


class PdfLinksError(Exception):
    """pdfinfo could not list the links. ``reason`` is "not found", "failed" or
    "not all read". ``found`` is the lines of the address shape that were written all the
    same, as ``link_addresses`` returns them."""

    def __init__(self, reason, found=()):
        Exception.__init__(self, reason)
        self.reason = reason
        self.found = list(found)


def _run(path, timeout, data):
    """The one call: the version when ``path`` is None, else the links of the PDF there."""
    return subprocess.run(["pdfinfo", "-v"] if path is None else ["pdfinfo", "-url", path],
                          stdin=subprocess.DEVNULL if data is None else None, input=data,
                          capture_output=True, timeout=timeout, check=False)


def new_enough(timeout=60):
    """Whether pdfinfo says it is ``NEW_ENOUGH`` or later. Any doubt is False: it cannot be
    started, runs too long, exits with a status other than 0, or the first line it writes to
    standard error is not exactly its version line."""
    try:
        done = _run(None, timeout, None)
    except (subprocess.TimeoutExpired, OSError):
        return False
    match = _VERSION.fullmatch(done.stderr.split(b"\n", 1)[0])
    return (done.returncode == 0 and match is not None
            and tuple(int(part) for part in match.groups()) >= NEW_ENOUGH)


def _shaped(output):
    """[(page, address as bytes)] for each piece of ``output`` that has the address shape."""
    matches = (_LINE.fullmatch(line) for line in output.split(b"\n"))
    return [(int(match.group(1)), match.group(2)) for match in matches if match]


def link_addresses(path, timeout=60, *, data=None):
    """[(page, address as bytes)] for each link pdfinfo lists in the PDF at ``path``.

    Anything on standard error, or standard output of another shape, is a failure: pdfinfo
    exits 0 after some damage, lists no address and says so only on standard error. Nothing
    it wrote is in the error's message, because that is text from the input; the addresses it
    did list are in the error's ``found``."""
    if path != "-" and path.startswith("-"):
        # A relative name that starts with a dash would reach pdfinfo as an option.
        path = "./" + path
    try:
        done = _run(path, timeout, data)
    except FileNotFoundError:
        raise PdfLinksError("not found")
    except subprocess.TimeoutExpired as exc:
        raise PdfLinksError("failed", _shaped(exc.stdout or b""))
    except OSError:
        raise PdfLinksError("failed")
    found = _shaped(done.stdout)
    if done.returncode != 0:
        raise PdfLinksError("failed", found)
    # Only a line feed ends a line, and every line has one: a last piece that is not empty is
    # output cut short.
    lines = done.stdout.split(b"\n")
    # The header and the last, empty piece have no address shape, so every line between them
    # has it only when the two counts agree.
    if (done.stderr or len(lines) < 2 or lines[0] != _HEADER or lines[-1] != b""
            or len(found) != len(lines) - 2):
        raise PdfLinksError("not all read", found)
    return found
