output "allowlist_table_name" {
  description = "Name of the URL Allowlist table"
  value       = aws_dynamodb_table.allowlist.name
}

output "allowlist_table_arn" {
  description = "ARN of the URL Allowlist table"
  value       = aws_dynamodb_table.allowlist.arn
}

output "budget_table_name" {
  description = "Name of the Budget Counter table"
  value       = aws_dynamodb_table.budget_counter.name
}

output "budget_table_arn" {
  description = "ARN of the Budget Counter table"
  value       = aws_dynamodb_table.budget_counter.arn
}

output "ledger_table_name" {
  description = "Name of the Spend Ledger table"
  value       = aws_dynamodb_table.spend_ledger.name
}

output "ledger_table_arn" {
  description = "ARN of the Spend Ledger table"
  value       = aws_dynamodb_table.spend_ledger.arn
}

output "allowlist_stream_arn" {
  description = "ARN of the Allowlist table DynamoDB Stream"
  value       = aws_dynamodb_table.allowlist.stream_arn
}
