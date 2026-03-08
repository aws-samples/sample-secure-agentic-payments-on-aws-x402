![Built on AWS](https://img.shields.io/badge/Built%20on-AWS-orange)
![Architecture](https://img.shields.io/badge/Pattern-Agentic%20Payments-blue)
![License](https://img.shields.io/badge/license-MIT--0-green)

# Secure Agentic Payments on AWS with x402

Reference architecture for governed autonomous payments on AWS. This system enables AI agents to pay for premium API access using the [x402 payment protocol](https://x402.org), while enforcing internal governance controls — budget caps, resource allowlists, rate limits, and secure key management — before any transaction executes.

This repository accompanies the blog post: **"When AI Agents Need a Credit Card: Building Governance on AWS"**.

> The payment industry is building the external trust layer. This project demonstrates the internal governance layer — Layer 2 in the four-layer agentic payments architecture — using AWS services.

## Architecture Overview

```
+------------------------+
|        AI Agent        |
|    Amazon Bedrock      |
+-----------+------------+
            |
            | Propose Payment
            v
+------------------------+
|    Spend Governor      |
|     AWS Lambda         |
+-----------+------------+
            |
            | Policy Checks
            | - Budget limits
            | - URL allowlist
            | - Agent authorization
            | - Rate limits
            v
+------------------------+
| Payment Adapter Layer  |
| Stripe / Adyen / x402  |
+-----------+------------+
            |
            v
+----------------------------+
| Settlement Network         |
| Visa / Mastercard /        |
| Stablecoins / Blockchain   |
+----------------------------+
```

The architecture separates agent decision-making from payment execution. The AI agent proposes spending decisions, while the Spend Governor enforces policy controls before executing any payment. The payment adapter layer makes the governance rail-agnostic — the same policy engine works whether settling via tokenized cards or stablecoins.

## How It Works (60-second overview)

1️⃣ Agent discovers a paid API
```
HTTP 402 Payment Required
Cost: €0.07
```

2️⃣ Agent proposes spending decision
```
"This dataset improves my answer. Request payment approval."
```

3️⃣ Spend Governor evaluates policy
```
✔ Budget available
✔ Resource allowed
✔ Rate limits respected
```

4️⃣ Payment executed through provider
```
Stripe / Adyen / x402 settlement
```

5️⃣ Agent retries request
```
API call succeeds → Agent delivers answer
```

This architecture ensures that AI agents never directly control payment credentials. They propose spending decisions which are evaluated by infrastructure policies before execution.

## Security Model

This architecture enforces three key principles:

1. **Agents never hold payment credentials.**
   Credentials are stored securely in AWS Secrets Manager with KMS encryption. The agent cannot access keys directly — only the Spend Governor retrieves them just-in-time during payment execution.

2. **Spending decisions pass through governance.**
   The Spend Governor enforces budget limits, resource allowlists, agent authorization, and rate limits before any payment executes. These controls are atomic and cannot be bypassed.

3. **All transactions are auditable.**
   Every payment attempt — successful or failed — is logged to an immutable audit trail in DynamoDB with 90-day TTL. CloudWatch metrics and alarms provide real-time operational visibility.

**The core invariant**: The agent does not hold a wallet. The agent does not sign transactions. It proposes spend. Internal governance enforces policy.

## Supported Payment Rails

The governance architecture is payment-rail agnostic. The Spend Governor enforces policy identically regardless of how the payment settles.

| Rail | Adapter | Status |
|------|---------|--------|
| EVM stablecoins (USDC) | `CryptoAdapter` | Implemented (demo) |
| Tokenized cards via Stripe | `StripeAdapter` | Reference implementation |
| Tokenized cards via Adyen | `AdyenAdapter` | Planned |
| Emerging agent protocols | Extensible | Via `PaymentAdapter` interface |

The reference implementation demonstrates crypto settlement for simplicity, but the same architecture can execute payments through traditional rails such as tokenized credit cards.

In practice, many early agentic payment implementations will likely use virtual cards issued through payment providers such as Stripe or Adyen, while newer rails like stablecoins may appear later for machine-to-machine micro-transactions.

### Payment Adapter Interface

```python
class PaymentAdapter(ABC):
    @abstractmethod
    def pay(self, amount, recipient, currency, metadata) -> PaymentResult:
        """Execute a payment through this adapter."""

    @abstractmethod
    def verify(self, transaction_id) -> PaymentResult:
        """Verify a previously executed payment."""
```

Adapters live in `backend/`:
- `payment_adapter.py` — Abstract interface
- `crypto_adapter.py` — EVM USDC transfers (current demo)
- `stripe_adapter.py` — Stripe PaymentIntent integration

## Context: The Four-Layer Architecture

As described in the accompanying blog post, secure agentic payments require four layers working together:

| Layer | Responsibility | Who Builds It |
|-------|---------------|---------------|
| **Layer 1: Protocol** | Signal cost (x402 V2, AP2, Agent Pay) — "What does this resource cost?" | Protocol standards bodies |
| **Layer 2: Internal Governance** | Enforce spend policy — "Should this agent be allowed to spend?" | **You, on AWS (this project)** |
| **Layer 3: Settlement** | Execute payment (Stripe, Adyen, stablecoins) — "How do we pay?" | Payment service providers |
| **Layer 4: Network** | Final authorization (Visa, Mastercard, blockchain) — "Is this settled?" | Payment networks |

Layers 1, 3, and 4 solve trust between the agent and the external world. Layer 2 solves trust between the agent and your organization. This reference implementation focuses on Layer 2.

Much of the industry is focusing on Layers 1, 3, and 4. This architecture focuses on Layer 2: governance.

## Table of Contents

- [Architecture Overview](#architecture-overview)
- [How It Works](#how-it-works-60-second-overview)
- [Security Model](#security-model)
- [Supported Payment Rails](#supported-payment-rails)
- [Context: The Four-Layer Architecture](#context-the-four-layer-architecture)
- [System Architecture](#system-architecture)
- [Project Structure](#project-structure)
- [Prerequisites](#prerequisites)
- [Quick Start](#quick-start)
- [Infrastructure Deployment](#infrastructure-deployment)
- [Frontend Setup](#frontend-setup)
- [Weather API (Demo)](#weather-api-demo)
- [Configuration](#configuration)
- [Testing](#testing)
- [Bedrock Agent Integration](#bedrock-agent-integration)
- [Running the Demo](#running-the-demo)
- [Monitoring and Operations](#monitoring-and-operations)
- [Security](#security)
- [Troubleshooting](#troubleshooting)
- [Built with Kiro](#built-with-kiro)
- [Disclaimer](#disclaimer)
- [License](#license)

## System Architecture

### Detailed Component View

```
┌─────────────────┐
│  Bedrock Agent   │
│  (or Frontend)   │
└────────┬─────────┘
         │ Propose Payment
         ▼
┌──────────────────────────────────────────────────────────────┐
│                   Spend Governor (Lambda)                     │
│                                                              │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │  Allowlist    │  │   Budget     │  │   Secrets    │      │
│  │  Validator    │  │   Manager    │  │   Manager    │      │
│  └──────────────┘  └──────────────┘  └──────────────┘      │
│                                                              │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │  Payment     │  │    Audit     │  │   Metrics    │      │
│  │  Adapter     │  │   Logger     │  │   Emitter    │      │
│  └──────────────┘  └──────────────┘  └──────────────┘      │
└────────┬────────────────────┬────────────────────┬──────────┘
         │                    │                    │
         ▼                    ▼                    ▼
┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐
│   DynamoDB      │  │  Settlement     │  │   CloudWatch    │
│   - Allowlist   │  │  Network        │  │   - Logs        │
│   - Budgets     │  │  (Card / EVM /  │  │   - Metrics     │
│   - Ledger      │  │   Stablecoin)   │  │   - Alarms      │
└─────────────────┘  └─────────────────┘  └─────────────────┘
```

### Spend Governor Workflow

The Spend Governor implements a five-phase governance process:

1. **Request** — The agent identifies a need and proposes a payment (e.g., €0.07 for a premium API).
2. **Governance** — The Spend Governor executes policy checks atomically:
   - Budget availability check (DynamoDB atomic counters)
   - Resource allowlist validation (prevents prompt injection)
   - Agent authorization (ARN validation)
   - Rate limit enforcement
   - Credential retrieval from AWS Secrets Manager (just-in-time)
3. **Settlement** — If all checks pass, the Governor delegates to the configured Payment Adapter.
4. **Confirmation** — The system waits for transaction confirmation and records the audit trail.
5. **Resource Delivery** — Payment proof is returned, enabling access to the paid resource.

**Rollback**: If any step fails after budget allocation, the system automatically releases the reserved budget.

### Key Components

| Component | File | Purpose |
|-----------|------|---------|
| Lambda Handler | `backend/lambda_handler.py` | Entry point, request routing |
| Payment Orchestrator | `backend/payment_orchestrator.py` | Coordinates the full payment workflow |
| Payment Adapter | `backend/payment_adapter.py` | Abstract payment rail interface |
| Crypto Adapter | `backend/crypto_adapter.py` | EVM USDC payment adapter |
| Stripe Adapter | `backend/stripe_adapter.py` | Stripe card payment adapter |
| Allowlist Validator | `backend/allowlist_validator.py` | URL pattern matching (supports wildcards) |
| Budget Manager | `backend/budget_manager.py` | Atomic daily budget enforcement via DynamoDB |
| Secrets Manager | `backend/secrets_manager.py` | Just-in-time credential retrieval |
| Payment Executor | `backend/payment_executor.py` | EVM transaction signing and broadcast |
| Audit Logger | `backend/audit_logger.py` | Immutable audit trail in DynamoDB |
| Agent Authorizer | `backend/agent_authorizer.py` | Bedrock Agent ARN validation |
| x402 Protocol | `backend/x402_protocol.py` | x402 protocol handlers |
| Metrics Emitter | `backend/metrics_emitter.py` | CloudWatch custom metrics |
| Nonce Manager | `backend/nonce_manager.py` | Transaction nonce management |

## Project Structure

```
.
├── backend/                          # Python Lambda function code (Spend Governor)
│   ├── lambda_handler.py            # Main Lambda entry point
│   ├── payment_orchestrator.py      # Payment workflow coordinator
│   ├── payment_adapter.py           # Abstract payment rail interface
│   ├── crypto_adapter.py            # EVM USDC payment adapter
│   ├── stripe_adapter.py            # Stripe card payment adapter
│   ├── allowlist_validator.py       # URL allowlist validation
│   ├── budget_manager.py            # Budget enforcement (DynamoDB atomic ops)
│   ├── secrets_manager.py           # Credential retrieval (Secrets Manager)
│   ├── payment_executor.py          # Blockchain payment execution
│   ├── audit_logger.py              # Audit trail logging
│   ├── agent_authorizer.py          # Agent authorization
│   ├── x402_protocol.py             # x402 protocol handlers
│   ├── network_config.py            # Network configuration
│   ├── token_validator.py           # Token validation
│   ├── error_handler.py             # Error handling
│   ├── retry_manager.py             # Retry logic
│   ├── metrics_emitter.py           # CloudWatch metrics
│   ├── nonce_manager.py             # Nonce management
│   └── models.py                    # Data models
│
├── frontend/                         # Next.js demo frontend (TypeScript)
│   ├── app/
│   │   ├── api/invoke-payment/      # API route proxying to Payment Governor
│   │   ├── page.tsx                 # Main demo page (simulation + real mode)
│   │   ├── layout.tsx               # Root layout
│   │   ├── globals.css              # Global styles
│   │   └── page.module.css          # Page styles
│   ├── .env.local.example           # Environment variable template
│   ├── package.json                 # Dependencies
│   └── next.config.js               # Next.js configuration
│
├── infrastructure/                   # Terraform configuration (IaC)
│   ├── main.tf                      # Main Terraform configuration
│   ├── variables.tf                 # Input variables
│   ├── outputs.tf                   # Output values
│   ├── payment_governor_api.tf      # API Gateway for Spend Governor
│   ├── weather_api.tf               # Weather API (demo) deployment
│   ├── terraform.tfvars.example     # Example variable values
│   ├── bedrock_agent_action_schema.json  # Bedrock Agent tool schema
│   └── modules/                     # Terraform modules
│       ├── dynamodb/                # DynamoDB tables (allowlist, budgets, ledger)
│       ├── secrets/                 # AWS Secrets Manager + rotation Lambda
│       ├── iam/                     # IAM roles and policies (least-privilege)
│       ├── kms/                     # KMS encryption keys
│       ├── cloudwatch/              # CloudWatch logs, metrics, and alarms
│       └── lambda/                  # Lambda function deployment
│
├── mock-api/                         # Weather API Lambda (HTTP 402 demo)
│   ├── app.py                       # Flask app with 402 Payment Required flow
│   ├── deploy.sh                    # Lambda packaging script
│   └── requirements.txt             # Python dependencies
│
├── tests/                            # Unit and property-based tests
│   ├── test_lambda_handler.py
│   ├── test_payment_orchestrator.py
│   ├── test_allowlist_validator.py
│   ├── test_budget_manager.py
│   ├── test_payment_executor.py
│   ├── test_x402_protocol.py
│   └── test_models.py
│
├── scripts/                          # Utility scripts
│   ├── package_lambda.py            # Lambda deployment package builder
│   ├── package_lambda.sh            # Shell-based Lambda packager
│   └── validate_action_schema.py    # Action schema validator
│
├── requirements.txt                  # Python dependencies (dev + test)
├── requirements-lambda.txt           # Python dependencies (Lambda runtime)
├── THREAT_MODEL.md                   # Documented threat model
└── README.md                         # This file
```

## Prerequisites

### Required Software

| Tool | Version | Purpose |
|------|---------|---------|
| Python | 3.11+ | Lambda runtime, backend code |
| uv | Latest | Python package manager |
| Node.js | 18+ | Frontend development |
| npm | 9+ | Frontend package manager |
| Terraform | >= 1.0 | Infrastructure as Code |
| AWS CLI | v2 | AWS resource management |

### AWS Account Requirements

Your AWS account needs permissions to create:
- Lambda functions
- DynamoDB tables
- Secrets Manager secrets
- IAM roles and policies
- KMS encryption keys
- CloudWatch log groups, metrics, and alarms
- SNS topics
- API Gateway REST APIs

### Blockchain Requirements

- EVM wallet with private key for signing transactions
- For the demo: Sepolia testnet ETH (for gas) and Sepolia testnet USDC
- For production: USDC balance on target L2 networks (Base and/or Polygon)

### Creating a Wallet with MetaMask

If you don't already have an EVM wallet, you can create one with [MetaMask](https://metamask.io/):

1. Install the MetaMask browser extension from https://metamask.io/download/
2. Follow the setup wizard to create a new wallet. **Write down your Secret Recovery Phrase and store it securely offline.** You will not be able to recover your wallet without it.
3. Once created, your wallet address (public) is shown at the top of the MetaMask window (starts with `0x`). Click to copy it.
4. To export the private key (needed for AWS Secrets Manager):
   - Click the three-dot menu next to the account name → **Account details**
   - Click **Show private key** and enter your MetaMask password
   - Copy the private key (starts with `0x`)
5. Add the Sepolia testnet to MetaMask:
   - Click the network dropdown (top-left) → **Show test networks** → select **Sepolia**
6. Fund the wallet with testnet tokens (see faucet links below)

> **Security**: The private key gives full control over the wallet. Never share it, commit it to version control, or store it in plaintext. In this project, it is stored exclusively in AWS Secrets Manager with KMS encryption.

### Funding Your Wallet (Testnet)

For the demo, you need Sepolia testnet ETH (for gas fees) and Sepolia testnet USDC:

- Sepolia ETH: https://sepoliafaucet.com/
- Sepolia USDC: https://faucet.circle.com/

After receiving tokens, verify the balances in MetaMask on the Sepolia network.

### Demo Wallet Addresses (Ethereum Sepolia Testnet)

| Role | Address | Description |
|------|---------|-------------|
| **Sender (Governor Wallet)** | Your MetaMask wallet address | The Spend Governor's wallet stored in AWS Secrets Manager. Signs and sends USDC payments. Must be funded with Sepolia ETH (gas) and Sepolia USDC. |
| **Recipient (API Provider)** | `0x0000000000000000000000000000000000000001` | Demo recipient representing the API provider. In production, this would be the address from the API's 402 response. Testnet USDC sent here is not recoverable. |

To conserve testnet USDC during development, you can set the recipient to your own wallet address (paying yourself) by updating the `weather_api_recipient_address` variable in `terraform.tfvars` and the `recipient` field in `frontend/app/page.tsx`.

## Quick Start

### 1. Clone and Set Up Python Environment

```bash
git clone https://github.com/aws-samples/secure-agentic-payments-on-aws-x402.git
cd secure-agentic-payments-on-aws-x402

# Create and activate virtual environment
uv venv .venv
source .venv/bin/activate

# Install Python dependencies
uv pip install -r requirements.txt
```

### 2. Run Tests

```bash
pytest tests/
```

### 3. Deploy Infrastructure

```bash
cd infrastructure
cp terraform.tfvars.example terraform.tfvars
# Edit terraform.tfvars — see Configuration section below

terraform init
terraform plan
terraform apply
```

### 4. Configure Wallet Secret

```bash
SECRET_NAME=$(terraform output -raw wallet_secret_name)

aws secretsmanager put-secret-value \
  --secret-id $SECRET_NAME \
  --secret-string '{"wallet_private_key":"0x...","wallet_address":"0x..."}'
```

> **Security**: Never commit wallet private keys to version control.

### 5. Set Up the Frontend

```bash
cd ../frontend
npm install

# Copy and configure environment variables
cp .env.local.example .env.local
# Edit .env.local with your API Gateway URLs and keys (see Frontend Setup section)

npm run dev
```

Open http://localhost:3000 to see the demo.

## Infrastructure Deployment

### Deploy All Resources

```bash
cd infrastructure

# Initialize Terraform (first time only)
terraform init

# Review the deployment plan
terraform plan -out=tfplan

# Deploy
terraform apply tfplan
```

### Key Terraform Outputs

After deployment, retrieve the values you'll need:

```bash
# Spend Governor
terraform output payment_governor_api_url      # API Gateway URL for the Spend Governor
terraform output payment_governor_api_key_id   # API Key ID (retrieve value below)

# Weather API (demo)
terraform output weather_api_url               # Weather API Gateway URL
terraform output weather_api_key_id            # Weather API Key ID

# Lambda
terraform output lambda_function_arn           # Spend Governor Lambda ARN
terraform output lambda_function_name          # Spend Governor Lambda name

# Secrets & monitoring
terraform output wallet_secret_name            # Secrets Manager secret name
terraform output log_group_name                # CloudWatch log group
terraform output alarm_topic_arn               # SNS alarm topic
```

### Retrieving API Keys

API Gateway keys are created by Terraform but their values aren't shown in outputs. Retrieve them with:

```bash
# Payment Governor API key
aws apigateway get-api-key \
  --api-key $(terraform output -raw payment_governor_api_key_id) \
  --include-value \
  --query 'value' --output text

# Weather API key
aws apigateway get-api-key \
  --api-key $(terraform output -raw weather_api_key_id) \
  --include-value \
  --query 'value' --output text
```

### Post-Deployment Checklist

1. **Configure wallet secret** in Secrets Manager (see Quick Start step 4)
2. **Populate URL allowlist** in DynamoDB (see [Configuration](#url-allowlist))
3. **Fund the wallet** with Sepolia ETH and USDC (for demo) or mainnet USDC (for production)
4. **Confirm SNS subscription** — check your email for the alarm notification subscription
5. **Set up the frontend** with API Gateway URLs and keys
6. **Test the integration** — run the frontend demo or invoke Lambda directly

### Multi-Environment Deployment

```bash
# Create workspaces for different environments
terraform workspace new prod
terraform workspace select prod
terraform apply -var-file=prod.tfvars

terraform workspace select dev
terraform apply -var-file=dev.tfvars
```

### Lambda Deployment Package

Terraform builds the Lambda package automatically. To build manually:

```bash
python scripts/package_lambda.py
# Output: dist/payment_governor_lambda.zip
```

## Frontend Setup

The frontend is a Next.js application (TypeScript) that visualizes the HTTP 402 payment flow. It supports two modes:

- **Simulation mode**: Walks through the payment flow with mock data (no AWS resources needed)
- **Real Blockchain mode**: Executes actual USDC transactions on Ethereum Sepolia testnet

### Install and Configure

```bash
cd frontend
npm install
cp .env.local.example .env.local
```

Edit `.env.local` with values from your Terraform deployment:

```bash
# Weather API — from: terraform output weather_api_url
NEXT_PUBLIC_WEATHER_API_URL=https://<api-id>.execute-api.<region>.amazonaws.com/dev/weather

# Payment Governor API Gateway — from: terraform output payment_governor_api_url
PAYMENT_GOVERNOR_API_URL=https://<api-id>.execute-api.<region>.amazonaws.com/dev/execute-payment

# Payment Governor API Key — retrieved via aws apigateway get-api-key (see above)
PAYMENT_GOVERNOR_API_KEY=<your-api-key-value>

# AWS Region
AWS_REGION=us-east-1
```

### Run Locally

```bash
npm run dev
```

Open http://localhost:3000.

### Build for Production

```bash
npm run build
npm start
```

## Weather API (Demo)

The demo includes a mock Weather API that implements the HTTP 402 Payment Required pattern. It's deployed as an AWS Lambda behind API Gateway.

### How It Works

1. Client requests weather data: `GET /weather/{city}`
2. API returns `402 Payment Required` with payment details (amount, recipient, token, network)
3. Client pays via the Spend Governor
4. Client retries with payment proof in `X-Payment-Proof` header
5. API returns weather data

### Deployment

The Weather API is deployed automatically by Terraform (`infrastructure/weather_api.tf`). The Lambda code lives in `mock-api/app.py`.

To rebuild the Lambda package manually:

```bash
cd mock-api
bash deploy.sh
# Then re-run terraform apply in infrastructure/
```

### Local Development

```bash
cd mock-api
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python app.py
# Runs on http://localhost:5000
```

## Configuration

### Terraform Variables

Edit `infrastructure/terraform.tfvars` (copy from `terraform.tfvars.example`):

```hcl
# Required: Email for CloudWatch alarm notifications
alarm_email = "ops-team@example.com"

# Required: Authorized Bedrock Agent ARNs
allowed_bedrock_agent_arns = [
  "arn:aws:bedrock:us-east-1:123456789012:agent/AGENT_ID"
]

# Required: Approved payment destination URL patterns
allowed_urls = [
  "https://api.example.com/*",
  "https://*.premium-apis.com/v1/*"
]

# Optional: Daily spending limit per agent (default: 100 USDC)
daily_budget_limit = 100.0

# Optional: AWS region (default: us-east-1)
aws_region = "us-east-1"

# Optional: Environment name (default: dev)
environment = "dev"
```

See `infrastructure/terraform.tfvars.example` for the full list of variables including network configuration, Amplify hosting, and testnet settings.

### Environment Variables (Lambda)

These are set automatically by Terraform:

| Variable | Description |
|----------|-------------|
| `ALLOWLIST_TABLE_NAME` | DynamoDB allowlist table |
| `BUDGET_TABLE_NAME` | DynamoDB budget table |
| `LEDGER_TABLE_NAME` | DynamoDB spend ledger table |
| `WALLET_SECRET_NAME` | Secrets Manager secret name |
| `DAILY_BUDGET_LIMIT` | Daily spending limit per agent (USDC) |
| `AUTHORIZED_AGENT_ARNS` | Comma-separated authorized agent ARNs |
| `BASE_RPC_ENDPOINT` | Base network RPC endpoint |
| `BASE_CHAIN_ID` | Base network chain ID |
| `BASE_USDC_ADDRESS` | USDC contract address on Base |
| `POLYGON_RPC_ENDPOINT` | Polygon network RPC endpoint |
| `POLYGON_CHAIN_ID` | Polygon network chain ID |
| `POLYGON_USDC_ADDRESS` | USDC contract address on Polygon |
| `ETHEREUM_RPC_ENDPOINT` | Ethereum Sepolia RPC endpoint |
| `ETHEREUM_CHAIN_ID` | Ethereum Sepolia chain ID |
| `DEFAULT_NETWORK` | Default network for payments |

### Network Configuration

The system supports multiple networks. The demo uses Ethereum Sepolia testnet. Production deployments typically use Base or Polygon L2 networks for lower fees:

```hcl
network_config = {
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
```

### URL Allowlist

Populate the allowlist DynamoDB table after deployment. An empty allowlist rejects ALL payment requests.

```bash
ALLOWLIST_TABLE=$(cd infrastructure && terraform output -raw allowlist_table_name)

# Add a URL pattern
aws dynamodb put-item \
  --table-name $ALLOWLIST_TABLE \
  --item '{
    "url_pattern": {"S": "https://api.example.com/premium/*"},
    "added_by": {"S": "admin@example.com"},
    "added_at": {"N": "'$(date +%s)'"},
    "description": {"S": "Example premium API endpoints"}
  }'

# Add a wildcard pattern
aws dynamodb put-item \
  --table-name $ALLOWLIST_TABLE \
  --item '{
    "url_pattern": {"S": "https://*.premium-apis.com/*"},
    "added_by": {"S": "admin@example.com"},
    "added_at": {"N": "'$(date +%s)'"},
    "description": {"S": "All premium API subdomains"}
  }'
```

For the demo, add the Weather API URL to the allowlist:

```bash
WEATHER_URL=$(cd infrastructure && terraform output -raw weather_api_url)

aws dynamodb put-item \
  --table-name $ALLOWLIST_TABLE \
  --item '{
    "url_pattern": {"S": "'${WEATHER_URL%/weather}/*'"},
    "added_by": {"S": "admin"},
    "added_at": {"N": "'$(date +%s)'"},
    "description": {"S": "Demo Weather API"}
  }'
```

## Testing

### Running Tests

```bash
# Activate virtual environment
source .venv/bin/activate

# Run all tests
pytest tests/

# Verbose output
pytest -v tests/

# With coverage report
pytest --cov=backend --cov-report=html tests/

# Run a specific test file
pytest tests/test_payment_orchestrator.py

# Property-based tests only
pytest -m property tests/

# Unit tests only
pytest -m "not property" tests/
```

### Test Structure

- **Unit tests**: Concrete scenarios, error conditions, boundary values
- **Property-based tests**: Universal properties validated across random inputs using `hypothesis` (100+ iterations per test)
- **Integration tests**: Component interactions with mocked AWS services using `moto`

### Coverage

```bash
pytest --cov=backend --cov-report=term-missing tests/
# HTML report:
pytest --cov=backend --cov-report=html tests/
open htmlcov/index.html
```

## Bedrock Agent Integration

The Spend Governor integrates with Amazon Bedrock Agents as a tool that agents can invoke to pay for premium API access.

### Integration Steps

1. **Deploy infrastructure** (see [Infrastructure Deployment](#infrastructure-deployment))

2. **Get the Lambda ARN**:
   ```bash
   cd infrastructure
   terraform output lambda_function_arn
   ```

3. **Configure the Bedrock Agent**:
   - Open the Amazon Bedrock console → your agent → Action Groups
   - Create a new action group:
     - Name: `PaymentGovernor`
     - Description: `Execute payments for premium API access`
     - Action group type: `Define with API schemas`
     - API schema: Upload `infrastructure/bedrock_agent_action_schema.json`
     - Lambda function: Select the deployed Spend Governor Lambda

4. **Authorize the agent**:
   ```hcl
   # In terraform.tfvars
   allowed_bedrock_agent_arns = [
     "arn:aws:bedrock:us-east-1:123456789012:agent/YOUR_AGENT_ID"
   ]
   ```
   Then `terraform apply`.

5. **Test in the Bedrock console**:
   ```
   User: Access the premium API at https://api.example.com/premium/data
   Agent: I'll execute the payment for you.
   [Invokes executePayment tool]
   Agent: Successfully paid 0.10 USDC and retrieved the data.
   ```

### Action Schema

The `executePayment` operation accepts:

- `target_url` (string, required): API endpoint requiring payment
- `max_payment_amount` (number, required): Maximum willing to pay in USDC

And returns: `success`, `transaction_hash`, `amount_paid`, `api_response`, or `error`.

## Running the Demo

This walks through the complete end-to-end flow — from deploying infrastructure to seeing a real blockchain transaction.

### Step 1: Deploy Infrastructure

```bash
cd infrastructure
cp terraform.tfvars.example terraform.tfvars
# Edit terraform.tfvars with your alarm_email and allowed_urls
terraform init && terraform plan && terraform apply
```

### Step 2: Configure the Wallet

```bash
SECRET_NAME=$(terraform output -raw wallet_secret_name)
aws secretsmanager put-secret-value \
  --secret-id $SECRET_NAME \
  --secret-string '{"wallet_private_key":"0x...","wallet_address":"0x..."}'
```

Fund the wallet with Sepolia ETH and USDC using the faucet links in [Prerequisites](#demo-wallet-addresses-ethereum-sepolia-testnet).

### Step 3: Add Weather API to Allowlist

```bash
ALLOWLIST_TABLE=$(terraform output -raw allowlist_table_name)
WEATHER_URL=$(terraform output -raw weather_api_url)

aws dynamodb put-item \
  --table-name $ALLOWLIST_TABLE \
  --item '{
    "url_pattern": {"S": "'${WEATHER_URL%/weather}/*'"},
    "added_by": {"S": "admin"},
    "added_at": {"N": "'$(date +%s)'"},
    "description": {"S": "Demo Weather API"}
  }'
```

### Step 4: Retrieve API Keys

```bash
# Payment Governor API key
PG_KEY=$(aws apigateway get-api-key \
  --api-key $(terraform output -raw payment_governor_api_key_id) \
  --include-value --query 'value' --output text)

# Weather API key
WEATHER_KEY=$(aws apigateway get-api-key \
  --api-key $(terraform output -raw weather_api_key_id) \
  --include-value --query 'value' --output text)

echo "Payment Governor API Key: $PG_KEY"
echo "Weather API Key: $WEATHER_KEY"
```

### Step 5: Configure and Run Frontend

```bash
cd ../frontend
npm install
cp .env.local.example .env.local
```

Edit `.env.local` with the values from steps above:

```bash
NEXT_PUBLIC_WEATHER_API_URL=<weather_api_url from terraform output>
PAYMENT_GOVERNOR_API_URL=<payment_governor_api_url from terraform output>
PAYMENT_GOVERNOR_API_KEY=<PG_KEY from step 4>
AWS_REGION=us-east-1
```

```bash
npm run dev
```

### Step 6: Run the Flow

1. Open http://localhost:3000
2. Select **Real Blockchain** mode
3. Enter a city name and click **Request Weather**
4. Watch the step-by-step flow: request → 402 → governance checks → payment → confirmation → data delivery
5. Click the Etherscan link to verify the transaction on Sepolia: https://sepolia.etherscan.io/

## Monitoring and Operations

### CloudWatch Logs

```bash
LOG_GROUP=$(cd infrastructure && terraform output -raw log_group_name)

# Tail logs in real-time
aws logs tail $LOG_GROUP --follow

# Query for errors
aws logs filter-log-events \
  --log-group-name $LOG_GROUP \
  --filter-pattern "ERROR"
```

### CloudWatch Metrics

The system emits custom metrics to the `PaymentGovernor` namespace:

- `PaymentSuccess` — Successful payment count
- `PaymentFailure` — Failed payment count
- `PaymentLatency` — Payment execution time (ms)
- `BudgetUtilization` — Percentage of daily budget used

### CloudWatch Alarms

Alarms are created automatically for:

1. **Budget Exhaustion** — Agent reaches daily limit
2. **Critical Errors** — Secrets Manager or DynamoDB unavailable
3. **Payment Failure Rate** — High percentage of failed payments
4. **Lambda Errors** — Function errors or timeouts

Subscribe to alarm notifications:

```bash
TOPIC_ARN=$(cd infrastructure && terraform output -raw alarm_topic_arn)
aws sns subscribe \
  --topic-arn $TOPIC_ARN \
  --protocol email \
  --notification-endpoint ops-team@example.com
```

### Audit Trail

Query the spend ledger:

```bash
LEDGER_TABLE=$(cd infrastructure && terraform output -raw ledger_table_name)

aws dynamodb scan \
  --table-name $LEDGER_TABLE \
  --filter-expression "#ts > :timestamp" \
  --expression-attribute-names '{"#ts":"timestamp"}' \
  --expression-attribute-values '{":timestamp":{"N":"'$(date -v-24H +%s)'"}}'
```

### Budget Monitoring

```bash
BUDGET_TABLE=$(cd infrastructure && terraform output -raw budget_table_name)

aws dynamodb get-item \
  --table-name $BUDGET_TABLE \
  --key '{
    "agent_id": {"S": "YOUR_AGENT_ID"},
    "date": {"S": "'$(date +%Y-%m-%d)'"}
  }'
```

## Security

### Key Management

- **Storage**: Private keys in AWS Secrets Manager with KMS encryption at rest
- **Access**: Just-in-time retrieval only during payment execution
- **Rotation**: Automatic rotation supported via Secrets Manager rotation Lambda
- **Exposure**: Keys never logged or cached beyond transaction scope

### Access Control

- **IAM**: Least-privilege policies for all Lambda functions
- **Agent Authorization**: Only authorized Bedrock Agent ARNs can invoke the Spend Governor
- **URL Allowlist**: Prevents prompt injection by restricting payment destinations
- **Budget Limits**: Atomic daily per-agent limits prevent runaway spending
- **API Keys**: API Gateway endpoints require API key authentication

### Audit and Compliance

- **Immutable audit trail**: All payment attempts logged to DynamoDB
- **90-day retention**: Spend ledger TTL (configurable)
- **Structured logging**: JSON logs to CloudWatch
- **Complete traceability**: Transaction ID, agent ID, amount, timestamp, policy evaluation results

### Threat Mitigations

| Threat | Mitigation |
|--------|------------|
| Prompt Injection | URL allowlist validation before payment |
| Key Exfiltration | Just-in-time key retrieval, no caching, KMS encryption |
| Runaway Spending | Atomic budget limits with daily reset |
| Replay Attacks | Unique nonces stored in spend ledger |
| Unauthorized Access | Agent ARN validation, IAM policies, API key auth |
| Data Tampering | Immutable DynamoDB records, CloudWatch logs |

For the full threat model, see [THREAT_MODEL.md](THREAT_MODEL.md).

## Troubleshooting

### Payment Rejected: URL Not Allowed

**Symptom**: Payments fail with `URL_NOT_ALLOWED` error.

**Cause**: Target URL not in the allowlist, or allowlist is empty.

```bash
# Check the allowlist
ALLOWLIST_TABLE=$(cd infrastructure && terraform output -raw allowlist_table_name)
aws dynamodb scan --table-name $ALLOWLIST_TABLE

# Add a URL pattern
aws dynamodb put-item \
  --table-name $ALLOWLIST_TABLE \
  --item '{
    "url_pattern": {"S": "https://api.example.com/*"},
    "added_by": {"S": "admin"},
    "added_at": {"N": "'$(date +%s)'"},
    "description": {"S": "Example API"}
  }'
```

### Payment Rejected: Budget Exceeded

**Symptom**: Payments fail with `BUDGET_EXCEEDED` error.

**Cause**: Agent has reached the daily spending limit.

```bash
# Check current budget usage
BUDGET_TABLE=$(cd infrastructure && terraform output -raw budget_table_name)
aws dynamodb get-item \
  --table-name $BUDGET_TABLE \
  --key '{
    "agent_id": {"S": "YOUR_AGENT_ID"},
    "date": {"S": "'$(date +%Y-%m-%d)'"}
  }'

# To increase the limit, update terraform.tfvars:
# daily_budget_limit = 200.0
# Then: terraform apply
```

### Payment Failed: Secrets Manager Error

**Symptom**: Payments fail with `SECRETS_MANAGER_UNAVAILABLE` error.

**Cause**: Wallet secret not configured or IAM permissions missing.

```bash
# Check secret exists
SECRET_NAME=$(cd infrastructure && terraform output -raw wallet_secret_name)
aws secretsmanager describe-secret --secret-id $SECRET_NAME

# Set the secret value
aws secretsmanager put-secret-value \
  --secret-id $SECRET_NAME \
  --secret-string '{"wallet_private_key":"0x...","wallet_address":"0x..."}'
```

### Transaction Timeout

**Symptom**: Payments fail with `TRANSACTION_TIMEOUT` error.

**Cause**: Network congestion or RPC endpoint issues.

**Solutions**:
1. Check RPC endpoint status
2. Verify wallet has sufficient ETH for gas fees
3. Try an alternative RPC endpoint
4. For Sepolia: confirmations can take 15–30 seconds — the frontend waits automatically

### Unauthorized Agent

**Symptom**: Invocation fails with `UNAUTHORIZED_AGENT` error.

**Cause**: Agent ARN not in the authorized list.

```bash
# Add the agent ARN to terraform.tfvars:
# allowed_bedrock_agent_arns = ["arn:aws:bedrock:us-east-1:123456789012:agent/YOUR_AGENT_ID"]
# Then: terraform apply
```

### Frontend: "Payment Governor API not configured"

**Symptom**: Frontend returns 500 error when clicking "Request Weather" in Real Blockchain mode.

**Cause**: `.env.local` is missing or has empty values.

**Solution**: Ensure `PAYMENT_GOVERNOR_API_URL` and `PAYMENT_GOVERNOR_API_KEY` are set in `frontend/.env.local`. See [Frontend Setup](#frontend-setup).

### Debug Logging

```bash
# Enable debug logging on the Lambda
FUNCTION_NAME=$(cd infrastructure && terraform output -raw lambda_function_name)
aws lambda update-function-configuration \
  --function-name $FUNCTION_NAME \
  --environment "Variables={LOG_LEVEL=DEBUG}"

# Tail the logs
LOG_GROUP=$(cd infrastructure && terraform output -raw log_group_name)
aws logs tail $LOG_GROUP --follow
```

## Further Reading

- **Blog post**: "When AI Agents Need a Credit Card: Building Governance on AWS"
- **x402 Protocol**: [x402.org](https://x402.org) | [x402 V2 Launch](https://x402.org/writing/x402-v2-launch) | [Ecosystem](https://x402.org/ecosystem)
- **AWS Bedrock**: [docs.aws.amazon.com/bedrock/](https://docs.aws.amazon.com/bedrock/)
- **AWS Security**: [docs.aws.amazon.com/security/](https://docs.aws.amazon.com/security/)

## Built with Kiro

This project was developed using [Kiro](https://kiro.dev), an AI-powered IDE. The entire codebase — backend Lambda functions, frontend Next.js app, Terraform infrastructure, tests, and this README — was built through Kiro's vibe coding mode (interactive chat-based development) without formal specs. Kiro's steering rules guided development conventions for Python, Node.js/TypeScript, Terraform, and security best practices throughout the process.

## Disclaimer

This repository demonstrates architectural patterns for governed agentic payments. It is not intended for production payment processing. Production deployments must comply with:

- PCI DSS requirements
- Payment network regulations
- Strong Customer Authentication (PSD2)
- Regional financial services regulations

The sample implementation uses testnet tokens with no real monetary value. Always consult with compliance and security teams before deploying payment infrastructure to production.

## License

This project is licensed under the MIT-0 License. See the [LICENSE](LICENSE) file.
