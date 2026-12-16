"""Run CLI tests with invented data only.

Use run_cli unless a real process is needed for shell exit codes, piped
stdin or import-time behaviour. Use run_cli_subprocess for those cases.
"""

from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import os
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

SRC = Path(__file__).resolve().parents[2] / "src"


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


def run_cli_subprocess(args, cwd=None):
    env = dict(os.environ, PYTHONPATH=str(SRC), PYTHONDONTWRITEBYTECODE="1")
    proc = subprocess.run([sys.executable, "-m", "career_track_record", *args],
                          cwd=cwd, env=env, stdin=subprocess.DEVNULL, capture_output=True)
    return proc.returncode, proc.stdout.decode("utf-8"), proc.stderr.decode("utf-8")
