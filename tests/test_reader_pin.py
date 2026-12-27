"""Tests for the pinned mode of examples/readers/model_reader.py (claude --model <id> --effort
<level>), and one live panel run through it. All data here is invented.

No test starts a model. A fake `claude` is a small Python script in a temporary folder that is
the only folder on PATH. It logs each call (its arguments and standard input), answers the
preflight with a clean init event, and otherwise prints the stream that the test wrote into its
folder, then exits with the status the test named. Every child process is given a small
environment built by name, never a copy of the parent's.
"""

import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
READER = os.path.join(ROOT, "examples", "readers", "model_reader.py")
SRC = os.path.join(ROOT, "src")
FIXTURES = os.path.join(ROOT, "tests", "fixtures")

MODEL = "m-1"
EFFORT = "low"
VERSION = "2.9.9"
READER_JSON = "READER.json"
PRE_PROMPT = "Reply with the word ready."
FLAGS = ["--model", MODEL, "--effort", EFFORT]
# Every flag the real call carries, in order, before the pinned pair; the preflight adds the
# fixed prompt at its end.
RESTRICT = ["-p", "--restricted", "--strict-mcp-config", "--tools", "", "--setting-sources", "",
            "--no-session-persistence"]
STREAM = ["--output-format", "stream-json", "--verbose"]
AUTH_LINE = ("model_reader: AUTH-OR-LIMIT: the model call was refused for sign-in or usage "
             "limit\n")
REPLY = ("READ: 1\nPRIOR: nothing\nSCORE: 8\nSTRENGTHS: x\nDOUBTS: none\nUNDERSOLD: none\n"
         "OVEREXPLAINED: none\nOWNED: y\nFLAG-FIXES: none\n")
USAGE = {"input_tokens": 3, "cache_creation_input_tokens": 5, "cache_read_input_tokens": 7,
         "output_tokens": 11}
FILES = {"PROMPT.txt": "invented prompt text", "POSTING.txt": "invented posting text",
         "A.txt": "invented version alpha", "B.txt": "invented version beta"}

# The fake claude. The preflight (its arguments end with the fixed prompt) gets a clean init
# event. The panel's own probe (its standard input names the pre-freeze question) gets
# probe.jsonl; every other call gets stream.jsonl. status.txt holds the exit status and
# stderr.txt is written to standard error when present.
FAKE = '''#!%(python)s
import json, os, sys
HERE = %(here)r
args = sys.argv[1:]
stdin = sys.stdin.read()
with open(os.path.join(HERE, "calls.jsonl"), "a", encoding="utf-8") as handle:
    handle.write(json.dumps({"args": args, "stdin": stdin, "cwd": os.getcwd()}) + "\\n")


def text(name):
    with open(os.path.join(HERE, name), encoding="utf-8") as handle:
        return handle.read()


if "%(pre)s" in args:
    init = {"type": "system", "subtype": "init", "mcp_servers": [], "tools": [],
            "claude_code_version": "%(version)s"}
    sys.stdout.write(json.dumps(init) + "\\n")
    sys.stdout.flush()
    sys.exit(0)
name = "probe.jsonl" if "Do you already know anything" in stdin else "stream.jsonl"
sys.stdout.write(text(name))
if os.path.exists(os.path.join(HERE, "stderr.txt")):
    sys.stderr.write(text("stderr.txt"))
sys.exit(int(text("status.txt")) if os.path.exists(os.path.join(HERE, "status.txt")) else 0)
'''


def write_fake(folder):
    path = os.path.join(folder, "claude")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(FAKE % {"python": sys.executable, "here": folder, "pre": PRE_PROMPT,
                             "version": VERSION})
    os.chmod(path, 0o755)


def init_event(tools=(), servers=()):
    return {"type": "system", "subtype": "init", "mcp_servers": list(servers),
            "tools": list(tools), "claude_code_version": VERSION}


def assistant_event(model=MODEL):
    return {"type": "assistant", "message": {"model": model, "content": []}}


