#!/usr/bin/env python3
"""Render a consistent workflow or architecture diagram from a JSON spec.

Uses the approved logos in assets/logos (index.json) and one of three visual
styles: aws, azure, default (modelled on the bundled reference diagrams).
Outputs an SVG (logos embedded) and, when possible, a PNG.

    python3 build_diagram.py spec.json --out-dir OUT [--png-scale 2] [--allow-missing-logos]

Spec format: see references/builder-spec.md. Layout is grid based: every node has
a column and row (floats allowed); groups are drawn around their member nodes.
The script prints WARN lines for connectors that cross unrelated nodes; fix the
spec (move nodes, change `route`) and re-run until there are none.
"""
import argparse
import base64
import html
import json
import shutil
import subprocess
import sys
import textwrap
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import role_icons  # noqa: E402

SKILL = Path(__file__).resolve().parent.parent
LOGOS = SKILL / "assets" / "logos"
FONT = "Inter, 'Segoe UI', Arial, Helvetica, sans-serif"

STYLES = {
    "aws": dict(
        text="#16191f", sub="#545b64", edge="#16191f", edge2="#16191f", edge_w=1.6,
        badge="square", badge_fill="#007DBC", badge_text="#ffffff", title="#16191f",
        node_card=False, label_fs=13, bg="#ffffff",
    ),
    "azure": dict(
        text="#000000", sub="#404040", edge="#000000", edge2="#548235", edge_w=2.2,
        badge="circle", badge_fill="#107C10", badge_text="#ffffff", title="#000000",
        node_card=True, label_fs=14, bg="#ffffff",
    ),
    "default": dict(
        text="#1a2b45", sub="#5a6b85", edge="#1F3A6E", edge2="#6D56D9", edge_w=1.8,
        badge="circle", badge_fill="#1F3A6E", badge_text="#ffffff", title="#0B2A4A",
        node_card=False, label_fs=13, bg="#ffffff",
    ),
}
SEMANTIC = {  # default-style fills: light blue input, grey process, purple LLM, orange API, green storage
    "input": ("#DEEBF7", "#9DC3E6"), "process": ("#EEF1F6", "#B8C3D6"),
    "llm": ("#E9E4F7", "#B7A8E6"), "api": ("#FDE9D4", "#F0B57A"),
    "storage": ("#E3F4E6", "#9ED3AB"), "terminal": ("#E7EEF9", "#A9BEDF"),
    "plain": ("#FFFFFF", "#B8C3D6"),
}
AWS_GROUP = {  # kind -> (stroke, tab fill, dash)
    "cloud": ("#232F3E", "#232F3E", None), "account": ("#E7157B", "#E7157B", None),
    "vpc": ("#8C4FFF", "#8C4FFF", None), "external": ("#7D8998", "#7D8998", None),
    "region": ("#00A4A6", "#00A4A6", "6 4"), "dashed": ("#5f6b7a", None, "6 4"),
    "plain": ("#16191f", None, None),
}

# ---------------------------------------------------------------- helpers
def esc(t):
    return html.escape(str(t), quote=True)


def load_index():
    idx = json.loads((LOGOS / "index.json").read_text())["logos"]
    table = {}
    for e in idx:
        for k in [e["id"], e["name"]] + e.get("aliases", []):
            table.setdefault(k.lower().strip(), e)
    return table


def logo_data(entry):
    p = LOGOS / entry["file"]
    w, h = Image.open(p).size
    return "data:image/png;base64," + base64.b64encode(p.read_bytes()).decode(), w, h


def wrap(text, width_px, fs, max_lines=3):
    cw = fs * 0.56
    n = max(6, int(width_px / cw))
    lines = []
    for para in str(text).split("\n"):
        lines += textwrap.wrap(para, n) or [""]
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = lines[-1].rstrip(".") + "..."
    return lines


