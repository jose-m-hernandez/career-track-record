"""Print a local HTML document with an isolated Chrome or Chromium profile."""

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unicodedata


# Seconds one print may take. The old limit, 30, killed a print on a loaded machine that would
# have finished. 300 is ten times that: a page or two prints in seconds when idle, so this leaves
# room for a heavily loaded machine, and a hung browser still ends the build within five minutes.
PRINT_TIMEOUT = 300

# Bytes of the browser's error text read, from its end: its report of the PDF comes at the end
# of a print, and a program it left running can add to the text without limit.
ERROR_TAIL = 1 << 20


class PrintError(Exception):
    """The local browser could not produce a PDF."""

    # The temporary profile folder, when it could not be removed after the failed print.
    leftover = None


def _executable(environ):
    override = environ.get("CTR_CHROME")
    names = ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser",
             "chrome", "chrome.exe")
    search_path = os.pathsep.join(os.get_exec_path(environ))
    if override:
        found = shutil.which(os.path.expanduser(override), path=search_path)
        if found:
            return Path(found).absolute()
        raise PrintError("CTR_CHROME is not an executable Chrome or Chromium path")

    for name in names:
        found = shutil.which(name, path=search_path)
        if found:
            return Path(found).absolute()
    applications = (Path("/Applications"), Path.home() / "Applications")
    for root in applications:
        for name in ("Google Chrome", "Chromium"):
            candidate = root / (name + ".app") / "Contents" / "MacOS" / name
            if shutil.which(str(candidate)):
                return candidate
    for variable in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
        if environ.get(variable):
            root = Path(environ[variable])
            for folder in ("Google/Chrome", "Chromium"):
                candidate = root / folder / "Application" / "chrome.exe"
                if shutil.which(str(candidate)):
                    return candidate.absolute()
    raise PrintError("Chrome or Chromium was not found (set CTR_CHROME to its executable)")


def _wrote_whole_pdf(stderr, pdf_path):
    """Whether Chrome reported its byte count for this run's PDF and the file holds all of it."""
    tail = b" bytes written to file " + os.fsencode(str(pdf_path))
    lines = (line.rstrip(b"\r") for line in stderr.split(b"\n"))
    counts = [line[:-len(tail)] for line in lines if line.endswith(tail)]
    try:
        data = pdf_path.read_bytes()
    except OSError:
        return False
    return (bool(counts) and all(count == b"%d" % len(data) for count in counts)
            and data.startswith(b"%PDF-")
            and data.endswith((b"%%EOF", b"%%EOF\n", b"%%EOF\r\n", b"%%EOF\r")))


def _last_line(stderr):
    """The last non-empty line of Chrome's error text, safe to print and at most 200 characters."""
    for line in reversed(stderr.decode("utf-8", "replace").split("\n")):
        line = line.strip()
        if line:
            # Controls, format characters and the two Unicode line separators.
            return "".join("?" if unicodedata.category(ch) in ("Cc", "Cf", "Zl", "Zp") else ch
                           for ch in line)[:200]
    return ""


def print_pdf(html_path, pdf_path, environ):
    """Print the page to pdf_path. Return the temporary profile folder's path when it could not
    be removed, else None; a PrintError carries the same value as ``leftover``."""
    browser = _executable(environ)
    # A fresh profile each time, removed afterwards; never one beside the person's output.
    profile = tempfile.TemporaryDirectory(prefix="track-record-chrome-")
    leftover = failure = None
    try:
        _print(browser, profile.name, html_path, pdf_path)
    except PrintError as exc:
        failure = exc
        raise
    finally:
        # A program the browser left running can still be writing here, so removal can fail.
        # That does not undo the print: the folder is reported to the caller, not raised.
        try:
            profile.cleanup()
        except OSError:
            leftover = profile.name
            if failure is not None:
                failure.leftover = leftover
    return leftover


def _print(browser, profile, html_path, pdf_path):
    args = [
        str(browser), "--headless", "--no-first-run", "--no-default-browser-check",
        "--disable-background-networking", "--disable-component-update", "--disable-sync",
        "--disable-extensions", "--no-pings",
        # Never touch the system keychain or password store.
        "--use-mock-keychain", "--password-store=basic", "--host-resolver-rules=MAP * ~NOTFOUND",
        "--user-data-dir=" + profile, "--no-pdf-header-footer",
        "--print-to-pdf=" + str(pdf_path), html_path.as_uri(),
    ]
    # A file already at the path must not pass for this run's.
    try:
        pdf_path.unlink()
    except FileNotFoundError:
        pass
    # The browser's error text goes to a file, not a pipe: run() then waits for the browser
    # itself, where a pipe would also make it wait for any program the browser left running.
    # Opened for appending, so that such a program cannot write over the text while it is read.
    with open(os.path.join(profile, "track-record-errors.txt"), "a+b") as errors:
        try:
            result = subprocess.run(args, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                    stderr=errors, timeout=PRINT_TIMEOUT, check=False)
        except subprocess.TimeoutExpired:
            result = None
        except OSError as exc:
            raise PrintError("cannot start Chrome or Chromium (%s)" % exc.strerror) from None
        start = max(0, errors.seek(0, os.SEEK_END) - ERROR_TAIL)
        errors.seek(start)
        stderr = errors.read(ERROR_TAIL)
        if start:
            # The first line is likely cut short.
            stderr = stderr.partition(b"\n")[2]
    if result is None or result.returncode:
        # Chrome can write the whole PDF, then hang while closing: it ends non-zero, or is
        # stopped here at the time limit. Only its own report that it wrote it all keeps it.
        if _wrote_whole_pdf(stderr, pdf_path):
            return
        if result is None:
            raise PrintError("Chrome or Chromium timed out while printing (waited %d seconds)"
                             % PRINT_TIMEOUT)
        message = "Chrome or Chromium exited with status %d" % result.returncode
        line = _last_line(stderr)
        raise PrintError(message + ": " + line if line else message)
    try:
        with pdf_path.open("rb") as handle:
            if handle.read(5) == b"%PDF-":
                return
    except OSError:
        pass
    raise PrintError("Chrome or Chromium did not write a PDF")
