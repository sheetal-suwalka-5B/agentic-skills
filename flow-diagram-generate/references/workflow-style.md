# Workflow diagram style and rules

Applies to every Workflow Diagram. Reference examples (style and layout only, never content): `assets/examples/workflow/`
- `workflow-example-1-escalation-lanes.jpg`: horizontal lanes by escalation level, short box labels, decisions with Yes/No, a loop routed over the top, side notes outside the boxes.
- `workflow-example-2-payroll-swimlane.png`: vertical swimlanes by actor, rectangles for steps, diamonds for decisions, dashed arrows for alternate paths, pill terminals.
- `workflow-example-3-engineering-swimlane.jpg`: horizontal lanes with the lane name on the left, thin outlined boxes, branch labels on the line.

## Box text: crisp and direct
- A process box holds a short verb phrase: verb + object, 2 to 6 words, at most 7 (for example "Register ticket", "Run L1 diagnosis", "Notify client"). Never a sentence or a paragraph.
- A decision holds a short question of at most 5 words ending in "?" ("Known fix?", "Resolved?"). Put Yes/No (or the condition word) on the outgoing arrows, not in the box.
- Start/end pills: at most 5 words ("New email arrives", "End").
- No explanations, rationale, field lists, schemas, parentheses, colons or timing prose inside boxes. Keep literal source terms that carry meaning (a system name, a time such as "10 minutes", "EST") but shorten around them. The full detail stays in the source mapping and the final reply, not in the picture.
- Shorten by dropping articles and filler, not by changing meaning. Never merge two source steps into one box unless the source treats them as one action (record the mapping). If a source step is long, keep its core action and put the remainder in the traceability notes.
- If a step is notable but not an action, add a numbered badge or a small note outside the lanes only when the user asked for it. Default: none.

## Layout
- Lanes (swimlanes) by actor or system when the source identifies who performs each step; otherwise one lane with no label. Lane names are short nouns ("User", "Level 1 support", "ServiceNow").
- Flow runs left to right; loops go back over the top channel; decisions continue straight on Yes (or the first branch) and leave top or bottom for the other branch.
- Orthogonal connectors, one arrowhead per connector, dashed only for planned or alternate paths the source marks that way, labels on the line, no crossing of unrelated boxes.
- Same box size, spacing, type size and line weight everywhere. Optional step numbers only when the source has them.
- Logos: an app logo inside a process box (left of the label, or above it for wide wordmarks) when the step is performed by that app and the logo is in `assets/logos` or otherwise approved. No logos in decisions, start/end pills or lane labels.
- Look: always modelled on `assets/examples/workflow/` (there is no separate default workflow reference). `style` only picks the palette: `default` is a neutral navy/grey palette; `azure` and `aws` use that cloud's palette so the workflow matches the architecture diagram. The layout, box shapes and label rules never change with the style.

## Orientation and size
- Default for long workflows (more than about 7 steps) or three or more actors: **horizontal swimlanes** (lanes are rows, flow left to right). Short single-actor flows can run vertical (lanes as columns, flow top to bottom). `--orientation auto|horizontal|vertical` (auto picks horizontal when lanes are defined or there are more than 6 columns).
- Never stack stage sections vertically into one tall page. Show stages as bands under the lanes with the spec's `stages` list (`[{"label":"Payment","nodes":["pay","ok"]}]`), or as swimlanes.
- If the diagram would exceed about 4800 px wide, never split it into several images. Condense instead: aggregate sub-steps into one box, keep the main path and key decisions, cut stages or lanes that add nothing, shorten labels, then re-render. The deliverable is always ONE workflow image.

## Script
Use `scripts/build_workflow.py` for every workflow so results are consistent (see below). It places columns automatically, routes connectors, lints labels, warns on crossings and writes a `.graph.json` for `scripts/check_fidelity.py`.

```bash
python3 SKILL_DIR/scripts/build_workflow.py spec.json --out-dir OUT --strict
```
Spec fields: `style` (default|azure|aws), `title`, `subtitle`, `lanes:[{id,label}]`, `stages:[{label,nodes}]`, `orientation`, `nodes:[{id,label,type(start|process|decision|end),lane,icon,semantic(input|process|llm|api|storage|terminal),col?,badge?}]`, `edges:[{from,to,label,style(dashed),route?,mid?}]`. Starter: `assets/spec-examples/workflow-swimlane.json`.
- `--strict` fails on labels that are too long or read like explanations; fix the label, do not disable the check.
- Fix every `WARN` (move a node to another lane or set `col`, or set an edge `route`) and re-run. Then view the PNG and compare with the source inventory.
- `LINT` and `WARN` lines are for you; do not mention them to the user unless something stays unresolved.
