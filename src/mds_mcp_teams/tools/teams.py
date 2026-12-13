"""Identity and enumeration tools: who am I, and what can I see?"""

from __future__ import annotations

from typing import TYPE_CHECKING

from ..context import get_context
from . import READ_ONLY, guard

if TYPE_CHECKING:  # pragma: no cover
    from mcp.server import MCPServer


def register(mcp: "MCPServer") -> None:
    @mcp.tool(
        name="whoami",
        description=(
            "Return the signed-in Microsoft user this server reads Teams as. "
            "Use this to anchor 'what is needed from the user' in every summary."
        ),
        annotations=READ_ONLY,
    )
    @guard
    def whoami() -> dict:
        me = get_context().graph.me()
        return {
            "id": me.get("id"),
            "display_name": me.get("displayName"),
            "upn": me.get("userPrincipalName"),
            "mail": me.get("mail"),
            "job_title": me.get("jobTitle"),
        }

    @mcp.tool(
        name="list_teams",
        description="List the Microsoft Teams the signed-in user has joined.",
        annotations=READ_ONLY,
    )
    @guard
    def list_teams(limit: int = 50) -> dict:
        teams = get_context().graph.joined_teams(top=limit)
        return {
            "teams": [
                {"id": t.get("id"), "display_name": t.get("displayName")}
                for t in teams
            ]
        }

    @mcp.tool(
        name="list_channels",
        description="List the channels in a team. Pass team_id from list_teams.",
        annotations=READ_ONLY,
    )
    @guard
    def list_channels(team_id: str) -> dict:
        channels = get_context().graph.team_channels(team_id)
        return {
            "channels": [
                {
                    "id": c.get("id"),
                    "display_name": c.get("displayName"),
                    "is_archived": c.get("isArchived"),
                }
                for c in channels
            ]
        }

    @mcp.tool(
        name="list_chats",
        description="List the user's personal and group chats.",
        annotations=READ_ONLY,
    )
    @guard
    def list_chats(limit: int = 50) -> dict:
        chats = get_context().graph.chats(top=limit)
        return {
            "chats": [
                {
                    "id": c.get("id"),
                    "chat_type": c.get("chatType"),
                    "topic": c.get("topic"),
                    "last_updated": c.get("lastUpdatedDateTime"),
                }
                for c in chats
            ]
        }
