"""Smoke test: the server builds, registers the expected tools, and marks them
all read-only. Runs fully in-memory (no network, no credentials)."""

from __future__ import annotations

import asyncio

from mcp import Client

from mds_mcp_teams.server import build_server

EXPECTED_TOOLS = {
    "whoami",
    "list_teams",
    "list_channels",
    "list_chats",
    "read_channel_messages",
    "read_channel_thread",
    "read_chat_messages",
    "read_chat_thread",
    "search_messages",
    "whats_new",
    "draft_response",
}


async def _list_tools() -> dict:
    async with Client(build_server()) as client:
        tools = await client.list_tools()
        return {t.name: t for t in tools.tools}


def test_expected_tools_registered():
    tools = asyncio.run(_list_tools())
    missing = EXPECTED_TOOLS - set(tools)
    assert not missing, f"missing tools: {missing}"


def test_every_tool_is_read_only():
    tools = asyncio.run(_list_tools())
    for name, tool in tools.items():
        assert tool.annotations is not None, f"{name} has no annotations"
        assert tool.annotations.read_only_hint is True, f"{name} is not read-only"
        assert tool.annotations.destructive_hint is not True, f"{name} is destructive"


def test_tools_have_input_schemas():
    tools = asyncio.run(_list_tools())
    for name, tool in tools.items():
        assert tool.input_schema.get("type") == "object", f"{name} has no object schema"
