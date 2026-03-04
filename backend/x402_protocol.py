"""
x402 Payment Protocol Handler

This module implements the x402 payment protocol for HTTP 402 Payment Required responses.
It provides classes for parsing payment requests from 402 response headers and building
payment proofs for API retry requests.

Requirements: 1.1, 1.2, 1.3, 12.1, 12.3, 12.4
"""

from decimal import Decimal
from typing import Optional
import re
import json
import base64
import time


class X402PaymentRequest:
    """
    Parse 402 response headers into structured payment request.
    
    This class extracts payment details from HTTP 402 response headers following
    the x402 protocol specification. It validates all required fields and ensures
    payment parameters are within acceptable ranges.
    
    Attributes:
        amount: Payment amount in USDC (Decimal for precision)
        recipient: EVM address to receive payment (0x-prefixed hex)
        token: Payment token symbol (default "USDC")
        network: L2 network for payment (default "base")
        nonce: Optional nonce for replay protection
    
    Requirements: 1.1, 1.2, 1.3
    """
    
    def __init__(self, response_headers: dict):
        """
        Initialize payment request from 402 response headers.
        
        Extracts payment details from standard x402 headers:
        - X-Payment-Amount: Payment amount in USDC
        - X-Payment-Recipient: EVM address to receive payment
        - X-Payment-Token: Token symbol (optional, defaults to "USDC")
        - X-Payment-Network: L2 network (optional, defaults to "base")
        - X-Payment-Nonce: Nonce for replay protection (optional)
        
        Args:
            response_headers: Dictionary of HTTP response headers
        
        Requirements: 1.1, 1.2
        """
        self.amount = self._parse_amount(response_headers.get("X-Payment-Amount"))
        self.recipient = response_headers.get("X-Payment-Recipient")
        self.token = response_headers.get("X-Payment-Token", "USDC")
        self.network = response_headers.get("X-Payment-Network", "base")
        self.nonce = response_headers.get("X-Payment-Nonce")
    
    def _parse_amount(self, amount_str: Optional[str]) -> Optional[Decimal]:
        """
        Parse payment amount string to Decimal.
        
        Args:
            amount_str: Amount as string (e.g., "1.50")
        
        Returns:
            Decimal amount or None if parsing fails
        """
        if not amount_str:
            return None
        
        try:
            return Decimal(str(amount_str))
        except Exception:
            return None
    
    def _is_valid_address(self, address: Optional[str]) -> bool:
        """
        Validate EVM address format.
        
        Checks that address is:
        - Not None or empty
        - Starts with "0x"
        - Followed by exactly 40 hexadecimal characters (case-insensitive)
        
        Args:
            address: EVM address string to validate
        
        Returns:
            True if valid EVM address, False otherwise
        """
        if not address or not isinstance(address, str):
            return False
        
        # Remove any whitespace
        address = address.strip()
        
        # EVM address must be exactly 42 characters: "0x" + 40 hex chars
        if len(address) != 42:
            return False
        
        # Must start with "0x"
        if not address.startswith("0x"):
            return False
        
        # Remaining 40 characters must be valid hexadecimal
        hex_part = address[2:]
        try:
            int(hex_part, 16)
            return True
        except ValueError:
            return False
    
    def validate(self) -> tuple[bool, str]:
        """
        Validate payment request format against x402 specification.
        
        Validates:
        - Amount is present and positive (> 0)
        - Recipient is valid EVM address (0x + 40 hex chars)
        - Token is supported (currently only "USDC")
        - Network is supported ("base" or "polygon")
        
        Returns:
            Tuple of (success: bool, error_message: str)
            - (True, "") if validation passes
            - (False, "error description") if validation fails
        
        Requirements: 1.3
        """
        # Validate amount
        if not self.amount or self.amount <= 0:
            return False, "Invalid payment amount: must be positive"
        
        # Validate recipient address
        if not self.recipient or not self._is_valid_address(self.recipient):
            return False, "Invalid recipient address: must be valid EVM address (0x + 40 hex chars)"
        
        # Validate token
        if self.token not in ["USDC"]:
            return False, f"Unsupported payment token: {self.token} (only USDC supported)"
        
        # Validate network
        if self.network not in ["ethereum", "base", "polygon"]:
            return False, f"Unsupported network: {self.network} (supported: ethereum, base, polygon)"
        
        return True, ""



class X402PaymentProof:
    """
    Build payment proof for API retry after successful payment.
    
    This class constructs a payment proof from a blockchain transaction receipt,
    encoding all necessary information for the API provider to verify the payment
    independently. The proof includes transaction hash, block number, timestamp,
    and chain ID to prevent cross-chain replay attacks.
    
    Attributes:
        transaction_hash: Blockchain transaction hash (0x-prefixed hex)
        block_number: Block number where transaction was confirmed
        timestamp: Unix timestamp when proof was created
        chain_id: Chain ID to prevent cross-chain replay (base: 8453, polygon: 137)
    
    Requirements: 12.1, 12.3, 12.4
    """
    
    # Chain ID mapping for supported networks
    CHAIN_IDS = {
        'ethereum': 11155111,  # Ethereum Sepolia
        'base': 8453,          # Base mainnet
        'polygon': 137         # Polygon mainnet
    }
    
    def __init__(self, tx_receipt: dict, network: str):
        """
        Initialize payment proof from transaction receipt.
        
        Extracts transaction details from blockchain receipt and maps network
        to appropriate chain ID for cross-chain replay protection.
        
        Args:
            tx_receipt: Transaction receipt dictionary from web3 provider
                Expected keys: transactionHash, blockNumber
            network: Network name ("base" or "polygon")
        
        Requirements: 12.1
        """
        self.transaction_hash = tx_receipt.get("transactionHash", "")
        # Handle both hex string and HexBytes for transaction hash
        if hasattr(self.transaction_hash, 'hex'):
            self.transaction_hash = self.transaction_hash.hex()
        
        self.block_number = tx_receipt.get("blockNumber", 0)
        self.timestamp = int(time.time())
        self.chain_id = self._get_chain_id(network)
    
    def _get_chain_id(self, network: str) -> int:
        """
        Map network name to chain ID.
        
        Args:
            network: Network name ("base" or "polygon")
        
        Returns:
            Chain ID integer (base: 8453, polygon: 137)
            Returns 0 if network is unknown
        """
        return self.CHAIN_IDS.get(network.lower(), 0)
    
    def to_header_value(self) -> str:
        """
        Serialize proof for X-Payment-Proof header.
        
        Encodes payment proof as base64-encoded JSON for inclusion in
        HTTP request headers. The proof includes all information needed
        for independent verification by the API provider.
        
        Format:
        {
            "tx_hash": "0x...",
            "block": 12345,
            "timestamp": 1234567890,
            "chain_id": 8453
        }
        
        Returns:
            Base64-encoded JSON string suitable for HTTP header
        
        Requirements: 12.3, 12.4
        """
        proof_data = {
            "tx_hash": self.transaction_hash,
            "block": self.block_number,
            "timestamp": self.timestamp,
            "chain_id": self.chain_id
        }
        
        # Serialize to JSON and encode as base64
        json_str = json.dumps(proof_data)
        encoded = base64.b64encode(json_str.encode()).decode()
        
        return encoded
