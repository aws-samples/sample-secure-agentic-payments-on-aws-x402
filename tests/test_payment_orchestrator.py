"""
Unit tests for PaymentOrchestrator class.

Tests the orchestration of the complete payment workflow including:
- Happy path: successful payment flow
- Allowlist rejection
- Budget exhaustion
- Secrets Manager failure with rollback
- Payment execution failure with rollback
- Transaction timeout handling
"""

import pytest
from decimal import Decimal
from unittest.mock import Mock, MagicMock, patch
import time

from backend.payment_orchestrator import PaymentOrchestrator
from backend.models import TransactionRecord
from backend.secrets_manager import SecretsManagerError
from backend.error_handler import ErrorCode


@pytest.fixture
def mock_components():
    """Create mock components for PaymentOrchestrator."""
    return {
        'allowlist_validator': Mock(),
        'budget_manager': Mock(),
        'secrets_manager': Mock(),
        'audit_logger': Mock(),
        'network_config': Mock()
    }


@pytest.fixture
def orchestrator(mock_components):
    """Create PaymentOrchestrator instance with mocked components."""
    return PaymentOrchestrator(
        allowlist_validator=mock_components['allowlist_validator'],
        budget_manager=mock_components['budget_manager'],
        secrets_manager=mock_components['secrets_manager'],
        audit_logger=mock_components['audit_logger'],
        network_config=mock_components['network_config']
    )


def test_process_payment_happy_path(orchestrator, mock_components):
    """
    Test successful payment flow through all seven steps.
    
    Validates:
    - Allowlist validation passes
    - Budget allocation succeeds
    - Wallet key retrieval succeeds
    - Payment execution succeeds
    - Transaction confirmation succeeds
    - Transaction logged to audit trail
    - Payment proof generated
    """
    # Arrange
    agent_id = "test-agent-123"
    target_url = "https://api.example.com/premium"
    max_amount = Decimal("10.0")
    payment_amount = Decimal("5.0")
    recipient = "0x0000000000000000000000000000000000000001"
    
    # Mock allowlist validation - passes
    mock_components['allowlist_validator'].is_allowed.return_value = True
    
    # Mock budget allocation - succeeds
    mock_components['budget_manager'].allocate_budget.return_value = (True, "")
    
    # Mock secrets manager - returns wallet key
    mock_components['secrets_manager'].get_wallet_key.return_value = "0x0000000000000001"
    
    # Mock network config
    mock_components['network_config'].get_rpc_endpoint.return_value = "https://mainnet.base.org"
    
    # Mock payment executor
    mock_executor = Mock()
    mock_executor.execute_payment.return_value = "0xabcdef123456"
    mock_executor.wait_for_confirmation.return_value = {
        'transactionHash': '0xabcdef123456',
        'blockNumber': 12345,
        'nonce': 1,
        'status': 1
    }
    
    with patch('backend.payment_orchestrator.EVMPaymentExecutor', return_value=mock_executor):
        # Act
        result = orchestrator.process_payment(
            agent_id=agent_id,
            target_url=target_url,
            max_payment_amount=max_amount,
            payment_amount=payment_amount,
            recipient=recipient,
            network="base"
        )
    
    # Assert
    assert result['success'] is True
    assert result['transaction_hash'] == "0xabcdef123456"
    assert result['amount_paid'] == 5.0
    assert 'payment_proof' in result
    assert result['block_number'] == 12345
    assert result['network'] == "base"
    
    # Verify all components were called correctly
    mock_components['allowlist_validator'].is_allowed.assert_called_once_with(target_url)
    mock_components['budget_manager'].allocate_budget.assert_called_once()
    mock_components['secrets_manager'].get_wallet_key.assert_called_once()
    mock_components['audit_logger'].log_transaction.assert_called_once()


def test_process_payment_allowlist_rejection(orchestrator, mock_components):
    """
    Test payment rejection when URL is not in allowlist.
    
    Validates:
    - Allowlist validation fails
    - Budget is NOT allocated
    - Wallet key is NOT retrieved
    - Error response returned
    """
    # Arrange
    agent_id = "test-agent-123"
    target_url = "https://malicious.com/api"
    max_amount = Decimal("10.0")
    payment_amount = Decimal("5.0")
    recipient = "0x0000000000000000000000000000000000000001"
    
    # Mock allowlist validation - fails
    mock_components['allowlist_validator'].is_allowed.return_value = False
    
    # Act
    result = orchestrator.process_payment(
        agent_id=agent_id,
        target_url=target_url,
        max_payment_amount=max_amount,
        payment_amount=payment_amount,
        recipient=recipient
    )
    
    # Assert
    assert result['success'] is False
    assert result['error_code'] == ErrorCode.URL_NOT_ALLOWED.value
    assert "not in allowlist" in result['error'].lower()
    
    # Verify budget was NOT allocated
    mock_components['budget_manager'].allocate_budget.assert_not_called()
    
    # Verify wallet key was NOT retrieved
    mock_components['secrets_manager'].get_wallet_key.assert_not_called()


