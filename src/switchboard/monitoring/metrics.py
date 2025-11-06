"""
Prometheus metrics for monitoring router performance.

Tracks:
- Request counts by model
- Latency distributions (histograms)
- Error rates
- Context sizes
- Routing decisions
"""

from prometheus_client import Counter, Histogram, Gauge, Info
from typing import Optional
import time

# ============= Prometheus Metrics =============

# Request counters
requests_total = Counter(
    'switchboard_requests_total',
    'Total number of routing requests',
    ['model', 'complexity', 'status']
)

# Latency histograms (in seconds, Prometheus standard)
request_latency = Histogram(
    'switchboard_request_latency_seconds',
    'Total request latency',
    ['model'],
    buckets=(0.05, 0.1, 0.25, 0.5, 0.75, 1.0, 2.5, 5.0, 10.0)
)

routing_latency = Histogram(
    'switchboard_routing_latency_seconds',
    'Routing decision latency',
    buckets=(0.001, 0.005, 0.01, 0.025, 0.05, 0.1)
)

model_latency = Histogram(
    'switchboard_model_latency_seconds',
    'Model inference latency',
    ['model'],
    buckets=(0.05, 0.1, 0.25, 0.5, 0.75, 1.0, 2.5, 5.0)
)

# Context tracking
context_size = Histogram(
    'switchboard_context_messages',
    'Number of messages in conversation context',
    buckets=(0, 2, 5, 10, 20, 50, 100)
)

# Token usage
tokens_used = Counter(
    'switchboard_tokens_total',
    'Total tokens used',
    ['model']
)

# Error tracking
errors_total = Counter(
    'switchboard_errors_total',
    'Total number of errors',
    ['error_type']
)

# Active sessions gauge
active_sessions = Gauge(
    'switchboard_active_sessions',
    'Number of active conversation sessions'
)

# System info
system_info = Info(
    'switchboard_system',
    'System information'
)

# Set system info once
system_info.info({
    'version': '0.2.0',
    'phase': '3_observability'
})


# ============= Helper Class =============

class MetricsCollector:
    """
    High-level metrics collector that wraps Prometheus metrics.
    
    Provides convenient methods for recording events.
    """
    
    def __init__(self):
        self.start_time = time.time()
    
    def record_request(
        self,
        model: str,
        complexity: str,
        latency_ms: float,
        routing_latency_ms: float,
        model_latency_ms: float,
        tokens: Optional[int] = None,
        context_messages: Optional[int] = None,
        success: bool = True
    ):
        """
        Record a complete request with all metrics.
        
        Args:
            model: Model used
            complexity: Query complexity (simple/moderate/complex)
            latency_ms: Total latency in milliseconds
            routing_latency_ms: Routing decision latency
            model_latency_ms: Model inference latency
            tokens: Number of tokens used
            context_messages: Number of messages in context
            success: Whether request succeeded
        """
        status = "success" if success else "error"
        
        # Record counter
        requests_total.labels(
            model=model,
            complexity=complexity,
            status=status
        ).inc()
        
        # Record latencies (convert ms to seconds for Prometheus)
        request_latency.labels(model=model).observe(latency_ms / 1000)
        routing_latency.observe(routing_latency_ms / 1000)
        model_latency.labels(model=model).observe(model_latency_ms / 1000)
        
        # Record tokens
        if tokens:
            tokens_used.labels(model=model).inc(tokens)
        
        # Record context size
        if context_messages is not None:
            context_size.observe(context_messages)
    
    def record_error(self, error_type: str):
        """Record an error."""
        errors_total.labels(error_type=error_type).inc()
    
    def set_active_sessions(self, count: int):
        """Update active session count."""
        active_sessions.set(count)
    
    def get_uptime(self) -> float:
        """Get system uptime in seconds."""
        return time.time() - self.start_time
    
    def get_stats(self) -> dict:
        """
        Get summary statistics.
        
        Returns:
            Dictionary with summary metrics
        """
        # Calculate total requests by summing all label combinations
        total_requests = 0
        for counter in requests_total._metrics.values():
            # Prometheus Counter objects have a _value attribute
            if hasattr(counter, '_value') and hasattr(counter._value, 'get'):
                total_requests += counter._value.get()
        
        # Get active sessions value
        active_count = 0
        if hasattr(active_sessions, '_value') and hasattr(active_sessions._value, 'get'):
            active_count = active_sessions._value.get()
        
        return {
            "uptime_seconds": self.get_uptime(),
            "total_requests": total_requests,
            "active_sessions": active_count
        }


# Global metrics instance
metrics = MetricsCollector()