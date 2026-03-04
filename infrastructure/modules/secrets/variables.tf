variable "environment" {
  description = "Environment name"
  type        = string
}

variable "project_name" {
  description = "Project name for resource naming"
  type        = string
}

variable "wallet_secret_structure" {
  description = "Structure of the wallet secret (not the actual values)"
  type = object({
    wallet_private_key      = string
    wallet_address          = string
    network_rpc_endpoints   = map(string)
    usdc_contract_addresses = map(string)
  })
  default = {
    wallet_private_key = "PLACEHOLDER_PRIVATE_KEY"
    wallet_address     = "PLACEHOLDER_ADDRESS"
    network_rpc_endpoints = {
      base    = "https://mainnet.base.org"
      polygon = "https://polygon-rpc.com"
    }
    usdc_contract_addresses = {
      base    = "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913"
      polygon = "0x2791Bca1f2de4661ED88A30C99A7a9449Aa84174"
    }
  }
}

variable "recovery_window_days" {
  description = "Number of days to retain secret after deletion"
  type        = number
  default     = 7
}

variable "enable_rotation" {
  description = "Enable automatic secret rotation"
  type        = bool
  default     = true
}

variable "rotation_days" {
  description = "Number of days between automatic rotations"
  type        = number
  default     = 30
}

variable "kms_key_arn" {
  description = "ARN of the KMS key for Secrets Manager encryption"
  type        = string
}
