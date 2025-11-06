"""
Session storage using Redis.

Manages conversation contexts with persistence:
- Store/retrieve conversation history
- Session expiration
- Efficient serialization
"""

import json
from typing import Optional
from datetime import datetime, timedelta
import redis.asyncio as redis
from src.switchboard.core.models import ConversationContext, ChatMessage
from src.switchboard.config.settings import settings
import structlog

logger = structlog.get_logger()


class SessionStore:
    """
    Manages conversation sessions in Redis.
    
    Key pattern: session:{session_id}
    TTL: 24 hours (configurable)
    """
    
    def __init__(self, redis_client: Optional[redis.Redis] = None):
        """
        Initialize session store.
        
        Args:
            redis_client: Optional Redis client. If None, creates one.
        """
        self.redis = redis_client
        self._initialized = False
    
    async def _ensure_connection(self):
        """Lazy initialization of Redis connection."""
        if not self._initialized:
            if self.redis is None:
                self.redis = await redis.from_url(
                    f"redis://{settings.redis_host}:{settings.redis_port}/{settings.redis_db}",
                    encoding="utf-8",
                    decode_responses=True
                )
            self._initialized = True
            logger.info("Redis connection established")
    
    def _serialize_context(self, context: ConversationContext) -> str:
        """
        Serialize context to JSON string.
        
        Pydantic models have .model_dump() which converts to dict.
        """
        return json.dumps(context.model_dump(), default=str)
    
    def _deserialize_context(self, data: str) -> ConversationContext:
        """Deserialize JSON string back to ConversationContext."""
        context_dict = json.loads(data)
        
        # Convert message dicts back to ChatMessage objects
        if "messages" in context_dict:
            context_dict["messages"] = [
                ChatMessage(**msg) for msg in context_dict["messages"]
            ]
        
        return ConversationContext(**context_dict)
    
    async def get_context(self, session_id: str) -> Optional[ConversationContext]:
        """
        Retrieve conversation context for a session.
        
        Args:
            session_id: Unique session identifier
            
        Returns:
            ConversationContext if found, None otherwise
        """
        await self._ensure_connection()
        
        key = f"session:{session_id}"
        data = await self.redis.get(key)
        
        if data is None:
            logger.info("Session not found", session_id=session_id)
            return None
        
        context = self._deserialize_context(data)
        logger.info(
            "Session retrieved",
            session_id=session_id,
            message_count=len(context.messages)
        )
        return context
    
    async def save_context(
        self,
        context: ConversationContext,
        ttl_hours: int = 24
    ) -> bool:
        """
        Save conversation context to Redis.
        
        Args:
            context: The conversation context
            ttl_hours: Time-to-live in hours
            
        Returns:
            True if saved successfully
        """
        await self._ensure_connection()
        
        key = f"session:{context.session_id}"
        data = self._serialize_context(context)
        ttl = timedelta(hours=ttl_hours)
        
        await self.redis.setex(key, ttl, data)
        
        logger.info(
            "Session saved",
            session_id=context.session_id,
            message_count=len(context.messages),
            ttl_hours=ttl_hours
        )
        return True
    
    async def delete_context(self, session_id: str) -> bool:
        """
        Delete a session.
        
        Args:
            session_id: Session to delete
            
        Returns:
            True if deleted, False if not found
        """
        await self._ensure_connection()
        
        key = f"session:{session_id}"
        result = await self.redis.delete(key)
        
        logger.info("Session deleted", session_id=session_id, existed=bool(result))
        return bool(result)
    
    async def get_or_create_context(
        self,
        session_id: str,
        user_id: Optional[str] = None
    ) -> ConversationContext:
        """
        Get existing context or create new one.
        
        Args:
            session_id: Session identifier
            user_id: Optional user identifier
            
        Returns:
            ConversationContext (existing or new)
        """
        context = await self.get_context(session_id)
        
        if context is None:
            context = ConversationContext(
                session_id=session_id,
                user_id=user_id
            )
            logger.info("New session created", session_id=session_id)
        
        return context
    
    async def close(self):
        """Close Redis connection."""
        if self.redis and self._initialized:
            await self.redis.aclose()
            logger.info("Redis connection closed")


# Global session store instance
_session_store: Optional[SessionStore] = None


def get_session_store() -> SessionStore:
    """
    Get or create global session store instance.
    
    Singleton pattern for dependency injection.
    """
    global _session_store
    if _session_store is None:
        _session_store = SessionStore()
    return _session_store