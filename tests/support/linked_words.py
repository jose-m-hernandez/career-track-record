"""The lines and guide sentences of storage spec revision 12, as signed. Tests compare
what a command prints with these."""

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

GUIDE = {
    '22':
        'A link to something that is not there, at `layout.txt`, `README.md`, `sources/`, `record/`, `applications/` or one of the six tables `setup` writes in `record/` (`jobs.csv`, `sources.csv`, `facts.csv`, `claims.csv`, `approvals.csv`, `terms.csv`), stops `setup` and `start` before anything is written.',
    '22a':
        'One of the links to nothing named above stops `setup` on such a folder too, before anything is written.',
    '23':
        'In your record folder, a command that would put a plain file where you have a symbolic link stops instead and changes nothing. There are three exceptions. With `trail.csv`, `version`, `finish`, `approve` and `build` do their step and, when there is a row to add, warn that it was not added. A settings file that is inside your record folder (as when that folder is your home folder) can still be replaced by `setup` or `start`. In unusual cases, such as two `start` runs at once, `start` keeps a linked `record/sources.csv` but stops only after it has written other files, although its message says that nothing was changed. A command that puts a new file where there was a hard link (one file under two names) does not stop or warn for it: the two names become two separate files.',
    '24':
        'If `trail.csv` is a link, `note` and `trail confirm` write nothing. A run of `note` or `trail confirm` that would have added a row exits `2`, and so does one that has to read a link that leads to no file. `version`, when it adds a version, `finish`, when every check passes, and `approve` and `build`, when they have a row to add, do their step and warn that the row was not added.',
}
