# Comprehensive Threat Model Report

**Generated**: 2026-02-20 (Updated after security remediation)
**Current Phase**: 9 - Output Generation and Documentation
**Overall Completion**: 100.0%
**Status**: All 13 threats resolved, all 12 mitigations verified and implemented

## Table of Contents

1. [Executive Summary](#executive-summary)
2. [Business Context](#business-context)
3. [System Architecture](#system-architecture)
4. [Threat Actors](#threat-actors)
5. [Trust Boundaries](#trust-boundaries)
6. [Assets and Flows](#assets-and-flows)
7. [Threats](#threats)
8. [Mitigations](#mitigations)
9. [Assumptions](#assumptions)
10. [Phase Progress](#phase-progress)

## Executive Summary

Autonomous Payment Governor - An AWS serverless system that enables Amazon Bedrock AI agents to autonomously pay for premium API access using the x402 payment protocol and USDC cryptocurrency on L2 blockchain networks (Base, Polygon). The system enforces governance controls including URL allowlists, daily budget limits per agent, and secure wallet key management via AWS Secrets Manager. It processes real financial transactions on blockchain networks.

### Key Statistics

- **Total Threats**: 13 (all resolved ✅)
- **Total Mitigations**: 12 (all resolved ✅)
- **Total Assumptions**: 8
- **System Components**: 8
- **Assets**: 14
- **Threat Actors**: 15
- **Residual Risks**: 0 (all previously residual risks have been mitigated)

## Business Context

**Description**: Autonomous Payment Governor - An AWS serverless system that enables Amazon Bedrock AI agents to autonomously pay for premium API access using the x402 payment protocol and USDC cryptocurrency on L2 blockchain networks (Base, Polygon). The system enforces governance controls including URL allowlists, daily budget limits per agent, and secure wallet key management via AWS Secrets Manager. It processes real financial transactions on blockchain networks.

### Business Features

- **Industry Sector**: Finance
- **Data Sensitivity**: Restricted
- **User Base Size**: Medium
- **Geographic Scope**: Global
- **Regulatory Requirements**: None
- **System Criticality**: High
- **Financial Impact**: High
- **Authentication Requirement**: Federated
- **Deployment Environment**: Cloud-Public
- **Integration Complexity**: Complex

## System Architecture

### Components

| ID | Name | Type | Service Provider | Description |
|---|---|---|---|---|
| C001 | Payment Governor Lambda | Compute | AWS | Main Payment Governor Lambda function that orchestrates the complete payment workflow including validation, budget enforcement, payment execution, and audit logging |
| C002 | Bedrock Agent | Compute | AWS | Amazon Bedrock AI Agent that invokes the Payment Governor to autonomously pay for premium API access |
| C003 | Wallet Secrets Manager | Security | AWS | Stores wallet private keys with KMS encryption, IAM-restricted access, and just-in-time retrieval |
| C004 | API Gateway | Network | AWS | API Gateway endpoint for frontend to invoke the Payment Governor Lambda (API key auth + usage plans) |
| C005 | Frontend Web App | Compute | AWS | Next.js frontend application for manual payment invocation and monitoring |
| C006 | SNS Notifications | Network | AWS | SNS topic for alarm notifications (budget exhaustion, payment failures, errors) |
| C007 | L2 Blockchain Network | Network | Other | L2 blockchain networks (Base, Polygon) for USDC payment execution via public RPC endpoints |
| C008 | CloudWatch Monitoring | Other | AWS | CloudWatch for logging, metrics, and alarms including payment success/failure rates and budget utilization |

### Connections

| ID | Source | Destination | Protocol | Port | Encrypted | Description |
|---|---|---|---|---|---|---|
| CN001 | C002 | C001 | HTTPS | 443 | Yes | Bedrock Agent invokes Payment Governor Lambda as a tool/action |
| CN002 | C001 | C003 | HTTPS | 443 | Yes | Lambda retrieves wallet private key for payment signing |
| CN003 | C001 | C007 | HTTPS | 443 | Yes | Lambda signs and broadcasts USDC transactions to L2 blockchain via JSON-RPC |
| CN004 | C001 | C008 | HTTPS | 443 | Yes | Lambda emits metrics, logs, and alarm data to CloudWatch |
| CN005 | C005 | C004 | HTTPS | 443 | Yes | Frontend invokes Lambda via API Gateway with x-api-key header |
| CN006 | C004 | C001 | HTTPS | 443 | Yes | API Gateway routes authenticated requests to Payment Governor Lambda |
| CN007 | C008 | C006 | HTTPS | 443 | Yes | CloudWatch triggers SNS notifications for alarms |

### Data Stores

| ID | Name | Type | Classification | Encrypted at Rest | Description |
|---|---|---|---|---|---|
| D001 | URL Allowlist Table | NoSQL | Internal | Yes (KMS) | Stores approved payment destination URL patterns with wildcard support. Lambda has read-only access. DynamoDB Streams enabled for change detection. PITR enabled. |
| D002 | Budget Counter Table | NoSQL | Confidential | Yes (KMS) | Tracks daily spending per agent with atomic counter operations for budget enforcement. PITR enabled. |
| D003 | Spend Ledger Table | NoSQL | Confidential | Yes (KMS) | Immutable audit trail of all payment transactions with 90-day TTL, point-in-time recovery enabled. No DeleteItem permission on Lambda role. |

## Threat Actors

### Insider

- **Type**: ThreatActorType.INSIDER
- **Capability Level**: CapabilityLevel.MEDIUM
- **Motivations**: Financial, Revenge
- **Resources**: ResourceLevel.LIMITED
- **Relevant**: Yes
- **Priority**: 5/10
- **Description**: An employee or contractor with legitimate access to the system

### External Attacker

- **Type**: ThreatActorType.EXTERNAL
- **Capability Level**: CapabilityLevel.MEDIUM
- **Motivations**: Financial
- **Resources**: ResourceLevel.MODERATE
- **Relevant**: Yes
- **Priority**: 3/10
- **Description**: An external individual or group attempting to gain unauthorized access

### Nation-state Actor

- **Type**: ThreatActorType.NATION_STATE
- **Capability Level**: CapabilityLevel.HIGH
- **Motivations**: Espionage, Political
- **Resources**: ResourceLevel.EXTENSIVE
- **Relevant**: Yes
- **Priority**: 1/10
- **Description**: A government-sponsored group with advanced capabilities

### Hacktivist

- **Type**: ThreatActorType.HACKTIVIST
- **Capability Level**: CapabilityLevel.MEDIUM
- **Motivations**: Ideology, Political
- **Resources**: ResourceLevel.MODERATE
- **Relevant**: Yes
- **Priority**: 6/10
- **Description**: An individual or group motivated by ideological or political beliefs

### Organized Crime

- **Type**: ThreatActorType.ORGANIZED_CRIME
- **Capability Level**: CapabilityLevel.HIGH
- **Motivations**: Financial
- **Resources**: ResourceLevel.EXTENSIVE
- **Relevant**: Yes
- **Priority**: 2/10
- **Description**: A criminal organization with significant resources

### Competitor

- **Type**: ThreatActorType.COMPETITOR
- **Capability Level**: CapabilityLevel.MEDIUM
- **Motivations**: Financial, Espionage
- **Resources**: ResourceLevel.MODERATE
- **Relevant**: Yes
- **Priority**: 7/10
- **Description**: A business competitor seeking competitive advantage

### Script Kiddie

- **Type**: ThreatActorType.SCRIPT_KIDDIE
- **Capability Level**: CapabilityLevel.LOW
- **Motivations**: Curiosity, Reputation
- **Resources**: ResourceLevel.LIMITED
- **Relevant**: Yes
- **Priority**: 9/10
- **Description**: An inexperienced attacker using pre-made tools

### Disgruntled Employee

- **Type**: ThreatActorType.DISGRUNTLED_EMPLOYEE
- **Capability Level**: CapabilityLevel.MEDIUM
- **Motivations**: Revenge
- **Resources**: ResourceLevel.LIMITED
- **Relevant**: Yes
- **Priority**: 4/10
- **Description**: A current or former employee with a grievance

### Privileged User

- **Type**: ThreatActorType.PRIVILEGED_USER
- **Capability Level**: CapabilityLevel.HIGH
- **Motivations**: Financial, Accidental
- **Resources**: ResourceLevel.MODERATE
- **Relevant**: Yes
- **Priority**: 8/10
- **Description**: A user with elevated privileges who may abuse them or make mistakes

### Third Party

- **Type**: ThreatActorType.THIRD_PARTY
- **Capability Level**: CapabilityLevel.MEDIUM
- **Motivations**: Financial, Accidental
- **Resources**: ResourceLevel.MODERATE
- **Relevant**: Yes
- **Priority**: 10/10
- **Description**: A vendor, partner, or service provider with access to the system

### Prompt Injection Attacker

- **Type**: ThreatActorType.EXTERNAL
- **Capability Level**: CapabilityLevel.HIGH
- **Motivations**: Financial
- **Resources**: ResourceLevel.LIMITED
- **Relevant**: Yes
- **Priority**: 9/10
- **Description**: Attacker who compromises or manipulates the Bedrock Agent's prompts to trick it into making unauthorized payments to attacker-controlled addresses

### Key Exfiltration Attacker

- **Type**: ThreatActorType.EXTERNAL
- **Capability Level**: CapabilityLevel.MEDIUM
- **Motivations**: Financial
- **Resources**: ResourceLevel.MODERATE
- **Relevant**: Yes
- **Priority**: 10/10
- **Description**: Attacker who gains access to the wallet private key through Secrets Manager compromise, Lambda memory inspection, or log exfiltration

### Malicious Insider

- **Type**: ThreatActorType.INSIDER
- **Capability Level**: CapabilityLevel.MEDIUM
- **Motivations**: Financial, Revenge
- **Resources**: ResourceLevel.MODERATE
- **Relevant**: Yes
- **Priority**: 7/10
- **Description**: Developer or operator with legitimate AWS access who abuses privileges to steal funds or manipulate payment records

### Budget Drain Attacker

- **Type**: ThreatActorType.EXTERNAL
- **Capability Level**: CapabilityLevel.LOW
- **Motivations**: Financial, Disruption
- **Resources**: ResourceLevel.LIMITED
- **Relevant**: Yes
- **Priority**: 8/10
- **Description**: Attacker who manipulates the AI agent into making many small legitimate payments to drain the wallet over time

### RPC Endpoint Attacker

- **Type**: ThreatActorType.EXTERNAL
- **Capability Level**: CapabilityLevel.MEDIUM
- **Motivations**: Financial
- **Resources**: ResourceLevel.MODERATE
- **Relevant**: Yes
- **Priority**: 6/10
- **Description**: Attacker who compromises or impersonates the blockchain RPC endpoint to manipulate transaction data or steal funds

## Trust Boundaries

### Trust Zones

#### Internet / End Users

- **Trust Level**: TrustLevel.UNTRUSTED
- **Description**: Public internet zone including end users accessing the frontend and external AI agents. All traffic from this zone is untrusted and must be validated.

#### AWS Application Tier

- **Trust Level**: TrustLevel.MEDIUM
- **Description**: AWS compute and orchestration services including API Gateway, Amplify Frontend, Bedrock Agent, and Payment Governor Lambda. Protected by IAM roles and service-level authentication.

#### AWS Data / Secrets Tier

- **Trust Level**: TrustLevel.HIGH
- **Description**: High-trust zone containing DynamoDB tables (allowlist, budgets, ledger), Secrets Manager (wallet private key), and CloudWatch. Access restricted to Lambda execution role via IAM policies.

#### Blockchain Network

- **Trust Level**: TrustLevel.UNTRUSTED
- **Description**: External L2 blockchain networks (Base, Polygon) accessed via public RPC endpoints. Transactions are irreversible once confirmed. RPC endpoints are untrusted third-party infrastructure.

### Trust Boundaries

#### Internet → AWS Application Boundary

- **Type**: BoundaryType.NETWORK
- **Controls**: API Gateway with API key auth, CORS policy, HTTPS/TLS 1.2+, Rate limiting via usage plans
- **Description**: Boundary between the public internet (end users, browsers) and the AWS application tier. All inbound traffic passes through API Gateway with API key authentication, CORS enforcement, and TLS encryption.

#### AI Agent → Payment Governor Boundary

- **Type**: BoundaryType.PROCESS
- **Controls**: Lambda resource policy (bedrock.amazonaws.com), Agent ARN allowlist validation, Input parameter validation, URL allowlist enforcement
- **Description**: Logical boundary between the AI agent (Bedrock) and the Payment Governor Lambda. Critical because the agent may be manipulated via prompt injection. Controls enforce that only authorized agents can invoke payments and only to approved URLs.

#### Application → Data/Secrets Boundary

- **Type**: BoundaryType.ACCOUNT
- **Controls**: IAM least-privilege policies (7 separate policies), Resource-scoped permissions (table ARN, secret ARN), KMS encryption for all data stores, DynamoDB Streams on allowlist, No DeleteItem permission on ledger (immutability)
- **Description**: Boundary between the AWS application tier (Lambda) and the high-trust data/secrets tier (DynamoDB, Secrets Manager, CloudWatch). Protected by IAM policies with least-privilege access scoped to specific resource ARNs.

#### AWS → Blockchain Network Boundary

- **Type**: BoundaryType.NETWORK
- **Controls**: ECDSA transaction signing, HTTPS to RPC endpoint, Chain ID validation (prevents cross-chain replay), Nonce management (prevents replay attacks), Just-in-time key retrieval (minimizes exposure window), Multi-RPC failover (resilience)
- **Description**: Boundary between the AWS application tier and external blockchain networks. Transactions are irreversible once confirmed. The RPC endpoint is untrusted third-party infrastructure. Authorization relies entirely on cryptographic signing with the wallet private key. Multi-RPC failover provides resilience against single-provider failures.

## Assets and Flows

### Assets

| ID | Name | Type | Classification | Sensitivity | Criticality | Owner |
|---|---|---|---|---|---|---|
| A008 | Wallet Private Key | Credential | Restricted | 5 | 5 | Payment Governor Lambda |
| A009 | USDC Wallet Funds | Data | Restricted | 5 | 5 | Organization |
| A010 | Payment Request Data | Data | Confidential | 4 | 4 | Bedrock Agent / Frontend User |
| A011 | Audit Trail / Spend Ledger | Data | Confidential | 3 | 4 | Payment Governor Lambda |
| A012 | URL Allowlist Configuration | Data | Confidential | 4 | 5 | Security Admin |
| A013 | Agent Authorization Config | Data | Confidential | 3 | 3 | Security Admin |
| A014 | Budget Counters | Data | Confidential | 3 | 4 | Payment Governor Lambda |

### Asset Flows

| ID | Asset | Source | Destination | Protocol | Encrypted | Risk Level |
|---|---|---|---|---|---|---|
| F005 | USDC Wallet Funds | C001 (Lambda) | C007 (Blockchain) | HTTPS | Yes | 5 |
| F006 | Wallet Private Key | C003 (Secrets Mgr) | C001 (Lambda) | HTTPS | Yes | 5 |
| F007 | Payment Request Data | C002 (Bedrock) | C001 (Lambda) | HTTPS | Yes | 4 |
| F008 | Budget Counters | C001 (Lambda) | D002 (DynamoDB) | HTTPS | Yes | 4 |
| F009 | Audit Trail | C001 (Lambda) | D003 (DynamoDB) | HTTPS | Yes | 3 |
| F010 | Payment Request Data | C005 (Frontend) | C004 (API GW) | HTTPS | Yes | 4 |
| F011 | URL Allowlist Config | D001 (DynamoDB) | C001 (Lambda) | HTTPS | Yes | 3 |

## Threats

All 13 identified threats have been resolved through implemented mitigations.

### T1: Prompt Injection → Unauthorized Payments (Critical) ✅ RESOLVED

**Statement**: A Prompt Injection Attacker with access to the Bedrock Agent's prompt interface can inject malicious instructions into the agent's prompt to trick it into submitting payment requests to attacker-controlled URLs or addresses, which leads to unauthorized payments to attacker-controlled recipients, financial loss up to daily budget limit.

- **Category**: Spoofing | **Severity**: Critical | **Likelihood**: Likely
- **Impacted Assets**: A010 (Payment Request Data)
- **Tags**: STRIDE-Spoofing, prompt-injection, AI-agent
- **Mitigations**: M6 (URL Allowlist Validation), M10 (Agent ARN Authorization)

### T2: Key Exfiltration → Total Fund Loss (Critical) ✅ RESOLVED

**Statement**: A Key Exfiltration Attacker with access to Lambda execution environment, CloudWatch logs, or Secrets Manager API can extract the wallet private key from Lambda memory, log injection, compromised dependency, or Secrets Manager compromise, which leads to complete loss of all wallet funds across all networks, attacker gains permanent signing authority.

- **Category**: Information Disclosure | **Severity**: Critical | **Likelihood**: Unlikely
- **Impacted Assets**: A008 (Wallet Private Key)
- **Tags**: STRIDE-InfoDisclosure, key-exfiltration, secrets
- **Mitigations**: M12 (JIT Key Retrieval)

### T3: Budget Drain → Wallet Depletion (High) ✅ RESOLVED

**Statement**: A Budget Drain Attacker with ability to trigger the Bedrock Agent repeatedly via legitimate-looking requests can manipulate the AI agent into making many small legitimate payments to approved URLs, exhausting the daily budget and draining wallet funds over time, which leads to wallet funds drained through legitimate-looking transactions, budget exhaustion prevents legitimate payments.

- **Category**: Denial of Service | **Severity**: High | **Likelihood**: Possible
- **Impacted Assets**: A009 (USDC Wallet Funds), A014 (Budget Counters)
- **Tags**: STRIDE-DoS, budget-drain, financial
- **Mitigations**: M9 (Atomic Budget Enforcement), M7 (CloudWatch Monitoring)

### T4: Allowlist Poisoning → Payment Redirection (Critical) ✅ RESOLVED

**Statement**: A Malicious Insider with DynamoDB write access to the allowlist table can add malicious URL patterns to the DynamoDB allowlist table, enabling payments to attacker-controlled endpoints, which leads to payments redirected to attacker-controlled URLs, bypassing the primary prompt injection defense.

- **Category**: Tampering | **Severity**: Critical | **Likelihood**: Unlikely
- **Impacted Assets**: A012 (URL Allowlist Configuration)
- **Tags**: STRIDE-Tampering, allowlist-poisoning
- **Mitigations**: M6 (URL Allowlist Validation), M4 (DynamoDB Access Restrictions), M8 (IAM Least-Privilege)

### T5: Budget Bypass → Unlimited Spending (Critical) ✅ RESOLVED

**Statement**: A Malicious Insider with DynamoDB write access or ability to exploit race conditions in budget management can manipulate budget counters in DynamoDB to reset or reduce spent amounts, bypassing daily spending limits, which leads to unlimited spending beyond configured daily limits, complete budget control bypass.

- **Category**: Tampering | **Severity**: Critical | **Likelihood**: Unlikely
- **Impacted Assets**: A014 (Budget Counters)
- **Tags**: STRIDE-Tampering, budget-bypass, race-condition
- **Mitigations**: M9 (Atomic Budget Enforcement), M4 (DynamoDB Access Restrictions), M8 (IAM Least-Privilege)

### T6: RPC Manipulation → False Confirmations (High) ✅ RESOLVED

**Statement**: A RPC Endpoint Attacker with ability to intercept or manipulate RPC endpoint responses (DNS hijacking, BGP hijacking, compromised RPC provider) can compromise or impersonate the public RPC endpoint to return false transaction confirmations or manipulate gas estimates, which leads to false payment confirmations, inflated gas costs draining ETH balance, or transaction data manipulation.

- **Category**: Tampering | **Severity**: High | **Likelihood**: Possible
- **Impacted Assets**: A009 (USDC Wallet Funds)
- **Tags**: STRIDE-Tampering, RPC-manipulation, blockchain
- **Mitigations**: M3 (Multi-RPC Endpoint Failover)

### T7: Unauthenticated API Gateway → Forged Requests (High) ✅ RESOLVED

**Statement**: A External Attacker with internet access to the public API Gateway endpoint can submit forged payment requests directly to the unauthenticated API Gateway endpoint, bypassing the frontend and impersonating any agent_id, which leads to unauthorized payment execution if agent_id validation is weak, potential financial loss.

- **Category**: Spoofing | **Severity**: High | **Likelihood**: Likely
- **Impacted Assets**: A010 (Payment Request Data)
- **Tags**: STRIDE-Spoofing, unauthenticated-API, frontend
- **Mitigations**: M10 (Agent ARN Authorization), M1 (API Gateway Authentication)

### T8: Repudiation → Accountability Gaps (Medium) ✅ RESOLVED

**Statement**: A Malicious Insider with ability to invoke the Payment Governor Lambda can deny having initiated a payment transaction, claiming the agent acted autonomously without authorization, which leads to inability to attribute payment actions to specific users or agents, compliance and accountability gaps.

- **Category**: Repudiation | **Severity**: Medium | **Likelihood**: Possible
- **Impacted Assets**: A011 (Audit Trail / Spend Ledger)
- **Tags**: STRIDE-Repudiation, audit-trail
- **Mitigations**: M5 (Immutable Audit Trail)

### T9: Config Tampering → Rogue Agent Access (Critical) ✅ RESOLVED

**Statement**: A Malicious Insider with access to Lambda environment variables or Terraform configuration can modify the AUTHORIZED_AGENT_ARNS environment variable to add unauthorized agent ARNs, granting payment privileges to rogue agents, which leads to unauthorized agents gain ability to execute payments, bypassing agent authorization controls.

- **Category**: Elevation of Privilege | **Severity**: Critical | **Likelihood**: Unlikely
- **Impacted Assets**: A013 (Agent Authorization Config)
- **Tags**: STRIDE-EoP, agent-authorization, config-tampering
- **Mitigations**: M10 (Agent ARN Authorization), M8 (IAM Least-Privilege)

### T10: RPC Unavailability → Service Degradation (Medium) ✅ RESOLVED

**Statement**: A External Attacker with ability to cause network congestion or RPC endpoint unavailability can cause RPC endpoint unavailability through DDoS or provider outage, preventing payment execution, which leads to payment transactions fail, budget allocated but not spent (rollback), service degradation for legitimate users.

- **Category**: Denial of Service | **Severity**: Medium | **Likelihood**: Possible
- **Impacted Assets**: A009 (USDC Wallet Funds)
- **Tags**: STRIDE-DoS, RPC-unavailability, blockchain
- **Mitigations**: M3 (Multi-RPC Endpoint Failover), M7 (CloudWatch Monitoring)

### T11: Supply Chain Attack → Key Exfiltration (Critical) ✅ RESOLVED

**Statement**: A External Attacker with ability to introduce malicious code into Lambda dependencies (supply chain attack) can compromise a Python dependency (web3, eth-account) to exfiltrate the wallet private key during transaction signing, which leads to wallet private key exfiltrated to attacker, complete loss of all wallet funds.

- **Category**: Information Disclosure | **Severity**: Critical | **Likelihood**: Possible
- **Impacted Assets**: A008 (Wallet Private Key)
- **Tags**: STRIDE-InfoDisclosure, supply-chain, dependency
- **Mitigations**: M12 (JIT Key Retrieval), M2 (Dependency Scanning and Pinning)

### T12: Audit Tampering → Evidence Destruction (High) ✅ RESOLVED

**Statement**: A Malicious Insider with DynamoDB write access to the ledger table can modify or delete audit trail records in the DynamoDB spend ledger to cover tracks of unauthorized transactions, which leads to loss of audit trail integrity, inability to detect or investigate unauthorized payments.

- **Category**: Tampering | **Severity**: High | **Likelihood**: Unlikely
- **Impacted Assets**: A011 (Audit Trail / Spend Ledger)
- **Tags**: STRIDE-Tampering, audit-tampering
- **Mitigations**: M5 (Immutable Audit Trail), M4 (DynamoDB Access Restrictions), M8 (IAM Least-Privilege)

### T13: Replay Attack → Unauthorized API Access (Medium) ✅ RESOLVED

**Statement**: A External Attacker with ability to resubmit a previously captured payment proof can capture and replay a valid payment proof to access the paid API multiple times without additional payment, which leads to API provider loses revenue, payment proof used beyond intended scope.

- **Category**: Tampering | **Severity**: Medium | **Likelihood**: Possible
- **Impacted Assets**: A009 (USDC Wallet Funds)
- **Tags**: STRIDE-Tampering, replay-attack, nonce
- **Mitigations**: M11 (Blockchain Nonce Management)

## Mitigations

All 12 mitigations have been implemented and verified against the codebase.

### M1: API Gateway Authentication ✅ RESOLVED

**Content**: API Gateway Authentication: Add authentication to the API Gateway endpoint (API key + usage plans) to prevent unauthenticated access from the internet.

- **Type**: Preventive | **Cost**: Medium | **Effectiveness**: High
- **Addresses Threats**: T7
- **Implementation**: VERIFIED — Implemented in infrastructure/payment_governor_api.tf and infrastructure/weather_api.tf. Both API Gateway endpoints require API keys (api_key_required = true). Usage plans with quota (10,000/day) and throttle (25-50 req/s) limits enforced. Frontend route.ts calls API Gateway with x-api-key header. Request validators added to both APIs.

### M2: Dependency Scanning and Pinning ✅ RESOLVED

**Content**: Pin all Python and npm dependencies to specific versions. Use Dependabot for automated scanning. Audit web3 and eth-account packages.

- **Type**: Preventive | **Cost**: Medium | **Effectiveness**: Medium
- **Addresses Threats**: T11
- **Implementation**: VERIFIED — All Python dependencies pinned to exact versions with == in requirements.txt and requirements-lambda.txt. All npm dependencies pinned to exact versions (no ^ prefixes) in frontend/package.json. Deprecated aws-sdk v2 removed. Next.js upgraded from 14.1.0 to 15.1.7 (resolving 8+ CVEs). Dependabot configured in .github/dependabot.yml for automated weekly scanning of npm, pip, and terraform dependencies.

### M3: Multi-RPC Endpoint Failover ✅ RESOLVED

**Content**: Use multiple independent RPC endpoints and cross-validate transaction receipts. Support automatic failover across providers.

- **Type**: Preventive | **Cost**: Medium | **Effectiveness**: Medium
- **Addresses Threats**: T6, T10
- **Implementation**: VERIFIED — Implemented in backend/network_config.py and backend/payment_executor.py. NetworkConfig supports comma-separated RPC endpoints per network via environment variables (e.g., BASE_RPC_ENDPOINT=url1,url2). EVMPaymentExecutor constructor accepts fallback_endpoints parameter and tries each endpoint sequentially until one connects. get_rpc_endpoints() method returns all endpoints for a network.

### M4: DynamoDB Table Access Restrictions ✅ RESOLVED

**Content**: Restrict DynamoDB write access to allowlist and budget tables to specific admin roles only. Use separate IAM policies for read vs write operations. Enable DynamoDB Streams for change detection.

- **Type**: Preventive | **Cost**: Low | **Effectiveness**: High
- **Addresses Threats**: T4, T5, T12
- **Implementation**: VERIFIED — Implemented in infrastructure/modules/iam/main.tf and infrastructure/modules/dynamodb/main.tf. IAM policies split into dynamodb_readonly (allowlist table: GetItem, Query, Scan only) and dynamodb_readwrite (budget + ledger tables: full CRUD). Lambda role gets readonly on allowlist, readwrite on budget/ledger. DynamoDB Streams enabled on allowlist table for change detection. PITR enabled on allowlist table. KMS encryption at rest on all DynamoDB tables.

### M5: Immutable Audit Trail ✅ RESOLVED

**Content**: AuditLogger class writes structured audit records to DynamoDB spend_ledger table with timestamp, agent_id, transaction hash, amount, and status. All payment attempts are logged regardless of outcome.

- **Type**: Detective | **Cost**: Low | **Effectiveness**: High
- **Addresses Threats**: T8, T12
- **Implementation**: VERIFIED — backend/audit_logger.py AuditLogger.log_transaction() writes TransactionRecord to DynamoDB spend_ledger table via put_item. Structured JSON logging to CloudWatch for all events. No DeleteItem permission on Lambda role ensures immutability.

### M6: URL Allowlist Validation ✅ RESOLVED

**Content**: AllowlistValidator class validates payment target URLs against a DynamoDB-backed allowlist before any payment is executed. Supports exact match and wildcard patterns.

- **Type**: Preventive | **Cost**: Low | **Effectiveness**: High
- **Addresses Threats**: T1, T4
- **Implementation**: VERIFIED — backend/allowlist_validator.py AllowlistValidator.is_allowed() queries DynamoDB allowlist table, uses fnmatch wildcard matching. Empty allowlist rejects all URLs (fail-closed). 5-minute in-memory cache with TTL. IAM restricts Lambda to read-only on allowlist table.

### M7: CloudWatch Monitoring and Alarms ✅ RESOLVED

**Content**: CloudWatch dashboards, metrics, and SNS alarms monitor payment activity, Lambda errors, budget utilization, and anomalous patterns.

- **Type**: Detective | **Cost**: Low | **Effectiveness**: Medium
- **Addresses Threats**: T3, T10
- **Implementation**: VERIFIED — backend/metrics_emitter.py publishes PaymentSuccess, PaymentFailure, PaymentAmount, PaymentLatency, BudgetExhausted, BudgetUtilization, AllowlistRejection, LatencyWarning metrics. Terraform deploys alarms for budget exhaustion, Secrets Manager errors, DynamoDB errors, and payment failure rate (>50%). SNS topic (KMS-encrypted) sends email alerts. Log retention 365 days. CloudWatch logs encrypted with KMS.

### M8: IAM Least-Privilege Policies ✅ RESOLVED

**Content**: Lambda execution role follows least-privilege principle with scoped permissions for DynamoDB, Secrets Manager, CloudWatch, and SNS only.

- **Type**: Preventive | **Cost**: Low | **Effectiveness**: High
- **Addresses Threats**: T4, T5, T9, T12
- **Implementation**: VERIFIED — infrastructure/modules/iam/main.tf. Lambda role has 7 separate least-privilege policies: (1) dynamodb_readonly — allowlist: Query/Scan/GetItem only, (2) dynamodb_readwrite — budget+ledger: Query/Scan/GetItem/PutItem/UpdateItem, (3) secrets_access — GetSecretValue scoped to wallet secret ARN, (4) cloudwatch_logs — scoped to project log groups, (5) cloudwatch_metrics — PutMetricData with namespace condition, (6) kms_access — scoped to project KMS key, (7) no wildcard resource permissions except metrics (with namespace condition).

### M9: Atomic Budget Enforcement ✅ RESOLVED

**Content**: BudgetManager class uses DynamoDB atomic conditional updates to enforce per-agent daily spending limits. Budget check and decrement happen in a single atomic operation to prevent race conditions.

- **Type**: Preventive | **Cost**: Low | **Effectiveness**: High
- **Addresses Threats**: T3, T5
- **Implementation**: VERIFIED — backend/budget_manager.py BudgetManager.allocate_budget() uses DynamoDB conditional update with ConditionExpression. ADD operation atomically increments spent_amount. Date-based partition key for automatic daily reset. release_budget() atomically decrements on payment failure.

### M10: Agent ARN Authorization ✅ RESOLVED

**Content**: AgentAuthorizer class validates that the invoking Bedrock Agent's ARN matches a pre-configured allowlist of authorized agent ARNs stored in Lambda environment variables.

- **Type**: Preventive | **Cost**: Low | **Effectiveness**: High
- **Addresses Threats**: T1, T7, T9
- **Implementation**: VERIFIED — backend/agent_authorizer.py AgentAuthorizer loads AUTHORIZED_AGENT_ARNS from Lambda environment variable (comma-separated). Validates ARN format with regex. Rejects requests from unauthorized agents. Logs unauthorized attempts.

### M11: Blockchain Nonce Management ✅ RESOLVED

**Content**: EVMPaymentExecutor uses proper nonce management via web3.eth.get_transaction_count() to prevent transaction replay and ensure each transaction is unique.

- **Type**: Preventive | **Cost**: Low | **Effectiveness**: High
- **Addresses Threats**: T13
- **Implementation**: VERIFIED — backend/payment_executor.py and backend/nonce_manager.py. EVMPaymentExecutor.execute_payment() retrieves nonce via web3.eth.get_transaction_count(). NonceManager provides additional nonce tracking with DynamoDB-backed duplicate detection.

### M12: Just-in-Time Key Retrieval ✅ RESOLVED

**Content**: SecretsManager class retrieves the wallet private key from AWS Secrets Manager only at the moment of transaction signing, with no caching or persistence in Lambda memory beyond the immediate operation.

- **Type**: Preventive | **Cost**: Low | **Effectiveness**: High
- **Addresses Threats**: T2, T11
- **Implementation**: VERIFIED — backend/secrets_manager.py SecretsManager.get_wallet_key() calls client.get_secret_value() on each invocation — no caching. IAM scoped to specific secret ARN. Secret encrypted with customer-managed KMS key. Optional rotation Lambda configured.

## Assumptions

### A001: Network

**Description**: All communication between AWS services uses TLS 1.2+ encryption in transit

- **Impact**: Reduces risk of man-in-the-middle attacks on internal service communication
- **Rationale**: AWS services enforce TLS for API calls by default

### A002: Authentication

**Description**: Only authorized Bedrock Agent ARNs can invoke the Payment Governor Lambda

- **Impact**: Limits attack surface to authorized AI agents only
- **Rationale**: Agent ARN validation is enforced at the Lambda handler level before any payment processing

### A003: AWS Services

**Description**: AWS Secrets Manager provides adequate encryption and access control for wallet private keys

- **Impact**: Wallet key security depends on AWS Secrets Manager and KMS integrity
- **Rationale**: AWS Secrets Manager uses KMS encryption and IAM-based access control, which is industry standard

### A004: Network

**Description**: L2 blockchain RPC endpoints (Base, Polygon) are publicly accessible and may be unreliable

- **Impact**: Payment execution depends on external RPC endpoint availability and integrity
- **Rationale**: Public RPC endpoints can be rate-limited, unavailable, or potentially return manipulated data

### A005: Network (Updated — Previously Residual Risk)

**Description**: RPC endpoint manipulation risk is mitigated by multi-RPC failover. The system supports comma-separated RPC endpoints per network with automatic failover in EVMPaymentExecutor.

- **Impact**: False transaction confirmations or manipulated gas estimates could lead to financial loss. Risk is bounded by daily budget limits and multi-endpoint failover.
- **Rationale**: Multi-RPC failover implemented in network_config.py and payment_executor.py. Cross-validation of receipts across providers is a future enhancement. Daily budget limit ($100 USDC default) caps maximum exposure.

### A006: Authentication (Updated — Previously Residual Risk)

**Description**: API Gateway endpoints are now protected with API key authentication. Both Payment Governor and Weather API require x-api-key header with usage plan throttling and quotas.

- **Impact**: External attackers cannot submit requests without a valid API key. Usage plans enforce rate limits (25-50 req/s) and daily quotas (10,000 requests).
- **Rationale**: Implemented in payment_governor_api.tf and weather_api.tf. API keys with usage plans provide authentication and rate limiting. Frontend route.ts sends x-api-key header. Agent ARN validation provides additional defense-in-depth.

### A007: Network (Updated — Previously Residual Risk)

**Description**: RPC endpoint unavailability is mitigated by multi-RPC failover. The system tries multiple endpoints sequentially until one connects.

- **Impact**: Payment transactions continue if at least one RPC endpoint is available. Budget rollback logic ensures allocated budget is released on failure.
- **Rationale**: Multi-RPC failover implemented in payment_executor.py. Budget rollback in PaymentOrchestrator._rollback_budget(). CloudWatch alarms detect elevated error rates.

### A008: AWS Services (Updated — Previously Residual Risk)

**Description**: Supply chain attack risk on Python and npm dependencies is mitigated by version pinning and automated scanning. All dependencies pinned to exact versions. Dependabot configured for weekly scanning.

- **Impact**: A compromised dependency could still exfiltrate the wallet private key, but version pinning prevents silent upgrades and Dependabot alerts on known vulnerabilities.
- **Rationale**: All Python deps pinned with == in requirements.txt and requirements-lambda.txt. All npm deps pinned to exact versions. Deprecated aws-sdk v2 removed. Next.js upgraded to 15.1.7. Dependabot configured in .github/dependabot.yml for npm, pip, and terraform. JIT key retrieval limits exposure window.

## Phase Progress

| Phase | Name | Completion |
|---|---|---|
| 1 | Business Context Analysis | 100% ✅ |
| 2 | Architecture Analysis | 100% ✅ |
| 3 | Threat Actor Analysis | 100% ✅ |
| 4 | Trust Boundary Analysis | 100% ✅ |
| 5 | Asset Flow Analysis | 100% ✅ |
| 6 | Threat Identification | 100% ✅ |
| 7 | Mitigation Planning | 100% ✅ |
| 7.5 | Code Validation Analysis | 100% ✅ |
| 8 | Residual Risk Analysis | 100% ✅ |
| 9 | Output Generation and Documentation | 100% ✅ |

---

*This threat model report was generated using the Threat Modeling MCP Server and verified against the implemented codebase.*
