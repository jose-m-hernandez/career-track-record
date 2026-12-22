"""The lens pass of docs/guides/panel.md, run end to end with the fake reader.

All data is invented: the plan in examples/lens-pass-plan.txt, its inputs in
examples/panel-first and the lenses in examples/lenses. No test starts a live reader.
"""

import os
import re
import shutil
import sys
import unittest

from tests.support.cli import SRC, run_cli
from tests.support.workspace import Workspace

sys.path.insert(0, str(SRC))

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXAMPLES = os.path.join(ROOT, "examples")
PLAN = "lens-pass-plan.txt"
LENSES = ["machine-reader", "screener", "recruiter", "hiring-manager", "peer-engineer",
          "product-or-exec", "skeptic"]


def read_text(*parts):
    with open(os.path.join(*parts), encoding="utf-8") as handle:
        return handle.read()


def write_text(path, text):
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


def guide_section():
    text = read_text(ROOT, "docs", "guides", "panel.md")
    start = text.index("### Run the shipped lenses as a pass\n")
    return text[start:text.index("\n## ", start)]


def guide_lines():
    """The calibration and rules lines the guide tells the person to add."""
    blocks = re.findall(r"^```\n(.*?)^```$", guide_section(), re.S | re.M)
    assert len(blocks) == 1, len(blocks)
    return blocks[0]


class LensPass(unittest.TestCase):
    def copy_inputs(self, folder):
        # What the guide's cp command copies.
        os.makedirs(folder)
        shutil.copytree(os.path.join(EXAMPLES, "panel-first"), os.path.join(folder, "panel-first"))
        shutil.copytree(os.path.join(EXAMPLES, "lenses"), os.path.join(folder, "lenses"))
        shutil.copy(os.path.join(EXAMPLES, PLAN), folder)
        return os.path.join(folder, PLAN)

    def panel(self, *args):
        code, out, err = run_cli(["panel", *args])
        self.assertEqual(code, 0, "the panel command exited non-zero")
        return out

    def calibrate(self, root):
        plan = self.copy_inputs(os.path.join(root, "my-lens-pass"))
        self.panel("freeze", plan)
        return self.panel("run", plan)

    def version_plan(self, root, readers=None):
        plan = self.copy_inputs(os.path.join(root, "my-lens-pass-run"))
        text = read_text(plan)
        for old, new in (("calibration-only: yes\n", ""),
                         ("spend-ceiling: 56\n", "spend-ceiling: 98\n")):
            self.assertTrue(old in text, "the plan lacks a line the version run must change")
            text = text.replace(old, new)
        if readers:
            self.assertTrue("reader-1 | fake" in text, "the plan has no fake reader line to replace")
            text = text.replace("reader-1 | fake", readers)
        write_text(plan, text + guide_lines().replace("../my-calibration/", "../my-lens-pass/"))
        return plan

    def test_the_plan_names_every_shipped_lens_but_coach_site_and_crawler(self):
        shipped = {name[:-len(".lens.txt")]
                   for name in os.listdir(os.path.join(EXAMPLES, "lenses"))}
        named = re.findall(r"^  (\S+) \| lenses/(\S+)\.lens\.txt ", read_text(EXAMPLES, PLAN), re.M)
        self.assertTrue(named == [(name, name) for name in LENSES],
                        "the plan does not name the shipped lenses in order")
        self.assertTrue(shipped - set(LENSES) == {"coach", "site", "crawler"},
                        "the shipped lenses left out of the plan are not coach, site and crawler")
        ruled = re.findall(r"^  (\S+) \| PASS", guide_lines(), re.M)
        self.assertTrue(ruled == LENSES, "the guide's rules lines do not rule every lens in order")

    def test_the_first_run_calibrates_every_lens_and_reads_no_version(self):
        with Workspace() as work:
            out = self.calibrate(str(work.root))
        for number in range(1, len(LENSES) + 1):
            self.assertTrue("calibration l%d: passed" % number in out,
                            "a lens did not pass calibration")
        self.assertTrue("calibration only: no version read" in out,
                        "the first run did not report calibration only")
        self.assertFalse("document=version" in out, "the first run read a version")
        self.assertTrue("spend tally: 56 " in out, "the first run's spend tally is not 56")
        self.assertTrue("cut: no" in out, "the first run did not report cut: no")

    def test_the_version_run_gives_one_verdict_per_lens_and_none_overall(self):
        with Workspace() as work:
            root = str(work.root)
            self.calibrate(root)
            plan = self.version_plan(root)
            self.panel("freeze", plan)
            out = self.panel("run", plan)
        verdicts = re.findall(r"^rule r\d+ \((l\d)\): (\S+)", out, re.M)
        self.assertTrue(verdicts == [("l%d" % n, "PASS") for n in range(1, len(LENSES) + 1)],
                        "a lens did not give one PASS verdict, in order")
        self.assertFalse("(overall)" in out, "the version run printed an overall verdict")
        self.assertFalse("uncalibrated" in out, "the version run reported an uncalibrated lens")
        self.assertTrue("spend tally: 98 " in out, "the version run's spend tally is not 98")
        self.assertTrue("cut: no" in out, "the version run did not report cut: no")

    def test_a_live_reader_without_live_starts_nothing(self):
        with Workspace() as work:
            root = str(work.root)
            self.calibrate(root)
            marker = os.path.join(root, "started")
            stub = os.path.join(root, "stub.py")
            write_text(stub, "open(%r, 'w').close()\n" % marker)
            plan = self.version_plan(root, "reader-1 | %s %s | cost 3" % (sys.executable, stub))
            self.panel("freeze", plan)
            out = self.panel("run", plan, "--author", "Ada Quill")
            self.assertTrue("estimated spend" in out,
                            "the live run did not report an estimated spend")
            self.assertFalse(os.path.exists(marker), "a live reader started without live")
            self.assertFalse(os.path.exists(os.path.join(os.path.dirname(plan), "reads")),
                             "a live run without live wrote a reads folder")


if __name__ == "__main__":
    unittest.main()
