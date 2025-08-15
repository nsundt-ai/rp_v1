class EvidenceQualityMonitor:
    def check_quality(self, evidence: dict) -> bool:
        strength = evidence.get("strength", 0.0)
        return strength >= 0.5 