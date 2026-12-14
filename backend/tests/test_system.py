"""Tests for /api/health, /api/hardware and /api/models."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app import deps
from app.main import create_app
from tests.conftest import FakeOllama


def test_health_ok(client):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["ollama_reachable"] is True
    assert body["models_count"] == 1


def test_health_degraded_when_ollama_down(app_env):
    app = create_app()
    app.dependency_overrides[deps.get_ollama] = lambda: FakeOllama(reachable=False)
    with TestClient(app) as c:
        body = c.get("/api/health").json()
    assert body["status"] == "degraded"
    assert body["ollama_reachable"] is False
    app.dependency_overrides.clear()


def test_models_listing(client):
    body = client.get("/api/models").json()
    assert len(body) == 1
    model = body[0]
    assert model["name"] == "fake:3b-q4_K_M"
    assert model["quantization"] == "Q4_K_M"
    assert model["fits_vram"] in (True, False, None)


def test_hardware_reports_recommendations(client):
    body = client.get("/api/hardware").json()
    assert "recommendations" in body
    assert isinstance(body["recommendations"], list)