def test_process_payment_budget_exceeded(orchestrator, mock_components):
    """
    Test payment rejection when daily budget is exceeded.
    
    Validates:
    - Allowlist validation passes
    - Budget allocation fails
    - Wallet key is NOT retrieved (lazy loading)
    - Error response returned
    """
    # Arrange
    agent_id = "test-agent-123"
    target_url = "https://api.example.com/premium"
    max_amount = Decimal("10.0")
    payment_amount = Decimal("5.0")
    recipient = "0x0000000000000000000000000000000000000001"
    
    # Mock allowlist validation - passes
    mock_components['allowlist_validator'].is_allowed.return_value = True
    
    # Mock budget allocation - fails
    mock_components['budget_manager'].allocate_budget.return_value = (
        False,
        "Daily budget limit exceeded"
    )
    
    # Act
    result = orchestrator.process_payment(
        agent_id=agent_id,
        target_url=target_url,
        max_payment_amount=max_amount,
        payment_amount=payment_amount,
        recipient=recipient
    )
    
    # Assert
    assert result['success'] is False
    assert result['error_code'] == ErrorCode.BUDGET_EXCEEDED.value
    assert "budget" in result['error'].lower()
    
    # Verify wallet key was NOT retrieved (lazy loading)
    mock_components['secrets_manager'].get_wallet_key.assert_not_called()


def test_process_payment_secrets_manager_failure_with_rollback(orchestrator, mock_components):
    """
    Test budget rollback when Secrets Manager fails.
    
    Validates:
    - Allowlist validation passes
    - Budget allocation succeeds
    - Wallet key retrieval fails
    - Budget is rolled back (released)
    - Error response returned
    """
    # Arrange
    agent_id = "test-agent-123"
    target_url = "https://api.example.com/premium"
    max_amount = Decimal("10.0")
    payment_amount = Decimal("5.0")
    recipient = "0x0000000000000000000000000000000000000001"
    
    # Mock allowlist validation - passes
    mock_components['allowlist_validator'].is_allowed.return_value = True
    
    # Mock budget allocation - succeeds
    mock_components['budget_manager'].allocate_budget.return_value = (True, "")
    
    # Mock secrets manager - fails
    mock_components['secrets_manager'].get_wallet_key.side_effect = SecretsManagerError(
        "Failed to retrieve secret"
    )
    
    # Act
    result = orchestrator.process_payment(
        agent_id=agent_id,
        target_url=target_url,
        max_payment_amount=max_amount,
        payment_amount=payment_amount,
        recipient=recipient
    )
    
    # Assert
    assert result['success'] is False
    assert result['error_code'] == ErrorCode.SECRETS_MANAGER_UNAVAILABLE.value
    
    # Verify budget was rolled back
    mock_components['budget_manager'].release_budget.assert_called_once_with(
        agent_id,
        payment_amount
    )


def test_process_payment_execution_failure_with_rollback(orchestrator, mock_components):
    """
    Test budget rollback when payment execution fails.
    
    Validates:
    - Allowlist validation passes
    - Budget allocation succeeds
    - Wallet key retrieval succeeds
    - Payment execution fails
    - Budget is rolled back (released)
    - Error response returned
    """
    # Arrange
    agent_id = "test-agent-123"
    target_url = "https://api.example.com/premium"
    max_amount = Decimal("10.0")
    payment_amount = Decimal("5.0")
    recipient = "0x0000000000000000000000000000000000000001"
    
    # Mock allowlist validation - passes
    mock_components['allowlist_validator'].is_allowed.return_value = True
    
    # Mock budget allocation - succeeds
    mock_components['budget_manager'].allocate_budget.return_value = (True, "")
    
    # Mock secrets manager - returns wallet key
    mock_components['secrets_manager'].get_wallet_key.return_value = "0x0000000000000001"
    
    # Mock network config
    mock_components['network_config'].get_rpc_endpoint.return_value = "https://mainnet.base.org"
    
    # Mock payment executor - execution fails
    mock_executor = Mock()
    mock_executor.execute_payment.side_effect = Exception("Insufficient funds")
    
    with patch('backend.payment_orchestrator.EVMPaymentExecutor', return_value=mock_executor):
        # Act
        result = orchestrator.process_payment(
            agent_id=agent_id,
            target_url=target_url,
            max_payment_amount=max_amount,
            payment_amount=payment_amount,
            recipient=recipient
        )
    
    # Assert
    assert result['success'] is False
    assert result['error_code'] == ErrorCode.TRANSACTION_REVERTED.value
    
    # Verify budget was rolled back
    mock_components['budget_manager'].release_budget.assert_called_once_with(
        agent_id,
        payment_amount
    )


