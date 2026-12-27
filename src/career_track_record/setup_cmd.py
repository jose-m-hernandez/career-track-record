"""``track-record setup``: choose your record folder.

Asks once where the record folder is (or takes it from --folder), refuses a folder git
tracks, makes the folder with the layout `start` uses (layout.txt, README.md, sources/, record/
with its tables, applications/), and writes a small config naming it. An earlier record folder
is left as it is. It runs no check and writes nothing else. A record folder this run made is
removed again when the run fails before the config names it. Output goes through the ``out`` and
``err`` functions the command line hands in, so output failures end as they do for every
command."""

import os
import shutil
import sys

from career_track_record import config, record_folder, storage
from career_track_record.barred import printed_path

LAYOUT = (
    ("sources", "old résumés, letters and notes you collect here; approve reads them"),
    ("record", "your tables: claims.csv, approvals.csv, jobs.csv, sources.csv, facts.csv, "
               "terms.csv"),
    ("applications", "one folder per job, made by start: the posting, your versions, reader "
                     "tests and the files to send"),
)
LAYOUT_FILES = (
    ("layout.txt", "which layout this record folder uses"),
    ("README.md", "what every file and column is"),
)
# The folders setup made before the record folder had layout.txt. A record folder that holds
# only these and the layout's own folders is new, not an earlier one: start and setup lay it
# out without asking, and nothing in it is moved.
EARLIER_LAYOUT = ("postings", "drafts", "plans")
FILES = (
    ("postings/", "job postings you save to scan together (keywords reads them by default)"),
    ("barred-list.txt", "your barred wording list (barred)"),
    ("tone-rules.json", "your tone rules (tone; the shipped rules are used without it)"),
)
NEXT = ("next: start an application with track-record start (docs/guides/start.md), or list "
        "the folders you want to gather from (docs/guides/gather.md)")
OPTION_2_WARNING = ('Files in this folder stay private only while git ignores it. '
                    'Do not run "git add -f" or "git clean -x" on it, and a fresh clone '
                    'will not carry it.')
MAX_TRIES = 3
SHOWN = (("barred --list", "barred-list.txt"), ("claims --list", "claims-list.txt"),
         ("tone --rules", "tone-rules.json"), ("keywords --postings", "postings"),
         ("keywords --terms", "terms.tsv"))


class _Stop(Exception):
    """Setup ends with this exit code; the line (if any) is already written."""

    def __init__(self, code):
        Exception.__init__(self, code)
        self.code = code


def _is_terminal(stream):
    try:
        return stream is not None and stream.isatty()
    except (OSError, ValueError):
        return False


def absolute(path):
    """``~`` expanded, a relative path made absolute against the current directory."""
    return os.path.abspath(os.path.expanduser(path))


class _Session:
    def __init__(self, out, err, environ):
        self.out = out
        self.err = err
        self.environ = environ
        self.made = set()  # the folders this run's own mkdir made

    def refuse(self, code, text):
        self.err(text + "\n")
        raise _Stop(code)

    def ask(self, prompt):
        """Write the prompt and read one line; None at the end of input."""
        self.err(prompt)
        try:
            line = sys.stdin.readline()
        except (OSError, ValueError, UnicodeDecodeError):
            return None
        return line if line != "" else None


def show(out, err, environ=None):
    """``setup --show``: the seven fixed lines, reading only."""
    try:
        path, folder = config.read_config(environ)
    except config.ConfigError as exc:
        err(exc.line() + "\n")
        return 2
    if folder is None:
        out("config: %s (not found)\n" % printed_path(config.config_path(environ)))
        out("record folder: none\n")
        for label, _name in SHOWN:
            out("%s: none\n" % label)
        return 0
    lines = ["config: %s (found)" % printed_path(path),
             "record folder: %s (not checked)" % printed_path(folder)]
    for label, name in SHOWN:
        lines.append("%s: %s (not checked)"
                     % (label, printed_path(storage.resolve(folder, name))))
    out("\n".join(lines) + "\n")
    return 0


