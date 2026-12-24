"""Structural test: no tool module imports a network or mail capability, loads code
from a string or file, looks up names by string, or starts a program. Five modules are
excused, each the only one that starts its program, in one call with an argument list:
pdf_text.py runs pdftotext, pdf_links.py runs pdfinfo, ab_reader_command.py runs the
reader command a user names, record_folder.py runs git and chrome_print.py runs Chrome or
Chromium.

This is a tripwire on literal forms: it checks names as written. It does not track
aliases, chains of getattr or other lookups, or names built from strings. getattr
itself is allowed, because the tools use it."""

import ast
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "src", "career_track_record")

BARRED_IMPORTS = frozenset([
    "socket", "ssl", "http", "urllib", "ftplib", "smtplib", "poplib", "imaplib",
    "telnetlib", "xmlrpc", "asyncio", "subprocess", "multiprocessing", "webbrowser",
    "requests", "importlib", "builtins", "ctypes",
    "pty", "_posixsubprocess", "concurrent",
    "_socket", "_ssl", "socketserver", "wsgiref", "nntplib",
    "runpy", "code",
    "email",
])
BARRED_NAMES = frozenset(["__import__", "eval", "exec", "compile", "importlib",
                          "__builtins__", "globals", "vars", "locals"])
# Attributes of os that start a program (also barred as names imported from os).
BARRED_PROGRAM_ATTRIBUTES = frozenset([
    "execl", "execle", "execlp", "execlpe", "execv", "execve", "execvp", "execvpe",
    "spawnl", "spawnle", "spawnlp", "spawnlpe", "spawnv", "spawnve", "spawnvp", "spawnvpe",
    "posix_spawn", "posix_spawnp", "fork", "forkpty", "startfile",
])
BARRED_ATTRIBUTES = BARRED_PROGRAM_ATTRIBUTES | frozenset([
    "__import__", "import_module", "__dict__", "modules"])
BARRED_CALLED_ATTRIBUTES = frozenset(["system", "popen"])
# Each outside program has one launcher. Excuse only the exact imports listed here.
ALLOWED_SUBPROCESS_ATTRIBUTES = frozenset(["run", "DEVNULL", "TimeoutExpired"])
ALLOWED_RUN_KEYWORDS = frozenset(["stdin", "capture_output", "timeout", "check"])
PDF_RUN_KEYWORDS = ALLOWED_RUN_KEYWORDS | frozenset(["input"])
# ab_reader_command.py is also given a working folder, so cwd is the one added keyword.
READER_COMMAND_RUN_KEYWORDS = ALLOWED_RUN_KEYWORDS | frozenset(["cwd"])
# chrome_print.py gives the browser no pipe to hold open, so stdout and stderr take the place
# of capture_output. chrome_print_shape_problems pins the value of each.
CHROME_RUN_KEYWORDS = frozenset(["stdin", "stdout", "stderr", "timeout", "check"])
ALLOW_LIST = {"tests/support/cli.py": frozenset(["imports subprocess"]),
              "pdf_text.py": frozenset(["imports subprocess"]),
              "pdf_links.py": frozenset(["imports subprocess"]),
              "ab_reader_command.py": frozenset(["imports subprocess"]),
              "record_folder.py": frozenset(["imports subprocess"]),
              "chrome_print.py": frozenset(["imports subprocess"])}


def python_files(directory=SRC):
    found = []
    for folder, _dirs, names in os.walk(directory):
        for name in names:
            if name.endswith(".py"):
                found.append(os.path.join(folder, name))
    return sorted(found)


def problems(path):
    with open(path, encoding="utf-8") as handle:
        return problems_in_source(handle.read(), filename=path)


def problems_in_source(source, filename="<string>"):
    tree = ast.parse(source, filename=filename)
    found = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.split(".")[0] in BARRED_IMPORTS:
                    found.append("imports %s" % alias.name)
        elif isinstance(node, ast.ImportFrom):
            if node.level == 0 and node.module and node.module.split(".")[0] in BARRED_IMPORTS:
                found.append("imports from %s" % node.module)
            for alias in node.names:
                if alias.name in BARRED_CALLED_ATTRIBUTES or alias.name in BARRED_PROGRAM_ATTRIBUTES:
                    found.append("imports the name %s" % alias.name)
                elif alias.name == "*":
                    found.append("uses a star import")
        elif isinstance(node, ast.Name) and node.id in BARRED_NAMES:
            found.append("uses the name %s" % node.id)
        elif isinstance(node, ast.Attribute) and node.attr in BARRED_ATTRIBUTES:
            found.append("uses the attribute %s" % node.attr)
        elif (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
              and node.func.attr in BARRED_CALLED_ATTRIBUTES):
            found.append("calls the attribute %s" % node.func.attr)
    return found


