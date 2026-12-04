# AWS architecture style

Use when the user chooses **AWS style**. Style only: the examples' services, labels and flows are never source content. Use AWS-style visuals even if the source names no AWS service, but do not invent AWS services, accounts, VPCs or regions the source does not support (see fidelity-and-conversion.md). Map a non-AWS system to a generic icon (database, user, server, document) with its own name, never to an AWS service.

## Examples (view them before rendering)
Pass these PNGs as visual references to the renderer, separate from the source and from logo files.

| File | Shows |
|---|---|
| `assets/examples/aws/aws-example-1.png` | Network and boundary-heavy design: AWS Cloud box, nested Region and VPC boxes, Availability Zone boxes with public and private subnet bands (green and blue tints), corporate data center box below, numbered blue squares, plain labels under service icons |
| `assets/examples/aws/aws-example-2.png` | Data and ML platform: AWS Cloud box with navy "aws" tab, dashed stage groups (data sources, ingest, connectors, prediction engine, application service, analyst tools) with large black numbered circles, one tinted platform panel, labelled arrows, partner logos beside AWS icons |
| `assets/examples/aws/aws-example-3.png` | Service architecture in planes: AWS Cloud box, dashed Control, Data, Workflow and Inference plane groups, an orange Lambda box and a pink Step Functions box holding rounded step boxes, user icon at far left, blue numbered squares |
| `assets/examples/aws/aws-example-4.png` | Pipeline: left column of sources (plain black line icons), dashed Data Ingestion, Data Persistence, ML and analytics, and Reporting groups, official service icons with 2-line labels, blue numbered squares, event labels on arrows |

Take from these: nested boundaries only where the design has them, dashed groups for logical stages, numbered badges in flow order, icon plus short label per component. Do not copy their service names, layouts or numbers.

## Visual rules
- White canvas, black or dark grey thin text in a clean sans-serif (Amazon Ember / Arial look). No gradients, shadows or decoration.
- **Boundaries**: AWS Cloud / account / VPC / region boxes with a small square icon tab at top-left and a title beside it. Tab colors: AWS Cloud dark navy (#232F3E) with the AWS mark; Region teal/blue (#00A4A6 or blue) border; VPC purple or green (#8C4FFF / #7AA116) border; subnets tinted green (public) and blue (private); account pink/magenta (#E7157B) border; corporate data center or other external grey (#7D8998); generic groups dashed grey. Use dashed boxes for logical groupings (tools, processing, analytics), solid for real boundaries. Only draw boundaries the source supports; label conceptual groups as such.
- **Icons**: 48-64 px square service icons from the official AWS Architecture Icons set, name beneath in 2 lines max, text centered. Category colors: compute orange, storage green, database/analytics/ML purple-pink families as the official set defines them; people and generic things as black line icons. Do not recolor or redraw; retrieve official icons per the logo rules in SKILL.md. If an official icon is not retrievable, ask as SKILL.md describes; never an imitation.
- **Connectors**: thin black orthogonal lines with solid arrowheads; double-headed only for true two-way flow. Labels short, placed beside the line, not on it.
- **Step badges**: numbered rounded squares (blue #007DBC) or filled black circles in the flow order, placed on or next to the element they describe. Add a short numbered list only if the source has step descriptions and the user wants it; default is badges without a legend.
- **Planes and stages**: dashed groups named for the stage or plane (Ingest, Data plane, Control plane, Reporting) when the source has them.
- Layout left to right: actors/sources, ingestion, platform/accounts, consumers. Keep whitespace generous; keep one icon-plus-label per component.

## Renderer prompt checklist
State: AWS architecture diagram style per the attached examples; white background; boundary boxes with icon tabs only where supported; official icons with 2-line labels; orthogonal black arrows; numbered badges in flow order; no legend; plus the usual component/integration inventory and the app-to-logo map.
