"""
Core routing engine.

This is the brain of the system - decides which model to use based on:
- Query complexity
- Conversation context
- Performance requirements
- Cost considerations
"""

import time
from typing import Optional, Dict, Any
from src.switchboard.core.models import (
    ChatRequest,
    ChatResponse,
    RoutingDecision,
    PerformanceMetrics,
    QueryComplexity,
    ModelType,
    ConversationContext,
)
from src.switchboard.providers.base import BaseLLMProvider
from src.switchboard.providers.mock import get_provider
from src.switchboard.config.settings import settings
from src.switchboard.storage.session import SessionStore
import structlog

logger = structlog.get_logger()


class QueryClassifier:
    """
    Classifies query complexity to inform routing decisions.
    
    Current implementation uses simple heuristics.
    Future: Could use ML model, embeddings, etc.
    """
    
    COMPLEX_KEYWORDS = {
        "explain", "analyze", "compare", "why", "how does",
        "detailed", "comprehensive", "evaluate", "assess",
        "pros and cons", "advantages and disadvantages"
    }
    
    SIMPLE_KEYWORDS = {
        "what is", "who is", "when", "where", "define",
        "hi", "hello", "thanks", "yes", "no"
    }
    
    @classmethod
    def classify(
        cls,
        query: str,
        context: Optional[ConversationContext] = None
    ) -> tuple[QueryComplexity, float]:
        """
        Classify query complexity.
        
        Args:
            query: User's input
            context: Optional conversation context for context-aware classification
            
        Returns:
            Tuple of (complexity level, confidence score)
        """
        query_lower = query.lower()
        word_count = len(query.split())
        
        # Check for complexity signals
        has_complex_keyword = any(kw in query_lower for kw in cls.COMPLEX_KEYWORDS)
        has_simple_keyword = any(kw in query_lower for kw in cls.SIMPLE_KEYWORDS)
        
        # Context-aware adjustments
        context_bias = 0.0
        if context:
            # If conversation has many complex messages, bias towards complex
            complex_message_count = sum(
                1 for msg in context.messages
                if any(kw in msg.content.lower() for kw in cls.COMPLEX_KEYWORDS)
                or len(msg.content.split()) > 30
            )
            
            # Long conversations with complex history suggest complex queries
            if len(context.messages) > 5 and complex_message_count >= 2:
                context_bias = 0.3
            elif len(context.messages) > 3 and complex_message_count >= 1:
                context_bias = 0.15
        
        # Decision logic
        if has_simple_keyword and word_count < 10 and context_bias < 0.2:
            return QueryComplexity.SIMPLE, 0.9
        
        if has_complex_keyword or word_count > 30 or context_bias >= 0.3:
            return QueryComplexity.COMPLEX, min(0.95, 0.85 + context_bias)
        
        if word_count > 15 or context_bias >= 0.15:
            return QueryComplexity.MODERATE, min(0.85, 0.7 + context_bias)
        
        # Default to simple with lower confidence
        return QueryComplexity.SIMPLE, 0.6


