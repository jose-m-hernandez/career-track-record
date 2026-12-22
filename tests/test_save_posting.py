"""Tests for ``track-record save-posting`` (spec: docs/specs/save-posting.md, revision 6).

Rows T1 to T89 are the spec's test rows, one test each, named with the row id; every refusal
row has its control as its own passing test (the row named in its "Control for" column).
Tests named ``test_case_...`` cover a rule of section 4 that has no T row; tests named
``test_example_...`` are the spec's section 6 examples. The command is run in this process
through ``cli.main``. Nothing here opens a network connection: a block on the socket calls is
live in every test, and T1 and T11 prove it. All data is invented.

The module imports ``cli`` and ``keywords`` at the top and ``save_posting`` only inside the
tests that need its test hooks, so a missing module fails those tests and not the import.
"""

import ast
import contextlib
import errno
import hashlib
import io
import json
import os
import re
import shutil
import socket
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from career_track_record import cli, keywords  # noqa: E402

POSTING = "Care Manager at Example Clinic\nYou will plan care for clients.\n"
GOOD = "https://example.com/jobs/lead"
CAP = 1048576

WARN_QUERY = "This address may carry a login or an identifier."
WARN_PATH = "This address path may name a person."

R_USERINFO = ("address has userinfo; remove the sign-in details and the @ before the host, then "
              "run the command again")
R_SCHEME = "address is not https"
R_LENGTH = "address is longer than 2048 characters"
R_HIDDEN = "address holds a control, format or space character"
R_BACKSLASH = "address holds a backslash"
R_NOSLASH = "address has no // after https:"
R_NOHOST = "address has no host"
R_UNSUPPORTED = "address host is not supported"
R_ENCODED = "address host holds an encoded character"
R_HOST = "address host is not valid"
R_PORT = "address port is not valid"
R_PATH_AT = "address path holds an @"
R_PATH_ID = "address path holds an identifier"
R_NO_WRITE = "cannot write output"

TEMP_NAME = re.compile(r"\.save-posting-[0-9a-f]{16}\.tmp\Z")
TIME_FORM = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z\Z")
NETWORK_IMPORTS = ("socket", "ssl", "http", "urllib", "ftplib", "smtplib", "asyncio",
                   "subprocess", "xmlrpc", "telnetlib", "poplib", "imaplib")

# The sentences the guide must hold (spec section 5, P10); the exact words are fixed here.
GUIDE = os.path.join(ROOT, "docs", "guides", "save-posting.md")
GUIDE_SENTENCES = (
    "`--keep-path` stores the path of the address, and a path can name a person.",
    "The refusals on a kept path look for tokens and do not detect names.",
    "Sharing the sidecar file shares the address.",
    "A kept path segment of 20 or more characters made only of letters, digits, `+`, `=`, "
    "`-` and `_`, with at least one letter and one digit, such as a slug with a year, is "
    "refused; the refusal names the rule and never prints the segment, so drop that segment "
    "or keep the host only.",
)


class Blocked(Exception):
    """Raised by every blocked network call; deliberately not an OSError."""


def run(args):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = cli.main(["save-posting"] + list(args), environ={})
    return code, out.getvalue(), err.getvalue()


