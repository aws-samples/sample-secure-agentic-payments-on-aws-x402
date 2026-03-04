"""
Token validation for approved payment tokens.

This module validates token contract addresses against approved lists
per network to ensure only authorized tokens are used for payments.
"""

import re
from typing import Dict, Set, Optional
import logging


logger = logging.getLogger(__name__)


class TokenValidator:
    """
    Validate payment tokens against approved lists.
    
    Ensures only approved token contract addresses are used for payments
    on each network, preventing unauthorized token usage.
    """
    
    # Default approved tokens per network
    DEFAULT_APPROVED_TOKENS = {
        'base': {
            'USDC': '0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913'
        },
        'polygon': {
            'USDC': '0x2791Bca1f2de4661ED88A30C99A7a9449Aa84174'
        }
    }
    
    def __init__(self, approved_tokens: Optional[Dict[str, Dict[str, str]]] = None):
        """
        Initialize TokenValidator.
        
        Args:
            approved_tokens: Optional dict mapping network names to token configs
                           Format: {'network': {'TOKEN_SYMBOL': 'contract_address'}}
                           If not provided, uses default approved tokens
        """
        self.approved_tokens = approved_tokens or self.DEFAULT_APPROVED_TOKENS
        self._normalize_addresses()
        
        logger.info(
            f"Initialized TokenValidator with {len(self.approved_tokens)} networks"
        )
    
    def _normalize_addresses(self) -> None:
        """Normalize all contract addresses to lowercase for comparison."""
        for network in self.approved_tokens:
            self.approved_tokens[network] = {
                symbol: address.lower()
                for symbol, address in self.approved_tokens[network].items()
            }
    
    def is_valid_address(self, address: str) -> bool:
        """
        Check if string is a valid EVM address format.
        
        Args:
            address: Address string to validate
            
        Returns:
            bool: True if valid EVM address format, False otherwise
        """
        if not address:
            return False
        
        # EVM address: 0x followed by 40 hexadecimal characters
        pattern = r'^0x[a-fA-F0-9]{40}$'
        return bool(re.match(pattern, address))
    
    def validate_token(
        self,
        token_symbol: str,
        contract_address: str,
        network: str
    ) -> tuple[bool, str]:
        """
        Validate token contract address against approved list for network.
        
        Args:
            token_symbol: Token symbol (e.g., 'USDC')
            contract_address: Contract address to validate
            network: Network name (e.g., 'base', 'polygon')
            
        Returns:
            tuple: (is_valid, error_message)
        """
        # Normalize inputs
        token_symbol = token_symbol.upper()
        contract_address = contract_address.lower()
        network = network.lower()
        
        # Check if address format is valid
        if not self.is_valid_address(contract_address):
            return False, f"Invalid contract address format: {contract_address}"
        
        # Check if network is supported
        if network not in self.approved_tokens:
            return False, f"Network '{network}' is not supported"
        
        # Check if token is approved for this network
        approved_tokens_for_network = self.approved_tokens[network]
        
        if token_symbol not in approved_tokens_for_network:
            return False, f"Token '{token_symbol}' is not approved for network '{network}'"
        
        # Verify contract address matches approved address
        approved_address = approved_tokens_for_network[token_symbol]
        
        if contract_address != approved_address:
            return False, (
                f"Contract address mismatch for {token_symbol} on {network}. "
                f"Expected: {approved_address}, Got: {contract_address}"
            )
        
        return True, ""
    
    def get_approved_address(
        self,
        token_symbol: str,
        network: str
    ) -> Optional[str]:
        """
        Get approved contract address for token on network.
        
        Args:
            token_symbol: Token symbol (e.g., 'USDC')
            network: Network name (e.g., 'base', 'polygon')
            
        Returns:
            str: Contract address if approved, None otherwise
        """
        token_symbol = token_symbol.upper()
        network = network.lower()
        
        if network not in self.approved_tokens:
            logger.warning(f"Network '{network}' not found in approved tokens")
            return None
        
        return self.approved_tokens[network].get(token_symbol)
    
    def is_token_approved(
        self,
        token_symbol: str,
        network: str
    ) -> bool:
        """
        Check if token is approved for network.
        
        Args:
            token_symbol: Token symbol (e.g., 'USDC')
            network: Network name (e.g., 'base', 'polygon')
            
        Returns:
            bool: True if token is approved, False otherwise
        """
        return self.get_approved_address(token_symbol, network) is not None
    
    def get_approved_tokens_for_network(self, network: str) -> Dict[str, str]:
        """
        Get all approved tokens for a network.
        
        Args:
            network: Network name (e.g., 'base', 'polygon')
            
        Returns:
            dict: Mapping of token symbols to contract addresses
        """
        network = network.lower()
        return self.approved_tokens.get(network, {})
    
    def get_supported_networks(self) -> list[str]:
        """
        Get list of networks with approved tokens.
        
        Returns:
            list: Network names
        """
        return list(self.approved_tokens.keys())
    
    def add_approved_token(
        self,
        token_symbol: str,
        contract_address: str,
        network: str
    ) -> tuple[bool, str]:
        """
        Add a new approved token for a network.
        
        Args:
            token_symbol: Token symbol (e.g., 'USDC')
            contract_address: Contract address
            network: Network name (e.g., 'base', 'polygon')
            
        Returns:
            tuple: (success, error_message)
        """
        # Validate address format
        if not self.is_valid_address(contract_address):
            return False, f"Invalid contract address format: {contract_address}"
        
        # Normalize inputs
        token_symbol = token_symbol.upper()
        contract_address = contract_address.lower()
        network = network.lower()
        
        # Initialize network if not exists
        if network not in self.approved_tokens:
            self.approved_tokens[network] = {}
        
        # Add token
        self.approved_tokens[network][token_symbol] = contract_address
        
        logger.info(
            f"Added approved token {token_symbol} ({contract_address}) "
            f"for network {network}"
        )
        
        return True, ""
    
    def remove_approved_token(
        self,
        token_symbol: str,
        network: str
    ) -> tuple[bool, str]:
        """
        Remove an approved token from a network.
        
        Args:
            token_symbol: Token symbol (e.g., 'USDC')
            network: Network name (e.g., 'base', 'polygon')
            
        Returns:
            tuple: (success, error_message)
        """
        token_symbol = token_symbol.upper()
        network = network.lower()
        
        if network not in self.approved_tokens:
            return False, f"Network '{network}' not found"
        
        if token_symbol not in self.approved_tokens[network]:
            return False, f"Token '{token_symbol}' not found for network '{network}'"
        
        del self.approved_tokens[network][token_symbol]
        
        logger.info(
            f"Removed approved token {token_symbol} from network {network}"
        )
        
        return True, ""
