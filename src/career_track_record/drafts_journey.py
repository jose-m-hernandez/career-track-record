"""``track-record drafts journey``: one static page that shows how a document changed.

The page shows each version's changes from its parent, removals before additions, with the why
entry beside each change or "reason not stated", then the first and last versions side by side,
and a second tab that compares any two versions. Prose is compared by sentence, and bullets and
headings by line. Behaviour: docs/specs/drafts.md, revision 3.

The page is the person's own copy: it holds the versions' text and their why entries, and loads
nothing over the network. The module prints no text of a version or of a why entry, never writes
to the draft file, and writes only the new file ``OUT`` it is given.
"""

import difflib
import html
import os
import re

from career_track_record import drafts, reader_harness

_BULLET = re.compile(r"[ \t]*(?:[-*+]|[0-9]+[.)])[ \t]+\S")
_HEADING = re.compile(r"#{1,6}(?: |$)")
_SENTENCE_END = re.compile(r"(?:(?<=[.!?])|(?<=[.!?][\"'”’)\]]))[ \t]+(?=\S)")

_SOURCE_WORDS = {"person": "from the person", "reader": "from a reader",
                 "posting": "from the posting", "check": "from a check"}


# ------------------------------------------------------------------ units

def units(text_lines):
    """The units a version's text is compared by: each heading line and each bullet (with any
    indented lines that continue it) is one unit; the lines of a prose paragraph are joined and
    split into sentences. Blank lines only separate units."""
    found = []
    paragraph = []
    bullet = None

    def flush():
        if paragraph:
            joined = " ".join(part.strip(" \t") for part in paragraph)
            found.extend(piece for piece in _SENTENCE_END.split(joined) if piece)
            del paragraph[:]

    for line in text_lines:
        if drafts.is_blank(line):
            flush()
            bullet = None
            continue
        if _HEADING.match(line) or _BULLET.match(line):
            flush()
            found.append(line.strip(" \t"))
            bullet = len(found) - 1 if _BULLET.match(line) else None
            continue
        if bullet is not None and line[:1] in (" ", "\t"):
            found[bullet] += " " + line.strip(" \t")
            continue
        bullet = None
        paragraph.append(line)
    flush()
    return found


def _key(unit):
    return " ".join(unit.split())


def changes(old, new):
    """The changes from the unit list ``old`` to ``new``: a list of (removed, added), each a
    list of units, in document order. A change that moves a unit is a removal and an
    addition."""
    matcher = difflib.SequenceMatcher(None, [_key(u) for u in old], [_key(u) for u in new],
                                      autojunk=False)
    return [(old[i1:i2], new[j1:j2])
            for tag, i1, i2, j1, j2 in matcher.get_opcodes() if tag != "equal"]


def _kept(old, new):
    """(the indexes of ``old`` that ``new`` keeps, the indexes of ``new`` kept from ``old``)."""
    matcher = difflib.SequenceMatcher(None, [_key(u) for u in old], [_key(u) for u in new],
                                      autojunk=False)
    left, right = set(), set()
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            left.update(range(i1, i2))
            right.update(range(j1, j2))
    return left, right


# ------------------------------------------------------------------ the journey's data

class Step(object):
    """One version in the journey: its section, its parent section (or None), its changes,
    each with the why entries that name one of its lines, and the why entries for the version
    that name no change."""

    def __init__(self, version, parent):
        self.version = version
        self.parent = parent
        self.text = units(version.text_lines)
        self.changes = []
        self.loose = []
        self.results = []
        self.sent = False


def _matches(entry, units_):
    piece = entry.keys["line"][1].strip(" \t")
    if not piece:
        return False
    return any(piece in unit for unit in units_) or piece in " ".join(units_)


