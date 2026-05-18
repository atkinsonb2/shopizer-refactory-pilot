# The Eight Deltas — Reproduction Notes

The Refactory Verifier surfaced eight discovered-deltas for slice-01-reference-data. Each has a `delta_id`, classification, severity, location, evidence, and suggested disposition. This file is the reproduction index — for each delta, what to look at in the codebase and how the disposition would land.

Full machine-readable form lives in [`../slice-01-reference-data/verifier-output/output.json`](../slice-01-reference-data/verifier-output/output.json). Human-readable narrative in [`../slice-01-reference-data/verifier-output/parity_report.md`](../slice-01-reference-data/verifier-output/parity_report.md).

---

## Severity rollup

| Severity | Count | IDs |
|---|---|---|
| blocker | 1 | `vd-002` |
| major | 4 | `vd-003`, `vd-004`, `vd-005`, `vd-007` |
| minor | 3 | `vd-001`, `vd-006`, `vd-008` |
| cosmetic | 0 | — |

---

## `vd-002` — blocker

**Auth-primitive missing from Phase-1 dictionary; Migrator emitted public Lambda with no auth wrapper.**

- **Classification:** gap / `intended-but-undocumented`
- **Severity:** blocker
- **Suggested disposition:** `manual-oracle-authorship`
- **Where to look in the target code:** [`../slice-01-reference-data/migrator-output/code/infra/lintel/reference_data/lambda_function.py`](../slice-01-reference-data/migrator-output/code/infra/lintel/reference_data/lambda_function.py) — the Lambda handler has no auth check on its entry points.
- **Where to look in the target topology:** the Architect's `target_topology.cross_cutting.auth` cites `auth.jwt-endpoint` as the primary primitive. Compare against the Phase-1 dictionary's available primitives: only `data.table`, `workflow.pipeline`, `compliance.audit-event`.
- **Migrator's surface (before reclassification):** the Migrator emitted `dd-002` with `sub_classification: missing-primitive-coverage` (outside the canonical six-value enum) and no severity. The Verifier escalated to blocker and reclassified to canonical `intended-but-undocumented`.
- **Disposition path in a real engagement:** defer to Phase 2 with explicit customer signoff; auth wraps at API Gateway + Cognito authorizer layer. Customer signs the deferral; runbook callout records the Phase-2 deliverable.
- **On this public pilot:** preserved as surfaced. The pipeline catching this gap before any cutover IS the case study.

---

## `vd-005` — major (Migrator-missed)

**JPA `@UniqueConstraint(MERCHANT_ID, CODE)` on `Manufacturer` not enforced in DynamoDB target — silent data integrity defect.**

