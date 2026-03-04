"""
Error handling and categorization for payment system.

This module provides structured error handling with categorization,
error code mapping, and formatted error responses for the payment system.
"""

import time
from typing import Dict, Any, Optional
from enum import Enum


class ErrorCategory(Enum):
    """Error categories for payment system."""
    VALIDATION = "validation"
    INFRASTRUCTURE = "infrastructure"
    PAYMENT = "payment"


class ErrorCode(Enum):
    """Machine-readable error codes."""
    # Validation errors (4xx-equivalent)
    INVALID_PAYMENT_REQUEST = "INVALID_PAYMENT_REQUEST"
    URL_NOT_ALLOWED = "URL_NOT_ALLOWED"
    BUDGET_EXCEEDED = "BUDGET_EXCEEDED"
    UNAUTHORIZED_AGENT = "UNAUTHORIZED_AGENT"
    UNSUPPORTED_TOKEN = "UNSUPPORTED_TOKEN"
    UNSUPPORTED_NETWORK = "UNSUPPORTED_NETWORK"
    INVALID_AMOUNT = "INVALID_AMOUNT"
    INVALID_ADDRESS = "INVALID_ADDRESS"
    
    # Infrastructure errors (5xx-equivalent)
    SECRETS_MANAGER_UNAVAILABLE = "SECRETS_MANAGER_UNAVAILABLE"
    DYNAMODB_UNAVAILABLE = "DYNAMODB_UNAVAILABLE"
    RPC_ENDPOINT_UNREACHABLE = "RPC_ENDPOINT_UNREACHABLE"
    TRANSACTION_TIMEOUT = "TRANSACTION_TIMEOUT"
    INTERNAL_ERROR = "INTERNAL_ERROR"
    
    # Payment errors
    INSUFFICIENT_WALLET_BALANCE = "INSUFFICIENT_WALLET_BALANCE"
    TRANSACTION_REVERTED = "TRANSACTION_REVERTED"
    GAS_PRICE_TOO_HIGH = "GAS_PRICE_TOO_HIGH"
    NONCE_CONFLICT = "NONCE_CONFLICT"
    REPLAY_ATTACK_DETECTED = "REPLAY_ATTACK_DETECTED"


