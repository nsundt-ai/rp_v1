from __future__ import annotations

from typing import Optional

from app.config import get_settings
from app.providers.base import LLMProvider

try:
    from app.providers.openai_provider import OpenAIProvider  # type: ignore
except Exception:  # pragma: no cover
    OpenAIProvider = None  # type: ignore

try:
    from app.providers.anthropic_provider import AnthropicProvider  # type: ignore
except Exception:  # pragma: no cover
    AnthropicProvider = None  # type: ignore

try:
    from app.providers.vertex_provider import VertexProvider  # type: ignore
except Exception:  # pragma: no cover
    VertexProvider = None  # type: ignore


def create_provider(provider_name: str | None) -> Optional[LLMProvider]:
    settings = get_settings()
    name = (provider_name or settings.llm_provider or "").lower()
    if name == "openai" and OpenAIProvider and settings.openai_api_key:
        return OpenAIProvider(api_key=settings.openai_api_key, model=settings.openai_model)
    if name == "anthropic" and AnthropicProvider and settings.anthropic_api_key:
        return AnthropicProvider(api_key=settings.anthropic_api_key, model=settings.anthropic_model)
    if name == "vertex" and VertexProvider:
        # Project/location can be set via ADC/environment; optional fields present in settings
        return VertexProvider(project_id=settings.vertex_project_id or "auto", location=settings.vertex_location)
    return None 