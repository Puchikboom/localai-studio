"""Tests for /api/health, /api/hardware, /api/servers and /api/models."""

from __future__ import annotations

from tests.conftest import FakeOllama, _make_client


def test_health_ok(client):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["ollama_reachable"] is True
    assert body["models_count"] == 1


def test_health_degraded_when_ollama_down(app_env, monkeypatch):
    with _make_client(monkeypatch, FakeOllama(reachable=False)) as c:
        body = c.get("/api/health").json()
    assert body["status"] == "degraded"
    assert body["ollama_reachable"] is False


def test_models_listing(client):
    body = client.get("/api/models").json()
    assert len(body) == 1
    model = body[0]
    assert model["name"] == "fake:3b-q4_K_M"
    assert model["quantization"] == "Q4_K_M"
    assert model["fits_vram"] in (True, False, None)
    assert "warning" in model


def test_hardware_profile_and_recommendations(client):
    body = client.get("/api/hardware").json()
    assert "recommendations" in body
    assert isinstance(body["recommendations"], list)
    # Profile is derived from detected VRAM and always one of the known keys.
    assert body["profile"] in {"cpu", "vram-4", "vram-8", "vram-12", "vram-16", "vram-24"}
    assert isinstance(body["warnings"], list)
    assert isinstance(body["quantizations"], list)


def test_servers_lists_local(client):
    body = client.get("/api/servers").json()
    assert len(body) >= 1
    assert body[0]["kind"] == "local"
    assert body[0]["reachable"] is True
