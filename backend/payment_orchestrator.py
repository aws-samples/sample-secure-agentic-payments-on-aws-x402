"""
Payment Orchestrator for Autonomous Payment Governor

This module implements the PaymentOrchestrator class that coordinates all components
of the payment workflow. It orchestrates the complete payment process from validation
through execution, with comprehensive rollback logic for failures.

Requirements: 1.4, 1.5, 2.1, 3.1, 4.1, 5.1, 6.1
"""

import time
import uuid
from decimal import Decimal
from typing import Dict, Any, Optional, Tuple
import logging

from backend.models import PaymentRequest, TransactionRecord
from backend.x402_protocol import X402PaymentRequest, X402PaymentProof
from backend.allowlist_validator import AllowlistValidator
from backend.budget_manager import BudgetManager
from backend.secrets_manager import SecretsManager, SecretsManagerError
from backend.payment_executor import EVMPaymentExecutor
from backend.audit_logger import AuditLogger
from backend.network_config import NetworkConfig
from backend.error_handler import ErrorHandler, ErrorCode


logger = logging.getLogger(__name__)


class PaymentOrchestrator:
    """
    Orchestrate the complete payment workflow with governance controls.
    
    This class coordinates all components of the payment system, implementing
    the seven-step payment process:
    1. Validate allowlist
    2. Allocate budget
    3. Retrieve wallet key (lazy)
    4. Execute payment
    5. Wait for confirmation
    6. Log transaction
    7. Retry API with proof
    
    Includes comprehensive rollback logic to release allocated budget on failures.
    
    Attributes:
        allowlist_validator: Validates payment destinations against approved URLs
        budget_manager: Manages daily spending limits with atomic operations
        secrets_manager: Retrieves wallet keys from AWS Secrets Manager
        audit_logger: Logs all payment lifecycle events
        network_config: Provides network-specific configuration
    
    Requirements: 1.4, 1.5, 2.1, 3.1, 4.1, 5.1, 6.1
    """
    
    def __init__(
        self,
        allowlist_validator: AllowlistValidator,
        budget_manager: BudgetManager,
        secrets_manager: SecretsManager,
        audit_logger: AuditLogger,
        network_config: NetworkConfig
    ):
        """
        Initialize PaymentOrchestrator with required components.
        
        Args:
            allowlist_validator: Validator for URL allowlist checking
            budget_manager: Manager for budget allocation and release
            secrets_manager: Manager for secure wallet key retrieval
            audit_logger: Logger for audit trail and lifecycle events
            network_config: Configuration for network endpoints and settings
        """
        self.allowlist_validator = allowlist_validator
        self.budget_manager = budget_manager
        self.secrets_manager = secrets_manager
        self.audit_logger = audit_logger
        self.network_config = network_config
    
    def process_payment(
        self,
        agent_id: str,
        target_url: str,
        max_payment_amount: Decimal,
        payment_amount: Decimal,
        recipient: str,
        token: str = "USDC",
        network: str = "base",
        daily_limit: Decimal = Decimal("100.0"),
        request_payload: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Process a complete payment workflow with governance controls.
        
        Orchestrates the seven-step payment process:
        1. Validate allowlist - Check if target URL is approved
        2. Allocate budget - Atomically reserve budget for payment
        3. Retrieve wallet key (lazy) - Get private key only when needed
        4. Execute payment - Sign and broadcast blockchain transaction
        5. Wait for confirmation - Poll for transaction receipt
        6. Log transaction - Write to audit trail
        7. Retry API with proof - (Not implemented here, returned to caller)
        
        Implements rollback logic: if any step fails after budget allocation,
        the allocated budget is automatically released.
        
        Args:
            agent_id: Unique identifier for the Bedrock Agent
            target_url: API endpoint requiring payment
            max_payment_amount: Maximum amount agent is willing to pay
            payment_amount: Actual amount to pay (must be <= max_payment_amount)
            recipient: EVM address to receive payment
            token: Payment token symbol (default "USDC")
            network: L2 network for payment (default "base")
            daily_limit: Daily spending limit for agent (default 100.0 USDC)
            request_payload: Original API request body (optional)
        
        Returns:
            Dictionary with payment result:
            On success:
            {
                "success": True,
                "transaction_hash": str,
                "amount_paid": float,
                "payment_proof": str,  # Base64-encoded proof for API retry
                "block_number": int,
                "network": str,
                "request_id": str,
                "latency_seconds": float
            }
            
            On failure:
            {
                "success": False,
                "error": str,
                "error_code": str,
                "error_category": str,
                "transaction_id": str,
                "timestamp": int
            }
        
        Requirements: 1.4, 1.5, 2.1, 3.1, 4.1, 5.1, 6.1
        """
        start_time = time.time()
        request_id = str(uuid.uuid4())
        budget_allocated = False
        wallet_key = None
        tx_hash = None
        
        try:
            # Log incoming request
            self.audit_logger.log_request(
                agent_id=agent_id,
                target_url=target_url,
                max_payment_amount=max_payment_amount,
                request_id=request_id
            )
            
            # Validate payment amount doesn't exceed maximum
            if payment_amount > max_payment_amount:
                return ErrorHandler.format_error_response(
                    error_code=ErrorCode.INVALID_AMOUNT,
                    transaction_id=request_id,
                    custom_message=f"Payment amount {payment_amount} exceeds maximum {max_payment_amount}"
                )
            
            # Step 1: Validate allowlist
            is_allowed = self.allowlist_validator.is_allowed(target_url)
            
            self.audit_logger.log_allowlist_validation(
                request_id=request_id,
                target_url=target_url,
                is_allowed=is_allowed,
                reason=None if is_allowed else "URL not in allowlist"
            )
            
            if not is_allowed:
                return ErrorHandler.format_error_response(
                    error_code=ErrorCode.URL_NOT_ALLOWED,
                    transaction_id=request_id,
                    custom_message=f"Target URL not in allowlist: {target_url}"
                )
            
            # Step 2: Allocate budget atomically
            budget_allocated, budget_error = self.budget_manager.allocate_budget(
                agent_id=agent_id,
                amount=payment_amount,
                daily_limit=daily_limit
            )
            
            self.audit_logger.log_budget_check(
                request_id=request_id,
                agent_id=agent_id,
                amount=payment_amount,
                budget_allocated=budget_allocated,
                reason=budget_error if not budget_allocated else None
            )
            
            if not budget_allocated:
                return ErrorHandler.format_error_response(
                    error_code=ErrorCode.BUDGET_EXCEEDED,
                    transaction_id=request_id,
                    custom_message=budget_error
                )
            
            # Step 3: Retrieve wallet key (lazy loading - only after validation passes)
            try:
                wallet_key = self.secrets_manager.get_wallet_key()
            except SecretsManagerError as e:
                # Rollback: Release allocated budget
                self._rollback_budget(agent_id, payment_amount, request_id)
                budget_allocated = False
                
                return ErrorHandler.format_error_response(
                    error_code=ErrorCode.SECRETS_MANAGER_UNAVAILABLE,
                    transaction_id=request_id,
                    custom_message=f"Failed to retrieve wallet key: {str(e)}"
                )
            
            # Step 4: Execute payment
            try:
                rpc_endpoint = self.network_config.get_rpc_endpoint(network)
                payment_executor = EVMPaymentExecutor(network, rpc_endpoint)
                
                tx_hash = payment_executor.execute_payment(
                    private_key=wallet_key,
                    recipient=recipient,
                    amount_usdc=float(payment_amount)
                )
                
                self.audit_logger.log_payment_execution(
                    request_id=request_id,
                    transaction_hash=tx_hash,
                    amount=payment_amount,
                    recipient=recipient,
                    network=network
                )
                
            except Exception as e:
                # Rollback: Release allocated budget
                self._rollback_budget(agent_id, payment_amount, request_id)
                budget_allocated = False
                
                return ErrorHandler.format_error_response(
                    error_code=ErrorCode.TRANSACTION_REVERTED,
                    transaction_id=request_id,
                    custom_message=f"Payment execution failed: {str(e)}"
                )
            
            # Step 5: Wait for confirmation
            try:
                receipt = payment_executor.wait_for_confirmation(tx_hash, timeout=18)
                
            except TimeoutError as e:
                # Transaction was broadcast but didn't confirm in time.
                # Don't rollback budget - transaction may still confirm.
                # Return as success with pending confirmation so the user
                # can verify on Etherscan.
                self._log_pending_transaction(
                    request_id=request_id,
                    agent_id=agent_id,
                    target_url=target_url,
                    recipient=recipient,
                    payment_amount=payment_amount,
                    token=token,
                    network=network,
                    tx_hash=tx_hash,
                    error_message=str(e)
                )
                
                latency = time.time() - start_time
                return {
                    "success": True,
                    "transaction_hash": tx_hash,
                    "amount_paid": float(payment_amount),
                    "network": network,
                    "request_id": request_id,
                    "latency_seconds": latency,
                    "confirmation": "pending",
                    "message": "Transaction broadcast successfully but confirmation is still pending. Check Etherscan for status."
                }
            
            # Step 6: Log transaction to audit trail
            transaction_record = TransactionRecord(
                transaction_id=request_id,
                timestamp=int(time.time()),
                agent_id=agent_id,
                target_url=target_url,
                recipient_address=recipient,
                amount=payment_amount,
                token=token,
                network=network,
                transaction_hash=tx_hash,
                block_number=receipt.get('blockNumber', 0),
                nonce=receipt.get('nonce', 0),
                status="success"
            )
            
            self.audit_logger.log_transaction(transaction_record)
            
            # Step 7: Build payment proof for API retry
            payment_proof = X402PaymentProof(receipt, network)
            proof_header = payment_proof.to_header_value()
            
            # Calculate total latency
            latency = time.time() - start_time
            if latency > 5.0:
                self.audit_logger.log_performance_warning(
                    request_id=request_id,
                    operation="complete_payment_flow",
                    latency_seconds=latency,
                    threshold_seconds=5.0
                )
            
            # Return success response
            return {
                "success": True,
                "transaction_hash": tx_hash,
                "amount_paid": float(payment_amount),
                "payment_proof": proof_header,
                "block_number": receipt.get('blockNumber'),
                "network": network,
                "request_id": request_id,
                "latency_seconds": latency
            }
        
        except Exception as e:
            # Catch-all for unexpected errors
            logger.error(f"Unexpected error in process_payment: {str(e)}", exc_info=True)
            
            # Rollback: Release budget if it was allocated
            if budget_allocated:
                self._rollback_budget(agent_id, payment_amount, request_id)
            
            return ErrorHandler.format_error_response(
                error_code=ErrorCode.INTERNAL_ERROR,
                transaction_id=request_id,
                custom_message=f"Internal error: {str(e)}"
            )
    
    def _rollback_budget(
        self,
        agent_id: str,
        amount: Decimal,
        request_id: str
    ) -> None:
        """
        Rollback allocated budget on payment failure.
        
        This method is called when a payment fails after budget has been allocated.
        It atomically releases the budget so the agent can retry or use it for
        other payments.
        
        Args:
            agent_id: Bedrock Agent identifier
            amount: Amount to release
            request_id: Request ID for logging
        
        Requirements: 3.3
        """
        try:
            self.budget_manager.release_budget(agent_id, amount)
            logger.info(
                f"Budget rollback successful: agent_id={agent_id}, "
                f"amount={amount}, request_id={request_id}"
            )
        except Exception as e:
            # Log error but don't raise - we're already in error handling
            logger.error(
                f"Budget rollback failed: agent_id={agent_id}, "
                f"amount={amount}, request_id={request_id}, error={str(e)}"
            )
    
    def _log_pending_transaction(
        self,
        request_id: str,
        agent_id: str,
        target_url: str,
        recipient: str,
        payment_amount: Decimal,
        token: str,
        network: str,
        tx_hash: str,
        error_message: str
    ) -> None:
        """
        Log a pending transaction that timed out waiting for confirmation.
        
        This creates an audit trail entry for transactions that were broadcast
        but didn't confirm within the timeout period. The transaction may still
        confirm later on the blockchain.
        
        Args:
            request_id: Unique request identifier
            agent_id: Bedrock Agent identifier
            target_url: Target API URL
            recipient: Payment recipient address
            payment_amount: Payment amount
            token: Payment token
            network: Network name
            tx_hash: Transaction hash
            error_message: Timeout error message
        
        Requirements: 6.2
        """
        try:
            transaction_record = TransactionRecord(
                transaction_id=request_id,
                timestamp=int(time.time()),
                agent_id=agent_id,
                target_url=target_url,
                recipient_address=recipient,
                amount=payment_amount,
                token=token,
                network=network,
                transaction_hash=tx_hash,
                block_number=0,
                nonce=0,
                status="pending",
                error_message=error_message
            )
            
            self.audit_logger.log_transaction(transaction_record)
            
        except Exception as e:
            # Log error but don't raise - we're already in error handling
            logger.error(
                f"Failed to log pending transaction: request_id={request_id}, "
                f"tx_hash={tx_hash}, error={str(e)}"
            )
