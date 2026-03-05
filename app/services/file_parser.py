"""Extract text from uploaded files (.txt, .md, .pdf)."""

import logging
from typing import Optional

logger = logging.getLogger(__name__)

TEXT_EXTENSIONS = {".txt", ".md", ".markdown"}


def extract_text_from_file(filename: str, content: bytes) -> Optional[str]:
    """
    Extract plain text from file content.
    Supports: .txt, .md, .pdf
    """
    name = (filename or "").lower()
    if any(name.endswith(ext) for ext in TEXT_EXTENSIONS):
        try:
            return content.decode("utf-8", errors="replace")
        except Exception as e:
            logger.warning("Failed to decode text file %s: %s", filename, e)
            return None
    if name.endswith(".pdf"):
        try:
            from pypdf import PdfReader
            from io import BytesIO
            reader = PdfReader(BytesIO(content))
            chunks = []
            for page in reader.pages:
                t = page.extract_text()
                if t:
                    chunks.append(t)
            return "\n\n".join(chunks) if chunks else None
        except ImportError:
            logger.warning("pypdf not installed; cannot parse PDF")
            return None
        except Exception as e:
            logger.warning("Failed to parse PDF %s: %s", filename, e)
            return None
    return None
