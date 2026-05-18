# Discovered Deltas — slice-01-reference-data

**Verifier emission count:** 8

### vd-001 — `gap` / `test-never-written`
- **severity:** `minor`
- **location:** `sm-core/src/test/java/com/salesmanager/test/catalog` :: line `0` (target: `?`)
- **evidence.kind:** `static-analysis-signal`
- **suggested_disposition:** `manual-oracle-authorship`
- **notes:** Agree with Migrator dd-001. Snap to canonical enum 'test-never-written'. Severity minor: ProductVariation is low-cardinality reference data and the manual spec drawn from the service + entity constraints is reasonable. Disposition: manual-oracle-authorship — the customer's domain SME should review tests/test_reference_data.py:test_product_variation_uniqueness_enforced and confirm that the @UniqueConstraint encoded there matches business expectations.

### vd-002 — `gap` / `intended-but-undocumented`
- **severity:** `blocker`
- **location:** `target_topology.cross_cutting.auth` :: line `0` (target: `?`)
- **evidence.kind:** `static-analysis-signal`
- **suggested_disposition:** `manual-oracle-authorship`
- **notes:** Escalated to blocker (Migrator did not assign severity). The Migrator framed this as Phase-2 dictionary work, but the operational reality is that the slice ships a public-ish Lambda surface with no auth wrapper. Even if API Gateway / front-door auth is layered later, the slice as authored should not cut over without customer sign-off on the auth boundary. Reclassified sub_classification from non-canonical 'missing-primitive-coverage' to canonical 'intended-but-undocumented' — the intent is captured in target_topology.cross_cutting but the implementing primitive is undocumented in Phase-1 dictionary.

### vd-003 — `gap` / `intended-but-undocumented`
- **severity:** `major`
- **location:** `target_topology.cross_cutting.caching` :: line `0` (target: `?`)
- **evidence.kind:** `static-analysis-signal`
- **suggested_disposition:** `accept-with-deferral`
- **notes:** Severity major: combined with vd-004 (Scan-grade access), the read-path regression is non-trivial for low-cardinality high-frequency reference-data lookups (product_type, manufacturer). Disposition accept-with-deferral is appropriate if customer confirms current read volumes are within DynamoDB on-demand single-digit-ms P50 budgets; otherwise Phase-2 caching primitive is required pre-cutover. Reclassified to canonical 'intended-but-undocumented'.

### vd-004 — `gap` / `intended-but-undocumented`
- **severity:** `major`
- **location:** `sm-core/src/main/java/com/salesmanager/core/business/repositories/catalog/product/manufacturer/ManufacturerRepository.java` :: line `22` (target: `?`)
- **evidence.kind:** `static-analysis-signal`
- **suggested_disposition:** `accept-with-deferral`
- **notes:** Agree with Migrator dd-004 and broaden — the Scan-grade pattern applies not only to manufacturer but also to product_type and product_variation lookups. Severity major: the save_product_variation uniqueness check scans the entire product_variation table on every create; under load this becomes a hotspot. Disposition accept-with-deferral assuming customer agrees data.indexed-table is the Phase-2 evolution. Reclassified to canonical 'intended-but-undocumented'.

### vd-005 — `defect` / `bug-customer-wants-fixed`
- **severity:** `major`
- **location:** `sm-core-model/src/main/java/com/salesmanager/core/model/catalog/product/manufacturer/Manufacturer.java` :: line `32` (target: `?`)
- **evidence.kind:** `static-analysis-signal`
- **suggested_disposition:** `fix-in-target`
- **notes:** Migrator-missed. The Migrator's pa-002 claim asserts the Manufacturer entity is materialized per Architect mapping but does not address the @UniqueConstraint on (MERCHANT_ID, CODE). Recommend fix-in-target: add an application-layer uniqueness check in save_manufacturer mirroring the existing save_product_variation pattern. Severity major because silent overwrite/collision on a unique business key is a data-integrity defect, not just a performance issue.

### vd-006 — `defect` / `bug-customer-wants-fixed`
- **severity:** `minor`
- **location:** `sm-core/src/main/java/com/salesmanager/core/business/services/catalog/product/type/ProductTypeServiceImpl.java` :: line `45` (target: `?`)
- **evidence.kind:** `static-analysis-signal`
- **suggested_disposition:** `fix-in-target`
- **notes:** Static-analysis flag, not test-verified. The behavior is plausibly equivalent but DynamoDB Scan ordering is undefined; if the customer relies on deterministic precedence (e.g. store-specific override of global), the target needs an explicit tiebreak. Recommend fix-in-target: in get_product_type_by_code, when both global and store-specific matches exist, prefer the store-specific row.

### vd-007 — `defect` / `bug-customer-wants-fixed`
- **severity:** `major`
- **location:** `sm-core/src/main/java/com/salesmanager/core/business/services/catalog/product/manufacturer/ManufacturerServiceImpl.java` :: line `86` (target: `?`)
- **evidence.kind:** `static-analysis-signal`
- **suggested_disposition:** `fix-in-target`
- **notes:** Migrator pa-007 claims compliance.audit-event is emitted at every state-changing boundary but conflates create and update under a single action verb. If downstream audit consumers (compliance, security review, data lineage) rely on distinguishing creation events from mutation events, this is a parity break. Recommend fix-in-target: emit '<entity>_created' vs '<entity>_updated' actions based on whether the id was supplied on input. Severity major because audit-event is a load-bearing cross-cutting per dictionary row 3.

### vd-008 — `defect` / `bug-customer-wants-fixed`
- **severity:** `minor`
- **location:** `sm-core/src/main/java/com/salesmanager/core/business/services/catalog/product/manufacturer/ManufacturerServiceImpl.java` :: line `38` (target: `?`)
- **evidence.kind:** `static-analysis-signal`
- **suggested_disposition:** `fix-in-target`
- **notes:** Minor severity — DynamoDB's idempotent delete is a common cloud-native pattern and may be desirable. But it diverges from legacy ServiceException-on-missing semantics, and audit records for phantom deletes pollute the compliance stream. Recommend fix-in-target: GetItem-before-DeleteItem; only emit audit when the row existed. Operator/customer may instead choose accept-with-deferral if they want the idempotent semantics.
