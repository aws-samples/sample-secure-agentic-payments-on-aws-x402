# Secrets Manager Module

This Terraform module creates an AWS Secrets Manager secret for storing the EVM wallet private key and related configuration for the Autonomous Payment Governor.

## Features

- **Secure Storage**: Wallet private key stored in AWS Secrets Manager with encryption at rest
- **Automatic Rotation**: Optional automatic key rotation with configurable interval
- **Recovery Window**: 7-day recovery window for accidental deletion protection
- **Structured Secret**: JSON structure containing wallet key, address, RPC endpoints, and contract addresses
- **IAM Integration**: Designed for least-privilege access from Lambda functions

## Secret Structure

The secret contains the following JSON structure:

```json
{
  "wallet_private_key": "0x...",
  "wallet_address": "0x...",
  "network_rpc_endpoints": {
    "base": "https://mainnet.base.org",
    "polygon": "https://polygon-rpc.com"
  },
  "usdc_contract_addresses": {
    "base": "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913",
    "polygon": "0x2791Bca1f2de4661ED88A30C99A7a9449Aa84174"
  }
}
```

## Usage

```hcl
module "secrets" {
  source = "./modules/secrets"

  project_name = "payment-governor"
  environment  = "production"

  # Optional: Customize rotation settings
  enable_rotation   = true
  rotation_days     = 30
  recovery_window_days = 7

  # Optional: Override default secret structure
  wallet_secret_structure = {
    wallet_private_key = "PLACEHOLDER"
    wallet_address     = "PLACEHOLDER"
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
```

## Inputs

| Name | Description | Type | Default | Required |
|------|-------------|------|---------|----------|
| project_name | Project name for resource naming | string | - | yes |
| environment | Environment name (e.g., dev, staging, production) | string | - | yes |
| wallet_secret_structure | Structure of the wallet secret (placeholder values) | object | See variables.tf | no |
| recovery_window_days | Number of days to retain secret after deletion | number | 7 | no |
| enable_rotation | Enable automatic secret rotation | bool | true | no |
| rotation_days | Number of days between automatic rotations | number | 30 | no |

## Outputs

| Name | Description |
|------|-------------|
| wallet_secret_name | Name of the wallet secret |
| wallet_secret_arn | ARN of the wallet secret |
| wallet_secret_id | ID of the wallet secret |
| rotation_lambda_arn | ARN of the rotation Lambda function (if enabled) |

## Post-Deployment Steps

After deploying this module, you must manually set the actual wallet credentials:

1. **Generate a new EVM wallet** (if you don't have one):
   ```bash
   # Using Python with eth-account
   python3 -c "from eth_account import Account; acc = Account.create(); print(f'Private Key: {acc.key.hex()}\nAddress: {acc.address}')"
   ```

2. **Update the secret value** in AWS Secrets Manager:
   ```bash
   aws secretsmanager put-secret-value \
     --secret-id payment-governor-production-wallet-key \
     --secret-string '{
       "wallet_private_key": "0xYOUR_ACTUAL_PRIVATE_KEY",
       "wallet_address": "0xYOUR_ACTUAL_ADDRESS",
       "network_rpc_endpoints": {
         "base": "https://mainnet.base.org",
         "polygon": "https://polygon-rpc.com"
       },
       "usdc_contract_addresses": {
         "base": "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913",
         "polygon": "0x2791Bca1f2de4661ED88A30C99A7a9449Aa84174"
       }
     }'
   ```

3. **Fund the wallet** with:
   - Native tokens (ETH on Base, MATIC on Polygon) for gas fees
   - USDC tokens for making payments

## Security Considerations

- **Never commit actual private keys** to version control
- The Terraform state will contain placeholder values only
- Use `lifecycle.ignore_changes` to prevent Terraform from overwriting manually set values
- Restrict IAM access to the secret using least-privilege policies
- Enable CloudTrail logging to audit secret access
- Consider using AWS KMS customer-managed keys for additional encryption control

## Rotation

When rotation is enabled, the Lambda function will:

1. **Create**: Generate a new wallet key pair (placeholder implementation)
2. **Set**: Update external systems with the new key
3. **Test**: Verify the new key works correctly
4. **Finish**: Mark the new version as current

**Note**: The current rotation implementation is a placeholder. In production, you should:
- Implement proper key generation logic
- Transfer funds from old wallet to new wallet
- Update any external systems that reference the wallet address
- Test the new key with a small transaction

## Requirements

- Terraform >= 1.0
- AWS Provider >= 4.0
- Python 3.11 (for rotation Lambda)

## Building the Rotation Lambda

The rotation Lambda package is built automatically during module initialization. To rebuild manually:

```bash
cd infrastructure/modules/secrets
./build_rotation_lambda.sh
```

## References

- [AWS Secrets Manager Rotation](https://docs.aws.amazon.com/secretsmanager/latest/userguide/rotating-secrets.html)
- [EVM Wallet Security Best Practices](https://ethereum.org/en/developers/docs/security/)
- Requirements: 4.1, 4.4, 11.2
