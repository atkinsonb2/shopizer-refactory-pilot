# Verifier Parity Report — shopizer/Catalog slice-01-reference-data

First empirical Verifier run against the Migrator's emission for this slice. Independent grader; did not author the target code.

---

## Gate decision

| Field | Value |
|---|---|
| `parity_report.status` | **`blocked`** |
| Rationale | derived from `parity_summary`: blocker=1, major=4, minor=3, cosmetic=0 |

In a real engagement, a `blocked` status requires customer disposition on the blocker before cutover can proceed. On this public pilot artifact, the blocker is preserved as evidence of what the pipeline catches — not resolved or papered over.

---

## Parity summary

| Severity | Count | Disposition shape |
|---|---|---|
| blocker | **1** | requires customer sign-off before cutover; here: deferred to Phase 2 |
| major | 4 | customer signoff for deferral; runbook callouts required |
| minor | 3 | deferral acceptable; standard runbook entries |
| cosmetic | 0 | — |
| **Total deltas** | **8** | |

The Migrator emitted 10 parity assertions + 4 discovered deltas. The Verifier evaluated assertions independently and emitted 8 deltas of its own — some agreement with the Migrator, two findings the Migrator missed entirely, and reclassification of Migrator deltas into the canonical six-value sub_classification enum.

---

## The blocker — `vd-002`

**Classification:** `gap` / `intended-but-undocumented`
**Severity:** `blocker`
**Location:** `target_topology.cross_cutting.auth` (architectural, not file-specific)
**Suggested disposition:** `manual-oracle-authorship` (customer needs to author the auth wire-up)

**The finding:** The Migrator emitted a Lambda surface (`infra/lintel/reference_data/lambda_function.py`) with **no auth wrapper**. The Architect's `target_topology.cross_cutting.auth` cited `auth.jwt-endpoint` as the primary primitive, but that primitive is **not in the Phase-1 dictionary** (Phase 1 ships only `data.table`, `workflow.pipeline`, `compliance.audit-event`). The Migrator surfaced this as `dd-002` with `sub_classification: missing-primitive-coverage` (outside the canonical six-value enum) and severity unassigned.

**The Verifier:**

1. **Escalated severity to `blocker`.** The Migrator framed this as Phase-2 dictionary work. The Verifier judges the operational reality differently: the slice as authored ships a public-ish Lambda surface with no auth boundary. Even if API Gateway / front-door auth is layered later, the slice should not cut over without explicit customer disposition on the auth boundary.
2. **Reclassified to canonical `intended-but-undocumented`.** The intent is captured in `target_topology.cross_cutting`, but the implementing primitive is undocumented in the Phase-1 dictionary.

**In a real engagement, customer disposition options would be:**

1. **Defer with explicit signoff** — customer accepts the slice ships without auth at the Lambda layer; auth comes from a Phase-2 wrapper layer (API Gateway + Cognito authorizer / IAM resource policy / VPC-internal-only). Customer signs the deferral.
2. **Extend the Phase-1 dictionary** — author an `auth.jwt-endpoint` primitive, re-run the Architect against the existing slice plan, re-run the Migrator. Adds one slice's worth of runtime to the engagement.
3. **Wrap manually** — engineer the auth wrapper as a one-off addition to the slice's Terraform module. Captures the work as a non-dictionary engagement detail.

**On this public pilot:** the blocker is preserved as surfaced. The case study is honest about what the pipeline catches.

---

## Major findings (4)

### `vd-003` — caching cross-cut not migrated
**Location:** `target_topology.cross_cutting.caching` (architectural)
**Suggested disposition:** `accept-with-deferral`
**Notes:** Combined with vd-004's Scan-grade access, read-path regression is non-trivial for low-cardinality high-frequency reference-data lookups. Acceptable deferral if customer confirms current read volumes are within DynamoDB on-demand single-digit-ms P50 budgets; otherwise Phase-2 caching primitive is required pre-cutover.

### `vd-004` — Scan-grade access patterns
**Location:** `sm-core/.../ManufacturerRepository.java:22` (and product_type, product_variation repositories)
**Suggested disposition:** `accept-with-deferral`
**Notes:** Migrator surfaced this; Verifier broadened — the Scan-grade pattern applies to product_type and product_variation too. Save-then-uniqueness-check scans the entire table on every create; under load this becomes a hotspot. `data.indexed-table` is the Phase-2 evolution.

