"""
Unit tests for BudgetManager class.

Tests atomic budget allocation and release operations with mocked DynamoDB.
"""

import pytest
from decimal import Decimal
from datetime import datetime
from botocore.exceptions import ClientError
from unittest.mock import Mock, MagicMock
import time

from backend.budget_manager import BudgetManager


class TestBudgetManager:
    """Test suite for BudgetManager class."""
    
    @pytest.fixture
    def mock_dynamodb(self):
        """Create mock DynamoDB client."""
        return Mock()
    
    @pytest.fixture
    def budget_manager(self, mock_dynamodb):
        """Create BudgetManager instance with mock client."""
        return BudgetManager(mock_dynamodb, table_name="test_budgets")
    
    def test_allocate_budget_success(self, budget_manager, mock_dynamodb):
        """Test successful budget allocation within limit."""
        # Arrange
        mock_dynamodb.update_item.return_value = {
            'Attributes': {
                'agent_id': {'S': 'agent-123'},
                'date': {'S': '2024-01-15'},
                'spent_amount': {'N': '10.50'},
                'daily_limit': {'N': '100.00'}
            }
        }
        
        # Act
        success, error = budget_manager.allocate_budget(
            agent_id='agent-123',
            amount=Decimal('10.50'),
            daily_limit=Decimal('100.00')
        )
        
        # Assert
        assert success is True
        assert error == ""
        mock_dynamodb.update_item.assert_called_once()
        
        # Verify call parameters
        call_args = mock_dynamodb.update_item.call_args
        assert call_args[1]['TableName'] == 'test_budgets'
        assert call_args[1]['Key']['agent_id']['S'] == 'agent-123'
        assert call_args[1]['ExpressionAttributeValues'][':amount']['N'] == '10.50'
        assert call_args[1]['ExpressionAttributeValues'][':limit']['N'] == '100.00'
    
    def test_allocate_budget_exceeds_limit(self, budget_manager, mock_dynamodb):
        """Test budget allocation rejection when limit would be exceeded."""
        # Arrange
        error_response = {
            'Error': {
                'Code': 'ConditionalCheckFailedException',
                'Message': 'The conditional request failed'
            }
        }
        mock_dynamodb.update_item.side_effect = ClientError(error_response, 'UpdateItem')
        
        # Act
        success, error = budget_manager.allocate_budget(
            agent_id='agent-123',
            amount=Decimal('150.00'),
            daily_limit=Decimal('100.00')
        )
        
        # Assert
        assert success is False
        assert error == "Daily budget limit exceeded"
    
    def test_allocate_budget_uses_current_date(self, budget_manager, mock_dynamodb):
        """Test that budget allocation uses current UTC date."""
        # Arrange
        mock_dynamodb.update_item.return_value = {'Attributes': {}}
        expected_date = datetime.utcnow().strftime("%Y-%m-%d")
        
        # Act
        budget_manager.allocate_budget(
            agent_id='agent-123',
            amount=Decimal('10.00'),
            daily_limit=Decimal('100.00')
        )
        
        # Assert
        call_args = mock_dynamodb.update_item.call_args
        actual_date = call_args[1]['Key']['date']['S']
        assert actual_date == expected_date
    
    def test_allocate_budget_sets_currency(self, budget_manager, mock_dynamodb):
        """Test that budget allocation sets currency to USDC."""
        # Arrange
        mock_dynamodb.update_item.return_value = {'Attributes': {}}
        
        # Act
        budget_manager.allocate_budget(
            agent_id='agent-123',
            amount=Decimal('10.00'),
            daily_limit=Decimal('100.00')
        )
        
        # Assert
        call_args = mock_dynamodb.update_item.call_args
        assert call_args[1]['ExpressionAttributeValues'][':currency']['S'] == 'USDC'
    
    def test_allocate_budget_propagates_other_errors(self, budget_manager, mock_dynamodb):
        """Test that non-conditional errors are propagated."""
        # Arrange
        error_response = {
            'Error': {
                'Code': 'ResourceNotFoundException',
                'Message': 'Table not found'
            }
        }
        mock_dynamodb.update_item.side_effect = ClientError(error_response, 'UpdateItem')
        
        # Act & Assert
        with pytest.raises(ClientError) as exc_info:
            budget_manager.allocate_budget(
                agent_id='agent-123',
                amount=Decimal('10.00'),
                daily_limit=Decimal('100.00')
            )
        
        assert exc_info.value.response['Error']['Code'] == 'ResourceNotFoundException'
    
    def test_release_budget_success(self, budget_manager, mock_dynamodb):
        """Test successful budget release."""
        # Arrange
        mock_dynamodb.update_item.return_value = {}
        
        # Act
        budget_manager.release_budget(
            agent_id='agent-123',
            amount=Decimal('10.50')
        )
        
        # Assert
        mock_dynamodb.update_item.assert_called_once()
        
        # Verify negative amount for decrement
        call_args = mock_dynamodb.update_item.call_args
        assert call_args[1]['ExpressionAttributeValues'][':amount']['N'] == '-10.50'
    
    def test_release_budget_uses_current_date(self, budget_manager, mock_dynamodb):
        """Test that budget release uses current UTC date."""
        # Arrange
        mock_dynamodb.update_item.return_value = {}
        expected_date = datetime.utcnow().strftime("%Y-%m-%d")
        
        # Act
        budget_manager.release_budget(
            agent_id='agent-123',
            amount=Decimal('10.00')
        )
        
        # Assert
        call_args = mock_dynamodb.update_item.call_args
        actual_date = call_args[1]['Key']['date']['S']
        assert actual_date == expected_date
    
    def test_release_budget_handles_errors_silently(self, budget_manager, mock_dynamodb):
        """Test that budget release doesn't raise exceptions."""
        # Arrange
        error_response = {
            'Error': {
                'Code': 'ResourceNotFoundException',
                'Message': 'Table not found'
            }
        }
        mock_dynamodb.update_item.side_effect = ClientError(error_response, 'UpdateItem')
        
        # Act - should not raise exception
        budget_manager.release_budget(
            agent_id='agent-123',
            amount=Decimal('10.00')
        )
        
        # Assert - just verify it was called
        mock_dynamodb.update_item.assert_called_once()
    
    def test_allocate_budget_with_decimal_precision(self, budget_manager, mock_dynamodb):
        """Test budget allocation preserves decimal precision."""
        # Arrange
        mock_dynamodb.update_item.return_value = {'Attributes': {}}
        
        # Act
        budget_manager.allocate_budget(
            agent_id='agent-123',
            amount=Decimal('10.123456'),
            daily_limit=Decimal('100.00')
        )
        
        # Assert
        call_args = mock_dynamodb.update_item.call_args
        assert call_args[1]['ExpressionAttributeValues'][':amount']['N'] == '10.123456'
    
    def test_custom_table_name(self, mock_dynamodb):
        """Test BudgetManager with custom table name."""
        # Arrange
        custom_table = "custom_budget_table"
        manager = BudgetManager(mock_dynamodb, table_name=custom_table)
        mock_dynamodb.update_item.return_value = {'Attributes': {}}
        
        # Act
        manager.allocate_budget(
            agent_id='agent-123',
            amount=Decimal('10.00'),
            daily_limit=Decimal('100.00')
        )
        
        # Assert
        call_args = mock_dynamodb.update_item.call_args
        assert call_args[1]['TableName'] == custom_table
    
    def test_allocate_budget_updates_timestamp(self, budget_manager, mock_dynamodb):
        """Test that budget allocation updates last_updated timestamp."""
        # Arrange
        mock_dynamodb.update_item.return_value = {'Attributes': {}}
        before_time = int(time.time())
        
        # Act
        budget_manager.allocate_budget(
            agent_id='agent-123',
            amount=Decimal('10.00'),
            daily_limit=Decimal('100.00')
        )
        
        # Assert
        after_time = int(time.time())
        call_args = mock_dynamodb.update_item.call_args
        timestamp = int(call_args[1]['ExpressionAttributeValues'][':now']['N'])
        assert before_time <= timestamp <= after_time
    
    def test_release_budget_updates_timestamp(self, budget_manager, mock_dynamodb):
        """Test that budget release updates last_updated timestamp."""
        # Arrange
        mock_dynamodb.update_item.return_value = {}
        before_time = int(time.time())
        
        # Act
        budget_manager.release_budget(
            agent_id='agent-123',
            amount=Decimal('10.00')
        )
        
        # Assert
        after_time = int(time.time())
        call_args = mock_dynamodb.update_item.call_args
        timestamp = int(call_args[1]['ExpressionAttributeValues'][':now']['N'])
        assert before_time <= timestamp <= after_time
