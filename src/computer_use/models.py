"""Pydantic models for the Computer Use module."""
from typing import Optional, Literal
from pydantic import BaseModel


class ComputerUseSession(BaseModel):
    session_id: str
    task: str
    status: Literal["running", "waiting_approval", "stopped", "complete"] = "running"
    history: list = []
    pending_action: Optional[dict] = None


class ApprovalRequest(BaseModel):
    approved: bool
    edited_action: Optional[dict] = None


class ApprovalResponse(BaseModel):
    executed: bool
    result: Optional[dict] = None


class SessionStore:
    """Simple in-memory store for active Computer Use sessions."""
    _sessions: dict[str, dict] = {}

    @classmethod
    def create(cls, session_id: str, task: str) -> dict:
        session = {
            "task": task,
            "history": [],
            "status": "running",
            "pending_action": None,
        }
        cls._sessions[session_id] = session
        return session

    @classmethod
    def get(cls, session_id: str) -> Optional[dict]:
        return cls._sessions.get(session_id)

    @classmethod
    def delete(cls, session_id: str) -> None:
        cls._sessions.pop(session_id, None)

    @classmethod
    def all(cls) -> dict:
        return cls._sessions