- **Classification:** defect / `bug-customer-wants-fixed`
- **Severity:** major
- **Suggested disposition:** `fix-in-target`
- **Where to look in the legacy:** [`Manufacturer.java`](https://github.com/shopizer-ecommerce/shopizer/blob/3.2.7/sm-core-model/src/main/java/com/salesmanager/core/model/catalog/product/manufacturer/Manufacturer.java) — class-level `@Table` annotation declares the uniqueness constraint. The constraint enforces that (`MERCHANT_ID`, `CODE`) pairs are unique at the database layer; insert collisions throw `DataIntegrityViolationException`.
- **Where to look in the target code:** [`infra/sanctum/app_data/main.tf`](../slice-01-reference-data/migrator-output/code/infra/sanctum/app_data/main.tf) — the `manufacturer` DynamoDB table is hash-keyed on `manufacturer_id` with no GSI for store+code, and no application-layer uniqueness check in [`lambda_function.py`](../slice-01-reference-data/migrator-output/code/infra/lintel/reference_data/lambda_function.py)'s `save_manufacturer` handler.
- **Migrator's relevant parity assertion:** `pa-002` (`implements-architect-mapping`) claims the Manufacturer entity is materialized per Architect mapping. The Verifier disagrees: the assertion is true for the data shape but silent on the uniqueness contract.
- **Disposition path in a real engagement:** fix-in-target. Add an application-layer uniqueness check in `save_manufacturer` that does a query-by-(`merchant_id`, `code`) before put, mirroring the pattern Migrator used for `save_product_variation` (which DID enforce the legacy uniqueness constraint, inconsistently).

---

## `vd-007` — major (Migrator-missed)

**`compliance.audit-event` emission conflates create and update action verbs.**

- **Classification:** defect / `bug-customer-wants-fixed`
- **Severity:** major
- **Suggested disposition:** `fix-in-target`
- **Where to look in the legacy:** [`ManufacturerServiceImpl.java`](https://github.com/shopizer-ecommerce/shopizer/blob/3.2.7/sm-core/src/main/java/com/salesmanager/core/business/services/catalog/product/manufacturer/ManufacturerServiceImpl.java) — Spring's `@Auditable` AOP wrapper emits distinct `manufacturer_created` and `manufacturer_updated` events to the audit log based on entity lifecycle state.
- **Where to look in the target code:** [`lambda_function.py`](../slice-01-reference-data/migrator-output/code/infra/lintel/reference_data/lambda_function.py) — the `save_manufacturer` handler emits a single `audit_event(action='manufacturer_saved')` regardless of whether the row is new or updating.
- **Why it matters:** downstream audit consumers (compliance review, security audit, data lineage) rely on distinguishing creation from mutation events. A single conflated event is a parity break that pollutes the audit stream silently.
- **Disposition path in a real engagement:** emit `<entity>_created` vs `<entity>_updated` based on whether `id` was supplied on input. Mirror the legacy convention. Major severity because audit-event is a load-bearing cross-cutting per the target dictionary.

---

## `vd-003` — major

**`caching` cross-cut not migrated; read-path regression for low-cardinality high-frequency reference data.**

- **Classification:** gap / `intended-but-undocumented`
- **Severity:** major
- **Suggested disposition:** `accept-with-deferral`
- **Where to look:** the Architect's `target_topology.cross_cutting.caching` cites a primary primitive that doesn't exist in Phase-1 dictionary. Combined with `vd-004` (Scan-grade access), the read-path regression is non-trivial.
- **Disposition path:** if customer confirms current read volumes are within DynamoDB on-demand single-digit-ms P50 budgets, accept-with-deferral. Otherwise Phase-2 caching primitive is required pre-cutover.

## `vd-004` — major

**Scan-grade access patterns for uniqueness checks; `data.indexed-table` is Phase-2 work.**

- **Classification:** gap / `intended-but-undocumented`
- **Severity:** major
- **Suggested disposition:** `accept-with-deferral`
- **Where to look:** [`infra/lintel/reference_data/lambda_function.py`](../slice-01-reference-data/migrator-output/code/infra/lintel/reference_data/lambda_function.py) — the `save_product_variation` handler does a full-table Scan to enforce uniqueness, where the legacy Java used a JPQL query with index-backed access via Hibernate. Same pattern applies to `manufacturer` and `product_type` lookups.
- **Why it matters:** under load, the Scan becomes a hotspot. For low-cardinality reference data (a few hundred manufacturers per merchant) the regression is tolerable; at scale the cost line stops being predictable.
- **Disposition path:** accept-with-deferral assuming `data.indexed-table` is the Phase-2 dictionary evolution.

---

## `vd-001` — minor

**`ProductVariation` has no dedicated legacy test; Migrator authored one.**

- **Classification:** gap / `test-never-written`
- **Severity:** minor
- **Suggested disposition:** `manual-oracle-authorship`
- **Where to look in the legacy:** the `sm-core/src/test/java/com/salesmanager/test/catalog/` directory has tests for product entities + manufacturer, but no dedicated `ProductVariationTest`. Indirect coverage exists via `ProductNextGenTest` but it's not exhaustive.
- **Where to look in the target code:** [`tests/test_reference_data.py`](../slice-01-reference-data/migrator-output/code/tests/test_reference_data.py) — the Migrator authored `test_product_variation_uniqueness_enforced` based on the legacy entity's `@UniqueConstraint` annotation.
- **Disposition path:** customer's domain SME reviews the Migrator-authored test, confirms it matches business expectations, signs off. Manual-oracle-authorship.

## `vd-006` — minor

**DynamoDB Scan ordering undefined; store-specific override of global may not deterministically win.**

- **Classification:** defect / `bug-customer-wants-fixed`
- **Severity:** minor
- **Suggested disposition:** `fix-in-target`
- **Where to look in the target code:** [`infra/lintel/reference_data/lambda_function.py`](../slice-01-reference-data/migrator-output/code/infra/lintel/reference_data/lambda_function.py) — `get_product_type_by_code` filters Scan results client-side, no explicit ordering.
- **Why it matters:** the legacy JPQL likely returned results ordered by JPA's default (typically primary key); business logic may rely on store-specific override winning over global. DynamoDB Scan ordering is undefined.
- **Disposition path:** explicit tiebreak in `get_product_type_by_code`: when both a global and store-specific match exist, prefer the store-specific row.

## `vd-008` — minor

**DynamoDB idempotent delete diverges from legacy `ServiceException`-on-missing semantics.**

- **Classification:** defect / `bug-customer-wants-fixed`
- **Severity:** minor
- **Suggested disposition:** `fix-in-target` (or accept idempotent semantics)
- **Where to look in the legacy:** `ManufacturerServiceImpl.delete` throws `ServiceException` when the entity is missing.
- **Where to look in the target code:** [`lambda_function.py`](../slice-01-reference-data/migrator-output/code/infra/lintel/reference_data/lambda_function.py) — `delete_manufacturer` performs a bare `DeleteItem` (idempotent by DynamoDB design) and emits an audit event regardless of whether the row existed.
- **Why it matters:** idempotent delete is a common cloud-native pattern and arguably preferable, but audit records for phantom deletes pollute the compliance stream. And callers that depended on the exception will silently succeed.
- **Disposition path:** customer choice. Option (a) `fix-in-target`: `GetItem`-before-`DeleteItem`; only emit audit when the row existed; raise on missing. Option (b) `accept-with-deferral`: accept idempotent semantics; document the divergence.

---

## What these eight findings represent

These are not failures of the Refactory pipeline. They're what the pipeline is designed to surface. The Migrator generated 13 files of substantively correct target code in 186 seconds for $2.41. The Verifier then graded that output honestly, surfaced the gaps, classified each, suggested disposition for each.

In a real engagement, the customer reviews the eight deltas, signs off on dispositions for each, and the slice ships at cutover with structured documentation of every known gap. That's the receipt customers buy.

The case study shows what *honest* parity-to-legacy refactoring looks like. Not zero findings — *every finding surfaced, classified, and dispositioned, before any cutover*.
