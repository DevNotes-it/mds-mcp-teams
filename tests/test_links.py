"""Deep-link builders (pure, no network)."""

from __future__ import annotations

from urllib.parse import unquote

from mds_mcp_teams import links


def test_channel_message_link_encodes_ids_and_params():
    url = links.channel_message_link(
        "19:abc@thread.tacv2", "msg1",
        tenant_id="t", group_id="g", parent_message_id="msg1",
    )
    assert url.startswith("https://teams.microsoft.com/l/message/")
    assert "19%3Aabc%40thread.tacv2" in url
    assert "tenantId=t" in url
    assert "groupId=g" in url
    assert "parentMessageId=msg1" in url


def test_chat_message_link_has_chat_context():
    url = links.chat_message_link("19:chat@thread.v2", "m1")
    assert "/l/message/" in url
    assert "context=" in url
    assert unquote(url.split("context=", 1)[1]) == '{"contextType":"chat"}'


def test_channel_and_chat_links():
    assert "/l/channel/" in links.channel_link("cid", "General", group_id="g")
    assert "/l/chat/" in links.chat_link("19:x@thread.v2")
