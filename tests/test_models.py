"""
Unit tests for data models in the Autonomous Payment Governor system.

Tests cover validation logic, field generation, and edge cases for:
- PaymentRequest model
"""

import pytest
from decimal import Decimal
import time
import uuid
from backend.models import PaymentRequest


class TestPaymentRequest:
    """Test suite for PaymentRequest data model."""
    
    def test_valid_payment_request_creation(self):
        """Test creating a valid PaymentRequest with all required fields."""
        # Arrange
        agent_id = "bedrock-agent-123"
        target_url = "https://api.example.com/premium"
        max_payment_amount = Decimal("10.50")
        request_payload = {"query": "test"}
        
        # Act
        request = PaymentRequest(
            agent_id=agent_id,
            target_url=target_url,
            max_payment_amount=max_payment_amount,
            request_payload=request_payload
        )
        
        # Assert
        assert request.agent_id == agent_id
        assert request.target_url == target_url
        assert request.max_payment_amount == max_payment_amount
        assert request.request_payload == request_payload
        assert isinstance(request.timestamp, int)
        assert request.timestamp > 0
        assert isinstance(request.request_id, str)
        assert len(request.request_id) == 36  # UUID format
    
    def test_automatic_timestamp_generation(self):
        """Test that timestamp is automatically generated if not provided."""
        # Arrange
        before_time = int(time.time())
        
        # Act
        request = PaymentRequest(
            agent_id="agent-1",
            target_url="https://api.example.com/test",
            max_payment_amount=Decimal("5.00"),
            request_payload={}
        )
        
        after_time = int(time.time())
        
        # Assert
        assert before_time <= request.timestamp <= after_time
    
    def test_automatic_request_id_generation(self):
        """Test that request_id is automatically generated as UUID."""
        # Act
        request = PaymentRequest(
            agent_id="agent-1",
            target_url="https://api.example.com/test",
            max_payment_amount=Decimal("5.00"),
            request_payload={}
        )
        
        # Assert
        assert request.request_id is not None
        # Verify it's a valid UUID by trying to parse it
        parsed_uuid = uuid.UUID(request.request_id)
        assert str(parsed_uuid) == request.request_id
    
    def test_unique_request_ids(self):
        """Test that multiple requests get unique request_ids."""
        # Act
        request1 = PaymentRequest(
            agent_id="agent-1",
            target_url="https://api.example.com/test",
            max_payment_amount=Decimal("5.00"),
            request_payload={}
        )
        request2 = PaymentRequest(
            agent_id="agent-1",
            target_url="https://api.example.com/test",
            max_payment_amount=Decimal("5.00"),
            request_payload={}
        )
        
        # Assert
        assert request1.request_id != request2.request_id
    
    def test_positive_amount_validation(self):
        """Test that positive amounts are accepted."""
        # Test various positive amounts
        valid_amounts = [
            Decimal("0.01"),
            Decimal("1.00"),
            Decimal("100.50"),
            Decimal("999999.99")
        ]
        
        for amount in valid_amounts:
            request = PaymentRequest(
                agent_id="agent-1",
                target_url="https://api.example.com/test",
                max_payment_amount=amount,
                request_payload={}
            )
            assert request.max_payment_amount == amount
    
    def test_zero_amount_rejected(self):
        """Test that zero amount is rejected."""
        # Act & Assert
        with pytest.raises(ValueError, match="max_payment_amount must be positive"):
            PaymentRequest(
                agent_id="agent-1",
                target_url="https://api.example.com/test",
                max_payment_amount=Decimal("0"),
                request_payload={}
            )
    
    def test_negative_amount_rejected(self):
        """Test that negative amounts are rejected."""
        # Act & Assert
        with pytest.raises(ValueError, match="max_payment_amount must be positive"):
            PaymentRequest(
                agent_id="agent-1",
                target_url="https://api.example.com/test",
                max_payment_amount=Decimal("-10.50"),
                request_payload={}
            )
    
    def test_float_amount_converted_to_decimal(self):
        """Test that float amounts are converted to Decimal."""
        # Act
        request = PaymentRequest(
            agent_id="agent-1",
            target_url="https://api.example.com/test",
            max_payment_amount=10.50,  # Float input
            request_payload={}
        )
        
        # Assert
        assert isinstance(request.max_payment_amount, Decimal)
        assert request.max_payment_amount == Decimal("10.50")
    
    def test_valid_https_url(self):
        """Test that valid HTTPS URLs are accepted."""
        valid_urls = [
            "https://api.example.com/premium",
            "https://example.com",
            "https://api.example.com:8443/path",
            "https://subdomain.example.com/api/v1/resource"
        ]
        
        for url in valid_urls:
            request = PaymentRequest(
                agent_id="agent-1",
                target_url=url,
                max_payment_amount=Decimal("5.00"),
                request_payload={}
            )
            assert request.target_url == url
    
    def test_valid_http_url(self):
        """Test that valid HTTP URLs are accepted."""
        # Act
        request = PaymentRequest(
            agent_id="agent-1",
            target_url="http://api.example.com/test",
            max_payment_amount=Decimal("5.00"),
            request_payload={}
        )
        
        # Assert
        assert request.target_url == "http://api.example.com/test"
    
    def test_invalid_url_scheme_rejected(self):
        """Test that URLs with invalid schemes are rejected."""
        invalid_urls = [
            "ftp://example.com",
            "file:///path/to/file",
            "javascript:alert('xss')",
            "data:text/html,<script>alert('xss')</script>"
        ]
        
        for url in invalid_urls:
            with pytest.raises(ValueError, match="target_url must be a valid HTTP/HTTPS URL"):
                PaymentRequest(
                    agent_id="agent-1",
                    target_url=url,
                    max_payment_amount=Decimal("5.00"),
                    request_payload={}
                )
    
    def test_malformed_url_rejected(self):
        """Test that malformed URLs are rejected."""
        invalid_urls = [
            "not-a-url",
            "http://",
            "https://",
            "://example.com",
            "",
            "   ",
            "http:// example.com"  # Space in URL
        ]
        
        for url in invalid_urls:
            with pytest.raises(ValueError, match="target_url must be a valid HTTP/HTTPS URL"):
                PaymentRequest(
                    agent_id="agent-1",
                    target_url=url,
                    max_payment_amount=Decimal("5.00"),
                    request_payload={}
                )
    
    def test_url_without_netloc_rejected(self):
        """Test that URLs without network location are rejected."""
        # Act & Assert
        with pytest.raises(ValueError, match="target_url must be a valid HTTP/HTTPS URL"):
            PaymentRequest(
                agent_id="agent-1",
                target_url="https:///path/only",
                max_payment_amount=Decimal("5.00"),
                request_payload={}
            )
    
    def test_empty_request_payload(self):
        """Test that empty request payload is accepted."""
        # Act
        request = PaymentRequest(
            agent_id="agent-1",
            target_url="https://api.example.com/test",
            max_payment_amount=Decimal("5.00"),
            request_payload={}
        )
        
        # Assert
        assert request.request_payload == {}
    
    def test_complex_request_payload(self):
        """Test that complex request payloads are preserved."""
        # Arrange
        payload = {
            "query": "test query",
            "parameters": {
                "limit": 10,
                "offset": 0
            },
            "headers": {
                "Content-Type": "application/json"
            }
        }
        
        # Act
        request = PaymentRequest(
            agent_id="agent-1",
            target_url="https://api.example.com/test",
            max_payment_amount=Decimal("5.00"),
            request_payload=payload
        )
        
        # Assert
        assert request.request_payload == payload



