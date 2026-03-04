"""
Budget Manager for Autonomous Payment Governor

This module implements atomic budget management using DynamoDB conditional updates
to enforce daily spending limits per agent. It ensures that budget allocation and
release operations are atomic to prevent race conditions under concurrent requests.

Requirements: 3.1, 3.2, 3.3
"""

from decimal import Decimal
from datetime import datetime
from typing import Tuple
from botocore.exceptions import ClientError
import time


class BudgetManager:
    """
    Manage daily spending limits with atomic DynamoDB operations.
    
    This class provides atomic budget allocation and release operations using
    DynamoDB conditional updates. It ensures that agents cannot exceed their
    daily spending limits even under concurrent payment requests.
    
    The budget counter is tracked per agent per day (UTC), with automatic
    reset at midnight UTC through the date-based partition key.
    
    Attributes:
        dynamodb: Boto3 DynamoDB client for table operations
        table_name: Name of the budget counter DynamoDB table
    
    Requirements: 3.1, 3.2, 3.3
    """
    
    def __init__(self, dynamodb_client, table_name: str = "payment_governor_budgets"):
        """
        Initialize BudgetManager with DynamoDB client.
        
        Args:
            dynamodb_client: Boto3 DynamoDB client (low-level client, not resource)
            table_name: Name of the budget counter table (default: payment_governor_budgets)
        """
        self.dynamodb = dynamodb_client
        self.table_name = table_name
    
    def allocate_budget(
        self,
        agent_id: str,
        amount: Decimal,
        daily_limit: Decimal
    ) -> Tuple[bool, str]:
        """
        Atomically check and increment budget counter.
        
        This method performs an atomic read-check-write operation using DynamoDB's
        conditional update. It increments the spent_amount only if the new total
        would not exceed the daily_limit. This prevents race conditions where
        multiple concurrent requests could cause overspending.
        
        The operation:
        1. Attempts to ADD amount to spent_amount
        2. Only succeeds if: spent_amount + amount <= daily_limit
        3. Also sets daily_limit and last_updated timestamp
        4. Creates the item if it doesn't exist (first payment of the day)
        
        Args:
            agent_id: Unique identifier for the Bedrock Agent
            amount: Amount to allocate in USDC (must be positive)
            daily_limit: Maximum allowed spending per day in USDC
        
        Returns:
            Tuple of (success: bool, error_message: str)
            - (True, "") if budget allocated successfully
            - (False, "Daily budget limit exceeded") if allocation would exceed limit
        
        Raises:
            ClientError: For DynamoDB errors other than ConditionalCheckFailedException
        
        Requirements: 3.1, 3.2
        """
        # Get current date in UTC for partition key
        today = datetime.utcnow().strftime("%Y-%m-%d")
        
        try:
            response = self.dynamodb.update_item(
                TableName=self.table_name,
                Key={
                    'agent_id': {'S': agent_id},
                    'date': {'S': today}
                },
                # ADD atomically increments spent_amount (creates with 0 if not exists)
                # SET updates daily_limit and last_updated
                UpdateExpression='ADD spent_amount :amount SET daily_limit = :limit, last_updated = :now, currency = :currency',
                # Condition: either item doesn't exist OR current spent is within remaining budget
                ConditionExpression='attribute_not_exists(spent_amount) OR spent_amount <= :remaining',
                ExpressionAttributeValues={
                    ':amount': {'N': str(amount)},
                    ':remaining': {'N': str(daily_limit - amount)},
                    ':limit': {'N': str(daily_limit)},
                    ':now': {'N': str(int(time.time()))},
                    ':currency': {'S': 'USDC'}
                },
                ReturnValues='ALL_NEW'
            )
            return True, ""
        
        except ClientError as e:
            # ConditionalCheckFailedException means budget would be exceeded
            if e.response['Error']['Code'] == 'ConditionalCheckFailedException':
                return False, "Daily budget limit exceeded"
            # Re-raise other errors (network issues, permissions, etc.)
            raise
    
    def release_budget(self, agent_id: str, amount: Decimal) -> None:
        """
        Decrement budget counter when payment fails.
        
        This method atomically decrements the spent_amount to release budget
        that was allocated but not actually spent due to payment failure.
        This ensures accurate budget tracking and allows retry attempts.
        
        The operation uses ADD with a negative value to atomically decrement.
        If the item doesn't exist (shouldn't happen in normal flow), this
        operation will create it with a negative value, which is acceptable
        as it represents a rollback.
        
        Args:
            agent_id: Unique identifier for the Bedrock Agent
            amount: Amount to release in USDC (will be negated internally)
        
        Note:
            This method does not return a value or raise exceptions for
            missing items, as it's called during error handling paths
            where we want to be resilient.
        
        Requirements: 3.3
        """
        # Get current date in UTC for partition key
        today = datetime.utcnow().strftime("%Y-%m-%d")
        
        try:
            self.dynamodb.update_item(
                TableName=self.table_name,
                Key={
                    'agent_id': {'S': agent_id},
                    'date': {'S': today}
                },
                # ADD with negative value atomically decrements
                UpdateExpression='ADD spent_amount :amount SET last_updated = :now',
                ExpressionAttributeValues={
                    ':amount': {'N': str(-amount)},  # Negative to decrement
                    ':now': {'N': str(int(time.time()))}
                }
            )
        except ClientError:
            # Silently handle errors during rollback to avoid masking original error
            # In production, this should be logged for monitoring
            pass
