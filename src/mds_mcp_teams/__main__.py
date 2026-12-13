"""Command-line entry point.

Usage:
    python -m mds_mcp_teams            # run the MCP server over stdio
    python -m mds_mcp_teams login      # pre-authenticate (cache a token)
    python -m mds_mcp_teams tools      # list registered tools (no auth needed)
"""

from __future__ import annotations

import argparse
import asyncio
import sys


def _cmd_serve() -> int:
    from .server import main

    main()
    return 0


def _cmd_login() -> int:
    from .auth import AuthError
    from .config import ConfigError
    from .context import get_context

    try:
        ctx = get_context()
        token = ctx.tokens.get_access_token(force_interactive=True)
    except (ConfigError, AuthError) as exc:
        print(f"login failed: {exc}", file=sys.stderr)
        return 1
    me = ctx.graph.me()
    print(f"Signed in as {me.get('displayName')} <{me.get('userPrincipalName')}>.")
    print(f"Token cached at {ctx.settings.token_cache_path}.")
    return 0 if token else 1


def _cmd_tools() -> int:
    from mcp import Client

    from .server import build_server

    async def run() -> None:
        async with Client(build_server()) as client:
            tools = await client.list_tools()
            for tool in tools.tools:
                ro = getattr(tool.annotations, "read_only_hint", None) if tool.annotations else None
                print(f"- {tool.name} (read_only={ro})")
                first_line = (tool.description or "").strip().splitlines()[0]
                print(f"    {first_line}")

    asyncio.run(run())
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="mds-mcp-teams",
        description="Read-only MCP server for Microsoft Teams.",
    )
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("serve", help="run the MCP server over stdio (default)")
    sub.add_parser("login", help="sign in and cache a read-only token")
    sub.add_parser("tools", help="list registered tools (no auth required)")

    args = parser.parse_args()
    command = args.command or "serve"

    handlers = {"serve": _cmd_serve, "login": _cmd_login, "tools": _cmd_tools}
    raise SystemExit(handlers[command]())


if __name__ == "__main__":
    main()
