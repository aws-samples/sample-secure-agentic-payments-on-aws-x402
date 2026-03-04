variable "aws_region" {
  description = "AWS region for resource deployment"
  type        = string
  default     = "us-east-1"
}

variable "environment" {
  description = "Environment name (dev, staging, prod)"
  type        = string
  default     = "dev"
}

variable "project_name" {
  description = "Project name for resource naming"
  type        = string
  default     = "payment-governor"
}

variable "daily_budget_limit" {
  description = "Daily spending limit per agent in USDC"
  type        = number
  default     = 100.0
}

variable "alarm_email" {
  description = "Email address for CloudWatch alarm notifications"
  type        = string
}

variable "network_config" {
  description = "Network configuration for supported networks"
  type = object({
    base = object({
      rpc_endpoint = string
      chain_id     = number
      usdc_address = string
    })
    polygon = object({
      rpc_endpoint = string
      chain_id     = number
      usdc_address = string
    })
    ethereum = object({
      rpc_endpoint = string
      chain_id     = number
      usdc_address = string
    })
  })
  default = {
    base = {
      rpc_endpoint = "https://mainnet.base.org"
      chain_id     = 8453
      usdc_address = "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913"
    }
    polygon = {
      rpc_endpoint = "https://polygon-rpc.com"
      chain_id     = 137
      usdc_address = "0x2791Bca1f2de4661ED88A30C99A7a9449Aa84174"
    }
    ethereum = {
      rpc_endpoint = "https://ethereum-sepolia-rpc.publicnode.com"
      chain_id     = 11155111
      usdc_address = "0x0000000000000000000000000000000000000003"
    }
  }
}

variable "allowed_bedrock_agent_arns" {
  description = "List of authorized Bedrock Agent ARNs"
  type        = list(string)
  default     = []
}

variable "allowed_urls" {
  description = "List of approved payment destination URL patterns (supports wildcards like *.example.com)"
  type        = list(string)
  default     = []
}

variable "github_repository_url" {
  description = "GitHub repository URL for Amplify deployment"
  type        = string
  default     = ""
}

variable "github_branch_name" {
  description = "GitHub branch name for Amplify deployment"
  type        = string
  default     = "main"
}

variable "github_access_token" {
  description = "GitHub personal access token for Amplify to access the repository"
  type        = string
  sensitive   = true
  default     = ""
}

variable "weather_api_recipient_address" {
  description = "Recipient wallet address for weather API payment demo"
  type        = string
  default     = "0x7ec0A72Cd385063408f05f45539AA940722097Dd"
}
