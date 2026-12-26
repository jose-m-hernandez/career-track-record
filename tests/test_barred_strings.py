"""Tests for the barred-strings scanner (list format v1).

This file works unchanged in two layouts: the module at scripts/barred_strings.py
with this test in tests/py/, or the module at ci/barred_strings.py with this test
in tests/. Every list, file and repository is invented and generated at run time.
"""

import bz2
import contextlib
import gzip
import hashlib
import importlib.util
import io
import json
import lzma
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time
import types
import unittest
import unittest.mock
import zipfile


def _locate():
    here = os.path.dirname(os.path.abspath(__file__))
    while True:
        for rel in ("ci/barred_strings.py", "scripts/barred_strings.py"):
            candidate = os.path.join(here, *rel.split("/"))
            if os.path.isfile(candidate):
                return candidate
        parent = os.path.dirname(here)
        if parent == here:
            raise ImportError("barred_strings.py not found above the test")
        here = parent


SCRIPT = _locate()
_spec = importlib.util.spec_from_file_location("barred_strings_under_test", SCRIPT)
MOD = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(MOD)

CANARY = "barred-strings-canary-qzxw0001"
CAP = 1000000
GIT = ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid",
       "-c", "commit.gpgsign=false", "-c", "init.defaultBranch=main"]
SHY = "\xad"
ZWSP = "\u200b"


def lst(*lines, nl="\n", bom=False, final=True):
    """List bytes from lines."""
    data = nl.join(lines) + (nl if final else "")
    return (b"\xef\xbb\xbf" if bom else b"") + data.encode("utf-8")


def ent(written, word=False, number=2):
    """An entry prepared the way the parser prepares it."""
    return MOD.Entry(number, written, MOD.prepare(written), MOD.prepare_raw(written), word)


def hits(text, written, word=False, disabled=frozenset()):
    return MOD.find_hits(text, [ent(written, word)], disabled)


def hit(text, written, word=False, disabled=frozenset()):
    return 2 in hits(text, written, word, disabled)


def clean_env(extra=None, ci=False):
    env = dict(
        (k, v) for k, v in os.environ.items()
        if not (k.startswith("BARRED_") or k.startswith("GITHUB_") or k.startswith("GIT_"))
    )
    if ci:
        env.update(GITHUB_ACTIONS="true", GITHUB_EVENT_NAME="push", GITHUB_REF_NAME="main")
    env.update(extra or {})
    return env


# Linux refuses one argv or env string over MAX_ARG_STRLEN (131072 bytes) with
# E2BIG; macOS does not. Every launch goes through run_guarded so the limit holds
# on any machine, not only on Linux.
MAX_ARG_STRLEN = 131072


def check_arg_limit(cmd, env=None):
    """Fail before launching if any argv element or KEY=VALUE env string is too long."""
    strings = [("argv[%d]" % i, str(a)) for i, a in enumerate(cmd)]
    strings += [("env " + k, "%s=%s" % (k, v)) for k, v in (os.environ if env is None else env).items()]
    for where, text in strings:
        size = len(text.encode("utf-8", "surrogateescape"))
        if size > MAX_ARG_STRLEN:
            raise AssertionError("%s is %d bytes: over the %d-byte limit on one argv or env "
                                 "string (Linux MAX_ARG_STRLEN)" % (where, size, MAX_ARG_STRLEN))


def run_guarded(cmd, **kw):
    check_arg_limit(cmd, kw.get("env"))
    return subprocess.run(cmd, **kw)


class Result(object):
    def __init__(self, rc, out, err):
        self.rc = rc
        self.out = out
        self.err = err


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp())
        self.aux = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.addCleanup(shutil.rmtree, self.aux, True)

    # -- files
    def write(self, name, data, base=None):
        path = os.path.join(base or self.tmp, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as handle:
            handle.write(data if isinstance(data, bytes) else data.encode("utf-8"))
        return path

    def list_file(self, data, name="list.txt"):
        return self.write(name, data, self.aux)

    # -- the CLI
    def run_raw(self, args, env=None, cwd=None, shell_wrap=""):
        if shell_wrap:
            cmd = ["/bin/sh", "-c", 'exec "$0" "$@" ' + shell_wrap, sys.executable, SCRIPT] + args
        else:
            cmd = [sys.executable, "-B", SCRIPT] + args
        proc = run_guarded(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, env=env or clean_env(), cwd=cwd)
        return Result(proc.returncode, proc.stdout.decode("utf-8", "replace"),
                      proc.stderr.decode("utf-8", "replace"))

    def run_inproc(self, args, env):
        """Run the scanner's entry point in this process, for an input too long for one
        argv or env string on Linux. The scanner reads its argv and its environment
        only through main's two parameters, so they are passed there; os.environ keeps
        only the short entries so the git children it starts stay under the limit."""
        out, err = io.BytesIO(), io.BytesIO()
        short = {k: v for k, v in env.items()
                 if len(("%s=%s" % (k, v)).encode("utf-8", "surrogateescape")) <= MAX_ARG_STRLEN}
        wrap_out = io.TextIOWrapper(out, encoding="utf-8", write_through=True)
        wrap_err = io.TextIOWrapper(err, encoding="utf-8", write_through=True)
        with unittest.mock.patch.dict(os.environ, short, clear=True), \
                unittest.mock.patch.object(sys, "stdout", wrap_out), \
                unittest.mock.patch.object(sys, "stderr", wrap_err):
            try:
                code = MOD.main(list(args), env)
            except SystemExit as stop:
                code = stop.code
        return Result(code, out.getvalue().decode("utf-8", "replace"),
                      err.getvalue().decode("utf-8", "replace"))

    def run_cli(self, args, data=None, via="arg", ci=False, extra_env=None, cwd=None, inproc=False):
        """Run the scanner with the list data given the way `via` says; check for leaks.
        inproc=True calls the entry point in this process (see run_inproc)."""
        env = clean_env(extra_env, ci)
        args = list(args)
        path = None
        if data is not None:
            if ci or via == "env":
                env["BARRED_STRINGS"] = data.decode("utf-8", "surrogateescape")
            elif via == "path":
                path = self.list_file(data)
                env["BARRED_STRINGS_PATH"] = path
            else:
                path = self.list_file(data)
                if args and not args[0].startswith("-"):
                    args[1:1] = ["--list", path]
                else:
                    args = ["--list", path] + args
        result = self.run_inproc(args, env) if inproc else self.run_raw(args, env, cwd)
        if data is not None:
            self.assert_no_leak(result.out + "\n" + result.err, data, path)
        return result

    # -- the no-leak search
    def assert_no_leak(self, output, data, path):
        try:
            entries = MOD.parse_list(data)
            text = data.decode("utf-8")
            found = MOD.find_hits(text, entries, want_lines=False)
            self.assertEqual(sorted(found), [e.number for e in entries],
                             "positive control: the search finds every entry in the list text")
        except MOD.ListError:
            entries = []
            for line in data.decode("utf-8", "replace").split("\n"):
                field = line.split("\t")[0]
                if field.strip() and not field.strip().startswith("#") and MOD.prepare(field):
                    entries.append(MOD.Entry(len(entries) + 1, field, MOD.prepare(field),
                                             MOD.prepare_raw(field), False))
        self.assertEqual(MOD.find_hits(output, entries, want_lines=False), {},
                         "an entry was printed")
        if path:
            self.assertNotIn(path, output)
            self.assertNotIn(os.path.basename(path), output)

    # -- git
    def git(self, repo, *args, **kw):
        proc = run_guarded(GIT + ["-C", repo] + list(args), stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, env=clean_env(), **kw)
        if proc.returncode != 0:
            raise AssertionError("git %s failed: %s" % (args, proc.stderr.decode()))
        return proc.stdout.decode("utf-8", "replace").strip()

    def init_repo(self, name="src"):
        repo = os.path.join(self.tmp, name)
        os.makedirs(repo)
        self.git(repo, "init", "-q")
        return repo

    def commit(self, repo, files=None, message="c", *extra):
        for name, data in (files or {}).items():
            self.write(name, data, repo)
        self.git(repo, "add", "-A")
        # -F, not -m: a message over Linux's 128 KiB argv-string limit cannot go in argv
        note = self.write("commit-message.txt", message, os.path.join(repo, ".git"))
        self.git(repo, "commit", "-q", "--allow-empty", "-F", note, *extra)
        return self.git(repo, "rev-parse", "HEAD")

    def clone(self, src, name="dst"):
        dst = os.path.join(self.tmp, name)
        run_guarded(GIT + ["clone", "-q", "--no-local", src, dst], check=True,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=clean_env())
        return dst


# ---------------------------------------------------------------- the list


class ListSideTests(Base):
    def assert_rule(self, data, rule, line=None, ci=False):
        with self.assertRaises(MOD.ListError) as caught:
            MOD.parse_list(data, ci)
        self.assertEqual(caught.exception.rule, rule)
        if line is not None:
            self.assertEqual(caught.exception.line, line)
        return caught.exception

    def shape(self, entries):
        return [(e.number, e.full, e.raw, e.word) for e in entries]

    def test_e01_bom_canary_entry(self):
        entries = MOD.parse_list(lst(CANARY, "qzxw", bom=True))
        self.assertEqual([e.number for e in entries], [1, 2])
        self.assertEqual(entries[0].full, CANARY)
        self.assertEqual(entries[1].full, "qzxw")

    def test_e01_check_list_output(self):
        data = lst(CANARY, "qzxw", bom=True)
        result = self.run_cli(["check-list"], data)
        digest = hashlib.sha256(data).hexdigest()[:12]
        self.assertEqual(result.out, "barred-strings: list ok (2 entries; canary ok; sha256 %s)\n" % digest)
        self.assertEqual((result.rc, result.err), (0, ""))

    def test_e02_crlf_same_as_lf(self):
        lf = MOD.parse_list(lst(CANARY, "qzxw", bom=True))
        crlf = MOD.parse_list(lst(CANARY, "qzxw", bom=True, nl="\r\n"))
        self.assertEqual(self.shape(lf), self.shape(crlf))
        out_lf = self.run_cli(["check-list"], lst(CANARY, "qzxw", bom=True)).out
        out_crlf = self.run_cli(["check-list"], lst(CANARY, "qzxw", bom=True, nl="\r\n")).out
        strip = lambda text: re.sub(r"sha256 [0-9a-f]{12}", "sha256 X", text)
        self.assertEqual(strip(out_lf), strip(out_crlf))

    def test_e03_mixed_line_breaks(self):
        data = ("%s\r\nqzxw\nabcd\r\n" % CANARY).encode()
        self.assertEqual(len(MOD.parse_list(data)), 3)

    def test_e04_lone_cr(self):
        self.assert_rule(("%s\rqzxw\n" % CANARY).encode(), "R-CR", 1)
        self.assert_rule(("%s\nqzxw\n\rabcd\n" % CANARY).encode(), "R-CR", 3)

    def test_e05_trailing_space_trimmed(self):
        entries = MOD.parse_list(lst(CANARY, "qzxw "))
        self.assertEqual(entries[1].full, "qzxw")
        self.assertIn(2, MOD.find_hits("see qzxw.", entries))
        # joined form only: the raw form cannot match fullwidth letters
        self.assertTrue(hit("\uff51\uff5a\uff58\uff57.", "qzxw "))

    def test_e06_flag_with_stray_space(self):
        self.assert_rule(lst(CANARY, "qzxw\tword "), "R-FLAG", 2)
        self.assert_rule(lst(CANARY, "qzxw\t word"), "R-FLAG", 2)

    def test_e07_empty_file(self):
        self.assert_rule(b"", "R-NONE")

    def test_e08_comments_and_blanks_only(self):
        self.assert_rule(lst("# one", "", "   ", "\t# two"), "R-NONE")

    def test_e09_bom_only(self):
        self.assert_rule(b"\xef\xbb\xbf", "R-NONE")

    def test_e10_invalid_byte_line_three(self):
        data = ("%s\nqzxw\n" % CANARY).encode() + b"\xff\n"
        self.assert_rule(data, "R-UTF8", 3)
        result = self.run_cli(["check-list"], data)
        self.assertEqual(result.err, "barred-strings: DEAD list: R-UTF8 at list line 3\n")
        self.assertEqual(result.rc, 2)

    def test_e11_surrogate_bytes(self):
        self.assert_rule(("%s\n" % CANARY).encode() + b"\xed\xa0\x80\n", "R-UTF8", 2)

    def test_e11_overlong_form(self):
        self.assert_rule(("%s\n" % CANARY).encode() + b"\xc0\xaf\n", "R-UTF8", 2)

    def test_e12_line_separator_in_entry(self):
        self.assert_rule(lst(CANARY, "qz\u2028xw"), "R-CTRL", 2)
        self.assert_rule(lst(CANARY, "qz\u2029xw"), "R-CTRL", 2)

    def test_e13_next_line_in_entry(self):
        self.assert_rule(lst(CANARY, "qz\u0085xw"), "R-CTRL", 2)

    def test_e14_vertical_tab(self):
        self.assert_rule(lst(CANARY, "qz\x0bxw"), "R-CTRL", 2)

    def test_e14_form_feed(self):
        self.assert_rule(lst(CANARY, "qz\x0cxw"), "R-CTRL", 2)

    def test_e15_nul(self):
        self.assert_rule(lst(CANARY, "qz\x00xw"), "R-CTRL", 2)

    def test_ctrl_set_edges(self):
        for code in list(range(0, 9)) + [11, 12] + list(range(14, 32)) + [0x7F, 0x80, 0x9F]:
            self.assert_rule(lst(CANARY, "qz%sxw" % chr(code)), "R-CTRL", 2)
        MOD.parse_list(lst(CANARY, "qz\txw"))  # TAB is allowed (it splits fields)

    def test_e16_bom_inside(self):
        self.assert_rule(lst(CANARY, "\ufeffqzxw"), "R-BOM", 2)
        self.assert_rule(lst(CANARY, "qz\ufeffxw"), "R-BOM", 2)
        self.assert_rule(lst("\ufeff" + CANARY, "qzxw", bom=True), "R-BOM", 1)

    def test_e17_canary_not_first(self):
        self.assert_rule(lst("qzxw", CANARY), "R-CANARY", 1)

    def test_canary_shape(self):
        self.assert_rule(lst("barred-strings-canary-short"), "R-CANARY")
        self.assert_rule(lst("barred-strings-canary-qzxw0001!"), "R-CANARY")
        MOD.parse_list(lst("BARRED-STRINGS-CANARY-QZXW0001"))

    def test_e18_canary_with_word_flag(self):
        self.assert_rule(lst(CANARY + "\tword", "qzxw"), "R-CANARY-FLAG", 1)

    def test_e19_canary_only(self):
        self.assertEqual(len(MOD.parse_list(lst(CANARY))), 1)

    def test_later_canary_is_ordinary(self):
        entries = MOD.parse_list(lst(CANARY, "barred-strings-canary-qzxw0002\tword"))
        self.assertEqual(len(entries), 2)

    def test_e20_only_zero_width(self):
        error = self.assert_rule(lst(CANARY, ZWSP), "R-EMPTY", 2)
        self.assertEqual(error.entry, 2)
        result = self.run_cli(["check-list"], lst(CANARY, ZWSP))
        self.assertEqual(result.err, "barred-strings: DEAD list: R-EMPTY at list line 2 (entry 2)\n")

    def test_e21_empty_entry_with_note(self):
        self.assert_rule(lst(CANARY, "\tnote"), "R-EMPTY", 2)

    def test_e22_inline_comment(self):
        self.assert_rule(lst(CANARY, "qzxw  # added"), "R-INLINE", 2)
        self.assert_rule(lst(CANARY, "qzxw\xa0# added"), "R-INLINE", 2)
        self.assertEqual(MOD.parse_list(lst(CANARY, "qzxw#tag"))[1].full, "qzxw#tag")

    def test_e23_quoted_entry(self):
        self.assert_rule(lst(CANARY, '"qzxw"'), "R-QUOTE", 2)
        self.assert_rule(lst(CANARY, "'qzxw'"), "R-QUOTE", 2)
        MOD.parse_list(lst(CANARY, '"'))
        MOD.parse_list(lst(CANARY, '"qzxw'))

    def test_e24_indented_comment(self):
        entries = MOD.parse_list(lst(CANARY, "   # indented", "qzxw"))
        self.assertEqual([e.number for e in entries], [1, 2])
        self.assertEqual(entries[1].full, "qzxw")

    def test_e25_note_never_matches(self):
        entries = MOD.parse_list(lst(CANARY, "qzxw\tnote: anything"))
        self.assertEqual(len(entries), 2)
        self.assertEqual(MOD.find_hits("anything note: here", entries), {})
        self.assertIn(2, MOD.find_hits("a qzxw here", entries))

    def test_e26_empty_flag_is_substring(self):
        entry = MOD.parse_list(lst(CANARY, "qzxw\t\tword"))[1]
        self.assertFalse(entry.word)
        self.assertIn(2, MOD.find_hits("xqzxwx", [entry]))

    def test_e27_flag_any_case(self):
        entry = MOD.parse_list(lst(CANARY, "qzxw\tWORD"))[1]
        self.assertTrue(entry.word)
        self.assertEqual(MOD.find_hits("xqzxwx", [entry]), {})
        self.assertIn(2, MOD.find_hits("a qzxw b", [entry]))

    def test_e28_large_list_fast(self):
        body = [CANARY] + ["qzxw entry %d" % n for n in range(200000)]
        path = self.list_file(lst(*body))
        started = time.time()
        result = self.run_raw(["check-list", "--list", path])
        elapsed = time.time() - started
        self.assertEqual((result.rc, result.err), (0, ""))
        self.assertIn("(200001 entries;", result.out)
        self.assertLess(elapsed, 10.0)

    def test_e29_leading_zero_width_and_space(self):
        entries = MOD.parse_list(lst(CANARY, ZWSP + " qzxw"))
        self.assertEqual(entries[1].full, "qzxw")
        self.assertIn(2, MOD.find_hits("qzxw at the start", entries))
        target = self.write("t.txt", "qzxw at the start\n")
        result = self.run_cli(["paths", target], lst(CANARY, ZWSP + " qzxw"))
        self.assertEqual(result.out.splitlines()[0], "entry 2 matched in %s:1" % target)

    def test_e30_ci_message_has_no_line(self):
        result = self.run_cli(["check-list"], lst(CANARY, "qz\u2028xw"), ci=True)
        self.assertEqual(result.err, "barred-strings: DEAD list: R-CTRL\n")
        self.assertEqual(result.rc, 2)

    def test_local_message_has_line(self):
        result = self.run_cli(["check-list"], lst(CANARY, "qz\x00xw"))
        self.assertEqual(result.err, "barred-strings: DEAD list: R-CTRL at list line 2\n")

    def test_r_none_message_has_no_line(self):
        result = self.run_cli(["check-list"], b"")
        self.assertEqual(result.err, "barred-strings: DEAD list: R-NONE\n")

    def test_no_line_is_skipped_for_being_malformed(self):
        bad = [lst(CANARY, "qzxw\tword "), lst(CANARY, "qzxw # x"), lst(CANARY, '"qzxw"'),
               lst(CANARY, ZWSP)]
        for data in bad:
            with self.assertRaises(MOD.ListError):
                MOD.parse_list(data)

    def test_ctrl_not_masked_by_splitlines(self):
        # a separator inside an entry must kill the run, not split the entry in two
        with self.assertRaises(MOD.ListError):
            MOD.parse_list(("%s\nqz\u2028xw\n" % CANARY).encode())

    def test_invalid_bytes_are_not_replaced(self):
        with self.assertRaises(MOD.ListError):
            MOD.parse_list(("%s\nqz" % CANARY).encode() + b"\xffxw\n")

    def test_entry_preparation(self):
        entries = MOD.parse_list(lst(CANARY, "  Qz   xW\u200b  ", "caf\xe9\tnote"))
        self.assertEqual(entries[1].full, "qz xw")
        self.assertEqual(entries[2].full, "caf\xe9")

    def test_blank_line_with_unicode_space(self):
        self.assertEqual(len(MOD.parse_list(lst(CANARY, "\u3000", "\t"))), 1)


# ---------------------------------------------------------------- the text


class TextSideTests(Base):
    def test_case(self):
        self.assertTrue(hit("a QZXW here", "qzxw"))
        self.assertTrue(hit("a qzxw here", "QZXW"))

    def test_sharp_s_casefold(self):
        self.assertTrue(hit("Gro\xdfweg", "grossweg"))
        self.assertTrue(hit("GROSSWEG", "Gro\xdfweg"))
        # only the full fold (not lower()) joins fullwidth capitals and the sharp s
        self.assertTrue(hit("\uff27\uff32\uff2f\xdf\uff37\uff25\uff27", "grossweg"))

    def test_ligature_and_accent(self):
        self.assertTrue(hit("qz\ufb01x", "qzfix"))
        self.assertTrue(hit("cafe\u0301 menu", "caf\xe9"))
        self.assertTrue(hit("caf\xe9 menu", "cafe\u0301"))

    def test_first_nfkc_matters(self):
        # a modifier capital folds to a capital; only NFKC before the case fold lowers it
        self.assertTrue(hit("qzx\u1d42", "qzxw"))

    def test_invisible_characters(self):
        self.assertTrue(hit("qz\u200bxw", "qzxw"))
        self.assertTrue(hit("qz\u200exw", "qzxw"))
        self.assertTrue(hit("qzxw", "qz\u200bxw"))
        self.assertFalse(hit("qz\u200bxw", "qzxw", disabled=frozenset(["cf"])))

    def test_double_space_entry(self):
        self.assertTrue(hit("qzxw abcd", "qzxw  abcd"))
        self.assertTrue(hit("qzxw\nabcd", "qzxw  abcd"))
        self.assertTrue(hit("qzxw \r\n \t abcd", "qzxw  abcd"))
        self.assertTrue(hit("\uff51\uff5a\uff58\uff57 abcd", "qzxw  abcd"))
        self.assertTrue(hit("qzxw    abcd", "qzxw abcd"))

    def wrap(self, brk, hyphen="-"):
        return "see qzxw%s%sabcd now" % (hyphen, brk)

    def test_hyphen_wrap_each_break(self):
        for brk in ("\n", "\r\n", "\r", "\u2028", "\u2029", "\u0085"):
            text = self.wrap(brk)
            self.assertTrue(hit(text, "qzxwabcd"), repr(brk))
            self.assertFalse(hit(text, "qzxwabcd", disabled=frozenset(["rejoined"])), repr(brk))

    def test_hyphen_wrap_other_hyphens(self):
        for hyphen in ("\u2010", SHY, "--", "-" + SHY):
            text = self.wrap("\n", hyphen)
            self.assertTrue(hit(text, "qzxwabcd"), repr(hyphen))
            self.assertFalse(hit(text, "qzxwabcd", disabled=frozenset(["rejoined"])), repr(hyphen))

    def test_hyphen_wrap_with_trailing_blanks_and_indent(self):
        self.assertTrue(hit("qzxw- \t\n  \t abcd", "qzxwabcd"))

    def test_no_test_on_neighbours(self):
        self.assertTrue(hit("1-\n2", "12"))
        self.assertTrue(hit("a -\nb", "a b") or hit("a -\nb", "ab"))

    def test_non_breaking_hyphen_is_rejoined(self):
        self.assertTrue(hit(self.wrap("\n", "\u2011"), "qzxwabcd"))
        self.assertFalse(hit(self.wrap("\n", "\u2011"), "qzxwabcd", disabled=frozenset(["rejoined"])))

    def test_plain_rejoin_ignores_other_breaks(self):
        off = frozenset(["rejoin_plus"])
        self.assertTrue(hit(self.wrap("\n"), "qzxwabcd", disabled=off))
        self.assertTrue(hit(self.wrap("\r\n"), "qzxwabcd", disabled=off))
        self.assertTrue(hit(self.wrap("\r"), "qzxwabcd", disabled=off))
        self.assertFalse(hit(self.wrap("\u2028"), "qzxwabcd", disabled=off))
        self.assertFalse(hit(self.wrap("\n", "\u2010"), "qzxwabcd", disabled=off))
        self.assertFalse(hit(self.wrap("\n", SHY), "qzxwabcd", disabled=off))

    def test_mid_line_hyphen_kept(self):
        self.assertFalse(hit("qzxw-abcd", "qzxwabcd"))
        self.assertTrue(hit("qzxw-abcd", "qzxw-abcd"))

    def test_nfkc_loss_hits_through_raw_form(self):
        self.assertTrue(hit("e\u0301", "e"))
        self.assertFalse(hit("e\u0301", "e", disabled=frozenset(["raw"])))

    def test_fullwidth_entry_against_decomposed_text(self):
        self.assertTrue(hit("\uff41e\u0301", "\uff41e"))
        self.assertFalse(hit("\uff41e\u0301", "\uff41e", disabled=frozenset(["raw"])))

    def test_word_rule(self):
        self.assertTrue(hit("fix bugs", "fix", word=True))
        self.assertFalse(hit("prefix fixes", "fix", word=True))
        # failed candidates use up no text: the last, valid one is still found
        text = "prefix fixes\nfix."
        self.assertEqual(hits(text, "fix", word=True), {2: 2})
        self.assertEqual(hits("fix bugs; prefix fixes\nfix.", "fix", word=True), {2: 1})
        self.assertTrue(hit("fix", "fix", word=True))
        self.assertTrue(hit("(fix)", "fix", word=True))

    def test_word_rule_underscore_and_digit(self):
        self.assertTrue(hit("fix_it", "fix", word=True))
        self.assertTrue(hit("it_fix", "fix", word=True))
        self.assertFalse(hit("fix2", "fix", word=True))
        self.assertFalse(hit("2fix", "fix", word=True))

    def test_substring_without_flag(self):
        self.assertTrue(hit("prefixes", "fix"))

    def test_word_flag_off_by_toggle_is_not_a_toggle(self):
        self.assertFalse(hit("xfixx", "fix", word=True))

    def test_lines(self):
        self.assertEqual(hits("a\nb\nqzxw", "qzxw"), {2: 3})
        self.assertEqual(hits("a\r\nb\rqzxw", "qzxw"), {2: 3})
        self.assertEqual(hits("a\u2028b\u2029qzxw", "qzxw"), {2: 1})
        self.assertEqual(hits("a\u0085qzxw", "qzxw"), {2: 1})

    def test_line_of_match_across_a_break(self):
        self.assertEqual(hits("x\nqzxw\nabcd", "qzxw abcd"), {2: 2})

    def test_earliest_line_across_forms(self):
        text = "qzxw ab-\ncd and later qzxw\nabcd"
        self.assertEqual(hits(text, "qzxw abcd"), {2: 1})
        self.assertEqual(hits(text, "qzxw abcd", disabled=frozenset(["rejoined"])), {2: 2})

    def test_line_of_wrapped_match_after_folds(self):
        text = "\ufb01 one\n\u200b\u200b\nx qzxw-\nabcd"
        self.assertEqual(hits(text, "qzxwabcd"), {2: 3})

    def test_combining_cap(self):
        text = "a" + "\u0301" * 40 + "qzxw"
        self.assertTrue(hit(text, "qzxw"))
        flood = "e" + "\u0301" * 31
        self.assertEqual(MOD.fold(flood), MOD.fold("e" + "\u0301" * 30))
        self.assertNotEqual(MOD.fold("e" + "\u0301" * 29), MOD.fold("e" + "\u0301" * 30))
        halfwidth = "\u3053" + "\uff9e" * 40
        self.assertEqual(MOD.fold(halfwidth), MOD.fold("\u3053" + "\uff9e" * 30))

    def test_cap_toggle(self):
        flood = "e" + "\u0301" * 31
        self.assertNotEqual(MOD.fold(flood, frozenset(["cap"])), MOD.fold(flood))

    def test_fold_toggles(self):
        self.assertEqual(MOD.fold("QZ\ufb01", frozenset(["casefold"])), "QZfi")
        self.assertEqual(MOD.fold("\ufb01", frozenset(["nfkc1", "nfkc2", "casefold"])), "\ufb01")
        self.assertEqual(MOD.fold("a\u200bb", frozenset(["cf"])), "a\u200bb")

    def test_collapse_toggle(self):
        self.assertFalse(hit("qzxw \n abcd", "qzxw abcd", disabled=frozenset(["collapse"])))

    def test_form_toggles(self):
        for form in ("raw", "joined", "rejoined"):
            self.assertFalse(hit("zz", "qzxw", disabled=frozenset([form])))
        self.assertFalse(hit("qzxw", "qzxw", disabled=frozenset(["raw", "joined", "rejoined"])))

    def test_toggle_names(self):
        self.assertEqual(MOD.TOGGLES, frozenset(
            "cap nfkc1 casefold nfkc2 cf collapse raw joined rejoined rejoin_plus".split()))


# ------------------------------------------------------- self-test and errors


class SelfTestTests(Base):
    def first(self, written=CANARY):
        return MOD.parse_list(lst(written))[0]

    def test_passes_on_a_sound_matcher(self):
        MOD.self_test(self.first(), [self.tmp])
        MOD.self_test(self.first("Barred-Strings-Canary-QzxW0002 "), [])

    def test_fails_without_the_rejoined_form(self):
        with self.assertRaises(MOD.Dead):
            MOD.self_test(self.first(), [], frozenset(["rejoined"]))

    def test_fails_without_the_raw_form(self):
        with self.assertRaises(MOD.Dead):
            MOD.self_test(self.first(), [], frozenset(["raw"]))

    def test_fails_without_the_joined_form(self):
        with self.assertRaises(MOD.Dead):
            MOD.self_test(self.first(), [], frozenset(["joined"]))

    def test_fails_when_the_temp_file_lands_in_a_scanned_root(self):
        with self.assertRaises(MOD.Dead):
            MOD.self_test(self.first(), [tempfile.gettempdir()])

    def test_leaves_no_file_behind(self):
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder, True)
        with unittest.mock.patch.object(tempfile, "tempdir", folder):
            MOD.self_test(self.first(), [])
        self.assertEqual(os.listdir(folder), [])

    def test_exit_code_is_two_for_a_dead_self_test(self):
        target = self.write("t.txt", "nothing\n")
        with unittest.mock.patch.object(MOD, "self_test", side_effect=MOD.Dead("self-test failed")):
            code, err = self.main_in_process(["paths", target], lst(CANARY))
        self.assertEqual(code, 2)
        self.assertEqual(err, "barred-strings: DEAD self-test failed\n")

    def main_in_process(self, argv, data):
        env = {"BARRED_STRINGS": data.decode("utf-8")}
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = MOD.main(argv, env)
        return code, err.getvalue()

    def test_internal_error_exits_two(self):
        target = self.write("t.txt", "nothing\n")
        with unittest.mock.patch.object(MOD, "scan_paths", side_effect=RuntimeError("x")):
            code, err = self.main_in_process(["paths", target], lst(CANARY))
        self.assertEqual(code, 2)
        self.assertEqual(err, "barred-strings: DEAD internal error (RuntimeError)\n")

    def test_internal_error_in_porcelain_prints_a_result_line(self):
        target = self.write("t.txt", "nothing\n")
        out = io.StringIO()
        err = io.StringIO()
        with unittest.mock.patch.object(MOD, "scan_paths", side_effect=KeyError("x")):
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = MOD.main(["paths", "--porcelain", target], {"BARRED_STRINGS": CANARY + "\n"})
        self.assertEqual(code, 2)
        self.assertEqual(out.getvalue(), "result\tdead\t0\tinternal error (KeyError)\n")


