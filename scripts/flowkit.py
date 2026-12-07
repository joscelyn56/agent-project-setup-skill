#!/usr/bin/env python3
"""flowkit — build one System Flow (.md + .html + .excalidraw) from a JSON spec.

Usage:
    python3 flowkit.py SPEC.json OUT_DIR      # writes OUT_DIR/<slug>.md, .html, .excalidraw
    python3 flowkit.py --extract FLOW         # prints the spec embedded in FLOW (a flow folder or its .excalidraw)
    python3 flowkit.py --index FLOWS_DIR      # rewrites FLOWS_DIR/README.md from the specs embedded in NN-*/ folders
    python3 flowkit.py --example              # prints a minimal spec to start from

The spec is the single source of truth, and it travels with the flow: the generated .excalidraw carries a copy of
it in the title element's `customData.flowSpec` (Excalidraw keeps `customData` when the file is edited and saved),
so any agent that can see the repository can recover it. There are no separate spec files to keep. To change a flow:
`--extract` it to a scratch file, edit that, and generate again into the same folder. Never edit generated files by
hand. Nothing generated names this tool.
Inline markup inside any string: `code` and **bold** (rendered in all three outputs).

Spec shape (all keys except num/slug/title/lede/sections/diagram are optional):
{
  "project": "MyApp", "num": "01", "slug": "auth-request", "title": "Authentication & Requests",
  "subtitle": "every request through the middleware chain", "color": "teal",
  "lede": "One paragraph: the spine of the flow, start to end.",
  "meta": {"Source": "pkg/auth · main.go", "Branch": "main"},
  "summary": "one line for the flows index",
  "sections": [
    {"type": "cards",    "heading": "...", "intro": "...", "cards": [{"title": "", "tag": "", "body": "", "color": "amber"}]},
    {"type": "spine",    "heading": "The flow", "intro": "...",
       "stages": [{"title": "", "who": "", "body": "", "facts": {"Trigger": "", "Writes": "", "Code": ""}}]},
    {"type": "table",    "heading": "...", "intro": "...", "columns": ["A", "B"], "rows": [["", ""]]},
    {"type": "callouts", "heading": "Caveats worth knowing", "items": [{"title": "", "body": "", "warn": true}]},
    {"type": "e2e",      "heading": "One-line end-to-end · <scenario>", "steps": ["a", "b"], "bold": [1]}
  ],
  "diagram": {"title": "...", "columns": ["Client", "API", "Store"],
              "nodes": [{"id": "n1", "col": 0, "label": "text\\nsecond line", "kind": "source"}],
              "edges": [{"from": "n1", "to": "n2", "label": "", "dashed": false}],
              "notes": ["shown under the diagram"]}
}
Colors: blue, indigo, teal, amber, wine, cyan. Node kinds: source, process, store, decision, external, terminal.
"""
import html
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
COLORS = ["blue", "indigo", "teal", "amber", "wine", "cyan"]

# ---------------------------------------------------------------- inline markup

_TOKEN = re.compile(r"`([^`]+)`|\*\*(.+?)\*\*")


def inline_html(text):
    """Escape text and turn `code` / **bold** into <code> / <b>."""
    out, pos = [], 0
    for m in _TOKEN.finditer(text or ""):
        out.append(html.escape(text[pos:m.start()]))
        if m.group(1) is not None:
            out.append("<code>%s</code>" % html.escape(m.group(1)))
        else:
            out.append("<b>%s</b>" % inline_html(m.group(2)))
        pos = m.end()
    out.append(html.escape((text or "")[pos:]))
    return "".join(out)


def plain(text):
    """Markup stripped, for the diagram (Excalidraw has no rich text)."""
    return re.sub(r"\*\*(.+?)\*\*", r"\1", (text or "").replace("`", ""))


def md_cell(text):
    return (text or "").replace("|", "\\|").replace("\n", " ")


# ---------------------------------------------------------------- markdown