def unexcused(relative, found):
    allowed = ALLOW_LIST.get(relative, frozenset())
    return [item for item in found if item not in allowed]


def scan(src_dir):
    """Relative path -> unexcused problems, for every .py file under src_dir; clean files left out."""
    report = {}
    for path in python_files(src_dir):
        relative = os.path.relpath(path, src_dir)
        found = unexcused(relative, problems(path))
        if found:
            report[relative] = found
    return report


def subprocess_calls(source):
    """Every call whose function is an attribute of the name subprocess, whatever it is."""
    calls = []
    for node in ast.walk(ast.parse(source)):
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and isinstance(node.func.value, ast.Name)
                and node.func.value.id == "subprocess"):
            calls.append(node)
    return calls


def pdftotext_call_problems(source):
    """Empty when there is exactly one subprocess call, run, with ["pdftotext", ...]."""
    calls = subprocess_calls(source)
    if len(calls) != 1:
        return ["%d subprocess calls" % len(calls)]
    if calls[0].func.attr != "run":
        return ["the call is subprocess.%s, not run" % calls[0].func.attr]
    args = calls[0].args
    if not (args and isinstance(args[0], ast.List) and args[0].elts
            and isinstance(args[0].elts[0], ast.Constant)
            and args[0].elts[0].value == "pdftotext"):
        return ["the call does not start with a list literal naming pdftotext"]
    return []


PDFTOTEXT_ARGUMENTS = ("['pdftotext', path, '-', *(['-layout'] if layout else []), "
                       "*(['-bbox-layout'] if bbox else [])]")
PDFTOTEXT_KEYWORDS = {
    "stdin": "subprocess.DEVNULL if data is None else None",
    "input": "data",
    "capture_output": "True",
    "timeout": "timeout",
    "check": "False",
}


def pdftotext_shape_problems(source):
    """Empty only when the one pdftotext call has exactly the pinned argument list and exactly
    the pinned keywords, each with its exact value. A changed flag, a changed input= value or
    an added keyword is a problem."""
    found = pdftotext_call_problems(source)
    if found:
        return found
    call = subprocess_calls(source)[0]
    problems = []
    if len(call.args) != 1:
        problems.append("%d positional arguments to run" % len(call.args))
    elif ast.unparse(call.args[0]) != PDFTOTEXT_ARGUMENTS:
        problems.append("argument list is %s" % ast.unparse(call.args[0]))
    got = {k.arg: ast.unparse(k.value) for k in call.keywords}
    if got != PDFTOTEXT_KEYWORDS:
        problems.append("keywords are %s" % sorted(got.items()))
    return problems


PDFINFO_ARGUMENTS = "['pdfinfo', '-v'] if path is None else ['pdfinfo', '-url', path]"


def pdfinfo_shape_problems(source):
    """Empty only when pdf_links.py makes one subprocess call, run, with exactly the pinned
    argument list (the version, or the links) and the keywords of the pdftotext call, each with its exact value. So the
    program is found the same way (by name, with no env or executable keyword), and a second
    program, a widened argument list or a shell is a problem."""
    calls = subprocess_calls(source)
    if len(calls) != 1:
        return ["%d subprocess calls" % len(calls)]
    call = calls[0]
    if call.func.attr != "run":
        return ["the call is subprocess.%s, not run" % call.func.attr]
    problems = []
    if len(call.args) != 1:
        problems.append("%d positional arguments to run" % len(call.args))
    elif ast.unparse(call.args[0]) != PDFINFO_ARGUMENTS:
        problems.append("argument list is %s" % ast.unparse(call.args[0]))
    got = {k.arg: ast.unparse(k.value) for k in call.keywords}
    if got != PDFTOTEXT_KEYWORDS:
        problems.append("keywords are %s" % sorted(got.items()))
    return problems


GIT_ENV_FUNCTION = "scrubbed_environment"


def is_the_scrub_call(node, function):
    """True only for a call of the bare name ``function`` with no arguments at all."""
    return (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
            and node.func.id == function and not node.args and not node.keywords)


