"""
PhiloAgents - AI agents that bring historical philosophers to life.

A gaming simulation engine for interacting with historical personalities
using LLMs with RAG support.
"""

__version__ = "0.1.0"

from philoagents.config import settings, LLM_PROVIDERS
from philoagents.domain.personalities import (
    Personality,
    personality_loader,
    get_personality,
    list_personalities,
)
from philoagents.domain.agents import (
    PersonalityAgent,
    AgentConfig,
    create_agent,
)
from philoagents.infrastructure.llm import (
    LLMClient,
    Message,
    get_client,
)
from philoagents.infrastructure.vectordb import PineconeStore
from philoagents.infrastructure.observability import WeaveTracker

__all__ = [
    # Config
    "settings",
    "LLM_PROVIDERS",
    # Personalities
    "Personality",
    "personality_loader",
    "get_personality",
    "list_personalities",
    # Agents
    "PersonalityAgent",
    "AgentConfig",
    "create_agent",
    # LLM
    "LLMClient",
    "Message",
    "get_client",
    # Vector DB
    "PineconeStore",
    # Observability
    "WeaveTracker",
]
