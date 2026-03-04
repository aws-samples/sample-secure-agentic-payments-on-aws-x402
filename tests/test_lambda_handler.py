"""
Unit tests for Lambda handler function.

Tests the main entry point for Bedrock Agent payment requests,
verifying parameter parsing, validation, and response structure.
"""

import pytest
import json
from decimal import Decimal
from unittest.mock import Mock, patch, MagicMock
from backend.lambda_handler import lambda_handler


class TestLambdaHandler:
    """Test suite for lambda_handler function."""
    
    def test_missing_target_url(self):
        """Test that missing target_url returns validation error."""
        event = {
            "max_payment_amount": 1.0,
            "agent_id": "test-agent",
            "request_payload": {}
        }
        
        response = lambda_handler(event, None)
        
        assert response["success"] is False
        assert response["error_code"] == "INVALID_PAYMENT_REQUEST"
        assert "target_url" in response["error"]
    
    def test_missing_max_payment_amount(self):
        """Test that missing max_payment_amount returns validation error."""
        event = {
            "target_url": "https://api.example.com/premium",
            "agent_id": "test-agent",
            "request_payload": {}
        }
        
        response = lambda_handler(event, None)
        
        assert response["success"] is False
        assert response["error_code"] == "INVALID_PAYMENT_REQUEST"
        assert "max_payment_amount" in response["error"]
    
    def test_missing_agent_id(self):
        """Test that missing agent_id returns validation error."""
        event = {
            "target_url": "https://api.example.com/premium",
            "max_payment_amount": 1.0,
            "request_payload": {}
        }
        
        response = lambda_handler(event, None)
        
        assert response["success"] is False
        assert response["error_code"] == "INVALID_PAYMENT_REQUEST"
        assert "agent_id" in response["error"]
    
    def test_invalid_url_format(self):
        """Test that invalid URL format returns validation error."""
        event = {
            "target_url": "not-a-valid-url",
            "max_payment_amount": 1.0,
            "agent_id": "test-agent",
            "request_payload": {}
        }
        
        response = lambda_handler(event, None)
        
        assert response["success"] is False
        assert response["error_code"] == "INVALID_PAYMENT_REQUEST"
        assert "URL" in response["error"]
    
    def test_negative_payment_amount(self):
        """Test that negative payment amount returns validation error."""
        event = {
            "target_url": "https://api.example.com/premium",
            "max_payment_amount": -1.0,
            "agent_id": "test-agent",
            "request_payload": {}
        }
        
        response = lambda_handler(event, None)
        
        assert response["success"] is False
        assert response["error_code"] == "INVALID_PAYMENT_REQUEST"
        assert "positive" in response["error"].lower()
    
    def test_zero_payment_amount(self):
        """Test that zero payment amount returns validation error."""
        event = {
            "target_url": "https://api.example.com/premium",
            "max_payment_amount": 0,
            "agent_id": "test-agent",
            "request_payload": {}
        }
        
        response = lambda_handler(event, None)
        
        assert response["success"] is False
        assert response["error_code"] == "INVALID_PAYMENT_REQUEST"
        assert "positive" in response["error"].lower()
    
    @patch('backend.lambda_handler.get_dynamodb_client')
    @patch('backend.lambda_handler.PaymentOrchestrator')
    def test_url_not_in_allowlist(self, mock_orchestrator_class, mock_dynamodb):
        """Test that URL not in allowlist returns rejection."""
        # Setup mocks
        mock_orchestrator = Mock()
        mock_orchestrator.process_payment.return_value = {
            "success": False,
            "error": "Target URL not in allowlist: https://malicious.com/api",
            "error_code": "URL_NOT_ALLOWED",
            "error_category": "validation",
            "transaction_id": "test-id",
            "timestamp": 1234567890
        }
        mock_orchestrator_class.return_value = mock_orchestrator
        
        event = {
            "target_url": "https://malicious.com/api",
            "max_payment_amount": 1.0,
            "agent_id": "test-agent",
            "request_payload": {},
            "payment_details": {
                "amount": 1.0,
                "recipient": "0x0000000000000000000000000000000000000001"
            }
        }
        
        response = lambda_handler(event, None)
        
        assert response["success"] is False
        assert response["error_code"] == "URL_NOT_ALLOWED"
        assert "allowlist" in response["error"].lower()

    
    @patch('backend.lambda_handler.get_dynamodb_client')
    @patch('backend.lambda_handler.AllowlistValidator')
    @patch('backend.lambda_handler.BudgetManager')
    @patch('backend.lambda_handler.AuditLogger')
    def test_budget_exceeded(self, mock_audit_class, mock_budget_class, mock_validator_class, mock_dynamodb):
        """Test that budget exceeded returns rejection."""
        # Setup allowlist validator mock
        mock_validator = Mock()
        mock_validator.is_allowed.return_value = True
        mock_validator_class.return_value = mock_validator
        
        # Setup audit logger mock
        mock_audit = Mock()
        mock_audit_class.return_value = mock_audit
        
        # Setup budget manager mock
        mock_budget = Mock()
        mock_budget.allocate_budget.return_value = (False, "Daily budget limit exceeded")
        mock_budget_class.return_value = mock_budget
        
        event = {
            "target_url": "https://api.example.com/premium",
            "max_payment_amount": 1.0,
            "agent_id": "test-agent",
            "request_payload": {},
            "payment_details": {
                "amount": 1.0,
                "recipient": "0x0000000000000000000000000000000000000001",
                "token": "USDC",
                "network": "base"
            }
        }
        
        response = lambda_handler(event, None)
        
        assert response["success"] is False
        assert response["error_code"] == "BUDGET_EXCEEDED"
        assert "budget" in response["error"].lower()
    
    @patch('backend.lambda_handler.get_dynamodb_client')
    @patch('backend.lambda_handler.AllowlistValidator')
    @patch('backend.lambda_handler.AgentAuthorizer')
    def test_unauthorized_agent(self, mock_auth_class, mock_validator_class, mock_dynamodb):
        """Test that unauthorized agent ARN returns rejection."""
        # Setup allowlist validator mock
        mock_validator = Mock()
        mock_validator.is_allowed.return_value = True
        mock_validator_class.return_value = mock_validator
        
        # Setup agent authorizer mock
        mock_auth = Mock()
        mock_auth.validate_agent_arn.return_value = (False, "Agent not authorized")
        mock_auth_class.return_value = mock_auth
        
        event = {
            "target_url": "https://api.example.com/premium",
            "max_payment_amount": 1.0,
            "agent_id": "test-agent",
            "request_payload": {},
            "caller_arn": "arn:aws:bedrock:us-east-1:123456789012:agent/UNAUTHORIZED"
        }
        
        response = lambda_handler(event, None)
        
        assert response["success"] is False
        assert response["error_code"] == "UNAUTHORIZED_AGENT"
    
    def test_response_structure_on_error(self):
        """Test that error responses have correct structure."""
        event = {
            "target_url": "https://api.example.com/premium",
            "max_payment_amount": 1.0,
            # Missing agent_id to trigger error
            "request_payload": {}
        }
        
        response = lambda_handler(event, None)
        
        # Verify response structure
        assert "success" in response
        assert response["success"] is False
        assert "error" in response
        assert "error_code" in response
        assert "error_category" in response
        assert "transaction_id" in response
        assert "timestamp" in response
        
        # Verify types
        assert isinstance(response["success"], bool)
        assert isinstance(response["error"], str)
        assert isinstance(response["error_code"], str)
        assert isinstance(response["error_category"], str)
        assert isinstance(response["timestamp"], int)
    
    def test_payment_amount_exceeds_maximum(self):
        """Test that payment amount exceeding maximum returns error."""
        event = {
            "target_url": "https://api.example.com/premium",
            "max_payment_amount": 1.0,
            "agent_id": "test-agent",
            "request_payload": {},
            "payment_details": {
                "amount": 2.0,  # Exceeds max_payment_amount
                "recipient": "0x0000000000000000000000000000000000000001",
                "token": "USDC",
                "network": "base"
            }
        }
        
        with patch('backend.lambda_handler.get_dynamodb_client'):
            with patch('backend.lambda_handler.AllowlistValidator') as mock_validator_class:
                mock_validator = Mock()
                mock_validator.is_allowed.return_value = True
                mock_validator_class.return_value = mock_validator
                
                response = lambda_handler(event, None)
        
        assert response["success"] is False
        assert response["error_code"] == "INVALID_AMOUNT"
        assert "exceeds maximum" in response["error"]
    
    def test_missing_recipient_address(self):
        """Test that missing recipient address returns error."""
        event = {
            "target_url": "https://api.example.com/premium",
            "max_payment_amount": 1.0,
            "agent_id": "test-agent",
            "request_payload": {},
            "payment_details": {
                "amount": 1.0,
                "token": "USDC",
                "network": "base"
                # Missing recipient
            }
        }
        
        with patch('backend.lambda_handler.get_dynamodb_client'):
            with patch('backend.lambda_handler.AllowlistValidator') as mock_validator_class:
                mock_validator = Mock()
                mock_validator.is_allowed.return_value = True
                mock_validator_class.return_value = mock_validator
                
                response = lambda_handler(event, None)
        
        assert response["success"] is False
        assert response["error_code"] == "INVALID_ADDRESS"
        assert "recipient" in response["error"].lower()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
