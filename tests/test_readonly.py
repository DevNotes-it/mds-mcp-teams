"""The Graph client must refuse every mutating call (read-only contract)."""

from __future__ import annotations

import pytest

from mds_mcp_teams.graph import GraphClient, ReadOnlyViolation


class FakeTokens:
    def get_access_token(self) -> str:
        return "tok"


class FakeResp:
    status_code = 200
    content = b'{"value": []}'

    def json(self):
        return {"value": []}


class FakeHttp:
    def __init__(self):
        self.calls = []

    def request(self, method, url, headers=None, **kwargs):
        self.calls.append((method, url))
        return FakeResp()

    def close(self):
        pass


def make_client() -> GraphClient:
    client = GraphClient(FakeTokens(), "https://graph.example/v1.0")
    client._http = FakeHttp()
    return client


@pytest.mark.parametrize("method", ["PUT", "PATCH", "DELETE"])
def test_rejects_mutating_methods(method):
    client = make_client()
    with pytest.raises(ReadOnlyViolation):
        client.request(method, "/me/photo")


def test_rejects_post_to_non_search_path():
    client = make_client()
    with pytest.raises(ReadOnlyViolation):
        client.request("POST", "/teams/t/channels/c/messages", json={})


def test_allows_get():
    client = make_client()
    out = client.request("GET", "/me")
    assert out == {"value": []}
    assert client._http.calls == [("GET", "https://graph.example/v1.0/me")]


def test_allows_search_post():
    client = make_client()
    out = client.request("POST", "/search/query", json={})
    assert out == {"value": []}
    assert client._http.calls[0][0] == "POST"
