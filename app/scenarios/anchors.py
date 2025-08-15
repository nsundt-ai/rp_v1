from __future__ import annotations

from dataclasses import dataclass
from typing import List, Dict


@dataclass
class AnchorEvent:
    id: str
    description: str
    measurement_target: str
    required: bool = True

    def validate_occurrence(self, interaction_log: List[Dict]) -> bool:
        # Naive check: mark as occurred if any event mentions the anchor id
        return any(self.id in (e.get("anchor_id") or "") for e in interaction_log) 