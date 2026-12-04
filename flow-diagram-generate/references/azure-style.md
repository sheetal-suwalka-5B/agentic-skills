# Azure architecture style

Use when the user chooses **Azure style**. Style only: the examples' services, labels and flows are never source content. Use Azure-style visuals even if the source names no Azure service, but do not invent Azure services, subscriptions, VNets or regions the source does not support (see fidelity-and-conversion.md). Map a non-Azure system to its own official logo or a neutral icon with its own name, never to an Azure service.

## Examples (view them before rendering)
Each example is a Visio-exported SVG with a rendered PNG beside it. Pass the PNGs to the renderer as visual references, separate from the source and from logo files. Do not load the SVG text into context.

| File | Shows |
|---|---|
| `assets/examples/azure/azure-example-1.png` (+ `.svg`) | Network layout: one thin blue boundary box, dotted hub, spoke, DNS and perimeter virtual-network groups holding framed resource subnets, outside actors (on-premises, IoT devices, public internet) on the left, green numbered circles, labelled black arrows, Microsoft Azure wordmark bottom-left |
| `assets/examples/azure/azure-example-2.png` (+ `.svg`) | Platform plus network: a green outlined platform box with dashed inner groups of product icons, solid blue VNet boxes with dashed subnet groups, short labels on thin lines (VNet peering, protocol), green numbered circles |
| `assets/examples/azure/azure-example-3.png` (+ `.svg`) | Access flow: left-to-right journey with a user, coloured header tabs on dotted groups (Authentication, Authorization JIT, Network access JIT), green numbered circles, thick black arrows, purple and green dashed branches, callout text beside the diagram |
| `assets/examples/azure/azure-example-4.png` (+ `.svg`) | Pipeline: actors on the left, rounded dashed stage groups (Extraction, Storage, Analysis, Interact and visualize) with a numbered circle on each, icon with plain label, thin black arrows with short labels, a single branch beneath |
| `assets/examples/azure/azure-example-5.png` (+ `.svg`) | Dense application: on-premises and Azure halves split by a dotted line, dotted virtual network, two parallel cluster stacks of framed rows (icon plus bold title and one detail line), data and monitoring services on the right, green numbered circles |

Take from these: one thin boundary at most, dotted or dashed groups named from the source, plain icon labels, green numbered circles in flow order, short arrow labels. Do not copy their services, wording or layouts.

## Visual rules
- White canvas, Segoe UI (or similar clean sans-serif) in black or near-black. Flat, no shadows or gradients.
- **Grouping**: white canvas with dotted or dashed blue/grey groups (rounded for stages, square for networks) and plain headings, optionally a solid blue network box or a coloured header tab (light blue, lavender, green) on a group; light grey panels or tall outlined columns also fit. Use stage and network names that exist in the source; for flows without stages use a single thin blue (#4F6BED-ish) boundary box only where a real boundary is evidenced.
- **Icons**: official Azure architecture icons (and partner logos such as Databricks, Spark, GitHub, Docker as official marks) about 48-64 px, with the service name beneath in plain text, 2 lines max. Do not recolor or redraw; retrieve official icons per the logo rules in SKILL.md. If none is retrievable, ask as SKILL.md describes.
- **Connectors**: black orthogonal arrows with solid heads; an alternate green (#548235) arrow may show a second flow type, used consistently. Short labels beside the arrow ("Auto Loader", "Events").
- **Step badges**: filled green (#107C10) circles with white numbers in flow order, placed on or beside the arrow or element. No legend by default.
- Include the "Microsoft Azure" wordmark bottom-left only when the user asks for an official Azure-branded look; otherwise leave it out, and never present an unofficial diagram as a Microsoft publication.
- Text under tiles may carry a one-line annotation like the examples; keep to one short line.

## Renderer prompt checklist
State: Azure architecture diagram style per the attached examples; white background; light grey stage panels or outlined columns with headings from the source; official icons with plain 2-line labels; black orthogonal arrows; green numbered circles in flow order; no legend; plus the usual component/integration inventory and the app-to-logo map.