# ------------------------------------------------------------- paths mode


def padding():
    return "Example Corp shipped a reporting tool for teams.\n" * 12


LIST3 = lst(CANARY, "qzxw alpha", "qzxw beta", "qzxw gamma")


def make_pdf(text):
    """A one-page PDF whose single text line is the given ASCII text."""
    stream = ("BT /F1 1 Tf 10 700 Td (%s) Tj ET" % text).encode("ascii")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 14000 792] "
        b"/Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    body = b"%PDF-1.4\n"
    offsets = []
    for number, obj in enumerate(objects, 1):
        offsets.append(len(body))
        body += b"%d 0 obj\n" % number + obj + b"\nendobj\n"
    xref_at = len(body)
    body += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
    for offset in offsets:
        body += b"%010d 00000 n \n" % offset
    body += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (
        len(objects) + 1, xref_at)
    return body


class PathsModeTests(Base):
    def scan(self, target, *opts, data=None, **kw):
        return self.run_cli(["paths"] + list(opts) + [target], data if data is not None else LIST3, **kw)

    def test_clean_and_counts(self):
        target = self.write("a.txt", "hello world\n")
        result = self.scan(target)
        self.assertEqual(result.out, "barred-strings: clean (4 entries; 1 files; 12 chars)\n")
        self.assertEqual(result.rc, 0)

    def test_counts_merge_spaces_across_empty_files(self):
        self.write("tree/a.txt", "")
        self.write("tree/b.txt", "\u2003lighthouse\r\n")
        self.write("tree/c.txt", "")
        self.write("tree/d.txt", "\tboats")
        self.write("tree/e.txt", "")
        tree = os.path.join(self.tmp, "tree")
        for opts in ((), ("--control", "lighthouse boats")):
            result = self.scan(tree, *opts, "--min-chars", "18")
            self.assertEqual((result.rc, result.out, result.err), (
                0, "barred-strings: clean (4 entries; 5 files; 18 chars)\n", ""))
        result = self.scan(tree, "--min-chars", "19")
        self.assertEqual(result.rc, 2)
        self.assertIn("too short (18 chars; minimum 19)", result.err)

    def test_literal_probe_keeps_overlaps_word_boundaries_and_folded_entries(self):
        data = lst(CANARY, "boat\tword", "boat.", "boat.deck", "ＢＯＡＴ.deck")
        target = self.write("a.txt", "houseboat.deck\nboat\n")
        result = self.scan(target, "--porcelain", data=data)
        self.assertEqual((result.rc, result.err), (1, ""))
        self.assertEqual(
            [(fields[1], fields[4]) for fields in
             (line.split("\t") for line in result.out.splitlines()[:-1])],
            [("2", "2"), ("3", "1"), ("4", "1"), ("5", "1")],
        )

    def test_literal_alternatives_factor_character_prefixes_without_commonprefix(self):
        # Newer Python warns on stderr when os.path.commonprefix is called. The builder is called directly because
        # scan_paths swallows any error from it and scans without the probe.
        for needles, pattern in (
            (["moss", "quillfeather", "quillflower"], "(?:moss|quillf(?:eather|lower))"),  # part of a word
            (["quill", "quillow", "quillowmere"], "quill"),  # one entry is the start of the others
            (["drum", "drumlin", "drumroll"], "drum"),
            (["ashby lane", "brindle", "corvo"], "(?:ashby\\ lane|brindle|corvo)"),  # no common prefix
        ):
            with self.subTest(needles=needles):
                with unittest.mock.patch.object(
                    MOD.os.path, "commonprefix", side_effect=AssertionError("deprecated call"),
                ):
                    built = MOD._literal_alternatives(needles)
                self.assertEqual(built, pattern)
                probe = re.compile(built)
                for needle in needles:
                    self.assertTrue(probe.search("zz " + needle + " zz"), needle)
                for text in ("", "zz", "qui", "dru", "mos", "ashby", "quillf", "quillfea"):
                    self.assertEqual(bool(probe.search(text)), any(needle in text for needle in needles), text)

    def test_hit_line_and_summary(self):
        target = self.write("a.txt", "one\ntwo qzxw alpha\n")
        result = self.scan(target)
        self.assertEqual(result.out, "entry 2 matched in %s:2\nbarred-strings: 1 hit(s); failing\n" % target)
        self.assertEqual(result.rc, 1)

    def test_empty_entries_use_the_ordinary_matcher(self):
        target = self.write("a.txt", "hello world\n")
        _, opts = MOD._parse_args(["paths", target])
        result = MOD.scan_paths([target], [], opts, MOD.Report(False, False))
        self.assertEqual(result, (0, "1 files; 12 chars"))

    def test_long_raw_or_full_needles_skip_the_literal_probe(self):
        # The soft hyphens lengthen only the raw form. NFKC expands the last
        # circled number to two digits only in the full form.
        for written in ("a" + SHY * 255 + "b", "①" * 255 + "⑩"):
            entry = ent(written)
            target = self.write("a.txt", written)
            _, opts = MOD._parse_args(["paths", target])
            with unittest.mock.patch.object(
                MOD, "_literal_alternatives", wraps=MOD._literal_alternatives,
            ) as build:
                count, _ = MOD.scan_paths([target], [entry], opts, MOD.Report(False, False))
            self.assertEqual(build.call_count, 0, "an oversized needle reached the probe builder")
            self.assertEqual(count, 1)

    def test_probe_build_or_compile_errors_preserve_hits(self):
        target = self.write("a.txt", "lighthouse\n")
        data = lst(CANARY, "lighthouse")
        for owner, operation, error in (
            (MOD.re, "compile", MemoryError),
            (MOD, "_literal_alternatives", RecursionError),
            (MOD, "_literal_alternatives", ValueError),
        ):
            with unittest.mock.patch.object(owner, operation, side_effect=error):
                result = self.scan(target, "--porcelain", data=data, inproc=True)
            self.assertEqual((result.rc, result.err), (1, ""))
            self.assertEqual(result.out, "hit\t2\tfile\t%s\t1\nresult\thit\t2\t1 hit(s)\n" % target)

    def test_porcelain(self):
        target = self.write("a.txt", "one\ntwo qzxw alpha\n")
        result = self.scan(target, "--porcelain")
        self.assertEqual(result.out, "hit\t2\tfile\t%s\t2\nresult\thit\t4\t1 hit(s)\n" % target)
        clean = self.write("b.txt", "nothing\n")
        result = self.scan(clean, "--porcelain")
        self.assertEqual(result.out, "result\tclean\t4\t1 files; 8 chars\n")

    def test_dead_goes_to_stderr_in_both_modes(self):
        result = self.scan(os.path.join(self.tmp, "missing.txt"))
        self.assertEqual((result.rc, result.out), (2, ""))
        self.assertTrue(result.err.startswith("barred-strings: DEAD "))
        result = self.scan(os.path.join(self.tmp, "missing.txt"), "--porcelain")
        self.assertEqual(result.rc, 2)
        self.assertTrue(result.out.startswith("result\tdead\t0\t"))
        self.assertTrue(result.err.startswith("barred-strings: DEAD "))

    def test_directory_walk_skips_git_and_symlinked_folders(self):
        self.write("tree/a.txt", "clean\n")
        self.write("tree/.git/inside.txt", "qzxw alpha\n")
        self.write("outside/x.txt", "qzxw alpha\n")
        os.symlink(os.path.join(self.tmp, "outside"), os.path.join(self.tmp, "tree", "link"))
        result = self.scan(os.path.join(self.tmp, "tree"))
        self.assertEqual(result.rc, 0, result.out + result.err)

    def test_directory_walk_finds_nested_files(self):
        self.write("tree/a/b/c.txt", "x\nqzxw beta\n")
        result = self.scan(os.path.join(self.tmp, "tree"))
        self.assertEqual(result.rc, 1)
        self.assertIn("entry 3 matched in", result.out)
        self.assertTrue(result.out.splitlines()[0].endswith("c.txt:2"))

    def test_non_utf8_file_goes_on(self):
        target = self.write("bad.txt", b"qzxw\xff alpha and qzxw beta\n")
        result = self.scan(target)
        self.assertEqual(result.rc, 1)
        self.assertEqual(result.out.splitlines()[0], "entry 3 matched in %s:1" % target)
        self.assertEqual(len(result.out.splitlines()), 2)  # the replacement broke 'qzxw alpha'

    def _exe(self, name, mode=0o755):
        path = self.write(name, "#!/bin/sh\nexit 0\n")
        os.chmod(path, mode)
        return path

    def test_pdftotext_is_taken_from_the_first_executable_path(self):
        x1, x2 = self._exe("x1"), self._exe("x2")
        self.assertEqual(MOD.find_pdftotext([x1, x2]), x1)

    def test_pdftotext_falls_through_to_the_second_path(self):
        x1, x2 = os.path.join(self.tmp, "x1"), self._exe("x2")
        self.assertEqual(MOD.find_pdftotext([x1, x2]), x2)

    def test_pdftotext_skips_a_non_executable_file(self):
        x1, x2 = self._exe("x1", 0o644), self._exe("x2")
        self.assertEqual(MOD.find_pdftotext([x1, x2]), x2)
        os.makedirs(os.path.join(self.tmp, "d", "x1"))
        self.assertEqual(MOD.find_pdftotext([os.path.join(self.tmp, "d", "x1"), x2]), x2)

    def test_pdf_with_no_pdftotext_at_any_fixed_path_is_dead(self):
        m1, m2 = os.path.join(self.tmp, "m1"), os.path.join(self.tmp, "m2")
        saved = MOD.PDFTOTEXT_PATHS
        self.addCleanup(setattr, MOD, "PDFTOTEXT_PATHS", saved)
        MOD.PDFTOTEXT_PATHS = (m1, m2)
        self.assertIsNone(MOD.find_pdftotext())
        target = self.write("doc.PDF", b"%PDF-1.4\n")
        with self.assertRaises(MOD.Dead) as caught:
            MOD._read_file(target, False)
        self.assertEqual(str(caught.exception), "pdftotext not found at %s, %s" % (m1, m2))

    @unittest.skipUnless(MOD.find_pdftotext(), "pdftotext not installed at a fixed path")
    def test_pdftotext_on_path_is_never_used(self):
        fakebin = os.path.join(self.tmp, "fakebin")
        planted = self.write("fakebin/pdftotext", "#!/bin/sh\necho 'qzxw pdf line'\nexit 0\n")
        os.chmod(planted, 0o755)
        target = self.write("doc.pdf", b"not a pdf at all\n")
        result = self.run_cli(["paths", target], lst(CANARY, "qzxw pdf line"),
                              extra_env={"PATH": fakebin + ":/usr/bin:/bin"})
        self.assertEqual(result.rc, 2, result.out + result.err)

    @unittest.skipUnless(MOD.find_pdftotext(), "pdftotext not installed at a fixed path")
    def test_pdf_that_pdftotext_rejects_is_dead(self):
        target = self.write("doc.pdf", b"%PDF-1.4\n% qzxw alpha\n")
        result = self.scan(target)
        self.assertEqual(result.rc, 2, result.out + result.err)
        self.assertEqual(result.err, "barred-strings: DEAD pdftotext failed\n")

    @unittest.skipUnless(MOD.find_pdftotext(), "pdftotext not installed at a fixed path")
    def test_pdf_text_is_read_and_hit(self):
        target = self.write("doc.pdf", make_pdf("qzxw pdf line"))
        result = self.run_cli(["paths", target], lst(CANARY, "qzxw pdf line"))
        self.assertEqual(result.rc, 1, result.out + result.err)
        self.assertEqual(result.out.splitlines()[0], "entry 2 matched in %s:1" % target)
        self.assertEqual(len(result.out.splitlines()), 2)

    @unittest.skipUnless(MOD.find_pdftotext(), "pdftotext not installed at a fixed path")
    def test_pdf_raw_comment_is_hit(self):
        pdf = make_pdf("harmless words")
        target = self.write("doc.PDF", pdf + b"% qzxw alpha\n")
        result = self.scan(target, "--strip-comments")
        self.assertEqual(result.rc, 1, result.out + result.err)
        self.assertEqual(result.out.splitlines()[0],
                         "entry 2 matched in %s:%d" % (target, pdf.count(b"\n") + 1))

    @unittest.skipUnless(MOD.find_pdftotext(), "pdftotext not installed at a fixed path")
    def test_pdf_term_only_in_extracted_text_is_hit(self):
        pdf = make_pdf(r"qzxw \141lpha")
        self.assertNotIn(b"qzxw alpha", pdf)
        result = self.scan(self.write("doc.pdf", pdf))
        self.assertEqual(result.rc, 1, result.out + result.err)

    @unittest.skipUnless(MOD.find_pdftotext(), "pdftotext not installed at a fixed path")
    def test_pdf_without_a_term_stays_clean(self):
        target = self.write("doc.pdf", make_pdf("harmless words"))
        result = self.scan(target)
        self.assertEqual(result.rc, 0, result.out + result.err)

    def test_names(self):
        target = self.write("qzxw alpha.txt", "nothing here\n")
        quiet = self.scan(target)
        self.assertEqual(quiet.rc, 0)
        loud = self.scan(target, "--names")
        self.assertEqual(loud.rc, 1)
        self.assertEqual(loud.out.splitlines()[0], "entry 2 matched in a withheld path (file name)")
        porcelain = self.scan(target, "--names", "--porcelain")
        self.assertEqual(porcelain.out.splitlines()[0], "hit\t2\tname\ta withheld path\t0")

    def test_names_use_the_path_relative_to_the_argument(self):
        self.write("qzxw alpha/inner/plain.txt", "nothing\n")
        loud = self.scan(os.path.join(self.tmp, "qzxw alpha"), "--names")
        self.assertEqual(loud.rc, 0, loud.out)  # the argument's own name is not a file name

    def test_withheld_path_in_text_hit(self):
        target = self.write("qzxw alpha.txt", "see qzxw beta\n")
        result = self.scan(target)
        self.assertEqual(result.out.splitlines()[0], "entry 3 matched in a withheld path:1")

    def test_printed_path_is_escaped(self):
        target = self.write("a\nb\\c.txt", "see qzxw beta\n")
        result = self.scan(target)
        expected = self.tmp + "/a\\nb\\\\c.txt"
        self.assertEqual(result.out.splitlines()[0], "entry 3 matched in %s:1" % expected)
        self.assertEqual(len(result.out.splitlines()), 2)

    def test_printable_forms(self):
        self.assertEqual(MOD.printable("a\\b\n\r\t"), "a\\\\b\\n\\r\\t")
        self.assertEqual(MOD.printable("\x01\x7f\x85"), "\\x01\\x7f\\x85")
        self.assertEqual(MOD.printable("\u2028\u2029\u202e\u200b"), "\\u2028\\u2029\\u202e\\u200b")
        self.assertEqual(MOD.printable("\U000e0001"), "\\U000e0001")
        self.assertEqual(MOD.printable("plain caf\xe9"), "plain caf\xe9")

    def test_strip_comments_example(self):
        source = (
            padding()
            + "// qzxw alpha in a comment\n"
            + 'export default { value: "clean text", note: "qzxw beta" + "more" };\n'
            + "/* qzxw gamma in a block */\n"
            + padding()
        )
        target = self.write("src.ts", source)
        plain = self.scan(target, "--porcelain")
        self.assertEqual(plain.rc, 1)
        self.assertEqual(
            [line.split("\t")[1] + "@" + line.split("\t")[4] for line in plain.out.splitlines()[:3]],
            ["2@13", "3@14", "4@15"],
        )
        stripped = self.scan(target, "--strip-comments")
        self.assertEqual(stripped.rc, 0, stripped.out)

    def test_strip_comments_cases(self):
        def stripped_hits(text):
            return MOD.find_hits(MOD.strip_comments(text), [ent("qzxw")])
        self.assertEqual(stripped_hits("/* a block\nthat spans */\nqzxw here"), {2: 3})
        self.assertEqual(stripped_hits('x = { note:\n  "qzxw" +\n  "more" };'), {})
        self.assertEqual(stripped_hits('x = "https://qzxw.example";'), {2: 1})
        self.assertEqual(stripped_hits('x = { footnote: "qzxw" };'), {2: 1})
        self.assertEqual(stripped_hits('x = { note : "qzxw" };'), {2: 1})
        self.assertEqual(stripped_hits("x = { note: 'qzxw' };"), {2: 1})
        self.assertEqual(stripped_hits("/* qzxw never closed"), {2: 1})
        self.assertEqual(stripped_hits('x = "a/*b"; qzxw; y = "*/";'), {})
        self.assertEqual(stripped_hits("// qzxw"), {})
        self.assertEqual(stripped_hits("x // qzxw"), {})
        self.assertEqual(stripped_hits("my_note: \"qzxw\""), {2: 1})

    def test_strip_comments_never_applies_to_a_pdf_text_but_does_to_other_files(self):
        target = self.write("strip.txt", "// qzxw alpha\n")
        self.assertEqual(self.scan(target, "--strip-comments").rc, 0)
        self.assertEqual(self.scan(target).rc, 1)

    def test_control(self):
        target = self.write("a.txt", "Example  Corp wrote this\n")
        self.assertEqual(self.scan(target, "--control", "EXAMPLE CORP").rc, 0)
        missing = self.scan(target, "--control", "absent words")
        self.assertEqual(missing.rc, 2)
        self.assertTrue(missing.err.startswith("barred-strings: DEAD "))
        self.assertEqual(self.scan(target, "--control", ZWSP).rc, 2)
        self.assertEqual(self.scan(target, "--control", "   ").rc, 2)
        both = self.scan(target, "--control", "absent words", "--control", "Example Corp")
        self.assertEqual(both.rc, 2)  # every control must be found

    def test_control_is_matched_in_the_combined_text(self):
        one = self.write("tree/a.txt", "foo\n")
        self.write("tree/b.txt", "bar\n")
        result = self.scan(os.path.join(self.tmp, "tree"), "--control", "foo bar")
        self.assertEqual(result.rc, 0, result.out + result.err)
        self.assertEqual(one, os.path.join(self.tmp, "tree", "a.txt"))

    def test_min_chars(self):
        target = self.write("a.txt", "hello world\n")  # 12 characters: the line feed counts
        self.assertEqual(self.scan(target, "--min-chars", "12").rc, 0)
        self.assertEqual(self.scan(target, "--min-chars", "13").rc, 2)
        self.assertEqual(self.scan(target, "--min-chars", "0").rc, 0)
        self.assertEqual(self.scan(target, "--min-chars", "000000000000000000000012").rc, 0)
        self.assertEqual(self.scan(target, "--min-chars", "000000000000000000000013").rc, 2)
        self.assertEqual(self.scan(target, "--min-chars", "999999999999999999").rc, 2)
        self.assertEqual(self.scan(target, "--min-chars", "1000000000000000000").rc, 2)
        self.assertEqual(self.scan(target, "--min-chars", "-1").rc, 2)
        self.assertEqual(self.scan(target, "--min-chars", "x").rc, 2)
        self.assertEqual(self.scan(target, "--min-chars", "").rc, 2)

    def test_min_chars_reason_names_the_digit_cap(self):
        target = self.write("a.txt", "hello world\n")
        self.assertIn("18", self.scan(target, "--min-chars", "1000000000000000000").err)

    def test_no_floor_without_min_chars(self):
        target = self.write("a.txt", "x")
        self.assertEqual(self.scan(target).rc, 0)

    def test_usage_errors(self):
        self.assertEqual(self.run_cli(["paths"], LIST3).rc, 2)
        target = self.write("a.txt", "x")
        self.assertEqual(self.run_cli(["paths", "--bogus", target], LIST3).rc, 2)
        self.assertEqual(self.run_cli(["paths", target, "--control"], LIST3).rc, 2)
        self.assertEqual(self.run_cli(["frobnicate"], LIST3).rc, 2)

    def test_porcelain_on_a_usage_error_prints_a_result_line(self):
        result = self.run_cli(["paths", "--porcelain"], LIST3)
        self.assertEqual(result.rc, 2)
        self.assertTrue(result.out.startswith("result\tdead\t0\t"))

    def test_t1_combining_flood_is_fast(self):
        row = "e" + "\u0301" * 4999 + "\n"
        target = self.write("flood.txt", row * 105)
        self.assertEqual(os.path.getsize(target), 105 * (1 + 2 * 4999 + 1))
        started = time.time()
        result = self.scan(target)
        elapsed = time.time() - started
        self.assertEqual(result.rc, 0, result.err)
        self.assertLess(elapsed, 5.0)

    def test_hit_line_never_carries_the_entry(self):
        target = self.write("a.txt", "x qzxw alpha y\nqzxw beta\n")
        result = self.scan(target, "--porcelain")
        self.assertNotIn("alpha", result.out)
        self.assertNotIn("beta", result.out)

    # A barred term written as UTF-16 in a pushed file (the gate runs `paths`, not `repo`). ASCII UTF-16 is
    # valid UTF-8 (a NUL after every letter), so the plain reading never joined the letters and the file passed clean.
    UTF16_TEXT = "note qzxw alpha end\n"

    def test_utf16_le_with_bom_hits(self):
        self.scan_utf16(b"\xff\xfe" + self.UTF16_TEXT.encode("utf-16-le"))

    def test_utf16_le_without_bom_hits(self):
        self.scan_utf16(self.UTF16_TEXT.encode("utf-16-le"))

    def test_utf16_be_with_bom_hits(self):
        self.scan_utf16(b"\xfe\xff" + self.UTF16_TEXT.encode("utf-16-be"))

    def test_utf16_be_without_bom_hits(self):
        self.scan_utf16(self.UTF16_TEXT.encode("utf-16-be"))

    def scan_utf16(self, blob):
        result = self.scan(self.write("w.txt", blob), "--porcelain")
        self.assertEqual(result.rc, 1, result.out + result.err)
        self.assertTrue(any(l.startswith("hit\t2\tfile\t") for l in result.out.splitlines()), result.out)

    def test_utf16_after_a_bom_and_a_leading_nul_char_hits(self):
        # Row a: ff fe 00 00 matches the UTF-32 BOM first, so only UTF-32 was read; the text is UTF-16 LE.
        self.scan_utf16(b"\xff\xfe\x00\x00" + self.UTF16_TEXT.encode("utf-16-le"))

    def test_utf16_le_text_behind_a_be_bom_hits(self):
        # Row b: a mislabelled byte-order mark; the BOM's codec would read the text the wrong way round.
        self.scan_utf16(b"\xfe\xff" + self.UTF16_TEXT.encode("utf-16-le"))

    def test_clean_utf16_stays_clean(self):
        clean = "note harmless words end\n"
        for label, blob in (("le-bom", b"\xff\xfe" + clean.encode("utf-16-le")), ("le", clean.encode("utf-16-le")),
                            ("be-bom", b"\xfe\xff" + clean.encode("utf-16-be")), ("be", clean.encode("utf-16-be"))):
            with self.subTest(label):
                result = self.scan(self.write("c.txt", blob), "--porcelain")
                self.assertEqual(result.rc, 0, result.out + result.err)

    def test_a_utf8_hit_is_still_a_hit_beside_the_wide_readings(self):
        target = self.write("u.txt", b"x qzxw alpha y\n\x00\n")
        self.assertEqual(self.scan(target, "--porcelain").rc, 1)


