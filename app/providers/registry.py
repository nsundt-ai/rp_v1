from __future__ import annotations

import json
from dataclasses import dataclass, asdict, field
from pathlib import Path
from typing import Dict, Any

SUPPORTED_PARAMS = {"temperature", "max_tokens", "top_p", "top_k", "presence_penalty", "frequency_penalty"}


@dataclass
class LLMTaskConfig:
    provider: str
    model: str
    params: Dict[str, Any] = field(default_factory=dict)

    def sanitized(self) -> Dict[str, Any]:
        clean = {k: v for k, v in self.params.items() if k in SUPPORTED_PARAMS}
        return {"provider": self.provider, "model": self.model, "params": clean}


class LLMConfigManager:
    def __init__(self, file_path: Path):
        self.file_path = file_path
        self._configs: Dict[str, LLMTaskConfig] = {}
        self.file_path.parent.mkdir(parents=True, exist_ok=True)
        self.load()

    def load(self):
        if self.file_path.exists():
            data = json.loads(self.file_path.read_text() or "{}")
            self._configs = {
                task: LLMTaskConfig(**cfg) for task, cfg in data.items()
            }

    def save(self):
        payload = {task: cfg.sanitized() for task, cfg in self._configs.items()}
        self.file_path.write_text(json.dumps(payload, indent=2))

    def get_all(self) -> Dict[str, Dict[str, Any]]:
        return {task: cfg.sanitized() for task, cfg in self._configs.items()}

    def get(self, task: str) -> LLMTaskConfig | None:
        return self._configs.get(task)

    def set(self, task: str, cfg: LLMTaskConfig):
        self._configs[task] = cfg
        self.save() 