output "function_arn" {
  description = "ARN of the Lambda function"
  value       = aws_lambda_function.payment_governor.arn
}

output "function_name" {
  description = "Name of the Lambda function"
  value       = aws_lambda_function.payment_governor.function_name
}

output "function_invoke_arn" {
  description = "Invoke ARN of the Lambda function (for API Gateway integration)"
  value       = aws_lambda_function.payment_governor.invoke_arn
}

output "function_qualified_arn" {
  description = "Qualified ARN of the Lambda function (includes version)"
  value       = aws_lambda_function.payment_governor.qualified_arn
}

output "bedrock_agent_action_schema_path" {
  description = "Path to the Bedrock Agent action schema JSON file"
  value       = "${path.module}/../../../infrastructure/bedrock_agent_action_schema.json"
}
