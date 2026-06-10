"""
Retry logic with exponential backoff for handling transient failures.
"""

import random
import time
from typing import Callable, Any, TypeVar
from utils.logger import get_logger

logger = get_logger(__name__)

T = TypeVar('T')


class RetryConfig:
    """Configuration for retry behavior."""
    
    def __init__(
        self,
        max_attempts: int = 3,
        base_delay: float = 1.0,
        max_delay: float = 60.0,
        exponential_base: float = 2.0,
        jitter: bool = True
    ):
        self.max_attempts = max_attempts
        self.base_delay = base_delay
        self.max_delay = max_delay
        self.exponential_base = exponential_base
        self.jitter = jitter
    
    def get_delay(self, attempt: int) -> float:
        """Calculate delay for given attempt number."""
        delay = self.base_delay * (self.exponential_base ** attempt)
        
        # Add jitter to prevent thundering herd
        if self.jitter:
            jitter_amount = random.uniform(0, delay * 0.1)
            delay += jitter_amount
        
        # Cap at max delay
        return min(delay, self.max_delay)


class RetryableError(Exception):
    """Indicates an error that should be retried."""
    pass


class FatalError(Exception):
    """Indicates an error that should not be retried."""
    pass


def retry(
    func: Callable[..., T],
    *args,
    config: RetryConfig = None,
    on_retry: Callable = None,
    **kwargs
) -> T:
    """
    Execute function with exponential backoff retry.
    
    Args:
        func: Function to execute
        config: RetryConfig instance
        on_retry: Callback function called before each retry
        *args, **kwargs: Arguments to pass to function
    
    Returns:
        Function return value
    
    Raises:
        FatalError: If error should not be retried
        Exception: If all retries exhausted
    """
    config = config or RetryConfig()
    last_exception = None
    
    for attempt in range(config.max_attempts):
        try:
            return func(*args, **kwargs)
        except FatalError:
            raise
        except Exception as e:
            last_exception = e
            
            if attempt < config.max_attempts - 1:
                delay = config.get_delay(attempt)
                logger.warning(
                    f"Attempt {attempt + 1}/{config.max_attempts} failed: {str(e)}. "
                    f"Retrying in {delay:.2f}s..."
                )
                
                if on_retry:
                    on_retry(attempt, e, delay)
                
                time.sleep(delay)
            else:
                logger.error(
                    f"All {config.max_attempts} attempts failed. "
                    f"Last error: {str(e)}"
                )
    
    if last_exception:
        raise last_exception
    
    raise RuntimeError("Unexpected retry exhaustion")


class IdempotencyHandler:
    """Handles idempotent processing of events."""
    
    def __init__(self, db_session):
        self.db = db_session
    
    def is_processed(self, event_id: str) -> bool:
        """Check if event has already been processed."""
        from models.database import NotificationLog
        
        existing = self.db.query(NotificationLog).filter(
            NotificationLog.event_id == event_id
        ).first()
        
        return existing is not None
    
    def mark_processed(self, event_id: str, status: str = "PROCESSING") -> bool:
        """Mark event as processed."""
        from models.database import NotificationLog
        from datetime import datetime
        
        # Check again (double-check pattern)
        existing = self.db.query(NotificationLog).filter(
            NotificationLog.event_id == event_id
        ).first()
        
        if existing:
            logger.debug(f"Event {event_id} already processed, skipping")
            return False
        
        # Create entry (this will fail if event_id is duplicated due to UNIQUE constraint)
        try:
            entry = NotificationLog(
                event_id=event_id,
                status=status,
                created_at=datetime.utcnow()
            )
            self.db.add(entry)
            self.db.commit()
            return True
        except Exception as e:
            self.db.rollback()
            logger.warning(f"Failed to mark event {event_id} as processed: {str(e)}")
            return False