class ListSourceTests(Base):
    def test_no_list(self):
        target = self.write("a.txt", "x")
        result = self.run_cli(["paths", target])
        self.assertEqual(result.rc, 2)
        self.assertEqual(result.err, "barred-strings: DEAD no list\n")

    def test_empty_env_counts_as_absent(self):
        target = self.write("a.txt", "x")
        result = self.run_cli(["paths", target], extra_env={"BARRED_STRINGS": ""})
        self.assertEqual(result.rc, 2)

    def test_env_text(self):
        target = self.write("a.txt", "x")
        self.assertEqual(self.run_cli(["paths", target], lst(CANARY, "qzxw"), via="env").rc, 0)

    def test_env_path(self):
        target = self.write("a.txt", "x")
        self.assertEqual(self.run_cli(["paths", target], lst(CANARY, "qzxw"), via="path").rc, 0)

    def test_two_sources_are_dead(self):
        target = self.write("a.txt", "x")
        path = self.list_file(lst(CANARY))
        both = self.run_raw(["paths", "--list", path, target], clean_env({"BARRED_STRINGS": CANARY}))
        self.assertEqual(both.rc, 2)
        both = self.run_raw(["paths", target], clean_env({"BARRED_STRINGS": CANARY,
                                                          "BARRED_STRINGS_PATH": path}))
        self.assertEqual(both.rc, 2)

    def test_unreadable_list(self):
        target = self.write("a.txt", "x")
        result = self.run_raw(["paths", "--list", os.path.join(self.aux, "nope"), target])
        self.assertEqual(result.rc, 2)
        self.assertNotIn(self.aux, result.err)

    def test_ci_accepts_only_the_env_text(self):
        target = self.write("a.txt", "x")
        path = self.list_file(lst(CANARY))
        self.assertEqual(self.run_raw(["paths", "--list", path, target], clean_env(ci=True)).rc, 2)
        env = clean_env({"BARRED_STRINGS_PATH": path, "BARRED_STRINGS": CANARY}, ci=True)
        self.assertEqual(self.run_raw(["paths", target], env).rc, 2)
        env = clean_env({"BARRED_STRINGS": CANARY}, ci=True)
        self.assertEqual(self.run_raw(["paths", target], env).rc, 0)

    def test_list_inside_a_scanned_path_is_dead(self):
        path = self.write("tree/list.txt", lst(CANARY))
        result = self.run_raw(["paths", "--list", path, os.path.join(self.tmp, "tree")])
        self.assertEqual(result.rc, 2)
        result = self.run_raw(["paths", "--list", path, path])
        self.assertEqual(result.rc, 2)

    def test_list_inside_the_repo_is_dead(self):
        repo = self.init_repo()
        self.commit(repo, {"a.txt": "x\n"})
        path = self.write("list.txt", lst(CANARY), repo)
        result = self.run_raw(["repo", "--repo", repo, "--list", path])
        self.assertEqual(result.rc, 2)

    def test_header_comment(self):
        with open(SCRIPT, encoding="utf-8") as handle:
            head = handle.read(2000)
        self.assertIn("Canonical copy kept privately; do not edit in place; re-vendor and update the pin.", head)

    def test_module_is_python_39_syntax(self):
        with open(SCRIPT, encoding="utf-8") as handle:
            compile(handle.read(), SCRIPT, "exec", dont_inherit=True)


