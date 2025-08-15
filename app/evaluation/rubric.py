from __future__ import annotations

from typing import Dict, Any, List, Tuple


def _aggregate_evidence(evidence: List[dict]) -> Dict[str, float]:
    best: Dict[str, float] = {}
    for ev in evidence:
        cid = ev.get("construct")
        if not cid:
            continue
        strength = float(ev.get("strength", 0.0))
        best[cid] = max(best.get(cid, 0.0), strength)
    return best


def compute_rubric_scores(session_state: Dict[str, Any]) -> Tuple[float, Dict[str, float], Dict[str, Any]]:
    constructs_meta = session_state.get("scenario_meta", {}).get("constructs", {})
    weights = {cid: float(meta.get("weight", 0.0)) for cid, meta in constructs_meta.items()} or {
        "active_listening": 0.5,
        "conflict_resolution": 0.5,
    }

    best_by_construct = _aggregate_evidence(session_state.get("evidence", []))

    # sufficiency checks
    sufficiency: Dict[str, bool] = {}
    details: Dict[str, Any] = {"weights": weights, "sufficiency": sufficiency, "aspect_scores": {}}

    # Count observations per construct
    counts: Dict[str, int] = {}
    for ev in session_state.get("evidence", []):
        cid = ev.get("construct")
        if cid:
            counts[cid] = counts.get(cid, 0) + 1

    for cid, weight in weights.items():
        meta = constructs_meta.get(cid, {}) if constructs_meta else {}
        min_obs = int(meta.get("min", 1))
        q_thresh = float(meta.get("quality", 0.5))
        has_min = counts.get(cid, 0) >= min_obs
        meets_quality = best_by_construct.get(cid, 0.0) >= q_thresh
        sufficiency[cid] = has_min and meets_quality
        details["aspect_scores"][cid] = best_by_construct.get(cid, 0.0)

    rubric_score = sum(details["aspect_scores"].get(k, 0.0) * w for k, w in weights.items())
    return rubric_score, details["aspect_scores"], details 