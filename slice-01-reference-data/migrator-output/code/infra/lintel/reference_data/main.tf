# Lintel — reference-data Lambda handler for slice-01.
# Worker-Lambda over the three data.table primitives plus audit emission
# to the workflow table.

resource "aws_iam_role" "reference_data_role" {
  name = "${var.project_name}-${var.environment}-reference-data-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Service = "lambda.amazonaws.com" }
      Action    = "sts:AssumeRole"
    }]
  })
}

resource "aws_iam_role_policy" "reference_data_policy" {
  name = "${var.project_name}-${var.environment}-reference-data-policy"
  role = aws_iam_role.reference_data_role.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "dynamodb:GetItem",
          "dynamodb:PutItem",
          "dynamodb:UpdateItem",
          "dynamodb:DeleteItem",
          "dynamodb:Query",
          "dynamodb:Scan",
          "dynamodb:BatchGetItem",
        ]
        Resource = [
          var.product_type_table_arn,
          var.manufacturer_table_arn,
          var.product_variation_table_arn,
          var.workflow_table_arn,
        ]
      },
      {
        Effect = "Allow"
        Action = ["kms:Decrypt", "kms:Encrypt", "kms:GenerateDataKey"]
        Resource = [var.kms_key_arn]
      },
      {
        Effect = "Allow"
        Action = [
          "logs:CreateLogGroup",
          "logs:CreateLogStream",
          "logs:PutLogEvents",
        ]
        Resource = "*"
      },
    ]
  })
}

resource "aws_lambda_function" "reference_data" {
  function_name = "${var.project_name}-${var.environment}-reference-data"
  role          = aws_iam_role.reference_data_role.arn
  runtime       = "python3.11"
  handler       = "lambda_function.lambda_handler"
  filename      = var.deployment_package_path
  timeout       = 30
  memory_size   = 256

  environment {
    variables = {
      PRODUCT_TYPE_TABLE      = split("/", var.product_type_table_arn)[1]
      MANUFACTURER_TABLE      = split("/", var.manufacturer_table_arn)[1]
      PRODUCT_VARIATION_TABLE = split("/", var.product_variation_table_arn)[1]
      WORKFLOW_TABLE          = split("/", var.workflow_table_arn)[1]
    }
  }
}
