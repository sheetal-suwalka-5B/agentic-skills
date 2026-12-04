# Fidelity and conversion reference

## Semantic inventory
Create a working JSON graph before drawing. Keep it in the task output area, not inside this reusable skill. Use stable IDs. Record all information explicitly shown; retain literal labels, timing, source applications, conditions, status and connector meaning.

```json
{
  "nodes": [
    {"id":"receive","label":"New email arrives","kind":"trigger","system":"Outlook"},
    {"id":"check","label":"Maintenance email?","kind":"decision","system":"Pipeline"},
    {"id":"ignore","label":"Ignore email","kind":"terminal"},
    {"id":"extract","label":"Extract fields","kind":"process","system":"LLM"}
  ],
  "edges": [
    {"id":"read","source":"receive","target":"check","label":""},
    {"id":"no","source":"check","target":"ignore","label":"No"},
    {"id":"yes","source":"check","target":"extract","label":"Yes"}
  ]
}
```

Store optional visual changes only under `presentation` or the allowlisted presentation fields in the fidelity checker. Preserve all other node/edge fields. Use `kind` on edges to distinguish responses, control flow and data flow. Use `status: planned` only when supported; a dashed return arrow alone does not establish planned status.

For a refinement, compare baseline and candidate graphs with:

```bash
python3 SKILL_DIR/scripts/check_fidelity.py baseline.json candidate.json
```

Replace SKILL_DIR with this skill's directory. This is an exact logical model comparison, not a pixel, OCR, source-transcription or rendering verification. Review the rendered image separately. Never claim the script proves image fidelity.

## Sequence → workflow
- Convert actions into process nodes and explicit guards into decision branches.
- Preserve trigger, participants responsible for actions, requests, important responses, data reads/writes, conditions, terminal exits, loops, timing and planned status.
- Interpret `alt` as alternatives, `opt` as conditional execution, `loop` as repetition and `par` as concurrent paths. Never flatten these into one sequential path.
- Treat routine request/return pairs as one activity only when no response-specific outcome is lost. Record the mapping.
- Do not invent Yes/No alternatives from unguarded messages, infer a schedule from a return, or turn a rejection into a retry.
- Clarify unlabeled branches if their destination or condition cannot be determined. If useful progress is possible, mark the missing condition as unspecified instead.

## Sequence → architecture
- Project explicit participants into components; messages into labeled integration or data-flow connections; explicit persistence into data stores.
- Distinguish logical context from deployment architecture. Default to logical architecture when the source lacks deployment details.
- Group repeated calls between components where appropriate; keep bidirectional exchanges distinct when their direction matters.
- Keep component text to the application name and one short role, plus its appropriate logo. Use concise edge labels. Preserve detailed source semantics in the workflow and traceability mapping rather than copying them into the architecture image.
- Do not add extracted-field/schema panels, step-by-step processing bullets or exhaustive store-content lists. Compress descriptions without dropping material systems, connection directions, conditions or planned status.

- Show only evidenced boundaries, APIs, protocols, environments, queues, ownership and security controls. A product name does not establish its hosting cloud or network boundary.
- Do not infer AWS, Azure, VPCs, private endpoints, authentication, resiliency, capacity, observability, storage technology or an API method from silence.
- Do not imply that a static architecture view retains execution order, full branch logic or timing. Preserve that information in source mapping or an accompanying workflow when requested.
- Mark material omissions as unspecified in a short note outside the image. Never silently present an architecture inferred from the sequence as verified implementation.

### Crisp architecture example
For the Business Event Notification source, use labels such as `Databricks — Event processing & routing`, `LLM Extract — Llama 3.3 70B`, `Delta tables — Event history & CR mappings` and `ServiceNow — Change management`, with the appropriate verified logos. Label integrations briefly, for example `Extract fields`, `Save events` and `New: create CR`; retain `Rescheduled/Cancelled: update/cancel (planned)` where needed to preserve meaning. Keep the 11-field schema and cleaning/EST-validation details in the workflow and source mapping, not in architecture callouts. This is an abstraction example, not permission to impose these apps on other sources.

## Traceability
For transformations, maintain source IDs → output elements. Account for every material source node and relationship; record legitimate aggregation explicitly. The exact graph comparator is for workflow-preserving refinement, not an architecture projection or a sequence-to-process transformation.

## Regression case from skill development
The Business Event Notification example is a style reference and test case, not a template to impose on unrelated inputs. Its image includes a 10-minute Power Automate delay, maintenance-event filtering, duplicate and Delta-log checks, EST conversion, a start/end validation with log-only side exit, ServiceNow vendor/service matching, change creation, planned existing-change updates, Teams notification and End of run. Preserve whichever of these the supplied source actually contains. Do not inject approval cards, SharePoint, Excel or next-run whitelist feedback from another version. Do not silently change EST to ET. The exact supplied diagram controls meaning.

In this example, Map existing CR (Delta change log) uses Databricks; Update / cancel Existing CR uses ServiceNow even when the box is green. Semantic box color does not establish application identity.