def render_md(spec):
    L = []
    title = spec["title"] + (" — " + spec["subtitle"] if spec.get("subtitle") else "")
    L += ["# " + title, "", spec["lede"], ""]
    for k, v in (spec.get("meta") or {}).items():
        L.append("- **%s:** %s" % (k, v))
    L += ["", "**Diagram:** [%s.excalidraw](%s.excalidraw) (open at excalidraw.com) · **Styled page:** [%s.html](%s.html)"
          % (spec["slug"], spec["slug"], spec["slug"], spec["slug"]), ""]
    for sec in spec["sections"]:
        L += ["---", "", "## " + sec.get("heading", ""), ""]
        if sec.get("intro"):
            L += [sec["intro"], ""]
        t = sec["type"]
        if t == "cards":
            for c in sec["cards"]:
                tag = " *(%s)*" % c["tag"] if c.get("tag") else ""
                L.append("- **%s**%s — %s" % (c["title"], tag, c.get("body", "")))
            L.append("")
        elif t == "spine":
            for i, s in enumerate(sec["stages"], 1):
                who = " — *%s*" % s["who"] if s.get("who") else ""
                L += ["### %d · %s%s" % (i, s["title"], who), ""]
                if s.get("body"):
                    L += [s["body"], ""]
                for k, v in (s.get("facts") or {}).items():
                    L.append("- **%s:** %s" % (k, v))
                if s.get("facts"):
                    L.append("")
        elif t == "table":
            L.append("| " + " | ".join(sec["columns"]) + " |")
            L.append("|" + "---|" * len(sec["columns"]))
            for r in sec["rows"]:
                L.append("| " + " | ".join(md_cell(c) for c in r) + " |")
            L.append("")
        elif t == "callouts":
            for it in sec["items"]:
                mark = "⚠️ " if it.get("warn") else ""
                L.append("- %s**%s** %s" % (mark, it["title"], it.get("body", "")))
            L.append("")
        elif t == "e2e":
            L += ["```", " → ".join(plain(s) for s in sec["steps"]), "```", ""]
    return "\n".join(L).rstrip() + "\n"


# ---------------------------------------------------------------- html


def render_html(spec):
    color = spec.get("color", "cyan")
    project = spec.get("project", "")
    css = open(os.path.join(HERE, "flow.css")).read()
    P = []
    P.append('<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8" />'
             '<meta name="viewport" content="width=device-width, initial-scale=1" />')
    P.append("<title>%s — %s System Flows %s</title>" % (html.escape(spec["title"]), html.escape(project), spec["num"]))
    P.append("<style>\n" + css + "</style></head><body>")
    P.append('<div class="wrap">\n  <header>')
    P.append('    <div class="eyebrow"><span class="num">%s</span> %s · System Flows</div>' % (spec["num"], html.escape(project)))
    P.append("    <h1>%s</h1>" % html.escape(spec["title"]))
    P.append('    <p class="lede">%s</p>' % inline_html(spec["lede"]))
    chips = "".join('<span class="chip"><b>%s</b> &nbsp;%s</span>' % (html.escape(k), inline_html(v))
                    for k, v in (spec.get("meta") or {}).items())
    P.append('    <div class="meta">%s</div>\n  </header>\n  <hr class="rule" />' % chips)
    for sec in spec["sections"]:
        P.append("  <section>\n    <h2>%s</h2>" % inline_html(sec.get("heading", "")))
        if sec.get("intro"):
            P.append('    <p class="intro">%s</p>' % inline_html(sec["intro"]))
        t = sec["type"]
        if t == "cards":
            P.append('    <div class="cards">')
            for c in sec["cards"]:
                cc = c.get("color", color)
                tag = ' <span class="tag">%s</span>' % html.escape(c["tag"]) if c.get("tag") else ""
                P.append('      <div class="card" style="--bar:var(--h-%s);--barsoft:var(--h-%s-s)"><h3>%s%s</h3><p>%s</p></div>'
                         % (cc, cc, inline_html(c["title"]), tag, inline_html(c.get("body", ""))))
            P.append("    </div>")
        elif t == "spine":
            P.append('    <div class="spine" style="--dot-line:var(--h-%s)">' % color)
            for i, s in enumerate(sec["stages"], 1):
                who = ' <span class="who">%s</span>' % inline_html(s["who"]) if s.get("who") else ""
                P.append('      <div class="stage" style="--dot:var(--h-%s)"><span class="no">%d</span><h4>%s%s</h4>'
                         % (color, i, inline_html(s["title"]), who))
                if s.get("body"):
                    P.append("        <p>%s</p>" % inline_html(s["body"]))
                if s.get("facts"):
                    rows = "".join('<div><span class="k">%s</span><span class="v">%s</span></div>'
                                   % (html.escape(k), inline_html(v)) for k, v in s["facts"].items())
                    P.append('        <div class="facts">%s</div>' % rows)
                P.append("      </div>")
            P.append("    </div>")
        elif t == "table":
            head = "".join("<th>%s</th>" % html.escape(c) for c in sec["columns"])
            body = "".join("<tr>%s</tr>" % "".join("<td>%s</td>" % inline_html(c) for c in r) for r in sec["rows"])
            P.append('    <div class="tablewrap"><table><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>' % (head, body))
        elif t == "callouts":
            P.append('    <div class="stack">')
            for it in sec["items"]:
                cls = "callout warn" if it.get("warn") else "callout"
                P.append('      <div class="%s"><p><b>%s</b> %s</p></div>' % (cls, inline_html(it["title"]), inline_html(it.get("body", ""))))
            P.append("    </div>")
        elif t == "e2e":
            bold = set(sec.get("bold", []))
            parts = [("<b>%s</b>" if i in bold else "%s") % inline_html(s) for i, s in enumerate(sec["steps"])]
            P.append('    <div class="e2e">%s</div>' % '<span class="arr">→</span>'.join(parts))
        P.append('  </section>\n  <hr class="rule" />')
    P.append('  <div class="foot"><span>%s · System Flows · %s — %s</span><span>traced from source · branch %s</span></div>'
             % (html.escape(project), spec["num"], html.escape(spec["title"]),
                html.escape((spec.get("meta") or {}).get("Branch", "main"))))
    P.append("</div>\n</body></html>")
    return "\n".join(P) + "\n"


