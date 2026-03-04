output "lambda_role_arn" {
  description = "ARN of the Lambda execution role"
  value       = aws_iam_role.lambda_execution.arn
}

output "lambda_role_name" {
  description = "Name of the Lambda execution role"
  value       = aws_iam_role.lambda_execution.name
}

output "dynamodb_readonly_policy_arn" {
  description = "ARN of the DynamoDB read-only access policy"
  value       = aws_iam_policy.dynamodb_readonly.arn
}

output "dynamodb_readwrite_policy_arn" {
  description = "ARN of the DynamoDB read-write access policy"
  value       = aws_iam_policy.dynamodb_readwrite.arn
}

output "secrets_policy_arn" {
  description = "ARN of the Secrets Manager access policy"
  value       = aws_iam_policy.secrets_access.arn
}

output "cloudwatch_logs_policy_arn" {
  description = "ARN of the CloudWatch Logs policy"
  value       = aws_iam_policy.cloudwatch_logs.arn
}

output "cloudwatch_metrics_policy_arn" {
  description = "ARN of the CloudWatch Metrics policy"
  value       = aws_iam_policy.cloudwatch_metrics.arn
}

output "kms_policy_arn" {
  description = "ARN of the KMS access policy"
  value       = aws_iam_policy.kms_access.arn
}
