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


def said(number, path, start=""):
    """Signed line ``number`` about ``path``, without the ``start`` the caller prints itself."""
    line = LINES[number]
    if not line.startswith(start):
        raise ValueError("line %s does not start %r" % (number, start))
    return line[len(start):].replace("<path>", printed_path(str(path)))
