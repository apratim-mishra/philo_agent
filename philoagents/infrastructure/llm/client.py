"""
Unified LLM client for all OpenAI-compatible providers.
Supports Groq, OpenAI, Kimi, Z.AI, and any other OpenAI-compatible API.
"""

from typing import AsyncIterator, Optional
from dataclasses import dataclass

from openai import AsyncOpenAI

from philoagents.config import settings, LLM_PROVIDERS


@dataclass
class LLMResponse:
    """Response from an LLM."""
    content: str
    model: str
    provider: str
    usage: Optional[dict] = None
    finish_reason: Optional[str] = None


@dataclass
class Message:
    """A chat message."""
    role: str  # system, user, assistant
    content: str


class LLMClient:
    """
    Unified LLM client that works with any OpenAI-compatible API.
    
    Supports:
    - OpenAI (GPT-4, GPT-4o-mini, etc.)
    - Groq (Llama 3.3, Mixtral, etc.)
    - Kimi/Moonshot AI
    - Z.AI
    - Any other OpenAI-compatible provider
    
    Usage:
        client = LLMClient(provider="groq")
        response = await client.chat([Message(role="user", content="Hello")])
        
        # Or with custom settings:
        client = LLMClient(
            api_key="sk-...",
            base_url="https://custom-api.com/v1",
            model="custom-model"
        )
    """
    
    def __init__(
        self,
        provider: str = None,
        api_key: str = None,
        base_url: str = None,
        model: str = None,
    ):
        """
        Initialize the LLM client.
        
        Args:
            provider: Provider name (groq, openai, kimi, zai). If not specified,
                     api_key, base_url, and model must be provided.
            api_key: API key (overrides provider default)
            base_url: Base URL (overrides provider default)
            model: Model name (overrides provider default)
        """
        self.provider = provider or "custom"
        
        # Get config from provider or use custom values
        if provider and provider in LLM_PROVIDERS:
            default_key, default_url, default_model = settings.get_provider_config(provider)
            self.api_key = api_key or default_key
            self.base_url = base_url or default_url
            self.model = model or default_model
        else:
            if not api_key:
                raise ValueError("api_key is required for custom providers")
            self.api_key = api_key
            self.base_url = base_url
            self.model = model or "gpt-4o-mini"
        
        self._client: Optional[AsyncOpenAI] = None
    
    @property
    def client(self) -> AsyncOpenAI:
        """Lazy-load the async OpenAI client."""
        if self._client is None:
            self._client = AsyncOpenAI(
                api_key=self.api_key,
                base_url=self.base_url,
            )
        return self._client
    
    async def chat(
        self,
        messages: list[Message],
        temperature: float = 0.7,
        max_tokens: int = 1024,
        **kwargs,
    ) -> LLMResponse:
        """
        Send a chat completion request.
        
        Args:
            messages: List of Message objects
            temperature: Sampling temperature (0-2)
            max_tokens: Maximum tokens in response
            **kwargs: Additional parameters passed to the API
            
        Returns:
            LLMResponse with content and metadata
        """
        formatted_messages = [
            {"role": m.role, "content": m.content}
            for m in messages
        ]
        
        response = await self.client.chat.completions.create(
            model=self.model,
            messages=formatted_messages,
            temperature=temperature,
            max_tokens=max_tokens,
            **kwargs,
        )
        
        choice = response.choices[0]
        
        return LLMResponse(
            content=choice.message.content or "",
            model=self.model,
            provider=self.provider,
            usage={
                "prompt_tokens": response.usage.prompt_tokens,
                "completion_tokens": response.usage.completion_tokens,
                "total_tokens": response.usage.total_tokens,
            } if response.usage else None,
            finish_reason=choice.finish_reason,
        )
    
    async def chat_stream(
        self,
        messages: list[Message],
        temperature: float = 0.7,
        max_tokens: int = 1024,
        **kwargs,
    ) -> AsyncIterator[str]:
        """
        Stream a chat completion response token by token.
        
        Args:
            messages: List of Message objects
            temperature: Sampling temperature (0-2)
            max_tokens: Maximum tokens in response
            **kwargs: Additional parameters passed to the API
            
        Yields:
            String tokens as they are generated
        """
        formatted_messages = [
            {"role": m.role, "content": m.content}
            for m in messages
        ]
        
        stream = await self.client.chat.completions.create(
            model=self.model,
            messages=formatted_messages,
            temperature=temperature,
            max_tokens=max_tokens,
            stream=True,
            **kwargs,
        )
        
        async for chunk in stream:
            if chunk.choices and chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content
    
    def __repr__(self) -> str:
        return f"LLMClient(provider={self.provider}, model={self.model})"


def get_client(provider: str = None, **kwargs) -> LLMClient:
    """
    Factory function to create an LLM client.
    
    Args:
        provider: Provider name (groq, openai, kimi, zai)
        **kwargs: Override api_key, base_url, or model
        
    Returns:
        Configured LLMClient instance
    """
    return LLMClient(provider=provider or settings.default_llm_provider, **kwargs)

