"""
Pytest configuration and shared fixtures.
"""

import pytest
import pytest_asyncio
from fastapi.testclient import TestClient
from src.switchboard.main import app
from src.switchboard.core.router import LLMRouter
from src.switchboard.core.models import ChatRequest, ConversationContext
from src.switchboard.storage.session import SessionStore


@pytest.fixture
def client():
    """FastAPI test client."""
    return TestClient(app)


@pytest_asyncio.fixture
async def session_store():
    """Session store for testing."""
    store = SessionStore()
    yield store
    await store.close()


@pytest_asyncio.fixture
async def router_with_storage(session_store):
    """LLM Router with test session store."""
    # session_store is already initialized from the fixture
    return LLMRouter(session_store=session_store)


@pytest.fixture
def simple_request():
    """Simple chat request fixture."""
    return ChatRequest(
        message="What is Python?",
        session_id="test_session"
    )


@pytest.fixture
def complex_request():
    """Complex chat request fixture."""
    return ChatRequest(
        message="Explain in detail how quantum entanglement works and compare it to classical physics",
        session_id="test_session"
    )


@pytest.fixture
def conversation_context():
    """Conversation context with history."""
    context = ConversationContext(session_id="test_session")
    context.add_message("user", "Hello")
    context.add_message("assistant", "Hi there!")
    context.add_message("user", "How are you?")
    return context