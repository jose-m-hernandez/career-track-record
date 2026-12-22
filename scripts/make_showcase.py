#!/usr/bin/env python3
"""Build the showcase case-study folder from the invented person in the test fixtures.

    python3 scripts/make_showcase.py [--out DIR]

Without --out it replaces examples/showcase/pat-example/. With --out, DIR must not exist or
be empty. Every result in the folder comes from this repository's own commands, run as child
processes with an empty home folder, so no config or list of yours is read. approve is never
run: the approvals are a hand-written invented fixture. See docs/showcase.md.

pdf/resume.pdf is built into the folder and never committed: it is not UTF-8 text, and every
committed file here has to be. .gitignore leaves it untracked."""

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
PERSON = ROOT / "tests" / "fixtures" / "people" / "pat-example"
DEFAULT_OUT = ROOT / "examples" / "showcase" / "pat-example"

README = """# Pat Example-000: an invented case study

Everyone and everything here is invented. `python3 scripts/make_showcase.py` builds this
folder, and [docs/showcase.md](../../../docs/showcase.md) says what to look at.

- [posting.txt](posting.txt): a posting from an employer that does not exist.
- `record/`: the source résumés, the suggested sentences (proposals), the claims list and the
  record of approvals (approval rows). The approval rows are written by hand: no person said
  yes, and `approve` was not run.
- `drafts/`: two versions of the résumé with the reason for each change, and
  [the journey page](drafts/journey.html) (download it and open it in a browser).
- `claim-check/`: what `claims` printed for each version:
  [claim-check/v1.txt](claim-check/v1.txt), then [claim-check/v2.txt](claim-check/v2.txt).
- `pdf/`: the page, [pdf/resume.md](pdf/resume.md), what `build` printed about its PDF, and
  after a rebuild the PDF itself, `resume.pdf`, which is not committed.
- `panel/`: a panel run with fake readers. NOT COUNTED (fake readers; scores invented). Its
  result is [panel/result-1.txt](panel/result-1.txt). `panel/reads/` holds the raw files of
  the 12 reads and can be skipped.
"""

PANEL_README = """# Panel run

NOT COUNTED (fake readers; scores invented)

Both readers are the built-in `fake`, which replies with the scores written in `plan.txt`.
No model read anything. The verdicts in `result-1.txt` test the plan's rules and say nothing
about the résumé.

`NOT COUNTED` is this case study's label, not the program's. In `result-1.txt`,
`lens l1: counted` means only that the lens passed its anchor check: the two sample documents,
one strong and one weak, got the scores the plan told the fake readers to give. Both rules are INCONCLUSIVE for the
reason the file prints: 2 valid strong-anchor reads, at least 3 needed. Its `validity` line
speaks of models; no model read anything in this run.
"""


class Stop(Exception):
    """A product command did not end the way the case study expects."""


class Product:
    """Runs this repository's track-record with nothing of the caller's environment."""

    def __init__(self, scratch, case):
        self.case = case
        empty = scratch / "empty"
        empty.mkdir()
        # An empty PATH keeps an installed pdftotext out, so the PDF checks read the same
        # way on every machine.
        self.env = {"HOME": str(empty), "XDG_CONFIG_HOME": str(empty),
                    "CTR_CONFIG_DIR": str(empty), "PATH": str(empty),
                    "PYTHONPATH": str(ROOT / "src"), "PYTHONDONTWRITEBYTECODE": "1",
                    "PYTHONIOENCODING": "utf-8", "LC_ALL": "en_US.UTF-8"}

    def run(self, *args, expect=0, log=None):
        done = subprocess.run([sys.executable, "-m", "career_track_record", *args],
                              cwd=str(self.case), env=self.env, stdin=subprocess.DEVNULL,
                              capture_output=True)
        said = (done.stdout + done.stderr).decode("utf-8")
        if done.returncode != expect:
            raise Stop("track-record %s exited %d, not %d:\n%s"
                       % (" ".join(args), done.returncode, expect, said))
        if log:
            write(self.case / log, "$ track-record %s\n%sexit status: %d\n"
                  % (" ".join(args), said, done.returncode))


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode("utf-8"))


def copy(source, target):
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(str(PERSON / source), str(target))


def build(case, scratch):
    """Fill the empty folder `case`."""
    product = Product(scratch, case)
    write(case / "README.md", README)
    copy("posting.txt", case / "posting.txt")
    copy("resume.txt", case / "record" / "sources" / "resume.txt")
    for name in ("sources/resume-2022.txt", "sources/resume-2024.txt"):
        copy(name, case / "record" / name)
    for name in ("proposals.txt", "claims-list.txt", "approvals.tsv"):
        copy("record/" + name, case / "record" / name)

    drafts = "drafts/resume.txt"
    copy(drafts, case / drafts)
    product.run("drafts", "check", drafts, log="drafts/check.txt")
    product.run("drafts", "journey", drafts, "--out", "drafts/journey.html")

    for version, expect in (("v1", 1), ("v2", 0)):
        lines = "claim-check/%s-lines.txt" % version
        (case / "claim-check").mkdir(exist_ok=True)
        product.run("drafts", "extract", drafts, version, "--out", lines, "--facts-only")
        product.run("claims", "--list", "record/claims-list.txt", "--control", "map",
                    "--require-local-sources", "--require-approval-record", lines,
                    expect=expect, log="claim-check/%s.txt" % version)

    (case / "pdf").mkdir()
    product.run("drafts", "extract", drafts, "v2", "--out", "pdf/resume.md")
    product.run("build", "pdf/resume.md", "--out", "pdf/resume.pdf", "--max-pages", "1",
                log="pdf/checks.txt")

    panel = case / "panel"
    write(panel / "README.md", PANEL_README)
    copy("posting.txt", panel / "posting.txt")
    for name in ("plan.txt", "anchor-strong.txt", "anchor-weak.txt",
                 "lenses/recruiter.lens.txt", "lenses/hiring-manager.lens.txt"):
        copy("panel/" + name, panel / name)
    shutil.copyfile(str(case / "pdf" / "resume.md"), str(panel / "resume.md"))
    product.run("panel", "freeze", "panel/plan.txt")
    product.run("panel", "run", "panel/plan.txt")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Build the showcase case-study folder.")
    parser.add_argument("--out", type=Path,
                        help="build into this new or empty folder, not examples/showcase/")
    out = parser.parse_args(argv).out
    if out is not None and out.exists() and (not out.is_dir() or any(out.iterdir())):
        print("cannot run: --out needs a new or empty folder", file=sys.stderr)
        return 2
    target = (out or DEFAULT_OUT).resolve()
    with tempfile.TemporaryDirectory(prefix="showcase-") as temp:
        scratch = Path(temp).resolve()
        case = scratch / "case"
        case.mkdir()
        try:
            build(case, scratch)
        except Stop as stop:
            print("cannot run: %s" % stop, file=sys.stderr)
            return 1
        # Only now replace the old folder, so a failed build leaves it as it was.
        if out is None and target.exists():
            shutil.rmtree(str(target))
        shutil.copytree(str(case), str(target), dirs_exist_ok=True)
    print("showcase built")
    return 0


if __name__ == "__main__":
    sys.exit(main())
