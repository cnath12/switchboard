"""
Mock LLM providers for testing and development.

These simulate real models with different characteristics:
- Fast: Low latency, simple responses
- Smart: Higher latency, detailed responses
- Creative: Medium latency, creative responses
"""

import asyncio
from typing import Dict, Any, Optional
from src.switchboard.providers.base import BaseLLMProvider
from src.switchboard.core.models import ChatMessage


class MockFastProvider(BaseLLMProvider):
    """
    Simulates a fast, lightweight model (like GPT-3.5-turbo, Claude Haiku).
    
    Characteristics:
    - Low latency (100-200ms)
    - Short, concise responses
    - Good for simple queries
    """
    
    def __init__(self):
        super().__init__(model_name="mock_fast")
    
    async def generate(
        self,
        prompt: str,
        context: Optional[list[ChatMessage]] = None,
        max_tokens: Optional[int] = None,
        temperature: float = 0.7,
    ) -> Dict[str, Any]:
        """Generate a fast, simple response."""
        
        # Simulate network + processing latency
        latency = 0.12 + (len(prompt) * 0.0001)  # ~120ms base
        await asyncio.sleep(latency)
        
        # Generate simple response
        response = f"[FAST MODEL] Quick answer: {prompt[:50]}..."
        tokens_used = len(response.split()) * 1.3  # Rough token estimate
        
        return {
            "response": response,
            "tokens_used": int(tokens_used),
            "latency_ms": latency * 1000,
        }
    
    async def estimate_tokens(self, text: str) -> int:
        """Rough token estimation (1 token ≈ 0.75 words)."""
        return int(len(text.split()) * 1.3)
    
    @property
    def max_context_length(self) -> int:
        return 4096
    
    @property
    def typical_latency_ms(self) -> float:
        return 150.0


class MockSmartProvider(BaseLLMProvider):
    """
    Simulates a powerful, reasoning model (like GPT-4, Claude Opus).
    
    Characteristics:
    - Higher latency (600-1200ms)
    - Detailed, thoughtful responses
    - Good for complex queries
    """
    
    def __init__(self):
        super().__init__(model_name="mock_smart")
    
    async def generate(
        self,
        prompt: str,
        context: Optional[list[ChatMessage]] = None,
        max_tokens: Optional[int] = None,
        temperature: float = 0.7,
    ) -> Dict[str, Any]:
        """Generate a detailed, thoughtful response."""
        
        # Simulate longer processing time
        latency = 0.75 + (len(prompt) * 0.0003)  # ~750ms base
        await asyncio.sleep(latency)
        
        # Generate detailed response
        response = (
            f"[SMART MODEL] Let me provide a comprehensive answer to your query: '{prompt}'. "
            f"This requires careful consideration of multiple factors including context, "
            f"implications, and nuanced understanding. After analysis, here's my response..."
        )
        tokens_used = len(response.split()) * 1.3
        
        return {
            "response": response,
            "tokens_used": int(tokens_used),
            "latency_ms": latency * 1000,
        }
    
    async def estimate_tokens(self, text: str) -> int:
        return int(len(text.split()) * 1.3)
    
    @property
    def max_context_length(self) -> int:
        return 8192  # Larger context window
    
    @property
    def typical_latency_ms(self) -> float:
        return 850.0


class MockCreativeProvider(BaseLLMProvider):
    """
    Simulates a creative model (balanced between fast and smart).
    
    Characteristics:
    - Medium latency (300-500ms)
    - Creative, engaging responses
    - Good for storytelling, brainstorming
    """
    
    def __init__(self):
        super().__init__(model_name="mock_creative")
    
    async def generate(
        self,
        prompt: str,
        context: Optional[list[ChatMessage]] = None,
        max_tokens: Optional[int] = None,
        temperature: float = 0.7,
    ) -> Dict[str, Any]:
        """Generate a creative response."""
        
        latency = 0.35 + (len(prompt) * 0.0002)  # ~350ms base
        await asyncio.sleep(latency)
        
        response = (
            f"[CREATIVE MODEL] ✨ Here's an interesting take on '{prompt}': "
            f"Imagine a world where... Actually, let me paint you a picture with words..."
        )
        tokens_used = len(response.split()) * 1.3
        
        return {
            "response": response,
            "tokens_used": int(tokens_used),
            "latency_ms": latency * 1000,
        }
    
    async def estimate_tokens(self, text: str) -> int:
        return int(len(text.split()) * 1.3)
    
    @property
    def max_context_length(self) -> int:
        return 6144
    
    @property
    def typical_latency_ms(self) -> float:
        return 400.0


# Provider registry for easy access
MOCK_PROVIDERS = {
    "mock_fast": MockFastProvider,
    "mock_smart": MockSmartProvider,
    "mock_creative": MockCreativeProvider,
}


def get_provider(model_name: str) -> BaseLLMProvider:
    """
    Factory function to get a provider instance.
    
    Args:
        model_name: Name of the model
        
    Returns:
        Instance of the provider
        
    Raises:
        ValueError: If model not found
    """
    provider_class = MOCK_PROVIDERS.get(model_name)
    if not provider_class:
        raise ValueError(f"Unknown model: {model_name}")
    return provider_class()