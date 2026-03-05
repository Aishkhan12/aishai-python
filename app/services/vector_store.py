"""ChromaDB vector store - local persistence for embeddings."""

from pathlib import Path
from typing import Optional

from langchain_community.vectorstores import Chroma
from langchain.schema import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.config import settings
from app.core.embeddings import get_embeddings


def get_vector_store() -> Chroma:
    """Get or create Chroma collection with local persistence."""
    settings.chroma_path.mkdir(parents=True, exist_ok=True)
    return Chroma(
        collection_name=settings.chroma_collection_name,
        embedding_function=get_embeddings(),
        persist_directory=str(settings.chroma_path),
    )


def add_documents_to_store(
    vector_store: Chroma,
    texts: list,
    metadata: Optional[dict] = None,
) -> int:
    """
    Split texts into chunks and add to Chroma. Returns number of chunks added.
    """
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
    )
    docs: list[Document] = []
    meta = metadata or {}
    for text in texts:
        chunks = splitter.split_text(text)
        for chunk in chunks:
            docs.append(Document(page_content=chunk, metadata=meta.copy()))
    if not docs:
        return 0
    vector_store.add_documents(docs)
    return len(docs)


def get_documents_from_store(vector_store: Chroma, limit: int = 100):
    """Get stored documents (id, content, metadata) from Chroma. Returns list of dicts."""
    result = vector_store._collection.get(limit=limit, include=["documents", "metadatas"])
    ids = result.get("ids") or []
    documents = result.get("documents") or []
    metadatas = result.get("metadatas") or []
    if not ids:
        return []
    if isinstance(ids[0], list):
        ids = [i for sub in ids for i in sub]
    if documents and isinstance(documents[0], list):
        documents = [d for sub in documents for d in sub]
    if metadatas and isinstance(metadatas[0], list):
        metadatas = [m for sub in metadatas for m in sub]
    n = len(ids)
    if len(documents) < n:
        documents = list(documents) + [""] * (n - len(documents))
    if len(metadatas) < n:
        metadatas = list(metadatas) + [{}] * (n - len(metadatas))
    out = []
    for id_, doc, meta in zip(ids, documents[:n], metadatas[:n]):
        out.append({
            "id": id_,
            "content": doc if isinstance(doc, str) else (str(doc) if doc else ""),
            "metadata": meta if isinstance(meta, dict) else {},
        })
    return out


def delete_document_by_id(vector_store: Chroma, document_id: str) -> bool:
    """Delete a single document by its Chroma id. Returns True if deleted."""
    if not document_id:
        return False
    vector_store.delete(ids=[document_id])
    return True


def delete_documents_by_content_contains(
    vector_store: Chroma,
    substring: str,
) -> int:
    """
    Delete all documents whose content contains the given substring.
    Tries Chroma delete(where_document=...) first; falls back to get-all then delete by ids.
    """
    try:
        vector_store.delete(where_document={"$contains": substring})
        return 1
    except Exception:
        # Fallback: get all (limited), filter by content in Python, delete by ids
        result = vector_store._collection.get(limit=10000, include=["documents"])
        ids = result.get("ids") or []
        documents = result.get("documents") or []
        if not ids:
            return 0
        # Flatten if nested (e.g. List[List[str]])
        if ids and isinstance(ids[0], list):
            ids = [i for sub in ids for i in sub]
        if documents and isinstance(documents[0], list):
            documents = [d for sub in documents for d in sub]
        to_delete = [
            id for id, doc in zip(ids, documents)
            if doc and substring in (doc if isinstance(doc, str) else str(doc))
        ]
        if to_delete:
            vector_store.delete(ids=to_delete)
        return len(to_delete)
