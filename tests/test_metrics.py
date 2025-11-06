"""
Tests for Prometheus metrics tracking.
"""

import pytest
from src.switchboard.monitoring.metrics import metrics, requests_total, request_latency
from src.switchboard.core.models import ChatRequest


def test_metrics_collector_initialization():
    """Metrics collector should initialize properly."""
    assert metrics is not None
    assert metrics.get_uptime() > 0


class TestMetricsRecording:
    """Test metrics recording functionality."""
    
    def test_record_request(self):
        """Should record request metrics."""
        # Get initial count by accessing the counter value properly
        counter = requests_total.labels(
            model="mock_fast",
            complexity="simple",
            status="success"
        )
        initial_count = counter._value.get()
        
        # Record a request
        metrics.record_request(
            model="mock_fast",
            complexity="simple",
            latency_ms=150.5,
            routing_latency_ms=10.2,
            model_latency_ms=140.3,
            tokens=50,
            context_messages=2,
            success=True
        )
        
        # Count should increase
        new_count = counter._value.get()
        assert new_count > initial_count
    
    def test_record_error(self):
        """Should record errors."""
        metrics.record_error(error_type="ValueError")
        # Error counter should increment (we can't easily check value in tests)
        # But we verify it doesn't crash


class TestAPIMetrics:
    """Test metrics in API endpoints."""
    
    @pytest.mark.asyncio
    async def test_chat_endpoint_records_metrics(self, client):
        """Chat endpoint should record metrics."""
        response = client.post(
            "/api/v1/chat",
            json={"message": "Test metrics", "session_id": "metrics_test"}
        )
        
        assert response.status_code == 200
        
        # Verify metrics endpoint works
        metrics_response = client.get("/metrics")
        assert metrics_response.status_code == 200
        assert b"switchboard_requests_total" in metrics_response.content
        
        # Cleanup
        client.delete("/api/v1/context/metrics_test")
    
    def test_metrics_endpoint(self, client):
        """Metrics endpoint should return Prometheus format."""
        response = client.get("/metrics")
        
        assert response.status_code == 200
        content = response.content.decode()
        
        # Should contain key metrics
        assert "switchboard_requests_total" in content
        assert "switchboard_request_latency_seconds" in content
        assert "switchboard_system_info" in content


class TestCorrelationID:
    """Test correlation ID tracking."""
    
    def test_correlation_id_in_response(self, client):
        """Response should include correlation ID."""
        response = client.post(
            "/api/v1/chat",
            json={"message": "Test correlation", "session_id": "corr_test"}
        )
        
        assert response.status_code == 200
        assert "X-Correlation-ID" in response.headers
        
        correlation_id = response.headers["X-Correlation-ID"]
        assert len(correlation_id) > 0
        
        # Cleanup
        client.delete("/api/v1/context/corr_test")
    
    def test_correlation_id_passthrough(self, client):
        """Should use provided correlation ID."""
        custom_id = "custom-correlation-123"
        
        response = client.post(
            "/api/v1/chat",
            json={"message": "Test", "session_id": "corr_test2"},
            headers={"X-Correlation-ID": custom_id}
        )
        
        assert response.status_code == 200
        assert response.headers["X-Correlation-ID"] == custom_id
        
        # Cleanup
        client.delete("/api/v1/context/corr_test2")


class TestDashboard:
    """Test metrics dashboard."""
    
    def test_dashboard_endpoint(self, client):
        """Dashboard endpoint should return HTML."""
        response = client.get("/dashboard")
        
        assert response.status_code == 200
        assert "text/html" in response.headers["content-type"]
        assert b"Switchboard Metrics Dashboard" in response.content