class OutputFailureTests(Base):
    def test_stdout_closed_exits_two(self):
        target = self.write("a.txt", "x")
        path = self.list_file(lst(CANARY))
        result = self.run_raw(["paths", "--list", path, target], shell_wrap=">&-")
        self.assertEqual(result.rc, 2)
        self.assertIn("DEAD", result.err)

    def test_stdout_broken_pipe_exits_two(self):
        target = self.write("a.txt", "x")
        path = self.list_file(lst(CANARY))
        read_end, write_end = os.pipe()
        os.close(read_end)
        proc = run_guarded([sys.executable, "-B", SCRIPT, "paths", "--list", path, target],
                              stdin=subprocess.DEVNULL, stdout=write_end,
                              stderr=subprocess.PIPE, env=clean_env())
        os.close(write_end)
        self.assertEqual(proc.returncode, 2)
        self.assertNotIn(b"Traceback", proc.stderr)

    def test_stderr_closed_changes_nothing(self):
        target = self.write("a.txt", "see qzxw here\n")
        clean_target = self.write("c.txt", "x")
        path = self.list_file(lst(CANARY, "qzxw"))
        cases = [(clean_target, 0), (target, 1)]
        for scanned, code in cases:
            result = self.run_raw(["paths", "--list", path, scanned], shell_wrap="2>&-")
            self.assertEqual(result.rc, code)
        dead = self.run_raw(["paths", "--list", path, os.path.join(self.tmp, "missing")], shell_wrap="2>&-")
        self.assertEqual(dead.rc, 2)


# --------------------------------------------------------------- repo mode


class RepoModeTests(Base):
    def n(self):
        return "qzxw%05d" % random.randrange(100000)

    def scan(self, repo, data, *opts, **kw):
        return self.run_cli(["repo", "--repo", repo] + list(opts), data, **kw)

    def test_live_acceptance(self):
        n = self.n()
        src = self.init_repo()
        self.commit(src, {"a.txt": "plain\n"}, "first")
        sha = self.commit(src, {}, n)
        dst = self.clone(src)
        data = lst(CANARY, n)
        result = self.scan(dst, data)
        self.assertEqual(result.out, "entry 2 matched in commit %s\nbarred-strings: 1 hit(s); failing\n" % sha)
        self.assertEqual((result.rc, result.err), (1, ""))

        canary_only = lst(CANARY)
        clean = self.scan(dst, canary_only)
        self.assertEqual(clean.rc, 0)
        self.assertRegex(clean.out, r"^barred-strings: clean \(1 entries; .*\)\n$")
        crlf = self.scan(dst, lst(CANARY, nl="\r\n"))
        self.assertEqual(crlf.out, clean.out)

        bad = self.scan(dst, canary_only + b"\xff")
        self.assertEqual((bad.rc, bad.err), (2, "barred-strings: DEAD list: R-UTF8 at list line 2\n"))

        no_canary = self.scan(dst, lst(n))
        self.assertEqual(no_canary.rc, 2)
        self.assertEqual(no_canary.err, "barred-strings: DEAD list: R-CANARY at list line 1\n")

        ci = self.scan(dst, data, ci=True)
        self.assertEqual(ci.rc, 1)
        self.assertNotIn("entry ", ci.out)
        self.assertEqual(ci.out, "barred-strings: 1 hit(s); failing\n")
        ci_porcelain = self.scan(dst, data, "--porcelain", ci=True)
        self.assertEqual(ci_porcelain.out, "result\thit\t2\t1 hit(s)\n")

    def test_porcelain_location_is_the_human_text(self):
        n = self.n()
        src = self.init_repo()
        sha = self.commit(src, {"a.txt": "plain\n"}, n)
        result = self.scan(src, lst(CANARY, n), "--porcelain")
        self.assertEqual(result.out, "hit\t2\tcommit\tcommit %s\t0\nresult\thit\t2\t1 hit(s)\n" % sha)

    def test_blob_and_path_wording(self):
        n = self.n()
        src = self.init_repo()
        sha = self.commit(src, {"a.txt": "has %s inside\n" % n, n + ".txt": "innocent\n"}, "m")
        blob_a = self.git(src, "rev-parse", "HEAD:a.txt")[:12]
        result = self.scan(src, lst(CANARY, n))
        lines = result.out.splitlines()
        self.assertIn("entry 2 matched in a file name (first seen in %s)" % sha[:12], lines)
        self.assertIn("entry 2 matched in blob %s (first seen at a.txt in %s)" % (blob_a, sha[:12]), lines)
        self.assertEqual(lines[-1], "barred-strings: 2 hit(s); failing")
        self.assertEqual(result.rc, 1)

    def test_blob_under_a_withheld_path(self):
        n = self.n()
        src = self.init_repo()
        sha = self.commit(src, {n + ".txt": "has %s inside\n" % n}, "m")
        blob = self.git(src, "rev-parse", "HEAD:%s.txt" % n)[:12]
        result = self.scan(src, lst(CANARY, n))
        self.assertIn("entry 2 matched in blob %s (first seen at a withheld path in %s)" % (blob, sha[:12]),
                      result.out.splitlines())

    def test_history_is_walked(self):
        n = self.n()
        src = self.init_repo()
        self.commit(src, {"old.txt": "has %s\n" % n}, "one")
        self.commit(src, {"old.txt": "gone\n"}, "two")
        result = self.scan(src, lst(CANARY, n))
        self.assertEqual(result.rc, 1)
        self.assertIn("(first seen at old.txt in", result.out)

    def replaced_blob_repo(self, n):
        """A committed blob holding n, with a replace ref pointing it at a clean blob."""
        src = self.init_repo()
        self.commit(src, {"a.txt": "has %s inside\n" % n}, "m")
        dirty = self.git(src, "rev-parse", "HEAD:a.txt")
        clean = self.git(src, "hash-object", "-w", self.write("clean.txt", "nothing here\n", self.aux))
        self.git(src, "replace", dirty, clean)
        # control: git without the variable reads the replacement, so the ref works
        self.assertEqual(self.git(src, "cat-file", "blob", dirty), "nothing here")
        return src, dirty

    def assert_replaced_blob_is_hit(self, **kw):
        n = self.n()
        src, dirty = self.replaced_blob_repo(n)
        result = self.scan(src, lst(CANARY, n), **kw)
        self.assertEqual(result.rc, 1, result.out + result.err)
        self.assertIn("entry 2 matched in blob %s (first seen at a.txt in" % dirty[:12], result.out)

    def test_replace_ref_does_not_hide_a_blob(self):
        self.assert_replaced_blob_is_hit()

    def test_replace_ref_with_the_variable_already_empty(self):
        self.assert_replaced_blob_is_hit(extra_env={"GIT_NO_REPLACE_OBJECTS": ""})

    def grafted_repo(self, n):
        """Two commits, the first holding n; returns (repo, tip sha, blob id of the first)."""
        src = self.init_repo()
        self.commit(src, {"a.txt": "has %s inside\n" % n}, "one")
        blob = self.git(src, "rev-parse", "HEAD:a.txt")
        tip = self.commit(src, {"a.txt": "gone\n"}, "two")
        return src, tip, blob

    def count_reachable(self, src, **env):
        proc = run_guarded(GIT + ["-C", src, "rev-list", "--count", "HEAD"], stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, env=dict(clean_env(), **env))
        return proc.stdout.decode().strip()

    def test_graft_in_the_repository_does_not_hide_a_parent(self):
        n = self.n()
        src, tip, blob = self.grafted_repo(n)
        self.write("info/grafts", tip + "\n", os.path.join(src, ".git"))
        # control: git reads the graft, so the parent is cut
        self.assertEqual(self.count_reachable(src), "1")
        result = self.scan(src, lst(CANARY, n))
        self.assertEqual(result.rc, 1, result.out + result.err)
        self.assertIn("entry 2 matched in blob %s (first seen at a.txt in" % blob[:12], result.out)

    def test_graft_file_from_the_callers_environment_does_not_hide_a_parent(self):
        n = self.n()
        src, tip, blob = self.grafted_repo(n)
        graft = self.write("grafts", tip + "\n", self.aux)
        # control: git reads the graft file the variable names, so the parent is cut
        self.assertEqual(self.count_reachable(src, GIT_GRAFT_FILE=graft), "1")
        result = self.scan(src, lst(CANARY, n), extra_env={"GIT_GRAFT_FILE": graft})
        self.assertEqual(result.rc, 1, result.out + result.err)
        self.assertIn("entry 2 matched in blob %s (first seen at a.txt in" % blob[:12], result.out)

    def test_branch_name(self):
        n = self.n()
        src = self.init_repo()
        self.commit(src, {"a.txt": "x\n"}, "m")
        self.git(src, "checkout", "-q", "-b", n)
        result = self.scan(src, lst(CANARY, n))
        self.assertEqual(result.out.splitlines()[0], "entry 2 matched in branch")
        ci = self.scan(src, lst(CANARY, n), ci=True, extra_env={"GITHUB_REF_NAME": "main"})
        self.assertEqual(ci.rc, 0)
        ci = self.scan(src, lst(CANARY, n), ci=True, extra_env={"GITHUB_REF_NAME": n})
        self.assertEqual(ci.rc, 1)

    def test_identities(self):
        n = self.n()
        src = self.init_repo()
        self.commit(src, {"a.txt": "x\n"}, "m")
        sha = self.commit(src, {}, "second", "--author=%s <a@example.invalid>" % n)
        result = self.scan(src, lst(CANARY, n))
        self.assertEqual(result.out.splitlines()[0], "entry 2 matched in commit %s" % sha)

    def test_default_mode_and_bare_repo_option(self):
        n = self.n()
        src = self.init_repo()
        self.commit(src, {"a.txt": "x\n"}, n)
        data = lst(CANARY, n)
        explicit = self.scan(src, data)
        bare = self.run_cli(["--repo", src], data)
        self.assertEqual((bare.rc, bare.out), (explicit.rc, explicit.out))
        no_args = self.run_cli([], data, via="env", cwd=src)
        self.assertEqual((no_args.rc, no_args.out), (explicit.rc, explicit.out))

    def test_shallow_clone_is_dead(self):
        src = self.init_repo()
        self.commit(src, {"a.txt": "1\n"}, "one")
        self.commit(src, {"a.txt": "2\n"}, "two")
        dst = os.path.join(self.tmp, "shallow")
        run_guarded(GIT + ["clone", "-q", "--depth", "1", "file://" + src, dst], check=True,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=clean_env())
        result = self.scan(dst, lst(CANARY))
        self.assertEqual(result.rc, 2)
        self.assertIn("shallow", result.err)

    def test_submodule_entry_is_dead(self):
        src = self.init_repo()
        self.commit(src, {"a.txt": "1\n"}, "one")
        self.git(src, "update-index", "--add", "--cacheinfo", "160000,%s,sub" % self.git(src, "rev-parse", "HEAD"))
        self.git(src, "commit", "-q", "-m", "two")
        result = self.scan(src, lst(CANARY))
        self.assertEqual(result.rc, 2)
        self.assertIn("submodule", result.err)

    def test_submodule_entry_under_ci_prints_no_commit_id(self):
        src = self.init_repo()
        target = self.commit(src, {"a.txt": "1\n"}, "one")
        self.git(src, "update-index", "--add", "--cacheinfo", "160000,%s,sub" % target)
        self.git(src, "commit", "-q", "-m", "two")
        holder = self.git(src, "rev-parse", "HEAD")
        local = self.scan(src, lst(CANARY))
        self.assertEqual((local.rc, local.err),
                         (2, "barred-strings: DEAD a submodule entry first seen in %s\n" % holder[:12]))
        for opts in ((), ("--porcelain",)):
            with self.subTest(opts):
                result = self.scan(src, lst(CANARY), *opts, ci=True)
                self.assertEqual((result.rc, result.err),
                                 (2, "barred-strings: DEAD a submodule entry is in history\n"))
                for object_id in (holder, target):
                    self.assertNotIn(object_id[:7], result.out + result.err)

    def test_no_head_is_dead(self):
        src = self.init_repo()
        result = self.scan(src, lst(CANARY))
        self.assertEqual(result.rc, 2)
        self.assertIn("no commit", result.err)

    def test_detached_head_has_no_branch(self):
        src = self.init_repo()
        sha = self.commit(src, {"a.txt": "1\n"}, "one")
        self.git(src, "checkout", "-q", "--detach", sha)
        result = self.scan(src, lst(CANARY))
        self.assertEqual(result.rc, 2)
        self.assertIn("branch", result.err)

    def test_fork_pull_request_is_dead(self):
        src = self.init_repo()
        self.commit(src, {"a.txt": "1\n"}, "one")
        event = self.write("event.json", json.dumps({"pull_request": {"head": {"repo": {"full_name": "o/fork"}}}}), self.aux)
        env = {"GITHUB_EVENT_NAME": "pull_request", "GITHUB_EVENT_PATH": event,
               "GITHUB_REPOSITORY": "o/base", "GITHUB_HEAD_REF": "topic"}
        result = self.scan(src, lst(CANARY), ci=True, extra_env=env)
        self.assertEqual(result.rc, 2)
        self.assertIn("fork", result.err)
        same = self.write("event2.json", json.dumps({"pull_request": {"head": {"repo": {"full_name": "o/base"}}}}), self.aux)
        env["GITHUB_EVENT_PATH"] = same
        result = self.scan(src, lst(CANARY), ci=True, extra_env=env)
        self.assertEqual(result.rc, 0, result.err)
        env["GITHUB_EVENT_PATH"] = os.path.join(self.aux, "missing.json")
        self.assertEqual(self.scan(src, lst(CANARY), ci=True, extra_env=env).rc, 2)

    def run_with_git_filter(self, repo, rewrite):
        """Run main in process, passing each git helper result through rewrite(args, stdout)."""
        real = MOD._git

        def wrapped(repo_arg, args, data=None, check=True):
            proc = real(repo_arg, args, data, check)
            return types.SimpleNamespace(
                returncode=proc.returncode, stderr=proc.stderr,
                stdout=rewrite(list(args), proc.stdout))

        out, err = io.StringIO(), io.StringIO()
        with unittest.mock.patch.object(MOD, "_git", wrapped):
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = MOD.main(["repo", "--repo", repo], {"BARRED_STRINGS": lst(CANARY).decode("utf-8")})
        return code, err.getvalue()

    def two_commit_repo(self):
        src = self.init_repo()
        self.commit(src, {"a.txt": "1\n"}, "one")
        self.commit(src, {"a.txt": "2\n"}, "two")
        return src

    def test_log_parse_untouched_git_output_is_clean(self):
        src = self.two_commit_repo()
        code, err = self.run_with_git_filter(src, lambda args, stdout: stdout)
        self.assertEqual((code, err), (0, ""))

    def test_log_record_with_an_altered_commit_id_is_dead(self):
        src = self.two_commit_repo()

        def rewrite(args, stdout):
            if args and args[0] == "log":
                return (b"0" if stdout[:1] != b"0" else b"1") + stdout[1:]
            return stdout
        code, err = self.run_with_git_filter(src, rewrite)
        self.assertEqual(code, 2)
        self.assertEqual(err, "barred-strings: DEAD a git call failed\n")

    def test_rev_list_with_a_missing_commit_is_dead(self):
        src = self.two_commit_repo()

        def rewrite(args, stdout):
            if args == ["rev-list", "HEAD"]:
                return b"\n".join(stdout.split(b"\n")[:-2]) + b"\n"
            return stdout
        code, err = self.run_with_git_filter(src, rewrite)
        self.assertEqual(code, 2)
        self.assertEqual(err, "barred-strings: DEAD a git call failed\n")

    def test_not_a_repository_is_dead(self):
        result = self.scan(self.tmp, lst(CANARY))
        self.assertEqual(result.rc, 2)


# ------------------------------------- linear rejoin and comment strip (fix round)

OLD_REJOIN_PLUS = re.compile("[-\u2010\xad]+[ \t]*(?:\n|\u2028|\u2029|\u0085)\\s*")
OLD_REJOIN_PLAIN = re.compile("-+[ \t]*\n\\s*")
OLD_BLOCK_COMMENT = re.compile(r"/\*.*?\*/", re.DOTALL)


LENIENT_LINE = "barred-strings: %d blob(s) scanned in lenient mode (not UTF-8; invalid bytes replaced)"
# Printed before the lenient line: a caller reads the lenient line directly above the summary.
UNREAD_LINE = "barred-strings: %d blobs not read as text (not UTF-8)"


def png_like(middle):
    """A binary that is not UTF-8, with the middle text inside a text chunk."""
    if not isinstance(middle, bytes):
        middle = middle.encode("utf-8")
    return (b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\xff\xfe\x80" + b"tEXtComment\x00"
            + middle + b"\x00\xc3\x28\xff\xfe")


