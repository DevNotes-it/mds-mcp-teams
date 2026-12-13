"""Deep-link builders for Microsoft Teams messages, threads, channels and chats.

Every read tool returns a ``link`` so the user can jump straight to the
message/thread in Teams. Formats follow the official Teams deep-link
documentation (``https://teams.microsoft.com/l/...``).

Notes:
* Channel/thread ids look like ``19:....@thread.tacv2`` and must be URL-encoded.
* Chat message links use a JSON ``context`` query parameter.
* Keep links under ~2048 chars (Teams on Windows truncates longer URLs).
"""

from __future__ import annotations

import json
from urllib.parse import quote, urlencode

_BASE = "https://teams.microsoft.com/l"


def _enc(value: str) -> str:
    return quote(value, safe="")


def channel_message_link(
    channel_id: str,
    message_id: str,
    *,
    tenant_id: str | None = None,
    group_id: str | None = None,
    team_name: str | None = None,
    channel_name: str | None = None,
    created_time: str | None = None,
    parent_message_id: str | None = None,
) -> str:
    """Link to a specific message/thread inside a channel."""
    params: dict[str, str] = {}
    if tenant_id:
        params["tenantId"] = tenant_id
    if group_id:
        params["groupId"] = group_id
    if parent_message_id:
        params["parentMessageId"] = parent_message_id
    if team_name:
        params["teamName"] = team_name
    if channel_name:
        params["channelName"] = channel_name
    if created_time:
        params["createdTime"] = created_time
    query = f"?{urlencode(params)}" if params else ""
    return f"{_BASE}/message/{_enc(channel_id)}/{_enc(message_id)}{query}"


def chat_message_link(chat_id: str, message_id: str) -> str:
    """Link to a specific message inside a personal or group chat."""
    context = _enc(json.dumps({"contextType": "chat"}, separators=(",", ":")))
    return f"{_BASE}/message/{_enc(chat_id)}/{_enc(message_id)}?context={context}"


def channel_link(
    channel_id: str, channel_name: str, *, group_id: str | None = None,
    tenant_id: str | None = None,
) -> str:
    """Link to a channel."""
    params: dict[str, str] = {}
    if group_id:
        params["groupId"] = group_id
    if tenant_id:
        params["tenantId"] = tenant_id
    query = f"?{urlencode(params)}" if params else ""
    return f"{_BASE}/channel/{_enc(channel_id)}/{_enc(channel_name)}{query}"


def chat_link(chat_id: str) -> str:
    """Link to a chat conversation."""
    return f"{_BASE}/chat/{_enc(chat_id)}/conversations"
