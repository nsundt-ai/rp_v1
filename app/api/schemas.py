from pydantic import BaseModel, Field
from typing import List, Dict, Optional, Any


class StartSessionRequest(BaseModel):
    participant_id: str
    scenario_id: str
    config: Dict[str, Any] | None = None


class StartSessionResponse(BaseModel):
    session_id: str
    status: str = Field(default="started")


class InteractionTurn(BaseModel):
    session_id: str
    speaker: str
    content: str


class InteractionResponse(BaseModel):
    appended: bool
    turn_index: int
    evidence_collected: int
    added_constructs: List[str] | None = None


class AgentReplyRequest(BaseModel):
    session_id: str
    agent_id: str
    params: Dict[str, Any] = {}


class AgentReplyResponse(BaseModel):
    appended: bool
    turn_index: int
    content: str
    evidence_collected: int


class SessionStatus(BaseModel):
    session_id: str
    status: str
    duration_seconds: float
    evidence_count: int
    anchors_complete: int


class EvaluateRequest(BaseModel):
    session_id: str


class EvaluateResponse(BaseModel):
    session_id: str
    rubric_score: float
    llm_score: float
    combined_score: float
    confidence: float
    details: Dict[str, Any]


class LLMTaskConfigModel(BaseModel):
    task: str
    provider: str
    model: str
    params: Dict[str, Any] = {}


class LLMTestCompleteRequest(BaseModel):
    task: Optional[str] = None
    provider: Optional[str] = None
    model: Optional[str] = None
    params: Dict[str, Any] = {}
    messages: List[Dict[str, str]] 