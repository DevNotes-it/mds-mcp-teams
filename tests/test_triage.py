"""Prioritization heuristics and local 'last seen' state (pure, no network)."""

from __future__ import annotations

from mds_mcp_teams.state import StateStore, conversation_key
from mds_mcp_teams.tools.triage import _score, _what_is_needed


def test_score_combines_mentions_question_and_action():
    score, reasons = _score(
        "can you review this before EOD? @me", mentions_user=True, importance="normal"
    )
    assert score >= 5
    assert any("mention" in r for r in reasons)
    assert any("question" in r for r in reasons)
    assert any("action" in r for r in reasons)


def test_score_urgent_flags():
    score, reasons = _score("fyi only", mentions_user=False, importance="urgent")
    assert score >= 3
    assert any("urgent" in r for r in reasons)


def test_score_low_for_plain_message():
    score, reasons = _score("heads up, the build is green", mentions_user=False,
                             importance="normal")
    assert score == 0
    assert reasons == []


def test_what_is_needed_prefers_question():
    out = _what_is_needed("The deploy failed. Can you check the logs?")
    assert "?" in out


def test_state_reports_new_then_records():
    store = StateStore(_tmp_state())
    key = conversation_key("chat", "c1")
    assert store.is_new(key, "2026-01-02T00:00:00Z")
    store.record(key, "2026-01-02T00:00:00Z", "m1")
    assert not store.is_new(key, "2026-01-02T00:00:00Z")
    assert store.is_new(key, "2026-01-03T00:00:00Z")


def test_state_persists_across_instances(tmp_path):
    path = tmp_path / "state.json"
    key = conversation_key("channel", "t", "c")
    first = StateStore(path)
    first.record(key, "2026-01-01T00:00:00Z", "m")
    second = StateStore(path)
    assert not second.is_new(key, "2026-01-01T00:00:00Z")


def _tmp_state():
    import tempfile
    from pathlib import Path

    return Path(tempfile.mkdtemp()) / "state.json"
