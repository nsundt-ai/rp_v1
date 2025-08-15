from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict
import yaml


@dataclass
class Character:
    id: str
    name: str
    role: str
    policy: Dict[str, Any]

    @staticmethod
    def from_yaml(path: Path) -> "Character":
        data = yaml.safe_load(path.read_text())
        p = data.get("policy", {})
        return Character(
            id=path.stem,
            name=p.get("name", path.stem.replace("_", " ")), 
            role=p.get("role", ""),
            policy=p,
        )

    def build_system_prompt(self, scenario_meta: Dict[str, Any]) -> str:
        bounds = self.policy.get("autonomy_bounds", {})
        objectives = self.policy.get("measurement_objectives", {})
        forbidden = self.policy.get("forbidden_actions", [])
        style = self.policy.get("interaction_style", {})
        anchors = ", ".join(scenario_meta.get("anchors", []))
        lines = [
            f"You are '{self.name}', role: {self.role}.",
            "Stay strictly in character.",
            f"Anchor events that must be respected: {anchors or 'none'}.",
        ]
        if bounds:
            lines.append(f"Autonomy bounds: {bounds}.")
        if objectives:
            lines.append(f"Measurement objectives: {objectives}.")
        if forbidden:
            lines.append(f"Forbidden actions: {forbidden}.")
        if style:
            lines.append(f"Interaction style: {style}.")
        lines.append("Be concise and actionable. If unsure, ask a clarifying question.")
        return "\n".join(lines) 