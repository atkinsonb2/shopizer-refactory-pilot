# Refactory Pipeline — Architecture (Skeleton)

The Refactory pipeline is a six-agent system for converting legacy applications to cloud-native target topologies. This document describes the agent contracts and handoff shapes without exposing the agent system prompts themselves.

The pipeline's source — agent prompts, validation harnesses, persistence Terraform module, evaluation fixtures — lives in a private Wolfberg LLC repository.

---

## The six agents

| Agent | Role | Input | Output |
|---|---|---|---|
| **Cartographer** | Read the legacy app, emit a structural map | Source repo URL + test corpus | `module_graph.json` (R-01 schema v1.0) — modules, edges, IO surfaces, discovered gaps, toolchain |
| **Architect** | Read the map, emit a target design | `module_graph.json` + target dictionary + alternate dictionary | `target_topology.yaml` + `slice_plan.yaml` — per-module primitive mappings + slice DAG + cross-cutting + API contract strategy |
| **Migrator** | Generate target code for one slice | One slice from `slice_plan.yaml` + the slice's mappings + legacy source for the slice's modules | Target code tree + parity assertions + discovered deltas + cost report |
| **Verifier** | Independently grade the Migrator's emission | Migrator output + legacy reference + parity oracle | Parity report + discovered deltas (with severity + suggested disposition) + cost report |
| **Cutover Pilot** | Sequence the rollout | Verifier output + customer disposition + cutover strategy | Cutover runbook + rollout schedule |
| **Concertmaster** | Orchestrate handoffs | Engagement config + agent outputs | Per-engagement DDB records + S3 artifacts + EventBridge events + cost-cap enforcement |

This pilot exercised **Cartographer → Architect → Migrator → Verifier** on one slice. Cutover Pilot is engagement-specific; Concertmaster is the orchestration substrate (per-engagement Terraform module visible in shape only here).

---

## The structural rules

### Pluggable target

Every Refactory engagement loads a **target dictionary** — a versioned, authored vocabulary of cloud-native primitives. The Architect maps every legacy module to a primary primitive from the loaded dictionary AND an `alternate_primitive` (the second-best target if the loaded dictionary weren't in play). Both fields are mandatory per the Architect's contract.

The dictionary loaded for this pilot is `keystone-l44-v1` v`phase-1-three-rows-2026-05-12`, which ships three primitives:

- **`data.table`** — KMS-encrypted DynamoDB with PITR, hash-key persistence, schemaless beyond the hash key
- **`workflow.pipeline`** — Lintel worker-Lambda runtime, with stage definitions, retry policy, fan-out config
- **`compliance.audit-event`** — structured audit-event emission to CloudWatch Logs + Athena query layer

Phase 2 is queued: `auth.jwt-endpoint`, `data.indexed-table`, `cache.read-through`, `workflow.event-driven`, and others.

Alternate dictionaries (e.g., `aws-native-no-keystone`, `spring-boot-modernized`) are loadable per-engagement. The Migrator and Verifier are dictionary-agnostic — they generate / verify against whatever primitives the loaded dictionary defines.

### Verifier independence

The Verifier is **structurally independent of the Migrator**. It doesn't trust the Migrator's emission; it reads the target code, reads the legacy reference, and grades honestly.

If the Migrator authored both the target code AND the tests that verify it, the tests pass because they were authored to pass — and the customer's parity-to-legacy contract collapses. The Verifier exists to enforce that contract structurally: an agent that didn't write the migrated code is the only honest party to grade it.

On this pilot, the Verifier:
- Re-evaluated all 10 of the Migrator's parity assertions
- Disagreed with `pa-002` (Migrator-missed `@UniqueConstraint`)
- Flagged `vd-007` (Migrator-missed audit-event create/update conflation)
- Escalated `dd-002` (Migrator-soft-pedaled auth gap) from no-severity to blocker
- Reclassified Migrator deltas with non-canonical sub_classification values into the canonical six-value enum

That's the structural value of the Verifier stage.

### Discovered-deltas protocol

Every parity gap and defect surfaces as a **discovered-delta** record with the same six-value sub_classification taxonomy:

| Branch | Sub-classification | Default suggested disposition |
|---|---|---|
| Defect | `intended-but-undocumented` | `preserve-verbatim` + doc deferral |
| Defect | `bug-customer-wants-fixed` | `fix-in-target` |
| Defect | `bug-customer-wants-preserved` | `preserve-verbatim` |
| Gap | `test-never-written` | `traffic-replay-oracle` (if replayable) else `manual-oracle-authorship` |
| Gap | `disabled-or-ignored` | distinguish on inspection |
| Gap | `rotted` | `manual-oracle-authorship` |

Severity rolls up four ways: `blocker` (cutover impossible without disposition), `major` (customer signoff required for deferral), `minor` (deferral acceptable; standard runbook entry), `cosmetic` (aggregate counts only).

Customer disposition is one of five values: `traffic-replay-oracle`, `manual-oracle-authorship`, `accept-with-deferral`, `fix-in-target`, `preserve-verbatim`. The customer signs each delta's disposition before cutover.

### Cost-bounded execution

Every agent invocation tracks cumulative API spend against a per-slice cost cap. If the cap is approached, the agent halts cleanly with a `cost-cap-reached` status and emits whatever it has. The Concertmaster surfaces this to the operator for budget-extension decision.

This pilot's caps:
- Migrator: $20 cost cap; actual $2.41 (88% headroom)
- Verifier: $15 cost cap; actual $1.05 (93% headroom)

Cost caps protect against runaway slices. The pricing math is bounded.

### Per-engagement isolation

Every engagement gets its own per-engagement infrastructure provisioned by a Terraform module: KMS key, DynamoDB engagement table, S3 artifact bucket, EventBridge bus, six per-agent IAM roles with handoff-scope-bounded policies, Secrets Manager reference for the Anthropic API key. No cross-engagement IAM grants. Clean teardown via Terraform destroy of the module.

The module isn't in this public pilot (it's part of the private Refactory source), but its contract is referenced via the Migrator's persistence integration doc.

