"""
Payment Adapter Interface for the Spend Governor.

This module defines the abstract interface for payment execution,
enabling the governance layer to work with any payment rail:
tokenized credit cards, stablecoins, or emerging agent payment protocols.

The Spend Governor enforces policy before delegating to the adapter.
The adapter handles only the mechanics of executing the payment.

Requirements: 5.1
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from decimal import Decimal
from typing import Optional


@dataclass
class PaymentResult:
    """
    Standardized result from any payment adapter.

    Attributes:
        success: Whether the payment was executed successfully
        transaction_id: Unique identifier from the payment provider
        amount: Amount charged
        currency: Currency or token used
        provider: Name of the payment provider or network
        confirmation: Provider-specific confirmation data
        error_message: Error details if payment failed
    """
    success: bool
    transaction_id: str
    amount: Decimal
    currency: str
    provider: str
    confirmation: Optional[dict] = None
    error_message: Optional[str] = None


class PaymentAdapter(ABC):
    """
    Abstract interface for payment execution.

    All payment adapters must implement this interface. The Spend Governor
    calls `pay()` only after all governance checks have passed.

    Implementations:
        - CryptoAdapter: EVM-based USDC transfers (current demo)
        - StripeAdapter: Tokenized card payments via Stripe
        - AdyenAdapter: Tokenized card payments via Adyen
    """

    @abstractmethod
    def pay(
        self,
        amount: Decimal,
        recipient: str,
        currency: str = "USD",
        metadata: Optional[dict] = None
    ) -> PaymentResult:
        """
        Execute a payment through this adapter.

        Args:
            amount: Payment amount
            recipient: Recipient identifier (address, merchant ID, etc.)
            currency: Currency or token symbol
            metadata: Optional provider-specific metadata

        Returns:
            PaymentResult with transaction details
        """
        raise NotImplementedError

    @abstractmethod
    def verify(self, transaction_id: str) -> PaymentResult:
        """
        Verify a previously executed payment.

        Args:
            transaction_id: Transaction identifier returned by pay()

        Returns:
            PaymentResult with current transaction status
        """
        raise NotImplementedError
