"""Run the test suite in parallel lanes and print one merged result.

usage, from the repository root (a maintainer or contributor runs it by hand; CI does not):

    python3 ci/run_shards.py [--shards N] [--root DIR] [MODULE ...]

What it does:
  - finds every `tests/test_*.py` under the root (or only the MODULEs named: `test_cli`,
    `test_cli.py` or `tests.test_cli`), orders them largest first, and starts N worker threads
    that pull the next module from one shared queue, so a lane that finishes early takes more;
  - refuses to run (exit 2) when `unittest discover -s tests` would find a test file this glob
    misses: a `test*.py` outside `test_*.py`, or a `test*.py` inside a package folder under tests/;
  - runs one `python3 -B -m unittest tests.<module>` process per module, from the root, with
    `<root>/src` put first on PYTHONPATH (three modules import the package without adding `src`
    to the path themselves; `unittest discover` hides that because an earlier module adds it);
  - prints one progress line per finished module to stderr, then to stdout: the full output of
    every module that did not pass (its `FAIL:` and `ERROR:` lines and tracebacks stay verbatim),
    a rule, `Ran <sum> tests in <wall>s`, a blank line, and `OK` or
    `FAILED (failures=<a>, errors=<b>)` summed over the modules;
  - a worker that crashes or is killed (no `Ran <n> tests` footer, or no answer within 1800
    seconds) counts as one error and prints `ERROR: <module> ...` with the last lines it wrote;
    the other modules still run.

Reads: the root's `tests/` folder and, through the child processes, whatever the tests read.
Writes: nothing itself; the child processes write what the tests write (they use temporary
folders). Needs only the Python standard library.

Limits:
  - the unit is the module; a module is never split, so one slow module bounds the wall time
    (largest first keeps it from starting last);
  - the order comes from SLOW (measured seconds, 2026-12-15, one machine, load 11 to 18) and,
    for the rest, file size; a stale number only changes the order, never the result;
  - the test count is the sum of what each module prints, so a module that cannot be imported
    counts as the one error unittest reports for it;
  - no module is known to need a run alone: none binds a port or a fixed path, and `os.chdir`
    is per process. If one is found, add it to a tuple run after the lanes.

Exit status: 0 every module passed; 1 any failure or error; 2 bad usage (an unknown module name,
`--shards` below 1, a root with no tests folder) or a refused tree (see above).

Example:

    python3 ci/run_shards.py --shards 4
    python3 ci/run_shards.py --shards 2 test_cli test_tone"""

import argparse
import fnmatch
import glob
import os
import queue
import re
import subprocess
import sys
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TIMEOUT = 1800
TAIL = 20

# Measured wall seconds per module alone, 2026-12-15; only the order matters.
SLOW = {
    "test_barred": 98, "test_claims": 83, "test_output_failures": 80, "test_resolution": 78,
    "test_setup": 72, "test_write_recheck": 62, "test_tone": 57, "test_claims_sources": 52,
    "test_barred_soft_hyphen": 49, "test_absence": 46, "test_barred_pdf_layout": 46,
    "test_claims_require_sources": 46, "test_cli": 43, "test_reader_check": 36,
    "test_approve_acceptance": 32, "test_barred_strings": 29, "test_live_profile_check": 27,
    "test_wrapped_compounds": 27, "test_claims_approval_record": 25, "test_example_reader": 20,
    "test_panel": 20, "test_reader_contract": 19, "test_tone_pdf": 19, "test_quote_check": 17,
    "test_file_limits": 13,
}

RAN = re.compile(r"^Ran (\d+) tests? in ", re.M)
FAILURES = re.compile(r"failures=(\d+)")
ERRORS = re.compile(r"errors=(\d+)")
UNEXPECTED = re.compile(r"unexpected successes=(\d+)")


def find_modules(root):
    names = [os.path.basename(p)[:-3] for p in glob.glob(os.path.join(root, "tests", "test_*.py"))]
    return sorted(names)


def missed_files(root):
    """Files `unittest discover -s tests` would load that find_modules does not return:
    a top-level test*.py not named test_*.py, and any test*.py inside a package (a subfolder
    of tests/ holding __init__.py). Sorted, relative to root, with / separators."""
    tests = os.path.join(root, "tests")
    missed = []
    for name in os.listdir(tests):
        path = os.path.join(tests, name)
        if os.path.isfile(path):
            if fnmatch.fnmatch(name, "test*.py") and not fnmatch.fnmatch(name, "test_*.py"):
                missed.append(path)
        elif os.path.isfile(os.path.join(path, "__init__.py")):
            _package_files(path, missed)
    return sorted(os.path.relpath(p, root).replace(os.sep, "/") for p in missed)


def _package_files(folder, missed):
    """Append every test*.py in a package and in the packages below it, as discover walks them."""
    for name in os.listdir(folder):
        path = os.path.join(folder, name)
        if os.path.isdir(path):
            if os.path.isfile(os.path.join(path, "__init__.py")):
                _package_files(path, missed)
        elif fnmatch.fnmatch(name, "test*.py"):
            missed.append(path)


