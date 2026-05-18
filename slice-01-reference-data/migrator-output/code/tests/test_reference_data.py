"""Parity tests for slice-01-reference-data.

Test-first authoring per Migrator rule 3. Tests run against the handler
module with mocked DynamoDB via moto. Coverage targets:

- ProductType save/get/getByCode/listByStore/delete
- Manufacturer save/get/getByCode/listByStore/count/delete
- ProductVariation save/get/getByCode/listByStore/delete + uniqueness
- compliance.audit-event emission on every state-changing operation

Legacy reference (sm-core/src/test/java/com/salesmanager/test/catalog) had
dedicated coverage for Manufacturer and ProductType. ProductVariation had
no dedicated repository test in legacy — see discovered_delta dd-001.
"""

import os
import pytest

os.environ.setdefault("AWS_DEFAULT_REGION", "us-east-1")
os.environ.setdefault("AWS_ACCESS_KEY_ID", "testing")
os.environ.setdefault("AWS_SECRET_ACCESS_KEY", "testing")
os.environ.setdefault("PRODUCT_TYPE_TABLE", "test-product-type")
os.environ.setdefault("MANUFACTURER_TABLE", "test-manufacturer")
os.environ.setdefault("PRODUCT_VARIATION_TABLE", "test-product-variation")
os.environ.setdefault("WORKFLOW_TABLE", "test-workflow")

import boto3
from moto import mock_aws


@pytest.fixture
def ddb_tables():
    with mock_aws():
        ddb = boto3.resource("dynamodb", region_name="us-east-1")
        for name, key in [
            ("test-product-type", "product_type_id"),
            ("test-manufacturer", "manufacturer_id"),
            ("test-product-variation", "product_variation_id"),
            ("test-workflow", "workflow_id"),
        ]:
            ddb.create_table(
                TableName=name,
                KeySchema=[{"AttributeName": key, "KeyType": "HASH"}],
                AttributeDefinitions=[{"AttributeName": key, "AttributeType": "S"}],
                BillingMode="PAY_PER_REQUEST",
            )
        # Reload module so its boto3 resource binds to the mock.
        import importlib
        import infra.lintel.reference_data.lambda_function as m
        importlib.reload(m)
        yield m


def _audit_records(handler):
    return list(handler._table("test-workflow").scan().get("Items", []))


# ---- ProductType --------------------------------------------------------

def test_save_product_type_assigns_id_and_audits(ddb_tables):
    h = ddb_tables
    saved = h.save_product_type({"code": "GENERAL", "merchant_store_id": "1"},
                                 actor="admin@example.com")
    assert saved["product_type_id"]
    assert h.get_product_type(saved["product_type_id"])["code"] == "GENERAL"
    audits = _audit_records(h)
    assert any(a["action"] == "product_type_saved" for a in audits)
    assert all(a["record_type"] == "audit" for a in audits)


def test_get_product_type_by_code(ddb_tables):
    h = ddb_tables
    h.save_product_type({"code": "DIGITAL", "merchant_store_id": "1"})
    found = h.get_product_type_by_code("DIGITAL", store_id="1")
    assert found is not None and found["code"] == "DIGITAL"


def test_list_product_types_by_store(ddb_tables):
    h = ddb_tables
    h.save_product_type({"code": "A", "merchant_store_id": "1"})
    h.save_product_type({"code": "B", "merchant_store_id": "1"})
    h.save_product_type({"code": "C", "merchant_store_id": "2"})
    items = h.list_product_types_by_store("1")
    assert len(items) == 2


def test_delete_product_type_audits(ddb_tables):
    h = ddb_tables
    saved = h.save_product_type({"code": "X", "merchant_store_id": "1"})
    h.delete_product_type(saved["product_type_id"], actor="admin")
    assert h.get_product_type(saved["product_type_id"]) is None
    actions = [a["action"] for a in _audit_records(h)]
    assert "product_type_deleted" in actions


# ---- Manufacturer -------------------------------------------------------

def test_save_manufacturer_assigns_id_and_audits(ddb_tables):
    h = ddb_tables
    saved = h.save_manufacturer({
        "code": "ACME",
        "merchant_store_id": "1",
        "descriptions": [{"language_id": "1", "name": "Acme Corp"}],
    }, actor="admin@example.com")
    assert saved["manufacturer_id"]
    audits = _audit_records(h)
    assert any(a["action"] == "manufacturer_saved" for a in audits)