def glyph(kind, x, y, s, color):
    """Simple generic line glyphs (people, generic data store...) in an s x s box at x,y."""
    c = color
    st = f'fill="none" stroke="{c}" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"'
    k = s / 56.0
    t = f'transform="translate({x:.1f},{y:.1f}) scale({k:.3f})"'
    if kind == "user":
        body = f'<circle cx="28" cy="18" r="9" {st}/><path d="M9 50 C9 36 47 36 47 50" {st}/>'
    elif kind == "users":
        body = (f'<circle cx="20" cy="18" r="8" {st}/><path d="M4 48 C4 36 36 36 36 48" {st}/>'
                f'<circle cx="38" cy="20" r="7" {st}/><path d="M32 40 C38 34 54 36 54 48" {st}/>')
    elif kind == "database":
        body = (f'<ellipse cx="28" cy="12" rx="17" ry="7" {st}/><path d="M11 12 V42 C11 50 45 50 45 42 V12" {st}/>'
                f'<path d="M11 27 C11 35 45 35 45 27" {st}/>')
    elif kind == "document":
        body = f'<path d="M12 5 H34 L46 17 V51 H12 Z" {st}/><path d="M34 5 V17 H46" {st}/><path d="M19 29 H39 M19 37 H39 M19 45 H32" {st}/>'
    elif kind == "server":
        body = (f'<rect x="8" y="8" width="40" height="16" rx="3" {st}/><rect x="8" y="32" width="40" height="16" rx="3" {st}/>'
                f'<path d="M16 16 H20 M16 40 H20" {st}/>')
    elif kind == "cloud":
        body = f'<path d="M16 42 C5 42 5 26 17 26 C18 14 38 12 40 25 C52 24 53 42 42 42 Z" {st}/>'
    elif kind == "gear":
        body = (f'<circle cx="28" cy="28" r="9" {st}/><circle cx="28" cy="28" r="19" {st} stroke-dasharray="7 6.8" stroke-width="7"/>'
                f'<circle cx="28" cy="28" r="15" {st}/>')
    elif kind == "monitor":
        body = f'<rect x="6" y="9" width="44" height="30" rx="3" {st}/><path d="M20 49 H36 M28 39 V49" {st}/>'
    elif kind == "queue":
        body = f'<rect x="5" y="16" width="46" height="24" rx="3" {st}/><path d="M17 16 V40 M28 16 V40 M39 16 V40" {st}/>'
    else:
        body = f'<rect x="8" y="8" width="40" height="40" rx="5" {st}/>'
    return f'<g {t}>{body}</g>'


class Node:
    def get(self, key, default=None):
        return self.__dict__.get(key, default)

    def __getitem__(self, key):
        return self.__dict__[key]


def auto_layout(spec):
    """Layered left-to-right (or top-to-bottom with "flow":"tb") placement for nodes without col/row.

    Column = longest path from the sources over node-to-node edges (loops ignored); nodes in a column are
    ordered by group, then input order, and centred vertically. Group-level edges do not affect layering.
    """
    nodes = spec["nodes"]
    ids = [n["id"] for n in nodes]
    idset = set(ids)
    out = {i: [] for i in ids}
    inc = {i: 0 for i in ids}
    gm = {gr["id"]: [m for m in gr["members"] if m in idset] for gr in spec.get("groups", [])}
    for e in spec.get("edges", []):  # a group endpoint stands for all of its members when layering
        srcs = [e["from"]] if e["from"] in idset else gm.get(e["from"], [])
        dsts = [e["to"]] if e["to"] in idset else gm.get(e["to"], [])
        for u in srcs:
            for v in dsts:
                if u != v and v not in out[u]:
                    out[u].append(v)
                    inc[v] += 1
    state, back = {}, set()

    def dfs(u):
        state[u] = 1
        for v in out[u]:
            if state.get(v) == 1:
                back.add((u, v))
            elif state.get(v) is None:
                dfs(v)
        state[u] = 2

    for r in [i for i in ids if inc[i] == 0] + ids:
        if state.get(r) is None:
            dfs(r)
    layer = {}

    fixed = {n["id"]: n["layer"] for n in nodes if "layer" in n}  # optional manual column

    def depth(i, seen=()):
        if i in layer:
            return layer[i]
        if i in fixed:
            layer[i] = fixed[i]
            return layer[i]
        preds = [u for u in ids if i in out[u] and (u, i) not in back and u not in seen]
        layer[i] = max([depth(u, seen + (i,)) + 1 for u in preds] or [0])
        return layer[i]

    for i in ids:
        depth(i)
    gidx = {}
    for k, gr in enumerate(spec.get("groups", [])):
        for m in gr["members"]:
            gidx.setdefault(m, k)
    hint = {n["id"]: n["row"] for n in nodes if "row" in n}  # optional manual row (kept as given)
    preds = {i: [] for i in ids}
    for u in ids:
        for v in out[u]:
            if (u, v) not in back:
                preds[v].append(u)
    cols = {}
    for k, i in enumerate(ids):
        cols.setdefault(layer[i], []).append(i)
    maxn = max(len(v) for v in cols.values())
    pos = {}
    for c in sorted(cols):
        def key(i):
            pr = [pos[p][1] for p in preds[i] if p in pos]
            bary = sum(pr) / len(pr) if pr else 0
            return (gidx.get(i, 99), bary, ids.index(i))
        lst = sorted(cols[c], key=key)
        for r, i in enumerate(lst):
            pos[i] = (c, r + (maxn - len(lst)) / 2)
        for i in lst:
            if i in hint:
                pos[i] = (c, hint[i])
    tb = spec.get("flow") == "tb"
    for nd in nodes:
        c, r = pos[nd["id"]]
        nd["col"], nd["row"] = (r, c) if tb else (c, r)
    if not any(out.values()):
        print("WARN auto layout: no node-to-node edges, so every node landed in one column; set col/row explicitly")


