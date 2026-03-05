"""POST /ask - RAG question answering with optional user memory and conversation."""

import logging

import requests
from fastapi import APIRouter, Depends, HTTPException

from app.config import settings
from app.models import AskRequest, AskResponse
from app.core.rag import RAGPipeline
from app.services import get_vector_store
from app.services.memory_store import get_memory_store
from app.services.conversation_store import get_conversation_store

router = APIRouter()
logger = logging.getLogger(__name__)

OLLAMA_UNREACHABLE_MSG = (
    "Ollama is not running or not reachable at localhost:11434. "
    "Start it with: ollama serve. Then run: ollama pull mistral && ollama pull nomic-embed-text"
)


def _get_rag() -> RAGPipeline:
    vector_store = get_vector_store()
    return RAGPipeline(vector_store)


@router.post("/ask", response_model=AskResponse)
def ask(request: AskRequest, rag: RAGPipeline = Depends(_get_rag)) -> AskResponse:
    """Answer using RAG. Pass user_id (and session_id) for memory and conversation context."""
    try:
        use_user_context = request.user_id and request.session_id
        if use_user_context:
            memory_store = get_memory_store()
            conv_store = get_conversation_store()
            memories = memory_store.get_memories(request.user_id, limit=10)
            turns = conv_store.get_history(
                request.user_id,
                request.session_id,
                last_n=settings.conversation_max_turns,
            )
            answer, sources_used = rag.ask_with_user_context(
                request.question,
                memory_facts=memories,
                conversation_turns=turns,
            )
            conv_store.append(request.user_id, request.session_id, "user", request.question)
            conv_store.append(request.user_id, request.session_id, "assistant", answer)
        else:
            if settings.auto_web_fallback:
                answer, sources_used = rag.ask_with_web_fallback(request.question)
            else:
                answer, sources_used = rag.ask(request.question)
        return AskResponse(answer=answer, sources_used=sources_used)
    except (ConnectionError, requests.exceptions.ConnectionError) as e:
        logger.warning("Ollama connection failed: %s", e)
        raise HTTPException(status_code=503, detail=OLLAMA_UNREACHABLE_MSG) from e
    except ValueError as e:
        if "Connection refused" in str(e) or "11434" in str(e):
            logger.warning("Ollama unreachable: %s", e)
            raise HTTPException(status_code=503, detail=OLLAMA_UNREACHABLE_MSG) from e
        raise HTTPException(status_code=500, detail=str(e)) from e
    except Exception as e:
        logger.exception("RAG ask failed")
        raise HTTPException(status_code=500, detail=f"RAG error: {str(e)}") from e
