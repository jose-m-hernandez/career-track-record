"""``track-record report APP --html``: one self-contained HTML page of an application's trail.

The page holds a step board (the steps ``status`` lists), the open steps that wait on the
person, a timeline of every trail row that can be filtered by kind and by actor, the check
rows with their sha256, and the changes between any two versions of the résumé and of the
letter. Its styles and its short script are inside the file: it has no link, src or event
attribute, loads nothing and works opened from the disk. Every piece of text is HTML-escaped,
and an address written in a row is plain text. A row
still waiting for the person to confirm its words shows an "unconfirmed" badge, and its words
are withheld. Behaviour: docs/specs/decision-trail.md: revision 1 is signed (sha256
73b0ba104f7c...), and its appended Revision 2 is the unsigned part.
"""

import html
import os

from career_track_record import application, drafts_journey, storage, trail

FILE = "report.html"
OUT_EXISTS = "--out names a path that already exists"
LINKED_REPORT = "report.html in the application folder is a link, so it is not written"
# What an evidence cell shows when the page cannot tell that it is safe to show.
NOT_SHOWN = "evidence is not a file inside this record folder; see trail.csv"
# The one line that says the trail is not complete. approve and build add a row only for a file
# directly in an application's folder; a withdrawal adds none. Change it only with the signed
# spec revision that says so, since the report page and the guide must agree with it.
NOT_RECORDED = ("This trail is not complete: approve and build add a row only when the file "
                "they are given is directly in this application's folder, and withdrawals are "
                "not recorded.")
TITLE = {"resume": "Résumé", "letter": "Letter"}

_STYLE = """
body{font:15px/1.45 system-ui,-apple-system,"Segoe UI",sans-serif;margin:0;color:#1d1d1f;
background:#fafaf8}
main{max-width:1040px;margin:0 auto;padding:24px 20px 48px}
h1{font-size:22px;margin:0 0 4px}h2{font-size:17px;margin:28px 0 8px}
.quiet{color:#666}.card{background:#fff;border:1px solid #ddd;border-radius:8px;padding:12px}
table{border-collapse:collapse;width:100%;background:#fff}
th,td{border-bottom:1px solid #e4e4e0;padding:6px 8px;text-align:left;vertical-align:top}
th{font-size:13px;color:#555;font-weight:600}
.board{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:8px}
.step{border:1px solid #ddd;border-radius:8px;padding:8px 10px;background:#fff}
.step.done{border-left:5px solid #2e7d32}.step.left{border-left:5px solid #b26a00}
.badge{display:inline-block;font-size:12px;border-radius:10px;padding:1px 8px;
background:#eee;margin-right:4px}
.badge.unconfirmed{background:#fde2c8;color:#7a3e00}.badge.confirmed{background:#dcefdc}
.sha{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:12px;word-break:break-all}
.removed{background:#fde8e8;text-decoration:line-through}.added{background:#e3f4e3}
.filters label{margin-right:14px}
li,p,h1,.card,.step,.added,.removed{overflow-wrap:anywhere}
#timeline td:nth-child(5),#timeline td:nth-child(6),#timeline td:nth-child(8),
#timeline td:nth-child(9),#checks td:nth-child(2),#checks td:nth-child(3){overflow-wrap:anywhere}
select{max-width:100%}
[hidden]{display:none!important}
@media (max-width:800px){
main{padding:16px 12px 40px}
.rows thead{display:none}
.rows,.rows tbody,.rows tr,.rows td{display:block;width:auto}
.rows tr{border:1px solid #e4e4e0;border-radius:8px;margin:0 0 8px;padding:4px 0;background:#fff}
.rows td{border:0;padding:2px 10px;overflow-wrap:anywhere}
.rows td:empty{display:none}
.rows td::before{font-size:12px;color:#555;font-weight:600}
LABELS}
"""