# ---------------------------------------------------------------- excalidraw

KIND = {  # background, stroke — the same kind gets the same colour in every flow
    "source": ("#e7edf1", "#3f5a6b"),
    "process": ("#eaf0f6", "#3a5f8a"),
    "store": ("#e2f2ea", "#1d7a56"),
    "decision": ("#f6efe0", "#9a6413"),
    "external": ("#efeaf6", "#5b4b8a"),
    "terminal": ("#f6e6ea", "#7a2c3a"),
}
INK, MUTED, EDGE = "#17202e", "#5c6773", "#5c6773"


class Scene:
    """Minimal Excalidraw scene builder with deterministic ids/seeds."""

    def __init__(self, source):
        self.source, self.els, self.n = source, [], 0

    def _id(self, p):
        self.n += 1
        return "%s%09d" % (p, self.n)

    def _base(self, kind, x, y, w, h, **kw):
        e = {"id": self._id(kind[0]), "type": kind, "x": x, "y": y, "width": w, "height": h, "angle": 0,
             "strokeColor": INK, "backgroundColor": "transparent", "fillStyle": "solid", "strokeWidth": 1.5,
             "strokeStyle": "solid", "roughness": 0, "opacity": 100, "groupIds": [], "frameId": None,
             "roundness": None, "seed": self.n * 17, "version": 1, "versionNonce": self.n * 31, "isDeleted": False,
             "boundElements": [], "updated": 1, "link": None, "locked": False}
        e.update(kw)
        self.els.append(e)
        return e

    def text(self, x, y, s, size=14, color=INK, w=None, container=None, align="left"):
        lines = s.split("\n")
        tw = w if w is not None else max(len(l) for l in lines) * size * 0.55
        th = len(lines) * size * 1.25
        return self._base("text", x, y, tw, th, strokeColor=color, text=s, originalText=s, fontSize=size,
                          fontFamily=1, textAlign=align, verticalAlign="middle" if container else "top",
                          containerId=container, lineHeight=1.25, baseline=size)

    def box(self, x, y, w, h, label, bg, stroke, size=14):
        r = self._base("rectangle", x, y, w, h, strokeColor=stroke, backgroundColor=bg, roundness={"type": 3})
        th = len(label.split("\n")) * size * 1.25
        t = self.text(x + 8, y + (h - th) / 2, label, size=size, w=w - 16, container=r["id"], align="center")
        r["boundElements"].append({"type": "text", "id": t["id"]})
        return r

    def arrow(self, x1, y1, x2, y2, dashed=False, start=None, end=None):
        a = self._base("arrow", x1, y1, abs(x2 - x1), abs(y2 - y1), strokeColor=EDGE, roundness={"type": 2},
                       strokeStyle="dashed" if dashed else "solid", points=[[0, 0], [x2 - x1, y2 - y1]],
                       lastCommittedPoint=None, startArrowhead=None, endArrowhead="arrow",
                       startBinding={"elementId": start["id"], "focus": 0, "gap": 2} if start else None,
                       endBinding={"elementId": end["id"], "focus": 0, "gap": 2} if end else None)
        for el in (start, end):
            if el is not None:
                el["boundElements"].append({"type": "arrow", "id": a["id"]})
        return a

    def polyline(self, x, y, points, dashed=False, start=None, end=None):
        """Elbow arrow through explicit points (relative to x, y)."""
        xs = [p[0] for p in points]
        ys = [p[1] for p in points]
        a = self._base("arrow", x, y, max(xs) - min(xs), max(ys) - min(ys), strokeColor=EDGE, roundness=None,
                       strokeStyle="dashed" if dashed else "solid", points=points, lastCommittedPoint=None,
                       startArrowhead=None, endArrowhead="arrow",
                       startBinding={"elementId": start["id"], "focus": 0, "gap": 2} if start else None,
                       endBinding={"elementId": end["id"], "focus": 0, "gap": 2} if end else None)
        for el in (start, end):
            if el is not None:
                el["boundElements"].append({"type": "arrow", "id": a["id"]})
        return a

    def dump(self):
        return {"type": "excalidraw", "version": 2, "source": self.source, "elements": self.els,
                "appState": {"gridSize": None, "viewBackgroundColor": "#ffffff"}, "files": {}}


