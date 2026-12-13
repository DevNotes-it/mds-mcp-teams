"""Configuration for mds-mcp-teams.

Settings come from environment variables (a local ``.env`` is loaded if
present). Everything here is read-only by design: the server never requests
write scopes and never posts to Microsoft Graph.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

# Read-only delegated Microsoft Graph scopes (work or school account).
# These are the least-privileged scopes that cover teams, channels, chats and
# messages. They intentionally exclude every *Write / Send / Manage scope.
# See docs/design/adr/0002-delegated-read-only-auth.md.
DEFAULT_SCOPES: tuple[str, ...] = (
    "User.Read",
    "User.ReadBasic.All",
    "Team.ReadBasic.All",
    "TeamMember.Read.All",
    "Channel.ReadBasic.All",
    "ChannelMessage.Read.All",
    "Chat.Read",
    "ChatMember.Read",
)

_ENV_PREFIX = "MDS_"


def _load_dotenv() -> None:
    """Best-effort load of a local ``.env`` into ``os.environ`` (no override)."""
    try:
        from dotenv import load_dotenv

        load_dotenv(override=False)
    except Exception:  # pragma: no cover - dotenv is optional
        path = Path.cwd() / ".env"
        if path.exists():
            for line in path.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, _, value = line.partition("=")
                os.environ.setdefault(key.strip(), value.strip())


def _default_home() -> Path:
    return Path(
        os.environ.get("MDS_MCP_TEAMS_HOME")
        or Path.home() / ".config" / "mds-mcp-teams"
    )


@dataclass(frozen=True)
class Settings:
    """Immutable runtime settings."""

    client_id: str
    tenant_id: str
    scopes: tuple[str, ...] = DEFAULT_SCOPES
    authority: str = "https://login.microsoftonline.com"
    graph_base_url: str = "https://graph.microsoft.com/v1.0"
    home: Path = field(default_factory=_default_home)
    page_size: int = 50

    @property
    def token_cache_path(self) -> Path:
        return self.home / "token_cache.json"

    @property
    def state_path(self) -> Path:
        return self.home / "state.json"

    @classmethod
    def from_env(cls) -> "Settings":
        _load_dotenv()

        def req(name: str) -> str:
            value = os.environ.get(name, "").strip()
            if not value or value.startswith("00000000"):
                raise ConfigError(
                    f"{name} is not set. Copy .env.example to .env and fill in "
                    "your Entra app registration (see docs/setup-entra-app.md)."
                )
            return value

        scopes_raw = os.environ.get("MDS_TEAMS_SCOPES", "").strip()
        scopes = tuple(scopes_raw.split()) if scopes_raw else DEFAULT_SCOPES

        return cls(
            client_id=req("MDS_TEAMS_CLIENT_ID"),
            tenant_id=req("MDS_TEAMS_TENANT_ID"),
            scopes=scopes,
            authority=os.environ.get(
                "MDS_TEAMS_AUTHORITY", "https://login.microsoftonline.com"
            ).rstrip("/"),
            graph_base_url=os.environ.get(
                "MDS_TEAMS_GRAPH_BASE_URL", "https://graph.microsoft.com/v1.0"
            ).rstrip("/"),
            home=_default_home(),
            page_size=int(os.environ.get("MDS_TEAMS_PAGE_SIZE", "50")),
        )


class ConfigError(RuntimeError):
    """Raised when required configuration is missing or invalid."""
