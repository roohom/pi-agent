"""
Runtime configuration.
"""

from dataclasses import dataclass
from os import getenv

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class ModelSettings:
    """Configuration for an OpenAI-compatible chat model."""

    provider: str
    api_key: str
    base_url: str
    model_id: str


@dataclass(frozen=True)
class RuntimeSettings:
    """Configuration for the local AgentOS runtime."""

    host: str
    port: int
    agent_mode: str


def get_model_settings() -> ModelSettings:
    """Read model settings from environment variables."""
    return ModelSettings(
        provider=getenv("MODEL_PROVIDER", "openai-compatible"),
        api_key=getenv("MODEL_API_KEY", ""),
        base_url=getenv("MODEL_BASE_URL", ""),
        model_id=getenv("MODEL_ID", ""),
    )


def get_runtime_settings() -> RuntimeSettings:
    """Read runtime settings from environment variables."""
    return RuntimeSettings(
        host=getenv("AGENTOS_HOST", "127.0.0.1"),
        port=int(getenv("AGENTOS_PORT", "8000")),
        agent_mode=getenv("PIAGENT_AGENT_MODE", "pi-local"),
    )
