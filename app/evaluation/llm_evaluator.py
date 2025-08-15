from __future__ import annotations

from typing import Dict, Any, Optional

from app.providers.factory import create_provider
from app.config import get_settings


async def llm_score_session(session_state: Dict[str, Any]) -> Optional[float]:
    provider = create_provider(get_settings().llm_provider)
    if not provider:
        return None

    # Summarize conversation for scoring prompt
    log = session_state.get("log", [])
    turns = "\n".join(f"{e['speaker']}: {e['content']}" for e in log[-12:])
    prompt = (
        "You are a rater scoring a short negotiation for listening and conflict resolution. "
        "Return only a number between 0 and 1 representing overall performance.\n\n" + turns
    )
    messages = [
        {"role": "system", "content": "Return only a number between 0 and 1."},
        {"role": "user", "content": prompt},
    ]
    try:
        resp = await provider.complete(messages=messages, temperature=0.2, max_tokens=10)
        text = (resp.content or "").strip()
        try:
            value = float(text.split()[0])
            if 0.0 <= value <= 1.0:
                return value
        except Exception:
            return None
    except Exception:
        return None
    return None 