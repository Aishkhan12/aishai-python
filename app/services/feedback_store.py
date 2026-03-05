"""Persist user feedback to a local JSONL file."""

import json
import uuid
from pathlib import Path
from typing import Optional
from datetime import datetime, timezone

from app.config import settings


class FeedbackStore:
    """Append-only feedback storage (JSONL)."""

    def __init__(self) -> None:
        self._path = settings.feedback_path

    def ensure_dir(self) -> None:
        """Create parent directory if needed."""
        self._path.parent.mkdir(parents=True, exist_ok=True)

    def add(self, question: str, answer: str, rating: int, comment: Optional[str] = None) -> None:
        """Append one feedback record with unique id."""
        self.ensure_dir()
        record = {
            "id": str(uuid.uuid4()),
            "ts": datetime.now(tz=timezone.utc).isoformat(),
            "question": question,
            "answer": answer,
            "rating": rating,
            "comment": comment,
        }
        with open(self._path, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

    def list_all(self, limit: int = 100) -> list:
        """Return last `limit` feedback entries (newest first). Each has 'id' (or synthetic line id)."""
        self.ensure_dir()
        if not self._path.exists():
            return []
        indexed = []
        with open(self._path, "r", encoding="utf-8") as f:
            for line_idx, line in enumerate(f):
                line = line.strip()
                if line:
                    try:
                        rec = json.loads(line)
                        rec["id"] = rec.get("id") or f"line_{line_idx}"
                        indexed.append(rec)
                    except Exception:
                        continue
        indexed.reverse()
        return indexed[:limit]

    def delete_by_id(self, feedback_id: str) -> bool:
        """Remove one feedback entry by id (uuid or 'line_N'). Returns True if deleted."""
        self.ensure_dir()
        if not self._path.exists():
            return False
        if feedback_id.startswith("line_"):
            try:
                target_idx = int(feedback_id.split("_")[1], 10)
            except (IndexError, ValueError):
                return False
            with open(self._path, "r", encoding="utf-8") as f:
                lines = f.readlines()
            if target_idx < 0 or target_idx >= len(lines):
                return False
            with open(self._path, "w", encoding="utf-8") as f:
                for i, line in enumerate(lines):
                    if i != target_idx:
                        f.write(line)
            return True
        # Delete by uuid
        with open(self._path, "r", encoding="utf-8") as f:
            lines = f.readlines()
        kept = []
        deleted = False
        for line in lines:
            s = line.strip()
            if not s:
                continue
            try:
                rec = json.loads(s)
                if rec.get("id") == feedback_id:
                    deleted = True
                    continue
                kept.append(line)
            except Exception:
                kept.append(line)
        if deleted:
            with open(self._path, "w", encoding="utf-8") as f:
                for line in kept:
                    f.write(line)
            return True
        return False
