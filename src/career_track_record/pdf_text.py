"""Read a PDF's text with the pdftotext program.

This is the only module that starts pdftotext, and it starts it in one call:
``pdftotext FILE -`` in its default (non-layout) mode, or ``pdftotext FILE - -layout``
in its layout mode when ``layout=True`` is given, or ``pdftotext FILE - -bbox-layout``
when ``bbox=True`` is given, which writes each word with its position on the page. With
captured bytes, FILE is "-" and pdftotext reads standard input. No shell is used.

When pdftotext is not installed, a PDF that this project wrote itself (see ``pdf_write``)
is read with ``pdf_read`` instead, so the person's own résumé and letter can be checked
without Poppler. Any other PDF still needs pdftotext.
"""

import subprocess

from career_track_record import pdf_read


class PdfTextError(Exception):
    """pdftotext could not give the text. ``reason`` is "not found" or "failed"."""

    def __init__(self, reason):
        Exception.__init__(self, reason)
        self.reason = reason


def pdf_text(path, timeout=60, *, errors="replace", layout=False, bbox=False, data=None,
             whole=False):
    """The text of a PDF. With ``whole=True``, anything pdftotext writes to standard error
    is a failure: it exits 0 after a page it could not read, and says so only there."""
    if path != "-" and path.startswith("-"):
        # A relative name that starts with a dash would reach pdftotext as an option.
        path = "./" + path
    try:
        done = subprocess.run(["pdftotext", path, "-", *(["-layout"] if layout else []),
                               *(["-bbox-layout"] if bbox else [])],
                              stdin=subprocess.DEVNULL if data is None else None, input=data,
                              capture_output=True, timeout=timeout, check=False)
    except FileNotFoundError:
        own = _own_text(path, data, layout, bbox)
        if own is None:
            raise PdfTextError("not found")
        return own
    except (subprocess.TimeoutExpired, OSError):
        raise PdfTextError("failed")
    if done.returncode != 0 or (whole and done.stderr.strip()):
        raise PdfTextError("failed")
    return done.stdout.decode("utf-8", errors=errors)


def _own_text(path, data, layout, bbox):
    """The text of a PDF this project wrote, read without pdftotext, or None."""
    try:
        if data is None:
            with open(path, "rb") as handle:
                data = handle.read(50 << 20)
        if not pdf_read.is_own(data):
            return None
        return pdf_read.bbox(data) if bbox else pdf_read.text(data, layout=layout)
    except (OSError, ValueError, pdf_read.ReadError):
        return None
