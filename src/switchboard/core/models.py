"""
Data models for the router.
"""

from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, Dict, Any, List
from datetime import datetime
from enum import Enum


class ModelType(str, Enum):
    """Available model types."""
    MOCK_FAST = "mock_fast"
    MOCK_SMART = "mock_smart"
    MOCK_CREATIVE = "mock_creative"


class QueryComplexity(str, Enum):
    """Query complexity levels."""
    SIMPLE = "simple"
    MODERATE = "moderate"
    COMPLEX = "complex"


class ChatMessage(BaseModel):
    """A single message in a conversation."""
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "role": "user",
                "content": "What is the capital of France?",
                "timestamp": "2025-01-15T10:30:00Z"
            }
        }
    )
    
    role: str = Field(..., description="Role: 'user' or 'assistant'")
    content: str = Field(..., description="Message content")
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class ChatRequest(BaseModel):
    """Request to the chat endpoint."""
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "message": "Explain quantum computing in simple terms",
                "session_id": "sess_123",
                "user_id": "user_456"
            }
        }
    )
    
    message: str = Field(..., min_length=1, description="User's message")
    session_id: Optional[str] = Field(None, description="Session ID for context")
    user_id: Optional[str] = Field(None, description="User identifier")


class RoutingDecision(BaseModel):
    """Routing decision metadata."""
    selected_model: ModelType
    complexity: QueryComplexity
    reasoning: str = Field(..., description="Why this model was chosen")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence in decision")


class PerformanceMetrics(BaseModel):
    """Performance metrics for a request."""
    model_config = ConfigDict(protected_namespaces=())  # Fix model_ warning
    
    total_latency_ms: float
    routing_latency_ms: float
    model_latency_ms: float
    tokens_used: Optional[int] = None


class ChatResponse(BaseModel):
    """Response from the chat endpoint."""
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "response": "Quantum computing uses quantum mechanics principles...",
                "routing": {
                    "selected_model": "mock_smart",
                    "complexity": "complex",
                    "reasoning": "Query requires detailed explanation",
                    "confidence": 0.85
                },
                "metrics": {
                    "total_latency_ms": 245.5,
                    "routing_latency_ms": 12.3,
                    "model_latency_ms": 233.2,
                    "tokens_used": 150
                },
                "session_id": "sess_123"
            }
        }
    )
    
    response: str = Field(..., description="AI's response")
    routing: RoutingDecision
    metrics: PerformanceMetrics
    session_id: str


class ConversationContext(BaseModel):
    """Context for a conversation session."""
    session_id: str
    user_id: Optional[str] = None
    messages: List[ChatMessage] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = Field(default_factory=dict)
    
    def add_message(self, role: str, content: str):
        """Add a message to the conversation."""
        message = ChatMessage(role=role, content=content)
        self.messages.append(message)
        self.updated_at = datetime.utcnow()
    
    def get_recent_messages(self, n: int = 10) -> List[ChatMessage]:
        """Get the last n messages."""
        return self.messages[-n:]