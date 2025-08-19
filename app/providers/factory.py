from __future__ import annotations

from typing import Optional, List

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


def _try_build(name: str, settings) -> Optional[LLMProvider]:
    name = name.lower()
    if name == "openai" and OpenAIProvider and settings.openai_api_key:
        model = settings.openai_model or "gpt-4o"
        return OpenAIProvider(api_key=settings.openai_api_key, model=model)
    if name == "anthropic" and AnthropicProvider and settings.anthropic_api_key:
        model = settings.anthropic_model or "claude-3-5-sonnet-20240620"
        return AnthropicProvider(api_key=settings.anthropic_api_key, model=model)
    if name == "vertex" and VertexProvider:
        # Project/location can be set via ADC/environment; optional fields present in settings
        return VertexProvider(project_id=settings.vertex_project_id or "auto", location=settings.vertex_location, model="gemini-1.5-pro")
    return None


def create_provider(provider_name: str | None, fallback_order: Optional[List[str]] = None) -> Optional[LLMProvider]:
    settings = get_settings()
    name = (provider_name or settings.llm_provider or "").lower()
    # If a specific provider was requested, try it first
    if name:
        prov = _try_build(name, settings)
        if prov:
            return prov
        # fall through to fallback if the requested one is unavailable
    
    # Default fallback: Anthropic -> OpenAI -> Vertex
    order = fallback_order or ["anthropic", "openai", "vertex"]
    for candidate in order:
        prov = _try_build(candidate, settings)
        if prov:
            return prov
    return None 