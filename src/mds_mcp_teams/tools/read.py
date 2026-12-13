"""Read tools: fetch messages and threads, each with a deep link back to Teams.

Reading via Graph never changes the user's Teams unread state, and this server
has no mark-as-read capability, so everything stays unread.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import links
from ..context import get_context
from ..models import normalize_message, preview
from . import READ_ONLY, guard

if TYPE_CHECKING:  # pragma: no cover
    from mcp.server import MCPServer


def _channel_view(ctx, raw: dict, team_id: str, channel_id: str,
                   channel_name: str | None, team_name: str | None,
                   parent_message_id: str | None = None) -> dict:
    msg = normalize_message(raw, kind="channel", user_id=ctx.user_id)
    msg["preview"] = preview(msg["text"])
    msg["link"] = links.channel_message_link(
        channel_id,
        msg["id"],
        tenant_id=ctx.settings.tenant_id,
        group_id=team_id,
        channel_name=channel_name,
        team_name=team_name,
        created_time=msg["created"],
        parent_message_id=parent_message_id or msg["id"],
    )
    return msg


def _chat_view(ctx, raw: dict, chat_id: str) -> dict:
    msg = normalize_message(raw, kind="chat", user_id=ctx.user_id)
    msg["preview"] = preview(msg["text"])
    msg["link"] = links.chat_message_link(chat_id, msg["id"])
    return msg


def register(mcp: "MCPServer") -> None:
    @mcp.tool(
        name="read_channel_messages",
        description=(
            "Read recent top-level messages in a channel (newest first). Omit "
            "channel_id to read the team's primary channel. Returns previews, "
            "sender, timestamps, whether the user is @mentioned, and a link."
        ),
        annotations=READ_ONLY,
    )
    @guard
    def read_channel_messages(team_id: str, channel_id: str | None = None,
                              limit: int = 25) -> dict:
        ctx = get_context()
        if channel_id:
            raws = ctx.graph.channel_messages(team_id, channel_id, top=limit)
            name = channel_id
        else:
            raws = ctx.graph.primary_channel_messages(team_id, top=limit)
            name = "General"
        messages = [_channel_view(ctx, r, team_id, channel_id or "primary", name, None)
                    for r in raws]
        # Graph has no reliable server-side order by created; sort newest first.
        messages.sort(key=lambda m: m.get("created") or "", reverse=True)
        return {"messages": messages}

    @mcp.tool(
        name="read_channel_thread",
        description="Read a channel message thread (a message and its replies).",
        annotations=READ_ONLY,
    )
    @guard
    def read_channel_thread(team_id: str, channel_id: str, message_id: str,
                            limit: int = 50) -> dict:
        ctx = get_context()
        root_raw = ctx.graph.channel_message(team_id, channel_id, message_id)
        replies = ctx.graph.channel_message_replies(team_id, channel_id, message_id,
                                                    top=limit)
        root_view = _channel_view(ctx, root_raw, team_id, channel_id, channel_id, None,
                                  parent_message_id=message_id)
        reply_views = [
            _channel_view(ctx, r, team_id, channel_id, channel_id, None,
                          parent_message_id=message_id)
            for r in replies
        ]
        return {"root": root_view, "replies": reply_views}

    @mcp.tool(
        name="read_chat_messages",
        description="Read recent messages in a personal or group chat (newest first).",
        annotations=READ_ONLY,
    )
    @guard
    def read_chat_messages(chat_id: str, limit: int = 25) -> dict:
        ctx = get_context()
        raws = ctx.graph.chat_messages(chat_id, top=limit)
        messages = [_chat_view(ctx, r, chat_id) for r in raws]
        messages.sort(key=lambda m: m.get("created") or "", reverse=True)
        return {"messages": messages}

    @mcp.tool(
        name="read_chat_thread",
        description="Read a chat message thread (a message and its replies).",
        annotations=READ_ONLY,
    )
    @guard
    def read_chat_thread(chat_id: str, message_id: str, limit: int = 50) -> dict:
        ctx = get_context()
        root_raw = ctx.graph.chat_message(chat_id, message_id)
        replies = ctx.graph.chat_message_replies(chat_id, message_id, top=limit)
        root_view = _chat_view(ctx, root_raw, chat_id)
        reply_views = [_chat_view(ctx, r, chat_id) for r in replies]
        return {"root": root_view, "replies": reply_views}
