# CloudWatch Log Group for Lambda function
resource "aws_cloudwatch_log_group" "payment_governor" {
  name              = "/aws/lambda/${var.project_name}-${var.environment}"
  retention_in_days = 365
  kms_key_id        = var.kms_key_arn

  tags = {
    Name        = "${var.project_name}-${var.environment}-logs"
    Environment = var.environment
  }
}

# SNS Topic for CloudWatch Alarms (encrypted with KMS)
resource "aws_sns_topic" "alarms" {
  name              = "${var.project_name}-${var.environment}-alarms"
  kms_master_key_id = var.kms_key_arn

  tags = {
    Name        = "${var.project_name}-${var.environment}-alarms"
    Environment = var.environment
  }
}

# SNS Topic Subscription for email notifications
resource "aws_sns_topic_subscription" "alarm_email" {
  topic_arn = aws_sns_topic.alarms.arn
  protocol  = "email"
  endpoint  = var.alarm_email
}

# CloudWatch Metric Alarm: Budget Exhaustion
resource "aws_cloudwatch_metric_alarm" "budget_exhausted" {
  alarm_name          = "${var.project_name}-${var.environment}-budget-exhausted"
  comparison_operator = "GreaterThanOrEqualToThreshold"
  evaluation_periods  = 1
  metric_name         = "BudgetExhausted"
  namespace           = "PaymentGovernor"
  period              = 60
  statistic           = "Sum"
  threshold           = 1
  alarm_description   = "Alert when agent daily budget is exhausted"
  alarm_actions       = [aws_sns_topic.alarms.arn]
  treat_missing_data  = "notBreaching"

  tags = {
    Name        = "${var.project_name}-${var.environment}-budget-exhausted"
    Environment = var.environment
  }
}

# CloudWatch Metric Alarm: Critical Errors (Secrets Manager failures)
resource "aws_cloudwatch_metric_alarm" "secrets_manager_errors" {
  alarm_name          = "${var.project_name}-${var.environment}-secrets-manager-errors"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = 1
  metric_name         = "SecretsManagerErrors"
  namespace           = "PaymentGovernor"
  period              = 60
  statistic           = "Sum"
  threshold           = 0
  alarm_description   = "Alert when Secrets Manager key retrieval fails"
  alarm_actions       = [aws_sns_topic.alarms.arn]
  treat_missing_data  = "notBreaching"

  tags = {
    Name        = "${var.project_name}-${var.environment}-secrets-errors"
    Environment = var.environment
  }
}

# CloudWatch Metric Alarm: Critical Errors (DynamoDB unavailable)
resource "aws_cloudwatch_metric_alarm" "dynamodb_errors" {
  alarm_name          = "${var.project_name}-${var.environment}-dynamodb-errors"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = 2
  metric_name         = "DynamoDBErrors"
  namespace           = "PaymentGovernor"
  period              = 60
  statistic           = "Sum"
  threshold           = 5
  alarm_description   = "Alert when DynamoDB operations fail repeatedly"
  alarm_actions       = [aws_sns_topic.alarms.arn]
  treat_missing_data  = "notBreaching"

  tags = {
    Name        = "${var.project_name}-${var.environment}-dynamodb-errors"
    Environment = var.environment
  }
}

# CloudWatch Metric Alarm: Payment Failure Rate
resource "aws_cloudwatch_metric_alarm" "payment_failure_rate" {
  alarm_name          = "${var.project_name}-${var.environment}-payment-failure-rate"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = 2
  threshold           = 50

  metric_query {
    id          = "failure_rate"
    expression  = "(failed / (failed + successful)) * 100"
    label       = "Payment Failure Rate"
    return_data = true
  }

  metric_query {
    id = "failed"
    metric {
      metric_name = "PaymentFailed"
      namespace   = "PaymentGovernor"
      period      = 300
      stat        = "Sum"
    }
  }

  metric_query {
    id = "successful"
    metric {
      metric_name = "PaymentSuccessful"
      namespace   = "PaymentGovernor"
      period      = 300
      stat        = "Sum"
    }
  }

  alarm_description  = "Alert when payment failure rate exceeds 50% over 10 minutes"
  alarm_actions      = [aws_sns_topic.alarms.arn]
  treat_missing_data = "notBreaching"

  tags = {
    Name        = "${var.project_name}-${var.environment}-payment-failure-rate"
    Environment = var.environment
  }
}
