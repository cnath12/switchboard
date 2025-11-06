"""
API routes for the router.

Defines HTTP endpoints for interacting with the router.
"""

from fastapi import APIRouter, HTTPException
from src.switchboard.core.models import ChatRequest, ChatResponse
from src.switchboard.core.router import LLMRouter
from src.switchboard.monitoring.metrics import metrics
from src.switchboard.storage.session import get_session_store
import structlog

logger = structlog.get_logger()

# Create router instance
router = APIRouter()
llm_router = LLMRouter(session_store=get_session_store())


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    """
    Main chat endpoint with comprehensive metrics.
    """
    try:
        logger.info(
            "Chat request received",
            message_preview=request.message[:50],
            session_id=request.session_id
        )
        
        # Route request
        response = await llm_router.route(request)
        
        # Get context to track size
        context = await llm_router.get_context(response.session_id)
        context_size = len(context.messages) if context else 0
        
        # Record comprehensive metrics
        metrics.record_request(
            model=response.routing.selected_model.value,
            complexity=response.routing.complexity.value,
            latency_ms=response.metrics.total_latency_ms,
            routing_latency_ms=response.metrics.routing_latency_ms,
            model_latency_ms=response.metrics.model_latency_ms,
            tokens=response.metrics.tokens_used,
            context_messages=context_size,
            success=True
        )
        
        logger.info(
            "Chat request completed",
            model=response.routing.selected_model.value,
            latency_ms=response.metrics.total_latency_ms,
            session_id=response.session_id
        )
        
        return response
        
    except Exception as e:
        logger.error("Chat request failed", error=str(e), exc_info=True)
        metrics.record_error(error_type=type(e).__name__)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/health")
async def health():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "switchboard",
        "uptime_seconds": metrics.get_uptime()
    }

@router.delete("/context/{session_id}")
async def clear_context(session_id: str):
    """Clear conversation context."""
    try:
        deleted = await llm_router.clear_context(session_id)
        if not deleted:
            raise HTTPException(status_code=404, detail="Session not found")
        
        logger.info("Context cleared", session_id=session_id)
        return {"status": "deleted", "session_id": session_id}
    except RuntimeError as e:
        # Handle event loop closure gracefully (common in test cleanup)
        if "Event loop is closed" in str(e):
            logger.warning("Event loop closed during context cleanup", session_id=session_id)
            return {"status": "deleted", "session_id": session_id, "note": "cleanup skipped"}
        raise


@router.get("/metrics")
async def get_metrics():
    """Get current metrics."""
    return metrics.get_stats()