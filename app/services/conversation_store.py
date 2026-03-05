"""Per-user, per-session conversation history (file-based)."""

import json
import logging
from pathlib import Path
from typing import List, Tuple, Dict

from app.config import settings

logger = logging.getLogger(__name__)


def _safe_id(raw: str) -> str:
    return "".join(c if c.isalnum() or c in "-_" else "_" for c in raw)


class ConversationStore:
    """Append-only conversation history per user and session. JSONL per session."""

    def __init__(self) -> None:
        self._base = settings.conversations_path

    def _path(self, user_id: str, session_id: str) -> Path:
        return self._base / _safe_id(user_id) / f"{_safe_id(session_id)}.jsonl"

    def ensure_dir(self, user_id: str, session_id: str) -> None:
        self._path(user_id, session_id).parent.mkdir(parents=True, exist_ok=True)

    def append(self, user_id: str, session_id: str, role: str, content: str) -> None:
        """Append one message (role: 'user' or 'assistant')."""
        self.ensure_dir(user_id, session_id)
        path = self._path(user_id, session_id)
        record = {"role": role, "content": content}
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
        logger.debug("conversation_append user_id=%s session_id=%s role=%s", user_id, session_id, role)

    def get_history(
        self, user_id: str, session_id: str, last_n: int = 10
    ) -> List[Tuple[str, str]]:
        """Return last N turns as list of (role, content)."""
        path = self._path(user_id, session_id)
        if not path.exists():
            return []
        turns: List[Tuple[str, str]] = []
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    obj = json.loads(line)
                    turns.append((obj.get("role", "user"), obj.get("content", "")))
                except Exception:
                    continue
        return turns[-last_n:]

    def list_sessions(self, user_id: str) -> List[Dict[str, str]]:
        """
        List sessions for a user with a short preview of the last user message.
        Newest (by file mtime) first.
        """
        user_dir = self._base / _safe_id(user_id)
        if not user_dir.exists() or not user_dir.is_dir():
            return []
        sessions: List[Dict[str, str]] = []
        paths = sorted(
            [p for p in user_dir.glob("*.jsonl") if p.is_file()],
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
        for path in paths:
            session_id = path.stem
            last_user_msg = ""
            try:
                last_line = ""
                with open(path, "r", encoding="utf-8") as f:
                    for line in f:
                        line = line.strip()
                        if line:
                            last_line = line
                if last_line:
                    obj = json.loads(last_line)
                    if obj.get("role") == "user":
                        last_user_msg = obj.get("content", "")
            except Exception:
                last_user_msg = ""
            sessions.append(
                {
                    "session_id": session_id,
                    "last_message": last_user_msg,
                }
            )
        return sessions

    def delete_session(self, user_id: str, session_id: str) -> bool:
        """Delete one conversation session file. Returns True if removed."""
        path = self._path(user_id, session_id)
        if not path.exists():
            return False
        try:
            path.unlink()
            return True
        except Exception:
            logger.exception("Failed to delete conversation session user_id=%s session_id=%s", user_id, session_id)
            return False


def get_conversation_store() -> ConversationStore:
    return ConversationStore()