def result_event(text=REPLY, usage=None, is_error=False):
    return {"type": "result", "subtype": "success", "is_error": is_error, "result": text,
            "usage": dict(USAGE) if usage is None else usage}


def good_stream():
    return [init_event(), assistant_event(), result_event()]


def stream_text(lines):
    return "".join(json.dumps(line) + "\n" for line in lines)


class PinnedReaderCase(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="reader-pin-")
        self.addCleanup(shutil.rmtree, self.root, True)
        self.bin = os.path.join(self.root, "bin")
        self.folder = os.path.join(self.root, "read")
        os.mkdir(self.bin)
        os.mkdir(self.folder)
        for name, text in FILES.items():
            with open(os.path.join(self.folder, name), "w", encoding="utf-8") as handle:
                handle.write(text + "\n")
        write_fake(self.bin)

    def put(self, name, text):
        with open(os.path.join(self.bin, name), "w", encoding="utf-8") as handle:
            handle.write(text)

    def stream(self, lines, status=0, stderr=""):
        self.put("stream.jsonl", stream_text(lines))
        self.put("status.txt", str(status))
        if stderr:
            self.put("stderr.txt", stderr)

    def run_reader(self, args, extra=None):
        child = {"PATH": self.bin}
        child.update(extra or {})
        proc = subprocess.run([sys.executable, "-I", READER] + list(args), cwd=self.folder,
                              env=child, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE)
        return proc.returncode, proc.stdout.decode("utf-8"), proc.stderr.decode("utf-8")

    def calls(self):
        path = os.path.join(self.bin, "calls.jsonl")
        if not os.path.exists(path):
            return []
        with open(path, encoding="utf-8") as handle:
            return [json.loads(line) for line in handle if line.strip()]

    def reader_json(self):
        with open(os.path.join(self.folder, READER_JSON), encoding="utf-8") as handle:
            return handle.read()

    def reader_json_exists(self):
        return os.path.exists(os.path.join(self.folder, READER_JSON))

    def test_a_pinned_read_prints_the_reply_and_writes_reader_json(self):
        self.stream(good_stream())
        code, out, err = self.run_reader(["claude"] + FLAGS)
        self.assertTrue(code == 0, "a pinned read of a clean stream exits 0")
        self.assertTrue(out == REPLY, "the reply is printed with one final line break")
        self.assertTrue(err == "", "a clean pinned read writes nothing to standard error")
        self.assertTrue(self.reader_json() == '{"model": "m-1", "effort": "low", "harness": '
                        '"2.9.9", "input_tokens": 15, "output_tokens": 11}\n',
                        "READER.json holds the pinned model, effort, version and summed counts")

    def test_the_preflight_and_the_real_call_carry_the_pinned_flags(self):
        self.stream(good_stream())
        self.run_reader(["claude"] + FLAGS)
        calls = self.calls()
        self.assertTrue(len(calls) == 2, "one preflight and one real call")
        pre, real = calls
        self.assertTrue(pre["args"] == RESTRICT + FLAGS + STREAM + [PRE_PROMPT],
                        "the preflight runs the pinned flags on the fixed prompt")
        self.assertTrue(real["args"] == RESTRICT + FLAGS + STREAM,
                        "the real call carries the pinned flags and the stream flags")
        self.assertTrue("invented prompt text" in real["stdin"],
                        "the read folder's text reaches the real call on standard input")
        self.assertTrue(real["cwd"] != self.folder,
                        "the real call starts in a fresh folder, not the read folder")
        self.assertTrue(pre["cwd"] != real["cwd"],
                        "the preflight and the real call start in folders of their own")

    def test_a_served_model_other_than_the_pinned_one_exits_2_with_nothing_printed(self):
        self.stream([init_event(), assistant_event("m-2"), result_event()])
        code, out, err = self.run_reader(["claude"] + FLAGS)
        self.assertTrue(code == 2, "a served model other than the pinned one exits 2")
        self.assertTrue(out == "", "a refused read prints nothing on standard output")
        self.assertTrue(MODEL in err and "m-2" in err,
                        "the refusal names both the pinned and the served model")
        self.assertTrue(not self.reader_json_exists(), "a refused read writes no READER.json")

    def test_two_served_models_exit_2(self):
        self.stream([init_event(), assistant_event(MODEL), assistant_event("m-2"),
                     result_event()])
        code, out, err = self.run_reader(["claude"] + FLAGS)
        self.assertTrue(code == 2, "two served models exit 2")
        self.assertTrue(out == "" and "m-2" in err, "two served models print nothing and name it")
        self.assertTrue(not self.reader_json_exists(), "two served models write no READER.json")

    def test_a_missing_usage_count_exits_2_and_names_the_key(self):
        usage = dict(USAGE)
        del usage["cache_read_input_tokens"]
        self.stream([init_event(), assistant_event(), result_event(usage=usage)])
        code, out, err = self.run_reader(["claude"] + FLAGS)
        self.assertTrue(code == 2, "a missing usage count exits 2")
        self.assertTrue(out == "" and "cache_read_input_tokens" in err,
                        "a missing usage count prints nothing and names the key")
        self.assertTrue(not self.reader_json_exists(), "a missing usage count writes no file")

    def test_a_tool_in_the_init_event_exits_2_and_names_no_tool(self):
        self.stream([init_event(tools=["invented_tool"]), assistant_event(), result_event()])
        code, out, err = self.run_reader(["claude"] + FLAGS)
        self.assertTrue(code == 2, "a tool listed in the init event exits 2")
        self.assertTrue(out == "", "a refused read prints nothing on standard output")
        self.assertTrue("invented_tool" not in err, "the refusal counts the tools, names none")

    def test_each_refused_variable_exits_2_before_any_claude_process(self):
        for name in ("ANTHROPIC_API_KEY", "ANTHROPIC_BASE_URL", "ANTHROPIC_MODEL", "CI",
                     "GITHUB_ACTIONS"):
            code, out, err = self.run_reader(["claude"] + FLAGS, {name: "invented-value"})
            self.assertTrue(code == 2, "a refused variable exits 2")
            self.assertTrue(name in err and out == "", "the refusal names the variable only")
            self.assertTrue("invented-value" not in err, "the refusal never prints the value")
        self.assertTrue(self.calls() == [], "no refused read starts a claude process")

    def test_a_token_and_a_provider_switch_are_refused_by_name(self):
        for name in ("ANTHROPIC_AUTH_TOKEN", "CLAUDE_CODE_USE_INVENTED"):
            code, out, err = self.run_reader(["claude"] + FLAGS, {name: "invented-value"})
            self.assertTrue(code == 2, "a token or a provider switch exits 2")
            self.assertTrue(name in err and out == "", "the refusal names the variable only")
            self.assertTrue("invented-value" not in err, "the refusal never prints the value")
        self.assertTrue(self.calls() == [], "no refused read starts a claude process")

    def test_a_proxy_a_sign_in_or_a_model_alias_variable_is_refused_by_name(self):
        for name in ("HTTPS_PROXY", "HTTP_PROXY", "ALL_PROXY", "https_proxy", "http_proxy",
                     "all_proxy", "CLAUDE_CODE_OAUTH_TOKEN", "CLAUDE_CONFIG_DIR",
                     "ANTHROPIC_CUSTOM_HEADERS", "ANTHROPIC_SMALL_FAST_MODEL",
                     "ANTHROPIC_DEFAULT_SONNET_MODEL", "ANTHROPIC_DEFAULT_INVENTED",
                     "CLAUDE_CODE_EFFORT_LEVEL", "CLAUDE_CODE_EXTRA_BODY", "ANTHROPIC_BETAS",
                     "CLAUDE_CODE_OAUTH_REFRESH_TOKEN",
                     "CLAUDE_CODE_OAUTH_TOKEN_FILE_DESCRIPTOR",
                     "CLAUDE_CODE_API_KEY_FILE_DESCRIPTOR", "ANTHROPIC_IDENTITY_TOKEN_FILE",
                     "ANTHROPIC_CONFIG_DIR", "ANTHROPIC_UNIX_SOCKET",
                     "CLAUDE_CODE_CUSTOM_OAUTH_URL"):
            with self.subTest(name=name):
                code, out, err = self.run_reader(["claude"] + FLAGS, {name: "invented-value"})
                self.assertTrue(code == 2, "a redirecting variable exits 2")
                self.assertTrue(name in err and out == "", "the refusal names the variable only")
                self.assertTrue("invented-value" not in err, "the refusal never prints the value")
        self.assertTrue(self.calls() == [], "no refused read starts a claude process")

    def test_a_no_proxy_variable_alone_is_not_refused(self):
        # It only names hosts to reach without a proxy, so it sends the call nowhere new.
        self.stream(good_stream())
        code, out, _err = self.run_reader(["claude"] + FLAGS, {"NO_PROXY": "invented.example"})
        self.assertTrue(code == 0 and out == REPLY, "NO_PROXY alone does not refuse a pinned read")

    def test_codex_with_the_pinned_flags_exits_2_with_one_line(self):
        code, out, err = self.run_reader(["codex"] + FLAGS)
        self.assertTrue(code == 2, "codex with --model and --effort exits 2")
        self.assertTrue(out == "" and err.count("\n") == 1,
                        "the refusal is one line on standard error")

    def test_a_pinned_flag_alone_exits_2(self):
        code, out, err = self.run_reader(["claude", "--model", MODEL])
        self.assertTrue(code == 2 and out == "" and err.count("\n") == 1,
                        "--model without --effort exits 2 with one line")
        code, out, err = self.run_reader(["claude", "--effort", EFFORT])
        self.assertTrue(code == 2 and out == "" and err.count("\n") == 1,
                        "--effort without --model exits 2 with one line")

    def test_limit_text_on_standard_error_of_a_failed_call_exits_1(self):
        self.stream([init_event()], status=1, stderr="Error: you have hit your limit\n")
        code, out, err = self.run_reader(["claude"] + FLAGS)
        self.assertTrue(code == 1, "a failed call with a limit message exits 1")
        self.assertTrue(err == AUTH_LINE, "the refusal is exactly the one fixed line")
        self.assertTrue(out == "" and not self.reader_json_exists(),
                        "a refused read prints nothing and writes no READER.json")

    def test_limit_text_in_an_error_result_on_standard_output_exits_1(self):
        self.stream([init_event(), result_event(text="Invalid API key \u00b7 Please run /login",
                                                is_error=True)])
        code, out, err = self.run_reader(["claude"] + FLAGS)
        self.assertTrue(code == 1, "an error result with a sign-in message exits 1")
        self.assertTrue(err == AUTH_LINE, "the refusal is exactly the one fixed line")
        self.assertTrue(out == "", "a refused read prints nothing on standard output")

    def test_a_successful_reply_that_mentions_a_rate_limit_is_not_marked(self):
        text = "The phrase rate limit appears in this reply.\n"
        self.stream([init_event(), assistant_event(), result_event(text=text)])
        code, out, err = self.run_reader(["claude"] + FLAGS)
        self.assertTrue(code == 0, "a successful reply is not searched and exits 0")
        self.assertTrue(out == text, "the reply that names a rate limit is printed as it is")
        self.assertTrue("AUTH-OR-LIMIT" not in err, "a successful reply is never marked")


