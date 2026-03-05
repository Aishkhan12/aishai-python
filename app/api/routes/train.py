"""GET /train - List. POST /train - Add text. POST /train/upload - Add files. DELETE /train/{id}. POST /train/delete - Remove by content."""

import logging
from typing import List, Optional

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from app.models import (
    DeleteTrainRequest,
    DeleteTrainResponse,
    DocumentItem,
    DocumentsListResponse,
    TrainRequest,
    TrainResponse,
)
from app.services import get_vector_store
from app.services.file_parser import extract_text_from_file
from app.services.vector_store import (
    add_documents_to_store,
    delete_document_by_id,
    delete_documents_by_content_contains,
    get_documents_from_store,
)

router = APIRouter()
logger = logging.getLogger(__name__)


@router.get("/train", response_model=DocumentsListResponse)
def train_list(limit: int = 100):
    """List documents stored in the vector database."""
    try:
        vector_store = get_vector_store()
        docs = get_documents_from_store(vector_store, limit=min(limit, 500))
        return DocumentsListResponse(
            count=len(docs),
            documents=[DocumentItem(id=d["id"], content=d["content"], metadata=d["metadata"]) for d in docs],
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.post("/train", response_model=TrainResponse)
def train(request: TrainRequest) -> TrainResponse:
    """Ingest new documents: chunk and add embeddings to ChromaDB."""
    try:
        vector_store = get_vector_store()
        added = add_documents_to_store(
            vector_store,
            request.documents,
            metadata=request.metadata,
        )
        return TrainResponse(ok=True, added_count=added, message="Documents added to vector store")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Train error: {str(e)}") from e


@router.post("/train/upload", response_model=TrainResponse)
async def train_upload(
    files: List[UploadFile] = File(...),
    source: Optional[str] = Form(None),
):
    """Ingest uploaded files (.txt, .md, .pdf): extract text, chunk and add to ChromaDB."""
    if not files:
        raise HTTPException(status_code=400, detail="No files provided")
    documents: List[str] = []
    for f in files:
        if not f.filename:
            continue
        content = await f.read()
        text = extract_text_from_file(f.filename, content)
        if text and text.strip():
            documents.append(text.strip())
    if not documents:
        raise HTTPException(
            status_code=400,
            detail="No text extracted from files. Supported: .txt, .md, .pdf",
        )
    try:
        vector_store = get_vector_store()
        metadata = {"source": source} if source else None
        added = add_documents_to_store(vector_store, documents, metadata=metadata)
        return TrainResponse(ok=True, added_count=added, message="Files added to vector store")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Train upload error: {str(e)}") from e


@router.delete("/train/{document_id}")
def train_delete_by_id(document_id: str):
    """Delete a single document by its id (from the documents list)."""
    if not document_id:
        raise HTTPException(status_code=400, detail="document_id required")
    try:
        vector_store = get_vector_store()
        deleted = delete_document_by_id(vector_store, document_id)
        if not deleted:
            raise HTTPException(status_code=404, detail="Document not found or already deleted")
        return {"ok": True, "message": "Document deleted"}
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Train delete by id failed")
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.post("/train/delete", response_model=DeleteTrainResponse)
def train_delete(request: DeleteTrainRequest) -> DeleteTrainResponse:
    """Delete documents whose content contains the given substring."""
    try:
        vector_store = get_vector_store()
        deleted = delete_documents_by_content_contains(vector_store, request.content_contains)
        return DeleteTrainResponse(
            ok=True,
            deleted_count=deleted,
            message=f"Deleted {deleted} document(s) containing the given text.",
        )
    except ValueError as e:
        logger.warning("Delete validation error: %s", e)
        raise HTTPException(status_code=400, detail=str(e)) from e
    except Exception as e:
        logger.exception("Train delete failed")
        raise HTTPException(status_code=500, detail=f"Delete error: {str(e)}") from e
