"""
Model factory.
"""

from agno.models.openai.like import OpenAILike

from app.config import get_model_settings


def default_model() -> OpenAILike:
    """Create a fresh model instance for each agent."""
    settings = get_model_settings()
    if settings.provider != "openai-compatible":
        raise ValueError(f"Unsupported MODEL_PROVIDER: {settings.provider}")
    if not settings.api_key:
        raise ValueError("MODEL_API_KEY is required.")
    if not settings.base_url:
        raise ValueError("MODEL_BASE_URL is required.")
    if not settings.model_id:
        raise ValueError("MODEL_ID is required.")

    return OpenAILike(
        id=settings.model_id,
        api_key=settings.api_key,
        base_url=settings.base_url,
        provider="OpenAI-compatible",
    )
