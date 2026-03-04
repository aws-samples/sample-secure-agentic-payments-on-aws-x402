output "wallet_secret_name" {
  description = "Name of the wallet secret"
  value       = aws_secretsmanager_secret.wallet_key.name
}

output "wallet_secret_arn" {
  description = "ARN of the wallet secret"
  value       = aws_secretsmanager_secret.wallet_key.arn
}

output "wallet_secret_id" {
  description = "ID of the wallet secret"
  value       = aws_secretsmanager_secret.wallet_key.id
}

output "rotation_lambda_arn" {
  description = "ARN of the rotation Lambda function (if rotation is enabled)"
  value       = var.enable_rotation ? aws_lambda_function.rotation[0].arn : null
}
