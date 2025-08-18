from fastapi import APIRouter, HTTPException, Request, Depends
from typing import Dict, Any, List
from datetime import datetime
import uuid
from pathlib import Path

from sqlalchemy.orm import Session
from sqlalchemy import select, desc

from app.api.schemas import (
    StartSessionRequest,
    StartSessionResponse,
    InteractionTurn,
    InteractionResponse,
    SessionStatus,
    EvaluateRequest,
    EvaluateResponse,
    LLMTaskConfigModel,
    LLMTestCompleteRequest,
    AgentReplyRequest,
    AgentReplyResponse,
)
from app.config import get_settings
from app.providers.factory import create_provider
from app.scenarios.loader import load_scenarios
from app.database import get_db, InteractionSession, EvaluationResult
from app.evidence.classifier import EvidenceClassifier
from app.agents.coordinator import AgentCoordinator
from app.evaluation.pipeline import run_evaluation

router = APIRouter()

_sessions: Dict[str, Dict[str, Any]] = {}
_scenarios_cache: Dict[str, Any] | None = None
_coordinator: AgentCoordinator | None = None


def get_scenarios() -> Dict[str, Any]:
    global _scenarios_cache
    if _scenarios_cache is None:
        base = Path("domains")
        _scenarios_cache = load_scenarios(base)
    return _scenarios_cache


def get_coordinator() -> AgentCoordinator:
    global _coordinator
    if _coordinator is None:
        _coordinator = AgentCoordinator.load_from_policies(Path("app/agents/policies"))
    return _coordinator


@router.get("/scenarios")
async def list_scenarios():
    sc = get_scenarios()
    return {k: {"name": v.name, "domain": v.domain, "anchors": [a.id for a in v.anchors]} for k, v in sc.items()}


@router.get("/sessions")
async def list_sessions(db: Session = Depends(get_db)):
    rows: List[InteractionSession] = db.execute(select(InteractionSession).order_by(desc(InteractionSession.started_at)).limit(100)).scalars().all()
    return [
        {
            "id": r.id,
            "participant_id": r.participant_id,
            "scenario_id": r.scenario_id,
            "started_at": r.started_at,
            "completed_at": r.completed_at,
            "status": r.status,
            "evidence_count": len(r.evidence_collected or []),
        }
        for r in rows
    ]


@router.get("/export/session/{session_id}")
async def export_session(session_id: str, db: Session = Depends(get_db)):
    s = db.get(InteractionSession, session_id)
    if not s:
        raise HTTPException(status_code=404, detail="Session not found")
    eval_row = db.execute(select(EvaluationResult).where(EvaluationResult.session_id == session_id).order_by(desc(EvaluationResult.created_at)).limit(1)).scalars().first()
    return {
        "session": {
            "id": s.id,
            "participant_id": s.participant_id,
            "scenario_id": s.scenario_id,
            "started_at": s.started_at,
            "completed_at": s.completed_at,
            "status": s.status,
            "interaction_log": s.interaction_log,
            "evidence": s.evidence_collected,
        },
        "evaluation": {
            "id": eval_row.id,
            "scores": eval_row.scores,
            "confidence": eval_row.confidence,
            "created_at": eval_row.created_at,
        } if eval_row else None,
    }


@router.get("/providers/config")
async def get_configs(request: Request):
    mgr = request.app.state.llm_config
    return mgr.get_all()


@router.post("/providers/config")
async def set_config(request: Request, cfg: LLMTaskConfigModel):
    from app.providers.registry import LLMTaskConfig

    mgr = request.app.state.llm_config
    mgr.set(cfg.task, LLMTaskConfig(provider=cfg.provider, model=cfg.model, params=cfg.params))
    return {"ok": True, "task": cfg.task, "config": mgr.get(cfg.task).sanitized()}


@router.get("/providers/model-info")
async def model_info(request: Request, task: str | None = None):
    mgr = request.app.state.llm_config
    if task and (tc := mgr.get(task)):
        provider = create_provider(tc.provider)
        if not provider:
            raise HTTPException(status_code=400, detail="No configured provider for this task")
        return provider.get_model_info().__dict__ | {"task": task, "model": tc.model, "params": tc.params}
    provider = create_provider(get_settings().llm_provider)
    if not provider:
        raise HTTPException(status_code=400, detail="No LLM provider configured. Set one via /providers/config or .env")
    return provider.get_model_info().__dict__


