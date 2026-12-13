"""Draft tool: compose a reply package for the user — never send it.

MCP servers do not call each other. Knowledge-Base lookups are orchestrated by
the host agent: it can call another MCP (e.g. a Confluence/KB server), then pass
the relevant excerpts into ``draft_response`` via ``knowledge_context``. This
tool assembles the thread context, what is being asked, the user's goal, and
any knowledge links into a structured package plus a draft outline. The host
agent renders the final prose and the user decides whether to post it. Nothing
is ever sent to Teams from here.

See docs/design/adr/0004-kb-drafting-orchestration.md.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from ..context import get_context
from ..models import normalize_message, preview
from . import READ_ONLY, guard

if TYPE_CHECKING:  # pragma: no cover
    from mcp.server import MCPServer


def register(mcp: "MCPServer") -> None:
    @mcp.tool(
        name="draft_response",
        description=(
            "Assemble a reply package for a Teams thread: the thread context, "
            "what is being asked, the user's goal, optional knowledge-base "
            "excerpts/links, and a draft outline. Returns text for the user; it "
            "does NOT post anything to Teams. Pass knowledge_context (from "
            "another MCP) to weave in docs/repos."
        ),
        annotations=READ_ONLY,
    )
    @guard
    def draft_response(
        goal: str,
        chat_id: str | None = None,
        team_id: str | None = None,
        channel_id: str | None = None,
        message_id: str | None = None,
        knowledge_context: list[dict] | None = None,
    ) -> dict:
        if bool(chat_id) == bool(team_id or channel_id):
            raise ValueError(
                "Provide either chat_id, or team_id + channel_id (not both, not neither)."
            )

        ctx = get_context()
        knowledge = list(knowledge_context or [])

        if chat_id:
            conv = {"kind": "chat", "chat_id": chat_id}
            if message_id:
                root = ctx.graph.chat_message(chat_id, message_id)
            else:
                raws = ctx.graph.chat_messages(chat_id, top=20)
                root = raws[0] if raws else None
            replies = (
                ctx.graph.chat_message_replies(chat_id, root["id"], top=20)
                if root and root.get("id") else []
            )
        else:
            conv = {"kind": "channel", "team_id": team_id, "channel_id": channel_id}
            if message_id:
                root = ctx.graph.channel_message(team_id, channel_id, message_id)
            else:
                raws = ctx.graph.channel_messages(team_id, channel_id, top=20)
                root = raws[0] if raws else None
            replies = (
                ctx.graph.channel_message_replies(team_id, channel_id, root["id"], top=20)
                if root and root.get("id") else []
            )

        user_id = ctx.graph.me().get("id")
        root_msg = normalize_message(root, kind=conv["kind"], user_id=user_id) if root else None
        reply_msgs = [normalize_message(r, kind=conv["kind"], user_id=user_id)
                      for r in replies]

        knowledge_links = [
            {"title": k.get("title"), "url": k.get("url"), "note": k.get("note")}
            for k in knowledge if k.get("url") or k.get("title")
        ]

        outline = [
            "Open by acknowledging the thread / what was asked.",
            "Answer the specific question(s) or confirm the action requested.",
            "Reference supporting material (use knowledge_context links if provided).",
            "State any decision, owner, or next step and a timeline.",
            "Close with any ask back to the thread.",
        ]

        return {
            "send": False,
            "conversation": conv,
            "thread": {
                "root": {
                    "id": root_msg["id"] if root_msg else None,
                    "from": root_msg["from_name"] if root_msg else None,
                    "created": root_msg["created"] if root_msg else None,
                    "text": preview(root_msg["text"], 600) if root_msg else "",
                } if root_msg else None,
                "recent_replies": [
                    {"from": m["from_name"], "created": m["created"],
                     "text": preview(m["text"], 300)}
                    for m in reply_msgs[-5:]
                ],
            },
            "user_goal": goal,
            "knowledge": knowledge_links,
            "draft_outline": outline,
            "note": (
                "Draft only. The host agent should render the final reply from "
                "this package; the user reviews and posts it themselves."
            ),
        }