def journey(draft):
    """The Steps of a draft's accepted versions, in file order."""
    accepted = draft.accepted()
    versions = {}
    steps = []
    by_version = {}
    for section in accepted:
        if section.kind == "version":
            if section.ident in versions:
                continue
            parent_id = section.keys["parent"][1]
            step = Step(section, versions.get(parent_id))
            versions[section.ident] = section
            by_version[section.ident] = step
            steps.append(step)
    for section in accepted:
        if section.kind not in ("why", "result", "send"):
            continue
        step = by_version.get(section.keys["version"][1])
        if step is None:
            continue
        if section.kind == "result":
            step.results.append(section)
        elif section.kind == "send":
            step.sent = True
    for step in steps:
        whys = [s for s in accepted if s.kind == "why"
                and s.keys["version"][1] == step.version.ident]
        used = set()
        if step.parent is not None:
            for removed, added in changes(units(step.parent.text_lines), step.text):
                notes = [w for w in whys if _matches(w, removed + added)]
                used.update(id(w) for w in notes)
                step.changes.append((removed, added, notes))
        step.loose = [w for w in whys if id(w) not in used]
    return steps


# ------------------------------------------------------------------ html

def _e(text):
    return html.escape(text, quote=True)


_DASH = re.compile(r"[ \t]*[-*+][ \t]+")


def _shown(unit, mark=None):
    """The class and inner HTML a unit is shown with: a ``-``, ``*`` or ``+`` bullet as a
    bullet, with its marker dropped; a heading without its ``#`` marks; anything else as
    written. Inside an added or removed chip the sign already stands where the bullet
    glyph would, so the glyph is left out there."""
    dash = _DASH.match(unit)
    if dash and _BULLET.match(unit):
        text = _e(unit[dash.end():])
        if mark in ("removed", "added"):
            return "u b", '<span class="t">%s</span>' % text
        dot = '<span class="dot" aria-hidden="true">•</span>'
        return "u b", '%s<span class="t">%s</span>' % (dot, text)
    if _HEADING.match(unit):
        return "u h", _e(unit.lstrip("#").strip(" \t"))
    return "u", _e(unit)


def _unit_html(unit, mark):
    cls, inner = _shown(unit, mark)
    if mark == "removed":
        return ('<del class="%s rm"><span class="sig" aria-hidden="true">−</span>%s</del>'
                % (cls, inner))
    if mark == "added":
        return ('<ins class="%s add"><span class="sig" aria-hidden="true">+</span>%s</ins>'
                % (cls, inner))
    return '<span class="%s">%s</span>' % (cls, inner)


def _line_html(entry):
    """The changed line a why entry is about, as the person wrote it, in quiet text."""
    return '<p class="line quiet">“%s”</p>' % _e(entry.keys["line"][1].strip(" \t"))


def _note_html(entry):
    keys = entry.keys
    source = keys["source"][1]
    if source == drafts.NOT_STATED or "reason" not in keys:
        reason = '<p class="reason quiet">Reason not stated</p>'
    else:
        reason = '<p class="reason">%s</p>' % _e(keys["reason"][1])
    facts = ["by the %s" % keys["by"][1] if keys["by"][1] in drafts.WHY_BY
             else "by %s" % keys["by"][1]]
    if source in _SOURCE_WORDS:
        facts.append(_SOURCE_WORDS[source])
    if "caught-by" in keys:
        facts.append("a correction caught by the %s" % keys["caught-by"][1]
                     if keys["caught-by"][1] in drafts.WHY_CAUGHT_BY
                     else "caught by %s" % keys["caught-by"][1])
    if "kind" in keys:
        facts.append(keys["kind"][1])
    facts.append(keys["date"][1])
    return '%s<p class="quiet">%s</p>' % (reason, _e(" · ".join(facts)))


def _change_html(removed, added, notes):
    lines = [_unit_html(u, "removed") for u in removed] + [_unit_html(u, "added") for u in added]
    if notes:
        about = len(notes) > 1 or len(removed) + len(added) > 1
        side = "".join('<div class="why">%s%s</div>' % (_line_html(n) if about else "",
                                                          _note_html(n)) for n in notes)
    else:
        side = '<div class="why"><p class="reason quiet">Reason not stated</p></div>'
    return ('<li class="change"><div class="diff">%s</div><div class="notes">%s</div></li>'
            % ("".join(lines), side))


def _text_html(units_, marks=None):
    marks = marks or {}
    return "".join(_unit_html(u, marks.get(i)) for i, u in enumerate(units_))


