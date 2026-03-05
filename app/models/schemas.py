"""API request/response schemas."""

from typing import List, Optional

from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    """Request body for POST /ask."""

    question: str = Field(..., min_length=1, description="User question")
    user_id: Optional[str] = Field(None, description="Optional user ID for memory and conversation")
    session_id: Optional[str] = Field(None, description="Optional session ID for conversation thread")


class AskResponse(BaseModel):
    """Response for POST /ask."""

    answer: str = Field(..., description="Generated answer")
    sources_used: list[str] = Field(default_factory=list, description="Document IDs/snippets used")


class FeedbackRequest(BaseModel):
    """Request body for POST /feedback."""

    question: str = Field(..., min_length=1)
    answer: str = Field(..., min_length=1)
    rating: int = Field(..., ge=1, le=5, description="1-5 rating")
    comment: Optional[str] = Field(None, max_length=2000)


class FeedbackResponse(BaseModel):
    """Response for POST /feedback."""

    ok: bool = True
    message: str = "Feedback stored"


class TrainRequest(BaseModel):
    """Request body for POST /train."""

    documents: list[str] = Field(..., min_length=1, description="Text chunks or documents to add")
    metadata: Optional[dict] = Field(None, description="Optional metadata for all documents")


class TrainResponse(BaseModel):
    """Response for POST /train."""

    ok: bool = True
    added_count: int = Field(..., ge=0)
    message: str = "Documents added to vector store"


class DocumentItem(BaseModel):
    """Single document from vector store."""

    id: str
    content: str
    metadata: dict = Field(default_factory=dict)


class DocumentsListResponse(BaseModel):
    """Response for GET /train."""

    count: int = Field(..., ge=0)
    documents: List[DocumentItem] = Field(default_factory=list)


class DeleteTrainRequest(BaseModel):
    """Request body for POST /train/delete. Delete docs whose content contains this substring."""

    content_contains: str = Field(..., min_length=1, description="Substring to match in document content")


class DeleteTrainResponse(BaseModel):
    """Response for POST /train/delete."""

    ok: bool = True
    deleted_count: int = Field(..., ge=0)
    message: str = "Documents deleted"


# --- User memory & conversation ---


class MemoryAddRequest(BaseModel):
    """Request body for POST /users/{user_id}/memory."""

    content: str = Field(..., min_length=1, max_length=2000)


class MemoryListResponse(BaseModel):
    """Response for GET /users/{user_id}/memory."""

    user_id: str
    memories: List[str] = Field(default_factory=list)


class ConversationTurn(BaseModel):
    """Single turn in conversation history."""

    role: str
    content: str


class ConversationHistoryResponse(BaseModel):
    """Response for GET /users/{user_id}/conversations."""

    user_id: str
    session_id: str
    turns: List[ConversationTurn] = Field(default_factory=list)


class ConversationSessionSummary(BaseModel):
    """One conversation session for sidebar list."""

    session_id: str
    last_message: str = ""


class ConversationSessionsResponse(BaseModel):
    """Response for GET /users/{user_id}/sessions."""

    user_id: str
    sessions: List[ConversationSessionSummary] = Field(default_factory=list)