from backend.models import TransactionRecord, BudgetState


class TestTransactionRecord:
    """Test suite for TransactionRecord data model."""
    
    def test_valid_transaction_record_creation(self):
        """Test creating a valid TransactionRecord with all required fields."""
        # Arrange
        record = TransactionRecord(
            transaction_id="tx-123",
            timestamp=1234567890,
            agent_id="agent-1",
            target_url="https://api.example.com/premium",
            recipient_address="0x0000000000000000000000000000000000000001",
            amount=Decimal("10.50"),
            token="USDC",
            network="base",
            transaction_hash="0xabc123",
            block_number=12345,
            nonce=1,
            status="success"
        )
        
        # Assert
        assert record.transaction_id == "tx-123"
        assert record.timestamp == 1234567890
        assert record.agent_id == "agent-1"
        assert record.amount == Decimal("10.50")
        assert record.status == "success"
        assert record.error_message is None
    
    def test_transaction_record_with_error_message(self):
        """Test TransactionRecord with optional error_message."""
        # Arrange
        record = TransactionRecord(
            transaction_id="tx-456",
            timestamp=1234567890,
            agent_id="agent-1",
            target_url="https://api.example.com/premium",
            recipient_address="0x0000000000000000000000000000000000000001",
            amount=Decimal("5.00"),
            token="USDC",
            network="polygon",
            transaction_hash="0xdef456",
            block_number=67890,
            nonce=2,
            status="failed",
            error_message="Insufficient funds"
        )
        
        # Assert
        assert record.status == "failed"
        assert record.error_message == "Insufficient funds"
    
    def test_to_dynamodb_item_success_status(self):
        """Test conversion to DynamoDB item format for successful transaction."""
        # Arrange
        record = TransactionRecord(
            transaction_id="tx-789",
            timestamp=1234567890,
            agent_id="agent-2",
            target_url="https://api.example.com/test",
            recipient_address="0x0000000000000000000000000000000000000001",
            amount=Decimal("15.75"),
            token="USDC",
            network="base",
            transaction_hash="0xghi789",
            block_number=11111,
            nonce=3,
            status="success"
        )
        
        # Act
        item = record.to_dynamodb_item()
        
        # Assert - Check all required fields are present
        assert item['transaction_id'] == {'S': 'tx-789'}
        assert item['timestamp'] == {'N': '1234567890'}
        assert item['agent_id'] == {'S': 'agent-2'}
        assert item['target_url'] == {'S': 'https://api.example.com/test'}
        assert item['recipient_address'] == {'S': '0x0000000000000000000000000000000000000001'}
        assert item['amount'] == {'N': '15.75'}
        assert item['token'] == {'S': 'USDC'}
        assert item['network'] == {'S': 'base'}
        assert item['transaction_hash'] == {'S': '0xghi789'}
        assert item['block_number'] == {'N': '11111'}
        assert item['nonce'] == {'N': '3'}
        assert item['status'] == {'S': 'success'}
        
        # Check TTL is calculated correctly (90 days = 7776000 seconds)
        expected_ttl = 1234567890 + (90 * 24 * 3600)
        assert item['ttl'] == {'N': str(expected_ttl)}
        
        # Error message should not be present for successful transaction
        assert 'error_message' not in item
    
    def test_to_dynamodb_item_with_error_message(self):
        """Test conversion to DynamoDB item format with error message."""
        # Arrange
        record = TransactionRecord(
            transaction_id="tx-error",
            timestamp=1234567890,
            agent_id="agent-3",
            target_url="https://api.example.com/test",
            recipient_address="0x0000000000000000000000000000000000000001",
            amount=Decimal("20.00"),
            token="USDC",
            network="polygon",
            transaction_hash="0xerror",
            block_number=22222,
            nonce=4,
            status="failed",
            error_message="Transaction reverted"
        )
        
        # Act
        item = record.to_dynamodb_item()
        
        # Assert
        assert item['status'] == {'S': 'failed'}
        assert item['error_message'] == {'S': 'Transaction reverted'}
    
    def test_ttl_calculation(self):
        """Test that TTL is correctly calculated as 90 days from timestamp."""
        # Arrange
        timestamp = 1000000000
        record = TransactionRecord(
            transaction_id="tx-ttl",
            timestamp=timestamp,
            agent_id="agent-4",
            target_url="https://api.example.com/test",
            recipient_address="0x0000000000000000000000000000000000000001",
            amount=Decimal("1.00"),
            token="USDC",
            network="base",
            transaction_hash="0xttl",
            block_number=33333,
            nonce=5,
            status="success"
        )
        
        # Act
        item = record.to_dynamodb_item()
        
        # Assert
        expected_ttl = timestamp + (90 * 24 * 3600)  # 90 days in seconds
        assert item['ttl'] == {'N': str(expected_ttl)}


