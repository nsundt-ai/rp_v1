from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Dict, Any
import yaml

from app.scenarios.anchors import AnchorEvent


@dataclass
class ConstructSpec:
    id: str
    weight: float
    min_evidence: int = 1
    quality_threshold: float = 0.5


@dataclass
class ScenarioTemplate:
    id: str
    name: str
    domain: str
    description: str
    constructs: Dict[str, ConstructSpec] = field(default_factory=dict)
    anchors: List[AnchorEvent] = field(default_factory=list)


def parse_template(yaml_obj: Dict[str, Any]) -> ScenarioTemplate:
    scenario = yaml_obj.get("scenario", {})
    constructs: Dict[str, ConstructSpec] = {}
    constructs_yaml = scenario.get("constructs", {})
    for sect in ("primary", "supporting"):
        for c in constructs_yaml.get(sect, []) or []:
            constructs[c["id"]] = ConstructSpec(
                id=c["id"],
                weight=float(c.get("weight", 0.0)),
                min_evidence=int((c.get("evidence_requirements") or {}).get("minimum_observations", 1)),
                quality_threshold=float((c.get("evidence_requirements") or {}).get("quality_threshold", 0.5)),
            )
    anchors = []
    for a in scenario.get("anchor_events", []) or []:
        anchors.append(AnchorEvent(
            id=a["id"],
            description=a.get("description", ""),
            measurement_target=a.get("measurement_target", ""),
            required=bool(a.get("required", True)),
        ))
    return ScenarioTemplate(
        id=scenario.get("id", scenario.get("name", "scenario").lower().replace(" ", "_")),
        name=scenario.get("name", "Unnamed"),
        domain=scenario.get("domain", "unknown"),
        description=scenario.get("description", ""),
        constructs=constructs,
        anchors=anchors,
    )


def load_scenarios(base_dir: Path) -> Dict[str, ScenarioTemplate]:
    scenarios: Dict[str, ScenarioTemplate] = {}
    for p in base_dir.rglob("*.yaml"):
        data = yaml.safe_load(p.read_text())
        tmpl = parse_template(data)
        scenarios[tmpl.id] = tmpl
    return scenarios 