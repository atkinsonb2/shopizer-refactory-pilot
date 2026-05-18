# slice-01-reference-data — target code

Keystone-L44-v1 target for shopizer reference-data domains.

## Mappings implemented

| Legacy module | Primitive | Target file |
|---|---|---|
| sm-core-model/product/type | data.table | infra/sanctum/app_data/main.tf (product_type) |
| sm-core-model/product/manufacturer | data.table | infra/sanctum/app_data/main.tf (manufacturer) |
| sm-core-model/product/variation | data.table | infra/sanctum/app_data/main.tf (product_variation) |
| sm-core/product/type | data.table (service-layer) | infra/lintel/reference_data/lambda_function.py |
| sm-core/product/manufacturer | data.table (service-layer) | infra/lintel/reference_data/lambda_function.py |
| sm-core/product/variation | data.table (service-layer) | infra/lintel/reference_data/lambda_function.py |

## Cross-cutting

- **Audit** — `compliance.audit-event` emitted on every save/delete via `_write_audit()` to the workflow table. Implements target_topology.cross_cutting.audit primary.
- **Auth** — surfaced as discovered-delta dd-002 (auth.jwt-endpoint not in Phase-1 dictionary).
- **Caching** — surfaced as discovered-delta dd-003 (no caching primitive in Phase-1 dictionary; legacy hibernate-ehcache hot-path reads will see latency regression).

## Tests

`tests/test_reference_data.py` runs with `pytest` + `moto`. Coverage maps to legacy ManufacturerTest / ProductTypeTest patterns from sm-core/test/catalog. ProductVariation lacks a dedicated legacy repository test — see discovered-delta dd-001.
