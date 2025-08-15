from __future__ import annotations

import asyncio
from datetime import datetime
from typing import Any, Dict, List

from app.providers.base import LLMProvider, CompletionResponse, ModelInfo


class AnthropicProvider(LLMProvider):
    def __init__(self, api_key: str, model: str = "claude-3-5-sonnet-20240620"):
        try:
            import anthropic  # type: ignore
        except Exception as exc:  # pragma: no cover
            raise RuntimeError(
                "anthropic package not installed. Install optional deps from requirements-llm.txt"
            ) from exc
        self._anthropic = anthropic
        self._client = anthropic.Anthropic(api_key=api_key)
        self.model = model

    async def complete(self, messages: List[Dict], temperature: float = 0.7, max_tokens: int = 512, **kwargs) -> CompletionResponse:
        def _call() -> Any:
            # Convert OpenAI-style messages to Anthropic messages
            converted = []
            for m in messages:
                role = m.get("role", "user")
                content = m.get("content", "")
                if role == "system":
                    converted.append({"role": "user", "content": content})
                else:
                    converted.append({"role": role, "content": content})
            return self._client.messages.create(
                model=self.model,
                max_tokens=max_tokens,
                temperature=temperature,
                messages=converted,
                **kwargs,
            )

        resp = await asyncio.to_thread(_call)
        text = resp.content[0].text if resp and resp.content else ""
        usage = getattr(resp, "usage", None)
        usage_dict = {
            "input_tokens": getattr(usage, "input_tokens", 0) if usage else 0,
            "output_tokens": getattr(usage, "output_tokens", 0) if usage else 0,
        }
        return CompletionResponse(
            content=text,
            model=self.model,
            provider="anthropic",
            usage=usage_dict,  # note keys differ from OpenAI
            finish_reason=getattr(resp, "stop_reason", "stop"),
            timestamp=datetime.utcnow(),
            metadata={"api": "messages.create"},
        )

    def get_model_info(self) -> ModelInfo:
        return ModelInfo(
            provider="anthropic",
            model_name=self.model,
            version="v1",
            capabilities=["chat"],
            context_window=200000,
            safety_settings={},
        ) 