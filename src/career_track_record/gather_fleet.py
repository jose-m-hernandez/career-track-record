"""Count distinct repositories declaring a package family in one dependency snapshot."""

import gzip
import hashlib
import json
import re
import tempfile
import zlib
from datetime import date
from pathlib import Path

from career_track_record import barred


def _rows(entry, shape_a):
    if shape_a:
        if not isinstance(entry, dict) or not isinstance(entry.get("usage"), list):
            raise ValueError("expected a package usage list")
        for item in entry["usage"]:
            if not isinstance(item, dict):
                raise ValueError("invalid usage row")
            yield item.get("repo"), item.get("spec", "")
    elif isinstance(entry, list):
        for repo in entry:
            yield repo, ""
    elif isinstance(entry, dict):
        for repo, versions in entry.items():
            if not isinstance(versions, list):
                raise ValueError("expected a list of versions")
            for version in versions:
                if not isinstance(version, str):
                    raise ValueError("invalid version")
                yield repo, version.rsplit("/", 1)[-1]
    else:
        raise ValueError("expected a repo map or list")


def _invalid_number(value):
    raise ValueError("invalid JSON number")


def _count(path, prefix, excluded):
    raw = path.read_bytes()
    try:
        data = gzip.decompress(raw) if path.suffix == ".gz" else raw
    except (OSError, EOFError, zlib.error) as exc:
        raise ValueError("not valid gzip") from exc
    try:
        snapshot = json.loads(data, parse_constant=_invalid_number)
    except (ValueError, RecursionError) as exc:
        raise ValueError("not valid JSON") from exc
    if not isinstance(snapshot, dict):
        raise ValueError("not a JSON object")

    # In a repo map, even a package named "packages" maps repos to lists.
    groups = snapshot.get("packages")
    shape_a = isinstance(groups, dict) and (
        not groups or any(isinstance(v, dict) for v in groups.values()))
    packages = groups.get("node", {}) if shape_a else snapshot
    if not isinstance(packages, dict):
        raise ValueError("expected a node package map")
    repos = set()
    counts = []
    empty = []
    rows = 0
    for package, entry in packages.items():
        if not package.startswith(prefix):
            continue
        declaring = set()
        majors = set()
        for repo, spec in _rows(entry, shape_a):
            if not isinstance(repo, str) or not repo or not isinstance(spec, str):
                raise ValueError("invalid repo or spec")
            if repo in excluded:
                continue
            rows += 1
            declaring.add(repo)
            match = re.search(r"(\d+)\.", spec.lstrip("^~>=<v "))
            if match:
                majors.add(int(match.group(1)))
        if not declaring:
            empty.append(package)
            continue
        repos.update(declaring)
        counts.append((package, len(declaring), majors))
    if not counts and not empty:
        raise ValueError("prefix %r matched no package (the file may be the other shape "
                         "or another ecosystem)" % prefix)
    return raw, shape_a, repos, counts, empty, rows


def _control():
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "control.json"
        path.write_bytes(b'{"lib-one":["app-one","app-two","app-one"],"other":["app-three"]}')
        _, _, repos, _, _, _ = _count(path, "lib-", set())
        return repos == {"app-one", "app-two"}


def _report(path, prefix, excluded, snapshot_date, show_list, result):
    raw, shape_a, repos, counts, empty, rows = result
    name = barred.printed_path(path.name)
    omitted = ", ".join(map(barred.printed_path, excluded))
    when = ("snapshot date (declared by you): " + snapshot_date if snapshot_date
            else "snapshot date: not declared")
    ecosystem = "node (shape A)" if shape_a else "repo map (shape B)"
    lines = [
        "file: %s   sha256 %s   bytes %d   %s" % (name, hashlib.sha256(raw).hexdigest(),
                                                 len(raw), when),
        "ecosystem read: %s   prefix: %r  (plain string prefix)" % (ecosystem, prefix),
        "excluded repos: " + (omitted or "none"),
    ]
    if repos:
        lines.append("matched %d packages, %d declaration rows, %d DISTINCT declaring repos"
                     % (len(counts), rows, len(repos)))
    counts.sort(key=lambda item: (-item[1], item[0]))
    for package, count, majors in counts[:5]:
        line = "  %s    repos %d" % (barred.printed_path(package), count)
        if majors:
            line += " | version majors %d-%d" % (min(majors), max(majors))
        lines.append(line)
    for package in sorted(empty):
        lines.append("no declaring repo left after exclusion: " + barred.printed_path(package))
    if show_list and repos:
        lines.append("declaring repos: " + ", ".join(map(barred.printed_path, sorted(repos))))
    subject = "%d repos declare" % len(repos) if repos else "no repos declare"
    if len(repos) == 1:
        subject = "1 repo declares"
    lines.append('claim this supports: "%s a package starting %s in %s (snapshot date %s)%s"'
                 % (subject, barred.printed_path(prefix), name, snapshot_date or "not declared",
                    ", excluding " + omitted if omitted else ""))
    lines.append("not a claim about: use, deployment, or who wrote the code in those repos")
    return barred.Result(0 if repos else 1, True, text="\n".join(lines) + "\n")


def run(declaration, environ=None, *, prefix, excluded=(), snapshot_date=None, show_list=False):
    """Use the gather calling convention. Only the snapshot and a temporary control are read."""
    if snapshot_date is not None:
        try:
            if date.fromisoformat(snapshot_date).isoformat() != snapshot_date:
                raise ValueError
        except ValueError:
            return barred.Result(2, False, error="cannot run: --snapshot-date needs a real "
                                 "date (YYYY-MM-DD)")
    try:
        alive = _control()
    except Exception:
        alive = False
    if not alive:
        return barred.Result(2, True, text="DEAD   fleet: two-repo control failed\n")

    path = Path(declaration)
    try:
        result = _count(path, prefix, set(excluded))
        return _report(path, prefix, excluded, snapshot_date, show_list, result)
    except FileNotFoundError:
        reason = "no such file"
    except OSError:
        reason = "cannot read file"
    except ValueError as exc:
        reason = str(exc)
    return barred.Result(2, False, error="cannot run: %s: %s"
                         % (barred.printed_path(declaration), reason))
