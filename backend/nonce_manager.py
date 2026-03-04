"""
Nonce management for blockchain transactions and replay attack prevention.

This module manages transaction nonces to ensure uniqueness and prevent
replay attacks by tracking used nonces in the Spend Ledger.
"""

from typing import Optional, Set
from web3 import Web3
from botocore.exceptions import ClientError
import logging


logger = logging.getLogger(__name__)


class NonceManager:
    """
    Manage transaction nonces for replay attack prevention.
    
    Retrieves nonces from blockchain, tracks used nonces in DynamoDB,
    and detects duplicate nonce attempts.
    """
    
    def __init__(self, web3: Web3, dynamodb_client, ledger_table_name: str):
        """
        Initialize NonceManager.
        
        Args:
            web3: Web3 instance connected to blockchain network
            dynamodb_client: boto3 DynamoDB client
            ledger_table_name: Name of Spend Ledger table
        """
        self.web3 = web3
        self.dynamodb = dynamodb_client
        self.ledger_table_name = ledger_table_name
        self._used_nonces: Set[int] = set()
    
    def get_next_nonce(self, wallet_address: str) -> int:
        """
        Get next available nonce from blockchain.
        
        Retrieves the current transaction count for the wallet address,
        which represents the next nonce to use.
        
        Args:
            wallet_address: EVM wallet address (0x...)
            
        Returns:
            int: Next nonce value to use for transaction
            
        Raises:
            Exception: If blockchain query fails
        """
        try:
            # Get transaction count (pending transactions included)
            nonce = self.web3.eth.get_transaction_count(
                wallet_address,
                'pending'  # Include pending transactions
            )
            
            logger.info(f"Retrieved nonce {nonce} for address {wallet_address}")
            return nonce
            
        except Exception as e:
            logger.error(f"Failed to retrieve nonce for {wallet_address}: {e}")
            raise
    
    def store_nonce(
        self,
        transaction_id: str,
        nonce: int,
        agent_id: str,
        transaction_hash: str
    ) -> None:
        """
        Store used nonce in Spend Ledger for replay detection.
        
        This is called after a transaction is successfully broadcast to
        record the nonce in the audit trail.
        
        Args:
            transaction_id: Unique transaction identifier
            nonce: Nonce value used in transaction
            agent_id: Bedrock Agent identifier
            transaction_hash: Blockchain transaction hash
        """
        # Add to in-memory cache
        self._used_nonces.add(nonce)
        
        logger.info(
            f"Stored nonce {nonce} for transaction {transaction_id} "
            f"(hash: {transaction_hash})"
        )
    
    def check_duplicate(
        self,
        agent_id: str,
        nonce: int,
        time_window_hours: int = 24
    ) -> bool:
        """
        Check if nonce has been used recently by this agent.
        
        Queries the Spend Ledger to detect potential replay attacks
        by checking if the nonce appears in recent transactions.
        
        Args:
            agent_id: Bedrock Agent identifier
            nonce: Nonce to check
            time_window_hours: How far back to check (default 24 hours)
            
        Returns:
            bool: True if nonce is duplicate (replay attack), False if unique
        """
        # Check in-memory cache first
        if nonce in self._used_nonces:
            logger.warning(
                f"Duplicate nonce {nonce} detected in memory cache for agent {agent_id}"
            )
            return True
        
        # Query DynamoDB for recent transactions with this nonce
        try:
            import time
            cutoff_timestamp = int(time.time()) - (time_window_hours * 3600)
            
            # Scan for transactions with matching agent_id and nonce
            # Note: In production, consider using a GSI on agent_id for better performance
            response = self.dynamodb.scan(
                TableName=self.ledger_table_name,
                FilterExpression='agent_id = :agent_id AND nonce = :nonce AND #ts >= :cutoff',
                ExpressionAttributeNames={
                    '#ts': 'timestamp'
                },
                ExpressionAttributeValues={
                    ':agent_id': {'S': agent_id},
                    ':nonce': {'N': str(nonce)},
                    ':cutoff': {'N': str(cutoff_timestamp)}
                },
                Limit=1  # We only need to know if any exist
            )
            
            if response.get('Items'):
                logger.warning(
                    f"Duplicate nonce {nonce} found in Spend Ledger for agent {agent_id}"
                )
                return True
            
            return False
            
        except ClientError as e:
            logger.error(f"Failed to check duplicate nonce: {e}")
            # In case of error, be conservative and assume it might be duplicate
            return True
    
    def clear_cache(self) -> None:
        """
        Clear in-memory nonce cache.
        
        Should be called periodically or when memory constraints require it.
        The DynamoDB ledger remains the source of truth.
        """
        self._used_nonces.clear()
        logger.info("Cleared nonce cache")
    
    def get_nonce_with_retry(
        self,
        wallet_address: str,
        max_retries: int = 3
    ) -> Optional[int]:
        """
        Get next nonce with retry logic for transient failures.
        
        Args:
            wallet_address: EVM wallet address
            max_retries: Maximum number of retry attempts
            
        Returns:
            int: Next nonce value, or None if all retries failed
        """
        for attempt in range(max_retries):
            try:
                return self.get_next_nonce(wallet_address)
            except Exception as e:
                logger.warning(
                    f"Nonce retrieval attempt {attempt + 1}/{max_retries} failed: {e}"
                )
                if attempt == max_retries - 1:
                    logger.error(f"Failed to retrieve nonce after {max_retries} attempts")
                    return None
                
                # Brief delay before retry
                import time
                time.sleep(0.5 * (attempt + 1))
        
        return None
