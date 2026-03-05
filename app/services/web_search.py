"""Web search for RAG fallback - fetch answers from the internet."""

import logging
from typing import List

logger = logging.getLogger(__name__)


def search_web(query: str, max_results: int = 5) -> List[str]:
    """
    Search the web and return list of text snippets (title + body).
    Uses DuckDuckGo; no API key required.
    """
    try:
        from duckduckgo_search import DDGS
    except ImportError:
        logger.warning("duckduckgo_search not installed; pip install duckduckgo-search")
        return []

    snippets = []
    try:
        with DDGS() as ddgs:
            for r in ddgs.text(query, max_results=max_results):
                title = r.get("title") or ""
                body = r.get("body") or ""
                if title or body:
                    snippets.append(f"{title}\n{body}".strip())
    except Exception as e:
        logger.exception("Web search failed: %s", e)
        return []

    return snippets[:max_results]
