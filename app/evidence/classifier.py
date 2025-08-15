from __future__ import annotations

from typing import Dict, List
from datetime import datetime

from app.evidence.quality import EvidenceQualityMonitor


class EvidenceClassifier:
    """Simple keyword-based evidence classifier for Phase 1."""

    def __init__(self, construct_keywords: Dict[str, List[str]]):
        self.construct_keywords = construct_keywords
        self.quality = EvidenceQualityMonitor()

    def classify_text(self, content: str, source_type: str, source_id: str) -> List[dict]:
        content_lower = content.lower()
        evidence_items: List[dict] = []
        for construct, keywords in self.construct_keywords.items():
            matches = [k for k in keywords if k in content_lower]
            if not matches:
                continue
            # Strength scales with distinct keyword hits (cap at 1.0)
            strength = min(1.0, 0.4 + 0.15 * len(set(matches)))
            evidence = {
                "id": f"ev_{int(datetime.utcnow().timestamp()*1000)}_{construct}",
                "timestamp": datetime.utcnow().isoformat(),
                "source": {"type": source_type, "id": source_id},
                "content": content,
                "construct": construct,
                "type": "direct",
                "strength": strength,
            }
            if self.quality.check_quality(evidence):
                evidence_items.append(evidence)
        return evidence_items 