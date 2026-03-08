"""
Stripe Payment Adapter — Tokenized card payments via Stripe.

This adapter demonstrates how the Spend Governor can execute payments
through traditional card rails using Stripe's PaymentIntent API.

In production, the tokenized card ID and Stripe API key would be
stored in AWS Secrets Manager, never accessible to the agent.

Note: This is a reference implementation. To use it, install the
stripe package: `pip install stripe`

Requirements: 5.1
"""

import logging
from decimal import Decimal
from typing import Optional

from backend.payment_adapter import PaymentAdapter, PaymentResult

logger = logging.getLogger(__name__)


class StripeAdapter(PaymentAdapter):
    """
    Payment adapter for tokenized card payments via Stripe.

    Uses Stripe PaymentIntents to charge a stored payment method.
    The payment method token and API key are retrieved from
    AWS Secrets Manager by the Spend Governor before instantiation.

    Args:
        api_key: Stripe secret API key (from Secrets Manager)
        payment_method_id: Tokenized card ID (e.g., "pm_abc123")
        default_currency: Default currency code (default "usd")
    """

    def __init__(
        self,
        api_key: str,
        payment_method_id: str,
        default_currency: str = "usd"
    ):
        self.api_key = api_key
        self.payment_method_id = payment_method_id
        self.default_currency = default_currency

    def pay(
        self,
        amount: Decimal,
        recipient: str,
        currency: str = "usd",
        metadata: Optional[dict] = None
    ) -> PaymentResult:
        """
        Create and confirm a Stripe PaymentIntent.

        Args:
            amount: Payment amount (converted to cents for Stripe)
            recipient: Merchant identifier or description
            currency: ISO currency code (default "usd")
            metadata: Optional metadata attached to the PaymentIntent

        Returns:
            PaymentResult with Stripe PaymentIntent ID
        """
        try:
            import stripe
            stripe.api_key = self.api_key

            amount_cents = int(amount * 100)

            intent_params = {
                "amount": amount_cents,
                "currency": currency or self.default_currency,
                "payment_method": self.payment_method_id,
                "confirm": True,
                "automatic_payment_methods": {
                    "enabled": True,
                    "allow_redirects": "never"
                },
                "metadata": metadata or {"recipient": recipient}
            }

            payment_intent = stripe.PaymentIntent.create(**intent_params)

            return PaymentResult(
                success=payment_intent.status == "succeeded",
                transaction_id=payment_intent.id,
                amount=amount,
                currency=currency,
                provider="stripe",
                confirmation={
                    "status": payment_intent.status,
                    "payment_intent_id": payment_intent.id,
                    "charge_id": (
                        payment_intent.latest_charge
                        if hasattr(payment_intent, "latest_charge")
                        else None
                    )
                }
            )

        except ImportError:
            logger.error("stripe package not installed. Run: pip install stripe")
            return PaymentResult(
                success=False,
                transaction_id="",
                amount=amount,
                currency=currency,
                provider="stripe",
                error_message="stripe package not installed"
            )
        except Exception as e:
            logger.error(f"Stripe payment failed: {e}")
            return PaymentResult(
                success=False,
                transaction_id="",
                amount=amount,
                currency=currency,
                provider="stripe",
                error_message=str(e)
            )

    def verify(self, transaction_id: str) -> PaymentResult:
        """
        Retrieve and verify a Stripe PaymentIntent.

        Args:
            transaction_id: Stripe PaymentIntent ID (e.g., "pi_xxx")

        Returns:
            PaymentResult with current PaymentIntent status
        """
        try:
            import stripe
            stripe.api_key = self.api_key

            intent = stripe.PaymentIntent.retrieve(transaction_id)

            return PaymentResult(
                success=intent.status == "succeeded",
                transaction_id=transaction_id,
                amount=Decimal(str(intent.amount / 100)),
                currency=intent.currency,
                provider="stripe",
                confirmation={"status": intent.status}
            )

        except ImportError:
            return PaymentResult(
                success=False,
                transaction_id=transaction_id,
                amount=Decimal("0"),
                currency="usd",
                provider="stripe",
                error_message="stripe package not installed"
            )
        except Exception as e:
            return PaymentResult(
                success=False,
                transaction_id=transaction_id,
                amount=Decimal("0"),
                currency="usd",
                provider="stripe",
                error_message=str(e)
            )
