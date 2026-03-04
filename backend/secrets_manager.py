"""
SecretsManager helper for retrieving wallet keys with IAM authentication.

This module provides secure access to wallet private keys stored in AWS Secrets Manager,
ensuring keys are never cached and are only retrieved when needed for payment execution.
"""

import json
import boto3
from botocore.exceptions import ClientError
from typing import Dict, Any


class SecretsManagerError(Exception):
    """Raised when Secrets Manager operations fail."""
    pass


class SecretsManager:
    """
    Helper class for retrieving wallet keys from AWS Secrets Manager.
    
    Implements lazy loading with no caching to prevent key exfiltration.
    Uses IAM role-based authentication for secure access.
    """
    
    def __init__(self, secret_name: str, region_name: str = "us-east-1"):
        """
        Initialize SecretsManager helper.
        
        Args:
            secret_name: Name of the secret in AWS Secrets Manager
            region_name: AWS region where secret is stored
        """
        self.secret_name = secret_name
        self.region_name = region_name
        self._client = None
    
    @property
    def client(self):
        """Lazy initialization of boto3 client."""
        if self._client is None:
            self._client = boto3.client('secretsmanager', region_name=self.region_name)
        return self._client
    
    def get_wallet_key(self) -> str:
        """
        Retrieve wallet private key from Secrets Manager.
        
        This method uses IAM role-based authentication and does not cache
        the key in memory. Each call retrieves the key fresh from Secrets Manager.
        
        Returns:
            str: Wallet private key (hex string starting with 0x)
            
        Raises:
            SecretsManagerError: If key retrieval fails for any reason
        """
        try:
            response = self.client.get_secret_value(SecretId=self.secret_name)
            
            # Parse secret string as JSON
            if 'SecretString' in response:
                secret_data = json.loads(response['SecretString'])
                wallet_key = secret_data.get('wallet_private_key')
                
                if not wallet_key:
                    raise SecretsManagerError(
                        f"Secret '{self.secret_name}' does not contain 'wallet_private_key' field"
                    )
                
                return wallet_key
            else:
                raise SecretsManagerError(
                    f"Secret '{self.secret_name}' does not contain SecretString"
                )
                
        except ClientError as e:
            error_code = e.response['Error']['Code']
            error_message = e.response['Error']['Message']
            
            if error_code == 'ResourceNotFoundException':
                raise SecretsManagerError(
                    f"Secret '{self.secret_name}' not found in region '{self.region_name}'"
                ) from e
            elif error_code == 'AccessDeniedException':
                raise SecretsManagerError(
                    f"Access denied to secret '{self.secret_name}'. Check IAM permissions."
                ) from e
            elif error_code == 'InvalidRequestException':
                raise SecretsManagerError(
                    f"Invalid request for secret '{self.secret_name}': {error_message}"
                ) from e
            else:
                raise SecretsManagerError(
                    f"Failed to retrieve secret '{self.secret_name}': {error_message}"
                ) from e
        except json.JSONDecodeError as e:
            raise SecretsManagerError(
                f"Secret '{self.secret_name}' contains invalid JSON"
            ) from e
        except Exception as e:
            raise SecretsManagerError(
                f"Unexpected error retrieving secret '{self.secret_name}': {str(e)}"
            ) from e
    
    def get_secret_config(self) -> Dict[str, Any]:
        """
        Retrieve complete secret configuration including network endpoints and contract addresses.
        
        Returns:
            dict: Complete secret configuration with keys:
                - wallet_private_key: Private key for signing transactions
                - wallet_address: Public address of the wallet
                - network_rpc_endpoints: Dict mapping network names to RPC URLs
                - usdc_contract_addresses: Dict mapping network names to USDC contract addresses
                
        Raises:
            SecretsManagerError: If secret retrieval or parsing fails
        """
        try:
            response = self.client.get_secret_value(SecretId=self.secret_name)
            
            if 'SecretString' in response:
                secret_data = json.loads(response['SecretString'])
                
                # Validate required fields
                required_fields = ['wallet_private_key', 'wallet_address']
                missing_fields = [f for f in required_fields if f not in secret_data]
                
                if missing_fields:
                    raise SecretsManagerError(
                        f"Secret missing required fields: {', '.join(missing_fields)}"
                    )
                
                return secret_data
            else:
                raise SecretsManagerError(
                    f"Secret '{self.secret_name}' does not contain SecretString"
                )
                
        except ClientError as e:
            error_code = e.response['Error']['Code']
            error_message = e.response['Error']['Message']
            raise SecretsManagerError(
                f"Failed to retrieve secret config: {error_message}"
            ) from e
        except json.JSONDecodeError as e:
            raise SecretsManagerError(
                f"Secret contains invalid JSON"
            ) from e
