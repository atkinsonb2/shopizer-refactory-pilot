# Slice 01 — Reference Data

`product-type`, `manufacturer`, `product-variation` reference entities — the smallest viable no-deps slice from shopizer/Catalog's slice plan. ~1,003 production LOC across `sm-core-model` (entity layer) and `sm-core` (repository + service layer).

This slice was picked by the Refactory Architect as `order=1` in the slice DAG — leaf entities with minimal inbound dependencies. First-mover slice de-risks the `data.table` mapping pattern before higher-coupling slices land.

## Source modules

| Module path | Layer |
|---|---|
| `sm-core-model/product/type` | entity |
| `sm-core-model/product/manufacturer` | entity |
| `sm-core-model/product/variation` | entity |
| `sm-core/product/type` | repository + service |
| `sm-core/product/manufacturer` | repository + service |
| `sm-core/product/variation` | repository + service |

## Target dictionary

`keystone-l44-v1` v`phase-1-three-rows-2026-05-12` — ships three primitives:

- `data.table` — KMS-encrypted DynamoDB with PITR
- `workflow.pipeline` — Lintel worker-Lambda runtime
- `compliance.audit-event` — structured audit emission to CloudWatch Logs

Phase 2 of the dictionary is queued; it will include `auth.jwt-endpoint`, `data.indexed-table`, `cache.read-through`, and others.

## Artifacts in this directory

```
slice-01-reference-data/
├── README.md                       # This file
├── cost_report.md                  # End-to-end pipeline economics
├── migrator-output/                # Refactory Migrator emission (R-08b)
│   ├── code/                       # 13 files of target code
│   │   ├── infra/
│   │   │   ├── sanctum/app_data/   # 3 KMS+PITR DynamoDB tables in Terraform
│   │   │   └── lintel/reference_data/  # Lambda handler + Terraform wrap
│   │   ├── tests/                  # pytest scaffolding
│   │   └── README.md               # Migrator's own README for the slice
│   ├── manifest.json               # File byte_count + sha256 + primitive tag per file
│   ├── output.json                 # migrator_output_v1 schema-conformant emission
│   ├── parity_assertions.md        # 10 claims the Migrator made about parity
│   └── slice_completion_report.md  # Migrator's executive summary
└── verifier-output/                # Refactory Verifier emission (R-08c)
    ├── output.json                 # verifier_output_v1 + parity_report.status extension
    ├── parity_report.md            # 8 deltas, gate decision, disposition narrative
    ├── discovered_deltas.md        # Human-readable rendering of the 8 deltas
    └── api_call_log.json           # Per-call API trace (token counts + cost)
```

## Headline numbers

| Metric | R-08b Migrator | R-08c Verifier | Combined |
|---|---|---|---|
| API spend | $2.41 | $1.05 | **$3.46** |
| Operator time | 1.8 hrs | 1.1 hrs | **2.9 hrs** |
| Wall time (one call) | 186 s | 63 s | 249 s |
| Findings emitted | 4 deltas + 10 assertions | 8 deltas | 8 deltas final |

Pipeline cost: $3.46 in API spend across 2.9 hours of operator oversight. Traditional consulting equivalent for the same scope: $9K–$14K. See [`cost_report.md`](cost_report.md) for the full economics breakdown.

## Reading order

1. [`migrator-output/code/`](migrator-output/code/) — what the Migrator actually generated
2. [`migrator-output/parity_assertions.md`](migrator-output/parity_assertions.md) — the 10 claims the Migrator made about its emission
3. [`verifier-output/parity_report.md`](verifier-output/parity_report.md) — what the Verifier graded, the 8 deltas, the gate decision
4. [`cost_report.md`](cost_report.md) — end-to-end pipeline economics
5. [`../deltas/README.md`](../deltas/README.md) — per-delta reproduction notes for all 8 findings