def subprocess_use_problems(source, allowed_keywords=ALLOWED_RUN_KEYWORDS, env_function=None):
    """Empty only when subprocess is used in the one known shape (pdf_text.py's), with
    keywords only from allowed_keywords. When env_function is named, an env keyword is also
    allowed, but only with the value ``env_function()``; any other env is a problem."""
    tree = ast.parse(source)
    parents = {}
    for node in ast.walk(tree):
        for child in ast.iter_child_nodes(node):
            parents[child] = node
    found = []
    plain_imports = 0
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.split(".")[0] != "subprocess":
                    continue
                if alias.name == "subprocess" and alias.asname is None:
                    plain_imports += 1
                else:
                    found.append("imports subprocess other than as plain 'import subprocess'")
        elif isinstance(node, ast.ImportFrom):
            if node.module and node.module.split(".")[0] == "subprocess":
                found.append("imports from subprocess")
        elif isinstance(node, ast.Name):
            if node.id == "getattr":
                found.append("uses getattr")
            elif node.id == "subprocess":
                parent = parents.get(node)
                if not (isinstance(parent, ast.Attribute) and parent.value is node
                        and isinstance(parent.ctx, ast.Load)
                        and parent.attr in ALLOWED_SUBPROCESS_ATTRIBUTES):
                    found.append("uses the name subprocess other than as run, DEVNULL "
                                 "or TimeoutExpired")
                elif parent.attr == "run":
                    grand = parents.get(parent)
                    if not (isinstance(grand, ast.Call) and grand.func is parent):
                        found.append("subprocess.run is used other than as the function "
                                     "of a call")
        elif isinstance(node, ast.Attribute) and node.attr == "getattr":
            found.append("uses the attribute getattr")
    if plain_imports != 1:
        found.append("%d plain imports of subprocess" % plain_imports)
    runs = [n for n in subprocess_calls(source) if n.func.attr == "run"]
    if len(runs) != 1:
        found.append("%d calls of subprocess.run" % len(runs))
    for call in runs:
        if any(k.arg is None or k.arg == "shell" for k in call.keywords):
            found.append("subprocess.run is given shell or **keywords")
        for keyword in call.keywords:
            if keyword.arg == "env" and env_function is not None:
                if not is_the_scrub_call(keyword.value, env_function):
                    found.append("subprocess.run is given an env other than %s()"
                                 % env_function)
            elif keyword.arg not in allowed_keywords:
                found.append("subprocess.run is given a keyword outside %s"
                             % ", ".join(sorted(allowed_keywords)))
    return found


CHROME_KEYWORDS = {
    "stdin": "subprocess.DEVNULL",
    "stdout": "subprocess.DEVNULL",
    "stderr": "errors",
    "timeout": "PRINT_TIMEOUT",
    "check": "False",
}


def chrome_print_shape_problems(source):
    """Empty only when chrome_print.py makes one subprocess call, run, of the list it names
    args, with exactly the pinned keywords, each with its exact value."""
    calls = subprocess_calls(source)
    if len(calls) != 1:
        return ["%d subprocess calls" % len(calls)]
    call = calls[0]
    if call.func.attr != "run":
        return ["the call is subprocess.%s, not run" % call.func.attr]
    problems = []
    if [ast.unparse(a) for a in call.args] != ["args"]:
        problems.append("the positional arguments are not args alone")
    got = {k.arg: ast.unparse(k.value) for k in call.keywords}
    if got != CHROME_KEYWORDS:
        problems.append("keywords are %s" % sorted(got.items(), key=str))
    return problems


def chrome_print_source():
    with open(os.path.join(SRC, "chrome_print.py"), encoding="utf-8") as handle:
        return handle.read()


def pdf_text_source():
    with open(os.path.join(SRC, "pdf_text.py"), encoding="utf-8") as handle:
        return handle.read()


def pdf_links_source():
    with open(os.path.join(SRC, "pdf_links.py"), encoding="utf-8") as handle:
        return handle.read()


def record_folder_source():
    with open(os.path.join(SRC, "record_folder.py"), encoding="utf-8") as handle:
        return handle.read()


