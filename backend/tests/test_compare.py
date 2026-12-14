"""Tests for the multi-model comparison endpoint."""

from __future__ import annotations

from tests.conftest import FakeOllama, _make_client


def test_compare_requires_two_models(client):
    resp = client.post("/api/compare", json={"models": ["a"], "content": "hola"})
    assert resp.status_code == 422


def test_compare_streams_per_model(app_env, monkeypatch):
    fake = FakeOllama(tokens=["ok"])
    with _make_client(monkeypatch, fake) as c:
        with c.stream(
            "POST",
            "/api/compare",
            json={
                "models": ["m1:3b", "m2:3b"],
                "content": "hola",
                "unload_between": True,
            },
        ) as r:
            text = "".join(r.iter_text())

    assert text.count('"type": "model_start"') == 2
    assert text.count('"type": "model_done"') == 2
    assert '"type": "all_done"' in text
    # The first model is unloaded before the second runs.
    assert "m1:3b" in fake.unloaded
