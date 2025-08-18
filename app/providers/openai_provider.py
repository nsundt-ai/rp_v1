from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, List

from app.providers.base import LLMProvider, CompletionResponse, ModelInfo


class OpenAIProvider(LLMProvider):
    def __init__(self, api_key: str, model: str = "gpt-4o-mini"):
        try:
            import openai  # type: ignore
        except Exception as exc:  # pragma: no cover
            raise RuntimeError(
                "openai package not installed. Install optional deps from requirements-llm.txt"
            ) from exc
        self._openai = openai
        self._client = openai.OpenAI(api_key=api_key)
        self.model = model

    async def complete(self, messages: List[Dict], temperature: float = 0.7, max_tokens: int = 512, **kwargs) -> CompletionResponse:
        used_model = kwargs.pop("model", None) or self.model

        def _call() -> Any:
            return self._client.chat.completions.create(
                model=used_model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                **kwargs,
            )

        resp = await asyncio.to_thread(_call)
        content = resp.choices[0].message.content if resp.choices else ""
        finish = resp.choices[0].finish_reason if resp.choices else "stop"
        usage = getattr(resp, "usage", None)
        usage_dict = {
            "prompt_tokens": getattr(usage, "prompt_tokens", 0) if usage else 0,
            "completion_tokens": getattr(usage, "completion_tokens", 0) if usage else 0,
            "total_tokens": getattr(usage, "total_tokens", 0) if usage else 0,
        }
        return CompletionResponse(
            content=content or "",
            model=used_model,
            provider="openai",
            usage=usage_dict,
            finish_reason=finish or "stop",
            timestamp=datetime.utcnow(),
            metadata={
                "api": "chat.completions"
            },
        )

    def get_model_info(self) -> ModelInfo:
        return ModelInfo(
            provider="openai",
            model_name=self.model,
            version="v1",
            capabilities=["chat", "function_calling"],
            context_window=128000,
            safety_settings={},
        ) 