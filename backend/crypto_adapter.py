"""
Crypto Payment Adapter — EVM-based USDC transfers.

This adapter wraps the existing EVMPaymentExecutor to conform to the
PaymentAdapter interface. It executes USDC transfers on L2 networks
(Base, Polygon, Ethereum Sepolia).

This is the default adapter used in the reference implementation.

Requirements: 5.1, 10.2
"""

import logging
from decimal import Decimal
from typing import Optional

from backend.payment_adapter import PaymentAdapter, PaymentResult
from backend.payment_executor import EVMPaymentExecutor

logger = logging.getLogger(__name__)


class CryptoAdapter(PaymentAdapter):
    """
    Payment adapter for EVM-based USDC transfers.

    Delegates to EVMPaymentExecutor for transaction signing and broadcast.
    Supports multi-RPC failover inherited from the executor.

    Args:
        network: Target network (e.g., "base", "polygon", "ethereum")
        rpc_endpoint: Primary RPC endpoint URL
        private_key: Wallet private key for signing (from Secrets Manager)
        fallback_endpoints: Optional fallback RPC URLs
    """

    def __init__(
        self,
        network: str,
        rpc_endpoint: str,
        private_key: str,
        fallback_endpoints: Optional[list] = None
    ):
        self.network = network
        self.private_key = private_key
        self.executor = EVMPaymentExecutor(
            network=network,
            rpc_endpoint=rpc_endpoint,
            fallback_endpoints=fallback_endpoints
        )

    def pay(
        self,
        amount: Decimal,
        recipient: str,
        currency: str = "USDC",
        metadata: Optional[dict] = None
    ) -> PaymentResult:
        """
        Execute a USDC transfer on the configured L2 network.

        Args:
            amount: Amount of USDC to transfer
            recipient: EVM address (0x-prefixed)
            currency: Token symbol (default "USDC")
            metadata: Optional metadata (unused for crypto)

        Returns:
            PaymentResult with transaction hash and confirmation
        """
        try:
            tx_hash = self.executor.execute_payment(
                private_key=self.private_key,
                recipient=recipient,
                amount_usdc=float(amount)
            )

            # Wait for confirmation
            try:
                receipt = self.executor.wait_for_confirmation(tx_hash, timeout=18)
                confirmation = {
                    "block_number": receipt.get("blockNumber"),
                    "network": self.network,
                    "tx_hash": tx_hash
                }
            except TimeoutError:
                confirmation = {
                    "network": self.network,
                    "tx_hash": tx_hash,
                    "status": "pending"
                }

            return PaymentResult(
                success=True,
                transaction_id=tx_hash,
                amount=amount,
                currency=currency,
                provider=f"evm-{self.network}",
                confirmation=confirmation
            )

        except Exception as e:
            logger.error(f"Crypto payment failed: {e}")
            return PaymentResult(
                success=False,
                transaction_id="",
                amount=amount,
                currency=currency,
                provider=f"evm-{self.network}",
                error_message=str(e)
            )

    def verify(self, transaction_id: str) -> PaymentResult:
        """
        Verify a crypto transaction by checking its receipt.

        Args:
            transaction_id: Transaction hash (0x-prefixed)

        Returns:
            PaymentResult with current on-chain status
        """
        try:
            receipt = self.executor.wait_for_confirmation(
                transaction_id, timeout=5
            )
            return PaymentResult(
                success=receipt.get("status") == 1,
                transaction_id=transaction_id,
                amount=Decimal("0"),
                currency="USDC",
                provider=f"evm-{self.network}",
                confirmation=dict(receipt)
            )
        except Exception as e:
            return PaymentResult(
                success=False,
                transaction_id=transaction_id,
                amount=Decimal("0"),
                currency="USDC",
                provider=f"evm-{self.network}",
                error_message=str(e)
            )