def render_diagram(spec, source):
    """Column layout engine.

    Nodes stack top-down inside their column. A node whose first incoming edge comes from an already placed node in
    another column is pulled down to that node's row, so most edges run straight across. Edges between adjacent
    columns are straight; edges that skip columns, or would cross a box in their own column, are routed as elbows
    through the empty gutters between columns and a free track below the diagram — never through a box.
    """
    d = spec["diagram"]
    sc = Scene(source)
    COLW, GAP, X0, Y0, VGAP = 230, 90, 40, 110, 34
    title = sc.text(X0, 12, plain(d["title"]), size=21)
    title["customData"] = {SPEC_KEY: spec}  # the spec rides along so the flow can be regenerated from the repo alone
    cols = d["columns"]
    for i, c in enumerate(cols):
        sc.text(X0 + i * (COLW + GAP), 64, c.upper(), size=13, color=MUTED, w=COLW, align="center")

    col_of = {n["id"]: n["col"] for n in d["nodes"]}
    incoming = {}
    for e in d["edges"]:
        incoming.setdefault(e["to"], []).append(e["from"])

    y_next = [Y0] * len(cols)
    boxes = {}
    for n in d["nodes"]:
        label = plain(n["label"]).replace("\\n", "\n")
        h = max(56, 26 + len(label.split("\n")) * 18)
        y = y_next[n["col"]]
        for src in incoming.get(n["id"], []):
            if src in boxes and col_of[src] != n["col"]:
                y = max(y, boxes[src]["y"])  # align with the feeding node's row
                break
        x = X0 + n["col"] * (COLW + GAP)
        bg, st = KIND.get(n.get("kind", "process"), KIND["process"])
        boxes[n["id"]] = sc.box(x, y, COLW, h, label, bg, st)
        y_next[n["col"]] = y + h + VGAP

    bottom = max(b["y"] + b["height"] for b in boxes.values())
    lane = [bottom + 18, 0]  # [next free track below the diagram, gutter offset counter]

    def blocked(col, y_lo, y_hi, skip):
        """True when a box in `col` (other than `skip`) lies between y_lo and y_hi."""
        return any(col_of[k] == col and k not in skip and y_lo < bx["y"] + bx["height"] and bx["y"] < y_hi
                   for k, bx in boxes.items())

    for e in d["edges"]:
        a, b = boxes[e["from"]], boxes[e["to"]]
        ca, cb = col_of[e["from"]], col_of[e["to"]]
        dashed = e.get("dashed", False)
        label = plain(e.get("label", ""))
        ya, yb = a["y"] + a["height"] / 2, b["y"] + b["height"] / 2
        skip = {e["from"], e["to"]}
        if ca == cb and not blocked(ca, min(a["y"], b["y"]) + 1, max(a["y"], b["y"]) + 1, skip):
            # neighbours in one column: straight vertical
            down = b["y"] > a["y"]
            x1 = x2 = a["x"] + COLW / 2
            y1 = a["y"] + a["height"] if down else a["y"]
            y2 = b["y"] if down else b["y"] + b["height"]
            sc.arrow(x1, y1, x2, y2, dashed=dashed, start=a, end=b)
            lx, ly = x1 + 6, (y1 + y2) / 2 - 7
        elif ca == cb:
            # same column with boxes in between: out of the right side, along the gutter, back in
            gx = a["x"] + COLW + 14 + 7 * (lane[1] % 5)
            lane[1] += 1
            x1 = a["x"] + COLW
            pts = [[0, 0], [gx - x1, 0], [gx - x1, yb - ya], [0, yb - ya]]
            sc.polyline(x1, ya, pts, dashed=dashed, start=a, end=b)
            lx, ly = gx + 4, yb - 20
        elif abs(cb - ca) == 1:
            # adjacent columns: straight
            right = cb > ca
            x1 = a["x"] + COLW if right else a["x"]
            x2 = b["x"] if right else b["x"] + COLW
            sc.arrow(x1, ya, x2, yb, dashed=dashed, start=a, end=b)
            lx, ly = (x1 + x2) / 2 - len(label) * 3.3, (ya + yb) / 2 - 16
        else:
            # skips columns: into the source's gutter, down to a free track below everything,
            # across to the target's gutter, up, and into the target's side — never through a box
            right = cb > ca
            x1 = a["x"] + COLW if right else a["x"]
            shift = 7 * (lane[1] % 5) - 14  # spread parallel gutter runs so they don't overlap
            lane[1] += 1
            g1 = x1 + (GAP / 2 + shift if right else -GAP / 2 - shift)
            x2 = b["x"] if right else b["x"] + COLW
            g2 = x2 - (GAP / 2 - shift if right else -GAP / 2 + shift)
            track = lane[0]
            lane[0] += 16
            pts = [[0, 0], [g1 - x1, 0], [g1 - x1, track - ya], [g2 - x1, track - ya], [g2 - x1, yb - ya], [x2 - x1, yb - ya]]
            sc.polyline(x1, ya, pts, dashed=dashed, start=a, end=b)
            lx, ly = (g1 + g2) / 2 - len(label) * 3.3, track - 15
        if label:
            sc.text(lx, ly, label, size=11, color=MUTED)

    y = max(lane[0], bottom) + 24
    sc.text(X0, y, "Node colours by kind: " + "  ·  ".join(KIND), size=12, color=MUTED)
    for note in d.get("notes", []):
        y += 22
        sc.text(X0, y, "• " + plain(note), size=12, color=MUTED)
    return sc.dump()


