# Weather API Lambda Function
# Demonstrates HTTP 402 Payment Required flow

# IAM Role for Weather API Lambda
resource "aws_iam_role" "weather_api_lambda" {
  name = "${var.project_name}-weather-api-role-${var.environment}"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "lambda.amazonaws.com"
        }
      }
    ]
  })

  tags = {
    Name = "${var.project_name}-weather-api-role"
  }
}

# Attach basic Lambda execution policy
resource "aws_iam_role_policy_attachment" "weather_api_lambda_basic" {
  role       = aws_iam_role.weather_api_lambda.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

# Weather API Lambda Function
resource "aws_lambda_function" "weather_api" {
  function_name = "${var.project_name}-weather-api-${var.environment}"
  description   = "Mock Weather API with HTTP 402 Payment Required"

  filename         = "${path.module}/../mock-api/weather-api-lambda.zip"
  source_code_hash = fileexists("${path.module}/../mock-api/weather-api-lambda.zip") ? filebase64sha256("${path.module}/../mock-api/weather-api-lambda.zip") : null

  runtime = "python3.11"
  handler = "app.handler"
  timeout = 30

  role = aws_iam_role.weather_api_lambda.arn

  # KMS encryption for environment variables
  kms_key_arn = module.kms.kms_key_arn

  # Concurrency limit
  reserved_concurrent_executions = 10

  environment {
    variables = {
      RECIPIENT_ADDRESS = var.weather_api_recipient_address
    }
  }

  tags = {
    Name = "${var.project_name}-weather-api"
  }
}

# CloudWatch Log Group (encrypted, 365-day retention)
resource "aws_cloudwatch_log_group" "weather_api" {
  name              = "/aws/lambda/${aws_lambda_function.weather_api.function_name}"
  retention_in_days = 365
  kms_key_id        = module.kms.kms_key_arn

  tags = {
    Name = "${var.project_name}-weather-api-logs"
  }
}

# API Gateway REST API
resource "aws_api_gateway_rest_api" "weather_api" {
  name        = "${var.project_name}-weather-api-${var.environment}"
  description = "Weather API with HTTP 402 Payment Required"

  endpoint_configuration {
    types = ["REGIONAL"]
  }

  # Add API Gateway resource policy to restrict access
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Principal = "*"
        Action = "execute-api:Invoke"
        Resource = "execute-api:/*"
        Condition = {
          IpAddress = {
            "aws:SourceIp" = ["0.0.0.0/0"]
          }
        }
      }
    ]
  })
}

# Request Validator for Weather API
resource "aws_api_gateway_request_validator" "weather_api" {
  name                        = "${var.project_name}-weather-request-validator-${var.environment}"
  rest_api_id                 = aws_api_gateway_rest_api.weather_api.id
  validate_request_body       = true
  validate_request_parameters = true
}

# API Gateway Resource - /weather
resource "aws_api_gateway_resource" "weather" {
  rest_api_id = aws_api_gateway_rest_api.weather_api.id
  parent_id   = aws_api_gateway_rest_api.weather_api.root_resource_id
  path_part   = "weather"
}

# API Gateway Resource - /weather/{city}
resource "aws_api_gateway_resource" "weather_city" {
  rest_api_id = aws_api_gateway_rest_api.weather_api.id
  parent_id   = aws_api_gateway_resource.weather.id
  path_part   = "{city}"
}

# API Gateway Method - GET /weather/{city}
resource "aws_api_gateway_method" "get_weather" {
  rest_api_id          = aws_api_gateway_rest_api.weather_api.id
  resource_id          = aws_api_gateway_resource.weather_city.id
  http_method          = "GET"
  authorization        = "NONE"
  api_key_required     = true
  request_validator_id = aws_api_gateway_request_validator.weather_api.id
}

