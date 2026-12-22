"""Tally the names declared in file headers without relying on version history."""

from datetime import date
import os
import re
import tempfile

from career_track_record import absence, barred

EXTENSIONS = "js,hbs,html,css,scss,php,json,py,ts,tsx,java,rb"
_SKIP = {".git", "node_modules", "vendor"}
_AUTHOR = re.compile(r"@author\s+([^\r\n<*]+)")
_CREATED = re.compile(r"@created\s+([A-Za-z0-9/-]+)")
_MONTHS = "January February March April May June July August September October November December"
_CREDENTIAL_WORDS = ("credential", "secret", "token", "password", "passwd", "apikey", "api-key",
                     "api_key", "private", "id_rsa", ".env")


def _date(token):
    """Read English month names independently of the machine's locale."""
    numeric = re.fullmatch(r"(\d{4})([-/])(\d{2})\2(\d{2})", token)
    try:
        if numeric:
            return date(int(numeric[1]), int(numeric[3]), int(numeric[4])).isoformat()
        named = re.fullmatch(r"(\d{2})([a-z]+)(\d{4})", token.lower())
        short = re.fullmatch(r"(\d{2})-([a-z]{3})-(\d{4})", token.lower())
        match = named or short
        if match:
            for number, month in enumerate(_MONTHS.lower().split(), 1):
                if match[2] in (month, month[:3]):
                    return date(int(match[3]), number, int(match[1])).isoformat()
    except ValueError:
        return None
    return None


def _scan(folder, extensions, head):
    """Return (relative path, declared name, created date) rows and the three exclusions."""
    rows = []
    missing = unreadable = skipped_names = 0
    pending = [folder]
    while pending:
        with os.scandir(pending.pop()) as entries:
            for entry in entries:
                try:
                    if entry.is_dir(follow_symlinks=False):
                        if entry.name not in _SKIP:
                            pending.append(entry.path)
                        continue
                    if not entry.name.lower().endswith(extensions) or not entry.is_file(
                            follow_symlinks=False):
                        continue
                    if any(word in entry.name.lower() for word in _CREDENTIAL_WORDS):
                        skipped_names += 1
                        continue
                    with open(entry.path, encoding="utf-8", errors="replace", newline="") as source:
                        text = source.read(head)
                except OSError:
                    unreadable += 1
                    continue
                author = _AUTHOR.search(text)
                name = " ".join(author[1].split()) if author else ""
                if not name:
                    missing += 1
                    continue
                created = _CREATED.search(text)
                rows.append((os.path.relpath(entry.path, folder), name,
                             _date(created[1]) if created else None))
    return sorted(rows), missing, unreadable, skipped_names


def _control():
    with tempfile.TemporaryDirectory() as folder:
        with open(os.path.join(folder, "control.js"), "w", encoding="utf-8") as planted:
            planted.write("/** @author Dana */")
        rows, _, _, _ = _scan(folder, (".js",), 1500)
        return rows == [("control.js", "Dana", None)]


def _summary(dates):
    dated = [day for day in dates if day]
    return len(dates), len(dated), min(dated, default="-"), max(dated, default="-")


NOTICE = ("Note: these names were typed by other people into file headers. "
          "Read the output before you share it.")

_LIMITS = """Limits
A header shows who created a file, not who led, directed, reviewed or later rewrote it.
A file with no header is not evidence of anything. A header can be copied from a template.
Dates are the header's own text, not file times. Unrecognised text counts the file as undated.
Co-credited files count for each person named in a group line, so group totals can overlap."""


def _report(folder, rows, missing, unreadable, skipped_names, groups, listing):
    lines = ["%d files with an @author header under %s" % (len(rows), barred.printed_path(folder)),
             "%d files with a listed extension had no header; %d could not be read"
             % (missing, unreadable)]
    lines.append("%d files skipped because their name looks like a credential" % skipped_names)
    names = {}
    dates = {}
    for path, name, day in rows:
        key = name.casefold()
        names.setdefault(key, name)
        dates.setdefault(key, []).append(day)
    if rows:
        lines.append("Name declared in a header\tFiles with a header\tDated\tFirst created\tLast created")
        for key in sorted(names, key=lambda k: (-len(dates[k]), names[k])):
            lines.append(barred.printed_path(names[key]) + "\t%d\t%d\t%s\t%s" % _summary(dates[key]))
    for group in groups:
        matches = [day for _, name, day in rows if group.casefold() in name.casefold()]
        lines.append("group " + barred.printed_path(group)
                     + ": %d files, %d dated, %s to %s (group totals can overlap)" % _summary(matches))
    if listing is not None:
        lines.extend(barred.printed_path(path) for path, name, _ in rows
                     if listing.casefold() in name.casefold())
    if not rows:
        lines.append("DEAD   gather authors: check --ext and --head, or the tree has no author headers")
    lines.append(_LIMITS)
    return barred.Result(0 if rows else 2, True, text="\n".join(lines) + "\n")


def run(folder, ext=EXTENSIONS, head="1500", groups=(), listing=None):
    def cannot(reason):
        return barred.Result(2, False, error="cannot run: gather authors: " + reason)

    try:
        head = int(head)
        if head < 1:
            raise ValueError
    except ValueError:
        return cannot("--head needs a positive whole number")
    extensions = tuple("." + part.strip().lstrip(".").lower() for part in ext.split(",")
                       if part.strip().lstrip("."))
    if not extensions:
        return cannot("--ext needs at least one extension")
    if absence._through_link(".", folder) or not os.path.isdir(folder):
        return cannot("DIR must be a directory without symbolic links: " + barred.printed_path(folder))
    try:
        found = _control()
    except OSError:
        found = False
    if not found:
        return barred.Result(2, True, text="DEAD   gather authors: planted header not found\n"
                             + _LIMITS + "\n")
    try:
        rows, missing, unreadable, skipped_names = _scan(folder, extensions, head)
    except OSError as error:
        return cannot("cannot list DIR: " + barred.printed_path(error.filename or folder))
    except (OverflowError, MemoryError):
        return cannot("--head is too large to read")
    return _report(folder, rows, missing, unreadable, skipped_names, groups, listing)
