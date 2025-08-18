from __future__ import annotations

from typing import Dict, Any, Tuple, Optional

from .rubric import compute_rubric_scores
from .llm_evaluator import llm_score_session


async def run_evaluation(session_state: Dict[str, Any], llm_overrides: Optional[Dict[str, Any]] = None) -> Tuple[float, float, float, float, Dict[str, Any]]:
    rubric_score, aspect_scores, details = compute_rubric_scores(session_state)

    llm_score = await llm_score_session(session_state, overrides=llm_overrides)
    if llm_score is None:
        llm_score = rubric_score

    combined = 0.6 * rubric_score + 0.4 * llm_score
    confidence = min(0.95, 0.6 + 0.1 * session_state.get("anchors_complete", 0))

    details.update({
        "aspect_scores": aspect_scores,
        "anchors_complete": session_state.get("anchors_complete", 0),
    })
    return rubric_score, llm_score, combined, confidence, details 