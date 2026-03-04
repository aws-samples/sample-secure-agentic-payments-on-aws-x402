"""
Lambda handler for Autonomous Payment Governor.

This module provides the main entry point for Bedrock Agent payment requests.
It orchestrates the complete payment workflow including allowlist validation,
budget enforcement, payment execution, and audit logging.

Requirements: 9.1, 9.2, 9.3
"""

import os
import json
import time
import logging
from decimal import Decimal
from typing import Dict, Any, Optional
import boto3

from backend.models import PaymentRequest, TransactionRecord
from backend.x402_protocol import X402PaymentRequest, X402PaymentProof
from backend.allowlist_validator import AllowlistValidator
from backend.budget_manager import BudgetManager
from backend.secrets_manager import SecretsManager
from backend.payment_executor import EVMPaymentExecutor
from backend.audit_logger import AuditLogger
from backend.agent_authorizer import AgentAuthorizer
from backend.error_handler import ErrorHandler, ErrorCode
from backend.network_config import NetworkConfig
from backend.token_validator import TokenValidator
from backend.payment_orchestrator import PaymentOrchestrator


# Configure logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)


# Initialize AWS clients (reused across invocations)
dynamodb_client = None
secrets_manager = None
network_config = None


def get_dynamodb_client():
    """Get or create DynamoDB client (singleton pattern)."""
    global dynamodb_client
    if dynamodb_client is None:
        dynamodb_client = boto3.client('dynamodb')
    return dynamodb_client


def get_secrets_manager():
    """Get or create SecretsManager instance (singleton pattern)."""
    global secrets_manager
    if secrets_manager is None:
        secret_name = os.getenv('WALLET_SECRET_NAME', 'payment_governor_wallet')
        region = os.getenv('AWS_REGION', 'us-east-1')
        secrets_manager = SecretsManager(secret_name, region)
    return secrets_manager


def get_network_config():
    """Get or create NetworkConfig instance (singleton pattern)."""
    global network_config
    if network_config is None:
        network_config = NetworkConfig()
    return network_config


