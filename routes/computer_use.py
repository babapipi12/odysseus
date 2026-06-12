"""
Computer Use routes — start/stream/approve/stop endpoints.

POST /api/computer-use/start            — create session, return session_id
GET  /api/computer-use/stream/{id}      — SSE: screenshot events + approval requests
POST /api/computer-use/approve/{id}     — allow or deny pending action
DELETE /api/computer-use/stop/{id}      — stop session
GET  /api/computer-use/sessions         — list active sessions (admin)
"""
import asyncio
import json
import logging
import uuid
from functools import partial
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from src.computer_use.models import ApprovalRequest, SessionStore
from src.computer_use.input_controller import execute_action, Action
from src.computer_use.computer_use_agent import run_computer_use_step
logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/computer-use", tags=["computer-use"])


class StartTaskRequest(BaseModel):
    task: str
    session_id: Optional[str] = None


def setup_computer_use_routes() -> APIRouter:
    return router


# ---------------------------------------------------------------------------
# Session lifecycle
# ---------------------------------------------------------------------------

@router.post("/start")
async def start_task(req: StartTaskRequest, request: Request):
    """Create a new Computer Use session."""
    owner = getattr(request.state, "current_user", None)
    if not owner:
        raise HTTPException(401, "Authentication required")

    SessionStore.cleanup_expired_sessions()
    session_id = req.session_id or str(uuid.uuid4())
    SessionStore.create(session_id, req.task)
    logger.info("Computer Use session started: %s — %s", session_id, req.task[:80])
    return {"session_id": session_id, "task": req.task}


@router.get("/stream/{session_id}")
async def stream_session(session_id: str, request: Request):
    """
    SSE stream for a session.
    Each call runs one computer-use step: screenshot → Claude → approval request.
    The frontend subscribes to this, then calls /approve after the user decides.
    """
    session = SessionStore.get(session_id)
    if not session:
        raise HTTPException(404, "Session not found")

    async def event_gen():
        try:
            async for event in run_computer_use_step(
                task=session["task"],
                conversation_history=session["history"],
                session_id=session_id,
            ):
                if event.get("event") == "approval_required":
                    session["pending_action"] = event
                    session["status"] = "waiting_approval"
                elif event.get("event") == "task_complete":
                    session["status"] = "complete"

                yield f"data: {json.dumps(event)}\n\n"
                await asyncio.sleep(0.01)
        except Exception as exc:
            logger.exception("Computer Use stream error: %s", exc)
            yield f"data: {json.dumps({'event': 'error', 'message': str(exc)})}\n\n"

    return StreamingResponse(event_gen(), media_type="text/event-stream")


@router.post("/approve/{session_id}")
async def approve_action(session_id: str, req: ApprovalRequest, request: Request):
    """User approves or denies the pending action."""
    session = SessionStore.get(session_id)
    if not session:
        raise HTTPException(404, "Session not found")

    pending = session.get("pending_action")
    if not pending:
        raise HTTPException(400, "No pending action to approve")

    if req.approved:
        action_data = req.edited_action or pending["action"]
        action = Action(**action_data)
        result = await asyncio.get_event_loop().run_in_executor(None, partial(execute_action, action))

        # Record in conversation history so Claude has context
        session["history"].append({
            "role": "assistant",
            "content": json.dumps({"action": action_data}),
        })
        session["history"].append({
            "role": "user",
            "content": (
                f"Action executed: {'success' if result.success else 'failed'}."
                + (f" Error: {result.error}" if result.error else "")
            ),
        })

        session["pending_action"] = None
        session["status"] = "running"
        logger.info("Action approved+executed: %s", action.description)
        return {"executed": True, "result": result.model_dump()}
    else:
        # User denied — tell Claude so it can try a different approach
        session["history"].append({
            "role": "user",
            "content": f"The user denied this action: {pending['action'].get('description', '')}. Try a different approach.",
        })
        session["pending_action"] = None
        session["status"] = "running"
        logger.info("Action denied: %s", pending["action"].get("description", ""))
        return {"executed": False}


@router.delete("/stop/{session_id}")
async def stop_session(session_id: str, request: Request):
    """Stop and clean up a session."""
    SessionStore.delete(session_id)
    logger.info("Computer Use session stopped: %s", session_id)
    return {"stopped": True}


@router.get("/sessions")
async def list_sessions(request: Request):
    """List active sessions — admin only."""
    owner = getattr(request.state, "current_user", None)
    SessionStore.cleanup_expired_sessions()
    sessions = SessionStore.all()
    return {
        sid: {"task": s["task"], "status": s["status"]}
        for sid, s in sessions.items()
    }
