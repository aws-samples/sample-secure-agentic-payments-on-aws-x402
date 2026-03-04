"""
Agent authorization for Bedrock Agent invocations.

This module validates that payment requests originate from authorized
Bedrock Agent ARNs to prevent unauthorized access.
"""

import os
import re
from typing import Set, Optional
import logging


logger = logging.getLogger(__name__)


class AgentAuthorizer:
    """
    Authorize Bedrock Agent invocations.
    
    Validates caller ARNs against an authorized list to ensure only
    approved agents can invoke payment functionality.
    """
    
    def __init__(self, authorized_arns: Optional[Set[str]] = None):
        """
        Initialize AgentAuthorizer.
        
        Args:
            authorized_arns: Set of authorized Bedrock Agent ARNs
                           If not provided, loads from environment variable
        """
        if authorized_arns is not None:
            self.authorized_arns = authorized_arns
        else:
            self.authorized_arns = self._load_authorized_arns()
        
        logger.info(f"Initialized AgentAuthorizer with {len(self.authorized_arns)} authorized ARNs")
    
    def _load_authorized_arns(self) -> Set[str]:
        """
        Load authorized ARNs from environment variable.
        
        Environment variable format:
        AUTHORIZED_AGENT_ARNS: Comma-separated list of ARNs
        
        Returns:
            set: Set of authorized ARN strings
        """
        arns_str = os.getenv('AUTHORIZED_AGENT_ARNS', '')
        
        if not arns_str:
            logger.warning("No authorized agent ARNs configured")
            return set()
        
        # Split by comma and strip whitespace
        arns = {arn.strip() for arn in arns_str.split(',') if arn.strip()}
        
        logger.info(f"Loaded {len(arns)} authorized ARNs from environment")
        return arns
    
    def is_valid_arn_format(self, arn: str) -> bool:
        """
        Validate ARN format.
        
        Args:
            arn: ARN string to validate
            
        Returns:
            bool: True if valid ARN format, False otherwise
        """
        if not arn:
            return False
        
        # AWS ARN format: arn:partition:service:region:account-id:resource
        # For Bedrock Agent: arn:aws:bedrock:region:account-id:agent/agent-id
        pattern = r'^arn:aws:bedrock:[a-z0-9-]+:\d{12}:agent/[A-Z0-9]+$'
        
        return bool(re.match(pattern, arn))
    
    def validate_agent_arn(
        self,
        caller_arn: str,
        log_unauthorized: bool = True
    ) -> tuple[bool, str]:
        """
        Validate that caller ARN is authorized.
        
        Args:
            caller_arn: ARN of the calling agent
            log_unauthorized: Whether to log unauthorized attempts
            
        Returns:
            tuple: (is_authorized, error_message)
        """
        # Validate ARN format
        if not self.is_valid_arn_format(caller_arn):
            error_msg = f"Invalid ARN format: {caller_arn}"
            if log_unauthorized:
                logger.warning(error_msg)
            return False, error_msg
        
        # Check if ARN is in authorized list
        if caller_arn not in self.authorized_arns:
            error_msg = f"Agent ARN not authorized: {caller_arn}"
            if log_unauthorized:
                logger.warning(error_msg)
            return False, error_msg
        
        logger.info(f"Agent ARN authorized: {caller_arn}")
        return True, ""
    
    def is_authorized(self, caller_arn: str) -> bool:
        """
        Check if caller ARN is authorized (simple boolean check).
        
        Args:
            caller_arn: ARN of the calling agent
            
        Returns:
            bool: True if authorized, False otherwise
        """
        is_valid, _ = self.validate_agent_arn(caller_arn, log_unauthorized=False)
        return is_valid
    
    def add_authorized_arn(self, arn: str) -> tuple[bool, str]:
        """
        Add an ARN to the authorized list.
        
        Args:
            arn: ARN to add
            
        Returns:
            tuple: (success, error_message)
        """
        if not self.is_valid_arn_format(arn):
            return False, f"Invalid ARN format: {arn}"
        
        if arn in self.authorized_arns:
            return False, f"ARN already authorized: {arn}"
        
        self.authorized_arns.add(arn)
        logger.info(f"Added authorized ARN: {arn}")
        
        return True, ""
    
    def remove_authorized_arn(self, arn: str) -> tuple[bool, str]:
        """
        Remove an ARN from the authorized list.
        
        Args:
            arn: ARN to remove
            
        Returns:
            tuple: (success, error_message)
        """
        if arn not in self.authorized_arns:
            return False, f"ARN not found in authorized list: {arn}"
        
        self.authorized_arns.remove(arn)
        logger.info(f"Removed authorized ARN: {arn}")
        
        return True, ""
    
    def get_authorized_arns(self) -> Set[str]:
        """
        Get set of all authorized ARNs.
        
        Returns:
            set: Set of authorized ARN strings
        """
        return self.authorized_arns.copy()
    
    def get_authorized_count(self) -> int:
        """
        Get count of authorized ARNs.
        
        Returns:
            int: Number of authorized ARNs
        """
        return len(self.authorized_arns)
    
    def extract_agent_id(self, arn: str) -> Optional[str]:
        """
        Extract agent ID from ARN.
        
        Args:
            arn: Bedrock Agent ARN
            
        Returns:
            str: Agent ID if valid ARN, None otherwise
        """
        if not self.is_valid_arn_format(arn):
            return None
        
        # Extract agent ID from ARN (last part after 'agent/')
        parts = arn.split('/')
        if len(parts) >= 2:
            return parts[-1]
        
        return None
    
    def log_unauthorized_attempt(
        self,
        caller_arn: str,
        target_url: str,
        additional_context: Optional[dict] = None
    ) -> None:
        """
        Log unauthorized access attempt with details.
        
        Args:
            caller_arn: ARN of unauthorized caller
            target_url: Target URL that was attempted
            additional_context: Optional additional context to log
        """
        log_data = {
            "event": "unauthorized_agent_attempt",
            "caller_arn": caller_arn,
            "target_url": target_url,
            "severity": "security"
        }
        
        if additional_context:
            log_data.update(additional_context)
        
        logger.error(f"Unauthorized agent attempt: {log_data}")
