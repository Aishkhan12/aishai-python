"""User-scoped endpoints: memory and conversation history."""

import logging

from fastapi import APIRouter, HTTPException

from app.models.schemas import (
    ConversationHistoryResponse,
    ConversationTurn,
    ConversationSessionSummary,
    ConversationSessionsResponse,
    MemoryAddRequest,
    MemoryListResponse,
)
from app.services.memory_store import get_memory_store
from app.services.conversation_store import get_conversation_store

router = APIRouter()
logger = logging.getLogger(__name__)


@router.get("/users/{user_id}/memory", response_model=MemoryListResponse)
def get_memory(user_id: str) -> MemoryListResponse:
    """Get stored memories for a user."""
    store = get_memory_store()
    memories = store.get_memories(user_id)
    return MemoryListResponse(user_id=user_id, memories=memories)


@router.post("/users/{user_id}/memory", response_model=MemoryListResponse)
def add_memory(user_id: str, body: MemoryAddRequest) -> MemoryListResponse:
    """Add a memory for the user."""
    store = get_memory_store()
    store.add_memory(user_id, body.content)
    memories = store.get_memories(user_id)
    return MemoryListResponse(user_id=user_id, memories=memories)


@router.get("/users/{user_id}/conversations", response_model=ConversationHistoryResponse)
def get_conversation(
    user_id: str,
    session_id: str = "default",
    last_n: int = 20,
) -> ConversationHistoryResponse:
    """Get conversation history for a user and session."""
    store = get_conversation_store()
    turns = store.get_history(user_id, session_id, last_n=last_n)
    return ConversationHistoryResponse(
        user_id=user_id,
        session_id=session_id,
        turns=[ConversationTurn(role=r, content=c) for r, c in turns],
    )


@router.get("/users/{user_id}/sessions", response_model=ConversationSessionsResponse)
def list_sessions(user_id: str) -> ConversationSessionsResponse:
    """List previous conversation sessions for a user."""
    store = get_conversation_store()
    sessions_raw = store.list_sessions(user_id)
    return ConversationSessionsResponse(
        user_id=user_id,
        sessions=[
            ConversationSessionSummary(
                session_id=s["session_id"],
                last_message=s.get("last_message", ""),
            )
            for s in sessions_raw
        ],
    )


@router.delete("/users/{user_id}/sessions/{session_id}")
def delete_session(user_id: str, session_id: str):
    """Delete one saved conversation session."""
    store = get_conversation_store()
    deleted = store.delete_session(user_id, session_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Session not found")
    return {"ok": True, "message": "Session deleted"}