# On a narrow screen each row of the timeline and the Checks table stands as a card, one
# cell a line, with the cell's column name before it, so no row is wider than the screen.
TIMELINE_COLUMNS = ("Id", "When", "Actor", "Kind", "What", "Why", "From &rarr; to", "Evidence",
                    "Refs", "Corrects")
CHECK_COLUMNS = ("Id", "What", "Evidence", "sha256")
_STYLE = _STYLE.replace("LABELS", "".join(
    '#%s td:nth-child(%d)::before{content:"%s: "}\n' % (table, number, label.replace(
        "&rarr; ", "\\2192  "))
    for table, columns in (("timeline", TIMELINE_COLUMNS), ("checks", CHECK_COLUMNS))
    for number, label in enumerate(columns, 1)))

_SCRIPT = """
(function(){
  function apply(){
    var kind=document.getElementById('kind').value;
    var actor=document.getElementById('actor').value;
    var rows=document.querySelectorAll('#timeline tbody tr');
    for(var i=0;i<rows.length;i++){
      var r=rows[i];
      r.hidden=!((kind===''||r.getAttribute('data-kind')===kind)&&
                 (actor===''||r.getAttribute('data-actor')===actor));
    }
  }
  function pair(doc){
    var a=document.getElementById(doc+'-a').value,b=document.getElementById(doc+'-b').value;
    var blocks=document.querySelectorAll('[data-doc="'+doc+'"]');
    for(var i=0;i<blocks.length;i++){
      blocks[i].hidden=blocks[i].getAttribute('data-pair')!==a+'-'+b;
    }
  }
  if(document.getElementById('kind')){
    document.getElementById('kind').onchange=apply;
    document.getElementById('actor').onchange=apply;
  }
  var docs=document.querySelectorAll('select[data-doc-select]');
  for(var i=0;i<docs.length;i++){
    (function(doc){
      document.getElementById(doc+'-a').onchange=function(){pair(doc);};
      document.getElementById(doc+'-b').onchange=function(){pair(doc);};
      pair(doc);
    })(docs[i].getAttribute('data-doc-select'));
  }
})();
"""


def escape(text):
    """HTML-escaped text. The two slashes after a colon are written as character references,
    so no ``://`` string reaches the file; other address forms, such as javascript: or
    mailto:, stay as plain escaped text."""
    return html.escape(str(text), quote=True).replace("://", ":&#47;&#47;")


# The columns of a row that can hold a person's own words (a person's words can be typed
# into --why or --refs as well as --what): withheld while the row waits for the person to
# confirm them.
WITHHELD = ("what", "why", "refs")
_HELD = '<span class="quiet">(words withheld until confirmed)</span>'


def real_inside(path, root):
    """path with every link and ``..`` followed, or None when that does not lie below root."""
    real = os.path.realpath(path)
    return real if real.startswith(os.path.realpath(root) + os.sep) else None


def _is_network(path):
    """Whether path has the form of a network (UNC) path: it starts with two slashes, of
    either kind. On Windows, looking such a path up reaches the server it names."""
    return path[:1] in ("/", "\\") and path[1:2] in ("/", "\\")


def _file_inside(value, record, app):
    """The path from the application folder of the file inside the record folder that
    value names, or None when it names no such file.

    record was worked out from the application folder's path as typed, two levels up, so a
    linked, copied or moved application folder can make it some other folder. It counts only
    when the application folder is proven to be under a record folder: the same two levels up
    from the application's real path lead to the same place, the folder between is named
    applications, and record has a readable layout.txt and the claims list and approval record
    that start, setup and upgrade write under record/. A folder that holds only layout.txt and
    applications/, such as a home folder an application was copied into, is not one. Else no
    file is inside.

    A value that is a network path, as written or once ~ is expanded, is never looked up
    and names no file inside."""
    try:
        expanded = os.path.expanduser(value)
        if _is_network(value) or _is_network(expanded):
            return None
        path = os.path.join(app, expanded)
        root = os.path.realpath(record)
        holder = os.path.dirname(os.path.realpath(app))
        if root != os.path.dirname(holder) or os.path.basename(holder) != "applications":
            return None
        if storage.layout_version(root) is None or not all(
                os.path.isfile(os.path.join(root, table))
                for table in (storage.CLAIMS_CSV, storage.APPROVALS_CSV)):
            return None
        real = real_inside(path, root)
        if real is None or not os.path.isfile(path):
            return None
        # From where the application sits in the record, not from where its real path leads:
        # a link to another application would otherwise change the path shown.
        start = os.path.join(root, os.path.relpath(app, record))
        return os.path.relpath(real, start).replace(os.sep, "/")
    except (OSError, ValueError, storage.StorageError):
        return None


