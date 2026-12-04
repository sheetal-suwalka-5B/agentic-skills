# Diagram planning, clarification questions and quality gate

## Thinking process (do this before writing any spec)
1. **Purpose and audience.** What decision or understanding must the picture support? Who reads it (engineers, business, executives)? That sets the detail level.
2. **Study the examples.** Open `assets/examples/README.md`, then view the examples closest to this case: for the architecture, `default/` (or `aws/` or `azure/` when chosen); for the workflow, always `workflow/`; plus `anti-patterns`. Note which traits serve this source (for example lanes by actor, stage panels, a boundary box). Decide the layout yourself; do not copy any example.
3. **Inventory and abstraction.** List actors, systems, steps, decisions, stores, external parties. Architecture: merge to 8 to 16 components (aggregate repeated services into one component or one group). Workflow: keep each source step, but one box per action.
4. **Find unresolved identities and choices.** Mark every generic role that will appear in the picture without a concrete app (payment, database, queue, hosting, notification, maps, auth, LLM, BI, source control), every ambiguous branch or owner, and layout choices that change the result.
5. **Ask (see catalog below)** once, in one batch, only for items that materially change the output and are not in the source.
6. **Choose layout.** Architecture: layered left to right (sources, ingress, services, data, external) with compact group blocks; top to bottom only for a clear tiered stack. Workflow: horizontal swimlanes for long or multi-actor flows; vertical only for short flows (about 7 steps or fewer).
7. **Draft, render, review, iterate.** Write the spec, run the builder, read every WARN, look at the PNG against the quality gate below, fix and re-run (up to three passes) before delivery.

## Clarification questions (use AskUserQuestion; one batch of up to 4)
Ask only when the item will appear in the diagram and the source or the user has not said it. Give 2 to 4 concrete options, put the recommended one first, always include a "Keep generic" option for roles (a neutral icon and the role name), and let the user type another answer. Prefer options whose logos exist in `assets/logos` (run `build_diagram.py --list-logos`); other choices follow the logo rules in SKILL.md. Reuse every answer across both diagrams.

| Situation | Question | Options |
|---|---|---|
| Payment role without a provider | Which payment provider should the diagram show? | Stripe, Razorpay, PayPal, Keep generic |
| Database or store without an engine | Which database technology? | PostgreSQL, MySQL, Oracle, Keep generic |
| Event or queue role without a product | Which messaging system? | Apache Kafka, Azure Service Bus, AWS SQS/SNS, Keep generic |
| Hosting or cloud unspecified but style implies one | Which cloud hosts this? | Azure, AWS, Google Cloud, Not specified |
| LLM or AI role | Which model provider? | Claude, OpenAI, Gemini, Meta Llama, Keep generic |
| Reporting or BI role | Which BI tool? | Power BI, Tableau, Keep generic |
| Notification or chat role | Which channel? | Microsoft Teams, Outlook email, Slack, Keep generic |
| Source control or CI | Which platform? | GitHub, GitLab, Keep generic |
| Maps, SMS, identity or other third party | Which provider? | two or three common ones, Keep generic |
| Unclear who performs a step | Who performs <step>? | the candidate actors or systems from the source |
| Branch or loop outcome missing | What happens when <decision> is No? | the plausible outcomes, "Not specified" |
| Long workflow | Which layout? | Horizontal swimlanes (recommended), Vertical, Compact (fewer, aggregated steps) |
| Detail level matters | How detailed? | High level (up to 10 steps), Detailed (every step) |
| Output destination and style (Step 0 in SKILL.md) | see SKILL.md | |

Rules: do not ask what the source states; do not ask about more than the four most picture-changing items (decide the rest and state the assumption); never silently pick a vendor; when nobody can answer (unattended run), use the neutral icon and the role name, say so in one line, and offer to swap in a specific app.

## Quality gate (review the rendered PNG before delivery)
Architecture
- Understandable in five seconds: 8 to 16 components, one clear left-to-right (or top-to-bottom) story, groups are compact blocks that contain only their members.
- Every named application shows its approved logo; the builder prints the logo count. Roles the user chose to keep generic (or that have no logo) use the matching coloured role icon from `scripts/role_icons.py`, never a repeated generic box; each distinct role has its own icon. Zero logos on a diagram with named apps is a failure.
- Connectors: orthogonal, few crossings, none through boxes or group titles, no very long skip connectors (more than two columns); use group-level connectors to aggregate fan-out and fan-in; labels of one to three words.
- Canvas near 16:9, no large empty regions, readable text at normal zoom, at most about 2800 x 1600.
Workflow
- Orientation fits the size (horizontal swimlanes for long or multi-actor flows); no tall stack of stage sections.
- Crisp box labels, Yes/No on the arrows, loops routed around the outside, no explanations or actor captions under every box.
- No connector through a box or a lane title; stage bands (when used) sit under the lanes.
Both
- Names, logos, directions and planned status agree across the pair; nothing the source does not support was added.

## What the anti-pattern examples show (`assets/examples/anti-patterns/`)
- `avoid-1-architecture-no-logos-sprawling.png`: every component is a generic icon although apps were named; fan-out connectors run across group titles; groups sprawl with large empty canvas; the text is tiny relative to the canvas; the payment provider was left generic instead of asked about.
- `avoid-2-workflow-vertical-stack.png`: eight stage sections stacked vertically into a very tall picture; connectors cross section titles; each box carries a caption line (actor); no swimlanes; a horizontal layout would have been shorter and clearer.
