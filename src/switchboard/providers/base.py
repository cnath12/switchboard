"""
Base provider interface.

This defines the contract that all LLM providers must implement.
Using ABC (Abstract Base Class) ensures all providers have the same methods.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from src.switchboard.core.models import ChatMessage


class BaseLLMProvider(ABC):
    """
    Abstract base class for LLM providers.
    
    All model providers (mock, OpenAI, Anthropic, etc.) must inherit this
    and implement these methods. This ensures consistent interface.
    """
    
    def __init__(self, model_name: str, config: Optional[Dict[str, Any]] = None):
        """
        Initialize the provider.
        
        Args:
            model_name: Name/identifier of the model
            config: Optional configuration dict
        """
        self.model_name = model_name
        self.config = config or {}
    
    @abstractmethod
    async def generate(
        self,
        prompt: str,
        context: Optional[list[ChatMessage]] = None,
        max_tokens: Optional[int] = None,
        temperature: float = 0.7,
    ) -> Dict[str, Any]:
        """
        Generate a response.
        
        Args:
            prompt: The user's input
            context: Previous conversation messages
            max_tokens: Maximum tokens to generate
            temperature: Randomness (0=deterministic, 1=creative)
            
        Returns:
            Dict with keys: 'response', 'tokens_used', 'latency_ms'
        """
        pass
    
    @abstractmethod
    async def estimate_tokens(self, text: str) -> int:
        """
        Estimate token count for text.
        
        Important for context window management.
        """
        pass
    
    @property
    @abstractmethod
    def max_context_length(self) -> int:
        """Maximum context window size for this model."""
        pass
    
    @property
    @abstractmethod
    def typical_latency_ms(self) -> float:
        """Typical response latency in milliseconds."""
        pass
    
    @property
    def supports_streaming(self) -> bool:
        """Whether this provider supports streaming responses."""
        return False
    
    def __repr__(self) -> str:
        return f"<{self.__class__.__name__}(model={self.model_name})>"