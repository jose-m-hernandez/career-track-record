"""Read a PDF's text with the pdftotext program.

This is the only module that starts another program, and it starts exactly one:
``pdftotext FILE -`` in its default (non-layout) mode, or ``pdftotext FILE - -layout``
in its layout mode when ``layout=True`` is given, or ``pdftotext FILE - -bbox-layout``
when ``bbox=True`` is given, which writes each word with its position on the page. With
captured bytes, FILE is "-" and pdftotext reads standard input. No shell is used.
"""

import subprocess


class PdfTextError(Exception):
    """pdftotext could not give the text. ``reason`` is "not found" or "failed"."""

    def __init__(self, reason):
        Exception.__init__(self, reason)
        self.reason = reason


def pdf_text(path, timeout=60, *, errors="replace", layout=False, bbox=False, data=None):
    try:
        done = subprocess.run(["pdftotext", path, "-", *(["-layout"] if layout else []),
                               *(["-bbox-layout"] if bbox else [])],
                              stdin=subprocess.DEVNULL if data is None else None, input=data,
                              capture_output=True, timeout=timeout, check=False)
    except FileNotFoundError:
        raise PdfTextError("not found")
    except (subprocess.TimeoutExpired, OSError):
        raise PdfTextError("failed")
    if done.returncode != 0:
        raise PdfTextError("failed")
    return done.stdout.decode("utf-8", errors=errors)
