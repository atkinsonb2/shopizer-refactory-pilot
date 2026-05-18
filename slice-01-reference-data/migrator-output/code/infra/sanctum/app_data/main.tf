# Sanctum app_data — data.table instances for slice-01-reference-data.
# Primitive: data.table (keystone-l44-v1 / phase-1-three-rows-2026-05-12)
# Three reference-data tables: product_type, manufacturer, product_variation.
#
# Per dictionary row 2:
# - PAY_PER_REQUEST billing
# - KMS encryption at rest under app KMS key
# - PITR enabled (35-day continuous-restore window)
# - hash-key only; no sort key in v1
# - schemaless beyond the hash key

resource "aws_kms_key" "app" {
  description             = "Sanctum app KMS key for slice-01 reference-data tables"
  enable_key_rotation     = true
  deletion_window_in_days = 30
}

locals {
  tables = {
    product_type      = "product_type_id"
    manufacturer      = "manufacturer_id"
    product_variation = "product_variation_id"
  }
}

resource "aws_dynamodb_table" "tables" {
  for_each     = local.tables
  name         = "${var.project_name}-${var.environment}-${each.key}"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = each.value

  attribute {
    name = each.value
    type = "S"
  }

  server_side_encryption {
    enabled     = true
    kms_key_arn = aws_kms_key.app.arn
  }

  point_in_time_recovery {
    enabled = true
  }
}

# Workflow table — carries compliance.audit-event records (record_type="audit")
# per dictionary row 3. Hash-keyed on workflow_id; record_type is a payload
# attribute, not a key.
resource "aws_dynamodb_table" "workflow" {
  name         = "${var.project_name}-${var.environment}-workflow"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "workflow_id"

  attribute {
    name = "workflow_id"
    type = "S"
  }

  server_side_encryption {
    enabled     = true
    kms_key_arn = aws_kms_key.app.arn
  }

  point_in_time_recovery {
    enabled = true
  }
}
