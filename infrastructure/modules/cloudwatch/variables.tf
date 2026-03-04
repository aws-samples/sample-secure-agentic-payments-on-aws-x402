variable "environment" {
  description = "Environment name"
  type        = string
}

variable "project_name" {
  description = "Project name for resource naming"
  type        = string
}

variable "alarm_email" {
  description = "Email address for alarm notifications"
  type        = string
}

variable "kms_key_arn" {
  description = "ARN of the KMS key for CloudWatch and SNS encryption"
  type        = string
}
