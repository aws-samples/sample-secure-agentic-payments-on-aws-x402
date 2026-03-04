"""
EVM Payment Executor for L2 Networks

This module implements blockchain payment execution on L2 networks (Base, Polygon).
It handles USDC token transfers using web3.py and eth-account for transaction signing.
Supports multi-RPC failover for resilience against endpoint unavailability.

Requirements: 5.1, 10.2
"""

from web3 import Web3
from eth_account import Account
from typing import List, Optional
import json
import logging

logger = logging.getLogger(__name__)

# USDC ERC-20 ABI (minimal interface for transfer function)
USDC_ABI = json.dumps([
    {
        "constant": False,
        "inputs": [
            {"name": "_to", "type": "address"},
            {"name": "_value", "type": "uint256"}
        ],
        "name": "transfer",
        "outputs": [{"name": "", "type": "bool"}],
        "type": "function"
    },
    {
        "constant": True,
        "inputs": [{"name": "_owner", "type": "address"}],
        "name": "balanceOf",
        "outputs": [{"name": "balance", "type": "uint256"}],
        "type": "function"
    },
    {
        "constant": True,
        "inputs": [],
        "name": "decimals",
        "outputs": [{"name": "", "type": "uint8"}],
        "type": "function"
    }
])


class EVMPaymentExecutor:
    """
    Execute USDC payments on L2 networks (Base, Polygon).

    Supports multi-RPC endpoint failover: if the primary endpoint is
    unreachable, automatically tries fallback endpoints.

    Requirements: 5.1, 10.2
    """

    # USDC contract addresses on supported networks
    USDC_ADDRESSES = {
        'ethereum': '0x0000000000000000000000000000000000000003',
        'base': '0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913',
        'base-sepolia': '0x0000000000000000000000000000000000000002',
        'polygon': '0x2791Bca1f2de4661ED88A30C99A7a9449Aa84174'
    }

    def __init__(self, network: str, rpc_endpoint: str, fallback_endpoints: Optional[List[str]] = None):
        """
        Initialize EVM payment executor with failover support.

        Args:
            network: Network name ("base", "polygon", etc.)
            rpc_endpoint: Primary HTTP(S) RPC endpoint URL
            fallback_endpoints: Optional list of fallback RPC endpoint URLs

        Raises:
            ValueError: If network is not supported
            ConnectionError: If no RPC endpoint is accessible
        """
        if network.lower() not in self.USDC_ADDRESSES:
            raise ValueError(
                f"Unsupported network: {network}. "
                f"Supported networks: {list(self.USDC_ADDRESSES.keys())}"
            )

        self.network = network.lower()

        # Build ordered list of endpoints to try
        all_endpoints = [rpc_endpoint]
        if fallback_endpoints:
            all_endpoints.extend(fallback_endpoints)

        # Try each endpoint until one connects
        self.web3 = None
        last_error = None
        for endpoint in all_endpoints:
            try:
                candidate = Web3(Web3.HTTPProvider(endpoint))
                if candidate.is_connected():
                    self.web3 = candidate
                    logger.info(f"Connected to RPC endpoint: {endpoint}")
                    break
                else:
                    logger.warning(f"RPC endpoint not responding: {endpoint}")
            except Exception as e:
                logger.warning(f"Failed to connect to RPC endpoint {endpoint}: {e}")
                last_error = e

        if self.web3 is None:
            raise ConnectionError(
                f"Failed to connect to any RPC endpoint for {network}. "
                f"Tried: {all_endpoints}. Last error: {last_error}"
            )

        self.usdc_contract = self._load_usdc_contract()

    def _load_usdc_contract(self):
        """Load USDC contract instance with ABI."""
        usdc_address = self.USDC_ADDRESSES[self.network]
        abi = json.loads(USDC_ABI)
        contract = self.web3.eth.contract(
            address=Web3.to_checksum_address(usdc_address),
            abi=abi
        )
        return contract

    def execute_payment(
        self,
        private_key: str,
        recipient: str,
        amount_usdc: float
    ) -> str:
        """
        Sign and broadcast USDC transfer transaction to L2 network.

        Args:
            private_key: Wallet private key (hex string)
            recipient: Recipient EVM address (0x-prefixed)
            amount_usdc: Amount of USDC to transfer (decimal)

        Returns:
            Transaction hash as hex string (0x-prefixed)

        Raises:
            ValueError: If private key or recipient address is invalid
            Exception: If transaction fails
        """
        try:
            if not private_key.startswith('0x'):
                private_key = '0x' + private_key
            account = Account.from_key(private_key)
        except Exception as e:
            raise ValueError(f"Invalid private key: {e}")

        try:
            recipient = Web3.to_checksum_address(recipient)
        except Exception as e:
            raise ValueError(f"Invalid recipient address: {e}")

        amount_wei = int(amount_usdc * 10**6)
        if amount_wei <= 0:
            raise ValueError(f"Amount must be positive, got: {amount_usdc}")

        nonce = self.web3.eth.get_transaction_count(account.address)

        try:
            gas_estimate = self.usdc_contract.functions.transfer(
                recipient, amount_wei
            ).estimate_gas({'from': account.address})
            gas_limit = int(gas_estimate * 1.2)
            gas_price = self.web3.eth.gas_price

            tx = self.usdc_contract.functions.transfer(
                recipient, amount_wei
            ).build_transaction({
                'from': account.address,
                'nonce': nonce,
                'gas': gas_limit,
                'gasPrice': gas_price,
                'chainId': self.web3.eth.chain_id
            })
        except Exception as e:
            raise Exception(f"Failed to build transaction: {e}")

        try:
            signed_tx = account.sign_transaction(tx)
        except Exception as e:
            raise Exception(f"Failed to sign transaction: {e}")

        try:
            tx_hash = self.web3.eth.send_raw_transaction(signed_tx.raw_transaction)
            return tx_hash.hex()
        except Exception as e:
            raise Exception(f"Failed to broadcast transaction: {e}")

    def wait_for_confirmation(
        self,
        tx_hash: str,
        timeout: int = 5
    ) -> dict:
        """
        Wait for transaction confirmation using web3 polling.

        Uses web3's built-in wait_for_transaction_receipt instead of
        manual time.sleep polling for cleaner resource usage.

        Args:
            tx_hash: Transaction hash (hex string)
            timeout: Maximum wait time in seconds (default: 5)

        Returns:
            Transaction receipt dictionary

        Raises:
            TimeoutError: If not confirmed within timeout
            ValueError: If transaction failed on-chain
        """
        if not tx_hash.startswith('0x'):
            tx_hash = '0x' + tx_hash

        try:
            receipt = self.web3.eth.wait_for_transaction_receipt(
                tx_hash, timeout=timeout, poll_latency=0.5
            )
        except Exception as e:
            if "timeout" in str(e).lower() or "TimeExhausted" in type(e).__name__:
                raise TimeoutError(
                    f"Transaction {tx_hash} not confirmed within {timeout}s"
                )
            raise

        if receipt.get('status') == 0:
            raise ValueError(
                f"Transaction {tx_hash} failed on-chain (status: 0)"
            )

        return dict(receipt)
