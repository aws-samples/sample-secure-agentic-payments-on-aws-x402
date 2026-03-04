# IAM Role for Payment Governor Lambda Function
# Requirements: 4.3, 11.3

# Lambda Execution Role
resource "aws_iam_role" "lambda_execution" {
  name        = "${var.project_name}-lambda-role-${var.environment}"
  description = "IAM role for Payment Governor Lambda function with least-privilege permissions"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Principal = {
          Service = "lambda.amazonaws.com"
        }
        Action = "sts:AssumeRole"
      }
    ]
  })

  tags = {
    Name = "${var.project_name}-lambda-role-${var.environment}"
  }
}

# DynamoDB Read-Only Policy (Allowlist table — no writes needed at runtime)
resource "aws_iam_policy" "dynamodb_readonly" {
  name        = "${var.project_name}-dynamodb-readonly-policy-${var.environment}"
  description = "Read-only DynamoDB permissions for Allowlist table"

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "dynamodb:Query",
          "dynamodb:Scan",
          "dynamodb:GetItem"
        ]
        Resource = [
          var.allowlist_table_arn
        ]
      }
    ]
  })

  tags = {
    Name = "${var.project_name}-dynamodb-readonly-policy-${var.environment}"
  }
}

# DynamoDB Read-Write Policy (Budget and Ledger tables — need writes)
resource "aws_iam_policy" "dynamodb_readwrite" {
  name        = "${var.project_name}-dynamodb-readwrite-policy-${var.environment}"
  description = "Read-write DynamoDB permissions for Budget and Ledger tables"

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "dynamodb:Query",
          "dynamodb:Scan",
          "dynamodb:GetItem",
          "dynamodb:PutItem",
          "dynamodb:UpdateItem"
        ]
        Resource = [
          var.budget_table_arn,
          var.ledger_table_arn,
          "${var.ledger_table_arn}/index/*"
        ]
      }
    ]
  })

  tags = {
    Name = "${var.project_name}-dynamodb-readwrite-policy-${var.environment}"
  }
}

# Secrets Manager Access Policy
resource "aws_iam_policy" "secrets_access" {
  name        = "${var.project_name}-secrets-policy-${var.environment}"
  description = "Secrets Manager read permissions scoped to wallet secret"

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "secretsmanager:GetSecretValue"
        ]
        Resource = var.wallet_secret_arn
      }
    ]
  })

  tags = {
    Name = "${var.project_name}-secrets-policy-${var.environment}"
  }
}

# CloudWatch Logs Policy
resource "aws_iam_policy" "cloudwatch_logs" {
  name        = "${var.project_name}-logs-policy-${var.environment}"
  description = "CloudWatch Logs permissions for Lambda function"

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "logs:CreateLogStream",
          "logs:PutLogEvents"
        ]
        Resource = "arn:aws:logs:*:*:log-group:/aws/lambda/${var.project_name}-*:*"
      }
    ]
  })

  tags = {
    Name = "${var.project_name}-logs-policy-${var.environment}"
  }
}

# CloudWatch Metrics Policy
resource "aws_iam_policy" "cloudwatch_metrics" {
  name        = "${var.project_name}-metrics-policy-${var.environment}"
  description = "CloudWatch Metrics permissions for Lambda function"

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "cloudwatch:PutMetricData"
        ]
        Resource = "*"
        Condition = {
          StringEquals = {
            "cloudwatch:namespace" = var.project_name
          }
        }
      }
    ]
  })

  tags = {
    Name = "${var.project_name}-metrics-policy-${var.environment}"
  }
}

# KMS Decrypt Policy (for encrypted DynamoDB, Secrets Manager, CloudWatch)
resource "aws_iam_policy" "kms_access" {
  name        = "${var.project_name}-kms-policy-${var.environment}"
  description = "KMS decrypt permissions for Lambda function"

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "kms:Decrypt",
          "kms:GenerateDataKey",
          "kms:DescribeKey"
        ]
        Resource = var.kms_key_arn
      }
    ]
  })

  tags = {
    Name = "${var.project_name}-kms-policy-${var.environment}"
  }
}

# Attach Policies to Role
resource "aws_iam_role_policy_attachment" "dynamodb_readonly" {
  role       = aws_iam_role.lambda_execution.name
  policy_arn = aws_iam_policy.dynamodb_readonly.arn
}

resource "aws_iam_role_policy_attachment" "dynamodb_readwrite" {
  role       = aws_iam_role.lambda_execution.name
  policy_arn = aws_iam_policy.dynamodb_readwrite.arn
}

resource "aws_iam_role_policy_attachment" "secrets_access" {
  role       = aws_iam_role.lambda_execution.name
  policy_arn = aws_iam_policy.secrets_access.arn
}

resource "aws_iam_role_policy_attachment" "cloudwatch_logs" {
  role       = aws_iam_role.lambda_execution.name
  policy_arn = aws_iam_policy.cloudwatch_logs.arn
}

resource "aws_iam_role_policy_attachment" "cloudwatch_metrics" {
  role       = aws_iam_role.lambda_execution.name
  policy_arn = aws_iam_policy.cloudwatch_metrics.arn
}

resource "aws_iam_role_policy_attachment" "kms_access" {
  role       = aws_iam_role.lambda_execution.name
  policy_arn = aws_iam_policy.kms_access.arn
}