def _api_gateway_response(status_code: int, body: Dict[str, Any]) -> Dict[str, Any]:
    """Wrap response in API Gateway proxy format."""
    return {
        'statusCode': status_code,
        'headers': {
            'Content-Type': 'application/json',
            'Access-Control-Allow-Origin': '*',
            'Access-Control-Allow-Headers': 'Content-Type,X-Amz-Date,Authorization,X-Api-Key,X-Amz-Security-Token',
            'Access-Control-Allow-Methods': 'POST,OPTIONS'
        },
        'body': json.dumps(body, default=str)
    }


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Main entry point for payment requests from Bedrock Agent.
    
    This function delegates to PaymentOrchestrator for the complete payment workflow:
    1. Parse and validate Bedrock Agent invocation event
    2. Validate agent authorization
    3. Delegate to PaymentOrchestrator for payment processing
    4. Return structured response
    
    Input event structure:
    {
        "target_url": str,           # API endpoint requiring payment
        "max_payment_amount": float, # Maximum willing to pay (USDC)
        "agent_id": str,             # Bedrock Agent identifier
        "request_payload": dict,     # Original API request body
        "payment_details": {         # Optional: from 402 response
            "amount": float,
            "recipient": str,
            "token": str,
            "network": str
        }
    }
    
    Output structure:
    {
        "success": bool,
        "api_response": dict | None,
        "error": str | None,
        "transaction_hash": str | None,
        "amount_paid": float | None
    }
    
    Requirements: 9.1, 9.2, 9.3
    """
    try:
        # Parse input parameters - support both API Gateway proxy and direct invocation
        logger.info(f"Received payment request: {json.dumps(event)}")
        
        # Check if this is an API Gateway proxy event
        if 'httpMethod' in event and 'body' in event:
            # API Gateway proxy integration - parse body
            try:
                body = json.loads(event.get('body', '{}') or '{}')
            except json.JSONDecodeError:
                body = {}
            
            # Map frontend field names to handler field names
            target_url = body.get('target_url') or body.get('api_url')
            max_payment_amount = body.get('max_payment_amount', 0.10)
            agent_id = body.get('agent_id')
            request_payload = body.get('request_payload', {})
            payment_details = body.get('payment_details', {})
            http_method = body.get('http_method', 'GET')
            is_api_gateway = True
        else:
            # Direct invocation (Bedrock Agent)
            target_url = event.get('target_url')
            max_payment_amount = event.get('max_payment_amount')
            agent_id = event.get('agent_id')
            request_payload = event.get('request_payload', {})
            payment_details = event.get('payment_details', {})
            is_api_gateway = False
        
        # Extract required parameters
        
        # Validate required parameters
        if not target_url:
            resp = ErrorHandler.format_error_response(
                error_code=ErrorCode.INVALID_PAYMENT_REQUEST,
                transaction_id="unknown",
                custom_message="Missing required parameter: target_url"
            )
            return _api_gateway_response(400, resp) if is_api_gateway else resp
        
        if max_payment_amount is None:
            resp = ErrorHandler.format_error_response(
                error_code=ErrorCode.INVALID_PAYMENT_REQUEST,
                transaction_id="unknown",
                custom_message="Missing required parameter: max_payment_amount"
            )
            return _api_gateway_response(400, resp) if is_api_gateway else resp
        
        if not agent_id:
            resp = ErrorHandler.format_error_response(
                error_code=ErrorCode.INVALID_PAYMENT_REQUEST,
                transaction_id="unknown",
                custom_message="Missing required parameter: agent_id"
            )
            return _api_gateway_response(400, resp) if is_api_gateway else resp
        
        # Create PaymentRequest model for validation
        try:
            payment_request = PaymentRequest(
                agent_id=agent_id,
                target_url=target_url,
                max_payment_amount=Decimal(str(max_payment_amount)),
                request_payload=request_payload
            )
        except ValueError as e:
            resp = ErrorHandler.format_error_response(
                error_code=ErrorCode.INVALID_PAYMENT_REQUEST,
                transaction_id="unknown",
                custom_message=str(e)
            )
            return _api_gateway_response(400, resp) if is_api_gateway else resp
        
        # Validate agent authorization
        caller_arn = event.get('caller_arn', '')
        if caller_arn:
            agent_authorizer = AgentAuthorizer()
            is_authorized, auth_error = agent_authorizer.validate_agent_arn(caller_arn)
            if not is_authorized:
                dynamodb = get_dynamodb_client()
                ledger_table = os.getenv('LEDGER_TABLE_NAME', 'payment_governor_ledger')
                audit_logger = AuditLogger(dynamodb, ledger_table)
                audit_logger.log_unauthorized_attempt(caller_arn, target_url)
                
                return _api_gateway_response(403, ErrorHandler.format_error_response(
                    error_code=ErrorCode.UNAUTHORIZED_AGENT,
                    transaction_id=payment_request.request_id,
                    custom_message=auth_error
                )) if is_api_gateway else ErrorHandler.format_error_response(
                    error_code=ErrorCode.UNAUTHORIZED_AGENT,
                    transaction_id=payment_request.request_id,
                    custom_message=auth_error
                )
        
        # Initialize components
        dynamodb = get_dynamodb_client()
        
        allowlist_table = os.getenv('ALLOWLIST_TABLE_NAME', 'payment_governor_allowlist')
        budget_table = os.getenv('BUDGET_TABLE_NAME', 'payment_governor_budgets')
        ledger_table = os.getenv('LEDGER_TABLE_NAME', 'payment_governor_ledger')
        
        allowlist_validator = AllowlistValidator(dynamodb, allowlist_table)
        budget_manager = BudgetManager(dynamodb, budget_table)
        audit_logger = AuditLogger(dynamodb, ledger_table)
        secrets_manager = get_secrets_manager()
        network_config = get_network_config()
        
        # Create PaymentOrchestrator
        orchestrator = PaymentOrchestrator(
            allowlist_validator=allowlist_validator,
            budget_manager=budget_manager,
            secrets_manager=secrets_manager,
            audit_logger=audit_logger,
            network_config=network_config
        )
        
        # Parse payment details (from 402 response or event)
        if payment_details and payment_details.get('recipient'):
            # Payment details provided directly
            amount = Decimal(str(payment_details.get('amount', max_payment_amount)))
            recipient = payment_details.get('recipient')
            token = payment_details.get('token', 'USDC')
            network = payment_details.get('network', 'ethereum')
        else:
            # Use defaults for testing/direct invocation
            amount = payment_request.max_payment_amount
            recipient = os.getenv('DEFAULT_RECIPIENT_ADDRESS')
            token = 'USDC'
            network = os.getenv('DEFAULT_NETWORK', 'ethereum')
        
        # Validate recipient address
        if not recipient:
            resp = ErrorHandler.format_error_response(
                error_code=ErrorCode.INVALID_ADDRESS,
                transaction_id=payment_request.request_id,
                custom_message="Recipient address is required"
            )
            return _api_gateway_response(400, resp) if is_api_gateway else resp
        
        # Get daily budget limit
        daily_limit = Decimal(os.getenv('DAILY_BUDGET_LIMIT', '100.0'))
        
        # Delegate to PaymentOrchestrator for complete workflow
        result = orchestrator.process_payment(
            agent_id=agent_id,
            target_url=target_url,
            max_payment_amount=payment_request.max_payment_amount,
            payment_amount=amount,
            recipient=recipient,
            token=token,
            network=network,
            daily_limit=daily_limit,
            request_payload=request_payload
        )
        
        if is_api_gateway:
            status = 200 if result.get('success') else 400
            return _api_gateway_response(status, result)
        return result
    
    except Exception as e:
        # Catch-all for unexpected errors
        logger.error(f"Unexpected error in lambda_handler: {str(e)}", exc_info=True)
        
        resp = ErrorHandler.format_error_response(
            error_code=ErrorCode.INTERNAL_ERROR,
            transaction_id="unknown",
            custom_message=f"Internal error: {str(e)}"
        )
        # If we can't determine is_api_gateway, check the event
        if 'httpMethod' in event:
            return _api_gateway_response(500, resp)
        return resp
