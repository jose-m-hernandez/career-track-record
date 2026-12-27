"""Symbolic links in a record folder that a command would lose (storage spec revision 12).

The lines printed are the signed ones; each command decides before its first write."""

import os

from career_track_record.barred import printed_path

# begin signed lines
LINES = {
    '1':
        'Stopped: <path> is a link that leads to no file, so nothing was changed. Get that file back (reconnect the drive or let the cloud folder download it), then run start again',
    '2':
        'cannot run: setup: <path> is a link that leads to no file, so nothing was changed. Get that file back (reconnect the drive or let the cloud folder download it), then run setup again',
    '2a':
        'cannot run: setup: <path> is a link that leads to no file, so nothing was changed. Get that file back (reconnect the drive or let the cloud folder download it), replace the link with a copy of it, then run setup again',
    '3':
        'Stopped: <path> is a link that leads to no folder, so nothing was changed. Get that folder back (reconnect the drive or let the cloud folder download it), then run start again',
    '4':
        'cannot run: setup: <path> is a link that leads to no folder, so nothing was changed. Get that folder back (reconnect the drive or let the cloud folder download it), then run setup again',
    '5':
        'Stopped: <path> is a link, so nothing was changed. Replace the link with a copy of the file it leads to, then run start again',
    '6':
        'Stopped: <path> is a link that leads to no file, so nothing was changed. Get that file back (reconnect the drive or let the cloud folder download it), replace the link with a copy of it, then run start again',
    '7':
        'Stopped: <path> is a link, so nothing was changed. Replace the link with a copy of the file it leads to, then run version again',
    '8':
        'Stopped: <path> is a link that leads to no file, so nothing was changed. Get that file back (reconnect the drive or let the cloud folder download it), replace the link with a copy of it, then run version again',
    '9':
        'Stopped: <path> is a link, so nothing was changed. Replace the link with a copy of the file it leads to, then run take-back again',
    '10':
        'Stopped: <path> is a link that leads to no file, so nothing was changed. Get that file back (reconnect the drive or let the cloud folder download it), replace the link with a copy of it, then run take-back again',
    '11':
        'Stopped: <path> is a link, so nothing was changed. Replace the link with a copy of the file it leads to, then run finish again',
    '12':
        'Stopped: <path> is a link that leads to no file, so nothing was changed. Get that file back (reconnect the drive or let the cloud folder download it), replace the link with a copy of it, then run finish again',
    '13':
        'Stopped: <path> is a link, so nothing was changed. Replace the link with a copy of the file it leads to, then run upgrade again',
    '14':
        'Stopped: <path> is a link that leads to no file, so nothing was changed. Get that file back (reconnect the drive or let the cloud folder download it), replace the link with a copy of it, then run upgrade again',
    '14a':
        'Stopped: <path> is a link that leads to no file, so nothing was changed. Get that file back (reconnect the drive or let the cloud folder download it), then run upgrade again',
    '14b':
        'Stopped: <path> is a link that leads to no file, so nothing was changed. Get that file back (reconnect the drive or let the cloud folder download it), then run upgrade again',
    '14c':
        'Stopped: <path> is a link that leads to no folder, so nothing was changed. Get that folder back (reconnect the drive or let the cloud folder download it), then run upgrade again',
    '14d':
        'Stopped: <path> is a link that leads to no file, so nothing was changed. Get that file back (reconnect the drive or let the cloud folder download it), replace the link with a copy of it, then run upgrade again',
    '15':
        'cannot run: <path> is a link, so nothing was changed. Replace the link with a copy of the file it leads to, then run note again',
    '16':
        'cannot run: <path> is a link that leads to no file, so nothing was changed. Get that file back (reconnect the drive or let the cloud folder download it), replace the link with a copy of it, then run note again',
    '17':
        'cannot run: <path> is a link, so nothing was changed. Replace the link with a copy of the file it leads to, then run trail confirm again',
    '18':
        'cannot run: <path> is a link that leads to no file, so nothing was changed. Get that file back (reconnect the drive or let the cloud folder download it), replace the link with a copy of it, then run trail confirm again',
    '19':
        'warning: the step was done, but its row could not be added to trail.csv: <path> is a link',
    '20':
        'warning: the step was done, but its row could not be added to trail.csv: <path> is a link that leads to no file',
    # Revision 18 (signed 2026-12-25, card W144 item 8): status and trail show read neither file.
    '21':
        'Stopped: <path> is a link that leads out of the application folder, so it was not read. Replace the link with a copy of the file it leads to, then run status again',
    '22':
        'cannot run: <path> is a link that leads out of the application folder, so it was not read. Replace the link with a copy of the file it leads to, then run trail show again',
    # Revision 20 (signed 2026-12-26, card item 4a): finish does not read it either.
    '23':
        'Stopped: <path> is a link that leads out of the application folder, so it was not read. Replace the link with a copy of the file it leads to, then run finish again',
}
# end signed lines

# The folders a record folder is made of, and the files start and setup look at, in the order
# one is named when several stop a run.
FOLDERS = ("sources", "record", "applications")
FILES = ("layout.txt", "README.md", "record/jobs.csv", "record/sources.csv",
         "record/facts.csv", "record/claims.csv", "record/approvals.csv", "record/terms.csv")


def leads_nowhere(path):
    """Whether ``path`` is a link with nothing at its end."""
    return os.path.islink(path) and not os.path.exists(path)


def no_file(path):
    """Whether ``path`` is a link that does not lead to a file."""
    return os.path.islink(path) and not os.path.isfile(path)


def leads_out_of(path, folder):
    """Whether ``path`` is a link whose end lies outside ``folder``, wherever that end is, and
    whether or not anything is there. Both are resolved first, so a link inside the folder that
    leads out, or a folder that is itself a link, is judged by where things really are.
    Trade-off: a file kept outside the folder behind a link is refused, not read; copy it in.
    Revisit if a posting is meant to stay elsewhere."""
    if not os.path.islink(path):
        return False
    real, root = os.path.realpath(path), os.path.realpath(folder)
    try:
        return os.path.commonpath([real, root]) != root
    except ValueError:
        # On Windows two drives have no common path, so the end is outside the folder.
        return True


def said(number, path, start=""):
    """Signed line ``number`` about ``path``, without the ``start`` the caller prints itself."""
    line = LINES[number]
    if not line.startswith(start):
        raise ValueError("line %s does not start %r" % (number, start))
    return line[len(start):].replace("<path>", printed_path(str(path)))