# ---------------------------------------------------------------- build
def build(spec, allow_missing=False):
    style_name = spec.get("style", "default")
    S = STYLES[style_name]
    kind = spec.get("kind", "architecture")
    table = load_index()
    arch = kind == "architecture"
    cellw = spec.get("cell_w", 190 if arch else 240)
    cellh = spec.get("cell_h", 120 if arch else 84)
    gapx = spec.get("gap_x", 100 if arch else 90)
    gapy = spec.get("gap_y", 56 if arch else 52)
    left, top = 60, (spec.get("top", 190 if spec.get("title") else 110))

    if spec.get("layout") == "auto" or not any("col" in nd for nd in spec["nodes"]):  # "row" alone is only a hint
        for nd in spec["nodes"]:
            nd.pop("col", None)
        auto_layout(spec)
    nodes = {}
    missing = []
    pre_warns = []
    for nd in spec["nodes"]:
        if "col" not in nd:
            pre_warns.append(f'node {nd["id"]} has no col: give every node a col (and row), or none to use auto layout')
        n = Node()
        n.__dict__.update(nd)
        n.shape = nd.get("shape", ("icon" if arch else "box"))
        n.cx0 = left + nd.get("col", 0) * (cellw + gapx)
        n.cy0 = top + nd.get("row", 0) * (cellh + gapy)
        n.entry = None
        n.role, n.role_src = None, None
        ic = nd.get("icon")
        if ic:
            n.entry = table.get(str(ic).lower().strip())
            if not n.entry:
                n.role = role_icons.resolve(ic)
                if n.role:
                    n.role_src = "explicit"
                else:
                    missing.append((nd["id"], ic))
        if arch and not n.entry and not n.role:
            n.role = role_icons.resolve(nd.get("role") or nd.get("glyph"))
            n.role_src = "explicit" if n.role else None
        nodes[nd["id"]] = n
    if missing and not allow_missing:
        names = ", ".join(f"{i}:{ic}" for i, ic in missing)
        sys.exit(f"ERROR: no approved logo for {names}. Add it to assets/logos/index.json, supply a file, "
                 f"or (only with the user's permission) rerun with --allow-missing-logos.")

    out = []
    defs = ('<defs>'
            f'<marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" fill="{S["edge"]}"/></marker>'
            f'<marker id="ah2" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" fill="{S["edge2"]}"/></marker>'
            '</defs>')

    node_svg = []
    # ---- nodes
    for n in nodes.values():
        lab_fs = S["label_fs"] if arch else 13
        w = cellw - 20
        label_lines = wrap(n.get("label", ""), w - (70 if n.shape == "box" and n.entry else 24), lab_fs, 3)
        sub_lines = wrap(n["sub"], w - 20, lab_fs - 2, 2) if n.get("sub") else []
        g = []
        if n.shape == "icon":
            icon_h = 56
            card = n.get("card", S["node_card"])
            text_h = len(label_lines) * (lab_fs + 4) + len(sub_lines) * (lab_fs + 1)
            h = icon_h + 14 + text_h + (28 if card else 0)
            x = n.cx0 + (cellw - w) / 2
            y = n.cy0
            n.bx, n.by, n.bw, n.bh = x, y, w, h
            pad = 14 if card else 0
            if card:
                fill = n.get("card_fill", "#F2F2F2" if style_name == "azure" else "#FFFFFF")
                g.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w}" height="{h:.1f}" fill="{fill}"/>')
            icx = x + w / 2
            icy = y + pad + icon_h / 2
            n.port_y = icy
            n.icon_hw = 28
            if n.entry:
                uri, lw, lh = logo_data(n.entry)
                maxw = min(w - 24, 112 if lw / lh > 2.2 else 80)
                scale = min(maxw / lw, icon_h / lh)
                dw, dh = lw * scale, lh * scale
                n.icon_hw = dw / 2
                g.append(f'<image href="{uri}" x="{icx - dw / 2:.1f}" y="{icy - dh / 2:.1f}" width="{dw:.1f}" height="{dh:.1f}"/>')
            else:
                if not n.role:
                    n.role = role_icons.infer(n.get("label")) or "service"
                    n.role_src = "inferred"
                g.append(role_icons.icon_svg(n.role, icx - 28, icy - 28, 56, radius=(4 if style_name == "aws" else 13),
                                             color=n.get("icon_color")))
            ty = y + pad + icon_h + 18
            for ln in label_lines:
                g.append(f'<text x="{icx:.1f}" y="{ty:.1f}" text-anchor="middle" font-size="{lab_fs}" fill="{S["text"]}">{esc(ln)}</text>')
                ty += lab_fs + 4
            for ln in sub_lines:
                g.append(f'<text x="{icx:.1f}" y="{ty:.1f}" text-anchor="middle" font-size="{lab_fs - 2}" fill="{S["sub"]}" font-style="italic">{esc(ln)}</text>')
                ty += lab_fs + 1
            n.cxm = icx
        else:
            bh = max(50, 22 + len(label_lines) * (lab_fs + 3) + len(sub_lines) * (lab_fs))
            if n.shape == "diamond":
                bh = max(bh + 30, 88)
            bw = w
            x = n.cx0 + (cellw - bw) / 2
            y = n.cy0 + (cellh - bh) / 2
            n.bx, n.by, n.bw, n.bh = x, y, bw, bh
            n.cxm = x + bw / 2
            n.port_y = y + bh / 2
            fill, stroke = SEMANTIC.get(n.get("semantic", "process"), SEMANTIC["process"])
            if style_name == "azure":
                fill, stroke = ("#F2F2F2", "#7f7f7f")
            if style_name == "aws":
                fill, stroke = ("#FFFFFF", "#16191f")
            if n.shape == "diamond":
                cx, cy = x + bw / 2, y + bh / 2
                g.append(f'<polygon points="{cx:.1f},{y:.1f} {x + bw:.1f},{cy:.1f} {cx:.1f},{y + bh:.1f} {x:.1f},{cy:.1f}" fill="#FFFFFF" stroke="{S["edge"]}" stroke-width="1.4"/>')
            elif n.shape == "pill":
                g.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw}" height="{bh:.1f}" rx="{bh / 2:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="1.3"/>')
            else:
                g.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw}" height="{bh:.1f}" rx="10" fill="{fill}" stroke="{stroke}" stroke-width="1.3"/>')
            tx = x + bw / 2
            if n.entry and n.shape == "box":
                uri, lw, lh = logo_data(n.entry)
                box = 38
                s = min(box / lw, box / lh) if lw / lh < 2 else min(64 / lw, 26 / lh)
                dw, dh = lw * s, lh * s
                lx = x + 12
                g.append(f'<image href="{uri}" x="{lx:.1f}" y="{y + bh / 2 - dh / 2:.1f}" width="{dw:.1f}" height="{dh:.1f}"/>')
                tx = x + 12 + max(dw, 38) + 10 + (bw - 12 - max(dw, 38) - 10 - 12) / 2
            ty = y + bh / 2 - (len(label_lines) + len(sub_lines) - 1) * (lab_fs + 3) / 2 + lab_fs * 0.35
            weight = "600" if n.shape in ("pill",) else "400"
            for ln in label_lines:
                g.append(f'<text x="{tx:.1f}" y="{ty:.1f}" text-anchor="middle" font-size="{lab_fs}" font-weight="{weight}" fill="{S["text"]}">{esc(ln)}</text>')
                ty += lab_fs + 3
            for ln in sub_lines:
                g.append(f'<text x="{tx:.1f}" y="{ty:.1f}" text-anchor="middle" font-size="{lab_fs - 2}" fill="{S["sub"]}">{esc(ln)}</text>')
                ty += lab_fs
        if n.get("badge") is not None:
            n.badge_at = (n.bx - 4, n.by - 4)
        node_svg.append(f'<g id="n-{esc(n.id)}">' + "".join(g) + "</g>")

    # ---- groups (drawn under nodes)
    group_svg = []
    gboxes = {}
    for gr in spec.get("groups", []):
        mem = [nodes[m] for m in gr["members"]]
        pad = gr.get("pad", 26)
        head = gr.get("head", 40)
        x0 = min(m.bx for m in mem) - pad
        y0 = min(m.by for m in mem) - pad - head
        x1 = max(m.bx + m.bw for m in mem) + pad
        y1 = max(m.by + m.bh for m in mem) + pad
        x1 = max(x1, x0 + 60 + 9.5 * len(gr.get("label", "")))  # never let the title overflow the box
        gk = gr.get("kind", "panel" if style_name != "aws" else "dashed")
        if style_name == "azure" and gk in ("dashed", "plain"):
            gk = "boundary"
        for key in ("x", "y", "w", "h"):
            pass
        gboxes[gr["id"]] = (x0, y0, x1, y1)
        lab = esc(gr.get("label", ""))
        sg = []
        if style_name == "aws":
            stroke, tab, dash = AWS_GROUP.get(gk, AWS_GROUP["dashed"])
            da = f' stroke-dasharray="{dash}"' if dash else ""
            sg.append(f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{x1 - x0:.1f}" height="{y1 - y0:.1f}" fill="#ffffff" stroke="{stroke}" stroke-width="2"{da}/>')
            if tab:
                sg.append(f'<rect x="{x0:.1f}" y="{y0:.1f}" width="38" height="38" fill="{tab}"/>')
                sg.append(glyph(gr.get("glyph", "cloud"), x0 + 6, y0 + 6, 26, "#ffffff"))
                sg.append(f'<text x="{x0 + 48:.1f}" y="{y0 + 25:.1f}" font-size="15" fill="{S["text"]}">{lab}</text>')
            else:
                sg.append(f'<text x="{(x0 + x1) / 2:.1f}" y="{y0 + 24:.1f}" text-anchor="middle" font-size="14" fill="{S["text"]}">{lab}</text>')
        elif style_name == "azure":
            if gk == "column":
                sg.append(f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{x1 - x0:.1f}" height="{y1 - y0:.1f}" fill="#ffffff" stroke="#000000" stroke-width="1.6"/>')
                sg.append(f'<text x="{(x0 + x1) / 2:.1f}" y="{y0 + 28:.1f}" text-anchor="middle" font-size="18" fill="#000">{lab}</text>')
            elif gk == "boundary":
                sg.append(f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{x1 - x0:.1f}" height="{y1 - y0:.1f}" fill="none" stroke="#4F6BED" stroke-width="1.5"/>')
                sg.append(f'<text x="{x0 + 12:.1f}" y="{y0 + 24:.1f}" font-size="14" fill="#2f3f9e">{lab}</text>')
            else:
                sg.append(f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{x1 - x0:.1f}" height="{y1 - y0:.1f}" rx="16" fill="#E6E6E6"/>')
                sg.append(f'<text x="{(x0 + x1) / 2:.1f}" y="{y0 + 30:.1f}" text-anchor="middle" font-size="19" font-weight="700" fill="#000">{lab}</text>')
        else:
            col = gr.get("color", "#6D56D9" if gk == "container" else "#5B9BD5")
            if arch:
                dash = ' stroke-dasharray="7 5"' if gk == "dashed" else ""
                fill = "#F7F5FE" if gk == "container" else "none"
                sg.append(f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{x1 - x0:.1f}" height="{y1 - y0:.1f}" rx="14" fill="{fill}" stroke="{col}" stroke-width="2"{dash}/>')
                sg.append(f'<text x="{x0 + 18:.1f}" y="{y0 + 28:.1f}" font-size="17" font-weight="700" fill="{col}">{lab}</text>')
            else:
                sg.append(f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{x1 - x0:.1f}" height="{y1 - y0:.1f}" rx="12" fill="#F4F9FD" stroke="#BBD4EE" stroke-width="1.3"/>')
                sg.append(f'<text x="{x0 + 14:.1f}" y="{y0 + 26:.1f}" font-size="14" font-weight="700" fill="#0B3C7A" letter-spacing=".4">{lab.upper()}</text>')
        group_svg.append("".join(sg))

    # groups can be edge endpoints (aggregate many connections into one)
    ents = dict(nodes)
    for gr in spec.get("groups", []):
        x0, y0, x1, y1 = gboxes[gr["id"]]
        gn = Node()
        gn.id, gn.shape, gn.bx, gn.by, gn.bw, gn.bh = gr["id"], "group", x0, y0, x1 - x0, y1 - y0
        gn.cxm, gn.port_y, gn.icon_hw = (x0 + x1) / 2, (y0 + y1) / 2, 0
        gn.members = set(gr["members"])
        ents[gr["id"]] = gn

    # ---- edges
    edge_svg, label_svg, badge_svg = [], [], []
    warns = list(pre_warns)
    chan = {}

    def port(n, side):
        tight = n.shape == "icon" and not n.get("card", S["node_card"])
        gap = (n.icon_hw + 10) if tight else None
        if side == "r":
            return ((n.cxm + gap) if tight else n.bx + n.bw, n.port_y)
        if side == "l":
            return ((n.cxm - gap) if tight else n.bx, n.port_y)
        if side == "b":
            return (n.cxm, n.by + n.bh)
        return (n.cxm, n.by)

    for e in spec.get("edges", []):
        for k_ in ("from", "to"):
            if e[k_] not in ents:
                sys.exit(f"ERROR: edge references unknown node or group {e[k_]}")
        a, b = ents[e["from"]], ents[e["to"]]
        route = e.get("route", "auto")
        if route == "auto" and spec.get("flow") == "tb" and arch and a.shape != "group" and b.shape != "group":
            route = "vhv" if abs(b.cxm - a.cxm) > 6 else "auto"
        dxs = b.cxm - a.cxm
        dys = (b.by + b.bh / 2) - (a.by + a.bh / 2)
        if route == "auto":
            if abs(dxs) < 6:
                route = "v"
            elif abs(b.port_y - a.port_y) < 6:
                route = "h"
            elif arch:
                route = "hvh"
            else:
                route = "hv" if dys > 0 else "hvh"
        right = dxs > 0
        if route == "v":
            down = dys > 0
            p0, p1 = port(a, "b" if down else "t"), port(b, "t" if down else "b")
            pts = [p0, p1]
        elif route == "h":
            p0, p1 = port(a, "r" if right else "l"), port(b, "l" if right else "r")
            pts = [p0, (p1[0], p0[1])] if abs(p1[1] - p0[1]) < 6 else [p0, p1]
        elif route == "hv":  # leave side, enter top/bottom
            p0 = port(a, "r" if right else "l")
            p1 = port(b, "t" if dys > 0 else "b")
            pts = [p0, (p1[0], p0[1]), p1]
        elif route == "vh":  # leave bottom/top, enter side
            p0 = port(a, "b" if dys > 0 else "t")
            p1 = port(b, "l" if right else "r")
            pts = [p0, (p0[0], p1[1]), p1]
        elif route == "vhv":
            down = dys > 0
            p0, p1 = port(a, "b" if down else "t"), port(b, "t" if down else "b")
            my = e.get("mid", (p0[1] + p1[1]) / 2)
            pts = [p0, (p0[0], my), (p1[0], my), p1]
        else:  # hvh
            p0, p1 = port(a, "r" if right else "l"), port(b, "l" if right else "r")
            mx = e.get("mid")
            if mx is None:  # spread connectors that share a channel so their vertical runs do not overlap
                base = round((p0[0] + p1[0]) / 2)
                k_ = chan.get(base, 0)
                chan[base] = k_ + 1
                mx = base + [0, 14, -14, 28, -28, 42, -42][k_ % 7]
            pts = [p0, (mx, p0[1]), (mx, p1[1]), p1]
        dash = {"dashed": "8 5", "dotted": "2 5"}.get(e.get("style", "solid"))
        alt = e.get("color") == "alt"
        col = S["edge2"] if alt else S["edge"]
        da = f' stroke-dasharray="{dash}"' if dash else ""
        mk = 'marker-end="url(#ah2)"' if alt else 'marker-end="url(#ah)"'
        ms = (' marker-start="url(#ah2)"' if alt else ' marker-start="url(#ah)"') if e.get("bidir") else ""
        d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        edge_svg.append(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{S["edge_w"]}"{da} {mk}{ms}/>')
        # collision warnings
        for i in range(len(pts) - 1):
            (x1_, y1_), (x2_, y2_) = pts[i], pts[i + 1]
            lo_x, hi_x = sorted((x1_, x2_)); lo_y, hi_y = sorted((y1_, y2_))
            skip = set()
            for end in (a, b):
                if end.shape == "group":
                    skip |= end.members
            for n in nodes.values():
                if n is a or n is b or n.id in skip:
                    continue
                if lo_x < n.bx + n.bw - 2 and hi_x > n.bx + 2 and lo_y < n.by + n.bh - 2 and hi_y > n.by + 2:
                    warns.append(f"edge {e['from']}->{e['to']} crosses node {n.id}")
            for gid, (gx0, gy0, gx1, gy1) in gboxes.items():
                if gid in (e["from"], e["to"]):
                    continue
                lab_w = 30 + 9 * len(next((g_.get("label", "") for g_ in spec["groups"] if g_["id"] == gid), ""))
                if lo_x < min(gx1, gx0 + lab_w + 40) and hi_x > gx0 and lo_y < gy0 + 38 and hi_y > gy0:
                    warns.append(f"edge {e['from']}->{e['to']} runs through the title of group {gid}; reroute or move the group")
        if e.get("label"):
            # label on the longest segment
            segs = [(abs(pts[i + 1][0] - pts[i][0]) + abs(pts[i + 1][1] - pts[i][1]), i) for i in range(len(pts) - 1)]
            _, i = max(segs)
            if len(pts) > 2 and segs[-1][0] >= 70:
                i = len(segs) - 1  # keep labels near the target, away from shared vertical channels
            (x1_, y1_), (x2_, y2_) = pts[i], pts[i + 1]
            mx, my = (x1_ + x2_) / 2, (y1_ + y2_) / 2
            fs = 12
            if abs(y2_ - y1_) < 1:  # horizontal: text above line (below when a badge sits above it)
                off = 18 if e.get("badge") is not None else -8
                label_svg.append(f'<text x="{mx:.1f}" y="{my + off:.1f}" text-anchor="middle" font-size="{fs}" fill="{S["text"]}" stroke="#fff" stroke-width="4" paint-order="stroke">{esc(e["label"])}</text>')
            else:
                label_svg.append(f'<text x="{mx + 8:.1f}" y="{my + 4:.1f}" font-size="{fs}" fill="{S["text"]}" stroke="#fff" stroke-width="4" paint-order="stroke">{esc(e["label"])}</text>')
        if e.get("badge") is not None:
            (x1_, y1_), (x2_, y2_) = pts[0], pts[1]
            L = max(abs(x2_ - x1_) + abs(y2_ - y1_), 1)
            t = min(30, L / 2) / L
            bxp, byp = x1_ + (x2_ - x1_) * t, y1_ + (y2_ - y1_) * t
            if e.get("badge_at") == "mid":
                bxp, byp = (x1_ + x2_) / 2, (y1_ + y2_) / 2
            badge_svg.append(badge(S, bxp, byp - (14 if abs(y2_ - y1_) < 1 else 0), e["badge"]))

    for n in nodes.values():
        if n.__dict__.get("badge") is not None:
            badge_svg.append(badge(S, n.badge_at[0] + 6, n.badge_at[1] + 6, n.badge))

    gl = list(gboxes.items())
    for i in range(len(gl)):
        for j in range(i + 1, len(gl)):
            (ida, A), (idb, B) = gl[i], gl[j]
            ox = min(A[2], B[2]) - max(A[0], B[0]); oy = min(A[3], B[3]) - max(A[1], B[1])
            inside = lambda P, Q: P[0] >= Q[0] and P[1] >= Q[1] and P[2] <= Q[2] and P[3] <= Q[3]
            if ox > 0 and oy > 0 and not inside(A, B) and not inside(B, A):
                warns.append(f"groups {ida} and {idb} overlap: add row/col spacing between them (e.g. +0.7 row)")
    # ---- quality checks
    nl = list(nodes.values())
    for i_ in range(len(nl)):
        for j_ in range(i_ + 1, len(nl)):
            A_, B_ = nl[i_], nl[j_]
            if min(A_.bx + A_.bw, B_.bx + B_.bw) - max(A_.bx, B_.bx) > 4 and min(A_.by + A_.bh, B_.by + B_.bh) - max(A_.by, B_.by) > 4:
                warns.append(f"nodes {A_.id} and {B_.id} overlap: give them different col/row values")
    for gr in spec.get("groups", []):
        x0, y0, x1, y1 = gboxes[gr["id"]]
        for n in nodes.values():
            if n.id in gr["members"]:
                continue
            ncx, ncy = n.bx + n.bw / 2, n.by + n.bh / 2
            if x0 < ncx < x1 and y0 < ncy < y1:
                warns.append(f"group {gr['id']} also covers node {n.id} which is not a member: reorder rows/cols so each group is a compact block")
    if arch:
        named = {}
        for e_ in load_index().values():
            for k_ in [e_["id"], e_["name"]] + e_.get("aliases", []):
                named.setdefault(k_.lower(), e_)
        for n in nodes.values():
            if not n.entry and n.get("label"):
                hit = named.get(str(n.label).lower().strip())
                if hit:
                    warns.append(f'node {n.id} "{n.label}" matches approved logo "{hit["id"]}" but has no icon: add "icon": "{hit["id"]}"')
        with_logo = sum(1 for n in nodes.values() if n.entry)
        inferred = [n for n in nodes.values() if n.get("role_src") == "inferred"]
        print(f"icons: {with_logo} approved brand logos, {len(nodes) - with_logo} role icons "
              f"({len(inferred)} chosen from the label: " + ", ".join(f"{n.id}={n.role}" for n in inferred) + ")")
        for n in inferred:
            if n.role == "service" and role_icons.infer(n.get("label")) is None:
                warns.append(f'node {n.id} "{n.label}": no role matched, using the generic service icon: set "role" (see role_icons.py --list)')
        if len(nodes) > 18:
            warns.append(f"{len(nodes)} components: aggregate related ones into one component (aim for 12 to 16; the deliverable stays ONE image)")
    # ---- canvas
    allx = [n.bx for n in nodes.values()] + [n.bx + n.bw for n in nodes.values()]
    ally = [n.by for n in nodes.values()] + [n.by + n.bh for n in nodes.values()]
    for (x0, y0, x1, y1) in gboxes.values():
        allx += [x0, x1]; ally += [y0, y1]
    W = max(allx) + 60
    H = max(ally) + 60
    if W > 3000 or H > 2200 or W / H > 3.2 or H / W > 2.2:
        warns.append(f"canvas is {W:.0f}x{H:.0f}: aim for roughly 16:9 and under 2800x1600. Use fewer columns (stack more nodes per column), group nodes, or aggregate components (still ONE image)")
    head = []
    if spec.get("title"):
        tcolor = S["title"]
        fs = 30 if style_name == "default" else 26
        head.append(f'<text x="40" y="52" font-size="{fs}" font-weight="700" fill="{tcolor}">{esc(spec["title"])}</text>')
        if spec.get("subtitle"):
            head.append(f'<text x="40" y="82" font-size="15" fill="{S["sub"]}">{esc(spec["subtitle"])}</text>')
        if style_name == "azure" and spec.get("azure_wordmark"):
            pass
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W:.0f}" height="{H:.0f}" '
           f'viewBox="0 0 {W:.0f} {H:.0f}" font-family="{FONT}">{defs}<rect width="100%" height="100%" fill="{S["bg"]}"/>'
           + "".join(head) + "".join(group_svg) + "".join(edge_svg) + "".join(node_svg) + "".join(label_svg) + "".join(badge_svg) + "</svg>")
    return svg, warns


def badge(S, x, y, n):
    if S["badge"] == "square":
        return (f'<g><rect x="{x - 13:.1f}" y="{y - 13:.1f}" width="26" height="26" rx="5" fill="{S["badge_fill"]}"/>'
                f'<text x="{x:.1f}" y="{y + 6:.1f}" text-anchor="middle" font-size="16" font-weight="700" fill="{S["badge_text"]}">{esc(n)}</text></g>')
    return (f'<g><circle cx="{x:.1f}" cy="{y:.1f}" r="14" fill="{S["badge_fill"]}"/>'
            f'<text x="{x:.1f}" y="{y + 5.5:.1f}" text-anchor="middle" font-size="15" font-weight="600" fill="{S["badge_text"]}">{esc(n)}</text></g>')


def to_png(svg_path, png_path, scale):
    exe = shutil.which("rsvg-convert")
    if exe:
        subprocess.run([exe, "-z", str(scale), str(svg_path), "-o", str(png_path)], check=True)
        return True
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            b = p.chromium.launch()
            pg = b.new_page(device_scale_factor=scale)
            pg.goto("file://" + str(svg_path.resolve()))
            pg.locator("svg").screenshot(path=str(png_path))
            b.close()
        return True
    except Exception as ex:  # noqa: BLE001
        print("PNG conversion unavailable:", ex)
        return False


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec", type=Path, nargs="?")
    ap.add_argument("--out-dir", type=Path, default=Path("."))
    ap.add_argument("--png-scale", type=float, default=2)
    ap.add_argument("--allow-missing-logos", action="store_true",
                    help="render text-only nodes for logos not in the approved set (needs the user's permission)")
    ap.add_argument("--list-logos", action="store_true")
    a = ap.parse_args()
    if a.list_logos:
        for e in json.loads((LOGOS / "index.json").read_text())["logos"]:
            print(f'{e["id"]:16} {e["name"]:28} aliases: {", ".join(e["aliases"])}')
        return
    if not a.spec:
        ap.error("spec file required")
    spec = json.loads(a.spec.read_text())
    svg, warns = build(spec, a.allow_missing_logos)
    a.out_dir.mkdir(parents=True, exist_ok=True)
    stem = a.spec.stem
    svg_path = a.out_dir / f"{stem}.svg"
    svg_path.write_text(svg)
    print(svg_path)
    png_path = a.out_dir / f"{stem}.png"
    if to_png(svg_path, png_path, a.png_scale):
        print(png_path)
    for w in warns[:15]:
        print("WARN", w)
    if len(warns) > 15:
        print(f"WARN ... and {len(warns) - 15} more; fix the first ones and re-run")


if __name__ == "__main__":
    main()
