"""Local 'last seen' state so the server can report what is *new*.

Microsoft Graph reads never change the user's Teams read/unread state, and this
server has no mark-as-read capability, so messages stay unread in Teams no
matter what. To still answer "what's new since I last looked", we keep our own
small JSON state file (per-conversation last-seen timestamp + message id).

This is client-side bookkeeping only; it never writes to Teams.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def conversation_key(*parts: str) -> str:
    return "|".join(p for p in parts if p)


def _parse(ts: str | None) -> datetime | None:
    if not ts:
        return None
    try:
        return datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except ValueError:
        return None


class StateStore:
    """Persists ``{conversation_key: {last_seen, last_message_id}}`` to JSON."""

    def __init__(self, path: Path) -> None:
        self._path = path
        self._data: dict[str, Any] = {}
        if path.exists():
            try:
                self._data = json.loads(path.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                self._data = {}

    def _save(self) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._path.write_text(json.dumps(self._data, indent=2), encoding="utf-8")

    def last_seen(self, key: str) -> datetime | None:
        entry = self._data.get(key)
        return _parse(entry.get("last_seen")) if entry else None

    def is_new(self, key: str, created: str | None) -> bool:
        """True if ``created`` is newer than the stored last-seen (or unseen)."""
        created_dt = _parse(created)
        if created_dt is None:
            return False
        seen = self.last_seen(key)
        return seen is None or created_dt > seen

    def record(self, key: str, created: str | None, message_id: str | None) -> None:
        """Advance last-seen for a conversation. Only moves forward."""
        created_dt = _parse(created)
        entry = self._data.get(key, {})
        existing = _parse(entry.get("last_seen"))
        if created_dt and (existing is None or created_dt > existing):
            entry["last_seen"] = created_dt.isoformat()
            entry["last_message_id"] = message_id
            self._data[key] = entry
            self._save()

    def mark_all_seen(self, key: str, created: str | None, message_id: str | None) -> None:
        """Force last-seen to ``created`` (used by an explicit 'mark reviewed')."""
        if created:
            self._data[key] = {"last_seen": _parse(created).isoformat() if _parse(created) else created,
                               "last_message_id": message_id}
            self._save()


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()