@router.post("/providers/test-complete")
async def test_complete(request: Request, body: LLMTestCompleteRequest):
    mgr = request.app.state.llm_config
    chosen = None
    if body.task and mgr.get(body.task):
        chosen = mgr.get(body.task)
    provider_name = body.provider or (chosen.provider if chosen else get_settings().llm_provider)
    model = body.model or (chosen.model if chosen else None)
    params = (chosen.params if chosen else {}) | (body.params or {})
    provider = create_provider(provider_name)
    if not provider:
        raise HTTPException(status_code=400, detail="No LLM provider configured or SDK missing. Install SDKs and set keys.")
    resp = await provider.complete(messages=body.messages, **params)
    return {"content": resp.content, "provider": provider_name, "model": model or provider.get_model_info().model_name, "usage": resp.usage}


@router.post("/sessions/start", response_model=StartSessionResponse)
async def start_session(payload: StartSessionRequest, db: Session = Depends(get_db)):
    sc = get_scenarios()
    scenario = sc.get(payload.scenario_id) if payload.scenario_id else None
    session_id = str(uuid.uuid4())

    # Build construct keyword map for classifier using simple defaults per construct id
    construct_keywords: Dict[str, List[str]] = {}
    if scenario:
        for cid in scenario.constructs.keys():
            if cid == "active_listening":
                construct_keywords[cid] = ["clarify", "listening", "probe", "paraphrase", "reflect"]
            elif cid == "conflict_resolution":
                construct_keywords[cid] = ["conflict", "compromise", "tradeoff", "mediate", "reconcile"]
            elif cid == "communication_clarity":
                construct_keywords[cid] = ["clear", "concis", "summarize", "outline"]
            else:
                construct_keywords[cid] = [cid.replace("_", " ")]  # fallback

    # in-memory tracking for anchors/evidence during the run
    _sessions[session_id] = {
        "id": session_id,
        "participant_id": payload.participant_id,
        "scenario_id": payload.scenario_id,
        "scenario_meta": {
            "anchors": [a.id for a in (scenario.anchors if scenario else [])],
            "constructs": {k: {
                "weight": v.weight,
                "min": v.min_evidence,
                "quality": v.quality_threshold,
            } for k, v in (scenario.constructs.items() if scenario else [])}
        },
        "config": payload.config or {},
        "started_at": datetime.utcnow(),
        "completed_at": None,
        "log": [],
        "evidence": [],
        "anchors_complete": 0,
        "status": "running",
        "classifier": EvidenceClassifier(construct_keywords) if construct_keywords else None,
    }

    db_obj = InteractionSession(
        id=session_id,
        run_id="ad-hoc",
        participant_id=payload.participant_id,
        scenario_id=payload.scenario_id,
        started_at=datetime.utcnow(),
        completed_at=None,
        interaction_log=[],
        evidence_collected=[],
        status="running",
    )
    db.add(db_obj)
    db.commit()

    return StartSessionResponse(session_id=session_id)


