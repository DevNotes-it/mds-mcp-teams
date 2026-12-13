"""Delegated authentication via Microsoft identity platform (MSAL).

The server acts **as the signed-in user** (delegated access), so "what is needed
from the user in whose name it reads" is well defined. We use the device-code
flow because the MCP server runs as a local subprocess spawned by an agent host
and cannot host a browser redirect. Tokens are cached on disk and refreshed
silently; the first run prompts the user to sign in once.

Only read-only scopes are ever requested (see ``config.DEFAULT_SCOPES``).
"""

from __future__ import annotations

import json
import sys
from typing import TYPE_CHECKING

import msal

from .config import Settings

if TYPE_CHECKING:  # pragma: no cover
    from msal import SerializableTokenCache


class AuthError(RuntimeError):
    """Raised when the user cannot be authenticated."""


class TokenProvider:
    """Acquires and caches delegated access tokens for Microsoft Graph."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._cache = msal.SerializableTokenCache()
        path = settings.token_cache_path
        if path.exists():
            self._cache.deserialize(path.read_text(encoding="utf-8"))
        self._app = msal.PublicClientApplication(
            client_id=settings.client_id,
            authority=f"{settings.authority}/{settings.tenant_id}",
            token_cache=self._cache,
        )

    # -- internals -------------------------------------------------------
    def _persist(self) -> None:
        if self._cache.has_state_changed:
            self._settings.home.mkdir(parents=True, exist_ok=True)
            self._settings.token_cache_path.write_text(
                self._cache.serialize(), encoding="utf-8"
            )

    def _accounts(self) -> list[dict]:
        return self._app.get_accounts()

    # -- public API ------------------------------------------------------
    def get_access_token(self, force_interactive: bool = False) -> str:
        """Return a valid access token, signing in via device code if needed."""
        scopes = list(self._settings.scopes)

        # 1) Try a silent acquisition from an existing account.
        for account in self._accounts():
            result = self._app.acquire_token_silent(scopes, account=account)
            if result and "access_token" in result:
                self._persist()
                return str(result["access_token"])

        if force_interactive:
            return self._device_flow(scopes)

        # 2) No cached session: fall back to an interactive device-code sign-in.
        return self._device_flow(scopes)

    def _device_flow(self, scopes: list[str]) -> str:
        flow = self._app.initiate_device_flow(scopes=scopes)
        if "user_code" not in flow:
            raise AuthError(
                f"Could not start device-code sign-in: {flow.get('error_description', flow)}"
            )
        # The MCP protocol owns stdout; all human output goes to stderr.
        print(flow["message"], file=sys.stderr)
        print(
            "[mds-mcp-teams] Open the URL above in a browser and enter the code "
            "to sign in. This is a read-only sign-in.",
            file=sys.stderr,
        )
        result = self._app.acquire_token_by_device_flow(flow)
        if "access_token" not in result:
            raise AuthError(
                result.get("error_description") or str(result.get("error", "sign-in failed"))
            )
        self._persist()
        return str(result["access_token"])

    def signed_in_account(self) -> dict | None:
        accounts = self._accounts()
        return accounts[0] if accounts else None


def _dump(obj: object) -> str:  # pragma: no cover - small helper for debugging
    return json.dumps(obj, indent=2, default=str)
