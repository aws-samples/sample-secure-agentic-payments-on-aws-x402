# Lambda Function Module
# Requirements: 11.1, 11.2

# Get current AWS region
data "aws_region" "current" {}

# Lambda Function
resource "aws_lambda_function" "payment_governor" {
  function_name = "${var.project_name}-${var.environment}"
  description   = "Autonomous Payment Governor - Validates and executes blockchain payments for AI agents"

  # Deployment package
  filename         = "${path.module}/../../../lambda_deployment.zip"
  source_code_hash = fileexists("${path.module}/../../../lambda_deployment.zip") ? filebase64sha256("${path.module}/../../../lambda_deployment.zip") : null

  # Runtime configuration
  runtime = "python3.11"
  handler = "backend.lambda_handler.lambda_handler"
  timeout = 60

  # IAM role
  role = var.lambda_role_arn

  # Environment variables
  environment {
    variables = {
      # DynamoDB table names
      ALLOWLIST_TABLE_NAME = var.allowlist_table_name
      BUDGET_TABLE_NAME    = var.budget_table_name
      LEDGER_TABLE_NAME    = var.ledger_table_name

      # Secrets Manager
      WALLET_SECRET_NAME = var.wallet_secret_name

      # Budget configuration
      DAILY_BUDGET_LIMIT = tostring(var.daily_budget_limit)

      # Network configuration - Base
      BASE_RPC_ENDPOINT = var.network_config.base.rpc_endpoint
      BASE_CHAIN_ID     = tostring(var.network_config.base.chain_id)
      BASE_USDC_ADDRESS = var.network_config.base.usdc_address

      # Network configuration - Polygon
      POLYGON_RPC_ENDPOINT = var.network_config.polygon.rpc_endpoint
      POLYGON_CHAIN_ID     = tostring(var.network_config.polygon.chain_id)
      POLYGON_USDC_ADDRESS = var.network_config.polygon.usdc_address

      # Network configuration - Ethereum
      ETHEREUM_RPC_ENDPOINT = var.network_config.ethereum.rpc_endpoint
      ETHEREUM_CHAIN_ID     = tostring(var.network_config.ethereum.chain_id)
      ETHEREUM_USDC_ADDRESS = var.network_config.ethereum.usdc_address

      # CloudWatch configuration
      LOG_GROUP_NAME = var.log_group_name
      PROJECT_NAME   = var.project_name
      ENVIRONMENT    = var.environment
    }
  }

  # CloudWatch Logs configuration
  logging_config {
    log_format = "JSON"
    log_group  = var.log_group_name
  }

  # KMS encryption for environment variables
  kms_key_arn = var.kms_key_arn

  # Reserved concurrent executions to prevent runaway invocations
  reserved_concurrent_executions = var.reserved_concurrency

  tags = {
    Name        = "${var.project_name}-${var.environment}"
    Component   = "lambda"
    Description = "Payment Governor Lambda Function"
  }

  depends_on = [
    var.log_group_name
  ]
}

# Lambda Function URL (optional - for direct invocation)
# Uncomment if you want to enable function URL
# resource "aws_lambda_function_url" "payment_governor" {
#   function_name      = aws_lambda_function.payment_governor.function_name
#   authorization_type = "AWS_IAM"
#   
#   cors {
#     allow_origins = ["*"]
#     allow_methods = ["POST"]
#     max_age       = 86400
#   }
# }

# CloudWatch Log Subscription (optional - for log streaming)
# resource "aws_cloudwatch_log_subscription_filter" "lambda_logs" {
#   name            = "${var.project_name}-lambda-logs-${var.environment}"
#   log_group_name  = var.log_group_name
#   filter_pattern  = ""
#   destination_arn = var.log_destination_arn
# }