@router.post("/sessions/{session_id}/interact", response_model=InteractionResponse)
async def interact(session_id: str, turn: InteractionTurn, db: Session = Depends(get_db), request: Request = None):
    if session_id not in _sessions:
        raise HTTPException(status_code=404, detail="Session not found")

    session = _sessions[session_id]
    if session["status"] != "running":
        raise HTTPException(status_code=400, detail="Session is not active")

    anchor_id = None
    anchors = session.get("scenario_meta", {}).get("anchors", [])
    idx = len(session["log"]) // 2
    if anchors and idx < len(anchors) and len(session["log"]) in (2, 4, 6):
        anchor_id = anchors[idx]
        session["anchors_complete"] = min(len(anchors), session["anchors_complete"] + 1)

    # Append user/agent provided turn
    event = {
        "timestamp": datetime.utcnow().isoformat(),
        "speaker": turn.speaker,
        "content": turn.content,
        "anchor_id": anchor_id,
    }
    session["log"].append(event)

    evidence_count_before = len(session["evidence"])

    # Evidence from this turn
    added_constructs: List[str] = []
    clf: EvidenceClassifier | None = session.get("classifier")
    if clf:
        ev_items = clf.classify_text(turn.content, source_type="speaker", source_id=turn.speaker)
        if ev_items:
            session["evidence"].extend(ev_items)
            added_constructs = list({e["construct"] for e in ev_items})
    else:
        lower = turn.content.lower()
        if any(k in lower for k in ["clarify", "listening", "probe"]):
            session["evidence"].append({"construct": "active_listening", "strength": 0.7})
            added_constructs.append("active_listening")
        if any(k in lower for k in ["conflict", "compromise", "tradeoff"]):
            session["evidence"].append({"construct": "conflict_resolution", "strength": 0.75})
            added_constructs.append("conflict_resolution")

    # If the speaker is an agent, try to generate a reply and add it to the log
    if turn.speaker in ("project_manager", "stakeholder"):
        coordinator = get_coordinator()
        convo: List[Dict[str, str]] = []
        for e in session["log"]:
            role = "assistant" if e["speaker"] in ("project_manager", "stakeholder") else "user"
            convo.append({"role": role, "content": e["content"]})
        # task-level overrides
        overrides = {}
        provider_name = None
        model = None
        try:
            mgr = request.app.state.llm_config
            cfg = mgr.get("agent_reply")
            if cfg:
                provider_name = cfg.provider
                model = cfg.model
                overrides = cfg.params or {}
        except Exception:
            pass
        try:
            reply = await coordinator.generate_reply(turn.speaker, session, convo, overrides=overrides, provider_name=provider_name, model=model)
        except Exception:
            reply = None
        if reply:
            ai_event = {"timestamp": datetime.utcnow().isoformat(), "speaker": turn.speaker, "content": reply, "anchor_id": None}
            session["log"].append(ai_event)
            if clf:
                ev2 = clf.classify_text(reply, source_type="agent", source_id=turn.speaker)
                if ev2:
                    session["evidence"].extend(ev2)

    # If the speaker is the learner, optionally trigger an auto-reply
    if turn.speaker == "learner":
        auto_agent = (session.get("config") or {}).get("auto_reply_agent")
        if auto_agent in ("project_manager", "stakeholder"):
            coordinator = get_coordinator()
            convo: List[Dict[str, str]] = []
            for e in session["log"]:
                role = "assistant" if e["speaker"] in ("project_manager", "stakeholder") else "user"
                convo.append({"role": role, "content": e["content"]})
            overrides = {}
            provider_name = None
            model = None
            try:
                mgr = request.app.state.llm_config
                cfg = mgr.get("agent_reply")
                if cfg:
                    provider_name = cfg.provider
                    model = cfg.model
                    overrides = cfg.params or {}
            except Exception:
                pass
            try:
                reply = await coordinator.generate_reply(auto_agent, session, convo, overrides=overrides, provider_name=provider_name, model=model)
            except Exception:
                reply = None
            if reply:
                ai_event = {"timestamp": datetime.utcnow().isoformat(), "speaker": auto_agent, "content": reply, "anchor_id": None}
                session["log"].append(ai_event)
                if clf:
                    ev2 = clf.classify_text(reply, source_type="agent", source_id=auto_agent)
                    if ev2:
                        session["evidence"].extend(ev2)

    # persist
    db_obj = db.get(InteractionSession, session_id)
    if db_obj:
        db_obj.interaction_log = session["log"]
        db_obj.evidence_collected = session["evidence"]
        db.commit()

    return InteractionResponse(
        appended=True,
        turn_index=len(session["log"]) - 1,
        evidence_collected=len(session["evidence"]) - evidence_count_before,
        added_constructs=added_constructs or None,
    )


