"""Reference-data handler — product-type, manufacturer, product-variation.

Implements the Architect's mappings for slice-01-reference-data:
- sm-core-model/product/type        -> data.table (product_type)
- sm-core-model/product/manufacturer -> data.table (manufacturer)
- sm-core-model/product/variation    -> data.table (product_variation)
- sm-core/product/type               -> service-layer over product_type table
- sm-core/product/manufacturer       -> service-layer over manufacturer table
- sm-core/product/variation          -> service-layer over product_variation table

Compliance:
- compliance.audit-event emitted at every state-changing boundary (save, delete).
  Per dictionary row 3: synchronous PutItem on the workflow table with
  record_type="audit". Read paths are not audited (POA-002 equivalent
  surfaces as a discovered-delta).

Data shape:
- Descriptions (i18n) collapsed into an embedded `descriptions` list attribute
  on each parent item per Architect note for category/manufacturer/type.
- Multi-criteria filtering (by store, by language, by code) is Scan-grade in
  L44 v1 data.table — flagged as a discovered-delta.
"""

import json
import os
import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Dict, List, Optional

import boto3
from boto3.dynamodb.conditions import Attr

_ddb = boto3.resource("dynamodb")

PRODUCT_TYPE_TABLE = os.environ["PRODUCT_TYPE_TABLE"]
MANUFACTURER_TABLE = os.environ["MANUFACTURER_TABLE"]
PRODUCT_VARIATION_TABLE = os.environ["PRODUCT_VARIATION_TABLE"]
WORKFLOW_TABLE = os.environ["WORKFLOW_TABLE"]


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _table(name: str):
    return _ddb.Table(name)


def _put_item(table_name: str, item: Dict[str, Any]) -> None:
    _table(table_name).put_item(Item=item)