def _shown_evidence(value, record, app):
    """An evidence cell as the page shows it. A page is something a person may send to
    someone, so it shows a cell only when it can tell the cell is safe; trail.csv and trail
    show keep the cell as written. In order, on the whole cell with nothing stripped:

    1. A cell that names an existing regular file inside the record folder, links followed,
       shows as that file's path from the application folder.
    2. Any other cell that holds none of / \\ ~ $ shows as written.
    3. Everything else, sentences and web addresses included, shows as NOT_SHOWN."""
    inside = _file_inside(value, record, app)
    if inside is not None:
        return inside
    if not any(mark in value for mark in "/\\~$"):
        return value
    return NOT_SHOWN


class _View(object):
    """What the page needs to know about the trail to show any one row's cells."""

    def __init__(self, rows, record, app):
        self.record = record
        self.app = app
        self.state = trail.states(rows)
        self.confirmed_by = trail.confirmed_by(rows)
        self.corrected_by = trail.corrected_by(rows)
        self.by_id = dict((row["id"], row) for row in rows)


def _cell(row, column, view):
    """One cell of a trail row as the page shows it, HTML-escaped. Every cell of every row,
    in every section of the page and in every attribute, goes through here, so a row still
    waiting for confirmation has its words withheld everywhere. Once confirmed, a quoted
    row's what is shown only when it equals the confirmed text; otherwise it points to the
    confirming row."""
    value = row[column]
    if column == "evidence":
        value = _shown_evidence(value, view.record, view.app)
    if column in WITHHELD and view.state[row["id"]] == "pending-confirm":
        return _HELD
    if column == "what" and row["confirmed"] == "pending-confirm":
        by = view.confirmed_by.get(row["id"])
        if not (by and view.by_id[by]["what"] == value):
            return ('<span class="quiet">(the confirmed words are in %s)</span>'
                    % escape(by or "?"))
    return escape(value)


def _badge(row, view):
    """The row's badges: unconfirmed, or confirmed in its earliest confirmation row; and the
    later rows that correct it, which never take the confirmed words' place."""
    found = ""
    if view.state[row["id"]] == "pending-confirm":
        found = '<span class="badge unconfirmed">unconfirmed</span>'
    elif row["confirmed"] == "pending-confirm":
        found = ('<span class="badge confirmed">confirmed in %s</span>'
                 % escape(view.confirmed_by.get(row["id"], "?")))
    if row["id"] in view.corrected_by:
        found += ('<span class="badge">corrected in %s</span>'
                  % escape(", ".join(view.corrected_by[row["id"]])))
    return found


def _board(rows):
    return '<div class="board">%s</div>' % "".join(
        '<div class="step %s"><strong>%s</strong><br><span class="badge">%s</span> '
        '<span class="quiet">%s</span></div>'
        % ("done" if state == "done" else "left", escape(step), escape(state), escape(detail))
        for step, state, detail in rows)


def _open_steps(rows):
    left = [(step, detail) for step, state, detail in rows if state != "done"]
    if not left:
        return '<p class="quiet">Nothing is left: every step status lists is done.</p>'
    return "<ul>%s</ul>" % "".join("<li>%s: %s</li>" % (escape(step), escape(detail))
                                   for step, detail in left)