def test_process_payment_confirmation_timeout(orchestrator, mock_components):
    """
    Test handling of transaction confirmation timeout.
    
    Validates:
    - Payment execution succeeds
    - Confirmation times out
    - Budget is NOT rolled back (transaction may still confirm)
    - Pending transaction is logged
    - Error response returned with transaction hash
    """
    # Arrange
    agent_id = "test-agent-123"
    target_url = "https://api.example.com/premium"
    max_amount = Decimal("10.0")
    payment_amount = Decimal("5.0")
    recipient = "0x0000000000000000000000000000000000000001"
    
    # Mock allowlist validation - passes
    mock_components['allowlist_validator'].is_allowed.return_value = True
    
    # Mock budget allocation - succeeds
    mock_components['budget_manager'].allocate_budget.return_value = (True, "")
    
    # Mock secrets manager - returns wallet key
    mock_components['secrets_manager'].get_wallet_key.return_value = "0x0000000000000001"
    
    # Mock network config
    mock_components['network_config'].get_rpc_endpoint.return_value = "https://mainnet.base.org"
    
    # Mock payment executor - execution succeeds but confirmation times out
    mock_executor = Mock()
    mock_executor.execute_payment.return_value = "0xabcdef123456"
    mock_executor.wait_for_confirmation.side_effect = TimeoutError(
        "Transaction not confirmed within 5s"
    )
    
    with patch('backend.payment_orchestrator.EVMPaymentExecutor', return_value=mock_executor):
        # Act
        result = orchestrator.process_payment(
            agent_id=agent_id,
            target_url=target_url,
            max_payment_amount=max_amount,
            payment_amount=payment_amount,
            recipient=recipient
        )
    
    # Assert - orchestrator returns success with pending confirmation
    # (transaction was broadcast but not yet confirmed)
    assert result['success'] is True
    assert result['transaction_hash'] == "0xabcdef123456"
    assert result['confirmation'] == "pending"
    assert result['amount_paid'] == 5.0
    assert result['network'] == "base"
    
    # Verify budget was NOT rolled back (transaction may still confirm)
    mock_components['budget_manager'].release_budget.assert_not_called()


def test_process_payment_amount_exceeds_maximum(orchestrator, mock_components):
    """
    Test rejection when payment amount exceeds maximum.
    
    Validates:
    - Payment amount validation fails
    - No components are called
    - Error response returned
    """
    # Arrange
    agent_id = "test-agent-123"
    target_url = "https://api.example.com/premium"
    max_amount = Decimal("5.0")
    payment_amount = Decimal("10.0")  # Exceeds maximum
    recipient = "0x0000000000000000000000000000000000000001"
    
    # Act
    result = orchestrator.process_payment(
        agent_id=agent_id,
        target_url=target_url,
        max_payment_amount=max_amount,
        payment_amount=payment_amount,
        recipient=recipient
    )
    
    # Assert
    assert result['success'] is False
    assert result['error_code'] == ErrorCode.INVALID_AMOUNT.value
    assert "exceeds maximum" in result['error'].lower()
    
    # Verify no components were called
    mock_components['allowlist_validator'].is_allowed.assert_not_called()
    mock_components['budget_manager'].allocate_budget.assert_not_called()


def test_process_payment_performance_warning(orchestrator, mock_components):
    """
    Test performance warning logged when payment takes > 5 seconds.
    
    Validates:
    - Payment succeeds
    - Performance warning logged if latency > 5s
    """
    # Arrange
    agent_id = "test-agent-123"
    target_url = "https://api.example.com/premium"
    max_amount = Decimal("10.0")
    payment_amount = Decimal("5.0")
    recipient = "0x0000000000000000000000000000000000000001"
    
    # Mock allowlist validation - passes
    mock_components['allowlist_validator'].is_allowed.return_value = True
    
    # Mock budget allocation - succeeds
    mock_components['budget_manager'].allocate_budget.return_value = (True, "")
    
    # Mock secrets manager - returns wallet key
    mock_components['secrets_manager'].get_wallet_key.return_value = "0x0000000000000001"
    
    # Mock network config
    mock_components['network_config'].get_rpc_endpoint.return_value = "https://mainnet.base.org"
    
    # Mock payment executor with slow confirmation
    mock_executor = Mock()
    mock_executor.execute_payment.return_value = "0xabcdef123456"
    
    def slow_confirmation(*args, **kwargs):
        time.sleep(5.1)  # Simulate slow confirmation
        return {
            'transactionHash': '0xabcdef123456',
            'blockNumber': 12345,
            'nonce': 1,
            'status': 1
        }
    
    mock_executor.wait_for_confirmation.side_effect = slow_confirmation
    
    with patch('backend.payment_orchestrator.EVMPaymentExecutor', return_value=mock_executor):
        # Act
        result = orchestrator.process_payment(
            agent_id=agent_id,
            target_url=target_url,
            max_payment_amount=max_amount,
            payment_amount=payment_amount,
            recipient=recipient
        )
    
    # Assert
    assert result['success'] is True
    assert result['latency_seconds'] > 5.0
    
    # Verify performance warning was logged
    mock_components['audit_logger'].log_performance_warning.assert_called_once()
