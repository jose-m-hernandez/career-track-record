"""Run CLI tests with invented data only.

Use run_cli unless a real process is needed for shell exit codes, piped
stdin or import-time behaviour. Use run_cli_subprocess for those cases.

run_cli_subprocess builds the child's environment from nothing: PATH (the
parent's search path, so the child finds the same programs), a temporary HOME
made for that one run, PYTHONPATH pointing at src, LANG and LC_ALL set to one
fixed UTF-8 locale, and PYTHONDONTWRITEBYTECODE. No other variable of the
machine that runs the test reaches the child.
"""

from contextlib import contextmanager, redirect_stderr, redirect_stdout
from io import StringIO
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch

SRC = Path(__file__).resolve().parents[2] / "src"

# C.UTF-8 is not on every macOS release; en_US.UTF-8 is.
LOCALE = "en_US.UTF-8" if sys.platform == "darwin" else "C.UTF-8"


def run_cli(args, cwd=None, stdin=None):
    from career_track_record.cli import main

    out, err = StringIO(), StringIO()
    previous = Path.cwd()
    with redirect_stdout(out), redirect_stderr(err), patch.object(sys, "stdin", StringIO(stdin)):
        try:
            if cwd is not None:
                os.chdir(cwd)
            code = main(list(args))
        except SystemExit as exit_error:
            code = exit_error.code
            if code is not None and not isinstance(code, int):
                print(code, file=err)
                code = 1
        finally:
            if cwd is not None:
                os.chdir(previous)
    return (0 if code is None else code), out.getvalue(), err.getvalue()


@contextmanager
def empty_home(environ=None):
    """Make "~" a fresh empty folder for the run, unless `environ` sets HOME itself.

    Clearing os.environ alone is not enough: with HOME gone, os.path.expanduser asks the
    account database and finds this machine's real home, so a run would read whatever
    config lives there. With this around the run, an empty environment means no config,
    as the tests intend. Yields the folder."""
    real_expanduser = os.path.expanduser
    keeps_home = "HOME" in (environ or {})
    with tempfile.TemporaryDirectory() as home:
        def expanduser(path):
            if not keeps_home and isinstance(path, str) and (path == "~" or path.startswith("~/")):
                return home + path[1:]
            return real_expanduser(path)

        with patch("os.path.expanduser", expanduser):
            yield home


@contextmanager
def empty_environment(environ=None):
    """Run with exactly `environ` (default: nothing) and a fresh empty home (see empty_home)."""
    with empty_home(environ) as home, patch.dict(os.environ, environ or {}, clear=True):
        yield home


def child_environment(home):
    """The whole environment of a child: these names and no others."""
    return {
        "PATH": os.environ.get("PATH", os.defpath),
        "HOME": str(home),
        "PYTHONPATH": str(SRC),
        "PYTHONDONTWRITEBYTECODE": "1",
        "LANG": LOCALE,
        "LC_ALL": LOCALE,
    }


def run_cli_subprocess(args, cwd=None):
    with tempfile.TemporaryDirectory() as home:
        proc = subprocess.run([sys.executable, "-m", "career_track_record", *args],
                              cwd=cwd, env=child_environment(home), stdin=subprocess.DEVNULL,
                              capture_output=True)
    return proc.returncode, proc.stdout.decode("utf-8"), proc.stderr.decode("utf-8")
