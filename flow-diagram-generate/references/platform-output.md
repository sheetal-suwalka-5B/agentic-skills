# Design-platform output (Miro, Lucid, other)

Use when the user picks a platform in Step 0. Choosing a platform authorizes creating the diagrams in **the user's own workspace** on that platform. It does not authorize sharing with other people: do not invite users, change permissions or make anything public unless asked.

Tool schemas for connectors are deferred; load them with ToolSearch before use. Tool names below are examples; go by the descriptions actually returned.

## Common flow
1. Settle the content and style first (source inventory, workflow + architecture views, AWS/Azure/default style) exactly as for images.
2. Build each diagram as an **editable native build** on the platform (SVG-to-diagram or shape/connector creation), not a pasted screenshot. The platform build follows the chosen visual style (AWS, Azure or the default architecture references; the workflow follows the workflow examples). Platform house styles (for example Miro's default palette guidance) are defaults only; the user's chosen style wins. Keep one board or document per request with the two views side by side or on two pages, titled "Workflow Diagram" and "Architecture Diagram".
3. Logos: place official logos retrieved under the SKILL.md logo rules as images on the canvas (for example Miro `image_create` via upload token or a public URL; Lucid image import). If the platform cannot take images, state which applications fall back to labelled shapes and ask permission first, as in the logo rules.
4. Verify by reading the result back (platform read or a rendered screenshot) against the inventory; fix before delivery.
5. Deliver the **platform link** for each created board or document, plus the short change summary. If the platform tool says it displays the result itself (Miro `board_show`), call it once and do not repeat the link in text.

## Miro
- Check the Miro connector is connected (tools like `mcp__Miro__*`). Load the canvas-composer guidance (`canvas_get_canvas_composer_skill`, step `design`, then the DSL step) before authoring; if the `miro-studio` skill is listed, load it too.
- Confirm board creation with the user in the same question batch as Step 0 (board name default: the source title). Use `board_create`, then `canvas_create_from_svg` with the SVG you author in the chosen style (frames for stage panels, shapes for components, connectors for flows, numbered shapes for badges), then `board_show`.
- Narrow edits to an existing board use the read/update tools (`canvas_read_as_svg`, `canvas_update_from_svg`) so unaffected content is left intact.

## Lucid
- Search with SearchMcpRegistry for "Lucid". If the connector exists but is not connected or not enabled in this chat, use SuggestConnectors so the user can connect it, then continue with image output in the meantime and say so; do not claim a Lucid link without a real created document.
- When available, create the document (for example `lucid_create_blank_document`) and populate it from SVG (`lucid_convert_svg_to_diagram`) or the connector's shape tools. Return the document link.

## Other platforms (Figma/FigJam, draw.io, Visio, Whimsical, etc.)
- SearchMcpRegistry for the named platform. If a connector with diagram-creation tools exists and is connected, follow the Common flow with it.
- If none is connected or no tool can create diagrams, tell the user plainly and offer: (a) connect it, or (b) an importable file the platform opens (SVG, or draw.io/Visio import where applicable) delivered with SendUserFile. Never fabricate a link.

## Failure handling
- Connector missing, auth expired, or a creation call fails twice: stop retrying, deliver exactly the two PNGs (one workflow, one architecture), say what failed, and give the one step the user must take to connect.
- Do not mix: when a platform build succeeded, still deliver images only if the user asked for both.