class TestBudgetState:
    """Test suite for BudgetState data model."""
    
    def test_valid_budget_state_creation(self):
        """Test creating a valid BudgetState with all required fields."""
        # Arrange
        budget = BudgetState(
            agent_id="agent-1",
            date="2024-01-15",
            spent_amount=Decimal("50.00"),
            daily_limit=Decimal("100.00")
        )
        
        # Assert
        assert budget.agent_id == "agent-1"
        assert budget.date == "2024-01-15"
        assert budget.spent_amount == Decimal("50.00")
        assert budget.daily_limit == Decimal("100.00")
        assert budget.currency == "USDC"
        assert isinstance(budget.last_updated, int)
    
    def test_remaining_budget_calculation(self):
        """Test remaining_budget property calculation."""
        # Arrange
        budget = BudgetState(
            agent_id="agent-1",
            date="2024-01-15",
            spent_amount=Decimal("30.00"),
            daily_limit=Decimal("100.00")
        )
        
        # Act
        remaining = budget.remaining_budget
        
        # Assert
        assert remaining == Decimal("70.00")
    
    def test_remaining_budget_zero(self):
        """Test remaining_budget when spent equals limit."""
        # Arrange
        budget = BudgetState(
            agent_id="agent-1",
            date="2024-01-15",
            spent_amount=Decimal("100.00"),
            daily_limit=Decimal("100.00")
        )
        
        # Act
        remaining = budget.remaining_budget
        
        # Assert
        assert remaining == Decimal("0.00")
    
    def test_remaining_budget_negative(self):
        """Test remaining_budget when overspent (edge case)."""
        # Arrange
        budget = BudgetState(
            agent_id="agent-1",
            date="2024-01-15",
            spent_amount=Decimal("120.00"),
            daily_limit=Decimal("100.00")
        )
        
        # Act
        remaining = budget.remaining_budget
        
        # Assert
        assert remaining == Decimal("-20.00")
    
    def test_is_exhausted_false(self):
        """Test is_exhausted property when budget is available."""
        # Arrange
        budget = BudgetState(
            agent_id="agent-1",
            date="2024-01-15",
            spent_amount=Decimal("50.00"),
            daily_limit=Decimal("100.00")
        )
        
        # Act & Assert
        assert budget.is_exhausted is False
    
    def test_is_exhausted_true_at_limit(self):
        """Test is_exhausted property when spent equals limit."""
        # Arrange
        budget = BudgetState(
            agent_id="agent-1",
            date="2024-01-15",
            spent_amount=Decimal("100.00"),
            daily_limit=Decimal("100.00")
        )
        
        # Act & Assert
        assert budget.is_exhausted is True
    
    def test_is_exhausted_true_over_limit(self):
        """Test is_exhausted property when overspent."""
        # Arrange
        budget = BudgetState(
            agent_id="agent-1",
            date="2024-01-15",
            spent_amount=Decimal("150.00"),
            daily_limit=Decimal("100.00")
        )
        
        # Act & Assert
        assert budget.is_exhausted is True
    
    def test_custom_currency(self):
        """Test BudgetState with custom currency."""
        # Arrange
        budget = BudgetState(
            agent_id="agent-1",
            date="2024-01-15",
            spent_amount=Decimal("10.00"),
            daily_limit=Decimal("50.00"),
            currency="ETH"
        )
        
        # Assert
        assert budget.currency == "ETH"
    
    def test_automatic_last_updated_generation(self):
        """Test that last_updated is automatically generated."""
        # Arrange
        before_time = int(time.time())
        
        # Act
        budget = BudgetState(
            agent_id="agent-1",
            date="2024-01-15",
            spent_amount=Decimal("10.00"),
            daily_limit=Decimal("100.00")
        )
        
        after_time = int(time.time())
        
        # Assert
        assert before_time <= budget.last_updated <= after_time