def _step_html(step, first):
    version = step.version
    head = [_e(version.ident), _e(version.keys["date"][1])]
    if step.parent is not None:
        head.append("from %s" % _e(step.parent.ident))
    else:
        head.append("first version" if first else "written anew, from no earlier version")
    if step.sent:
        head.append("chosen to send")
    title = " · ".join(part for part in head if part)
    out = ['<section class="step" id="%s">' % _e(version.ident),
           '<h2>%s</h2>' % title,
           '<p class="change-note">%s</p>' % _e(version.keys["change"][1])]
    if step.parent is None:
        out.append('<div class="card text">%s</div>' % _text_html(step.text))
    elif step.changes:
        out.append('<ol class="changes card">%s</ol>'
                   % "".join(_change_html(*c) for c in step.changes))
    else:
        out.append('<p class="quiet">The same text as %s.</p>' % _e(step.parent.ident))
    if step.loose:
        out.append('<h3>Other why entries for %s</h3>' % _e(version.ident))
        out.append('<div class="card loose">%s</div>' % "".join(
            '<div class="why">%s%s</div>' % (_line_html(n), _note_html(n)) for n in step.loose))
    for result in step.results:
        note = result.keys.get("note")
        out.append('<p class="quiet">Read %s, run folder %s%s</p>'
                   % (_e(result.keys["date"][1]), _e(result.keys["run"][1]),
                      (": " + _e(note[1])) if note else ""))
    out.append("</section>")
    return "\n".join(out)


def _side_by_side(first, last):
    old, new = units(first.version.text_lines), units(last.version.text_lines)
    left, right = _kept(old, new)
    old_marks = dict((i, "removed") for i in range(len(old)) if i not in left)
    new_marks = dict((i, "added") for i in range(len(new)) if i not in right)
    return ('<section class="ends"><h2>First and last</h2><div class="pair">'
            '<div class="card text"><h3>%s, first</h3>%s</div>'
            '<div class="card text"><h3>%s, last</h3>%s</div></div></section>'
            % (_e(first.version.ident), _text_html(old, old_marks),
               _e(last.version.ident), _text_html(new, new_marks)))


def _pair_template(a, b):
    found = changes(units(a.version.text_lines), units(b.version.text_lines))
    if found:
        body = '<ol class="changes card">%s</ol>' % "".join(
            '<li class="change"><div class="diff">%s</div></li>'
            % "".join([_unit_html(u, "removed") for u in removed]
                      + [_unit_html(u, "added") for u in added])
            for removed, added in found)
    else:
        body = '<p class="quiet">The two versions hold the same text.</p>'
    return ('<template id="pair-%s-%s">%s</template>'
            % (_e(a.version.ident), _e(b.version.ident), body))


def _summary(steps):
    """The count line. A change is a why entry shown beside a step's blocks, once however many
    blocks show it, or a block with no why entry beside it."""
    count = stated = corrections = 0
    for step in steps:
        beside = list(dict((id(n), n) for _r, _a, notes in step.changes for n in notes).values())
        count += len(beside) + sum(1 for _r, _a, notes in step.changes if not notes)
        # The same rule as the card's (_note_html), so the line and the cards agree.
        stated += sum(1 for n in beside
                      if n.keys["source"][1] != drafts.NOT_STATED and "reason" in n.keys)
        corrections += sum(1 for n in beside + step.loose if "caught-by" in n.keys)

    def plural(n, one, many):
        return "%d %s" % (n, one if n == 1 else many)

    return ("%s and %s: %d with a reason, %d with the reason not stated. %s." % (
        plural(len(steps), "version", "versions"), plural(count, "change", "changes"),
        stated, count - stated,
        plural(corrections, "why entry marks a correction of the app's text",
               "why entries mark a correction of the app's text")))


