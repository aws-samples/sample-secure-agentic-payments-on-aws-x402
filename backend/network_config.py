"""
Network configuration management for multi-chain support.

This module manages network configurations for different L2 networks,
loading settings from environment variables and mapping network names
to RPC endpoints and chain IDs. Supports multiple fallback RPC endpoints
per network for resilience.
"""

import os
from typing import Dict, List, Optional
from dataclasses import dataclass, field
import logging


logger = logging.getLogger(__name__)


@dataclass
class NetworkSettings:
    """Configuration for a specific blockchain network."""
    name: str
    rpc_endpoints: List[str]
    chain_id: int
    usdc_contract_address: str
    block_explorer_url: Optional[str] = None

    @property
    def rpc_endpoint(self) -> str:
        """Primary RPC endpoint (first in the list)."""
        return self.rpc_endpoints[0] if self.rpc_endpoints else ""


class NetworkConfig:
    """
    Manage network configurations for L2 blockchain networks.

    Loads configuration from environment variables and provides
    network-specific settings for payment execution. Supports
    comma-separated RPC endpoints for failover resilience.
    """

    # Default network configurations
    DEFAULT_NETWORKS = {
        'ethereum': NetworkSettings(
            name='ethereum',
            rpc_endpoints=['https://ethereum-sepolia-rpc.publicnode.com'],
            chain_id=11155111,
            usdc_contract_address='0x0000000000000000000000000000000000000003',
            block_explorer_url='https://sepolia.etherscan.io'
        ),
        'base': NetworkSettings(
            name='base',
            rpc_endpoints=['https://mainnet.base.org'],
            chain_id=8453,
            usdc_contract_address='0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913',
            block_explorer_url='https://basescan.org'
        ),
        'base-sepolia': NetworkSettings(
            name='base-sepolia',
            rpc_endpoints=['https://sepolia.base.org'],
            chain_id=84532,
            usdc_contract_address='0x0000000000000000000000000000000000000002',
            block_explorer_url='https://sepolia.basescan.org'
        ),
        'polygon': NetworkSettings(
            name='polygon',
            rpc_endpoints=['https://polygon-rpc.com'],
            chain_id=137,
            usdc_contract_address='0x2791Bca1f2de4661ED88A30C99A7a9449Aa84174',
            block_explorer_url='https://polygonscan.com'
        )
    }

    def __init__(self):
        """Initialize NetworkConfig. Loads from environment variables."""
        self.networks: Dict[str, NetworkSettings] = {}
        self._load_configurations()

    @staticmethod
    def _parse_endpoints(env_value: str, default: List[str]) -> List[str]:
        """Parse comma-separated RPC endpoints from env var value."""
        if not env_value:
            return list(default)
        endpoints = [e.strip() for e in env_value.split(',') if e.strip()]
        return endpoints if endpoints else list(default)

    def _load_configurations(self) -> None:
        """
        Load network configurations from environment variables.

        RPC endpoints support comma-separated values for failover:
          BASE_RPC_ENDPOINT=https://mainnet.base.org,https://base.llamarpc.com
        """
        network_defs = [
            ('ethereum', 'ETHEREUM'),
            ('base', 'BASE'),
            ('base-sepolia', 'BASE_SEPOLIA'),
            ('polygon', 'POLYGON'),
        ]

        for net_name, env_prefix in network_defs:
            defaults = self.DEFAULT_NETWORKS[net_name]
            self.networks[net_name] = NetworkSettings(
                name=net_name,
                rpc_endpoints=self._parse_endpoints(
                    os.getenv(f'{env_prefix}_RPC_ENDPOINT', ''),
                    defaults.rpc_endpoints
                ),
                chain_id=int(os.getenv(
                    f'{env_prefix}_CHAIN_ID',
                    str(defaults.chain_id)
                )),
                usdc_contract_address=os.getenv(
                    f'{env_prefix}_USDC_ADDRESS',
                    defaults.usdc_contract_address
                ),
                block_explorer_url=os.getenv(
                    f'{env_prefix}_EXPLORER_URL',
                    defaults.block_explorer_url
                )
            )

        logger.info(f"Loaded configurations for networks: {list(self.networks.keys())}")

    def get_network(self, network_name: str) -> Optional[NetworkSettings]:
        """Get network configuration by name."""
        network = self.networks.get(network_name.lower())
        if not network:
            logger.warning(f"Network '{network_name}' not found in configuration")
        return network

    def get_rpc_endpoint(self, network_name: str) -> Optional[str]:
        """Get primary RPC endpoint for network."""
        network = self.get_network(network_name)
        return network.rpc_endpoint if network else None

    def get_rpc_endpoints(self, network_name: str) -> List[str]:
        """Get all RPC endpoints for network (primary + fallbacks)."""
        network = self.get_network(network_name)
        return list(network.rpc_endpoints) if network else []

    def get_chain_id(self, network_name: str) -> Optional[int]:
        """Get chain ID for network."""
        network = self.get_network(network_name)
        return network.chain_id if network else None

    def get_usdc_address(self, network_name: str) -> Optional[str]:
        """Get USDC contract address for network."""
        network = self.get_network(network_name)
        return network.usdc_contract_address if network else None

    def is_supported(self, network_name: str) -> bool:
        """Check if network is supported."""
        return network_name.lower() in self.networks

    def get_supported_networks(self) -> list[str]:
        """Get list of supported network names."""
        return list(self.networks.keys())

    def get_explorer_url(
        self,
        network_name: str,
        transaction_hash: Optional[str] = None
    ) -> Optional[str]:
        """Get block explorer URL for network, optionally with tx hash."""
        network = self.get_network(network_name)
        if not network or not network.block_explorer_url:
            return None
        if transaction_hash:
            return f"{network.block_explorer_url}/tx/{transaction_hash}"
        return network.block_explorer_url

    def validate_network(self, network_name: str) -> tuple[bool, str]:
        """Validate network configuration."""
        if not self.is_supported(network_name):
            return False, f"Network '{network_name}' is not supported"
        network = self.get_network(network_name)
        if not network:
            return False, f"Network '{network_name}' configuration not found"
        if not network.rpc_endpoints:
            return False, f"RPC endpoint not configured for network '{network_name}'"
        if not network.usdc_contract_address:
            return False, f"USDC contract address not configured for network '{network_name}'"
        if network.chain_id <= 0:
            return False, f"Invalid chain ID for network '{network_name}'"
        return True, ""
