# Migration: in-app HTTP 402 → Native CloudFront + WAF x402 (Weather API seller)

## Why
AWS now monetizes AI traffic natively in CloudFront + WAF. The seller no longer needs
to emit 402 + verify payment proofs in application code.

## Scope
Only the **Weather API** (the seller origin) is migrated. The **Payment Governor API**
is the payer/spend-governor side and is intentionally untouched.

## Before
`mock-api/app.py` returned HTTP 402 with `X-Payment-*` headers when `X-Payment-Proof`
was absent, and served weather data on retry. Flat price 0.01 USDC.

## After
- A CloudFront distribution (`infrastructure/cloudfront_waf.tf`) fronts the Weather API.
- A CLOUDFRONT-scoped WAF WebACL applies Bot Control v6 (detect), human-allow, and free
  discovery (`/health`, `/docs`, `/.well-known/*`).
- The mock seller no longer emits 402 — WAF gates payment.

## Parking lot
The WAF `Monetize` action + WebACL `MonetizationConfig` (base 0.01 USDC × 1 on
`/weather`, payee `weather_api_recipient_address`, BASE_SEPOLIA, TEST mode) are an AWS
WAF **preview** capability the Terraform AWS provider does not yet model. They are
captured as a commented HCL block in `cloudfront_waf.tf`. **Waiting for final
validation once the provider/CFN support is out — currently parking lot.** Provider
support tracked separately: https://github.com/hashicorp/terraform-provider-aws/issues/48418 .
