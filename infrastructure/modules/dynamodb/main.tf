# DynamoDB tables module

# URL Allowlist Table
# Stores approved payment destination URLs with wildcard pattern support
resource "aws_dynamodb_table" "allowlist" {
  name         = "${var.project_name}-allowlist-${var.environment}"
  billing_mode = "PAY_PER_REQUEST" # On-demand billing for cost efficiency
  hash_key     = "url_pattern"

  attribute {
    name = "url_pattern"
    type = "S"
  }

  # KMS encryption with customer-managed key
  server_side_encryption {
    enabled     = true
    kms_key_arn = var.kms_key_arn
  }

  # Enable point-in-time recovery for data protection
  point_in_time_recovery {
    enabled = true
  }

  # Enable DynamoDB Streams for change auditing (read-only table)
  stream_enabled   = true
  stream_view_type = "NEW_AND_OLD_IMAGES"

  tags = {
    Name        = "${var.project_name}-allowlist-${var.environment}"
    Environment = var.environment
    Purpose     = "URL allowlist for payment destination validation"
    ManagedBy   = "terraform"
  }
}

# Budget Counter Table
# Tracks daily spending per agent with atomic counter operations
resource "aws_dynamodb_table" "budget_counter" {
  name         = "${var.project_name}-budgets-${var.environment}"
  billing_mode = "PAY_PER_REQUEST" # On-demand billing for cost efficiency
  hash_key     = "agent_id"
  range_key    = "date"

  attribute {
    name = "agent_id"
    type = "S"
  }

  attribute {
    name = "date"
    type = "S"
  }

  # KMS encryption with customer-managed key
  server_side_encryption {
    enabled     = true
    kms_key_arn = var.kms_key_arn
  }

  # Enable point-in-time recovery for data protection
  point_in_time_recovery {
    enabled = true
  }

  tags = {
    Name        = "${var.project_name}-budgets-${var.environment}"
    Environment = var.environment
    Purpose     = "Daily budget tracking and enforcement per agent"
    ManagedBy   = "terraform"
  }
}

# Spend Ledger Table
# Stores complete audit trail of all payment transactions
resource "aws_dynamodb_table" "spend_ledger" {
  name         = "${var.project_name}-ledger-${var.environment}"
  billing_mode = "PAY_PER_REQUEST" # On-demand billing for cost efficiency
  hash_key     = "transaction_id"
  range_key    = "timestamp"

  attribute {
    name = "transaction_id"
    type = "S"
  }

  attribute {
    name = "timestamp"
    type = "N"
  }

  attribute {
    name = "agent_id"
    type = "S"
  }

  # KMS encryption with customer-managed key
  server_side_encryption {
    enabled     = true
    kms_key_arn = var.kms_key_arn
  }

  # Global Secondary Index for querying transactions by agent
  global_secondary_index {
    name            = "agent_id-timestamp-index"
    hash_key        = "agent_id"
    range_key       = "timestamp"
    projection_type = "ALL"
  }

  # Enable TTL for automatic deletion after 90 days
  ttl {
    attribute_name = "ttl"
    enabled        = true
  }

  # Enable point-in-time recovery for data protection
  point_in_time_recovery {
    enabled = true
  }

  tags = {
    Name        = "${var.project_name}-ledger-${var.environment}"
    Environment = var.environment
    Purpose     = "Audit trail for all payment transactions"
    ManagedBy   = "terraform"
  }
}
