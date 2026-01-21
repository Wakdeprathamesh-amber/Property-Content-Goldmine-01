"""
Retry Handler with Exponential Backoff
Handles retries with exponential backoff for rate limits and other errors
"""

import time
from typing import Callable, TypeVar, Optional, List, Type
from src.utils.logger import setup_logger

T = TypeVar('T')


class RateLimitError(Exception):
    """Exception raised when rate limit is detected"""
    pass


class RetryHandler:
    """
    Handles retries with exponential backoff
    """
    
    def __init__(
        self,
        max_retries: int = 3,
        initial_delay: float = 5.0,
        max_delay: float = 60.0,
        backoff_factor: float = 2.0,
        retryable_exceptions: Optional[List[Type[Exception]]] = None
    ):
        """
        Initialize retry handler
        
        Args:
            max_retries: Maximum number of retries (default: 3)
            initial_delay: Initial delay in seconds (default: 5.0)
            max_delay: Maximum delay in seconds (default: 60.0)
            backoff_factor: Factor to multiply delay on each retry (default: 2.0)
            retryable_exceptions: List of exception types to retry on (default: all exceptions)
        """
        self.logger = setup_logger(self.__class__.__name__)
        self.max_retries = max_retries
        self.initial_delay = initial_delay
        self.max_delay = max_delay
        self.backoff_factor = backoff_factor
        self.retryable_exceptions = retryable_exceptions or [Exception]
    
    def retry(
        self,
        func: Callable[[], T],
        on_retry: Optional[Callable[[int, Exception], None]] = None,
        on_rate_limit: Optional[Callable[[], None]] = None
    ) -> T:
        """
        Execute function with retry logic and exponential backoff
        
        Args:
            func: Function to execute
            on_retry: Optional callback called on each retry (attempt_number, exception)
            on_rate_limit: Optional callback called when rate limit is detected
        
        Returns:
            Result of function execution
        
        Raises:
            Last exception if all retries fail
        """
        last_exception = None
        
        for attempt in range(self.max_retries + 1):
            try:
                return func()
            except Exception as e:
                last_exception = e
                
                # Check if exception is retryable
                if not any(isinstance(e, exc_type) for exc_type in self.retryable_exceptions):
                    raise
                
                # Check for rate limit
                is_rate_limit = (
                    isinstance(e, RateLimitError) or
                    '429' in str(e) or
                    'rate limit' in str(e).lower() or
                    'too many requests' in str(e).lower()
                )
                
                if is_rate_limit and on_rate_limit:
                    on_rate_limit()
                
                if attempt < self.max_retries:
                    # Calculate delay with exponential backoff
                    delay = min(
                        self.initial_delay * (self.backoff_factor ** attempt),
                        self.max_delay
                    )
                    
                    self.logger.warning(
                        f"Attempt {attempt + 1}/{self.max_retries + 1} failed: {e}. "
                        f"Retrying in {delay:.1f} seconds..."
                    )
                    
                    if on_retry:
                        on_retry(attempt + 1, e)
                    
                    time.sleep(delay)
                else:
                    self.logger.error(
                        f"All {self.max_retries + 1} attempts failed. Last error: {e}"
                    )
                    raise
        
        # Should never reach here, but just in case
        if last_exception:
            raise last_exception
        raise Exception("Retry failed for unknown reason")


def retry_with_backoff(
    func: Callable[[], T],
    max_retries: int = 3,
    initial_delay: float = 5.0,
    max_delay: float = 60.0,
    on_rate_limit: Optional[Callable[[], None]] = None
) -> T:
    """
    Convenience function for retrying with exponential backoff
    
    Args:
        func: Function to execute
        max_retries: Maximum number of retries
        initial_delay: Initial delay in seconds
        max_delay: Maximum delay in seconds
        on_rate_limit: Optional callback when rate limit detected
    
    Returns:
        Result of function execution
    """
    handler = RetryHandler(
        max_retries=max_retries,
        initial_delay=initial_delay,
        max_delay=max_delay
    )
    return handler.retry(func, on_rate_limit=on_rate_limit)
