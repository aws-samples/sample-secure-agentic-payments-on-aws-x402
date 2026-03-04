output "lambda_function_arn" {
  description = "ARN of the Payment Governor Lambda function"
  value       = module.lambda.function_arn
}

output "lambda_function_name" {
  description = "Name of the Payment Governor Lambda function"
  value       = module.lambda.function_name
}

output "allowlist_table_name" {
  description = "Name of the URL Allowlist DynamoDB table"
  value       = module.dynamodb_tables.allowlist_table_name
}

output "budget_table_name" {
  description = "Name of the Budget Counter DynamoDB table"
  value       = module.dynamodb_tables.budget_table_name
}

output "ledger_table_name" {
  description = "Name of the Spend Ledger DynamoDB table"
  value       = module.dynamodb_tables.ledger_table_name
}

output "wallet_secret_name" {
  description = "Name of the wallet secret in Secrets Manager"
  value       = module.secrets.wallet_secret_name
}

output "log_group_name" {
  description = "Name of the CloudWatch log group"
  value       = module.cloudwatch.log_group_name
}

output "alarm_topic_arn" {
  description = "ARN of the SNS topic for alarms"
  value       = module.cloudwatch.alarm_topic_arn
}

output "bedrock_agent_action_schema_path" {
  description = "Path to the Bedrock Agent action schema JSON file for tool integration"
  value       = "${path.root}/bedrock_agent_action_schema.json"
}

# Weather API Outputs
output "weather_api_url" {
  description = "Weather API Gateway URL"
  value       = "${aws_api_gateway_deployment.weather_api.invoke_url}/weather"
}

output "weather_api_function_name" {
  description = "Weather API Lambda Function Name"
  value       = aws_lambda_function.weather_api.function_name
}

output "weather_api_key_id" {
  description = "Weather API Key ID - Use this to retrieve the key value"
  value       = aws_api_gateway_api_key.weather_api_key.id
}
