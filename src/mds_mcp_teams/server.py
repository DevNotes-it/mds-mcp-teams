"""mds-mcp-teams — a read-only MCP server for Microsoft Teams.

Builds the MCP server instance and mounts every tool group. The server is
transport-agnostic; ``main()`` runs it over stdio (the default for local agent
hosts).
"""

from __future__ import annotations

from mcp.server import MCPServer

from . import __version__
from .tools import register_all

INSTRUCTIONS = (
    "Read-only Microsoft Teams assistant. You can search messages, read threads, "
    "see what is new or needs the user (with links), and draft — but never send — "
    "replies. It acts as the signed-in user and never modifies Teams."
)


def build_server() -> MCPServer:
    mcp = MCPServer(
        name="mds-mcp-teams",
        title="MDS Microsoft Teams (read-only)",
        description=INSTRUCTIONS,
        instructions=INSTRUCTIONS,
        version=__version__,
    )
    register_all(mcp)
    return mcp


def main() -> None:
    build_server().run(transport="stdio")
