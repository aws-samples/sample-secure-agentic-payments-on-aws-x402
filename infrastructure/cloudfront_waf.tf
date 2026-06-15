# =============================================================================
# Native CloudFront + WAF x402 monetization for the Weather API (the SELLER).
#
# Replaces the in-app HTTP 402 payment flow in mock-api/app.py: CloudFront fronts
# the Weather API and AWS WAF charges per request natively. The payer-side Payment
# Governor API is intentionally NOT fronted here.
#
# NOTE: AWS WAF AI traffic monetization is GA, but the WAF `Monetize` rule action and
# WebACL `MonetizationConfig` are not yet modeled by the Terraform AWS provider
# (provider support is expected to follow shortly). The WebACL below is real (Bot
# Control + allow rules); the monetization block is a commented spec to add once the
# provider exposes the fields. Tracking: https://github.com/hashicorp/terraform-provider-aws/issues/48418 .
# =============================================================================

# CLOUDFRONT-scoped WAF must be created in us-east-1.
provider "aws" {
  alias  = "useast1"
  region = "us-east-1"
}

locals {
  # API Gateway regional invoke host for the Weather API stage (origin for CloudFront).
  weather_api_host        = "${aws_api_gateway_rest_api.weather_api.id}.execute-api.${var.aws_region}.amazonaws.com"
  weather_api_origin_path = "/${var.environment}"
}

resource "aws_wafv2_web_acl" "x402_seller" {
  provider    = aws.useast1
  name        = "${var.project_name}-x402-seller-${var.environment}"
  description = "Native x402 monetization for the Weather API seller"
  scope       = "CLOUDFRONT"

  default_action {
    allow {}
  }

  visibility_config {
    cloudwatch_metrics_enabled = true
    metric_name                = "${var.project_name}-x402-seller"
    sampled_requests_enabled   = true
  }

  # Rule 0 — AWS Managed Bot Control v6, Count (detect + label only).
  rule {
    name     = "AWSBotControl"
    priority = 0

    override_action {
      count {}
    }

    statement {
      managed_rule_group_statement {
        vendor_name = "AWS"
        name        = "AWSManagedRulesBotControlRuleSet"
        version     = "Version_6.0"

        managed_rule_group_configs {
          aws_managed_rules_bot_control_rule_set {
            inspection_level = "COMMON"
          }
        }
      }
    }

    visibility_config {
      cloudwatch_metrics_enabled = true
      metric_name                = "${var.project_name}-bot-control"
      sampled_requests_enabled   = true
    }
  }

  # Rule 1 — human-allow: requests with NO Bot Control bot label are served free.
  rule {
    name     = "human-allow"
    priority = 1

    action {
      allow {}
    }

    statement {
      not_statement {
        statement {
          label_match_statement {
            scope = "NAMESPACE"
            key   = "awswaf:managed:aws:bot-control:bot:"
          }
        }
      }
    }

    visibility_config {
      cloudwatch_metrics_enabled = true
      metric_name                = "${var.project_name}-human-allow"
      sampled_requests_enabled   = true
    }
  }

  # Rule 2 — free discovery surfaces: /health, /docs, /.well-known/, and root.
  rule {
    name     = "allow-discovery"
    priority = 2

    action {
      allow {}
    }

    statement {
      or_statement {
        statement {
          byte_match_statement {
            search_string         = "/health"
            positional_constraint = "STARTS_WITH"
            field_to_match {
              uri_path {}
            }
            text_transformation {
              priority = 0
              type     = "NONE"
            }
          }
        }
        statement {
          byte_match_statement {
            search_string         = "/docs"
            positional_constraint = "STARTS_WITH"
            field_to_match {
              uri_path {}
            }
            text_transformation {
              priority = 0
              type     = "NONE"
            }
          }
        }
        statement {
          byte_match_statement {
            search_string         = "/.well-known/"
            positional_constraint = "STARTS_WITH"
            field_to_match {
              uri_path {}
            }
            text_transformation {
              priority = 0
              type     = "NONE"
            }
          }
        }
      }
    }

    visibility_config {
      cloudwatch_metrics_enabled = true
      metric_name                = "${var.project_name}-allow-discovery"
      sampled_requests_enabled   = true
    }
  }

  # ---------------------------------------------------------------------------
  # NATIVE x402 MONETIZATION — GA in AWS WAF, NOT YET in the Terraform AWS provider.
  #
  # Once `aws_wafv2_web_acl` exposes these fields, add:
  #
  #   rule {
  #     name     = "Monetize-weather"
  #     priority = 10
  #     statement {
  #       byte_match_statement {
  #         search_string         = "/weather"
  #         positional_constraint = "STARTS_WITH"
  #         field_to_match { uri_path {} }
  #         text_transformation { priority = 0, type = "NONE" }
  #       }
  #     }
  #     action {
  #       monetize { price_multiplier = "1" }   # base × 1 = 0.01 USDC
  #     }
  #     visibility_config { ... }
  #   }
  #
  # and a WebACL-level monetization_config block:
  #
  #   monetization_config {
  #     crypto_config {
  #       payment_networks {
  #         chain          = var.waf_payment_chain          # BASE_SEPOLIA
  #         wallet_address = var.weather_api_recipient_address
  #         prices { amount = var.waf_base_price_usdc, currency = "USDC" }  # 0.01
  #       }
  #     }
  #     currency_mode = "TEST"
  #   }
  #
  # Tracking: https://github.com/hashicorp/terraform-provider-aws/issues/48418  (separate Terraform-provider contribution process).
  # ---------------------------------------------------------------------------
}

resource "aws_cloudfront_distribution" "x402_seller" {
  enabled = true
  comment = "${var.project_name} x402 seller — Weather API"

  web_acl_id = aws_wafv2_web_acl.x402_seller.arn

  origin {
    domain_name = local.weather_api_host
    origin_id   = "weather-api"
    origin_path = local.weather_api_origin_path

    custom_origin_config {
      http_port              = 80
      https_port             = 443
      origin_protocol_policy = "https-only"
      origin_ssl_protocols   = ["TLSv1.2"]
    }
  }

  default_cache_behavior {
    target_origin_id       = "weather-api"
    viewer_protocol_policy = "redirect-to-https"
    allowed_methods        = ["GET", "HEAD", "OPTIONS"]
    cached_methods         = ["GET", "HEAD"]

    # Paid content must not be cached — every request is gated by WAF.
    cache_policy_id = "4135ea2d-6df8-44a3-9df3-4b5a84be39ad" # Managed-CachingDisabled
  }

  restrictions {
    geo_restriction {
      restriction_type = "none"
    }
  }

  viewer_certificate {
    cloudfront_default_certificate = true
  }
}

output "x402_seller_cloudfront_domain" {
  description = "CloudFront domain fronting the Weather API seller (WAF-gated x402)."
  value       = aws_cloudfront_distribution.x402_seller.domain_name
}

output "x402_seller_web_acl_arn" {
  description = "WebACL ARN for the Weather API seller."
  value       = aws_wafv2_web_acl.x402_seller.arn
}
