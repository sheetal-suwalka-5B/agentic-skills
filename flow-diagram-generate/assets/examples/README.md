# Example index

These are examples to learn from, not templates. Before drawing, look at the examples that resemble the user's case (at least one from each relevant family), note what makes them work, then design the layout for this source. Never reproduce an example's structure, labels, colors, systems or logos unless the user asks for that.

| Folder | Files | What to learn | Fits |
|---|---|---|---|
| `default/` | `default-architecture-1.png`, `default-architecture-2.png` (+ `.svg`), `default-architecture-3.png` (+ `.svg`) | 1: layered platform in one lavender boundary, sources left, consumers right, bold-name boxes with one detail line, coloured accents and pill labels on arrows. 2: access flow, a user journey through dotted headed groups with numbered green circles. 3: platform box beside network boxes with dashed subnets and labelled thin lines | Default architecture look when no cloud style is chosen. Not for workflows. Ignore the title/review block, author, brand name and legend in example 1 |
| `aws/` | `aws-example-1..4.png` | Nested AWS boundaries (Region, VPC, subnets), dashed stage and plane groups, numbered badges, labelled arrows | User chose AWS style |
| `azure/` | `azure-example-1..5.png` (+ `.svg`) | Dotted network and stage groups, green numbered circles, plain icon labels, labelled thin arrows | User chose Azure style |
| `workflow/` | `workflow-example-1..3` | Swimlane layouts (rows or columns), crisp short box labels, Yes/No on arrows, loops routed around the outside, side notes outside boxes | EVERY workflow, whatever style is chosen; pick rows (horizontal) for long flows |
| `anti-patterns/` | `avoid-1-architecture-no-logos-sprawling.png`, `avoid-2-workflow-vertical-stack.png` | What a poor result looks like: see `references/diagram-planning.md` | Check your draft against these faults before delivering |

Workflows always use `workflow/`, never an architecture example. Choosing among architecture examples: a service or data platform with layers (sources, ingest, process, store, serve) suits the default architecture references or the Azure layouts; an account, network or boundary-heavy design suits AWS boundaries; a process with several actors suits swimlanes; a short single-actor flow can be a single lane. Blend the traits that serve the use case.

## Role icons
`role-icons-sheet.png` (and `.svg`) shows every generic role icon the architecture builder can draw (`scripts/role_icons.py`). They are original, category-coloured tiles used when a component has no approved brand logo. Each distinct role has its own icon; brand logos always take priority.