_CSS = """
:root{color-scheme:light dark;--bg:oklch(0.992 0 0);--text:#222222;--quiet:#6d6d6d;
--card:oklch(1 0 0);--border:#0000000d;--rm-tint:oklch(0.96 0.03 25);--rm-ink:oklch(0.50 0.09 25);
--add-tint:oklch(0.96 0.03 145);--add-ink:oklch(0.50 0.09 145)}
@media (prefers-color-scheme:dark){:root{--bg:oklch(0.145 0 0);--text:oklch(0.985 0 0);
--quiet:#909090;--card:oklch(0.205 0 0);--border:#ffffff0d;--rm-tint:oklch(0.27 0.035 25);
--rm-ink:oklch(0.72 0.09 25);--add-tint:oklch(0.27 0.035 145);--add-ink:oklch(0.72 0.09 145)}}
*{box-sizing:border-box}
html{background:var(--bg);color:var(--text);-webkit-text-size-adjust:100%}
body{margin:0 auto;max-width:640px;padding:24px 16px 48px;
font:14px/21px system-ui,-apple-system,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif;
overflow-wrap:anywhere}
h1{font-size:15px;line-height:22px;font-weight:500;margin:0 0 4px}
h2{font-size:15px;line-height:22px;font-weight:500;margin:32px 0 4px}
h3{font-size:13px;line-height:20px;font-weight:500;margin:16px 0 8px;color:var(--quiet)}
p{margin:0 0 8px}
.quiet,.change-note{font-size:13px;line-height:20px;color:var(--quiet)}
.card{background:var(--card);border:1px solid var(--border);border-radius:10px;padding:12px 16px}
.changes{list-style:none;margin:8px 0 0;padding:0}
.change{display:grid;grid-template-columns:minmax(0,3fr) minmax(0,2fr);gap:16px;padding:12px 16px;
border-top:1px solid var(--border)}
.change:first-child{border-top:0}
.diff .u,.text .u{display:block;padding:2px 6px;margin:0 -6px 2px;border-radius:6px}
.text .u{margin-bottom:6px}
.u.h{font-weight:500}
.diff .u.b,.text .u.b{display:flex}
.u.b .sig,.u.b .dot{flex:none}
.u.b .dot{width:1em}
.u.b .t{flex:1;min-width:0}
.why .line{margin-bottom:2px}
.sig{display:inline-block;width:1.1em;font-weight:500}
del.u{background:var(--rm-tint);color:var(--rm-ink);text-decoration:line-through;
text-decoration-thickness:1px}
del.u .sig{text-decoration:none}
ins.u{background:var(--add-tint);color:var(--add-ink);text-decoration:none}
.why+.why{margin-top:8px}
.why p{margin:0}
.loose .why+.why{border-top:1px solid var(--border);padding-top:8px}
.loose .line{margin-bottom:4px}
.pair{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:16px}
.pair h3{margin-top:0}
.tabs{display:flex;gap:4px;margin:16px 0 0;border-bottom:1px solid var(--border)}
.tabs label{padding:8px 12px;cursor:pointer;color:var(--quiet);border-bottom:2px solid transparent;
margin-bottom:-1px}
.tabradio{position:absolute;opacity:0;width:1px;height:1px}
#tab-journey:checked~.tabs label[for=tab-journey],#tab-compare:checked~.tabs label[for=tab-compare]
{color:var(--text);border-bottom-color:currentColor}
#tab-journey:focus-visible~.tabs label[for=tab-journey],
#tab-compare:focus-visible~.tabs label[for=tab-compare]{outline:2px solid currentColor;outline-offset:2px}
.panel-compare{display:none}
#tab-compare:checked~.panel-journey{display:none}
#tab-compare:checked~.panel-compare{display:block}
.panel-compare .change{grid-template-columns:minmax(0,1fr)}
.nojs .tabs,.nojs .tabradio,.nojs .panel-compare{display:none}
.choose{display:flex;gap:16px;flex-wrap:wrap;margin:16px 0 0}
.choose label{display:flex;flex-direction:column;gap:4px;font-size:13px;line-height:20px;
color:var(--quiet);min-width:0;flex:1 1 140px}
select{font:inherit;color:var(--text);background:var(--card);border:1px solid var(--border);
border-radius:10px;padding:6px 8px;width:100%}
@media (max-width:520px){.change{grid-template-columns:minmax(0,1fr);gap:8px}
.pair{grid-template-columns:minmax(0,1fr)}}
@media print{html{background:#fff;color:#000}.tabs,.choose{display:none}
.card{border-color:#ccc;break-inside:avoid}.change{break-inside:avoid}}
"""

