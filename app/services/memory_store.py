"""Per-user memory persistence (file-based)."""

import json
import logging
from pathlib import Path
from typing import List

from app.config import settings

logger = logging.getLogger(__name__)


class MemoryStore:
    """Stores and retrieves memory entries per user. One JSONL file per user."""

    def __init__(self) -> None:
        self._base = settings.memory_path

    def _path(self, user_id: str) -> Path:
        # Sanitize user_id for filesystem
        safe = "".join(c if c.isalnum() or c in "-_" else "_" for c in user_id)
        return self._base / f"{safe}.jsonl"

    def ensure_dir(self) -> None:
        self._base.mkdir(parents=True, exist_ok=True)

    def get_memories(self, user_id: str, limit: int = 20) -> List[str]:
        """Return list of memory strings for user, most recent first."""
        self.ensure_dir()
        path = self._path(user_id)
        if not path.exists():
            return []
        lines: List[str] = []
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    lines.append(line)
        # Each line is JSON: {"content": "..."}
        out: List[str] = []
        for line in reversed(lines[-limit:]):
            try:
                obj = json.loads(line)
                out.append(obj.get("content", ""))
            except Exception:
                continue
        return out[::-1]

    def add_memory(self, user_id: str, content: str) -> None:
        """Append one memory entry for user. Trim if over max entries."""
        self.ensure_dir()
        path = self._path(user_id)
        record = {"content": content.strip()}
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
        # Trim file if too long (keep last N lines)
        max_entries = settings.memory_max_entries_per_user
        if path.exists():
            with open(path, "r", encoding="utf-8") as f:
                lines = [l for l in f if l.strip()]
            if len(lines) > max_entries:
                with open(path, "w", encoding="utf-8") as f:
                    for l in lines[-max_entries:]:
                        f.write(l)
        logger.info("memory_added user_id=%s", user_id)


def get_memory_store() -> MemoryStore:
    return MemoryStore()
