"""
Main FastAPI application.

This is the entry point - run with: uvicorn src.switchboard.main:app --reload
"""

import time
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from starlette.requests import Request
from prometheus_client import generate_latest, CONTENT_TYPE_LATEST
from src.switchboard.api.routes import router
from src.switchboard.config.settings import settings
from src.switchboard.monitoring.tracing import (
    generate_correlation_id,
    set_correlation_id,
    clear_correlation_id
)
from src.switchboard.monitoring.dashboard import dashboard_router
import structlog

# Configure structured logging
structlog.configure(
    processors=[
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.add_log_level,
        structlog.processors.JSONRenderer()
    ]
)

logger = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan context manager for startup and shutdown events.
    
    This replaces the deprecated on_event decorators.
    """
    # Startup
    logger.info(
        "Application starting",
        env=settings.app_env,
        default_model=settings.default_model
    )
    
    yield  # Application runs
    
    # Shutdown
    logger.info("Application shutting down")


# Create FastAPI app
app = FastAPI(
    title=settings.app_name,
    description="Intelligent LLM Router with low-latency model selection",
    version="0.1.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Tracing middleware - adds correlation ID to every request
@app.middleware("http")
async def tracing_middleware(request: Request, call_next):
    """
    Add correlation ID to every request for tracing.
    
    Correlation ID flows through:
    - All logs
    - Response headers
    - Error tracking
    """
    # Generate or extract correlation ID
    correlation_id = request.headers.get('X-Correlation-ID') or generate_correlation_id()
    set_correlation_id(correlation_id)
    
    # Log request start
    logger.info(
        "Request started",
        method=request.method,
        path=request.url.path,
        correlation_id=correlation_id
    )
    
    start_time = time.time()
    
    try:
        # Process request
        response = await call_next(request)
        
        # Add correlation ID to response headers
        response.headers['X-Correlation-ID'] = correlation_id
        
        # Log request completion
        duration_ms = (time.time() - start_time) * 1000
        logger.info(
            "Request completed",
            method=request.method,
            path=request.url.path,
            status_code=response.status_code,
            duration_ms=duration_ms,
            correlation_id=correlation_id
        )
        
        return response
    
    except Exception as e:
        # Log errors with correlation ID
        logger.error(
            "Request failed",
            method=request.method,
            path=request.url.path,
            error=str(e),
            correlation_id=correlation_id
        )
        raise
    
    finally:
        # Clean up context
        clear_correlation_id()

# Include API routes
app.include_router(router, prefix="/api/v1", tags=["chat"])
app.include_router(dashboard_router, tags=["monitoring"])



@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "service": settings.app_name,
        "version": "0.2.0",
        "status": "running"
    }


@app.get("/metrics")
async def metrics_endpoint():
    """
    Prometheus metrics endpoint.
    
    Returns metrics in Prometheus text format.
    Scrape this endpoint with Prometheus or view in browser.
    """
    return Response(
        content=generate_latest(),
        media_type=CONTENT_TYPE_LATEST
    )