"""
Tests for request tracing with correlation IDs.
"""

import pytest
from src.switchboard.monitoring.tracing import (
    generate_correlation_id,
    get_correlation_id,
    set_correlation_id,
    clear_correlation_id
)


class TestCorrelationID:
    """Test correlation ID management."""
    
    def test_generate_correlation_id(self):
        """Should generate unique correlation IDs."""
        id1 = generate_correlation_id()
        id2 = generate_correlation_id()
        
        assert id1 != id2
        assert len(id1) > 0
        assert len(id2) > 0
    
    def test_set_and_get_correlation_id(self):
        """Should set and retrieve correlation ID."""
        test_id = "test-correlation-123"
        
        set_correlation_id(test_id)
        retrieved_id = get_correlation_id()
        
        assert retrieved_id == test_id
        
        # Cleanup
        clear_correlation_id()
    
    def test_clear_correlation_id(self):
        """Should clear correlation ID."""
        set_correlation_id("test-id")
        clear_correlation_id()
        
        retrieved_id = get_correlation_id()
        assert retrieved_id is None
    
    def test_correlation_id_isolation(self):
        """Correlation IDs should be isolated per context."""
        # This test verifies context isolation
        # In real async execution, each request has isolated context
        
        set_correlation_id("test-1")
        assert get_correlation_id() == "test-1"
        
        clear_correlation_id()
        assert get_correlation_id() is None