def _choose(session):
    """The question: three choices, the first the default. Returns the chosen folder
    (absolute)."""
    try:
        here = os.getcwd()
    except OSError:
        session.refuse(2, "cannot run: setup: cannot read the current directory")
    default = os.path.join(os.path.expanduser("~"), "career-record")
    inside = os.path.join(here, "my-record")
    session.err("Where should your record folder be?\n"
                "  1. A folder outside any git repository (recommended: git pushes only "
                "files inside a repository): %s\n"
                "  2. A folder here, kept out of git (for people working inside a clone of "
                "this project): %s\n"
                "  3. Another folder: you type its path\n" % (printed_path(default),
                                                              printed_path(inside)))
    for _try in range(MAX_TRIES):
        answer = session.ask("Choice [1]: ")
        if answer is None:
            break
        answer = answer.strip()
        if answer in ("", "1"):
            return default
        if answer == "2":
            session.err(OPTION_2_WARNING + "\n")
            return inside
        if answer == "3":
            typed = session.ask("Path: ")
            if typed is None:
                break
            typed = typed.rstrip("\r\n")
            if typed.strip() != "":
                return absolute(typed)
        session.err("Not a choice.\n")
    session.refuse(2, "cannot run: setup: no valid answer")


def _keep_it(session, folder):
    """True to keep the folder the config names. False goes on to the question."""
    session.err("Record folder: %s\n" % printed_path(folder))
    for _try in range(MAX_TRIES):
        answer = session.ask("Keep it? [Y/n] ")
        if answer is None:
            break
        answer = answer.strip()
        if answer in ("", "Y", "y"):
            return True
        if answer in ("N", "n"):
            return False
        session.err("Not a choice.\n")
    session.refuse(2, "cannot run: setup: no valid answer")


def _check_folder(session, folder, asked):
    """Steps 3 and 4: it must not be a file, and git must not track it. ``asked`` is True
    when setup asked its question, which changes the end of a refusal's line. A record folder
    with a newer layout, or a folder inside one that has no layout.txt of its own, is refused
    before anything is written."""
    try:
        storage.refuse_newer_holding(folder)
    except storage.NewerLayoutError as exc:
        session.refuse(2, "cannot run: setup: %s" % exc)
    try:
        exists = os.path.lexists(folder)
        is_folder = os.path.isdir(folder)
    except (OSError, ValueError):
        exists, is_folder = False, False
    if exists and not is_folder:
        session.refuse(2, "cannot run: setup: %s is not a folder" % printed_path(folder))
    refused = record_folder.refusal(record_folder.decide(folder), asked)
    if refused is not None:
        session.refuse(*refused)


def _check_files(session, folder, config_file):
    """Stop before anything is written when a folder sits where a file belongs: the config,
    a file of the layout, or a file that FILES names. An earlier record folder is not laid
    out, so only its config is looked at. A folder at layout.txt is refused when the layout
    number is read."""
    from career_track_record import application
    if os.path.isdir(config_file):
        session.refuse(2, "cannot run: setup: cannot write the config")
    if application._earlier_if_told(folder):
        return
    names = [name for name, _meaning in LAYOUT_FILES if name != storage.LAYOUT_FILE]
    names.extend("record/" + name for name in application.TABLE_COLUMNS)
    names.extend(name for name, _meaning in FILES if not name.endswith("/"))
    for name in names:
        path = os.path.join(folder, *name.split("/"))
        if os.path.isdir(path):
            session.refuse(2, "cannot run: setup: %s"
                           % (application.NOT_A_FILE % printed_path(path)))


def _check_config_place(session, path):
    """Stop before anything is made when the config cannot be written: the folder it goes in,
    or the nearest folder above it that exists, must be a folder this account can write into
    and search. Checked by access rights, so a write that fails for another reason after this
    (a full disk, say) still comes after the record folder is made; ``_remove_if_made`` then
    takes a new one away again."""
    place = os.path.dirname(path)
    while not os.path.lexists(place):
        above = os.path.dirname(place)
        if above == place:
            break
        place = above
    if not os.path.isdir(place) or not os.access(place, os.W_OK | os.X_OK):
        session.refuse(2, "cannot run: setup: cannot write the config")


def _make_folder(session, path, parents=False):
    """Create ``path`` with mode 0700 when it does not exist; an existing folder keeps its
    mode. Exits 2 naming ``path`` on any failure."""
    try:
        if os.path.isdir(path):
            return
        if parents:
            os.makedirs(os.path.dirname(path), exist_ok=True)
        os.mkdir(path, 0o700)
        session.made.add(path)
        os.chmod(path, 0o700)
    except (OSError, ValueError):
        session.refuse(2, "cannot run: setup: cannot create %s" % printed_path(path))


def _remove_if_made(session, folder):
    """After a failure, remove the record folder, and only when this run's own mkdir made it.
    A folder that was there before the run, empty or not, is never touched: it may hold the
    person's files. Folders made above the record folder stay, being outside it. A removal that
    fails says nothing, so the failure that led here keeps its line and exit code."""
    if folder in session.made:
        shutil.rmtree(folder, ignore_errors=True)


