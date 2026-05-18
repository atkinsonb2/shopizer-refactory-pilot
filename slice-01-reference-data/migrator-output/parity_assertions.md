# Parity Assertions — slice-01-reference-data

### pa-001 — kind: `implements-architect-mapping`
- **target_file:** `infra/sanctum/app_data/main.tf`
- **target_symbol:** `aws_dynamodb_table.tables["product_type"]`
- **legacy_reference:** `sm-core-model/src/main/java/com/salesmanager/core/model/catalog/product/type/ProductType.java` :: `ProductType`
- **claim:** ProductType entity is materialized as a data.table hash-keyed on product_type_id with PAY_PER_REQUEST billing, KMS encryption at rest, and PITR enabled per Architect mapping and dictionary row 2.

### pa-002 — kind: `implements-architect-mapping`
- **target_file:** `infra/sanctum/app_data/main.tf`
- **target_symbol:** `aws_dynamodb_table.tables["manufacturer"]`
- **legacy_reference:** `sm-core-model/src/main/java/com/salesmanager/core/model/catalog/product/manufacturer/Manufacturer.java` :: `Manufacturer`
- **claim:** Manufacturer entity with embedded ManufacturerDescription i18n records is materialized as a data.table hash-keyed on manufacturer_id; description set collapses to the embedded `descriptions` list attribute per Architect mapping note.

### pa-003 — kind: `implements-architect-mapping`
- **target_file:** `infra/sanctum/app_data/main.tf`
- **target_symbol:** `aws_dynamodb_table.tables["product_variation"]`
- **legacy_reference:** `sm-core-model/src/main/java/com/salesmanager/core/model/catalog/product/variation/ProductVariation.java` :: `ProductVariation`
- **claim:** ProductVariation entity is materialized as a data.table hash-keyed on product_variation_id; legacy uniqueConstraint(MERCHANT_ID, PRODUCT_OPTION_ID, OPTION_VALUE_ID) is enforced at the application layer in save_product_variation.

### pa-004 — kind: `implements-architect-mapping`
- **target_file:** `infra/lintel/reference_data/lambda_function.py`
- **target_symbol:** `save_product_type / get_product_type / get_product_type_by_code / list_product_types_by_store / list_product_types_by_ids / delete_product_type`
- **legacy_reference:** `sm-core/src/main/java/com/salesmanager/core/business/services/catalog/product/type/ProductTypeServiceImpl.java` :: `ProductTypeServiceImpl`
- **claim:** ProductTypeServiceImpl + ProductTypeRepository + PageableProductTypeRepository operations are implemented as application-layer functions over the product_type data.table per Architect mapping for sm-core/product/type.

### pa-005 — kind: `implements-architect-mapping`
- **target_file:** `infra/lintel/reference_data/lambda_function.py`
- **target_symbol:** `save_manufacturer / get_manufacturer / get_manufacturer_by_code / list_manufacturers_by_store / count_manufacturers_by_store / delete_manufacturer`
- **legacy_reference:** `sm-core/src/main/java/com/salesmanager/core/business/services/catalog/product/manufacturer/ManufacturerServiceImpl.java` :: `ManufacturerServiceImpl`
- **claim:** ManufacturerServiceImpl + ManufacturerRepository + PageableManufacturerRepository operations are implemented as application-layer functions over the manufacturer data.table; eager-fetch joins on descriptions and merchantStore become embedded-attribute reads.

### pa-006 — kind: `implements-architect-mapping`
- **target_file:** `infra/lintel/reference_data/lambda_function.py`
- **target_symbol:** `save_product_variation / get_product_variation / get_product_variation_by_code / list_product_variations_by_store / list_product_variations_by_ids / delete_product_variation`
- **legacy_reference:** `sm-core/src/main/java/com/salesmanager/core/business/services/catalog/product/variation/ProductVariationServiceImpl.java` :: `ProductVariationServiceImpl`
- **claim:** ProductVariationServiceImpl + ProductVariationRepository + PageableProductVariationRepository operations are implemented as application-layer functions over the product_variation data.table.

### pa-007 — kind: `preserves-cross-cutting`
- **target_file:** `infra/lintel/reference_data/lambda_function.py`
- **target_symbol:** `_write_audit`
- **legacy_reference:** `target_topology.cross_cutting.audit` :: `compliance.audit-event`
- **claim:** compliance.audit-event is emitted at every state-changing boundary (save_product_type, save_manufacturer, save_product_variation, delete_* counterparts) per dictionary row 3 — synchronous PutItem on the workflow table with record_type="audit". Legacy had no audit emission for these entities; this is greenfield per the cross-cutting plan.

### pa-008 — kind: `passes-legacy-test`
- **target_file:** `tests/test_reference_data.py`
- **target_symbol:** `test_save_manufacturer_assigns_id_and_audits / test_get_manufacturer_by_code / test_list_manufacturers_by_store_with_language_and_name / test_count_manufacturers_by_store`
- **legacy_reference:** `sm-core/src/test/java/com/salesmanager/test/catalog (Manufacturer tests)` :: `ManufacturerTest`
- **claim:** Parity test cases cover the manufacturer save / lookup-by-code / list-by-store-with-language-and-name / count behaviors that the legacy ManufacturerTest exercises against the JPA repository.

### pa-009 — kind: `passes-legacy-test`
- **target_file:** `tests/test_reference_data.py`
- **target_symbol:** `test_save_product_type_assigns_id_and_audits / test_get_product_type_by_code / test_list_product_types_by_store / test_delete_product_type_audits`
- **legacy_reference:** `sm-core/src/test/java/com/salesmanager/test/catalog (ProductType tests)` :: `ProductTypeTest`
- **claim:** Parity test cases cover the product-type save / lookup-by-code / list-by-store / delete behaviors that the legacy ProductType test material exercises.

### pa-010 — kind: `matches-manual-spec`
- **target_file:** `tests/test_reference_data.py`
- **target_symbol:** `test_save_product_variation_assigns_id_and_audits / test_product_variation_uniqueness_enforced / test_get_product_variation_by_code / test_list_product_variations_by_store / test_delete_product_variation_audits`
- **legacy_reference:** `sm-core-model/src/main/java/com/salesmanager/core/model/catalog/product/variation/ProductVariation.java` :: `ProductVariation @UniqueConstraint`
- **claim:** ProductVariation has no dedicated legacy repository test (see dd-001); parity is asserted against the manual spec drawn from ProductVariationServiceImpl + the entity-level @UniqueConstraint(MERCHANT_ID, PRODUCT_OPTION_ID, OPTION_VALUE_ID).
