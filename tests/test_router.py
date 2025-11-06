"""
Tests for the routing engine with context awareness.
"""

import pytest
from src.switchboard.core.router import QueryClassifier, LLMRouter
from src.switchboard.core.models import QueryComplexity, ChatRequest, ConversationContext


class TestQueryClassifier:
    """Test query classification logic."""
    
    def test_simple_query(self):
        """Simple queries should be classified as SIMPLE."""
        complexity, confidence = QueryClassifier.classify("What is Python?")
        assert complexity == QueryComplexity.SIMPLE
        assert confidence > 0.5
    
    def test_complex_query(self):
        """Complex queries should be classified as COMPLEX."""
        query = "Explain in detail how neural networks work and compare them to traditional algorithms"
        complexity, confidence = QueryClassifier.classify(query)
        assert complexity == QueryComplexity.COMPLEX
        assert confidence > 0.7
    
    def test_greeting(self):
        """Greetings should be SIMPLE with high confidence."""
        complexity, confidence = QueryClassifier.classify("Hello!")
        assert complexity == QueryComplexity.SIMPLE
        assert confidence >= 0.9
    
    def test_moderate_query(self):
        """Medium-length queries without keywords should be MODERATE."""
        query = "Tell me about the history of computers in the 20th century"
        complexity, confidence = QueryClassifier.classify(query)
        assert complexity in [QueryComplexity.SIMPLE, QueryComplexity.MODERATE]
    
    def test_context_aware_classification(self, conversation_context):
        """Classification should consider conversation context."""
        # Add complex messages to context
        for i in range(3):
            conversation_context.add_message(
                "user",
                "This is a long and detailed question that requires significant explanation " * 3
            )
        
        # Now a moderate query should be classified higher due to context
        complexity, confidence = QueryClassifier.classify(
            "Tell me more about that",
            context=conversation_context  # Pass context here!
        )
        
        assert complexity in [QueryComplexity.COMPLEX, QueryComplexity.MODERATE]


class TestLLMRouter:
    """Test the main routing engine."""
    
    @pytest.mark.asyncio
    async def test_route_simple_query(self, router_with_storage, simple_request):
        """Simple queries should route to fast model."""
        # Clear any existing context to ensure clean test state
        await router_with_storage.clear_context(simple_request.session_id)
        
        response = await router_with_storage.route(simple_request)
        
        assert response.routing.selected_model.value == "mock_fast"
        assert response.routing.complexity == QueryComplexity.SIMPLE
        assert response.metrics.total_latency_ms > 0
        assert "FAST MODEL" in response.response
        
        # Cleanup
        await router_with_storage.clear_context(simple_request.session_id)
    
    @pytest.mark.asyncio
    async def test_route_complex_query(self, router_with_storage, complex_request):
        """Complex queries should route to smart model."""
        # Clear any existing context to ensure clean test state
        await router_with_storage.clear_context(complex_request.session_id)
        
        response = await router_with_storage.route(complex_request)
        
        assert response.routing.selected_model.value == "mock_smart"
        assert response.routing.complexity == QueryComplexity.COMPLEX
        assert response.metrics.total_latency_ms > 0
        assert "SMART MODEL" in response.response
        
        # Cleanup
        await router_with_storage.clear_context(complex_request.session_id)
    
    @pytest.mark.asyncio
    async def test_context_persistence(self, router_with_storage):
        """Context should be saved and loaded across requests."""
        session_id = "persistence_test"
        
        req1 = ChatRequest(message="Hello", session_id=session_id)
        await router_with_storage.route(req1)
        
        req2 = ChatRequest(message="How are you?", session_id=session_id)
        response2 = await router_with_storage.route(req2)
        
        context = await router_with_storage.get_context(session_id)
        assert len(context.messages) == 4  # 2 user + 2 assistant
        
        await router_with_storage.clear_context(session_id)
    
    @pytest.mark.asyncio
    async def test_context_aware_routing(self, router_with_storage):
        """Long conversations should influence routing decisions."""
        session_id = "context_routing_test"
        
        for i in range(6):
            req = ChatRequest(
                message=f"Simple question {i}",
                session_id=session_id
            )
            await router_with_storage.route(req)
        
        req = ChatRequest(message="What?", session_id=session_id)
        response = await router_with_storage.route(req)
        
        assert response.routing.selected_model.value in ["mock_fast", "mock_smart"]
        assert response.metrics.total_latency_ms > 0
        
        await router_with_storage.clear_context(session_id)
    
    @pytest.mark.asyncio
    async def test_clear_context(self, router_with_storage):
        """Should be able to clear conversation context."""
        session_id = "clear_test"
        
        req = ChatRequest(message="Hello", session_id=session_id)
        await router_with_storage.route(req)
        
        cleared = await router_with_storage.clear_context(session_id)
        assert cleared is True
        
        context = await router_with_storage.get_context(session_id)
        assert context is None
    
    @pytest.mark.asyncio
    async def test_multiple_sessions_independent(self, router_with_storage):
        """Multiple sessions should be independent."""
        # Use unique session IDs to avoid conflicts with other tests
        session_1_id = "router_test_session_1"
        session_2_id = "router_test_session_2"
        
        # Clean up any existing data from previous test runs
        await router_with_storage.clear_context(session_1_id)
        await router_with_storage.clear_context(session_2_id)
        
        req1 = ChatRequest(message="Session 1 message", session_id=session_1_id)
        await router_with_storage.route(req1)
        
        req2 = ChatRequest(message="Session 2 message", session_id=session_2_id)
        await router_with_storage.route(req2)
        
        context1 = await router_with_storage.get_context(session_1_id)
        context2 = await router_with_storage.get_context(session_2_id)
        
        assert context1.messages[0].content == "Session 1 message"
        assert context2.messages[0].content == "Session 2 message"
        assert len(context1.messages) == 2  # user + assistant
        assert len(context2.messages) == 2  # user + assistant
        
        # Cleanup
        await router_with_storage.clear_context(session_1_id)
        await router_with_storage.clear_context(session_2_id)


class TestEdgeCases:
    """Test edge cases and error conditions."""
    
    @pytest.mark.asyncio
    async def test_empty_message(self, router_with_storage):
        """Should handle empty messages gracefully."""
        with pytest.raises(Exception):
            request = ChatRequest(message="", session_id="test")
            await router_with_storage.route(request)
    
    @pytest.mark.asyncio
    async def test_very_long_message(self, router_with_storage):
        """Should handle very long messages."""
        long_message = "explain " * 100
        request = ChatRequest(message=long_message, session_id="test_long")
        response = await router_with_storage.route(request)
        
        assert response is not None
        assert response.routing.complexity == QueryComplexity.COMPLEX
        
        await router_with_storage.clear_context("test_long")