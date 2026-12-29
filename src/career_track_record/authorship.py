"""Count raw author identities in committed history, without reading working files."""

from collections import Counter
import os
from pathlib import Path
import re
import tempfile

from career_track_record import barred, record_folder


LEFT_OUT = ("Left out of lines and surviving: lockfiles, vendored and built folders, "
            "snapshots, minified files, images, archives, other binaries and bulk data files.")
LIMITS = ("Limits: A commit identity does not tell you who typed the work. AI-assisted and "
          "pasted work carries the author's address. Line counts do not measure effort or value. "
          "Squash merges and co-author trailers can hide or move credit. Rewritten or imported "
          "history shows the rewrite or import, not the original work.")
_SKIP_DIRS = set("vendor vendors third_party third-party node_modules dist build target out "
                 "coverage .next .venv __snapshots__ snapshots".split())
_SKIP_TYPES = set("lock snap snapshot png jpg jpeg gif svg webp ico bmp tif tiff avif pdf zip "
                  "tar gz tgz bz2 xz 7z rar jar war zst csv tsv parquet arrow feather sql "
                  "jsonl ndjson sqlite sqlite3 db dump".split())
_LOCKS = set("package-lock.json npm-shrinkwrap.json pnpm-lock.yaml yarn.lock bun.lockb "
             "go.sum pipfile.lock composer.lock".split())


class _CannotRun(Exception):
    pass


def _git(directory, verb, *args, pre=()):
    code, data = record_folder.history_git(directory, *pre, verb, *args)
    if code:
        reason = " (check the repository and its HEAD)" if verb == "rev-parse" else ""
        raise _CannotRun("git %s exited %d%s" % (verb, code, reason))
    return data


def _isolate(repo, scratch):
    # Read only repository metadata in the original location. A private bare Git directory
    # sees the pinned commit and object store, never local drivers, hooks, index or remotes.
    info = _git(repo, "rev-parse", "--path-format=absolute", "--git-common-dir",
                "--is-shallow-repository", "--show-object-format", "--verify", "HEAD^{commit}",
                pre=("-c", "safe.bareRepository=explicit"))
    common, shallow, algorithm, head = info.rstrip(b"\n").rsplit(b"\n", 3)
    if shallow != b"false":
        raise _CannotRun("shallow repository has incomplete history")
    keys = _git(repo, "config", "--local", "--includes", "--name-only", "-z", "--list",
                pre=("-c", "safe.bareRepository=explicit"))
    objects = Path(os.fsdecode(common)) / "objects"
    if (any(key.lower() == b"extensions.partialclone" or key.lower().endswith(b".promisor")
            for key in keys.split(b"\0")) or any((objects / "pack").glob("*.promisor"))):
        raise _CannotRun("partial clone may have missing objects")
    if b"\n" in common or algorithm not in (b"sha1", b"sha256"):
        raise _CannotRun("unsupported Git object store")
    root = Path(scratch)
    (root / "refs").mkdir()
    (root / "objects/info").mkdir(parents=True)
    (root / "objects/info/alternates").write_bytes(os.fsencode(objects) + b"\n")
    (root / "HEAD").write_bytes(head + b"\n")
    (root / "config").write_bytes(b"[core]\n bare = true\n repositoryformatversion = 1\n"
                                  b"[extensions]\n objectformat = " + algorithm + b"\n")


def _kind(raw):
    parts = os.fsdecode(raw).casefold().split("/")
    name = parts[-1]
    ext = name.rpartition(".")[2]
    if (_SKIP_DIRS.intersection(parts[:-1]) or name in _LOCKS or ext in _SKIP_TYPES
            or ".min." in name or name.endswith("-lock.json")):
        return None
    if (ext in ("md", "mdx", "rst", "txt", "adoc") or "docs" in parts[:-1]
            or name in ("readme", "license", "changelog")):
        return "docs"
    if ext in ("json", "xml", "yaml", "yml", "toml", "ini") or "data" in parts[:-1]:
        return "data"
    return "code"


def _history(root):
    data = _git(root, "log", "--no-ext-diff", "--no-textconv", "--no-use-mailmap",
                "--format=%H%x00%ae%x00%as%x00%P", "-z", "HEAD", "--")
    fields = iter(data.split(b"\0")[:-1])
    history = {}
    for sha in fields:
        address = next(fields).decode("utf-8", "replace").casefold()
        date = next(fields).decode("ascii")
        history[sha] = (address, date, b" " in next(fields))
    return history


def _share(mine, total):
    return "%d of %d (%s)" % (mine, total, "%.0f%%" % (100 * mine / total)
                              if total else "no share")


def _commits(history, emails):
    counts = Counter()
    dates = []
    including = 0
    for address, date, merge in history.values():
        mine = address in emails
        including += mine
        if not merge:
            counts[None if mine else address] += 1
            if mine:
                dates.append(date)
    years = Counter(day[:4] for day in dates)
    rank = 1 + sum(n > len(dates) for n in counts.values())
    return [
        "Commits: %d at HEAD, %d non-merge, mine %s, mine including merges %d"
        % (len(history), sum(counts.values()), _share(len(dates), sum(counts.values())), including),
        "Non-merge rank: %s. Your addresses count as one. Another person's two addresses "
        "count as two. All views ignore .mailmap."
        % ("%d of %d" % (rank, len(counts)) if dates else "unranked"),
        ("My non-merge author dates: first %s, last %s, by year %s"
         % (min(dates), max(dates), ", ".join("%s %d" % pair for pair in sorted(years.items())))
         if dates else "No non-merge author dates."),
    ]