def order(root, names):
    """Largest first: measured seconds, then file size."""
    def key(name):
        size = os.path.getsize(os.path.join(root, "tests", name + ".py"))
        return (-SLOW.get(name, 0), -size, name)
    return sorted(names, key=key)


def run_module(root, name):
    """Run one module; return (name, tests, failures, errors, seconds, output, passed)."""
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join(
        [os.path.join(root, "src")] + ([env["PYTHONPATH"]] if env.get("PYTHONPATH") else []))
    start = time.time()
    try:
        proc = subprocess.run([sys.executable, "-B", "-m", "unittest", "tests." + name],
                              cwd=root, env=env, stdin=subprocess.DEVNULL,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              universal_newlines=True, timeout=TIMEOUT)
        text, code = proc.stdout, proc.returncode
    except subprocess.TimeoutExpired:
        text, code = "", "timeout"
    except OSError as error:
        text, code = "", type(error).__name__
    seconds = time.time() - start
    ran = RAN.search(text)
    if not ran:
        tail = "\n".join(text.splitlines()[-TAIL:])
        out = "ERROR: %s did not finish: no unittest footer (exit %s)\n%s\n" % (name, code, tail)
        return name, 0, 0, 1, seconds, out, False
    tests = int(ran.group(1))
    footer = text[ran.end():]
    if code == 0 and re.search(r"^OK\b", footer, re.M):
        return name, tests, 0, 0, seconds, text, True
    failures = sum(int(m.group(1)) for r in (FAILURES, UNEXPECTED) for m in r.finditer(footer))
    errors = sum(int(m.group(1)) for m in ERRORS.finditer(footer))
    if not failures and not errors:
        errors = 1
    return name, tests, failures, errors, seconds, text, False


def run_all(root, names, shards):
    todo = queue.Queue()
    for name in order(root, names):
        todo.put(name)
    results = []
    lock = threading.Lock()

    def lane():
        while True:
            try:
                name = todo.get_nowait()
            except queue.Empty:
                return
            row = run_module(root, name)
            with lock:
                results.append(row)
                sys.stderr.write("%-40s %6.1fs  %s\n"
                                 % (row[0], row[4], "ok" if row[6] else "NOT OK"))
                sys.stderr.flush()

    threads = [threading.Thread(target=lane) for _ in range(min(shards, len(names)))]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    return sorted(results)


def report(results, wall):
    out = []
    for row in results:
        if not row[6]:
            out.append("=" * 70)
            out.append("module %s" % row[0])
            out.append(row[5].rstrip("\n"))
    tests = sum(r[1] for r in results)
    failures = sum(r[2] for r in results)
    errors = sum(r[3] for r in results)
    out.append("-" * 70)
    out.append("Ran %d tests in %.3fs" % (tests, wall))
    out.append("")
    if failures or errors:
        out.append("FAILED (failures=%d, errors=%d)" % (failures, errors))
    else:
        out.append("OK")
    return "\n".join(out) + "\n", bool(failures or errors)


def parse_args(argv):
    parser = argparse.ArgumentParser(
        prog="run_shards.py",
        description="Run the test suite in parallel lanes, one process per test module, and "
                    "print one merged result.",
        epilog="Reads tests/test_*.py under the root. Refuses (exit 2) when unittest discover would "
               "find a test file that glob misses. Writes progress lines to stderr and the "
               "failing modules' output and the merged footer to stdout; writes no file. "
               "Exit status: 0 all passed, 1 a failure or error, 2 bad usage or a refused tree. "
               "Example: python3 ci/run_shards.py --shards 4")
    parser.add_argument("--shards", type=int, default=4, metavar="N",
                        help="number of parallel lanes (default 4)")
    parser.add_argument("--root", default=ROOT, metavar="DIR",
                        help="folder holding tests/ and src/ (default: this repository)")
    parser.add_argument("modules", nargs="*", metavar="MODULE",
                        help="test modules to run (default: all), as test_x, test_x.py or "
                             "tests.test_x")
    return parser.parse_args(argv)


def main(argv):
    args = parse_args(argv)
    if args.shards < 1:
        sys.stderr.write("run_shards.py: --shards must be 1 or more\n")
        return 2
    root = os.path.abspath(args.root)
    if not os.path.isdir(os.path.join(root, "tests")):
        sys.stderr.write("run_shards.py: no tests folder under %s\n" % root)
        return 2
    missed = missed_files(root)
    if missed:
        sys.stderr.write("run_shards.py: tests that unittest discover finds but this runner would "
                         "skip: %s\n" % ", ".join(missed))
        sys.stderr.write("rename each to tests/test_<name>.py, or extend find_modules\n")
        return 2
    known = find_modules(root)
    if args.modules:
        names = []
        for given in args.modules:
            name = given[len("tests."):] if given.startswith("tests.") else given
            name = name[:-3] if name.endswith(".py") else name
            if name not in known:
                sys.stderr.write("run_shards.py: no such test module: %s\n" % given)
                return 2
            if name not in names:
                names.append(name)
    else:
        names = known
    if not names:
        sys.stderr.write("run_shards.py: no test modules under %s\n" % root)
        return 2
    start = time.time()
    results = run_all(root, names, args.shards)
    text, bad = report(results, time.time() - start)
    sys.stdout.write(text)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
