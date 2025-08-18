from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Any, List, Optional

from app.agents.character import Character
from app.providers.factory import create_provider
from app.config import get_settings


@dataclass
class AgentCoordinator:
    characters: Dict[str, Character]

    @staticmethod
    def load_from_policies(base_dir: Path) -> "AgentCoordinator":
        chars: Dict[str, Character] = {}
        for p in base_dir.glob("*.yaml"):
            try:
                ch = Character.from_yaml(p)
                chars[ch.id] = ch
            except Exception:
                continue
        return AgentCoordinator(characters=chars)

    async def generate_reply(
        self,
        speaker_id: str,
        session_meta: Dict[str, Any],
        conversation: List[Dict[str, str]],
        task: str = "agent_reply",
        overrides: Optional[Dict[str, Any]] = None,
        provider_name: Optional[str] = None,
        model: Optional[str] = None,
    ) -> Optional[str]:
        ch = self.characters.get(speaker_id)
        if not ch:
            return None

        system_prompt = ch.build_system_prompt(session_meta.get("scenario_meta", {}))
        messages = [{"role": "system", "content": system_prompt}] + conversation

        settings = get_settings()
        chosen_provider = provider_name or settings.llm_provider
        provider = create_provider(chosen_provider)
        if not provider:
            return None

        params = {"temperature": 0.7, "max_tokens": 256}
        if overrides:
            params.update(overrides)
        if model:
            params["model"] = model

        resp = await provider.complete(messages=messages, **params)
        return resp.content.strip() if resp and resp.content else None 