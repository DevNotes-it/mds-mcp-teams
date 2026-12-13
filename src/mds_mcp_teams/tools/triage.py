"""Triage: surface what is new and what needs the user, prioritized.

This is the read-side "inbox assistant". It scans the user's joined teams and
chats, detects messages that are new or clearly need the user (an @mention, a
question, or an action request), scores them, and returns each with a deep link
and a short statement of what the user must do.

Prioritization is deterministic and explainable (a list of ``reasons``), so the
host agent can re-rank or re-summarize. Nothing is posted and nothing is marked
read in Teams; "new" is computed from local last-seen state only.
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from .. import links
from ..context import get_context
from ..models import normalize_message, preview
from ..state import conversation_key
from . import READ_ONLY, guard

if TYPE_CHECKING:  # pragma: no cover
    from mcp.server import MCPServer

# Action / input-request markers that suggest the user should join in.
_ACTION_MARKERS = (
    "can you", "could you", "please", "need your", "your input", "need you",
    "review", "approve", "confirm", "let me know", "by eod", "eod", "asap",
    "blocking", "blocked", "deadline", "waiting on you", "your take", "thoughts?",
)
_QUESTION_HINTS = ("?", "can you", "could you", "should", "what do you", "any idea")

_SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+")


def _score(text: str, mentions_user: bool, importance: str | None) -> tuple[int, list[str]]:
    score = 0
    reasons: list[str] = []
    low = (text or "").lower()

    if mentions_user:
        score += 3
        reasons.append("you are @mentioned")
    if (importance or "").lower() == "urgent":
        score += 3
        reasons.append("marked urgent")
    if any(h in low for h in _QUESTION_HINTS):
        score += 1
        reasons.append("asks a question")
    if any(m in low for m in _ACTION_MARKERS):
        score += 2
        reasons.append("requests action or input")
    return score, reasons


def _what_is_needed(text: str) -> str:
    """Best-effort one-liner of what the message wants from the user."""
    text = (text or "").strip()
    if not text:
        return ""
    for sentence in _SENTENCE_SPLIT.split(text):
        if "?" in sentence:
            return preview(sentence, 160)
    low = text.lower()
    if any(m in low for m in _ACTION_MARKERS):
        return preview(_SENTENCE_SPLIT.split(text)[0], 160)
    return preview(text, 160)


def register(mcp: "MCPServer") -> None:
    @mcp.tool(
        name="whats_new",
        description=(
            "Scan joined teams and chats for messages that are new or need the "
            "user (mentions, questions, action requests). Returns prioritized "
            "items with a reason, what the user must do, and a link. Read-only; "
            "never marks anything read in Teams."
        ),
        annotations=READ_ONLY,
    )
    @guard
    def whats_new(max_teams: int = 10, max_channels: int = 5,
                  max_chats: int = 10, per_conversation: int = 10,
                  top: int = 15, mark_seen: bool = False) -> dict:
        ctx = get_context()
        me = ctx.graph.me()
        user_id = me.get("id")

        items: list[dict] = []

        def consider(raw: dict, conv: dict, key: str) -> None:
            msg = normalize_message(raw, kind=conv["kind"], user_id=user_id)
            is_new = ctx.state.is_new(key, msg["created"])
            score, reasons = _score(msg["text"], msg["mentions_user"],
                                    msg["importance"])
            from_user = msg["from_id"] == user_id
            awaiting = (not from_user) and (
                msg["mentions_user"]
                or any(h in msg["text"].lower() for h in _QUESTION_HINTS)
                or any(m in msg["text"].lower() for m in _ACTION_MARKERS)
            )
            # Only surface things that are new or plausibly need the user.
            if not (is_new or msg["mentions_user"] or awaiting):
                return
            if msg["created"]:
                reasons.insert(0, "new since last check" if is_new else "recent")
            if mark_seen and msg["created"]:
                ctx.state.record(key, msg["created"], msg["id"])

            view = dict(msg)
            view["preview"] = preview(msg["text"])
            view["conversation"] = conv
            view["priority"] = score
            view["reasons"] = reasons
            view["needs_reply"] = awaiting
            view["what_user_must_do"] = _what_is_needed(msg["text"])
            if conv["kind"] == "channel":
                view["link"] = links.channel_message_link(
                    conv["channel_id"], msg["id"],
                    tenant_id=ctx.settings.tenant_id, group_id=conv["team_id"],
                    parent_message_id=msg["id"], created_time=msg["created"],
                )
            else:
                view["link"] = links.chat_message_link(conv["chat_id"], msg["id"])
            items.append(view)

        # Teams -> channels
        for team in ctx.graph.joined_teams(top=max_teams):
            team_id = team.get("id")
            team_name = team.get("displayName")
            for channel in ctx.graph.team_channels(team_id, top=max_channels):
                channel_id = channel.get("id")
                conv = {"kind": "channel", "team_id": team_id,
                        "team_name": team_name, "channel_id": channel_id,
                        "channel_name": channel.get("displayName")}
                key = conversation_key("channel", team_id, channel_id)
                for raw in ctx.graph.channel_messages(team_id, channel_id,
                                                       top=per_conversation):
                    consider(raw, conv, key)

        # Chats
        for chat in ctx.graph.chats(top=max_chats):
            chat_id = chat.get("id")
            conv = {"kind": "chat", "chat_id": chat_id,
                    "chat_type": chat.get("chatType"), "topic": chat.get("topic")}
            key = conversation_key("chat", chat_id)
            for raw in ctx.graph.chat_messages(chat_id, top=per_conversation):
                consider(raw, conv, key)

        # Stable two-pass sort: newest first, then highest priority on top.
        items.sort(key=lambda i: i.get("created") or "", reverse=True)
        items.sort(key=lambda i: -i["priority"])

        return {
            "user": {"id": user_id, "display_name": me.get("displayName")},
            "count": len(items),
            "items": items[:top],
            "note": "Read-only. Teams unread state is untouched; 'new' is local.",
        }
