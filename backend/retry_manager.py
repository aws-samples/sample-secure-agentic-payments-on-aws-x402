"""
Retry management with exponential backoff for transient failures.

This module provides retry logic for handling transient network errors
and infrastructure failures with exponential backoff strategy.
"""

import time
import logging
from typing import Callable, TypeVar, Optional, Any
from functools import wraps


logger = logging.getLogger(__name__)

T = TypeVar('T')


class RetryManager:
    """
    Manage retry logic with exponential backoff.
    
    Implements retry strategy for transient failures with configurable
    backoff delays and maximum retry attempts.
    """
    
    DEFAULT_BACKOFF_DELAYS = [1.0, 2.0, 4.0]  # seconds
    DEFAULT_MAX_ATTEMPTS = 3
    
    def __init__(
        self,
        max_attempts: int = DEFAULT_MAX_ATTEMPTS,
        backoff_delays: Optional[list[float]] = None
    ):
        """
        Initialize RetryManager.
        
        Args:
            max_attempts: Maximum number of retry attempts (default 3)
            backoff_delays: List of delay times in seconds for each retry
                          (default [1.0, 2.0, 4.0])
        """
        self.max_attempts = max_attempts
        self.backoff_delays = backoff_delays or self.DEFAULT_BACKOFF_DELAYS
        
        # Ensure we have enough delays for max attempts
        if len(self.backoff_delays) < max_attempts - 1:
            # Extend with exponential pattern
            last_delay = self.backoff_delays[-1]
            while len(self.backoff_delays) < max_attempts - 1:
                last_delay *= 2
                self.backoff_delays.append(last_delay)
    
    def retry_with_backoff(
        self,
        operation: Callable[..., T],
        *args,
        **kwargs
    ) -> T:
        """
        Execute operation with retry and exponential backoff.
        
        Retries the operation up to max_attempts times with exponentially
        increasing delays between attempts. Only retries on transient errors.
        
        Args:
            operation: Callable to execute
            *args: Positional arguments for operation
            **kwargs: Keyword arguments for operation
            
        Returns:
            Result of successful operation execution
            
        Raises:
            Exception: Last exception if all retries exhausted
        """
        last_exception = None
        
        for attempt in range(self.max_attempts):
            try:
                result = operation(*args, **kwargs)
                
                if attempt > 0:
                    logger.info(
                        f"Operation succeeded on attempt {attempt + 1}/{self.max_attempts}"
                    )
                
                return result
                
            except Exception as e:
                last_exception = e
                
                # Check if this is a retryable error
                if not self._is_retryable(e):
                    logger.warning(f"Non-retryable error encountered: {e}")
                    raise
                
                # If this was the last attempt, raise the exception
                if attempt == self.max_attempts - 1:
                    logger.error(
                        f"Operation failed after {self.max_attempts} attempts: {e}"
                    )
                    raise
                
                # Calculate delay for this attempt
                delay = self.backoff_delays[attempt]
                
                logger.warning(
                    f"Attempt {attempt + 1}/{self.max_attempts} failed: {e}. "
                    f"Retrying in {delay}s..."
                )
                
                time.sleep(delay)
        
        # Should never reach here, but just in case
        if last_exception:
            raise last_exception
        raise RuntimeError("Retry logic failed unexpectedly")
    
    def _is_retryable(self, exception: Exception) -> bool:
        """
        Determine if exception is retryable.
        
        Args:
            exception: Exception to check
            
        Returns:
            bool: True if exception should be retried, False otherwise
        """
        # Retryable exception types (transient errors)
        retryable_types = (
            ConnectionError,
            TimeoutError,
        )
        
        # Check exception type
        if isinstance(exception, retryable_types):
            return True
        
        # Check for specific error messages indicating transient issues
        error_message = str(exception).lower()
        transient_indicators = [
            'timeout',
            'connection',
            'network',
            'unavailable',
            'temporarily',
            'throttl',
        ]
        
        return any(indicator in error_message for indicator in transient_indicators)
    
    @staticmethod
    def with_retry(
        max_attempts: int = DEFAULT_MAX_ATTEMPTS,
        backoff_delays: Optional[list[float]] = None
    ):
        """
        Decorator for adding retry logic to functions.
        
        Args:
            max_attempts: Maximum number of retry attempts
            backoff_delays: List of delay times in seconds
            
        Returns:
            Decorator function
            
        Example:
            @RetryManager.with_retry(max_attempts=3)
            def fetch_data():
                # ... operation that might fail transiently
                pass
        """
        def decorator(func: Callable[..., T]) -> Callable[..., T]:
            @wraps(func)
            def wrapper(*args, **kwargs) -> T:
                retry_manager = RetryManager(
                    max_attempts=max_attempts,
                    backoff_delays=backoff_delays
                )
                return retry_manager.retry_with_backoff(func, *args, **kwargs)
            return wrapper
        return decorator


class RetryableOperation:
    """
    Context manager for retryable operations.
    
    Provides a cleaner interface for retry logic using context manager pattern.
    """
    
    def __init__(
        self,
        operation_name: str,
        max_attempts: int = RetryManager.DEFAULT_MAX_ATTEMPTS,
        backoff_delays: Optional[list[float]] = None
    ):
        """
        Initialize RetryableOperation.
        
        Args:
            operation_name: Name of operation for logging
            max_attempts: Maximum retry attempts
            backoff_delays: Backoff delay schedule
        """
        self.operation_name = operation_name
        self.retry_manager = RetryManager(max_attempts, backoff_delays)
        self.attempt = 0
    
    def __enter__(self):
        """Enter context manager."""
        self.attempt += 1
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Exit context manager."""
        if exc_type is None:
            # Success
            if self.attempt > 1:
                logger.info(
                    f"{self.operation_name} succeeded on attempt {self.attempt}"
                )
            return True
        
        # Check if we should retry
        if not self.retry_manager._is_retryable(exc_val):
            logger.warning(
                f"{self.operation_name} failed with non-retryable error: {exc_val}"
            )
            return False
        
        if self.attempt >= self.retry_manager.max_attempts:
            logger.error(
                f"{self.operation_name} failed after {self.attempt} attempts"
            )
            return False
        
        # Calculate delay
        delay = self.retry_manager.backoff_delays[self.attempt - 1]
        logger.warning(
            f"{self.operation_name} attempt {self.attempt} failed: {exc_val}. "
            f"Retrying in {delay}s..."
        )
        time.sleep(delay)
        
        # Suppress exception to allow retry
        return True
