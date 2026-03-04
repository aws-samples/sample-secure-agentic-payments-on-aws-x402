"""
Data models for the Autonomous Payment Governor system.

This module contains the core data models used throughout the payment workflow,
including payment requests, transaction records, and budget state tracking.
"""

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Optional
import time
import uuid
import re
from urllib.parse import urlparse


@dataclass
class PaymentRequest:
    """
    Represents a payment request from a Bedrock Agent.
    
    This model encapsulates all information needed to process a payment request,
    including the agent identifier, target API URL, maximum payment amount,
    and the original request payload.
    
    Attributes:
        agent_id: Unique identifier for the Bedrock Agent making the request
        target_url: API endpoint requiring payment (must be valid HTTP/HTTPS URL)
        max_payment_amount: Maximum amount willing to pay in USDC (must be positive)
        request_payload: Original API request body to be retried after payment
        timestamp: Unix timestamp when request was created (auto-generated)
        request_id: Unique identifier for this payment request (auto-generated UUID)
    
    Validates:
        - max_payment_amount must be positive (> 0)
        - target_url must be a valid HTTP or HTTPS URL
    
    Requirements: 1.1, 9.2
    """
    
    agent_id: str
    target_url: str
    max_payment_amount: Decimal
    request_payload: dict
    timestamp: int = field(default_factory=lambda: int(time.time()))
    request_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    
    def __post_init__(self):
        """
        Validate payment request fields after initialization.
        
        Performs validation on:
        - max_payment_amount: Must be positive
        - target_url: Must be valid HTTP/HTTPS URL
        
        Raises:
            ValueError: If validation fails with descriptive error message
        """
        # Validate positive amount
        if not isinstance(self.max_payment_amount, Decimal):
            self.max_payment_amount = Decimal(str(self.max_payment_amount))
        
        if self.max_payment_amount <= 0:
            raise ValueError(
                f"max_payment_amount must be positive, got {self.max_payment_amount}"
            )
        
        # Validate URL format
        if not self._is_valid_url(self.target_url):
            raise ValueError(
                f"target_url must be a valid HTTP/HTTPS URL, got {self.target_url}"
            )
        
        # Ensure timestamp is set
        if not isinstance(self.timestamp, int) or self.timestamp <= 0:
            self.timestamp = int(time.time())
        
        # Ensure request_id is set
        if not self.request_id:
            self.request_id = str(uuid.uuid4())
    
    def _is_valid_url(self, url: str) -> bool:
        """
        Validate that URL is properly formatted HTTP/HTTPS URL.
        
        Args:
            url: URL string to validate
        
        Returns:
            True if URL is valid HTTP/HTTPS URL, False otherwise
        """
        if not url or not isinstance(url, str) or not url.strip():
            return False
        
        try:
            result = urlparse(url)
            # Check scheme is http or https
            if result.scheme not in ('http', 'https'):
                return False
            # Check netloc exists and is not empty
            if not result.netloc or len(result.netloc.strip()) == 0:
                return False
            # Check netloc doesn't contain spaces
            if ' ' in result.netloc:
                return False
            return True
        except Exception:
            return False


@dataclass
class TransactionRecord:
    """
    Represents a complete transaction record for audit trail in Spend Ledger.
    
    This model captures all details of a payment transaction, including blockchain
    transaction information, payment metadata, and execution status. Records are
    automatically expired after 90 days using DynamoDB TTL.
    
    Attributes:
        transaction_id: Unique identifier for this transaction (UUID)
        timestamp: Unix timestamp when transaction was created
        agent_id: Bedrock Agent that initiated the payment
        target_url: API endpoint that required payment
        recipient_address: EVM address that received payment
        amount: Payment amount in USDC
        token: Payment token symbol (e.g., "USDC")
        network: L2 network used for payment (e.g., "base", "polygon")
        transaction_hash: Blockchain transaction hash (0x-prefixed hex)
        block_number: Block number where transaction was confirmed
        nonce: Transaction nonce for replay protection
        status: Transaction status ("success", "failed", "pending")
        error_message: Error details if transaction failed (optional)
    
    Requirements: 6.2, 6.4, 7.2
    """
    
    transaction_id: str
    timestamp: int
    agent_id: str
    target_url: str
    recipient_address: str
    amount: Decimal
    token: str
    network: str
    transaction_hash: str
    block_number: int
    nonce: int
    status: str  # "success" | "failed" | "pending"
    error_message: Optional[str] = None
    
    def to_dynamodb_item(self) -> dict:
        """
        Convert TransactionRecord to DynamoDB item format.
        
        Converts all fields to DynamoDB attribute format with proper type annotations.
        Calculates TTL as 90 days from transaction timestamp for automatic deletion.
        
        Returns:
            Dictionary in DynamoDB item format with type annotations:
            - S: String
            - N: Number (stored as string in DynamoDB)
        
        Requirements: 6.2, 6.4
        """
        # Calculate TTL: 90 days from timestamp
        ttl_seconds = self.timestamp + (90 * 24 * 3600)
        
        item = {
            'transaction_id': {'S': self.transaction_id},
            'timestamp': {'N': str(self.timestamp)},
            'agent_id': {'S': self.agent_id},
            'target_url': {'S': self.target_url},
            'recipient_address': {'S': self.recipient_address},
            'amount': {'N': str(self.amount)},
            'token': {'S': self.token},
            'network': {'S': self.network},
            'transaction_hash': {'S': self.transaction_hash},
            'block_number': {'N': str(self.block_number)},
            'nonce': {'N': str(self.nonce)},
            'status': {'S': self.status},
            'ttl': {'N': str(ttl_seconds)}
        }
        
        # Add optional error_message if present
        if self.error_message:
            item['error_message'] = {'S': self.error_message}
        
        return item



@dataclass
class BudgetState:
    """
    Represents the daily budget state for a Bedrock Agent.
    
    This model tracks spending against daily limits for budget enforcement.
    Uses Decimal type for precise monetary calculations to avoid floating-point
    rounding errors.
    
    Attributes:
        agent_id: Unique identifier for the Bedrock Agent
        date: Date string in YYYY-MM-DD format (UTC)
        spent_amount: Total amount spent today in USDC
        daily_limit: Maximum allowed spending per day in USDC
        currency: Currency symbol (default "USDC")
        last_updated: Unix timestamp of last budget update
    
    Properties:
        remaining_budget: Calculated remaining budget (daily_limit - spent_amount)
        is_exhausted: Boolean indicating if budget is exhausted (spent >= limit)
    
    Requirements: 3.1, 3.2
    """
    
    agent_id: str
    date: str
    spent_amount: Decimal
    daily_limit: Decimal
    currency: str = "USDC"
    last_updated: int = field(default_factory=lambda: int(time.time()))
    
    @property
    def remaining_budget(self) -> Decimal:
        """
        Calculate remaining budget for the day.
        
        Returns:
            Decimal representing remaining budget (daily_limit - spent_amount)
            Can be negative if overspending occurred (should not happen with atomic ops)
        
        Requirements: 3.1
        """
        return self.daily_limit - self.spent_amount
    
    @property
    def is_exhausted(self) -> bool:
        """
        Check if daily budget is exhausted.
        
        Returns:
            True if spent_amount >= daily_limit, False otherwise
        
        Requirements: 3.2
        """
        return self.spent_amount >= self.daily_limit