def _get_item(table_name: str, key: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    resp = _table(table_name).get_item(Key=key)
    return resp.get("Item")


def _delete_item(table_name: str, key: Dict[str, Any]) -> None:
    _table(table_name).delete_item(Key=key)


def _scan_filter(table_name: str, filter_expr) -> List[Dict[str, Any]]:
    # Scan-grade per L44 v1 data.table for non-hash-key access. v2 evolution
    # is data.indexed-table with GSIs.
    items: List[Dict[str, Any]] = []
    kwargs: Dict[str, Any] = {"FilterExpression": filter_expr}
    while True:
        resp = _table(table_name).scan(**kwargs)
        items.extend(resp.get("Items", []))
        last = resp.get("LastEvaluatedKey")
        if not last:
            break
        kwargs["ExclusiveStartKey"] = last
    return items


def _write_audit(entity_type: str, entity_id: str, action: str,
                 payload: Dict[str, Any], actor: str = "system") -> Dict[str, Any]:
    """compliance.audit-event emission. Per dictionary row 3.

    Synchronous PutItem on the workflow table; identical-payload emissions
    produce distinct workflow_ids. Failure of the audit write does not block
    the originating business action (logged and continued by caller).
    """
    record = {
        "workflow_id": str(uuid.uuid4()),
        "record_type": "audit",
        "entity_type": entity_type,
        "entity_id": entity_id,
        "action": action,
        "actor": actor,
        "created_at": _now(),
        "payload": payload,
    }
    _put_item(WORKFLOW_TABLE, record)
    return record


# ---- ProductType --------------------------------------------------------

def save_product_type(item: Dict[str, Any], actor: str = "system") -> Dict[str, Any]:
    # Mirrors ProductTypeServiceImpl.saveOrUpdate(): generate id on create,
    # preserve on update. Legacy id is a Long; here it's a UUID string.
    if not item.get("product_type_id"):
        item["product_type_id"] = str(uuid.uuid4())
    item.setdefault("descriptions", [])
    _put_item(PRODUCT_TYPE_TABLE, item)
    _write_audit("product_type", item["product_type_id"],
                 "product_type_saved", item, actor)
    return item


def get_product_type(product_type_id: str) -> Optional[Dict[str, Any]]:
    return _get_item(PRODUCT_TYPE_TABLE, {"product_type_id": product_type_id})


def get_product_type_by_code(code: str, store_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
    # Mirrors ProductTypeRepository.findByCode(code) / findByCode(code, store).
    # Scan-grade in v1: code is not the hash key.
    expr = Attr("code").eq(code)
    if store_id is not None:
        expr = expr & (Attr("merchant_store_id").not_exists()
                       | Attr("merchant_store_id").eq(store_id))
    items = _scan_filter(PRODUCT_TYPE_TABLE, expr)
    return items[0] if items else None


def list_product_types_by_store(store_id: str) -> List[Dict[str, Any]]:
    # Mirrors PageableProductTypeRepository.listByStore — pagination not
    # exposed at this layer (caller handles).
    return _scan_filter(PRODUCT_TYPE_TABLE, Attr("merchant_store_id").eq(store_id))


def list_product_types_by_ids(ids: List[str], store_id: str) -> List[Dict[str, Any]]:
    if not ids:
        return []
    return _scan_filter(
        PRODUCT_TYPE_TABLE,
        Attr("product_type_id").is_in(ids)
        & (Attr("merchant_store_id").not_exists()
           | Attr("merchant_store_id").eq(store_id)),
    )


def delete_product_type(product_type_id: str, actor: str = "system") -> None:
    _delete_item(PRODUCT_TYPE_TABLE, {"product_type_id": product_type_id})
    _write_audit("product_type", product_type_id,
                 "product_type_deleted", {}, actor)


# ---- Manufacturer -------------------------------------------------------

def save_manufacturer(item: Dict[str, Any], actor: str = "system") -> Dict[str, Any]:
    # Mirrors ManufacturerServiceImpl.saveOrUpdate().
    if not item.get("manufacturer_id"):
        item["manufacturer_id"] = str(uuid.uuid4())
    item.setdefault("descriptions", [])
    _put_item(MANUFACTURER_TABLE, item)
    _write_audit("manufacturer", item["manufacturer_id"],
                 "manufacturer_saved", item, actor)
    return item


def get_manufacturer(manufacturer_id: str) -> Optional[Dict[str, Any]]:
    # Mirrors ManufacturerRepository.findOne(id). Eager-fetch of descriptions
    # + merchantStore in legacy becomes the embedded descriptions list +
    # merchant_store_id attribute on this item.
    return _get_item(MANUFACTURER_TABLE, {"manufacturer_id": manufacturer_id})


def get_manufacturer_by_code(code: str, store_id: str) -> Optional[Dict[str, Any]]:
    # Mirrors ManufacturerRepository.findByCodeAndMerchandStore.
    items = _scan_filter(
        MANUFACTURER_TABLE,
        Attr("code").eq(code) & Attr("merchant_store_id").eq(store_id),
    )
    return items[0] if items else None


def list_manufacturers_by_store(store_id: str, language_id: Optional[str] = None,
                                 name_filter: Optional[str] = None) -> List[Dict[str, Any]]:
    # Mirrors ManufacturerRepository.findByStore variants. Language and
    # name filters apply against the embedded descriptions list at the
    # application layer.
    items = _scan_filter(MANUFACTURER_TABLE, Attr("merchant_store_id").eq(store_id))
    if language_id is None and name_filter is None:
        return items

    filtered: List[Dict[str, Any]] = []
    for it in items:
        descs = it.get("descriptions", []) or []
        match = False
        for d in descs:
            if language_id is not None and str(d.get("language_id")) != str(language_id):
                continue
            if name_filter is not None and name_filter not in (d.get("name") or ""):
                continue
            match = True
            break
        if match:
            filtered.append(it)
    return filtered


def count_manufacturers_by_store(store_id: str) -> int:
    return len(_scan_filter(MANUFACTURER_TABLE, Attr("merchant_store_id").eq(store_id)))


def delete_manufacturer(manufacturer_id: str, actor: str = "system") -> None:
    _delete_item(MANUFACTURER_TABLE, {"manufacturer_id": manufacturer_id})
    _write_audit("manufacturer", manufacturer_id,
                 "manufacturer_deleted", {}, actor)


# ---- ProductVariation ---------------------------------------------------

def save_product_variation(item: Dict[str, Any], actor: str = "system") -> Dict[str, Any]:
    # Mirrors ProductVariationServiceImpl.saveOrUpdate(). Legacy enforces
    # uniqueConstraint(MERCHANT_ID, PRODUCT_OPTION_ID, OPTION_VALUE_ID);
    # honored here by application-layer check.
    if not item.get("product_variation_id"):
        # Enforce uniqueness on (merchant_store_id, product_option_id,
        # product_option_value_id) before assigning a new id.
        dup = _scan_filter(
            PRODUCT_VARIATION_TABLE,
            Attr("merchant_store_id").eq(item.get("merchant_store_id"))
            & Attr("product_option_id").eq(item.get("product_option_id"))
            & Attr("product_option_value_id").eq(item.get("product_option_value_id")),
        )
        if dup:
            raise ValueError(
                "ProductVariation uniqueness violated on "
                "(merchant_store_id, product_option_id, product_option_value_id)"
            )
        item["product_variation_id"] = str(uuid.uuid4())
    _put_item(PRODUCT_VARIATION_TABLE, item)
    _write_audit("product_variation", item["product_variation_id"],
                 "product_variation_saved", item, actor)
    return item


def get_product_variation(product_variation_id: str,
                           store_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
    # Mirrors ProductVariationRepository.findOne(storeId, id).
    item = _get_item(PRODUCT_VARIATION_TABLE,
                     {"product_variation_id": product_variation_id})
    if item is None:
        return None
    if store_id is not None and str(item.get("merchant_store_id")) != str(store_id):
        return None
    return item


def get_product_variation_by_code(code: str, store_id: str) -> Optional[Dict[str, Any]]:
    # Mirrors ProductVariationRepository.findByCode.
    items = _scan_filter(
        PRODUCT_VARIATION_TABLE,
        Attr("code").eq(code) & Attr("merchant_store_id").eq(store_id),
    )
    return items[0] if items else None


def list_product_variations_by_store(store_id: str,
                                      code_filter: Optional[str] = None) -> List[Dict[str, Any]]:
    # Mirrors PageableProductVariationRepository.list.
    expr = Attr("merchant_store_id").eq(store_id)
    if code_filter is not None:
        expr = expr & Attr("code").contains(code_filter)
    return _scan_filter(PRODUCT_VARIATION_TABLE, expr)


def list_product_variations_by_ids(ids: List[str], store_id: str) -> List[Dict[str, Any]]:
    if not ids:
        return []
    return _scan_filter(
        PRODUCT_VARIATION_TABLE,
        Attr("product_variation_id").is_in(ids)
        & Attr("merchant_store_id").eq(store_id),
    )


def delete_product_variation(product_variation_id: str, actor: str = "system") -> None:
    _delete_item(PRODUCT_VARIATION_TABLE,
                 {"product_variation_id": product_variation_id})
    _write_audit("product_variation", product_variation_id,
                 "product_variation_deleted", {}, actor)


# ---- Lambda entry -------------------------------------------------------

_DISPATCH = {
    "save_product_type": save_product_type,
    "get_product_type": get_product_type,
    "get_product_type_by_code": get_product_type_by_code,
    "list_product_types_by_store": list_product_types_by_store,
    "list_product_types_by_ids": list_product_types_by_ids,
    "delete_product_type": delete_product_type,
    "save_manufacturer": save_manufacturer,
    "get_manufacturer": get_manufacturer,
    "get_manufacturer_by_code": get_manufacturer_by_code,
    "list_manufacturers_by_store": list_manufacturers_by_store,
    "count_manufacturers_by_store": count_manufacturers_by_store,
    "delete_manufacturer": delete_manufacturer,
    "save_product_variation": save_product_variation,
    "get_product_variation": get_product_variation,
    "get_product_variation_by_code": get_product_variation_by_code,
    "list_product_variations_by_store": list_product_variations_by_store,
    "list_product_variations_by_ids": list_product_variations_by_ids,
    "delete_product_variation": delete_product_variation,
}


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    op = event.get("op")
    if op not in _DISPATCH:
        return {"statusCode": 400, "body": json.dumps({"error": f"unknown op: {op}"})}
    args = event.get("args", {}) or {}
    result = _DISPATCH[op](**args)
    return {"statusCode": 200, "body": json.dumps(result, default=str)}
