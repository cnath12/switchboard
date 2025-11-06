"""
API endpoint tests.

Tests the HTTP interface using FastAPI's TestClient.
"""

import pytest


def test_health_endpoint(client):
    """Health check should return 200."""
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_metrics_endpoint(client):
    """Metrics endpoint should return stats."""
    response = client.get("/api/v1/metrics")
    assert response.status_code == 200
    data = response.json()
    assert "uptime_seconds" in data
    assert "total_requests" in data


def test_chat_endpoint_simple(client):
    """Chat endpoint should handle simple queries."""
    # Use a unique session ID to avoid context contamination
    session_id = "test_simple_query"
    
    # Clean up any existing session
    try:
        client.delete(f"/api/v1/context/{session_id}")
    except:
        pass  # Ignore cleanup errors
    
    response = client.post(
        "/api/v1/chat",
        json={"message": "Hello", "session_id": session_id}
    )
    
    assert response.status_code == 200
    data = response.json()
    
    assert "response" in data
    assert "routing" in data
    assert "metrics" in data
    assert data["routing"]["selected_model"] == "mock_fast"
    
    # Cleanup
    try:
        client.delete(f"/api/v1/context/{session_id}")
    except:
        pass  # Ignore cleanup errors in case event loop is closed


def test_chat_endpoint_complex(client):
    """Chat endpoint should route complex queries to smart model."""
    # Use a unique session ID to avoid context contamination
    session_id = "test_complex_query"
    
    # Clean up any existing session
    try:
        client.delete(f"/api/v1/context/{session_id}")
    except:
        pass  # Ignore cleanup errors
    
    response = client.post(
        "/api/v1/chat",
        json={
            "message": "Explain quantum mechanics in great detail with examples",
            "session_id": session_id
        }
    )
    
    assert response.status_code == 200
    data = response.json()
    
    assert data["routing"]["selected_model"] == "mock_smart"
    assert data["routing"]["complexity"] == "complex"
    
    # Cleanup
    try:
        client.delete(f"/api/v1/context/{session_id}")
    except:
        pass  # Ignore cleanup errors in case event loop is closed


def test_chat_endpoint_missing_message(client):
    """Chat endpoint should reject missing message."""
    response = client.post(
        "/api/v1/chat",
        json={"session_id": "test"}  # No message
    )
    
    assert response.status_code == 422  # Validation error


def test_root_endpoint(client):
    """Root endpoint should return service info."""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "service" in data
    assert "version" in data