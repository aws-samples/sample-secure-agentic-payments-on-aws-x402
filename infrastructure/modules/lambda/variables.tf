variable "environment" {
  description = "Environment name"
  type        = string
}

variable "project_name" {
  description = "Project name for resource naming"
  type        = string
}

variable "lambda_role_arn" {
  description = "ARN of the Lambda execution role"
  type        = string
}

variable "log_group_name" {
  description = "Name of the CloudWatch log group"
  type        = string
}

variable "allowlist_table_name" {
  description = "Name of the URL Allowlist table"
  type        = string
}

variable "budget_table_name" {
  description = "Name of the Budget Counter table"
  type        = string
}

variable "ledger_table_name" {
  description = "Name of the Spend Ledger table"
  type        = string
}

variable "wallet_secret_name" {
  description = "Name of the wallet secret"
  type        = string
}

variable "daily_budget_limit" {
  description = "Daily spending limit per agent"
  type        = number
}

variable "network_config" {
  description = "Network configuration"
  type        = any
}

variable "kms_key_arn" {
  description = "ARN of the KMS key for Lambda environment variable encryption"
  type        = string
}

variable "reserved_concurrency" {
  description = "Reserved concurrent executions for Lambda function"
  type        = number
  default     = 10
}