@router.post("/sessions/{session_id}/agent-reply", response_model=AgentReplyResponse)
async def agent_reply(session_id: str, body: AgentReplyRequest, request: Request):
    if session_id not in _sessions:
        raise HTTPException(status_code=404, detail="Session not found")
    session = _sessions[session_id]

    agent_id = body.agent_id
    if agent_id not in ("project_manager", "stakeholder"):
        raise HTTPException(status_code=400, detail="Unknown agent id")

    coordinator = get_coordinator()
    convo: List[Dict[str, str]] = []
    for e in session["log"]:
        role = "assistant" if e["speaker"] in ("project_manager", "stakeholder") else "user"
        convo.append({"role": role, "content": e["content"]})

    provider_name = None
    model = None
    overrides = body.params or {}
    try:
        mgr = request.app.state.llm_config
        cfg = mgr.get("agent_reply")
        if cfg:
            provider_name = provider_name or cfg.provider
            model = model or cfg.model
            overrides = {**(cfg.params or {}), **overrides}
    except Exception:
        pass

    try:
        reply = await coordinator.generate_reply(agent_id, session, convo, overrides=overrides, provider_name=provider_name, model=model)
    except Exception:
        reply = None
    if not reply:
        raise HTTPException(status_code=400, detail="Agent could not generate a reply (no provider configured?)")

    event = {"timestamp": datetime.utcnow().isoformat(), "speaker": agent_id, "content": reply, "anchor_id": None}
    session["log"].append(event)

    clf: EvidenceClassifier | None = session.get("classifier")
    added = 0
    if clf:
        ev = clf.classify_text(reply, source_type="agent", source_id=agent_id)
        if ev:
            session["evidence"].extend(ev)
            added = len(ev)

    return AgentReplyResponse(appended=True, turn_index=len(session["log"]) - 1, content=reply, evidence_collected=added)


@router.get("/sessions/{session_id}/status", response_model=SessionStatus)
async def status(session_id: str):
    if session_id not in _sessions:
        raise HTTPException(status_code=404, detail="Session not found")
    session = _sessions[session_id]
    duration = (datetime.utcnow() - session["started_at"]).total_seconds()
    return SessionStatus(
        session_id=session_id,
        status=session["status"],
        duration_seconds=duration,
        evidence_count=len(session["evidence"]),
        anchors_complete=session["anchors_complete"],
    )


@router.get("/sessions/{session_id}/detail")
async def session_detail(session_id: str, db: Session = Depends(get_db)):
    db_obj = db.get(InteractionSession, session_id)
    if not db_obj:
        raise HTTPException(status_code=404, detail="Session not found")
    return {
        "id": db_obj.id,
        "participant_id": db_obj.participant_id,
        "scenario_id": db_obj.scenario_id,
        "started_at": db_obj.started_at,
        "completed_at": db_obj.completed_at,
        "status": db_obj.status,
        "interaction_log": db_obj.interaction_log,
        "evidence": db_obj.evidence_collected,
    }


@router.post("/sessions/{session_id}/evaluate", response_model=EvaluateResponse)
async def evaluate(session_id: str, _: EvaluateRequest, db: Session = Depends(get_db), request: Request = None):
    if session_id not in _sessions:
        raise HTTPException(status_code=404, detail="Session not found")
    session = _sessions[session_id]

    llm_overrides = {}
    try:
        mgr = request.app.state.llm_config
        cfg = mgr.get("evaluation")
        if cfg:
            llm_overrides = {"provider": cfg.provider, "model": cfg.model, **(cfg.params or {})}
    except Exception:
        pass

    rubric_score, llm_score, combined, confidence, details = await run_evaluation(session, llm_overrides=llm_overrides)

    session["status"] = "completed"
    session["completed_at"] = datetime.utcnow()

    eval_id = str(uuid.uuid4())
    db_eval = EvaluationResult(
        id=eval_id,
        session_id=session_id,
        evaluator_type="combined",
        scores={"rubric": rubric_score, "llm": llm_score, "combined": combined, "aspects": details.get("aspect_scores", {}), "weights": details.get("weights", {})},
        rationale={},
        confidence=confidence,
        extra_metadata={"anchors_complete": session.get("anchors_complete", 0)},
    )
    db.add(db_eval)
    db_obj = db.get(InteractionSession, session_id)
    if db_obj:
        db_obj.completed_at = session["completed_at"]
        db_obj.status = "completed"
    db.commit()

    return EvaluateResponse(session_id=session_id, rubric_score=round(rubric_score, 3), llm_score=round(llm_score, 3), combined_score=round(combined, 3), confidence=round(confidence, 3), details=details) 