"""Search tool: keyword/KQL search across Teams chat and channel messages."""

from __future__ import annotations

from typing import TYPE_CHECKING

from .. import links
from ..context import get_context
from ..models import normalize_message, preview
from . import READ_ONLY, guard

if TYPE_CHECKING:  # pragma: no cover
    from mcp.server import MCPServer


def _hit_view(ctx, hit: dict) -> dict:
    resource = hit.get("resource") or {}
    # Search results nest the message under summary/resource; normalize best-effort.
    msg = normalize_message(resource, kind="chat", user_id=ctx.user_id)
    msg["preview"] = preview(msg["text"] or resource.get("summary"))

    chat_id = resource.get("chatId")
    channel_identity = resource.get("channelIdentity") or {}
    channel_id = channel_identity.get("channelId")
    team_id = channel_identity.get("teamId") or channel_identity.get("groupId")
    if chat_id:
        msg["link"] = links.chat_message_link(chat_id, resource.get("id") or msg["id"])
        msg["conversation"] = {"kind": "chat", "chat_id": chat_id}
    elif channel_id and team_id:
        msg["link"] = links.channel_message_link(
            channel_id,
            resource.get("id") or msg["id"],
            tenant_id=ctx.settings.tenant_id,
            group_id=team_id,
            parent_message_id=resource.get("id"),
        )
        msg["conversation"] = {"kind": "channel", "team_id": team_id,
                               "channel_id": channel_id}
    else:
        msg["link"] = resource.get("webUrl")
        msg["conversation"] = {}
    return msg


def register(mcp: "MCPServer") -> None:
    @mcp.tool(
        name="search_messages",
        description=(
            "Search Teams messages with keywords or KQL (e.g. 'contoso from:alice "
            "sent>2026-11-01'). Returns matching chat/channel messages with sender, "
            "preview and a link. Read-only."
        ),
        annotations=READ_ONLY,
    )
    @guard
    def search_messages(query: str, limit: int = 25) -> dict:
        ctx = get_context()
        hits = ctx.graph.search(query, limit=limit)
        return {"query": query, "count": len(hits),
                "results": [_hit_view(ctx, h) for h in hits]}
