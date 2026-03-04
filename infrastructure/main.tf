terraform {
  required_version = ">= 1.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = var.aws_region

  default_tags {
    tags = {
      Project     = "autonomous-payment-governor"
      ManagedBy   = "terraform"
      Environment = var.environment
    }
  }
}

# KMS Key for encryption
module "kms" {
  source = "./modules/kms"

  environment  = var.environment
  project_name = var.project_name
}

# DynamoDB Tables
module "dynamodb_tables" {
  source = "./modules/dynamodb"

  environment  = var.environment
  project_name = var.project_name
  kms_key_arn  = module.kms.kms_key_arn
}

# Secrets Manager
module "secrets" {
  source = "./modules/secrets"

  environment  = var.environment
  project_name = var.project_name
  kms_key_arn  = module.kms.kms_key_arn
}

# IAM Roles
module "iam" {
  source = "./modules/iam"

  environment  = var.environment
  project_name = var.project_name

  allowlist_table_arn = module.dynamodb_tables.allowlist_table_arn
  budget_table_arn    = module.dynamodb_tables.budget_table_arn
  ledger_table_arn    = module.dynamodb_tables.ledger_table_arn
  wallet_secret_arn   = module.secrets.wallet_secret_arn
  kms_key_arn         = module.kms.kms_key_arn
}

# CloudWatch
module "cloudwatch" {
  source = "./modules/cloudwatch"

  environment  = var.environment
  project_name = var.project_name

  alarm_email = var.alarm_email
  kms_key_arn = module.kms.kms_key_arn
}

# Lambda Function
module "lambda" {
  source = "./modules/lambda"

  environment  = var.environment
  project_name = var.project_name

  lambda_role_arn = module.iam.lambda_role_arn
  log_group_name  = module.cloudwatch.log_group_name

  allowlist_table_name = module.dynamodb_tables.allowlist_table_name
  budget_table_name    = module.dynamodb_tables.budget_table_name
  ledger_table_name    = module.dynamodb_tables.ledger_table_name
  wallet_secret_name   = module.secrets.wallet_secret_name

  daily_budget_limit = var.daily_budget_limit
  network_config     = var.network_config
  kms_key_arn        = module.kms.kms_key_arn
}