# ---------------------------------------------------------------- index


SPEC_KEY = "flowSpec"


def extract_spec(path):
    """Return the spec embedded in a flow's .excalidraw (path is the file or the flow folder holding it)."""
    if os.path.isdir(path):
        found = [f for f in sorted(os.listdir(path)) if f.endswith(".excalidraw")]
        if not found:
            sys.exit("no .excalidraw file in " + path)
        path = os.path.join(path, found[0])
    scene = json.load(open(path))
    for el in scene.get("elements", []):
        spec = (el.get("customData") or {}).get(SPEC_KEY)
        if spec and not el.get("isDeleted"):
            return spec
    sys.exit("no embedded spec in %s — rebuild it from the flow's .md and .excalidraw" % path)


def write_index(flows_dir, specs_dir=None):
    """Write FLOWS_DIR/README.md from the specs embedded in its NN-slug/ folders.

    specs_dir (optional, legacy): read NN-slug.json spec files from there instead.
    """
    specs = []
    if specs_dir:
        for name in sorted(os.listdir(specs_dir)):
            if name.endswith(".json") and re.match(r"\d+-", name):
                specs.append((name[:-5], json.load(open(os.path.join(specs_dir, name)))))
    else:
        for name in sorted(os.listdir(flows_dir)):
            if re.match(r"\d+-", name) and os.path.isdir(os.path.join(flows_dir, name)):
                specs.append((name, extract_spec(os.path.join(flows_dir, name))))
    if not specs:
        sys.exit("no NN-slug flows found in " + (specs_dir or flows_dir))
    project = specs[0][1].get("project", "")
    L = ["# %s — System Flows" % project, "",
         "Narrative, end-to-end walkthroughs traced from source with `file:line` references. Each folder holds the",
         "same trio with one shared name — `.md` (readable reference), `.html` (styled, self-contained, prints to PDF,",
         "follows light/dark) and `.excalidraw` (editable diagram, opens at excalidraw.com). The `.md` holds all the",
         "content: read that one; the other two are renderings of it.", "",
         "| # | Flow | Folder | What it covers |", "|---|---|---|---|"]
    for name, s in specs:
        L.append("| %s | **%s** | [`%s/`](%s/%s.md) | %s |" % (s["num"], s["title"], name, name, s["slug"],
                                                           md_cell(s.get("summary", ""))))
    L += ["", "## Relationship to the reference docs", "",
          "The flat reference docs in [`docs/`](../) remain the exhaustive per-topic reference. These flows are the",
          "narrative layer: they follow what actually happens across a request, and link out rather than duplicate.",
          "", "## Keeping them current", "",
          "When code a flow describes changes, update all three files of that flow together and re-check every",
          "`file:line` reference against the current source."]
    open(os.path.join(flows_dir, "README.md"), "w").write("\n".join(L) + "\n")
    print("wrote", os.path.join(flows_dir, "README.md"))