class LLMRouter:
    """
    Main routing engine that selects the appropriate model for each query.
    
    Responsibilities:
    - Classify query complexity
    - Select appropriate model
    - Execute model inference
    - Track performance metrics
    - Manage conversation context (if session_store provided)
    """
    
    def __init__(self, session_store: Optional[SessionStore] = None):
        """
        Initialize router with available providers.
        
        Args:
            session_store: Optional session store for context persistence
        """
        self.providers: Dict[str, BaseLLMProvider] = {
            "mock_fast": get_provider("mock_fast"),
            "mock_smart": get_provider("mock_smart"),
            "mock_creative": get_provider("mock_creative"),
        }
        self.classifier = QueryClassifier()
        self.session_store = session_store
        logger.info("Router initialized", providers=list(self.providers.keys()))
    
    def _select_model(
        self,
        complexity: QueryComplexity,
        context: Optional[ConversationContext] = None
    ) -> tuple[ModelType, str, float]:
        """
        Select the best model based on complexity and context.
        
        Args:
            complexity: Classified query complexity
            context: Optional conversation context
            
        Returns:
            Tuple of (model_type, reasoning, confidence)
        """
        
        # Routing logic based on complexity
        if complexity == QueryComplexity.SIMPLE:
            return (
                ModelType.MOCK_FAST,
                "Simple query - using fast model for low latency",
                0.9
            )
        
        elif complexity == QueryComplexity.COMPLEX:
            return (
                ModelType.MOCK_SMART,
                "Complex query requiring detailed analysis - using smart model",
                0.85
            )
        
        else:  # MODERATE
            # For moderate, consider context
            if context and len(context.messages) > 5:
                # Long conversation - use smart model for coherence
                return (
                    ModelType.MOCK_SMART,
                    "Moderate complexity in ongoing conversation - using smart model",
                    0.75
                )
            else:
                # Short conversation or new - fast is fine
                return (
                    ModelType.MOCK_FAST,
                    "Moderate complexity, short conversation - using fast model",
                    0.7
                )
    
    async def route(
        self,
        request: ChatRequest,
        context: Optional[ConversationContext] = None
    ) -> ChatResponse:
        """
        Main routing method - orchestrates the entire flow.
        
        Steps:
        1. Load context from session store (if available)
        2. Start timing
        3. Classify query
        4. Select model
        5. Generate response
        6. Save context to session store (if available)
        7. Package results with metrics
        
        Args:
            request: The chat request
            context: Optional conversation context (if not provided and session_store available, will load)
            
        Returns:
            Complete chat response with routing info and metrics
        """
        # Step 0: Load context from session store if available and not provided
        if context is None and self.session_store and request.session_id:
            try:
                context = await self.session_store.get_or_create_context(
                    request.session_id,
                    user_id=getattr(request, 'user_id', None)
                )
            except RuntimeError as e:
                # Handle event loop closure gracefully (common in test scenarios)
                if "Event loop is closed" in str(e):
                    logger.warning("Event loop closed, proceeding without session storage", session_id=request.session_id)
                    context = None
                else:
                    raise
        
        start_time = time.time()
        
        # Step 1: Classify query complexity (with context if available)
        complexity, classification_confidence = self.classifier.classify(
            request.message,
            context=context
        )
        routing_time = time.time() - start_time
        
        logger.info(
            "Query classified",
            complexity=complexity.value,
            confidence=classification_confidence,
            query_preview=request.message[:50]
        )
        
        # Step 2: Select appropriate model
        model_type, reasoning, routing_confidence = self._select_model(complexity, context)
        
        logger.info(
            "Model selected",
            model=model_type.value,
            reasoning=reasoning,
            confidence=routing_confidence
        )
        
        # Step 3: Get provider and generate response
        provider = self.providers[model_type.value]
        model_start = time.time()
        
        result = await provider.generate(
            prompt=request.message,
            context=context.messages if context else None,
            max_tokens=settings.fast_model_max_tokens if "fast" in model_type.value else None
        )
        
        model_time = time.time() - model_start
        total_time = time.time() - start_time
        
        # Step 4: Create routing decision
        routing_decision = RoutingDecision(
            selected_model=model_type,
            complexity=complexity,
            reasoning=reasoning,
            confidence=routing_confidence
        )
        
        # Step 5: Create performance metrics
        metrics = PerformanceMetrics(
            total_latency_ms=total_time * 1000,
            routing_latency_ms=routing_time * 1000,
            model_latency_ms=model_time * 1000,
            tokens_used=result.get("tokens_used")
        )
        
        logger.info(
            "Request completed",
            total_latency_ms=metrics.total_latency_ms,
            model=model_type.value
        )
        
        # Step 6: Update and save context if session_store is available
        if self.session_store and request.session_id:
            try:
                if context is None:
                    context = ConversationContext(session_id=request.session_id)
                
                # Add user message and assistant response to context
                context.add_message("user", request.message)
                context.add_message("assistant", result["response"])
                
                # Save updated context
                await self.session_store.save_context(context)
            except RuntimeError as e:
                # Handle event loop closure gracefully (common in test scenarios)
                if "Event loop is closed" in str(e):
                    logger.warning("Event loop closed, skipping context save", session_id=request.session_id)
                else:
                    raise
        
        # Step 7: Return complete response
        return ChatResponse(
            response=result["response"],
            routing=routing_decision,
            metrics=metrics,
            session_id=request.session_id or "default"
        )
    
    async def get_context(self, session_id: str) -> Optional[ConversationContext]:
        """
        Get conversation context for a session.
        
        Args:
            session_id: Session identifier
            
        Returns:
            ConversationContext if found, None otherwise
        """
        if self.session_store:
            return await self.session_store.get_context(session_id)
        return None
    
    async def clear_context(self, session_id: str) -> bool:
        """
        Clear conversation context for a session.
        
        Args:
            session_id: Session identifier
            
        Returns:
            True if cleared, False if not found or no session_store
        """
        if self.session_store:
            return await self.session_store.delete_context(session_id)
        return False