class LenientBlobTests(Base):
    def n(self):
        return "qzxw%05d" % random.randrange(100000)

    def scan(self, repo, data, *opts, **kw):
        return self.run_cli(["repo", "--repo", repo] + list(opts), data, **kw)

    def not_utf8(self, blob):
        with self.assertRaises(UnicodeDecodeError):
            blob.decode("utf-8")

    def raw_commit(self, repo, path_bytes, content, message_bytes):
        env = clean_env()
        blob = run_guarded(GIT + ["-C", repo, "hash-object", "-w", "--stdin"], input=content,
                              stdout=subprocess.PIPE, env=env, check=True).stdout.decode().strip()
        record = b"100644 blob " + blob.encode() + b"\t" + path_bytes + b"\0"
        tree = run_guarded(GIT + ["-C", repo, "mktree", "-z"], input=record,
                              stdout=subprocess.PIPE, env=env, check=True).stdout.decode().strip()
        # An object written by hand with an encoding header git cannot convert from: plain
        # `commit-tree` with a bad message is re-encoded to valid UTF-8 by `git log`, so the
        # scanner would never see invalid bytes (measured 2026-11-19).
        body = (b"tree " + tree.encode() + b"\nauthor t <t@example.invalid> 1795122395 +0000\n"
                b"committer t <t@example.invalid> 1795122395 +0000\nencoding bogus-enc\n\n"
                + message_bytes)
        commit = run_guarded(GIT + ["-C", repo, "hash-object", "-t", "commit", "-w", "--stdin", "--literally"],
                                input=body, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env,
                                check=True).stdout.decode().strip()
        self.git(repo, "update-ref", "HEAD", commit)

    def png_repo(self, middle):
        src = self.init_repo()
        blob = png_like(middle)
        self.not_utf8(blob)
        sha = self.commit(src, {"img.png": blob}, "first")
        return src, sha

    def test_png_like_blob_with_an_entry_is_a_hit(self):
        n = self.n()
        src, commit = self.png_repo(n)
        blob_sha = self.git(src, "rev-parse", "HEAD:img.png")
        data = lst(CANARY, n)
        result = self.scan(src, data)
        lines = result.out.splitlines()
        self.assertEqual(result.rc, 1)
        self.assertIn("entry 2 matched in blob %s (first seen at img.png in %s)"
                      % (blob_sha[:12], commit[:12]), lines)
        self.assertEqual(lines[-3:], [UNREAD_LINE % 1, LENIENT_LINE % 1, "barred-strings: 1 hit(s); failing"])
        self.assertEqual(result.err, "")
        porcelain = self.scan(src, data, "--porcelain")
        plines = porcelain.out.splitlines()
        self.assertEqual(porcelain.rc, 1)
        self.assertEqual(len(plines), 4)
        self.assertRegex(plines[0], r"^hit\t2\tblob\tblob %s .*\t0$" % blob_sha[:12])
        self.assertEqual(plines[1:], ["unread\t1", "lenient\t1", "result\thit\t2\t1 hit(s)"])

    def test_png_like_blob_without_an_entry_is_clean_and_counted(self):
        n = self.n()
        src, _ = self.png_repo(b"no barred text here")
        data = lst(CANARY, n)
        result = self.scan(src, data)
        lines = result.out.splitlines()
        self.assertEqual(result.rc, 0)
        self.assertEqual(len(lines), 3)
        self.assertEqual(lines[:2], [UNREAD_LINE % 1, LENIENT_LINE % 1])
        self.assertRegex(lines[-1],
                         r"^barred-strings: clean \(2 entries; 1 blobs; 1 paths; 1 commits; branch checked\)$")
        porcelain = self.scan(src, data, "--porcelain")
        self.assertEqual(porcelain.out,
                         "unread\t1\nlenient\t1\nresult\tclean\t2\t1 blobs; 1 paths; 1 commits; branch checked\n")
        # control: a UTF-8 text blob prints no lenient line and today's clean shape
        text_repo = self.init_repo("textsrc")
        self.commit(text_repo, {"img.png": "plain text\n"}, "first")
        text = self.scan(text_repo, data)
        self.assertNotIn("lenient", text.out)
        self.assertEqual(text.out, "barred-strings: clean (2 entries; 1 blobs; 1 paths; 1 commits; branch checked)\n")
        text_porcelain = self.scan(text_repo, data, "--porcelain")
        self.assertNotIn("lenient", text_porcelain.out)
        self.assertEqual(text_porcelain.out,
                         "result\tclean\t2\t1 blobs; 1 paths; 1 commits; branch checked\n")

    def raw_repo(self, path_bytes, content, message_bytes, name="src"):
        src = self.init_repo(name)
        self.raw_commit(src, path_bytes, content, message_bytes)
        return src

    def ls_tree_bytes(self, repo):
        return run_guarded(GIT + ["-C", repo, "ls-tree", "-r", "-z", "HEAD"],
                              stdout=subprocess.PIPE, env=clean_env(), check=True).stdout

    def log_bytes(self, repo):
        return run_guarded(GIT + ["-C", repo, "log", "-1", "--format=%B", "-z"],
                              stdout=subprocess.PIPE, env=clean_env(), check=True).stdout

    def test_non_utf8_path_is_still_dead(self):
        data = lst(CANARY, "qzxwab")
        valid = self.raw_repo(b"bad.txt", b"plain\n", b"m\n", "valid")
        self.assertEqual(self.scan(valid, data).rc, 0)
        src = self.raw_repo(b"bad\xff.txt", b"plain\n", b"m\n")
        self.not_utf8(self.ls_tree_bytes(src))
        result = self.scan(src, data)
        self.assertEqual((result.rc, result.err, result.out),
                         (2, "barred-strings: DEAD a path is not UTF-8\n", ""))

    def test_non_utf8_commit_message_is_still_dead(self):
        data = lst(CANARY, "qzxwab")
        valid = self.raw_repo(b"ok.txt", b"plain\n", b"bad message\n", "valid")
        self.assertEqual(self.scan(valid, data).rc, 0)
        src = self.raw_repo(b"ok.txt", b"plain\n", b"bad \xff message\n")
        self.not_utf8(self.log_bytes(src))
        result = self.scan(src, data)
        self.assertEqual((result.rc, result.err, result.out),
                         (2, "barred-strings: DEAD a commit is not UTF-8 text\n", ""))

    def test_lenient_blob_matches_in_the_joined_and_rejoined_forms(self):
        n = self.n()
        entry = n.encode("utf-8")
        upper = png_like(entry.upper())
        wrapped = png_like(entry[:4] + b"-\n" + entry[4:])
        self.not_utf8(upper)
        self.not_utf8(wrapped)
        src = self.init_repo()
        self.commit(src, {"upper.png": upper, "wrapped.png": wrapped}, "first")
        result = self.scan(src, lst(CANARY, n), "--porcelain")
        plines = result.out.splitlines()
        self.assertEqual(result.rc, 1)
        self.assertEqual(len(plines), 5)
        self.assertEqual([line.split("\t")[:3] for line in plines[:2]],
                         [["hit", "2", "blob"], ["hit", "2", "blob"]])
        self.assertEqual(plines[2:], ["unread\t2", "lenient\t2", "result\thit\t2\t2 hit(s)"])

    def test_lenient_count_is_per_unique_blob_and_ignores_text_blobs(self):
        n = self.n()
        one = b"\xff\xfe one\n"
        two = b"\xff\xfe two\n"
        for blob in (one, two):
            self.not_utf8(blob)
        src = self.init_repo()
        self.commit(src, {"a.bin": one, "b.bin": one, "c.bin": two, "d.txt": "text\n"}, "first")
        result = self.scan(src, lst(CANARY, n))
        self.assertEqual(result.rc, 0)
        self.assertEqual(result.out.splitlines(), [
            UNREAD_LINE % 2,
            LENIENT_LINE % 2,
            "barred-strings: clean (2 entries; 3 blobs; 4 paths; 1 commits; branch checked)",
        ])

    def test_lenient_blob_keeps_the_line_cap(self):
        blob = b"a" * (CAP + 1) + b"\xff"
        self.not_utf8(blob)
        src = self.init_repo()
        self.commit(src, {"big.bin": blob}, "first")
        result = self.scan(src, lst(CANARY, "qzxwab"))
        self.assertEqual((result.rc, result.out, result.err), (2, "", LONG_REASON % "a blob"))

    def test_a_large_binary_scans_in_reasonable_time(self):
        n = self.n()
        parts = []
        for counter in range(2 * 1024 * 1024 // 32):
            parts.append(hashlib.sha256(str(counter).encode("ascii")).digest())
        blob = b"".join(parts) + b"\x00" + n.encode("ascii") + b"\x00" + b"\xff"
        self.not_utf8(blob)
        src = self.init_repo()
        self.commit(src, {"big.bin": blob}, "first")
        started = time.time()
        result = self.scan(src, lst(CANARY, n))
        elapsed = time.time() - started
        self.assertEqual(result.rc, 1)
        self.assertIn(LENIENT_LINE % 1, result.out.splitlines())
        self.assertRegex(result.out, r"entry 2 matched in blob [0-9a-f]{12} ")
        self.assertLess(elapsed, 120)

    def test_paths_mode_output_has_no_lenient_line(self):
        target = self.write("bad.bin", b"\xff\xfe plain\n")
        result = self.run_cli(["paths", "--porcelain", target], lst(CANARY, "qzxwab"))
        lines = result.out.splitlines()
        self.assertEqual(result.rc, 0)
        self.assertEqual(len(lines), 1)
        self.assertTrue(lines[0].startswith("result\tclean\t"))
        self.assertNotIn("lenient", result.out)

    def test_ci_mode_prints_the_lenient_count(self):
        n = self.n()
        src, _ = self.png_repo(b"no barred text here")
        result = self.scan(src, lst(CANARY, n), ci=True)
        self.assertEqual(result.rc, 0)
        self.assertEqual(result.out.splitlines(), [
            UNREAD_LINE % 1,
            LENIENT_LINE % 1,
            "barred-strings: clean (2 entries; 1 blobs; 1 paths; 1 commits; branch checked)",
        ])

    # -- --require-utf8
    def blob_and_commit(self, repo, name):
        return (self.git(repo, "rev-parse", "HEAD:" + name)[:12], self.git(repo, "rev-parse", "HEAD")[:12])

    def test_require_utf8_makes_a_clean_binary_dead_and_names_it(self):
        data = lst(CANARY, self.n())
        src, _ = self.png_repo(b"no barred text here")
        self.assertEqual(self.scan(src, data).rc, 0)  # control: without the option the status is unchanged
        reason = "a blob is not UTF-8 text: img.png (blob %s in commit %s)" % self.blob_and_commit(src, "img.png")
        result = self.scan(src, data, "--require-utf8")
        self.assertEqual((result.rc, result.out, result.err), (2, "", "barred-strings: DEAD %s\n" % reason))
        porcelain = self.scan(src, data, "--require-utf8", "--porcelain")
        self.assertEqual((porcelain.rc, porcelain.out), (2, "result\tdead\t0\t%s\n" % reason))
        bare = self.run_cli(["--repo", src, "--require-utf8"], data)
        self.assertEqual((bare.rc, bare.err), (2, result.err))

    def test_require_utf8_is_dead_for_a_binary_with_a_hit_and_for_utf16_with_a_bom(self):
        n = self.n()
        data = lst(CANARY, n)
        for index, blob in enumerate((png_like(n), b"\xff\xfe" + "harmless\n".encode("utf-16-le"))):
            with self.subTest(index):
                src = self.init_repo("src%d" % index)
                self.commit(src, {"f.bin": blob}, "first")
                result = self.scan(src, data, "--require-utf8")
                self.assertEqual(result.rc, 2, result.out + result.err)
                self.assertIn("a blob is not UTF-8 text: f.bin (", result.err)

    def test_require_utf8_changes_nothing_when_every_blob_is_utf8(self):
        data = lst(CANARY, "qzxwab")
        src = self.init_repo()
        self.commit(src, {"a.txt": "plain zorv\xe9nix\n", "nul.bin": b"a\x00b\x00"}, "m")
        plain = self.scan(src, data)
        strict = self.scan(src, data, "--require-utf8")
        self.assertEqual((plain.rc, strict.rc), (0, 0), strict.err)
        self.assertEqual((strict.out, strict.err), (plain.out, plain.err))
        self.assertNotIn("not read", plain.out)

    def test_require_utf8_never_prints_a_barred_path_and_escapes_the_name(self):
        n = self.n()
        data = lst(CANARY, n)
        barred = self.init_repo("barred")
        self.commit(barred, {n + ".png": png_like(b"x")}, "m")
        result = self.scan(barred, data, "--require-utf8")
        self.assertEqual(result.rc, 2)
        self.assertIn("a blob is not UTF-8 text: a withheld path (blob ", result.err)
        twice = self.init_repo("twice")
        self.commit(twice, {n + ".png": png_like(b"x"), "ok\n.png": png_like(b"x")}, "m")
        result = self.scan(twice, data, "--require-utf8")
        self.assertEqual(result.rc, 2)
        self.assertIn("a blob is not UTF-8 text: ok\\n.png (blob ", result.err)

    def test_require_utf8_under_ci_names_the_file_and_no_object_id(self):
        src, commit = self.png_repo(b"no barred text here")
        blob = self.git(src, "rev-parse", "HEAD:img.png")
        result = self.scan(src, lst(CANARY, self.n()), "--require-utf8", ci=True)
        self.assertEqual((result.rc, result.out, result.err),
                         (2, "", "barred-strings: DEAD a blob is not UTF-8 text: img.png\n"))
        for object_id in (blob, commit):
            self.assertNotIn(object_id[:7], result.out + result.err)

    def test_require_utf8_names_a_compressed_blob(self):
        data = lst(CANARY, "qzxwab")
        src = self.init_repo()
        self.commit(src, {"f.gz": gzip.compress(b"plain\n")}, "m")
        plain = self.scan(src, data)
        self.assertEqual((plain.rc, plain.err),
                         (2, "barred-strings: DEAD a blob is gzip data the scanner cannot read\n"))
        strict = self.scan(src, data, "--require-utf8")
        self.assertEqual((strict.rc, strict.err), (
            2, "barred-strings: DEAD a blob is gzip data the scanner cannot read: f.gz (blob %s in commit %s)\n"
            % self.blob_and_commit(src, "f.gz")))

    def test_require_utf8_belongs_to_a_repository_scan_only(self):
        data = lst(CANARY, "qzxwab")
        target = self.write("a.txt", "plain\n")
        for args in (["paths", "--require-utf8", target], ["check-list", "--require-utf8"]):
            with self.subTest(args[0]):
                result = self.run_cli(args, data)
                self.assertEqual(result.rc, 2)
                self.assertIn("usage: ", result.err)


def old_strip_comments(text):
    """The strip function as it was before the linear scan, run on short strings only."""
    text = OLD_BLOCK_COMMENT.sub(lambda m: MOD._blank(m.group(0)), text)
    text = MOD._LINE_COMMENT.sub(lambda m: MOD._blank(m.group(0)), text)

    def note(match):
        whole = match.group(0)
        start = match.start(1) - match.start(0)
        return whole[:start] + MOD._blank(whole[start:])

    return MOD._NOTE_VALUE.sub(note, text)


ALPHA = list("ab -\t\n\r") + [
    "\r\n", "\u2010", "\u2011", "\xad", "\u200b", "\u0301", "\u2028", "\x85",
    "\ufb01", "\uff41", "\xdf", "\u0130", "e", "\u1e9e", "\ufeff"]
COMMENT_TOKENS = ["/*", "*/", "/", "*", "a", " ", "\n", "\r\n", "\"", "//", "note: ",
                  "\"x\"", "+", "/**/", "*/*"]


def corpus_a():
    rnd = random.Random(7)
    return ["".join(rnd.choice(ALPHA) for _ in range(rnd.randint(0, 25))) for _ in range(20000)]


def corpus_b():
    rnd = random.Random(8)
    strings = []
    for _ in range(2000):
        parts = []
        for _ in range(rnd.randint(1, 5)):
            seg = rnd.choice(["", "a", "b"])
            seg += "".join(rnd.choice(["-", "\u2010", "\xad"]) for _ in range(rnd.randint(1, 200)))
            seg += "".join(rnd.choice(" \t") for _ in range(rnd.randint(0, 5)))
            if rnd.random() < 0.5:
                seg += rnd.choice(["\n", "\r\n", "\u2028", "\u2029", "\x85"])
            seg += "".join(rnd.choice(" \t\n\r") for _ in range(rnd.randint(0, 3)))
            seg += rnd.choice(["", "a", "b"])
            parts.append(seg)
        strings.append("".join(parts))
    return strings


def corpus_c():
    rnd = random.Random(9)
    return ["".join(rnd.choice(COMMENT_TOKENS) for _ in range(rnd.randint(0, 40)))
            for _ in range(5000)]


STRIP_FIXTURES = [
    "// qzxw alpha in a comment\n"
    'export default { value: "clean text", note: "qzxw beta" + "more" };\n'
    "/* qzxw gamma in a block */\n",
    "/* a block\nthat spans */\nqzxw here",
    'x = { note:\n  "qzxw" +\n  "more" };',
    'x = "https://qzxw.example";',
    'x = { footnote: "qzxw" };',
    'x = { note : "qzxw" };',
    "x = { note: 'qzxw' };",
    "/* qzxw never closed",
    'x = "a/*b"; qzxw; y = "*/";',
    "// qzxw",
    "x // qzxw",
    'my_note: "qzxw"',
    "/*/ still open */ after",
    "/**/ x /*/ y */ z",
]


E2 = "qzxwprobe77"
E3 = "zorvénix"
E4 = "qzxwword"
E6 = "zorvłnix"
BLOB_LIST = lst(CANARY, E2, E3, E4 + "\tword", E6)
N_E2, N_E3, N_E4, N_E6 = 2, 3, 4, 5


class BlobKindTests(Base):
    """More decodes of a non-UTF-8 blob; archive kinds are DEAD; PDFs are read."""

    def scan(self, blob, *opts, files=None):
        self.count = getattr(self, "count", 0) + 1
        repo = self.init_repo("src%d" % self.count)
        self.commit(repo, files or {"f.bin": blob}, "first")
        return self.run_cli(["repo", "--repo", repo] + list(opts), BLOB_LIST)

    def not_utf8(self, blob):
        with self.assertRaises(UnicodeDecodeError):
            blob.decode("utf-8")

    def assert_hit(self, blob, number):
        self.not_utf8(blob)
        result = self.scan(blob)
        lines = result.out.splitlines()
        self.assertEqual(result.rc, 1, result.out + result.err)
        self.assertTrue(any(l.startswith("entry %d matched in blob " % number) for l in lines), result.out)
        self.assertEqual(lines[-2], LENIENT_LINE % 1)
        self.assertEqual(lines[-1], "barred-strings: 1 hit(s); failing")
        self.assertEqual(result.err, "")

    # -- Byte-order-mark decodes: UTF-16 and UTF-32 blobs
    def test_g1_utf16le_with_bom_hits(self):
        self.assert_hit(b"\xff\xfe" + ("note " + E2 + " end\n").encode("utf-16-le"), N_E2)

    def test_g1_utf16be_with_bom_hits(self):
        self.assert_hit(b"\xfe\xff" + ("note " + E2 + " end\n").encode("utf-16-be"), N_E2)

    def test_g1_utf32le_with_bom_hits(self):
        self.assert_hit(b"\xff\xfe\x00\x00" + ("note " + E2 + " end\n").encode("utf-32-le"), N_E2)
        self.assert_hit(b"\x00\x00\xfe\xff" + ("note " + E2 + " end\n").encode("utf-32-be"), N_E2)

    def test_g1_latin1_accented_entry_hits(self):
        self.assert_hit(("note " + E3 + " end\n").encode("latin-1"), N_E3)

    def test_g1_utf16le_without_bom_accented_hits(self):
        self.assert_hit(("note " + E3 + " end\n").encode("utf-16-le"), N_E3)

    def test_g1_bom_decode_reaches_a_letter_outside_latin1(self):
        text = "note " + E6 + " end\n"
        for label, blob in (
            ("utf-16-le", b"\xff\xfe" + text.encode("utf-16-le")),
            ("utf-16-be", b"\xfe\xff" + text.encode("utf-16-be")),
            ("utf-32-le", b"\xff\xfe\x00\x00" + text.encode("utf-32-le")),
        ):
            with self.subTest(label):
                self.assert_hit(blob, N_E6)

    def test_g1_entry_split_by_nul_inside_utf8_hits(self):
        raw = E3.encode("utf-8")
        self.assert_hit(b"\xff\xfe" + raw[:4] + b"\x00" + raw[4:], N_E3)

    def test_g1_entry_split_by_an_invalid_byte_hits(self):
        self.assert_hit(E2[:5].encode() + b"\xff" + E2[5:].encode() + b"\n", N_E2)

    def test_g1_word_entry_between_invalid_bytes_still_hits(self):
        self.assert_hit(b"\xff" + E4.encode() + b"\xfe\n", N_E4)

    def test_g1_clean_binary_stays_clean_and_counted(self):
        for label, blob in (
            ("binary", b"\xff\xfe\x80 nothing\n"),
            ("utf16", b"\xff\xfe" + "harmless words here\n".encode("utf-16-le")),
        ):
            with self.subTest(label):
                self.not_utf8(blob)
                result = self.scan(blob)
                self.assertEqual(result.rc, 0, result.out + result.err)
                lines = result.out.splitlines()
                self.assertEqual(lines[:2], [UNREAD_LINE % 1, LENIENT_LINE % 1])
                self.assertFalse(any(l.startswith("entry ") for l in lines))

    def test_g1_utf16_without_bom_hits_as_in_paths_mode(self):
        # Repo mode reads the UTF-16 readings paths mode reads
        for entry, number in ((E2, N_E2), (E6, N_E6)):
            for codec in ("utf-16-le", "utf-16-be"):
                with self.subTest(entry=entry, codec=codec):
                    blob = ("note " + entry + " end\n").encode(codec)
                    target = self.write("wide.bin", blob)
                    by_path = self.run_cli(["paths", target], BLOB_LIST)
                    self.assertEqual(by_path.rc, 1, by_path.out + by_path.err)
                    result = self.scan(blob)
                    self.assertEqual(result.rc, 1, result.out + result.err)
                    self.assertTrue(any(l.startswith("entry %d matched in blob " % number)
                                        for l in result.out.splitlines()), result.out)

    def test_g1_clean_utf16_without_bom_stays_clean(self):
        for codec in ("utf-16-le", "utf-16-be"):
            with self.subTest(codec):
                result = self.scan("harmless words here\n".encode(codec))
                self.assertEqual(result.rc, 0, result.out + result.err)

    def test_g1_cap_applies_to_every_form(self):
        blob = b"\xe2\x82" * 600000
        self.not_utf8(blob)
        self.assertEqual(len(_decode_l0(blob)), 600000)
        result = self.scan(blob)
        self.assertEqual((result.rc, result.out, result.err), (2, "", LONG_REASON % "a blob"))

    # -- Archive kinds are dead by kind; PDFs are still read
    def test_g2_archive_kinds_are_dead_by_kind(self):
        text = (E2 + " plain words\n").encode("ascii")
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("a.txt", text * 20)
        zip_deflated = buf.getvalue()
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as z:
            z.writestr("a.txt", text)
        zip_stored = buf.getvalue()
        # 7z, zstd and rar have no stdlib writer: only the published leading bytes plus filler.
        filler = b"\x00\x01\x02 filler"
        cases = [
            ("gzip", gzip.compress(text * 20)),
            ("bzip2", bz2.compress(text * 20)),
            ("xz", lzma.compress(text * 20, format=lzma.FORMAT_XZ)),
            ("zip", zip_deflated),
            ("zip", zip_stored),
            ("zip", b"PK\x05\x06" + b"\x00" * 18),
            ("7z", b"7z\xbc\xaf\x27\x1c" + filler),
            ("zstd", b"\x28\xb5\x2f\xfd" + filler),
            ("rar", b"Rar!\x1a\x07\x00" + filler),
            ("rar", b"Rar!\x1a\x07\x01\x00" + filler),
        ]
        for index, (kind, blob) in enumerate(cases):
            with self.subTest("%s #%d" % (kind, index)):
                self.assertEqual(MOD._blob_kind(blob), kind)
                result = self.scan(blob)
                self.assertEqual((result.rc, result.out), (2, ""))
                self.assertEqual(result.err, "barred-strings: DEAD a blob is %s data the scanner cannot read\n" % kind)

    def test_g2_empty_member_skippable_frame_lz4_lzip_are_dead_by_kind(self):
        text = (E2 + " plain words\n").encode("ascii")
        filler = b"\x00\x01\x02 filler"
        empty_first = bz2.compress(b"") + bz2.compress(text)
        self.assertTrue(empty_first.startswith(bytes.fromhex("425a6839177245385090")))
        cases = [
            ("bzip2", empty_first),
            ("bzip2", b"BZh1\x17\x72\x45\x38\x50\x90" + text),
            ("lz4", b"\x04\x22\x4d\x18" + filler + text),
            ("lzip", b"LZIP" + filler + text),
        ]
        for index, (kind, blob) in enumerate(cases):
            with self.subTest("%s #%d" % (kind, index)):
                self.assertEqual(MOD._blob_kind(blob), kind)
                result = self.scan(blob)
                self.assertEqual((result.rc, result.out), (2, ""))
                self.assertEqual(result.err, "barred-strings: DEAD a blob is %s data the scanner cannot read\n" % kind)
        # Controls: non-compressed binary near each signature with the same entry still HITS.
        controls = [
            b"BZh1\x17\x72\x45\x38\x50\x91" + text,
            b"BZh0\x17\x72\x45\x38\x50\x90" + text,
            b"\x4f\x2a\x4d\x18\x00\x00\x00\x00" + text,
            b"\x60\x2a\x4d\x18\x00\x00\x00\x00" + text,
            b"\x04\x22\x4d\x19" + filler + text,
            b"LZIQ" + filler + text,
            b"\x00\x01\x02 binary " + text,
        ]
        for index, blob in enumerate(controls):
            with self.subTest("control #%d" % index):
                self.assertIsNone(MOD._blob_kind(blob))
                result = self.scan(blob)
                self.assertEqual(result.rc, 1, result.out + result.err)

    def test_g2_every_zstd_skippable_frame_value_is_dead_by_kind(self):
        text = (E2 + " plain words\n").encode("ascii")
        for n in range(0x50, 0x60):
            with self.subTest("skippable 0x%02x" % n):
                blob = bytes([n]) + b"\x2a\x4d\x18\x04\x00\x00\x00abcd" + text
                self.assertEqual(MOD._blob_kind(blob), "zstd")
                result = self.scan(blob)
                self.assertEqual((result.rc, result.out), (2, ""))
                self.assertEqual(result.err, "barred-strings: DEAD a blob is zstd data the scanner cannot read\n")

    def test_g2_legacy_lz4_frame_magic_is_dead_by_kind(self):
        text = (E2 + " plain words\n").encode("ascii")
        blob = b"\x02\x21\x4c\x18" + b"\x00\x01\x02 filler" + text
        self.assertEqual(MOD._blob_kind(blob), "lz4")
        result = self.scan(blob)
        self.assertEqual((result.rc, result.out), (2, ""))
        self.assertEqual(result.err, "barred-strings: DEAD a blob is lz4 data the scanner cannot read\n")

    def test_g2_archive_kind_is_checked_before_the_pdf_window(self):
        text = (E2 + " plain words\n").encode("ascii")
        blob = b"\x28\xb5\x2f\xfd" + b"\x00" * 16 + b"%PDF-1.4\n" + text
        self.assertLess(blob.index(b"%PDF-"), MOD.PDF_WINDOW)
        self.assertEqual(MOD._blob_kind(blob), "zstd")
        result = self.scan(blob)
        self.assertEqual((result.rc, result.out), (2, ""))
        self.assertEqual(result.err, "barred-strings: DEAD a blob is zstd data the scanner cannot read\n")

    def test_g2_a_zip_whose_entry_is_stored_plain_is_still_dead_not_a_hit(self):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as z:
            z.writestr("a.txt", E2.encode() + b"\n")
        blob = buf.getvalue()
        self.assertIn(E2.encode(), blob)
        result = self.scan(blob)
        self.assertEqual((result.rc, result.out), (2, ""))

    def test_g2_a_text_file_that_merely_mentions_a_magic_is_not_dead(self):
        for text in ("PK is two letters; BZh and Rar! too\n", "PK\x03 not the header\n", "%PDF is a format\n"):
            with self.subTest(text):
                result = self.scan(text.encode("utf-8"))
                self.assertEqual(result.rc, 0, result.out + result.err)

    def test_g2_kind_check_is_by_leading_bytes_only(self):
        blob = b"\xff\xfe" + gzip.compress(b"harmless\n")
        result = self.scan(blob)
        self.assertNotIn("data the scanner cannot read", result.err)
        self.assertIn(result.rc, (0, 1))

    @unittest.skipUnless(MOD.find_pdftotext(), "pdftotext not installed at a fixed path")
    def test_g2_pdf_text_is_read_and_hit(self):
        blob = make_pdf(E2)
        self.assertTrue(blob.startswith(b"%PDF-"))
        result = self.scan(blob)
        self.assertEqual(result.rc, 1, result.out + result.err)
        self.assertRegex(result.out, r"entry 2 matched in blob ")

    @unittest.skipUnless(MOD.find_pdftotext(), "pdftotext not installed at a fixed path")
    def test_g2_pdf_text_found_only_by_pdftotext_hits(self):
        # The entry is written with octal escapes (\067 is "7"): the bytes never hold it, only
        # pdftotext's output does. This is what pins the PDF reader (mutant r2-H).
        blob = make_pdf("qzxwprobe\\067\\067")
        self.assertNotIn(E2.encode(), blob)
        result = self.scan(blob)
        self.assertEqual(result.rc, 1, result.out + result.err)
        self.assertRegex(result.out, r"entry 2 matched in blob ")

    @unittest.skipUnless(MOD.find_pdftotext(), "pdftotext not installed at a fixed path")
    def test_g2_pdf_without_the_entry_is_clean(self):
        result = self.scan(make_pdf("harmless words"))
        self.assertEqual(result.rc, 0, result.out + result.err)

    def pdf_at(self, offset):
        """An octal-escaped PDF (only pdftotext's output holds the entry) with %PDF- at the given offset."""
        pad = b"% " + b"x" * (offset - 3) + b"\n" if offset else b""
        self.assertEqual(len(pad), offset)
        blob = pad + make_pdf("qzxwprobe\\067\\067")
        self.assertEqual(blob.index(b"%PDF-"), offset)
        self.assertNotIn(E2.encode(), blob)
        return blob

    @unittest.skipUnless(MOD.find_pdftotext(), "pdftotext not installed at a fixed path")
    def test_g2_pdf_header_at_offset_0_is_pdf(self):
        result = self.scan(self.pdf_at(0))
        self.assertEqual(result.rc, 1, result.out + result.err)
        self.assertRegex(result.out, r"entry 2 matched in blob ")

    @unittest.skipUnless(MOD.find_pdftotext(), "pdftotext not installed at a fixed path")
    def test_g2_pdf_header_at_offset_500_is_pdf(self):
        result = self.scan(self.pdf_at(500))
        self.assertEqual(result.rc, 1, result.out + result.err)
        self.assertRegex(result.out, r"entry 2 matched in blob ")

    def test_g2_pdf_header_window_edges(self):
        self.assertEqual(MOD._blob_kind(b"x" * 1019 + b"%PDF-"), "pdf")
        self.assertIsNone(MOD._blob_kind(b"x" * 1020 + b"%PDF-"))

    @unittest.skipUnless(MOD.find_pdftotext(), "pdftotext not installed at a fixed path")
    def test_g2_pdf_header_at_offset_1030_is_not_pdf(self):
        blob = self.pdf_at(1030)
        self.assertIsNone(MOD._blob_kind(blob))
        result = self.scan(blob)
        self.assertEqual(result.rc, 0, result.out + result.err)

    @unittest.skipUnless(MOD.find_pdftotext(), "pdftotext not installed at a fixed path")
    def test_g2_pdf_bytes_are_scanned_too(self):
        blob = make_pdf("harmless words") + b"\n% " + E2.encode() + b"\n"
        result = self.scan(blob)
        self.assertEqual(result.rc, 1, result.out + result.err)
        self.assertRegex(result.out, r"entry 2 matched in blob ")

    @unittest.skipUnless(MOD.find_pdftotext(), "pdftotext not installed at a fixed path")
    def test_g2_pdf_that_pdftotext_rejects_is_dead(self):
        result = self.scan(b"%PDF-1.4\nnot a pdf at all, and no obj\n")
        self.assertEqual((result.rc, result.out), (2, ""))
        self.assertEqual(result.err, "barred-strings: DEAD pdftotext failed\n")

    @unittest.skipUnless(MOD.find_pdftotext(), "pdftotext not installed at a fixed path")
    def test_g2_refused_utf8_with_no_obj_word_is_read_as_text(self):
        result = self.scan(b"%PDF-1.4\nnot a pdf at all\n")
        self.assertEqual((result.rc, result.err), (0, ""), result.out)

    def in_process(self, blob):
        repo = self.init_repo()
        self.commit(repo, {"d.pdf": blob}, "first")
        entries = MOD.parse_list(lst(CANARY, E2))
        return MOD.scan_repo(repo, entries, "main", MOD.Report(False, False))

    def test_g2_pdf_with_no_pdftotext_is_dead(self):
        p1, p2 = os.path.join(self.tmp, "nope1"), os.path.join(self.tmp, "nope2")
        saved = MOD.PDFTOTEXT_PATHS
        self.addCleanup(setattr, MOD, "PDFTOTEXT_PATHS", saved)
        MOD.PDFTOTEXT_PATHS = (p1, p2)
        with self.assertRaises(MOD.Dead) as caught:
            self.in_process(make_pdf(E2))
        self.assertEqual(str(caught.exception), "pdftotext not found at %s, %s" % (p1, p2))

    @unittest.skipUnless(MOD.find_pdftotext(), "pdftotext not installed at a fixed path")
    def test_g2_pdf_temp_file_is_removed(self):
        saved = MOD.tempfile.tempdir
        self.addCleanup(setattr, MOD.tempfile, "tempdir", saved)
        MOD.tempfile.tempdir = self.aux
        self.in_process(make_pdf("harmless words"))
        self.assertEqual(os.listdir(self.aux), [])

    def test_g2_archive_in_an_old_commit_is_dead_even_if_deleted_later(self):
        repo = self.init_repo()
        self.commit(repo, {"a.gz": gzip.compress(b"harmless\n")}, "first")
        self.git(repo, "rm", "-q", "a.gz")
        self.git(repo, "commit", "-q", "-m", "second")
        result = self.run_cli(["repo", "--repo", repo], BLOB_LIST)
        self.assertEqual(result.rc, 2)
        self.assertEqual(result.err, "barred-strings: DEAD a blob is gzip data the scanner cannot read\n")

    def test_paths_mode_still_scans_an_archive_as_before(self):
        target = self.write("a.gz", gzip.compress(b"harmless\n"))
        result = self.run_cli(["paths", target], BLOB_LIST)
        self.assertIn(result.rc, (0, 1))
        self.assertNotIn("data the scanner cannot read", result.err)


def _decode_l0(data):
    return data.decode("utf-8", errors="replace")


class LinearRewriteTests(Base):
    def test_f1_anchored_rejoin_matches_the_old_expressions(self):
        compared = 0
        for text in corpus_a() + corpus_b():
            compared += 1
            for new, old in ((MOD._REJOIN_PLUS, OLD_REJOIN_PLUS), (MOD._REJOIN_PLAIN, OLD_REJOIN_PLAIN)):
                self.assertEqual(new.sub("", text), old.sub("", text),
                                 "after %d strings: %r" % (compared, text))
            for disabled in (frozenset(), frozenset(["rejoin_plus"])):
                got = MOD.build_form(text, "rejoined", disabled)
                with unittest.mock.patch.object(MOD, "_REJOIN_PLUS", OLD_REJOIN_PLUS), \
                        unittest.mock.patch.object(MOD, "_REJOIN_PLAIN", OLD_REJOIN_PLAIN):
                    want = MOD.build_form(text, "rejoined", disabled)
                self.assertEqual(got, want, "after %d strings: %r" % (compared, text))
        self.assertEqual(compared, 22000)

    def test_f2_linear_strip_matches_the_old_strip(self):
        compared = 0
        for text in corpus_c() + STRIP_FIXTURES:
            compared += 1
            self.assertEqual(MOD.strip_comments(text), old_strip_comments(text),
                             "after %d strings: %r" % (compared, text))
        self.assertEqual(compared, 5000 + len(STRIP_FIXTURES))

    def timed_cli(self, args, expect_rc=0):
        list_path = self.list_file(LIST3)
        cmd = [sys.executable, "-B", SCRIPT, "paths", "--list", list_path] + args
        started = time.time()
        try:
            proc = run_guarded(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE, env=clean_env(), timeout=30)
        except subprocess.TimeoutExpired:
            self.fail("scanner did not finish in 30 s")
        elapsed = time.time() - started
        out, err = proc.stdout.decode("utf-8", "replace"), proc.stderr.decode("utf-8", "replace")
        self.assertEqual(proc.returncode, expect_rc, out + err)
        self.assertLess(elapsed, 5.0)
        return out, err

    def timed_file(self, name, data, *opts, expect_rc=0):
        target = self.write(name, data)
        self.assertLessEqual(os.path.getsize(target), 1048576 + 4096)
        return self.timed_cli(list(opts) + [target], expect_rc)

    def test_t2a_one_huge_line_is_refused_fast(self):
        out, err = self.timed_file("dash.txt", b"-" * 1048576, expect_rc=2)
        self.assertEqual(err, "barred-strings: DEAD line over the 1000000-character limit (temporary) in a file\n")
        self.assertEqual(out, "")

    def test_t2b_runs_at_the_cap_are_fast(self):
        self.timed_file("dash.txt", b"-" * CAP)
        self.timed_file("dashsp.txt", b"- " * (CAP // 2))

    def test_t2f_a_line_one_under_the_cap_scans_clean(self):
        self.timed_file("dash.txt", b"-" * (CAP - 1))

    def test_t2g_a_term_at_the_end_of_a_line_one_under_the_cap_hits(self):
        text = "a" * (CAP - 1 - len("qzxw alpha") - 1) + " qzxw alpha"
        self.assertEqual(len(text), CAP - 1)
        target = self.write("a.txt", text)
        out, err = self.timed_cli([target], expect_rc=1)
        self.assertIn("entry 2 matched in ", out)
        first = [l for l in out.splitlines() if "entry 2 matched in " in l][0]
        self.assertTrue(first.endswith("a.txt:1"), first)
        self.assertNotIn("qzxw alpha", out)
        self.assertNotIn("qzxw alpha", err)

    def test_t2h_adversarial_lines_one_under_the_cap_are_fast(self):
        lines = (
            (("a" + "\u0301" * 9) * 100000)[:CAP - 1],
            (("qzxw alph\u200b") * 100000)[:CAP - 1],
            ("qzxw alph " * 100000)[:CAP - 1],
        )
        for n, line in enumerate(lines):
            self.assertEqual(len(line), CAP - 1)
            self.timed_cli([self.write("adv%d.txt" % n, line)])

    def test_line_cap_is_one_million(self):
        self.assertEqual(MOD.LINE_CAP, 1000000)

    def test_t2c_many_short_lines_are_fast(self):
        self.timed_file("dash.txt", b"-\n" * 524288)
        self.timed_file("u2010.txt", ("\u2010\n" * 262144).encode("utf-8"))

    def test_t2e_many_long_lines_are_fast(self):
        self.timed_file("dash.txt", (b"-" * 9998 + b"x\n") * 105)
        self.timed_file("u2010.txt", ("\u2010" * 9998 + "x\n").encode("utf-8") * 35)
        self.timed_file("dashsp.txt", (b"- " * 4999 + b"x\n") * 105)

    def test_t3b_many_unclosed_openers_on_short_lines_are_fast(self):
        self.timed_file("open.txt", b"/* \n" * 262144, "--strip-comments")

    def test_t3c_many_unclosed_openers_on_long_lines_are_fast(self):
        self.timed_file("open.txt", (b"/* " * 3333 + b"\n") * 105, "--strip-comments")

    def test_t2b_plain_rejoin_is_fast(self):
        code = (
            "import importlib.util, sys\n"
            "spec = importlib.util.spec_from_file_location('m', sys.argv[1])\n"
            "mod = importlib.util.module_from_spec(spec)\n"
            "spec.loader.exec_module(mod)\n"
            "mod.build_form('-' * 1048576, 'rejoined', frozenset(['rejoin_plus']))\n"
        )
        started = time.time()
        try:
            proc = run_guarded([sys.executable, "-B", "-c", code, SCRIPT],
                                  stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE, timeout=30)
        except subprocess.TimeoutExpired:
            self.fail("build_form did not finish in 30 s")
        elapsed = time.time() - started
        self.assertEqual(proc.returncode, 0, proc.stderr.decode())
        self.assertLess(elapsed, 5.0)


# ------------------------------------------------ the temporary line cap

LONG_REASON = "barred-strings: DEAD line over the 1000000-character limit (temporary) in %s\n"


class LineCapListTests(Base):
    def test_list_line_over_the_cap_is_refused_at_its_line(self):
        data = lst(CANARY, "a" * (CAP + 1))
        with self.assertRaises(MOD.ListError) as caught:
            MOD.parse_list(data)
        self.assertEqual((caught.exception.rule, caught.exception.line), ("R-LONG", 2))
        result = self.run_cli(["check-list"], data)
        self.assertEqual(result.err, "barred-strings: DEAD list: R-LONG at list line 2\n")
        self.assertEqual((result.rc, result.out), (2, ""))

    def test_list_line_of_exactly_the_cap_is_ok(self):
        entries = MOD.parse_list(lst(CANARY, "a" * CAP))
        self.assertEqual(len(entries), 2)
        self.assertEqual(self.run_cli(["check-list"], lst(CANARY, "a" * CAP)).rc, 0)

    def test_list_cap_ci_form_has_no_line_number(self):
        result = self.run_cli(["check-list"], lst(CANARY, "a" * (CAP + 1)), ci=True, inproc=True)
        self.assertEqual((result.rc, result.err), (2, "barred-strings: DEAD list: R-LONG\n"))

    def test_list_cap_applies_in_every_mode(self):
        target = self.write("a.txt", "nothing\n")
        result = self.run_cli(["paths", target], lst(CANARY, "a" * (CAP + 1)))
        self.assertEqual((result.rc, result.err), (2, "barred-strings: DEAD list: R-LONG at list line 2\n"))

    def test_list_cap_counts_a_crlf_list_without_the_break(self):
        self.assertEqual(len(MOD.parse_list(lst(CANARY, "a" * CAP, nl="\r\n"))), 2)
        with self.assertRaises(MOD.ListError):
            MOD.parse_list(lst(CANARY, "a" * (CAP + 1), nl="\r\n"))

    def test_list_cap_runs_after_r_ctrl_and_reports_the_first_long_line(self):
        data = lst(CANARY, "a" * (CAP + 1), "b" * (CAP + 2))
        with self.assertRaises(MOD.ListError) as caught:
            MOD.parse_list(data)
        self.assertEqual(caught.exception.line, 2)
        both = lst(CANARY, "a" * (CAP + 1), "q\x00")
        with self.assertRaises(MOD.ListError) as caught:
            MOD.parse_list(both)
        self.assertEqual(caught.exception.rule, "R-CTRL")


class LineCapInputTests(Base):
    ENTRY = "qzxwab"

    def scan(self, target, *opts, data=None):
        return self.run_cli(["paths"] + list(opts) + [target], data or lst(CANARY, self.ENTRY))

    def test_line_of_exactly_the_cap_with_the_entry_at_its_end_is_a_hit(self):
        target = self.write("a.txt", "a" * (CAP - len(self.ENTRY)) + self.ENTRY)
        result = self.scan(target)
        self.assertEqual(result.rc, 1, result.out + result.err)
        self.assertEqual(result.out.splitlines()[0], "entry 2 matched in %s:1" % target)
        self.assertEqual(len(result.out.splitlines()), 2)

    def test_entry_crossing_the_cap_is_refused_not_truncated(self):
        line = "a" * (CAP + 1 - len(self.ENTRY)) + self.ENTRY
        self.assertEqual(len(line), CAP + 1)
        self.assertEqual(line.index(self.ENTRY) + 1, CAP - 4)
        result = self.scan(self.write("a.txt", line))
        self.assertEqual(result.rc, 2)
        self.assertEqual(result.err, LONG_REASON % "a file")
        self.assertNotIn("entry", result.out)

    def test_long_line_without_an_entry_is_refused_not_skipped(self):
        result = self.scan(self.write("a.txt", "a" * (CAP + 1)))
        self.assertEqual((result.rc, result.err), (2, LONG_REASON % "a file"))

    def test_long_line_after_a_hit_in_another_file_prints_no_hit(self):
        self.write("a.txt", "qzxwab\n")
        self.write("b.txt", "a" * (CAP + 1))
        result = self.scan(self.tmp)
        self.assertEqual((result.rc, result.out, result.err), (2, "", LONG_REASON % "a file"))

    def test_porcelain_dead_line_carries_only_the_reason(self):
        result = self.scan(self.write("a.txt", "a" * (CAP + 1)), "--porcelain")
        self.assertEqual(result.rc, 2)
        self.assertEqual(result.out, "result\tdead\t0\tline over the 1000000-character limit (temporary) in a file\n")

    def test_lone_cr_is_a_line_break(self):
        target = self.write("a.txt", "a" * 6000 + "\r" + "a" * 6000)
        self.assertEqual(self.scan(target).rc, 0)
        crlf = self.write("b.txt", "a" * 6000 + "\r\n" + "a" * 6000)
        self.assertEqual(self.scan(crlf).rc, 0)
        lf = self.write("c.txt", "a" * 6000 + "\n" + "a" * 6000)
        self.assertEqual(self.scan(lf).rc, 0)
        joined = self.write("d.txt", "a" * (CAP + 1))
        self.assertEqual(self.scan(joined).rc, 2)

    def test_the_cap_is_counted_before_comment_stripping(self):
        target = self.write("a.txt", "/*" + " " * (CAP - 1) + "*/\n")
        result = self.scan(target, "--strip-comments")
        self.assertEqual((result.rc, result.err), (2, LONG_REASON % "a file"))

    def test_the_cap_counts_code_points_not_bytes(self):
        self.assertEqual(self.scan(self.write("a.txt", "\u2010" * CAP)).rc, 0)
        self.assertEqual(self.scan(self.write("b.txt", "\u2010" * (CAP + 1))).rc, 2)

    def test_names_over_the_cap_are_refused(self):
        with self.assertRaises(MOD.Dead) as caught:
            MOD.check_cap("a" * (CAP + 1), "a path name")
        self.assertEqual(str(caught.exception),
                         "line over the 1000000-character limit (temporary) in a path name")
        MOD.check_cap("a" * CAP, "a path name")

    def test_control_over_the_cap_is_refused(self):
        target = self.write("a.txt", "nothing\n")
        result = self.run_cli(["paths", "--control", "a" * (CAP + 1), target], lst(CANARY, self.ENTRY),
                              inproc=True)
        self.assertEqual((result.rc, result.err), (2, LONG_REASON % "a control"))

    def test_pdf_text_line_over_the_cap_is_refused(self):
        """A real PDF's text lines are wrapped to the page width by pdftotext,
        so a fake pdftotext is the only way to reach the cap on a PDF's text."""
        fake = os.path.join(self.tmp, "fake-pdftotext")

        def write_fake(n):
            with open(fake, "w") as handle:
                handle.write("#!/usr/bin/python3\nimport sys\n"
                             'sys.stdout.write("a" * %d + "\\n")\n' % n)
            os.chmod(fake, 0o755)

        saved = MOD.PDFTOTEXT_PATHS
        self.addCleanup(setattr, MOD, "PDFTOTEXT_PATHS", saved)
        MOD.PDFTOTEXT_PATHS = (fake,)
        pdf = self.write("doc.pdf", b"%PDF-1.4\n")
        write_fake(CAP + 1)
        with self.assertRaises(MOD.Dead) as caught:
            MOD._read_file(pdf, False)
        self.assertEqual(str(caught.exception),
                         "line over the 1000000-character limit (temporary) in a PDF's text")
        write_fake(CAP)
        text, _ = MOD._read_file(pdf, False)
        self.assertEqual(max(len(x) for x in text.split("\n")), CAP)


class LineCapRepoTests(Base):
    def scan(self, repo, *opts, **kw):
        return self.run_cli(["repo", "--repo", repo] + list(opts), lst(CANARY, "qzxwab"), **kw)

    def test_blob_with_a_long_line_is_refused(self):
        src = self.init_repo()
        self.commit(src, {"a.txt": "a" * (CAP + 1) + "\n"}, "first")
        result = self.scan(src)
        self.assertEqual((result.rc, result.out, result.err), (2, "", LONG_REASON % "a blob"))

    def test_commit_message_with_a_long_line_is_refused(self):
        src = self.init_repo()
        self.commit(src, {"a.txt": "plain\n"}, "a" * (CAP + 1))
        result = self.scan(src)
        self.assertEqual((result.rc, result.out, result.err), (2, "", LONG_REASON % "a commit"))

    def test_branch_name_over_the_cap_is_refused(self):
        src = self.init_repo()
        self.commit(src, {"a.txt": "plain\n"}, "first")
        result = self.scan(src, ci=True, extra_env={"GITHUB_REF_NAME": "a" * (CAP + 1)}, inproc=True)
        self.assertEqual((result.rc, result.err), (2, LONG_REASON % "the branch name"))

    def test_clean_repo_with_short_lines_is_clean(self):
        src = self.init_repo()
        self.commit(src, {"a.txt": "a" * CAP + "\n"}, "a" * CAP)
        self.assertEqual(self.scan(src).rc, 0)


# ------------------------------------------------------------- the allow list


class AllowListTests(Base):
    """Approvals: one entry in one blob or commit, from BARRED_ALLOW or BARRED_ALLOW_PATH."""

    E2 = "zebra quartz"
    E3 = "embergull"
    NOWHERE = "ab" * 20

    def data(self):
        return lst(CANARY, self.E2, self.E3)

    def repo(self, files=None, message="c", name="src"):
        repo = self.init_repo(name)
        sha = self.commit(repo, {"a.txt": "plain\n"} if files is None else files, message)
        return repo, sha

    def blob(self, repo, path):
        return self.git(repo, "rev-parse", "HEAD:" + path)

    def allow(self, *pairs):
        return "".join("%s\t%d\treviewed by hand\n" % pair for pair in pairs)

    def scan(self, repo, allow=None, *opts, **kw):
        extra = {} if allow is None else {"BARRED_ALLOW": allow}
        extra.update(kw.pop("env", {}))
        return self.run_cli(["repo", "--repo", repo] + list(opts), self.data(), extra_env=extra, **kw)

    def assert_run(self, result, rc, *lines):
        self.assertEqual((result.rc, result.out, result.err), (rc, "".join(l + "\n" for l in lines), ""))

    def assert_dead(self, result, reason):
        self.assertEqual((result.rc, result.out, result.err), (2, "", "barred-strings: DEAD " + reason + "\n"))

    def clean(self, blobs=1, paths=1, commits=1):
        return "barred-strings: clean (3 entries; %d blobs; %d paths; %d commits; branch checked)" % (
            blobs, paths, commits)

    def blob_hit(self, repo, number, path, commit):
        return "entry %d matched in blob %s (first seen at %s in %s)" % (
            number, self.blob(repo, path)[:12], path, commit[:12])

    def stale(self, number):
        return "barred-strings: allow line %d allowed nothing (stale)" % number

    HIT1 = "barred-strings: 1 hit(s); failing"
    STALE1 = "barred-strings: 1 stale allow line(s); failing"

    def test_approved_blob_hit_is_clean(self):
        repo, _ = self.repo({"a.txt": "see zebra quartz\n"})
        self.assert_run(self.scan(repo, self.allow((self.blob(repo, "a.txt"), 2))), 0, self.clean())

    def test_same_entry_in_a_second_blob_still_hits(self):
        repo, sha = self.repo({"a.txt": "zebra quartz one\n", "b.txt": "zebra quartz two\n"})
        self.assert_run(self.scan(repo, self.allow((self.blob(repo, "a.txt"), 2))), 1,
                        self.blob_hit(repo, 2, "b.txt", sha), self.HIT1)

    def test_second_entry_in_the_approved_blob_still_hits(self):
        repo, sha = self.repo({"a.txt": "zebra quartz and embergull\n"})
        self.assert_run(self.scan(repo, self.allow((self.blob(repo, "a.txt"), 3))), 1,
                        self.blob_hit(repo, 2, "a.txt", sha), self.HIT1)

    def test_approved_commit_message_hit_is_clean(self):
        repo, sha = self.repo(message="note: zebra quartz")
        self.assert_run(self.scan(repo, self.allow((sha, 2))), 0, self.clean())

    def test_a_file_name_hit_cannot_be_approved(self):
        repo, sha = self.repo({"zebra quartz.txt": "plain\n"})
        self.assert_run(self.scan(repo, self.allow((self.blob(repo, "zebra quartz.txt"), 2))), 1,
                        "entry 2 matched in a file name (first seen in %s)" % sha[:12],
                        self.stale(1), self.HIT1, self.STALE1)

    def test_a_branch_hit_cannot_be_approved(self):
        repo, sha = self.repo()
        self.git(repo, "checkout", "-q", "-b", "embergull-1")
        self.assert_run(self.scan(repo, self.allow((sha, 3))), 1,
                        "entry 3 matched in branch", self.stale(1), self.HIT1, self.STALE1)

    def test_a_stale_line_fails(self):
        repo, sha = self.repo()
        text = "# a note\n" + self.allow((self.NOWHERE, 2), ("cd" * 20, 3))
        self.assert_run(self.scan(repo, text), 1, self.stale(2), self.stale(3),
                        "barred-strings: 2 stale allow line(s); failing")
        hit, c = self.repo({"a.txt": "zebra quartz\n"}, name="hit")
        self.assert_run(self.scan(hit, self.allow((self.NOWHERE, 2))), 1,
                        self.blob_hit(hit, 2, "a.txt", c), self.stale(1), self.HIT1, self.STALE1)

    def malformed(self):
        good = self.NOWHERE
        shape = "is not three tab-separated fields"
        object_id = "names an object id that is not 40 lowercase hex characters"
        low = "names an entry number that is not a whole number from 2 up"
        past = "names an entry number past the end of the list"
        edge = "has an empty reason, or one that starts or ends with a space"
        ascii_only = "is not ASCII text"
        return [
            (shape, 1, "just words\n"),
            (shape, 3, "# c\n\n%s\t2\n" % good),
            (shape, 1, "%s\t2\tr\textra\n" % good),
            (object_id, 1, "%s\t2\tr\n" % ("AB" * 20)),
            (object_id, 2, "# c\n%s\t2\tr\n" % ("ab" * 19)),
            (low, 1, "%s\t0\tr\n" % good),
            (low, 1, "%s\t02\tr\n" % good),
            (low, 1, "%s\ttwo\tr\n" % good),
            (past, 1, "%s\t4\tr\n" % good),
            (past, 1, "%s\t%s\tr\n" % (good, "9" * 5000)),
            (edge, 1, "%s\t2\t\n" % good),
            (edge, 1, "%s\t2\t lead\n" % good),
            (edge, 1, "%s\t2\ttrail \n" % good),
            (ascii_only, 1, "%s\t2\tcafé\n" % good),
            (ascii_only, 2, "# c\n# café\n"),
            (ascii_only, 1, "%s\t2\tr\r\n" % good),
            (ascii_only, 1, "%s\t2\tbell\x01\n" % good),
            ("repeats line 2", 4, "# c\n%s\t2\tone\n\n%s\t2\ttwo\n" % (good, good)),
        ]

    def test_each_malformed_line_is_dead_with_its_number(self):
        repo, _ = self.repo()
        for reason, number, text in self.malformed():
            with self.subTest(reason=reason, number=number, text=text[:60]):
                self.assert_dead(self.scan(repo, text), "allow list: line %d %s" % (number, reason))

    def test_a_sha256_length_object_id_is_malformed(self):
        repo, _ = self.repo()
        self.assert_dead(self.scan(repo, "%s\t2\tr\n" % ("ab" * 32)),
                         "allow list: line 1 names an object id that is not 40 lowercase hex characters")

    def test_the_canary_cannot_be_approved(self):
        repo, _ = self.repo()
        self.assert_dead(self.scan(repo, self.allow((self.NOWHERE, 1))),
                         "allow list: line 1 names an entry number that is not a whole number from 2 up")

    def test_a_reason_using_a_barred_entry_is_refused(self):
        repo, _ = self.repo()
        self.assert_dead(self.scan(repo, "%s\t2\tcovers ZEBRA  quartz here\n" % self.NOWHERE),
                         "allow list: line 1 has a reason that uses a barred entry")

    def test_ci_output_names_no_line_or_object(self):
        repo, sha = self.repo({"a.txt": "zebra quartz one\n", "b.txt": "zebra quartz two\n"})
        self.assert_dead(self.scan(repo, "# c\njust words\n", ci=True), "the allow list is malformed")
        self.assert_run(self.scan(repo, self.allow((self.blob(repo, "a.txt"), 2)), ci=True), 1, self.HIT1)
        clean, _ = self.repo(name="clean")
        self.assert_run(self.scan(clean, self.allow((self.NOWHERE, 2)), ci=True), 1, self.STALE1)

    def allow_file(self, text="# nothing approved\n", name="allow.txt", base=None):
        return self.write(name, text, base or self.aux)

    def scan_file(self, repo, path, **kw):
        return self.scan(repo, env={"BARRED_ALLOW_PATH": path}, **kw)

    def test_an_allow_file_approves(self):
        repo, _ = self.repo({"a.txt": "see zebra quartz\n"})
        path = self.allow_file(self.allow((self.blob(repo, "a.txt"), 2)))
        self.assert_run(self.scan_file(repo, path), 0, self.clean())

    def test_allow_sources(self):
        repo, _ = self.repo()
        path = self.allow_file()
        self.assert_dead(self.scan_file(repo, path, ci=True), "allow file is not accepted in CI")
        self.assert_dead(self.scan(repo, "# x\n", env={"BARRED_ALLOW_PATH": path}), "more than one allow source")

    def test_an_allow_file_inside_the_repository_is_refused(self):
        repo, _ = self.repo()
        inside = self.allow_file(base=repo)
        self.assert_dead(self.scan_file(repo, inside), "the allow file sits inside the scanned tree")

    def case_variant(self, name):
        """(repo, a path to a file inside it spelled in another letter case)."""
        repo, _ = self.repo()
        inside = self.write(os.path.join("sub", name), "# x\n", repo)
        variant = os.path.join(self.tmp, "SRC", "sub", name)
        if not os.path.exists(variant):
            self.skipTest("the file system is case-sensitive")
        self.assertNotEqual(variant, inside)
        return repo, variant

    def test_an_allow_file_inside_by_another_letter_case_is_refused(self):
        repo, variant = self.case_variant("allow.txt")
        self.assert_dead(self.scan_file(repo, variant), "the allow file sits inside the scanned tree")

    def test_an_allow_path_that_is_not_a_regular_file_is_refused(self):
        repo, _ = self.repo()
        link = os.path.join(self.aux, "link.txt")
        os.symlink(self.allow_file(), link)
        for path in (link, self.aux, os.path.join(self.aux, "missing.txt")):
            with self.subTest(path=os.path.basename(path)):
                self.assert_dead(self.scan_file(repo, path), "allow file cannot be read")

    def test_a_hard_linked_allow_file_is_refused(self):
        repo, _ = self.repo()
        path = self.allow_file()
        os.link(path, os.path.join(self.aux, "second-name.txt"))
        self.assert_dead(self.scan_file(repo, path), "the allow file has more than one hard link")

    def test_unset_empty_and_comments_change_nothing(self):
        clean, _ = self.repo()
        hit, sha = self.repo({"a.txt": "see zebra quartz\n"}, name="hit")
        for env in ({}, {"BARRED_ALLOW": ""}, {"BARRED_ALLOW_PATH": ""}, {"BARRED_ALLOW": "# x\n\n \t\n"}):
            with self.subTest(env=env):
                self.assert_run(self.scan(clean, env=env), 0, self.clean())
                self.assert_run(self.scan(hit, env=env), 1, self.blob_hit(hit, 2, "a.txt", sha), self.HIT1)

    def test_paths_mode_and_check_list_ignore_the_allow_list(self):
        target = self.write("t.txt", "zebra quartz\n")
        base = self.run_cli(["paths", target], self.data())
        self.assertEqual(base.rc, 1)
        sha1 = hashlib.sha1(b"blob 13\x00zebra quartz\n").hexdigest()
        for env in ({"BARRED_ALLOW": self.allow((sha1, 2))}, {"BARRED_ALLOW": "just words\n"},
                    {"BARRED_ALLOW_PATH": os.path.join(self.aux, "missing.txt")}):
            with self.subTest(env=sorted(env)):
                got = self.run_cli(["paths", target], self.data(), extra_env=env)
                self.assertEqual((got.rc, got.out, got.err), (base.rc, base.out, base.err))
                self.assertEqual(self.run_cli(["check-list"], self.data(), extra_env=env).rc, 0)

    def test_porcelain_stale_records(self):
        repo, sha = self.repo({"a.txt": "zebra quartz\n"})
        text = self.allow((self.NOWHERE, 2))
        where = "blob %s (first seen at a.txt in %s)" % (self.blob(repo, "a.txt")[:12], sha[:12])
        self.assert_run(self.scan(repo, text, "--porcelain"), 1, "hit\t2\tblob\t%s\t0" % where, "stale\t1",
                        "result\thit\t3\t1 hit(s); 1 stale allow line(s)")
        clean, _ = self.repo(name="clean")
        self.assert_run(self.scan(clean, text, "--porcelain"), 1, "stale\t1",
                        "result\thit\t3\t0 hit(s); 1 stale allow line(s)")
        self.assert_run(self.scan(clean, text, "--porcelain", ci=True), 1,
                        "result\thit\t3\t0 hit(s); 1 stale allow line(s)")

    def test_an_approved_lenient_blob_and_the_lenient_line_order(self):
        repo, _ = self.repo({"a.bin": b"zebra quartz \xff\n"})
        lenient = "barred-strings: 1 blob(s) scanned in lenient mode (not UTF-8; invalid bytes replaced)"
        approve = self.allow((self.blob(repo, "a.bin"), 2))
        self.assert_run(self.scan(repo, approve), 0, UNREAD_LINE % 1, lenient, self.clean())
        self.assert_run(self.scan(repo, approve + self.allow((self.NOWHERE, 3))), 1,
                        self.stale(2), UNREAD_LINE % 1, lenient, self.STALE1)

    def test_an_allow_line_over_the_cap_is_dead(self):
        repo, _ = self.repo()
        path = self.allow_file("#" * (CAP + 1) + "\n")
        self.assert_dead(self.scan_file(repo, path),
                         "line over the %d-character limit (temporary) in the allow list" % CAP)

    def test_a_bad_allow_list_is_dead_before_any_hit(self):
        # the zip blob makes the scan itself DEAD, so this also shows the order: output
        # is cleared on any DEAD run, and only the reason says which came first
        repo, _ = self.repo({"a.txt": "zebra quartz\n", "b.zip": b"PK\x03\x04 not text\n"}, message="zebra quartz")
        self.assert_dead(self.scan(repo), "a blob is zip data the scanner cannot read")
        got = self.scan(repo, "just words\n")
        self.assertNotIn("entry ", got.out + got.err)
        self.assert_dead(got, "allow list: line 1 is not three tab-separated fields")

    def test_an_id_that_differs_in_the_last_character_approves_nothing(self):
        repo, sha = self.repo({"a.txt": "see zebra quartz\n"})
        blob = self.blob(repo, "a.txt")
        near = blob[:39] + ("0" if blob[39] != "0" else "1")
        self.assert_run(self.scan(repo, self.allow((near, 2))), 1,
                        self.blob_hit(repo, 2, "a.txt", sha), self.stale(1), self.HIT1, self.STALE1)

    def test_a_line_for_an_entry_the_object_does_not_hold_is_stale(self):
        repo, _ = self.repo({"a.txt": "see zebra quartz\n"})
        blob = self.blob(repo, "a.txt")
        self.assert_run(self.scan(repo, self.allow((blob, 2), (blob, 3))), 1, self.stale(2), self.STALE1)

    # -- the list file itself

    def test_a_hard_linked_list_file_is_refused(self):
        repo, _ = self.repo()
        path = self.list_file(self.data())
        args = (["repo", "--repo", repo, "--list", path], ["check-list", "--list", path])
        for argv in args:
            self.assertEqual(self.run_raw(argv).rc, 0, "control: one link is accepted")
        os.link(path, os.path.join(self.aux, "second-name.txt"))
        for argv in args:
            with self.subTest(mode=argv[0]):
                self.assert_dead(self.run_raw(argv), "the list file has more than one hard link")
        self.assert_dead(self.run_raw(["repo", "--repo", repo], clean_env({"BARRED_STRINGS_PATH": path})),
                         "the list file has more than one hard link")

    def test_a_list_file_inside_by_another_letter_case_is_refused(self):
        repo, variant = self.case_variant("list.txt")
        self.write(os.path.join("sub", "list.txt"), self.data(), repo)
        self.assert_dead(self.run_raw(["repo", "--repo", repo, "--list", variant]),
                         "the list file sits inside the scanned tree")


class WideAndPdfLow(Base):
    """The LOW steps: two more wide readings, and blobs read as text that look like a PDF."""

    def in_paths(self, blob, data):
        return self.run_cli(["paths", "--porcelain", self.write("wide.bin", blob)], data)

    def in_repo(self, blob, data, name="src"):
        repo = self.init_repo(name)
        self.commit(repo, {"f.bin": blob}, "first")
        return self.run_cli(["repo", "--repo", repo, "--porcelain"], data)

    def assert_entry_2(self, result, kind):
        self.assertEqual(result.rc, 1, result.out + result.err)
        self.assertTrue(any(line.startswith("hit\t2\t%s\t" % kind) for line in result.out.splitlines()), result.out)

    def test_1a_utf16_behind_a_plain_header_of_odd_length_hits(self):
        # The word opens the wide part: further in, the big-endian reading of the whole bytes already finds it.
        head = b"log head\n"
        self.assertEqual(len(head) % 2, 1)
        blob = head + "qzxw alpha end\r\n".encode("utf-16-le")
        self.assert_entry_2(self.in_paths(blob, LIST3), "file")
        self.assert_entry_2(self.in_repo(blob, LIST3), "blob")

    def test_1b_utf32_without_a_mark_hits_latin_words(self):
        for codec in ("utf-32-le", "utf-32-be"):
            with self.subTest(codec):
                blob = "note qzxw alpha end\n".encode(codec)
                self.assert_entry_2(self.in_paths(blob, LIST3), "file")
                self.assert_entry_2(self.in_repo(blob, LIST3, "src-" + codec), "blob")
                # an accented letter is one byte that is not UTF-8 once the NULs are gone
                self.assert_entry_2(self.in_paths(("note " + E3 + " end\n").encode(codec),
                                                  lst(CANARY, E3)), "file")

    def test_1c_marked_utf16_without_a_nul_hits_in_paths_mode(self):
        word = "\u043b\u0430\u043c\u043f\u0430"  # invented; no zero byte in UTF-16
        for mark, codec in ((b"\xff\xfe", "utf-16-le"), (b"\xfe\xff", "utf-16-be")):
            with self.subTest(codec):
                blob = mark + word.encode(codec)
                self.assertNotIn(b"\x00", blob)
                self.assert_entry_2(self.in_paths(blob, lst(CANARY, word)), "file")

    # UTF-8 source that spells the header inside the window, so it is taken for a PDF and pdftotext rejects it
    SOURCE = b'PDF = b"%PDF-1.4"  # note qzxw alpha\n'
    # The same with the word "obj", which the text rule leaves DEAD: only TEXT_NOT_PDF lets it through.
    LISTED_SOURCE = b'PDF = b"%PDF-1.4"  # an obj note qzxw alpha\n'

    def scan_listed(self, blob, listed=True):
        """Repo-scan one blob in this process, so TEXT_NOT_PDF can hold its id. Unlisted patches nothing."""
        repo = self.init_repo()
        self.commit(repo, {"f.py": blob}, "first")
        patched = contextlib.nullcontext()
        if listed:
            ids = frozenset((self.git(repo, "rev-parse", "HEAD:f.py"),))
            patched = unittest.mock.patch.object(MOD, "TEXT_NOT_PDF", ids)
        with patched:
            return self.run_cli(["repo", "--repo", repo, "--porcelain"], LIST3, inproc=True)

    def assert_pdftotext_dead(self, result):
        self.assertEqual((result.rc, result.err), (2, "barred-strings: DEAD pdftotext failed\n"), result.out)

    @unittest.skipUnless(MOD.find_pdftotext(), "pdftotext not installed at a fixed path")
    def test_3a_a_listed_text_blob_finishes_and_still_hits(self):
        self.assert_entry_2(self.scan_listed(self.LISTED_SOURCE), "blob")

    @unittest.skipUnless(MOD.find_pdftotext(), "pdftotext not installed at a fixed path")
    def test_3b_the_same_blob_unlisted_is_dead(self):
        self.assert_pdftotext_dead(self.scan_listed(self.LISTED_SOURCE, listed=False))

    @unittest.skipUnless(MOD.find_pdftotext(), "pdftotext not installed at a fixed path")
    def test_3b_an_unlisted_blob_with_no_obj_word_is_read_as_text_and_hits(self):
        self.assert_entry_2(self.scan_listed(self.SOURCE, listed=False), "blob")

    @unittest.skipUnless(MOD.find_pdftotext(), "pdftotext not installed at a fixed path")
    def test_3c_a_listed_blob_that_is_not_utf8_is_dead(self):
        blob = b"%PDF-1.4\n\xff\xfe qzxw alpha\n"
        with self.assertRaises(UnicodeDecodeError):
            blob.decode("utf-8")
        self.assert_pdftotext_dead(self.scan_listed(blob))

    def test_3d_a_listed_blob_with_no_pdftotext_is_dead(self):
        with unittest.mock.patch.object(MOD, "find_pdftotext", return_value=None):
            result = self.scan_listed(self.SOURCE)
        self.assertEqual(result.rc, 2, result.out)
        self.assertIn("pdftotext not found", result.err)

    def test_3e_a_checked_history_blob_is_listed(self):
        # the id in full: the cases above patch the list, so none of them notices a row that is lost
        self.assertIn("7a02c644cdb3007f27fe543152a35c3bc5985744", MOD.TEXT_NOT_PDF)


class PdfTextRuleTests(Base):
    """A blob pdftotext refuses is text only when it is strict UTF-8 and has no word "obj".
    pdftotext is a stub here, so each verdict is the rule's and not the installed poppler's."""

    # prose that names the header; "objects" and "kobj" hold the three letters with a letter beside them
    CHANGELOG = (u"# Changelog\n\n"
                 u"- 1.2: a file is taken for a PDF when %PDF-1.4 is in its first bytes.\n"
                 u"- 1.1: counts objects and every kobj \u2014 caf\u00e9 build.\n").encode("utf-8")

    def setUp(self):
        super(PdfTextRuleTests, self).setUp()
        self.fake = self.write("fake-pdftotext", "#!/bin/sh\nexit 1\n", self.aux)
        os.chmod(self.fake, 0o755)
        for patch in (unittest.mock.patch.object(MOD, "PDFTOTEXT_PATHS", (self.fake,)),
                      unittest.mock.patch.dict(os.environ, {"HOME": self.aux})):  # no real git config
            patch.start()
            self.addCleanup(patch.stop)
        self.count = 0

    def repo_of(self, blob, name="notes.txt"):
        self.assertEqual(MOD._blob_kind(blob), "pdf")  # control: the blob does reach the PDF branch
        self.count += 1
        repo = self.init_repo("src%d" % self.count)
        self.commit(repo, {name: blob}, "first")
        return repo

    def scan(self, repo, *opts, **kw):
        return self.run_cli(["repo", "--repo", repo] + list(opts), LIST3, inproc=True, **kw)

    def assert_clean(self, result):
        self.assertEqual((result.rc, result.err), (0, ""), result.out)
        self.assertTrue(result.out.startswith("barred-strings: clean ("), result.out)

    def assert_dead(self, result, reason="pdftotext failed"):
        self.assertEqual((result.rc, result.out, result.err), (2, "", "barred-strings: DEAD %s\n" % reason))

    def assert_utf8_dead(self, blob, name="notes.txt"):
        blob.decode("utf-8")  # control: the refusal below is not for the encoding
        self.assert_dead(self.scan(self.repo_of(blob, name)))

    # -- text that is read
    def test_a_changelog_naming_the_header_passes_under_any_name(self):
        # Mutants: barred_strings._PDF_OBJECT_WORD without its lookahead ("objects"), or without its
        # lookbehind ("kobj").
        for name in ("CHANGELOG.md", "notes.txt", "doc.pdf"):
            with self.subTest(name):
                repo = self.repo_of(self.CHANGELOG, name)
                self.assert_clean(self.scan(repo))
                self.assert_clean(self.scan(repo, "--require-utf8"))

    def test_a_barred_word_in_that_changelog_is_still_found(self):
        result = self.scan(self.repo_of(self.CHANGELOG + b"- 1.0: qzxw alpha\n"), "--porcelain")
        self.assertEqual((result.rc, result.err), (1, ""), result.out)
        self.assertTrue(result.out.startswith("hit\t2\tblob\t"), result.out)

    def test_a_refused_text_blob_is_read_as_wide_text_too(self):
        # UTF-16 ASCII is valid UTF-8, so only the wide readings join its letters.
        blob = b"%PDF-1.4\n" + "qzxw alpha\n".encode("utf-16-le")
        blob.decode("utf-8")
        result = self.scan(self.repo_of(blob), "--porcelain")
        self.assertEqual((result.rc, result.err), (1, ""), result.out)
        self.assertTrue(result.out.startswith("hit\t2\tblob\t"), result.out)

    # -- what stays DEAD
    def test_a_pdf_under_a_txt_name_stays_dead(self):
        plain = make_pdf("harmless words")
        encrypted = plain.replace(
            b"/Root 1 0 R >>",
            b"/Root 1 0 R /Encrypt << /Filter /Standard /V 1 /R 2 /O <" + b"ab" * 32 + b"> /U <"
            + b"cd" * 32 + b"> /P -4 >> /ID [<00> <00>] >>")
        self.assertNotEqual(encrypted, plain)
        cut_off = plain[:plain.index(b"endstream")]
        for label, blob in (("ascii only", plain), ("cut off", cut_off), ("encrypted", encrypted)):
            with self.subTest(label):
                self.assertTrue(blob.isascii())
                self.assert_utf8_dead(blob)

    def test_obj_beside_a_digit_nul_cr_or_accented_letter_stays_dead(self):
        cases = {
            "digit before": b"1 0obj",
            "digit after": b"obj7",
            "nul": b"\x00obj\x00",
            "cr": b"x\robj\rx",
            "accented before": u"\u00e9obj".encode("utf-8"),
            "accented after": u"obj\u00e9".encode("utf-8"),
        }
        for label, body in cases.items():
            with self.subTest(label):
                self.assert_utf8_dead(b"%PDF-1.4\n" + body + b"\n")

    def test_bytes_that_are_not_utf8_stay_dead(self):
        for label, body in (("latin-1", b"caf\xe9"), ("binary", b"\xe2\xe3\xcf\xd3"),
                            ("surrogate", b"\xed\xa0\x80")):
            with self.subTest(label):
                blob = b"%PDF-1.4\n" + body + b"\n"
                with self.assertRaises(UnicodeDecodeError):
                    blob.decode("utf-8")
                self.assert_dead(self.scan(self.repo_of(blob)))

    def test_a_timeout_or_an_os_error_stays_dead(self):
        repo = self.repo_of(self.CHANGELOG)
        self.assert_clean(self.scan(repo))  # control: a plain refusal of this blob passes
        real = subprocess.run
        for error in (subprocess.TimeoutExpired("pdftotext", 120), OSError("exec")):
            def run(cmd, *args, **kw):
                if cmd[0] == self.fake:
                    raise error
                return real(cmd, *args, **kw)
            with self.subTest(type(error).__name__), unittest.mock.patch.object(MOD.subprocess, "run", run):
                self.assert_dead(self.scan(repo))

    def test_a_missing_pdftotext_stays_dead(self):
        repo = self.repo_of(self.CHANGELOG)
        missing = "pdftotext not found at " + self.fake
        real = subprocess.run

        def vanished(cmd, *args, **kw):
            if cmd[0] == self.fake:
                raise FileNotFoundError(cmd[0])
            return real(cmd, *args, **kw)

        with unittest.mock.patch.object(MOD.subprocess, "run", vanished):
            self.assert_dead(self.scan(repo), missing)
        os.unlink(self.fake)
        self.assert_dead(self.scan(repo), missing)

    # -- what the DEAD line names
    def test_the_dead_line_names_the_blob_only_under_require_utf8(self):
        repo = self.repo_of(b"%PDF-1.4\n1 0 obj\n", "doc.txt")
        blob = self.git(repo, "rev-parse", "HEAD:doc.txt")
        commit = self.git(repo, "rev-parse", "HEAD")
        self.assert_dead(self.scan(repo))
        self.assert_dead(self.scan(repo, "--require-utf8"),
                         "pdftotext failed: doc.txt (blob %s in commit %s)" % (blob[:12], commit[:12]))
        under_ci = self.scan(repo, "--require-utf8", ci=True)
        self.assert_dead(under_ci, "pdftotext failed: doc.txt")
        for object_id in (blob, commit):
            self.assertNotIn(object_id[:7], under_ci.err)

    def test_the_dead_line_never_prints_a_barred_path(self):
        repo = self.repo_of(b"%PDF-1.4\n1 0 obj\n", "qzxw alpha.txt")
        result = self.scan(repo, "--require-utf8")
        self.assertEqual((result.rc, result.out), (2, ""))
        self.assertTrue(result.err.startswith("barred-strings: DEAD pdftotext failed: a withheld path (blob "),
                        result.err)


if __name__ == "__main__":
    unittest.main()