EXAMPLE = {
    "project": "MyApp", "num": "01", "slug": "example", "title": "Example Flow", "subtitle": "what happens",
    "color": "teal", "lede": "The **spine**: request → `handler` → store.",
    "meta": {"Source": "main.go", "Branch": "main"}, "summary": "one line for the index",
    "sections": [{"type": "spine", "heading": "The flow", "stages": [
        {"title": "Request", "who": "client", "body": "Calls `POST /x`.", "facts": {"Code": "`main.go:10`"}}]},
        {"type": "e2e", "heading": "One-line end-to-end", "steps": ["client", "handler", "db"], "bold": [2]}],
    "diagram": {"title": "Example", "columns": ["Client", "API", "Store"],
                "nodes": [{"id": "c", "col": 0, "label": "client", "kind": "source"},
                          {"id": "h", "col": 1, "label": "handler", "kind": "process"},
                          {"id": "s", "col": 2, "label": "db", "kind": "store"}],
                "edges": [{"from": "c", "to": "h", "label": "POST /x"}, {"from": "h", "to": "s"}]},
}


def main(argv):
    if len(argv) == 2 and argv[1] == "--example":
        print(json.dumps(EXAMPLE, indent=2))
        return
    if len(argv) == 3 and argv[1] == "--extract":
        print(json.dumps(extract_spec(argv[2]), indent=2, ensure_ascii=False))
        return
    if len(argv) in (3, 4) and argv[1] == "--index":
        write_index(argv[2], argv[3] if len(argv) == 4 else None)
        return
    if len(argv) != 3:
        sys.exit(__doc__)
    spec = json.load(open(argv[1]))
    for key in ("num", "slug", "title", "lede", "sections", "diagram"):
        if key not in spec:
            sys.exit("spec is missing %r" % key)
    if spec.get("color", "cyan") not in COLORS:
        sys.exit("color must be one of %s" % COLORS)
    out = argv[2]
    os.makedirs(out, exist_ok=True)
    base = os.path.join(out, spec["slug"])
    open(base + ".md", "w").write(render_md(spec))
    open(base + ".html", "w").write(render_html(spec))
    source = (spec.get("project") or "flowkit").lower()
    json.dump(render_diagram(spec, source), open(base + ".excalidraw", "w"), indent=1)
    print("wrote %s.{md,html,excalidraw}" % base)


if __name__ == "__main__":
    main(sys.argv)
