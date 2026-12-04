#!/usr/bin/env python3
"""Render a consistent swimlane workflow diagram from a JSON spec.

    python3 build_workflow.py spec.json --out-dir OUT [--orientation auto|horizontal|vertical] [--strict]

Orientation
  horizontal: lanes are rows, the flow runs left to right (best for long workflows, many steps or many actors).
  vertical:   lanes are columns, the flow runs top to bottom (best for short workflows, up to about 7 steps).
  auto:       horizontal when lanes are defined or there are more than 6 columns, otherwise vertical.

Rules enforced so every workflow looks alike
  * Boxes carry a crisp label only (process max 7 words, decision max 5, no sentences or explanations).
  * Column = longest path from the start (override with node "col"); loops return over a side channel.
  * Decisions: the "Yes" (or first) branch continues straight; other branches leave the box sideways.
  * Logos come only from assets/logos (index.json); a missing logo is an error unless --allow-missing-logos.
Writes <name>.svg, <name>.png and <name>.graph.json (nodes/edges for scripts/check_fidelity.py).
See references/workflow-style.md.
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_diagram import FONT, esc, load_index, logo_data, to_png, wrap  # noqa: E402

PALETTE = {
    "default": dict(edge="#1F3A6E", text="#1a2b45", title="#0B2A4A", sub="#5a6b85",
                    lane_a="#F4F9FD", lane_b="#FFFFFF", lane_line="#BBD4EE",
                    label_fill="#E7EEF9", label_text="#0B3C7A", box_r=10, box_w=1.3, semantic=True,
                    stage_fill="#E7EEF9", stage_text="#0B3C7A"),
    "azure": dict(edge="#000000", text="#000000", title="#000000", sub="#404040",
                  lane_a="#E6E6E6", lane_b="#F2F2F2", lane_line="#FFFFFF",
                  label_fill="#D0D0D0", label_text="#000000", box_r=2, box_w=1.5, semantic=False,
                  box_fill="#FFFFFF", box_stroke="#000000", badge="#107C10",
                  stage_fill="#D0D0D0", stage_text="#000000"),
    "aws": dict(edge="#16191f", text="#16191f", title="#16191f", sub="#545b64",
                lane_a="#FFFFFF", lane_b="#FFFFFF", lane_line="#7D8998",
                label_fill="#232F3E", label_text="#FFFFFF", box_r=2, box_w=1.5, semantic=False,
                box_fill="#FFFFFF", box_stroke="#16191f", badge="#007DBC",
                stage_fill="#232F3E", stage_text="#FFFFFF"),
}
SEMANTIC = {  # default style: blue input/trigger, grey process, purple LLM, orange API/external, green storage
    "input": ("#DEEBF7", "#9DC3E6"), "process": ("#EEF1F6", "#B8C3D6"), "llm": ("#E9E4F7", "#B7A8E6"),
    "api": ("#FDE9D4", "#F0B57A"), "storage": ("#E3F4E6", "#9ED3AB"), "terminal": ("#E7EEF9", "#A9BEDF"),
}
MAX_WORDS = {"process": 7, "decision": 5, "start": 5, "end": 5}
BOX_W, DEC_W, LANE_PAD, STAGE_H = 160, 176, 14, 30


def lint(nodes):
    msgs = []
    for n in nodes:
        t, lab = n["type"], n["label"]
        words = len(lab.split())
        if words > MAX_WORDS.get(t, 7):
            msgs.append(f'{n["id"]}: label has {words} words (max {MAX_WORDS.get(t, 7)}): "{lab}"')
        if re.search(r"[:;()]|\. |\.$", lab) or ("," in lab and words > 4):
            msgs.append(f'{n["id"]}: label reads like an explanation; keep verb + object only: "{lab}"')
        if t == "decision" and not lab.rstrip().endswith("?"):
            msgs.append(f'{n["id"]}: decision label should be a short question ending in "?"')
    return msgs


class N(dict):
    pass


def analyse(spec):
    lanes = spec.get("lanes") or [{"id": "_", "label": ""}]
    lane_ids = [l["id"] for l in lanes]
    nodes = {}
    for nd in spec["nodes"]:
        n = N(nd)
        n.setdefault("type", "process")
        n["lane"] = nd.get("lane", lane_ids[0])
        if n["lane"] not in lane_ids:
            sys.exit(f'ERROR: node {n["id"]} uses unknown lane {n["lane"]}')
        if n["id"] in nodes:
            sys.exit(f'ERROR: duplicate node id {n["id"]}')
        nodes[n["id"]] = n
    edges = [dict(e) for e in spec.get("edges", [])]
    for e in edges:
        for k in ("from", "to"):
            if e[k] not in nodes:
                sys.exit(f"ERROR: edge references unknown node {e[k]}")
    out = {i: [] for i in nodes}
    inc = {i: 0 for i in nodes}
    for e in edges:
        out[e["from"]].append(e)
        inc[e["to"]] += 1
    state, back = {}, set()

    def dfs(u):
        state[u] = 1
        for e in out[u]:
            v = e["to"]
            if state.get(v) == 1:
                back.add(id(e))
            elif state.get(v) is None:
                dfs(v)
        state[u] = 2

    for s in [i for i in nodes if inc[i] == 0] or [next(iter(nodes))]:
        if state.get(s) is None:
            dfs(s)
    for i in nodes:
        if state.get(i) is None:
            dfs(i)
    col = {}

    def depth(i, seen=()):
        if i in col:
            return col[i]
        if "col" in nodes[i]:
            col[i] = nodes[i]["col"]
            return col[i]
        preds = [e["from"] for e in edges if e["to"] == i and id(e) not in back and e["from"] not in seen]
        col[i] = max([depth(p, seen + (i,)) + 1 for p in preds] or [0])
        return col[i]

    for i in nodes:
        depth(i)
    slots = {}
    for i, n in nodes.items():
        n["col"] = col[i]
        k = (n["lane"], n["col"])
        n["sub"] = slots.get(k, 0)
        slots[k] = n["sub"] + 1
    rows = {l["id"]: 1 for l in lanes}
    for n in nodes.values():
        rows[n["lane"]] = max(rows[n["lane"]], n["sub"] + 1)
    return lanes, nodes, edges, back, rows


def build(spec, orientation="auto", allow_missing=False, strict=False):
    P = PALETTE[spec.get("style", "default")]
    table = load_index()
    lanes, nodes, edges, back, rows = analyse(spec)
    msgs = lint(nodes.values())
    if msgs and strict:
        sys.exit("ERROR: label lint failed:\n  " + "\n  ".join(msgs))
    ncols = int(max(n["col"] for n in nodes.values())) + 1
    has_lanes = bool(spec.get("lanes"))
    ori = orientation if orientation != "auto" else spec.get("orientation", "auto")
    if ori == "auto":
        ori = "horizontal" if (has_lanes or ncols > 6) else "vertical"
    H = ori == "horizontal"
    n_back = len([e for e in edges if id(e) in back or nodes[e["to"]]["col"] < nodes[e["from"]]["col"]])
    stages = spec.get("stages", [])

    # abstract geometry: u runs along the flow, v across the lanes
    PU = (BOX_W + 56) if H else 122
    PV = 104 if H else (DEC_W + 24)
    title_h = 150 if spec.get("title") else 50
    LABEL_U = (126 if H else 46) if has_lanes else 0
    u0 = 12 if H else title_h
    uc = u0 + LABEL_U + (34 if H else 22)  # first column starts here (flow axis)
    v0 = (title_h + 16 * n_back + 4) if H else (24 + 16 * n_back)
    lane_v, v = {}, v0
    for l in lanes:
        lane_v[l["id"]] = v
        v += rows[l["id"]] * PV + 2 * LANE_PAD - (4 if H else 0)
    v_lanes_end = v
    u_end = uc + ncols * PU + (6 if H else 10)

    def M(u, vv):
        return (u, vv) if H else (vv, u)

    missing, geo, node_svg = [], {}, []
    for n in nodes.values():
        t = n["type"]
        entry = None
        if n.get("icon"):
            entry = table.get(str(n["icon"]).lower().strip())
            if not entry:
                missing.append((n["id"], n["icon"]))
        n["entry"] = entry
        w = DEC_W if t == "decision" else BOX_W
        stacked = False
        if entry and t == "process":
            _, lw0, lh0 = logo_data(entry)
            stacked = lw0 / lh0 > 2.0
        inner = 104 if t == "decision" else w - 26 - (40 if entry and t == "process" and not stacked else 0)
        lines = wrap(n["label"], inner, 13, 3)
        h = 92 if t == "decision" else (46 if t in ("start", "end") else max(54, 24 + 17 * len(lines) + (22 if stacked else 0)))
        uu = uc + n["col"] * PU + PU / 2
        vv = lane_v[n["lane"]] + LANE_PAD + n["sub"] * PV + PV / 2 - (2 if H else 0)
        cx, cy = M(uu, vv)
        hu, hv = (w / 2, h / 2) if H else (h / 2, w / 2)
        geo[n["id"]] = dict(u=uu, v=vv, hu=hu, hv=hv, cx=cx, cy=cy, w=w, h=h)
        g = []
        if t == "decision":
            g.append(f'<polygon points="{cx:.1f},{cy - h / 2:.1f} {cx + w / 2:.1f},{cy:.1f} {cx:.1f},{cy + h / 2:.1f} {cx - w / 2:.1f},{cy:.1f}" '
                     f'fill="#FFFFFF" stroke="{P["edge"]}" stroke-width="{P["box_w"]}"/>')
        else:
            if P["semantic"]:
                sem = n.get("semantic") or ("terminal" if t in ("start", "end") else "process")
                fill, stroke = SEMANTIC.get(sem, SEMANTIC["process"])
            else:
                fill, stroke = P["box_fill"], P["box_stroke"]
            rx = h / 2 if t in ("start", "end") else P["box_r"]
            if not P["semantic"] and t in ("start", "end"):
                fill, stroke = ("#232F3E" if spec.get("style") == "aws" else "#2F3B52"), "none"
            g.append(f'<rect x="{cx - w / 2:.1f}" y="{cy - h / 2:.1f}" width="{w}" height="{h}" rx="{rx:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="{P["box_w"]}"/>')
        tx = cx
        txt_col = "#FFFFFF" if (not P["semantic"] and t in ("start", "end")) else P["text"]
        shift = 0
        if entry and t == "process":
            uri, lw, lh = logo_data(entry)
            if stacked:
                s = min(78 / lw, 17 / lh)
                dw, dh = lw * s, lh * s
                g.append(f'<image href="{uri}" x="{cx - dw / 2:.1f}" y="{cy - h / 2 + 8:.1f}" width="{dw:.1f}" height="{dh:.1f}"/>')
                shift = 11
            else:
                s = min(30 / lw, 30 / lh)
                dw, dh = lw * s, lh * s
                g.append(f'<image href="{uri}" x="{cx - w / 2 + 10:.1f}" y="{cy - dh / 2:.1f}" width="{dw:.1f}" height="{dh:.1f}"/>')
                tx = cx - w / 2 + 10 + 40 + (w - 20 - 40 - 6) / 2
        ty = cy - (len(lines) - 1) * 8.5 + 4.5 + shift
        wt = "600" if t in ("start", "end") else "400"
        for ln in lines:
            g.append(f'<text x="{tx:.1f}" y="{ty:.1f}" text-anchor="middle" font-size="13" font-weight="{wt}" fill="{txt_col}">{esc(ln)}</text>')
            ty += 17
        if n.get("badge") is not None:
            bc = P.get("badge", P["edge"])
            g.append(f'<circle cx="{cx - w / 2:.1f}" cy="{cy - h / 2:.1f}" r="12" fill="{bc}"/><text x="{cx - w / 2:.1f}" y="{cy - h / 2 + 4.5:.1f}" text-anchor="middle" font-size="12" font-weight="700" fill="#fff">{esc(n["badge"])}</text>')
        node_svg.append(f'<g id="n-{esc(n["id"])}">' + "".join(g) + "</g>")
    if missing and not allow_missing:
        sys.exit("ERROR: no approved logo for " + ", ".join(f"{i}:{ic}" for i, ic in missing) +
                 ". Ask the user, add it to assets/logos, or (with permission) use --allow-missing-logos.")

    def rect(u1, v1, u2, v2):
        (x1, y1), (x2, y2) = M(u1, v1), M(u2, v2)
        return min(x1, x2), min(y1, y2), abs(x2 - x1), abs(y2 - y1)

    # lanes
    lane_svg = []
    if has_lanes:
        for k, l in enumerate(lanes):
            vs = lane_v[l["id"]]
            ve = vs + rows[l["id"]] * PV + 2 * LANE_PAD - (4 if H else 0)
            fill = P["lane_a"] if k % 2 == 0 else P["lane_b"]
            x, y, w_, h_ = rect(u0, vs, u_end, ve)
            lane_svg.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w_:.1f}" height="{h_:.1f}" fill="{fill}" stroke="{P["lane_line"]}" stroke-width="1.2"/>')
            x, y, w_, h_ = rect(u0, vs, u0 + LABEL_U, ve)
            lane_svg.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w_:.1f}" height="{h_:.1f}" fill="{P["label_fill"]}" stroke="{P["lane_line"]}" stroke-width="1.2"/>')
            span = (LABEL_U - 20) if H else (PV - 16)
            ls = wrap(l["label"], span, 14, 3)
            ty = y + h_ / 2 - (len(ls) - 1) * 9 + 5
            for ln in ls:
                lane_svg.append(f'<text x="{x + w_ / 2:.1f}" y="{ty:.1f}" text-anchor="middle" font-size="14" font-weight="700" fill="{P["label_text"]}">{esc(ln)}</text>')
                ty += 17

    # stage bands (after the last lane): horizontal = strip under the lanes, vertical = strip to the right
    stage_svg = []
    for k, st in enumerate(stages):
        mem = [nodes[i] for i in st.get("nodes", []) if i in nodes]
        if not mem:
            continue
        c1, c2 = min(n["col"] for n in mem), max(n["col"] for n in mem)
        x, y, w_, h_ = rect(uc + c1 * PU + 4, v_lanes_end + 8, uc + (c2 + 1) * PU - 4, v_lanes_end + 8 + STAGE_H)
        stage_svg.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w_:.1f}" height="{h_:.1f}" rx="6" fill="{P["stage_fill"]}"/>')
        label = f'{k + 1} {st.get("label", "")}'.strip().upper()
        if H:
            stage_svg.append(f'<text x="{x + w_ / 2:.1f}" y="{y + h_ / 2 + 5:.1f}" text-anchor="middle" font-size="13" font-weight="700" fill="{P["stage_text"]}">{esc(label)}</text>')
        else:
            cxs, cys = x + w_ / 2, y + h_ / 2
            stage_svg.append(f'<text transform="rotate(90 {cxs:.1f} {cys:.1f})" x="{cxs:.1f}" y="{cys + 5:.1f}" text-anchor="middle" font-size="13" font-weight="700" fill="{P["stage_text"]}">{esc(label)}</text>')
    v_end = v_lanes_end + (STAGE_H + 16 if any(s.get("nodes") for s in stages) else 0)

    # edges
    edge_svg, label_svg, warns = [], [], []
    outs = {}
    for e in edges:
        outs.setdefault(e["from"], []).append(e)
    k_back = 0

    def pt(g, side):
        if side == "fwd":
            return (g["u"] + g["hu"], g["v"])
        if side == "bwd":
            return (g["u"] - g["hu"], g["v"])
        if side == "x+":
            return (g["u"], g["v"] + g["hv"])
        return (g["u"], g["v"] - g["hv"])

    for e in edges:
        a, b = nodes[e["from"]], nodes[e["to"]]
        A, B = geo[a["id"]], geo[b["id"]]
        route = e.get("route", "auto")
        is_back = id(e) in back or b["col"] < a["col"]
        if is_back:
            ch = v0 - 14 - 16 * k_back
            k_back += 1
            apts = [pt(A, "x-"), (A["u"], ch), (B["u"], ch), pt(B, "x-")]
        else:
            primary = True
            if a["type"] == "decision" and len(outs[a["id"]]) > 1:
                ys = [x for x in outs[a["id"]] if str(x.get("label", "")).strip().lower().startswith("y")]
                primary = (e in ys) if ys else (e is outs[a["id"]][0])
            same_v = abs(A["v"] - B["v"]) < 4
            if route == "auto":
                if b["col"] == a["col"]:
                    route = "v"
                elif same_v:
                    route = "h"
                elif a["type"] == "decision" and not primary:
                    route = "vh"
                else:
                    route = "hvh"
            down = B["v"] > A["v"]
            if route == "v":
                apts = [pt(A, "x+" if down else "x-"), pt(B, "x-" if down else "x+")]
            elif route == "h":
                apts = [pt(A, "fwd"), pt(B, "bwd")]
            elif route == "vh":
                apts = [pt(A, "x+" if down else "x-"), (A["u"], B["v"]), pt(B, "bwd")]
            else:
                a_end, b_start = A["u"] + A["hu"], B["u"] - B["hu"]
                mu = e.get("mid", b_start - min(22, max(6, (b_start - a_end) / 2)))
                apts = [pt(A, "fwd"), (mu, A["v"]), (mu, B["v"]), pt(B, "bwd")]
        pts = [M(u, vv) for u, vv in apts]
        dash = ' stroke-dasharray="8 5"' if e.get("style") == "dashed" else ""
        d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        edge_svg.append(f'<path d="{d}" fill="none" stroke="{P["edge"]}" stroke-width="1.6"{dash} marker-end="url(#ah)"/>')
        for i in range(len(pts) - 1):
            (x1, y1), (x2, y2) = pts[i], pts[i + 1]
            lx, hx = sorted((x1, x2)); ly, hy = sorted((y1, y2))
            for o in nodes.values():
                if o["id"] in (a["id"], b["id"]):
                    continue
                G = geo[o["id"]]
                if lx < G["cx"] + G["w"] / 2 - 2 and hx > G["cx"] - G["w"] / 2 + 2 and ly < G["cy"] + G["h"] / 2 - 2 and hy > G["cy"] - G["h"] / 2 + 2:
                    warns.append(f'edge {e["from"]}->{e["to"]} crosses node {o["id"]}; set "col"/"lane" or "route"')
        if e.get("label"):
            (x1, y1), (x2, y2) = pts[0], pts[1]
            if abs(y2 - y1) < 1:
                tx_, ty_, anc = x1 + (14 if x2 > x1 else -14), y1 - 8, "start" if x2 > x1 else "end"
            else:
                tx_, ty_, anc = x1 + 8, y1 + (20 if y2 > y1 else -10), "start"
            label_svg.append(f'<text x="{tx_:.1f}" y="{ty_:.1f}" text-anchor="{anc}" font-size="12" fill="{P["text"]}" stroke="#fff" stroke-width="4" paint-order="stroke">{esc(e["label"])}</text>')

    Wc, Hc = M(u_end, v_end)
    width, height = Wc + 30, Hc + 40
    if H:
        width, height = u_end + 24, v_end + 44
    else:
        width, height = v_end + 24, u_end + 40
    if width > 4800:
        warns.append(f"diagram is {width:.0f}px wide: aggregate or merge steps and shorten labels (the deliverable stays ONE image, never split)")
    if not H and height > 2400:
        warns.append(f"diagram is {height:.0f}px tall: use orientation horizontal or aggregate steps (stay one image)")
    head = ""
    if spec.get("title"):
        head += f'<text x="24" y="52" font-size="28" font-weight="700" fill="{P["title"]}">{esc(spec["title"])}</text>'
        if spec.get("subtitle"):
            head += f'<text x="24" y="80" font-size="14" fill="{P["sub"]}">{esc(spec["subtitle"])}</text>'
    defs = (f'<defs><marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse">'
            f'<path d="M0 0 L10 5 L0 10 z" fill="{P["edge"]}"/></marker></defs>')
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:.0f}" height="{height:.0f}" viewBox="0 0 {width:.0f} {height:.0f}" '
           f'font-family="{FONT}">{defs}<rect width="100%" height="100%" fill="#ffffff"/>{head}' + "".join(lane_svg) + "".join(stage_svg)
           + "".join(edge_svg) + "".join(node_svg) + "".join(label_svg) + "</svg>")
    kinds = {"start": "trigger", "end": "terminal", "decision": "decision", "process": "process"}
    graph = {"orientation": ori,
             "nodes": [{"id": n["id"], "label": n["label"], "kind": kinds.get(n["type"], "process"),
                        **({"system": n["entry"]["name"]} if n.get("entry") else {}),
                        **({"lane": n["lane"]} if has_lanes else {})} for n in nodes.values()],
             "edges": [{"id": f'{e["from"]}__{e["to"]}', "source": e["from"], "target": e["to"], "label": e.get("label", "")}
                       for e in edges]}
    return svg, graph, warns, msgs, ori


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec", type=Path)
    ap.add_argument("--out-dir", type=Path, default=Path("."))
    ap.add_argument("--png-scale", type=float, default=2)
    ap.add_argument("--orientation", choices=["auto", "horizontal", "vertical"], default="auto")
    ap.add_argument("--strict", action="store_true", help="fail when labels are too long or explanatory")
    ap.add_argument("--allow-missing-logos", action="store_true")
    a = ap.parse_args()
    spec = json.loads(a.spec.read_text())
    svg, graph, warns, msgs, ori = build(spec, a.orientation, a.allow_missing_logos, a.strict)
    a.out_dir.mkdir(parents=True, exist_ok=True)
    stem = a.spec.stem
    (a.out_dir / f"{stem}.svg").write_text(svg)
    (a.out_dir / f"{stem}.graph.json").write_text(json.dumps(graph, indent=1))
    print(a.out_dir / f"{stem}.svg")
    if to_png(a.out_dir / f"{stem}.svg", a.out_dir / f"{stem}.png", a.png_scale):
        print(a.out_dir / f"{stem}.png")
    print(a.out_dir / f"{stem}.graph.json")
    print(f"orientation: {ori}")
    for m in msgs:
        print("LINT", m)
    for w in warns:
        print("WARN", w)


if __name__ == "__main__":
    main()
