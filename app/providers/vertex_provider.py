from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List

from app.providers.base import LLMProvider, CompletionResponse, ModelInfo


class VertexProvider(LLMProvider):
    def __init__(self, project_id: str, location: str = "us-central1", model: str = "gemini-1.5-pro"):
        try:
            from vertexai.generative_models import GenerativeModel  # type: ignore
            import vertexai  # type: ignore
        except Exception as exc:  # pragma: no cover
            raise RuntimeError(
                "google-cloud-aiplatform / vertexai not installed. Install optional deps from requirements-llm.txt"
            ) from exc
        import vertexai as _vx  # type: ignore
        _vx.init(project=project_id, location=location)
        self._factory = lambda m: GenerativeModel(m)
        self.model = model

    async def complete(self, messages: List[Dict], temperature: float = 0.7, max_tokens: int = 512, **kwargs) -> CompletionResponse:
        used_model = kwargs.pop("model", None) or self.model
        prompt = "\n".join(m.get("content", "") for m in messages)
        model = self._factory(used_model)
        resp = await model.generate_content_async(prompt, generation_config={
            "temperature": temperature,
            "max_output_tokens": max_tokens
        })
        text = resp.text or ""
        return CompletionResponse(
            content=text,
            model=used_model,
            provider="vertex",
            usage={},
            finish_reason="stop",
            timestamp=datetime.utcnow(),
            metadata={},
        )

    def get_model_info(self) -> ModelInfo:
        return ModelInfo(
            provider="vertex",
            model_name=self.model,
            version="v1",
            capabilities=["chat"],
            context_window=1000000,
            safety_settings={},
        ) 