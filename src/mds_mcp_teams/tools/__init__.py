"""Tool registration for mds-mcp-teams.

Every tool is annotated ``read_only_hint=True`` so MCP hosts can show (and
enforce) that this server never mutates Teams. ``register_all`` mounts each
tool group onto the server instance.
"""

from __future__ import annotations

import functools
from typing import Any, Callable, TYPE_CHECKING

from mcp.types import ToolAnnotations

from ..auth import AuthError
from ..config import ConfigError
from ..graph import GraphError, ReadOnlyViolation

if TYPE_CHECKING:  # pragma: no cover
    from mcp.server import MCPServer

# All tools are read-only queries against Microsoft Teams. open_world_hint is
# True because the data lives in an external system (Teams).
READ_ONLY = ToolAnnotations(
    read_only_hint=True,
    idempotent_hint=True,
    destructive_hint=False,
    open_world_hint=True,
)

# Errors we convert into a friendly structured result instead of a crash.
_GUARDED = (ConfigError, AuthError, GraphError, ReadOnlyViolation, ValueError)


def guard(fn: Callable[..., Any]) -> Callable[..., Any]:
    """Return a structured ``{error, type}`` result for expected failures."""

    @functools.wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        try:
            return fn(*args, **kwargs)
        except _GUARDED as exc:  # noqa: PERF203
            return {"error": str(exc), "type": type(exc).__name__}

    return wrapper


def register_all(mcp: "MCPServer") -> None:
    """Mount every tool group onto the given server."""
    from . import draft, read, search, teams, triage

    teams.register(mcp)
    read.register(mcp)
    search.register(mcp)
    triage.register(mcp)
    draft.register(mcp)