_SCRIPT = """
(function(){
var from=document.getElementById('from'),to=document.getElementById('to'),
out=document.getElementById('compared'),names=[];
for(var i=0;i<from.options.length;i++){names.push(from.options[i].value);}
function show(){
var a=names.indexOf(from.value),b=names.indexOf(to.value);
if(a>b){var t=from.value;from.value=to.value;to.value=t;t=a;a=b;b=t;}
while(out.firstChild){out.removeChild(out.firstChild);}
if(a===b){var p=document.createElement('p');p.className='quiet';
p.textContent='Choose two different versions.';out.appendChild(p);return;}
var tpl=document.getElementById('pair-'+names[a]+'-'+names[b]);
out.appendChild(tpl.content.cloneNode(true));}
from.addEventListener('change',show);to.addEventListener('change',show);show();
})();
"""


def page(name, steps):
    """The whole page, as text."""
    title = "Draft journey"
    body = [
        '<input class="tabradio" type="radio" name="tab" id="tab-journey" checked>',
        '<input class="tabradio" type="radio" name="tab" id="tab-compare">',
        '<h1>%s</h1>' % _e(title),
        '<p class="quiet">%s</p>' % _e(name),
        '<p class="quiet">%s</p>' % _e(_summary(steps)),
        '<div class="tabs" role="presentation"><label for="tab-journey">Journey</label>'
        '<label for="tab-compare">Compare two versions</label></div>',
        '<main class="panel-journey">',
    ]
    body.extend(_step_html(step, index == 0) for index, step in enumerate(steps))
    if len(steps) > 1:
        body.append(_side_by_side(steps[0], steps[-1]))
    body.append("</main>")
    options = "".join('<option value="%s">%s</option>' % (_e(s.version.ident),
                                                          _e(s.version.ident))
                      for s in steps)
    last = _e(steps[-1].version.ident)
    body.append('<section class="panel-compare"><div class="choose">'
                '<label>From<select id="from">%s</select></label>'
                '<label>To<select id="to">%s</select></label></div>'
                '<div id="compared"></div>'
                % (options, options.replace('value="%s"' % last,
                                            'value="%s" selected' % last, 1)))
    body.extend(_pair_template(steps[i], steps[j])
                for i in range(len(steps)) for j in range(i + 1, len(steps)))
    body.append("</section>")
    return ('<!DOCTYPE html>\n<html lang="en" class="nojs"><head><meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            '<title>%s</title>\n<script>document.documentElement.className="";</script>\n'
            '<style>%s</style></head>\n<body>\n%s\n<script>%s</script>\n</body></html>\n'
            % (_e(title), _CSS, "\n".join(body), _SCRIPT))


# ------------------------------------------------------------------ the run

def run(path, out, earlier=None, emit=drafts._discard):
    """Check the draft file, then write its journey page to the new file ``out``. It stops as
    ``extract`` stops: on a fault under rules 1 to 8, or a DEAD check. ``emit`` is called with
    the standard-error text, when there is any, before ``out`` is created."""
    if drafts._exists(out):
        return drafts._cannot("--out names a path that already exists")
    failed = drafts._self_test()
    if failed is not None:
        return drafts._cannot("self-test failed: rule %d" % failed)
    data, reason = drafts._load(path)
    if reason is not None:
        return drafts._cannot(reason)
    report = drafts.build_report(data, path, earlier)
    shown = drafts._shown(path)
    stop = report.dead is not None or any(report.by_rule[n] for n in range(1, 9))
    if stop:
        lines = drafts.status_lines(shown, report)
    else:
        lines = ["%s:%d: %s" % (shown, line, text) for line, text in drafts.passing(report)]
        if earlier is None:
            lines.append(drafts.NO_EARLIER_LINE)
    text = "".join(line + "\n" for line in lines)
    if text:
        try:
            emit(text)
        except OSError:
            return drafts._cannot("cannot write output")
    if stop:
        return reader_harness.Result(drafts._exit_code(report), True, error=text)
    body = data[len(drafts.BOM):] if data.startswith(drafts.BOM) else data
    draft = drafts.read_draft(drafts.split_lines(body.decode("utf-8")))
    name = os.path.basename(path.rstrip("/")) or path
    document = page(name, journey(draft))
    if not drafts._write_new(out, document.encode("utf-8")):
        return drafts._cannot("cannot write output")
    return reader_harness.Result(0, True, error=text)
