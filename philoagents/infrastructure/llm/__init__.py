"""
LLM client - Unified OpenAI-compatible client for all providers.

Supports:
- Groq (Llama 3.3 70B, Mixtral)
- OpenAI (GPT-4, GPT-4o-mini)
- Kimi/Moonshot AI
- Z.AI
- Any OpenAI-compatible API

Usage:
    from philoagents.infrastructure.llm import LLMClient, Message, get_client
    
    # Using a named provider
    client = get_client("groq")
    response = await client.chat([Message(role="user", content="Hello")])
    
    # Using custom API
    client = LLMClient(
        api_key="sk-...",
        base_url="https://my-api.com/v1",
        model="my-model"
    )
"""

from .client import LLMClient, LLMResponse, Message, get_client

__all__ = [
    "LLMClient",
    "LLMResponse",
    "Message",
    "get_client",
]
