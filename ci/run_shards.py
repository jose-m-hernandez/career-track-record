"""Run the test suite in parallel lanes and print one merged result.

usage, from the repository root (a maintainer or contributor runs it by hand; CI does not):

    python3 ci/run_shards.py [--shards N] [--root DIR] [MODULE ...]
    python3 ci/run_shards.py [--shards N] [--root DIR] --pipeline NAME
    python3 ci/run_shards.py [--shards N] [--root DIR] --changed [--quick]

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

Choosing fewer modules (a quick run is not the gate; the full run is):
  - `--pipeline NAME` runs only the modules that `tests/pipelines.json` assigns to NAME. An
    unknown NAME exits 2 and lists the valid names. It does not catch a break in a module of
    another pipeline.
  - `--changed` asks `git diff --name-only --relative -z origin/main --` from the root for the
    files that differ from origin/main (committed, staged or not). A changed `tests/test_*.py`
    runs that module. A changed `src/career_track_record/<name>.py` runs every module of each
    pipeline holding a test module whose own import statements name it: `import
    career_track_record.<name>`, `from career_track_record.<name> import ...` or `from
    career_track_record import <name>`, at any depth in the file; any such import also names
    `__init__.py`. Other changed files (docs, ci/, tests/support/, tests/pipelines.json, data
    files, a src module no test module imports) are ignored, unless nothing changed maps to a
    module, and then the full suite runs. It does not catch: a module that reaches the changed
    file only through another src module or a helper in tests/support/, or by starting the CLI
    in a child process; an untracked file git does not list; a break the selected pipelines do
    not exercise. It needs git and an origin/main ref; without them it exits 2.
  - `--quick`, only with `--changed`, also skips every module listed in SLOW below, and so
    skips the slowest tests of whatever it selected.
  - each of these prints to stderr, before the progress lines, which modules it chose and why;
    stdout keeps the same shape. They cannot be combined with each other (but for --quick with
    --changed) or with MODULE names.

Reads: the root's `tests/` folder (and `tests/pipelines.json` for --pipeline and --changed),
through `git diff` for --changed the root's git state, and, through the child processes,
whatever the tests read.
Writes: nothing itself; the child processes write what the tests write (they use temporary
folders). Needs only the Python standard library (and git for --changed).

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
`--shards` below 1, a root with no tests folder, an unknown pipeline, a missing or unreadable
tests/pipelines.json, a git diff that cannot run, --quick without --changed, flags that cannot be
combined, nothing left to run) or a refused tree (see above).

Example:

    python3 ci/run_shards.py --shards 4
    python3 ci/run_shards.py --shards 2 test_cli test_tone
    python3 ci/run_shards.py --pipeline scans
    python3 ci/run_shards.py --changed --quick"""

import argparse
import ast
import fnmatch
import glob
import json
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
BASE = "origin/main"
PACKAGE = "career_track_record"
GIT_TIMEOUT = 120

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


class Refused(Exception):
    """Bad usage found while choosing modules: the message is printed and the exit is 2."""


def load_map(root):
    """Return (pipeline names in file order, {module: pipeline}) from tests/pipelines.json."""
    path = os.path.join(root, "tests", "pipelines.json")
    try:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
        pipelines = list(data["pipelines"])
        modules = {name: entry["pipeline"] for name, entry in data["modules"].items()}
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        raise Refused("cannot read tests/pipelines.json under %s (%s)"
                      % (root, type(error).__name__))
    return pipelines, modules


def pipeline_modules(known, owner, wanted):
    """The known modules that the map assigns to a pipeline in wanted, sorted."""
    return sorted(name for name in known if owner.get(name) in wanted)


def imported_sources(source):
    """The names `<name>` of src/career_track_record/<name>.py that a test module's own import
    statements name, at any depth in the file (some import inside a test). Any import of the
    package names `__init__` too. A name may be a function, not a file; the caller keeps only
    names that are files. None when the source does not parse."""
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError):
        return None
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            dotted = [alias.name.split(".") for alias in node.names]
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            parts = node.module.split(".")
            dotted = ([parts] if len(parts) > 1
                      else [parts + [alias.name] for alias in node.names])
        else:
            continue
        for parts in dotted:
            if parts[0] == PACKAGE:
                found.add("__init__")
                if len(parts) > 1:
                    found.add(parts[1])
    return found


def import_graph(root, known, owner):
    """Map each src/career_track_record/<name>.py stem to the pipelines of the test modules that
    import it. A test module that does not parse counts as importing every stem."""
    src = os.path.join(root, "src", PACKAGE)
    stems = set()
    if os.path.isdir(src):
        stems = {name[:-3] for name in os.listdir(src)
                 if name.endswith(".py") and os.path.isfile(os.path.join(src, name))}
    graph = {}
    for name in known:
        pipeline = owner.get(name)
        if pipeline is None:
            continue
        with open(os.path.join(root, "tests", name + ".py"), encoding="utf-8",
                  errors="replace") as handle:
            hit = imported_sources(handle.read())
        for stem in (stems if hit is None else hit & stems):
            graph.setdefault(stem, set()).add(pipeline)
    return graph


