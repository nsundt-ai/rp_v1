from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, List


@dataclass
class CompletionResponse:
    content: str
    model: str
    provider: str
    usage: Dict[str, int]
    finish_reason: str
    timestamp: datetime
    metadata: Dict[str, Any]


@dataclass
class ModelInfo:
    provider: str
    model_name: str
    version: str
    capabilities: List[str]
    context_window: int
    safety_settings: Dict[str, Any]


class LLMProvider(ABC):
    @abstractmethod
    async def complete(self, messages: List[Dict], temperature: float = 0.7, max_tokens: int = 512, **kwargs) -> CompletionResponse:
        raise NotImplementedError

    @abstractmethod
    def get_model_info(self) -> ModelInfo:
        raise NotImplementedError


class DummyProvider(LLMProvider):
    def __init__(self, model: str = "dummy-1"):
        self.model = model

    async def complete(self, messages: List[Dict], temperature: float = 0.7, max_tokens: int = 512, **kwargs) -> CompletionResponse:
        last = messages[-1]["content"] if messages else ""
        reply = f"[DUMMY REPLY] Echo: {last[: max_tokens]}"
        return CompletionResponse(
            content=reply,
            model=self.model,
            provider="dummy",
            usage={"prompt_tokens": len(last.split()), "completion_tokens": len(reply.split()), "total_tokens": 0},
            finish_reason="stop",
            timestamp=datetime.utcnow(),
            metadata={},
        )

    def get_model_info(self) -> ModelInfo:
        return ModelInfo(
            provider="dummy",
            model_name=self.model,
            version="0.0.1",
            capabilities=["chat"],
            context_window=8192,
            safety_settings={},
        ) 