def _options(values, label, escaped=False):
    """The options of a filter: ``label`` for every value first, then each value.
    ``escaped`` says the values are already HTML (cells from _cell)."""
    shown = values if escaped else [escape(v) for v in values]
    return ('<option value="">%s</option>' % escape(label)
            + "".join('<option value="%s">%s</option>' % (v, v) for v in shown))


def _timeline(rows, view):
    actors = sorted(set(_cell(row, "actor", view) for row in rows))
    body = []
    for row in rows:
        change = ("%s &rarr; %s" % (_cell(row, "from", view) or "?",
                                    _cell(row, "to", view) or "?")
                  if row["from"] or row["to"] else "")
        evidence = _cell(row, "evidence", view)
        if row["sha256"]:
            evidence += '<br><span class="sha">%s</span>' % _cell(row, "sha256", view)
        body.append(
            '<tr data-kind="%s" data-actor="%s"><td>%s</td><td>%s</td><td>%s</td><td>%s</td>'
            '<td>%s%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>'
            % (_cell(row, "kind", view), _cell(row, "actor", view), _cell(row, "id", view),
               _cell(row, "when", view), _cell(row, "actor", view), _cell(row, "kind", view),
               _badge(row, view), _cell(row, "what", view), _cell(row, "why", view), change,
               evidence, _cell(row, "refs", view), _cell(row, "corrects", view)))
    return ('<p class="filters"><label>Kind <select id="kind">%s</select></label>'
            '<label>Actor <select id="actor">%s</select></label></p>'
            '<table id="timeline" class="rows"><thead><tr>%s</tr></thead><tbody>%s</tbody>'
            '</table>' % (_options(trail.KINDS, "every kind"),
                          _options(actors, "every actor", escaped=True),
                          "".join("<th>%s</th>" % label for label in TIMELINE_COLUMNS),
                          "".join(body)))


def _checks(rows, view):
    found = [row for row in rows if row["kind"] == "check"]
    if not found:
        return '<p class="quiet">No check rows yet.</p>'
    return ('<table id="checks" class="rows"><thead><tr>%s</tr></thead><tbody>%s</tbody>'
            "</table>" % ("".join("<th>%s</th>" % label for label in CHECK_COLUMNS), "".join(
                '<tr><td>%s</td><td>%s</td><td>%s</td><td class="sha">%s</td></tr>'
                % (_cell(row, "id", view), _cell(row, "what", view),
                   _cell(row, "evidence", view),
                   _cell(row, "sha256", view) if row["sha256"] else
                   '<span class="quiet">no file</span>') for row in found)))


def _units_html(units, mark):
    return "".join('<div class="%s">%s</div>' % (mark, escape(unit)) for unit in units)


def _pair_html(old, new, same_version):
    """The changes from one version's units to another's, removals before additions."""
    if same_version:
        return '<p class="quiet">Pick two different versions.</p>'
    found = drafts_journey.changes(old, new)
    if not found:
        return '<p class="quiet">The two versions hold the same text.</p>'
    return "".join('<div class="card">%s%s</div>'
                   % (_units_html(removed, "removed"), _units_html(added, "added"))
                   for removed, added in found)


def _versions(app, document):
    """The section comparing any two versions of one document."""
    name = document + ".md"
    path = os.path.join(app, name)
    try:
        found = storage.versions(path)
    except storage.StorageError as error:
        # The message holds the whole path, and a page names no folder outside the record.
        return '<p class="quiet">%s cannot be read: %s</p>' % (
            escape(name), escape(str(error).replace(path, name)))
    if len(found) < 2:
        return ('<p class="quiet">%s has %s; two are needed to compare.</p>'
                % (escape(TITLE[document]), "no version" if not found else "one version"))
    ids = [ident for ident, _text, _change, _date in found]
    texts = dict((ident, drafts_journey.units(text.split("\n")))
                 for ident, text, _change, _date in found)
    blocks = []
    for first in range(len(ids)):
        for second in range(len(ids)):
            a, b = ids[first], ids[second]
            blocks.append('<div data-doc="%s" data-pair="%s-%s"%s>%s</div>'
                          % (document, escape(a), escape(b),
                             "" if (first, second) == (len(ids) - 2, len(ids) - 1)
                             else " hidden", _pair_html(texts[a], texts[b], a == b)))

    def select(suffix, chosen):
        return '<select id="%s-%s"%s>%s</select>' % (
            document, suffix, ' data-doc-select="%s"' % document if suffix == "a" else "",
            "".join('<option value="%s"%s>%s</option>'
                    % (escape(i), " selected" if i == chosen else "", escape(i)) for i in ids))

    return ('<p class="filters"><label>From %s</label><label>To %s</label></p>%s'
            % (select("a", ids[-2]), select("b", ids[-1]), "".join(blocks)))


