# Secrets Manager module for wallet key storage
# Implements secure storage with automatic rotation and recovery window

resource "aws_secretsmanager_secret" "wallet_key" {
  name        = "${var.project_name}-${var.environment}-wallet-key"
  description = "EVM wallet private key and configuration for autonomous payment governor"

  recovery_window_in_days = var.recovery_window_days
  kms_key_id              = var.kms_key_arn

  tags = {
    Name        = "${var.project_name}-${var.environment}-wallet-key"
    Environment = var.environment
    Project     = var.project_name
    ManagedBy   = "terraform"
    Purpose     = "wallet-key-storage"
  }
}

# Secret version with placeholder structure
# Actual values should be set manually after deployment
resource "aws_secretsmanager_secret_version" "wallet_key" {
  secret_id     = aws_secretsmanager_secret.wallet_key.id
  secret_string = jsonencode(var.wallet_secret_structure)

  lifecycle {
    ignore_changes = [secret_string]
  }
}

# Rotation configuration
resource "aws_secretsmanager_secret_rotation" "wallet_key" {
  count = var.enable_rotation ? 1 : 0

  secret_id           = aws_secretsmanager_secret.wallet_key.id
  rotation_lambda_arn = aws_lambda_function.rotation[0].arn

  rotation_rules {
    automatically_after_days = var.rotation_days
  }

  depends_on = [aws_lambda_permission.allow_secrets_manager]
}

# Lambda function for secret rotation
resource "aws_lambda_function" "rotation" {
  count = var.enable_rotation ? 1 : 0

  filename      = "${path.module}/rotation_lambda.zip"
  function_name = "${var.project_name}-${var.environment}-wallet-rotation"
  role          = aws_iam_role.rotation_lambda[0].arn
  handler       = "rotation.lambda_handler"
  runtime       = "python3.11"
  timeout       = 30

  environment {
    variables = {
      SECRET_ARN = aws_secretsmanager_secret.wallet_key.arn
    }
  }

  tags = {
    Name        = "${var.project_name}-${var.environment}-wallet-rotation"
    Environment = var.environment
    Project     = var.project_name
    ManagedBy   = "terraform"
  }
}

# IAM role for rotation Lambda
resource "aws_iam_role" "rotation_lambda" {
  count = var.enable_rotation ? 1 : 0

  name = "${var.project_name}-${var.environment}-wallet-rotation-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "lambda.amazonaws.com"
        }
      }
    ]
  })

  tags = {
    Name        = "${var.project_name}-${var.environment}-wallet-rotation-role"
    Environment = var.environment
    Project     = var.project_name
    ManagedBy   = "terraform"
  }
}

# IAM policy for rotation Lambda
resource "aws_iam_role_policy" "rotation_lambda" {
  count = var.enable_rotation ? 1 : 0

  name = "${var.project_name}-${var.environment}-wallet-rotation-policy"
  role = aws_iam_role.rotation_lambda[0].id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "secretsmanager:DescribeSecret",
          "secretsmanager:GetSecretValue",
          "secretsmanager:PutSecretValue",
          "secretsmanager:UpdateSecretVersionStage"
        ]
        Resource = aws_secretsmanager_secret.wallet_key.arn
      },
      {
        Effect = "Allow"
        Action = [
          "logs:CreateLogGroup",
          "logs:CreateLogStream",
          "logs:PutLogEvents"
        ]
        Resource = "arn:aws:logs:*:*:*"
      }
    ]
  })
}

# Permission for Secrets Manager to invoke rotation Lambda
resource "aws_lambda_permission" "allow_secrets_manager" {
  count = var.enable_rotation ? 1 : 0

  statement_id  = "AllowExecutionFromSecretsManager"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.rotation[0].function_name
  principal     = "secretsmanager.amazonaws.com"
  source_arn    = aws_secretsmanager_secret.wallet_key.arn
}
