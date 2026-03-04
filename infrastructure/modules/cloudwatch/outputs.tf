output "log_group_name" {
  description = "Name of the CloudWatch log group"
  value       = aws_cloudwatch_log_group.payment_governor.name
}

output "log_group_arn" {
  description = "ARN of the CloudWatch log group"
  value       = aws_cloudwatch_log_group.payment_governor.arn
}

output "alarm_topic_arn" {
  description = "ARN of the SNS topic for alarms"
  value       = aws_sns_topic.alarms.arn
}

output "budget_exhausted_alarm_arn" {
  description = "ARN of the budget exhausted alarm"
  value       = aws_cloudwatch_metric_alarm.budget_exhausted.arn
}

output "secrets_manager_errors_alarm_arn" {
  description = "ARN of the Secrets Manager errors alarm"
  value       = aws_cloudwatch_metric_alarm.secrets_manager_errors.arn
}

output "dynamodb_errors_alarm_arn" {
  description = "ARN of the DynamoDB errors alarm"
  value       = aws_cloudwatch_metric_alarm.dynamodb_errors.arn
}

output "payment_failure_rate_alarm_arn" {
  description = "ARN of the payment failure rate alarm"
  value       = aws_cloudwatch_metric_alarm.payment_failure_rate.arn
}
