output "product_type_table_arn" {
  value = aws_dynamodb_table.tables["product_type"].arn
}

output "product_type_table_name" {
  value = aws_dynamodb_table.tables["product_type"].name
}

output "manufacturer_table_arn" {
  value = aws_dynamodb_table.tables["manufacturer"].arn
}

output "manufacturer_table_name" {
  value = aws_dynamodb_table.tables["manufacturer"].name
}

output "product_variation_table_arn" {
  value = aws_dynamodb_table.tables["product_variation"].arn
}

output "product_variation_table_name" {
  value = aws_dynamodb_table.tables["product_variation"].name
}

output "workflow_table_arn" {
  value = aws_dynamodb_table.workflow.arn
}

output "workflow_table_name" {
  value = aws_dynamodb_table.workflow.name
}

output "kms_key_arn" {
  value = aws_kms_key.app.arn
}
