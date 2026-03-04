# API Gateway for Payment Governor Lambda
# Allows frontend to invoke Lambda with API key authentication

# API Gateway REST API
resource "aws_api_gateway_rest_api" "payment_governor" {
  name        = "${var.project_name}-api-${var.environment}"
  description = "Payment Governor API for frontend invocation"

  endpoint_configuration {
    types = ["REGIONAL"]
  }

  lifecycle {
    create_before_destroy = true
  }
}

# Request Validator
resource "aws_api_gateway_request_validator" "payment_governor" {
  name                        = "${var.project_name}-request-validator-${var.environment}"
  rest_api_id                 = aws_api_gateway_rest_api.payment_governor.id
  validate_request_body       = true
  validate_request_parameters = true
}

# API Gateway Resource - /execute-payment
resource "aws_api_gateway_resource" "execute_payment" {
  rest_api_id = aws_api_gateway_rest_api.payment_governor.id
  parent_id   = aws_api_gateway_rest_api.payment_governor.root_resource_id
  path_part   = "execute-payment"
}

# API Gateway Method - POST /execute-payment (API key required)
resource "aws_api_gateway_method" "post_execute_payment" {
  rest_api_id          = aws_api_gateway_rest_api.payment_governor.id
  resource_id          = aws_api_gateway_resource.execute_payment.id
  http_method          = "POST"
  authorization        = "NONE"
  api_key_required     = true
  request_validator_id = aws_api_gateway_request_validator.payment_governor.id
}

# API Gateway Integration with Lambda
resource "aws_api_gateway_integration" "payment_governor_lambda" {
  rest_api_id = aws_api_gateway_rest_api.payment_governor.id
  resource_id = aws_api_gateway_resource.execute_payment.id
  http_method = aws_api_gateway_method.post_execute_payment.http_method

  integration_http_method = "POST"
  type                    = "AWS_PROXY"
  uri                     = module.lambda.function_invoke_arn
}

# Lambda Permission for API Gateway
resource "aws_lambda_permission" "api_gateway_payment_governor" {
  statement_id  = "AllowAPIGatewayInvokePaymentGovernor"
  action        = "lambda:InvokeFunction"
  function_name = module.lambda.function_name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_api_gateway_rest_api.payment_governor.execution_arn}/${var.environment}/POST/execute-payment"
}

# API Key for Payment Governor
resource "aws_api_gateway_api_key" "payment_governor_key" {
  name        = "${var.project_name}-api-key-${var.environment}"
  description = "API Key for Payment Governor API access"
  enabled     = true
}

# Usage Plan for Payment Governor
resource "aws_api_gateway_usage_plan" "payment_governor" {
  name        = "${var.project_name}-usage-plan-${var.environment}"
  description = "Usage plan for Payment Governor API"

  api_stages {
    api_id = aws_api_gateway_rest_api.payment_governor.id
    stage  = aws_api_gateway_deployment.payment_governor.stage_name
  }

  quota_settings {
    limit  = 10000
    period = "DAY"
  }

  throttle_settings {
    burst_limit = 50
    rate_limit  = 25
  }
}

# Associate API Key with Usage Plan
resource "aws_api_gateway_usage_plan_key" "payment_governor" {
  key_id        = aws_api_gateway_api_key.payment_governor_key.id
  key_type      = "API_KEY"
  usage_plan_id = aws_api_gateway_usage_plan.payment_governor.id
}

# API Gateway Deployment
resource "aws_api_gateway_deployment" "payment_governor" {
  depends_on = [
    aws_api_gateway_integration.payment_governor_lambda
  ]

  rest_api_id = aws_api_gateway_rest_api.payment_governor.id
  stage_name  = var.environment

  lifecycle {
    create_before_destroy = true
  }
}

# Enable CORS for OPTIONS
resource "aws_api_gateway_method" "options_execute_payment" {
  rest_api_id   = aws_api_gateway_rest_api.payment_governor.id
  resource_id   = aws_api_gateway_resource.execute_payment.id
  http_method   = "OPTIONS"
  authorization = "NONE"
}

resource "aws_api_gateway_integration" "options_execute_payment" {
  rest_api_id = aws_api_gateway_rest_api.payment_governor.id
  resource_id = aws_api_gateway_resource.execute_payment.id
  http_method = aws_api_gateway_method.options_execute_payment.http_method
  type        = "MOCK"

  request_templates = {
    "application/json" = "{\"statusCode\": 200}"
  }
}

resource "aws_api_gateway_method_response" "options_execute_payment" {
  rest_api_id = aws_api_gateway_rest_api.payment_governor.id
  resource_id = aws_api_gateway_resource.execute_payment.id
  http_method = aws_api_gateway_method.options_execute_payment.http_method
  status_code = "200"

  response_parameters = {
    "method.response.header.Access-Control-Allow-Headers" = true
    "method.response.header.Access-Control-Allow-Methods" = true
    "method.response.header.Access-Control-Allow-Origin"  = true
  }
}

resource "aws_api_gateway_integration_response" "options_execute_payment" {
  rest_api_id = aws_api_gateway_rest_api.payment_governor.id
  resource_id = aws_api_gateway_resource.execute_payment.id
  http_method = aws_api_gateway_method.options_execute_payment.http_method
  status_code = aws_api_gateway_method_response.options_execute_payment.status_code

  response_parameters = {
    "method.response.header.Access-Control-Allow-Headers" = "'Content-Type,X-Amz-Date,Authorization,X-Api-Key,X-Amz-Security-Token'"
    "method.response.header.Access-Control-Allow-Methods" = "'POST,OPTIONS'"
    "method.response.header.Access-Control-Allow-Origin"  = "'*'"
  }
}

# Outputs
output "payment_governor_api_url" {
  description = "Payment Governor API Gateway URL"
  value       = "${aws_api_gateway_deployment.payment_governor.invoke_url}/execute-payment"
}

output "payment_governor_api_id" {
  description = "Payment Governor API Gateway ID"
  value       = aws_api_gateway_rest_api.payment_governor.id
}

output "payment_governor_api_key_id" {
  description = "Payment Governor API Key ID - Use this to retrieve the key value"
  value       = aws_api_gateway_api_key.payment_governor_key.id
}
