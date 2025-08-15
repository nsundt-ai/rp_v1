from sqlalchemy import create_engine, Column, String, Float, JSON, DateTime
from sqlalchemy.orm import declarative_base, sessionmaker
from datetime import datetime
from pathlib import Path

from app.config import get_settings


Base = declarative_base()


class ResearchRun(Base):
    __tablename__ = "research_runs"

    id = Column(String, primary_key=True)
    experiment_name = Column(String)
    config = Column(JSON)
    git_commit = Column(String)
    started_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)
    status = Column(String)
    extra_metadata = Column(JSON)


class InteractionSession(Base):
    __tablename__ = "interaction_sessions"

    id = Column(String, primary_key=True)
    run_id = Column(String)
    participant_id = Column(String)
    scenario_id = Column(String)
    started_at = Column(DateTime)
    completed_at = Column(DateTime, nullable=True)
    interaction_log = Column(JSON)
    evidence_collected = Column(JSON)
    status = Column(String, default="running")


class EvaluationResult(Base):
    __tablename__ = "evaluation_results"

    id = Column(String, primary_key=True)
    session_id = Column(String)
    evaluator_type = Column(String)
    scores = Column(JSON)
    rationale = Column(JSON)
    confidence = Column(Float)
    extra_metadata = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow)


_engine = None
_SessionLocal = None


def get_engine():
    global _engine
    if _engine is None:
        settings = get_settings()
        db_url = settings.database_url
        Path("data").mkdir(parents=True, exist_ok=True)
        connect_args = {"check_same_thread": False} if db_url.startswith("sqlite") else {}
        _engine = create_engine(db_url, echo=False, future=True, connect_args=connect_args)
    return _engine


def get_sessionmaker():
    global _SessionLocal
    if _SessionLocal is None:
        _SessionLocal = sessionmaker(bind=get_engine(), autoflush=False, autocommit=False, future=True)
    return _SessionLocal


def get_db():
    Session = get_sessionmaker()
    db = Session()
    try:
        yield db
    finally:
        db.close()


async def init_db():
    engine = get_engine()
    Base.metadata.create_all(bind=engine) 