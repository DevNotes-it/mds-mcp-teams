"""Normalization helpers for Microsoft Graph message payloads.

Graph returns channel messages with ``createdBy.user`` and chat messages with
``from.user``; bodies are HTML. These helpers turn both shapes into one flat,
normalized dict the tools and the triage heuristics can rely on.
"""

from __future__ import annotations

import re
from typing import Any

_TAG_RE = re.compile(r"<[^>]+>")
_WS_RE = re.compile(r"\s+")


def strip_html(value: str | None) -> str:
    if not value:
        return ""
    text = _TAG_RE.sub(" ", value)
    return _WS_RE.sub(" ", text).strip()


def _sender(raw: dict) -> tuple[str, str]:
    """Return (display_name, user_id) for a channel or chat message."""
    for holder_key in ("from", "createdBy"):
        holder = raw.get(holder_key) or {}
        user = holder.get("user") or {}
        if user:
            return user.get("displayName") or "", user.get("id") or ""
    return "", ""


def mentions_user(raw: dict, user_id: str | None) -> bool:
    if not user_id:
        return False
    for mention in raw.get("mentions", []) or []:
        mentioned = (mention.get("mentioned") or {}).get("user") or {}
        if mentioned.get("id") == user_id or mentioned.get("userId") == user_id:
            return True
    return False


def normalize_message(raw: dict, *, kind: str, user_id: str | None) -> dict:
    """Flatten a Graph channel/chat message into a stable dict.

    ``kind`` is ``"channel"`` or ``"chat"``. The result always includes:
    id, kind, from_name, from_id, created, last_modified, text, mentions_user,
    importance, message_type.
    """
    name, sender_id = _sender(raw)
    body = (raw.get("body") or {}).get("content")
    return {
        "id": raw.get("id"),
        "kind": kind,
        "from_name": name,
        "from_id": sender_id,
        "created": raw.get("createdDateTime"),
        "last_modified": raw.get("lastModifiedDateTime"),
        "text": strip_html(body),
        "mentions_user": mentions_user(raw, user_id),
        "importance": raw.get("importance"),
        "message_type": raw.get("messageType"),
        "is_reply": bool(raw.get("messageType") == "reply" or raw.get("replyToId")),
    }


def preview(text: str, limit: int = 280) -> str:
    text = (text or "").strip()
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip() + "…"