def page(record, app, clock=None):
    """The report's HTML text. Raises trail.TrailError for a trail that is damaged or cannot be
    read, and for one with no rows: an empty page is never a report."""
    rows = trail.read(app)
    if not rows:
        raise trail.TrailError("%s has no rows yet, so there is nothing to report"
                               % trail.FILE)
    view = _View(rows, record, app)
    info, board, _warnings = application.status_board(record, app, unreadable_ok=True)
    made = trail.when_text((clock or trail._now)())
    name = os.path.basename(os.path.normpath(app))
    parts = [
        "<!DOCTYPE html>",
        '<html lang="en"><head><meta charset="utf-8">',
        '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; '
        'style-src \'unsafe-inline\'; script-src \'unsafe-inline\'">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        "<title>Decision trail: %s</title>" % escape(name),
        "<style>%s</style></head><body><main>" % _STYLE,
        "<h1>%s, %s</h1>" % (escape(info.get("role", "?")), escape(info.get("company", "?"))),
        '<p class="quiet">%s. Made %s from trail.csv. This page is your own copy: it loads '
        "nothing and is not sent anywhere.</p>" % (escape(name), escape(made)),
        '<p class="card">%s</p>' % escape(NOT_RECORDED),
        "<h2>Steps</h2>", _board(board),
        "<h2>Open steps for you</h2>", _open_steps(board),
        "<h2>Timeline</h2>", _timeline(rows, view),
        "<h2>Checks</h2>", _checks(rows, view),
    ]
    for document in application.DOCUMENTS:
        parts += ["<h2>%s versions</h2>" % escape(TITLE[document]), _versions(app, document)]
    parts.append("</main><script>%s</script></body></html>" % _SCRIPT)
    return "\n".join(parts) + "\n"


def _is_own_report(target, app):
    """Whether ``target`` names the application's own report.html, however it is spelled. The
    folder is compared as a folder; the name is not followed, so a link somewhere else that
    points at the report is its own path."""
    folder = os.path.dirname(target) or os.curdir
    return (os.path.basename(target) == FILE and os.path.isdir(folder)
            and os.path.samefile(folder, app))


def linked_report(target, app):
    """Whether ``target`` is the application's own report.html and is a link, live or
    dangling: write() never writes it."""
    return _is_own_report(target, app) and os.path.islink(target)


def write(record, app, out=None, clock=None):
    """Write the report at ``out`` (default: report.html in the application folder) and
    return its path. The default is a copy this command made, so it is rewritten; any other
    path is the person's, so one that already exists raises storage.StorageError, and so does
    a link where the default goes, which the command did not make. The page is built first,
    so a refused trail is refused whatever ``out`` names."""
    target = out or os.path.join(app, FILE)
    data = page(record, app, clock).encode("utf-8")
    own = _is_own_report(target, app)
    # A rewrite would swap the person's link for a file.
    if linked_report(target, app):
        raise storage.StorageError(LINKED_REPORT)
    # lexists, so a link that leads nowhere counts; new_only holds against one made between.
    if not own and os.path.lexists(target):
        raise storage.StorageError(OUT_EXISTS)
    storage.write_new_or_replace(target, data, new_only=not own)
    return target