def git_call_problems(source):
    """Empty when there is exactly one subprocess call, run, with a list literal that
    starts with "git"."""
    calls = subprocess_calls(source)
    if len(calls) != 1:
        return ["%d subprocess calls" % len(calls)]
    if calls[0].func.attr != "run":
        return ["the call is subprocess.%s, not run" % calls[0].func.attr]
    args = calls[0].args
    if not (args and isinstance(args[0], ast.List) and args[0].elts
            and isinstance(args[0].elts[0], ast.Constant)
            and args[0].elts[0].value == "git"):
        return ["the call does not start with a list literal naming git"]
    return []


def reader_command_source():
    with open(os.path.join(SRC, "ab_reader_command.py"), encoding="utf-8") as handle:
        return handle.read()


class NoNetworkCase(unittest.TestCase):
    def test_scans_at_least_four_files(self):
        self.assertGreaterEqual(len(python_files(directory=SRC)), 4)

    def test_no_barred_import_or_dynamic_loading(self):
        self.assertEqual(scan(SRC), {})

    def test_scan_applies_the_excuse_per_file(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            for name, source in (("pdf_text.py", "import subprocess\nimport socket\n"),
                                 ("other.py", "import subprocess\n")):
                with open(os.path.join(tmp, name), "w", encoding="utf-8") as handle:
                    handle.write(source)
            self.assertEqual(scan(tmp), {"pdf_text.py": ["imports socket"],
                                         "other.py": ["imports subprocess"]})

    def test_the_check_itself_catches_things(self):
        import tempfile
        samples = {
            "import socket\n": 1,
            "from urllib.request import urlopen\n": 1,
            "import http.client\n": 1,
            "x = __import__('os')\n": 1,
            "eval('1')\n": 1,
            "import importlib\nimportlib.import_module('x')\n": 2,
            "import json\n": 0,
        }
        with tempfile.TemporaryDirectory() as tmp:
            for index, (source, count) in enumerate(samples.items()):
                path = os.path.join(tmp, "s%d.py" % index)
                with open(path, "w", encoding="utf-8") as handle:
                    handle.write(source)
                self.assertGreaterEqual(len(problems(path)), count, source)
                if count == 0:
                    self.assertEqual(problems(path), [])

    def assertCaught(self, source, needle):
        found = problems_in_source(source)
        self.assertTrue(any(needle in item for item in found), found)

    def test_catches_from_importlib(self):
        self.assertCaught("from importlib import import_module\n", "importlib")

    def test_catches_import_builtins(self):
        self.assertCaught("import builtins\n", "builtins")

    def test_catches_builtins_dunder_import(self):
        self.assertCaught("x = builtins.__import__\n", "__import__")

    def test_catches_ctypes(self):
        self.assertCaught("import ctypes\n", "ctypes")
        self.assertCaught("from ctypes import CDLL\n", "ctypes")

    def test_catches_os_system(self):
        self.assertCaught("os.system('x')\n", "system")

    def test_catches_os_popen(self):
        self.assertCaught("os.popen('x')\n", "popen")

    def test_catches_from_os_import_system(self):
        self.assertCaught("from os import system\n", "system")
        self.assertCaught("from os import system as run\n", "system")

    def test_catches_from_os_import_popen(self):
        self.assertCaught("from os import popen\n", "popen")
        self.assertCaught("from os import popen as run\n", "popen")

    def test_catches_star_import(self):
        self.assertCaught("from os import *\n", "star import")
        self.assertCaught("from json import *\n", "star import")

    def test_the_excuse_covers_only_its_exact_problem(self):
        found = problems_in_source("import subprocess\nimport socket\n")
        self.assertEqual(unexcused("pdf_text.py", found), ["imports socket"])
        self.assertEqual(unexcused("other.py", found), ["imports subprocess", "imports socket"])

    def test_pdfinfo_call_has_the_pinned_shape(self):
        self.assertEqual(pdfinfo_shape_problems(pdf_links_source()), [])

    def test_pdf_links_uses_subprocess_in_the_one_known_shape(self):
        self.assertEqual(subprocess_use_problems(pdf_links_source(), PDF_RUN_KEYWORDS), [])

    def test_a_widened_pdfinfo_argument_list_fails_the_pin(self):
        source = pdf_links_source()
        for old, new in (('"-v"]', '"-v", "-meta"]'),
                         ('"-url", path]', '"-url", "-meta", path]'),
                         ('"-url", path]', '"-f", "1", "-url", path]'),
                         ('"-url", path]', '"-url", path, *extra]'),
                         ('"pdfinfo",', '"pdfdetach",'),
                         ('"pdfinfo",', 'program,')):
            with self.subTest(new):
                self.assertIn(old, source)
                planted = source.replace(old, new, 1)
                self.assertNotEqual(pdfinfo_shape_problems(planted), [])

    def test_a_changed_pdfinfo_keyword_fails_the_pin(self):
        source = pdf_links_source()
        for old, new in (("input=data,", "input=None,"),
                         ("timeout=timeout,", "timeout=None,"),
                         ("check=False)", "check=False, shell=True)"),
                         ("check=False)", "check=False, env=extra)"),
                         ("check=False)", 'check=False, executable="/bin/sh")')):
            with self.subTest(new):
                self.assertIn(old, source)
                planted = source.replace(old, new, 1)
                self.assertNotEqual(pdfinfo_shape_problems(planted), [])

    def test_a_second_program_in_pdf_links_fails_the_pin(self):
        for call in ('subprocess.run(["pdfdetach", "x"])', 'subprocess.Popen(["true"])',
                     'subprocess.check_output(["true"])'):
            with self.subTest(call):
                planted = pdf_links_source() + "\n" + call + "\n"
                self.assertNotEqual(pdfinfo_shape_problems(planted), [])

    def test_the_pdf_links_excuse_covers_only_the_import(self):
        planted = pdf_links_source() + '\nimport socket\nimport os\nos.system("true")\n'
        found = unexcused("pdf_links.py", problems_in_source(planted))
        self.assertEqual(len(found), 2, found)

    def test_pdf_text_makes_exactly_one_pdftotext_call(self):
        self.assertEqual(pdftotext_call_problems(pdf_text_source()), [])

    def test_pdftotext_call_has_the_pinned_shape(self):
        self.assertEqual(pdftotext_shape_problems(pdf_text_source()), [])

    def test_a_changed_pdftotext_flag_fails_the_shape_pin(self):
        source = pdf_text_source()
        self.assertIn('"-layout"', source)
        planted = source.replace('"-layout"', '"-nopgbrk"', 1)
        self.assertNotEqual(pdftotext_shape_problems(planted), [])
        self.assertIn('"-bbox-layout"', source)
        planted = source.replace('"-bbox-layout"', '"-htmlmeta"', 1)
        self.assertNotEqual(pdftotext_shape_problems(planted), [])

    def test_a_changed_keyword_value_fails_the_shape_pin(self):
        source = pdf_text_source()
        for old, new in (("input=data,", "input=None,"),
                         ("capture_output=True,", "capture_output=False,"),
                         ("timeout=timeout,", "timeout=None,"),
                         ("check=False)", "check=True)"),
                         ("check=False)", "check=False, text=True)")):
            with self.subTest(new):
                self.assertIn(old, source)
                planted = source.replace(old, new, 1)
                self.assertNotEqual(pdftotext_shape_problems(planted), [])

    def test_a_second_subprocess_call_is_caught(self):
        extra = pdf_text_source() + '\nsubprocess.run(["pdftotext", "x", "-"])\n'
        self.assertNotEqual(pdftotext_call_problems(extra), [])

    def test_other_subprocess_calls_are_caught(self):
        for call in ('subprocess.Popen(["true"])', 'subprocess.call(["true"])',
                     'subprocess.check_output(["true"])'):
            with self.subTest(call):
                planted = pdf_text_source() + "\n" + call + "\n"
                self.assertNotEqual(pdftotext_call_problems(planted), [])

    def test_os_system_planted_in_pdf_text_is_still_reported(self):
        planted = pdf_text_source() + '\nimport os\nos.system("true")\n'
        found = unexcused("pdf_text.py", problems_in_source(planted))
        self.assertTrue(any("calls the attribute system" in item for item in found), found)


    def test_pdf_text_uses_subprocess_in_the_one_known_shape(self):
        self.assertEqual(subprocess_use_problems(pdf_text_source(), PDF_RUN_KEYWORDS), [])

    def test_planted_alias_and_popen_is_caught(self):
        planted = pdf_text_source() + '\nimport subprocess as sp\nsp.Popen(["sh"])\n'
        self.assertNotEqual(subprocess_use_problems(planted, PDF_RUN_KEYWORDS), [])

    def test_planted_getattr_is_caught(self):
        planted = pdf_text_source() + '\ngetattr(subprocess, "Popen")(["sh"])\n'
        self.assertNotEqual(subprocess_use_problems(planted, PDF_RUN_KEYWORDS), [])

    def test_planted_rebinding_is_caught(self):
        planted = pdf_text_source() + '\nr = subprocess\nr.Popen(["sh"])\n'
        self.assertNotEqual(subprocess_use_problems(planted, PDF_RUN_KEYWORDS), [])

    def test_planted_shell_keyword_is_caught(self):
        source = pdf_text_source()
        self.assertIn("capture_output=True", source)
        planted = source.replace("capture_output=True", "capture_output=True, shell=True", 1)
        self.assertNotEqual(subprocess_use_problems(planted, PDF_RUN_KEYWORDS), [])

    def test_planted_stored_run_is_caught(self):
        planted = pdf_text_source() + '\nr = subprocess.run\nr(["sh"])\n'
        self.assertNotEqual(subprocess_use_problems(planted, PDF_RUN_KEYWORDS), [])

    def test_planted_mapped_run_is_caught(self):
        planted = pdf_text_source() + '\nlist(map(subprocess.run, [["sh"]]))\n'
        self.assertNotEqual(subprocess_use_problems(planted, PDF_RUN_KEYWORDS), [])

    def test_planted_executable_keyword_is_caught(self):
        source = pdf_text_source()
        self.assertIn("check=False)", source)
        planted = source.replace("check=False)", 'check=False, executable="/bin/sh")', 1)
        self.assertNotEqual(subprocess_use_problems(planted, PDF_RUN_KEYWORDS), [])

    def test_planted_env_keyword_is_caught(self):
        source = pdf_text_source()
        self.assertIn("check=False)", source)
        planted = source.replace("check=False)", "check=False, env={})", 1)
        self.assertNotEqual(subprocess_use_problems(planted, PDF_RUN_KEYWORDS), [])

    def test_pdf_text_does_not_get_the_working_folder_keyword(self):
        source = pdf_text_source()
        self.assertIn("check=False)", source)
        planted = source.replace("check=False)", "check=False, cwd='.')", 1)
        self.assertNotEqual(subprocess_use_problems(planted, PDF_RUN_KEYWORDS), [])
        self.assertEqual(subprocess_use_problems(planted, PDF_RUN_KEYWORDS | {"cwd"}), [])

    def test_the_reader_command_module_is_excused_only_for_importing_subprocess(self):
        self.assertEqual(ALLOW_LIST["ab_reader_command.py"], frozenset(["imports subprocess"]))
        found = problems_in_source(reader_command_source())
        self.assertEqual(found, ["imports subprocess"])
        planted = reader_command_source() + "\nimport socket\n"
        self.assertEqual(unexcused("ab_reader_command.py", problems_in_source(planted)),
                         ["imports socket"])

    def test_the_reader_command_module_uses_subprocess_in_the_one_known_shape(self):
        source = reader_command_source()
        self.assertEqual(subprocess_use_problems(source, READER_COMMAND_RUN_KEYWORDS), [])
        calls = subprocess_calls(source)
        self.assertEqual([c.func.attr for c in calls], ["run"])
        self.assertEqual(sorted(k.arg for k in calls[0].keywords),
                         sorted(READER_COMMAND_RUN_KEYWORDS))

    def test_reader_command_mutants_are_caught(self):
        source = reader_command_source()
        self.assertIn("cwd=folder)", source)
        mutants = {
            "a second call": source + "\nsubprocess.run(['sh'], cwd='.')\n",
            "Popen": source + "\nsubprocess.Popen(['sh'])\n",
            "an alias import": source + "\nimport subprocess as sp\nsp.Popen(['sh'])\n",
            "getattr": source + "\ngetattr(subprocess, 'Popen')(['sh'])\n",
            "shell=True": source.replace("cwd=folder)", "cwd=folder, shell=True)", 1),
            "env=": source.replace("cwd=folder)", "cwd=folder, env={})", 1),
            "executable=": source.replace("cwd=folder)", "cwd=folder, executable='/bin/sh')", 1),
            "a stored run": source + "\nr = subprocess.run\nr(['sh'])\n",
            "a mapped run": source + "\nlist(map(subprocess.run, [['sh']]))\n",
        }
        for label, planted in mutants.items():
            with self.subTest(label):
                self.assertNotEqual(
                    subprocess_use_problems(planted, READER_COMMAND_RUN_KEYWORDS), [])

    def _check_imports(self, modules):
        for module in modules:
            for form, expected in (
                    ("import %s\n" % module, "imports %s" % module),
                    ("import %s.x\n" % module, "imports %s.x" % module),
                    ("from %s import y\n" % module, "imports from %s" % module),
                    ("from %s.x import y\n" % module, "imports from %s.x" % module)):
                with self.subTest(form=form):
                    self.assertEqual(problems_in_source(form), [expected])

    def test_catches_tier_a_programs(self):
        attributes = ("execl", "execle", "execlp", "execlpe", "execv", "execve", "execvp",
                      "execvpe", "spawnl", "spawnle", "spawnlp", "spawnlpe", "spawnv",
                      "spawnve", "spawnvp", "spawnvpe", "posix_spawn", "posix_spawnp",
                      "fork", "forkpty", "startfile")
        imports = ("pty", "_posixsubprocess", "concurrent")
        self.assertEqual(len(attributes), 21)
        self.assertEqual(len(imports), 3)
        for name in attributes:
            for form, expected in (
                    ("os.%s('x')\n" % name, "uses the attribute %s" % name),
                    ("f = os.%s\n" % name, "uses the attribute %s" % name),
                    ("from os import %s\n" % name, "imports the name %s" % name),
                    ("from os import %s as y\n" % name, "imports the name %s" % name)):
                with self.subTest(form=form):
                    self.assertEqual(problems_in_source(form), [expected])
        self._check_imports(imports)

    def test_catches_tier_b_network(self):
        imports = ("_socket", "_ssl", "socketserver", "wsgiref", "nntplib")
        self.assertEqual(len(imports), 5)
        self._check_imports(imports)

    def test_catches_tier_c_code_loading(self):
        imports = ("runpy", "code")
        self.assertEqual(len(imports), 2)
        self._check_imports(imports)

    def test_catches_tier_d_mail(self):
        imports = ("email",)
        self.assertEqual(len(imports), 1)
        self._check_imports(imports)

    def test_catches_tier_e_lookup_by_string(self):
        names = ("globals", "vars", "locals")
        attributes = ("__dict__", "modules")
        self.assertEqual(len(names), 3)
        self.assertEqual(len(attributes), 2)
        for name in names:
            form = "%s()\n" % name
            with self.subTest(form=form):
                self.assertEqual(problems_in_source(form), ["uses the name %s" % name])
        for name in attributes:
            form = "x = y.%s\n" % name
            with self.subTest(form=form):
                self.assertEqual(problems_in_source(form), ["uses the attribute %s" % name])

    def test_the_record_folder_module_is_excused_only_for_importing_subprocess(self):
        self.assertEqual(ALLOW_LIST["record_folder.py"], frozenset(["imports subprocess"]))
        self.assertEqual(problems_in_source(record_folder_source()), ["imports subprocess"])
        planted = record_folder_source() + "\nimport socket\n"
        self.assertEqual(unexcused("record_folder.py", problems_in_source(planted)),
                         ["imports socket"])

    def test_record_folder_makes_exactly_one_git_call_and_calls_run_only(self):
        self.assertEqual(git_call_problems(record_folder_source()), [])
        self.assertEqual([c.func.attr for c in subprocess_calls(record_folder_source())],
                         ["run"])

    def test_record_folder_uses_subprocess_in_the_one_known_shape(self):
        self.assertEqual(subprocess_use_problems(record_folder_source(),
                                                 env_function=GIT_ENV_FUNCTION), [])
        calls = subprocess_calls(record_folder_source())
        self.assertEqual(sorted(k.arg for k in calls[0].keywords),
                         sorted(ALLOWED_RUN_KEYWORDS | frozenset(["env"])))
        self.assertTrue(all(is_the_scrub_call(k.value, GIT_ENV_FUNCTION)
                            for k in calls[0].keywords if k.arg == "env"))

    def test_a_second_subprocess_call_in_record_folder_is_caught(self):
        planted = record_folder_source() + '\nsubprocess.run(["git", "status"])\n'
        self.assertNotEqual(git_call_problems(planted), [])
        self.assertNotEqual(subprocess_use_problems(planted, env_function=GIT_ENV_FUNCTION), [])

    def test_record_folder_is_not_given_a_shell_or_a_working_folder(self):
        source = record_folder_source()
        self.assertIn("check=False)", source)
        for extra in ("shell=True", "cwd='.'"):
            with self.subTest(extra):
                planted = source.replace("check=False)", "check=False, %s)" % extra, 1)
                self.assertNotEqual(
                    subprocess_use_problems(planted, env_function=GIT_ENV_FUNCTION), [])

    def test_record_folder_is_given_no_environment_but_the_scrubbed_one(self):
        source = record_folder_source()
        self.assertIn("env=scrubbed_environment(),", source)
        for value in ("{}", "os.environ", "dict(os.environ)", "scrubbed_environment",
                      "scrubbed_environment(1)", "other_environment()",
                      "scrubbed_environment() or None"):
            with self.subTest(value):
                planted = source.replace("env=scrubbed_environment(),", "env=%s," % value, 1)
                self.assertNotEqual(
                    subprocess_use_problems(planted, env_function=GIT_ENV_FUNCTION), [])
        self.assertNotEqual(subprocess_use_problems(source), [])

    def test_the_other_modules_still_may_not_pass_env(self):
        for source, keywords in ((pdf_text_source(), PDF_RUN_KEYWORDS),
                                 (reader_command_source(), READER_COMMAND_RUN_KEYWORDS)):
            self.assertEqual(subprocess_use_problems(source, keywords), [])

    def test_chrome_print_uses_subprocess_in_the_one_known_shape(self):
        source = chrome_print_source()
        self.assertEqual(subprocess_use_problems(source, CHROME_RUN_KEYWORDS), [])
        self.assertEqual(chrome_print_shape_problems(source), [])
        self.assertEqual(problems_in_source(source), ["imports subprocess"])

    def test_the_other_modules_may_not_redirect_output(self):
        for source, keywords, env_function in (
                (pdf_text_source(), PDF_RUN_KEYWORDS, None),
                (pdf_links_source(), PDF_RUN_KEYWORDS, None),
                (reader_command_source(), READER_COMMAND_RUN_KEYWORDS, None),
                (record_folder_source(), ALLOWED_RUN_KEYWORDS, GIT_ENV_FUNCTION)):
            self.assertIn("check=False", source)
            for extra in ("stdout=None", "stderr=None"):
                with self.subTest(extra, keywords=sorted(keywords)):
                    planted = source.replace("check=False", "check=False, " + extra, 1)
                    self.assertNotEqual(
                        subprocess_use_problems(planted, keywords, env_function), [])

    def test_chrome_print_is_given_no_further_keyword(self):
        source = chrome_print_source()
        self.assertIn("check=False)", source)
        for extra in ("shell=True", "env={}", "cwd='.'", "executable='/bin/sh'", "input=b''",
                      "capture_output=True", "start_new_session=True", "**extra"):
            with self.subTest(extra):
                planted = source.replace("check=False)", "check=False, %s)" % extra, 1)
                self.assertNotEqual(subprocess_use_problems(planted, CHROME_RUN_KEYWORDS), [])
                self.assertNotEqual(chrome_print_shape_problems(planted), [])

    def test_a_changed_chrome_print_keyword_value_fails_the_pin(self):
        source = chrome_print_source()
        for old, new in (("stdin=subprocess.DEVNULL,", "stdin=None,"),
                         ("stdout=subprocess.DEVNULL,", "stdout=None,"),
                         ("stderr=errors,", "stderr=None,"),
                         ("timeout=PRINT_TIMEOUT,", "timeout=None,"),
                         ("check=False)", "check=True)"),
                         ("run(args,", "run(args[:1],")):
            with self.subTest(new):
                self.assertIn(old, source)
                planted = source.replace(old, new, 1)
                self.assertNotEqual(chrome_print_shape_problems(planted), [])

    def test_popen_in_chrome_print_is_caught(self):
        source = chrome_print_source()
        self.assertIn("subprocess.run(args", source)
        for planted in (source + "\nsubprocess.Popen(['sh'])\n",
                        source.replace("subprocess.run(args", "subprocess.Popen(args", 1)):
            self.assertNotEqual(subprocess_use_problems(planted, CHROME_RUN_KEYWORDS), [])
            self.assertNotEqual(chrome_print_shape_problems(planted), [])

    def test_only_the_outside_program_launchers_import_subprocess(self):
        importers = sorted(name for name in os.listdir(SRC) if name.endswith(".py")
                           and "imports subprocess" in problems(os.path.join(SRC, name)))
        self.assertEqual(importers,
                         ["ab_reader_command.py", "chrome_print.py", "pdf_links.py",
                          "pdf_text.py", "record_folder.py"])


if __name__ == "__main__":
    unittest.main()
