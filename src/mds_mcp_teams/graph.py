"""Read-only Microsoft Graph client.

This module is the single place that talks to Microsoft Graph, and it enforces
the read-only contract at the transport level:

* every request is a ``GET`` **except** ``POST /search/query`` (search is a
  read operation that happens to use POST);
* ``PUT`` / ``PATCH`` / ``DELETE`` are rejected outright;
* there is no method that sends a message, posts a reply, marks something read,
  or otherwise mutates Teams state.

See docs/design/adr/0003-read-only-enforcement.md.
"""

from __future__ import annotations

from typing import Any, TYPE_CHECKING
from urllib.parse import quote

import httpx

if TYPE_CHECKING:  # pragma: no cover
    from .auth import TokenProvider

# The only non-GET path allowed, because the unified search endpoint is a
# read-only query that uses POST.
_ALLOWED_POST_PATHS: frozenset[str] = frozenset({"/search/query"})


class ReadOnlyViolation(RuntimeError):
    """Raised if any code path tries to perform a mutating Graph call."""


class GraphError(RuntimeError):
    """Raised when Microsoft Graph returns an error response."""

    def __init__(self, status_code: int, message: str) -> None:
        super().__init__(f"Graph HTTP {status_code}: {message}")
        self.status_code = status_code
        self.message = message


def _seg(value: str) -> str:
    """URL-encode a single path segment (ids contain ':' and '@')."""
    return quote(value, safe="")


class GraphClient:
    """Thin, read-only wrapper over the Microsoft Graph v1.0 REST API."""

    def __init__(self, tokens: "TokenProvider", base_url: str) -> None:
        self._tokens = tokens
        self._base_url = base_url.rstrip("/")
        self._http = httpx.Client(timeout=30.0)

    def close(self) -> None:
        self._http.close()

    # -- transport (read-only enforced) ----------------------------------
    def request(self, method: str, path: str, **kwargs: Any) -> Any:
        method = method.upper()
        if method not in {"GET", "POST"} or (
            method == "POST" and path not in _ALLOWED_POST_PATHS
        ):
            raise ReadOnlyViolation(
                f"mds-mcp-teams is read-only and refused {method} {path}."
            )

        token = self._tokens.get_access_token()
        url = f"{self._base_url}{path}"
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            **kwargs.pop("headers", {}),
        }
        response = self._http.request(method, url, headers=headers, **kwargs)

        if response.status_code >= 400:
            raise GraphError(response.status_code, response.text[:500])
        if not response.content:
            return {}
        return response.json()

    def get(self, path: str, **kwargs: Any) -> Any:
        return self.request("GET", path, **kwargs)

    # -- identity --------------------------------------------------------
    def me(self) -> dict:
        return self.get("/me?$select=id,displayName,userPrincipalName,mail,jobTitle")

    # -- teams & channels ------------------------------------------------
    def joined_teams(self, top: int = 50) -> list[dict]:
        return self.get(f"/me/joinedTeams?$top={top}").get("value", [])

    def team_channels(self, team_id: str, top: int = 50) -> list[dict]:
        return self.get(
            f"/teams/{_seg(team_id)}/channels?$top={top}&$select=id,displayName,name,isArchived"
        ).get("value", [])

    def channel_messages(
        self, team_id: str, channel_id: str, top: int = 50
    ) -> list[dict]:
        return self.get(
            f"/teams/{_seg(team_id)}/channels/{_seg(channel_id)}/messages?$top={top}"
        ).get("value", [])

    def primary_channel_messages(self, team_id: str, top: int = 50) -> list[dict]:
        return self.get(
            f"/teams/{_seg(team_id)}/primaryChannel/messages?$top={top}"
        ).get("value", [])

    def channel_message(self, team_id: str, channel_id: str, message_id: str) -> dict:
        return self.get(
            f"/teams/{_seg(team_id)}/channels/{_seg(channel_id)}"
            f"/messages/{_seg(message_id)}"
        )

    def channel_message_replies(
        self, team_id: str, channel_id: str, message_id: str, top: int = 50
    ) -> list[dict]:
        return self.get(
            f"/teams/{_seg(team_id)}/channels/{_seg(channel_id)}"
            f"/messages/{_seg(message_id)}/replies?$top={top}"
        ).get("value", [])

    # -- chats -----------------------------------------------------------
    def chats(self, top: int = 50) -> list[dict]:
        return self.get(f"/me/chats?$top={top}").get("value", [])

    def chat_messages(self, chat_id: str, top: int = 50) -> list[dict]:
        return self.get(f"/chats/{_seg(chat_id)}/messages?$top={top}").get("value", [])

    def chat_message(self, chat_id: str, message_id: str) -> dict:
        return self.get(f"/chats/{_seg(chat_id)}/messages/{_seg(message_id)}")

    def chat_message_replies(
        self, chat_id: str, message_id: str, top: int = 50
    ) -> list[dict]:
        return self.get(
            f"/chats/{_seg(chat_id)}/messages/{_seg(message_id)}/replies?$top={top}"
        ).get("value", [])

    # -- search (read-only, POST) ----------------------------------------
    def search(
        self,
        query_string: str,
        limit: int = 25,
        entity_types: tuple[str, ...] = ("chatMessage",),
    ) -> list[dict]:
        """Run a Microsoft Search query (KQL) and return chatMessage hits."""
        body = {
            "requests": [
                {
                    "entityTypes": list(entity_types),
                    "query": {"queryString": query_string},
                    "from": 0,
                    "size": limit,
                }
            ]
        }
        data = self.request("POST", "/search/query", json=body)
        hits: list[dict] = []
        for container in data.get("value", []):
            for hits_container in container.get("hitsContainers", []):
                hits.extend(hits_container.get("hits", []))
        return hits
