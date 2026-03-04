"""
Audit logging for payment transactions and governance events.

This module provides comprehensive audit trail functionality, logging all payment
lifecycle events to both CloudWatch Logs and DynamoDB Spend Ledger.
"""

import json
import logging
import time
from decimal import Decimal
from typing import Dict, Any, Optional
import boto3
from botocore.exceptions import ClientError

from backend.models import TransactionRecord


# Configure structured logging
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


class AuditLogger:
    """
    Comprehensive audit logging for payment governance system.
    
    Logs all payment lifecycle events to CloudWatch with structured logging
    and writes transaction records to DynamoDB Spend Ledger.
    """
    
    def __init__(self, dynamodb_client, ledger_table_name: str):
        """
        Initialize AuditLogger.
        
        Args:
            dynamodb_client: boto3 DynamoDB client
            ledger_table_name: Name of the Spend Ledger DynamoDB table
        """
        self.dynamodb = dynamodb_client
        self.ledger_table_name = ledger_table_name
    
    def log_request(
        self,
        agent_id: str,
        target_url: str,
        max_payment_amount: Decimal,
        request_id: str
    ) -> None:
        """
        Log incoming payment request.
        
        Args:
            agent_id: Bedrock Agent identifier
            target_url: API endpoint requiring payment
            max_payment_amount: Maximum willing to pay
            request_id: Unique request identifier
        """
        log_data = {
            "event": "payment_request_received",
            "timestamp": int(time.time()),
            "agent_id": agent_id,
            "target_url": target_url,
            "max_payment_amount": float(max_payment_amount),
            "request_id": request_id
        }
        
        logger.info(json.dumps(log_data))
    
    def log_allowlist_validation(
        self,
        request_id: str,
        target_url: str,
        is_allowed: bool,
        reason: Optional[str] = None
    ) -> None:
        """
        Log URL allowlist validation result.
        
        Args:
            request_id: Unique request identifier
            target_url: URL being validated
            is_allowed: Whether URL passed validation
            reason: Reason for rejection (if applicable)
        """
        log_data = {
            "event": "allowlist_validation",
            "timestamp": int(time.time()),
            "request_id": request_id,
            "target_url": target_url,
            "is_allowed": is_allowed
        }
        
        if reason:
            log_data["reason"] = reason
        
        level = logging.INFO if is_allowed else logging.WARNING
        logger.log(level, json.dumps(log_data))
    
    def log_budget_check(
        self,
        request_id: str,
        agent_id: str,
        amount: Decimal,
        budget_allocated: bool,
        reason: Optional[str] = None
    ) -> None:
        """
        Log budget allocation attempt.
        
        Args:
            request_id: Unique request identifier
            agent_id: Bedrock Agent identifier
            amount: Amount requested
            budget_allocated: Whether budget was successfully allocated
            reason: Reason for failure (if applicable)
        """
        log_data = {
            "event": "budget_check",
            "timestamp": int(time.time()),
            "request_id": request_id,
            "agent_id": agent_id,
            "amount": float(amount),
            "budget_allocated": budget_allocated
        }
        
        if reason:
            log_data["reason"] = reason
        
        level = logging.INFO if budget_allocated else logging.WARNING
        logger.log(level, json.dumps(log_data))
    
    def log_payment_execution(
        self,
        request_id: str,
        transaction_hash: str,
        amount: Decimal,
        recipient: str,
        network: str
    ) -> None:
        """
        Log payment execution.
        
        Args:
            request_id: Unique request identifier
            transaction_hash: Blockchain transaction hash
            amount: Payment amount
            recipient: Recipient address
            network: Network name (base, polygon)
        """
        log_data = {
            "event": "payment_executed",
            "timestamp": int(time.time()),
            "request_id": request_id,
            "transaction_hash": transaction_hash,
            "amount": float(amount),
            "recipient": recipient,
            "network": network
        }
        
        logger.info(json.dumps(log_data))
    
    def log_transaction(self, transaction: TransactionRecord) -> None:
        """
        Write transaction record to DynamoDB Spend Ledger.
        
        Args:
            transaction: TransactionRecord to persist
            
        Raises:
            Exception: If DynamoDB write fails
        """
        try:
            item = transaction.to_dynamodb_item()
            
            self.dynamodb.put_item(
                TableName=self.ledger_table_name,
                Item=item
            )
            
            log_data = {
                "event": "transaction_logged",
                "timestamp": int(time.time()),
                "transaction_id": transaction.transaction_id,
                "status": transaction.status,
                "amount": float(transaction.amount),
                "network": transaction.network
            }
            
            logger.info(json.dumps(log_data))
            
        except ClientError as e:
            error_code = e.response['Error']['Code']
            error_message = e.response['Error']['Message']
            
            log_data = {
                "event": "transaction_log_failed",
                "timestamp": int(time.time()),
                "transaction_id": transaction.transaction_id,
                "error_code": error_code,
                "error_message": error_message
            }
            
            logger.error(json.dumps(log_data))
            raise
    
    def log_rejection(
        self,
        request_id: str,
        agent_id: str,
        target_url: str,
        reason: str,
        error_category: str
    ) -> None:
        """
        Log payment rejection with reason.
        
        Args:
            request_id: Unique request identifier
            agent_id: Bedrock Agent identifier
            target_url: Target API URL
            reason: Detailed rejection reason
            error_category: Category of error (validation, infrastructure, payment)
        """
        log_data = {
            "event": "payment_rejected",
            "timestamp": int(time.time()),
            "request_id": request_id,
            "agent_id": agent_id,
            "target_url": target_url,
            "reason": reason,
            "error_category": error_category
        }
        
        logger.warning(json.dumps(log_data))
    
    def log_unauthorized_attempt(
        self,
        caller_arn: str,
        target_url: str,
        timestamp: Optional[int] = None
    ) -> None:
        """
        Log unauthorized agent invocation attempt.
        
        Args:
            caller_arn: ARN of unauthorized caller
            target_url: Target URL attempted
            timestamp: Unix timestamp (defaults to current time)
        """
        log_data = {
            "event": "unauthorized_attempt",
            "timestamp": timestamp or int(time.time()),
            "caller_arn": caller_arn,
            "target_url": target_url,
            "severity": "security"
        }
        
        logger.error(json.dumps(log_data))
    
    def log_replay_attempt(
        self,
        agent_id: str,
        nonce: int,
        transaction_hash: str
    ) -> None:
        """
        Log detected replay attack attempt.
        
        Args:
            agent_id: Bedrock Agent identifier
            nonce: Duplicate nonce detected
            transaction_hash: Associated transaction hash
        """
        log_data = {
            "event": "replay_attempt_detected",
            "timestamp": int(time.time()),
            "agent_id": agent_id,
            "nonce": nonce,
            "transaction_hash": transaction_hash,
            "severity": "security"
        }
        
        logger.error(json.dumps(log_data))
    
    def log_performance_warning(
        self,
        request_id: str,
        operation: str,
        latency_seconds: float,
        threshold_seconds: float = 5.0
    ) -> None:
        """
        Log performance warning when operations exceed threshold.
        
        Args:
            request_id: Unique request identifier
            operation: Operation that exceeded threshold
            latency_seconds: Actual latency
            threshold_seconds: Threshold that was exceeded
        """
        log_data = {
            "event": "performance_warning",
            "timestamp": int(time.time()),
            "request_id": request_id,
            "operation": operation,
            "latency_seconds": latency_seconds,
            "threshold_seconds": threshold_seconds
        }
        
        logger.warning(json.dumps(log_data))