# A moved file that keeps at least half its content counts only its changed lines. Both the
# threshold and no limit (-l0) are spelled out, so a Git default or setting cannot change a count.
_DIFF = ("--numstat", "-z", "--find-renames=50%", "-l0", "--no-ext-diff", "--no-textconv")


def _lines(root, mine):
    data = _git(root, "log", "--no-merges", "--format=%x00%H", *_DIFF, "HEAD", "--")
    added = deleted = total = 0
    # An empty NUL field introduces a commit id. Only the first stat has a newline prefix.
    fields = iter(data.split(b"\0")[:-1])
    for row in fields:
        if not row:
            owned = next(fields) in mine
            continue
        plus, minus, path = row.split(b"\t", 2)
        if not path:
            # A rename has no path in its row: the old and new paths are the next two fields.
            # Take both before any row is skipped (a binary file is), or later rows are misread.
            next(fields)
            path = next(fields)
        if plus.strip() != b"-" and _kind(path):
            total += int(plus)
            if owned:
                added += int(plus)
                deleted += int(minus)
    return "Lines (non-merge): I added %s, deleted %d, net %+d" % (
        _share(added, total), deleted, added - deleted)


def _surviving(root, mine):
    # Diff against the empty tree so Git applies its binary test even to unchanged files.
    # The empty tree has no file to rename from, so every row here carries its own path.
    empty = _git(root, "hash-object", "-t", "tree", "--stdin").strip()
    stats = _git(root, "diff", *_DIFF, empty, "HEAD", "--")
    files = {}
    for row in stats.split(b"\0")[:-1]:
        plus, _, path = row.split(b"\t", 2)
        kind = _kind(path)
        if plus not in (b"-", b"0") and kind:
            files[path] = (kind, int(plus))
    counts = Counter()
    total = 0
    tree = _git(root, "ls-tree", "-rz", "HEAD")
    for entry in tree.split(b"\0")[:-1]:
        meta, path = entry.split(b"\t", 1)
        if not meta.startswith(b"100") or path not in files:
            continue
        kind, expected = files[path]
        before = total
        # Blame follows a renamed file unless told not to. No -M or -C, so a moved line is the
        # mover's.
        blame = _git(root, "blame", "--incremental", "-w",
                     "--no-textconv", "--no-ext-diff",
                     "HEAD", "--", os.fsdecode(path))
        for line in blame.split(b"\n"):
            match = re.fullmatch(rb"([0-9a-f]+) \d+ \d+ (\d+)", line)
            if match:
                size = int(match[2])
                total += size
                if match[1] in mine:
                    counts[kind] += size
        if total - before != expected:
            raise _CannotRun("git blame returned an incomplete line count")
    return ("Surviving at HEAD: mine %s, code %d, docs %d, data %d. "
            "Blame ignores whitespace, follows a renamed file and credits moved lines to the mover."
            % (_share(sum(counts.values()), total), counts["code"], counts["docs"], counts["data"]))


def _positions(emails, addresses):
    return ", ".join(str(i) for i, a in enumerate(emails, 1) if a not in addresses)


def run(repos, emails, listing):
    results = []
    label = "Repository 1"
    try:
        with tempfile.TemporaryDirectory() as scratch:
            read = []
            # Every history is read first: an address is DEAD only if no repository has it.
            for number, repo in enumerate(repos, 1):
                label = "Repository %d" % number
                root = os.path.join(scratch, str(number))
                os.mkdir(root)
                _isolate(os.path.abspath(repo), root)
                history = _history(root)
                read.append((label, root, history, {item[0] for item in history.values()}))
            found = set().union(*(addresses for _, _, _, addresses in read))
            nowhere = _positions(emails, found)
            for label, root, history, addresses in read:
                lines = [label]
                missing = _positions(emails, addresses)
                if listing:
                    lines.extend(barred.printed_path(a) for a in sorted(addresses))
                elif not nowhere and not addresses.intersection(emails):
                    lines.append("No commit here for any --email address, so no share is counted.")
                else:
                    if missing:
                        lines.append("No commit here for --email number %s." % missing)
                    if not nowhere:
                        mine = {sha for sha, item in history.items() if item[0] in emails}
                        lines.extend(_commits(history, emails))
                        lines.extend([_lines(root, mine), _surviving(root, mine)])
                if not nowhere:
                    lines.extend([LEFT_OUT, LIMITS])
                results.append("\n".join(lines))
    except (_CannotRun, record_folder._GitUnavailable) as exc:
        return barred.Result(2, False, error="cannot run: %s: %s" % (label, exc))
    except (OSError, ValueError, StopIteration):
        return barred.Result(2, False, error="cannot run: %s: cannot read Git history" % label)
    if nowhere:
        results.append("DEAD   no commit in any repository for --email number %s. "
                       "Try --list-identities." % nowhere)
    return barred.Result(2 if nowhere else 0, True, text="\n\n".join(results) + "\n")