def _check_dead_links(session, folder):
    """Stop before anything is written, the config included, at a link that leads nowhere."""
    from career_track_record import application
    try:
        line = application.dead_link_line(folder, "setup")
    except (application.ApplicationError, storage.StorageError, OSError) as exc:
        session.refuse(2, "cannot run: setup: %s" % exc)
    if line is not None:
        session.refuse(2, line)


def _create(session, folder):
    """The record folder and its layout folders, each with mode 0700, then the layout's files
    and tables, as ``start`` makes them. Returns (whether the layout is there, lines to print).
    An earlier record folder is left as it is, with a line that names ``upgrade``."""
    # setup is imported by application, which lays the folder out; imported here, not above.
    from career_track_record import application
    _make_folder(session, folder, parents=True)
    try:
        earlier = application.earlier_folder(folder)
    except storage.StorageError as exc:
        session.refuse(2, "cannot run: setup: %s" % exc)
    if earlier:
        return False, ["%s is a record folder from an earlier version of track-record; nothing in it "
                "was changed. Run \"track-record upgrade --folder %s\" to see what would "
                "change." % (printed_path(folder), printed_path(folder))]
    for name, _meaning in LAYOUT:
        if not os.path.islink(os.path.join(folder, name)):
            _make_folder(session, os.path.join(folder, name))
    try:
        said = application.ensure_folder(folder, session.environ, full_paths=True)
    except (application.ApplicationError, storage.StorageError, OSError) as exc:
        session.refuse(2, "cannot run: setup: %s" % exc)
    return True, [line for line in said if not line.startswith("made your record folder")]


def run(folder_option, out, err, environ=None):
    """``setup`` and ``setup --folder PATH`` (``folder_option`` is the PATH or None).
    Returns the exit code."""
    session = _Session(out, err, environ)
    try:
        return _run(session, folder_option)
    except _Stop as stop:
        return stop.code


def _run(session, folder_option):
    asking = folder_option is None
    if asking and not (_is_terminal(sys.stdin) and _is_terminal(sys.stderr)):
        session.refuse(2, "cannot run: setup needs --folder when it is not run in a terminal")
    try:
        path, old = config.read_config(session.environ)
        invalid = None
    except config.ConfigError as exc:
        path, old, invalid = config.config_path(session.environ), None, exc
    if invalid is not None and asking:
        session.refuse(2, "cannot run: setup: the config is not valid (%s); give --folder to "
                          "replace it" % invalid.reason)
    if asking:
        if old is not None and _keep_it(session, old):
            folder = old
        else:
            folder = _choose(session)
    else:
        folder = absolute(folder_option)
    if "\0" in folder:
        session.refuse(2, "cannot run: setup: cannot create %s" % printed_path(folder))
    keep = old is not None and folder == old
    _check_folder(session, folder, asking)
    _check_dead_links(session, folder)
    _check_files(session, folder, path)
    if not keep:
        # write_config refuses these too, but only after the record folder is made. Both checks
        # read access rights, so they stop what they can see before anything is made, the
        # folders above the record folder included.
        try:
            storage.refuse_read_only(path)
        except PermissionError:
            session.refuse(2, "cannot run: setup: cannot write the config")
        _check_config_place(session, path)
    # The undo ends with the config write: from then on the config names the folder, so a later
    # failure (printing the summary, say) must leave it where it is.
    try:
        laid_out, notes = _create(session, folder)
        if not keep:
            try:
                config.write_config(folder, session.environ)
            except config.ConfigWriteError:
                session.refuse(2, "cannot run: setup: cannot write the config")
    except Exception:
        _remove_if_made(session, folder)
        raise
    # "Setup done." only when the layout is there; an earlier folder gains nothing.
    first = "Setup done." if laid_out else "Config written; nothing was made in the record folder."
    lines = [first, "config: %s" % printed_path(path),
             "record folder: %s" % printed_path(folder)]
    if laid_out:
        for name, meaning in LAYOUT_FILES + tuple((name + "/", meaning)
                                                  for name, meaning in LAYOUT):
            lines.append("  %-15s%s" % (name, meaning))
        lines.append("Create these in your record folder when you need them; the commands "
                     "look for them there:")
        for name, meaning in FILES:
            lines.append("  %-18s%s" % (name, meaning))
    lines.extend(notes)
    if laid_out:
        lines.append(NEXT)
    if old is not None and not keep:
        lines.append("The old folder is unchanged: %s" % printed_path(old))
    session.out("\n".join(lines) + "\n")
    return 0
