"""Application context: wires settings, tokens, Graph client and state together.

The MCP server is spawned as a subprocess by an agent host, so we build the
context lazily on first use and keep a single instance. Tools depend on this
context rather than constructing their own clients.
"""

from __future__ import annotations

from .auth import TokenProvider
from .config import Settings
from .graph import GraphClient
from .state import StateStore

_context: "Context | None" = None


class Context:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.tokens = TokenProvider(settings)
        self.graph = GraphClient(self.tokens, settings.graph_base_url)
        self.state = StateStore(settings.state_path)
        self._user_id: str | None = None
        self._user_id_resolved = False

    @property
    def user_id(self) -> str | None:
        """The signed-in user's Graph id (cached), used for @mention detection."""
        if not self._user_id_resolved:
            self._user_id = self.graph.me().get("id")
            self._user_id_resolved = True
        return self._user_id


def get_context() -> Context:
    global _context
    if _context is None:
        _context = Context(Settings.from_env())
    return _context


def reset_context() -> None:
    """Test hook: drop the cached context."""
    global _context
    _context = None