def sized_url(length):
    """An address of exactly ``length`` characters: short segments, as the spec's T7 says."""
    base = "https://example.com"
    url = base + "/a" * ((length - len(base)) // 2)
    return url + "a" * (length - len(url))


def host_of(lengths):
    return ".".join("a" * n for n in lengths)


def guide_missing(text):
    """The required sentences that are not in ``text`` (whitespace folded)."""
    folded = " ".join(text.split())
    return [s for s in GUIDE_SENTENCES if s not in folded]


class Base(unittest.TestCase):
    def setUp(self):
        self.attempts = []
        for target, name in ((socket.socket, "connect"), (socket.socket, "connect_ex"),
                             (socket.socket, "sendto"), (socket, "create_connection"),
                             (socket, "getaddrinfo"), (socket, "gethostbyname"),
                             (socket, "gethostbyname_ex")):
            patcher = mock.patch.object(target, name, self.blocked)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.file = os.path.join(self.tmp, "care-manager.txt")
        self.sidecar = self.file + ".meta.json"
        self.reset()

    def blocked(self, *args, **kwargs):
        self.attempts.append(1)
        raise Blocked()

    def reset(self):
        """Empty the folder and put the posting back, so each member of a loop starts clean."""
        for name in os.listdir(self.tmp):
            path = os.path.join(self.tmp, name)
            if os.path.isdir(path) and not os.path.islink(path):
                shutil.rmtree(path)
            else:
                os.remove(path)
        self.put(self.file, POSTING.encode("utf-8"))
        self.start = sorted(os.listdir(self.tmp))

    def put(self, path, data):
        with open(path, "wb") as handle:
            handle.write(data)

    def get(self, path):
        with open(path, "rb") as handle:
            return handle.read()

    def save(self, *args):
        return run([self.file] + list(args))

    def sidecar_json(self):
        return json.loads(self.get(self.sidecar).decode("utf-8"))

    def blob(self, result):
        """Everything a run put out: standard output, standard error and the sidecar's bytes."""
        code, out, err = result
        found = out + err
        if os.path.lexists(self.sidecar) and os.path.isfile(self.sidecar):
            found += self.get(self.sidecar).decode("utf-8", "replace")
        return found

    def ok(self, *args):
        """Run a call that must succeed; returns its standard error. Standard output is empty."""
        code, out, err = self.save(*args)
        self.assertEqual(code, 0, err)
        self.assertEqual(out, "")
        return err

    def stored(self, url, *flags):
        """Run ``--url url`` with flags on a clean folder; returns (source_url, stderr)."""
        self.reset()
        err = self.ok("--url", url, *flags)
        return self.sidecar_json()["source_url"], err

    def refused(self, args, reason=None, forbidden=()):
        """Exit 2, nothing on standard output, one line on standard error, nothing written."""
        code, out, err = self.save(*args)
        self.assertEqual(code, 2, err)
        self.assertEqual(out, "")
        self.assertEqual(len(err.splitlines()), 1, err)
        if reason is None:
            self.assertTrue(err.startswith("cannot run: "), err)
        else:
            self.assertEqual(err, "cannot run: %s\n" % reason)
        for text in forbidden:
            self.assertNotIn(text, err)
        self.assertEqual(sorted(os.listdir(self.tmp)), self.start)
        return err

    def refuses_url(self, url, reason, *flags, forbidden=()):
        self.reset()
        return self.refused(["--url", url] + list(flags), reason, forbidden)

    def lines(self, err):
        return err.splitlines()

    def stop_midway(self):
        """Run the command with the write stopped after part of the content is in the
        temporary file; returns the name of the leftover."""
        from career_track_record import save_posting
        fired = []

        def stop(fd, content):
            os.write(fd, content[:len(content) // 2])
            os.close(fd)
            fired.append(len(content))
            raise Stopped()

        with mock.patch.object(save_posting, "_write_temp", stop):
            with self.assertRaises(Stopped):
                self.save()
        self.assertEqual(len(fired), 1, "the stop did not fire")
        leftovers = [n for n in os.listdir(self.tmp) if n.startswith(".save-posting-")]
        self.assertEqual(len(leftovers), 1)
        self.assertFalse(os.path.lexists(self.sidecar))
        self.assertLess(len(self.get(os.path.join(self.tmp, leftovers[0]))), fired[0])
        return leftovers[0]


# ----------------------------------------------------------------- T1 to T13


class RowsT1ToT13(Base):
    def test_T1_a_valid_call_makes_no_network_call(self):
        self.ok()
        self.assertTrue(os.path.isfile(self.sidecar))
        self.reset()
        self.ok("--url", GOOD)
        self.assertEqual(self.attempts, [], "a network call was attempted")
        from career_track_record import save_posting
        with open(save_posting.__file__, encoding="utf-8") as handle:
            tree = ast.parse(handle.read())
        imported = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported.update(a.name.split(".")[0] for a in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported.add(node.module.split(".")[0])
        self.assertEqual(sorted(imported.intersection(NETWORK_IMPORTS)), [])

    def test_T2_userinfo_is_refused(self):
        self.refuses_url("https://name:secret@example.com/jobs/lead", R_USERINFO,
                         forbidden=("name", "secret"))

    def test_T3_a_plain_address_stores_host_and_says_it_dropped_the_path(self):
        source, err = self.stored(GOOD)
        self.assertEqual(source, "https://example.com")
        self.assertEqual(err, "dropped path\n")
        self.assertRegex(self.sidecar_json()["fetched_at"], TIME_FORM)

    def test_T4_http_is_refused(self):
        self.refuses_url("http://example.com/jobs/lead", R_SCHEME)

    def test_T5_https_is_accepted(self):
        self.assertEqual(self.stored(GOOD)[0], "https://example.com")

    def test_T6_other_schemes_are_refused(self):
        for url in ("file:///jobs/lead", "javascript:alert(1)", "data:text/plain,x"):
            with self.subTest(url):
                self.refuses_url(url, R_SCHEME)

    def test_T7_an_address_of_2049_characters_is_refused(self):
        self.assertEqual(len(sized_url(2049)), 2049)
        self.refuses_url(sized_url(2049), R_LENGTH)

    def test_T8_an_address_of_2048_characters_is_accepted(self):
        self.assertEqual(len(sized_url(2048)), 2048)
        self.assertEqual(self.stored(sized_url(2048))[0], "https://example.com")

    def test_T9_query_and_fragment_are_dropped_and_counted(self):
        self.reset()
        code, out, err = self.save("--url", "https://example.com/jobs/lead?id=7#top")
        self.assertEqual(code, 0, err)
        self.assertEqual(self.sidecar_json()["source_url"], "https://example.com")
        self.assertEqual(self.lines(err),
                         ["dropped path", "dropped query: 1 parameter", "dropped fragment"])
        # The row's searched set: standard output, standard error and the stored source_url
        # value (the sidecar's fixed text holds the letters "id" in other words); "id=7" is
        # searched for in the whole sidecar too.
        for where in (out, err, self.sidecar_json()["source_url"]):
            self.assertNotIn("id", where)
        self.assertNotIn("id=7", self.blob((code, out, err)))

    def test_T10_keep_path_and_keep_query_keep_both_and_warn_once_per_run(self):
        url = "https://example.com/jobs/lead?id=7#top"
        for attempt in (1, 2):
            with self.subTest(run=attempt):
                self.reset()
                err = self.ok("--url", url, "--keep-path", "--keep-query")
                self.assertEqual(self.sidecar_json()["source_url"], url)
                self.assertEqual(self.lines(err), [WARN_QUERY, WARN_PATH])

    def test_T11_the_network_block_is_live(self):
        with self.assertRaises(Blocked):
            socket.create_connection(("example.com", 443))
        with self.assertRaises(Blocked):
            socket.socket(socket.AF_INET, socket.SOCK_STREAM).connect(("127.0.0.1", 9))
        self.assertEqual(len(self.attempts), 2)
        self.ok("--url", GOOD)
        self.assertEqual(len(self.attempts), 2, "the command made a network call")
        self.assertTrue(os.path.isfile(self.sidecar))

    def test_T12_a_bare_token_in_the_query_is_dropped_and_never_printed(self):
        self.reset()
        result = self.save("--url", "https://example.com/?q7Zk3x9Lm2")
        self.assertEqual(result[0], 0)
        self.assertEqual(self.sidecar_json()["source_url"], "https://example.com")
        self.assertEqual(result[2], "dropped query: 1 parameter\n")
        self.assertNotIn("q7Zk3x9Lm2", self.blob(result))

    def test_T13_the_same_token_is_found_when_the_query_is_kept(self):
        self.reset()
        result = self.save("--url", "https://example.com/?q7Zk3x9Lm2", "--keep-path",
                           "--keep-query")
        self.assertEqual(result[0], 0)
        self.assertIn("q7Zk3x9Lm2", self.blob(result))


# ---------------------------------------------------------------- T14 to T22


class RowsT14ToT22(Base):
    def hidden(self, char, label):
        url = "https://example.com/jobs/le" + char + "ad"
        err = self.refuses_url(url, R_HIDDEN, forbidden=(char,))
        self.assertNotIn(label, err)

    def test_T14_a_control_character_is_refused(self):
        self.hidden(chr(0x07), "U+0007")

    def test_T15_the_plain_address_is_accepted(self):
        self.assertEqual(self.stored(GOOD)[0], "https://example.com")

    def test_T16_a_zero_width_space_is_refused(self):
        self.hidden(chr(0x200B), "U+200B")

    def test_T17_a_right_to_left_override_is_refused(self):
        self.hidden(chr(0x202E), "U+202E")

    def test_T18_a_no_break_space_is_refused(self):
        self.hidden(chr(0x00A0), "U+00A0")

    def test_T19_line_and_paragraph_separators_are_refused(self):
        self.hidden(chr(0x2028), "U+2028")
        self.hidden(chr(0x2029), "U+2029")

    def test_T20_user_without_password_is_refused(self):
        self.refuses_url("https://user@example.com/jobs/lead", R_USERINFO,
                         forbidden=("user@",))

    def test_T21_empty_userinfo_is_refused(self):
        self.refuses_url("https://@example.com/jobs/lead", R_USERINFO)

    def test_T22_an_at_sign_in_the_query_is_not_userinfo(self):
        source, err = self.stored("https://example.com/jobs/lead?contact=a@b")
        self.assertEqual(source, "https://example.com")
        self.assertEqual(self.lines(err), ["dropped path", "dropped query: 1 parameter"])


# ---------------------------------------------------------------- T23 to T28


class RowsT23ToT28(Base):
    def test_T23_a_symbolic_link_at_the_sidecar_path_is_refused(self):
        target = os.path.join(self.tmp, "other.json")
        self.put(target, b'{"invented": true}')
        os.symlink("other.json", self.sidecar)
        self.start = sorted(os.listdir(self.tmp))
        self.refused([])
        self.assertEqual(self.get(target), b'{"invented": true}')
        self.assertTrue(os.path.islink(self.sidecar))

    def test_T24_nothing_at_the_sidecar_path_writes_it(self):
        self.ok()
        self.assertTrue(os.path.isfile(self.sidecar))

    def test_T25_a_file_one_byte_over_the_cap_is_refused(self):
        self.put(self.file, b"a" * (CAP + 1))
        self.start = sorted(os.listdir(self.tmp))
        self.refused([])

    def test_T26_a_file_of_exactly_the_cap_is_accepted(self):
        self.put(self.file, b"a" * CAP)
        self.ok()
        self.assertEqual(self.sidecar_json()["bytes"], CAP)

    def test_T27_percent_escapes_are_counted_as_typed(self):
        url = "https://example.com/" + "%41" * 676 + "a"
        self.assertEqual(len(url), 2049)
        self.refuses_url(url, R_LENGTH)

    def test_T28_the_same_shape_at_2048_characters_is_accepted(self):
        url = "https://example.com/" + "%41" * 676
        self.assertEqual(len(url), 2048)
        self.assertEqual(self.stored(url)[0], "https://example.com")


# ---------------------------------------------------------------- T29 to T43


class RowsT29ToT43(Base):
    def test_T29_a_backslash_is_refused(self):
        self.refuses_url("https://example.com\\jobs\\lead", R_BACKSLASH)

    def test_T30_one_slash_or_none_after_the_scheme_is_refused(self):
        for url in ("https:/example.com/jobs/lead", "https:example.com/jobs/lead"):
            with self.subTest(url):
                self.refuses_url(url, R_NOSLASH)

    def test_T31_no_host_is_refused(self):
        self.refuses_url("https:///jobs/lead", R_NOHOST)

    def test_T32_the_scheme_is_stored_in_lower_case(self):
        source, err = self.stored("HTTPS://example.com/jobs/lead", "--keep-path")
        self.assertEqual(source, "https://example.com/jobs/lead")
        self.assertEqual(err, WARN_PATH + "\n")

    def test_T33_an_encoded_at_sign_in_the_authority_is_userinfo(self):
        self.refuses_url("https://example.com%40host.example/jobs/lead", R_USERINFO)

    def test_T34_an_encoded_character_in_the_host_is_refused(self):
        self.refuses_url("https://ex%61mple.com/jobs/lead", R_ENCODED)

    def test_T35_a_bracketed_host_is_refused(self):
        self.refuses_url("https://[::1]/jobs/lead", R_UNSUPPORTED)

    def test_T36_port_zero_is_refused(self):
        self.refuses_url("https://example.com:0/jobs/lead", R_PORT)

    def test_T37_a_non_default_port_is_kept_as_written(self):
        self.assertEqual(self.stored("https://example.com:8443/jobs/lead")[0],
                         "https://example.com:8443")

    def test_T38_the_default_port_is_dropped(self):
        self.assertEqual(self.stored("https://example.com:443/jobs/lead")[0],
                         "https://example.com")

    def test_T39_an_empty_port_is_refused(self):
        self.refuses_url("https://example.com:/jobs/lead", R_PORT)

    def test_T40_a_port_with_a_letter_is_refused(self):
        self.refuses_url("https://example.com:80a/jobs/lead", R_PORT)

    def test_T41_a_port_above_65535_is_refused(self):
        self.refuses_url("https://example.com:65536/jobs/lead", R_PORT)

    def test_T42_port_65535_is_accepted(self):
        self.assertEqual(self.stored("https://example.com:65535/jobs/lead")[0],
                         "https://example.com:65535")

    def test_T43_a_non_ascii_host_is_stored_as_punycode_and_both_forms_are_shown(self):
        typed = "b" + chr(0xFC) + "cher.example"
        source, err = self.stored("https://" + typed + "/jobs/lead")
        self.assertEqual(source, "https://xn--bcher-kva.example")
        self.assertIn("host stored as xn--bcher-kva.example (typed as %s)" % typed,
                      self.lines(err))
        self.assertNotIn(typed.encode("utf-8"), self.get(self.sidecar))
        # control: an ASCII host prints no such line (T3)
        self.assertNotIn("host stored as", self.stored(GOOD)[1])


# ---------------------------------------------------------------- T44 to T51


class RowsT44ToT51(Base):
    def test_T44_an_encoded_line_feed_is_refused(self):
        err = self.refuses_url("https://example.com/jobs/le%0Aad", R_HIDDEN)
        self.assertNotIn("\n", err[:-1])

    def test_T45_an_encoded_zero_width_space_is_refused(self):
        self.refuses_url("https://example.com/jobs/le%E2%80%8Bad", R_HIDDEN)

    def test_T46_a_hidden_character_in_the_dropped_query_is_refused(self):
        self.refuses_url("https://example.com/jobs/lead?x=%C2%A0", R_HIDDEN)

    def test_T47_listed_tracking_names_are_counted_and_only_the_list_entries_print(self):
        self.reset()
        result = self.save("--url", "https://example.com/?utm_source=news&ref=a&id=7")
        code, out, err = result
        self.assertEqual(code, 0, err)
        self.assertEqual(err, "dropped query: 3 parameters (tracking: utm_*, ref)\n")
        stored = self.sidecar_json()["source_url"]
        self.assertNotIn("news", self.blob(result))
        # "source", "id" and "7" occur in the sidecar's own fixed text and hashes: the row
        # searches standard output, standard error and the stored source_url value for them.
        for text in ("source", "id", "7"):
            for where in (out, err, stored):
                self.assertNotIn(text, where)

    def test_T48_a_token_used_as_a_name_is_dropped_and_never_printed(self):
        self.reset()
        result = self.save("--url", "https://example.com/?Zk3x9Lm2Qp=1")
        self.assertEqual(result[0], 0)
        self.assertEqual(result[2], "dropped query: 1 parameter\n")
        self.assertNotIn("Zk3x9Lm2Qp", self.blob(result))

    def test_T49_the_same_token_is_found_when_the_query_is_kept(self):
        self.reset()
        result = self.save("--url", "https://example.com/?Zk3x9Lm2Qp=1", "--keep-path",
                           "--keep-query")
        self.assertEqual(result[0], 0)
        self.assertIn("Zk3x9Lm2Qp", self.blob(result))

    def test_T50_a_token_after_a_listed_prefix_prints_only_the_list_entry(self):
        self.reset()
        result = self.save("--url", "https://example.com/?utm_Zk3x9Lm2=1")
        self.assertEqual(result[0], 0)
        self.assertEqual(result[2], "dropped query: 1 parameter (tracking: utm_*)\n")
        self.assertNotIn("Zk3x9Lm2", self.blob(result))

    def test_T51_the_same_token_is_found_when_the_query_is_kept(self):
        self.reset()
        result = self.save("--url", "https://example.com/?utm_Zk3x9Lm2=1", "--keep-path",
                           "--keep-query")
        self.assertEqual(result[0], 0)
        self.assertIn("Zk3x9Lm2", self.blob(result))


# ---------------------------------------------------------------- T52 to T66


class RowsT52ToT66(Base):
    def test_T52_keep_query_without_keep_path_is_refused(self):
        self.refuses_url("https://example.com/jobs/lead?id=7", None, "--keep-query")

    def test_T53_keep_path_without_url_is_refused(self):
        self.refused(["--keep-path"])

    def test_T54_keep_path_stores_the_path_and_warns_once(self):
        source, err = self.stored(GOOD, "--keep-path")
        self.assertEqual(source, "https://example.com/jobs/lead")
        self.assertEqual(err, WARN_PATH + "\n")
        self.assertNotIn(WARN_PATH, self.stored(GOOD)[1])

    def test_T55_path_parameters_are_dropped_and_counted(self):
        self.reset()
        result = self.save("--url", "https://example.com/jobs;jsessionid=Ab3xK9/lead;v=2",
                           "--keep-path")
        self.assertEqual(result[0], 0)
        self.assertEqual(self.sidecar_json()["source_url"], "https://example.com/jobs/lead")
        self.assertEqual(result[2], "dropped path parameters: 2\n" + WARN_PATH + "\n")
        for text in ("jsessionid", "Ab3xK9", "v=2"):
            self.assertNotIn(text, self.blob(result))

    def test_T56_a_segment_without_a_semicolon_is_kept(self):
        self.reset()
        result = self.save("--url", "https://example.com/jobs/Ab3xK9/lead", "--keep-path")
        self.assertEqual(result[0], 0)
        self.assertIn("Ab3xK9", self.blob(result))
        self.assertNotIn("dropped path parameters", result[2])

    def test_T57_an_at_sign_in_a_kept_path_is_refused(self):
        self.refuses_url("https://example.com/people/alex@example.com", R_PATH_AT,
                         "--keep-path", forbidden=("alex", "example.com"))

    def test_T58_none_of_the_token_addresses_is_refused_without_keep_path(self):
        for url in TOKEN_ADDRESSES:
            with self.subTest(url):
                self.assertEqual(self.stored(url)[0], "https://example.com")

    def test_T59_an_encoded_at_sign_in_a_kept_path_is_refused(self):
        self.refuses_url("https://example.com/people/alex%40example.com", R_PATH_AT,
                         "--keep-path", forbidden=("alex", "%40"))

    def test_T60_a_uuid_shaped_segment_is_refused(self):
        segment = "123e4567-e89b-12d3-a456-426614174000"
        self.refuses_url("https://example.com/jobs/" + segment, R_PATH_ID, "--keep-path",
                         forbidden=(segment,))

    def test_T61_a_long_hexadecimal_segment_is_refused(self):
        segment = "da39a3ee5e6b4b0d3255bfef95601890afd80709"
        self.refuses_url("https://example.com/files/" + segment, R_PATH_ID, "--keep-path",
                         forbidden=(segment,))

    def test_T62_a_base64_segment_is_refused(self):
        segment = "Qm9iQWxpY2VTZWNyZXQx2Zz9"
        self.refuses_url("https://example.com/s/" + segment, R_PATH_ID, "--keep-path",
                         forbidden=(segment,))

    def test_T63_a_base64_segment_with_an_encoded_letter_is_refused(self):
        self.refuses_url("https://example.com/s/%51m9iQWxpY2VTZWNyZXQx2Zz9", R_PATH_ID,
                         "--keep-path", forbidden=("m9iQWxpY2VTZWNyZXQx2Zz9",))

    def test_T64_ordinary_paths_pass_the_guard(self):
        for url in ("https://example.com/jobs/senior-customer-support-lead",
                    "https://example.com/files/da39a3ee5e6b4b0d325",
                    "https://example.com/s/abcdefghijklmnopqrstuvwxyz"):
            with self.subTest(url):
                self.assertEqual(self.stored(url, "--keep-path")[0], url)

    def test_T65_the_identifier_check_reads_the_path_that_would_be_stored(self):
        uuid = "123e4567-e89b-12d3-a456-426614174000"
        self.reset()
        result = self.save("--url", "https://example.com/jobs/lead;sid=" + uuid,
                           "--keep-path")
        self.assertEqual(result[0], 0)
        self.assertEqual(self.sidecar_json()["source_url"], "https://example.com/jobs/lead")
        self.assertEqual(result[2], "dropped path parameters: 1\n" + WARN_PATH + "\n")
        self.assertNotIn(uuid, self.blob(result))

    def test_T66_the_guide_holds_the_four_sentences(self):
        with open(GUIDE, encoding="utf-8") as handle:
            text = handle.read()
        self.assertEqual(guide_missing(text), [])
        for sentence in GUIDE_SENTENCES:
            with self.subTest(sentence[:30]):
                folded = " ".join(text.split())
                self.assertEqual(guide_missing(folded.replace(sentence, "")), [sentence])


TOKEN_ADDRESSES = (
    "https://example.com/people/alex@example.com",
    "https://example.com/people/alex%40example.com",
    "https://example.com/jobs/123e4567-e89b-12d3-a456-426614174000",
    "https://example.com/files/da39a3ee5e6b4b0d3255bfef95601890afd80709",
    "https://example.com/s/Qm9iQWxpY2VTZWNyZXQx2Zz9",
    "https://example.com/s/%51m9iQWxpY2VTZWNyZXQx2Zz9",
)


# ---------------------------------------------------------------- T67 to T78


class RowsT67ToT78(Base):
    def test_T67_the_host_is_stored_in_lower_case(self):
        self.assertEqual(self.stored("https://EXAMPLE.com/jobs/lead")[0],
                         "https://example.com")

    def test_notice_host_in_capitals_prints_no_stored_as_line(self):
        source, err = self.stored("https://EXAMPLE.com/jobs/lead")
        self.assertEqual(source, "https://example.com")
        self.assertNotIn("host stored as", err)

    def test_T68_a_second_colon_in_the_host_is_refused(self):
        self.refuses_url("https://a:b:443/jobs/lead", R_HOST, forbidden=("a:b",))

    def test_T69_other_characters_in_the_host_are_refused(self):
        for url in ("https://exa!mple.com/jobs/lead", "https://exa*mple.com/jobs/lead"):
            with self.subTest(url):
                self.refuses_url(url, R_HOST)

    def test_T70_a_non_ascii_host_that_fails_conversion_is_refused(self):
        err = self.refuses_url("https://b" + chr(0xFC) + "cher..example/jobs/lead",
                               R_UNSUPPORTED)
        self.assertNotIn("host stored as", err)

    def test_T71_arabic_indic_digits_in_a_port_are_refused(self):
        digits = chr(0x664) * 2 + chr(0x663)
        self.refuses_url("https://example.com:" + digits + "/jobs/lead", R_PORT)

    def test_T72_fullwidth_digits_in_a_port_are_refused(self):
        digits = chr(0xFF14) * 2 + chr(0xFF13)
        self.refuses_url("https://example.com:" + digits + "/jobs/lead", R_PORT)

    def test_T73_an_impossible_time_is_refused(self):
        self.refuses_url("https://example.com/", None, "--fetched-at", "2026-13-45T99:99:99Z")

    def test_T74_a_real_time_is_recorded_as_given(self):
        self.reset()
        self.ok("--url", "https://example.com/", "--fetched-at", "2026-12-19T09:30:00Z")
        self.assertEqual(self.sidecar_json()["fetched_at"], "2026-12-19T09:30:00Z")

    def test_T75_a_day_hour_or_second_that_does_not_exist_is_refused(self):
        for value in ("2026-02-30T10:00:00Z", "2026-12-19T24:00:00Z", "2026-12-19T09:30:60Z"):
            with self.subTest(value):
                self.refuses_url("https://example.com/", None, "--fetched-at", value)

    def test_T76_29_february_in_a_common_year_is_refused(self):
        self.refuses_url("https://example.com/", None, "--fetched-at", "2026-02-29T10:00:00Z")

    def test_T77_29_february_in_a_leap_year_is_accepted(self):
        self.reset()
        self.ok("--url", "https://example.com/", "--fetched-at", "2024-02-29T10:00:00Z")
        self.assertEqual(self.sidecar_json()["fetched_at"], "2024-02-29T10:00:00Z")

    def test_T78_fullwidth_digits_in_the_time_are_refused(self):
        value = "".join(chr(0xFF10 + int(c)) if c.isdigit() else c
                        for c in "2026-12-19T09:30:00Z")
        self.assertNotEqual(value, "2026-12-19T09:30:00Z")
        self.refuses_url("https://example.com/", None, "--fetched-at", value)


# ---------------------------------------------------------------- T79 to T89


class Stopped(BaseException):
    """Ends the run the way a kill does: no handler of the command may clean up after it."""


class RowsT79ToT89(Base):
    def test_T79_a_kill_mid_write_leaves_no_partial_sidecar(self):
        leftover = self.stop_midway()
        self.assertRegex(leftover, TEMP_NAME)
        self.ok()
        whole = self.sidecar_json()
        self.assertEqual(whole["sha256"], hashlib.sha256(POSTING.encode("utf-8")).hexdigest())

    def test_T80_a_link_planted_before_the_final_link_is_never_written_through(self):
        from career_track_record import save_posting
        target = os.path.join(self.tmp, "other.json")
        self.put(target, b'{"invented": true}')
        self.start = sorted(os.listdir(self.tmp) + ["care-manager.txt.meta.json"])
        real = os.link

        def plant_then_link(source, destination):
            os.symlink("other.json", destination)
            real(source, destination)

        with mock.patch.object(save_posting, "_link", plant_then_link):
            code, out, err = self.save()
        self.assertEqual((code, out), (2, ""))
        self.assertTrue(err.startswith("cannot run: ") and len(err.splitlines()) == 1, err)
        self.assertEqual(self.get(target), b'{"invented": true}')
        self.assertEqual(sorted(os.listdir(self.tmp)), self.start)
        self.assertTrue(os.path.islink(self.sidecar))

    def test_T81_the_read_is_bounded_to_the_cap_plus_one(self):
        from career_track_record import save_posting
        self.put(self.file, b"a" * (CAP + 5000))
        got = []
        real = save_posting._read

        def counted(handle, count):
            data = real(handle, count)
            got.append(len(data))
            return data

        with mock.patch.object(save_posting, "_size", lambda fd: 10), \
                mock.patch.object(save_posting, "_read", counted):
            code, out, err = self.save()
        self.assertEqual((code, out), (2, ""))
        self.assertTrue(err.startswith("cannot run: ") and len(err.splitlines()) == 1, err)
        self.assertTrue(got, "the read did not go through the bounded read")
        self.assertLessEqual(sum(got), CAP + 1)
        self.assertFalse(os.path.lexists(self.sidecar))

    def test_T82_a_kept_slug_with_a_year_is_refused(self):
        segment = "senior-engineer-2024-remote"
        self.refuses_url("https://example.com/jobs/" + segment, R_PATH_ID, "--keep-path",
                         forbidden=(segment,))

    def test_T83_the_same_slug_without_the_year_is_accepted(self):
        url = "https://example.com/jobs/senior-engineer-remote"
        self.assertEqual(self.stored(url, "--keep-path")[0], url)

    def test_T84_host_limits_refuse(self):
        hosts = ("a..b", "-a.example.com", "a-.example.com", "a" * 64 + ".example.com",
                 host_of((63, 63, 63, 62)), "example.com.")
        self.assertEqual(len(hosts[4]), 254)
        for host in hosts:
            with self.subTest(host[:30]):
                self.refuses_url("https://%s/jobs/lead" % host, R_HOST, forbidden=(host,))

    def test_T85_host_limits_pass_at_their_edge(self):
        hosts = ("a" * 63 + ".example.com", "a-b.example.com", host_of((63, 63, 63, 61)))
        self.assertEqual(len(hosts[2]), 253)
        for host in hosts:
            with self.subTest(host[:30]):
                self.assertEqual(self.stored("https://%s/jobs/lead" % host)[0],
                                 "https://" + host)

    def test_T86_a_port_with_a_leading_zero_is_refused(self):
        for port in ("0443", "08443"):
            with self.subTest(port):
                self.refuses_url("https://example.com:%s/jobs/lead" % port, R_PORT)

    def test_T87_no_hard_link_means_no_rename_and_the_placed_file_stays(self):
        from career_track_record import save_posting

        def place_then_fail(source, destination):
            self.put(destination, b"invented bytes")
            raise OSError(errno.ENOTSUP, "not supported")

        self.start = sorted(os.listdir(self.tmp) + ["care-manager.txt.meta.json"])
        with mock.patch.object(save_posting, "_link", place_then_fail):
            code, out, err = self.save()
        self.assertEqual((code, out), (2, ""))
        self.assertEqual(err, "cannot run: %s\n" % R_NO_WRITE)
        self.assertEqual(self.get(self.sidecar), b"invented bytes")
        self.assertEqual(sorted(os.listdir(self.tmp)), self.start)

    def keywords_on(self, folder):
        terms = os.path.join(self.terms, "terms.tsv")
        self.put(terms, b"family\tpattern\tnote\ncare\tcare\tmust-find\n")
        return keywords.run("demand", terms=keywords.load_terms(terms), postings=folder)

    def test_T88_the_leftover_name_is_never_read_by_keywords(self):
        self.terms = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.terms, True)
        leftover = self.stop_midway()
        self.assertRegex(leftover, TEMP_NAME)
        self.assertFalse(leftover.endswith(".txt") or leftover.endswith(".meta.json"))
        self.ok()
        self.assertEqual(self.keywords_on(self.tmp).exit_code, 0)

    def test_T89_the_same_leftover_under_a_txt_name_is_read_by_keywords(self):
        self.terms = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.terms, True)
        leftover = self.stop_midway()
        self.ok()
        self.assertEqual(self.keywords_on(self.tmp).exit_code, 0)
        renamed = os.path.join(self.tmp, leftover[:-len(".tmp")] + ".txt")
        shutil.copy(os.path.join(self.tmp, leftover), renamed)
        self.assertEqual(self.keywords_on(self.tmp).exit_code, 2)


# ------------------------------------------------------ T90 to T112 (as built, revision 7)

R_FILE = "the file is missing, is not a regular file or does not end in .txt"
R_UNREADABLE = "the file cannot be read"
R_BADFILE = "the file is not valid UTF-8 or holds only whitespace"
R_SIDECAR = "a sidecar is already there; remove it first to save again"
R_HEADED = "the file begins with source_url: and needs no sidecar"
R_NEEDS_URL = "--keep-path, --keep-query and --fetched-at need --url"
R_FORM = "--fetched-at is not a time in the form YYYY-MM-DDTHH:MM:SSZ"
R_URL_VALUE = "--url needs a value"
R_URL_TWICE = "--url given twice"
STAMP = "2026-12-19T09:30:00Z"


class RowsT90ToT112(Base):
    def one_line_without(self, other_name, expected_start="cannot run: "):
        """Exit 2, one line that begins ``cannot run: `` and holds no file name."""
        code, out, err = run([other_name])
        self.assertEqual((code, out), (2, ""))
        self.assertTrue(err.startswith(expected_start) and len(err.splitlines()) == 1, err)
        self.assertNotIn(os.path.basename(other_name), err)
        self.assertEqual(sorted(os.listdir(self.tmp)), self.start)

    def test_T90_a_missing_file_is_refused(self):
        os.remove(self.file)
        self.start = []
        self.refused([], R_FILE)

    def test_T91_a_folder_named_txt_is_refused(self):
        os.remove(self.file)
        os.mkdir(self.file)
        self.start = sorted(os.listdir(self.tmp))
        self.refused([], R_FILE)

    def test_T92_an_upper_case_extension_is_refused_without_the_name(self):
        other = os.path.join(self.tmp, "care-manager.TXT")
        self.put(other, POSTING.encode("utf-8"))
        self.start = sorted(os.listdir(self.tmp))
        self.one_line_without(other)

    def test_T93_a_symbolic_link_as_file_is_refused_without_the_name(self):
        link = os.path.join(self.tmp, "linked.txt")
        os.symlink("care-manager.txt", link)
        self.start = sorted(os.listdir(self.tmp))
        self.one_line_without(link)

    def test_T94_a_file_that_is_not_utf8_is_refused(self):
        self.put(self.file, b"Care Manager \xff\xfe at Example Clinic\n")
        self.refused([], R_BADFILE)

    def test_T95_a_file_of_whitespace_is_refused(self):
        self.put(self.file, b" \n\t \r\n")
        self.refused([], R_BADFILE)

    def test_T96_an_existing_sidecar_file_or_folder_is_refused_and_kept(self):
        self.put(self.sidecar, b"invented")
        self.start = sorted(os.listdir(self.tmp))
        err = self.refused([], R_SIDECAR)
        self.assertNotIn("care-manager", err)
        self.assertEqual(self.get(self.sidecar), b"invented")
        self.reset()
        os.mkdir(self.sidecar)
        self.start = sorted(os.listdir(self.tmp))
        self.refused([], R_SIDECAR)
        self.assertTrue(os.path.isdir(self.sidecar))

    def test_T97_a_link_that_points_nowhere_is_refused(self):
        os.symlink("nowhere.json", self.sidecar)
        self.start = sorted(os.listdir(self.tmp))
        self.refused([], R_SIDECAR)
        self.assertFalse(os.path.lexists(os.path.join(self.tmp, "nowhere.json")))

    def test_T98_a_headed_posting_is_refused(self):
        self.put(self.file, b"source_url: https://example.com\nbody text here\n")
        self.refused([], R_HEADED)

    def test_T99_a_flag_without_url_is_refused(self):
        for flags in (["--keep-query"], ["--fetched-at", STAMP]):
            with self.subTest(flags):
                self.refused(flags, R_NEEDS_URL)

    def test_T100_a_fetched_at_not_in_the_form_is_refused(self):
        for value in ("2026-12-19", "2026-12-19T09:30:00", "2026-12-19 09:30:00Z",
                      "2026-12-19T09:30:00+00:00"):
            with self.subTest(value):
                self.refuses_url("https://example.com/", R_FORM, "--fetched-at", value,
                                 forbidden=(value,))

    def test_T101_the_sidecar_holds_exactly_the_four_fields(self):
        self.ok()
        data = self.get(self.sidecar)
        self.assertEqual(json.loads(data.decode("utf-8")), {
            "format": "raw-posting-with-sidecar", "source_url": "pasted",
            "bytes": len(POSTING.encode("utf-8")),
            "sha256": hashlib.sha256(POSTING.encode("utf-8")).hexdigest()})
        self.assertEqual(self.get(self.file), POSTING.encode("utf-8"))

    def test_T102_the_hash_has_no_line_ending_translation(self):
        body = b"Care Manager\r\nat Example Clinic\r\n"
        self.put(self.file, body)
        self.ok()
        found = self.sidecar_json()
        self.assertEqual((found["bytes"], found["sha256"]),
                         (len(body), hashlib.sha256(body).hexdigest()))

    def test_T103_the_time_is_the_clock_when_url_is_given_without_it(self):
        self.ok("--url", "https://example.com/")
        self.assertRegex(self.sidecar_json()["fetched_at"], TIME_FORM)

    def test_T104_help_exits_0_and_names_the_flags(self):
        for flag in ("-h", "--help"):
            with self.subTest(flag):
                code, out, err = run([flag])
                self.assertEqual((code, err), (0, ""))
                for text in ("--url", "--keep-path", "--keep-query", "--fetched-at"):
                    self.assertIn(text, out)

    def test_help_names_keywords_demand(self):
        code, out, err = run(["--help"])
        self.assertEqual((code, err), (0, ""))
        self.assertIn("keywords demand", out)

    def test_T105_help_with_closed_output_exits_2(self):
        class Broken(object):
            def write(self, text):
                raise OSError(errno.EPIPE, "closed")

            def flush(self):
                raise OSError(errno.EPIPE, "closed")

        err = io.StringIO()
        with contextlib.redirect_stdout(Broken()), contextlib.redirect_stderr(err):
            code = cli.main(["save-posting", "--help"], environ={})
        self.assertEqual(code, 2)
        self.assertEqual(err.getvalue(), "cannot run: %s\n" % R_NO_WRITE)

    def test_T106_an_unknown_option_never_echoes_its_value(self):
        self.refused(["--uri=https://user:secret@example.com/"], None,
                     forbidden=("secret", "user:"))

    def test_T107_example_1_a_pasted_file_is_readable_by_keywords(self):
        self.terms = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.terms, True)
        self.ok()
        found = self.sidecar_json()
        self.assertEqual(found["source_url"], "pasted")
        self.assertNotIn("fetched_at", found)
        self.assertEqual(self.demand().exit_code, 0)

    def demand(self):
        terms = os.path.join(self.terms, "terms.tsv")
        self.put(terms, b"family\tpattern\tnote\ncare\tcare\tmust-find\n")
        return keywords.run("demand", terms=keywords.load_terms(terms), postings=self.tmp)

    def test_T108_example_2_a_public_address_with_a_given_time(self):
        self.terms = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.terms, True)
        url = "https://example.com/jobs/support-lead?utm_source=newsletter"
        err = self.ok("--url", url, "--fetched-at", STAMP)
        self.assertEqual(self.lines(err), ["dropped path",
                                           "dropped query: 1 parameter (tracking: utm_*)"])
        found = self.sidecar_json()
        self.assertEqual((found["source_url"], found["fetched_at"]),
                         ("https://example.com", STAMP))
        self.assertEqual(self.demand().exit_code, 0)
        self.reset()
        err = self.ok("--url", url, "--fetched-at", STAMP, "--keep-path")
        self.assertEqual(self.lines(err),
                         ["dropped query: 1 parameter (tracking: utm_*)", WARN_PATH])
        found = self.sidecar_json()
        self.assertEqual((found["source_url"], found["fetched_at"]),
                         ("https://example.com/jobs/support-lead", STAMP))

    def test_T109_example_3_an_edited_file_is_refused_and_not_repaired(self):
        self.terms = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.terms, True)
        self.ok()
        self.assertEqual(self.demand().exit_code, 0)
        self.put(self.file, POSTING.replace("plan", "plant").encode("utf-8"))
        self.assertEqual(self.demand().exit_code, 2)
        before = self.get(self.sidecar)
        self.start = sorted(os.listdir(self.tmp))
        self.refused([], R_SIDECAR)
        self.assertEqual(self.get(self.sidecar), before)

    def test_T110_a_file_that_cannot_be_read_is_refused(self):
        # The read fails through the module's own seam, as T81 does, and not through file
        # permissions: a suite run as root reads a file whatever its mode.
        from career_track_record import save_posting

        def refuse(handle, count):
            raise PermissionError(errno.EACCES, "denied")

        with mock.patch.object(save_posting, "_read", refuse):
            self.refused([], R_UNREADABLE)

    def test_notice_open_failure_reason_line_is_pinned(self):
        # The open fails through a patch of os.open in the module's namespace, not through
        # file permissions: a suite run as root opens a file whatever its mode.
        from career_track_record import save_posting
        real = os.open

        def refuse(path, flags, *rest):
            if os.fspath(path) == self.file:
                raise PermissionError(errno.EACCES, "denied")
            return real(path, flags, *rest)

        with mock.patch.object(save_posting.os, "open", refuse):
            err = self.refused([], R_UNREADABLE)
        self.assertEqual(err, "cannot run: the file cannot be read\n")

    def test_T111_url_with_no_value_after_it_is_refused(self):
        err = self.refused(["--fetched-at", STAMP, "--url"], R_URL_VALUE,
                           forbidden=("2026-12-19",))
        self.assertEqual(err, "cannot run: --url needs a value\n")

    def test_T112_url_given_twice_is_refused(self):
        err = self.refused(["--url", "https://user:secret@example.com/",
                            "--url", "https://other.example.com/"], R_URL_TWICE,
                           forbidden=("secret", "user:", "other.example.com"))
        self.assertEqual(err, "cannot run: --url given twice\n")


class OrderOfChecks(Base):
    """Section 4's order, which no T row distinguishes: the flag rules of case 9 come first,
    then the address cases, then the file cases. Not rows: the spec text fixes the order
    (section 4, the paragraph before the case list)."""

    def test_order_the_flag_rules_come_before_the_address_cases(self):
        # A refused address (case 6) and a flag rule (case 9) at once: the flag rule is the
        # only line printed.
        self.refused(["--url", "http://example.com/", "--keep-query"],
                     "--keep-query needs --keep-path")
        self.refused(["--url", "http://example.com/", "--fetched-at", "2026-13-45T99:99:99Z"],
                     "--fetched-at is not a time that exists")
        self.refused(["--url", "http://example.com/", "--fetched-at", "2026-12-19"],
                     R_FORM)

    def test_order_the_address_cases_come_before_the_file_cases(self):
        os.remove(self.file)
        self.start = []
        self.refused(["--url", "http://example.com/"], R_SCHEME)
        self.refused([], R_FILE)


if __name__ == "__main__":
    unittest.main()