### `vd-005` — Manufacturer @UniqueConstraint on (MERCHANT_ID, CODE) lost
**Location:** `sm-core-model/.../Manufacturer.java:32`
**Suggested disposition:** `fix-in-target`
**Notes:** **Migrator-missed.** The Migrator's parity assertion `pa-002` claims the Manufacturer entity is materialized per Architect mapping but does not address the JPA `@UniqueConstraint` on `(MERCHANT_ID, CODE)`. Silent overwrite/collision on a unique business key is a data-integrity defect, not just a performance issue. Fix: add an application-layer uniqueness check in `save_manufacturer` mirroring the existing `save_product_variation` pattern.

### `vd-007` — audit-event conflates create vs update
**Location:** `sm-core/.../ManufacturerServiceImpl.java:86`
**Suggested disposition:** `fix-in-target`
**Notes:** Migrator `pa-007` claims `compliance.audit-event` is emitted at every state-changing boundary but conflates create and update under a single action verb. Downstream audit consumers (compliance review, security audit, data lineage) rely on distinguishing creation from mutation. Major severity because audit-event is load-bearing cross-cutting. Fix: emit `<entity>_created` vs `<entity>_updated` based on whether id was supplied on input.

---

## Minor findings (3)

### `vd-001` — ProductVariation has no dedicated legacy test
**Classification:** `gap` / `test-never-written`
**Disposition:** `manual-oracle-authorship`
**Notes:** Agrees with Migrator's `dd-001`. Snapped to canonical enum. Customer's domain SME should review the test the Migrator authored (`tests/test_reference_data.py:test_product_variation_uniqueness_enforced`) and confirm it matches business expectations.

### `vd-006` — DynamoDB Scan ordering undefined
**Location:** `sm-core/.../ProductTypeServiceImpl.java:45`
**Disposition:** `fix-in-target`
**Notes:** Static-analysis flag, not test-verified. Behavior plausibly equivalent but DynamoDB Scan ordering is undefined; customer may rely on store-specific override of global. Fix: in `get_product_type_by_code`, when both global and store-specific matches exist, prefer the store-specific row.

### `vd-008` — DynamoDB idempotent delete vs ServiceException semantics
**Location:** `sm-core/.../ManufacturerServiceImpl.java:38`
**Disposition:** `fix-in-target`
**Notes:** DynamoDB's idempotent delete is a common cloud-native pattern and may be desirable. But it diverges from legacy `ServiceException`-on-missing semantics, and audit records for phantom deletes pollute the compliance stream. Fix: `GetItem`-before-`DeleteItem`; only emit audit when the row existed.

---

## Independent verification — what the Verifier did differently than the Migrator

The Verifier is structurally independent of the Migrator. It read the target code and the legacy reference, then evaluated parity claim by claim:

| Migrator parity assertion | Verifier evaluation |
|---|---|
| `pa-002` Manufacturer mapping | **Verifier disagrees on completeness** — emits `vd-005` for the missing `@UniqueConstraint(MERCHANT_ID, CODE)` |
| `pa-007` audit-event preserves cross-cutting | **Verifier flags create/update conflation** — emits `vd-007` |
| Other 8 parity assertions | No contradicting evidence; Verifier emits no contradicting delta (implicit pass) |

| Migrator discovered delta | Verifier evaluation |
|---|---|
| `dd-001` (ProductVariation test missing) | **Agree, canonicalize.** Re-emitted as `vd-001`. |
| `dd-002` (missing-primitive-coverage for auth) | **Escalate to blocker, reclassify** to canonical `intended-but-undocumented`. Re-emitted as `vd-002`. |
| `dd-003` (missing-primitive-coverage for caching) | **Major severity, reclassify.** Re-emitted as `vd-003`. |
| `dd-004` (query-pattern-not-supported for Scan) | **Agree + broaden, reclassify.** Re-emitted as `vd-004`. |

The Verifier emitted four findings the Migrator didn't surface at all: `vd-005`, `vd-006`, `vd-007`, `vd-008`. Two of those are major severity. That's the structural value of an independent grader.

---

## Cost economics

| Metric | Value |
|---|---|
| Model | `claude-opus-4-7` |
| Input tokens | 44,740 |
| Output tokens | 5,110 |
| Cost | **$1.0543** |
| Cost cap | $15.00 |
| Headroom | $13.95 (93% unused) |
| Wall time | 63.2 seconds (one streaming call) |

See [`../cost_report.md`](../cost_report.md) for combined pipeline economics.
