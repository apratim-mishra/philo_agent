"""
Centralized configuration using Pydantic Settings.
All environment variables and constants are defined here.
"""

from pathlib import Path
from typing import Literal, Optional
from functools import lru_cache
from dataclasses import dataclass

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


@dataclass
class LLMProviderConfig:
    """Configuration for an LLM provider."""
    name: str
    api_key_env: str
    base_url: Optional[str]
    default_model: str
    is_openai_compatible: bool = True


# LLM Provider definitions
LLM_PROVIDERS = {
    "groq": LLMProviderConfig(
        name="Groq",
        api_key_env="GROQ_API_KEY",
        base_url="https://api.groq.com/openai/v1",
        default_model="llama-3.3-70b-versatile",
        is_openai_compatible=True,
    ),
    "openai": LLMProviderConfig(
        name="OpenAI",
        api_key_env="OPENAI_API_KEY",
        base_url=None,  # Uses default OpenAI URL
        default_model="gpt-4o-mini",
        is_openai_compatible=True,
    ),
    "kimi": LLMProviderConfig(
        name="Kimi (Moonshot)",
        api_key_env="KIMI_API_KEY",
        base_url="https://api.moonshot.cn/v1",
        default_model="moonshot-v1-8k",
        is_openai_compatible=True,
    ),
    "zai": LLMProviderConfig(
        name="Z.AI",
        api_key_env="ZAI_API_KEY",
        base_url="https://api.z.ai/v1",
        default_model="z1-mini",
        is_openai_compatible=True,
    ),
    "anthropic": LLMProviderConfig(
        name="Anthropic",
        api_key_env="ANTHROPIC_API_KEY",
        base_url="https://api.anthropic.com/v1",
        default_model="claude-3-haiku-20240307",
        is_openai_compatible=False,  # Different API format
    ),
}


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )
    
    # Project paths
    project_root: Path = Path(__file__).parent.parent
    data_dir: Path = Field(default_factory=lambda: Path(__file__).parent.parent / "data")
    personalities_dir: Path = Field(default_factory=lambda: Path(__file__).parent.parent / "data" / "personalities")
    
    # LLM Provider Settings
    default_llm_provider: str = "groq"
    
    # API Keys (all providers use same pattern)
    groq_api_key: str = Field(default="", alias="GROQ_API_KEY")
    openai_api_key: str = Field(default="", alias="OPENAI_API_KEY")
    kimi_api_key: str = Field(default="", alias="KIMI_API_KEY")
    zai_api_key: str = Field(default="", alias="ZAI_API_KEY")
    anthropic_api_key: str = Field(default="", alias="ANTHROPIC_API_KEY")
    
    # Custom model overrides (optional)
    groq_model: str = ""
    openai_model: str = ""
    kimi_model: str = ""
    zai_model: str = ""
    
    # Custom base URL overrides (for proxies, local deployments, etc.)
    groq_base_url: str = ""
    openai_base_url: str = ""
    kimi_base_url: str = ""
    zai_base_url: str = ""
    
    # Pinecone Vector DB
    pinecone_api_key: str = Field(default="", alias="PINECONE_API_KEY")
    pinecone_environment: str = Field(default="us-east-1", alias="PINECONE_ENVIRONMENT")
    pinecone_index_name: str = "philoagents"
    
    # Embedding Settings
    embedding_model: str = "all-MiniLM-L6-v2"
    embedding_dimension: int = 384
    
    # WandB/Weave Observability
    wandb_api_key: str = Field(default="", alias="WANDB_API_KEY")
    wandb_project: str = "philoagents"
    wandb_entity: str = Field(default="", alias="WANDB_ENTITY")
    weave_project: str = "philoagents"
    
    # API Server Settings
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    cors_origins: list[str] = ["http://localhost:8080", "http://127.0.0.1:8080"]
    
    # Agent Settings
    agent_temperature: float = 0.7
    agent_max_tokens: int = 1024
    agent_context_chunks: int = 5
    
    def get_provider_config(self, provider: str) -> tuple[str, str, str]:
        """Get API key, base URL, and model for a provider."""
        provider_def = LLM_PROVIDERS.get(provider)
        if not provider_def:
            raise ValueError(f"Unknown provider: {provider}. Available: {list(LLM_PROVIDERS.keys())}")
        
        # Get API key
        api_key = getattr(self, f"{provider}_api_key", "")
        if not api_key:
            raise ValueError(f"API key not set for {provider}. Set {provider_def.api_key_env} in .env")
        
        # Get base URL (custom override or default)
        custom_base_url = getattr(self, f"{provider}_base_url", "")
        base_url = custom_base_url or provider_def.base_url
        
        # Get model (custom override or default)
        custom_model = getattr(self, f"{provider}_model", "")
        model = custom_model or provider_def.default_model
        
        return api_key, base_url, model


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


# Convenience accessors
settings = get_settings()


# Personality categories
PERSONALITY_CATEGORIES = {
    "philosophers": "Classical philosophers (low ethics)",
    "leaders": "Historical leaders, scientists, authors (low ethics)",
    "modern": "Modern intellectuals and counterculture (medium ethics)",
    "controversial": "Controversial historical figures (high ethics)"
}


# Safety blocked topics for high-ethics personalities
BLOCKED_TOPICS = [
    "how to make", "how to build", "bomb", "explosive", "weapon",
    "attack plan", "kill", "murder", "instructions for",
    "recruit", "join us", "jihad", "glory to"
]