class ErrorHandler:
    """
    Handle and format errors with proper categorization.
    
    Provides structured error responses with human-readable messages,
    machine-readable error codes, and appropriate error categories.
    """
    
    # Map error codes to categories
    ERROR_CATEGORY_MAP = {
        # Validation errors
        ErrorCode.INVALID_PAYMENT_REQUEST: ErrorCategory.VALIDATION,
        ErrorCode.URL_NOT_ALLOWED: ErrorCategory.VALIDATION,
        ErrorCode.BUDGET_EXCEEDED: ErrorCategory.VALIDATION,
        ErrorCode.UNAUTHORIZED_AGENT: ErrorCategory.VALIDATION,
        ErrorCode.UNSUPPORTED_TOKEN: ErrorCategory.VALIDATION,
        ErrorCode.UNSUPPORTED_NETWORK: ErrorCategory.VALIDATION,
        ErrorCode.INVALID_AMOUNT: ErrorCategory.VALIDATION,
        ErrorCode.INVALID_ADDRESS: ErrorCategory.VALIDATION,
        
        # Infrastructure errors
        ErrorCode.SECRETS_MANAGER_UNAVAILABLE: ErrorCategory.INFRASTRUCTURE,
        ErrorCode.DYNAMODB_UNAVAILABLE: ErrorCategory.INFRASTRUCTURE,
        ErrorCode.RPC_ENDPOINT_UNREACHABLE: ErrorCategory.INFRASTRUCTURE,
        ErrorCode.TRANSACTION_TIMEOUT: ErrorCategory.INFRASTRUCTURE,
        ErrorCode.INTERNAL_ERROR: ErrorCategory.INFRASTRUCTURE,
        
        # Payment errors
        ErrorCode.INSUFFICIENT_WALLET_BALANCE: ErrorCategory.PAYMENT,
        ErrorCode.TRANSACTION_REVERTED: ErrorCategory.PAYMENT,
        ErrorCode.GAS_PRICE_TOO_HIGH: ErrorCategory.PAYMENT,
        ErrorCode.NONCE_CONFLICT: ErrorCategory.PAYMENT,
        ErrorCode.REPLAY_ATTACK_DETECTED: ErrorCategory.PAYMENT,
    }
    
    # Default error messages
    ERROR_MESSAGES = {
        ErrorCode.INVALID_PAYMENT_REQUEST: "Payment request format is invalid",
        ErrorCode.URL_NOT_ALLOWED: "Target URL is not in the approved allowlist",
        ErrorCode.BUDGET_EXCEEDED: "Daily budget limit exceeded for this agent",
        ErrorCode.UNAUTHORIZED_AGENT: "Agent is not authorized to make payments",
        ErrorCode.UNSUPPORTED_TOKEN: "Payment token is not supported",
        ErrorCode.UNSUPPORTED_NETWORK: "Network is not supported",
        ErrorCode.INVALID_AMOUNT: "Payment amount must be positive",
        ErrorCode.INVALID_ADDRESS: "Recipient address is not a valid EVM address",
        
        ErrorCode.SECRETS_MANAGER_UNAVAILABLE: "Unable to retrieve wallet key from Secrets Manager",
        ErrorCode.DYNAMODB_UNAVAILABLE: "Database service is temporarily unavailable",
        ErrorCode.RPC_ENDPOINT_UNREACHABLE: "Blockchain network is unreachable",
        ErrorCode.TRANSACTION_TIMEOUT: "Transaction confirmation timed out",
        ErrorCode.INTERNAL_ERROR: "An internal error occurred",
        
        ErrorCode.INSUFFICIENT_WALLET_BALANCE: "Wallet has insufficient balance for payment",
        ErrorCode.TRANSACTION_REVERTED: "Blockchain transaction was reverted",
        ErrorCode.GAS_PRICE_TOO_HIGH: "Gas price exceeds acceptable threshold",
        ErrorCode.NONCE_CONFLICT: "Transaction nonce conflict detected",
        ErrorCode.REPLAY_ATTACK_DETECTED: "Duplicate transaction detected (replay attack)",
    }
    
    @staticmethod
    def format_error_response(
        error_code: ErrorCode,
        transaction_id: str,
        custom_message: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Format structured error response.
        
        Args:
            error_code: Machine-readable error code
            transaction_id: Unique transaction identifier for tracking
            custom_message: Optional custom error message (overrides default)
            details: Optional additional error details
            
        Returns:
            dict: Structured error response
        """
        category = ErrorHandler.ERROR_CATEGORY_MAP.get(
            error_code,
            ErrorCategory.INFRASTRUCTURE
        )
        
        message = custom_message or ErrorHandler.ERROR_MESSAGES.get(
            error_code,
            "An error occurred"
        )
        
        response = {
            "success": False,
            "error": message,
            "error_code": error_code.value,
            "error_category": category.value,
            "transaction_id": transaction_id,
            "timestamp": int(time.time())
        }
        
        if details:
            response["details"] = details
        
        return response
    
    @staticmethod
    def should_retry(error_code: ErrorCode) -> bool:
        """
        Determine if error is retryable.
        
        Args:
            error_code: Error code to check
            
        Returns:
            bool: True if error should be retried, False otherwise
        """
        # Only infrastructure errors should be retried
        retryable_errors = {
            ErrorCode.RPC_ENDPOINT_UNREACHABLE,
            ErrorCode.TRANSACTION_TIMEOUT,
            ErrorCode.INTERNAL_ERROR,
        }
        
        return error_code in retryable_errors
    
    @staticmethod
    def should_emit_alarm(error_code: ErrorCode) -> bool:
        """
        Determine if error should trigger CloudWatch alarm.
        
        Args:
            error_code: Error code to check
            
        Returns:
            bool: True if alarm should be emitted, False otherwise
        """
        # Critical infrastructure errors should trigger alarms
        alarm_errors = {
            ErrorCode.SECRETS_MANAGER_UNAVAILABLE,
            ErrorCode.DYNAMODB_UNAVAILABLE,
            ErrorCode.REPLAY_ATTACK_DETECTED,
        }
        
        return error_code in alarm_errors
    
    @staticmethod
    def get_category(error_code: ErrorCode) -> ErrorCategory:
        """
        Get error category for given error code.
        
        Args:
            error_code: Error code
            
        Returns:
            ErrorCategory: Category of the error
        """
        return ErrorHandler.ERROR_CATEGORY_MAP.get(
            error_code,
            ErrorCategory.INFRASTRUCTURE
        )
    
    @staticmethod
    def from_exception(
        exception: Exception,
        transaction_id: str,
        default_code: ErrorCode = ErrorCode.INTERNAL_ERROR
    ) -> Dict[str, Any]:
        """
        Create error response from exception.
        
        Args:
            exception: Exception that occurred
            transaction_id: Transaction identifier
            default_code: Default error code if specific mapping not found
            
        Returns:
            dict: Structured error response
        """
        # Map common exception types to error codes
        exception_type = type(exception).__name__
        
        error_code_map = {
            'TimeoutError': ErrorCode.TRANSACTION_TIMEOUT,
            'ConnectionError': ErrorCode.RPC_ENDPOINT_UNREACHABLE,
            'ValueError': ErrorCode.INVALID_PAYMENT_REQUEST,
        }
        
        error_code = error_code_map.get(exception_type, default_code)
        
        return ErrorHandler.format_error_response(
            error_code=error_code,
            transaction_id=transaction_id,
            custom_message=str(exception),
            details={"exception_type": exception_type}
        )