def changed_files(root, base=BASE):
    """The paths, relative to root with / separators, that `git diff --name-only` lists against
    base, committed, staged or not. Raises Refused when git cannot answer."""
    try:
        proc = subprocess.run(["git", "diff", "--name-only", "--relative", "-z", base, "--"],
                              cwd=root, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, timeout=GIT_TIMEOUT)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise Refused("--changed: git diff could not run (%s)" % type(error).__name__)
    if proc.returncode != 0:
        lines = proc.stderr.decode("utf-8", "replace").strip().splitlines()
        raise Refused("--changed: git diff against %s failed (exit %d)%s"
                      % (base, proc.returncode, ": " + lines[-1] if lines else ""))
    return [p for p in proc.stdout.decode("utf-8", "replace").split("\0") if p]


def select_changed(files, known, owner, graph):
    """Return (module names, why): the changed test modules and every module of each pipeline
    whose test modules import a changed src file. Empty names means nothing mapped."""
    tests, pipelines = set(), set()
    for path in files:
        parts = path.split("/")
        if (len(parts) == 2 and parts[0] == "tests" and fnmatch.fnmatch(parts[1], "test_*.py")
                and parts[1][:-3] in known):
            tests.add(parts[1][:-3])
        elif (len(parts) == 3 and parts[:2] == ["src", PACKAGE] and parts[2].endswith(".py")):
            pipelines |= graph.get(parts[2][:-3], set())
    names = sorted(tests | set(pipeline_modules(known, owner, pipelines)))
    why = "pipelines %s; changed test modules %s" % (
        ", ".join(sorted(pipelines)) or "none", ", ".join(sorted(tests)) or "none")
    return names, why


def choose(args, root, known):
    """The module names a --pipeline or --changed run selects, after --quick; prints why to
    stderr. Raises Refused on bad usage."""
    pipelines, owner = load_map(root)
    if args.pipeline is not None:
        if args.pipeline not in pipelines:
            raise Refused("no such pipeline: %s\nvalid pipelines: %s"
                          % (args.pipeline, ", ".join(sorted(pipelines))))
        names = pipeline_modules(known, owner, {args.pipeline})
        note = "--pipeline %s: %d modules" % (args.pipeline, len(names))
    else:
        files = changed_files(root)
        names, why = select_changed(files, known, owner, import_graph(root, known, owner))
        if names:
            note = ("--changed: %d files differ from %s; %s; %d modules"
                    % (len(files), BASE, why, len(names)))
        else:
            names = list(known)
            note = ("--changed: %d files differ from %s and none maps to a test module; "
                    "running the full suite, %d modules" % (len(files), BASE, len(names)))
    sys.stderr.write("run_shards.py: %s\n" % note)
    if args.quick:
        skipped = [name for name in names if name in SLOW]
        names = [name for name in names if name not in SLOW]
        sys.stderr.write("run_shards.py: --quick: skipping %d slow modules%s\n"
                         % (len(skipped), (": " + ", ".join(skipped)) if skipped else ""))
    if not names:
        raise Refused("nothing left to run")
    return names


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
    parser.add_argument("--pipeline", metavar="NAME",
                        help="run only the modules tests/pipelines.json assigns to NAME")
    parser.add_argument("--changed", action="store_true",
                        help="run only the modules a change against origin/main reaches (see "
                             "the module docstring for what this misses); the full suite when "
                             "nothing changed maps to a module")
    parser.add_argument("--quick", action="store_true",
                        help="with --changed, also skip the modules listed as slow")
    parser.add_argument("modules", nargs="*", metavar="MODULE",
                        help="test modules to run (default: all), as test_x, test_x.py or "
                             "tests.test_x")
    return parser.parse_args(argv)


def main(argv):
    args = parse_args(argv)
    if args.shards < 1:
        sys.stderr.write("run_shards.py: --shards must be 1 or more\n")
        return 2
    if args.quick and not args.changed:
        sys.stderr.write("run_shards.py: --quick works only with --changed\n")
        return 2
    if args.pipeline is not None and args.changed:
        sys.stderr.write("run_shards.py: --pipeline and --changed cannot be combined\n")
        return 2
    if (args.pipeline is not None or args.changed) and args.modules:
        sys.stderr.write("run_shards.py: MODULE names cannot be combined with --pipeline or "
                         "--changed\n")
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
    elif args.pipeline is not None or args.changed:
        try:
            names = choose(args, root, known)
        except Refused as refused:
            sys.stderr.write("run_shards.py: %s\n" % refused)
            return 2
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