def test_get_manufacturer_by_code(ddb_tables):
    h = ddb_tables
    h.save_manufacturer({"code": "ACME", "merchant_store_id": "1"})
    found = h.get_manufacturer_by_code("ACME", "1")
    assert found is not None and found["code"] == "ACME"
    assert h.get_manufacturer_by_code("ACME", "2") is None


def test_list_manufacturers_by_store_with_language_and_name(ddb_tables):
    h = ddb_tables
    h.save_manufacturer({
        "code": "ACME",
        "merchant_store_id": "1",
        "descriptions": [
            {"language_id": "1", "name": "Acme Corp"},
            {"language_id": "2", "name": "Acme Société"},
        ],
    })
    h.save_manufacturer({
        "code": "BETA",
        "merchant_store_id": "1",
        "descriptions": [{"language_id": "1", "name": "Beta Inc"}],
    })
    all_in_store = h.list_manufacturers_by_store("1")
    assert len(all_in_store) == 2
    en_only = h.list_manufacturers_by_store("1", language_id="1")
    assert len(en_only) == 2
    acme_only = h.list_manufacturers_by_store("1", language_id="1", name_filter="Acme")
    assert len(acme_only) == 1 and acme_only[0]["code"] == "ACME"


def test_count_manufacturers_by_store(ddb_tables):
    h = ddb_tables
    h.save_manufacturer({"code": "A", "merchant_store_id": "1"})
    h.save_manufacturer({"code": "B", "merchant_store_id": "1"})
    h.save_manufacturer({"code": "C", "merchant_store_id": "2"})
    assert h.count_manufacturers_by_store("1") == 2


def test_delete_manufacturer_audits(ddb_tables):
    h = ddb_tables
    saved = h.save_manufacturer({"code": "X", "merchant_store_id": "1"})
    h.delete_manufacturer(saved["manufacturer_id"], actor="admin")
    assert h.get_manufacturer(saved["manufacturer_id"]) is None
    actions = [a["action"] for a in _audit_records(h)]
    assert "manufacturer_deleted" in actions


# ---- ProductVariation ---------------------------------------------------

def test_save_product_variation_assigns_id_and_audits(ddb_tables):
    h = ddb_tables
    saved = h.save_product_variation({
        "code": "COLOR-RED",
        "merchant_store_id": "1",
        "product_option_id": "opt-color",
        "product_option_value_id": "val-red",
    })
    assert saved["product_variation_id"]
    audits = _audit_records(h)
    assert any(a["action"] == "product_variation_saved" for a in audits)


def test_product_variation_uniqueness_enforced(ddb_tables):
    h = ddb_tables
    h.save_product_variation({
        "code": "COLOR-RED",
        "merchant_store_id": "1",
        "product_option_id": "opt-color",
        "product_option_value_id": "val-red",
    })
    with pytest.raises(ValueError):
        h.save_product_variation({
            "code": "COLOR-RED-DUP",
            "merchant_store_id": "1",
            "product_option_id": "opt-color",
            "product_option_value_id": "val-red",
        })


def test_get_product_variation_by_code(ddb_tables):
    h = ddb_tables
    h.save_product_variation({
        "code": "SIZE-S",
        "merchant_store_id": "1",
        "product_option_id": "opt-size",
        "product_option_value_id": "val-s",
    })
    found = h.get_product_variation_by_code("SIZE-S", "1")
    assert found is not None
    assert h.get_product_variation_by_code("SIZE-S", "2") is None


def test_list_product_variations_by_store(ddb_tables):
    h = ddb_tables
    h.save_product_variation({
        "code": "SIZE-S",
        "merchant_store_id": "1",
        "product_option_id": "opt-size",
        "product_option_value_id": "val-s",
    })
    h.save_product_variation({
        "code": "SIZE-M",
        "merchant_store_id": "1",
        "product_option_id": "opt-size",
        "product_option_value_id": "val-m",
    })
    assert len(h.list_product_variations_by_store("1")) == 2
    assert len(h.list_product_variations_by_store("1", code_filter="SIZE-S")) == 1


def test_delete_product_variation_audits(ddb_tables):
    h = ddb_tables
    saved = h.save_product_variation({
        "code": "X",
        "merchant_store_id": "1",
        "product_option_id": "opt-x",
        "product_option_value_id": "val-x",
    })
    h.delete_product_variation(saved["product_variation_id"], actor="admin")
    assert h.get_product_variation(saved["product_variation_id"]) is None
    actions = [a["action"] for a in _audit_records(h)]
    assert "product_variation_deleted" in actions