class PinnedPanelRun(unittest.TestCase):
    def test_a_live_panel_run_through_the_pinned_reader_keeps_each_reply_and_reader_json(self):
        root = tempfile.mkdtemp(prefix="reader-pin-run-")
        self.addCleanup(shutil.rmtree, root, True)
        bin_dir = os.path.join(root, "bin")
        run_dir = os.path.join(root, "run")
        home = os.path.join(root, "home")
        for folder in (bin_dir, run_dir, home):
            os.mkdir(folder)
        copies = (("panel", "anchor-strong.txt"), ("panel", "anchor-weak.txt"),
                  ("panel", "recruiter.lens.txt"), ("ab", "base.txt"), ("ab", "posting.txt"))
        targets = ("anchor-strong.txt", "anchor-weak.txt", "recruiter.lens.txt", "version.txt",
                   "posting.txt")
        for (kind, name), target in zip(copies, targets):
            shutil.copyfile(os.path.join(FIXTURES, kind, name), os.path.join(run_dir, target))
        write_fake(bin_dir)
        reply = ("READ: anything\nPRIOR: nothing\nSCORE: 8\nSTRENGTHS: x\nDOUBTS: none\n"
                 "UNDERSOLD: none\nOVEREXPLAINED: none\nOWNED: y\nFLAG-FIXES: none\n")
        with open(os.path.join(bin_dir, "stream.jsonl"), "w", encoding="utf-8") as handle:
            handle.write(stream_text([init_event(), assistant_event(),
                                      result_event(text=reply)]))
        with open(os.path.join(bin_dir, "probe.jsonl"), "w", encoding="utf-8") as handle:
            handle.write(stream_text([init_event(), assistant_event(),
                                      result_event(text="KNOWS: nothing\n")]))
        reader_line = "reader-1 | %s %s claude --model %s --effort %s | cost 1" % (
            shlex.quote(sys.executable), shlex.quote(READER), MODEL, EFFORT)
        plan = os.path.join(run_dir, "plan.txt")
        with open(plan, "w", encoding="utf-8") as handle:
            handle.write("# an invented panel plan for the pinned reader\n"
                         "posting: posting.txt\n"
                         "version: version.txt\n"
                         "anchors:\n"
                         "  strong | anchor-strong.txt | written-by user\n"
                         "  weak | anchor-weak.txt | written-by user\n"
                         "lenses:\n"
                         "  recruiter | recruiter.lens.txt | author-edited-version no\n"
                         "readers:\n"
                         "  %s\n"
                         "reads-per-reader: 1\n"
                         "anchor-reads-per-reader: 1\n"
                         "anchor-strong-at-least: 7\n"
                         "anchor-weak-at-most: 4\n" % reader_line)
        # The child environment is built by name: no CI variable, and a home folder of its own.
        child = {"PATH": os.pathsep.join([bin_dir, os.path.dirname(sys.executable),
                                          "/usr/bin", "/bin"]),
                 "HOME": home, "PYTHONPATH": SRC}
        cli = [sys.executable, "-m", "career_track_record"]
        freeze = subprocess.run(cli + ["panel", "freeze", plan], cwd=run_dir, env=child,
                                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, timeout=300)
        self.assertTrue(freeze.returncode == 0, "panel freeze accepts the plan")
        run = subprocess.run(cli + ["panel", "run", plan, "--live", "--author", "Invented Person"],
                             cwd=run_dir, env=child, stdin=subprocess.DEVNULL,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=300)
        self.assertTrue(run.returncode == 0, "panel run through the pinned reader exits 0")
        reply_folders = []
        for dirpath, _dirs, files in os.walk(run_dir):
            if "REPLY.txt" in files:
                reply_folders.append(dirpath)
        self.assertTrue(len(reply_folders) >= 1, "the run leaves at least one read with a reply")
        missing = [path for path in reply_folders
                   if not os.path.exists(os.path.join(path, READER_JSON))]
        self.assertTrue(missing == [], "every read with a reply also holds READER.json")
        with open(os.path.join(reply_folders[0], READER_JSON), encoding="utf-8") as handle:
            record = json.load(handle)
        self.assertTrue(record["model"] == MODEL and record["effort"] == EFFORT,
                        "READER.json names the pinned model and effort")


if __name__ == "__main__":
    unittest.main()
