# Architecture builder (scripts/build_diagram.py)

This script is for architecture diagrams. Workflows use `scripts/build_workflow.py` (see `references/workflow-style.md`); its swimlane layout replaces the older `kind: "workflow"` grid mode, which is no longer used.

Deterministic renderer for consistent diagrams. It places approved logos from `assets/logos/`, draws the chosen style (aws, azure, default) and writes `<spec-name>.svg` (logos embedded) plus `<spec-name>.png`.

```bash
python3 SKILL_DIR/scripts/build_diagram.py spec.json --out-dir OUT      # PNG scale 2 by default
python3 SKILL_DIR/scripts/build_diagram.py --list-logos
```
Starter specs: `assets/spec-examples/{aws-architecture,azure-architecture,default-architecture-auto,workflow-swimlane}.json` (neutral samples; replace every node, label and edge with the user's source).

## Layout modes (architecture)
- **Auto layout (preferred):** give no `col`/`row` on any node. Columns come from the flow (longest path from the sources, loops ignored), nodes in a column are ordered by group then by their predecessors, and each column is centred. Add `"layer": N` on a node to force its column, `"row": R` to pin its row (use it to align a target with its source), and `"flow": "tb"` for top-to-bottom flow.
- **Explicit grid:** give `col` and `row` for every node.
- A group id can be an edge endpoint: `{"from":"clients_group","to":"gateway"}` draws one connector to the group box (use it to aggregate fan-out and fan-in). For layering, a group stands for all its members.
- Connectors that share a channel are spread automatically. Keep connectors short: place connected components in neighbouring columns; the script cannot reroute a long skip connector around other columns.

## Warnings to clear before delivery
Connector crossing a node or a group title, overlapping nodes or groups, a group covering non-member nodes, a label matching an approved logo with no `icon`, more than 18 components, canvas size or aspect out of range. The script also prints how many components use an approved logo; if named apps have none, add icons (or ask which app).

## Spec
```json
{"style":"aws|azure|default","kind":"architecture","title":"","subtitle":"",
 "groups":[{"id":"g1","label":"Ingest","kind":"...","members":["n1","n2"]}],
 "nodes":[{"id":"n1","label":"","sub":"","icon":"logo id or alias","role":"role icon id, e.g. api_gateway|payment_gateway|notification (optional; inferred from the label)",
           "col":0,"row":0,"shape":"icon|box|diamond|pill","semantic":"input|process|llm|api|storage|terminal","card":true,"badge":1}],
 "edges":[{"from":"n1","to":"n2","label":"","route":"auto|h|v|hv|vh|hvh|vhv","style":"solid|dashed|dotted","color":"alt","bidir":false,"badge":1,"mid":300}]}
```
- `col`/`row` are grid positions (floats allowed). Nodes in the same column and row-gap line up, so keep related nodes on shared rows/columns. Group boxes wrap their members; leave about +0.7 row or +0.4 column between neighbouring groups.
- Group `kind`: aws = cloud, account, vpc, external, region, dashed, plain; azure = panel, column, boundary; default (architecture) = container, dashed, outline.
- Architecture default shape is `icon` (logo or glyph with a label under it). Other shapes (`box`, `diamond`, `pill`) exist for special cases but workflow shapes belong in `build_workflow.py`.
- `icon` must resolve in `assets/logos/index.json`. A missing logo stops the run, matching the logo rules in SKILL.md; `--allow-missing-logos` (text-only node) only with the user's explicit permission. Every component that has no brand logo gets a **role icon** (`scripts/role_icons.py`, ~70 original coloured-tile icons: api_gateway, payment_gateway, notification, map, queue, database, auth ...). Set `"role"` (or `"icon": "<role id>"`) to choose one; if you leave it out the builder infers it from the label and prints what it chose. Run `python3 scripts/role_icons.py --list` for ids and `--sheet out.svg` for a gallery. Two different roles must never share an icon: a diagram where API gateway, payment and notification look the same is a failure. Approved brand logos always win over role icons. `icon_color` overrides the tile colour.
- `badge` draws the style's numbered marker (AWS blue square, Azure green circle, default navy circle).
- Edge `color: "alt"` uses the style's second connector color (Azure green, default purple). Dashed means planned/orchestration per the source, never decoration.

## Workflow
1. Build the spec from the Step 1 inventory so every source node and edge appears; keep node ids equal to inventory ids.
2. Run the script, open the PNG, fix every `WARN` (connector crossing a node, overlapping groups) by moving nodes or changing `route`, and re-run until clean.
3. Check the picture against the inventory as in Step 5 of SKILL.md. The script does not verify fidelity.
4. Reuse one spec style for the workflow and architecture pair so palette, badges and logos match; the chosen cloud style applies to both when the user picked AWS or Azure.

The builder is the preferred path when exact logos and consistency matter or image_generation is unavailable. image_generation remains an option for editing an existing image; in that case pass the logo PNGs as separate references.
