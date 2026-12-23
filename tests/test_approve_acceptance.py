"""CLI known answers from approve.md §12 and claims.md revision 5."""

import hashlib
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
import sys
import time
import unittest
from unittest import mock

from tests.support.cli import run_cli
from tests.support.workspace import Workspace

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))
SENTENCE = b"Led forty engineers."
SOURCE = b"sources/resume-2019.txt"
QUOTE = b"Led forty engineers"
SOURCE_TEXT = b"Led forty engineers at Example Corp."
IMPORTER = b"Shipped the Example importer in 2021."
STYLE_GUIDE = b"Wrote the Example style guide."

KEY = b"465d4a9fda95f77d7d5e4d2cde0074f8c83bea4eb49eeb56849dd1a92f366f10"
SHOWN_A = b"915cf12291d12456d2d264b34f5937c2ee5dc661d48839179ecec3277c0269f9"
SHOWN_E = b"a47ef9a6c3d8887fbd678dbed2e36be76a6965bee24c674eac88d10d4d238dec"
SHOWN_WRONG = b"the --shown value does not match this listing: it was copied wrong, or the proposals, your claims list or a source changed; list them again and copy the value on the shown: line"
OUTSIDE = b"source is not a file under sources/"
WITHDRAWN = b"approval withdrawn, entry #1\n"
NO_APPROVAL = b"approved, entry #1: no approval record\n"
CLAIMS_OK = b"OK    draft.txt: 1 sentences, all approved (control found)\n"
REQUIRE_RECORD = "--require-approval-record"


def entry(sentence=SENTENCE, source=SOURCE, quote=QUOTE, status=b"proposed"):
    return status + b"\t" + sentence + b"\t" + source + b"\nquote\t" + quote + b"\n"


PROPOSAL = entry()
APPROVED = entry(status=b"approved")


def digest(data):
    return hashlib.sha256(data).hexdigest().encode("ascii")


def file_hashes(proposals, claims=None):
    return digest(proposals) + b" " + (b"none" if claims is None else digest(claims)) + b"\n"


def key_input(sentence, quote):
    # These fixtures need only case folding and removal of the final period.
    return b"\t".join((sentence.rstrip(b".").lower(), SOURCE, quote))


def shown(proposals, *offered, claims=None):
    """Section 4 hash for rows with no published digest."""
    data = file_hashes(proposals, claims)
    for number, (key, lines) in enumerate(offered, 1):
        data += b"%d %s %s\n" % (number, key, digest(lines))
    return digest(data)


def context(*numbered_lines):
    return b"".join(b"    line %d: %s\n" % (number, line) for number, line in numbered_lines)


BASE_LINES = context((1, SOURCE_TEXT))


def block(number=1, sentence=SENTENCE, quote=QUOTE, lines=BASE_LINES):
    return (
        b"offered #%d\n    sentence: %s\n    source: %s\n    quote: %s\n"
        % (number, sentence, SOURCE, quote)
        + lines
    )


def not_offered(number, reason):
    return b"not offered, proposal entry #%d: %s\n" % (number, reason)


# Spec section 4: the line before shown: when an entry was not offered.
FIX = (b"For a line not offered, fix its entry in your proposals file and list again; "
       b"docs/guides/approve.md says what each reason means.\n")


def listing(hash_value, *parts):
    if any(part.startswith(b"not offered, ") for part in parts):
        parts += (FIX,)
    return b"".join(parts) + b"shown: " + hash_value + b"\n"


def approval_row(decision, hash_value=SHOWN_A, day=b"2026-12-11"):
    return b"\t".join((day, decision, KEY, hash_value)) + b"\n"


