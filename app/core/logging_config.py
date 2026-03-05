"""Structured logging configuration for production."""

import logging
import sys
from typing import Any, Dict

from app.config import settings


def setup_logging() -> None:
    """Configure root logger with level and format."""
    level = getattr(logging, settings.log_level.upper(), logging.INFO)
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S",
        stream=sys.stdout,
        force=True,
    )
    # Reduce noise from third-party libs
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("chromadb").setLevel(logging.WARNING)


def log_with_request_id(
    logger: logging.Logger,
    level: int,
    msg: str,
    request_id: str,
    *args: Any,
    **kwargs: Any,
) -> None:
    """Log message with request_id in extra for structured logging."""
    extra: Dict[str, str] = kwargs.pop("extra", {}) or {}
    extra["request_id"] = request_id
    kwargs["extra"] = extra
    logger.log(level, msg, *args, **kwargs)