# API Gateway Integration
resource "aws_api_gateway_integration" "weather_lambda" {
  rest_api_id = aws_api_gateway_rest_api.weather_api.id
  resource_id = aws_api_gateway_resource.weather_city.id
  http_method = aws_api_gateway_method.get_weather.http_method

  integration_http_method = "POST"
  type                    = "AWS_PROXY"
  uri                     = aws_lambda_function.weather_api.invoke_arn
}

# Lambda Permission for API Gateway - Restricted to specific API and stage
resource "aws_lambda_permission" "api_gateway" {
  statement_id  = "AllowAPIGatewayInvoke"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.weather_api.function_name
  principal     = "apigateway.amazonaws.com"
  # Restrict to specific API Gateway, stage, and method
  source_arn    = "${aws_api_gateway_rest_api.weather_api.execution_arn}/${var.environment}/GET/weather/*"
}

# API Gateway Deployment
resource "aws_api_gateway_deployment" "weather_api" {
  depends_on = [
    aws_api_gateway_integration.weather_lambda
  ]

  rest_api_id = aws_api_gateway_rest_api.weather_api.id
  stage_name  = var.environment

  lifecycle {
    create_before_destroy = true
  }
}

# API Key for secure access
resource "aws_api_gateway_api_key" "weather_api_key" {
  name        = "${var.project_name}-weather-api-key-${var.environment}"
  description = "API Key for Weather API access"
  enabled     = true
}

# Usage Plan
resource "aws_api_gateway_usage_plan" "weather_api" {
  name        = "${var.project_name}-weather-api-usage-plan-${var.environment}"
  description = "Usage plan for Weather API"

  api_stages {
    api_id = aws_api_gateway_rest_api.weather_api.id
    stage  = aws_api_gateway_deployment.weather_api.stage_name
  }

  quota_settings {
    limit  = 10000
    period = "DAY"
  }

  throttle_settings {
    burst_limit = 100
    rate_limit  = 50
  }
}

# Associate API Key with Usage Plan
resource "aws_api_gateway_usage_plan_key" "weather_api" {
  key_id        = aws_api_gateway_api_key.weather_api_key.id
  key_type      = "API_KEY"
  usage_plan_id = aws_api_gateway_usage_plan.weather_api.id
}

# Enable CORS
resource "aws_api_gateway_method" "options_weather" {
  rest_api_id   = aws_api_gateway_rest_api.weather_api.id
  resource_id   = aws_api_gateway_resource.weather_city.id
  http_method   = "OPTIONS"
  authorization = "NONE"
}

resource "aws_api_gateway_integration" "options_weather" {
  rest_api_id = aws_api_gateway_rest_api.weather_api.id
  resource_id = aws_api_gateway_resource.weather_city.id
  http_method = aws_api_gateway_method.options_weather.http_method
  type        = "MOCK"

  request_templates = {
    "application/json" = "{\"statusCode\": 200}"
  }
}

resource "aws_api_gateway_method_response" "options_weather" {
  rest_api_id = aws_api_gateway_rest_api.weather_api.id
  resource_id = aws_api_gateway_resource.weather_city.id
  http_method = aws_api_gateway_method.options_weather.http_method
  status_code = "200"

  response_parameters = {
    "method.response.header.Access-Control-Allow-Headers" = true
    "method.response.header.Access-Control-Allow-Methods" = true
    "method.response.header.Access-Control-Allow-Origin"  = true
  }
}

resource "aws_api_gateway_integration_response" "options_weather" {
  rest_api_id = aws_api_gateway_rest_api.weather_api.id
  resource_id = aws_api_gateway_resource.weather_city.id
  http_method = aws_api_gateway_method.options_weather.http_method
  status_code = aws_api_gateway_method_response.options_weather.status_code

  response_parameters = {
    "method.response.header.Access-Control-Allow-Headers" = "'Content-Type,X-Amz-Date,Authorization,X-Api-Key,X-Amz-Security-Token,X-Payment-Proof'"
    "method.response.header.Access-Control-Allow-Methods" = "'GET,OPTIONS'"
    "method.response.header.Access-Control-Allow-Origin"  = "'*'"
  }
}
