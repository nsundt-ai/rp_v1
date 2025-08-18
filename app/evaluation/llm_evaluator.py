from __future__ import annotations

from typing import Dict, Any, Optional

from app.providers.factory import create_provider
from app.config import get_settings


async def llm_score_session(session_state: Dict[str, Any], overrides: Optional[Dict[str, Any]] = None) -> Optional[float]:
    provider_name = (overrides or {}).get("provider") or get_settings().llm_provider
    provider = create_provider(provider_name)
    if not provider:
        return None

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
        params = {"temperature": 0.2, "max_tokens": 10}
        if overrides:
            params.update({k: v for k, v in overrides.items() if k not in ("provider", "model")})
            if overrides.get("model"):
                params["model"] = overrides["model"]
        resp = await provider.complete(messages=messages, **params)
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