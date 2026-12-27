from __future__ import annotations

from app.config import get_settings
from app.services.ai.base import AIProvider
from app.services.ai.groq_provider import GroqProvider
from app.services.ai.ollama_provider import OllamaProvider


def get_ai_provider(override: str | None = None) -> AIProvider:
    settings = get_settings()
    provider_name = (override or settings.ai_provider).lower()
    if provider_name == "groq":
        return GroqProvider(
            api_key=settings.groq_api_key,
            model=settings.groq_model,
            base_url=settings.groq_base_url,
        )
    return OllamaProvider(
        base_url=settings.ollama_base_url,
        model=settings.ollama_model,
    )