class ApprovalAcceptance(unittest.TestCase):
    def setUp(self):
        workspace = Workspace().__enter__()
        self.addCleanup(workspace.__exit__, None, None, None)
        self.root = workspace.root.resolve()
        self.record = self.root / "record"
        self.source = self.record / SOURCE.decode("ascii")
        self.source.parent.mkdir(parents=True)
        self.source.write_bytes(SOURCE_TEXT)
        self.proposals = self.record / "proposals.txt"
        self.proposals.write_bytes(PROPOSAL)
        self.claims_list = self.record / "claims-list.txt"
        self.approvals = self.record / "approvals.tsv"
        self.draft = self.root / "draft.txt"
        self.draft.write_bytes(SENTENCE + b"\n")
        config = self.root / "config"
        config.mkdir()
        (config / "config.json").write_text(
            json.dumps({"config-version": 1, "record-folder": str(self.record)}),
            encoding="utf-8",
        )
        self.env = {
            "HOME": str(self.root),
            "CTR_CONFIG_DIR": str(config),
            "TZ": "UTC0",
        }

    def snapshot(self):
        files = {}
        for folder, dirs, names in os.walk(self.root):
            for name in dirs + names:
                path = Path(folder) / name
                if path.is_symlink():
                    files[path] = ("link", os.readlink(path))
                elif path.is_file():
                    files[path] = path.read_bytes()
        return files

    def command(self, *args, status=0, stdout=b"", stderr=b"", writes=None):
        before = self.snapshot()
        first_day = datetime.now(timezone.utc).date().isoformat().encode("ascii")
        proc = self.run_in_process(args)
        last_day = datetime.now(timezone.utc).date().isoformat().encode("ascii")
        after = self.snapshot()
        # Accept either date if the command ran across local midnight.
        if writes:
            expected = [before | writes(day) for day in {first_day, last_day}]
        else:
            expected = [before]
        if stderr is None:
            code = proc.returncode
            self.assertEqual(code, 2, "the cannot-run command exits with status 2")
            self.assertTrue(proc.stdout == b"", "the cannot-run command writes no stdout")
            self.assertTrue(
                re.search(rb"\Acannot run: [^\n]+\n\Z", proc.stderr) is not None,
                "the cannot-run command writes one cannot-run line to stderr",
            )
        else:
            self.assertTrue(
                (proc.returncode, proc.stderr, proc.stdout) == (status, stderr, stdout),
                "the command's status, stderr and stdout match the expected values",
            )
        if len(expected) == 1:
            self.assertTrue(after == expected[0], "the working tree matches the expected snapshot")
        else:
            self.assertTrue(after in expected, "the working tree matches one of the expected snapshots")
        return proc

    def run_in_process(self, args):
        """Run the command line in this process with self.env as the whole environment, and
        TZ applied for its length. Output is encoded as cli._write encodes it, so the expected
        byte values compare as they did against a child process."""
        tzset = getattr(time, "tzset", lambda: None)  # time.tzset is Unix only
        try:
            with mock.patch.dict("os.environ", self.env, clear=True):
                tzset()
                code, out, err = run_cli([os.fsdecode(arg) for arg in args], cwd=self.root)
        finally:
            tzset()
        return mock.Mock(returncode=code,
                         stdout=out.encode("utf-8", errors="backslashreplace"),
                         stderr=err.encode("utf-8", errors="backslashreplace"))

    def approve(self, *args, **expected):
        return self.command("approve", "--proposals", self.proposals, *args, **expected)

    def refusal(self, reason, *args):
        self.approve(*args, status=2, stderr=b"cannot run: " + reason + b"\n")

    def yes(self, hash_value=SHOWN_A, *, prefix=b"", prior_rows=b"", number=1):
        def writes(day):
            return {
                self.claims_list: prefix + APPROVED,
                self.approvals: prior_rows + approval_row(b"approved", hash_value, day),
            }

        self.approve(
            "--shown", hash_value, "--yes", "1", writes=writes,
            stdout=b"approved, offered #1, now entry #%d in your claims list\n" % number,
        )

    def seed_approvals(self, *decisions):
        self.claims_list.write_bytes(APPROVED)
        if decisions:
            self.approvals.write_bytes(b"".join(
                approval_row(decision, b"none" if decision == b"withdrawn" else SHOWN_A)
                for decision in decisions
            ))

    def withdraw(self):
        prior_rows = self.approvals.read_bytes()
        self.command(
            "approve", "--withdraw", "1",
            stdout=(b"withdrawn, claims list entry #1: Led forty engineers.\n"
                    b"still in your claims list; claims fails it only with --require-approval-record\n"),
            writes=lambda day: {
                self.approvals: prior_rows + approval_row(b"withdrawn", b"none", day),
            },
        )

    def run_claims(self, *flags, status=0, extra=b""):
        return self.command(
            "claims", "--list", self.claims_list, "--control", "forty engineers",
            *flags, "draft.txt", status=status, stdout=CLAIMS_OK + extra,
        )

    def test_12_1(self):
        self.approve(stdout=listing(SHOWN_A, block()))

    def test_12_2(self):
        self.proposals.write_bytes(APPROVED)
        self.refusal(b"entry #1 is not proposed")

    def test_12_3(self):
        self.proposals.write_bytes(PROPOSAL.replace(b"\nquote", b"\tExample note\nquote"))
        self.refusal(b"entry #1 has a note field")

    def test_12_4(self):
        self.proposals.write_bytes(PROPOSAL[:-1] + b"\tExample field\n")
        self.refusal(b"entry #1 has a quote line with a third field")

    def test_12_5(self):
        self.proposals.write_bytes(PROPOSAL.splitlines(keepends=True)[0])
        self.refusal(b"entry #1 has no quote")

    def test_12_6(self):
        self.proposals.write_bytes(entry(quote=b"Led fifty engineers at Example Corp"))
        self.approve(stdout=listing(
            b"c94df387f478bd729cf7e6057f02fff81cf7001be623620b1e8ff913d5779cb1",
            not_offered(1, b"quote not found"),
        ))

    def test_12_7(self):
        # Known limit: the CLI response cannot establish that open was never called.
        (self.root / "resume.txt").write_bytes(IMPORTER + b"\n" + STYLE_GUIDE)
        (self.source.parent / "link.txt").symlink_to(self.root / "resume.txt")
        proposals = (
            entry(source=b"/example/outside.txt")
            + entry(IMPORTER, b"../resume.txt", b"Shipped the Example importer")
            + entry(STYLE_GUIDE, b"sources/link.txt", b"Wrote the Example style guide")
        )
        self.proposals.write_bytes(proposals)
        self.approve(stdout=listing(
            shown(proposals), *(not_offered(number, OUTSIDE) for number in (1, 2, 3)),
        ))

    def test_12_8(self):
        self.claims_list.write_bytes(b"refused\tLed forty engineers.\n")
        self.approve(stdout=listing(
            b"a08cef4d6df1eb1e0c06e739d446cffc636038ba964b85415cdc548d015c9d04",
            not_offered(1, b"already in the claims list"),
        ))

    def test_12_9(self):
        self.proposals.write_bytes(PROPOSAL + entry(SENTENCE.lower()))
        self.refusal(b"entries #1 and #2 are the same sentence")

    def test_12_10(self):
        proposals = entry(b"Led forty.")
        self.proposals.write_bytes(proposals)
        self.approve(stdout=listing(shown(proposals), not_offered(1, b"fewer than three words")))
        self.proposals.write_bytes(PROPOSAL)
        self.approve(stdout=listing(SHOWN_A, block()))

    def test_12_11(self):
        self.approve(stdout=listing(SHOWN_A, block()))
        self.yes()

    def test_12_12(self):
        self.refusal(SHOWN_WRONG, "--shown", b"0" * 64, "--yes", "1")

    def test_12_13(self):
        for args in (("--yes", "1,1"), ("--yes", "1", "--no", "1")):
            with self.subTest(args=args):
                self.refusal(b"1 is given twice", "--shown", SHOWN_A, *args)

    def test_12_14(self):
        self.refusal(b"2 is not an offered entry", "--shown", SHOWN_A, "--yes", "2")

    def test_12_15(self):
        hash_value = b"3e5529027e8bcf397b89384e01fd44b6a6ad6d1291577a8cf58e021c2f4a39b2"
        old = b"refused\tLed fifty engineers."
        self.claims_list.write_bytes(old)
        self.approve(stdout=listing(hash_value, block()))
        self.yes(hash_value, prefix=old + b"\n", number=2)

    def test_12_16(self):
        quote = b"Shipped the Example importer"
        proposals = PROPOSAL + entry(IMPORTER, quote=quote)
        self.proposals.write_bytes(proposals)
        self.source.write_bytes(SOURCE_TEXT + b"\n" + IMPORTER)
        lines = context((1, SOURCE_TEXT), (2, IMPORTER))
        importer_key = digest(key_input(IMPORTER, quote))
        before = shown(proposals, (KEY, lines), (importer_key, lines))
        self.approve(stdout=listing(
            before, block(lines=lines), block(2, IMPORTER, quote, lines),
        ))
        self.source.write_bytes(IMPORTER)
        lines = context((1, IMPORTER))
        after = shown(proposals, (importer_key, lines))
        self.approve(stdout=listing(
            after, block(1, IMPORTER, quote, lines), not_offered(1, b"quote not found"),
        ))
        self.refusal(SHOWN_WRONG, "--shown", before, "--yes", "1")

    def test_12_17(self):
        self.seed_approvals(b"approved")
        self.withdraw()

    def test_12_18(self):
        self.seed_approvals(b"approved")
        self.withdraw()
        self.run_claims(REQUIRE_RECORD, status=1, extra=WITHDRAWN)

    def test_12_19(self):
        self.approve(stdout=listing(SHOWN_A, block()))

    def test_12_20(self):
        self.yes()
        self.source.write_bytes(b"Led fifty engineers at Example Corp.")
        self.run_claims(
            "--require-local-sources", status=1,
            extra=(b"approved, entry #1: quote not found\n"
                   b"quotes, approved: 0 found, 1 not found, 0 unreadable, 0 unverified\n"
                   b"quotes, proposed: 0 found, 0 not found, 0 unreadable, 0 unverified\n"
                   b"sources, approved: 0 no source\n"
                   b"sources, proposed: 0 no source\n"),
        )

    def test_12_21(self):
        quote = b"Led forty engineers at Example Corp"
        self.proposals.write_bytes(
            PROPOSAL + entry(b"Led fifty engineers.", quote=b"Led fifty engineers")
            + entry(SOURCE_TEXT, quote=quote)
        )
        self.approve(stdout=listing(
            b"cfab6dd7c027a0e757d27b6413394a57cd7a130cc4d20f829ba0d674c66c7b07",
            block(), block(2, SOURCE_TEXT, quote), not_offered(2, b"quote not found"),
        ))

    def test_12_22(self):
        self.proposals.write_bytes(entry("Led\u200b forty engineers.".encode("utf-8")))
        self.approve(stdout=listing(
            b"db6d7c88f87727a08a7ba404932aaf1b930b4d15dcb592eb2d3adc98b458c6ff",
            block(sentence=rb"Led\u200b forty engineers."),
        ))

    def test_12_23(self):
        self.refusal(b"--shown is required with --yes or --no; list the proposals, then run the "
                     b"command again with --shown and the value the listing ends with",
                     "--yes", "1")

    def test_12_24(self):
        self.claims_list.write_bytes(b"refused\tLed forty engineers.\n")
        self.approvals.write_bytes(approval_row(b"refused"))
        self.command(
            "approve", "--withdraw", "1", status=2,
            stderr=b"cannot run: entry #1 is not an approved entry\n",
        )

    def test_12_25(self):
        self.proposals.write_bytes(PROPOSAL.replace(b"\t" + SOURCE, b""))
        self.refusal(b"entry #1 has a quote but no source")

    def test_12_26(self):
        self.proposals.write_bytes(b"proposed\tLed forty engineers.\n")
        self.refusal(b"entry #1 has no source")

    def test_12_27(self):
        note_entry = entry(b"Led fifty engineers.", quote=b"Led fifty engineers")
        self.proposals.write_bytes(
            note_entry.replace(b"\nquote", b"\tExample note\nquote") + PROPOSAL * 2
        )
        self.refusal(b"entries #2 and #3 are the same sentence")

    def test_12_28(self):
        # Known limit: rejecting a missing path cannot establish that no open was attempted.
        proposals = entry(source=b"sources/missing.txt")
        self.proposals.write_bytes(proposals)
        self.approve(stdout=listing(shown(proposals), not_offered(1, OUTSIDE)))

    def test_12_29(self):
        for value in ("01", "1,,2", " 1", "+1", "1,", "1 2"):
            with self.subTest(value=value):
                self.approve("--shown", SHOWN_A, "--yes", value, stderr=None)
        self.refusal(b"10 is not an offered entry", "--shown", SHOWN_A, "--yes", "10")

    def test_12_30(self):
        self.claims_list.write_bytes(b"refused\tLed forty engineers.\nrefused\tled forty engineers.\n")
        for args in (
            ("--proposals", self.proposals),
            ("--proposals", self.proposals, "--shown", SHOWN_A, "--yes", "1"),
            ("--withdraw", "1"),
        ):
            with self.subTest(args=args):
                self.command(
                    "approve", *args, status=2,
                    stderr=b"cannot run: entries #1 and #2 are the same sentence\n",
                )

    def test_12_31(self):
        self.claims_list.write_bytes(b"bogus\tLed forty engineers.\n")
        self.refusal(b"unknown status in entry #1")

    def test_12_32(self):
        for value in ("x", "0", "01", "1,2"):
            with self.subTest(value=value):
                self.command("approve", "--withdraw", value, stderr=None)

    def test_12_33(self):
        for args in (
            ("--proposals", self.proposals), ("--shown", SHOWN_A), ("--yes", "1"), ("--no", "1"),
        ):
            with self.subTest(args=args):
                self.command("approve", "--withdraw", "1", *args, stderr=None)

    def test_12_34(self):
        outside = self.root / "outside.txt"
        outside.write_bytes(PROPOSAL)
        link = self.record / "outside-link.txt"
        link.symlink_to(outside)
        for path in (outside, link):
            with self.subTest(path=path.name):
                self.command(
                    "approve", "--proposals", path, status=2,
                    stderr=b"cannot run: the proposals file is not inside the record folder\n",
                )

    def test_12_35(self):
        self.seed_approvals(b"approved")
        self.withdraw()
        self.claims_list.write_bytes(b"")
        hash_value = shown(PROPOSAL, (KEY, BASE_LINES), claims=b"")
        self.approve(stdout=listing(hash_value, block()))
        self.yes(hash_value, prior_rows=self.approvals.read_bytes())
        self.run_claims(REQUIRE_RECORD)

    def test_12_36(self):
        # Known limit: the CLI response cannot establish that the outside file was never opened.
        outside = self.root / "outside-sources"
        self.source.parent.rename(outside)
        self.source.parent.symlink_to(outside, target_is_directory=True)
        self.approve(stdout=listing(shown(PROPOSAL), not_offered(1, OUTSIDE)))

    def test_12_37(self):
        team = b"Team of five at Example Corp."
        self.source.write_bytes(b"\n".join((team, SOURCE_TEXT, IMPORTER)))
        lines = context((1, team), (2, SOURCE_TEXT), (3, IMPORTER))
        self.approve(stdout=listing(SHOWN_E, block(lines=lines)))

    def test_12_38(self):
        team = b"Team of fifty at Example Corp."
        self.source.write_bytes(b"\n".join((team, SOURCE_TEXT, IMPORTER)))
        self.refusal(SHOWN_WRONG, "--shown", SHOWN_E, "--yes", "1")
        lines = context((1, team), (2, SOURCE_TEXT), (3, IMPORTER))
        self.approve(stdout=listing(
            b"c4b44768096d13944ac521cde75625c29897b7691e541f6d4bbeb092bcf290c7",
            block(lines=lines),
        ))

    def test_12_39(self):
        proposals = entry(quote=b"forty engineers")
        self.proposals.write_bytes(proposals)
        self.approve(stdout=listing(
            shown(proposals), not_offered(1, b"quote fewer than three words"),
        ))

    def test_12_40(self):
        source_lines = (
            b"Example Corp, 2018 to 2019.", SOURCE_TEXT, IMPORTER, STYLE_GUIDE,
            b"Reviewed two hiring panels.", b"Ran the Example hiring panel.",
            b"Mentored two interns.", b"Led forty engineers at Example Two.", b"Left in 2022.",
        )
        self.source.write_bytes(b"\n".join(source_lines))
        lines = context(*((number, source_lines[number - 1]) for number in (1, 2, 3, 7, 8, 9)))
        self.approve(stdout=listing(
            b"5794882acb12716f16c1485589f20601f23a7003f77cf3c3d3c231ba9e1ffd5f",
            block(lines=lines),
        ))

    def test_12_41(self):
        source_lines = (
            b"Example Corp, 2018 to 2019.", b"", b"Led forty",
            b"engineers at Example Corp.", b"", IMPORTER,
        )
        self.source.write_bytes(b"\n".join(source_lines))
        lines = context(*((number, source_lines[number - 1]) for number in (1, 3, 4, 6)))
        self.approve(stdout=listing(
            b"a7e0cca49777b9ef22feb8fc413eb6503fd2688accb56ff2b3c9d650dafa94a8",
            block(lines=lines),
        ))

    def test_12_42(self):
        team = b"Team of five at Example Corp."
        self.source.write_bytes(b"Helped with the Example importer.\n" + team + b"\n" + SOURCE_TEXT)
        self.approve(stdout=listing(
            b"7e51071b4d304fde5b86489b78808aa99fdd0b108d2a78a9292b91772f8b8796",
            block(lines=context((2, team), (3, SOURCE_TEXT))),
        ))

    def test_12_43(self):
        old = b"refused\tIncreased revenue tenfold.\nrefused\tWrote the Example style guide.\n"
        self.claims_list.write_bytes(old)
        hash_value = b"051dbf8b59657147f22446ea645a459cbd3078c95ea5c2f1b4ad1cfccb2312e8"
        self.approve(stdout=listing(hash_value, block()))
        self.yes(hash_value, prefix=old, number=3)

    def test_r5_1(self):
        self.seed_approvals(b"approved")
        self.run_claims(REQUIRE_RECORD)

    def test_r5_2(self):
        self.seed_approvals()
        self.run_claims(REQUIRE_RECORD, status=1, extra=NO_APPROVAL)

    def test_r5_3(self):
        self.seed_approvals(b"approved")
        changed_source = b"sources/resume-2020.txt"
        (self.record / changed_source.decode("ascii")).write_bytes(SOURCE_TEXT)
        self.claims_list.write_bytes(entry(source=changed_source, status=b"approved"))
        self.run_claims(REQUIRE_RECORD, status=1, extra=NO_APPROVAL)

    def test_r5_4(self):
        self.seed_approvals(b"approved", b"withdrawn")
        self.run_claims(REQUIRE_RECORD, status=1, extra=WITHDRAWN)

    def test_r5_5(self):
        self.seed_approvals(b"approved", b"withdrawn", b"approved")
        self.run_claims(REQUIRE_RECORD)

    def test_r5_6(self):
        self.seed_approvals(b"refused")
        self.run_claims(REQUIRE_RECORD, status=1, extra=NO_APPROVAL)

    # R5.7 requires proving approvals.tsv was never opened, outside the CLI contract.

    def test_r5_8(self):
        self.seed_approvals()
        self.run_claims(REQUIRE_RECORD, REQUIRE_RECORD, status=1, extra=NO_APPROVAL)

    def test_r5_9(self):
        # Exact outputs in the R5 tests also enforce privacy. Use a folded match here
        # so the literal sentence appears only in the list, never in the draft.
        self.draft.write_bytes(SENTENCE.upper() + b"\n")
        for decisions, status, extra in (
            ((b"approved",), 0, b""),
            ((), 1, NO_APPROVAL),
            ((b"approved", b"withdrawn"), 1, WITHDRAWN),
            ((b"approved", b"withdrawn", b"approved"), 0, b""),
            ((b"refused",), 1, NO_APPROVAL),
        ):
            with self.subTest(decisions=decisions):
                self.approvals.unlink(missing_ok=True)
                self.seed_approvals(*decisions)
                proc = self.run_claims(REQUIRE_RECORD, status=status, extra=extra)
                for private in (KEY, SHOWN_A, b"approvals.tsv", SENTENCE):
                    self.assertTrue(
                        private not in proc.stdout + proc.stderr,
                        "a private value does not appear in the command's output",
                    )

    def test_r5_10(self):
        self.seed_approvals(b"approved", b"refused")
        self.run_claims(REQUIRE_RECORD)

    def test_r5_11(self):
        self.seed_approvals(b"approved", b"withdrawn", b"refused")
        self.run_claims(REQUIRE_RECORD, status=1, extra=WITHDRAWN)

    def test_r5_12(self):
        self.seed_approvals(b"withdrawn")
        self.run_claims(REQUIRE_RECORD, status=1, extra=WITHDRAWN)


if __name__ == "__main__":
    unittest.main()
