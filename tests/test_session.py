"""
Tests for session storage with Redis.
"""

import pytest
import pytest_asyncio
from datetime import datetime
from src.switchboard.storage.session import SessionStore
from src.switchboard.core.models import ConversationContext, ChatMessage


@pytest_asyncio.fixture
async def session_store():
    """Create a session store for testing."""
    store = SessionStore()
    yield store
    await store.close()


@pytest.fixture
def sample_context():
    """Create a sample conversation context."""
    context = ConversationContext(
        session_id="test_session_123",
        user_id="test_user"
    )
    context.add_message("user", "Hello!")
    context.add_message("assistant", "Hi there!")
    return context


class TestSessionStore:
    """Test session storage operations."""
    
    @pytest.mark.asyncio
    async def test_save_and_get_context(self, session_store, sample_context):
        """Should save and retrieve context."""
        success = await session_store.save_context(sample_context)
        assert success
        
        retrieved = await session_store.get_context("test_session_123")
        assert retrieved is not None
        assert retrieved.session_id == "test_session_123"
        assert retrieved.user_id == "test_user"
        assert len(retrieved.messages) == 2
        assert retrieved.messages[0].content == "Hello!"
    
    @pytest.mark.asyncio
    async def test_get_nonexistent_context(self, session_store):
        """Should return None for non-existent session."""
        context = await session_store.get_context("nonexistent_session")
        assert context is None
    
    @pytest.mark.asyncio
    async def test_delete_context(self, session_store, sample_context):
        """Should delete existing context."""
        await session_store.save_context(sample_context)
        
        deleted = await session_store.delete_context("test_session_123")
        assert deleted is True
        
        context = await session_store.get_context("test_session_123")
        assert context is None
    
    @pytest.mark.asyncio
    async def test_delete_nonexistent_context(self, session_store):
        """Should return False when deleting non-existent session."""
        deleted = await session_store.delete_context("nonexistent")
        assert deleted is False
    
    @pytest.mark.asyncio
    async def test_get_or_create_new(self, session_store):
        """Should create new context if doesn't exist."""
        context = await session_store.get_or_create_context(
            "new_session",
            user_id="user_123"
        )
        
        assert context.session_id == "new_session"
        assert context.user_id == "user_123"
        assert len(context.messages) == 0
    
    @pytest.mark.asyncio
    async def test_get_or_create_existing(self, session_store, sample_context):
        """Should return existing context."""
        await session_store.save_context(sample_context)
        
        context = await session_store.get_or_create_context("test_session_123")
        
        assert context.session_id == "test_session_123"
        assert len(context.messages) == 2
    
    @pytest.mark.asyncio
    async def test_context_serialization(self, session_store, sample_context):
        """Should properly serialize and deserialize context."""
        sample_context.add_message("user", "What's the time?")
        
        await session_store.save_context(sample_context)
        retrieved = await session_store.get_context("test_session_123")
        
        assert retrieved.session_id == sample_context.session_id
        assert retrieved.user_id == sample_context.user_id
        assert len(retrieved.messages) == len(sample_context.messages)
        
        for orig, retr in zip(sample_context.messages, retrieved.messages):
            assert orig.role == retr.role
            assert orig.content == retr.content
    
    @pytest.mark.asyncio
    async def test_multiple_sessions(self, session_store):
        """Should handle multiple independent sessions."""
        context1 = ConversationContext(session_id="session_1")
        context1.add_message("user", "Message in session 1")
        
        context2 = ConversationContext(session_id="session_2")
        context2.add_message("user", "Message in session 2")
        
        await session_store.save_context(context1)
        await session_store.save_context(context2)
        
        retrieved1 = await session_store.get_context("session_1")
        retrieved2 = await session_store.get_context("session_2")
        
        assert retrieved1.messages[0].content == "Message in session 1"
        assert retrieved2.messages[0].content == "Message in session 2"