---

## Handoff contracts (skeleton)

Each agent has an **input contract** and **output contract** authored as separate schema documents in the private repo. The schemas are JSON/YAML-validated by the per-agent validation harness before any agent run. Public skeleton of the contracts:

| Agent | Input contract | Output contract |
|---|---|---|
| Cartographer | repo URL + auth + size constraints | `module_graph.json` per R-01 schema v1.0 |
| Architect | `module_graph.json` + target + alternate dictionaries + api_contract hint | `target_topology.yaml` + `slice_plan.yaml` + `architect_notes[]` |
| Migrator | one slice + slice dependencies + module_graph + target_topology + dictionary primitives + legacy source root + engagement context + cost budget | `target_code_tree` + slice_completion_report + parity_assertions + discovered_deltas + cost_report |
| Verifier | Migrator output + cartographer baseline + legacy app + reference oracle + engagement context | parity_summary + verifier_run + discovered_deltas |
| Cutover Pilot | Verifier output + customer dispositions + cutover_strategy | cutover_runbook + rollout_schedule + cutover_outcome |
| Concertmaster | engagement config + all agent outputs | DDB records + S3 artifacts + EventBridge events |

Schema documents in the private repo enumerate every field and validation rule.

---

## What's NOT in this skeleton

- The agent **system prompts** (kept private; IP separation per Wolfberg's operating model)
- The **validation harness** Python source
- The **per-engagement Terraform module** Python + HCL
- The **discovered-deltas protocol** taxonomy reference document (kept private; the six-value enum is public but the prose explanation of each value isn't)
- The **architect output fixtures** for shopizer/Catalog at run-level granularity (the R-02 v1.1 reference run; published Architect output is implicit via the slice_plan and target_topology references in the slice's mappings, not the full emission)

What IS in this skeleton: the agent contract shapes, the handoff structure, the cost-cap discipline, the Verifier-independence guarantee, the discovered-deltas taxonomy, the pluggable-target framing. Enough to understand what the pipeline does without exposing how the prompts are written.

For engagement inquiries: [wolfberg.ai/contact](https://wolfberg.ai/contact)
