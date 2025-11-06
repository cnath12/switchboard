"""
Request tracing with correlation IDs.

Enables tracking a request through the entire system:
- API → Router → Model → Storage
"""

import uuid
from contextvars import ContextVar
from typing import Optional
import structlog

# Context variable for correlation ID (thread-safe)
correlation_id_ctx: ContextVar[Optional[str]] = ContextVar(
    'correlation_id',
    default=None
)


def generate_correlation_id() -> str:
    """Generate a unique correlation ID."""
    return str(uuid.uuid4())


def get_correlation_id() -> Optional[str]:
    """Get current correlation ID from context."""
    return correlation_id_ctx.get()


def set_correlation_id(correlation_id: str):
    """Set correlation ID in context."""
    correlation_id_ctx.set(correlation_id)


def clear_correlation_id():
    """Clear correlation ID from context."""
    correlation_id_ctx.set(None)


# Structlog processor to add correlation ID to all logs
def add_correlation_id(logger, method_name, event_dict):
    """
    Structlog processor that adds correlation_id to every log entry.
    
    Usage in structlog.configure():
        processors=[
            add_correlation_id,
            ...
        ]
    """
    correlation_id = get_correlation_id()
    if correlation_id:
        event_dict['correlation_id'] = correlation_id
    return event_dict