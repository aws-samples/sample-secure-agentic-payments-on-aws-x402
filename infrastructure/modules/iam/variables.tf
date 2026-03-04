variable "environment" {
  description = "Environment name"
  type        = string
}

variable "project_name" {
  description = "Project name for resource naming"
  type        = string
}

variable "allowlist_table_arn" {
  description = "ARN of the URL Allowlist table"
  type        = string
}

variable "budget_table_arn" {
  description = "ARN of the Budget Counter table"
  type        = string
}

variable "ledger_table_arn" {
  description = "ARN of the Spend Ledger table"
  type        = string
}

variable "wallet_secret_arn" {
  description = "ARN of the wallet secret"
  type        = string
}

variable "kms_key_arn" {
  description = "ARN of the KMS key for encryption"
  type        = string
}
